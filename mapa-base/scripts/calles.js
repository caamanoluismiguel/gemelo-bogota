'use strict';
// Índice de calles y sitios con nombre para el buscador (OpenStreetMap, ODbL 1.0).
//
//   node scripts/calles.js [salida/osm-bogota.pmtiles] [salida/osm-3d-bogota.pmtiles]
//   (desde mapa-base/, después de «make osm» y «make osm3d»)
//
// Lee los nombres de nuestras propias teselas z15, así que no baja nada. De cada calle guarda su
// trazo simplificado (unos 12 m), que alcanza para volar hasta ella y para hallar una esquina
// cruzando dos trazos en el navegador. Va en su propio archivo porque OSM es ODbL y los límites
// de buscador.json son CC BY: un archivo, una licencia (mapa-base/FUENTES.md).
const fs = require('fs');
const path = require('path');
const { abrir } = require('../../pruebas/pmtiles-leer.js');
const MVT = require('../../site/mvt.js');

const Z = 15, N = 2 ** Z, RAD = Math.PI / 180;
const CAJA = [-74.45, 4.40, -73.98, 4.85];
const ORIGEN = [-74.45, 4.40];      // los trazos van en pasos desde aquí
const PASO = 1e-4;                  // grados: unos 11 m
const KX = 111320 * Math.cos(4.65 * RAD), KY = 110574;
const tx = (lon) => Math.floor(((lon + 180) / 360) * N);
const ty = (lat) => Math.floor(((1 - Math.asinh(Math.tan(lat * RAD)) / Math.PI) / 2) * N);
const aMetros = (x, y, ext, p) => {
  const lon = ((x + p[0] / ext) / N) * 360 - 180;
  const lat = Math.atan(Math.sinh(Math.PI * (1 - (2 * (y + p[1] / ext)) / N))) / RAD;
  return [(lon - ORIGEN[0]) * KX, (lat - ORIGEN[1]) * KY];
};

// Recorta un trazo al cuadro de su tesela: el margen repite pedazos de la vecina.
function recortar(l, ext) {
  const partes = [];
  let act = null;
  const corte = (a, b) => {
    let t0 = 0, t1 = 1;
    const d = [b[0] - a[0], b[1] - a[1]];
    for (const [p, q] of [[-d[0], a[0]], [d[0], ext - a[0]], [-d[1], a[1]], [d[1], ext - a[1]]]) {
      if (p === 0) { if (q < 0) return null; continue; }
      const r = q / p;
      if (p < 0) { if (r > t1) return null; if (r > t0) t0 = r; } else { if (r < t0) return null; if (r < t1) t1 = r; }
    }
    return [[a[0] + t0 * d[0], a[1] + t0 * d[1]], [a[0] + t1 * d[0], a[1] + t1 * d[1]], t1];
  };
  for (let i = 1; i < l.length; i++) {
    const c = corte(l[i - 1], l[i]);
    if (!c) { act = null; continue; }
    if (!act) { act = [c[0]]; partes.push(act); }
    act.push(c[1]);
    if (c[2] < 1) act = null;
  }
  return partes;
}

