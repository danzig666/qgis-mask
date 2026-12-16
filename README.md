<p align="center"><img src="docs/static/mask_icon.png" width="128" alt="Mask Manager icon"></p>

# Mask Manager, a QGIS plugin

Highlight an area of interest: select polygons, and everything around them is covered by a mask. Labels can be limited to the same area.

**[Download the latest release](https://github.com/danzig666/qgis-mask/releases/latest)** · QGIS 3.40 or later, including QGIS 4 · [En français](#en-français) · [Magyarul](#magyarul)

| Select polygons | Get a mask |
| --- | --- |
| ![Selected polygons](docs/static/screenshots/selection.png) | ![The resulting mask](docs/static/screenshots/result.png) |

> This repository is a fork of [aeag/mask](https://github.com/aeag/mask), the original Mask plugin. Mask Manager is published here only, not in the official QGIS plugin repository.

## Features

- **Several masks in a project**, each with its own area, style and label filter
- **Standard QGIS styling**: symbol editor, saved styles, full symbology options, `.qml` files
- **Label filtering**: only show the labels that are inside the mask
- **Atlas support**: a mask can follow the current feature of a layout atlas
- **Buffer** around the selected polygons
- **Storage** in the project, or in a file (GeoPackage, Shapefile…)
- **Expressions and Python API** for advanced uses
- Interface in English, French and Hungarian

## Installation

1. Uninstall the original *Mask* plugin, or *Mask Manager* 2.1 or older, if you have it. Your projects and options are kept.
2. Download `mask-manager-2.3.0.zip` from the [releases page](https://github.com/danzig666/qgis-mask/releases/latest).
3. In QGIS, open *Plugins > Manage and Install Plugins… > Install from ZIP* and choose the file.

Both plugins define the `in_mask()` function, so they must not be active at the same time. Scripts written for the original plugin have to use `from mask_manager import aeag_mask`.

Projects made with version 1.13 open normally, but once a mask is modified with version 2, older versions cannot read it any more.

## Usage

1. Select one or several polygons in a layer.
2. Click on the Mask Manager button of the plugins toolbar. The first mask is prepared from the selection; use **+** to add others. If nothing is selected, the plugin offers to use the whole active polygon layer.
3. Adjust the options, then click on *Apply*.

The window can stay open while you select other polygons on the map. An asterisk marks the masks that have changes to apply. The arrow of the toolbar button has a shortcut, *Mask the selected polygons*, that uses your default options without opening the window.

### Area

Name the mask, replace or extend its polygons with the current selection, and add a buffer. A negative distance shrinks the area.

![Area tab](docs/static/screenshots/area.png)

### Style

A new mask is plain white. Click on the symbol to edit it, or pick one of your saved styles. The *Style* menu loads and saves `.qml` files, and the style of any polygon layer can be used.

![Style tab](docs/static/screenshots/style.png)

*All symbology options* opens the same page as the layer properties:

![Symbology options](docs/static/screenshots/symbology.png)

A mask is also a regular layer: the layer styling panel works too.

### Labels

Choose the layers whose labels are only shown inside the mask. If you already use the *Show label* property of a layer, your expression is kept.

![Labels tab](docs/static/screenshots/labels.png)

### Several masks

Masks can be combined, for example a project area and a core zone, here with some transparency. When several visible masks filter the same layer, show the labels inside at least one of them, or inside all of them.

![Two masks](docs/static/screenshots/two-masks.png)

## Expressions

| Expression | Result |
| --- | --- |
| `in_mask(0)` | Is the feature inside the visible masks? |
| `in_mask(0, 'layer_id')` | Is it inside this mask? Several ids can be given. |
| `$mask_geometry` | Geometry of the visible masks |
| `mask_geometry('layer_id')` | Geometry of this mask |

The first argument of `in_mask` is the EPSG code of the features, or 0 for the one of their layer. Masks are identified by the id of their layer, shown in the tooltip of the list of masks, so they can be renamed freely. Geometries are in the coordinate system of the mask.

## Python

```python
from mask_manager import aeag_mask

# mask the selected polygons (updates the first mask of the project, if any)
layer = aeag_mask.do()

# add a mask from a geometry
crs = QgsCoordinateReferenceSystem("EPSG:2154")
geom = QgsGeometry.fromWkt("POLYGON((356419 6120047, 1051423 6120047, 1051423 6595985, 356419 6595985, 356419 6120047))")
layer = aeag_mask.do(crs, [geom], "My mask", new_mask=True)

# update it
aeag_mask.do(crs, [geom.buffer(1000, 5)], layer_id=layer.id())
```

More details in the [documentation](docs/index.md).

## Development

Run the tests with the Python of QGIS, for instance on Windows:

```
"C:\Program Files\QGIS 4.4.0\bin\python-qgis.bat" tests\test_mask.py
```

## En français

Mettez en valeur une zone d'intérêt : sélectionnez des polygones, et un masque recouvre tout ce qui les entoure. Les étiquettes peuvent être limitées à la même zone.

Un projet peut contenir plusieurs masques, chacun avec son emprise, son style et son filtre d'étiquettes. Un masque peut suivre l'entité courante d'un atlas. L'extension nécessite QGIS 3.40 ou plus récent, et son interface est traduite en français.

Pour l'installer, désinstallez d'abord l'extension *Mask* d'origine, téléchargez le fichier zip de la [dernière version](https://github.com/danzig666/qgis-mask/releases/latest), puis utilisez *Installer depuis un ZIP* dans le gestionnaire d'extensions. Le mode d'emploi se trouve dans la [documentation](docs/index.md#en-français).

## Magyarul

Emelje ki az érdeklődési területet: válasszon ki poligonokat, és maszk takar el mindent körülöttük. A címkék is korlátozhatók ugyanerre a területre.

Egy projektben több maszk is lehet, mindegyik saját területtel, stílussal és címkeszűréssel. Egy maszk követheti az atlasz aktuális elemét. A bővítményhez QGIS 3.40 vagy újabb szükséges, a felülete és a súgója magyarul is elérhető.

Telepítéshez először távolítsa el az eredeti *Mask* bővítményt, töltse le a [legújabb kiadás](https://github.com/danzig666/qgis-mask/releases/latest) zip fájlját, majd a bővítménykezelőben válassza a *Telepítés ZIP-ből* lehetőséget.

## Credits

Original authors: Hugo Mercier ([mhugo](https://github.com/mhugo), Oslandia), Xavier Culos ([xcaeag](https://github.com/xcaeag), Agence de l'eau Adour-Garonne) and Régis Haubourg ([haubourg](https://github.com/haubourg)). The original plugin was funded by the [Agence de l'eau Adour-Garonne](https://eau-adour-garonne.fr).

## License

GNU General Public License, version 2 or later. See [LICENSE](mask_manager/LICENSE).
