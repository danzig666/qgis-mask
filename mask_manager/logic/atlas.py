"""Masks that follow the current feature of the layout atlases."""

from functools import partial

from qgis.core import QgsGeometry, QgsPrintLayout, QgsProject
from qgis.PyQt.QtCore import QObject

from .common import MaskError, log


class AtlasController(QObject):
    def __init__(self, iface, manager):
        super().__init__()
        self.iface = iface
        self.manager = manager
        self._connections = {}  # layout name -> [(signal, slot)]
        self._shown = {}  # mask layer id -> (geometry, crs) of the atlas feature
        self._before_export = None

    def connect_signals(self):
        layouts = QgsProject.instance().layoutManager()
        layouts.layoutAdded.connect(self._on_layout_added)
        layouts.layoutAboutToBeRemoved.connect(self._on_layout_removed)
        layouts.layoutRenamed.connect(self._on_layout_renamed)
        self.iface.layoutDesignerWillBeClosed.connect(self._on_designer_closed)
        for layout in layouts.printLayouts():
            self._on_layout_added(layout.name())

    def disconnect_signals(self):
        self.restore()
        layouts = QgsProject.instance().layoutManager()
        layouts.layoutAdded.disconnect(self._on_layout_added)
        layouts.layoutAboutToBeRemoved.disconnect(self._on_layout_removed)
        layouts.layoutRenamed.disconnect(self._on_layout_renamed)
        self.iface.layoutDesignerWillBeClosed.disconnect(self._on_designer_closed)
        for name in list(self._connections):
            self._on_layout_removed(name)

    def reset(self):
        """The project was closed"""
        self._shown = {}
        self._before_export = None

    def _on_layout_added(self, name):
        layout = QgsProject.instance().layoutManager().layoutByName(name)
        if not isinstance(layout, QgsPrintLayout) or name in self._connections:
            return  # reports have no atlas
        atlas = layout.atlas()
        # featureChanged is emitted once by feature, before the maps are drawn
        connections = [
            (atlas.featureChanged, partial(self._on_feature_changed, atlas)),
            (atlas.renderBegun, self._on_render_begun),
            (atlas.renderEnded, self._on_render_ended),
            (atlas.toggled, self._on_toggled),
        ]
        for signal, slot in connections:
            signal.connect(slot)
        self._connections[name] = connections

    def _on_layout_removed(self, name):
        for signal, slot in self._connections.pop(name, []):
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass  # layout already deleted

    def _on_layout_renamed(self, layout, new_name):
        for name in list(self._connections):
            if QgsProject.instance().layoutManager().layoutByName(name) is None:
                self._connections[new_name] = self._connections.pop(name)

    def _on_feature_changed(self, atlas, feature):
        coverage = atlas.coverageLayer()
        if not atlas.enabled() or coverage is None or not feature.hasGeometry():
            return
        geometry = QgsGeometry(feature.geometry())
        for mask in self.manager.masks():
            if mask.parameters.do_atlas_interaction and mask.layer is not None:
                self._show(mask, geometry, coverage.crs())

    def _show(self, mask, geometry, crs):
        try:
            self.manager.show_temporarily(mask, [geometry], crs)
            self._shown[mask.layer_id] = (geometry, crs)
        except MaskError as e:
            # for example points without any buffer: keep the mask as it is
            log(f"Atlas - {e}")

    def _on_render_begun(self):
        # an export may start while a feature is previewed
        self._before_export = dict(self._shown)

    def _on_render_ended(self):
        previewed, self._before_export = self._before_export or {}, None
        for layer_id in list(self._shown):
            mask = self.manager.mask(layer_id)
            if mask is not None and layer_id in previewed:
                self._show(mask, *previewed[layer_id])
            else:
                self._restore_mask(layer_id)

    def _on_toggled(self, enabled):
        if not enabled:
            self.restore()

    def _on_designer_closed(self, _designer):
        self.restore()

    def _restore_mask(self, layer_id):
        self._shown.pop(layer_id, None)
        mask = self.manager.mask(layer_id)
        if mask is not None and mask.layer is not None:
            try:
                self.manager.restore(mask)
            except MaskError as e:
                log(e)

    def restore(self):
        """Show again the real area of the masks"""
        for layer_id in list(self._shown):
            self._restore_mask(layer_id)
