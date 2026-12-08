-- Generalización de una localidad, segunda etapa: pasos 8 a 13 de panel/ar/REPLAN-LOCALIDADES.md §4.2
-- (prioridad, apertura o engrosado, rendijas dentro de la manzana, separación entre manzanas con manzana
-- compuesta, reparación y rondas, y reponer lo que quita la apertura). Lee dir/etapa1r.csv (lo deja
-- regularizar.mjs) y escribe dir/etapa2.csv en metros locales con precisión completa. Toda superposición va
-- sobre la rejilla de 1 mm. Es panel/ar/medidas/replan/etapa2b.sql (lo que midió el crítico) con los pasos
-- 11 y 13, que el crítico especificó y no corrió.
-- Variables (SET VARIABLE): dir c r sep minimo rejilla puentes
LOAD spatial;
SET preserve_insertion_order = true;
CREATE OR REPLACE TEMP MACRO buf(g, d) AS ST_Buffer(g, d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
CREATE OR REPLACE TEMP MACRO rp(g) AS ST_ReducePrecision(ST_MakeValid(g), getvariable('rejilla'));
CREATE OR REPLACE TEMP MACRO poligonos(g) AS list_transform(ST_Dump(ST_CollectionExtract(ST_MakeValid(g), 3)), lambda x: x.geom);
CREATE OR REPLACE TEMP MACRO abrir(g) AS buf(buf(g, -getvariable('r')), getvariable('r'));
CREATE OR REPLACE TEMP MACRO mic(g) AS CASE WHEN ST_IsEmpty(g) OR ST_Area(g) < 1e-3 THEN 0 ELSE ST_MaximumInscribedCircle(g, getvariable('r') / 50).radius END;
CREATE OR REPLACE TEMP MACRO engrosar(g) AS CASE WHEN mic(g) < getvariable('r') * 1.05 THEN buf(g, getvariable('r') * 1.05 - mic(g)) ELSE g END;
-- Partir en polígonos y renumerar.
CREATE OR REPLACE TEMP MACRO partir(t) AS TABLE
  SELECT row_number() OVER () AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT *, unnest(poligonos(rp(g))) AS pg FROM query_table(t) WHERE g IS NOT NULL AND NOT ST_IsEmpty(g))
  WHERE ST_Area(pg) > 0.01;
-- Prioridad: cada pieza menos la unión de las que la tocan y mandan sobre ella (más prioridad, o igual e id
-- menor). Los pares van primero a una tabla con ST_Intersects solo (si el filtro va en la misma consulta,
-- DuckDB cae a un bucle anidado).
CREATE OR REPLACE TEMP MACRO pares(t) AS TABLE
  SELECT a.id AS ida, b.id AS idb FROM query_table(t) a JOIN query_table(t) b ON ST_Intersects(a.g, b.g);
CREATE OR REPLACE TEMP MACRO resolver(t, pt) AS TABLE
  WITH cortes AS (
    SELECT a.id, rp(ST_Union_Agg(rp(b.g))) AS corte
    FROM query_table(pt) x JOIN query_table(t) a ON a.id = x.ida JOIN query_table(t) b ON b.id = x.idb
    WHERE x.ida <> x.idb AND (b.prio > a.prio OR (b.prio = a.prio AND b.id < a.id)) GROUP BY a.id
  )
  SELECT a.* EXCLUDE (g), CASE WHEN c.corte IS NULL THEN a.g ELSE ST_Difference(rp(a.g), c.corte) END AS g
  FROM query_table(t) a LEFT JOIN cortes c USING (id);
CREATE OR REPLACE TEMP MACRO vecinos_cerca(t) AS TABLE
  SELECT a.id AS ia, b.id AS ib FROM (SELECT id, ST_Buffer(g, getvariable('sep')) AS bg FROM query_table(t)) a
  JOIN query_table(t) b ON ST_Intersects(a.bg, b.g) WHERE a.id <> b.id;
