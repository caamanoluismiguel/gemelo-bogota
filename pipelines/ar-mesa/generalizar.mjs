// Generalización de las localidades de «Bogotwin en tu mesa» (panel/ar/REPLAN-LOCALIDADES.md §4, que manda
// sobre SINTESIS-LOCALIDADES.md §2).
//
// Uso:  node pipelines/ar-mesa/generalizar.mjs cajas            propone la caja de las 19 (cajas.sql)
//       node pipelines/ar-mesa/generalizar.mjs <localidad> ...   trabajo/<id>/piezas.csv (metros locales)
// generar.mjs la importa y la llama con la escalera de umbral si el modelo pasa de 150 mil triángulos.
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
import { regularizar, biselar, leerCsv, wktAnillos, area } from './regularizar.mjs';
import { medianeras } from './geometria.mjs';
import { piezasDe } from './rompecabezas.mjs';
const { ShapeUtils, Vector2 } = await import('three');

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.join(AQUI, '..', '..');
export const SALIDA_MAPA = process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida');
export const CONST_GPKG = path.join(SALIDA_MAPA, 'trabajo', 'catastro', 'CONST.gpkg');
export const CONST_ZIP = path.join(SALIDA_MAPA, 'crudos', 'construcciones.gpkg.zip');
export const LIMITES = path.join(SALIDA_MAPA, 'trabajo', 'limites', 'localidades.geojsonseq');
export const UPL = path.join(SALIDA_MAPA, 'trabajo', 'limites', 'upl.geojsonseq');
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
  const v = execFileSync('duckdb', ['-no-agent', '-json', '-c', "LOAD spatial; SELECT version() AS v, (SELECT extension_version FROM duckdb_extensions() WHERE extension_name = 'spatial') AS s;"], { encoding: 'utf8' });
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

// Caja propuesta (cajas.sql). Sin argumentos, las 19 localidades del límite de la SDP. Con mitades, la de cada
// mitad (su límite de limiteDe) a la escala que ya dice zonas.json: la escala de las mitades la decidió LM.
export function cajas({ mitades = [], escala = 0 } = {}) {
  const db = prepararCache();
  let limites = LIMITES, conFalda = ['01', '02', '03', '04', '17'], escalaFija = escala;
  if (mitades.length) {
    const escalas = new Set(mitades.map((l) => l.escala));
    if (escalas.size !== 1) throw new Error('cajas de mitades: una sola escala por corrida');
    escalaFija = [...escalas][0];
    limites = path.join(TRABAJO, 'cajas-mitades.geojsonseq');
    fs.writeFileSync(limites, mitades.map((l) => {
      const f = JSON.parse(fs.readFileSync(limiteDe(l), 'utf8')).features[0];
      return JSON.stringify({ type: 'Feature', properties: { codigo: l.id, nombre: l.nombre }, geometry: f.geometry });
    }).join('\n') + '\n');
    conFalda = mitades.filter((l) => ['01', '02', '03', '04', '17'].includes(l.codigo)).map((l) => l.id);
  }
  const sql = `SET VARIABLE limites = ${lit(limites)};\nSET VARIABLE con_falda = [${conFalda.map(lit).join(', ')}]::VARCHAR[];\nSET VARIABLE escala_fija = ${escalaFija};\n.read ${path.join(AQUI, 'cajas.sql')}\n`;
  return JSON.parse(duck(sql, db, { soloLectura: true }));
}

