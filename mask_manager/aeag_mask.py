"""
/***************************************************************************
Name                  : Mask
Description          : Aide à la création de masque
Date                 : Feb/12
copyright            : (C) 2011 by AEAG
                       (c) 2014 Oslandia
email                : geocatalogue@eau-adour-garonne.fr
 ***************************************************************************/

/***************************************************************************
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 ***************************************************************************/
"""

from qgis import utils
from qgis.core import Qgis, QgsProject, QgsSettings
from qgis.PyQt.QtCore import QCoreApplication, QObject, QTranslator
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction, QMenu, QToolButton

from .__about__ import DIR_PLUGIN_ROOT
from .logic.atlas import AtlasController
from .logic.common import MaskError
from .logic.expressions import ExpressionFunctions
from .logic.help import plugin_locale, show_help
from .logic.mask_manager import (
    MaskManager,
    selected_polygons,
)
from .logic.mask_parameters import MaskParameters
from .ui.mask_dialog import ICON, MaskDialog, show_mask
from .ui.whole_layer import polygons_to_mask

aeag_mask_instance = None

TITLE = "Mask Manager"
MENU = "&Mask Manager"


def do(crs=None, poly=None, name=None, keep_layer=True, layer_id=None, new_mask=False):
    """Create or update a mask from another plugin or from the Python console

        from mask_manager import aeag_mask
        layer = aeag_mask.do()

    crs, poly: CRS and list of geometries of the mask. By default, the polygons
        selected in the active layer, else the current ones.
    name: name of the mask layer
    keep_layer: not used any more, the layer is always kept
    layer_id: id of the mask layer to update. By default, the first mask of the
        project, which is created if needed.
    new_mask: always create a new mask

    Return the mask layer, None if there is nothing to do.
    """
    if aeag_mask_instance is None:
        return None
    return aeag_mask_instance.do(crs, poly, name, layer_id, new_mask)


