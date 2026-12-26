'use strict';
// Pisos corregidos con la tabla de predios de Catastro. node pruebas/pisos-corregidos.prueba.js
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { revisar, cierre } = require('./util');
const K = require('../mapa-base/scripts/clases-fachada');
const P = require('../mapa-base/scripts/pisos-corregidos');
const raiz = path.join(__dirname, '..');
const ruta = path.join(raiz, 'mapa-base', 'datos', 'pisos-corregidos.json');
const lista = P.leerLista(ruta);
const falla = (f, re) => { try { f(); return false; } catch (e) { return re.test(e.message); } };

// La lista y el ancla.
revisar('las dos torres de la carrera 13 con 28 pisos', [614524, 610369].every((id) => lista.some((c) => c.id === id && c.de === 6 && c.a === 28)));
revisar('la carrera 6B corre los mismos números una caja al occidente', JSON.stringify([564563, 564603, 564597].map((id) => { const c = lista.find((q) => q.id === id); return [c.de, c.a, c.motivo]; })) === '[[2,18,"caja"],[18,25,"caja"],[25,2,"caja"]]');
const ancla = JSON.parse(fs.readFileSync(path.join(raiz, 'mapa-base', 'teselas-publicadas.json'), 'utf8')).archivos;
const huella = crypto.createHash('sha256').update(fs.readFileSync(ruta)).digest('hex');
revisar('la huella de la lista es la del ancla, en las teselas de cerca y de lejos', ['catastro-pisos-bogota.pmtiles', 'catastro-lejos-bogota.pmtiles'].every((n) => ancla[n].pisos.sha256 === huella));
const S = require('../mapa-base/sellar-sw');
const sha = 'a'.repeat(64), h = S.mapaTeselas({ archivos: { a: { sha256: sha }, b: { sha256: sha, pisos: { sha256: huella } }, c: { sha256: sha, clases: { sha256: huella } }, d: { sha256: sha, clases: { sha256: huella }, pisos: { sha256: huella } } } });
revisar('al cambiar los pisos, el visitante baja la tesela nueva', new Set([h.a, h.b, h.d]).size === 3 && h.c !== h.d);
const flujo = fs.readFileSync(path.join(raiz, '.github', 'workflows', 'pages.yml'), 'utf8');
revisar('el flujo de Pages escribe los pisos y arranca si cambia el script', flujo.includes('"mapa-base/scripts/pisos-corregidos.js", pisos["archivo"]') && flujo.includes('- "mapa-base/scripts/pisos-corregidos.js"'));
const ficha = fs.readFileSync(path.join(raiz, 'site', 'mapa.js'), 'utf8');
revisar('la ficha dice de dónde sale el número', /p\.pisos_const \? `tabla de predios de Catastro; su mapa de construcciones dice \$\{p\.pisos_const\}`\s+: p\.pisos_caja \? `Catastro, con los pisos corridos una caja/.test(ficha) && ficha.includes("tipo: p.pisos_caja ? 'inferido' : 'de_fuente'"));

// Una capa inventada: claves, valores y polígonos.
const v = (...n) => { const s = []; for (const x of n) K.escribirVarint(s, x); return Buffer.from(s); };
const cuadro = (x, y, l) => [x, y, x + l, y, x + l, y + l, x, y + l];
const objeto = (id, tags, ps) => K.bloque(2, Buffer.concat([v(8, id), K.bloque(2, v(...tags)), v(24, 3), K.bloque(4, P.escribirGeo(ps))]));
const capa = (objetos) => Buffer.concat([K.bloque(1, Buffer.from('construcciones')), ...objetos, K.bloque(3, Buffer.from('pisos')), K.bloque(3, Buffer.from('clase')), ...[6, 9].map((n) => K.bloque(4, v(40, n))), v(40, 4096), v(120, 2)]);
const leer = (b) => {
  const cs = K.campos(b), claves = cs.filter((c) => c.f === 3).map((c) => c.v.toString()), valores = cs.filter((c) => c.f === 4).map((c) => K.campos(c.v)[0].v);
  return cs.filter((c) => c.f === 2).map((c) => {
    const g = K.campos(c.v), t = g.find((x) => x.f === 2).v, p = {};
    for (let i = 0, k, w; i < t.length;) { [k, i] = K.varint(t, i); [w, i] = K.varint(t, i); p[claves[k]] = valores[w]; }
    return { id: g.find((x) => x.f === 1).v, p, ps: P.poligonos(g.find((x) => x.f === 4).v) };
  });
};
const con = [cuadro(10, 10, 100), [30, 30, 30, 60, 60, 60, 60, 30]];
revisar('la geometría se lee y se escribe igual, con patio y varios polígonos', JSON.stringify(P.poligonos(P.escribirGeo([con, [cuadro(500, 700, 30)]]))) === JSON.stringify([con, [cuadro(500, 700, 30)]]));
const c0 = { id: 7, de: 6, a: 28, motivo: 'predios', lon: -74.069015, lat: 4.619094 };
const cuenta = () => {};
let r = leer(P.corregir(capa([objeto(7, [0, 0, 1, 1], [con]), objeto(8, [0, 0, 1, 1], [con])]), 16, 19284, 31925, [c0], cuenta));
revisar('de cerca cambia solo la de la lista y guarda lo de antes', JSON.stringify(r[0].p) === '{"pisos":28,"clase":9,"pisos_const":6}' && JSON.stringify(r[1].p) === '{"pisos":6,"clase":9}');
revisar('la geometría de cerca no se toca', JSON.stringify(r[0].ps) === JSON.stringify([con]));
revisar('si la tesela ya no trae los pisos de antes, para', falla(() => P.corregir(capa([objeto(7, [0, 1], [con])]), 16, 19284, 31925, [c0], cuenta), /se rehicieron/));
// De lejos: el polígono junto al punto sale aparte y el resto de la manzana queda como estaba.
const n = 2 ** 15, mx = (c0.lon + 180) / 360 * n, my = (1 - Math.asinh(Math.tan(c0.lat * Math.PI / 180)) / Math.PI) / 2 * n;
const tx = Math.floor(mx), ty = Math.floor(my), px = Math.round((mx - tx) * 4096), py = Math.round((my - ty) * 4096);
const junto = cuadro(px - 30, py - 30, 60), aparte = cuadro(px + 400, py, 60);
r = leer(P.corregir(capa([objeto(3, [0, 0], [[aparte], [junto]])]), 15, tx, ty, [c0], cuenta));
revisar('de lejos se separa solo el polígono de la torre', r.length === 2 && r[0].p.pisos === 6 && JSON.stringify(r[0].ps) === JSON.stringify([[aparte]]) && r[1].p.pisos === 28 && r[1].p.pisos_const === 6 && JSON.stringify(r[1].ps) === JSON.stringify([[junto]]));
const vecino = cuadro(px + 40, py + 40, 60);
r = leer(P.corregir(capa([objeto(3, [0, 0], [[vecino], [junto]])]), 15, tx, ty, [c0], cuenta));
revisar('de lejos, con dos polígonos cerca, cambia solo el más cercano', r.length === 2 && JSON.stringify(r[0].ps) === JSON.stringify([[vecino]]) && JSON.stringify(r[1].ps) === JSON.stringify([[junto]]));
const c1 = { ...c0, motivo: 'caja' };
r = leer(P.corregir(capa([objeto(7, [0, 0], [con])]), 16, 19284, 31925, [c1], cuenta));
revisar('el motivo caja deja lo de antes en pisos_caja', JSON.stringify(r[0].p) === '{"pisos":28,"pisos_caja":6}');
revisar('el motivo caja no va en la vista de muy lejos', P.corregir(capa([objeto(3, [0, 0], [[junto]])]), 13, Math.floor(tx / 4), Math.floor(ty / 4), [c1], cuenta) === null);
revisar('de lejos no toca a quien tiene otros pisos', P.corregir(capa([objeto(3, [0, 1], [[junto]])]), 15, tx, ty, [c0], cuenta) === null);

// Con las teselas de verdad, si están bajadas.
for (const nombre of ['catastro-pisos-bogota.pmtiles', 'catastro-lejos-bogota.pmtiles']) {
  const teselas = path.join(raiz, 'mapa-base', 'salida', nombre);
  if (!fs.existsSync(teselas)) { console.log('  (sin ' + nombre + ' en mapa-base/salida: no se prueba con la tesela real)'); continue; }
  const sal = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'pisos-')), nombre);
  const antes = console.log; console.log = () => {};
  let hechos; try { hechos = P.aplicar(ruta, teselas, sal); } finally { console.log = antes; }
  const zs = nombre.includes('lejos') ? [12, 13] : [14, 15, 16];
  revisar(nombre + ': las torres cambian en todos los acercamientos', zs.every((z) => hechos[z]) && (zs[0] === 12 || lista.every((c) => hechos[16][c.id])), JSON.stringify(hechos));
  const a = K.abrirPm(fs.readFileSync(teselas)), b = K.abrirPm(fs.readFileSync(sal));
  const otras = a.e.filter((x, i) => !a.datos.subarray(x.desde, x.desde + x.largo).equals(b.datos.subarray(b.e[i].desde, b.e[i].desde + b.e[i].largo)) || x.id !== b.e[i].id);
  revisar(nombre + ': las demás teselas quedan byte a byte iguales', a.e.length === b.e.length && otras.length === zs.length, otras.length + ' distintas');
  fs.rmSync(path.dirname(sal), { recursive: true });
}
cierre('Pisos corregidos');