// Límite de una localidad que va en dos maquetas (decisión de LM, 7 dic 2026: Suba y Usaquén en mitades norte
// y sur). La línea de corte es el borde entre UPL de la SDP (Unidades de Planeamiento Local, Decreto 555 de
// 2021), que va por avenidas: así ninguna manzana se parte. «recorte» en zonas.json dice qué UPL arman la
// mitad (upl), qué UPL se parten por una latitud (upl_partidas: los Cerros Orientales, que corren a lo largo
// de toda Usaquén) y si esta mitad es esa parte o su complemento dentro de la localidad. Las dos mitades salen
// de la misma cuenta, así que se parten la localidad sin huecos ni montes: la del complemento es la
// localidad menos la otra. Las tiras de menos de 25 m de ancho (bordes de UPL y de localidad que no
// coinciden) y los pedazos sueltos de menos del 1 % de la localidad pasan a la otra mitad.
// Escribe trabajo/<id>/limite.geojson (lon y lat, propiedad codigo de la localidad) y devuelve la ruta.
// Sin recorte devuelve el límite de la SDP de siempre.
export function limiteDe(loc) {
  if (loc.pieza) return limitePieza(loc);
  if (!loc.recorte) return LIMITES;
  const carpeta = path.join(TRABAJO, loc.id);
  fs.mkdirSync(carpeta, { recursive: true });
  const salida = path.join(carpeta, 'limite.geojson');
  const r = loc.recorte, kx = R * RAD * Math.cos(4.7 * RAD), ky = R * RAD;
  const partes = [`SELECT am(ST_MakeValid(geom)) AS g FROM ST_Read(${lit(UPL)}) WHERE codigo IN (${r.upl.map(lit).join(', ')})`,
    ...(r.upl_partidas || []).map((q) => `SELECT am(ST_Intersection(ST_MakeValid(geom), ST_MakeEnvelope(-75, ${q.lat_min ?? 3}, -73, ${q.lat_max ?? 6}))) FROM ST_Read(${lit(UPL)}) WHERE codigo = ${lit(q.upl)}`)];
  const sql = `LOAD spatial; SET geometry_always_xy = true;
CREATE TEMP MACRO am(g) AS ST_Affine(g, ${kx}, 0, 0, ${ky}, 0, 0);
CREATE TEMP MACRO ag(g) AS ST_Affine(g, ${1 / kx}, 0, 0, ${1 / ky}, 0, 0);
CREATE TEMP MACRO abrir(g, d) AS ST_Buffer(ST_Buffer(g, -d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5), d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
CREATE TEMP MACRO grandes(g, a) AS coalesce((SELECT ST_Union_Agg(x.geom) FROM (SELECT unnest(ST_Dump(ST_CollectionExtract(ST_MakeValid(g), 3))) AS x) WHERE ST_Area(x.geom) >= a), ST_GeomFromText('POLYGON EMPTY'));
CREATE TEMP TABLE l AS SELECT am(ST_MakeValid(geom)) AS g FROM ST_Read(${lit(LIMITES)}) WHERE codigo = ${lit(loc.codigo)};
CREATE TEMP TABLE u AS SELECT ST_Union_Agg(g) AS g FROM (${partes.join(' UNION ALL ')});
CREATE TEMP TABLE a1 AS SELECT ST_Intersection(l.g, abrir(ST_Intersection(l.g, u.g), 25)) AS g FROM l, u;
CREATE TEMP TABLE b1 AS SELECT ST_Intersection(l.g, abrir(grandes(ST_Difference(l.g, a1.g), 0.01 * ST_Area(l.g)), 25)) AS g FROM l, a1;
CREATE TEMP TABLE a AS SELECT grandes(ST_Difference(l.g, b1.g), 0.01 * ST_Area(l.g)) AS g FROM l, b1;
CREATE TEMP TABLE b AS SELECT ST_MakeValid(ST_Difference(l.g, a.g)) AS g FROM l, a;
SELECT ST_AsGeoJSON(ag(${r.complemento ? 'b.g' : 'a.g'})) AS geo, ST_Area(l.g) AS area_localidad, ST_Area(a.g) AS area_a, ST_Area(b.g) AS area_b,
       ST_Area(ST_Intersection(a.g, b.g)) AS solape FROM l, a, b;`;
  const [f] = JSON.parse(duck(sql, ':memory:'));
  const geometry = typeof f.geo === 'string' ? JSON.parse(f.geo) : f.geo;
  const info = { area_localidad_km2: f.area_localidad / 1e6, area_mitad_km2: (r.complemento ? f.area_b : f.area_a) / 1e6, area_otra_km2: (r.complemento ? f.area_a : f.area_b) / 1e6, solape_m2: f.solape };
  fs.writeFileSync(salida, JSON.stringify({ type: 'FeatureCollection', features: [{ type: 'Feature', properties: { codigo: loc.codigo, id: loc.id, nombre: loc.nombre, recorte: r, ...info }, geometry }] }) + '\n');
  return salida;
}

