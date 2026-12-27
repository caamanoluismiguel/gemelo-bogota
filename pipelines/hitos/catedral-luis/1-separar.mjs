// Paso 1: del modelo de Luis Miguel Caamaño (GLB de Blender con Draco) a piezas livianas por edificio.
//
//   node 1-separar.mjs modelo.glb carpeta-de-trabajo
//
// Lee cada objeto, lo reparte en su hito (catedral, sagrario, palacios, plaza…), bota lo que Bogotwin
// ya tiene (cerros, calles, casas vecinas) y lo que no se alcanza a ver, y quita triángulos sin mover
// la superficie más de lo que se dice abajo. Deja dos niveles: «cerca» y «lejos».
// Lo que sigue (caras tapadas, sombra de rincón, normales) lo hace 2-hornear.cpp.
import fs from 'fs';
import path from 'path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import draco from 'draco3dgltf';
import { MeshoptSimplifier as S } from 'meshoptimizer';

const [entrada, salida] = process.argv.slice(2);
fs.mkdirSync(salida, { recursive: true });
await S.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco.createDecoderModule() });
const raiz = (await io.read(entrada)).getRoot();
const mats = raiz.listMaterials().map((m) => m.getName());

// Error máximo de la superficie (m), y desde qué tamaño (m) se queda una pieza.
const NIVELES = { cerca: { error: 0.02, talla: 0.14, delgado: 0.03 }, lejos: { error: 0.12, talla: 1.1, delgado: 0.22 } };

// ── Qué se deja por fuera ──
const FUERA = /^(Real terrain|Site ground|Street kerb|Calle \d|Carrera \d|IDPC module pavers|Individual overlapping barrel|Crossing dome individual tile|Embedded rubble stone|Pipe fixing|Plaza stone apron|Plaza drainage|Plaza side drainage|Clock minute tick|Bolívar podium \| stone joint|Bolívar pedestal \| ashlar bed)|eave barrel/;
const CON_OSM = /^(Capitolio Nacional|Palacio de Justicia|Palacio Liévano|Casa del Cabildo|Casa del Florero) \|/;

function hitoDe(n, lo, hi) {
  if (/^(Capitolio)/.test(n)) return 'capitolio';
  if (/^(Liévano|Palacio Liévano)/.test(n)) return 'palacio-lievano';
  if (/^(Justicia|Palacio de Justicia)/.test(n)) return 'palacio-justicia';
  if (/^(Florero|Casa del Florero)/.test(n)) return 'casa-florero';
  if (/^Arzobispal/.test(n)) return 'palacio-arzobispal';
  if (/^(Sagrario|Cabildo|Casa del Cabildo)/.test(n)) return 'capilla-sagrario';
  if (/^(Bolívar|Simón Bolívar)/.test(n)) return 'monumento-bolivar';
  if (/^(Plaza|Historic (double )?lamp)/.test(n) || (/^(Lantern|Glazing)/.test(n) && lo[2] > 10)) return 'plaza-bolivar';
  return 'catedral-primada';
}
function matriz(n) {
  const M = n.getWorldMatrix();
  return { M, gira: M[0] * (M[5] * M[10] - M[9] * M[6]) - M[4] * (M[1] * M[10] - M[9] * M[2]) + M[8] * (M[1] * M[6] - M[5] * M[2]) < 0 };
}

const objetos = [];
for (const n of raiz.listNodes()) {
  const malla = n.getMesh();
  if (!malla) continue;
  const nombre = n.getName();
  if (FUERA.test(nombre) || (/OSM/.test(nombre) && !CON_OSM.test(nombre))) continue;
  const { M, gira } = matriz(n);
  for (const p of malla.listPrimitives()) {
    const a = p.getAttribute('POSITION'), k = a.getCount(), pos = new Float32Array(k * 3), q = [];
    const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < k; i++) {
      a.getElement(i, q);
      for (let c = 0; c < 3; c++) {
        const v = M[c] * q[0] + M[4 + c] * q[1] + M[8 + c] * q[2] + M[12 + c];
        pos[3 * i + c] = v; lo[c] = Math.min(lo[c], v); hi[c] = Math.max(hi[c], v);
      }
    }
    const idx = Uint32Array.from(p.getIndices().getArray());
    if (gira) for (let i = 0; i < idx.length; i += 3) { const t = idx[i]; idx[i] = idx[i + 1]; idx[i + 1] = t; }
    objetos.push({ nombre, hito: hitoDe(nombre, lo, hi), mat: mats.indexOf(p.getMaterial().getName()), pos, idx, lo, hi });
  }
}

