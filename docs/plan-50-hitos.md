# Plan: 50 hitos arquitectónicos de Bogotá

Estado: hecho y publicado el 27 de diciembre de 2026 (ver «Estado» al final). Los otros 50 también están publicados; `docs/segunda-lista-50-hitos.html` muestra cada modelo junto a su foto.

## Decisión en breve

- Son 50 modelos nuevos o rehechos. Las 9 piezas de la Plaza de Bolívar son la referencia de calidad y no cuentan.
- Tres de los 50 ya existen con menos detalle y se rehacen: Colpatria, La Santamaría y Virgilio Barco.
- Se modela con programas en Python dentro de Blender, como la Plaza, pero con un juego de piezas común en vez de empezar de cero en cada edificio.
- Antes de publicar los nuevos hay que cambiar cómo carga el visor. Con las reglas de hoy, un punto del centro pediría hasta 43 modelos a la vez.
- Cada modelo lleva adentro sus datos arquitectónicos, y se leen al tocarlo en Bogotwin.
- Se empieza por un piloto de tres: San Ignacio, Torres del Parque y Colpatria.

## Cómo se hizo la Plaza

El archivo original tiene 10.921 objetos: 7.256 mallas y 3.590 curvas. Lo generan programas de Python por capas: volumen, detalle, terreno, contexto, esculturas, luz y cámaras calzadas con fotos. No usa Geometry Nodes ni mallas compartidas.

| Se conserva | Se cambia |
|---|---|
| Medidas en metros y volumen georreferenciado antes del detalle | Un programa distinto por edificio pasa a ser un juego de piezas más una ficha |
| Cámaras calzadas con fotos antes de tallar | Datos y medidas salen del código y van en la ficha |
| Separar lo medido, lo deducido y lo decorativo | Las piezas repetidas comparten malla: menos trabajo en Blender |
| Doble versión, lejos y cerca, y sombra de contacto horneada | La exportación deja de tener los nombres de la Plaza escritos adentro |

Límite de compartir mallas: al agrupar las 7.256 mallas por número de caras y tamaño quedan 2.088 formas, pero solo baja 21 % las caras base. Es una estimación por forma parecida. Sirve para editar y calcular más rápido, no para resolver el peso web.

## Cómo se eligieron

1. Valor patrimonial o de autoría. 25 de los 50 tienen registro propio, total o parcial, en la [lista nacional de bienes de interés cultural][bicn] (la descarga dice junio de 2026).
2. Que la gente lo reconozca o que marque el perfil de la ciudad.
3. Reparto por época, desde la Colonia hasta 2024, y por zona, con sur y occidente incluidos.
4. Que se pueda modelar: huella disponible y fotos con licencia abierta.

La combinación final es un criterio editorial, no un puntaje automático.

**Reservas, en orden:** Palacio de San Carlos, Casa de Moneda y Museo Botero, Hospital San Juan de Dios, Gimnasio Moderno, Teatro Jorge Eliécer Gaitán, Movistar Arena, Hacienda Santa Bárbara, La Tercera y La Veracruz.

## Los 50

«Lista nacional» es el número de orden en esa lista. «Fotos» son los archivos de la categoría en Wikimedia Commons, y tras el + sus subcategorías. «Por contar» quiere decir que no lo comprobé, no que falten fotos. Autores y fechas vienen de Wikipedia y Wikidata, salvo el CEFE: se confirman con fuente primaria al hacer cada ficha.

### Piloto: tres familias distintas (3)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 1 | Iglesia de San Ignacio | J. B. Coluccini, 1610 a 1691 | 260 | 12+1 | Templo colonial | A | Cúpula y fachada manierista |
| 2 | Torres del Parque | Rogelio Salmona, 1965 a 1970 | 209 | 84 | Ladrillo Salmona | A | Tres torres en abanico, terrazas escalonadas |
| 3 | Torre Colpatria (rehacer) | Obregón, Valenzuela y Cía., 1978 | no | 108+2 | Torre | B | Aletas verticales que titilan de lejos |