// Pieza del rompecabezas (rompecabezas.mjs): el límite de adentro es el rectángulo de la pieza, con la misma
// proyección local de generalizar.sql (kx en la latitud del centro), así nada de la pieza queda «afuera».
function limitePieza(loc) {
  const carpeta = path.join(TRABAJO, loc.id);
  fs.mkdirSync(carpeta, { recursive: true });
  const salida = path.join(carpeta, 'limite.geojson');
  const [lon0, lat0] = loc.centro, kx = R * RAD * Math.cos(lat0 * RAD), ky = R * RAD, [W, H] = loc.tamano_m;
  const w = lon0 - W / 2 / kx, e = lon0 + W / 2 / kx, s = lat0 - H / 2 / ky, n = lat0 + H / 2 / ky;
  fs.writeFileSync(salida, JSON.stringify({ type: 'FeatureCollection', features: [{ type: 'Feature',
    properties: { codigo: loc.codigo, id: loc.id, nombre: loc.nombre, rompecabezas: loc.rompecabezas },
    geometry: { type: 'Polygon', coordinates: [[[w, s], [e, s], [e, n], [w, n], [w, s]]] } }] }) + '\n');
  return salida;
}

// Rendija entre piezas (y contención en las huellas) en metros de suelo: max(sep_suelo_m, sep_min_mm de mesa).
// Fija en el suelo hasta 1:10000 y fija en la mesa desde ahí (zonas.json _nota_sep). La prueba 4 usa la misma regla.
export function separacion(escala) {
  const G = ZONAS.generalizacion;
  return Math.max(G.sep_suelo_m, G.sep_min_mm / 1000 * escala);
}

// Parámetros en metros reales a partir de los milímetros de mesa de zonas.json (REPLAN-LOCALIDADES.md §4.1).
// El umbral de «una por una» depende de la escala: 8 pisos o 900 m² hasta 1:10.000, 10 pisos o 1600 m² desde
// 1:15.000. El peldaño de la escalera solo puede subir los pisos.
export function parametros(loc, peldano = {}) {
  const G = ZONAS.generalizacion, e = loc.escala, mm = (v) => v / 1000 * e, mm2 = (v) => v * 1e-6 * e * e;
  const umbral = loc.nivel === 'E' ? { pisos: 1, area_m2: 0 } : (e <= 10000 ? G.umbral['≤10000'] : G.umbral['≥15000']);
  const R = G.regularizar;
  return {
    nivel: loc.nivel, escala: e, puentes: loc.nivel === 'E' ? 1 : 0,
    umbral_pisos: Math.max(peldano.umbral_pisos ?? umbral.pisos, loc.nivel === 'E' ? 1 : umbral.pisos), umbral_area: umbral.area_m2,
    tol_mm: G.tol_mm, tol_rel: G.tol_rel,
    c: mm(G.c_mm), r: mm(G.r_mm), sep: separacion(e), contencion: mm(G.contencion_mm), patio: mm2(G.patio_mm2), tope_patio: G.tope_patio, tol: mm(G.tol_mm),
    minimo: mm2(G.minimo_mm2), minimo_huella: mm2(1), rejilla: G.rejilla_m, afuera_pisos: G.afuera_pisos,
    cierre: mm(G.cierre_mm), serrucho: mm(G.serrucho_mm), bisel_grados: G.bisel_grados,
    regularizar: { amrr: R.amrr, dmax: mm(R.dmax_mm), angtol: R.angtol_grados * Math.PI / 180, lmin: mm(R.lmin_mm), tol_orto: mm(R.tol_orto_mm) },
  };
}

