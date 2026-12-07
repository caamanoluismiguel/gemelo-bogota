/**
 * Recorridos troncales y duales (binario TMS1 de pipelines/tm-buses/tm_shapes.py).
 *
 * El visor (site/buses-vivo.js) lee el mismo archivo con la misma cuenta de metros: un metro
 * sobre la forma solo vale si los dos lados usan exactamente la misma geometría.
 */

export const LAT0 = 4.65;
export const KX = 111320 * Math.cos((LAT0 * Math.PI) / 180);
export const KY = 110574;

export interface Forma {
  tipo: number; // 1 troncal, 2 dual
  x: Float64Array;
  y: Float64Array;
  acum: Float64Array;
  largo: number;
}

export interface Ruta {
  id: string;
  nombre: string;
  forma: number;
}

export interface Formas {
  formas: Forma[];
  rutas: Ruta[];
  /** route_id → índice en rutas. */
  porRuta: Map<string, number>;
}

export function leerFormas(buf: Uint8Array): Formas {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  if (buf.length < 8 || String.fromCharCode(buf[0]!, buf[1]!, buf[2]!, buf[3]!) !== "TMS1") throw new Error("no es TMS1");
  const n = dv.getUint16(4, true);
  let o = 8;
  const cuantos: number[] = [];
  for (let i = 0; i < n; i++, o += 4) cuantos.push(dv.getUint32(o, true));
  const tipos = buf.slice(o, o + n);
  o += n;
  o += (4 - (o % 4)) % 4;
  let px = 0;
  let py = 0;
  const formas: Forma[] = [];
  for (let k = 0; k < n; k++) {
    const c = cuantos[k]!;
    if (o + c * 8 > buf.length) throw new Error("corto");
    const x = new Float64Array(c);
    const y = new Float64Array(c);
    const acum = new Float64Array(c);
    for (let i = 0; i < c; i++, o += 8) {
      px += dv.getInt32(o, true);
      py += dv.getInt32(o + 4, true);
      x[i] = px * 1e-5 * KX;
      y[i] = py * 1e-5 * KY;
      if (i) acum[i] = acum[i - 1]! + Math.hypot(x[i]! - x[i - 1]!, y[i]! - y[i - 1]!);
    }
    formas.push({ tipo: tipos[k]!, x, y, acum, largo: c ? acum[c - 1]! : 0 });
  }
  const td = new TextDecoder();
  const nr = dv.getUint16(o, true);
  o += 2;
  const rutas: Ruta[] = [];
  const porRuta = new Map<string, number>();
  for (let i = 0; i < nr; i++) {
    const forma = dv.getUint16(o, true);
    const li = buf[o + 2]!;
    o += 3;
    const id = td.decode(buf.subarray(o, o + li));
    o += li;
    const ln = buf[o]!;
    o += 1;
    const nombre = td.decode(buf.subarray(o, o + ln));
    o += ln;
    if (forma >= n) throw new Error("forma fuera de rango");
    porRuta.set(id, rutas.length);
    rutas.push({ id, nombre, forma });
  }
  if (o !== buf.length) throw new Error("sobran bytes");
  return { formas, rutas, porRuta };
}

/** Punto más cercano de la forma a (lon, lat): distancia en metros y metro sobre la forma. */
export function proyectar(f: Forma, lon: number, lat: number): { d: number; m: number } {
  const x = lon * KX;
  const y = lat * KY;
  let mejor = Infinity;
  let m = 0;
  for (let i = 1; i < f.x.length; i++) {
    const ax = f.x[i - 1]!;
    const ay = f.y[i - 1]!;
    const dx = f.x[i]! - ax;
    const dy = f.y[i]! - ay;
    const l2 = dx * dx + dy * dy;
    let u = l2 ? ((x - ax) * dx + (y - ay) * dy) / l2 : 0;
    u = u < 0 ? 0 : u > 1 ? 1 : u;
    const qx = ax + u * dx - x;
    const qy = ay + u * dy - y;
    const d = qx * qx + qy * qy;
    if (d < mejor) {
      mejor = d;
      m = f.acum[i - 1]! + u * Math.sqrt(l2);
    }
  }
  return { d: Math.sqrt(mejor), m };
}
