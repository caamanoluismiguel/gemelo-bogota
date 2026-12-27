// Sombra horneada de un momento para la maqueta del iPhone (panel/ar/SINTESIS.md §1.2).
//
// Quick Look no usa las luces del USD, así que el sol va pintado en la textura del piso:
//  * la sombra de las construcciones y de los hitos: la huella barrida por el vector de sombra
//    (la misma idea y el mismo vectorSombra de site/sombra-geom.js), en píxeles de textura;
//  * la sombra de los cerros: horizonte.js en una rejilla de nodos alineada con la caja;
//  * los techos que caen a la sombra (su centro): a la sombra de un cerro o de una construcción
//    más alta. Esos techos usan un material más oscuro; las fachadas no se pintan.
// Supuestos que se dicen: suelo plano para la sombra de las construcciones (no se dobla sobre la
// ladera) y cielo despejado.
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const sombraGeom = require('../../site/sombra-geom.js');
const horizonte = require('../../site/horizonte.js');

// Rejilla de sombra de cerros (0..1) en nodos cada `paso` m, alineados con la caja.
// consultarEn(lon, lat) -> { hz, az } | null (fuera de la rejilla del horizonte: sin sombra).
export function rejillaCerros(zona, sol, consultarEn, paso) {
  const [Wm, Hm] = zona.tamano_m;
  const nx = Math.round(Wm / paso) + 1, ny = Math.round(Hm / paso) + 1;
  const valores = new Array(nx * ny);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const x = -Wm / 2 + (Wm * i) / (nx - 1), n = Hm / 2 - (Hm * j) / (ny - 1);
    const [lon, lat] = zona.deM(x, n);
    valores[j * nx + i] = sombraCerroEn(consultarEn(lon, lat), sol);
  }
  return { nx, ny, paso, valores };
}

export function sombraCerroEn(punto, sol) {
  if (!punto) return 0;
  const alt = sol.alturaGeometrica;
  if (!(alt + horizonte.SEMI_DISCO > 0)) return 1;
  if (alt >= horizonte.SOL_BAJO) return 0;
  return horizonte.sombraEn(horizonte.enAzimut(punto.az, punto.hz, sol.azimut), alt);
}

// Punto dentro de un polígono (anillos [[x, n], ...], regla par-impar).
function dentro(p, anillos) {
  let d = false;
  for (const r of anillos) for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) d = !d;
  }
  return d;
}
function cruza(a, b, c, d) {
  const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const d1 = o(c, d, a), d2 = o(c, d, b), d3 = o(a, b, c), d4 = o(a, b, d);
  return ((d1 > 0) !== (d2 > 0)) && ((d3 > 0) !== (d4 > 0));
}
// ¿El segmento p-q toca el polígono? (un extremo adentro o cruza un borde)
function segmentoToca(p, q, anillos) {
  if (dentro(p, anillos) || dentro(q, anillos)) return true;
  for (const r of anillos) for (let i = 0, j = r.length - 1; i < r.length; j = i++) if (cruza(p, q, r[j], r[i])) return true;
  return false;
}

// Sombra de un momento.
//  piezas: [{ anillos (m, x este y n norte), alto (m), centro [x, n], techo (bool: tiene techo propio) }]
//  sol: { altura, alturaGeometrica, azimut } de sol.js
//  aPx(x, n) -> [px, py] en la textura del piso
// Devuelve { vector, poligonos (px planos), cerros, techosSombra (índices de piezas) }.
export function momento({ zona, piezas, sol, consultarEn, aPx, pasoCerros }) {
  const v = sombraGeom.vectorSombra(sol);   // m al oriente y al norte por cada m de alto, o null
  const poligonos = [];
  if (v) {
    for (const p of piezas) {
      // Un hito con su forma (caras: triángulos [x, n, alto sobre el suelo]): se proyecta cada cara.
      if (p.caras) { for (const c of p.caras) poligonos.push(c.flatMap(([x, n, h]) => aPx(x + v[0] * h, n + v[1] * h))); continue; }
      const dx = v[0] * p.alto, dn = v[1] * p.alto;
      for (const r of p.anillos) {
        poligonos.push(r.flatMap(([x, n]) => aPx(x, n)));
        for (let i = 0; i < r.length; i++) {
          const a = r[i], b = r[(i + 1) % r.length];
          poligonos.push([...aPx(a[0], a[1]), ...aPx(b[0], b[1]), ...aPx(b[0] + dx, b[1] + dn), ...aPx(a[0] + dx, a[1] + dn)]);
        }
      }
    }
  }
  const cerros = rejillaCerros(zona, sol, consultarEn, pasoCerros);

  // Techos a la sombra. Índice por celdas de 50 m de la sombra de cada pieza (su huella más la
  // huella corrida), para no comparar cada techo con todas las piezas.
  const techosSombra = [];
  const CELDA = 50, celdas = new Map();
  const clave = (i, j) => i * 100003 + j;
  const cajas = piezas.map((p) => {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const r of p.anillos) for (const [x, n] of r) { x0 = Math.min(x0, x); y0 = Math.min(y0, n); x1 = Math.max(x1, x); y1 = Math.max(y1, n); }
    if (v) { const dx = v[0] * p.alto, dn = v[1] * p.alto; x0 = Math.min(x0, x0 + dx); x1 = Math.max(x1, x1 + dx); y0 = Math.min(y0, y0 + dn); y1 = Math.max(y1, y1 + dn); }
    return [x0, y0, x1, y1];
  });
  if (v) cajas.forEach((c, k) => {
    for (let i = Math.floor(c[0] / CELDA); i <= Math.floor(c[2] / CELDA); i++)
      for (let j = Math.floor(c[1] / CELDA); j <= Math.floor(c[3] / CELDA); j++) {
        const kk = clave(i, j); if (!celdas.has(kk)) celdas.set(kk, []); celdas.get(kk).push(k);
      }
  });
  piezas.forEach((p, k) => {
    if (!p.techo) return;
    const [lon, lat] = zona.deM(p.centro[0], p.centro[1]);
    if (sombraCerroEn(consultarEn(lon, lat), sol) >= 0.5) { techosSombra.push(k); return; }
    if (!v) { if (!(sol.altura > 0)) techosSombra.push(k); return; }
    const cand = celdas.get(clave(Math.floor(p.centro[0] / CELDA), Math.floor(p.centro[1] / CELDA))) || [];
    for (const o of cand) {
      if (o === k || piezas[o].alto <= p.alto) continue;
      const dh = piezas[o].alto - p.alto;
      // El techo de p (a su alto) queda en la sombra de o si al subir hacia el sol desde su centro,
      // dentro de los dh m que o le saca, se cruza con la huella de o.
      const q = [p.centro[0] - v[0] * dh, p.centro[1] - v[1] * dh];
      if (segmentoToca(p.centro, q, piezas[o].anillos)) { techosSombra.push(k); break; }
    }
  });
  return { vector: v, poligonos, cerros, techosSombra };
}