// Triángulos que dibujará generar.mjs, con sus mismas reglas (panel/ar/medidas/replan/tri.py): dos por borde
// salvo la medianera que no asoma (borde inverso en otra pieza con techo igual o más alto, 0,3 m de holgura) y
// un techo de n − 2 más 2 por hueco. Lo que no es edificio (terreno, zócalo, hitos) lo suma generar.mjs.
// Terreno de la zona si generar.mjs ya lo preparó (trabajo/<id>/terreno.bin): la misma bilineal.
export function terrenoDe(loc, carpeta) {
  const fb = path.join(carpeta, 'terreno.bin');
  if (!fs.existsSync(fb) || !loc.terreno_paso_m) return null;
  const [W, H] = loc.tamano_m, paso = loc.terreno_paso_m, nx = Math.round(W / paso) + 1, ny = Math.round(H / paso) + 1;
  const b = fs.readFileSync(fb), h = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
  if (h.length !== nx * ny) return null;
  return (x, n) => {
    const cf = Math.min(Math.max(((x + W / 2) / W) * (nx - 1), 0), nx - 1), ff = Math.min(Math.max(((H / 2 - n) / H) * (ny - 1), 0), ny - 1);
    const c0 = Math.min(Math.floor(cf), nx - 2), f0 = Math.min(Math.floor(ff), ny - 2), dc = cf - c0, df = ff - f0, g = (i, j) => h[j * nx + i];
    return (g(c0, f0) * (1 - dc) + g(c0 + 1, f0) * dc) * (1 - df) + (g(c0, f0 + 1) * (1 - dc) + g(c0 + 1, f0 + 1) * dc) * df;
  };
}
// Techo como alturas() de generar.mjs: pisos × 3 m sobre el suelo del centro, y nunca a menos de un piso
// sobre el punto más alto del suelo (vértices y un punto cada 10 m de borde).
function techoSobre(anillos, pisos, altura) {
  if (!altura) return pisos * 3;
  let sMax = -Infinity, sx = 0, sn = 0;
  for (const r of anillos) for (let i = 0; i < r.length; i++) {
    const a = r[i], b = r[(i + 1) % r.length], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 10));
    for (let q = 0; q < k; q++) sMax = Math.max(sMax, altura(a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k));
  }
  for (const [x, n] of anillos[0]) { sx += x; sn += n; }
  const sc = altura(sx / anillos[0].length, sn / anillos[0].length);
  return Math.max(sc + pisos * 3, Math.max(sMax, sc) + 3);
}
export function estimarTriangulos(piezas, ladoMax, altura = null) {
  // Las mismas reglas que generar.mjs: medianeras de geometria.mjs (borde igual o tapado por un borde vecino
  // colineal), muro solo si asoma 30 cm o más sobre el techo vecino, nada que la cuantización de 16 bits deje
  // sin área, y techo con earcut sin los triángulos casi alineados. Con el terreno de generar.mjs, si ya está,
  // el techo sigue la ladera; si no, suelo plano.
  const q3 = 3 * ladoMax / 65535;
  // (exterior antihorario y huecos horarios, como leerPiezas de generar.mjs: la medianera casa bordes opuestos)
  const orientar = (rs) => rs.map((r, i) => ((i === 0) !== (area(r) > 0) ? r.slice().reverse() : r));
  const ps = piezas.map((p) => { const anillos = orientar(p.anillos); return { anillos, techoM: techoSobre(anillos, Math.max(1, +p.pisos), altura) }; });
  medianeras(ps);
  let muros = 0, techos = 0, vertices = 0;
  for (const p of ps) {
    let m = 0;
    p.anillos.forEach((r, ri) => {
      vertices += r.length;
      for (let i = 0; i < r.length; i++) {
        const a = r[i], b = r[(i + 1) % r.length];
        if (Math.hypot(b[0] - a[0], b[1] - a[1]) < q3) continue;
        const v = p.vecino[ri][i];
        if (v != null && (p.techoM <= v + 0.3 || p.techoM - v < q3)) continue;
        m += 2;
      }
    });
    const todos = [].concat(...p.anillos);
    const tris = ShapeUtils.triangulateShape(p.anillos[0].map(([x, n]) => new Vector2(x, n)), p.anillos.slice(1).map((r) => r.map(([x, n]) => new Vector2(x, n))));
    let t = 0;
    for (const [i, j, k] of tris) {
      const A = todos[i], B = todos[j], C = todos[k];
      const cr = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]);
      if (Math.abs(cr) < 0.02) continue;
      const lmax = Math.max(Math.hypot(B[0] - A[0], B[1] - A[1]), Math.hypot(C[0] - A[0], C[1] - A[1]), Math.hypot(C[0] - B[0], C[1] - B[1]));
      if (Math.abs(cr) / lmax < q3) continue;
      t++;
    }
    if (t > 0) { muros += m; techos += t; }   // generar.mjs no dibuja la pieza sin techo
  }
  return { piezas: piezas.length, vertices, muros, techos, triangulos: muros + techos };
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