const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2;
function aSegmento(p, a, b) {
  const vx = b[0] - a[0], vy = b[1] - a[1], L = vx * vx + vy * vy;
  const t = L ? Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L)) : 0;
  return Math.sqrt(d2(p, [a[0] + t * vx, a[1] + t * vy]));
}
const aTrazo = (p, l) => { let m = Infinity; for (let i = 1; i < l.length; i++) m = Math.min(m, aSegmento(p, l[i - 1], l[i])); return m; };
const largo = (l) => { let s = 0; for (let i = 1; i < l.length; i++) s += Math.sqrt(d2(l[i - 1], l[i])); return s; };
function simplificar(l, tol) {
  if (l.length < 3) return l;
  let k = 0, m = 0;
  for (let i = 1; i < l.length - 1; i++) { const d = aSegmento(l[i], l[0], l[l.length - 1]); if (d > m) { m = d; k = i; } }
  return m <= tol ? [l[0], l[l.length - 1]] : simplificar(l.slice(0, k + 1), tol).slice(0, -1).concat(simplificar(l.slice(k), tol));
}
// Une los pedazos que se tocan (menos de 30 m entre puntas).
function encadenar(ps) {
  const L = ps.slice();
  for (let i = 0; i < L.length; i++) {
    for (let j = i + 1; j < L.length; j++) {
      const a = L[i], b = L[j], t = 900;
      let u = null;
      if (d2(a[a.length - 1], b[0]) < t) u = a.concat(b.slice(1));
      else if (d2(a[a.length - 1], b[b.length - 1]) < t) u = a.concat(b.slice().reverse().slice(1));
      else if (d2(a[0], b[b.length - 1]) < t) u = b.concat(a.slice(1));
      else if (d2(a[0], b[0]) < t) u = b.slice().reverse().concat(a.slice(1));
      if (u) { L[i] = u; L.splice(j, 1); j = i; }
    }
  }
  return L;
}
// Puntos cada 40 m a lo largo de un trazo.
function sembrar(l) {
  const r = [l[0]];
  for (let i = 1; i < l.length; i++) {
    const n = Math.ceil(Math.sqrt(d2(l[i - 1], l[i])) / 40);
    for (let k = 1; k <= n; k++) r.push([l[i - 1][0] + ((l[i][0] - l[i - 1][0]) * k) / n, l[i - 1][1] + ((l[i][1] - l[i - 1][1]) * k) / n]);
  }
  return r;
}
// La otra calzada de la misma vía (a menos de 50 m de lo que ya hay) no agrega nada. Va antes de
// encadenar: encadenadas, las dos calzadas se vuelven un lazo que pesa el doble.
function sinDobles(ls) {
  const q = [];
  for (const l of ls.slice().sort((a, b) => largo(b) - largo(a))) {
    if (q.length && sembrar(l).every((p) => q.some((k) => aTrazo(p, k) < 50))) continue;
    q.push(l);
  }
  return q;
}
function recorrer(archivo, capa, tipo, hacer) {
  for (let x = tx(CAJA[0]); x <= tx(CAJA[2]); x++) for (let y = ty(CAJA[3]); y <= ty(CAJA[1]); y++) {
    const b = archivo.tesela(Z, x, y);
    const c = b && MVT.leerCapa(b, capa, tipo);
    if (c) for (const o of c.objetos) if (o.propiedades.nombre) hacer(o, x, y, c.extension);
  }
}

const osm = abrir(process.argv[2] || 'salida/osm-bogota.pmtiles');
const calles = new Map();
recorrer(osm, 'vias', 2, (o, x, y, ext) => {
  const n = String(o.propiedades.nombre).replace(/\s+/g, ' ').trim();
  if (n.length < 4 || /^(estaci[oó]n|puente peatonal|acceso|entrada|salida)\b/i.test(n)) return;
  for (const l of o.anillos) for (const p of recortar(l, ext)) {
    if (p.length < 2) continue;
    if (!calles.has(n)) calles.set(n, []);
    calles.get(n).push(p.map((q) => aMetros(x, y, ext, q)));
  }
});
// «Avenida Calle 72» y «Calle 72» son la misma vía: se juntan bajo el nombre con más trazo.
const vias = new Map();
for (const [n, ps] of calles) {
  const k = n.toLowerCase().replace(/^avenida (?=(calle|carrera) \d)/, '');
  const v = vias.get(k) || { ps: [], nombre: n, mayor: 0 };
  const m = ps.reduce((s, l) => s + largo(l), 0);
  if (m > v.mayor) { v.mayor = m; v.nombre = n; }
  v.ps.push(...ps);
  vias.set(k, v);
}
const filas = [];
let puntos = 0;
for (const { nombre: n, ps } of [...vias.values()].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es', { numeric: true }))) {
  let ls = sinDobles(encadenar(sinDobles(ps)).map((l) => simplificar(l, 12)));
  // Conectores y orejas de menos de 40 m no ayudan a hallar una calle que mide cuadras.
  if (ls.length && largo(ls[0]) > 200) ls = ls.filter((l) => largo(l) >= 40);
  const trazos = ls.map((l) => {
    const out = [];
    let ax = 0, ay = 0;
    for (const p of l) {
      const x = Math.round(p[0] / KX / PASO), y = Math.round(p[1] / KY / PASO);
      if (out.length && x === ax && y === ay) continue;
      out.push(x - ax, y - ay); ax = x; ay = y; puntos++;
    }
    return out;
  }).filter((t) => t.length >= 4);
  if (trazos.length) filas.push([n, ...trazos]);
}