// Vértices en el mismo punto (a 0,5 mm) pasan a ser uno: así las aristas se pueden recoger.
function soldar(o) {
  const m = new Map(), re = new Uint32Array(o.pos.length / 3), v = [];
  for (let i = 0; i < re.length; i++) {
    const k = [0, 1, 2].map((c) => Math.round(o.pos[3 * i + c] * 2000)).join();
    let j = m.get(k);
    if (j === undefined) { j = v.length / 3; m.set(k, j); v.push(o.pos[3 * i], o.pos[3 * i + 1], o.pos[3 * i + 2]); }
    re[i] = j;
  }
  const idx = [];
  for (let i = 0; i < o.idx.length; i += 3) {
    const a = re[o.idx[i]], b = re[o.idx[i + 1]], c = re[o.idx[i + 2]];
    if (a !== b && b !== c && a !== c) idx.push(a, b, c);
  }
  return { pos: Float32Array.from(v), idx: Uint32Array.from(idx) };
}

// Área que mira a cada lado (seis direcciones).
function porLado(pos, idx) {
  const r = [0, 0, 0, 0, 0, 0];
  for (let i = 0; i < idx.length; i += 3) {
    const [a, b, c] = [3 * idx[i], 3 * idx[i + 1], 3 * idx[i + 2]], u = [0, 1, 2].map((k) => pos[b + k] - pos[a + k]), v = [0, 1, 2].map((k) => pos[c + k] - pos[a + k]);
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    for (let k = 0; k < 3; k++) r[2 * k + (n[k] > 0 ? 0 : 1)] += Math.abs(n[k]) / 2;
  }
  return r;
}
for (const o of objetos) Object.assign(o, soldar(o));
const resumen = {};
for (const [nivel, N] of Object.entries(NIVELES)) {
  const sopa = [], lista = [];
  let tri = 0;
  for (const o of objetos) {
    const t = [0, 1, 2].map((c) => o.hi[c] - o.lo[c]).sort((a, b) => b - a);
    if ((t[0] < N.talla || t[1] < N.delgado) && !(/cross (stem|arms)/.test(o.nombre))) continue;
    // Las figuras de bronce y piedra se ven de cerca: medio error.
    const e = /carved|figure|Saint|Immaculate|Crowning/.test(o.nombre) ? N.error * 0.7 : N.error;
    const tope = Math.min(e, t[0] * 0.12, t[2] > 0.02 ? t[2] * 0.4 : e, /cross (stem|arms)/.test(o.nombre) ? 0.02 : e);
    let idx = null;
    // Si al simplificar un muro crece, se tapó un hueco (una puerta, una ventana): se prueba con menos error.
    const muro = o.hi[1] - o.lo[1] > 3 && t[1] > 3, a0 = muro ? porLado(o.pos, o.idx) : null;
    for (const k of muro ? [1, 0.3, 0.05, 0] : [1]) {
      idx = k ? S.simplify(o.idx, o.pos, 3, 0, tope * k, ['ErrorAbsolute', 'Prune'])[0] : o.idx;
      if (!muro || porLado(o.pos, idx).every((v, i) => v <= a0[i] + Math.max(0.25, a0[i] * 0.004))) break;
    }
    if (!idx.length) continue;
    for (const i of idx) sopa.push(o.pos[3 * i], o.pos[3 * i + 1], o.pos[3 * i + 2]);
    lista.push([o.hito, o.mat, idx.length / 3]);
    tri += idx.length / 3;
    const r = (resumen[o.hito] = resumen[o.hito] || {}); r[nivel] = (r[nivel] || 0) + idx.length / 3;
  }
  fs.writeFileSync(path.join(salida, nivel + '.f32'), Buffer.from(Float32Array.from(sopa).buffer));
  fs.writeFileSync(path.join(salida, nivel + '.txt'), lista.map((l) => l.join(' ')).join('\n') + '\n');
  console.log(nivel, tri, 'triángulos,', lista.length, 'piezas');
}
fs.writeFileSync(path.join(salida, 'materiales.json'), JSON.stringify(mats, null, 1));
console.table(resumen);