const sqlVars = (v) => Object.entries(v).map(([k, x]) => `SET VARIABLE ${k} = ${lit(x)};`).join('\n');
// archivo: un .sql, o una lista de [archivo, variables de más] que corren en la misma sesión
function correrSql(archivo, vars, db, carpeta) {
  const lista = Array.isArray(archivo) ? archivo : [[archivo, {}]];
  const sql = sqlVars(vars) + `\nSET memory_limit = '8GB';\nSET threads = 8;\n` + lista.map(([a, v]) => `${sqlVars(v)}\n.read ${path.join(AQUI, a)}\n`).join('');
  archivo = lista[0][0];
  if (process.env.GENERALIZAR_PERFIL) {
    const fd = fs.openSync(path.join(carpeta, `perfil-${path.basename(archivo, '.sql')}.txt`), 'w');
    execFileSync('duckdb', ['-no-agent', ...(db ? ['-readonly', db] : [':memory:'])], { input: '.timer on\n.echo on\n' + sql, stdio: ['pipe', fd, fd] });
    fs.closeSync(fd);
  } else execFileSync('duckdb', ['-no-agent', ...(db ? ['-readonly', db] : [':memory:'])], { input: sql, encoding: 'utf8', maxBuffer: 1 << 28 });
}

// Prueba 6 del REPLAN: cada manzana (o compuesta «A+B», contada como una) entre 90 % y 120 % del área de sus
// huellas. Las que quedan fuera van aquí con su causa, para que nadie las tenga que adivinar. La causa sale de
// lo que pasó en la receta: lo quitado (quitadas.csv, por área), las piezas engrosadas al ancho mínimo, los
// puentes de las compuestas o, si nada de eso, los patios rellenos y el cierre (arriba) o el recorte por
// separación y contención (abajo).
export function manzanasFuera(carpeta, minimo) {
  const piezas = leerCsv(path.join(carpeta, 'piezas.csv')), orig = leerCsv(path.join(carpeta, 'originales.csv'));
  const quitadas = leerCsv(path.join(carpeta, 'quitadas.csv'));
  const padre = new Map(), raiz = (x) => { while (padre.get(x) !== x) { padre.set(x, padre.get(padre.get(x))); x = padre.get(x); } return x; };
  const add = (x) => { if (!padre.has(x)) padre.set(x, x); };
  for (const f of piezas) if (f.tipo !== 'afuera') { const ms = f.manzana.split('+'); ms.forEach(add); for (let i = 1; i < ms.length; i++) padre.set(raiz(ms[i]), raiz(ms[0])); }
  const grupo = (m) => padre.has(m) ? raiz(m) : m;
  const sup = (wkt) => wktAnillos(wkt).reduce((s, r, i) => s + (i ? -1 : 1) * Math.abs(area(r)), 0);
  const g = new Map(), de = (k) => { if (!g.has(k)) g.set(k, { huellas: 0, piezas: 0, engrosada: false, compuesta: false, quitado: {} }); return g.get(k); };
  for (const f of orig) if (f.dentro === 'true') de(grupo(f.manzana)).huellas += +f.area_m2;
  for (const f of piezas) if (f.tipo !== 'afuera' && f.afuera !== 'true') {
    const x = de(grupo(f.manzana.split('+')[0])); x.piezas += sup(f.wkt);
    if (f.engrosada === 'true') x.engrosada = true;
    if (f.manzana.includes('+')) x.compuesta = true;
  }
  for (const f of quitadas) { const x = de(grupo(f.manzana)); x.quitado[f.causa || 'sin causa'] = (x.quitado[f.causa || 'sin causa'] || 0) + +f.area_sin_cubrir_m2; }
  // Área por etapa (lo regularizado, lo que sale de separar y sus piezas de menos del mínimo): dice si la
  // manzana perdió en la apertura y la separación o en el mínimo al cerrar.
  for (const [archivo, campo] of [['etapa1r.csv', 'a1'], ['etapa2b.csv', 'a2']]) {
    const f0 = path.join(carpeta, archivo);
    if (!fs.existsSync(f0)) continue;
    for (const f of leerCsv(f0)) if (f.tipo !== 'afuera') {
      const x = de(grupo(f.manzana.split('+')[0])), a = sup(f.wkt);
      x[campo] = (x[campo] || 0) + a;
      if (campo === 'a2' && f.tipo === 'bloque' && a < minimo) x.chicas = (x.chicas || 0) + a;
    }
  }
  const fuera = [];
  let n = 0, bajo = 0, alto = 0;
  for (const [k, x] of g) {
    if (x.huellas < minimo) continue;
    n++;
    const razon = x.piezas / x.huellas;
    if (razon >= 0.9 && razon <= 1.2) continue;
    let causa;
    if (razon < 0.9) {
      bajo++;
      const q = Object.entries(x.quitado).sort((a, b) => b[1] - a[1])[0];
      const enSeparar = (x.a1 ?? 0) - (x.a2 ?? 0), alCerrar = (x.a2 ?? 0) - x.piezas;
      causa = q && q[1] > 0.02 * x.huellas ? `${q[0]}: se quitaron ${Math.round(q[1])} m² de huellas`
        : x.a2 != null && alCerrar >= enSeparar && (x.chicas || 0) >= 0.5 * alCerrar ? `mínimo: al cerrar se quitan ${Math.round(x.chicas)} m² en piezas de menos de 0,5 mm²`
        : x.a1 != null && enSeparar > alCerrar ? `apertura y separación: se pierden ${Math.round(enSeparar)} m² por el ancho mínimo de 0,4 mm y la rendija entre piezas`
        : 'recorte por separación y contención (rendija entre piezas y borde a 0,3 mm de las huellas)';
    } else {
      alto++;
      causa = x.engrosada ? 'engrosada: piezas llevadas al ancho mínimo de 0,2 mm' : x.compuesta ? 'compuesta: el puente entre manzanas suma área' : 'patios rellenos y cierre de 0,2 mm';
    }
    fuera.push({ grupo: k, huellas_m2: Math.round(x.huellas), piezas_m2: Math.round(x.piezas), razon: Math.round(razon * 1000) / 1000, causa });
  }
  return { grupos_con_minimo: n, en_90_120: n - fuera.length, bajo, alto, lista: fuera.sort((a, b) => a.razon - b.razon) };
}

