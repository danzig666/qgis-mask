# {{ title }} - Documentation

> **Author and contributors:** {{ author }}
>
> **Version:** {{ version }}
>
> **Source code:** {{ repo_url }}

```{toctree}
---
maxdepth: 1
caption: Others
---
On QGIS Plugins repository <https://plugins.qgis.org/plugins/mask/>
```

## English version

### **About**

That tool is designed to help users to quickly generate cartographic masking layer to enlight an area of interest.  

Please notify any issue or enhancement request [here](https://github.com/danzig666/qgis-mask/issues)

### **How to use it ?**

Select one or several polygons, then click on the toolbar button to open the *Masks* window. It lists the masks of the project: **+** adds one from the selection or, if nothing is selected, from the whole active layer. The window can stay open while you select other polygons.

For each mask you can change:

  - **Area**: polygons (replaced or extended by the selection) and buffer
  - **Style**: with the symbol editor and the style library of QGIS, all the symbology options, or .qml files. Default is an inverted polygon renderer with a plain white fill
  - **Labels**: layers whose labels are only shown inside the mask
  - **Advanced**: atlas, simplification, storage (project or any OGR file)

Masks are identified by the id of their layer, so they can be renamed freely.

### **Mask and labels**

The configuration interface allows you to fine-tune the filtering of the labels, by adding for you the expression `in_mask()` in the property 'show label' of the corresponding layers. An expression that was already there is kept.

- `in_mask(2154)`: inside the visible masks. The argument is the EPSG code of the features, 0 for the one of their layer
- `in_mask(2154, 'Mask_cc0d2b12')`: inside the masks with these layer ids
- `$mask_geometry`, `mask_geometry('Mask_cc0d2b12')`: geometry of the visible masks, or of the given ones

When several visible masks filter the same layer, an option of the labels tab shows the labels inside at least one of them (default) or inside all of them.

Labels will be filtered according to whether the geometry is contained within or crosses the mask.

![tuto-labels](https://raw.githubusercontent.com/aeag/mask/master/docs/static/mask-labels.gif)

But the positioning chosen by the labelling engine is not known, so is not taken into account. And in the case of large linear objects, or polygons, labels may appear outside the mask (the object intersects the mask).

![longline](static/mask-label-longline.png)

The solution to this problem is to use the label geometry generator (‘position’ tab), and use an expression like :

```python
 case when is_layer_visible( 'Mask_cc0d2b12' /*layer id*/)
    then intersection( $geometry, $mask_geometry)
    else $geometry
 end
```

![generator](static/mask-label-expression.png)

Mask activated, only the interection will be used, otherwise the original geometry will be used.

### **Mask and Atlas generation**

When a mask is defined, the cover layer used by atlas (cf. layouts) uses it, the geometry of the mask then takes the form of the current entity.
Its own area is restored when the atlas preview is turned off, or when the layout window is closed. Each mask has an option to follow the atlas or not.

Remember to define extent 'controlled by the atlas', on the map object.

![tuto-atlas](https://raw.githubusercontent.com/aeag/mask/master/docs/static/mask-atlas.gif)


### **Advanced usage**

You can trigger the creation of masks from the python console, or from a other plugin.

```python
# import plugin
from mask_manager import aeag_mask
# Classic call (updates the first mask of the project if there is one) : mask the selected features
aeag_mask.do()

# advanced call : custom geometry
sr = QgsCoordinateReferenceSystem()
sr.createFromSrid(2154)
geom = QgsGeometry.fromWkt("POLYGON((356419 6120047, 1051423 6120047, 1051423 6595985, 356419 6595985, 356419 6120047))")
aeag_mask.do(sr, { geom }, "MyMask")

# update a given mask, or create another one
layer = aeag_mask.do(sr, [geom], "MyMask", new_mask=True)
aeag_mask.do(sr, [geom], layer_id=layer.id())
```

### **An alternative, to combine mask and Atlas without plugin (3.x)**

The principle is to use the renderer "inverted polygons" + "Rule-based" to filter the current mask feature, with the style "Shapeburst fill".

The 'mask' filter of the rule :
`attribute($currentfeature, 'the_primary_key_field') = attribute(@atlas_feature , 'the_primary_key_field')`

The label layer filter if neaded :
`contains(@atlas_geometry, $geometry)`

## En Français

### **À propos**

Cet outil a été développé pour aider les utilisateurs à générer rapidement des couches de masque pour mettre en évidence une zone d'intérêt.

Merci de notifier tout problème ou demande d'évolution [ici](https://github.com/danzig666/qgis-mask/issues)

### **Comment l'utiliser ?**

Sélectionnez un ou plusieurs polygones, puis cliquez sur le bouton de la barre d'outils pour ouvrir la fenêtre *Masques*. Elle liste les masques du projet : **+** en ajoute un à partir de la sélection ou, si rien n'est sélectionné, de toute la couche active. La fenêtre peut rester ouverte pendant que vous sélectionnez d'autres polygones.

Pour chaque masque vous pouvez modifier :

  - **Emprise** : polygones (remplacés ou complétés par la sélection) et tampon
  - **Style** : avec l'éditeur de symbole et la bibliothèque de styles de QGIS, toutes les options de symbologie, ou des fichiers .qml. Par défaut : polygone inversé avec un fond blanc uni
  - **Étiquettes** : couches dont les étiquettes ne sont affichées que dans le masque
  - **Avancé** : atlas, simplification, stockage (projet ou fichier OGR)

Les masques sont identifiés par l'identifiant de leur couche, ils peuvent donc être renommés librement.

### **Le masque et les étiquettes**

L'interface de configuration vous permet de régler finement le filtrage des étiquettes, en ajoutant pour vous l'expression `in_mask()` dans la propriété 'montrer l'étiquette' des couches correspondantes. Une expression déjà présente est conservée.

- `in_mask(2154)` : à l'intérieur des masques visibles. L'argument est le code EPSG des entités, 0 pour celui de leur couche
- `in_mask(2154, 'Mask_cc0d2b12')` : à l'intérieur des masques ayant ces identifiants de couche
- `$mask_geometry`, `mask_geometry('Mask_cc0d2b12')` : géométrie des masques visibles, ou de ceux indiqués

Lorsque plusieurs masques visibles filtrent la même couche, une option affiche les étiquettes à l'intérieur d'au moins l'un d'eux (par défaut) ou de tous.

Les étiquettes vont être filtrés selon que la géométrie est contenue ou croise le masque.

![tuto-labels](https://raw.githubusercontent.com/aeag/mask/master/docs/static/mask-labels.gif)

Mais le positionnement choisi par le moteur d'étiquetage n'est pas connu, donc non pris en compte. Et dans le cas de grands objets linéaires, ou polygones, des étiquettes peuvent aparaître en dehors du masque (l'objet intersecte le masque).

![longline](static/mask-label-longline.png)

La solution pour y remédier est d'exploiter le générateur de géométrie de l'étiquetage (onglet 'position'), et d'utiliser une expression comme :

```python
 case when is_layer_visible( 'Mask_cc0d2b12' /*layer id*/)
    then intersection( $geometry, $mask_geometry)
    else $geometry
 end
```

Masque activé, seule l'interection sera exploitée, la géométrie originale sera utilisée sinon.

![intersection](static/mask-label-expression.png)

### **Le masque et la production d'atlas**

Lorsqu'un masque est défini, la couche de couverture exploitée par l'atlas (cf. les mises en page) exploite celui-ci, la géométrie du masque prend alors la forme de l'entité courante.  
Son emprise est rétablie lorsque l'aperçu de l'atlas est désactivé ou que la mise en page est fermée. Chaque masque a une option pour suivre ou non l'atlas.

Pensez à définir une emprise 'contrôlée par l'atlas', au niveau de l'objet carte.

![tuto-atlas](https://raw.githubusercontent.com/aeag/mask/master/docs/static/mask-atlas.gif)

### **Usage avancé**

La création d'un masque peut s'effectuer par un appel à la fonction `do()`, de sorte que la génération de masque peut être pilotée par d'autres plugins.

```python
# import du plugin
from mask_manager import aeag_mask
# Appel simple afin de masquer les entités sélectionnées
aeag_mask.do()

# Construction d'un masque de forme personnalisée
sr = QgsCoordinateReferenceSystem()
sr.createFromSrid(2154)
geom = QgsGeometry.fromWkt("POLYGON((356419 6120047, 1051423 6120047, 1051423 6595985, 356419 6595985, 356419 6120047))")
aeag_mask.do(sr, { geom }, "MyMask")

# mettre à jour un masque donné, ou en créer un autre
layer = aeag_mask.do(sr, [geom], "MyMask", new_mask=True)
aeag_mask.do(sr, [geom], layer_id=layer.id())
```

### **Une alternative, pour utiliser le masque avec un atlas, sans ce plugin**

Le principe est d'utiliser le rendu 'polygone inversé' sur une couche qui nous servira de couverture d'atlas et de masque, de filtrer selon des règles...

Le filtrage des entité :
`attribute($currentfeature, 'nom_de_colonne_cle_primaire') = attribute(@atlas_feature , 'nom_de_colonne_cle_primaire')`

Le filtrage des étiquettes si besoin :
`contains(@atlas_geometry, $geometry)`
