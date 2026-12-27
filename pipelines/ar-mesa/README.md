# ar-mesa: los modelos de «Bogotwin en tu mesa»

Arma las maquetas de mesa del Centro (1:5.000, 60 × 40 cm), de Chapinero (1:2.000, 50 × 50 cm) y de Bogotá entera
(1:50.000, 52 × 80 cm, alturas reales sin exagerar) que usa `site/ar/`:
un GLB por zona para Android y para el modo sin cámara, y seis USDZ por zona (uno por momento, con la sombra
horneada) para Quick Look en el iPhone. La decisión de diseño está en `panel/ar/SINTESIS.md` (repo de trabajo).

Los modelos **no van a git**. Se generan en `salida/`, se copian a `site/ar/modelos/` para probar en local y se
suben como release (`publicadas.json`). `pages.yml` los baja y los compara con esas huellas; mientras
`publicado` sea `false`, no publica `ar/` ni el botón del visor.

## Cómo se corre (macOS)

```sh
cd pipelines/ar-mesa
npm ci                                   # three, gltf-transform, meshoptimizer, qrcode-generator, playwright
gh release download teselas-2026-11-25 --repo caamanoluismiguel/gemelo-bogota --dir entrada \
  --pattern catastro-pisos-bogota.pmtiles --pattern horizonte-bogota.hzn.gz --pattern orto-cerros-bogota.pmtiles \
  --pattern orto-lejos-bogota.pmtiles
# entrada/NotoSans-Medium.ttf: Noto Sans Medium (SIL Open Font License 1.1), de notofonts
node generar.mjs                         # las tres zonas (o: node generar.mjs centro)
node qr.mjs                              # site/ar/qr/*.svg y site/ar/zonas.js
```

Necesita Node 22, Python 3 con Pillow y NumPy, `sips` (macOS) y las herramientas de USD
(`pip install usd-core`: `usdcat`, `usdzip`, `usdchecker`). La ortoimagen urbana z16 a z18 y el MDT 2025 se leen de
la copia local de `mapa-base/salida/` del repo de trabajo (ver `procedencia.json`).

Cada corrida escribe `procedencia.json`: sha256 de los scripts y de cada entrada, versiones, créditos, supuestos y
las cifras de cada zona (bytes, triángulos, tiempos, fracción de sombra, rótulo dibujado). Después de generar,
actualiza las huellas de `publicadas.json` si se van a subir.

## Capas y fuentes

| Capa | Fuente | Licencia |
|---|---|---|
| Construcciones (huella y pisos, 3 m por piso) | Catastro Bogotá (UAECD), teselas publicadas de Bogotwin (`teselas-publicadas.json`) | CC BY 4.0 |
| Terreno | MDT 2025 de IDECA, SDP y UAECD (10 m) | CC BY 4.0 |
| Foto del piso | Ortoimagen 2025 de IDECA, SDP y UAECD | CC BY 4.0 |
| Sombra de los cerros | Horizonte de Bogotwin con el MDT 2025 (`horizonte-bogota.hzn.gz`) | CC BY 4.0 |
| Hitos del Centro (39, lista en `zonas.json`) | Modelos de Bogotwin (`site/hitos/`), sin los que usan planos de OpenStreetMap; el Capitolio es la versión anterior, sobre la huella de Catastro (`hitos/propios.json`) | CC BY 4.0 |
| Foto de Bogotá entera | Vista lejana publicada de la ortoimagen 2025 (`orto-lejos-bogota.pmtiles`, z14) | CC BY 4.0 |
| Relieve de Bogotá entera | Mosaico de 30 m: MDT 2025 en el Distrito; fuera del Distrito, Copernicus DEM GLO-30 | CC BY 4.0 y licencia de Copernicus (aviso en el modelo) |
| Rótulo | Noto Sans Medium | OFL 1.1 |

Nada de OpenStreetMap (ODbL) ni de TransMilenio (CC BY-SA): `generar.mjs` no abre esos archivos y
`pruebas/ar-mesa.prueba.js` lo revisa en el código y en cada malla.

## Supuestos que se dicen

- Cada piso mide 3 m. Es una aproximación, no una medida.
- Cielo despejado. La sombra de los edificios no se pinta en las fachadas en el USDZ (solo en el piso y los techos).
- Momentos del iPhone: 21 de diciembre y 21 de junio a las 7:00 a. m., 12:00 m. y 4:30 p. m. La mañana va a las
  7:00 y no a las 6:30 porque a las 6:30 los cerros dejan todo el Centro a la sombra.