// Sitios: parques, plazas y jardines con nombre, y los edificios con nombre de la capa 3D.
const CLASE = { parque: 'Parque', jardin: 'Jardín', reserva: 'Reserva', bosque: 'Bosque' };
const sitios = new Map();
const caja = (o, x, y, ext) => { const ps = o.anillos.flat().map((p) => aMetros(x, y, ext, p)); const xs = ps.map((p) => p[0]), ys = ps.map((p) => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
function sumar(n, clase, b) {
  n = String(n).replace(/\s+/g, ' ').trim();
  if (n.length < 5 || !/\p{L}{4}/u.test(n)) return;
  // El mismo nombre en dos sitios de la ciudad son dos sitios; pegados (teselas vecinas), uno.
  const lista = sitios.get(n) || [];
  const v = lista.find((s) => s.b[0] - 60 <= b[2] && s.b[2] + 60 >= b[0] && s.b[1] - 60 <= b[3] && s.b[3] + 60 >= b[1]);
  if (v) v.b = [Math.min(v.b[0], b[0]), Math.min(v.b[1], b[1]), Math.max(v.b[2], b[2]), Math.max(v.b[3], b[3])];
  else lista.push({ clase, b });
  sitios.set(n, lista);
}
recorrer(osm, 'verde', 3, (o, x, y, ext) => { const c = CLASE[o.propiedades.clase]; if (c && !/privad/i.test(o.propiedades.nombre)) sumar(o.propiedades.nombre, c, caja(o, x, y, ext)); });
const ruta3d = process.argv[3] || 'salida/osm-3d-bogota.pmtiles';
if (fs.existsSync(ruta3d)) {
  // De los edificios con nombre entran los que alguien buscaría; no «Torre 8» ni un conjunto.
  const SI = /museo|planetario|plaza|centro comercial|biblioteca|hospital|universidad|bas[ií]lica|templo|catedral|torre (colpatria|bancolombia|krystal|sigma|cusezar)|bacat[aá]|procuradur[ií]a|centro de comercio|torres (del parque|blancas)|cade |centro administrativo|coliseo|estadio/i;
  recorrer(abrir(ruta3d), 'partes', 3, (o, x, y, ext) => { if (SI.test(o.propiedades.nombre)) sumar(o.propiedades.nombre, 'Edificio', caja(o, x, y, ext)); });
}
const g = (v, k) => Math.round((v / k) * 1e5) / 1e5;
const listaSitios = [...sitios].sort((a, b) => a[0].localeCompare(b[0], 'es')).flatMap(([n, ls]) => ls.map((s) => [n, s.clase,
  g(s.b[0], KX), g(s.b[1], KY), g(s.b[2], KX), g(s.b[3], KY)].map((v, i) => (i === 2 || i === 4 ? Math.round((v + ORIGEN[0]) * 1e5) / 1e5 : i > 2 ? Math.round((v + ORIGEN[1]) * 1e5) / 1e5 : v))));

const salida = {
  fuente: '© colaboradores de OpenStreetMap, extracto de Geofabrik del 22 nov 2026',
  licencia: { nombre: 'ODbL 1.0', url: 'https://opendatacommons.org/licenses/odbl/1-0/', familia: 'odbl' },
  nota: 'Trazos simplificados: pares dx, dy en pasos de «paso» grados desde «origen»; el primero de cada trazo es absoluto. Los hace mapa-base/scripts/calles.js.',
  origen: ORIGEN, paso: PASO,
  calles: filas,
  campos_sitios: ['nombre', 'clase', 'x0', 'y0', 'x1', 'y1'],
  sitios: listaSitios
};
const destino = path.join(__dirname, '../../site/datos/calles.json');
fs.writeFileSync(destino, JSON.stringify(salida));
const z = require('zlib').gzipSync(fs.readFileSync(destino)).length;
console.log(`calles.json: ${filas.length} calles, ${puntos} puntos, ${listaSitios.length} sitios; ${(fs.statSync(destino).size / 1024).toFixed(0)} KB, ${(z / 1024).toFixed(0)} KB comprimido`);
