// Generalización de las localidades de «Bogotwin en tu mesa» (panel/ar/SINTESIS-LOCALIDADES.md §2).
//
// Uso:  node pipelines/ar-mesa/generalizar.mjs cajas            propone la caja de las 19 (cajas.sql)
//       node pipelines/ar-mesa/generalizar.mjs <localidad> ...   trabajo/<id>/piezas.geojsonseq
// generar.mjs la importa y la llama con la escalera de §1.3 si el modelo pasa de 150 mil triángulos.
//
// Lee CONST.gpkg corte 10.26 de Catastro Bogotá (UAECD, CC BY 4.0), bajado el 23 nov 2026
// (const.gpkg.10.26.zip, sha256 en mapa-base/salida/crudos/descargas.tsv). La primera vez arma un caché
// de DuckDB (trabajo/catastro-10.26.duckdb) con el punto interior y la caja de cada construcción; el
// caché guarda el sha256 del GPKG y se rehace si cambia. Ninguna geometría sale de teselas.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.join(AQUI, '..', '..');
export const SALIDA_MAPA = process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida');
export const CONST_GPKG = path.join(SALIDA_MAPA, 'trabajo', 'catastro', 'CONST.gpkg');
export const CONST_ZIP = path.join(SALIDA_MAPA, 'crudos', 'construcciones.gpkg.zip');
export const LIMITES = path.join(SALIDA_MAPA, 'trabajo', 'limites', 'localidades.geojsonseq');
const DESCARGAS = path.join(SALIDA_MAPA, 'crudos', 'descargas.tsv');
const TRABAJO = path.join(AQUI, 'trabajo');
const CACHE = path.join(TRABAJO, 'catastro-10.26.duckdb');
const R = 6378137, RAD = Math.PI / 180;
export const CORTE = { id: '10.26', texto: 'corte de octubre de 2026', archivo: 'const.gpkg.10.26.zip' };

const ZONAS = JSON.parse(fs.readFileSync(path.join(AQUI, 'zonas.json'), 'utf8'));
const CATALOGO = JSON.parse(fs.readFileSync(path.join(RAIZ, 'site', 'hitos', 'catalogo.json'), 'utf8'));

export function shaArchivo(p) {
  const h = crypto.createHash('sha256'), fd = fs.openSync(p, 'r'), b = Buffer.alloc(1 << 22);
  let n; while ((n = fs.readSync(fd, b, 0, b.length, null)) > 0) h.update(b.subarray(0, n));
  fs.closeSync(fd); return h.digest('hex');
}
const duck = (sql, db, { soloLectura = false } = {}) => execFileSync('duckdb', ['-no-agent', ...(soloLectura ? ['-readonly'] : []), db, '-json'], { input: sql, encoding: 'utf8', maxBuffer: 1 << 28 });
const lit = (v) => typeof v === 'string' ? `'${v.replace(/'/g, "''")}'` : typeof v === 'boolean' ? String(v) : Number.isInteger(v) ? `${v}` : `${v}::DOUBLE`;
export function versionDuckdb() {
  const v = execFileSync('duckdb', ['-no-agent', '-c', "LOAD spatial; SELECT version() AS v, (SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'spatial') AS s;", '-json'], { encoding: 'utf8' });
  const [r] = JSON.parse(v); return { duckdb: r.v, spatial: r.s };
}