class aeag_mask(QObject):
    def __init__(self, iface):
        super().__init__()
        global aeag_mask_instance
        aeag_mask_instance = self
        self.iface = iface
        self.dialog = None

        self.translator = None
        path = DIR_PLUGIN_ROOT / "i18n" / f"{plugin_locale()}.qm"
        if path.exists():
            self.translator = QTranslator()
            if self.translator.load(str(path)):
                QCoreApplication.installTranslator(self.translator)

        self.manager = MaskManager(iface.mapCanvas(), self)
        self.atlas = AtlasController(iface, self.manager)
        self.functions = ExpressionFunctions(self.manager)

    @property
    def layer(self):
        """Layer of the first mask, None without any mask"""
        masks = self.manager.masks()
        return masks[0].layer if masks else None

    def initGui(self):
        self.functions.register()

        window = self.iface.mainWindow()
        self.act_masks = QAction(QIcon(ICON), self.tr("Masks…"), window)
        self.act_masks.setToolTip(self.tr("Create and edit the masks of the project"))
        self.act_masks.triggered.connect(self.run)
        self.act_quick = QAction(self.tr("Mask the selected polygons"), window)
        self.act_quick.setToolTip(
            self.tr(
                "Create a mask from the selected polygons, with the default options"
            )
        )
        self.act_quick.triggered.connect(self.quick_mask)
        self.act_help = QAction(self.tr("Documentation"), window)
        self.act_help.triggered.connect(show_help)
        self.actions = [self.act_masks, self.act_quick, self.act_help]
        for action in self.actions:
            self.iface.addPluginToMenu(MENU, action)

        button = QToolButton()
        button.setAutoRaise(True)
        menu = QMenu(button)
        menu.addActions(self.actions)
        button.setMenu(menu)
        button.setDefaultAction(self.act_masks)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)
        self.tool_action = self.iface.pluginToolBar().addWidget(button)

        self.manager.connect_signals()
        self.atlas.connect_signals()
        canvas = self.iface.mapCanvas()
        canvas.selectionChanged.connect(self.update_actions)
        canvas.currentLayerChanged.connect(self.update_actions)
        # emitted once the memory layers were read by their own plugin, unlike
        # QgsProject.readProject
        self.iface.projectRead.connect(self.on_project_read)
        QgsProject.instance().cleared.connect(self.atlas.reset)

        # plugin loaded or reloaded while a project is open
        self.on_project_read()
        self.update_actions()
        self.check_original_plugin()

    def unload(self):
        global aeag_mask_instance
        if self.dialog is not None:
            self.dialog.cleanup()
            self.dialog = None
        for action in self.actions:
            self.iface.removePluginMenu(MENU, action)
            action.deleteLater()
        self.iface.pluginToolBar().removeAction(self.tool_action)
        self.tool_action.deleteLater()

        canvas = self.iface.mapCanvas()
        canvas.selectionChanged.disconnect(self.update_actions)
        canvas.currentLayerChanged.disconnect(self.update_actions)
        self.iface.projectRead.disconnect(self.on_project_read)
        QgsProject.instance().cleared.disconnect(self.atlas.reset)
        self.atlas.disconnect_signals()
        self.manager.disconnect_signals()
        self.functions.unregister()
        if self.translator is not None:
            QCoreApplication.removeTranslator(self.translator)
        if aeag_mask_instance is self:
            aeag_mask_instance = None

    def check_original_plugin(self):
        """The original plugin, in the folder "mask", defines the same functions"""
        # the plugins are still being loaded: the list of active ones is not complete
        enabled = QgsSettings().value("PythonPlugins/mask", False, type=bool)
        if enabled and "mask" in utils.available_plugins:
            self.iface.messageBar().pushMessage(
                TITLE,
                self.tr(
                    "The original Mask plugin is also active and conflicts with this "
                    "one. Uninstall or disable it, then restart QGIS."
                ),
                Qgis.MessageLevel.Warning,
                0,
            )

    def on_project_read(self):
        self.atlas.reset()
        incomplete = self.manager.load()
        if incomplete:
            self.iface.messageBar().pushMessage(
                TITLE,
                self.tr(
                    "The options of {} were saved by an old version and cannot be "
                    "read. The area was kept, check the other options."
                ).format(", ".join(incomplete)),
                Qgis.MessageLevel.Warning,
            )

    def update_actions(self, *_):
        layer = self.iface.activeLayer()
        self.act_quick.setEnabled(
            # without any selection, the whole layer can be used
            self.manager.can_mask(layer)
        )

    def run(self, *_):
        """Open the window"""
        if self.dialog is None:
            self.dialog = MaskDialog(self.iface, self.manager)
        self.dialog.open_window()

    def quick_mask(self, *_):
        crs, geometries, reason = polygons_to_mask(
            self.manager, self.iface.activeLayer(), self.iface.mainWindow()
        )
        if not geometries:
            if reason:
                self.iface.messageBar().pushMessage(
                    TITLE, reason, Qgis.MessageLevel.Info
                )
            return
        try:
            self.do(crs, geometries, new_mask=True)
        except MaskError as e:
            self.iface.messageBar().pushMessage(
                TITLE, str(e), Qgis.MessageLevel.Warning
            )

    def _new_parameters(self):
        parameters = MaskParameters.user_defaults()
        # several masks on the same atlas feature would be useless
        if any(m.parameters.do_atlas_interaction for m in self.manager.masks()):
            parameters.do_atlas_interaction = False
        return parameters

    def _new_name(self):
        names = {m.layer.name() for m in self.manager.masks()}
        base = self.tr("Mask")
        name, i = base, 2
        while name in names:
            name, i = f"{base} {i}", i + 1
        return name

    def do(self, crs=None, poly=None, name=None, layer_id=None, new_mask=False):
        """See the function do() of this module"""
        masks = self.manager.masks()
        mask = None
        if layer_id is not None:
            mask = self.manager.mask(layer_id)
            if mask is None:
                raise MaskError(
                    self.tr("{} is not the id of a mask layer.").format(layer_id)
                )
        elif masks and not new_mask:
            mask = masks[0]

        geometries = list(poly or [])
        if not geometries:
            layer = self.iface.activeLayer()
            if layer is not None and self.manager.mask(layer.id()) is None:
                crs, geometries = selected_polygons(layer)
        if mask is not None:
            self.manager.update(mask, None, geometries or None, crs, name)
        elif geometries:
            mask = self.manager.create(
                name or self._new_name(),
                crs or QgsProject.instance().crs(),
                geometries,
                self._new_parameters(),
            )
        else:
            self.iface.messageBar().pushMessage(
                TITLE,
                self.tr("Select at least one polygon in the active layer first."),
                Qgis.MessageLevel.Info,
            )
            return None

        canvas = self.iface.mapCanvas()
        show_mask(canvas, mask)
        canvas.refresh()
        return mask.layer