-- Separación por retroceso: si dos piezas que no se tocan quedan a menos de sep, la de menor prioridad (si
-- empatan, la más chica) pierde la otra dilatada sep. Con apertura (retroceso) o sin ella (retroceso2).
CREATE OR REPLACE TEMP MACRO corte_sep(t, vc) AS TABLE
  SELECT a.id, rp(ST_Union_Agg(rp(buf(b.g, getvariable('sep'))))) AS corte
  FROM query_table(vc) c JOIN query_table(t) a ON a.id = c.ia JOIN query_table(t) b ON b.id = c.ib
  WHERE NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999)
    AND (a.prio < b.prio OR (a.prio = b.prio AND (ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id))))
  GROUP BY a.id;
CREATE OR REPLACE TEMP MACRO retroceso(t, vc) AS TABLE
  WITH k AS (FROM corte_sep(t, vc))
  SELECT p.* EXCLUDE (g), CASE WHEN k.corte IS NULL THEN p.g ELSE abrir(ST_Difference(rp(p.g), k.corte)) END AS g
  FROM query_table(t) p LEFT JOIN k USING (id);
CREATE OR REPLACE TEMP MACRO retroceso2(t, vc) AS TABLE
  WITH k AS (FROM corte_sep(t, vc))
  SELECT p.* EXCLUDE (g), CASE WHEN k.corte IS NULL THEN p.g ELSE ST_Difference(rp(p.g), k.corte) END AS g
  FROM query_table(t) p LEFT JOIN k USING (id);

-- Puentes dentro de la manzana (si puentes > 0): dos piezas de la misma manzana que no se tocan y quedan a
-- menos de sep se juntan en vez de retroceder. La de menor prioridad recibe la envolvente convexa de las dos
-- franjas que se miran (cada una de sep de fondo), menos la otra. El cierre del paso 10 no tapa los huecos de
-- esquina contra borde, y retroceder ahí le quita a la pieza una franja de sep a lo largo de todo el muro.
-- (Dilatación en bisel: no pasa de sep y no agrega los arcos de la redonda, que suben los vértices.)
CREATE OR REPLACE TEMP MACRO puentes(t) AS TABLE
  WITH v AS (FROM vecinos_cerca(t)),
  pr AS (SELECT a.id, a.g AS ag, b.g AS bg FROM v JOIN query_table(t) a ON a.id = v.ia JOIN query_table(t) b ON b.id = v.ib
         WHERE getvariable('puentes') > 0 AND a.manzana = b.manzana AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999)
           AND (a.prio < b.prio OR (a.prio = b.prio AND (ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id))))),
  partes AS (SELECT id, bg, unnest(poligonos(rp(ST_Intersection(ag, ST_Buffer(bg, getvariable('sep'), 1, 'CAP_FLAT', 'JOIN_BEVEL', 1))))) AS parte FROM pr),
  pu AS (SELECT id, rp(ST_Union_Agg(rp(ST_Difference(ST_ConvexHull(ST_Union(parte, rp(ST_Intersection(bg, ST_Buffer(parte, getvariable('sep'), 1, 'CAP_FLAT', 'JOIN_BEVEL', 1))))), bg)))) AS g
         FROM partes GROUP BY id)
  SELECT p.* EXCLUDE (g), CASE WHEN pu.g IS NULL THEN p.g ELSE rp(ST_Union(rp(p.g), pu.g)) END AS g
  FROM query_table(t) p LEFT JOIN pu USING (id);

-- Entrada: lo regularizado. Prioridad: sueltas y torres de afuera por pisos; los bloques al final.
CREATE OR REPLACE TEMP TABLE p0 AS
  SELECT row_number() OVER () AS id, * FROM (
    SELECT id AS fuente, tipo, manzana, pisos, area_original, n_original, reg, vertices_simpl, false AS engrosada,
           ST_GeomFromText(wkt) AS g, CASE WHEN tipo IN ('suelta', 'afuera') THEN 1000 + pisos ELSE 1 END AS prio
    FROM read_csv(getvariable('dir') || '/etapa1r.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'}));
CREATE OR REPLACE TEMP TABLE p0b AS FROM partir('p0');