### 1. Centro histórico (10)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 4 | Santuario del Carmen | Giovanni Buscaglione, 1938 | 293 | 0+2 | Templo historicista | A | Franjas de dos colores y aguja |
| 5 | Museo Santa Clara | Matías de Santiago, 1619 a 1647 | 263 | 12+2 | Templo colonial | C | Volumen sobrio, espadaña |
| 6 | Iglesia de San Agustín | autor por verificar | 256 | 2+2 | Templo colonial | B | Pocas fotos directas |
| 7 | Casa de Nariño | Lelarge y Lombana, 1906 | no figura | 109+3 | Neoclásico | A | Solo exterior público |
| 8 | Observatorio Astronómico | Domingo de Petrés, 1803 | 279 | por contar | Neoclásico | C | Torre octogonal pequeña |
| 9 | Teatro Colón | Pietro Cantini, 1892 | 298 | 25+1 | Neoclásico | B | Calle angosta, fotos en escorzo |
| 10 | Centro Cultural García Márquez | Rogelio Salmona, 2008 | no | por contar | Ladrillo Salmona | A | Patios circulares y rampas |
| 11 | Biblioteca Luis Ángel Arango | Germán Samper (Esguerra Sáenz Urdaneta Samper), 1958 | 292 (solo la sala de conciertos) | 14+8 | Moderno | B | Varias ampliaciones unidas |
| 12 | Archivo General de la Nación | Rogelio Salmona, premio Bienal 1994 | 160 | 15 | Ladrillo Salmona | A | Patio circular entre dos bloques |
| 13 | Iglesia de Egipto | 1656 a 1775, fachada por verificar | 250 | 12+1 | Templo colonial | C | Terreno en pendiente |

### 2. Jiménez y Séptima (6)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 14 | Iglesia de San Francisco | 1550 a 1567 | 259 | 6+2 | Templo colonial | B | Piedra irregular y torre |
| 15 | Palacio de San Francisco | Lelarge y Jaramillo, desde 1917 | 216 | 28 | Neoclásico | A | Columnata y remate |
| 16 | Museo del Oro | Esguerra Sáenz y Samper, por verificar | no | 53+1 | Moderno | C | Caja suspendida |
| 17 | Edificio Avianca | Esguerra Sáenz Urdaneta Samper, 1969, 161 m | 214 | 30 | Torre | B | Retícula de fachada |
| 18 | BD Bacatá | Alonso Balaguer, 216 m | no | 29+2 | Torre | B | Dos torres con quiebres |
| 19 | Teatro Faenza | Ernesto González Concha, 1924 | 299 | 25 | Historicista | C | Arco art nouveau de la fachada |

### 3. Centro Internacional (10)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 20 | Biblioteca Nacional | Alberto Wills Ferro, 1938 | 162 | 62+4 | Moderno | B | Art déco escalonado |
| 21 | Museo de Arte Moderno | Rogelio Salmona, fecha por verificar | no | 30 | Ladrillo Salmona | B | Planos diagonales y lucernarios |
| 22 | Planetario de Bogotá | 1969, autor por verificar | no | 20+1 | Cúpula y gran luz | B | Cúpula nervada |
| 23 | Plaza de toros La Santamaría (rehacer) | fachada de Santiago de la Mora, años 40 | 286 | 70+1 | Historicista | A | Arquería neomudéjar repetida en círculo |
| 24 | Museo Nacional | Thomas Reed, antiguo Panóptico | 277 | 244+10 | Neoclásico | A | Planta en cruz, piedra y ladrillo |
| 25 | Hotel Tequendama | Holabird & Root, Burgee, Cuéllar Serrano Gómez, 1951 o 1953 | 220 | 32+1 | Moderno | C | Retícula regular |
| 26 | Centro de Comercio Internacional | 1977, 192 m, autor por verificar | no | 38+1 | Torre | B | Aletas de fachada |
| 27 | Torres Atrio | Rogers y Mazzanti, torre norte 200 m | no | 44 | Torre | A | Exoesqueleto. Solo se modela lo construido |
| 28 | Iglesia de San Diego | 1606, con obras en 1897 y 1927 | 258 | por contar | Templo colonial | C | Volumen bajo entre torres |
| 29 | Centro de Memoria, Paz y Reconciliación | por verificar | no | 25 | Moderno | C | Monolito de tapia |

