// Revisión geométrica de huellas y mallas de «Bogotwin en tu mesa» (panel/ar/ARREGLO.md).
// Funciones puras: las usan generar.mjs (para limpiar) y pruebas/ar-mesa.prueba.js (para revisar).
// Anillos en metros [[x, n], ...] sin repetir el primer punto al final.

export const areaFirmada = (r) => { let s = 0; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; };

const orient = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
// ¿Se cruzan de verdad los segmentos ab y cd (sin contar tocarse en un extremo compartido)?
function cruzan(a, b, c, d, eps) {
  const o1 = orient(a, b, c), o2 = orient(a, b, d), o3 = orient(c, d, a), o4 = orient(c, d, b);
  return ((o1 > eps && o2 < -eps) || (o1 < -eps && o2 > eps)) && ((o3 > eps && o4 < -eps) || (o3 < -eps && o4 > eps));
}

// Problemas de un anillo: puntos repetidos seguidos, menos de 3 puntos distintos, área casi 0,
// autointersección (bordes no vecinos que se cruzan) y picos (ángulo interior menor que picoGrados).
export function revisarAnillo(r, { areaMin = 0.5, picoGrados = 3, eps = 1e-9 } = {}) {
  const p = { repetidos: 0, pocos: false, area0: false, cruces: 0, picos: 0 };
  for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; if (Math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-6) p.repetidos++; }
  const u = dedupe(r);
  if (u.length < 3) { p.pocos = true; return p; }
  if (Math.abs(areaFirmada(u)) < areaMin) p.area0 = true;
  const n = u.length;
  if (n <= 2000) for (let i = 0; i < n; i++) for (let j = i + 2; j < n; j++) {
    if (i === 0 && j === n - 1) continue;
    if (cruzan(u[i], u[(i + 1) % n], u[j], u[(j + 1) % n], eps)) p.cruces++;
  }
  const cosPico = Math.cos(picoGrados * Math.PI / 180);
  for (let i = 0; i < n; i++) {
    const a = u[(i + n - 1) % n], b = u[i], c = u[(i + 1) % n];
    const ux = a[0] - b[0], uy = a[1] - b[1], vx = c[0] - b[0], vy = c[1] - b[1];
    const L = Math.hypot(ux, uy) * Math.hypot(vx, vy);
    if (L > 0 && (ux * vx + uy * vy) / L > cosPico) p.picos++;
  }
  return p;
}
export const anilloInvalido = (p) => p.pocos || p.area0 || p.cruces > 0;

export function dedupe(r) {
  const o = [];
  for (const q of r) { const l = o[o.length - 1]; if (!l || Math.hypot(q[0] - l[0], q[1] - l[1]) >= 1e-6) o.push(q); }
  while (o.length > 1 && Math.hypot(o[0][0] - o[o.length - 1][0], o[0][1] - o[o.length - 1][1]) < 1e-6) o.pop();
  return o;
}

// Quita puntos repetidos, puntos colineales y picos (ida y vuelta de ancho casi 0), y repite hasta
// que no cambie. Devuelve [] si no queda un anillo con área.
export function limpiarAnillo(r, { picoGrados = 3, colinealM = 0.05 } = {}) {
  let u = dedupe(r), cambio = true;
  const cosPico = Math.cos(picoGrados * Math.PI / 180);
  while (cambio && u.length >= 3) {
    cambio = false;
    for (let i = 0; i < u.length && u.length >= 3; i++) {
      const n = u.length, a = u[(i + n - 1) % n], b = u[i], c = u[(i + 1) % n];
      const ux = a[0] - b[0], uy = a[1] - b[1], vx = c[0] - b[0], vy = c[1] - b[1];
      const la = Math.hypot(ux, uy), lc = Math.hypot(vx, vy), L = la * lc;
      // distancia de b a la recta ac (colineal) o ángulo muy agudo en b (pico)
      const lac = Math.hypot(c[0] - a[0], c[1] - a[1]);
      const dist = lac > 0 ? Math.abs(orient(a, c, b)) / lac : Math.min(la, lc);
      const esPico = L > 0 && (ux * vx + uy * vy) / L > cosPico;
      const esColineal = dist < colinealM && (ux * vx + uy * vy) <= 0;
      if (L === 0 || esPico || esColineal) { u.splice(i, 1); i--; cambio = true; }
    }
    u = dedupe(u);
  }
  return u.length >= 3 ? u : [];
}

