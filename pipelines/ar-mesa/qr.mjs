// QR de cada zona para el escritorio de site/ar/ (panel/ar/SINTESIS.md §2.6): un SVG por zona,
// generado aquí para no cargar una biblioteca de QR en el navegador. De paso escribe
// site/ar/zonas.js con lo que la página necesita de zonas.json (una sola fuente de verdad) y
// site/ar/localidades.json con los límites de las 20 localidades simplificados a 20 m (para ubicar el
// punto de ?en= y dibujar el mapa del selector; SINTESIS-LOCALIDADES.md §4).
// Uso: node pipelines/ar-mesa/qr.mjs   → site/ar/qr/<zona>.svg, site/ar/zonas.js y site/ar/localidades.json
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import qrcode from 'qrcode-generator';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const ZONAS = JSON.parse(fs.readFileSync(path.join(AQUI, 'zonas.json'), 'utf8'));
const NOMBRES = JSON.parse(fs.readFileSync(path.join(AQUI, 'nombres.json'), 'utf8')).localidades;
const destino = path.join(AQUI, '..', '..', 'site', 'ar', 'qr');
fs.mkdirSync(destino, { recursive: true });
const TODAS = [...ZONAS.zonas, ...ZONAS.localidades.map((l) => ({ ...l, tipo: 'localidad' }))];
for (const z of TODAS) {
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
// El QR viejo de Chapinero (?zona=chapinero) ya no se usa: la página lo manda a la Calle 72.
fs.rmSync(path.join(destino, 'chapinero.svg'), { force: true });

// zonas.js para la página: caja en lon y lat con la misma proyección local de generar.mjs. Cada zona dice
// de dónde se bajan sus modelos (modelos_base y modelos_base_localidades de zonas.json).
const R = 6378137, RAD = Math.PI / 180;
const r6 = (v) => Math.round(v * 1e6) / 1e6;
const zonas = TODAS.map((z) => {
  const [lon0, lat0] = z.centro, k = R * RAD, c = Math.cos(lat0 * RAD), [w, h] = z.tamano_m;
  const loc = z.tipo === 'localidad';
  const momentos = loc ? ZONAS.momentos_localidades : ZONAS.momentos.map((m) => m.id);
  return { id: z.id, tipo: loc ? 'localidad' : z.id === 'bogota' ? 'ciudad' : 'cerca', nombre: z.nombre, lista: z.lista || z.nombre, titulo: z.titulo, bajada: z.bajada,
    escala: z.escala, base_cm: z.base_cm, centro: z.centro,
    caja: [r6(lon0 - w / 2 / (k * c)), r6(lat0 - h / 2 / k), r6(lon0 + w / 2 / (k * c)), r6(lat0 + h / 2 / k)],
    momentos, momento_inicial: z.momento_manana || (loc ? momentos[1] : ZONAS.momentos[2].id),
    modelos: loc ? ZONAS.modelos_base_localidades : ZONAS.modelos_base,
    ...(z.alias ? { alias: z.alias } : {}), ...(loc ? { numero: z.numero, nivel: z.nivel } : {}) };
});
const localidades = NOMBRES.map((l) => ({ numero: l.numero, id: l.id, nombre: l.nombre, maqueta: ZONAS.localidades.some((z) => z.id === l.id) }));
const js = `// Escrito por pipelines/ar-mesa/qr.mjs a partir de pipelines/ar-mesa/zonas.json y nombres.json. No editar a mano.
export const ZONAS = ${JSON.stringify(zonas, null, 1)};
export const MOMENTOS = ${JSON.stringify(ZONAS.momentos, null, 1)};
export const LOCALIDADES = ${JSON.stringify(localidades)};
`;
fs.writeFileSync(path.join(destino, '..', 'zonas.js'), js);
console.log('site/ar/zonas.js: ' + js.length + ' B');

// localidades.json: polígonos de la SDP simplificados a 20 m (DuckDB), coordenadas con 5 decimales.
const SALIDA_MAPA = process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida');
const limites = path.join(SALIDA_MAPA, 'trabajo', 'limites', 'localidades.geojsonseq');
if (fs.existsSync(limites)) {
  const k = R * RAD, c = Math.cos(4.6 * RAD);
  const sql = `LOAD spatial; SET geometry_always_xy = true;
SELECT codigo, ST_AsGeoJSON(ST_Affine(ST_SimplifyPreserveTopology(ST_Affine(geom, ${k * c}, 0, 0, ${k}, 0, 0), 20), ${1 / (k * c)}, 0, 0, ${1 / k}, 0, 0)) AS g
FROM ST_Read('${limites}') ORDER BY codigo;`;
  const filas = JSON.parse(execFileSync('duckdb', ['-no-agent', '-json', '-c', sql], { encoding: 'utf8', maxBuffer: 1 << 26 }));
  const red = (v) => Array.isArray(v) ? v.map(red) : Math.round(v * 1e5) / 1e5;
  const feats = filas.map((f) => {
    const n = NOMBRES.find((x) => x.codigo === f.codigo), g = typeof f.g === 'string' ? JSON.parse(f.g) : f.g;
    return { numero: n.numero, id: n.id, nombre: n.nombre, tipo: g.type, coordenadas: red(g.coordinates) };
  }).sort((a, b) => a.numero - b.numero);
  const out = { _nota: 'Límites de las 20 localidades: Secretaría Distrital de Planeación (SDP), Datos Abiertos Bogotá, CC BY 4.0. Simplificados a 20 m por pipelines/ar-mesa/qr.mjs; solo sirven para ubicar un punto y para el mapa del selector.', localidades: feats };
  const txt = JSON.stringify(out);
  fs.writeFileSync(path.join(destino, '..', 'localidades.json'), txt + '\n');
  console.log(`site/ar/localidades.json: ${txt.length} B, ${feats.length} localidades`);
} else console.log(`SALTA  site/ar/localidades.json: falta ${limites}`);