### 4. Mártires, cementerio y cerros (5)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 30 | Cementerio Central | portada de Julián Lombana, 1904 a 1905 | 192 | 88+1 | Neoclásico | B | Solo portada, elipse y capilla. Columbarios en obra |
| 31 | Estación de la Sabana | Mariano Santamaría y William Lidstone, 1917 | 235 | 30+2 | Neoclásico | B | Cubierta y remate escultórico |
| 32 | Basílica del Voto Nacional | Julián Lombana y otros | 161 | 1+5 | Templo historicista | A | Cúpula, esculturas |
| 33 | Santuario de Monserrate | Arturo Jaramillo, después de 1917 | no | 19+2 | Templo historicista | B | Relieve: el cerro manda |
| 34 | Santuario de Guadalupe | por verificar | no | 88+1 | Escultura | C | Estatua sobre el cerro |

### 5. Norte (4)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 35 | Basílica de Lourdes | Julián Lombana, 1875 a 1904 | no | 69 | Templo historicista | A | Neogótico con tracería |
| 36 | Centro Felicidad Chapinero | Alejandro Rogelis, 2024 | no | por contar | Contemporáneo | B | Pisos girados y fachada vegetal |
| 37 | Santa Bárbara de Usaquén | por verificar | no | por contar | Templo colonial | C | Pórtico y espadaña |
| 38 | Biblioteca y teatro Julio Mario Santo Domingo | Daniel Bermúdez, fecha por verificar | no | 46 | Contemporáneo | B | Concreto visto, cubiertas inclinadas |

### 6. Occidente (7)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 39 | Estadio El Campín | Federico Leder Müller, 1938 | no | 29+3 | Cúpula y gran luz | B | Será demolido: ver riesgos |
| 40 | Biblioteca Virgilio Barco (rehacer) | Rogelio Salmona, 2001 | 283 | 79+3 | Ladrillo Salmona | A | Hoy es una fotogrametría, faltan bordes limpios |
| 41 | Templete Eucarístico | 1968, autor por verificar | no | por contar | Cúpula y gran luz | C | Cubierta abierta |
| 42 | Auditorio León de Greiff | Eugenia Mantilla de Cardoso, 1973 | 306 | por contar | Moderno | B | Pliegues de concreto |
| 43 | Ágora Bogotá | por verificar | no | por contar | Contemporáneo | B | Piel de vidrio en paneles |
| 44 | Aeropuerto El Dorado, terminal 1 | por verificar | no | 7+6 | Contemporáneo | B | 1.000 m de largo: se parte en tramos |
| 45 | Biblioteca El Tintal | Daniel Bermúdez, 2001 | no | por contar | Contemporáneo | B | Antigua planta de basuras, rampa |

### 7. Sur y Kennedy (5)

| # | Hito | Autor y fecha | Lista nacional | Fotos | Familia | Nivel | Reto |
|---|---|---|---|---|---|---|---|
| 46 | Biblioteca El Tunal | Vargas Nóbrega, Guerrero y Wanderley, 2001 | no | 28 | Contemporáneo | C | Barra larga |
| 47 | San Bernardino de Bosa | templo doctrinero, por verificar | 302 | por contar | Templo colonial | C | Fotos por conseguir |
| 48 | Santuario del Divino Niño | por verificar | no | por contar | Templo historicista | B | Fotos por conseguir |
| 49 | Monumento a Banderas | por verificar | no | por contar | Escultura | B | Una figura repetida muchas veces |
| 50 | Museo de la Ciudad Autoconstruida | por verificar | no | 8 | Contemporáneo | C | Ladera y pocas fotos |

## Niveles de detalle y peso

La Plaza hoy: la catedral pesa 317 KB de lejos y 671 KB de cerca. El promedio de las nueve piezas es 83 KB de lejos y 196 KB de cerca.

