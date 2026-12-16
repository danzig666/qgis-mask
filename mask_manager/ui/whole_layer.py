"""Polygons used to create a mask: the selected ones or, if the user agrees, all."""

from qgis.PyQt.QtWidgets import QMessageBox

from ..logic.common import translate
from ..logic.mask_manager import all_polygons, selected_polygons


def polygons_to_mask(manager, layer, parent):
    """Return (crs, geometries, reason).

    Without any selection, ask if the whole layer has to be used. There is no geometry
    if the layer is not suitable, or if the user refuses (then reason is empty).
    """
    if not manager.can_mask(layer):
        return (
            None,
            [],
            translate(
                "Mask", "Select polygons, or make a polygon layer active, first."
            ),
        )
    crs, geometries = selected_polygons(layer)
    if geometries:
        return crs, geometries, ""

    count = layer.featureCount()
    answer = QMessageBox.question(
        parent,
        translate("Mask", "Use the whole layer?"),
        translate(
            "Mask",
            "No polygon is selected.\n\nUse the whole layer “{}” as mask? "
            "(number of polygons: {})",
        ).format(layer.name(), count if count >= 0 else "?"),
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.Yes,
    )
    if answer != QMessageBox.StandardButton.Yes:
        return None, [], ""
    crs, geometries = all_polygons(layer)
    if not geometries:
        return None, [], translate("Mask", "This layer does not contain any polygon.")
    return crs, geometries, ""
