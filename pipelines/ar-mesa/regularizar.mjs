// Pasos 7 y 14a de la generalización de localidades (panel/ar/REPLAN-LOCALIDADES.md §4.2), en JavaScript
// sin paquetes. Es panel/ar/medidas/replan/regularizar.py portado, más el bisel de esquinas agudas.
//
//  regularizar(dir, P)  lee dir/etapa1.csv y escribe dir/etapa1r.csv
//    Cada pieza pasa a su rectángulo mínimo rotado si su área es ≤ (1 + amrr) × la de la pieza (y bajo el
//    tope de 115 % de la manzana) y la distancia en los dos sentidos es ≤ dmax. Si no, contorno ortogonal:
//    se prueban dos direcciones (la del rectángulo y la dominante de los bordes, pesada por largo, módulo
//    90°) y gana la de menos vértices; los bordes a ±angtol de los ejes se vuelven paralelos a ellos, dos
//    paralelos seguidos con menos de tol_orto de desfase se juntan, los picos se quitan y también los bordes
//    de menos de lmin. Se acepta si el área cambia ±15 % y la distancia en los dos sentidos es ≤ dmax. Si
//    nada pasa, queda la simplificación del paso 6.
//  biselar(dir, P)      lee dir/etapa2.csv y escribe dir/etapa2b.csv
//    Cada esquina convexa de menos de bisel_grados se corta hasta que la punta mida lmin (0,4 mm).
import fs from 'node:fs';

// ── CSV y WKT (solo lo que escribe DuckDB: POLYGON con anillos) ────────────
export function leerCsv(ruta) {
  const txt = fs.readFileSync(ruta, 'utf8');
  const filas = []; let campo = '', fila = [], q = false;
  for (let i = 0; i < txt.length; i++) {
    const ch = txt[i];
    if (q) { if (ch === '"') { if (txt[i + 1] === '"') { campo += '"'; i++; } else q = false; } else campo += ch; }
    else if (ch === '"') q = true;
    else if (ch === ',') { fila.push(campo); campo = ''; }
    else if (ch === '\n') { fila.push(campo); filas.push(fila); fila = []; campo = ''; }
    else if (ch !== '\r') campo += ch;
  }
  if (campo || fila.length) { fila.push(campo); filas.push(fila); }
  const [cab, ...resto] = filas;
  return resto.filter((f) => f.length === cab.length).map((f) => Object.fromEntries(cab.map((c, i) => [c, f[i]])));
}
const esc = (v) => { const s = String(v ?? ''); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
export function escribirCsv(ruta, columnas, filas) {
  fs.writeFileSync(ruta, [columnas.join(','), ...filas.map((f) => columnas.map((c) => esc(f[c])).join(','))].join('\n') + '\n');
}
// Anillos abiertos (sin repetir el primer punto)
export function wktAnillos(w) {
  if (!w || !w.startsWith('POLYGON') || w.includes('EMPTY')) return null;
  const cuerpo = w.slice(w.indexOf('((') + 2, w.lastIndexOf('))'));
  return cuerpo.split(/\)\s*,\s*\(/).map((r) => {
    const pts = r.split(',').map((p) => p.trim().split(/\s+/).map(Number));
    if (pts.length > 1 && pts[0][0] === pts[pts.length - 1][0] && pts[0][1] === pts[pts.length - 1][1]) pts.pop();
    return pts;
  });
}
export const anillosWkt = (rs) => 'POLYGON (' + rs.map((r) => '(' + [...r, r[0]].map(([x, y]) => `${x} ${y}`).join(', ') + ')').join(', ') + ')';

// ── Geometría plana ───────────────────────────────────────────────────────
export const area = (r) => { let s = 0; for (let i = 0; i < r.length; i++) { const p = r[i], q = r[(i + 1) % r.length]; s += p[0] * q[1] - q[0] * p[1]; } return s / 2; };
function segd(p, a, b) {
  const vx = b[0] - a[0], vy = b[1] - a[1], L2 = vx * vx + vy * vy;
  const t = L2 === 0 ? 0 : Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L2));
  return Math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy);
}
function dentro(p, r) {
  let d = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < (xj - xi) * (p[1] - yi) / (yj - yi) + xi) d = !d;
  }
  return d;
}
function distAnillo(p, r) {
  if (dentro(p, r)) return 0;
  let m = Infinity; for (let i = 0; i < r.length; i++) m = Math.min(m, segd(p, r[i], r[(i + 1) % r.length]));
  return m;
}
// distancia de Hausdorff dirigida entre vértices (en los dos sentidos)
const haus = (a, b) => Math.max(Math.max(...a.map((p) => distAnillo(p, b))), Math.max(...b.map((p) => distAnillo(p, a))));
function inter([p, a], [q, b]) {
  const d1 = [Math.cos(a), Math.sin(a)], d2 = [Math.cos(b), Math.sin(b)];
  const den = d1[0] * d2[1] - d1[1] * d2[0];
  if (Math.abs(den) < 1e-9) return null;
  const t = ((q[0] - p[0]) * d2[1] - (q[1] - p[1]) * d2[0]) / den;
  return [p[0] + t * d1[0], p[1] + t * d1[1]];
}
const angdiff = (a, b) => { const d = ((a - b) % Math.PI + Math.PI) % Math.PI; return Math.min(d, Math.PI - d); };
const desfase = ([p, a], [q]) => (q[0] - p[0]) * -Math.sin(a) + (q[1] - p[1]) * Math.cos(a);
const mod = (a, m) => ((a % m) + m) % m;

