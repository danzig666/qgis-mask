"""Expression functions added to QGIS."""

from qgis.core import QgsExpression, QgsExpressionFunction
from qgis.PyQt.QtCore import QCoreApplication


class _MaskFunction(QgsExpressionFunction):
    USES_GEOMETRY = False

    def __init__(self, manager, name, params, help_text):
        super().__init__(name, params, "Python", help_text)
        self.manager = manager

    # The result depends on the map and (for in_mask) on the geometry of the feature,
    # but never on attributes: do not let QGIS fetch them all, as it does by default.
    # Without any attribute QGIS would take the function for a constant.
    def isStatic(self, node, parent, context):
        return False

    def referencedColumns(self, node):
        return set()

    def usesGeometry(self, node):
        return self.USES_GEOMETRY


class CurrentMaskGeometryFunction(_MaskFunction):
    def __init__(self, manager):
        super().__init__(
            manager,
            "$mask_geometry",
            0,
            QCoreApplication.translate(
                "MaskGeometryFunction",
                """<h1>$mask_geometry</h1>
Geometry of the visible mask, in the coordinate system of the mask layer.<br/>
When several masks are visible their geometries are combined, see the labels tab of
the mask window.
<h2>Return value</h2>
A geometry""",
            ),
        )

    def func(self, values, context, parent, node):
        return self.manager.snapshot.mask_geometry(context)


class MaskGeometryFunction(_MaskFunction):
    def __init__(self, manager):
        super().__init__(
            manager,
            "mask_geometry",
            -1,
            QCoreApplication.translate(
                "MaskGeometryFunction",
                """<h1>mask_geometry function</h1>
Geometry of one or several masks, in the coordinate system of the first one.<br/>
<h2>Arguments</h2>
Ids of the mask layers. Without any id, all the visible masks are used.
<h2>Usage</h2>
mask_geometry('Mask_cc0d2b12')""",
            ),
        )

    def func(self, values, context, parent, node):
        return self.manager.snapshot.mask_geometry(context, [str(v) for v in values])


class InMaskFunction(_MaskFunction):
    USES_GEOMETRY = True

    def __init__(self, manager):
        super().__init__(
            manager,
            "in_mask",
            -1,
            QCoreApplication.translate(
                "InMaskFunction",
                """<h1>in_mask function</h1>
Returns true if the current feature is inside the mask, or if the mask is not visible.<br/>
The spatial test is chosen in the mask window. The function can be used to filter
labels, or to keep only the legend items that are visible inside the mask.
<h2>Arguments</h2>
EPSG code of the evaluated features (0: coordinate system of the layer)<br/>
Optional: ids of the mask layers to use. By default, all the visible masks.
<h2>Return value</h2>
true/false
<h2>Usage</h2>
in_mask(2154)<br/>
in_mask(2154, 'Mask_cc0d2b12')""",
            ),
        )

    def func(self, values, context, parent, node):
        srid = values[0] if values else 0
        return self.manager.snapshot.in_mask(
            context, srid, [str(v) for v in values[1:]]
        )


class ExpressionFunctions:
    def __init__(self, manager):
        # QGIS does not own the functions: keep a reference as long as registered
        self._functions = [
            CurrentMaskGeometryFunction(manager),
            MaskGeometryFunction(manager),
            InMaskFunction(manager),
        ]

    def register(self):
        for function in self._functions:
            QgsExpression.registerFunction(function)

    def unregister(self):
        for function in self._functions:
            QgsExpression.unregisterFunction(function.name())
