"""Tests of the plugin. To run with the Python of QGIS, for instance:

python-qgis.bat tests/test_mask.py
"""

import base64
import faulthandler
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

faulthandler.enable()
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# never touch the profile of the user
os.environ["QGIS_CUSTOM_CONFIG_PATH"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).parent.parent))

from qgis.core import (  # noqa: E402
    Qgis,
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsExpression,
    QgsExpressionContext,
    QgsExpressionContextUtils,
    QgsFeature,
    QgsFeatureRequest,
    QgsFillSymbol,
    QgsGeometry,
    QgsLayoutExporter,
    QgsLayoutItemMap,
    QgsMapRendererParallelJob,
    QgsMapSettings,
    QgsPalLayerSettings,
    QgsPrintLayout,
    QgsProject,
    QgsProperty,
    QgsRectangle,
    QgsRuleBasedLabeling,
    QgsSettings,
    QgsStyle,
    QgsVectorFileWriter,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.gui import QgsLayerTreeView, QgsMapCanvas, QgsMessageBar  # noqa: E402
from qgis.PyQt.QtCore import (  # noqa: E402
    QCoreApplication,
    QObject,
    QRect,
    QRectF,
    QSize,
    Qt,
    pyqtSignal,
)
from qgis.PyQt.QtWidgets import QMainWindow, QMessageBox, QToolBar  # noqa: E402

QCoreApplication.setOrganizationName("mask-tests")
QCoreApplication.setApplicationName("mask-tests")
app = QgsApplication([], True)
app.initQgis()
# the tests check some messages
QgsSettings().setValue("locale/userLocale", "en")

from mask_manager import aeag_mask as plugin_module  # noqa: E402
from mask_manager import classFactory  # noqa: E402
from mask_manager.logic import layer_io, mask_filter, style_tools  # noqa: E402
from mask_manager.logic.common import MaskError  # noqa: E402
from mask_manager.logic.mask_parameters import MaskParameters  # noqa: E402
from mask_manager.ui.window_state import configuration_key, fit_rect  # noqa: E402

CRS = QgsCoordinateReferenceSystem("EPSG:3857")
WGS84 = QgsCoordinateReferenceSystem("EPSG:4326")
PROJECT = QgsProject.instance()


class Iface(QObject):
    projectRead = pyqtSignal()
    layoutDesignerWillBeClosed = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.window = QMainWindow()
        self.canvas = QgsMapCanvas(self.window)
        self.canvas.resize(400, 400)
        self.canvas.setDestinationCrs(CRS)
        self.toolbar = QToolBar(self.window)
        self.bar = QgsMessageBar(self.window)
        self.tree = QgsLayerTreeView(self.window)
        self.menu = []

    def mapCanvas(self):
        return self.canvas

    def mainWindow(self):
        return self.window

    def pluginToolBar(self):
        return self.toolbar

    def messageBar(self):
        return self.bar

    def layerTreeView(self):
        return self.tree

    def activeLayer(self):
        return self.canvas.currentLayer()

    def addPluginToMenu(self, _menu, action):
        self.menu.append(action)

    def removePluginMenu(self, _menu, action):
        self.menu.remove(action)


def square(x, y, size):
    return QgsGeometry.fromRect(QgsRectangle(x, y, x + size, y + size))


def make_layer(name, geometries, crs=CRS, kind="Polygon", labels=True):
    layer = QgsVectorLayer(f"{kind}?field=name:string", name, "memory")
    layer.setCrs(crs)
    features = []
    for i, geom in enumerate(geometries):
        feature = QgsFeature(layer.fields())
        feature.setAttributes([f"{name}{i}"])
        feature.setGeometry(geom)
        features.append(feature)
    layer.dataProvider().addFeatures(features)
    layer.updateExtents()
    if labels:
        settings = QgsPalLayerSettings()
        settings.fieldName = "name"
        layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
        layer.setLabelsEnabled(True)
    PROJECT.addMapLayer(layer)
    return layer


def show_expression(layer):
    settings = layer.labeling().settings()  # must outlive its properties
    prop = settings.dataDefinedProperties().property(mask_filter.SHOW)
    return prop.asExpression() if prop.isActive() else ""


class MaskTestCase(unittest.TestCase):
    def setUp(self):
        PROJECT.clear()
        PROJECT.setCrs(CRS)
        QgsSettings().remove("mask")
        self.iface = Iface()
        self.plugin = classFactory(self.iface)
        self.plugin.initGui()
        self.manager = self.plugin.manager
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        if self.plugin:
            self.plugin.unload()
        PROJECT.clear()

    def create(self, geom=None, name="Mask", crs=CRS, parameters=None, **kwargs):
        return self.manager.create(
            name,
            crs,
            [geom or square(0, 0, 100)],
            parameters or MaskParameters(),
            **kwargs,
        )

    def values(self, layer, expression, extra=None):
        """Values of the expression for each feature, as computed by the rendering"""
        context = QgsExpressionContext(
            QgsExpressionContextUtils.globalProjectLayerScopes(layer)
        )
        if extra:
            context.appendScope(extra)
        exp = QgsExpression(expression)
        self.assertTrue(exp.prepare(context), exp.parserErrorString())
        result = []
        for feature in layer.getFeatures():
            context.setFeature(feature)
            result.append(exp.evaluate(context))
            self.assertFalse(exp.hasEvalError(), exp.evalErrorString())
        return result


class TestFilterExpression(unittest.TestCase):
    def test_round_trip(self):
        for user in ("", '"a" > 1', '"a" = 1 OR "b" = 2', "x -- comment", "f(')')"):
            for ids in ([], ["Mask_1"], ["Mask_1", "Mask_2"]):
                text = mask_filter.build_filter(2154, ids, user)
                self.assertEqual(mask_filter.parse_filter(text), (ids, user))

    def test_legacy_and_foreign(self):
        self.assertEqual(mask_filter.parse_filter("in_mask(2154)"), ([], ""))
        for text in ("in_mask(1) OR a", "in_mask(1) AND (a) OR (b)", "a", ""):
            self.assertEqual(mask_filter.parse_filter(text), (None, text))


class TestManager(MaskTestCase):
    def test_masks_are_identified_by_layer_id(self):
        """Names do not matter: same name for two masks and for a normal layer"""
        other = make_layer("Mask", [square(0, 0, 10)])
        a, b = self.create(), self.create(square(500, 0, 10))
        self.assertNotEqual(a.layer_id, b.layer_id)
        self.assertEqual(self.manager.labeled_layers(), [other])
        a.layer.setName("something else")
        self.assertIs(self.manager.mask(a.layer_id), a)
        self.assertIsNone(self.manager.mask(other.id()))
        self.assertIn(f"'{a.layer_id}', '{b.layer_id}'", show_expression(other))

    def test_remove_one_mask_keeps_the_other(self):
        layer = make_layer("l", [square(0, 0, 10)])
        a, b = self.create(), self.create()
        self.manager.remove(a.layer_id)
        self.assertEqual(self.manager.masks(), [b])
        self.assertEqual(mask_filter.filter_ids(layer), [b.layer_id])
        PROJECT.removeMapLayer(b.layer_id)  # from the layer tree
        self.assertEqual(self.manager.masks(), [])
        self.assertEqual(show_expression(layer), "")
        self.assertEqual(PROJECT.readEntry("Mask", "masks", "")[0], "")

    def test_user_expression_is_kept(self):
        layer = make_layer("l", [square(0, 0, 10)])
        settings = QgsPalLayerSettings(layer.labeling().settings())
        properties = settings.dataDefinedProperties()
        properties.setProperty(
            mask_filter.SHOW, QgsProperty.fromExpression("\"name\" = 'l0'")
        )
        settings.setDataDefinedProperties(properties)
        layer.setLabeling(QgsVectorLayerSimpleLabeling(settings))
        mask = self.create()
        self.assertIn("in_mask", show_expression(layer))
        self.assertEqual(self.values(layer, show_expression(layer)), [1])
        # the filter must be recognized after the project is saved
        expression, ids = show_expression(layer), (layer.id(), mask.layer_id)
        for name in ("p.qgz", "p.qgs"):
            path = os.path.join(self.tmp, name)
            self.assertTrue(PROJECT.write(path))
            PROJECT.clear()
            self.assertTrue(PROJECT.read(path))
            self.iface.projectRead.emit()
            layer, mask = PROJECT.mapLayer(ids[0]), self.manager.mask(ids[1])
            self.assertEqual(show_expression(layer), expression)
        self.manager.remove(mask.layer_id)
        self.assertEqual(show_expression(layer), "\"name\" = 'l0'")

    def test_rule_based_labeling(self):
        layer = make_layer("l", [square(0, 0, 10)])
        root = QgsRuleBasedLabeling.Rule(None)
        parent = QgsRuleBasedLabeling.Rule(None)
        parent.appendChild(QgsRuleBasedLabeling.Rule(QgsPalLayerSettings()))
        root.appendChild(parent)
        root.appendChild(QgsRuleBasedLabeling.Rule(QgsPalLayerSettings()))
        layer.setLabeling(QgsRuleBasedLabeling(root))
        mask = self.create()

        def filtered():
            rules = layer.labeling().rootRule().descendants()
            settings = [r.settings() for r in rules if r.settings()]
            return [
                s.dataDefinedProperties().property(mask_filter.SHOW).isActive()
                for s in settings
            ]

        self.assertEqual(filtered(), [True, True])
        self.manager.remove(mask.layer_id)
        self.assertEqual(filtered(), [False, False])

    def test_save_and_reopen(self):
        layer = make_layer("l", [square(0, 0, 10)], labels=True)
        params = MaskParameters()
        params.do_buffer, params.buffer_units = True, 10
        a = self.create(parameters=params)
        b = self.create(square(500, 500, 10), name="B")
        self.manager.set_combine("all")
        area, ids = a.geometry.area(), [a.layer_id, b.layer_id]
        labeled_id = layer.id()
        path = os.path.join(self.tmp, "p.qgz")
        self.assertTrue(PROJECT.write(path))
        PROJECT.clear()
        self.assertEqual(self.manager.masks(), [])
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        masks = self.manager.masks()
        self.assertEqual([m.layer_id for m in masks], ids)
        self.assertEqual(self.manager.combine, "all")
        self.assertAlmostEqual(masks[0].geometry.area(), area, 3)
        self.assertTrue(masks[0].parameters.do_buffer)
        # memory layers are filled again
        self.assertEqual([m.layer.featureCount() for m in masks], [1, 1])
        self.assertEqual(mask_filter.filter_ids(PROJECT.mapLayer(labeled_id)), ids)

    def test_mask_with_missing_file_is_not_forgotten(self):
        """The file is on a drive that is not connected: the options are kept"""
        params = MaskParameters()
        params.do_buffer, params.buffer_units = True, 10
        params.do_save_as = True
        params.file_path = os.path.join(self.tmp, "mask.geojson")
        mask_id = self.create(parameters=params).layer_id
        path = os.path.join(self.tmp, "p.qgs")

        self.assertTrue(PROJECT.write(path))
        PROJECT.clear()
        os.rename(params.file_path, params.file_path + ".away")
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        self.assertIsNone(self.manager.mask(mask_id))
        other_id = self.create(name="Other").layer_id
        self.manager.remove(other_id)
        self.create(name="Other")
        PROJECT.write(path)
        # but it is forgotten when its layer is removed
        for layer_id in list(PROJECT.mapLayers()):
            PROJECT.removeMapLayer(layer_id)
        self.assertEqual(PROJECT.readEntry("Mask", "masks", "")[0], "")
        PROJECT.clear()
        os.rename(params.file_path + ".away", params.file_path)
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        mask = self.manager.mask(mask_id)
        self.assertIsNotNone(mask)
        self.assertEqual(mask.parameters.buffer_units, 10)
        self.assertEqual(mask.parameters.orig_geometry[0].area(), 10000)

    def test_unavailable_mask_keeps_its_place(self):
        params = MaskParameters()
        params.do_save_as = True
        params.file_path = os.path.join(self.tmp, "mask.geojson")
        ids = [
            self.create(name="A").layer_id,
            self.create(name="B", parameters=params).layer_id,
            self.create(name="C").layer_id,
        ]
        path = os.path.join(self.tmp, "p.qgs")
        self.assertTrue(PROJECT.write(path))
        PROJECT.clear()
        os.rename(params.file_path, params.file_path + ".away")
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        ids.append(self.create(name="D").layer_id)
        PROJECT.write(path)
        PROJECT.clear()
        os.rename(params.file_path + ".away", params.file_path)
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        self.assertEqual([m.layer_id for m in self.manager.masks()], ids)

    def test_copy_of_a_mask_is_an_ordinary_temporary_layer(self):
        """QGIS warns before the content of the copy is lost, not for the mask"""
        flag = "skipMemoryLayersCheck"
        mask = self.create()
        copy = mask.layer.clone()
        PROJECT.addMapLayer(copy)
        # done by QGIS after the layer was added
        copy.setCustomProperties(mask.layer.customProperties())
        app.processEvents()
        self.assertIsNone(copy.customProperty(flag))
        self.assertEqual(mask.layer.customProperty(flag), 1)
        # the temporary layers of other plugins are left alone
        other = QgsVectorLayer("Polygon", "other", "memory")
        other.setCustomProperty(flag, 1)
        PROJECT.addMapLayer(other)
        app.processEvents()
        self.assertEqual(other.customProperty(flag), 1)

        path = os.path.join(self.tmp, "p.qgs")
        self.assertTrue(PROJECT.write(path))
        PROJECT.clear()
        self.assertTrue(PROJECT.read(path))
        self.iface.projectRead.emit()
        mask = self.manager.mask(mask.layer_id)
        self.assertEqual(int(mask.layer.customProperty(flag)), 1)

    def test_clearing_project_does_not_touch_filters(self):
        self.create()
        PROJECT.clear()
        self.assertEqual(self.manager.masks(), [])
        self.assertFalse(PROJECT.isDirty())

    def _legacy_project(self, parameters):
        labeled = make_layer("l", [square(0, 0, 10), square(900, 900, 10)])
        mask_filter.set_filter_ids(labeled, ["x"])
        settings = QgsPalLayerSettings(labeled.labeling().settings())
        properties = settings.dataDefinedProperties()
        properties.setProperty(
            mask_filter.SHOW, QgsProperty.fromExpression("in_mask(3857)")
        )
        settings.setDataDefinedProperties(properties)
        labeled.setLabeling(QgsVectorLayerSimpleLabeling(settings))
        layer = layer_io.create_memory_layer(CRS, "Mask")
        layer_io.set_layer_geometry(layer, layer_io.polygons_only(square(0, 0, 100)))
        PROJECT.addMapLayer(layer)
        PROJECT.writeEntry("Mask", "layer_id", layer.id())
        PROJECT.writeEntry("Mask", "parameters", parameters)
        self.iface.projectRead.emit()
        return labeled, layer

    def test_project_of_version_1_13(self):
        wkb = base64.b64encode(bytes(square(0, 0, 200).asWkb())).decode()
        payload = {
            "version": 2,
            "do_buffer": False,
            "buffer_units": 1,
            "polygon_mask_method": 1,
            "orig_geometry": [wkb],
            "geometry": wkb,
        }
        data = base64.b64encode(json.dumps(payload).encode()).decode()
        labeled, layer = self._legacy_project(data)
        (mask,) = self.manager.masks()
        self.assertEqual(mask.layer_id, layer.id())
        self.assertEqual(mask.parameters.polygon_mask_method, 1)
        self.assertEqual(mask.geometry.area(), 40000)
        self.assertEqual(self.values(labeled, show_expression(labeled)), [True, False])
        self.assertEqual(self.manager.limited_layers(layer.id()), {labeled.id()})
        # a second mask that does not filter this layer
        second = self.create(square(900, 900, 50), limited=[])
        self.assertEqual(mask_filter.filter_ids(labeled), [layer.id()])
        self.assertEqual(self.values(labeled, show_expression(labeled)), [True, False])
        self.assertEqual(PROJECT.readEntry("Mask", "layer_id", "")[0], "")
        self.manager.remove(second.layer_id)
        self.manager.remove(layer.id())
        self.assertEqual(show_expression(labeled), "")

    def test_project_with_unreadable_parameters(self):
        _, layer = self._legacy_project(base64.b64encode(b"\x80\x04pickle").decode())
        (mask,) = self.manager.masks()
        self.assertEqual(mask.geometry.area(), 10000)

    def test_update_keeps_the_layer_and_its_crs(self):
        mask = self.create()
        layer_id = mask.layer_id
        self.manager.update(mask, None, [square(0, 0, 1)], WGS84, "renamed")
        self.assertEqual(mask.layer.id(), layer_id)
        self.assertEqual(mask.layer.name(), "renamed")
        self.assertEqual(mask.layer.crs(), CRS)
        self.assertAlmostEqual(mask.layer.extent().width(), 111319.49, 1)

    def test_errors(self):
        params = MaskParameters()
        params.do_buffer, params.buffer_units = True, -1000
        with self.assertRaises(MaskError):
            self.create(parameters=params)
        with self.assertRaises(MaskError):
            self.manager.create("m", CRS, [], MaskParameters())
        self.assertEqual(PROJECT.count(), 0)

    def test_storage_keeps_id_and_style(self):
        path = os.path.join(self.tmp, "data.gpkg").replace("\\", "/")
        # a file of the user, with a layer that has the name of the mask
        user = make_layer("Mask", [square(0, 0, 1), square(5, 5, 1)], labels=False)
        options = QgsVectorFileWriter.SaveVectorOptions()
        options.layerName = "Mask"
        QgsVectorFileWriter.writeAsVectorFormatV3(
            user, path, PROJECT.transformContext(), options
        )
        mask = self.create()
        layer_id = mask.layer_id
        mask.layer.setOpacity(0.4)
        params = mask.parameters.copy()
        params.do_save_as, params.file_path = True, path
        self.manager.update(mask, params)
        self.assertEqual(mask.layer.id(), layer_id)
        self.assertEqual(mask.layer.providerType(), "ogr")
        self.assertEqual(mask.layer.featureCount(), 1)
        self.assertAlmostEqual(mask.layer.opacity(), 0.4)
        self.assertEqual(mask.layer.renderer().type(), "invertedPolygonRenderer")
        kept = QgsVectorLayer(path + "|layername=Mask", "u", "ogr")
        self.assertEqual(kept.featureCount(), 2)
        self.manager.update(mask, None, [square(0, 0, 7)], CRS)
        self.assertAlmostEqual(mask.layer.extent().width(), 7)
        back = mask.parameters.copy()
        back.do_save_as = False
        self.manager.update(mask, back)
        self.assertEqual(mask.layer.id(), layer_id)
        self.assertEqual(mask.layer.providerType(), "memory")
        self.assertEqual(mask.layer.featureCount(), 1)
        self.assertEqual(mask.layer.crs(), CRS)

    def test_shapefile(self):
        params = MaskParameters()
        params.do_save_as = True
        params.file_path = os.path.join(self.tmp, "m.shp")
        mask = self.create(parameters=params)
        self.assertTrue(mask.layer.isValid())
        self.assertEqual(mask.parameters.file_format, "ESRI Shapefile")
        params.file_path = os.path.join(self.tmp, "m.unknown")
        with self.assertRaises(MaskError):
            self.create(parameters=params)

    def test_builtin_style(self):
        """Plain white, without outline"""
        layer = self.create().layer
        self.assertEqual(layer.renderer().type(), "invertedPolygonRenderer")
        symbol = style_tools.mask_symbol(layer)
        self.assertEqual(symbol.symbolLayerCount(), 1)
        fill = symbol.symbolLayer(0)
        self.assertEqual((fill.color().name(), fill.color().alpha()), ("#ffffff", 255))
        self.assertEqual(fill.strokeStyle(), Qt.PenStyle.NoPen)
        self.assertEqual((symbol.opacity(), layer.opacity()), (1, 1))

    def test_defaults(self):
        params = MaskParameters()
        params.buffer_units, params.do_buffer = 12.5, True
        params.orig_geometry = [square(0, 0, 1)]
        params.do_save_as, params.file_path = True, "x.gpkg"
        layer = layer_io.create_memory_layer(CRS, "s")
        style_tools.set_builtin_style(layer)
        layer.setRenderer(layer.renderer().clone())
        symbol = QgsFillSymbol.createSimple({"color": "#123456"})
        style_tools.set_mask_symbol(layer, symbol)
        params.save_as_user_defaults(style_tools.style_to_string(layer))
        read = MaskParameters.user_defaults()
        self.assertEqual((read.buffer_units, read.do_buffer), (12.5, True))
        self.assertEqual((read.orig_geometry, read.do_save_as), ([], False))
        other = layer_io.create_memory_layer(CRS, "o")
        style_tools.set_default_style(other)
        self.assertEqual(style_tools.mask_symbol(other).color().name(), "#123456")

    def test_python_api(self):
        layer = plugin_module.do(CRS, {square(0, 0, 10)}, "MyMask")
        self.assertEqual(layer.name(), "MyMask")
        again = plugin_module.do(CRS, [square(0, 0, 20)], "Other", keep_layer=False)
        self.assertEqual(again.id(), layer.id())
        second = plugin_module.do(CRS, [square(0, 0, 5)], new_mask=True)
        self.assertNotEqual(second.id(), layer.id())
        plugin_module.do(CRS, [square(0, 0, 6)], layer_id=second.id())
        self.assertEqual(self.manager.mask(second.id()).geometry.area(), 36)
        self.assertEqual(self.manager.mask(layer.id()).geometry.area(), 400)

    def test_unload(self):
        self.create()
        self.plugin.unload()
        self.plugin = None
        self.assertEqual(self.iface.menu, [])
        for name in ("in_mask", "mask_geometry", "$mask_geometry"):
            self.assertFalse(QgsExpression.isFunctionName(name))
        self.iface.projectRead.emit()
        # loaded again in the same project
        self.plugin = classFactory(self.iface)
        self.plugin.initGui()
        self.assertEqual(len(self.plugin.manager.masks()), 1)


class TestExpressions(MaskTestCase):
    def test_not_constant_and_no_attributes(self):
        layer = make_layer("l", [square(10, 10, 5), square(900, 0, 5)])
        self.create()
        self.assertEqual(self.values(layer, "in_mask(3857)"), [True, False])
        self.assertEqual(self.values(layer, "in_mask(0)"), [True, False])
        exp = QgsExpression("in_mask(3857)")
        self.assertEqual(exp.referencedColumns(), set())
        self.assertTrue(exp.needsGeometry())
        self.assertNotIn(QgsFeatureRequest.ALL_ATTRIBUTES, exp.referencedColumns())

    def test_ids_visibility_and_combination(self):
        layer = make_layer(
            "l", [square(10, 10, 5), square(510, 10, 5), square(900, 0, 5)]
        )
        a, b = self.create(square(0, 0, 600)), self.create(square(500, 0, 100))
        self.assertEqual(
            self.values(layer, f"in_mask(3857, '{b.layer_id}')"), [False, True, False]
        )
        self.assertEqual(self.values(layer, "in_mask(3857)"), [True, True, False])
        self.manager.set_combine("all")
        self.assertEqual(self.values(layer, "in_mask(3857)"), [False, True, False])
        self.assertEqual(self.values(layer, "area($mask_geometry)")[0], 10000)
        self.manager.set_combine("any")
        self.assertEqual(self.values(layer, "area($mask_geometry)")[0], 360000)
        self.assertEqual(
            self.values(layer, f"area(mask_geometry('{b.layer_id}'))")[0], 10000
        )
        root = PROJECT.layerTreeRoot()
        root.findLayer(a.layer_id).setItemVisibilityChecked(False)
        self.assertEqual(self.values(layer, "in_mask(3857)"), [False, True, False])
        root.findLayer(b.layer_id).setItemVisibilityChecked(False)
        self.assertEqual(self.values(layer, "in_mask(3857)"), [True, True, True])
        # a map with its own layers
        settings = QgsMapSettings()
        settings.setLayers([layer, b.layer])
        scope = QgsExpressionContextUtils.mapSettingsScope(settings)
        self.assertEqual(
            self.values(layer, "in_mask(3857)", scope), [False, True, False]
        )

    def test_other_crs(self):
        points = [QgsGeometry.fromWkt("Point(1 1)"), QgsGeometry.fromWkt("Point(9 9)")]
        layer = make_layer("l", points, WGS84, "Point")
        # canvas in meters, mask in degrees: the tolerance must be converted
        mask = self.create(square(0, 0, 2), crs=WGS84)
        self.iface.canvas.setExtent(QgsRectangle(0, 0, 1e6, 1e6))
        self.manager.update_snapshot()
        state = self.manager.snapshot.states[mask.layer_id]
        pixel = self.iface.canvas.mapSettings().mapUnitsPerPixel()
        self.assertAlmostEqual(state.tolerance, pixel / 111319.49, 5)
        self.assertEqual(self.values(layer, "in_mask(4326)"), [True, False])
        self.manager.remove(mask.layer_id)
        self.create(square(0, 0, 222000))
        for srid in (4326, 0):
            self.assertEqual(self.values(layer, f"in_mask({srid})"), [True, False])

    def test_layer_crs_is_not_epsg(self):
        """The number of an ESRI CRS (layers of ArcGIS) is not an EPSG code"""
        crs = QgsCoordinateReferenceSystem("ESRI:102100")
        points = [QgsGeometry.fromWkt(f"Point({x} 0)") for x in (1000000, 5000000)]
        layer = make_layer("l", points, crs, "Point")
        self.create(square(8, -1, 2), crs=WGS84)
        self.assertEqual(self.values(layer, show_expression(layer)), [True, False])

    def test_methods(self):
        big = square(-1000, -1000, 5000)  # contains the mask
        border = square(100, 0, 50)  # only touches it
        # its first vertex is outside of the mask, its centroid is inside
        over = square(-60, -60, 200)
        layer = make_layer("l", [big, border, over, QgsGeometry()])
        mask = self.create()
        for method, expected in (
            (0, [True, False, True, False]),
            (1, [False, False, True, False]),
            (2, [False, False, True, False]),
        ):
            mask.parameters.polygon_mask_method = method
            self.manager.update_snapshot()
            self.assertEqual(self.values(layer, "in_mask(3857)"), expected, method)

    def test_rendering(self):
        """Labels drawn by the parallel rendering"""
        points = [
            QgsGeometry.fromWkt(f"Point({x} {y})")
            for x in range(0, 1000, 100)
            for y in range(0, 1000, 100)
        ]
        layers = [make_layer(f"p{i}", points, CRS, "Point") for i in range(4)]
        mask = self.create(square(-50, -50, 300))
        settings = QgsMapSettings()
        settings.setDestinationCrs(CRS)
        settings.setLayers([mask.layer] + layers)
        settings.setOutputSize(QSize(1500, 1500))
        settings.setExtent(QgsRectangle(-100, -100, 1000, 1000))
        settings.setFlag(Qgis.MapSettingsFlag.DrawLabeling, True)
        context = QgsExpressionContext()
        context.appendScopes(
            [
                QgsExpressionContextUtils.globalScope(),
                QgsExpressionContextUtils.projectScope(PROJECT),
                QgsExpressionContextUtils.mapSettingsScope(settings),
            ]
        )
        settings.setExpressionContext(context)
        job = QgsMapRendererParallelJob(settings)
        job.start()
        job.waitForFinished()
        labels = job.takeLabelingResults().allLabels()
        self.assertTrue(labels)
        for label in labels:
            self.assertLess(label.labelRect.xMinimum(), 300)
            self.assertLess(label.labelRect.yMinimum(), 300)


class TestAtlas(MaskTestCase):
    def test_export_and_preview(self):
        coverage = make_layer("c", [square(0, 0, 100), square(1000, 1000, 100)])
        mask = self.create(square(-5000, -5000, 10))
        still = self.create(square(1, 1, 10))
        still.parameters.do_atlas_interaction = False
        mask.layer.setRenderer(mask.layer.renderer().clone())
        original = mask.layer.extent()

        layout = QgsPrintLayout(PROJECT)
        layout.initializeDefaults()
        layout.setName("atlas")
        PROJECT.layoutManager().addLayout(layout)
        # added after the layout, the previous versions missed it
        item = QgsLayoutItemMap(layout)
        item.attemptSetSceneRect(QRectF(10, 10, 100, 100))
        item.setExtent(QgsRectangle(0, 0, 100, 100))
        item.setAtlasDriven(True)
        layout.addLayoutItem(item)
        atlas = layout.atlas()
        atlas.setCoverageLayer(coverage)
        atlas.setEnabled(True)

        seen = []
        atlas.featureChanged.connect(lambda f: seen.append(mask.layer.extent()))
        settings = QgsLayoutExporter.ImageExportSettings()
        settings.dpi = 30
        result = QgsLayoutExporter.exportToImage(
            atlas, os.path.join(self.tmp, "a.png"), "png", settings
        )
        self.assertEqual(result[0], QgsLayoutExporter.ExportResult.Success)
        self.assertEqual({e.xMinimum() for e in seen}, {0, 1000})
        self.assertEqual(mask.layer.extent(), original)
        self.assertEqual(still.layer.extent().xMinimum(), 1)

        atlas.updateFeatures()
        atlas.seekTo(1)  # preview
        self.assertEqual(mask.layer.extent().xMinimum(), 1000)
        self.iface.layoutDesignerWillBeClosed.emit(None)
        self.assertEqual(mask.layer.extent(), original)


class TestWindow(unittest.TestCase):
    LEFT = QRect(0, 0, 1920, 1040)
    RIGHT = QRect(1920, 0, 2560, 1400)

    def test_fit_rect(self):
        both = [self.LEFT, self.RIGHT]
        rect = QRect(3000, 200, 800, 600)
        self.assertEqual(fit_rect(rect, both, self.LEFT), rect)
        # across both monitors, on purpose
        across = QRect(1500, 100, 900, 600)
        self.assertEqual(fit_rect(across, both, self.LEFT), across)
        # second monitor unplugged
        result = fit_rect(rect, [self.LEFT], self.LEFT)
        self.assertTrue(self.LEFT.contains(result))
        self.assertEqual(result.size(), rect.size())
        # lower resolution
        small = QRect(0, 0, 1024, 700)
        result = fit_rect(QRect(100, 100, 1800, 900), [small], small)
        self.assertEqual(result, small)
        # partly outside
        result = fit_rect(QRect(-300, 900, 800, 600), both, self.LEFT)
        self.assertEqual(result, QRect(0, 440, 800, 600))

    def test_configuration_key(self):
        a, b = (0, 0, 1920, 1080, 1.0), (1920, 0, 2560, 1440, 1.0)
        self.assertEqual(configuration_key([a, b]), configuration_key([b, a]))
        self.assertNotEqual(configuration_key([a]), configuration_key([a, b]))
        self.assertNotEqual(
            configuration_key([a]), configuration_key([(0, 0, 1920, 1080, 1.5)])
        )


class TestDialog(MaskTestCase):
    def open(self):
        self.plugin.run()
        QCoreApplication.processEvents()
        return self.plugin.dialog

    def select(self, layer, ids=None):
        self.iface.canvas.setCurrentLayer(layer)
        if ids is None:
            layer.selectAll()
        else:
            layer.selectByIds(ids)

    def test_workflow(self):
        layer = make_layer("l", [square(0, 0, 100), square(500, 0, 100)])
        self.iface.canvas.setLayers([layer])
        dialog = self.open()
        self.assertEqual(dialog.pages.currentIndex(), 0)
        self.assertFalse(dialog.add_button.isEnabled())

        # the window stays open while polygons are selected
        self.select(layer, [1])
        self.assertTrue(dialog.add_button.isEnabled())
        self.assertTrue(self.plugin.act_quick.isEnabled())
        dialog.add_from_selection()
        self.assertEqual(self.manager.masks(), [])  # not applied yet
        dialog.name_edit.setText("First")
        dialog.name_edit.textEdited.emit("First")
        dialog.buffer_group.setChecked(True)
        dialog.buffer_distance.setValue(5)
        self.assertTrue(dialog.apply())
        (first,) = self.manager.masks()
        self.assertEqual(first.layer.name(), "First")
        self.assertEqual(first.parameters.buffer_units, 5)
        self.assertGreater(first.geometry.area(), 10000)
        self.assertEqual(self.manager.limited_layers(first.layer_id), {layer.id()})
        self.assertEqual(layer.selectedFeatureCount(), 0)

        self.select(layer, [2])
        dialog.add_from_selection()
        self.assertFalse(dialog.atlas_check.isChecked())
        dialog._check_layers(Qt.CheckState.Unchecked)
        dialog.accept()
        self.assertFalse(dialog.isVisible())
        self.assertEqual(len(self.manager.masks()), 2)
        self.assertEqual(mask_filter.filter_ids(layer), [first.layer_id])

        # cancel
        dialog = self.open()
        self.assertEqual(dialog.list.count(), 2)
        dialog.list.setCurrentRow(0)
        dialog.buffer_distance.setValue(50)
        dialog._remove()
        dialog.reject()
        self.assertEqual(len(self.manager.masks()), 2)
        self.assertEqual(first.parameters.buffer_units, 5)

        # remove, and removal from the layer tree while open
        dialog = self.open()
        dialog.list.setCurrentRow(0)
        dialog._remove()
        self.assertTrue(dialog.apply())
        (second,) = self.manager.masks()
        PROJECT.removeMapLayer(second.layer_id)
        self.assertEqual(dialog.list.count(), 0)
        self.assertEqual(dialog.pages.currentIndex(), 0)

    def test_whole_layer(self):
        """Without any selection, offer to use the whole layer"""
        layer = make_layer("l", [square(0, 0, 100), square(500, 0, 100)])
        line = make_layer("line", [], kind="LineString")
        empty = make_layer("empty", [])
        canvas, quick = self.iface.canvas, self.plugin.act_quick
        asked, answer = [], QMessageBox.StandardButton.No

        def question(_parent, _title, text, *_args):
            asked.append(text)
            return answer

        original, QMessageBox.question = QMessageBox.question, question
        try:
            # not suitable: never asked
            for other in (line, empty, None):
                canvas.setCurrentLayer(other)
                self.assertFalse(quick.isEnabled())
                dialog = self.open()
                self.assertFalse(dialog.add_button.isEnabled())
                dialog.reject()
            self.assertEqual(asked, [])

            # refused
            canvas.setCurrentLayer(layer)
            self.assertTrue(quick.isEnabled())
            dialog = self.open()
            self.assertEqual((len(asked), len(dialog.drafts)), (1, 0))
            self.assertIn("“l”", asked[0])
            self.assertTrue(dialog.add_button.isEnabled())

            # accepted
            answer = QMessageBox.StandardButton.Yes
            dialog.add_button.click()
            dialog.accept()
            (mask,) = self.manager.masks()
            self.assertEqual((len(asked), mask.geometry.area()), (2, 20000))
            self.plugin.quick_mask()
            self.assertEqual((len(asked), len(self.manager.masks())), (3, 2))

            # masks exist: the window does not ask when it opens
            self.open().reject()
            # with a selection: no question
            self.select(layer, [1])
            self.plugin.quick_mask()
            self.assertEqual(len(asked), 3)
            self.assertEqual(self.manager.masks()[2].geometry.area(), 10000)
            # a mask is not a suitable layer
            canvas.setCurrentLayer(mask.layer)
            self.assertFalse(quick.isEnabled())
        finally:
            QMessageBox.question = original

    def test_style(self):
        mask = self.create()
        dialog = self.open()
        style = QgsStyle.defaultStyle()
        symbol = QgsFillSymbol.createSimple({"color": "#00aa55"})
        style.addSymbol("mask test", symbol.clone(), True)
        saved = dialog.style_widget.saved_symbols
        # same name in the library of the project
        project_style = PROJECT.styleSettings().projectStyle()
        in_project = QgsFillSymbol.createSimple({"color": "#13579b"})
        project_style.addSymbol("mask test", in_project, True)
        entity = QgsStyle.StyleEntity.SymbolEntity
        saved.selectionChangedWithStylePath.emit(
            "mask test", entity, project_style.fileName()
        )
        scratch = dialog.drafts[0].style_layer
        self.assertEqual(style_tools.mask_symbol(scratch).color().name(), "#13579b")
        saved.selectionChangedWithStylePath.emit("mask test", entity, "")
        dialog.style_widget.opacity.setOpacity(0.5)
        self.assertNotEqual(
            style_tools.mask_symbol(mask.layer).color().name(), "#00aa55"
        )
        dialog.apply()
        self.assertEqual(style_tools.mask_symbol(mask.layer).color().name(), "#00aa55")
        self.assertEqual(mask.layer.opacity(), 0.5)
        self.assertEqual(mask.layer.renderer().type(), "invertedPolygonRenderer")

        # symbol button, as after its color menu or the symbol selector
        button = dialog.style_widget.symbol_button
        other = QgsFillSymbol.createSimple({"color": "#aa0000"})
        button.setSymbol(other)
        dialog.apply()
        self.assertEqual(style_tools.mask_symbol(mask.layer).color().name(), "#aa0000")

        # style file of a normal polygon layer
        normal = make_layer("n", [square(0, 0, 1)])
        path = os.path.join(self.tmp, "s.qml")
        normal.saveNamedStyle(path)
        style_tools.load_style_file(mask.layer, path)
        self.assertEqual(mask.layer.renderer().type(), "invertedPolygonRenderer")
        with self.assertRaises(MaskError):
            style_tools.load_style_file(mask.layer, path + ".missing")

        from mask_manager.ui.style_widget import RendererDialog

        renderer = RendererDialog(mask.layer, self.iface.canvas, dialog)
        renderer.show()
        self.assertFalse(renderer.renderer.isWindow())
        self.assertTrue(renderer.renderer.isVisible())
        renderer.accept()
        self.assertEqual(mask.layer.renderer().type(), "invertedPolygonRenderer")

    def test_error_keeps_the_window_and_the_draft(self):
        mask = self.create()
        dialog = self.open()
        dialog.buffer_group.setChecked(True)
        dialog.buffer_distance.setValue(-5000)
        dialog.accept()
        self.assertTrue(dialog.isVisible())
        self.assertEqual(dialog.buffer_distance.value(), -5000)
        self.assertEqual(mask.geometry.area(), 10000)
        dialog.buffer_distance.setValue(1)
        dialog.accept()
        self.assertFalse(dialog.isVisible())

    def test_replace_file_is_confirmed(self):
        path = os.path.join(self.tmp, "user.geojson")
        Path(path).write_text("precious")
        self.create()
        dialog = self.open()
        dialog.save_group.setChecked(True)
        dialog.file_widget.setFilePath(path)
        question = QMessageBox.question
        try:
            QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.No
            self.assertFalse(dialog.apply())
            self.assertEqual(Path(path).read_text(), "precious")
            QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.Yes
            self.assertTrue(dialog.apply())
        finally:
            QMessageBox.question = question
        self.assertEqual(self.manager.masks()[0].layer.providerType(), "ogr")

    def test_geometry_is_restored(self):
        dialog = self.open()
        dialog.setGeometry(30, 60, 640, 480)
        dialog.reject()
        self.plugin.dialog = None
        dialog.cleanup()
        self.assertEqual(self.open().geometry(), QRect(30, 60, 640, 480))
        # monitors have changed: the window was on one that does not exist any more
        dialog = self.plugin.dialog
        dialog.reject()
        QgsSettings().setValue(
            "mask/windows/main",
            json.dumps({"other": {"rect": [9000, 50, 700, 400]}}),
        )
        dialog = self.open()
        available = dialog.screen().availableGeometry()
        self.assertTrue(
            available.contains(dialog.geometry()), (available, dialog.geometry())
        )


if __name__ == "__main__":
    unittest.main(verbosity=1)
