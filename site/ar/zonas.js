// Escrito por pipelines/ar-mesa/qr.mjs a partir de pipelines/ar-mesa/zonas.json. No editar a mano.
export const ZONAS = [
 {
  "id": "centro",
  "nombre": "Centro de Bogotá",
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
  "momento_inicial": "1221-0700"
 },
 {
  "id": "chapinero",
  "nombre": "Chapinero por la Calle 72",
  "titulo": "Chapinero en tu mesa",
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
  "momento_inicial": "1221-1630"
 },
 {
  "id": "bogota",
  "nombre": "Bogotá entera",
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
  "momento_inicial": "1221-0700"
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