| Nivel | Cuántos | Lejos, máximo | Cerca, máximo | Qué se talla |
|---|---|---|---|---|
| A | 13 | 180 KB, 6.000 triángulos | 500 KB, 30.000 triángulos | Órdenes, tracería, esculturas y carpintería con relieve |
| B | 23 | 90 KB, 3.000 triángulos | 250 KB, 14.000 triángulos | Vanos, cornisas, cubiertas y elementos propios |
| C | 14 | 45 KB, 1.500 triángulos | 120 KB, 6.000 triángulos | Volumen exacto, vanos y dos o tres rasgos propios |

El nivel depende de la complejidad del edificio, no de su importancia. El acabado es igual en todos: la catedral sigue siendo la vara. Los topes son objetivos por validar en el piloto.

## Juego de piezas en Blender

Punto de partida: las funciones que ya existen (`cornice`, `column`, `archring`, `niche`, `tower_stage`, `tiles_slope`, `balustrade`, `window`, `figure`).

| Familia | Piezas que faltan |
|---|---|
| Templo colonial | Espadaña, muro encalado, contrafuerte, teja de barro por hileras |
| Templo historicista | Tracería, rosetón, aguja, franjas de color, cúpula con linterna |
| Neoclásico e historicista | Frontón, balaustre, almohadillado, mansarda, arquería en círculo |
| Ladrillo Salmona | Muro curvo, celosía, escalonado, rampa, canal de agua |
| Moderno | Retícula, parasoles, concreto plegado |
| Torre | Fachada repetida por piso, aletas, exoesqueleto, corona |
| Contemporáneo | Paneles de vidrio, cubierta inclinada, voladizo |
| Cúpula, gran luz y escultura | Cáscara nervada, gradería, figura repetida |

Geometry Nodes se usa solo para repetir (tejas, ladrillos, aletas) y se convierte en malla antes de exportar. El ladrillo pequeño lo dibuja el visor con su textura por material. Así se tallan solo las piezas que cambian la silueta o la sombra.

## Proceso por hito

1. **Ficha** (`pipelines/hitos/fichas/<id>.json`): datos arquitectónicos con fuente primaria, huella, orientación, alturas, fotos con licencia, y cada medida marcada como medida, deducida o supuesta.
2. **Volumen y cámaras:** huella de Catastro, OpenStreetMap como apoyo, y al menos dos fotos calzadas. Si el volumen no coincide, no se pasa al detalle.
3. **Tallado** con el juego de piezas, según el nivel.
4. **Exportación:** escribir los datos arquitectónicos en el modelo, separar, simplificar en dos versiones, quitar caras que nunca se ven, hornear la sombra de contacto, comprimir y escribir la procedencia.
5. **Revisión:** foto y modelo lado a lado, alineación con Catastro, prueba en computador y a 390 px, y un verificador distinto de quien modeló.

## Datos arquitectónicos dentro del modelo

Cada hito lleva: quién lo proyectó y quién lo construyó, año de inicio y de fin, estilo, materiales, uso original y actual, protección patrimonial con su norma, intervenciones importantes, alturas y fuentes.

| Dónde | Para qué |
|---|---|
| Propiedades del objeto raíz en Blender | Quien abra el archivo ve los datos, no solo la forma |
| Metadatos del GLB (`extras`), en la versión de lejos y en la de cerca | El modelo descargado conserva sus datos fuera de Bogotwin |
| Catálogo y ventana al tocar el hito | El público lee autor, año, estilo y patrimonio |

Los tres salen de una sola ficha, y una prueba comprueba que digan lo mismo. Reglas:

- «Proyectó» es quien diseñó el edificio. Va separado de «Modelo 3D», que es el crédito de quien hizo el modelo. Hoy el catálogo llama `autor` al segundo.
- Cada dato lleva su fuente y su estado. Lo que falte se omite en la ventana y nunca se rellena con una suposición.
- También se propone para los 12 hitos que ya están en Bogotwin: hoy su ventana solo da nombre, alto, tipo de modelo y fuente.
- La ventana muestra cuatro o cinco datos, y el resto queda en «Cómo se hizo», para que quepa a 390 px.