- Las dos zonas van con Catastro z16 (cada construcción). z15 no sirve para la mesa: son huellas unidas por manzana
  y simplificadas por tippecanoe, el 63 % quedan de 3 puntos y el 35 % con una esquina de menos de 30°, y de cerca se
  ven como cuñas (ver `panel/ar/ARREGLO.md` en el repo de trabajo). z16 no trae `techo`: el color se toma de la huella
  unida de z15 que contiene el centro de cada construcción; si ninguna lo tiene, el techo va gris.
- Huellas limpias (`geometria.mjs`): sin puntos repetidos ni colineales, sin picos de menos de 3°, sin huecos ni
  huellas de menos de 0,5 m²; simplificadas a `simplificar_mm` en la mesa (0,2 mm) sin mover los vértices que
  comparten con otra huella; las que miden menos de `minimo_mm2` en la mesa (1 mm²) no entran.
- Ladera: el techo va a pisos × 3 m sobre el suelo del centro de la huella y nunca a menos de un piso sobre el punto
  más alto del suelo. Antes iba sobre el punto más bajo y la ladera de los cerros lo cortaba.
- Medianeras: el muro pegado a otra construcción solo se dibuja por encima del techo de la vecina. Muros siempre
  verticales.
- Topes (para S25+ y iPhone de gama alta): GLB ≤ 5 MB, USDZ ≤ 8 MB, 300.000 triángulos, textura de 2048 px.
  El Centro tiene su propio tope de USDZ, 9 MB (`usdz_bytes` de su zona), porque lleva los 39 hitos.
  Localidades: `topes_localidades` de `zonas.json`.

## Los hitos del Centro

Cada hito reemplaza las cajas de Catastro de su predio con su modelo, aligerado para la mesa (`hitos.mjs`): se
simplifica hasta `hitos_error_mm` (0,25 mm en la mesa, 1,25 m reales), con lo vertical pesando el triple para que una
cubierta plana no se incline. Los colores salen del modelo, reducidos a una paleta de 32 que va en la tira de papel
del atlas: así todo el Centro sigue con un solo material de textura. Quedan por fuera los que tienen
planos de OpenStreetMap (Capilla del Sagrario, Palacio Liévano, Palacio de Justicia, Casa del Florero) y los que
corta el borde de la maqueta (Torres del Parque, Casa de Nariño, Tequendama y otros cinco): siguen como cajas.

## Bogotá entera

Caja de 26 × 40 km: el área urbana de las 19 localidades sin Sumapaz y los cerros orientales, a 1:50.000 (80 cm de
lado largo). Alturas reales, sin exagerar: los cerros suben unos 2 cm sobre la ciudad y la torre más alta (67 pisos)
4 mm. Solo entran las construcciones de 10 pisos o más (`pisos_min`); lo bajo mide décimas de milímetro y se ve en
la foto. Por eso la sombra horneada solo es fiel en los cerros, y la página lo dice. Fuera del Distrito no hay foto
de IDECA: el piso queda en papel.

## Un hito suelto

`/ar/?hito=<id>` pone un solo hito en la mesa. No tiene archivos propios: `site/ar/hito.js` baja el modelo de
cerca que ya usa el visor (`site/hitos/`), lo apoya en una base redonda a una escala de número redondo (máximo
30 cm de ancho y 38 de alto) y lo gira para que mire a la persona por el lado de su toma. En el iPhone el USDZ
se arma en el propio teléfono (`site/ar/usdz.js`) y no se sube a ninguna parte. No lleva la sombra de los cerros
ni la de los vecinos, y el pie lo dice. Pruebas: `pruebas/ar-hito.prueba.js` y la sección 2b de `ar-mesa-xr.mjs`.

## Pruebas

- `node pruebas/ar-mesa.prueba.js` (entra en `node pruebas/correr.js`; salta lo de los modelos si no están)
- `bash pruebas/ar-mesa-usd.sh` (usdchecker --arkit y lo demás del USD)
- `node pruebas/ar-mesa-xr.mjs [--capturas=carpeta]` (navegador: WebXR falso a 390 px, iPhone, escritorio, visor)
- `node pruebas/ar-mesa-cerca.mjs [--capturas=carpeta]` (render de cerca de cada zona con la GPU)

## Localidades: mitades, cajas y las que esperan

- `node generalizar.mjs cajas [escala]` propone la caja de las 19 (sin escala, la más detallada que cabe en 80 cm;
  con escala, la caja a esa escala). Se revisa y se copia a mano a `zonas.json`.
