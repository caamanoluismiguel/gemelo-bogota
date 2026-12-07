# ar-mesa: los modelos de «Bogotwin en tu mesa»

Arma las maquetas de mesa del Centro (1:5.000, 60 × 40 cm) y de Chapinero (1:2.000, 50 × 50 cm) que usa `site/ar/`:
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
  --pattern catastro-pisos-bogota.pmtiles --pattern horizonte-bogota.hzn.gz --pattern orto-cerros-bogota.pmtiles
# entrada/NotoSans-Medium.ttf: Noto Sans Medium (SIL Open Font License 1.1), de notofonts
node generar.mjs                         # las dos zonas (o: node generar.mjs centro)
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
| Hitos (Colpatria, Catedral Primada, Capitolio, Santamaría) | Bogotwin, sobre la huella de Catastro | CC BY 4.0 |
| Rótulo | Noto Sans Medium | OFL 1.1 |

Nada de OpenStreetMap (ODbL) ni de TransMilenio (CC BY-SA): `generar.mjs` no abre esos archivos y
`pruebas/ar-mesa.prueba.js` lo revisa en el código y en cada malla.

## Supuestos que se dicen

- Cada piso mide 3 m. Es una aproximación, no una medida.
- Cielo despejado. La sombra de los edificios no se pinta en las fachadas en el USDZ (solo en el piso y los techos).
- Momentos del iPhone: 21 de diciembre y 21 de junio a las 7:00 a. m., 12:00 m. y 4:30 p. m. La mañana va a las
  7:00 y no a las 6:30 porque a las 6:30 los cerros dejan todo el Centro a la sombra.
- Chapinero va con Catastro z16 (sin el campo `techo`, así que los techos van en gris) y cae a z15 si se pasa de un tope.

## Pruebas

- `node pruebas/ar-mesa.prueba.js` (entra en `node pruebas/correr.js`; salta lo de los modelos si no están)
- `bash pruebas/ar-mesa-usd.sh` (usdchecker --arkit y lo demás del USD)
- `node pruebas/ar-mesa-xr.mjs [--capturas=carpeta]` (navegador: WebXR falso a 390 px, iPhone, escritorio, visor)
