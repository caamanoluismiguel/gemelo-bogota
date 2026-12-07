// QR de cada zona para el escritorio de site/ar/ (panel/ar/SINTESIS.md §2.6): un SVG por zona,
// generado aquí para no cargar una biblioteca de QR en el navegador. De paso escribe
// site/ar/zonas.js con lo que la página necesita de zonas.json (una sola fuente de verdad).
// Uso: node pipelines/ar-mesa/qr.mjs   → site/ar/qr/<zona>.svg y site/ar/zonas.js
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import qrcode from 'qrcode-generator';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const ZONAS = JSON.parse(fs.readFileSync(path.join(AQUI, 'zonas.json'), 'utf8'));
const destino = path.join(AQUI, '..', '..', 'site', 'ar', 'qr');
fs.mkdirSync(destino, { recursive: true });
for (const z of ZONAS.zonas) {
  const url = `${ZONAS.url_publica}?zona=${z.id}`;
  const qr = qrcode(0, 'M');
  qr.addData(url);
  qr.make();
  const n = qr.getModuleCount(), m = 4, lado = n + 2 * m;
  let d = '';
  for (let f = 0; f < n; f++) for (let c = 0; c < n; c++) if (qr.isDark(f, c)) d += `M${c + m} ${f + m}h1v1h-1z`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${lado} ${lado}" shape-rendering="crispEdges" role="img" aria-label="Código QR de ${url}"><rect width="${lado}" height="${lado}" fill="#fff"/><path d="${d}" fill="#1d1d1b"/></svg>\n`;
  fs.writeFileSync(path.join(destino, `${z.id}.svg`), svg);
  console.log(`${z.id}: ${url} · ${n} × ${n} módulos · ${svg.length} B`);
}

// zonas.js para la página: caja en lon y lat con la misma proyección local de generar.mjs.
const R = 6378137, RAD = Math.PI / 180;
const zonas = ZONAS.zonas.map((z) => {
  const [lon0, lat0] = z.centro, k = R * RAD, c = Math.cos(lat0 * RAD), [w, h] = z.tamano_m;
  const r6 = (v) => Math.round(v * 1e6) / 1e6;
  return { id: z.id, nombre: z.nombre, titulo: z.titulo, bajada: z.bajada, escala: z.escala, base_cm: z.base_cm,
    centro: z.centro, caja: [r6(lon0 - w / 2 / (k * c)), r6(lat0 - h / 2 / k), r6(lon0 + w / 2 / (k * c)), r6(lat0 + h / 2 / k)],
    momento_inicial: z.id === 'centro' ? z.momento_manana : ZONAS.momentos[2].id };
});
const js = `// Escrito por pipelines/ar-mesa/qr.mjs a partir de pipelines/ar-mesa/zonas.json. No editar a mano.
export const ZONAS = ${JSON.stringify(zonas, null, 1)};
export const MOMENTOS = ${JSON.stringify(ZONAS.momentos, null, 1)};
`;
fs.writeFileSync(path.join(destino, '..', 'zonas.js'), js);
console.log('site/ar/zonas.js: ' + js.length + ' B');
