'use strict';
// Clase de fachada de cada construcción de Catastro: qué uso tiene, de qué época es y si tiene local.
// Dos pasos, para que las teselas publicadas no haya que rehacerlas:
//   node mapa-base/scripts/clases-fachada.js calcular <carpeta> <teselas.pmtiles> <clases.bin.gz>
//   node mapa-base/scripts/clases-fachada.js aplicar <clases.bin.gz> <teselas.pmtiles> <salida.pmtiles>
//
// calcular se corre a mano. La carpeta es bogotwin-fachadas.zip descomprimido (herramientas/
// fachadas-catastro/): un punto adentro de cada construcción con el uso, el año y los pisos de su lote.
// Cada punto se busca en la huella de la tesela y queda un archivo con una clase por id de construcción:
// mapa-base/datos/clases-fachada.bin.gz, aparte, CC BY 4.0 (UAECD). Los ids son de tippecanoe: si se
// rehacen las teselas de Catastro hay que volver a calcular.
//
// aplicar lo corre pages.yml al publicar: escribe la propiedad «clase» en la capa «construcciones».
//   clase = grupo + 8 * época + 32 * local          (comun.js claseFachada la lee)
// En z16 cada construcción lleva la suya. En z14 y z15, donde las de una manzana con los mismos pisos
// vienen unidas, va la que más se repite. Nada más cambia: ni geometrías, ni ids, ni las otras
// propiedades, ni las otras capas.
//
// Qué es dato: uso y año vienen de la tabla de predios (de fuente), pero Catastro los da por predio y
// no por construcción. En un lote con varias construcciones todas quedan iguales: es inferido.
// El código de muros casi no distingue (98,6 % trae «Bloque, ladrillo»): solo se usa el 122,
// «Bahareque, Adobe, Tapia», que va con la época más vieja aunque el año sea otro.
//
// Códigos de uso: dominio 300006 del catálogo de objetos «Predio» de IDECA,
// https://www.ideca.gov.co/sites/default/files/CO_Predio_MR.pdf (leído el 26 dic 2026). PreVetustz es
// el año de la construcción, según el mismo catálogo.
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');

const GRUPOS = {
  casa: [1, 37],
  apartamentos: [2, 38],
  oficinas: [15, 20, 45, 82, 92],
  comercio: [3, 4, 5, 6, 7, 8, 23, 39, 40, 41, 42, 47, 56, 60, 66, 91, 94, 95],
  bodega: [9, 10, 11, 19, 22, 25, 28, 33, 34, 51, 70, 71, 72, 73, 74, 75, 76, 77, 80, 81, 93, 97, 98],
  dotacional: [12, 13, 14, 16, 17, 18, 29, 30, 31, 32, 35, 36, 43, 44, 52, 53, 55, 58, 59, 64, 65, 67],
  hotel: [21, 26, 27, 46]
};
const NUMERO = ['nada', 'casa', 'apartamentos', 'oficinas', 'comercio', 'bodega', 'dotacional', 'hotel'];
// Parqueaderos y pistas: no dicen cómo es la fachada. Si el lote tiene otro uso, manda ese.
const MUDOS = new Set([24, 48, 49, 50, 57, 62, 90, 96]);
// Usos que abren un local a la calle: comercio puntual, corredor comercial y restaurantes.
const LOCALES = new Set([3, 4, 39, 40, 56, 60]);
// 1950 o antes, 1951 a 1979, 1980 a 1999, 2000 en adelante. El corte va en 1951 porque Catastro usa
// 1950 como cajón de lo viejo: 40.864 construcciones ese año (la Catedral Primada entre ellas), contra
// 1.455 en 1949 y 2.800 en 1951.
const EPOCAS = [1951, 1980, 2000];
const ADOBE = 122;

const grupoDe = new Uint8Array(65536);
for (const [n, usos] of Object.entries(GRUPOS)) for (const u of usos) grupoDe[u] = NUMERO.indexOf(n);
const epocaDe = (anio) => (anio < 1500 ? -1 : EPOCAS.filter((a) => anio >= a).length);