// Triángulos de una malla indexada: cuántos tienen área casi 0, cuántos son astillas (alto sobre el
// lado mayor menor que razon) y, si se pide, cuántos no son verticales (|ny| > tolerancia).
export function revisarTriangulos(pos, idx, { razon = 0.01, ladoMin = 0, verticales = false, tolVertical = 0.02, horizontales = false } = {}) {
  const r = { n: idx.length / 3, area0: 0, astillas: 0, noVerticales: 0, noHorizontales: 0 };
  for (let t = 0; t < idx.length; t += 3) {
    const a = 3 * idx[t], b = 3 * idx[t + 1], c = 3 * idx[t + 2];
    const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2];
    const vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2];
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, L = Math.hypot(nx, ny, nz);
    if (L < 1e-14) { r.area0++; continue; }
    if (verticales && Math.abs(ny / L) > tolVertical) r.noVerticales++;
    if (horizontales && Math.abs(ny / L) < 1 - tolVertical) r.noHorizontales++;
    const l = Math.max(Math.hypot(ux, uy, uz), Math.hypot(vx, vy, vz), Math.hypot(pos[c] - pos[b], pos[c + 1] - pos[b + 1], pos[c + 2] - pos[b + 2]));
    if (l > ladoMin && L / l / l < razon) r.astillas++;
  }
  return r;
}

// Douglas-Peucker de un anillo cerrado con vértices fijos (los que comparte con otra huella o los del
// corte de tesela): entre dos fijos se quitan los puntos a menos de tol de la cuerda. Devuelve los
// índices que quedan, en orden.
export function simplificarAnillo(r, fijo, tol) {
  const n = r.length;
  if (n <= 4 || tol <= 0) return r.map((_, i) => i);
  let anclas = [];
  for (let i = 0; i < n; i++) if (fijo[i]) anclas.push(i);
  if (anclas.length === 0) {
    let lejos = 0, d = -1;
    for (let i = 1; i < n; i++) { const e = Math.hypot(r[i][0] - r[0][0], r[i][1] - r[0][1]); if (e > d) { d = e; lejos = i; } }
    anclas = [0, lejos];
  } else if (anclas.length === 1) {
    const a = anclas[0]; let lejos = a, d = -1;
    for (let i = 0; i < n; i++) { const e = Math.hypot(r[i][0] - r[a][0], r[i][1] - r[a][1]); if (e > d) { d = e; lejos = i; } }
    if (lejos !== a) anclas = [a, lejos].sort((x, y) => x - y);
  }
  const queda = new Uint8Array(n);
  for (const a of anclas) queda[a] = 1;
  const tramo = (i0, i1) => {   // i1 puede pasar de n (vuelta)
    if (i1 - i0 < 2) return;
    const A = r[i0 % n], B = r[i1 % n], L = Math.hypot(B[0] - A[0], B[1] - A[1]);
    let mx = -1, im = -1;
    for (let k = i0 + 1; k < i1; k++) {
      const P = r[k % n];
      const d = L > 0 ? Math.abs((B[0] - A[0]) * (A[1] - P[1]) - (A[0] - P[0]) * (B[1] - A[1])) / L : Math.hypot(P[0] - A[0], P[1] - A[1]);
      if (d > mx) { mx = d; im = k; }
    }
    if (mx > tol) { queda[im % n] = 1; tramo(i0, im); tramo(im, i1); }
  };
  for (let q = 0; q < anclas.length; q++) {
    const i0 = anclas[q], i1 = q + 1 < anclas.length ? anclas[q + 1] : anclas[0] + n;
    tramo(i0, i1);
  }
  const out = [];
  for (let i = 0; i < n; i++) if (queda[i]) out.push(i);
  return out;
}

// Clave de un punto en metros, redondeada a 1 cm (los vértices de dos huellas vecinas de la misma tesela
// caen en la misma rejilla de la tesela; entre teselas vecinas el recorte da el mismo punto).
export const clavePunto = (p) => Math.round(p[0] * 100) + ',' + Math.round(p[1] * 100);

// Ángulo interior mínimo (grados) de un anillo.
export function anguloMinimo(r) {
  const u = dedupe(r), n = u.length; let mn = 180;
  for (let i = 0; i < n; i++) {
    const a = u[(i + n - 1) % n], b = u[i], c = u[(i + 1) % n];
    const ux = a[0] - b[0], uy = a[1] - b[1], vx = c[0] - b[0], vy = c[1] - b[1], L = Math.hypot(ux, uy) * Math.hypot(vx, vy);
    if (L > 0) mn = Math.min(mn, Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / L))) * 180 / Math.PI);
  }
  return mn;
}
