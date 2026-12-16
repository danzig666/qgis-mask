"""The window that manages the masks of the project.

It is not modal: polygons can be selected on the map while it is open. Every change is
kept in a Draft until it is applied.
"""

import os

from qgis.core import (
    Qgis,
    QgsApplication,
    QgsGeometry,
    QgsIconUtils,
    QgsProject,
    QgsSettings,
    QgsUnitTypes,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsVectorSimplifyMethod,
)
from qgis.gui import QgsDoubleSpinBox, QgsFileWidget, QgsMessageBar, QgsSpinBox
from qgis.PyQt.QtCore import QSize, Qt
from qgis.PyQt.QtGui import QColor, QIcon, QPainter, QPixmap
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QStackedWidget,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..__about__ import DIR_PLUGIN_ROOT
from ..logic import layer_io, style_tools
from ..logic.common import MaskError
from ..logic.evaluator import COMBINE_ALL, COMBINE_ANY, POLYGON_EXACT
from ..logic.help import show_help
from ..logic.mask_manager import (
    selected_polygon_count,
    selected_polygons,
    transform_geometries,
)
from ..logic.mask_parameters import MaskParameters
from .style_widget import MaskStyleWidget
from .whole_layer import polygons_to_mask
from .window_state import WindowStateKeeper

ICON = str(DIR_PLUGIN_ROOT / "resources" / "mask_icon.png")
ID_ROLE = Qt.ItemDataRole.UserRole


class Draft:
    """Pending state of a mask"""

    def __init__(self, name, crs, parameters, style_from=None, mask=None):
        self.mask = mask  # None as long as the mask is not created
        self.name = name
        self.crs = crs
        self.parameters = parameters
        self.geometries = list(parameters.orig_geometry)
        self.limited = set()
        # the style is edited on a scratch layer
        self.style_layer = layer_io.create_memory_layer(crs, name)
        if style_from is not None:
            style_tools.copy_style(style_from, self.style_layer)
        else:
            style_tools.set_default_style(self.style_layer)
        self.dirty = mask is None
        self.style_dirty = False
        self.area_dirty = mask is None