// La receta entera de REPLAN-LOCALIDADES.md §4.2: generalizar.sql (pasos 1 a 6), regularizar.mjs (7),
// generalizar-separar.sql (8 a 13), el bisel de regularizar.mjs (14a) y generalizar-cerrar.sql (14b a 17).
// Todo queda en trabajo/<id>/: piezas.csv y originales.csv en metros locales con precisión completa,
// quitadas.csv y generalizar.json (con los triángulos estimados).
export function generalizar(loc, peldano = {}, { desde = null } = {}) {
  // desde: 'separar' o 'cerrar' rehace solo desde esa etapa (para depurar; usa lo que quedó en trabajo/<id>/)
  const etapas = ['generalizar', 'separar', 'cerrar'], i0 = desde ? etapas.indexOf(desde) : 0;
  const db = prepararCache();
  const carpeta = path.join(TRABAJO, loc.id);
  fs.mkdirSync(carpeta, { recursive: true });
  const P = parametros(loc, peldano);
  const [lon0, lat0] = loc.centro, kx = R * RAD * Math.cos(lat0 * RAD), ky = R * RAD, [W, H] = loc.tamano_m;
  const margen = 0.002;   // grados: el prefiltro por caja toma un poco de más; el recorte fino va en metros
  if (i0 === 0) for (const f of ['piezas.csv', 'originales.csv', 'quitadas.csv', 'generalizar.json', 'etapa1.csv', 'etapa1r.csv', 'etapa2.csv', 'etapa2b.csv', 'piezas.geojsonseq', 'originales.geojsonseq']) fs.rmSync(path.join(carpeta, f), { force: true });
  const t0 = performance.now(), ms = {};
  if (i0 <= 0) correrSql('generalizar.sql', {
    lon0, lat0, kx, ky, W, H, retiro: 1.5, codigo: loc.codigo, nivel: P.nivel, umbral_pisos: P.umbral_pisos, umbral_area: P.umbral_area,
    afuera_pisos: P.afuera_pisos, c: P.c, patio: P.patio, tope_patio: P.tope_patio, tol: P.tol, tol_rel: P.tol_rel, rejilla: P.rejilla,
    hitos: hitosWkt(loc), limites: limiteDe(loc), dir: carpeta, losa_max_m2: ZONAS.generalizacion.losa_max_m2, losa_manzanas: ZONAS.generalizacion.losa_manzanas.join(','), losa_manzana_m2: ZONAS.generalizacion.losa_manzana_m2,
    ...(loc.pieza ? { cortar_borde: true } : {}),
    lon_w: lon0 - W / 2 / kx - margen, lon_e: lon0 + W / 2 / kx + margen, lat_s: lat0 - H / 2 / ky - margen, lat_n: lat0 + H / 2 / ky + margen,
  }, db, carpeta);
  ms.etapa1 = performance.now() - t0;
  let t = performance.now();
  const reg = i0 <= 0 ? regularizar(carpeta, P) : (fs.existsSync(path.join(carpeta, 'generalizar.json')) ? JSON.parse(fs.readFileSync(path.join(carpeta, 'generalizar.json'), 'utf8')).resumen?.regularizacion : null);
  ms.regularizar = performance.now() - t; t = performance.now();
  if (i0 <= 1) correrSql('generalizar-separar.sql', { dir: carpeta, c: P.c, r: P.r, sep: P.sep, minimo: P.minimo, rejilla: P.rejilla, puentes: P.puentes }, null, carpeta);
  ms.etapa2 = performance.now() - t; t = performance.now();
  const bisel = biselar(carpeta, P);
  ms.bisel = performance.now() - t; t = performance.now();
  // 16b: tres pasadas de juntar (cierre de 0,95, 0,6 y 0,3 × contencion) y la elección por manzana
  const pasadas = ZONAS.generalizacion.juntar_f.map((f, i) => ['generalizar-juntar.sql', { juntar_f: f, pasada: i + 1 }]);
  correrSql([['generalizar-cerrar.sql', {}], ...pasadas, ['generalizar-salida.sql', {}]], { dir: carpeta, patio: P.patio, r: P.r, sep: P.sep, contencion: P.contencion, minimo: P.minimo, minimo_huella: P.minimo_huella, patio_tope: P.tope_patio,
    tol: P.tol, tol_rel: P.tol_rel, rejilla: P.rejilla, cierre: P.cierre, serrucho: P.serrucho, umbral_pisos: P.umbral_pisos, umbral_area: P.umbral_area }, null, carpeta);
  ms.etapa3 = performance.now() - t;
  const leerJ = (f) => JSON.parse(fs.readFileSync(path.join(carpeta, f), 'utf8').trim().split('\n')[0]);
  const e1 = leerJ('etapa1.json'), e2 = leerJ('etapa2.json'), e3 = leerJ('etapa3.json');
  const piezas = leerCsv(path.join(carpeta, 'piezas.csv')).map((f) => ({ pisos: +f.pisos, anillos: wktAnillos(f.wkt) }));
  const alturaTer = terrenoDe(loc, carpeta);
  const tri = { ...estimarTriangulos(piezas, Math.max(W, H), alturaTer), terreno: alturaTer ? 'el de generar.mjs (trabajo/<id>/terreno.bin)' : 'plano (generar.mjs aún no preparó el terreno)' };
  const res = { ...e1, regularizacion: reg, ...e2, bisel, ...e3, piezas: e3.piezas, vertices: e3.vertices,
    triangulos_estimados: { ...tri, nota: 'Solo las construcciones (reglas de generar.mjs); el terreno, el zócalo y los hitos van aparte.' } };
  const mf = manzanasFuera(carpeta, P.minimo);
  res.prueba6 = { grupos_con_minimo: mf.grupos_con_minimo, en_90_120: mf.en_90_120, fraccion: mf.en_90_120 / mf.grupos_con_minimo, bajo_90: mf.bajo, sobre_120: mf.alto };
  const total = Math.round(performance.now() - t0);
  const out = { localidad: loc.id, peldano, parametros_m: P, resumen: res, manzanas_fuera: mf.lista, ms: total, ms_etapas: Object.fromEntries(Object.entries(ms).map(([k, v]) => [k, Math.round(v)])),
    piezas: path.join(carpeta, 'piezas.csv'), originales: path.join(carpeta, 'originales.csv'), quitadas: path.join(carpeta, 'quitadas.csv') };
  fs.writeFileSync(path.join(carpeta, 'generalizar.json'), JSON.stringify(out, null, 1));
  console.log(`generalizar ${loc.id} (${P.nivel}, 1:${P.escala}, umbral ${P.umbral_pisos} pisos): ${res.piezas} piezas, ${res.vertices} vértices, ${tri.triangulos} triángulos estimados, prueba 6 ${mf.en_90_120}/${mf.grupos_con_minimo} (bajo ${mf.bajo}, alto ${mf.alto}) · ${total} ms`);
  return out;
}