function clase(uso, uso2, pct2, anio, muros) {
  const manda = MUDOS.has(uso) && uso2 && !MUDOS.has(uso2) ? uso2 : uso;
  const g = grupoDe[manda], e = muros === ADOBE ? 0 : epocaDe(anio);
  if (!g || e < 0) return 0;
  return g + 8 * e + (LOCALES.has(uso) || (LOCALES.has(uso2) && pct2 >= 5) ? 32 : 0);
}

// ── Puntos ────────────────────────────────────────────────────────────────
function leerPuntos(carpeta) {
  const formato = fs.readFileSync(path.join(carpeta, 'formato.txt'), 'utf8');
  if (!formato.startsWith('bogotwin-fachadas v1;')) throw new Error('formato desconocido: ' + formato.slice(0, 60));
  const n = Number(/n=(\d+)/.exec(formato)[1]);
  const columna = (nombre, ancho) => {
    const b = fs.readFileSync(path.join(carpeta, nombre + '.bin'));
    if (b.length !== n * ancho) throw new Error(nombre + ': tamaño inesperado');
    const s = new Uint32Array(n);
    for (let k = 0; k < ancho; k++) for (let i = 0; i < n; i++) s[i] += b[k * n + i] * 2 ** (8 * k);
    return s;
  };
  const suma = (d) => { let a = 0; for (let i = 0; i < n; i++) { a += d[i] % 2 ? -(d[i] + 1) / 2 : d[i] / 2; d[i] = a; } return d; };
  const uso = columna('uso', 2), uso2 = columna('uso2', 2), pct = columna('uso2_pct', 1), anio = columna('anio', 2), muros = columna('muros', 2);
  const c = new Uint8Array(n);
  for (let i = 0; i < n; i++) c[i] = clase(uso[i], uso2[i], pct[i], anio[i], muros[i]);
  return { n, x: suma(columna('x', 4)), y: suma(columna('y', 4)), pisos: columna('pisos', 1), clase: c };
}

// Índice por tesela z16 (los puntos vienen a 1024 partes por tesela).
function indizar(p) {
  const m = new Map();
  for (let i = 0; i < p.n; i++) {
    const k = (p.x[i] >>> 10) * 65536 + (p.y[i] >>> 10);
    const l = m.get(k);
    if (l) l.push(i); else m.set(k, [i]);
  }
  return m;
}

// ── Protobuf: leer campos con su tramo de bytes y volver a escribirlos ─────
function varint(b, p) { let v = 0, m = 1, x; do { x = b[p++]; v += (x & 127) * m; m *= 128; } while (x & 128); return [v, p]; }
function escribirVarint(s, v) { while (v > 127) { s.push((v % 128) | 128); v = Math.floor(v / 128); } s.push(v); }
function campos(b) {
  const r = [];
  let p = 0, k, v, n;
  while (p < b.length) {
    const ini = p;
    [k, p] = varint(b, p);
    const t = k & 7;
    if (t === 0) [v, p] = varint(b, p);
    else if (t === 2) { [n, p] = varint(b, p); v = b.subarray(p, p + n); p += n; }
    else if (t === 5) { v = null; p += 4; } else if (t === 1) { v = null; p += 8; } else throw new Error('campo de tipo ' + t);
    r.push({ f: Math.floor(k / 8), v, crudo: b.subarray(ini, p) });
  }
  return r;
}
function bloque(campo, cuerpo) { const s = []; escribirVarint(s, campo * 8 + 2); escribirVarint(s, cuerpo.length); return Buffer.concat([Buffer.from(s), cuerpo]); }
const zz = (n) => (n % 2 ? -(n + 1) / 2 : n / 2);