- Usaquén y Suba van en dos maquetas, norte y sur (decisión de LM, 7 dic 2026). Cada mitad lleva `localidad`,
  `mitad` y `recorte` en `zonas.json`: la línea de corte es el borde entre UPL de la SDP (Decreto 555 de 2021), que
  va por avenidas (Usaquén por la Avenida Calle 153; Suba por la Calle 138 y la Avenida Calle 145).
  `node generalizar.mjs limite <id>` escribe `trabajo/<id>/limite.geojson`; las dos mitades se parten la localidad
  sin huecos ni montes (prueba 19). `node generalizar.mjs cajas-mitades <id> <id>` mide su caja a su escala.
  La página les da una fila a cada una en el selector, las dibuja en el mapa y `?en=` abre la mitad del punto.
- `localidades_en_espera`: las que no pasan la prueba 6 (sin bajar umbrales), con su receta y el porqué en
  `espera`. No van a la página, ni al release, ni a `qr.mjs`; `generalizar.mjs <id>` y
  `node pruebas/ar-mesa-localidades.prueba.js <id>` las siguen midiendo.
- `node pruebas/ar-mesa-cerca.mjs --capturas-tanda=<carpeta> --tanda=<n>` guarda `tanda-<n>-<id>-<vista>.png`.
  La rasante sale del borde con el camino más bajo al centro (los cerros quedan al fondo).
- Rendija entre piezas (8 dic 2026, decisión de LM): `sep = max(sep_suelo_m, sep_min_mm × escala)` en metros de
  suelo, con 1,5 m y 0,15 mm de mesa (`generalizar.mjs separacion`). A 1:5000 son los 0,3 mm de siempre; a 1:15000
  2,25 m y a 1:20000 3 m. La contención en las huellas y el registro de lo quitado siguen en `contencion_mm` =
  0,3 mm, el tope de la prueba 7. La prueba 4 usa la misma regla de la rendija.
- La oblicua de cerca mira a la torre más alta desde el lado del centro y a 15 cm o más de los bordes.
- Juntar lo suelto (8 dic 2026, decisión de LM, paso 16b): las casas sueltas de menos de 0,5 mm² y las hileras de
  ladera más angostas que 2 r ya no se quitan. Lo que quedó sin cubrir de las huellas de cada manzana se junta con
  un cierre (`juntar_f` × `contencion_mm`: 0,95, 0,6 y 0,3, una pasada cada uno, `generalizar-juntar.sql`) dentro
  de la envolvente de sus huellas, y se suma al bloque que toca o queda como una pieza nueva a la altura con más
  huella de la manzana (si son varias chicas, una sola que suma su área, al menos el mínimo). Cada pieza cambiada
  pasa por las reglas de las pruebas 2, 3, 3b, 4, 7 y 8 o se queda como estaba. `generalizar-salida.sql` elige una
  pasada por manzana: la que más devuelve sin pasar `tope_patio` (o, si la manzana estaba bajo el 90 %, la que la
  deja en la mejor banda de la prueba 6), con la localidad entera bajo 108,5 %. Lo probado queda en
  `trabajo/<id>/juntar.csv` con el porqué de lo que no entró.
- Las construcciones de un piso de más de `losa_max_m2` (100.000 m²) no entran: son las pistas y plataformas de
  El Dorado, que Catastro registra como construcción y salían como una losa gris en Fontibón. En las manzanas de
  `losa_manzanas` (la del aeropuerto, 005624001) tampoco las de un piso de más de `losa_manzana_m2` (20.000 m²).
- Lo juntado se simplifica como en la etapa 1 (`simpl_j`, Douglas-Peucker con `tol_mm`): solo quita vértices, así
  que la contención se mantiene, y sin eso los triángulos subían 25 a 35 %.
- Rarezas de GEOS que la salida corrige antes de escribir: un anillo con el que el cierre o la apertura menos la
  pieza da toda la pieza se escribe al revés (pruebas 3b y 3), y una pieza con la que la intersección con su
  apertura lanza TopologyException pasa a una rejilla de 2 o 5 mm si así las pruebas 3 y 3b se miden y pasan.
- Un código de lote nulo, vacío o con «+» (el separador de las etiquetas compuestas) va como `sin-codigo-<fid>`.
- `generar.mjs`: la construcción más alta de una localidad lleva sus muros enteros hasta el suelo aunque esté
  pegada a otra pieza (la prueba 11 la mide desde el pie del muro).
- `localidades_en_espera` con `lista_para_subir: true`: ya pasan la puerta y tienen modelo
  (`node generar.mjs <id>` las arma si se piden por su id), pero esperan la subida a bogotwin-mesa para entrar a
  `localidades` y a la página (`qr.mjs`).
