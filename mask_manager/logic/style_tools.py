"""Symbology of mask layers."""

from qgis.core import (
    QgsFillSymbol,
    QgsInvertedPolygonRenderer,
    QgsMapLayer,
    QgsReadWriteContext,
    QgsSingleSymbolRenderer,
    QgsVectorLayer,
)
from qgis.PyQt.QtXml import QDomDocument

from ..__about__ import DIR_PLUGIN_ROOT
from .common import MaskError, log, translate
from .mask_parameters import MaskParameters

DEFAULT_STYLE = str(DIR_PLUGIN_ROOT / "resources" / "default_mask_style.qml")

STYLE_CATEGORIES = (
    QgsMapLayer.StyleCategory.Symbology | QgsMapLayer.StyleCategory.Rendering
)


def copy_style(source, target):
    """Copy renderer, opacity and blending modes, and nothing else"""
    target.setRenderer(source.renderer().clone())
    target.setOpacity(source.opacity())
    target.setBlendMode(source.blendMode())
    target.setFeatureBlendMode(source.featureBlendMode())


def style_to_string(layer):
    doc = QDomDocument("qgis")
    root = doc.createElement("qgis")
    doc.appendChild(root)
    layer.writeSymbology(root, doc, "", QgsReadWriteContext())
    return doc.toString()


def style_from_string(layer, symbology):
    doc = QDomDocument("qgis")
    doc.setContent(symbology)
    root = doc.firstChildElement("qgis")
    if root.isNull():
        raise ValueError("Invalid style")
    layer.readSymbology(root, "", QgsReadWriteContext())


def set_builtin_style(layer):
    layer.loadNamedStyle(DEFAULT_STYLE)


def set_default_style(layer):
    """Style saved by the user as default, or the one of the plugin"""
    style = MaskParameters.user_defaults().style
    if style:
        try:
            style_from_string(layer, style)
            return
        except Exception as e:
            log(f"Cannot read the default style - {e}")
    set_builtin_style(layer)


def load_style_file(layer, path):
    """Load the symbology of a .qml file. The style of a regular polygon layer is
    inverted so that it can be used as a mask."""
    # go through a scratch layer: a wrong file must not break the current style
    scratch = QgsVectorLayer("MultiPolygon", "style", "memory")
    message, ok = scratch.loadNamedStyle(path, True, STYLE_CATEGORIES)
    if not ok:
        raise MaskError(translate("Mask", "Cannot load this style: {}").format(message))
    if scratch.renderer() is None or scratch.renderer().type() in (
        "nullSymbol",
        "25dRenderer",
    ):
        raise MaskError(translate("Mask", "This style cannot be used for a mask."))
    if not isinstance(scratch.renderer(), QgsInvertedPolygonRenderer):
        scratch.setRenderer(QgsInvertedPolygonRenderer(scratch.renderer().clone()))
    copy_style(scratch, layer)


def save_style_file(layer, path):
    message, ok = layer.saveNamedStyle(path, STYLE_CATEGORIES)
    if not ok:
        raise MaskError(translate("Mask", "Cannot save this style: {}").format(message))


def _single_symbol_renderer(layer):
    """The single symbol renderer of the mask, None for more complex renderers"""
    renderer = layer.renderer()
    if isinstance(renderer, QgsInvertedPolygonRenderer):
        renderer = renderer.embeddedRenderer()
    return renderer if isinstance(renderer, QgsSingleSymbolRenderer) else None


def mask_symbol(layer):
    """A copy of the mask symbol, None if the renderer uses several symbols"""
    renderer = _single_symbol_renderer(layer)
    if renderer is None or not isinstance(renderer.symbol(), QgsFillSymbol):
        return None
    return renderer.symbol().clone()


def set_mask_symbol(layer, symbol):
    """Use this symbol, keeping the other options of a single symbol renderer"""
    current = layer.renderer()
    if _single_symbol_renderer(layer) is None:
        layer.setRenderer(
            QgsInvertedPolygonRenderer(QgsSingleSymbolRenderer(symbol.clone()))
        )
        return

    renderer = current.clone()
    if isinstance(renderer, QgsInvertedPolygonRenderer):
        embedded = renderer.embeddedRenderer().clone()
        embedded.setSymbol(symbol.clone())
        renderer.setEmbeddedRenderer(embedded)
    else:
        renderer.setSymbol(symbol.clone())
    layer.setRenderer(renderer)