// Huella del corte: el zip bajado (descargas.tsv) y el GPKG que salió de él.
let procCorte = null;
export function procedenciaCorte() {
  if (procCorte) return procCorte;
  const fila = fs.readFileSync(DESCARGAS, 'utf8').split('\n').find((l) => l.includes(CORTE.archivo));
  if (!fila) throw new Error(`${DESCARGAS} no tiene ${CORTE.archivo}: el corte de Catastro no es el 10.26`);
  const [, url, fecha, bytes, sha256] = fila.split('\t');
  procCorte = {
    corte: CORTE.id, texto: CORTE.texto, fuente: 'Catastro Bogotá (UAECD), Datos Abiertos Bogotá, CC BY 4.0',
    zip: { archivo: CORTE.archivo, url, bajado: fecha, bytes: +bytes, sha256: sha256.trim(),
      comprobado: fs.existsSync(CONST_ZIP) && fs.statSync(CONST_ZIP).size === +bytes ? 'mismo tamaño que la descarga' : 'zip no está en esta máquina' },
    gpkg: { archivo: 'CONST.gpkg (capa CONST_V2)', bytes: fs.statSync(CONST_GPKG).size, sha256: shaArchivo(CONST_GPKG) },
  };
  return procCorte;
}

// Caché de DuckDB con lo que la receta necesita de CONST.gpkg.
export function prepararCache() {
  fs.mkdirSync(TRABAJO, { recursive: true });
  const sha = procedenciaCorte().gpkg.sha256;
  if (fs.existsSync(CACHE)) {
    try { const [m] = JSON.parse(duck('SELECT sha256 FROM meta;', CACHE, { soloLectura: true })); if (m.sha256 === sha) return CACHE; } catch { /* se rehace */ }
    fs.rmSync(CACHE);
  }
  console.log('generalizar: armando el caché de CONST.gpkg 10.26 (una sola vez)…');
  duck(`LOAD spatial; SET geometry_always_xy = true; SET memory_limit = '6GB';
CREATE TABLE construcciones AS
  SELECT fid, CONCODIGO AS concodigo, coalesce(left(LOTECODIGO, 9), CONCODIGO) AS manzana,
         greatest(1, coalesce(CONNPISOS, 1))::INTEGER AS pisos, geom, ST_PointOnSurface(geom) AS pt,
         ST_XMin(geom) AS x0, ST_YMin(geom) AS y0, ST_XMax(geom) AS x1, ST_YMax(geom) AS y1
  FROM ST_Read(${lit(CONST_GPKG)});
ALTER TABLE construcciones ADD COLUMN px DOUBLE; ALTER TABLE construcciones ADD COLUMN py DOUBLE;
UPDATE construcciones SET px = ST_X(pt), py = ST_Y(pt);
CREATE TABLE meta AS SELECT ${lit(sha)} AS sha256, ${lit(CORTE.id)} AS corte, now() AS armado;`, CACHE);
  return CACHE;
}

export function cajas() {
  const db = prepararCache();
  const sql = `SET VARIABLE limites = ${lit(LIMITES)};\n.read ${path.join(AQUI, 'cajas.sql')}\n`;
  return JSON.parse(duck(sql, db, { soloLectura: true }));
}

// Parámetros en metros reales a partir de los milímetros de mesa de zonas.json.
export function parametros(loc, peldano = {}) {
  const G = ZONAS.generalizacion, e = loc.escala, mm = (v) => v / 1000 * e, mm2 = (v) => v * 1e-6 * e * e;
  const umbral = loc.nivel === 'E' ? { pisos: 1, area_m2: 0 } : G.umbral[loc.nivel];
  return {
    nivel: loc.nivel, escala: e,
    umbral_pisos: peldano.umbral_pisos ?? umbral.pisos, umbral_area: umbral.area_m2,
    tol_mm: peldano.tol_mm ?? G.tol_mm,
    c: mm(G.c_mm), r: mm(G.r_mm), patio: mm2(G.patio_mm2), tol: mm(peldano.tol_mm ?? G.tol_mm), prec: mm(G.prec_mm), minimo: mm2(G.minimo_mm2),
    afuera_pisos: G.afuera_pisos,
  };
}