-- ── 8. Prioridad (lo alto manda) ──────────────────────────────────────────
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p0b');
CREATE OR REPLACE TEMP TABLE p1 AS FROM resolver('p0b', 'x');
CREATE OR REPLACE TEMP TABLE p1b AS FROM partir('p1');
-- Lo que tenía cada bloque antes de abrir: el paso 13 repone lo que la apertura le quite.
CREATE OR REPLACE TEMP TABLE antes_de_abrir AS SELECT manzana, rp(ST_Union_Agg(g)) AS g FROM p1b WHERE tipo = 'bloque' GROUP BY manzana;

-- ── 9. Apertura o engrosado ───────────────────────────────────────────────
-- Si el radio del círculo inscrito es menor que r y la pieza es suelta o mide el mínimo o más, se engruesa
-- (engrosar antes que borrar, también los bloques); si no, se abre. Después, prioridad otra vez.
CREATE OR REPLACE TEMP TABLE p2 AS
  SELECT * EXCLUDE (g, engrosada),
         engrosada OR (mic(g) < getvariable('r') * 1.05 AND (prio >= 1000 OR ST_Area(g) >= getvariable('minimo'))) AS engrosada,
         CASE WHEN mic(g) < getvariable('r') * 1.05 AND (prio >= 1000 OR ST_Area(g) >= getvariable('minimo')) THEN engrosar(g) ELSE abrir(g) END AS g
  FROM p1b;
CREATE OR REPLACE TEMP TABLE p2b AS FROM partir('p2');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p2b');
CREATE OR REPLACE TEMP TABLE p3 AS FROM resolver('p2b', 'x');
CREATE OR REPLACE TEMP TABLE p3b AS FROM partir('p3');

-- ── 10. Rendijas solo dentro de la manzana ────────────────────────────────
-- Cierre c de las piezas de cada manzana; cada rendija va a la pieza más baja de esa manzana que la toca, y
-- luego se abre. Nunca se suma área a otra manzana.
CREATE OR REPLACE TEMP TABLE rend AS
  WITH u AS (SELECT manzana, rp(ST_Union_Agg(rp(g))) AS u FROM p3b WHERE tipo <> 'afuera' GROUP BY manzana)
  SELECT row_number() OVER () AS rid, manzana, pg AS g
  FROM (SELECT manzana, unnest(poligonos(ST_Difference(rp(buf(buf(u, getvariable('c')), -getvariable('c'))), u))) AS pg FROM u)
  WHERE ST_Area(pg) > 1e-4;
CREATE OR REPLACE TEMP TABLE asig AS
  SELECT r.rid, arg_min(p.id, p.prio * 1e7 + p.id) AS id
  FROM rend r JOIN p3b p ON r.manzana = p.manzana AND ST_Intersects(buf(r.g, 1e-3), p.g) GROUP BY r.rid;
CREATE OR REPLACE TEMP TABLE p4 AS
  WITH s AS (SELECT a.id, rp(ST_Union_Agg(rp(r.g))) AS extra FROM asig a JOIN rend r USING (rid) GROUP BY a.id)
  SELECT p.* EXCLUDE (g), CASE WHEN s.extra IS NULL THEN p.g ELSE abrir(ST_Union(rp(p.g), s.extra)) END AS g
  FROM p3b p LEFT JOIN s USING (id);
CREATE OR REPLACE TEMP TABLE p4b AS FROM partir('p4');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p4b');
CREATE OR REPLACE TEMP TABLE p4c AS FROM resolver('p4b', 'x');
CREATE OR REPLACE TEMP TABLE p4d AS FROM partir('p4c');

-- ── 11. Separación entre manzanas ─────────────────────────────────────────
-- Manzana compuesta: dos bloques de manzanas distintas que no se tocan, a menos de sep, con pisos que
-- difieren en 1 o menos, se unen con un cierre de sep / 2 (tapa la franja de menos de sep que los separa).
-- Las cadenas se juntan por componentes conexas; la pieza lleva manzana = «A+B+…» y la prueba 6 la cuenta
-- como una. Lo demás retrocede.
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p4d');
CREATE OR REPLACE TEMP TABLE arista AS
  SELECT a.id AS a, b.id AS b
  FROM vc JOIN p4d a ON a.id = vc.ia JOIN p4d b ON b.id = vc.ib
  WHERE a.tipo = 'bloque' AND b.tipo = 'bloque' AND a.manzana <> b.manzana AND abs(a.pisos - b.pisos) <= 1
    AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999);