function orto(r, theta, tol, lmin, angtol) {
  const n = r.length; let lineas = [];
  for (let i = 0; i < n; i++) {
    const a = r[i], b = r[(i + 1) % n], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (L < 1e-6) continue;
    let phi = Math.atan2(b[1] - a[1], b[0] - a[0]);
    const d = mod(phi - theta + Math.PI / 4, Math.PI / 2) - Math.PI / 4;
    if (Math.abs(d) <= angtol) phi -= d;
    lineas.push([[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], phi, L]);
  }
  for (let it = 0; it < 3000; it++) {
    let cambio = false; const m = lineas.length;
    if (m < 3) return null;
    for (let i = 0; i < m; i++) {   // paralelos seguidos: se juntan o se conectan con un borde perpendicular
      const j = (i + 1) % m;
      if (angdiff(lineas[i][1], lineas[j][1]) < Math.PI / 180 && Math.cos(lineas[i][1] - lineas[j][1]) > 0) {
        const off = desfase(lineas[i], lineas[j]);
        if (Math.abs(off) < tol) {
          const wi = lineas[i][2], wj = lineas[j][2], s = wj / (wi + wj), [p, a] = lineas[i];
          lineas[i] = [[p[0] - Math.sin(a) * off * s, p[1] + Math.cos(a) * off * s], a, wi + wj];
          lineas.splice(j, 1);
        } else {
          const mid = [(lineas[i][0][0] + lineas[j][0][0]) / 2, (lineas[i][0][1] + lineas[j][0][1]) / 2];
          lineas.splice(j ? j : m, 0, [mid, lineas[i][1] + Math.PI / 2, Math.abs(off)]);
        }
        cambio = true; break;
      }
    }
    if (cambio) continue;
    for (let i = 0; i < m; i++) {   // antiparalelos seguidos: un pico, se va el más corto
      const j = (i + 1) % m;
      if (angdiff(lineas[i][1], lineas[j][1]) < Math.PI / 180) { lineas.splice(lineas[i][2] < lineas[j][2] ? i : j, 1); cambio = true; break; }
    }
    if (cambio) continue;
    const pts = lineas.map((_, i) => inter(lineas[(i + m - 1) % m], lineas[i]));
    if (pts.some((p) => !p)) return null;
    const largos = pts.map((p, i) => Math.hypot(pts[(i + 1) % m][0] - p[0], pts[(i + 1) % m][1] - p[1]));
    let k = 0; for (let i = 1; i < m; i++) if (largos[i] < largos[k]) k = i;
    if (largos[k] < lmin && m > 4) { lineas.splice(k, 1); continue; }
    return pts;
  }
  return null;
}
// Un anillo simple (sin cruces entre bordes no vecinos)
function simple(r) {
  const n = r.length;
  const cruza = (a, b, c, d) => {
    const o = (p, q, s) => Math.sign((q[0] - p[0]) * (s[1] - p[1]) - (q[1] - p[1]) * (s[0] - p[0]));
    return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
  };
  for (let i = 0; i < n; i++) for (let j = i + 2; j < n; j++) {
    if (i === 0 && j === n - 1) continue;
    if (cruza(r[i], r[(i + 1) % n], r[j], r[(j + 1) % n])) return false;
  }
  return true;
}

