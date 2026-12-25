"""Evaluation of in_mask() and of the mask geometries used in expressions.

Expressions are evaluated once per feature, from the rendering threads. So everything
that belongs to the GUI thread (project, layer tree, canvas) is copied in an immutable
Snapshot by the MaskManager, and the costly objects (prepared geometries, coordinate
transforms) are built once.
"""

import itertools
import threading

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsGeometry,
    QgsMapToPixelSimplifier,
    QgsWkbTypes,
)

from .common import log

POLYGON_EXACT, POLYGON_CENTROID, POLYGON_POINT_ON_SURFACE = range(3)
LINE_INTERSECTS, LINE_WITHIN = range(2)

COMBINE_ANY, COMBINE_ALL = "any", "all"


def _simplify(geom, tolerance):
    if tolerance <= 0:
        return geom
    simplifier = QgsMapToPixelSimplifier(
        QgsMapToPixelSimplifier.SimplifyFlag.SimplifyGeometry, tolerance
    )
    result = simplifier.simplify(geom)
    if not result.isGeosValid():
        result = result.makeValid()
    # a small mask may collapse when zoomed out
    return geom if result.isNull() or result.isEmpty() else result


class MaskState:
    """Read-only copy of a mask"""

    def __init__(self, layer_id, geometry, crs, parameters, visible, tolerance):
        self.layer_id = layer_id
        self.crs = crs
        self.visible = visible
        self.polygon_method = parameters.polygon_mask_method
        self.line_method = parameters.line_mask_method
        self.full_geometry = geometry
        self.tolerance = tolerance if parameters.do_simplify else 0
        self._simplified = None
        self._engines = {}

    @property
    def geometry(self):
        if self._simplified is None:
            self._simplified = _simplify(self.full_geometry, self.tolerance)
        return self._simplified

    def _engine(self, exact):
        # One prepared geometry per thread: GEOS builds its indexes lazily, sharing
        # them between threads is not safe.
        key = (threading.get_ident(), exact)
        entry = self._engines.get(key)
        if entry is None:
            geom = QgsGeometry(self.full_geometry if exact else self.geometry)
            engine = QgsGeometry.createGeometryEngine(geom.constGet())
            engine.prepareGeometry()
            # the engine needs the geometry to stay alive
            entry = self._engines[key] = (engine, geom, geom.boundingBox())
        return entry

    def contains_feature(self, geom):
        kind = geom.type()
        polygon = kind == QgsWkbTypes.GeometryType.PolygonGeometry
        exact = polygon and self.polygon_method == POLYGON_EXACT
        engine, _, bbox = self._engine(exact)
        if not bbox.intersects(geom.boundingBox()):
            return False

        if polygon:
            if exact:
                if not geom.isGeosValid():
                    geom = geom.makeValid()
                shape = geom.constGet()
                # sharing only a border is not being inside
                return engine.intersects(shape) and not engine.touches(shape)
            if self.polygon_method == POLYGON_CENTROID:
                point = geom.centroid()
            else:
                point = geom.pointOnSurface()
                if point.isNull():
                    point = geom.makeValid().pointOnSurface()
            return not point.isNull() and engine.contains(point.constGet())

        if (
            kind == QgsWkbTypes.GeometryType.LineGeometry
            and self.line_method == LINE_WITHIN
        ):
            return engine.contains(geom.constGet())
        return engine.intersects(geom.constGet())


class Snapshot:
    _serials = itertools.count()

    def __init__(self, states=(), combine=COMBINE_ANY, transform_context=None):
        self.states = {s.layer_id: s for s in states}
        self.combine = combine
        self._transform_context = transform_context
        self._transforms = {}
        self._known_srids = {}
        self._combined = {}
        self._visibility_key = f"_mask_visible_{next(self._serials)}"

    def _active(self, context, ids):
        """The masks to take into account: the ones of the rendered map if it is
        known (layout with a locked theme...), else the ones checked in the tree"""
        visible = None
        if context is not None:
            if context.hasCachedValue(self._visibility_key):
                visible = context.cachedValue(self._visibility_key)
            else:
                map_layers = context.variable("map_layer_ids")
                if map_layers is None:
                    visible = [i for i, s in self.states.items() if s.visible]
                else:
                    visible = [i for i in self.states if i in map_layers]
                context.setCachedValue(self._visibility_key, visible)
        if visible is None:
            visible = [i for i, s in self.states.items() if s.visible]
        return [self.states[i] for i in visible if not ids or i in ids]

    def _transform(self, source, crs):
        """source: EPSG code or authid"""
        key = (source, crs.authid() or crs.toWkt())
        if key not in self._transforms:
            if isinstance(source, int):
                source_crs = QgsCoordinateReferenceSystem.fromEpsgId(source)
            else:
                source_crs = QgsCoordinateReferenceSystem(source)
            transform = QgsCoordinateTransform(source_crs, crs, self._transform_context)
            usable = transform.isValid() and not transform.isShortCircuited()
            self._transforms[key] = transform if usable else None
        return self._transforms[key]

    def _is_known(self, srid):
        """False for the numbers that QGIS gives to CRS without any EPSG code"""
        if srid not in self._known_srids:
            crs = QgsCoordinateReferenceSystem.fromEpsgId(srid)
            self._known_srids[srid] = crs.isValid()
        return self._known_srids[srid]

    def in_mask(self, context, srid, ids=()):
        states = self._active(context, ids)
        if not states:
            return True  # no visible mask, nothing to filter

        geom = context.feature().geometry()
        if geom.isNull() or geom.isEmpty():
            return False

        # 0: "the CRS of the layer", which the map rendering gives us
        source = int(srid or 0)
        if not source or not self._is_known(source):
            source = context.variable("layer_crs") or source
        results = (self._test(state, geom, source) for state in states)
        return all(results) if self.combine == COMBINE_ALL else any(results)

    def _test(self, state, geom, source):
        transform = self._transform(source, state.crs) if source else None
        if transform is not None:
            geom = QgsGeometry(geom)
            try:
                geom.transform(transform)
            except Exception:
                return False  # outside of the validity area of the mask CRS
        return state.contains_feature(geom)

    def mask_geometry(self, context, ids=()):
        """Combined geometry of the visible masks, in the CRS of the first one"""
        states = self._active(context, ids)
        if not states:
            # nothing is visible: still return a geometry, as it always did
            states = [s for i, s in self.states.items() if not ids or i in ids]
        if not states:
            return QgsGeometry()
        if len(states) == 1:
            return QgsGeometry(states[0].geometry)

        key = tuple(s.layer_id for s in states)
        if key not in self._combined:
            self._combined[key] = self._combine_geometries(states)
        return QgsGeometry(self._combined[key])

    def _combine_geometries(self, states):
        crs = states[0].crs
        geoms = []
        for state in states:
            geom = QgsGeometry(state.geometry)
            transform = QgsCoordinateTransform(state.crs, crs, self._transform_context)
            if not transform.isShortCircuited():
                try:
                    geom.transform(transform)
                except Exception as e:
                    log(f"mask_geometry - {e}")
                    continue
            geoms.append(geom)
        if self.combine == COMBINE_ALL:
            result = geoms[0]
            for geom in geoms[1:]:
                result = result.intersection(geom)
            return result
        return QgsGeometry.unaryUnion(geoms)
