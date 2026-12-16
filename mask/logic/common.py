"""Small helpers shared by the whole plugin."""

from qgis.core import Qgis, QgsMessageLog
from qgis.PyQt.QtCore import QCoreApplication

LOG_TAG = "Mask"

# translate("Mask", "text"): this form is the one that pylupdate recognizes
translate = QCoreApplication.translate


class MaskError(Exception):
    """An error whose message is meant to be shown to the user."""


def log(message, level=Qgis.MessageLevel.Warning):
    QgsMessageLog.logMessage(str(message), LOG_TAG, level)