// Anillos de un polígono, en unidades de tesela: Float64Array [x0, y0, x1, y1, ...].
function anillos(geo) {
  const r = [];
  let p = 0, x = 0, y = 0, a = null, c;
  while (p < geo.length) {
    [c, p] = varint(geo, p);
    const id = c & 7;
    if (id === 7) continue;
    for (let i = c >> 3; i > 0; i--) {
      let v;
      [v, p] = varint(geo, p); x += zz(v);
      [v, p] = varint(geo, p); y += zz(v);
      if (id === 1) r.push(a = []);
      a.push(x, y);
    }
  }
  return r;
}
function dentro(rs, x, y) {
  let d = false;
  for (const a of rs) {
    let x0 = a[a.length - 2], y0 = a[a.length - 1];
    for (let i = 0; i < a.length; i += 2) {
      const x1 = a[i], y1 = a[i + 1];
      if ((y0 > y) !== (y1 > y) && x < x0 + (y - y0) * (x1 - x0) / (y1 - y0)) d = !d;
      x0 = x1; y0 = y1;
    }
  }
  return d;
}
function caja(rs) {
  let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
  for (const r of rs) for (let i = 0; i < r.length; i += 2) { a = Math.min(a, r[i]); c = Math.max(c, r[i]); b = Math.min(b, r[i + 1]); d = Math.max(d, r[i + 1]); }
  return [a, b, c, d];
}

// Una capa «construcciones» de la tesela z/x/y: { cs (campos), ext, objetos: [{ i, id, pisos, rs, caja }] }.
function abrirCapa(capa) {
  const cs = campos(capa), claves = [], valores = [], objetos = [];
  let ext = 4096;
  for (const c of cs) {
    if (c.f === 3) claves.push(Buffer.from(c.v).toString());
    else if (c.f === 4) { const v = campos(c.v)[0]; valores.push(typeof v.v === 'number' ? v.v : NaN); }
    else if (c.f === 5) ext = c.v;
  }
  const kp = claves.indexOf('pisos');
  cs.forEach((c, i) => {
    if (c.f !== 2) return;
    const o = { i, id: 0, pisos: NaN, rs: null };
    for (const g of campos(c.v)) {
      if (g.f === 1) o.id = g.v;
      else if (g.f === 2) for (let p = 0, k, v; p < g.v.length;) { [k, p] = varint(g.v, p); [v, p] = varint(g.v, p); if (k === kp) o.pisos = valores[v]; }
      else if (g.f === 4) o.rs = anillos(g.v);
    }
    o.caja = caja(o.rs);
    objetos.push(o);
  });
  return { cs, claves, valores: valores.length, ext, objetos };
}

// Puntos de la tesela (y un margen de una celda) en unidades de la capa.
function puntosDe(P, indice, z, x, y, ext) {
  const k = 2 ** (16 - z), r = [], e = ext / (1024 * k), ox = x * k * 1024, oy = y * k * 1024;
  for (let i = -1; i <= k; i++) for (let j = -1; j <= k; j++) {
    for (const q of indice.get((x * k + i) * 65536 + y * k + j) || []) r.push([(P.x[q] + 0.5 - ox) * e, (P.y[q] + 0.5 - oy) * e, q]);
  }
  return r;
}

// Celdas para no probar cada punto con cada huella.
function repartir(objetos, ext) {
  const L = 32, t = ext / L, c = new Map();
  for (const o of objetos) {
    const [a, b, d, e] = o.caja;
    for (let i = Math.floor(a / t); i <= Math.floor(d / t); i++) for (let j = Math.floor(b / t); j <= Math.floor(e / t); j++) {
      const k = i * 4096 + j, l = c.get(k);
      if (l) l.push(o); else c.set(k, [o]);
    }
  }
  return (x, y) => c.get(Math.floor(x / t) * 4096 + Math.floor(y / t)) || [];
}