CREATE OR REPLACE TEMP TABLE arista2 AS SELECT a, b FROM arista UNION SELECT b, a FROM arista;
CREATE OR REPLACE TEMP TABLE comp AS
  WITH RECURSIVE cc(id, comp) USING KEY (id) AS (
    SELECT DISTINCT a, a FROM arista2
    UNION
    SELECT e.b, min(c.comp) FROM cc c JOIN arista2 e ON e.a = c.id JOIN recurring.cc r ON r.id = e.b WHERE c.comp < r.comp GROUP BY e.b
  ) SELECT * FROM cc;
-- Las otras piezas de esas manzanas (las que no tocaron la franja) también llevan la etiqueta compuesta,
-- para que la prueba 6 cuente la manzana entera una vez.
CREATE OR REPLACE TEMP TABLE etiqueta AS
  WITH m AS (SELECT DISTINCT c.comp, p.manzana FROM comp c JOIN p4d p ON p.id = c.id)
  SELECT comp, manzana, string_agg(manzana, '+' ORDER BY manzana) OVER (PARTITION BY comp ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING) AS compuesta FROM m;
CREATE OR REPLACE TEMP TABLE unidas AS
  SELECT c.comp, any_value(e.compuesta) AS manzana, arg_max(p.pisos, ST_Area(p.g)) AS pisos, sum(p.area_original) AS area_original,
         sum(p.n_original) AS n_original, bool_or(p.engrosada) AS engrosada, count(*) AS n_unidas,
         rp(buf(buf(rp(ST_Union_Agg(p.g)), getvariable('sep') / 2), -getvariable('sep') / 2)) AS g
  FROM comp c JOIN p4d p ON p.id = c.id JOIN etiqueta e ON e.comp = c.comp AND e.manzana = p.manzana GROUP BY c.comp;
CREATE OR REPLACE TEMP TABLE p5 AS
  SELECT p.id, p.fuente, p.tipo, coalesce(e.compuesta, p.manzana) AS manzana, p.pisos, p.area_original, p.n_original, p.reg, p.vertices_simpl,
         p.engrosada, p.g, p.prio
  FROM p4d p LEFT JOIN etiqueta e ON e.manzana = p.manzana AND p.tipo <> 'afuera'
  WHERE p.id NOT IN (SELECT id FROM comp)
  UNION ALL BY NAME
  SELECT 0 AS id, 'compuesta ' || u.comp AS fuente, 'bloque' AS tipo, u.manzana, u.pisos, u.area_original, u.n_original, 'compuesta' AS reg, 0 AS vertices_simpl,
         u.engrosada, u.g, 1 AS prio FROM unidas u;
CREATE OR REPLACE TEMP TABLE p5b AS FROM partir('p5');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p5b');
CREATE OR REPLACE TEMP TABLE p5c AS FROM resolver('p5b', 'x');
CREATE OR REPLACE TEMP TABLE p5d AS FROM partir('p5c');
CREATE OR REPLACE TEMP TABLE p5e AS FROM puentes('p5d');
CREATE OR REPLACE TEMP TABLE p5f AS FROM partir('p5e');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p5f');
CREATE OR REPLACE TEMP TABLE p5g AS FROM resolver('p5f', 'x');
CREATE OR REPLACE TEMP TABLE p5h AS FROM partir('p5g');
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p5h');
CREATE OR REPLACE TEMP TABLE p6 AS FROM retroceso('p5h', 'vc');
CREATE OR REPLACE TEMP TABLE p6b AS FROM partir('p6');

