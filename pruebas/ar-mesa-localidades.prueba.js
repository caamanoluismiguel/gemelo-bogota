'use strict';
// «Bogotwin en tu mesa», piloto de localidades (panel/ar/REPLAN-LOCALIDADES.md §5, que manda sobre
// SINTESIS-LOCALIDADES.md §5). Pruebas de forma (1 a 10, 3b) con DuckDB spatial sobre lo que deja la
// generalización en pipelines/ar-mesa/trabajo/<id>/ (piezas.csv, originales.csv y quitadas.csv, en metros
// locales con precisión completa), y de contenido y peso (11 a 18, 14b) sobre los GLB y USDZ de
// pipelines/ar-mesa/salida/. Si faltan los archivos (no van a git), lo dice y salta. Mide con su propio
// lector: no reusa el código del generador.
//
// Uso: node pruebas/ar-mesa-localidades.prueba.js [localidad ...]
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { revisar, cierre } = require('./util');

const RAIZ = path.join(__dirname, '..');
const AR = path.join(RAIZ, 'pipelines', 'ar-mesa');
const ZONAS = JSON.parse(fs.readFileSync(path.join(AR, 'zonas.json'), 'utf8'));
const G = ZONAS.generalizacion, T = ZONAS.topes_localidades;
const R = 6378137, RAD = Math.PI / 180;
const pedidas = process.argv.slice(2);
const coma = (v, d = 2) => v.toFixed(d).replace('.', ',');
const pct = (a, b) => `${coma(100 * a / Math.max(1, b))} %`;

let duckOk = true;
try { execFileSync('duckdb', ['-no-agent', '-c', 'LOAD spatial;']); } catch { duckOk = false; }
const duck = (sql) => {
  const out = execFileSync('duckdb', ['-no-agent', '-json', ':memory:'], { input: 'LOAD spatial;\nSET threads = 8;\n' + sql, encoding: 'utf8', maxBuffer: 1 << 28 });
  // una línea JSON por sentencia que devuelve filas
  return out.trim().split(/\n(?=\[)/).filter(Boolean).map((t) => JSON.parse(t));
};

// ── Lectores propios ──────────────────────────────────────────────────────
const leerSeq = (p) => fs.readFileSync(p, 'utf8').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l.replace(/^\x1e/, '')));
function leerCsv(ruta) {
  const txt = fs.readFileSync(ruta, 'utf8'), filas = []; let campo = '', fila = [], q = false;
  for (let i = 0; i < txt.length; i++) {
    const ch = txt[i];
    if (q) { if (ch === '"') { if (txt[i + 1] === '"') { campo += '"'; i++; } else q = false; } else campo += ch; }
    else if (ch === '"') q = true; else if (ch === ',') { fila.push(campo); campo = ''; }
    else if (ch === '\n') { fila.push(campo); filas.push(fila); fila = []; campo = ''; } else if (ch !== '\r') campo += ch;
  }
  if (campo || fila.length) { fila.push(campo); filas.push(fila); }
  const [cab, ...resto] = filas;
  return resto.filter((f) => f.length === cab.length).map((f) => Object.fromEntries(cab.map((c, i) => [c, f[i]])));
}
const anillos = (w) => w.slice(w.indexOf('((') + 2, w.lastIndexOf('))')).split(/\)\s*,\s*\(/).map((r) => { const p = r.split(',').map((x) => x.trim().split(/\s+/).map(Number)); p.pop(); return p; });
function angulos(anillo) {
  // ángulo (grados, de 0 a 180) en cada vértice de un anillo abierto en metros
  const n = anillo.length, out = [];
  for (let i = 0; i < n; i++) {
    const a = anillo[(i + n - 1) % n], b = anillo[i], c = anillo[(i + 1) % n];
    const ux = a[0] - b[0], uy = a[1] - b[1], vx = c[0] - b[0], vy = c[1] - b[1];
    const L = Math.hypot(ux, uy) * Math.hypot(vx, vy);
    if (L > 0) out.push(Math.acos(Math.max(-1, Math.min(1, (ux * vx + uy * vy) / L))) / RAD);
  }
  return out;
}
// Manzanas compuestas: la etiqueta «A+B» junta A y B en un solo grupo (unión de conjuntos).
function grupos(etiquetas) {
  const padre = new Map(), raiz = (x) => { while (padre.get(x) !== x) { padre.set(x, padre.get(padre.get(x))); x = padre.get(x); } return x; };
  const add = (x) => { if (!padre.has(x)) padre.set(x, x); };
  for (const e of etiquetas) { const ms = e.split('+'); ms.forEach(add); for (let i = 1; i < ms.length; i++) padre.set(raiz(ms[i]), raiz(ms[0])); }
  return (m) => padre.has(m) ? raiz(m) : m;
}

if (!duckOk) {
  console.log('SALTA  pruebas de localidades: no hay duckdb con spatial en el PATH');
  process.exit(0);
}
const procRuta = path.join(AR, 'procedencia.json');
const PROC = fs.existsSync(procRuta) ? JSON.parse(fs.readFileSync(procRuta, 'utf8')) : null;
const corteSha = new Set();