El punto de partida ya está en `pipelines/hitos/fichas/arquitectura.json`, con los 50 y sus vacíos marcados.

## Cambios en el visor, antes de la ola 1

| Hoy | Problema con los 50 | Cambio |
|---|---|---|
| Baja todo lo que esté a 2 km, o a 3,5 km si es torre | 38 modelos desde la Plaza y hasta 43 en el peor punto probado | Fila por tamaño en pantalla, con tope de 1,5 MB en computador y 0,8 MB en teléfono |
| Versión de cerca a 420 m, sin límite | Hasta 10 a la vez en el Centro Internacional, cerca de 2 MB | Máximo 4 en computador y 2 en teléfono |
| Dibuja también lo que queda fuera de la vista | Trabajo perdido | Descartar por caja envolvente |
| Un solo catálogo, unos 3 KB por hito | Unos 180 KB al entrar | Índice corto y ficha completa al acercarse |
| Las pruebas limitan la suma de todos los modelos | 50 hitos no caben: 1,3 MB de lejos y 2 MB de cerca | Límite por modelo y por escena |
| Las pruebas exigen 9 modelos de autor alrededor de la Plaza | Falla con el primero nuevo | Aplicar esa regla solo al grupo Plaza |

Lo que aún no baja conserva su caja de Catastro, así nunca queda un hueco. Los topes de la tabla también se confirman en el piloto.

## Orden de trabajo

| Paso | Contenido | Se avanza si |
|---|---|---|
| 0 | Juego de piezas base, ficha, exportación general y cambios del visor | La Plaza exportada por la ruta nueva se ve y pesa igual que hoy |
| Piloto | 3 hitos | El autor los aprueba junto a la catedral, y los topes se cumplen en teléfono |
| Olas 1 a 7 | 47 hitos por zona, en el orden de las tablas | Cada ola pasa sus revisiones antes de publicarse |

**Tiempo.** Los programas de la Plaza suman 186 KB. Con ese tamaño como guía, escribir el código de los 50 me tomaría del orden de una hora. Lo que no puedo estimar todavía son los ciclos de render, comparación y corrección, que serán la mayor parte. El piloto da ese dato.

## Riesgos y puntos abiertos

- **Derechos.** El [artículo 39 de la Ley 23 de 1982][ley] permite reproducir obras en vía pública «por medio de pinturas, dibujos, fotografías o películas cinematográficas», y en arquitectura solo el aspecto exterior. No menciona modelos 3D. Para obras modernas con autor vivo o reciente conviene una consulta legal antes de publicar.
- **El Campín.** El nuevo estadio está [en obra y se anuncia para finales de 2028][campin]; según la prensa, el actual se demolerá después. Se modela el actual con fecha visible.
- **Torres Atrio.** Se comprueba en el sitio qué está construido y solo se modela eso.
- **Cementerio Central.** Los columbarios están [en restauración][columb], por eso quedan fuera del modelo.
- **Huellas por ubicar en Catastro:** Santa Clara, Egipto, Museo del Oro, Usaquén, Ciudad Autoconstruida y la de San Bernardino de Bosa, que en OpenStreetMap puede ser la parroquia nueva.
- **Fotos.** Se usan como referencia, no como textura. Donde falten, hay que tomarlas: sobre todo en Bosa, 20 de Julio y Ciudad Bolívar.
- **Datos por aclarar.** El Tequendama aparece como de 1951 y de 1953. BD Bacatá figura con 260 m en Wikidata y 216 m en Wikipedia y OpenStreetMap.
- **LiDAR 2025.** No se usa en nada publicado mientras su licencia no esté clara.

## Fuentes