class MaskDialog(QDialog):
    def __init__(self, iface, manager):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.manager = manager
        self.drafts = []
        self.removed = []  # ids of the masks to remove
        self._current = None
        self._loading = False
        self._applying = False

        self.setWindowTitle(self.tr("Masks"))
        self.setWindowIcon(QIcon(ICON))
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self._build()
        self._state = WindowStateKeeper(self, "main", QSize(820, 620))

        self.manager.masksChanged.connect(self._on_masks_changed)
        canvas = iface.mapCanvas()
        canvas.selectionChanged.connect(self._update_selection)
        canvas.currentLayerChanged.connect(self._update_selection)

    # -- construction

    def _build(self):
        self.message_bar = QgsMessageBar(self)

        self.list = QListWidget()
        self.list.setIconSize(QSize(24, 24))
        self.list.currentRowChanged.connect(self._on_current_changed)

        def button(icon, tooltip, slot):
            result = QToolButton()
            result.setIcon(QgsApplication.getThemeIcon(icon))
            result.setToolTip(tooltip)
            result.setAutoRaise(True)
            result.clicked.connect(slot)
            return result

        self.add_button = button(
            "/symbologyAdd.svg",
            self.tr("Add a mask from the selected polygons or the whole layer"),
            self.add_from_selection,
        )
        self.duplicate_button = button(
            "/mActionDuplicateLayer.svg",
            self.tr("Duplicate this mask"),
            self._duplicate,
        )
        self.zoom_button = button(
            "/mActionZoomToLayer.svg", self.tr("Zoom to this mask"), self._zoom
        )
        self.remove_button = button(
            "/symbologyRemove.svg", self.tr("Remove this mask"), self._remove
        )
        tools = QHBoxLayout()
        for tool in (self.add_button, self.duplicate_button, self.zoom_button):
            tools.addWidget(tool)
        tools.addStretch()
        tools.addWidget(self.remove_button)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.list, 1)
        left_layout.addLayout(tools)

        self.tabs = QTabWidget()
        self._add_tab(self._build_area(), "/mActionAddPolygon.svg", self.tr("Area"))
        self._add_tab(
            self._build_style(), "/propertyicons/symbology.svg", self.tr("Style")
        )
        self._add_tab(
            self._build_labels(), "/propertyicons/labels.svg", self.tr("Labels")
        )
        self._add_tab(
            self._build_advanced(), "/propertyicons/settings.svg", self.tr("Advanced")
        )

        self.empty_label = QLabel(
            self.tr(
                "Select one or several polygons on the map, then click on + to "
                "create a mask. Without any selection, the whole active layer can be "
                "used.\n\nThis window can stay open in the meantime."
            )
        )
        self.empty_label.setWordWrap(True)
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.empty_label)
        self.pages.addWidget(self.tabs)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(left)
        self.splitter.addWidget(self.pages)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setSizes([210, 610])
        state = QgsSettings().value("mask/windows/splitter")
        if state:
            self.splitter.restoreState(state)

        standard = QDialogButtonBox.StandardButton
        self.buttons = QDialogButtonBox(
            standard.Ok | standard.Cancel | standard.Apply | standard.Help
        )
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self.buttons.helpRequested.connect(show_help)
        self.apply_button = self.buttons.button(standard.Apply)
        self.apply_button.clicked.connect(self.apply)
        self.defaults_button = QPushButton(self.tr("Defaults"))
        menu = QMenu(self.defaults_button)
        for text, slot in (
            (self.tr("Save these options as defaults"), self._save_defaults),
            (self.tr("Load the default options"), self._load_defaults),
            (self.tr("Forget my defaults"), self._clear_defaults),
        ):
            menu.addAction(text).triggered.connect(slot)
        self.defaults_button.setMenu(menu)
        self.buttons.addButton(
            self.defaults_button, QDialogButtonBox.ButtonRole.ResetRole
        )

        layout = QVBoxLayout(self)
        layout.addWidget(self.message_bar)
        layout.addWidget(self.splitter, 1)
        layout.addWidget(self.buttons)

    def _add_tab(self, widget, icon, title):
        """Each page can be scrolled, so the window fits in the smallest screens"""
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidget(widget)
        self.tabs.addTab(area, QgsApplication.getThemeIcon(icon), title)

    @staticmethod
    def _form(parent=None):
        form = QFormLayout(parent)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        return form

    def _build_area(self):
        self.name_edit = QLineEdit()
        self.name_edit.textEdited.connect(self._on_name_edited)

        self.area_label = QLabel()
        self.area_label.setWordWrap(True)
        self.replace_button = QPushButton()
        self.replace_button.clicked.connect(lambda: self._use_selection(False))
        self.extend_button = QPushButton(self.tr("Add the selection"))
        self.extend_button.clicked.connect(lambda: self._use_selection(True))
        self.selection_label = QLabel()
        self.selection_label.setWordWrap(True)
        self.selection_label.setEnabled(False)

        polygons = QGroupBox(self.tr("Polygons"))
        polygons_layout = QVBoxLayout(polygons)
        polygons_layout.addWidget(self.area_label)
        row = QHBoxLayout()
        row.addWidget(self.replace_button)
        row.addWidget(self.extend_button)
        row.addStretch()
        polygons_layout.addLayout(row)
        polygons_layout.addWidget(self.selection_label)

        self.buffer_group = QGroupBox(self.tr("Buffer"))
        self.buffer_group.setCheckable(True)
        self.buffer_group.toggled.connect(self._on_edited)
        self.buffer_distance = QgsDoubleSpinBox()
        self.buffer_distance.setRange(-1e9, 1e9)
        self.buffer_distance.setShowClearButton(False)
        self.buffer_distance.setToolTip(
            self.tr("A negative distance shrinks the mask area")
        )
        self.buffer_distance.valueChanged.connect(self._on_edited)
        self.buffer_segments = QgsSpinBox()
        self.buffer_segments.setRange(1, 100)
        self.buffer_segments.setShowClearButton(False)
        self.buffer_segments.setToolTip(
            self.tr("Number of segments used to draw a quarter of circle")
        )
        self.buffer_segments.valueChanged.connect(self._on_edited)
        form = self._form(self.buffer_group)
        form.addRow(self.tr("Distance"), self.buffer_distance)
        form.addRow(self.tr("Segments"), self.buffer_segments)

        page = QWidget()
        layout = QVBoxLayout(page)
        name_form = self._form()
        name_form.addRow(self.tr("Name"), self.name_edit)
        layout.addLayout(name_form)
        layout.addWidget(polygons)
        layout.addWidget(self.buffer_group)
        layout.addStretch()
        return page

    def _build_style(self):
        self.style_widget = MaskStyleWidget(self.iface.mapCanvas())
        self.style_widget.changed.connect(self._on_style_edited)
        self.style_widget.failed.connect(self._show_error)
        return self.style_widget

    def _build_labels(self):
        intro = QLabel(self.tr("Only show the labels of these layers inside the mask:"))
        intro.setWordWrap(True)
        self.layer_list = QListWidget()
        self.layer_list.setMinimumHeight(120)
        self.layer_list.itemChanged.connect(self._on_edited)
        select_all = QPushButton(self.tr("Select all"))
        select_all.clicked.connect(lambda: self._check_layers(Qt.CheckState.Checked))
        select_none = QPushButton(self.tr("Unselect all"))
        select_none.clicked.connect(lambda: self._check_layers(Qt.CheckState.Unchecked))
        row = QHBoxLayout()
        row.addWidget(select_all)
        row.addWidget(select_none)
        row.addStretch()

        self.polygon_method = QComboBox()
        self.polygon_method.addItems(
            [
                self.tr("if they intersect the mask area (exact, slower)"),
                self.tr("if their centroid is inside"),
                self.tr("if a point on their surface is inside"),
            ]
        )
        self.line_method = QComboBox()
        self.line_method.addItems(
            [
                self.tr("if they intersect the mask area"),
                self.tr("if they are entirely inside"),
            ]
        )
        self.combine = QComboBox()
        self.combine.addItem(self.tr("inside at least one of them"), COMBINE_ANY)
        self.combine.addItem(self.tr("inside all of them"), COMBINE_ALL)
        self.combine.setToolTip(
            self.tr(
                "Used when the labels of a layer are filtered by several visible "
                "masks. This option is common to all the masks of the project."
            )
        )
        for combo in (self.polygon_method, self.line_method, self.combine):
            combo.currentIndexChanged.connect(self._on_edited)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            combo.setMinimumContentsLength(20)
        form = self._form()
        form.addRow(self.tr("Show polygon labels"), self.polygon_method)
        form.addRow(self.tr("Show line labels"), self.line_method)
        form.addRow(self.tr("With several masks, show labels"), self.combine)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(intro)
        layout.addWidget(self.layer_list, 1)
        layout.addLayout(row)
        layout.addLayout(form)
        return page

    def _build_advanced(self):
        self.save_group = QGroupBox(self.tr("Save the mask layer to a file"))
        self.save_group.setCheckable(True)
        self.save_group.setToolTip(
            self.tr("By default the mask is stored in the project")
        )
        self.save_group.toggled.connect(self._on_edited)
        self.file_widget = QgsFileWidget()
        self.file_widget.setStorageMode(QgsFileWidget.StorageMode.SaveFile)
        # asked when applying, also for a path that was typed
        self.file_widget.setConfirmOverwrite(False)
        self.file_widget.setFilter(
            QgsVectorFileWriter.fileFilterString(
                QgsVectorFileWriter.VectorFormatOption.SortRecommended
            )
        )
        self.file_widget.setDialogTitle(self.tr("Save the mask layer as"))
        self.file_widget.fileChanged.connect(self._on_edited)
        save_layout = QVBoxLayout(self.save_group)
        save_layout.addWidget(self.file_widget)

        self.simplify_group = QGroupBox(self.tr("On-the-fly simplification"))
        self.simplify_group.setCheckable(True)
        self.simplify_group.setToolTip(
            self.tr(
                "Simplify the mask geometry used in expressions (in_mask, "
                "$mask_geometry). The displayed mask is not modified."
            )
        )
        self.simplify_group.toggled.connect(self._on_edited)
        self.simplify_tolerance = QgsDoubleSpinBox()
        self.simplify_tolerance.setRange(0.1, 100)
        self.simplify_tolerance.setDecimals(1)
        self.simplify_tolerance.setClearValue(1.0)
        self.simplify_tolerance.setSuffix(" " + self.tr("pixels"))
        self.simplify_tolerance.valueChanged.connect(self._on_edited)
        form = self._form(self.simplify_group)
        form.addRow(self.tr("Tolerance"), self.simplify_tolerance)

        self.atlas_check = QCheckBox(
            self.tr("Follow the current feature of the layout atlases")
        )
        self.atlas_check.toggled.connect(self._on_edited)

        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addWidget(self.atlas_check)
        layout.addWidget(self.simplify_group)
        layout.addWidget(self.save_group)
        layout.addStretch()
        return page

    # -- opening

    def open_window(self):
        """Show the window, ready to edit a mask or to create the first one"""
        if not self.isVisible():
            self._reload()
            if not self.drafts and self.manager.can_mask(self.iface.activeLayer()):
                self.add_from_selection()
            self._select_active_mask()
        self.show()
        if self.isMinimized():
            self.showNormal()
        self.raise_()
        self.activateWindow()

    def _select_active_mask(self):
        layer = self.iface.activeLayer()
        for row, draft in enumerate(self.drafts):
            if layer and draft.mask and draft.mask.layer_id == layer.id():
                self.list.setCurrentRow(row)

    def _reload(self):
        """Forget the pending changes"""
        self.removed = []
        self._current = None
        self.drafts = [self._draft_of(mask) for mask in self.manager.masks()]
        self._show_combine()
        self._fill_list(0)

    def _show_combine(self):
        self._loading = True
        self.combine.setCurrentIndex(self.combine.findData(self.manager.combine))
        self._loading = False

    def _draft_of(self, mask):
        layer = mask.layer
        draft = Draft(layer.name(), layer.crs(), mask.parameters.copy(), layer, mask)
        draft.limited = self.manager.limited_layers(mask.layer_id)
        return draft

    def _on_masks_changed(self):
        """Masks were modified elsewhere (layer removed, project opened, API...)"""
        if self._applying or not self.isVisible():
            return
        self._store_current()
        current = self._current
        pending = {d.mask: d for d in self.drafts if d.mask and d.dirty}
        drafts = [
            pending.get(mask) or self._draft_of(mask)
            for mask in self.manager.masks()
            if mask.layer_id not in self.removed
        ]
        drafts += [d for d in self.drafts if d.mask is None]
        row = 0
        for i, draft in enumerate(drafts):
            if current is draft or (
                current and current.mask and current.mask is draft.mask
            ):
                row = i
        self.drafts = drafts
        self._current = None
        self._show_combine()
        self._fill_list(row)

    # -- list of masks

    def _fill_list(self, row):
        self._loading = True
        self.list.clear()
        for draft in self.drafts:
            self.list.addItem(QListWidgetItem())
            self._update_item(draft)
        row = min(row, len(self.drafts) - 1)
        self.list.setCurrentRow(row)
        self._loading = False
        self._show_draft(self.drafts[row] if row >= 0 else None)

    def _update_item(self, draft):
        item = self.list.item(self.drafts.index(draft))
        item.setText(draft.name + (" *" if draft.dirty else ""))
        item.setToolTip(
            draft.mask.layer_id if draft.mask else self.tr("Not created yet")
        )
        symbol = style_tools.mask_symbol(draft.style_layer)
        if symbol is not None:
            pixmap = QPixmap.fromImage(symbol.asImage(QSize(24, 24)))
            # a white mask would be invisible on a white list
            painter = QPainter(pixmap)
            painter.setPen(QColor(128, 128, 128))
            painter.drawRect(0, 0, pixmap.width() - 1, pixmap.height() - 1)
            painter.end()
            item.setIcon(QIcon(pixmap))
        else:
            item.setIcon(QgsApplication.getThemeIcon("/propertyicons/symbology.svg"))

    def _on_current_changed(self, row):
        if self._loading:
            return
        self._store_current()
        self._show_draft(self.drafts[row] if 0 <= row < len(self.drafts) else None)

    def _new_name(self, base):
        used = {d.name for d in self.drafts}
        name, i = base, 2
        while name in used:
            name, i = f"{base} {i}", i + 1
        return name

    def _append(self, draft):
        self._store_current()
        self.drafts.append(draft)
        self._current = None
        self._fill_list(len(self.drafts) - 1)

    def add_from_selection(self, *_):
        crs, geometries, reason = polygons_to_mask(
            self.manager,
            self.iface.activeLayer(),
            self if self.isVisible() else self.iface.mainWindow(),
        )
        if not geometries:
            if reason:
                self._show_error(reason)
            return
        parameters = MaskParameters.user_defaults()
        parameters.orig_geometry = geometries
        # several masks on the same atlas feature would be useless
        self._store_current()
        if any(d.parameters.do_atlas_interaction for d in self.drafts):
            parameters.do_atlas_interaction = False
        draft = Draft(self._new_name(self.tr("Mask")), crs, parameters)
        draft.limited = {layer.id() for layer in self.manager.labeled_layers()}
        self._append(draft)

    def _duplicate(self, *_):
        self._store_current()
        source = self._current
        if source is None:
            return
        parameters = source.parameters.copy()
        parameters.orig_geometry = list(source.geometries)
        parameters.do_save_as, parameters.file_path = False, None
        parameters.do_atlas_interaction = False
        draft = Draft(
            self._new_name(source.name), source.crs, parameters, source.style_layer
        )
        draft.limited = set(source.limited)
        self._append(draft)

    def _remove(self, *_):
        draft = self._current
        if draft is None:
            return
        row = self.drafts.index(draft)
        if draft.mask:
            self.removed.append(draft.mask.layer_id)
            self.message_bar.pushMessage(
                self.tr("“{}” will be removed from the project when you apply.").format(
                    draft.name
                ),
                Qgis.MessageLevel.Info,
                5,
            )
        self._current = None
        self.drafts.remove(draft)
        self._fill_list(max(0, row - 1))

    def _zoom(self, *_):
        draft = self._current
        if draft is None:
            return
        canvas = self.iface.mapCanvas()
        try:
            geometries = transform_geometries(
                draft.geometries, draft.crs, canvas.mapSettings().destinationCrs()
            )
        except MaskError as e:
            self._show_error(str(e))
            return
        extent = QgsGeometry.collectGeometry(geometries).boundingBox()
        if not extent.isEmpty():
            extent.scale(1.1)
            canvas.setExtent(extent)
            canvas.refresh()

    # -- widgets <-> draft

    def _show_draft(self, draft):
        self._current = draft
        self.pages.setCurrentIndex(0 if draft is None else 1)
        for widget in (
            self.duplicate_button,
            self.zoom_button,
            self.remove_button,
            self.defaults_button,
        ):
            widget.setEnabled(draft is not None)
        self._update_selection()
        if draft is None:
            return

        self._loading = True
        try:
            p = draft.parameters
            self.name_edit.setText(draft.name)
            self._update_area(draft)
            self.buffer_group.setChecked(p.do_buffer)
            units = draft.crs.mapUnits()
            geographic = units == Qgis.DistanceUnit.Degrees
            self.buffer_distance.setDecimals(6 if geographic else 2)
            self.buffer_distance.setSingleStep(0.01 if geographic else 10)
            self.buffer_distance.setSuffix(
                " " + QgsUnitTypes.toAbbreviatedString(units)
            )
            self.buffer_distance.setValue(p.buffer_units)
            self.buffer_segments.setValue(p.buffer_segments)

            self.style_widget.set_layer(draft.style_layer)

            self._fill_layers(draft)
            self.polygon_method.setCurrentIndex(p.polygon_mask_method)
            self.line_method.setCurrentIndex(p.line_mask_method)

            self.atlas_check.setChecked(p.do_atlas_interaction)
            self.simplify_group.setChecked(p.do_simplify)
            self.simplify_tolerance.setValue(p.simplify_tolerance)
            self.save_group.setChecked(p.do_save_as)
            self.file_widget.setFilePath(p.file_path or "")
        finally:
            self._loading = False

    def _fill_layers(self, draft):
        self.layer_list.clear()
        for layer in self.manager.labeled_layers():
            item = QListWidgetItem(QgsIconUtils.iconForLayer(layer), layer.name())
            item.setData(ID_ROLE, layer.id())
            item.setToolTip(layer.id())
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable)
            checked = layer.id() in draft.limited
            item.setCheckState(
                Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
            )
            self.layer_list.addItem(item)

    def _check_layers(self, state):
        for i in range(self.layer_list.count()):
            self.layer_list.item(i).setCheckState(state)

    def _store_current(self):
        """Widgets -> draft"""
        draft = self._current
        if draft is None or not draft.dirty:
            return
        p = draft.parameters
        p.do_buffer = self.buffer_group.isChecked()
        p.buffer_units = self.buffer_distance.value()
        p.buffer_segments = self.buffer_segments.value()
        p.polygon_mask_method = self.polygon_method.currentIndex()
        p.line_mask_method = self.line_method.currentIndex()
        p.do_atlas_interaction = self.atlas_check.isChecked()
        p.do_simplify = self.simplify_group.isChecked()
        p.simplify_tolerance = self.simplify_tolerance.value()
        p.do_save_as = self.save_group.isChecked()
        p.file_path = self.file_widget.filePath().strip() or None
        draft.limited = {
            item.data(ID_ROLE)
            for item in map(self.layer_list.item, range(self.layer_list.count()))
            if item.checkState() == Qt.CheckState.Checked
        }

    def _update_area(self, draft):
        self.area_label.setText(
            self.tr("Polygons: {}").format(len(draft.geometries))
            + " – "
            + draft.crs.userFriendlyIdentifier()
        )

    def _on_edited(self, *_):
        if not self._loading and self._current is not None:
            self._current.dirty = True
            self._update_item(self._current)

    def _on_name_edited(self, text):
        if text.strip():
            self._current.name = text.strip()
        self._on_edited()

    def _on_style_edited(self):
        if self._current is not None:
            self._current.style_dirty = True
            self._on_edited()

    # -- selection of the map

    def _selection(self):
        layer = self.iface.activeLayer()
        # a mask cannot be made from itself
        if layer is not None and self.manager.mask(layer.id()):
            return None, []
        return selected_polygons(layer)

    def _update_selection(self, *_):
        layer = self.iface.activeLayer()
        count = 0
        # do not read the features here, the selection may be huge
        if layer is not None and not self.manager.mask(layer.id()):
            count = selected_polygon_count(layer)
        self.replace_button.setText(
            self.tr("Replace with the selection ({})").format(count)
        )
        for widget in (self.replace_button, self.extend_button):
            widget.setEnabled(count > 0)
        # without any selection, the whole layer can be used
        self.add_button.setEnabled(self.manager.can_mask(layer))
        self.selection_label.setText(
            self.tr("Selection of the layer “{}”").format(layer.name())
            if count
            else self.tr("Select polygons on the map to change the mask area.")
        )

    def _use_selection(self, extend):
        draft = self._current
        crs, geometries = self._selection()
        if draft is None or not geometries:
            return
        try:
            geometries = transform_geometries(geometries, crs, draft.crs)
        except MaskError as e:
            self._show_error(str(e))
            return
        draft.geometries = (draft.geometries if extend else []) + geometries
        draft.area_dirty = True
        self._update_area(draft)
        self._on_edited()

    # -- defaults

    def _save_defaults(self, *_):
        self._store_current()
        self._current.parameters.save_as_user_defaults(
            style_tools.style_to_string(self._current.style_layer)
        )
        self.message_bar.pushMessage(
            self.tr("These options will be used for the next masks."),
            Qgis.MessageLevel.Success,
            4,
        )

    def _load_defaults(self, *_):
        """Change the options of the current mask, but not its area nor its file"""
        self._store_current()
        draft = self._current
        parameters = MaskParameters.user_defaults()
        for key in ("orig_geometry", "do_save_as", "file_path", "file_format"):
            setattr(parameters, key, getattr(draft.parameters, key))
        draft.parameters = parameters
        style_tools.set_default_style(draft.style_layer)
        draft.dirty = draft.style_dirty = True
        self._show_draft(draft)
        self._update_item(draft)

    def _clear_defaults(self, *_):
        MaskParameters.clear_user_defaults()
        self.message_bar.pushMessage(
            self.tr("The next masks will use the options of the plugin."),
            Qgis.MessageLevel.Success,
            4,
        )

    # -- validation

    def _show_error(self, message):
        self.message_bar.pushMessage(message, Qgis.MessageLevel.Warning, 8)

    def _check_files(self, draft):
        """Ask before replacing a file. Return False to give up."""
        p = draft.parameters
        if not p.do_save_as:
            return True
        if not p.file_path:
            raise MaskError(self.tr("Choose a file where to save the mask."))
        if not os.path.splitext(p.file_path)[1]:
            p.file_path += ".gpkg"
        if draft.mask and p.same_storage(draft.mask.parameters):
            return True
        if not layer_io.replaces_file(p.file_path):
            return True
        answer = QMessageBox.question(
            self,
            self.tr("Replace file"),
            self.tr("{} already exists. Do you want to replace it?").format(
                p.file_path
            ),
        )
        return answer == QMessageBox.StandardButton.Yes

    def _check_simplification(self, draft):
        """The exact test needs the real geometries of the labeled layers"""
        if draft.parameters.polygon_mask_method != POLYGON_EXACT:
            return
        none = QgsVectorSimplifyMethod.SimplifyHint.NoSimplification
        layers = []
        for layer_id in draft.limited:
            layer = QgsProject.instance().mapLayer(layer_id)
            if (
                isinstance(layer, QgsVectorLayer)
                and layer.geometryType() == Qgis.GeometryType.Polygon
                and layer.simplifyMethod().simplifyHints() != none
            ):
                layers.append(layer)
        if not layers:
            return
        answer = QMessageBox.question(
            self,
            self.tr("Rendering simplification"),
            self.tr(
                "The exact label filter needs the real geometries, but these layers "
                "are simplified when they are drawn:\n\n{}\n\n"
                "Disable their simplification?"
            ).format("\n".join(layer.name() for layer in layers)),
        )
        if answer == QMessageBox.StandardButton.Yes:
            for layer in layers:
                method = layer.simplifyMethod()
                method.setSimplifyHints(none)
                layer.setSimplifyMethod(method)

    def apply(self, *_):
        """Apply the changes of all the masks. Return False if something failed."""
        self._store_current()
        row = max(self.list.currentRow(), 0)
        canvas = self.iface.mapCanvas()
        self._applying = True
        canvas.freeze(True)
        ok, moved = True, None
        try:
            self.manager.set_combine(self.combine.currentData())
            for layer_id in self.removed:
                if self.manager.mask(layer_id):
                    self.manager.remove(layer_id)
            self.removed = []
            for i, draft in enumerate(self.drafts):
                if not draft.dirty:
                    continue
                try:
                    if not self._check_files(draft):
                        ok, row = False, i
                        continue
                    self._check_simplification(draft)
                    self._apply_draft(draft)
                except MaskError as e:
                    ok, row = False, i
                    self._show_error(f"{draft.name}: {e}")
                    continue
                draft.dirty = False
                if draft.area_dirty:
                    moved = draft.mask
            # a new mask also filters labels that other drafts have to know about
            # what could not be applied stays pending
            self.drafts = [
                d if d.dirty else self._draft_of(d.mask) for d in self.drafts
            ]
            if moved is not None:
                show_mask(canvas, moved)
        finally:
            canvas.freeze(False)
            self._applying = False
            self._current = None
            self._fill_list(row)
            canvas.refresh()
        return ok

    def _apply_draft(self, draft):
        if draft.mask is None:
            draft.mask = self.manager.create(
                draft.name,
                draft.crs,
                draft.geometries,
                draft.parameters,
                draft.style_layer,
                draft.limited,
            )
            return
        self.manager.update(
            draft.mask,
            draft.parameters,
            draft.geometries if draft.area_dirty else None,
            draft.crs,
            draft.name,
        )
        if draft.style_dirty:
            layer = draft.mask.layer
            style_tools.copy_style(draft.style_layer, layer)
            layer.triggerRepaint()
            self.iface.layerTreeView().refreshLayerSymbology(layer.id())
        self.manager.set_limited_layers(draft.mask.layer_id, draft.limited)

    def accept(self):
        if self.apply():
            super().accept()

    def reject(self):
        self._current = None
        self.drafts = []
        self.removed = []
        super().reject()

    def hideEvent(self, event):
        QgsSettings().setValue("mask/windows/splitter", self.splitter.saveState())
        super().hideEvent(event)

    def cleanup(self):
        """The plugin is unloaded"""
        canvas = self.iface.mapCanvas()
        canvas.selectionChanged.disconnect(self._update_selection)
        canvas.currentLayerChanged.disconnect(self._update_selection)
        self.manager.masksChanged.disconnect(self._on_masks_changed)
        self.close()
        self.deleteLater()


def show_mask(canvas, mask):
    """Clear the selection, that hides the mask, and zoom to its area"""
    for layer in canvas.layers():
        if isinstance(layer, QgsVectorLayer) and layer.selectedFeatureCount():
            layer.removeSelection()
    extent = canvas.mapSettings().layerExtentToOutputExtent(
        mask.layer, mask.geometry.boundingBox()
    )
    if not extent.isEmpty():
        extent.scale(1.1)
        canvas.setExtent(extent)
