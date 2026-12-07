'use strict';
// Lector propio de los modelos de «Bogotwin en tu mesa» para las pruebas (sin dependencias): GLB con
// KHR_mesh_quantization, entradas del zip de un USDZ y lado mayor de un JPEG. Lo usan ar-mesa.prueba.js y
// ar-mesa-localidades.prueba.js. No es una prueba: correr.js solo corre los *.prueba.js.
const fs = require('fs');

// ── Lector de GLB con KHR_mesh_quantization (sin dependencias) ────────────
function leerGlb(ruta) {
  const b = fs.readFileSync(ruta);
  if (b.readUInt32LE(0) !== 0x46546c67) throw new Error('no es GLB');
  let p = 12, json = null, bin = null;
  while (p < b.length) {
    const n = b.readUInt32LE(p), t = b.readUInt32LE(p + 4);
    if (t === 0x4e4f534a) json = JSON.parse(b.subarray(p + 8, p + 8 + n).toString('utf8'));
    else if (t === 0x004e4942) bin = b.subarray(p + 8, p + 8 + n);
    p += 8 + n;
  }
  const comp = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const lect = { 5120: ['readInt8', 1, 127], 5121: ['readUInt8', 1, 255], 5122: ['readInt16LE', 2, 32767], 5123: ['readUInt16LE', 2, 65535], 5125: ['readUInt32LE', 4, 1], 5126: ['readFloatLE', 4, 1] };
  function accesor(i) {
    const a = json.accessors[i], v = json.bufferViews[a.bufferView], [fn, tam, maxv] = lect[a.componentType], n = comp[a.type];
    const paso = v.byteStride || tam * n, ini = (v.byteOffset || 0) + (a.byteOffset || 0), out = new Float64Array(a.count * n);
    for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++) {
      let x = bin[fn](ini + k * paso + c * tam);
      if (a.normalized) x = Math.max(x / maxv, -1);
      out[k * n + c] = x;
    }
    return out;
  }
  const mat = (nodo) => {
    if (nodo.matrix) return nodo.matrix;
    const [tx, ty, tz] = nodo.translation || [0, 0, 0], [sx, sy, sz] = nodo.scale || [1, 1, 1], [x, y, z, w] = nodo.rotation || [0, 0, 0, 1];
    return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
      2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
      2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1];
  };
  const mallas = {};
  for (const nodo of json.nodes) {
    if (nodo.mesh === undefined) continue;
    const m = mat(nodo), malla = json.meshes[nodo.mesh], pr = malla.primitives[0];
    const P = accesor(pr.attributes.POSITION), I = accesor(pr.indices);
    for (let k = 0; k < P.length; k += 3) {
      const [x, y, z] = [P[k], P[k + 1], P[k + 2]];
      P[k] = m[0] * x + m[4] * y + m[8] * z + m[12]; P[k + 1] = m[1] * x + m[5] * y + m[9] * z + m[13]; P[k + 2] = m[2] * x + m[6] * y + m[10] * z + m[14];
    }
    mallas[nodo.name] = { P, I, extras: { nodo: nodo.extras, malla: malla.extras }, escala: nodo.scale || [1, 1, 1], material: json.materials[pr.material], tieneNormal: 'NORMAL' in pr.attributes };
  }
  return { json, mallas, bytes: b.length, escena: json.scenes[0].extras || {}, imagenes: json.images || [] };
}
function cajaDe(P, filtro) {
  const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (let k = 0; k < P.length; k += 3) { if (filtro && !filtro(k)) continue; for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], P[k + c]); mx[c] = Math.max(mx[c], P[k + c]); } }
  return { mn, mx };
}
// Entradas de un zip guardado sin comprimir (como exige USDZ).
function entradasZip(b) {
  const out = [];
  let p = 0;
  while (p + 30 <= b.length && b.readUInt32LE(p) === 0x04034b50) {
    const metodo = b.readUInt16LE(p + 8), tam = b.readUInt32LE(p + 18), nl = b.readUInt16LE(p + 26), el = b.readUInt16LE(p + 28);
    const nombre = b.subarray(p + 30, p + 30 + nl).toString(), ini = p + 30 + nl + el;
    out.push({ nombre, metodo, tam, ini, datos: b.subarray(ini, ini + tam) });
    p = ini + tam;
  }
  return out;
}

// Lado mayor de un JPEG (marcador SOF0 o SOF2), o 0 si no es JPEG.
function ladoJpeg(d) {
  if (!d || d[0] !== 0xff || d[1] !== 0xd8) return 0;
  let q = 2;
  while (q < d.length) { if (d[q] !== 0xff) break; const mk = d[q + 1], L = d.readUInt16BE(q + 2); if (mk === 0xc0 || mk === 0xc2) return Math.max(d.readUInt16BE(q + 5), d.readUInt16BE(q + 7)); q += 2 + L; }
  return 0;
}

module.exports = { leerGlb, cajaDe, entradasZip, ladoJpeg };