// (las de localidades_en_espera: las que ya pasan y esperan la subida, lista_para_subir, siempre; las que no
// pasaron la puerta, solo si se piden por su id)
// Las piezas del rompecabezas (panel/ar/ROMPECABEZAS.md) pasan por las mismas pruebas y los mismos umbrales. Se arman
// aquí con la regla de pipelines/ar-mesa/rompecabezas.mjs (receta común más los datos de cada pieza).
const RC = ZONAS.rompecabezas;
const piezasRc = RC ? RC.piezas.map((p) => ({ ...RC.receta, ...p, codigo: p.id, pieza: true, nombre: `Pieza ${p.numero}: ${p.lugar}`, titulo: `${RC.titulo}, pieza ${p.numero}` })) : [];
const todas = [...ZONAS.localidades, ...(ZONAS.localidades_en_espera || []).filter((l) => l.lista_para_subir || pedidas.includes(l.id)), ...piezasRc];
for (const loc of todas.filter((l) => !pedidas.length || pedidas.includes(l.id))) {
  const dir = path.join(AR, 'trabajo', loc.id);
  const fp = path.join(dir, 'piezas.csv'), fo = path.join(dir, 'originales.csv'), fq = path.join(dir, 'quitadas.csv'), fg = path.join(dir, 'generalizar.json');
  if (![fp, fo, fq, fg].every((f) => fs.existsSync(f))) { console.log(`SALTA  ${loc.id}: faltan piezas, originales o quitadas (node pipelines/ar-mesa/generalizar.mjs ${loc.id})`); continue; }
  const gen = JSON.parse(fs.readFileSync(fg, 'utf8')), P = gen.parametros_m;
  const e = loc.escala, mm = (v) => v / 1000 * e, mm2 = (v) => v * 1e-6 * e * e;

  // 1 (con los huecos), 5 y la parte de grupos de la 6 con el lector CSV
  const piezas = leerCsv(fp);
  let tri = 0, agudas = 0, vert = 0;
  for (const f of piezas) {
    const rs = anillos(f.wkt);
    if (rs[0].length <= 3) tri++;
    let aguda = false;
    for (const r of rs) { const an = angulos(r); vert += an.length; if (an.some((a) => a < 30)) aguda = true; }
    if (aguda) agudas++;
  }
  const n = piezas.length;
  revisar(`1. ${loc.id}: huellas de 3 puntos ≤ 2 %`, tri / n <= 0.02, `${tri} de ${n} (${pct(tri, n)})`);
  revisar(`1. ${loc.id}: huellas con una esquina de menos de 30° (también en los huecos) ≤ 3 %`, agudas / n <= 0.03, `${agudas} de ${n} (${pct(agudas, n)})`);
  const origenes = new Set(piezas.map((f) => f.origen));
  revisar(`5. ${loc.id}: todas las piezas salen de CONST.gpkg 10.26 (cero piezas de teselas)`, origenes.size === 1 && origenes.has('catastro-const-10.26'), [...origenes].join(', '));
  const grupo = grupos(piezas.filter((f) => f.tipo !== 'afuera').map((f) => f.manzana));
  const mapa = new Map(); for (const f of leerCsv(fo)) if (f.dentro === 'true') mapa.set(f.manzana, grupo(f.manzana));
  for (const f of piezas) if (f.tipo !== 'afuera') mapa.set(f.manzana, grupo(f.manzana.split('+')[0]));
  const fmap = path.join(dir, 'grupos-prueba.csv');
  fs.writeFileSync(fmap, 'manzana,grupo\n' + [...mapa].map(([m, g]) => `${m},${g}`).join('\n') + '\n');

  const r = mm(G.r_mm), sep = Math.max(G.sep_suelo_m, mm(G.sep_min_mm)), cierreMm = mm(G.cierre_mm), minimo = mm2(G.minimo_mm2);
  const sql = `
CREATE TEMP MACRO buf(g, d) AS ST_Buffer(g, d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
CREATE TEMP MACRO cerrar(g, d) AS buf(buf(g, d), -d);
CREATE TABLE p AS SELECT id, tipo, afuera, manzana, pisos, engrosada, ST_GeomFromText(wkt) AS g FROM read_csv('${fp}', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'});
CREATE TABLE o AS SELECT fid, manzana, pisos, dentro, area_m2, ST_GeomFromText(wkt) AS g FROM read_csv('${fo}', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'});
CREATE TABLE q AS SELECT fid, causa FROM read_csv('${fq}', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR', 'causa': 'VARCHAR'});
CREATE TABLE gm AS SELECT manzana, grupo FROM read_csv('${fmap}', types = {'manzana': 'VARCHAR', 'grupo': 'VARCHAR'});
SELECT count(*) AS n, count(*) FILTER (NOT ST_IsValid(g)) AS invalidas, count(*) FILTER (ST_GeometryType(g) <> 'POLYGON') AS no_poligono FROM p;
SELECT count(*) FILTER (ST_IsEmpty(buf(g, -${r}))) AS vacias FROM p;
WITH a AS (SELECT id, g, buf(buf(g, -${r}), ${r}) AS ab FROM p),
     b AS (SELECT id, ST_Area(g) AS area, ST_Area(ST_Intersection(g, ab)) AS queda,
                  coalesce(list_max(list_transform(ST_Dump(ST_Difference(g, ab)), lambda x: ST_Area(x.geom))), 0) AS parte_max FROM a)
SELECT count(*) FILTER (queda / area < 0.97) AS bajo_97, count(*) FILTER (parte_max > ${mm2(0.5)}) AS parte_grande,
       min(queda / area) AS peor_fraccion, max(parte_max) AS peor_parte FROM b;
WITH a AS (SELECT id, g, cerrar(g, ${cierreMm}) AS cg FROM p),
     b AS (SELECT id, ST_Area(g) AS area, ST_Area(cg) - ST_Area(g) AS agrega,
                  coalesce(list_max(list_transform(ST_Dump(ST_Difference(cg, g)), lambda x: ST_Area(x.geom))), 0) AS parte_max FROM a)
SELECT count(*) FILTER (agrega / area > 0.03) AS sobre_3, count(*) FILTER (parte_max > ${mm2(0.5)}) AS parte_grande,
       max(agrega / area) AS peor_fraccion, max(parte_max) AS peor_parte FROM b;
-- Los candidatos salen de un join espacial con ST_Intersects solo (si el resto va en la misma condición,
-- DuckDB cae a un bucle anidado); el filtro exacto va después, sobre esa tabla.
CREATE TABLE pb AS SELECT id, ST_Buffer(g, ${sep * 1.1}) AS bg FROM p;
CREATE TABLE cand AS SELECT a.id AS ia, b.id AS ib FROM pb a JOIN p b ON ST_Intersects(a.bg, b.g);
SELECT count(*) AS pares_cerca, min(ST_Distance(a.g, b.g)) AS dist_min FROM cand c JOIN p a ON a.id = c.ia JOIN p b ON b.id = c.ib
  WHERE a.id < b.id AND ST_DWithin(a.g, b.g, ${sep * 0.999}) AND NOT ST_Intersects(a.g, b.g);
CREATE TABLE toca AS SELECT a.id AS ia, b.id AS ib FROM p a JOIN p b ON ST_Intersects(a.g, b.g);
SELECT count(*) AS pares_solapados FROM toca c JOIN p a ON a.id = c.ia JOIN p b ON b.id = c.ib WHERE a.id < b.id AND ST_Area(ST_Intersection(a.g, b.g)) > ${mm2(0.001)};
-- 6: por grupo (una manzana, o una compuesta A+B contada como una)
CREATE TABLE pm AS SELECT gm.grupo, sum(ST_Area(p.g)) AS a FROM p JOIN gm ON gm.manzana = p.manzana WHERE NOT p.afuera GROUP BY ALL;
CREATE TABLE om AS SELECT gm.grupo, sum(o.area_m2) AS a FROM o JOIN gm ON gm.manzana = o.manzana WHERE o.dentro GROUP BY ALL;
CREATE TABLE r6 AS SELECT om.grupo, om.a AS huellas, coalesce(pm.a, 0) AS piezas, coalesce(pm.a, 0) / om.a AS razon FROM om LEFT JOIN pm USING (grupo);
SELECT count(*) AS grupos, count(*) FILTER (huellas >= ${minimo}) AS con_minimo,
       count(*) FILTER (huellas >= ${minimo} AND razon BETWEEN 0.9 AND 1.2) AS en_90_120,
       count(*) FILTER (huellas >= ${minimo} AND razon BETWEEN 0.75 AND 1.35) AS en_75_135,
       count(*) FILTER (piezas = 0) AS sin_pieza, count(*) FILTER (piezas = 0 AND huellas < ${minimo}) AS sin_pieza_bajo_minimo,
       sum(piezas) / sum(huellas) AS total, min(razon) FILTER (huellas >= ${minimo}) AS peor_bajo, max(razon) AS peor_alto FROM r6;
SELECT list(grupo ORDER BY grupo) AS fuera FROM r6 WHERE huellas >= ${minimo} AND NOT razon BETWEEN 0.9 AND 1.2;
-- Vértices a más de d de toda geometría de t: candidatos por join espacial con un círculo de 1,1 d, y la
-- distancia exacta después.
CREATE TEMP MACRO cerca_de(vs, t, d) AS TABLE
  WITH x AS (SELECT row_number() OVER () AS k, * EXCLUDE (v), v, ST_Buffer(v, d * 1.1) AS c FROM query_table(vs)),
       cand AS MATERIALIZED (SELECT x.k, x.v, y.g FROM x JOIN query_table(t) y ON ST_Intersects(x.c, y.g)),
       cerca AS (SELECT DISTINCT k FROM cand WHERE ST_DWithin(g, v, d))
  SELECT * EXCLUDE (c) FROM x WHERE k NOT IN (SELECT k FROM cerca);
CREATE TABLE vb AS SELECT p.id, unnest(ST_Dump(ST_Points(p.g))).geom AS v FROM p WHERE tipo = 'bloque' AND NOT engrosada;
SELECT (SELECT count(*) FROM vb) AS vertices, count(*) AS lejos FROM cerca_de('vb', 'o', ${mm(0.3)});
CREATE TABLE vo AS SELECT o.fid, unnest(ST_Dump(ST_Points(o.g))).geom AS v FROM o WHERE dentro AND area_m2 >= ${mm2(1)};
CREATE TABLE lejos_o AS SELECT * FROM cerca_de('vo', 'p', ${mm(0.3)});
SELECT (SELECT count(*) FROM vo) AS vertices, count(*) AS lejos, count(*) FILTER (fid NOT IN (SELECT fid FROM q WHERE coalesce(causa, '') <> '')) AS sin_registro FROM lejos_o;
SELECT count(*) AS altas_en_bloque FROM o JOIN p ON p.tipo = 'bloque' AND ST_Contains(p.g, ST_PointOnSurface(o.g))
  WHERE o.dentro AND (o.pisos >= ${P.umbral_pisos} OR o.area_m2 >= ${P.umbral_area});
SELECT count(*) AS bloques, count(*) FILTER (NOT EXISTS (SELECT 1 FROM o WHERE list_contains(string_split(p.manzana, '+'), o.manzana) AND o.pisos = p.pisos)) AS altura_inexistente FROM p WHERE tipo = 'bloque';
`;
  const t0 = Date.now();
  const [[b1], [b2], [b3], [b3b], [b4], [b4b], [b6], [b6f], [b7a], [b7b], [b8a], [b8b]] = duck(sql);
  const ms = Date.now() - t0;
  revisar(`1. ${loc.id}: cero huellas inválidas (todas polígonos simples válidos)`, b1.invalidas === 0 && b1.no_poligono === 0, `${b1.invalidas} inválidas, ${b1.no_poligono} no polígono, de ${b1.n}`);
  revisar(`2. ${loc.id}: ancho mínimo, cada pieza erosionada 0,2 mm de mesa no queda vacía`, b2.vacias === 0, `${b2.vacias} vacías`);
  revisar(`3. ${loc.id}: sin apéndices, la apertura de 0,2 mm conserva el 97 % o más de cada pieza y ninguna parte perdida pasa de 0,5 mm²`, b3.bajo_97 === 0 && b3.parte_grande === 0,
    `${b3.bajo_97} bajo 97 %, ${b3.parte_grande} con parte grande; peor ${coma(100 * b3.peor_fraccion)} %, parte máx ${coma(b3.peor_parte / mm2(1), 3)} mm²`);
  revisar(`3b. ${loc.id}: sin ranuras ni cuñas hacia adentro, el cierre de 0,2 mm agrega 3 % o menos a cada pieza y ninguna parte agregada pasa de 0,5 mm²`, b3b.sobre_3 === 0 && b3b.parte_grande === 0,
    `${b3b.sobre_3} sobre 3 %, ${b3b.parte_grande} con parte grande; peor ${coma(100 * b3b.peor_fraccion)} %, parte máx ${coma(b3b.peor_parte / mm2(1), 3)} mm²`);
  revisar(`4. ${loc.id}: dos piezas que no se tocan quedan a la rendija o más (max(${G.sep_suelo_m} m, ${coma(G.sep_min_mm)} mm) = ${coma(sep)} m)`, b4.pares_cerca === 0, `${b4.pares_cerca} pares${b4.dist_min != null ? `, mínimo ${coma(b4.dist_min / mm(1), 3)} mm` : ''}`);
  revisar(`4. ${loc.id}: ninguna pieza se monta sobre otra`, b4b.pares_solapados === 0, `${b4b.pares_solapados} pares`);
  // 6 (REPLAN §5.2): ≥ 97 % de las manzanas con huellas de al menos el mínimo entre 90 y 120 %, y ≥ 99,5 %
  // entre 75 y 135 %; las de menos huella que el mínimo solo cuentan en el total; cada una de las de afuera
  // queda en generalizar.json con su causa.
  const f90 = b6.en_90_120 / Math.max(1, b6.con_minimo), f75 = b6.en_75_135 / Math.max(1, b6.con_minimo);
  revisar(`6. ${loc.id}: ≥ 97 % de las manzanas (con huellas de al menos el mínimo) entre 90 % y 120 % del área de sus huellas`, f90 >= 0.97,
    `${b6.en_90_120} de ${b6.con_minimo} (${coma(100 * f90)} %); ${b6.grupos} grupos, ${b6.sin_pieza} sin pieza (${b6.sin_pieza_bajo_minimo} con menos huella que el mínimo)`);
  revisar(`6. ${loc.id}: ≥ 99,5 % de las manzanas entre 75 % y 135 %`, f75 >= 0.995, `${b6.en_75_135} de ${b6.con_minimo} (${coma(100 * f75)} %); peor ${coma(100 * b6.peor_bajo, 1)} % y ${coma(100 * b6.peor_alto, 1)} %`);
  revisar(`6. ${loc.id}: la localidad entera entre 97 % y 110 % del área de las huellas`, b6.total >= 0.97 && b6.total <= 1.10, `${coma(100 * b6.total)} %`);
  const registradas = new Map((gen.manzanas_fuera || []).map((m) => [m.grupo, m.causa]));
  const sinCausa = (b6f.fuera || []).filter((m) => !registradas.get(m));
  revisar(`6. ${loc.id}: cada manzana fuera de 90 a 120 % queda en generalizar.json con su causa`, sinCausa.length === 0, `${(b6f.fuera || []).length} fuera, ${sinCausa.length} sin causa${sinCausa.length ? ': ' + sinCausa.slice(0, 5).join(', ') : ''}`);
  revisar(`7. ${loc.id}: ningún vértice de un bloque a más de 0,3 mm de las huellas originales (salvo las piezas engrosadas)`, b7a.lejos === 0, `${b7a.lejos} de ${b7a.vertices}`);
  // 7 al revés (REPLAN §5.3): cada vértice lejano es de una huella de quitadas.csv con su causa, y lo quitado
  // es el 1 % o menos de la huella de la localidad.
  const qa = gen.resumen.area_quitada_m2 / gen.resumen.area_huellas_m2;
  revisar(`7. ${loc.id}: cada vértice de una huella (de 1 mm² o más) a más de 0,3 mm de las piezas es de una huella de quitadas.csv con su causa`, b7b.sin_registro === 0,
    `${b7b.lejos} de ${b7b.vertices} lejos (${pct(b7b.lejos, b7b.vertices)}), ${b7b.sin_registro} sin registro`);
  revisar(`7. ${loc.id}: el área quitada es el 1 % o menos de la huella de la localidad`, qa <= 0.01, `${coma(100 * qa)} % (${Math.round(gen.resumen.area_quitada_m2)} de ${Math.round(gen.resumen.area_huellas_m2)} m²)`);
  revisar(`8. ${loc.id}: ninguna construcción del umbral (${P.umbral_pisos} pisos o ${P.umbral_area} m²) queda dentro de un bloque`, b8a.altas_en_bloque === 0, `${b8a.altas_en_bloque}`);
  revisar(`8. ${loc.id}: la altura de cada bloque existe en su manzana`, b8b.altura_inexistente === 0, `${b8b.altura_inexistente} de ${b8b.bloques}`);
  console.log(`       ${loc.id}: ${n} piezas, ${vert} vértices, pruebas de forma en ${ms} ms`);

  // ── 19. Mitades (Usaquén y Suba en dos maquetas): los límites de las dos mitades se parten el de la SDP sin
  // huecos ni montes (con DuckDB sobre los archivos, no con el código que los hizo).
  if (loc.recorte) {
    const otra = todas.concat(ZONAS.localidades_en_espera || []).find((x) => x.localidad === loc.localidad && x.id !== loc.id);
    const fl = path.join(dir, 'limite.geojson'), fo2 = otra && path.join(AR, 'trabajo', otra.id, 'limite.geojson');
    if (!otra || !fs.existsSync(fl) || !fs.existsSync(fo2)) revisar(`19. ${loc.id}: están los límites de las dos mitades`, false, fl);
    else {
      const ruta = process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida');
      const [[m]] = duck(`SET geometry_always_xy = true;
CREATE TEMP MACRO am(g) AS ST_Affine(g, ${R * RAD * Math.cos(4.7 * RAD)}, 0, 0, ${R * RAD}, 0, 0);
WITH a AS (SELECT am(geom) AS g FROM ST_Read('${fl}')), b AS (SELECT am(geom) AS g FROM ST_Read('${fo2}')),
     l AS (SELECT am(geom) AS g FROM ST_Read('${path.join(ruta, 'trabajo', 'limites', 'localidades.geojsonseq')}') WHERE codigo = '${loc.codigo}')
SELECT ST_Area(l.g) AS loc, ST_Area(ST_Union(a.g, b.g)) AS union_, ST_Area(ST_Intersection(a.g, b.g)) AS solape, ST_Area(ST_SymDifference(l.g, ST_Union(a.g, b.g))) AS dif FROM a, b, l;`);
      revisar(`19. ${loc.id}: con ${otra.id} se parten la localidad sin huecos ni montes (diferencia y solape ≤ 0,01 % del área)`, m.dif / m.loc <= 1e-4 && m.solape / m.loc <= 1e-4,
        `diferencia ${coma(100 * m.dif / m.loc, 4)} %, solape ${coma(100 * m.solape / m.loc, 4)} %`);
    }
  }

  // ── 10. La Candelaria contra el Centro: CONST.gpkg y z16 leen lo mismo ──
  if (loc.id === 'la-candelaria') {
    const centro = ZONAS.zonas.find((z) => z.id === 'centro');
    const pm = path.join(AR, 'entrada', 'catastro-pisos-bogota.pmtiles');
    if (!fs.existsSync(pm)) console.log('SALTA  10. falta catastro-pisos-bogota.pmtiles para leer el Centro en z16');
    else revisar(...prueba10(loc, centro, pm, fo));
  }

  // ── 11 a 18 y 14b: contenido y peso (con el modelo generado) ──
  contenido(loc, PROC, gen);
  const pz = PROC?.zonas?.find((z) => z.zona === loc.id);
  if (pz?.corte) corteSha.add(pz.corte.gpkg.sha256);
}
if (corteSha.size) revisar('17. el mismo corte en todas: un solo sha256 de CONST.gpkg en procedencia.json', corteSha.size === 1, [...corteSha].map((s) => s.slice(0, 12)).join(', '));

