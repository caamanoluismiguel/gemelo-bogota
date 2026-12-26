'use strict';
// Pisos corregidos: construcciones de Catastro con los pisos mal puestos, revisadas una por una. Hay dos
// motivos: «predios» (la tabla «Predios» de Catastro desmiente a su capa «Construcciones», y manda la
// tabla) y «caja» (los pisos están en la caja de al lado, visto en la ortoimagen). Se escriben en las
// teselas al publicar, para no rehacerlas:
//   node mapa-base/scripts/pisos-corregidos.js <pisos.json> <teselas.pmtiles> <salida.pmtiles>
//
// La lista va aparte, en mapa-base/datos/pisos-corregidos.json (CC BY 4.0, UAECD), con el porqué de cada
// una. De cada construcción cambia «pisos» y queda lo que decía la capa en «pisos_const» (motivo predios)
// o en «pisos_caja» (motivo caja), para que la ficha lo cuente. Con eso el dibujo, la sombra, la fachada y la ficha salen del mismo número.
//
// En z16 la construcción se busca por id. De z12 a z15 las de una manzana con los mismos pisos vienen
// unidas: se separa el polígono más cercano a cada construcción corregida. El motivo caja no va en z12 y
// z13: ahí un corrimiento de una caja no se nota y la torre se perdería. Los ids son de
// tippecanoe: si se rehacen las teselas, los pisos de antes no coinciden y el script para.
const fs = require('fs');
const zlib = require('zlib');
const { campos, varint, escribirVarint, bloque, zxy, abrirPm, cerrarPm, abrirCapa, abrirTesela } = require('./clases-fachada');

const CLAVE = { predios: 'pisos_const', caja: 'pisos_caja' };
const M_GRADO = 40075016.686 / 360;
// Hasta dónde se busca el polígono de lejos, en metros: cuanto más lejos, más corrido lo deja la simplificación.
const radio = (z) => (z >= 14 ? 30 : 45);

function leerLista(ruta) {
  const l = JSON.parse(fs.readFileSync(ruta, 'utf8')).construcciones;
  if (!Array.isArray(l) || !l.length) throw new Error('pisos: la lista está vacía');
  for (const c of l) {
    if (![c.id, c.de, c.a, c.lon, c.lat].every(Number.isFinite) || c.a < 1 || c.a > 80 || c.a === c.de || !CLAVE[c.motivo]) throw new Error('pisos: entrada inválida ' + JSON.stringify(c));
  }
  return l;
}

