from qgis.core import QgsSettings
from qgis.PyQt.QtCore import QLocale, QUrl
from qgis.PyQt.QtGui import QDesktopServices

from ..__about__ import DIR_PLUGIN_ROOT


def plugin_locale():
    return QgsSettings().value("locale/userLocale", QLocale().name())[0:2]


def show_help():
    """Open the help in the language of QGIS, in English by default"""
    path = DIR_PLUGIN_ROOT / "doc" / f"index-{plugin_locale()}.html"
    if not path.exists():
        path = DIR_PLUGIN_ROOT / "doc" / "index-en.html"
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
