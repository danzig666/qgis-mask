<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE TS>
<TS version="2.1" language="hu">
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
        <translation>&lt;h1&gt;in_mask függvény&lt;/h1&gt;
Igaz értéket ad, ha az aktuális elem a maszkon belül van, vagy ha a maszk nem látható.&lt;br/&gt;
A térbeli vizsgálat módja a maszkok ablakában választható ki. A függvénnyel szűrhetők a
címkék, vagy a jelmagyarázat a maszkon belül látható elemekre.
&lt;h2&gt;Argumentumok&lt;/h2&gt;
A vizsgált elemek EPSG kódja (0: a réteg koordináta-rendszere)&lt;br/&gt;
Nem kötelező: a használandó maszk rétegek azonosítói. Alapesetben az összes látható maszk.
&lt;h2&gt;Visszatérési érték&lt;/h2&gt;
igaz/hamis
&lt;h2&gt;Használat&lt;/h2&gt;
in_mask(23700)&lt;br/&gt;
in_mask(23700, 'Mask_cc0d2b12')</translation>
    </message>
</context><context>
    <name>Mask</name>
    <message>
        <location filename="..\logic\layer_io.py" line="80" />
        <source>Cannot write the mask to its layer: {}</source>
        <translation>A maszk nem írható a rétegébe: {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="90" />
        <source>Unknown file format: {}</source>
        <translation>Ismeretlen fájlformátum: {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="136" />
        <source>Cannot save the mask: {}</source>
        <translation>A maszk nem menthető: {}</translation>
    </message>
    <message>
        <location filename="..\logic\layer_io.py" line="141" />
        <source>The saved mask cannot be read. Check file name, format and extension.</source>
        <translation>A mentett maszk nem olvasható. Ellenőrizze a fájl nevét, formátumát és kiterjesztését.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="52" />
        <source>The mask needs at least one polygon.</source>
        <translation>A maszkhoz legalább egy poligon szükséges.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="60" />
        <source>The resulting mask is empty. Check the polygons and the buffer.</source>
        <translation>Az eredményül kapott maszk üres. Ellenőrizze a poligonokat és az övezetet.</translation>
    </message>
    <message>
        <location filename="..\logic\mask_manager.py" line="77" />
        <source>Cannot transform the polygons to {}: {}</source>
        <translation>A poligonok nem transzformálhatók ebbe a koordináta-rendszerbe: {}: {}</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="72" />
        <source>Cannot load this style: {}</source>
        <translation>A stílus nem tölthető be: {}</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="77" />
        <source>This style cannot be used for a mask.</source>
        <translation>Ez a stílus nem használható maszkhoz.</translation>
    </message>
    <message>
        <location filename="..\logic\style_tools.py" line="86" />
        <source>Cannot save this style: {}</source>
        <translation>A stílus nem menthető: {}</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="19" />
        <source>Select polygons, or make a polygon layer active, first.</source>
        <translation>Először válasszon ki poligonokat, vagy tegyen aktívvá egy poligon réteget.</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="30" />
        <source>Use the whole layer?</source>
        <translation>Teljes réteg használata?</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="31" />
        <source>No polygon is selected.

Use the whole layer “{}” as mask? (number of polygons: {})</source>
        <translation>Nincs kiválasztott poligon.

A teljes „{}” réteget használja maszkként? (poligonok száma: {})</translation>
    </message>
    <message>
        <location filename="..\ui\whole_layer.py" line="43" />
        <source>This layer does not contain any polygon.</source>
        <translation>Ez a réteg nem tartalmaz poligont.</translation>
    </message>
</context><context>
    <name>MaskDialog</name>
    <message>
        <location filename="..\ui\mask_dialog.py" line="100" />
        <source>Masks</source>
        <translation>Maszkok</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="135" />
        <source>Add a mask from the selected polygons or the whole layer</source>
        <translation>Maszk hozzáadása a kiválasztott poligonokból vagy a teljes rétegből</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="140" />
        <source>Duplicate this mask</source>
        <translation>Maszk megkettőzése</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="144" />
        <source>Zoom to this mask</source>
        <translation>Nagyítás erre a maszkra</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="147" />
        <source>Remove this mask</source>
        <translation>Maszk eltávolítása</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="162" />
        <source>Area</source>
        <translation>Terület</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="164" />
        <source>Style</source>
        <translation>Stílus</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="167" />
        <source>Labels</source>
        <translation>Címkék</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="170" />
        <source>Advanced</source>
        <translation>Speciális</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="174" />
        <source>Select one or several polygons on the map, then click on + to create a mask. Without any selection, the whole active layer can be used.

This window can stay open in the meantime.</source>
        <translation>Válasszon ki egy vagy több poligont a térképen, majd kattintson a + gombra a maszk létrehozásához. Kiválasztás nélkül a teljes aktív réteg is használható.

Ez az ablak közben nyitva maradhat.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="206" />
        <source>Defaults</source>
        <translation>Alapértékek</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="209" />
        <source>Save these options as defaults</source>
        <translation>Beállítások mentése alapértékként</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="210" />
        <source>Load the default options</source>
        <translation>Alapértékek betöltése</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="211" />
        <source>Forget my defaults</source>
        <translation>Saját alapértékek törlése</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="247" />
        <source>Add the selection</source>
        <translation>Kiválasztás hozzáadása</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="253" />
        <source>Polygons</source>
        <translation>Poligonok</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="263" />
        <source>Buffer</source>
        <translation>Övezet</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="270" />
        <source>A negative distance shrinks the mask area</source>
        <translation>Negatív távolság esetén a maszk területe csökken</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="277" />
        <source>Number of segments used to draw a quarter of circle</source>
        <translation>A negyedkör rajzolásához használt szakaszok száma</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="281" />
        <source>Distance</source>
        <translation>Távolság</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="282" />
        <source>Segments</source>
        <translation>Szakaszok</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="287" />
        <source>Name</source>
        <translation>Név</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="301" />
        <source>Only show the labels of these layers inside the mask:</source>
        <translation>Ezeknek a rétegeknek a címkéi csak a maszkon belül jelenjenek meg:</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="306" />
        <source>Select all</source>
        <translation>Összes kiválasztása</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="308" />
        <source>Unselect all</source>
        <translation>Kiválasztás megszüntetése</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="318" />
        <source>if they intersect the mask area (exact, slower)</source>
        <translation>ha metszik a maszk területét (pontos, lassabb)</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="319" />
        <source>if their centroid is inside</source>
        <translation>ha a középpontjuk (centrális) belül van</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="320" />
        <source>if a point on their surface is inside</source>
        <translation>ha a felületük egy pontja belül van</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="326" />
        <source>if they intersect the mask area</source>
        <translation>ha metszik a maszk területét</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="327" />
        <source>if they are entirely inside</source>
        <translation>ha teljes egészükben belül vannak</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="331" />
        <source>inside at least one of them</source>
        <translation>ha legalább az egyiken belül vannak</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="332" />
        <source>inside all of them</source>
        <translation>ha mindegyiken belül vannak</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="334" />
        <source>Used when the labels of a layer are filtered by several visible masks. This option is common to all the masks of the project.</source>
        <translation>Akkor számít, ha egy réteg címkéit több látható maszk is szűri. Ez a beállítás a projekt összes maszkjára közös.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="346" />
        <source>Show polygon labels</source>
        <translation>Poligonok címkéi láthatók,</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="347" />
        <source>Show line labels</source>
        <translation>Vonalak címkéi láthatók,</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="348" />
        <source>With several masks, show labels</source>
        <translation>Több maszknál a címkék láthatók,</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="359" />
        <source>Save the mask layer to a file</source>
        <translation>Maszk réteg mentése fájlba</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="362" />
        <source>By default the mask is stored in the project</source>
        <translation>Alapesetben a maszkot a projekt tárolja</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="374" />
        <source>Save the mask layer as</source>
        <translation>Maszk réteg mentése másként</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="379" />
        <source>On-the-fly simplification</source>
        <translation>Menet közbeni egyszerűsítés</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="382" />
        <source>Simplify the mask geometry used in expressions (in_mask, $mask_geometry). The displayed mask is not modified.</source>
        <translation>A kifejezésekben (in_mask, $mask_geometry) használt maszk geometria egyszerűsítése. A megjelenített maszk nem változik.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="392" />
        <source>pixels</source>
        <translation>pixel</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="395" />
        <source>Tolerance</source>
        <translation>Tűréshatár</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="398" />
        <source>Follow the current feature of the layout atlases</source>
        <translation>Kövesse az elrendezések atlaszának aktuális elemét</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="491" />
        <source>Not created yet</source>
        <translation>Még nincs létrehozva</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="535" />
        <source>Mask</source>
        <translation>Maszk</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="562" />
        <source>“{}” will be removed from the project when you apply.</source>
        <translation>„{}” az alkalmazáskor törlődik a projektből.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="677" />
        <source>Polygons: {}</source>
        <translation>Poligonok: {}</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="713" />
        <source>Replace with the selection ({})</source>
        <translation>Csere a kiválasztásra ({})</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="720" />
        <source>Selection of the layer “{}”</source>
        <translation>Kiválasztás a(z) „{}” rétegen</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="722" />
        <source>Select polygons on the map to change the mask area.</source>
        <translation>A maszk területének módosításához válasszon ki poligonokat a térképen.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="748" />
        <source>These options will be used for the next masks.</source>
        <translation>A következő maszkok ezekkel a beállításokkal készülnek.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="769" />
        <source>The next masks will use the options of the plugin.</source>
        <translation>A következő maszkok a bővítmény alapbeállításaival készülnek.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="785" />
        <source>Choose a file where to save the mask.</source>
        <translation>Adja meg a fájlt, amelybe a maszkot menteni szeretné.</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="794" />
        <source>Replace file</source>
        <translation>Fájl cseréje</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="795" />
        <source>{} already exists. Do you want to replace it?</source>
        <translation>{} már létezik. Lecseréli?</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="819" />
        <source>Rendering simplification</source>
        <translation>Megjelenítés egyszerűsítése</translation>
    </message>
    <message>
        <location filename="..\ui\mask_dialog.py" line="820" />
        <source>The exact label filter needs the real geometries, but these layers are simplified when they are drawn:

{}

Disable their simplification?</source>
        <translation>A pontos címkeszűréshez a valódi geometriákra van szükség, de ezek a rétegek rajzoláskor egyszerűsítve jelennek meg:

{}

Kikapcsolja az egyszerűsítésüket?</translation>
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
A látható maszk geometriája, a maszk réteg koordináta-rendszerében.&lt;br/&gt;
Ha több maszk látható, a geometriájuk egyesítve szerepel, lásd a maszkok ablakának
Címkék lapját.
&lt;h2&gt;Visszatérési érték&lt;/h2&gt;
Geometria</translation>
    </message>
    <message>
        <location filename="..\logic\expressions.py" line="54" />
        <source>&lt;h1&gt;mask_geometry function&lt;/h1&gt;
Geometry of one or several masks, in the coordinate system of the first one.&lt;br/&gt;
&lt;h2&gt;Arguments&lt;/h2&gt;
Ids of the mask layers. Without any id, all the visible masks are used.
&lt;h2&gt;Usage&lt;/h2&gt;
mask_geometry('Mask_cc0d2b12')</source>
        <translation>&lt;h1&gt;mask_geometry függvény&lt;/h1&gt;
Egy vagy több maszk geometriája, az első maszk koordináta-rendszerében.&lt;br/&gt;
&lt;h2&gt;Argumentumok&lt;/h2&gt;
A maszk rétegek azonosítói. Azonosító nélkül az összes látható maszk.
&lt;h2&gt;Használat&lt;/h2&gt;
mask_geometry('Mask_cc0d2b12')</translation>
    </message>
</context><context>
    <name>MaskStyleWidget</name>
    <message>
        <location filename="..\ui\style_widget.py" line="78" />
        <source>Mask symbol</source>
        <translation>Maszk szimbóluma</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="85" />
        <source>Click to edit the symbol, use the arrow to change its color</source>
        <translation>Kattintson a szimbólum szerkesztéséhez, a nyíllal a színét módosíthatja</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="91" />
        <source>This mask uses an advanced renderer. Choosing a saved symbol will replace it by a single symbol.</source>
        <translation>Ez a maszk összetett megjelenítőt használ. Ha mentett szimbólumot választ, azt egyetlen szimbólum váltja fel.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="98" />
        <source>All symbology options…</source>
        <translation>Minden jelrendszer beállítás…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="105" />
        <source>Style</source>
        <translation>Stílus</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="109" />
        <source>Load style from file…</source>
        <translation>Stílus betöltése fájlból…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="110" />
        <source>Save style to file…</source>
        <translation>Stílus mentése fájlba…</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="112" />
        <source>Restore default style</source>
        <translation>Alapértelmezett stílus visszaállítása</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="113" />
        <source>Restore plugin style</source>
        <translation>A bővítmény stílusának visszaállítása</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="143" />
        <source>Symbol</source>
        <translation>Szimbólum</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="146" />
        <source>Opacity</source>
        <translation>Átlátszatlanság</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="147" />
        <source>Blending mode</source>
        <translation>Keverési mód</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="149" />
        <source>Saved styles</source>
        <translation>Mentett stílusok</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="204" />
        <source>Only a single symbol can be saved.</source>
        <translation>Csak egyetlen szimbólum menthető.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="213" />
        <source>A symbol named “{}” already exists.</source>
        <translation>Már létezik „{}” nevű szimbólum.</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="241" />
        <source>Load style</source>
        <translation>Stílus betöltése</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="255" />
        <location filename="..\ui\style_widget.py" line="243" />
        <source>QGIS layer style</source>
        <translation>QGIS rétegstílus</translation>
    </message>
    <message>
        <location filename="..\ui\style_widget.py" line="253" />
        <source>Save style</source>
        <translation>Stílus mentése</translation>
    </message>
</context><context>
    <name>RendererDialog</name>
    <message>
        <location filename="..\ui\style_widget.py" line="41" />
        <source>Mask symbology</source>
        <translation>Maszk jelrendszere</translation>
    </message>
</context><context>
    <name>aeag_mask</name>
    <message>
        <location filename="..\aeag_mask.py" line="96" />
        <source>Masks…</source>
        <translation>Maszkok…</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="97" />
        <source>Create and edit the masks of the project</source>
        <translation>A projekt maszkjainak létrehozása és szerkesztése</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="99" />
        <source>Mask the selected polygons</source>
        <translation>Maszk a kiválasztott poligonok köré</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="101" />
        <source>Create a mask from the selected polygons, with the default options</source>
        <translation>Maszk létrehozása a kiválasztott poligonokból, az alapértékekkel</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="106" />
        <source>Documentation</source>
        <translation>Dokumentáció</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="167" />
        <source>The original Mask plugin is also active and conflicts with this one. Uninstall or disable it, then restart QGIS.</source>
        <translation>Az eredeti Mask bővítmény is aktív, és ütközik ezzel. Távolítsa el vagy kapcsolja ki, majd indítsa újra a QGIS-t.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="181" />
        <source>The options of {} were saved by an old version and cannot be read. The area was kept, check the other options.</source>
        <translation>{}: a beállításokat egy régi verzió mentette, ezért nem olvashatók. A terület megmaradt, ellenőrizze a többi beállítást.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="227" />
        <source>Mask</source>
        <translation>Maszk</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="241" />
        <source>{} is not the id of a mask layer.</source>
        <translation>{} nem egy maszk réteg azonosítója.</translation>
    </message>
    <message>
        <location filename="..\aeag_mask.py" line="263" />
        <source>Select at least one polygon in the active layer first.</source>
        <translation>Először válasszon ki legalább egy poligont az aktív rétegen.</translation>
    </message>
</context></TS>