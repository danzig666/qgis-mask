"""The masks of the current project.

A mask is identified by the id of its layer, and only by it: the layer can be renamed,
and any layer may be called "Mask".
"""

import base64
import json

from qgis.core import (
    QgsCoordinateTransform,
    QgsFeatureRequest,
    QgsGeometry,
    QgsLayerTreeLayer,
    QgsProject,
    QgsUnitTypes,
    QgsVectorLayer,
    QgsWkbTypes,
)
from qgis.PyQt.QtCore import QObject, QTimer, pyqtSignal

from . import layer_io, mask_filter, style_tools
from .common import MaskError, log, translate
from .evaluator import COMBINE_ALL, COMBINE_ANY, MaskState, Snapshot
from .mask_parameters import MaskParameters

SCOPE = "Mask"


class Mask:
    """A mask of the project"""

    def __init__(self, layer_id, parameters):
        self.layer_id = layer_id
        self.parameters = parameters
        # geometry currently displayed (after union and buffer, or the atlas one)
        self.geometry = QgsGeometry()

    @property
    def layer(self):
        return QgsProject.instance().mapLayer(self.layer_id)


def compute_geometry(geometries, parameters):
    """Union and buffer of the source polygons"""
    geoms = [layer_io.polygons_only(g) for g in geometries]
    geoms = [g for g in geoms if not g.isNull()]
    # a buffer is also a way to make a mask from points and lines (atlas)
    if parameters.do_buffer and not geoms:
        geoms = [QgsGeometry(g) for g in geometries if not g.isNull()]
    if not geoms:
        raise MaskError(translate("Mask", "The mask needs at least one polygon."))

    geom = geoms[0] if len(geoms) == 1 else QgsGeometry.unaryUnion(geoms)
    if parameters.do_buffer:
        geom = geom.buffer(parameters.buffer_units, parameters.buffer_segments)
    geom = layer_io.polygons_only(geom)
    if geom.isNull() or geom.isEmpty():
        raise MaskError(
            translate(
                "Mask",
                "The resulting mask is empty. Check the polygons and the buffer.",
            )
        )
    return geom


def transform_geometries(geometries, source_crs, dest_crs):
    geometries = [QgsGeometry(g) for g in geometries]
    if source_crs.isValid() and dest_crs.isValid() and source_crs != dest_crs:
        transform = QgsCoordinateTransform(source_crs, dest_crs, QgsProject.instance())
        try:
            for geom in geometries:
                geom.transform(transform)
        except Exception as e:
            raise MaskError(
                translate("Mask", "Cannot transform the polygons to {}: {}").format(
                    dest_crs.authid(), e
                )
            )
    return geometries


def is_polygon_layer(layer):
    return (
        isinstance(layer, QgsVectorLayer)
        and layer.isValid()
        and layer.geometryType() == QgsWkbTypes.GeometryType.PolygonGeometry
    )


def selected_polygon_count(layer):
    return layer.selectedFeatureCount() if is_polygon_layer(layer) else 0


def selected_polygons(layer):
    """(crs, geometries) of the selected polygons of a layer"""
    if not selected_polygon_count(layer):
        return None, []
    return _polygons(layer, layer.getSelectedFeatures(_geometry_only()))


def all_polygons(layer):
    """(crs, geometries) of all the polygons of a layer"""
    return _polygons(layer, layer.getFeatures(_geometry_only()))


def _geometry_only():
    return QgsFeatureRequest().setNoAttributes()


def _polygons(layer, features):
    geoms = [QgsGeometry(f.geometry()) for f in features]
    return layer.crs(), [g for g in geoms if not g.isNull()]


