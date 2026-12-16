"""Edition of the style of a mask with the standard widgets of QGIS."""

import os

from qgis.core import QgsApplication, QgsProject, QgsSettings, QgsStyle, QgsSymbol
from qgis.gui import (
    QgsBlendModeComboBox,
    QgsOpacityWidget,
    QgsRendererPropertiesDialog,
    QgsStyleItemsListWidget,
    QgsStyleSaveDialog,
    QgsSymbolButton,
)
from qgis.PyQt.QtCore import QSize, pyqtSignal
from qgis.PyQt.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..logic import style_tools
from ..logic.common import MaskError
from .window_state import WindowStateKeeper


class RendererDialog(QDialog):
    """The symbology page of the layer properties"""

    def __init__(self, layer, canvas, parent):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Mask symbology"))
        # The default style gives access to the style library of the user.
        # No parent: the layout sets it and turns this dialog into a simple widget.
        self.renderer = QgsRendererPropertiesDialog(
            layer, QgsStyle.defaultStyle(), True
        )
        self.renderer.setMapCanvas(canvas)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.renderer, 1)
        layout.addWidget(buttons)
        self.setSizeGripEnabled(True)
        self._state = WindowStateKeeper(self, "renderer", QSize(760, 680))

    def accept(self):
        self.renderer.apply()
        super().accept()


