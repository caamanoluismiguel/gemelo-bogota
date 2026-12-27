// Paso 4: escribe los GLB, su procedencia y su entrada en site/hitos/catalogo.json.
//
//   node 4-catalogar.mjs carpeta-de-trabajo piso.jpg [carpeta con las teselas publicadas]
//
// Ubicación: el modelo trae la plaza con su propio norte. El giro y el corrimiento de abajo salen de
// calzar las huellas de los edificios del modelo con las de Catastro : 301,75° y cerca de 1 m de margen (LEEME.md).
import fs from 'fs';
import path from 'path';
import zlib from 'zlib';
import { createRequire } from 'module';
import { fileURLToPath } from 'url';
import sharp from 'sharp';
const require = createRequire(import.meta.url), AQUI = path.dirname(fileURLToPath(import.meta.url));
const { idsBajo } = require('../catastro-ids'), { abrir } = require('../../../pruebas/pmtiles-leer'), { envolvente } = require('../modelar');
const [obra, imagenPiso, teselas] = process.argv.slice(2), SALIDA = path.join(AQUI, '../../../site/hitos');
const FECHA = '2026-12-27', RAD = Math.PI / 180;
const U = { lon: -74.0750288, lat: 4.5977906, giro: 301.75 * RAD, este: -45.75, sur: -29.25 };
const PALETA = JSON.parse(fs.readFileSync(path.join(AQUI, 'materiales.json'), 'utf8')).materiales;
const C = Math.cos(U.giro), S = Math.sin(U.giro);
const este = (x, z) => -C * x + S * z + U.este, sur = (x, z) => -S * x - C * z + U.sur;   // modelo → metros desde (lon, lat)
const kLat = 6378137 * RAD, kLon = kLat * Math.cos(U.lat * RAD);
const r1 = (v) => Math.round(v * 10) / 10;