class MaskManager(QObject):
    # a mask was added, removed or modified
    masksChanged = pyqtSignal()

    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        self.project = QgsProject.instance()
        self.combine = COMBINE_ANY
        self.snapshot = Snapshot()
        self._masks = []
        # (layer id, parameters) of the masks whose layer cannot be read for now
        self._unavailable = []
        # ids of all the masks in the order of the project
        self._saved_order = []
        self._closing_project = False

    # -- signals of QGIS

    def _connections(self):
        root = self.project.layerTreeRoot()
        return (
            (self.project.layerWasAdded, self._on_layer_was_added),
            (self.project.layerWillBeRemoved, self._on_layer_will_be_removed),
            (self.project.aboutToBeCleared, self._on_about_to_be_cleared),
            (self.project.cleared, self._on_cleared),
            (self.project.transformContextChanged, self.update_snapshot),
            (root.visibilityChanged, self._on_visibility_changed),
            (self.canvas.scaleChanged, self._on_scale_changed),
            (self.canvas.destinationCrsChanged, self.update_snapshot),
        )

    def connect_signals(self):
        for signal, slot in self._connections():
            signal.connect(slot)

    def disconnect_signals(self):
        for signal, slot in self._connections():
            try:
                signal.disconnect(slot)
            except (TypeError, RuntimeError):
                pass

    def _on_about_to_be_cleared(self):
        # The layers are going to be removed with the project: nothing to clean up
        self._closing_project = True
        self._masks = []
        self._unavailable = []
        self.combine = COMBINE_ANY
        self.update_snapshot()

    def _on_cleared(self):
        self._closing_project = False
        self.masksChanged.emit()

    def _on_layer_was_added(self, layer):
        layer_id = layer.id()
        # "Duplicate Layer" copies the custom properties after it has added the layer
        QTimer.singleShot(
            0, lambda: layer_io.unmark_copy(self.project.mapLayer(layer_id))
        )

    def _on_layer_will_be_removed(self, layer_id):
        mask = self.mask(layer_id)
        if self._closing_project:
            return
        if any(i == layer_id for i, _ in self._unavailable):
            self._unavailable = [u for u in self._unavailable if u[0] != layer_id]
            self.save()
        if mask is None:
            return
        self._masks.remove(mask)
        self.set_limited_layers(layer_id, [])
        self._changed()

    def _on_visibility_changed(self, _node):
        if self._masks:
            visible = {m.layer_id: self._is_visible(m) for m in self._masks}
            states = self.snapshot.states
            if any(
                i not in states or states[i].visible != v for i, v in visible.items()
            ):
                self.update_snapshot()
                self._repaint_limited_layers()

    def _on_scale_changed(self, _scale):
        if any(m.parameters.do_simplify for m in self._masks):
            self.update_snapshot()

    # -- access

    def can_mask(self, layer):
        """Whether a mask can be made from the polygons of this layer"""
        return (
            is_polygon_layer(layer)
            # -1 if the number of features is unknown
            and layer.featureCount() != 0
            # a mask cannot be made from itself
            and self.mask(layer.id()) is None
        )

    def masks(self):
        return list(self._masks)

    def mask(self, layer_id):
        return next((m for m in self._masks if m.layer_id == layer_id), None)

    def limited_layers(self, layer_id):
        """Ids of the layers whose labels are filtered by this mask"""
        result = set()
        for other_id, layer in self.project.mapLayers().items():
            ids = mask_filter.filter_ids(layer)
            if ids is not None and (not ids or layer_id in ids):
                result.add(other_id)
        return result

    def labeled_layers(self):
        """The layers whose labels can be filtered"""
        layers = self.project.mapLayers().values()
        layers = [
            layer
            for layer in layers
            if self.mask(layer.id()) is None and mask_filter.can_filter(layer)
        ]
        return sorted(layers, key=lambda layer: layer.name().lower())

    def set_limited_layers(self, layer_id, limited):
        """Filter the labels of these layers, and only them, with the mask"""
        known = [m.layer_id for m in self._masks]
        for other_id, layer in self.project.mapLayers().items():
            current = mask_filter.filter_ids(layer)
            # a filter without any id, written by a previous version: all the masks
            ids = list(current) if current else []
            if current == []:
                ids = [i for i in known if i != layer_id]
                if other_id in limited and layer_id in known:
                    ids = known
            elif other_id in limited and layer_id not in ids:
                ids.append(layer_id)
            elif other_id not in limited and layer_id in ids:
                ids.remove(layer_id)
            if ids != (current or []) or (current == [] and not ids):
                mask_filter.set_filter_ids(layer, ids)

    # -- modifications

    def create(self, name, crs, geometries, parameters, style_from=None, limited=None):
        """Create a mask and return it.

        style_from: layer to copy the style from, None for the default style
        limited: ids of the layers to filter, None for all the labeled layers
        """
        parameters = parameters.copy()
        parameters.orig_geometry = [QgsGeometry(g) for g in geometries]
        geometry = compute_geometry(geometries, parameters)

        if parameters.do_save_as:
            uri, driver = layer_io.write_mask_file(
                parameters.file_path, name, crs, geometry
            )
            parameters.file_format = driver
            layer = QgsVectorLayer(uri, name, "ogr")
            if not layer.crs().isValid():
                layer.setCrs(crs)
        else:
            layer = layer_io.create_memory_layer(crs, name)
            layer_io.set_layer_geometry(layer, geometry)

        if style_from is not None:
            style_tools.copy_style(style_from, layer)
        else:
            style_tools.set_default_style(layer)

        layer_io.mark_as_saved(layer)
        mask = Mask(layer.id(), parameters)
        mask.geometry = geometry
        if limited is None:
            limited = {other.id() for other in self.labeled_layers()}
        self._masks.append(mask)
        # masks are drawn above the other layers
        self.project.addMapLayer(layer, False)
        self.project.layerTreeRoot().insertChildNode(0, QgsLayerTreeLayer(layer))
        self.set_limited_layers(mask.layer_id, limited)
        self._changed()
        return mask

    def update(self, mask, parameters=None, geometries=None, crs=None, name=None):
        """Modify a mask, whose layer and layer id are always kept (map themes,
        layouts and expressions may refer to it)"""
        layer = mask.layer
        parameters = (parameters or mask.parameters).copy()
        if geometries is None:
            parameters.orig_geometry = list(mask.parameters.orig_geometry)
        else:
            parameters.orig_geometry = transform_geometries(
                geometries, crs or layer.crs(), layer.crs()
            )
        geometry = compute_geometry(parameters.orig_geometry, parameters)

        if name:
            layer.setName(name)
        if parameters.same_storage(mask.parameters):
            parameters.file_format = mask.parameters.file_format
            layer_io.set_layer_geometry(layer, geometry)
        else:
            self._change_storage(layer, parameters, geometry)

        mask.parameters = parameters
        mask.geometry = geometry
        layer.triggerRepaint()
        self._changed()

    def _change_storage(self, layer, parameters, geometry):
        crs, name = layer.crs(), layer.name()
        if parameters.do_save_as:
            uri, driver = layer_io.write_mask_file(
                parameters.file_path, name, crs, geometry
            )
            parameters.file_format = driver
            layer.setDataSource(uri, name, "ogr", False)
            layer.setCrs(crs)
        else:
            layer.setDataSource("MultiPolygon", name, "memory", False)
            layer.setCrs(crs)
            layer_io.set_layer_geometry(layer, geometry)
        layer_io.mark_as_saved(layer)

    def remove(self, layer_id):
        # the rest is done by _on_layer_will_be_removed
        self.project.removeMapLayer(layer_id)

    def set_combine(self, combine):
        if combine != self.combine:
            self.combine = combine
            self._changed()

    def show_temporarily(self, mask, geometries, crs):
        """Show another area, without changing the mask (atlas). The map canvas is not
        repainted: it would be for each page of the atlas."""
        geometries = transform_geometries(geometries, crs, mask.layer.crs())
        geometry = compute_geometry(geometries, mask.parameters)
        layer_io.set_layer_geometry(mask.layer, geometry)
        mask.geometry = geometry
        self.update_snapshot()

    def restore(self, mask):
        """End of show_temporarily"""
        mask.geometry = compute_geometry(mask.parameters.orig_geometry, mask.parameters)
        layer_io.set_layer_geometry(mask.layer, mask.geometry)
        mask.layer.triggerRepaint()
        self.update_snapshot()
        self._repaint_limited_layers()

    # -- state used by the expressions

    def _is_visible(self, mask):
        node = self.project.layerTreeRoot().findLayer(mask.layer_id)
        return node is None or node.isVisible()

    def _map_unit_per_pixel(self, crs):
        settings = self.canvas.mapSettings()
        # the canvas and the mask may use different units (degrees and meters)
        factor = QgsUnitTypes.fromUnitToUnitFactor(
            settings.destinationCrs().mapUnits(), crs.mapUnits()
        )
        return settings.mapUnitsPerPixel() * factor

    def update_snapshot(self, *_):
        states = []
        for mask in self._masks:
            layer = mask.layer
            if layer is None or mask.geometry.isNull():
                continue
            states.append(
                MaskState(
                    mask.layer_id,
                    QgsGeometry(mask.geometry),
                    layer.crs(),
                    mask.parameters,
                    self._is_visible(mask),
                    mask.parameters.simplify_tolerance
                    * self._map_unit_per_pixel(layer.crs()),
                )
            )
        self.snapshot = Snapshot(states, self.combine, self.project.transformContext())

    def _repaint_limited_layers(self):
        for layer in self.project.mapLayers().values():
            if mask_filter.filter_ids(layer) is not None:
                layer.triggerRepaint()

    def _changed(self):
        self.update_snapshot()
        self.save()
        self._repaint_limited_layers()
        self.masksChanged.emit()

    # -- storage in the project

    def save(self):
        if not self._masks and not self._unavailable:
            self.project.removeEntry(SCOPE, "")
            return
        masks = [(m.layer_id, m.parameters) for m in self._masks] + self._unavailable
        # the unavailable masks keep their place, the new masks come last
        order = {i: n for n, i in enumerate(self._saved_order)}
        masks.sort(key=lambda m: order.get(m[0], len(order)))
        payload = {
            "version": MaskParameters.SERIAL_VERSION,
            "combine": self.combine,
            "masks": [
                {"layer_id": i, "parameters": p.to_dict() if p else None}
                for i, p in masks
            ],
        }
        data = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        self.project.writeEntry(SCOPE, "masks", data)
        # entries of the versions <= 1.13, limited to one mask
        self.project.removeEntry(SCOPE, "layer_id")
        self.project.removeEntry(SCOPE, "parameters")

    def _read_entries(self):
        """List of (layer id, parameters or None if they cannot be read)"""
        data, _ = self.project.readEntry(SCOPE, "masks", "")
        if data:
            payload = json.loads(base64.b64decode(data))
            if payload.get("combine") in (COMBINE_ANY, COMBINE_ALL):
                self.combine = payload["combine"]
            entries = [(m["layer_id"], m["parameters"]) for m in payload["masks"]]
        else:
            # project made with a version <= 1.13
            layer_id, _ = self.project.readEntry(SCOPE, "layer_id", "")
            if not layer_id:
                return []
            data, _ = self.project.readEntry(SCOPE, "parameters", "")
            try:
                entries = [(layer_id, json.loads(base64.b64decode(data)))]
            except ValueError:  # pickled by a version < 1.13
                entries = [(layer_id, None)]

        result = []
        for layer_id, payload in entries:
            try:
                result.append((layer_id, MaskParameters.from_dict(payload)))
            except Exception as e:
                log(f"Cannot read the parameters of the mask {layer_id} - {e}")
                result.append((layer_id, None))
        return result

    def load(self):
        """Read the masks of the project. Return the names of the ones whose options
        were lost."""
        self._masks = []
        self._unavailable = []
        self._closing_project = False
        self.combine = COMBINE_ANY
        incomplete = []
        try:
            entries = self._read_entries()
        except Exception as e:
            log(f"Cannot read the masks of the project - {e}")
            entries = []

        self._saved_order = [layer_id for layer_id, _ in entries]
        for layer_id, parameters in entries:
            layer = self.project.mapLayer(layer_id)
            if not isinstance(layer, QgsVectorLayer) or not layer.isValid():
                log(f"The layer of the mask {layer_id} is not available")
                if layer is not None:
                    self._unavailable.append((layer_id, parameters))
                continue
            in_layer = [QgsGeometry(f.geometry()) for f in layer.getFeatures()]
            if parameters is None:
                incomplete.append(layer.name())
                parameters = MaskParameters()
                if layer.providerType() != "memory":
                    parameters.do_save_as = True
                    parameters.file_path = layer.source().split("|")[0]
            if not parameters.orig_geometry:
                # the buffer is already applied in the layer
                parameters.orig_geometry = in_layer
                parameters.do_buffer = False

            layer_io.mark_as_saved(layer)
            mask = Mask(layer_id, parameters)
            try:
                mask.geometry = compute_geometry(parameters.orig_geometry, parameters)
                # memory layers are saved without their features
                if layer.providerType() == "memory" or not in_layer:
                    layer_io.set_layer_geometry(layer, mask.geometry)
            except MaskError as e:
                log(f"{layer.name()} - {e}")
            self._masks.append(mask)

        self.update_snapshot()
        if self._masks:
            self.canvas.refresh()
        self.masksChanged.emit()
        return incomplete
