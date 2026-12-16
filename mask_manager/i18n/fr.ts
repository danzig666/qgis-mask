<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE TS>
<TS version="2.1" language="fr">
<context>
    <name>InMaskFunction</name>
    <message>
        <location filename="..\logic\expressions.py" line="77" />
        <source>&lt;h1&gt;in_mask function&lt;/h1&gt;
Returns true if the current feature is inside the mask, or if the mask is not visible.&lt;br/&gt;
The spatial test is chosen in the mask window. The function can be used to filter
labels, or to keep only the legend items that are visible inside the mask.
&lt;h2&gt;Arguments&lt;/h2&gt;
EPSG code of the evaluated features (0: coordinate system of the layer)&lt;br/&gt;
Optional: ids of the mask layers to use. By default, all the visible masks.
&lt;h2&gt;Return value&lt;/h2&gt;
true/false
&lt;h2&gt;Usage&lt;/h2&gt;
in_mask(2154)&lt;br/&gt;
in_mask(2154, 'Mask_cc0d2b12')</source>
        <translation>&lt;h1&gt;Fonction in_mask&lt;/h1&gt;
Renvoie vrai si l'entité courante est à l'intérieur du masque, ou si le masque n'est pas visible.&lt;br/&gt;
Le test spatial est choisi dans la fenêtre des masques. La fonction permet de filtrer les
étiquettes, ou de ne garder que les éléments de légende visibles dans le masque.
&lt;h2&gt;Arguments&lt;/h2&gt;
Code EPSG des entités évaluées (0 : système de coordonnées de la couche)&lt;br/&gt;
Optionnel : identifiants des couches de masque à utiliser. Par défaut, tous les masques visibles.
&lt;h2&gt;Valeur de retour&lt;/h2&gt;
vrai/faux
&lt;h2&gt;Utilisation&lt;/h2&gt;
in_mask(2154)&lt;br/&gt;
in_mask(2154, 'Mask_cc0d2b12')</translation>
    </message>