function ponerClases(capa, claseDe) {
  const { cs, claves, valores, objetos } = capa;
  const ik = claves.length, usados = new Map(), nuevo = new Map(objetos.map((o) => [o.i, claseDe(o)]));
  const s = [];
  // Orden de tippecanoe: los objetos van antes que claves y valores; se agregan al final de los suyos.
  const cuerpo = (c, i) => {
    const v = nuevo.get(i);
    if (!v) return c.crudo;
    if (!usados.has(v)) usados.set(v, valores + usados.size);
    return bloque(2, Buffer.concat(campos(c.v).map((g) => {
      if (g.f !== 2) return g.crudo;
      const e = []; escribirVarint(e, ik); escribirVarint(e, usados.get(v));
      return bloque(2, Buffer.concat([g.v, Buffer.from(e)]));
    })));
  };
  cs.forEach((c, i) => { if (c.f === 2) s.push([i, cuerpo(c, i)]); });
  const hechos = new Map(s), partes = [];
  const ultimaClave = cs.map((c) => c.f).lastIndexOf(3), ultimoValor = cs.map((c) => c.f).lastIndexOf(4);
  cs.forEach((c, i) => {
    partes.push(c.f === 2 ? hechos.get(i) : c.crudo);
    if (i === ultimaClave && usados.size) partes.push(bloque(3, Buffer.from('clase')));
    if (i === ultimoValor) for (const v of usados.keys()) { const e = [5 * 8]; escribirVarint(e, v); partes.push(bloque(4, Buffer.from(e))); }
  });
  return Buffer.concat(partes);
}

// ── PMTiles v3 ────────────────────────────────────────────────────────────
function abrirPm(f) {
  if (f.toString('latin1', 0, 7) !== 'PMTiles' || f[7] !== 3) throw new Error('no es PMTiles v3');
  const n = (o) => Number(f.readBigUInt64LE(o));
  if (n(48)) throw new Error('tiene directorios hoja; este script solo lee la raíz');
  const d = zlib.gunzipSync(f.subarray(n(8), n(8) + n(16)));
  let p = 0, c;
  const lee = () => { let v; [v, p] = varint(d, p); return v; };
  const e = Array.from({ length: lee() }, () => ({}));
  c = 0; for (const x of e) x.id = c += lee();
  for (const x of e) x.veces = lee();
  for (const x of e) x.largo = lee();
  e.forEach((x, i) => { const o = lee(); x.desde = o === 0 && i ? e[i - 1].desde + e[i - 1].largo : o - 1; });
  return { e, datos: f.subarray(n(56), n(56) + n(64)), meta: JSON.parse(zlib.gunzipSync(f.subarray(n(24), n(24) + n(32)))) };
}
function cerrarPm(original, entradas, trozos, meta) {
  const s = [];
  let antes = 0, desde = 0;
  escribirVarint(s, entradas.length);
  for (const x of entradas) { escribirVarint(s, x.id - antes); antes = x.id; }
  for (const x of entradas) escribirVarint(s, x.veces);
  for (const x of entradas) escribirVarint(s, x.largo);
  for (const x of entradas) { escribirVarint(s, x.desde === desde && x !== entradas[0] ? 0 : x.desde + 1); desde = x.desde + x.largo; }
  const raiz = zlib.gzipSync(Buffer.from(s), { level: 9 }), m = zlib.gzipSync(Buffer.from(JSON.stringify(meta)), { level: 9 });
  if (127 + raiz.length > 16384) throw new Error('la raíz no cabe en los primeros 16 KB: ' + raiz.length);
  const cab = Buffer.from(original.subarray(0, 127)), datos = Buffer.concat(trozos);
  const pon = (o, v) => cab.writeBigUInt64LE(BigInt(v), o);
  pon(8, 127); pon(16, raiz.length); pon(24, 127 + raiz.length); pon(32, m.length);
  pon(40, 127 + raiz.length + m.length); pon(48, 0); pon(56, 127 + raiz.length + m.length); pon(64, datos.length);
  return Buffer.concat([cab, raiz, m, datos]);
}
function zxy(id) {
  let z = 0, b = 0;
  while (b + 4 ** z <= id) b += 4 ** z++;
  let t = id - b, x = 0, y = 0;
  for (let s = 1; s < 2 ** z; s *= 2) {
    const rx = 1 & Math.floor(t / 2), ry = 1 & (t ^ rx);
    if (!ry) { if (rx) { x = s - 1 - x; y = s - 1 - y; } [x, y] = [y, x]; }
    x += s * rx; y += s * ry; t = Math.floor(t / 4);
  }
  return [z, x, y];
}