const rect = (x0, x1, z0, z1) => [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
const CREDITO = 'Luis Miguel Caamaño';
// planta: lo que ocupa (coordenadas del modelo). sombra: [planta, alto]. frente: dónde toca el piso.
const H = {
  'catedral-primada': { nombre: 'Catedral Primada de Colombia', alto: 52, planta: [rect(-21.5, 22, -83, 1), rect(-8, 18, -112, -82)], frente: [[-20, 0, -0.3], [30, 0, -0.3], [80, 0, -0.3]],
    altos: [{ que: 'Torres', valor: '52 m', tipo: 'de_fuente', de: 'Wikipedia; el modelo coincide' }, { que: 'Nave', valor: '22 m', tipo: 'supuesto' }],
    sombra: [[rect(-20.5, 20.5, -82, 0), 15], [rect(-13, 13, -82, -2), 21], [rect(-20.5, 20.5, -6.5, 0.5), 19], [rect(-8, 8, -2, 1), 33], [rect(-20.3, -12.8, -6.8, 0.5), 45], [rect(12.8, 20.3, -6.8, 0.5), 45], [rect(-8, 8, -63, -47), 27], [rect(-7, 17, -102, -80), 12]] },
  'capilla-sagrario': { nombre: 'Capilla del Sagrario y Casa del Cabildo', alto: 24.5, planta: [rect(20, 45, -31, 2)], frente: 'catedral-primada',
    altos: [{ que: 'Alto', valor: '25 m en la espadaña', tipo: 'supuesto' }],
    sombra: [[rect(21, 33, -29, 0), 11], [rect(34, 44, -28, 0), 14], [rect(34, 44, -1.5, 0), 23]] },
  'palacio-arzobispal': { nombre: 'Palacio Arzobispal', alto: 19, planta: [rect(44, 86, -15, 1)], frente: 'catedral-primada',
    altos: [{ que: 'Alto', valor: '15 m; 19 m en el cuerpo de la esquina', tipo: 'supuesto' }], sombra: [[rect(45, 84, -14, 0), 15], [rect(74, 84, -8, 0), 19]] },
  capitolio: { nombre: 'Capitolio Nacional', alto: 18, planta: [rect(96, 194, 7, 105)], frente: [[97, 14, -0.8], [97, 57, -0.4], [97, 100, 0]],
    altos: [{ que: 'Alto', valor: '17 m, con la balaustrada a 18 m', tipo: 'supuesto' }], sombra: [[rect(97, 193, 8, 40), 17], [rect(97, 193, 72, 104), 17], [rect(97, 134, 8, 104), 17], [rect(165, 193, 8, 104), 17]] },
  'palacio-lievano': { nombre: 'Palacio Liévano (Alcaldía Mayor)', alto: 24, planta: [rect(-28, 85, 114, 229)], frente: [[-27, 116, 0], [28, 116, -0.2], [84, 116, 0]],
    altos: [{ que: 'Alto', valor: '17 m; 24 m en la mansarda', tipo: 'supuesto' }], sombra: [[rect(-27, 84, 116, 150), 17], [rect(-27, 84, 195, 228), 17], [rect(-27, 5, 116, 228), 17], [rect(55, 84, 116, 228), 17], [rect(-22, 82, 117, 126), 23]] },
  'palacio-justicia': { nombre: 'Palacio de Justicia', alto: 23, planta: [rect(-133, -34, 17, 104)], frente: [[-36, 20, -0.8], [-36, 60, -0.3], [-36, 100, 0]],
    altos: [{ que: 'Alto', valor: '21 m; 23 m en los pórticos', tipo: 'supuesto' }], sombra: [[rect(-131, -46, 18, 102), 21], [rect(-46, -35, 18, 102), 21]] },
  'casa-florero': { nombre: 'Casa del Florero (Museo de la Independencia)', alto: 10.4, planta: [rect(-58.5, -28, -29, 0)], frente: [[-30, -2, -0.3], [-61, -2, 0]],
    altos: [{ que: 'Alto', valor: '8 m; 10 m en el caballete', tipo: 'supuesto' }], sombra: [[rect(-61, -29, -10, -1), 9], [rect(-40, -28, -25, -9), 9]] },
  'monumento-bolivar': { nombre: 'Monumento a Bolívar', alto: 6.4, planta: [rect(39, 54, 47, 63)], frente: [[47, 55, 0.25]], sinCaja: true,
    altos: [{ que: 'Alto', valor: '6 m con el pedestal', tipo: 'supuesto' }], sombra: [[rect(45.8, 48.2, 53.8, 56.8), 4.2], [rect(46.4, 47.6, 54.8, 55.9), 6.2]] },
  'plaza-bolivar': { nombre: 'Plaza de Bolívar', alto: 6.2, planta: [rect(-22, 84, 14, 104)], frente: [[31, 60, 0]], sinCaja: true, sigueElSuelo: 0.15,
    altos: [{ que: 'Faroles', valor: '6 m', tipo: 'supuesto' }], sombra: [[rect(31, 31.4, 14, 14.4), 6]] }
};
const PLAZA = { x0: -32, x1: 88, z0: 18, z1: 111, a: [-22, 84, 18.6, 102] };   // lo que cubre piso.jpg, y lo que se usa
const osm = { capitolio: 1, 'palacio-lievano': 1, 'palacio-justicia': 1, 'capilla-sagrario': 1, 'casa-florero': 1 };

function leerNivel(nivel) {
  const b = fs.readFileSync(path.join(obra, nivel + '.sal')), f = new Float32Array(b.buffer, b.byteOffset, b.length / 4);
  const ids = fs.readFileSync(path.join(obra, 'hitos.txt'), 'utf8').trim().split('\n'), por = {};
  for (let i = 0; i < f.length; i += 8) { const k = Math.round(f[i + 7]); (por[ids[Math.floor(k / 100)]] ||= []).push([f[i], f[i + 1], f[i + 2], f[i + 3], f[i + 4], f[i + 5], f[i + 6], k % 100]); }
  return por;
}
const NIV = { cerca: leerNivel('cerca'), lejos: leerNivel('lejos') };

// Una malla: posiciones en 16 bits, normales y color en 8 (KHR_mesh_quantization).
function malla(id, vs, o) {
  const P = [], N = [], K = [], I = [], ya = new Map(), rincon = new Map();
  // La sombra de rincón se promedia entre las caras que comparten punto y normal: menos vértices y sin grano.
  const punto = (v) => v.slice(0, 3).map((a) => Math.round(a * 200)).join() + '|' + v.slice(3, 6).map((a) => Math.round(a * 16)).join() + '|' + v[7];
  for (const v of vs) { const c = punto(v), r = rincon.get(c); if (r) { r[0] += v[6]; r[1]++; } else rincon.set(c, [v[6], 1]); }
  for (const v of vs) {
    const [x, y, z, nx, ny, nz, , mat] = v, r = rincon.get(punto(v)), ao = r[0] / r[1];
    const m = PALETA[mat], e = este(x, z) - o.e, s = sur(x, z) - o.s, ne = -C * nx + S * nz, ns = -S * nx - C * nz;
    const luz = m.brilla ? 1 : 0.3 + 0.7 * Math.min(1, ao * 1.08);
    const n = [ne, ny, ns].map((v) => Math.round(v * 127)), k = [...m.color.map((c) => Math.round(c * luz)), 255 - 8 * (m.clase || 0)];
    const p = [e, y, s], cl = punto(v);
    let i = ya.get(cl);
    if (i === undefined) { i = P.length / 3; ya.set(cl, i); P.push(...p); N.push(...n); K.push(...k); }
    I.push(i);
  }
  return { P, N, K, I };
}
function piso(o) {
  const [x0, x1, z0, z1] = PLAZA.a, P = [], N = [], T = [], I = [], nx = 22, nz = 18;
  for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) {
    const x = x0 + (x1 - x0) * i / nx, z = z0 + (z1 - z0) * j / nz;
    P.push(este(x, z) - o.e, 0, sur(x, z) - o.s); N.push(0, 127, 0);
    T.push((x - PLAZA.x0) / (PLAZA.x1 - PLAZA.x0), (z - PLAZA.z0) / (PLAZA.z1 - PLAZA.z0));
    if (i < nx && j < nz) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1; I.push(a, c, b, b, c, c + 1); }
  }
  return { P, N, T, I };
}
function glb(id, partes, jpg) {
  const trozos = [], bv = [], ac = [], prim = []; let largo = 0;
  const vista = (buf, extra) => { const p = (4 - largo % 4) % 4; if (p) { trozos.push(Buffer.alloc(p)); largo += p; } bv.push({ buffer: 0, byteOffset: largo, byteLength: buf.length, ...extra }); trozos.push(buf); largo += buf.length; return bv.length - 1; };
  let q = [1e9, 1e9, 1e9], w = [-1e9, -1e9, -1e9];
  for (const m of partes) for (let i = 0; i < m.P.length; i++) { q[i % 3] = Math.min(q[i % 3], m.P[i]); w[i % 3] = Math.max(w[i % 3], m.P[i]); }
  const cen = q.map((v, i) => (v + w[i]) / 2), esc = Math.max(...q.map((v, i) => (w[i] - v) / 2)) || 1;
  for (const m of partes) {
    const n = m.P.length / 3, p = new Int16Array(n * 4), nn = new Int8Array(n * 4), a = {};
    const lo = [32767, 32767, 32767], hi = [-32767, -32767, -32767];
    for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) { const v = Math.round((m.P[3 * i + c] - cen[c]) / esc * 32767); p[4 * i + c] = v; lo[c] = Math.min(lo[c], v); hi[c] = Math.max(hi[c], v); nn[4 * i + c] = m.N[3 * i + c]; }
    ac.push({ bufferView: vista(Buffer.from(p.buffer), { byteStride: 8, target: 34962 }), componentType: 5122, normalized: true, count: n, type: 'VEC3', min: lo, max: hi }); a.POSITION = ac.length - 1;
    ac.push({ bufferView: vista(Buffer.from(nn.buffer), { byteStride: 4, target: 34962 }), componentType: 5120, normalized: true, count: n, type: 'VEC3' }); a.NORMAL = ac.length - 1;
    if (m.K) { ac.push({ bufferView: vista(Buffer.from(Uint8Array.from(m.K).buffer), { byteStride: 4, target: 34962 }), componentType: 5121, normalized: true, count: n, type: 'VEC4' }); a.COLOR_0 = ac.length - 1; }
    if (m.T) { ac.push({ bufferView: vista(Buffer.from(Float32Array.from(m.T).buffer), { target: 34962 }), componentType: 5126, count: n, type: 'VEC2' }); a.TEXCOORD_0 = ac.length - 1; }
    const I = n < 65536 ? Uint16Array.from(m.I) : Uint32Array.from(m.I);
    ac.push({ bufferView: vista(Buffer.from(I.buffer), { target: 34963 }), componentType: n < 65536 ? 5123 : 5125, count: I.length, type: 'SCALAR' });
    prim.push({ attributes: a, indices: ac.length - 1, material: m.T ? 1 : 0 });
  }
  const img = jpg ? vista(jpg, {}) : null, bin = Buffer.concat(trozos), falta = (4 - bin.length % 4) % 4;
  const base = { pbrMetallicRoughness: { metallicFactor: 0, roughnessFactor: 0.9 }, doubleSided: true };
  const js = { asset: { version: '2.0', generator: 'Bogotwin, pipelines/hitos/catedral-luis', copyright: '© ' + CREDITO + ', 2026' + (osm[id] ? '. Plantas de edificios: © colaboradores de OpenStreetMap (ODbL)' : '') },
    extensionsUsed: ['KHR_mesh_quantization'], extensionsRequired: ['KHR_mesh_quantization'], scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0, name: id, translation: cen, scale: [esc, esc, esc] }],
    meshes: [{ name: id, primitives: prim }], materials: jpg ? [base, { pbrMetallicRoughness: { ...base.pbrMetallicRoughness, baseColorTexture: { index: 0 } } }] : [base],
    ...(jpg ? { textures: [{ source: 0 }], images: [{ bufferView: img, mimeType: 'image/jpeg' }] } : {}),
    accessors: ac, bufferViews: bv, buffers: [{ byteLength: bin.length + falta }], extras: { procedencia: id + '.procedencia.json' } };
  let j = Buffer.from(JSON.stringify(js)); j = Buffer.concat([j, Buffer.alloc((4 - j.length % 4) % 4, 32)]);
  const B = Buffer.concat([bin, Buffer.alloc(falta)]), c = Buffer.alloc(20), d = Buffer.alloc(8);
  c.writeUInt32LE(0x46546c67, 0); c.writeUInt32LE(2, 4); c.writeUInt32LE(28 + j.length + B.length, 8); c.writeUInt32LE(j.length, 12); c.writeUInt32LE(0x4e4f534a, 16); d.writeUInt32LE(B.length, 0); d.writeUInt32LE(0x004e4942, 4);
  return Buffer.concat([c, j, d, B]);
}