// Coordenadas mundiales (0 a 1) y su vuelta a metros.
const mundo = (lon, lat) => [(lon + 180) / 360, (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2];
const metros = (lat) => 360 * M_GRADO * Math.cos(lat * Math.PI / 180);

const zz = (n) => (n % 2 ? -(n + 1) / 2 : n / 2);
const azz = (n) => (n < 0 ? -2 * n - 1 : 2 * n);
// Los polígonos de una geometría: [[anillo, ...], ...], cada anillo [x0, y0, x1, y1, ...]. El de afuera
// tiene área positiva en MVT; los que siguen con área negativa son sus patios.
function poligonos(geo) {
  const anillos = [];
  let p = 0, x = 0, y = 0, a = null, c, v;
  while (p < geo.length) {
    [c, p] = varint(geo, p);
    if ((c & 7) === 7) continue;
    for (let i = c >> 3; i > 0; i--) {
      [v, p] = varint(geo, p); x += zz(v);
      [v, p] = varint(geo, p); y += zz(v);
      if ((c & 7) === 1) anillos.push(a = []);
      a.push(x, y);
    }
  }
  const r = [];
  for (const q of anillos) {
    let s = 0;
    for (let i = 0; i < q.length; i += 2) { const j = (i + 2) % q.length; s += q[i] * q[j + 1] - q[j] * q[i + 1]; }
    if (s > 0 || !r.length) r.push([q]); else r[r.length - 1].push(q);
  }
  return r;
}
function escribirGeo(ps) {
  const s = [];
  let x = 0, y = 0;
  const punto = (q, i) => { escribirVarint(s, azz(q[i] - x)); escribirVarint(s, azz(q[i + 1] - y)); x = q[i]; y = q[i + 1]; };
  for (const q of ps.flat()) {
    s.push(9); punto(q, 0);
    escribirVarint(s, (q.length / 2 - 1) * 8 + 2);
    for (let i = 2; i < q.length; i += 2) punto(q, i);
    s.push(15);
  }
  return Buffer.from(s);
}
function centro(q) {
  let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
  for (let i = 0; i < q.length; i += 2) { a = Math.min(a, q[i]); c = Math.max(c, q[i]); b = Math.min(b, q[i + 1]); d = Math.max(d, q[i + 1]); }
  return [(a + c) / 2, (b + d) / 2];
}

// Una capa «construcciones» con sus correcciones. cuenta(z, id) avisa cada cambio.
function corregir(crudo, z, tx, ty, lista, cuenta) {
  const { cs, claves, valores, ext, objetos } = abrirCapa(crudo);
  const kp = claves.indexOf('pisos'), nuevos = new Map(), usadas = [];
  if (kp < 0) throw new Error('pisos: la capa no trae pisos');
  const valor = (n) => { if (!nuevos.has(n)) nuevos.set(n, valores + nuevos.size); return nuevos.get(n); };
  const clave = (m) => { if (!usadas.includes(CLAVE[m])) usadas.push(CLAVE[m]); return claves.length + usadas.indexOf(CLAVE[m]); };
  const n = 2 ** z;
  if (z < 14) lista = lista.filter((q) => q.motivo !== 'caja');
  // El objeto con otros pisos y, si se da, otra geometría.
  const objeto = (c, r, ps) => bloque(2, Buffer.concat(campos(c.v).map((g) => {
    if (g.f === 4 && ps) return bloque(4, escribirGeo(ps));
    if (g.f !== 2 || !r) return g.crudo;
    const s = [];
    for (let p = 0, k, v; p < g.v.length;) { [k, p] = varint(g.v, p); [v, p] = varint(g.v, p); escribirVarint(s, k); escribirVarint(s, k === kp ? valor(r.a) : v); }
    escribirVarint(s, clave(r.motivo)); escribirVarint(s, valor(r.de));
    return bloque(2, Buffer.from(s));
  })));
  const cambios = new Map(), lejos = [], pares = [];
  for (const o of objetos) {
    const c = cs[o.i];
    if (z === 16) {
      const r = lista.find((q) => q.id === o.id);
      if (!r) continue;
      if (o.pisos !== r.de) throw new Error('pisos: la construcción ' + r.id + ' trae ' + o.pisos + ' pisos y se esperaban ' + r.de + '; ¿se rehicieron las teselas?');
      cambios.set(o.i, [objeto(c, r)]);
      cuenta(z, r.id);
      continue;
    }
    const posibles = lista.filter((q) => q.de === o.pisos);
    if (!posibles.length) continue;
    const ps = poligonos(campos(c.v).find((g) => g.f === 4).v);
    lejos.push({ i: o.i, ps });
    ps.forEach((p, k) => {
      const [px, py] = centro(p[0]);
      for (const r of posibles) {
        const [mx, my] = mundo(r.lon, r.lat);
        const d = Math.hypot((tx + px / ext) / n - mx, (ty + py / ext) / n - my) * metros(r.lat);
        if (d < radio(z)) pares.push({ d, r, i: o.i, k });
      }
    });
  }
  // De lejos: cada construcción se queda con su polígono más cercano, y cada polígono con una sola.
  const deQuien = new Map(), listos = new Set();
  for (const q of pares.sort((a, b) => a.d - b.d)) {
    if (listos.has(q.r) || deQuien.has(q.i + ':' + q.k)) continue;
    listos.add(q.r); deQuien.set(q.i + ':' + q.k, q.r); cuenta(z, q.r.id);
  }
  for (const { i, ps } of lejos) {
    const quedan = ps.filter((p, k) => !deQuien.has(i + ':' + k)), salen = [];
    ps.forEach((p, k) => { const r = deQuien.get(i + ':' + k); if (r) salen.push(objeto(cs[i], r, [p])); });
    if (salen.length) cambios.set(i, [...(quedan.length ? [objeto(cs[i], null, quedan)] : []), ...salen]);
  }
  if (!cambios.size) return null;
  const ultimaClave = cs.map((c) => c.f).lastIndexOf(3), ultimoValor = cs.map((c) => c.f).lastIndexOf(4), partes = [];
  cs.forEach((c, i) => {
    partes.push(...(cambios.get(i) || [c.crudo]));
    if (i === ultimaClave) for (const k of usadas) partes.push(bloque(3, Buffer.from(k)));
    if (i === ultimoValor) for (const v of nuevos.keys()) { const e = [5 * 8]; escribirVarint(e, v); partes.push(bloque(4, Buffer.from(e))); }
  });
  return Buffer.concat(partes);
}

function aplicar(rutaLista, entrada, salida) {
  const lista = leerLista(rutaLista), crudo = fs.readFileSync(entrada), pm = abrirPm(crudo);
  const hechos = {}, cuenta = (z, id) => { (hechos[z] = hechos[z] || {})[id] = (hechos[z][id] || 0) + 1; };
  // Solo se abren las teselas a menos de 150 m de una construcción de la lista.
  const cerca = (z, x, y) => lista.some((r) => {
    const [mx, my] = mundo(r.lon, r.lat), m = 150 / metros(r.lat), n = 2 ** z;
    return mx + m > x / n && mx - m < (x + 1) / n && my + m > y / n && my - m < (y + 1) / n;
  });
  const trozos = [], entradas = [], ya = new Map();
  let pos = 0, teselas = 0;
  for (const x of pm.e) {
    const [z, tx, ty] = zxy(x.id);
    const mia = z >= 12 && z <= 16 && cerca(z, tx, ty);
    if (mia && (x.veces !== 1 || ya.has(x.desde))) throw new Error('pisos: la tesela ' + [z, tx, ty].join('/') + ' está repetida');
    if (!ya.has(x.desde)) {
      let b = pm.datos.subarray(x.desde, x.desde + x.largo);
      if (mia) {
        let cambio = false;
        const partes = abrirTesela(pm, x).map(({ c, es }) => {
          const capa = es ? corregir(c.v, z, tx, ty, lista, cuenta) : null;
          if (!capa) return c.crudo;
          cambio = true;
          return bloque(3, capa);
        });
        if (cambio) { b = zlib.gzipSync(Buffer.concat(partes), { level: 9 }); teselas++; }
      }
      ya.set(x.desde, { desde: pos, largo: b.length });
      trozos.push(b); pos += b.length;
    }
    entradas.push({ id: x.id, veces: x.veces, ...ya.get(x.desde) });
  }
  // El archivo cercano llega a z16 y tiene que traer todas las de la lista. El lejano solo tiene z12 y z13.
  if (pm.e.some((x) => zxy(x.id)[0] === 16)) for (const r of lista) if (!(hechos[16] || {})[r.id]) throw new Error('pisos: no encontré la construcción ' + r.id);
  if (!teselas) throw new Error('pisos: no cambió ninguna tesela');
  const meta = Object.assign({}, pm.meta);
  for (const l of meta.vector_layers || []) if (l.id === 'construcciones') l.fields = Object.assign({}, l.fields, { pisos_const: 'Number', pisos_caja: 'Number' });
  fs.writeFileSync(salida, cerrarPm(crudo, entradas, trozos, meta));
  console.log(JSON.stringify({ teselas, hechos, bytes: fs.statSync(salida).size }));
  return hechos;
}

module.exports = { leerLista, poligonos, escribirGeo, corregir, aplicar };
if (require.main === module) {
  const r = process.argv.slice(2);
  if (r.length !== 3) { console.error('uso: node pisos-corregidos.js <pisos.json> <teselas.pmtiles> <salida.pmtiles>'); process.exit(2); }
  aplicar(...r);
}