</context><context>
    <name>Mask</name>
    <message>
        <location filename="..\logic\layer_io.py" line="80" />
        <source>Cannot write the mask to its layer: {}</source>
        <translation>Impossible d'écrire le masque dans sa couche : {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="90" />
        <source>Unknown file format: {}</source>
        <translation>Format de fichier inconnu : {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="136" />
        <source>Cannot save the mask: {}</source>
        <translation>Impossible d'enregistrer le masque : {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="141" />
        <source>The saved mask cannot be read. Check file name, format and extension.</source>
        <translation>Le masque enregistré est illisible. Vérifiez le nom du fichier, le format et l'extension.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="52" />
        <source>The mask needs at least one polygon.</source>
        <translation>Le masque a besoin d'au moins un polygone.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="60" />
        <source>The resulting mask is empty. Check the polygons and the buffer.</source>
        <translation>Le masque obtenu est vide. Vérifiez les polygones et le tampon.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="77" />
        <source>Cannot transform the polygons to {}: {}</source>
        <translation>Impossible de transformer les polygones vers {} : {}</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="72" />
        <source>Cannot load this style: {}</source>
        <translation>Impossible de charger ce style : {}</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="77" />
        <source>This style cannot be used for a mask.</source>
        <translation>Ce style ne peut pas être utilisé pour un masque.</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="86" />
        <source>Cannot save this style: {}</source>
        <translation>Impossible d'enregistrer ce style : {}</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="19" />
        <source>Select polygons, or make a polygon layer active, first.</source>
        <translation>Sélectionnez d'abord des polygones, ou activez une couche de polygones.</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="30" />
        <source>Use the whole layer?</source>
        <translation>Utiliser toute la couche ?</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="31" />
        <source>No polygon is selected.

Use the whole layer “{}” as mask? (number of polygons: {})</source>
        <translation>Aucun polygone n'est sélectionné.

Utiliser toute la couche « {} » comme masque ? (nombre de polygones : {})</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="43" />
        <source>This layer does not contain any polygon.</source>
        <translation>Cette couche ne contient aucun polygone.</translation>
    </message>
</context><context>
    <name>MaskDialog</name>
    <message>
        <location filename="..\ui\mask_dialog.py" line="100" />
        <source>Masks</source>
        <translation>Masques</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="135" />
        <source>Add a mask from the selected polygons or the whole layer</source>
        <translation>Ajouter un masque à partir des polygones sélectionnés ou de toute la couche</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="140" />
        <source>Duplicate this mask</source>
        <translation>Dupliquer ce masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="144" />
        <source>Zoom to this mask</source>
        <translation>Zoomer sur ce masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="147" />
        <source>Remove this mask</source>
        <translation>Supprimer ce masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="162" />
        <source>Area</source>
        <translation>Emprise</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="164" />
        <source>Style</source>
        <translation>Style</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="167" />
        <source>Labels</source>
        <translation>Étiquettes</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="170" />
        <source>Advanced</source>
        <translation>Avancé</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="174" />
        <source>Select one or several polygons on the map, then click on + to create a mask. Without any selection, the whole active layer can be used.

This window can stay open in the meantime.</source>
        <translation>Sélectionnez un ou plusieurs polygones sur la carte, puis cliquez sur + pour créer un masque. Sans sélection, toute la couche active peut être utilisée.

Cette fenêtre peut rester ouverte pendant ce temps.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="206" />
        <source>Defaults</source>
        <translation>Défauts</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="209" />
        <source>Save these options as defaults</source>
        <translation>Enregistrer ces options par défaut</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="210" />
        <source>Load the default options</source>
        <translation>Charger les options par défaut</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="211" />
        <source>Forget my defaults</source>
        <translation>Oublier mes options par défaut</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="247" />
        <source>Add the selection</source>
        <translation>Ajouter la sélection</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="253" />
        <source>Polygons</source>
        <translation>Polygones</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="263" />
        <source>Buffer</source>
        <translation>Tampon</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="270" />
        <source>A negative distance shrinks the mask area</source>
        <translation>Une distance négative réduit l'emprise du masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="277" />
        <source>Number of segments used to draw a quarter of circle</source>
        <translation>Nombre de segments pour dessiner un quart de cercle</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="281" />
        <source>Distance</source>
        <translation>Distance</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="282" />
        <source>Segments</source>
        <translation>Segments</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="287" />
        <source>Name</source>
        <translation>Nom</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="301" />
        <source>Only show the labels of these layers inside the mask:</source>
        <translation>N'afficher les étiquettes de ces couches qu'à l'intérieur du masque :</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="306" />
        <source>Select all</source>
        <translation>Tout sélectionner</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="308" />
        <source>Unselect all</source>
        <translation>Tout désélectionner</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="318" />
        <source>if they intersect the mask area (exact, slower)</source>
        <translation>s'ils croisent l'emprise du masque (exact, plus lent)</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="319" />
        <source>if their centroid is inside</source>
        <translation>si leur centroïde est à l'intérieur</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="320" />
        <source>if a point on their surface is inside</source>
        <translation>si un point de leur surface est à l'intérieur</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="326" />
        <source>if they intersect the mask area</source>
        <translation>si elles croisent l'emprise du masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="327" />
        <source>if they are entirely inside</source>
        <translation>si elles sont entièrement à l'intérieur</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="331" />
        <source>inside at least one of them</source>
        <translation>à l'intérieur d'au moins l'un d'eux</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="332" />
        <source>inside all of them</source>
        <translation>à l'intérieur de tous</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="334" />
        <source>Used when the labels of a layer are filtered by several visible masks. This option is common to all the masks of the project.</source>
        <translation>Utilisé lorsque les étiquettes d'une couche sont filtrées par plusieurs masques visibles. Cette option est commune à tous les masques du projet.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="346" />
        <source>Show polygon labels</source>
        <translation>Afficher les étiquettes des polygones</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="347" />
        <source>Show line labels</source>
        <translation>Afficher les étiquettes des lignes</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="348" />
        <source>With several masks, show labels</source>
        <translation>Avec plusieurs masques, afficher les étiquettes</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="359" />
        <source>Save the mask layer to a file</source>
        <translation>Enregistrer la couche du masque dans un fichier</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="362" />
        <source>By default the mask is stored in the project</source>
        <translation>Par défaut, le masque est stocké dans le projet</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="374" />
        <source>Save the mask layer as</source>
        <translation>Enregistrer la couche du masque sous</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="379" />
        <source>On-the-fly simplification</source>
        <translation>Simplification à la volée</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="382" />
        <source>Simplify the mask geometry used in expressions (in_mask, $mask_geometry). The displayed mask is not modified.</source>
        <translation>Simplifie la géométrie du masque utilisée dans les expressions (in_mask, $mask_geometry). Le masque affiché n'est pas modifié.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="392" />
        <source>pixels</source>
        <translation>pixels</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="395" />
        <source>Tolerance</source>
        <translation>Tolérance</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="398" />
        <source>Follow the current feature of the layout atlases</source>
        <translation>Suivre l'entité courante des atlas de mise en page</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="491" />
        <source>Not created yet</source>
        <translation>Pas encore créé</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="535" />
        <source>Mask</source>
        <translation>Masque</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="562" />
        <source>“{}” will be removed from the project when you apply.</source>
        <translation>« {} » sera supprimé du projet lorsque vous appliquerez.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="677" />
        <source>Polygons: {}</source>
        <translation>Polygones : {}</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="713" />
        <source>Replace with the selection ({})</source>
        <translation>Remplacer par la sélection ({})</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="720" />
        <source>Selection of the layer “{}”</source>
        <translation>Sélection de la couche « {} »</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="722" />
        <source>Select polygons on the map to change the mask area.</source>
        <translation>Sélectionnez des polygones sur la carte pour modifier l'emprise du masque.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="748" />
        <source>These options will be used for the next masks.</source>
        <translation>Ces options seront utilisées pour les prochains masques.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="769" />
        <source>The next masks will use the options of the plugin.</source>
        <translation>Les prochains masques utiliseront les options de l'extension.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="785" />
        <source>Choose a file where to save the mask.</source>
        <translation>Choisissez un fichier où enregistrer le masque.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="794" />
        <source>Replace file</source>
        <translation>Remplacer le fichier</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="795" />
        <source>{} already exists. Do you want to replace it?</source>
        <translation>{} existe déjà. Voulez-vous le remplacer ?</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="819" />
        <source>Rendering simplification</source>
        <translation>Simplification du rendu</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="820" />
        <source>The exact label filter needs the real geometries, but these layers are simplified when they are drawn:

{}

Disable their simplification?</source>
        <translation>Le filtre exact des étiquettes a besoin des géométries réelles, mais ces couches sont simplifiées lors du rendu :

{}

Désactiver leur simplification ?</translation>
    </message>
</context><context>
    <name>MaskGeometryFunction</name>
    <message>
        <location filename="..\logic\expressions.py" line="33" />
        <source>&lt;h1&gt;$mask_geometry&lt;/h1&gt;
Geometry of the visible mask, in the coordinate system of the mask layer.&lt;br/&gt;
When several masks are visible their geometries are combined, see the labels tab of
the mask window.
&lt;h2&gt;Return value&lt;/h2&gt;
A geometry</source>
        <translation>&lt;h1&gt;$mask_geometry&lt;/h1&gt;
Géométrie du masque visible, dans le système de coordonnées de la couche du masque.&lt;br/&gt;
Lorsque plusieurs masques sont visibles, leurs géométries sont combinées, voir l'onglet
des étiquettes de la fenêtre des masques.
&lt;h2&gt;Valeur de retour&lt;/h2&gt;
Une géométrie</translation>
    </message>
    <message>
        <location filename="..\logic\expressions.py" line="54" />
        <source>&lt;h1&gt;mask_geometry function&lt;/h1&gt;
Geometry of one or several masks, in the coordinate system of the first one.&lt;br/&gt;
&lt;h2&gt;Arguments&lt;/h2&gt;
Ids of the mask layers. Without any id, all the visible masks are used.
&lt;h2&gt;Usage&lt;/h2&gt;
mask_geometry('Mask_cc0d2b12')</source>
        <translation>&lt;h1&gt;Fonction mask_geometry&lt;/h1&gt;
Géométrie d'un ou plusieurs masques, dans le système de coordonnées du premier.&lt;br/&gt;
&lt;h2&gt;Arguments&lt;/h2&gt;
Identifiants des couches de masque. Sans identifiant, tous les masques visibles sont utilisés.
&lt;h2&gt;Utilisation&lt;/h2&gt;
mask_geometry('Mask_cc0d2b12')</translation>
    </message>
</context><context>
    <name>MaskStyleWidget</name>
    <message>
        <location filename="..\ui\style_widget.py" line="78" />
        <source>Mask symbol</source>
        <translation>Symbole du masque</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="85" />
        <source>Click to edit the symbol, use the arrow to change its color</source>
        <translation>Cliquez pour modifier le symbole, utilisez la flèche pour changer sa couleur</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="91" />
        <source>This mask uses an advanced renderer. Choosing a saved symbol will replace it by a single symbol.</source>
        <translation>Ce masque utilise un moteur de rendu avancé. Choisir un symbole enregistré le remplacera par un symbole unique.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="98" />
        <source>All symbology options…</source>
        <translation>Toutes les options de symbologie…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="105" />
        <source>Style</source>
        <translation>Style</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="109" />
        <source>Load style from file…</source>
        <translation>Charger le style depuis un fichier…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="110" />
        <source>Save style to file…</source>
        <translation>Enregistrer le style dans un fichier…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="112" />
        <source>Restore default style</source>
        <translation>Rétablir le style par défaut</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="113" />
        <source>Restore plugin style</source>
        <translation>Rétablir le style de l'extension</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="143" />
        <source>Symbol</source>
        <translation>Symbole</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="146" />
        <source>Opacity</source>
        <translation>Opacité</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="147" />
        <source>Blending mode</source>
        <translation>Mode de fusion</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="149" />
        <source>Saved styles</source>
        <translation>Styles enregistrés</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="204" />
        <source>Only a single symbol can be saved.</source>
        <translation>Seul un symbole unique peut être enregistré.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="213" />
        <source>A symbol named “{}” already exists.</source>
        <translation>Un symbole nommé « {} » existe déjà.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="241" />
        <source>Load style</source>
        <translation>Charger le style</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="255" />
        <location filename="..\ui\style_widget.py" line="243" />
        <source>QGIS layer style</source>
        <translation>Style de couche QGIS</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="253" />
        <source>Save style</source>
        <translation>Enregistrer le style</translation>
    </message>
</context><context>
    <name>RendererDialog</name>
    <message>
        <location filename="..\ui\style_widget.py" line="41" />
        <source>Mask symbology</source>
        <translation>Symbologie du masque</translation>
    </message>
</context><context>
    <name>aeag_mask</name>
    <message>
        <location filename="..\aeag_mask.py" line="96" />
        <source>Masks…</source>
        <translation>Masques…</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="97" />
        <source>Create and edit the masks of the project</source>
        <translation>Créer et modifier les masques du projet</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="99" />
        <source>Mask the selected polygons</source>
        <translation>Masquer autour des polygones sélectionnés</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="101" />
        <source>Create a mask from the selected polygons, with the default options</source>
        <translation>Créer un masque à partir des polygones sélectionnés, avec les options par défaut</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="106" />
        <source>Documentation</source>
        <translation>Documentation</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="167" />
        <source>The original Mask plugin is also active and conflicts with this one. Uninstall or disable it, then restart QGIS.</source>
        <translation>L'extension Mask d'origine est aussi active et entre en conflit avec celle-ci. Désinstallez-la ou désactivez-la, puis redémarrez QGIS.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="181" />
        <source>The options of {} were saved by an old version and cannot be read. The area was kept, check the other options.</source>
        <translation>Les options de {} ont été enregistrées par une ancienne version et sont illisibles. L'emprise a été conservée, vérifiez les autres options.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="227" />
        <source>Mask</source>
        <translation>Masque</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="241" />
        <source>{} is not the id of a mask layer.</source>
        <translation>{} n'est pas l'identifiant d'une couche de masque.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="263" />
        <source>Select at least one polygon in the active layer first.</source>
        <translation>Sélectionnez d'abord au moins un polygone dans la couche active.</translation>
    </message>
</context></TS>