export function regularizar(dir, P) {
  const filas = leerCsv(`${dir}/etapa1.csv`);
  const { amrr, dmax, lmin, tol_orto: tol, angtol } = P.regularizar;
  const tope = P.tope_patio;
  const cerrada = new Map(), orig = new Map();
  for (const f of filas) if (f.tipo === 'bloque') {
    const rs = wktAnillos(f.wkt); if (!rs) continue;
    cerrada.set(f.manzana, (cerrada.get(f.manzana) || 0) + Math.abs(area(rs[0])) - rs.slice(1).reduce((a, h) => a + Math.abs(area(h)), 0));
    orig.set(f.manzana, +f.area_original);
  }
  const cuenta = { rectangulo: 0, ortogonal: 0, simplificada: 0 };
  const out = [];
  for (const f of filas) {
    const rings = wktAnillos(f.wkt); if (!rings) continue;
    const ext = rings[0], A = Math.abs(area(ext));
    const mrr = wktAnillos(f.mrr)?.[0];
    let reg = 'simplificada', nuevo = null;
    let fmax = 1 + amrr;
    if (f.tipo === 'bloque' && cerrada.get(f.manzana)) fmax = Math.min(fmax, tope * orig.get(f.manzana) / cerrada.get(f.manzana));
    if (mrr && mrr.length === 4 && A > 0) {
      const Am = Math.abs(area(mrr));
      // rectángulo: solo para piezas sin patios (un patio que queda no se tapa con el rectángulo)
      if (rings.length === 1 && Am <= fmax * A && haus(mrr, ext) <= dmax) { nuevo = [mrr]; reg = 'rectangulo'; }
      if (!nuevo) {
        let e = 0; for (let i = 1; i < 4; i++) if (Math.hypot(mrr[(i + 1) % 4][0] - mrr[i][0], mrr[(i + 1) % 4][1] - mrr[i][1]) > Math.hypot(mrr[(e + 1) % 4][0] - mrr[e][0], mrr[(e + 1) % 4][1] - mrr[e][1])) e = i;
        const tMrr = Math.atan2(mrr[(e + 1) % 4][1] - mrr[e][1], mrr[(e + 1) % 4][0] - mrr[e][0]);
        const hist = new Map();
        for (let i = 0; i < ext.length; i++) {
          const a = ext[i], b = ext[(i + 1) % ext.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]);
          const k = Math.round(mod(Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, 90) / 3) % 30;
          hist.set(k, (hist.get(k) || 0) + L);
        }
        const kmax = [...hist].sort((a, b) => b[1] - a[1])[0][0], tDom = kmax * 3 * Math.PI / 180;
        let mejor = null;
        for (const theta of [tMrr, tDom]) {
          const nr = []; let ok = true;
          for (const r of rings) {
            const o = r.length > 4 ? orto(r, theta, tol, lmin, angtol) : r;
            if (!o || o.length < 3 || !simple(o)) { ok = false; break; }
            const a0 = Math.abs(area(r)), a1 = Math.abs(area(o));
            if (!(0.85 * a0 <= a1 && a1 <= Math.min(1.15, Math.max(fmax, 1)) * a0) || haus(o, r) > dmax) { ok = false; break; }
            nr.push(o);
          }
          if (ok && (!mejor || nr.reduce((a, r) => a + r.length, 0) < mejor.reduce((a, r) => a + r.length, 0))) mejor = nr;
        }
        if (mejor) { nuevo = mejor; reg = 'ortogonal'; }
      }
    }
    if (!nuevo) nuevo = rings;
    cuenta[reg]++;
    out.push({ ...f, reg, vertices_simpl: rings.reduce((a, r) => a + r.length, 0), wkt: anillosWkt(nuevo) });
  }
  escribirCsv(`${dir}/etapa1r.csv`, ['id', 'tipo', 'manzana', 'pisos', 'area_original', 'n_original', 'reg', 'vertices_simpl', 'wkt'], out);
  return cuenta;
}

