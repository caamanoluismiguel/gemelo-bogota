// Los hitos del visor, aligerados para una maqueta: a 1:5.000 medio metro es una décima de milímetro.
// Se unen los vértices por su sitio, se simplifica (meshoptimizer) y cada cara toma el color de la cara
// original más cercana que mire hacia el mismo lado. Los colores se llevan a una paleta corta, que va en la
// tira de papel del atlas: así los hitos usan la misma textura del piso y no suman materiales.
import { MeshoptSimplifier } from 'meshoptimizer';
await MeshoptSimplifier.ready;

const cara = (P, a, b, c) => {
  const ux = P[3 * b] - P[3 * a], uy = P[3 * b + 1] - P[3 * a + 1], uz = P[3 * b + 2] - P[3 * a + 2];
  const vx = P[3 * c] - P[3 * a], vy = P[3 * c + 1] - P[3 * a + 1], vz = P[3 * c + 2] - P[3 * a + 2];
  const n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx], l = Math.hypot(...n);
  return { n: l > 0 ? n.map((v) => v / l) : [0, 0, 0], area: l / 2, c: [0, 1, 2].map((k) => (P[3 * a + k] + P[3 * b + k] + P[3 * c + k]) / 3) };
};

// partes de hitos.leerGlb → { pos (m), idx, color (rgb 0..255 por triángulo) }
// ALTURA: lo vertical pesa más que lo horizontal, para que una cubierta plana no se vuelva una ladera.
const ALTURA = 3;
export function aligerar(partes, errorM, unico = null) {
  const mapa = new Map(), pos = [], idx = [], orig = [];
  for (const p of partes) {
    const P = p.pos.datos, C = p.col?.datos, I = p.idx.datos, norm = C && !(C instanceof Float32Array) ? (C instanceof Uint16Array ? 65535 : 255) : 1, nc = C ? C.length / (P.length / 3) : 0;
    const m = new Uint32Array(P.length / 3);
    for (let v = 0; v < m.length; v++) {
      const k = [0, 1, 2].map((i) => Math.round(P[3 * v + i] * 50)).join();   // 2 cm reales
      let q = mapa.get(k);
      if (q === undefined) { q = pos.length / 3; mapa.set(k, q); pos.push(P[3 * v], P[3 * v + 1], P[3 * v + 2]); }
      m[v] = q;
    }
    for (let t = 0; t < I.length; t += 3) {
      const [a, b, c] = [m[I[t]], m[I[t + 1]], m[I[t + 2]]];
      if (a === b || b === c || a === c) continue;
      const f = cara(pos, a, b, c);
      if (!(f.area > 0) || (f.n[1] < -0.9 && f.c[1] < 1)) continue;             // lo que mira al piso, contra el piso
      f.col = C && !unico ? [0, 1, 2].map((k) => Math.round(255 * (C[nc * I[t] + k] + C[nc * I[t + 1] + k] + C[nc * I[t + 2] + k]) / 3 / norm)) : null;
      orig.push(f); idx.push(a, b, c);
    }
  }
  const [nuevo, error] = MeshoptSimplifier.simplify(new Uint32Array(idx), new Float32Array(pos.map((v, i) => (i % 3 === 1 ? v * ALTURA : v))), 3, 3, errorM, ['ErrorAbsolute', 'Prune']);
  // rejilla de 4 m para buscar la cara original más cercana
  const L = 4, rej = new Map(), celda = (c) => c.map((v) => Math.floor(v / L));
  orig.forEach((f, i) => { const k = celda(f.c).join(); (rej.get(k) || rej.set(k, []).get(k)).push(i); });
  const color = [];
  for (let t = 0; t < nuevo.length; t += 3) {
    const f = cara(pos, nuevo[t], nuevo[t + 1], nuevo[t + 2]), [cx, cy, cz] = celda(f.c);
    const suma = [0, 0, 0]; let peso = 0;
    for (let r = 1; r <= 8 && !peso; r *= 2) for (let x = -r; x <= r; x++) for (let y = -r; y <= r; y++) for (let z = -r; z <= r; z++)
      for (const i of rej.get(`${cx + x},${cy + y},${cz + z}`) || []) {
        const o = orig[i]; if (!o.col) continue;
        const giro = o.n[0] * f.n[0] + o.n[1] * f.n[1] + o.n[2] * f.n[2]; if (giro < 0.7) continue;
        const w = o.area * giro / (1 + Math.hypot(o.c[0] - f.c[0], o.c[1] - f.c[1], o.c[2] - f.c[2]) ** 2);
        peso += w; for (let k = 0; k < 3; k++) suma[k] += w * o.col[k];
      }
    color.push(peso ? suma.map((v) => v / peso) : unico || [239, 231, 216]);
  }
  // Una pared plana queda de un color: al simplificar, sus triángulos mezclan muro y ventana por partes
  // distintas y salían manchas en diagonal. Lo que contrasta (una ventana oscura) conserva el suyo.
  const planos = new Map();
  color.forEach((c, i) => {
    const f = cara(pos, nuevo[3 * i], nuevo[3 * i + 1], nuevo[3 * i + 2]), o = f.n[0] * f.c[0] + f.n[1] * f.c[1] + f.n[2] * f.c[2];
    const k = [...f.n.map((v) => Math.round(v * 6)), Math.round(o / 2)].join();
    (planos.get(k) || planos.set(k, []).get(k)).push({ i, c, w: f.area });
  });
  for (const l of planos.values()) {
    const juntos = [];
    for (const t of l.sort((a, b) => b.w - a.w)) {
      const g = juntos.find((q) => Math.hypot(...q.c.map((v, k) => v / q.w - t.c[k])) < 60) || (juntos.push({ c: [0, 0, 0], w: 0, i: [] }), juntos[juntos.length - 1]);
      t.c.forEach((v, k) => { g.c[k] += v * t.w; }); g.w += t.w; g.i.push(t.i);
    }
    for (const g of juntos) for (const i of g.i) color[i] = g.c.map((v) => v / g.w);
  }
  return { pos, idx: nuevo, color, error, antes: idx.length / 3 };
}