-- ── 12. Reparación y rondas ───────────────────────────────────────────────
-- Lo que no aguanta la erosión de r se engruesa si mide un cuarto del mínimo o más; si no, se quita. Luego
-- tres rondas de prioridad, separación y apertura.
CREATE OR REPLACE TEMP TABLE p7 AS
  SELECT * EXCLUDE (g, engrosada),
         engrosada OR (ST_IsEmpty(buf(g, -getvariable('r') * 0.98)) AND ST_Area(g) >= getvariable('minimo') / 4) AS engrosada,
         CASE WHEN NOT ST_IsEmpty(buf(g, -getvariable('r') * 0.98)) THEN g WHEN ST_Area(g) >= getvariable('minimo') / 4 THEN engrosar(g) ELSE NULL END AS g
  FROM p6b;
CREATE OR REPLACE TEMP TABLE p7b AS FROM partir('p7');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p7b');
CREATE OR REPLACE TEMP TABLE p8 AS FROM resolver('p7b', 'x');
CREATE OR REPLACE TEMP TABLE p8a AS SELECT * EXCLUDE (g), abrir(g) AS g FROM p8;
CREATE OR REPLACE TEMP TABLE p8b AS FROM partir('p8a');
CREATE OR REPLACE TEMP TABLE p8bp1 AS FROM puentes('p8b');
CREATE OR REPLACE TEMP TABLE p8bp2 AS FROM partir('p8bp1');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p8bp2');
CREATE OR REPLACE TEMP TABLE p8bp3 AS FROM resolver('p8bp2', 'x');
CREATE OR REPLACE TEMP TABLE p8bp4 AS FROM partir('p8bp3');
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p8bp4');
CREATE OR REPLACE TEMP TABLE p9 AS FROM retroceso('p8bp4', 'vc');
CREATE OR REPLACE TEMP TABLE p9b AS FROM partir('p9');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p9b');
CREATE OR REPLACE TEMP TABLE p10 AS FROM resolver('p9b', 'x');
CREATE OR REPLACE TEMP TABLE p10b AS FROM partir('p10');
CREATE OR REPLACE TEMP TABLE p10bp1 AS FROM puentes('p10b');
CREATE OR REPLACE TEMP TABLE p10bp2 AS FROM partir('p10bp1');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p10bp2');
CREATE OR REPLACE TEMP TABLE p10bp3 AS FROM resolver('p10bp2', 'x');
CREATE OR REPLACE TEMP TABLE p10bp4 AS FROM partir('p10bp3');
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p10bp4');
CREATE OR REPLACE TEMP TABLE p11 AS FROM retroceso2('p10bp4', 'vc');
CREATE OR REPLACE TEMP TABLE p11a AS SELECT * EXCLUDE (g), abrir(g) AS g FROM p11;
CREATE OR REPLACE TEMP TABLE p11b AS FROM partir('p11a');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p11b');
CREATE OR REPLACE TEMP TABLE p12 AS FROM resolver('p11b', 'x');
CREATE OR REPLACE TEMP TABLE p12b AS FROM partir('p12');
CREATE OR REPLACE TEMP TABLE p12bp1 AS FROM puentes('p12b');
CREATE OR REPLACE TEMP TABLE p12bp2 AS FROM partir('p12bp1');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p12bp2');
CREATE OR REPLACE TEMP TABLE p12bp3 AS FROM resolver('p12bp2', 'x');
CREATE OR REPLACE TEMP TABLE p12bp4 AS FROM partir('p12bp3');
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p12bp4');
CREATE OR REPLACE TEMP TABLE p13 AS FROM retroceso2('p12bp4', 'vc');
CREATE OR REPLACE TEMP TABLE p13b AS FROM partir('p13');

-- ── 13. Reponer lo que quita la apertura ──────────────────────────────────
-- Las partes que la apertura le quitó a un bloque y que nada ocupa hoy, si miden la mitad del mínimo o más,
-- vuelven engrosadas a 2r de ancho, sin acercarse a menos de sep de otra manzana ni pisar otra pieza, y se
-- suman a la pieza de su manzana que tocan (o quedan solas si aguantan la erosión de r).
CREATE OR REPLACE TEMP TABLE quito AS
  SELECT row_number() OVER () AS qid, manzana, pg AS g
  FROM (SELECT manzana, unnest(poligonos(ST_Difference(g, rp(abrir(g))))) AS pg FROM antes_de_abrir)
  WHERE ST_Area(pg) >= getvariable('minimo') / 2;