const capaDe = (tesela) => campos(tesela).map((c) => ({ c, es: c.f === 3 && Buffer.from(campos(c.v).find((g) => g.f === 1).v).toString() === 'construcciones' }));

const MAGIA = 'BGCF1\n';      // luego dos enteros de 32 bits (cuántas de cerca y de lejos) y un byte por id
const abrirTesela = (pm, x) => capaDe(zlib.gunzipSync(pm.datos.subarray(x.desde, x.desde + x.largo)));

function calcular(carpeta, entrada, salida) {
  const P = leerPuntos(carpeta), indice = indizar(P), pm = abrirPm(fs.readFileSync(entrada));
  // Qué punto cae en cada huella. Una construcción partida entre dos teselas trae el mismo id en las
  // dos, y su punto cae en una sola: por eso el tope de «cerca» va en una segunda pasada.
  const porId = new Map(), votos = { 14: new Map(), 15: new Map() }, idsLejos = new Set();
  const teselas = pm.e.map((x) => ({ x, zxy: zxy(x.id) })).filter((t) => t.zxy[0] >= 14);
  for (const t of teselas) {
    const [z, tx, ty] = t.zxy;
    for (const { c, es } of abrirTesela(pm, t.x)) {
      if (!es) continue;
      const capa = abrirCapa(c.v), en = repartir(capa.objetos, capa.ext);
      if (z < 16) for (const o of capa.objetos) idsLejos.add(o.id);
      for (const [px, py, q] of puntosDe(P, indice, z, tx, ty, capa.ext)) {
        for (const o of en(px, py)) {
          const [a, b, d, e] = o.caja;
          if (px < a || px > d || py < b || py > e || !dentro(o.rs, px, py)) continue;
          const mismo = o.pisos === P.pisos[q];
          if (z === 16) { const h = porId.get(o.id); if (!h || (mismo && !h.mismo)) porId.set(o.id, { c: P.clase[q], mismo }); }
          else if (mismo && P.clase[q]) { let v = votos[z].get(o.id); if (!v) votos[z].set(o.id, v = {}); v[P.clase[q]] = (v[P.clase[q]] || 0) + 1; }
        }
      }
    }
  }
  // Las que quedaron sin punto (la tesela simplifica la huella): el punto más cercano a menos de 4 m.
  const vistos = new Set();
  let cerca = 0, sinPunto = 0;
  for (const t of teselas) {
    if (t.zxy[0] !== 16) continue;
    for (const { c, es } of abrirTesela(pm, t.x)) {
      if (!es) continue;
      const capa = abrirCapa(c.v);
      let pts = null;
      for (const o of capa.objetos) {
        const nuevo = !vistos.has(o.id);
        vistos.add(o.id);
        if (porId.has(o.id)) continue;
        pts = pts || puntosDe(P, indice, 16, t.zxy[1], t.zxy[2], capa.ext);
        const cx = (o.caja[0] + o.caja[2]) / 2, cy = (o.caja[1] + o.caja[3]) / 2;
        let d0 = 4 / 610 * capa.ext, h = null;
        for (const [px, py, q] of pts) { const d = Math.hypot(px - cx, py - cy); if (d < d0 && P.pisos[q] === o.pisos) { d0 = d; h = { c: P.clase[q] }; } }
        if (h) { porId.set(o.id, h); cerca++; if (!nuevo) sinPunto--; } else if (nuevo) sinPunto++;
      }
    }
  }
  const gana = (v) => (v ? Number(Object.entries(v).sort((a, b) => b[1] - a[1] || a[0] - b[0])[0][0]) : 0);
  const tope = (it) => { let m = 0; for (const i of it) m = Math.max(m, i); return m + 1; };
  const A = Buffer.alloc(tope(vistos)), L = Buffer.alloc(tope(idsLejos));
  for (const [id, h] of porId) A[id] = h.c;
  for (const id of idsLejos) L[id] = gana(votos[15].get(id) || votos[14].get(id));
  const cab = Buffer.alloc(14);
  cab.write(MAGIA, 'latin1'); cab.writeUInt32LE(A.length, 6); cab.writeUInt32LE(L.length, 10);
  fs.writeFileSync(salida, zlib.gzipSync(Buffer.concat([cab, A, L]), { level: 9 }));
  console.log(JSON.stringify({ construcciones: vistos.size, sinPunto, porCercania: cerca, conClase: A.filter(Boolean).length, lejos: idsLejos.size, lejosConClase: L.filter(Boolean).length, bytes: fs.statSync(salida).size }));
}

