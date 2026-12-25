"""Creation and storage of the mask layers."""

import os
import re

from qgis.core import (
    QgsFeature,
    QgsFeatureRequest,
    QgsGeometry,
    QgsProject,
    QgsProviderRegistry,
    QgsVectorDataProvider,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsWkbTypes,
)

from .common import MaskError, translate

# formats that can hold several layers: never replace the whole file
MULTI_LAYER_DRIVERS = ("GPKG", "SQLite")

# custom property of the temporary mask layers: their own id, to recognize the copies
MASK_ID = "mask_manager/layer_id"


def polygons_only(geom):
    """Valid multipolygon made of the polygons of geom (null if there is none)"""
    geom = QgsGeometry(geom)
    if geom.isNull() or geom.isEmpty():
        return QgsGeometry()
    if QgsWkbTypes.isCurvedType(geom.wkbType()):
        geom = QgsGeometry(geom.constGet().segmentize())
    if not geom.isGeosValid():
        geom = geom.makeValid()
    if QgsWkbTypes.flatType(geom.wkbType()) == QgsWkbTypes.Type.GeometryCollection:
        geom.convertGeometryCollectionToSubclass(
            QgsWkbTypes.GeometryType.PolygonGeometry
        )
    if geom.isEmpty() or geom.type() != QgsWkbTypes.GeometryType.PolygonGeometry:
        return QgsGeometry()
    geom.get().dropZValue()
    geom.get().dropMValue()
    geom.convertToMultiType()
    return geom


def create_memory_layer(crs, name):
    layer = QgsVectorLayer("MultiPolygon", name, "memory")
    layer.setCrs(crs)  # works with custom CRS, unlike an authid in the URI
    return layer


def mark_as_saved(layer):
    """The plugin stores the mask in the project: QGIS does not have to warn that the
    content of this temporary layer will be lost"""
    if layer.providerType() == "memory":
        layer.setCustomProperty("skipMemoryLayersCheck", 1)
        layer.setCustomProperty(MASK_ID, layer.id())
    else:
        layer.removeCustomProperty("skipMemoryLayersCheck")
        layer.removeCustomProperty(MASK_ID)


def unmark_copy(layer):
    """The copy of a mask layer is an ordinary temporary layer: QGIS has to warn"""
    if layer and layer.customProperty(MASK_ID, layer.id()) != layer.id():
        layer.removeCustomProperty("skipMemoryLayersCheck")
        layer.removeCustomProperty(MASK_ID)


def set_layer_geometry(layer, geom):
    """Make of geom the only feature of the layer"""
    provider = layer.dataProvider()
    request = QgsFeatureRequest().setFlags(QgsFeatureRequest.Flag.NoGeometry)
    ids = [f.id() for f in provider.getFeatures(request)]

    ok = False
    if len(ids) == 1 and (
        provider.capabilities() & QgsVectorDataProvider.Capability.ChangeGeometries
    ):
        ok = provider.changeGeometryValues({ids[0]: geom})
    else:
        if ids:
            provider.deleteFeatures(ids)
        feature = QgsFeature(layer.fields())
        feature.setGeometry(geom)
        ok = provider.addFeatures([feature])[0]
    layer.updateExtents()
    if not ok:
        raise MaskError(
            translate("Mask", "Cannot write the mask to its layer: {}").format(
                provider.error().summary() or layer.source()
            )
        )


def driver_for_path(path):
    driver = QgsVectorFileWriter.driverForExtension(os.path.splitext(path)[1])
    if not driver:
        raise MaskError(
            translate("Mask", "Unknown file format: {}").format(os.path.basename(path))
        )
    return driver


def replaces_file(path):
    """Whether saving to this path replaces an existing file"""
    return os.path.exists(path) and driver_for_path(path) not in MULTI_LAYER_DRIVERS


def _free_layer_name(path, name):
    """A layer name that is not used in the file, to never overwrite user data"""
    base = re.sub(r"\W+", "_", name).strip("_") or "mask"
    if not os.path.exists(path):
        return base
    sublayers = (
        QgsProviderRegistry.instance().providerMetadata("ogr").querySublayers(path)
    )
    used = {s.name().lower() for s in sublayers}
    candidate, i = base, 2
    while candidate.lower() in used:
        candidate, i = f"{base}_{i}", i + 1
    return candidate


def write_mask_file(path, name, crs, geom):
    """Write the mask in a file, return (uri, driver name)"""
    driver = driver_for_path(path)
    layer = create_memory_layer(crs, name)
    set_layer_geometry(layer, geom)

    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = driver
    uri = path
    if driver in MULTI_LAYER_DRIVERS:
        options.layerName = _free_layer_name(path, name)
        uri = f"{path}|layername={options.layerName}"
        if os.path.exists(path):
            options.actionOnExistingFile = (
                QgsVectorFileWriter.ActionOnExistingFile.CreateOrOverwriteLayer
            )

    error, message = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path, QgsProject.instance().transformContext(), options
    )[:2]
    if error != QgsVectorFileWriter.WriterError.NoError:
        raise MaskError(translate("Mask", "Cannot save the mask: {}").format(message))

    check = QgsVectorLayer(uri, name, "ogr")
    if not check.isValid() or not check.isSpatial():
        raise MaskError(
            translate(
                "Mask",
                "The saved mask cannot be read. Check file name, format and extension.",
            )
        )
    return uri, driver