const cf = path.join(SALIDA, 'catalogo.json'), cat = JSON.parse(fs.readFileSync(cf, 'utf8'));
const pisos = teselas && abrir(path.join(teselas, 'catastro-pisos-bogota.pmtiles')), partesOsm = teselas && abrir(path.join(teselas, 'osm-3d-bogota.pmtiles'));
const LICENCIA = { nombre: '© ' + CREDITO, url: 'https://github.com/caamanoluismiguel/gemelo-bogota' };
const jpgCerca = await sharp(imagenPiso).jpeg({ quality: 74, mozjpeg: true }).toBuffer(), jpgLejos = await sharp(imagenPiso).resize(640).jpeg({ quality: 70, mozjpeg: true }).toBuffer();
for (const [id, h] of Object.entries(H)) {
  const [x0, x1, z0, z1] = [Math.min(...h.planta.flat().map((p) => p[0])), Math.max(...h.planta.flat().map((p) => p[0])), Math.min(...h.planta.flat().map((p) => p[1])), Math.max(...h.planta.flat().map((p) => p[1]))];
  const o = { e: este((x0 + x1) / 2, (z0 + z1) / 2), s: sur((x0 + x1) / 2, (z0 + z1) / 2) };
  const lon = Math.round((U.lon + o.e / kLon) * 1e7) / 1e7, lat = Math.round((U.lat - o.s / kLat) * 1e7) / 1e7;
  const local = ([x, z]) => [r1(este(x, z) - o.e), r1(-(sur(x, z) - o.s))];
  const sal = {};
  for (const n of ['lejos', 'cerca']) {
    const p = [malla(id, NIV[n][id] || [], o)].filter((m) => m.I.length);
    if (id === 'plaza-bolivar') p.push(piso(o));
    sal[n] = { b: glb(id, p, id === 'plaza-bolivar' ? (n === 'cerca' ? jpgCerca : jpgLejos) : null), t: p.reduce((s, m) => s + m.I.length / 3, 0), v: p.reduce((s, m) => s + m.P.length / 3, 0) };
    if (n === 'cerca') sal[n].b = zlib.gzipSync(sal[n].b, { level: 9 });
    fs.writeFileSync(path.join(SALIDA, id + (n === 'cerca' ? '-cerca.glb.gz' : '.glb')), sal[n].b);
  }
  const antes = cat.hitos.find((x) => x.id === id);
  const huella = h.planta.map((r) => [r.map(([x, z]) => [U.lon + este(x, z) / kLon, U.lat - sur(x, z) / kLat])]);
  const ocultar = h.sinCaja ? { cerca: [], lejos: [], osm: [] } : pisos ? { cerca: idsBajo(pisos, 16, huella, 'centro').ids,
    lejos: [...new Set([14, 15].flatMap((z) => idsBajo(pisos, z, huella, 'cubre', 0.7).ids))].sort((a, b) => a - b), osm: idsBajo(partesOsm, 16, huella, 'centro', null, 'partes', 'id_osm').ids } : antes.ocultar;
  fs.writeFileSync(path.join(SALIDA, id + '.procedencia.json'), JSON.stringify({
    hito: h.nombre, archivo: id + '.glb', archivo_cerca: id + '-cerca.glb.gz', fecha: FECHA, autor: CREDITO, licencia: LICENCIA,
    atribucion: 'Modelo 3D de ' + CREDITO + (osm[id] ? '. La planta del edificio sale de © colaboradores de OpenStreetMap (ODbL)' : ''),
    tipo: 'modelado a mano en Blender por su autor (supuesto ilustrativo, no medido)',
    fuentes: [{ que: 'Modelo 3D de la catedral y la Plaza de Bolívar', de: CREDITO + ', archivo Catedral_Bogota_Photo_Angles.blend, 2026' },
      { que: 'Ubicación y giro, ajustados a la huella', de: 'UAECD, Catastro Bogotá, construcciones', licencia: 'CC BY 4.0', url: 'https://datosabiertos.bogota.gov.co/' },
      ...(osm[id] ? [{ que: 'Planta del volumen del edificio, dentro del modelo', de: '© colaboradores de OpenStreetMap', licencia: 'ODbL 1.0', url: 'https://www.openstreetmap.org/copyright' }] : []),
      ...(id === 'catedral-primada' ? [{ que: 'Torres de 52 m (el modelo coincide)', de: 'Wikipedia en español, «Catedral Primada de Colombia»', url: 'https://es.wikipedia.org/wiki/Catedral_Primada_de_Colombia' }] : [])],
    supuestos: ['La forma, los detalles y los altos sin fuente son del autor del modelo, a la vista; no son una medida.', 'Los colores se rehicieron: los materiales de Blender no pasan a la web. El color de la piedra sale del tono promedio que usa el modelo.'],
    referencias_visuales: 'Fotos del lugar, solo para mirar la forma; ninguna foto va dentro del modelo.',
    cambios: 'Quitamos lo que Bogotwin ya tiene (cerros, calles y casas vecinas) y las caras que no se ven, y redujimos triángulos: error de 2 cm de cerca y 12 cm de lejos. La sombra de los rincones va en el color. Los adoquines van dibujados en una imagen.',
    ajuste: { giro_grados: 301.75, este_m: U.este, sur_m: U.sur, escala: 1, margen: 'cerca de 1 m contra las huellas de Catastro' },
    origen: { lon, lat, ejes: 'x este, y arriba, z sur, en metros; y = 0 en el piso de la plaza' }, triangulos: sal.lejos.t, triangulos_cerca: sal.cerca.t, bytes: sal.lejos.b.length, bytes_cerca: sal.cerca.b.length
  }, null, 1) + '\n');
  const fr = typeof h.frente === 'string' ? H[h.frente].frente : h.frente;
  const e = { id, nombre: h.nombre, lon, lat, glb: `hitos/${id}.glb`, bytes: sal.lejos.b.length, triangulos: sal.lejos.t,
    cerca: { glb: `hitos/${id}-cerca.glb.gz`, bytes: sal.cerca.b.length, triangulos: sal.cerca.t },
    alto: h.alto, altos: h.altos, tipo: 'autor', autor: CREDITO, fuente: 'Modelo 3D de ' + CREDITO + (osm[id] ? ', con plantas de OpenStreetMap' : ''), licencia: LICENCIA, procedencia: `hitos/${id}.procedencia.json`,
    contorno: envolvente(h.planta.flat().map(local)), sueloEn: fr.map(([x, z, d]) => [...local([x, z]), d]), ...(h.sigueElSuelo ? { sigueElSuelo: h.sigueElSuelo } : {}), ...(h.sinCaja ? { sinCaja: true } : {}),
    ocultar, sombra: h.sombra.map(([r, alto]) => ({ anillo: r.map(local), alto })) };
  const i = cat.hitos.findIndex((x) => x.id === id);
  if (i >= 0) cat.hitos[i] = e; else cat.hitos.push(e);
  console.log(id.padEnd(20), 'lejos', sal.lejos.t, sal.lejos.b.length, '· cerca', sal.cerca.t, sal.cerca.v, sal.cerca.b.length, JSON.stringify(ocultar));
}
cat._nota = 'Hitos 3D del mapa (site/hitos.js). Los modelados los escribe pipelines/hitos/modelar.js, los de fotogrametría pipelines/hitos/fotogrametria.js y los de la Plaza de Bolívar, del modelo de Luis Miguel Caamaño, pipelines/hitos/catedral-luis; los ids de «ocultar» son de las teselas publicadas del release indicado y se rehacen con catastro-ids.js.';
fs.writeFileSync(cf, JSON.stringify(cat, null, 1) + '\n');