- [Lista de bienes de interés cultural del ámbito nacional, MinCulturas][bicn]
- [Ley 23 de 1982, normograma de la Cancillería][ley]
- [Alcaldía de Bogotá, obras de El Campín][campin]
- [Alcaldía de Bogotá, columbarios][columb]
- [ArchDaily, concurso del CEFE Chapinero](https://www.archdaily.com/es/tag/centro-felicidad) y [Alcaldía, apertura](https://bogota.gov.co/mi-ciudad/cultura-recreacion-y-deporte/centro-felicidad-chapinero-de-bogota-inaugurado-por-el-alcalde-galan)
- Wikipedia en español, Wikidata y Wikimedia Commons, consultadas el 27 de diciembre de 2026
- © colaboradores de OpenStreetMap (ODbL), extracto local de Colombia
- Archivo original de Blender de la Plaza, catálogo y pruebas de Bogotwin

[bicn]: https://www.mincultura.gov.co/direcciones/patrimonio-y-memoria/Documents/BICNAL-LICBIC/LISTA%20DE%20BIENES%20DE%20INTER%C3%89S%20CULTURAL%20DEL%20%C3%81MBITO%20NACIONAL_marzo2026.pdf
[ley]: https://cancilleria.gov.co/normograma/compilacion/docs/ley_0023_1982.htm
[campin]: https://bogota.gov.co/mi-ciudad/cultura-recreacion-y-deporte/inician-obras-estadio-el-camin-en-bogota-y-se-entregara-finales-2028
[columb]: https://bogota.gov.co/mi-ciudad/cultura-recreacion-y-deporte/avanza-consolidacion-de-los-columbarios-en-el-cementerio-central-2026

## Estado al 27 de diciembre de 2026

**Los 50 están publicados** (27 dic 2026, `da05bcd`). El menú «50 hitos en 3D» los lista por zonas y lleva a cada uno:
`site/hitos-lista.js` y `site/hitos/visitas.json`, que se genera con `pipelines/hitos/visitas.py` a partir de
`vistas.json` (giro de cámara y su evidencia) y `suelos.json`. Enlace directo: `?hito=<id>`.

HECHO:
- Los 50 hitos están en `site/hitos/catalogo.json`: 49 modelados y la Biblioteca Virgilio Barco con la fotogrametría que ya tenía.
- Página de foto y modelo: `docs/50-hitos-foto-modelo/index.html`, solo en local (se rehace con `pipelines/hitos/piloto/pagina.py`). Es la base para complementos futuros del gemelo.
- Revisión independiente de datos, créditos, parecido y código, con sus correcciones aplicadas.

FALTA:
- Probarlo en un teléfono real.
- Fotos libres de nueve hitos: Avianca, CEFE Chapinero, Usaquén, Templete, Ágora, Bosa, 20 de Julio, Banderas y Ciudad Autoconstruida.
- Autor o fecha con fuente de Egipto, Bosa, Usaquén y Ciudad Autoconstruida.
- Fachadas con menos respaldo en foto: sur y oriente del MAMBO, frente del Museo Nacional y casi todo El Dorado fuera de la esquina de vidrio.
- Catastro trae las pistas de El Dorado como predios y el visor los pinta como placas planas.

### Los otros 50 (100 en total)

- Publicados el 27 de diciembre de 2026, después de revisarlos aparte contra fuentes.
- Cada hito abre en un encuadre propio, uno para computador y otro para teléfono, con su hora de luz: `pipelines/hitos/tomas.json` (lo que se edita) y `tomas-fijas.json` (lo resuelto con `toma.js`). Si cambia la base de un modelo, se repite su toma.
- En ladera, `SUELO_EN` fija el piso con tres o más puntos dentro del contorno, y los muros bajan lo que haga falta. Así se corrigieron la Quinta de Bolívar y La Peña.
- Límites: en San Carlos, La Concepción y la casa del Marqués de San Jorge la cámara va alta porque los vecinos tapan la fachada. La Quinta de Bolívar se ve en diagonal por los cipreses.
- Carga a demanda: solo baja lo que cae en el cuadro de la cámara, con tope de 2,5 MB de modelos livianos a la vez (2 MB en teléfono). Toda tanda nueva de hitos pasa por esa revisión de rendimiento.