-- etiqueta compuesta de la manzana, si la tiene
CREATE OR REPLACE TEMP TABLE quito2 AS
  SELECT q.qid, coalesce(e.compuesta, q.manzana) AS manzana, q.g FROM quito q LEFT JOIN etiqueta e USING (manzana);
CREATE OR REPLACE TEMP TABLE quito_cerca AS
  SELECT q.qid, p.id, p.manzana = q.manzana AS misma, p.g FROM quito2 q JOIN p13b p ON ST_Intersects(buf(q.g, getvariable('r') * 1.05 + getvariable('sep')), p.g);
CREATE OR REPLACE TEMP TABLE repuesta AS
  WITH libre AS (
    SELECT q.qid, q.manzana,
           ST_Difference(q.g, coalesce((SELECT rp(ST_Union_Agg(rp(c.g))) FROM quito_cerca c WHERE c.qid = q.qid), 'POLYGON EMPTY'::GEOMETRY)) AS g
    FROM quito2 q
  ), gorda AS (
    SELECT qid, manzana, pg AS g FROM (SELECT qid, manzana, unnest(poligonos(rp(g))) AS pg FROM libre) WHERE ST_Area(pg) >= getvariable('minimo') / 2
  ), engr AS (
    SELECT qid, manzana, row_number() OVER () AS k, rp(engrosar(g)) AS g FROM gorda
  ), recorte AS (
    SELECT e.qid, e.manzana, e.k, ST_Difference(e.g, coalesce((
      SELECT rp(ST_Union_Agg(rp(CASE WHEN c.misma THEN c.g ELSE buf(c.g, getvariable('sep')) END))) FROM quito_cerca c WHERE c.qid = e.qid), 'POLYGON EMPTY'::GEOMETRY)) AS g
    FROM engr e
  )
  SELECT qid, manzana, k, pg AS g FROM (SELECT qid, manzana, k, unnest(poligonos(rp(abrir(g)))) AS pg FROM recorte) WHERE ST_Area(pg) >= getvariable('minimo') / 4;
-- Dos partes repuestas no se pisan ni quedan a menos de sep entre sí: manda la más grande.
CREATE OR REPLACE TEMP TABLE rep2 AS SELECT row_number() OVER (ORDER BY ST_Area(g) DESC) AS id, qid, manzana, g, 1 AS prio FROM repuesta;
CREATE OR REPLACE TEMP TABLE x AS FROM pares('rep2');
CREATE OR REPLACE TEMP TABLE rep3 AS FROM resolver('rep2', 'x');
CREATE OR REPLACE TEMP TABLE rep3b AS FROM partir('rep3');
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('rep3b');
CREATE OR REPLACE TEMP TABLE rep4 AS SELECT * FROM retroceso('rep3b', 'vc');
CREATE OR REPLACE TEMP TABLE rep4b AS SELECT * FROM partir('rep4') WHERE ST_Area(g) >= getvariable('minimo') / 4;
-- A qué pieza de su manzana se suma cada parte (la que toca, la más grande); si no toca ninguna, queda sola.
CREATE OR REPLACE TEMP TABLE rep_a AS
  SELECT r.id AS rid, arg_max(p.id, ST_Area(p.g)) AS id
  FROM rep4b r JOIN p13b p ON p.manzana = r.manzana AND p.tipo = 'bloque' AND ST_DWithin(r.g, p.g, 2 * getvariable('rejilla'))
  GROUP BY r.id;
-- (una parte sola en una manzana que ya no tiene pieza toma la altura con más huella de esa manzana)
CREATE OR REPLACE TEMP TABLE pisos_manzana AS
  SELECT manzana, pisos, sum(area_m2) AS a FROM read_csv(getvariable('dir') || '/originales.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'})
  WHERE dentro GROUP BY ALL;
