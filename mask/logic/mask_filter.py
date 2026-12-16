"""Label filtering: management of the in_mask() call in the "Show label" property.

The property managed by the plugin is
    in_mask(<epsg code>, '<mask layer id>', ...) AND (<expression of the user>)
The part about the user expression is only there when the layer already had one, it
is restored as it was when the filter is removed.
Versions up to 1.13 wrote in_mask(<epsg code>), which means "all the masks".
"""

import re

from qgis.core import (
    QgsPalLayerSettings,
    QgsProperty,
    QgsRuleBasedLabeling,
    QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)

SHOW = QgsPalLayerSettings.Property.Show

_FILTER = re.compile(
    r"^\s*in_mask\(\s*-?\d+\s*(?P<ids>(?:,\s*'[^']*'\s*)*)\)"
    # the line breaks tell our own syntax from "in_mask(1) AND (a) OR (b)"
    r"(?:\s*AND\s*\(\n(?P<user>.*)\n\))?\s*$",
    re.DOTALL | re.IGNORECASE,
)


def parse_filter(expression):
    """Split an expression in (mask ids, user expression).

    ids is None if there is no mask filter, an empty list stands for all the masks.
    """
    match = _FILTER.match(expression or "")
    if match:
        ids = re.findall(r"'([^']*)'", match.group("ids"))
        return ids, (match.group("user") or "").strip()
    return None, (expression or "").strip()


def build_filter(srid, ids, user=""):
    args = [str(int(srid))] + [f"'{i}'" for i in ids]
    expression = f"in_mask({', '.join(args)})"
    if user:
        # line breaks: see _FILTER, and the expression may end with a comment
        expression += f" AND (\n{user}\n)"
    return expression


def _show_expression(settings):
    prop = settings.dataDefinedProperties().property(SHOW)
    return prop.asExpression() if prop and prop.isActive() else ""


def _all_settings(labeling):
    if isinstance(labeling, QgsVectorLayerSimpleLabeling):
        return [labeling.settings()]
    if isinstance(labeling, QgsRuleBasedLabeling):
        rules = labeling.rootRule().descendants()
        return [r.settings() for r in rules if r.settings() is not None]
    return []


def can_filter(layer):
    return isinstance(layer, QgsVectorLayer) and bool(_all_settings(layer.labeling()))


def filter_ids(layer):
    """Ids of the masks that filter the labels of this layer.
    None without filter, an empty list for all the masks."""
    if not isinstance(layer, QgsVectorLayer):
        return None
    for settings in _all_settings(layer.labeling()):
        ids, _ = parse_filter(_show_expression(settings))
        if ids is not None:
            return ids
    return None


def _filtered_settings(settings, srid, ids):
    settings = QgsPalLayerSettings(settings)
    _, user = parse_filter(_show_expression(settings))
    if user.lower() in ("true", "1"):  # left by the previous versions
        user = ""
    expression = build_filter(srid, ids, user) if ids else user

    properties = settings.dataDefinedProperties()
    properties.setProperty(
        SHOW,
        QgsProperty.fromExpression(expression) if expression else QgsProperty(),
    )
    settings.setDataDefinedProperties(properties)
    return settings


def set_filter_ids(layer, ids):
    """Filter the labels with these masks. No id: remove the filter."""
    if not can_filter(layer):
        return
    srid = layer.crs().postgisSrid()
    labeling = layer.labeling()
    if isinstance(labeling, QgsVectorLayerSimpleLabeling):
        labeling = QgsVectorLayerSimpleLabeling(
            _filtered_settings(labeling.settings(), srid, ids)
        )
    else:
        labeling = labeling.clone()
        for rule in labeling.rootRule().descendants():
            if rule.settings() is not None:
                rule.setSettings(_filtered_settings(rule.settings(), srid, ids))
    layer.setLabeling(labeling)
    layer.triggerRepaint()