// Recorte de un anillo de tesela al cuadro [0, ext]² (Sutherland y Hodgman). Cada construcción que cruza el
// borde de una tesela llega con su pedazo de margen en las dos: sin recortar, el área se suma dos veces
// (REPLAN §1.2, prueba 10; panel/ar/medidas/replan/z16check.cjs).
function recortarTesela(r, ext) {
  const lados = [[(p) => p[0] >= 0, (p, q) => { const t = (0 - p[0]) / (q[0] - p[0]); return [0, p[1] + t * (q[1] - p[1])]; }],
    [(p) => p[0] <= ext, (p, q) => { const t = (ext - p[0]) / (q[0] - p[0]); return [ext, p[1] + t * (q[1] - p[1])]; }],
    [(p) => p[1] >= 0, (p, q) => { const t = (0 - p[1]) / (q[1] - p[1]); return [p[0] + t * (q[0] - p[0]), 0]; }],
    [(p) => p[1] <= ext, (p, q) => { const t = (ext - p[1]) / (q[1] - p[1]); return [p[0] + t * (q[0] - p[0]), ext]; }]];
  let out = r;
  for (const [dentro, cruce] of lados) {
    const inp = out; out = [];
    for (let i = 0; i < inp.length; i++) {
      const p = inp[i], q = inp[(i + 1) % inp.length];
      if (dentro(q)) { if (!dentro(p)) out.push(cruce(p, q)); out.push(q); } else if (dentro(p)) out.push(cruce(p, q));
    }
    if (!out.length) break;
  }
  return out;
}

