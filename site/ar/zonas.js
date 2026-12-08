// Escrito por pipelines/ar-mesa/qr.mjs a partir de pipelines/ar-mesa/zonas.json y nombres.json. No editar a mano.
export const ZONAS = [
 {
  "id": "centro",
  "tipo": "cerca",
  "nombre": "Centro de Bogotá",
  "lista": "Centro, de cerca",
  "titulo": "El Centro en tu mesa",
  "bajada": "La maqueta mide 60 por 40 cm, a escala 1:5000. Un piso mide 0,6 mm y Monserrate sube unos 12 cm.",
  "escala": 5000,
  "base_cm": [
   60,
   40
  ],
  "centro": [
   -74.068,
   4.6046
  ],
  "caja": [
   -74.081518,
   4.595617,
   -74.054482,
   4.613583
  ],
  "momentos": [
   "1221-0700",
   "1221-1200",
   "1221-1630",
   "0621-0700",
   "0621-1200",
   "0621-1630"
  ],
  "momento_inicial": "1221-0700",
  "modelos": "modelos/"
 },
 {
  "id": "calle72",
  "tipo": "cerca",
  "nombre": "Calle 72, de cerca",
  "lista": "Calle 72, de cerca",
  "titulo": "La Calle 72 en tu mesa",
  "bajada": "La maqueta mide 50 por 50 cm, a escala 1:2000. Un piso mide 1,5 mm.",
  "escala": 2000,
  "base_cm": [
   50,
   50
  ],
  "centro": [
   -74.055,
   4.6535
  ],
  "caja": [
   -74.059506,
   4.649008,
   -74.050494,
   4.657992
  ],
  "momentos": [
   "1221-0700",
   "1221-1200",
   "1221-1630",
   "0621-0700",
   "0621-1200",
   "0621-1630"
  ],
  "momento_inicial": "1221-1630",
  "modelos": "modelos/",
  "alias": [
   "chapinero"
  ]
 },
 {
  "id": "bogota",
  "tipo": "ciudad",
  "nombre": "Bogotá entera",
  "lista": "Bogotá entera",
  "titulo": "Bogotá entera en tu mesa",
  "bajada": "La maqueta mide 52 por 80 cm, a escala 1:50000. Las alturas son las reales, sin exagerar: los cerros suben unos 2 cm sobre la ciudad y la torre más alta, 4 mm. Solo van los edificios de 10 pisos o más; lo demás se ve en la foto. Por eso la sombra del sol aquí solo es fiel en los cerros.",
  "escala": 50000,
  "base_cm": [
   52,
   80
  ],
  "centro": [
   -74.1075,
   4.6525
  ],
  "caja": [
   -74.224667,
   4.472837,
   -73.990333,
   4.832163
  ],
  "momentos": [
   "1221-0700",
   "1221-1200",
   "1221-1630",
   "0621-0700",
   "0621-1200",
   "0621-1630"
  ],
  "momento_inicial": "1221-0700",
  "modelos": "modelos/"
 },
 {
  "id": "la-candelaria",
  "tipo": "localidad",
  "nombre": "La Candelaria",
  "lista": "La Candelaria",
  "titulo": "La Candelaria en tu mesa",
  "bajada": "La Candelaria en tu mesa. Mide 78 por 50 cm, a escala 1:5000, y un piso mide 0,6 mm. Aquí va cada construcción, una por una.",
  "escala": 5000,
  "base_cm": [
   78,
   50
  ],
  "centro": [
   -74.067854,
   4.595906
  ],
  "caja": [
   -74.085428,
   4.584677,
   -74.05028,
   4.607135
  ],
  "momentos": [
   "1221-0700",
   "1221-1630",
   "0621-0700",
   "0621-1630"
  ],
  "momento_inicial": "1221-1630",
  "modelos": "modelos/",
  "numero": 17,
  "nivel": "E"
 },
 {
  "id": "kennedy",
  "tipo": "localidad",
  "nombre": "Kennedy",
  "lista": "Kennedy",
  "titulo": "Kennedy en tu mesa",
  "bajada": "Kennedy en tu mesa. Mide 48 por 51 cm, a escala 1:15000, y un piso mide 0,2 mm. Las torres y las construcciones grandes van una por una. Las casas se juntan por manzana, con la altura que más se repite en cada una. Afuera de Kennedy la foto se ve más clara y solo quedan las torres.",
  "escala": 15000,
  "base_cm": [
   48,
   51
  ],
  "centro": [
   -74.153943,
   4.626425
  ],
  "caja": [
   -74.186388,
   4.592064,
   -74.121498,
   4.660786
  ],
  "momentos": [
   "1221-0700",
   "1221-1630",
   "0621-0700",
   "0621-1630"
  ],
  "momento_inicial": "1221-1630",
  "modelos": "modelos/",
  "numero": 8,
  "nivel": "M"
 },
 {
  "id": "teusaquillo",
  "tipo": "localidad",
  "nombre": "Teusaquillo",
  "lista": "Teusaquillo",
  "titulo": "Teusaquillo en tu mesa",
  "bajada": "Teusaquillo en tu mesa. Mide 69 por 69 cm, a escala 1:7500, y un piso mide 0,4 mm. Las torres y las construcciones grandes van una por una. Las casas se juntan por manzana, con la altura que más se repite en cada una. Afuera de Teusaquillo la foto se ve más clara y solo quedan las torres.",
  "escala": 7500,
  "base_cm": [
   69,
   69
  ],
  "centro": [
   -74.084757,
   4.636847
  ],
  "caja": [
   -74.108077,
   4.613603,
   -74.061437,
   4.660091
  ],
  "momentos": [
   "1221-0700",
   "1221-1630",
   "0621-0700",
   "0621-1630"
  ],
  "momento_inicial": "1221-1630",
  "modelos": "modelos/",
  "numero": 13,
  "nivel": "M"
 },
 {
  "id": "usaquen",
  "tipo": "localidad",
  "nombre": "Usaquén",
  "lista": "Usaquén",
  "titulo": "Usaquén en tu mesa",
  "bajada": "Usaquén en tu mesa. Mide 38 por 61 cm, a escala 1:20000, y un piso mide 0,15 mm. Las torres y las construcciones grandes van una por una. Las casas se juntan por manzana, con la altura que más se repite en cada una. Afuera de Usaquén la foto se ve más clara y solo quedan las torres. Usaquén es larga: si no cabe en tu mesa, ponla en el piso.",
  "escala": 20000,
  "base_cm": [
   38,
   61
  ],
  "centro": [
   -74.024948,
   4.725983
  ],
  "caja": [
   -74.0592,
   4.671186,
   -73.990696,
   4.78078
  ],
  "momentos": [
   "1221-0700",
   "1221-1630",
   "0621-0700",
   "0621-1630"
  ],
  "momento_inicial": "1221-1630",
  "modelos": "modelos/",
  "numero": 1,
  "nivel": "M"
 }
];
export const MOMENTOS = [
 {
  "id": "1221-0700",
  "fecha": "2026-12-21",
  "hora": "07:00",
  "texto": "21 dic, 7:00 a. m."
 },
 {
  "id": "1221-1200",
  "fecha": "2026-12-21",
  "hora": "12:00",
  "texto": "21 dic, 12:00 m."
 },
 {
  "id": "1221-1630",
  "fecha": "2026-12-21",
  "hora": "16:30",
  "texto": "21 dic, 4:30 p. m."
 },
 {
  "id": "0621-0700",
  "fecha": "2026-06-21",
  "hora": "07:00",
  "texto": "21 jun, 7:00 a. m."
 },
 {
  "id": "0621-1200",
  "fecha": "2026-06-21",
  "hora": "12:00",
  "texto": "21 jun, 12:00 m."
 },
 {
  "id": "0621-1630",
  "fecha": "2026-06-21",
  "hora": "16:30",
  "texto": "21 jun, 4:30 p. m."
 }
];
export const LOCALIDADES = [{"numero":1,"id":"usaquen","nombre":"Usaquén","maqueta":true},{"numero":2,"id":"chapinero","nombre":"Chapinero","maqueta":false},{"numero":3,"id":"santa-fe","nombre":"Santa Fe","maqueta":false},{"numero":4,"id":"san-cristobal","nombre":"San Cristóbal","maqueta":false},{"numero":5,"id":"usme","nombre":"Usme","maqueta":false},{"numero":6,"id":"tunjuelito","nombre":"Tunjuelito","maqueta":false},{"numero":7,"id":"bosa","nombre":"Bosa","maqueta":false},{"numero":8,"id":"kennedy","nombre":"Kennedy","maqueta":true},{"numero":9,"id":"fontibon","nombre":"Fontibón","maqueta":false},{"numero":10,"id":"engativa","nombre":"Engativá","maqueta":false},{"numero":11,"id":"suba","nombre":"Suba","maqueta":false},{"numero":12,"id":"barrios-unidos","nombre":"Barrios Unidos","maqueta":false},{"numero":13,"id":"teusaquillo","nombre":"Teusaquillo","maqueta":true},{"numero":14,"id":"los-martires","nombre":"Los Mártires","maqueta":false},{"numero":15,"id":"antonio-narino","nombre":"Antonio Nariño","maqueta":false},{"numero":16,"id":"puente-aranda","nombre":"Puente Aranda","maqueta":false},{"numero":17,"id":"la-candelaria","nombre":"La Candelaria","maqueta":true},{"numero":18,"id":"rafael-uribe-uribe","nombre":"Rafael Uribe Uribe","maqueta":false},{"numero":19,"id":"ciudad-bolivar","nombre":"Ciudad Bolívar","maqueta":false},{"numero":20,"id":"sumapaz","nombre":"Sumapaz","maqueta":false}];