// Contornos de los hitos de la localidad en lon y lat (las construcciones cuyo punto interior cae
// dentro se quitan: el hito las reemplaza).
export function hitosWkt(loc) {
  const polis = (loc.hitos || []).map((id) => {
    const h = CATALOGO.hitos.find((x) => x.id === id);
    if (!h) throw new Error('hito sin ficha: ' + id);
    const k = R * RAD, c = Math.cos(h.lat * RAD);
    const anillo = h.contorno.map(([e, n]) => [h.lon + e / (k * c), h.lat + n / k]);
    anillo.push(anillo[0]);
    return `((${anillo.map(([x, y]) => `${x} ${y}`).join(', ')}))`;
  });
  return polis.length ? `MULTIPOLYGON(${polis.join(', ')})` : 'GEOMETRYCOLLECTION EMPTY';
}

export function generalizar(loc, peldano = {}) {
  const db = prepararCache();
  const carpeta = path.join(TRABAJO, loc.id);
  fs.mkdirSync(carpeta, { recursive: true });
  const P = parametros(loc, peldano);
  const [lon0, lat0] = loc.centro, kx = R * RAD * Math.cos(lat0 * RAD), ky = R * RAD, [W, H] = loc.tamano_m;
  const margen = 0.002;   // grados: el prefiltro por caja toma un poco de más; el recorte fino va en metros
  const salida = path.join(carpeta, 'piezas.geojsonseq'), originales = path.join(carpeta, 'originales.geojsonseq'), resumen = path.join(carpeta, 'generalizar.json');
  for (const f of [salida, originales, resumen]) fs.rmSync(f, { force: true });
  const v = {
    lon0, lat0, kx, ky, W, H, retiro: 1.5, codigo: loc.codigo, nivel: P.nivel, umbral_pisos: P.umbral_pisos, umbral_area: P.umbral_area,
    c: P.c, r: P.r, patio: P.patio, tol: P.tol, prec: P.prec, minimo: P.minimo, afuera_pisos: P.afuera_pisos, hitos: hitosWkt(loc),
    limites: LIMITES, salida, originales, resumen,
    lon_w: lon0 - W / 2 / kx - margen, lon_e: lon0 + W / 2 / kx + margen, lat_s: lat0 - H / 2 / ky - margen, lat_n: lat0 + H / 2 / ky + margen,
  };
  const sql = Object.entries(v).map(([k, x]) => `SET VARIABLE ${k} = ${lit(x)};`).join('\n') + `\nSET memory_limit = '8GB';\n.read ${path.join(AQUI, 'generalizar.sql')}\n`;
  const t0 = performance.now();
  if (process.env.GENERALIZAR_PERFIL) {
    // perfil: el tiempo de cada paso va a trabajo/<id>/perfil.txt mientras corre
    const fd = fs.openSync(path.join(carpeta, 'perfil.txt'), 'w');
    execFileSync('duckdb', ['-no-agent', '-readonly', db], { input: '.timer on\n.echo on\n' + sql, stdio: ['pipe', fd, fd] });
    fs.closeSync(fd);
  } else duck(sql, db, { soloLectura: true });
  const ms = Math.round(performance.now() - t0);
  const res = JSON.parse(fs.readFileSync(resumen, 'utf8').trim().split('\n')[0]);
  const out = { localidad: loc.id, peldano, parametros_m: P, resumen: res, ms, piezas: salida, originales };
  fs.writeFileSync(resumen, JSON.stringify(out, null, 1));
  console.log(`generalizar ${loc.id} (${P.nivel}, umbral ${P.umbral_pisos} pisos, tolerancia ${P.tol_mm} mm): ${res.piezas} piezas, ${res.vertices} vértices · ${ms} ms`);
  return out;
}

export const localidad = (id) => ZONAS.localidades.find((l) => l.id === id);

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const pedidas = process.argv.slice(2);
  if (pedidas[0] === 'cajas') {
    const r = cajas();
    for (const c of r) console.log(JSON.stringify(c));
  } else {
    for (const id of pedidas) {
      const loc = localidad(id);
      if (!loc) throw new Error('localidad sin entrada en zonas.json: ' + id);
      generalizar(loc);
    }
  }
}