CREATE OR REPLACE TEMP TABLE p14 AS
  WITH s AS (SELECT a.id, rp(ST_Union_Agg(rp(r.g))) AS extra FROM rep_a a JOIN rep4b r ON r.id = a.rid GROUP BY a.id)
  SELECT p.* EXCLUDE (g, engrosada), p.engrosada OR s.extra IS NOT NULL AS engrosada,
         CASE WHEN s.extra IS NULL THEN p.g ELSE rp(buf(buf(ST_Union(rp(p.g), s.extra), getvariable('rejilla')), -getvariable('rejilla'))) END AS g
  FROM p13b p LEFT JOIN s USING (id)
  UNION ALL BY NAME
  SELECT 0 AS id, 'repuesta' AS fuente, 'bloque' AS tipo, r.manzana, coalesce((SELECT arg_max(pisos, ST_Area(g)) FROM p13b q WHERE q.manzana = r.manzana),
                                                                                         (SELECT arg_max(o.pisos, o.a) FROM pisos_manzana o WHERE list_contains(string_split(r.manzana, '+'), o.manzana))) AS pisos,
         0 AS area_original, 0 AS n_original, 'repuesta' AS reg, 0 AS vertices_simpl, 1 AS prio, true AS engrosada, r.g
  FROM rep4b r WHERE r.id NOT IN (SELECT rid FROM rep_a) AND NOT ST_IsEmpty(buf(r.g, -getvariable('r') * 0.98));
CREATE OR REPLACE TEMP TABLE p14b AS FROM partir('p14');
CREATE OR REPLACE TEMP TABLE x AS FROM pares('p14b');
CREATE OR REPLACE TEMP TABLE p15 AS FROM resolver('p14b', 'x');
CREATE OR REPLACE TEMP TABLE p15b AS FROM partir('p15');

-- ── 12 (final). Si queda un par a menos de sep, la pieza menor se quita y se registra ──
CREATE OR REPLACE TEMP TABLE vc AS FROM vecinos_cerca('p15b');
CREATE OR REPLACE TEMP TABLE cerca_final AS
  SELECT DISTINCT CASE WHEN ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id) THEN a.id ELSE b.id END AS id
  FROM vc JOIN p15b a ON a.id = vc.ia JOIN p15b b ON b.id = vc.ib
  WHERE a.id < b.id AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999);
CREATE OR REPLACE TEMP TABLE etapa2 AS SELECT * FROM p15b WHERE id NOT IN (SELECT id FROM cerca_final);

COPY (SELECT id, fuente, tipo, manzana, pisos, prio, area_original, n_original, reg, vertices_simpl, engrosada, ST_AsText(g) AS wkt FROM etapa2 ORDER BY id)
  TO (getvariable('dir') || '/etapa2.csv') (HEADER);
COPY (SELECT fuente, tipo, manzana, pisos, ST_Area(g) AS area_m2, 'separacion (par final a menos de la rendija)' AS causa, ST_AsText(g) AS wkt FROM p15b WHERE id IN (SELECT id FROM cerca_final))
  TO (getvariable('dir') || '/quitadas-par.csv') (HEADER);
COPY (
  SELECT (SELECT count(*) FROM p0) AS entrada,
         (SELECT count(*) FROM p2 WHERE engrosada) AS engrosadas_paso9,
         (SELECT count(*) FROM rend) AS rendijas,
         (SELECT count(*) FROM comp) AS piezas_en_compuestas,
         (SELECT count(*) FROM unidas) AS manzanas_compuestas,
         (SELECT max(n_unidas) FROM unidas) AS mayor_compuesta,
         (SELECT count(*) FROM quito) AS partes_que_quito_la_apertura,
         (SELECT count(*) FROM rep4b) AS partes_repuestas,
         (SELECT coalesce(sum(ST_Area(g)), 0) FROM rep4b) AS area_repuesta_m2,
         (SELECT count(*) FROM cerca_final) AS quitadas_por_par_final,
         (SELECT count(*) FROM etapa2) AS piezas
) TO (getvariable('dir') || '/etapa2.json') (FORMAT JSON);