// La Candelaria contra el Centro (§5.1 n.º 10): en la parte que comparten, dentro de La Candelaria, las
// construcciones de CONST.gpkg (originales, con el mínimo de 1 mm² a 1:5000 = 25 m²) y las de z16 (las
// del Centro, con su mismo mínimo) coinciden en número ± 2 % y en área ± 1 %. Cada anillo de z16 se recorta
// al cuadro de su tesela antes de sumar.
function prueba10(loc, centro, pmRuta, fo) {
  const { abrir } = require('./pmtiles-leer.js');
  const { objetosConId } = require('../pipelines/hitos/catastro-ids.js');
  const [lon0, lat0] = loc.centro, kx = R * RAD * Math.cos(lat0 * RAD), ky = R * RAD;
  const cajaDe = (z) => { const [cl, ca] = z.centro, c = R * RAD * Math.cos(ca * RAD); return [cl - z.tamano_m[0] / 2 / c, ca - z.tamano_m[1] / 2 / ky, cl + z.tamano_m[0] / 2 / c, ca + z.tamano_m[1] / 2 / ky]; };
  const a = cajaDe(loc), b = cajaDe(centro);
  const comun = [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
  const areaCaja = (c) => (c[2] - c[0]) * (c[3] - c[1]);
  const fraccion = areaCaja(comun) / areaCaja(a);
  // polígono de la localidad (límite de la SDP) para quedarse con lo de adentro
  const limites = leerSeq(path.join(process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida'), 'trabajo', 'limites', 'localidades.geojsonseq'));
  const f = limites.find((x) => x.properties.codigo === loc.codigo);
  const polis = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates;
  const dentroLoc = (lon, lat) => polis.some((p) => { let d = false; for (const r of p) for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) d = !d; } return d; });
  const enComun = (lon, lat) => lon >= comun[0] && lon <= comun[2] && lat >= comun[1] && lat <= comun[3] && dentroLoc(lon, lat);
  // Las construcciones bajo un hito (su punto dentro del contorno) no están en originales.csv: la receta las
  // cambia por el modelo del hito. En z16 se dejan por fuera con la misma regla, porque esta prueba compara
  // los dos lectores y no la receta.
  const catalogo = JSON.parse(fs.readFileSync(path.join(RAIZ, 'site', 'hitos', 'catalogo.json'), 'utf8'));
  const hitos = (loc.hitos || []).map((id) => { const h = catalogo.hitos.find((x) => x.id === id), c = Math.cos(h.lat * RAD); return h.contorno.map(([e, n]) => [h.lon + e / (R * RAD * c), h.lat + n / (R * RAD)]); });
  const enPoli = (lon, lat, r) => { let d = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) d = !d; } return d; };
  const bajoHito = (lon, lat) => hitos.some((r) => enPoli(lon, lat, r));
  const minimo = 1e-6 * 5000 * 5000;   // 1 mm² a 1:5000
  // CONST: originales de La Candelaria (en metros locales; punto aproximado por el promedio de los vértices)
  let nC = 0, aC = 0;
  for (const g of leerCsv(fo)) {
    const anillo = anillos(g.wkt)[0]; let sx = 0, sy = 0; for (const [x, y] of anillo) { sx += x; sy += y; }
    const lon = lon0 + sx / anillo.length / kx, lat = lat0 + sy / anillo.length / ky;
    if (g.dentro !== 'true' || +g.area_m2 < minimo || !enComun(lon, lat)) continue;
    nC++; aC += +g.area_m2;
  }
  // z16: las del Centro, juntando por id las partidas por el borde de tesela, cada anillo recortado a su tesela
  const pm = abrir(pmRuta);
  const zz = 16, n2 = 2 ** zz, txy = (lon, lat) => [(lon + 180) / 360 * n2, (1 - Math.log(Math.tan(lat * RAD) + 1 / Math.cos(lat * RAD)) / Math.PI) / 2 * n2];
  const [x0, y0] = txy(comun[0], comun[3]), [x1, y1] = txy(comun[2], comun[1]);
  const porId = new Map();
  for (let x = Math.floor(x0); x <= Math.floor(x1); x++) for (let y = Math.floor(y0); y <= Math.floor(y1); y++) {
    const t = pm.tesela(zz, x, y); if (!t) continue;
    for (const o of objetosConId(t, 'construcciones')) {
      if (!o.anillos.length) continue;
      const ext = o.ext;
      const ll = ([u, v]) => [(x + u / ext) / n2 * 360 - 180, Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + v / ext) / n2))) / RAD];
      let area = 0, sx = 0, sy = 0, k = 0;
      for (const an0 of o.anillos) {
        const an = recortarTesela(an0, ext);
        if (an.length < 3) continue;
        const m = an.map(ll).map(([lon, lat]) => [(lon - lon0) * kx, (lat - lat0) * ky]);
        let s = 0; for (let i = 0; i < m.length; i++) { const p = m[i], q = m[(i + 1) % m.length]; s += p[0] * q[1] - q[0] * p[1]; }
        area += -s / 2;   // en teselas el exterior va en sentido del reloj con y hacia abajo
        if (s < 0) for (const [lon, lat] of an.map(ll)) { sx += lon; sy += lat; k++; }
      }
      const q = porId.get(o.id) || { area: 0, sx: 0, sy: 0, k: 0 };
      q.area += area; q.sx += sx; q.sy += sy; q.k += k; porId.set(o.id, q);
    }
  }
  pm.cerrar();
  let nZ = 0, aZ = 0;
  for (const q of porId.values()) { if (!q.k || q.area < minimo || !enComun(q.sx / q.k, q.sy / q.k) || bajoHito(q.sx / q.k, q.sy / q.k)) continue; nZ++; aZ += q.area; }
  const dn = Math.abs(nC - nZ) / Math.max(1, nZ), da = Math.abs(aC - aZ) / Math.max(1, aZ);
  return [`10. la-candelaria contra el Centro: en lo que comparten (${(100 * fraccion).toFixed(0)} % de la caja, dentro de la localidad) CONST.gpkg y z16 (cada anillo recortado a su tesela) coinciden en número ± 2 % y en área ± 1 % (sin lo que tapan los hitos)`,
    dn <= 0.02 && da <= 0.01, `CONST ${nC} y z16 ${nZ} construcciones (${coma(100 * dn)} %); área ${Math.round(aC)} y ${Math.round(aZ)} m² (${coma(100 * da)} %)`];
}