// (también las que esperan: localidades_en_espera guarda las que no pasaron la puerta, con su receta, para rehacerlas)
// (y las piezas del rompecabezas, que se arman con la misma receta)
export const localidad = (id) => [...ZONAS.localidades, ...(ZONAS.localidades_en_espera || []), ...piezasDe(ZONAS)].find((l) => l.id === id);

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const pedidas = process.argv.slice(2);
  if (pedidas[0] === 'cajas') {
    // node generalizar.mjs cajas [escala]: sin escala, la más detallada que cabe; con escala, la caja a esa escala
    const r = cajas({ escala: +(pedidas[1] || 0) });
    for (const c of r) console.log(JSON.stringify(c));
  } else if (pedidas[0] === 'cajas-mitades') {
    // node generalizar.mjs cajas-mitades usaquen-norte usaquen-sur
    const ls = pedidas.slice(1).map((id) => localidad(id));
    for (const c of cajas({ mitades: ls })) console.log(JSON.stringify(c));
  } else if (pedidas[0] === 'limite') {
    for (const id of pedidas.slice(1)) { const f = limiteDe(localidad(id)); console.log(f, JSON.stringify(JSON.parse(fs.readFileSync(f, 'utf8')).features[0].properties)); }
  } else {
    for (const id of pedidas) {
      const loc = localidad(id);
      if (!loc) throw new Error('localidad sin entrada en zonas.json: ' + id);
      generalizar(loc, {}, { desde: (process.env.GENERALIZAR_DESDE || null) });
    }
  }
}