class MaskStyleWidget(QWidget):
    """Edit the style of a scratch layer, that the owner applies to the mask"""

    changed = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.layer = None
        self._updating = False

        # symbol: opens the symbol selector, its arrow gives access to colors,
        # opacity, copy and paste
        self.symbol_button = QgsSymbolButton(self, self.tr("Mask symbol"))
        self.symbol_button.setSymbolType(QgsSymbol.SymbolType.Fill)
        self.symbol_button.setMinimumHeight(48)
        self.symbol_button.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.symbol_button.setToolTip(
            self.tr("Click to edit the symbol, use the arrow to change its color")
        )
        self.symbol_button.setMapCanvas(canvas)
        self.symbol_button.changed.connect(self._on_symbol_changed)

        self.complex_label = QLabel(
            self.tr(
                "This mask uses an advanced renderer. Choosing a saved symbol will "
                "replace it by a single symbol."
            )
        )
        self.complex_label.setWordWrap(True)

        self.renderer_button = QPushButton(self.tr("All symbology options…"))
        self.renderer_button.setIcon(
            QgsApplication.getThemeIcon("/propertyicons/symbology.svg")
        )
        self.renderer_button.clicked.connect(self._edit_renderer)

        self.style_button = QToolButton()
        self.style_button.setText(self.tr("Style"))
        self.style_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.style_button)
        for icon, text, slot in (
            ("/mActionFileOpen.svg", self.tr("Load style from file…"), self._load_file),
            ("/mActionFileSave.svg", self.tr("Save style to file…"), self._save_file),
            (None, None, None),
            (None, self.tr("Restore default style"), self._restore_default),
            (None, self.tr("Restore plugin style"), self._restore_builtin),
        ):
            if text is None:
                menu.addSeparator()
                continue
            action = menu.addAction(text)
            action.triggered.connect(slot)
            if icon:
                action.setIcon(QgsApplication.getThemeIcon(icon))
        self.style_button.setMenu(menu)

        self.opacity = QgsOpacityWidget()
        self.opacity.opacityChanged.connect(self._on_rendering_changed)
        self.blend_mode = QgsBlendModeComboBox()
        self.blend_mode.currentIndexChanged.connect(self._on_rendering_changed)

        # fill symbols of the style library (tags, favorites and search included)
        self.saved_symbols = QgsStyleItemsListWidget(self)
        self.saved_symbols.setStyle(QgsStyle.defaultStyle())
        self.saved_symbols.setEntityType(QgsStyle.StyleEntity.SymbolEntity)
        self.saved_symbols.setSymbolType(QgsSymbol.SymbolType.Fill)
        self.saved_symbols.selectionChangedWithStylePath.connect(self._on_saved_symbol)
        self.saved_symbols.saveEntity.connect(self._save_symbol)

        buttons = QHBoxLayout()
        buttons.addWidget(self.renderer_button)
        buttons.addStretch()
        buttons.addWidget(self.style_button)
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.symbol_label = QLabel(self.tr("Symbol"))
        form.addRow(self.symbol_label, self.symbol_button)
        form.addRow(self.complex_label)
        form.addRow(self.tr("Opacity"), self.opacity)
        form.addRow(self.tr("Blending mode"), self.blend_mode)

        library = QGroupBox(self.tr("Saved styles"))
        library_layout = QVBoxLayout(library)
        library_layout.addWidget(self.saved_symbols)
        library.setMinimumHeight(220)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)
        layout.addWidget(library, 1)

    def set_layer(self, layer):
        self.layer = layer
        self.refresh()

    def refresh(self):
        if self.layer is None:
            return
        self._updating = True
        try:
            self.symbol_button.setLayer(self.layer)
            symbol = style_tools.mask_symbol(self.layer)
            self.symbol_label.setVisible(symbol is not None)
            self.symbol_button.setVisible(symbol is not None)
            self.complex_label.setVisible(symbol is None)
            if symbol is not None:
                self.symbol_button.setSymbol(symbol)
            self.opacity.setOpacity(self.layer.opacity())
            self.blend_mode.setBlendMode(self.layer.blendMode())
        finally:
            self._updating = False

    def _set_symbol(self, symbol):
        style_tools.set_mask_symbol(self.layer, symbol)
        self.changed.emit()

    def _on_symbol_changed(self):
        if not self._updating and self.layer is not None:
            self._set_symbol(self.symbol_button.symbol())

    def _on_saved_symbol(self, name, _entity, style_path):
        if self.layer is None:
            return
        # the list also shows the styles of the project and of the attached files
        style = None
        if style_path:
            style = QgsProject.instance().styleSettings().styleAtPath(style_path)
        symbol = (style or QgsStyle.defaultStyle()).symbol(name)
        if symbol is not None and symbol.type() == QgsSymbol.SymbolType.Fill:
            self._set_symbol(symbol)
            self.refresh()

    def _save_symbol(self):
        """Add the current symbol to the style library"""
        symbol = style_tools.mask_symbol(self.layer) if self.layer else None
        if symbol is None:
            self.failed.emit(self.tr("Only a single symbol can be saved."))
            return
        dialog = QgsStyleSaveDialog(self, QgsStyle.StyleEntity.SymbolEntity)
        if not dialog.exec() or not dialog.name():
            return
        style = QgsStyle.defaultStyle()
        name = dialog.name()
        if name in style.symbolNames():
            self.failed.emit(
                self.tr("A symbol named “{}” already exists.").format(name)
            )
            return
        tags = [t.strip() for t in dialog.tags().split(",") if t.strip()]
        style.addSymbol(name, symbol.clone())
        style.saveSymbol(name, symbol, dialog.isFavorite(), tags)

    def _on_rendering_changed(self, *_):
        if not self._updating and self.layer is not None:
            self.layer.setOpacity(self.opacity.opacity())
            self.layer.setBlendMode(self.blend_mode.blendMode())
            self.changed.emit()

    def _edit_renderer(self, *_):
        dialog = RendererDialog(self.layer, self.canvas, self)
        if dialog.exec():
            self.refresh()
            self.changed.emit()
        dialog.deleteLater()

    def _style_dir(self):
        return QgsSettings().value(
            "mask/style_dir", QgsProject.instance().homePath() or ""
        )

    def _load_file(self, *_):
        path, _filter = QFileDialog.getOpenFileName(
            self,
            self.tr("Load style"),
            self._style_dir(),
            self.tr("QGIS layer style") + " (*.qml)",
        )
        if not path:
            return
        QgsSettings().setValue("mask/style_dir", os.path.dirname(path))
        self._change(lambda: style_tools.load_style_file(self.layer, path))

    def _save_file(self, *_):
        path, _filter = QFileDialog.getSaveFileName(
            self,
            self.tr("Save style"),
            self._style_dir(),
            self.tr("QGIS layer style") + " (*.qml)",
        )
        if not path:
            return
        if not path.lower().endswith(".qml"):
            path += ".qml"
        QgsSettings().setValue("mask/style_dir", os.path.dirname(path))
        try:
            style_tools.save_style_file(self.layer, path)
        except MaskError as e:
            self.failed.emit(str(e))

    def _restore_default(self, *_):
        self._change(lambda: style_tools.set_default_style(self.layer))

    def _restore_builtin(self, *_):
        self._change(lambda: style_tools.set_builtin_style(self.layer))

    def _change(self, action):
        try:
            action()
        except MaskError as e:
            self.failed.emit(str(e))
            return
        self.refresh()
        self.changed.emit()