function leerClases(ruta) {
  const b = zlib.gunzipSync(fs.readFileSync(ruta));
  if (b.toString('latin1', 0, 6) !== MAGIA) throw new Error('clases: formato desconocido');
  const n = b.readUInt32LE(6), m = b.readUInt32LE(10);
  if (b.length !== 14 + n + m) throw new Error('clases: tamaño inesperado');
  return { cerca: b.subarray(14, 14 + n), lejos: b.subarray(14 + n) };
}

function aplicar(clases, entrada, salida) {
  const C = leerClases(clases), crudo = fs.readFileSync(entrada), pm = abrirPm(crudo);
  const trozos = [], entradas = [], ya = new Map(), pesos = {};
  let pos = 0, puestas = 0;
  for (const x of pm.e) {
    if (!ya.has(x.desde)) {
      const z = zxy(x.id)[0], de = z === 16 ? C.cerca : C.lejos;
      let b = pm.datos.subarray(x.desde, x.desde + x.largo);
      if (z >= 14) {
        b = zlib.gzipSync(Buffer.concat(abrirTesela(pm, x).map(({ c, es }) => {
          if (!es) return c.crudo;
          return bloque(3, ponerClases(abrirCapa(c.v), (o) => { const v = de[o.id] || 0; if (v && z === 16) puestas++; return v; }));
        })), { level: 9 });
      }
      const w = pesos[z] = pesos[z] || { antes: 0, despues: 0, mayor: 0 };
      w.antes += x.largo; w.despues += b.length; w.mayor = Math.max(w.mayor, b.length);
      ya.set(x.desde, { desde: pos, largo: b.length });
      trozos.push(b); pos += b.length;
    }
    entradas.push({ id: x.id, veces: x.veces, ...ya.get(x.desde) });
  }
  // Si las teselas se rehicieron y las clases no, los ids ya no son los mismos: mejor parar.
  if (puestas < 0.98 * C.cerca.filter(Boolean).length) throw new Error('las clases no son de estas teselas: solo ' + puestas + ' coinciden');
  const meta = Object.assign({}, pm.meta, { description: 'Huella de cada construcción con número de pisos y sótanos (no es altura en metros) y clase de fachada: uso, época y local, inferidos por lote de la tabla de predios' });
  for (const l of meta.vector_layers || []) if (l.id === 'construcciones') l.fields = Object.assign({}, l.fields, { clase: 'Number' });
  fs.writeFileSync(salida, cerrarPm(crudo, entradas, trozos, meta));
  console.log(JSON.stringify({ puestas, pesos, bytes: fs.statSync(salida).size }));
}

module.exports = { clase, epocaDe, NUMERO, EPOCAS, GRUPOS, anillos, dentro, campos, zxy, leerClases, aplicar,
  varint, escribirVarint, bloque, abrirPm, cerrarPm, abrirCapa, abrirTesela };
if (require.main === module) {
  const [que, ...r] = process.argv.slice(2);
  const f = { calcular, aplicar }[que];
  if (!f || r.length !== 3) { console.error('uso: node clases-fachada.js calcular|aplicar <entrada> <teselas.pmtiles> <salida>'); process.exit(2); }
  f(...r);
}