// ── 14a. Bisel ────────────────────────────────────────────────────────────
// Esquina convexa de menos de «minimo»: se corta hasta que la punta mida «ancho». Cuña hacia adentro (esquina
// cóncava cuya abertura mide menos de «minimo»): se rellena la punta hasta que la boca mida «ancho». Lo que
// se rellena lo recorta después generalizar-cerrar.sql contra las vecinas.
function biselarAnillo(r, minimo, ancho, exterior) {
  const ccw = area(r) > 0, sentido = (exterior ? 1 : -1) * (ccw ? 1 : -1);
  let cortes = 0, rellenos = 0;
  for (let pasada = 0; pasada < 3; pasada++) {
    const n = r.length, out = []; let hubo = false;
    for (let i = 0; i < n; i++) {
      const a = r[(i + n - 1) % n], b = r[i], c = r[(i + 1) % n];
      const ux = a[0] - b[0], uy = a[1] - b[1], vx = c[0] - b[0], vy = c[1] - b[1];
      const la = Math.hypot(ux, uy), lc = Math.hypot(vx, vy);
      if (la === 0 || lc === 0) { out.push(b); continue; }
      const th = Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (la * lc))));
      if (th < minimo && n > 3) {
        const cruz = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]);
        // punta (o boca) de ancho «ancho»: a la distancia s por cada borde, s = (ancho / 2) / sin(θ/2)
        const s = Math.min(ancho / 2 / Math.sin(th / 2), 0.45 * la, 0.45 * lc);
        out.push([b[0] + ux / la * s, b[1] + uy / la * s], [b[0] + vx / lc * s, b[1] + vy / lc * s]);
        hubo = true; if (cruz * sentido > 0) cortes++; else rellenos++;
      } else out.push(b);
    }
    r = out;
    if (!hubo) break;
  }
  return { r, cortes, rellenos };
}
export function biselar(dir, P) {
  const filas = leerCsv(`${dir}/etapa2.csv`);
  const minimo = P.bisel_grados * Math.PI / 180, ancho = P.regularizar.lmin;
  let cortes = 0, rellenos = 0, piezas = 0;
  for (const f of filas) {
    const rs = wktAnillos(f.wkt); if (!rs) continue;
    let nc = 0, nr = 0;
    const nuevos = rs.map((r, i) => { const b = biselarAnillo(r, minimo, ancho, i === 0); nc += b.cortes; nr += b.rellenos; return b.r; });
    if ((nc || nr) && nuevos.every(simple)) { f.wkt = anillosWkt(nuevos); cortes += nc; rellenos += nr; piezas++; }
  }
  escribirCsv(`${dir}/etapa2b.csv`, Object.keys(filas[0] || { id: 0 }), filas);
  return { esquinas_cortadas: cortes, cunas_rellenas: rellenos, piezas };
}
