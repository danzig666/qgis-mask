"""Size and position of the windows, remembered for each monitor configuration.

The same computer may be used docked, undocked, with a projector... Each set of
monitors (number, position, resolution, scaling) keeps its own geometry. A window is
never restored outside of the monitors that are really there.
"""

import hashlib
import json

from qgis.core import QgsSettings
from qgis.PyQt.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer
from qgis.PyQt.QtGui import QGuiApplication
from qgis.PyQt.QtWidgets import QStyle

SETTINGS_ROOT = "mask/windows"
# monitor configurations remembered for each window
MAX_CONFIGURATIONS = 12


def _area(rect):
    return max(0, rect.width()) * max(0, rect.height())


def fit_rect(rect, screens, home, minimum=QSize(0, 0)):
    """Return the closest rectangle that is entirely visible.

    rect: wanted geometry
    screens: usable areas of the monitors
    home: the one to use if the rectangle is not on any monitor
    minimum: minimum size of the window
    """
    size = rect.size().expandedTo(minimum)
    rect = QRect(rect.topLeft(), size)
    visible = [_area(s.intersected(rect)) for s in screens]
    if sum(visible) >= _area(rect):
        return rect  # entirely visible, possibly across several monitors

    if not any(visible):
        result = QRect(home.topLeft(), size.boundedTo(home.size()))
        result.moveCenter(home.center())
        return result

    screen = screens[visible.index(max(visible))]
    result = QRect(rect.topLeft(), size.boundedTo(screen.size()))
    result.moveLeft(
        max(screen.left(), min(result.left(), screen.right() - result.width() + 1))
    )
    result.moveTop(
        max(screen.top(), min(result.top(), screen.bottom() - result.height() + 1))
    )
    return result


def configuration_key(screens):
    """Identifier of a set of monitors: [(x, y, width, height, pixel ratio)]"""
    text = json.dumps(sorted(screens))
    return hashlib.sha1(text.encode("ascii")).hexdigest()[:12]


class WindowStateKeeper(QObject):
    """Restore the geometry of a window when it is shown, save it when it changes, and
    keep it visible when monitors are added, removed or modified."""

    def __init__(self, window, name, default_size):
        super().__init__(window)
        self.window = window
        self.name = name
        self.default_size = default_size
        self._restored = False
        self._screens = []

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(500)
        self._save_timer.timeout.connect(self.save)
        # a single change of monitor fires many signals, and the system moves the
        # windows by itself: wait until it settles down
        self._screens_timer = QTimer(self)
        self._screens_timer.setSingleShot(True)
        self._screens_timer.setInterval(800)
        self._screens_timer.timeout.connect(self._on_screens_settled)

        app = QGuiApplication.instance()
        app.screenAdded.connect(self._on_screens_changed)
        app.screenRemoved.connect(self._on_screens_changed)
        app.primaryScreenChanged.connect(self._on_screens_changed)
        self._watch_screens()
        window.installEventFilter(self)

    # -- monitors

    def _watch_screens(self):
        for screen in QGuiApplication.screens():
            if not any(screen is s for s in self._screens):
                screen.availableGeometryChanged.connect(self._on_screens_changed)
                screen.logicalDotsPerInchChanged.connect(self._on_screens_changed)
        self._screens = list(QGuiApplication.screens())

    def _on_screens_changed(self, *_):
        # what happens from now on is done by the system, do not save it
        self._save_timer.stop()
        self._screens_timer.start()

    def _on_screens_settled(self):
        self._watch_screens()
        if self.window.isVisible() and not self.window.isMinimized():
            self.restore()

    @staticmethod
    def _configuration():
        screens = []
        for screen in QGuiApplication.screens():
            r = screen.geometry()
            ratio = round(screen.devicePixelRatio(), 2)
            screens.append((r.x(), r.y(), r.width(), r.height(), ratio))
        return configuration_key(screens)

    def _usable_areas(self):
        """(areas of the monitors, area of the monitor of the parent window), without
        the place needed by the title bar"""
        title = self.window.style().pixelMetric(QStyle.PixelMetric.PM_TitleBarHeight)

        def usable(screen):
            return screen.availableGeometry().adjusted(0, max(title, 24), 0, 0)

        parent = self.window.parentWidget()
        home = parent.window().screen() if parent else None
        home = home or QGuiApplication.primaryScreen()
        return [usable(s) for s in QGuiApplication.screens()], usable(home)

    # -- settings

    def _read(self):
        try:
            value = QgsSettings().value(f"{SETTINGS_ROOT}/{self.name}", "{}")
            states = json.loads(value)
            return states if isinstance(states, dict) else {}
        except (TypeError, ValueError):
            return {}

    def restore(self):
        states = self._read()
        # unknown monitors: start from the last geometry used
        state = states.get(self._configuration()) or next(
            reversed(list(states.values())), None
        )
        areas, home = self._usable_areas()
        maximized = False
        try:
            rect = QRect(*[int(v) for v in state["rect"]])
            maximized = bool(state.get("maximized"))
        except (TypeError, KeyError, ValueError):
            rect = QRect(home.topLeft(), self.default_size)
            rect.moveCenter(home.center())

        if self.window.isMaximized():
            self.window.showNormal()
        self.window.setGeometry(
            fit_rect(rect, areas, home, self.window.minimumSizeHint())
        )
        if maximized:
            self.window.setWindowState(
                self.window.windowState() | Qt.WindowState.WindowMaximized
            )

    def save(self):
        if not self._restored or self.window.isMinimized():
            return
        maximized = self.window.isMaximized()
        rect = self.window.normalGeometry() if maximized else self.window.geometry()
        if rect.isEmpty():
            return
        states = self._read()
        key = self._configuration()
        states.pop(key, None)  # the last used one must be at the end
        states[key] = {
            "rect": [rect.x(), rect.y(), rect.width(), rect.height()],
            "maximized": maximized,
        }
        for old in list(states)[:-MAX_CONFIGURATIONS]:
            del states[old]
        QgsSettings().setValue(f"{SETTINGS_ROOT}/{self.name}", json.dumps(states))

    def eventFilter(self, obj, event):
        kind = event.type()
        if kind == QEvent.Type.Show and not event.spontaneous():
            self.restore()
            self._restored = True
        elif kind == QEvent.Type.Hide and not event.spontaneous():
            if not self._screens_timer.isActive():
                self.save()
            self._save_timer.stop()
            self._restored = False
        elif kind in (QEvent.Type.Move, QEvent.Type.Resize):
            if self._restored and not self._screens_timer.isActive():
                self._save_timer.start()
        return False