// ── 11 a 18 ───────────────────────────────────────────────────────────────
function contenido(loc, PROC, gen) {
  const SALIDA = path.join(AR, 'salida');
  const glb = path.join(SALIDA, `${loc.id}.glb`);
  const pz = PROC?.zonas?.find((z) => z.zona === loc.id);
  if (!fs.existsSync(glb) || !pz) { console.log(`SALTA  11 a 18 de ${loc.id}: falta el modelo (node pipelines/ar-mesa/generar.mjs ${loc.id})`); return; }
  const { leerGlb, cajaDe, entradasZip, ladoJpeg } = require('./ar-mesa-glb.js');
  const g = leerGlb(glb), s = 1 / loc.escala;
  // 11. escala
  const ct = cajaDe(g.mallas.terreno.P), ancho = ct.mx[0] - ct.mn[0], fondo = ct.mx[2] - ct.mn[2];
  const largo = Math.max(ancho, fondo), esperado = Math.max(...loc.base_cm) / 100;
  revisar(`11. ${loc.id}: el lado largo de la base mide ${esperado.toFixed(2).replace('.', ',')} m ± 1 mm`, Math.abs(largo - esperado) <= 0.001, `${(largo * 100).toFixed(2).replace('.', ',')} cm`);
  const alta = g.escena.mas_alta;
  if (alta) {
    const M = g.mallas[alta.techo.malla]; const ys = []; for (let q = 3 * alta.techo.tri_desde; q < 3 * (alta.techo.tri_desde + alta.techo.tri_n); q++) ys.push(M.P[3 * M.I[q] + 1]);
    const W = g.mallas[alta.muro.malla]; const yb = []; for (let q = 3 * alta.muro.tri_desde; q < 3 * (alta.muro.tri_desde + alta.muro.tri_n); q++) yb.push(W.P[3 * W.I[q] + 1]);
    const techo = Math.max(...ys), suelo = Math.min(...yb) + g.escena.falda_m * s;
    const esp = Math.max(alta.suelo_centro_sobre_min_m + alta.pisos * 3, alta.suelo_max_sobre_min_m + 3) * s;
    revisar(`11. ${loc.id}: la construcción más alta (${alta.pisos} pisos) mide pisos × 3 m / ${loc.escala} ± 0,1 mm`, Math.abs(techo - suelo - esp) * 1000 <= 0.1, `${((techo - suelo) * 1000).toFixed(3).replace('.', ',')} mm, esperado ${(esp * 1000).toFixed(3).replace('.', ',')} mm`);
  } else revisar(`11. ${loc.id}: el GLB dice cuál es la construcción más alta`, false);
  // 12. hitos
  for (const id of loc.hitos) revisar(`12. ${loc.id}: el hito ${id} está y su caja de Catastro no`, !!g.mallas['hito-' + id] && pz.construcciones.cajas_de_hitos_quitadas > 0 && pz.construcciones.piezas_en_hitos === 0,
    `${pz.construcciones.cajas_de_hitos_quitadas} construcciones quitadas por la huella, ${pz.construcciones.piezas_en_hitos} piezas dentro`);
  // 13. afuera
  const afuera = Object.entries(g.mallas).filter(([k]) => k.endsWith('-afuera'));
  const grisAfuera = afuera.every(([, m]) => { const c = m.material.pbrMetallicRoughness?.baseColorFactor || [0, 0, 0]; return Math.abs(c[0] - c[1]) < 0.02 && Math.abs(c[1] - c[2]) < 0.03; });
  if (loc.pieza) {
    // (la pieza no tiene afuera: su límite es su rectángulo; el velo y el límite de localidad no van)
    revisar(`13. ${loc.id}: pieza sin afuera, cero torres grises y sin velo ni límite en la textura`, pz.construcciones.afuera === 0 && afuera.every(([, m]) => !m.I.length) && pz.orto.velo == null,
      `${pz.construcciones.afuera} torres de afuera, velo ${pz.orto.velo}`);
  } else {
  revisar(`13. ${loc.id}: afuera solo torres de 10 pisos o más, en material gris`, pz.construcciones.afuera_pisos_min >= 10 && grisAfuera, `${pz.construcciones.afuera} torres, la más baja de ${pz.construcciones.afuera_pisos_min} pisos`);
  revisar(`13. ${loc.id}: el velo de afuera y el límite van en la textura`, pz.orto.velo === ZONAS.generalizacion.velo_afuera && pz.orto.limite_px > 0 && pz.orto.fuera_del_distrito != null,
    `velo ${pz.orto.velo}, límite ${pz.orto.limite_px} px, fuera del Distrito ${pz.orto.fuera_del_distrito}`);
  }
  // 14. peso
  const tri = Object.values(g.mallas).reduce((a, m) => a + m.I.length / 3, 0);
  revisar(`14. ${loc.id}: GLB ≤ 6 MB`, g.bytes <= T.glb_bytes, `${(g.bytes / 1e6).toFixed(2).replace('.', ',')} MB`);
  revisar(`14. ${loc.id}: ≤ ${T.triangulos / 1000} mil triángulos (meta ${T.triangulos_meta / 1000} mil)`, tri <= T.triangulos, `${tri.toLocaleString('es-CO')}${tri <= T.triangulos_meta ? ', dentro de la meta' : ', pasa la meta'}`);
  // 14b (REPLAN §5.1): los triángulos que estima generalizar.json y los que mide generar.mjs (solo las
  // construcciones) difieren 5 % o menos.
  const est = gen?.resumen?.triangulos_estimados?.triangulos, med = pz.construcciones?.triangulos_construcciones;
  revisar(`14b. ${loc.id}: los triángulos estimados por generalizar.json y los medidos por generar.mjs difieren 5 % o menos`, est > 0 && med > 0 && Math.abs(est - med) / med <= 0.05,
    `estimados ${est?.toLocaleString('es-CO')}, medidos ${med?.toLocaleString('es-CO')} (${med ? coma(100 * (est - med) / med) : '?'} %)`);
  const img = g.imagenes[0];
  revisar(`14. ${loc.id}: la textura del GLB es WebP (EXT_texture_webp) de 4096 px o menos`, img && img.mimeType === 'image/webp' && (g.json.extensionsUsed || []).includes('EXT_texture_webp') && pz.glb.textura.px[0] <= T.textura_glb_lado && pz.glb.textura.px[1] <= T.textura_glb_lado, img && `${img.mimeType}, ${pz.glb.textura.px.join(' × ')} px`);
  let maxU = 0, usdOk = true, texOk = true;
  const moms = loc.pieza ? [RC.momento] : ZONAS.momentos_localidades;
  for (const m of moms) {
    const f = path.join(SALIDA, `${loc.id}-${m}.usdz`);
    if (!fs.existsSync(f)) { usdOk = false; continue; }
    const b = fs.readFileSync(f); maxU = Math.max(maxU, b.length);
    const en = entradasZip(b), tex = en.find((x) => /\.jpe?g$/.test(x.nombre));
    if (b.length > T.usdz_bytes || !/\.usdc$/.test(en[0]?.nombre || '') || en.some((x) => x.metodo !== 0)) usdOk = false;
    const lado = tex && ladoJpeg(tex.datos);
    if (!(lado > 0 && lado <= T.textura_usdz_lado)) texOk = false;
  }
  revisar(`14. ${loc.id}: ${loc.pieza ? 'un USDZ (el momento común)' : 'cuatro USDZ'} ≤ 8 MB, binarios y sin comprimir`, usdOk, `máx ${(maxU / 1e6).toFixed(2).replace('.', ',')} MB`);
  revisar(`14. ${loc.id}: la textura de cada USDZ es JPEG de 2048 px o menos`, texOk);
  // 15 va en ar-mesa-usd.sh. 16. licencias
  const fuentes = Object.values(g.mallas).map((m) => m.extras.nodo?.fuente || m.extras.malla?.fuente || '');
  revisar(`16. ${loc.id}: cero OSM, TransMilenio o fuentes SA en el GLB`, fuentes.every((f) => f && !/osm|openstreetmap|odbl|transmilenio|by-sa/i.test(f)) && !/openstreetmap|odbl|transmilenio|by-sa/i.test(JSON.stringify(g.json.asset)));
  const rot = pz.rotulo_vivo + ' ' + pz.usdz.map((u) => u.rotulo).join(' ');
  revisar(`16. ${loc.id}: créditos y corte en la franja y en los extras del GLB`, /Catastro Bogotá \(UAECD\)/.test(rot) && /IDECA/.test(rot) && /CC BY 4\.0/.test(rot) && /corte de octubre de 2026/.test(g.json.asset.extras?.creditos || '') && g.escena.corte === '10.26');
  // 17. el mismo corte
  revisar(`17. ${loc.id}: la franja dice «corte de octubre de 2026» en el GLB y en los ${moms.length} USDZ`, /corte de octubre de 2026/.test(pz.rotulo_vivo) && pz.usdz.length === moms.length && pz.usdz.every((u) => /corte de octubre de 2026/.test(u.rotulo)));
  // 18. textos
  const textos = [loc.titulo, loc.bajada, loc.nombre, pz.rotulo_vivo, ...pz.usdz.map((u) => u.rotulo)];
  revisar(`18. ${loc.id}: textos sin rayas, sin voseo, con coma decimal y nombre con tilde`, textos.every((t) => !/[—–]/.test(t) && !/(?<!\p{L})(tenés|podés|querés|mirá|poné|tocá|vos)(?!\p{L})/iu.test(t) && !/\b\d+\.\d+\s?(cm|mm|m|km|%)\b/.test(t))
    && (loc.pieza ? loc.nombre === `Pieza ${loc.numero}: ${loc.lugar}`
      : JSON.parse(fs.readFileSync(path.join(AR, 'nombres.json'), 'utf8')).localidades.find((x) => x.id === (loc.localidad || loc.id)).nombre + (loc.mitad ? ' ' + loc.mitad : '') === loc.nombre));
  // 9. heredadas de las pruebas G, sobre el GLB tal como llega al teléfono
  const Gm = require('../pipelines/ar-mesa/geometria.mjs');
  const muros = Object.entries(g.mallas).filter(([k]) => k.startsWith('muros'));
  const mu = muros.map(([, m]) => Gm.revisarTriangulos(m.P, m.I, { verticales: true, tolVertical: 0.02 })).reduce((a, r) => ({ n: a.n + r.n, nv: a.nv + r.noVerticales, a0: a.a0 + r.area0 }), { n: 0, nv: 0, a0: 0 });
  revisar(`9. ${loc.id}: cero muros inclinados y cero triángulos sin área en el GLB`, mu.nv === 0 && mu.a0 === 0, `${mu.nv} inclinados, ${mu.a0} sin área de ${mu.n}`);
  const te = Object.entries(g.mallas).filter(([k]) => k.startsWith('techo')).map(([, m]) => Gm.revisarTriangulos(m.P, m.I, { horizontales: true, tolVertical: 0.02 })).reduce((a, r) => ({ n: a.n + r.n, nh: a.nh + r.noHorizontales, a0: a.a0 + r.area0 }), { n: 0, nh: 0, a0: 0 });
  revisar(`9. ${loc.id}: techos planos y sin triángulos sin área`, te.nh === 0 && te.a0 === 0, `${te.nh} no planos, ${te.a0} sin área de ${te.n}`);
  const rv = pz.construcciones.revision;
  revisar(`9. ${loc.id}: ningún techo a menos de un piso del terreno`, rv.techo_a_menos_de_un_piso_del_terreno === 0, `holgura mínima ${rv.holgura_min_m} m`);
  revisar(`5. ${loc.id}: el generador no pidió ni una tesela de construcciones`, pz.construcciones.peticiones_teselas_construcciones === 0, `${pz.construcciones.peticiones_teselas_construcciones}`);
}

cierre('AR en la mesa (localidades: forma, contenido y peso)');
