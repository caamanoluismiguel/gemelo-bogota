# Plaza de Bolívar: del modelo de Luis Miguel Caamaño al mapa

El modelo original (Blender, 3,7 millones de triángulos) no está en el repositorio. Con el GLB exportado:

```
npm i @gltf-transform/core@4 @gltf-transform/extensions@4 draco3dgltf meshoptimizer sharp
node 0-leer.mjs modelo.glb obra
node 1-separar.mjs modelo.glb obra
g++ -O3 -march=native -o hornear 2-hornear.cpp -lpthread
./hornear obra cerca && ./hornear obra lejos
python3 3-piso.py obra piso.jpg          # numpy y Pillow
node 4-catalogar.mjs obra piso.jpg ../../../mapa-base/salida
node ../../../pruebas/hitos.prueba.js
```

**Ubicación.** El giro (301,75°) y el corrimiento salen de comparar las plantas de los edificios del
modelo con las huellas de Catastro (UAECD) en una imagen de 0,25 m por píxel y buscar dónde coinciden
mejor. Quedan a cerca de 1 m. La escala salió 1,00, así que no se tocó.

**Qué es de quién.** El modelo es de Luis Miguel Caamaño. Las plantas de los volúmenes marcados «OSM»
son de © colaboradores de OpenStreetMap (ODbL). Las tres imágenes de piedra y el terreno lejano del
archivo original no se publican.
