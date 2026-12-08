-- Generalización de una localidad, tercera etapa: pasos 14 (cierre final), 15 (serruchos), 16 (mínimo) y
-- 17 (salida) de panel/ar/REPLAN-LOCALIDADES.md §4.2. El bisel del paso 14 ya lo hizo regularizar.mjs
-- sobre dir/etapa2.csv (deja dir/etapa2b.csv). Aquí los serruchos van antes del cierre: así el cierre se
-- recorta contra la forma final de las vecinas.
-- Variables (SET VARIABLE): dir r sep contencion minimo minimo_huella patio_tope tol tol_rel rejilla cierre serrucho umbral_pisos umbral_area
LOAD spatial;
SET preserve_insertion_order = true;
CREATE OR REPLACE TEMP MACRO buf(g, d) AS ST_Buffer(g, d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
-- Cierre con inglete en los dos sentidos (el mismo buf de las pruebas): tapa ranuras de menos de 2d y deja
-- las esquinas rectas como están. Las cuñas las rellenó el bisel (regularizar.mjs).
CREATE OR REPLACE TEMP MACRO cerrar(g, d) AS buf(buf(g, d), -d);
CREATE OR REPLACE TEMP MACRO rp(g) AS ST_ReducePrecision(ST_MakeValid(g), getvariable('rejilla'));
CREATE OR REPLACE TEMP MACRO poligonos(g) AS list_transform(ST_Dump(ST_CollectionExtract(ST_MakeValid(g), 3)), lambda x: x.geom);
CREATE OR REPLACE TEMP MACRO sin_patios(p, a) AS ST_MakePolygon(ST_ExteriorRing(p),
  list_filter(list_transform(range(1, ST_NumInteriorRings(p) + 1), lambda i: ST_InteriorRingN(p, i)::GEOMETRY),
              lambda h: ST_Area(ST_MakePolygon(h)) >= a));
CREATE OR REPLACE TEMP MACRO cascaron(g) AS ST_Buffer(ST_Collect(list_transform(poligonos(g), lambda p: ST_MakePolygon(ST_ExteriorRing(p)))), 0);
CREATE OR REPLACE TEMP MACRO mayor(g) AS list_sort(list_transform(poligonos(g), lambda p: {'a': ST_Area(p), 'g': p}), 'DESC')[1].g;

-- g: con el bisel (cortes y rellenos); g_corte: solo con los cortes (lo rellenado vuelve en el cierre, recortado).
CREATE OR REPLACE TEMP TABLE e AS
  SELECT b.id, b.fuente, b.tipo, b.manzana, b.pisos, b.prio, b.area_original, b.n_original, b.reg, b.vertices_simpl, b.engrosada,
         rp(ST_GeomFromText(b.wkt)) AS g, rp(ST_Intersection(rp(ST_GeomFromText(b.wkt)), rp(ST_GeomFromText(a.wkt)))) AS g_corte
  FROM read_csv(getvariable('dir') || '/etapa2b.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'}) b
  JOIN read_csv(getvariable('dir') || '/etapa2.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'}) a USING (id);
CREATE OR REPLACE TEMP TABLE orig AS
  SELECT fid, manzana, pisos, dentro, area_m2, ST_GeomFromText(wkt) AS g
  FROM read_csv(getvariable('dir') || '/originales.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'});
-- Contención (prueba 7 al derecho): ningún vértice de un bloque (salvo los engrosados) puede quedar a más de
-- 0,3 mm de las huellas. Las rendijas y los puentes de las manzanas compuestas lo rompían en las esquinas
-- con inglete: cada bloque se recorta a sus huellas dilatadas 0,98 × contencion (los 0,3 mm de la prueba 7,
-- aparte de la rendija sep, que desde el 8 dic 2026 es más chica a 1:10000 y más), y lo que agreguen el
-- serrucho y el cierre también.
CREATE OR REPLACE TEMP TABLE e_b AS SELECT id, buf(g, getvariable('sep')) AS bg FROM e WHERE tipo = 'bloque' AND NOT engrosada;
CREATE OR REPLACE TEMP TABLE e_par AS SELECT x.id, o.fid FROM e_b x JOIN orig o ON ST_Intersects(x.bg, o.g);
-- (la envolvente usa dilatación redonda: la de inglete estira las esquinas hasta 5 × d y deja vértices
-- lejos; y va sin huecos: un patio que el paso 5 rellenó queda adentro; solo se recorta lo que sale
-- hacia afuera de la manzana)
CREATE OR REPLACE TEMP TABLE envolvente0 AS
  SELECT x.id, rp(ST_Buffer(rp(ST_Union_Agg(rp(o.g))), 0.98 * getvariable('contencion'), 4)) AS env FROM e_par x JOIN orig o USING (fid) GROUP BY x.id;
CREATE OR REPLACE TEMP TABLE envolvente AS
  SELECT id, rp(ST_Union_Agg(ST_MakePolygon(ST_ExteriorRing(pg)))) AS env FROM (SELECT id, unnest(poligonos(env)) AS pg FROM envolvente0) GROUP BY id;
CREATE OR REPLACE TEMP TABLE e_n AS SELECT e.* REPLACE (CASE WHEN v.id IS NOT NULL AND NOT ST_CoveredBy(e.g, v.env) THEN rp(mayor(rp(ST_Intersection(e.g, v.env)))) ELSE e.g END AS g,
                 CASE WHEN v.id IS NOT NULL AND NOT ST_CoveredBy(e.g, v.env) THEN rp(ST_Intersection(e.g_corte, v.env)) ELSE e.g_corte END AS g_corte)
  FROM e LEFT JOIN envolvente v ON v.id = e.id;
CREATE OR REPLACE TEMP TABLE e AS SELECT * FROM e_n;
DELETE FROM e WHERE g IS NULL OR ST_IsEmpty(g) OR ST_GeometryType(g) <> 'POLYGON';

-- área de huellas por manzana (con las compuestas: suma de sus partes)
CREATE OR REPLACE TEMP TABLE etiquetas AS SELECT DISTINCT manzana AS etiqueta, unnest(string_split(manzana, '+')) AS manzana FROM e WHERE tipo <> 'afuera';
CREATE OR REPLACE TEMP TABLE area_huellas AS
  SELECT t.etiqueta, sum(o.area_m2) AS a FROM etiquetas t JOIN orig o ON o.manzana = t.manzana AND o.dentro GROUP BY t.etiqueta;

-- ── 15. Serruchos ─────────────────────────────────────────────────────────
-- Un bloque que quedó simplificado (ni rectángulo ni ortogonal) con más de 12 vértices prueba un cierre de
-- «serrucho» y la simplificación; se acepta si baja vértices, la manzana sigue en 115 % o menos, no pisa a
-- ninguna pieza y no se acerca a menos de sep de las que no toca.
CREATE OR REPLACE TEMP TABLE cand AS
  SELECT id, manzana, g, rp(mayor(ST_SimplifyPreserveTopology(cerrar(g, getvariable('serrucho')),
           least(getvariable('tol'), getvariable('tol_rel') * sqrt(ST_Area(g)))))) AS nueva
  FROM e WHERE tipo = 'bloque' AND reg = 'simplificada' AND vertices_simpl > 12;
CREATE OR REPLACE TEMP TABLE cand_n AS SELECT cand.* REPLACE (CASE WHEN v.id IS NULL THEN cand.nueva ELSE rp(ST_Intersection(cand.nueva, v.env)) END AS nueva) FROM cand LEFT JOIN envolvente v ON v.id = cand.id;
CREATE OR REPLACE TEMP TABLE cand AS SELECT * FROM cand_n;
-- (los pares salen de un join espacial solo, con la geometría dilatada en su propia tabla; el filtro va
-- después: si va en la misma condición, DuckDB cae a un bucle anidado)
CREATE OR REPLACE TEMP TABLE cand_b AS SELECT id, buf(nueva, getvariable('sep')) AS bg FROM cand WHERE nueva IS NOT NULL;
CREATE OR REPLACE TEMP TABLE cand_par AS SELECT k.id, o.id AS oid FROM cand_b k JOIN e o ON ST_Intersects(k.bg, o.g);
CREATE OR REPLACE TEMP TABLE cand_toca AS
  SELECT k.id, o.id AS oid, ST_Intersects(k.g, o.g) AS tocaba, k.nueva, o.g
  FROM cand_par x JOIN cand k ON k.id = x.id JOIN e o ON o.id = x.oid WHERE x.oid <> x.id;
CREATE OR REPLACE TEMP TABLE serrucho_ok AS
  WITH m AS (SELECT manzana, sum(ST_Area(g)) AS a FROM e GROUP BY manzana)
  SELECT k.id, k.nueva FROM cand k JOIN m USING (manzana) LEFT JOIN area_huellas h ON h.etiqueta = k.manzana
  WHERE k.nueva IS NOT NULL AND ST_GeometryType(k.nueva) = 'POLYGON' AND ST_NPoints(k.nueva) < ST_NPoints(k.g)
    AND ST_Area(ST_Intersection(k.nueva, buf(buf(k.nueva, -getvariable('r')), getvariable('r')))) >= 0.97 * ST_Area(k.nueva)
    AND ST_Area(k.nueva) >= 0.97 * ST_Area(k.g)
    AND (h.a IS NULL OR m.a - ST_Area(k.g) + ST_Area(k.nueva) <= getvariable('patio_tope') * h.a)
    AND NOT EXISTS (SELECT 1 FROM cand_toca t WHERE t.id = k.id AND (
          ST_Area(ST_Intersection(t.nueva, t.g)) > 1e-6 OR (NOT t.tocaba AND ST_DWithin(t.nueva, t.g, getvariable('sep')))));
CREATE OR REPLACE TEMP TABLE e2 AS
  SELECT e.* EXCLUDE (g, g_corte), s.id IS NOT NULL AS serrucho, coalesce(s.nueva, e.g) AS g, coalesce(s.nueva, e.g_corte) AS g_corte
  FROM e LEFT JOIN serrucho_ok s USING (id);

-- ── 14b. Cierre final de r_cierre por pieza ───────────────────────────────
-- Tapa ranuras y huecos en cuña. Lo agregado se recorta para no acercarse a menos de sep de las otras
-- piezas ya cerradas (así dos piezas que crecen hacia el mismo hueco no se acercan entre sí), y de lo
-- agregado solo queda lo que aguanta la apertura de r (sin eso el recorte dejaba tiras: prueba 3).
CREATE OR REPLACE TEMP TABLE cerradas AS SELECT id, g_corte, rp(ST_Union(rp(cerrar(g, getvariable('cierre'))), g)) AS cg FROM e2;
CREATE OR REPLACE TEMP TABLE agregado AS SELECT id, rp(ST_Difference(cg, g_corte)) AS extra FROM cerradas;
CREATE OR REPLACE TEMP TABLE agregado_b AS
  SELECT id, buf(extra, getvariable('sep')) AS bg FROM agregado WHERE NOT ST_IsEmpty(extra);
CREATE OR REPLACE TEMP TABLE agregado_par AS SELECT ag.id, o.id AS oid FROM agregado_b ag JOIN cerradas o ON ST_Intersects(ag.bg, o.cg);
CREATE OR REPLACE TEMP TABLE corte_cierre AS
  SELECT x.id, rp(ST_Union_Agg(rp(buf(o.cg, getvariable('sep'))))) AS corte FROM agregado_par x JOIN cerradas o ON o.id = x.oid WHERE x.oid <> x.id GROUP BY x.id;
CREATE OR REPLACE TEMP TABLE agregado_rec AS
  SELECT ag.id, CASE WHEN k.corte IS NOT NULL THEN rp(ST_Difference(ag.extra, k.corte)) ELSE ag.extra END AS extra
  FROM agregado ag LEFT JOIN corte_cierre k USING (id) WHERE NOT ST_IsEmpty(ag.extra);
CREATE OR REPLACE TEMP TABLE agregado_rec_n AS SELECT k.* REPLACE (CASE WHEN v.id IS NULL THEN k.extra ELSE rp(ST_Intersection(k.extra, v.env)) END AS extra) FROM agregado_rec k LEFT JOIN envolvente v ON v.id = k.id;
CREATE OR REPLACE TEMP TABLE agregado_rec AS SELECT * FROM agregado_rec_n;
CREATE OR REPLACE TEMP TABLE agregado_ok AS
  SELECT k.id, rp(ST_Intersection(k.extra, rp(buf(buf(rp(ST_Union(e2.g_corte, k.extra)), -getvariable('r')), getvariable('r'))))) AS extra
  FROM agregado_rec k JOIN e2 USING (id) WHERE NOT ST_IsEmpty(k.extra);
-- Tope: si lo agregado saca a la manzana de la tolerancia de la prueba 6 (la deja sobre 120 % de sus huellas
-- cuando estaba en 120 % o menos), sus piezas no se cierran. Una que ya pasaba de 120 % sí se cierra.
CREATE OR REPLACE TEMP TABLE tope_cierre AS
  WITH m AS (SELECT e2.manzana, sum(ST_Area(e2.g_corte)) AS a, sum(coalesce(ST_Area(k.extra), 0)) AS extra
             FROM e2 LEFT JOIN agregado_ok k USING (id) WHERE e2.tipo <> 'afuera' GROUP BY e2.manzana)
  SELECT m.manzana FROM m JOIN area_huellas h ON h.etiqueta = m.manzana WHERE m.extra > 0 AND m.a <= 1.2 * h.a AND m.a + m.extra > 1.2 * h.a;
DELETE FROM agregado_ok WHERE id IN (SELECT id FROM e2 WHERE manzana IN (SELECT manzana FROM tope_cierre));
-- Lo que el cierre quería tapar y no se pudo (por el tope o por una vecina) se ensancha lo justo: a cada
-- lado, r menos la mitad de su ancho, y luego se abre la pieza. Así tampoco queda una ranura de menos de 2r
-- (prueba 3b), y la manzana baja en vez de subir. Las ranuras chicas que juntas suman menos del 2,5 % de la
-- pieza, cada una de menos de 0,45 mm², se dejan.
CREATE OR REPLACE TEMP TABLE ranuras AS
  SELECT id, pg AS g, ST_Area(pg) AS a FROM (
    SELECT ag.id, unnest(poligonos(rp(ST_Difference(ag.extra, coalesce(k.extra, 'POLYGON EMPTY'::GEOMETRY))))) AS pg
    FROM agregado ag LEFT JOIN agregado_ok k USING (id) WHERE NOT ST_IsEmpty(ag.extra)) WHERE ST_Area(pg) > 1e-6;
CREATE OR REPLACE TEMP TABLE ranuras2 AS
  SELECT r.*, sum(r.a) OVER (PARTITION BY r.id ORDER BY r.a ROWS UNBOUNDED PRECEDING) AS acum, ST_Area(e2.g_corte) AS ap
  FROM ranuras r JOIN e2 USING (id);
CREATE OR REPLACE TEMP TABLE ensanchar AS
  SELECT x.id, rp(buf(buf(rp(ST_Difference(e2.g_corte, x.corte)), -getvariable('r')), getvariable('r'))) AS g2
  FROM (SELECT id, rp(ST_Union_Agg(rp(buf(g, greatest(getvariable('r') * 1.02 - ST_MaximumInscribedCircle(g, getvariable('r') / 50).radius, getvariable('r') * 0.1))))) AS corte
        FROM ranuras2 WHERE NOT (a < getvariable('minimo') * 0.9 AND acum <= 0.025 * ap) GROUP BY id) x
  JOIN e2 USING (id);
CREATE OR REPLACE TEMP TABLE e2_n AS SELECT e2.* REPLACE (CASE WHEN x.id IS NULL THEN e2.g_corte ELSE x.g2 END AS g_corte) FROM e2 LEFT JOIN ensanchar x ON x.id = e2.id;
CREATE OR REPLACE TEMP TABLE e2 AS SELECT * FROM e2_n;
DELETE FROM agregado_ok WHERE id IN (SELECT id FROM ensanchar);
CREATE OR REPLACE TEMP TABLE e3a AS
  SELECT e2.* EXCLUDE (g, g_corte), k.extra IS NOT NULL AND ST_Area(k.extra) > 1e-6 AS cerrada,
         CASE WHEN k.extra IS NULL OR ST_IsEmpty(k.extra) THEN e2.g_corte ELSE rp(ST_Union(e2.g_corte, k.extra)) END AS g
  FROM e2 LEFT JOIN agregado_ok k USING (id);
CREATE OR REPLACE TEMP TABLE e3a2 AS
  SELECT row_number() OVER (ORDER BY id0, ST_Area(pg) DESC) AS id, * EXCLUDE (g, pg), pg AS g
  FROM (SELECT * EXCLUDE (id), id AS id0, unnest(poligonos(g)) AS pg FROM e3a WHERE g IS NOT NULL) WHERE ST_Area(pg) > 0.01;
CREATE OR REPLACE TEMP TABLE e3a AS SELECT * FROM e3a2;

-- Guarda final de separación: si dos piezas que no se tocan quedaron a menos de sep (el serrucho de una
-- pieza que tocaba a su vecina puede dejarla a un pelo), la de menor prioridad (o la más chica) retrocede
-- y se abre; lo que siga cerca se quita y queda en quitadas.csv.
CREATE OR REPLACE TEMP TABLE e3b AS SELECT id, buf(g, getvariable('sep')) AS bg FROM e3a;
CREATE OR REPLACE TEMP TABLE e3par AS SELECT a.id AS ia, b.id AS ib FROM e3b a JOIN e3a b ON ST_Intersects(a.bg, b.g);
CREATE OR REPLACE TEMP TABLE malos AS
  SELECT a.id, rp(ST_Union_Agg(rp(buf(b.g, getvariable('sep'))))) AS corte
  FROM e3par x JOIN e3a a ON a.id = x.ia JOIN e3a b ON b.id = x.ib
  WHERE a.id <> b.id AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999)
    AND (a.prio < b.prio OR (a.prio = b.prio AND (ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id))))
  GROUP BY a.id;
CREATE OR REPLACE TEMP TABLE e3 AS
  SELECT e3a.* EXCLUDE (g), m.id IS NOT NULL AS retrocedio,
         CASE WHEN m.id IS NULL THEN e3a.g ELSE rp(buf(buf(rp(ST_Difference(e3a.g, m.corte)), -getvariable('r')), getvariable('r'))) END AS g
  FROM e3a LEFT JOIN malos m USING (id);
CREATE OR REPLACE TEMP TABLE e3c AS SELECT id, buf(g, getvariable('sep')) AS bg FROM e3 WHERE g IS NOT NULL;
CREATE OR REPLACE TEMP TABLE e3par2 AS SELECT a.id AS ia, b.id AS ib FROM e3c a JOIN e3 b ON ST_Intersects(a.bg, b.g);
CREATE OR REPLACE TEMP TABLE siguen_cerca AS
  SELECT DISTINCT CASE WHEN ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id) THEN a.id ELSE b.id END AS id
  FROM e3par2 x JOIN e3 a ON a.id = x.ia JOIN e3 b ON b.id = x.ib
  WHERE a.id < b.id AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999);
DELETE FROM e3 WHERE id IN (SELECT id FROM siguen_cerca);

-- Contención otra vez: el retroceso final no debe dejar un vértice de bloque afuera de la envolvente.
CREATE OR REPLACE TEMP TABLE e3_n AS SELECT e3.* REPLACE (CASE WHEN v.id IS NOT NULL AND e3.g IS NOT NULL AND e3.tipo = 'bloque' AND NOT e3.engrosada AND NOT ST_CoveredBy(e3.g, v.env)
                  THEN rp(ST_Intersection(e3.g, v.env)) ELSE e3.g END AS g)
  FROM e3 LEFT JOIN envolvente v ON v.id = e3.id0;
CREATE OR REPLACE TEMP TABLE e3 AS SELECT * FROM e3_n;

-- Último repaso de la prueba 3: una pieza a la que el bisel o el retroceso final le dejó un apéndice (la
-- apertura de r le quita más del 3 % o una parte de más de 0,5 mm²) queda abierta. Solo quita área.
CREATE OR REPLACE TEMP TABLE abiertas AS
  SELECT id, rp(buf(buf(g, -getvariable('r')), getvariable('r'))) AS ab FROM e3 WHERE g IS NOT NULL;
CREATE OR REPLACE TEMP TABLE apendice AS
  SELECT a.id, rp(ST_Intersection(e3.g, a.ab)) AS g2 FROM abiertas a JOIN e3 USING (id)
  WHERE ST_Area(ST_Intersection(e3.g, a.ab)) < 0.97 * ST_Area(e3.g)
     OR coalesce(list_max(list_transform(ST_Dump(ST_Difference(e3.g, a.ab)), lambda x: ST_Area(x.geom))), 0) > getvariable('minimo');
CREATE OR REPLACE TEMP TABLE e3_n AS SELECT e3.* REPLACE (CASE WHEN x.id IS NULL THEN e3.g ELSE x.g2 END AS g) FROM e3 LEFT JOIN apendice x ON x.id = e3.id;
CREATE OR REPLACE TEMP TABLE e3 AS SELECT * FROM e3_n;

-- ── 16. Mínimo ────────────────────────────────────────────────────────────
-- Bloques de minimo o más; sueltas y torres de afuera desde un cuarto del mínimo. Todas aguantan la
-- erosión de r (prueba 2).
CREATE OR REPLACE TEMP TABLE piezas AS
  SELECT row_number() OVER (ORDER BY id, ST_Area(g) DESC) AS id, * EXCLUDE (id)
  FROM (SELECT * EXCLUDE (g), unnest(poligonos(g)) AS g FROM e3 WHERE g IS NOT NULL AND NOT ST_IsEmpty(g))
  WHERE ST_GeometryType(g) = 'POLYGON' AND (ST_Area(g) >= getvariable('minimo') OR (prio >= 1000 AND ST_Area(g) >= getvariable('minimo') / 4))
    AND NOT ST_IsEmpty(buf(g, -getvariable('r') * 0.98));

-- Repaso de la prueba 3b: si a una pieza el cierre de r_cierre todavía le agrega más del 3 % o una parte de
-- más de 0,5 mm² (una ranura en V que el ensanche no abrió del todo), se le quita la ranura dilatada r y se
-- abre. Dos pasadas. Solo quita área.
CREATE OR REPLACE TEMP MACRO repaso3b() AS TABLE
  WITH c AS (SELECT id, g, rp(ST_Difference(rp(cerrar(g, getvariable('cierre'))), g)) AS ex FROM piezas),
       f AS (SELECT * FROM c WHERE NOT ST_IsEmpty(ex) AND (ST_Area(ex) > 0.03 * ST_Area(g)
             OR list_max(list_transform(ST_Dump(ex), lambda x: ST_Area(x.geom))) > getvariable('minimo')))
  SELECT id, rp(buf(buf(rp(ST_Difference(g, rp(buf(ex, getvariable('cierre'))))), -getvariable('r')), getvariable('r'))) AS g2 FROM f;
CREATE OR REPLACE TEMP TABLE r3b AS FROM repaso3b();
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE x.g2 END AS g) FROM piezas LEFT JOIN r3b x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
CREATE OR REPLACE TEMP TABLE r3b_2 AS FROM repaso3b();
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE x.g2 END AS g) FROM piezas LEFT JOIN r3b_2 x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
-- Contención final con la envolvente con huecos: un corte de esta etapa (ensanche o repaso) que entró a un
-- patio relleno dejaba vértices lejos de toda huella. Solo se rellenan los huecos chicos (menos de patio) que
-- abrió este recorte; los patios reales de la pieza quedan como estaban.
CREATE OR REPLACE TEMP TABLE cont0 AS
  SELECT p.id, p.g, rp(ST_Intersection(p.g, v.env)) AS r
  FROM piezas p JOIN envolvente0 v ON v.id = p.id0
  WHERE p.g IS NOT NULL AND p.tipo = 'bloque' AND NOT p.engrosada AND NOT ST_CoveredBy(p.g, v.env);
-- huecos nuevos = lo que el recorte abrió adentro y no era hueco de la pieza
CREATE OR REPLACE TEMP TABLE cont1 AS
  SELECT id, r, rp(ST_Difference(rp(ST_Difference(cascaron(r), r)), rp(ST_Difference(cascaron(g), g)))) AS hn FROM cont0;
CREATE OR REPLACE TEMP TABLE cont_r AS
  SELECT c1.id, c1.r, v.env, CASE WHEN len(list_filter(poligonos(hn), lambda h: ST_Area(h) < getvariable('patio'))) = 0 THEN r
              ELSE rp(ST_Union(r, ST_Buffer(ST_Collect(list_filter(poligonos(hn), lambda h: ST_Area(h) < getvariable('patio'))), 0))) END AS g2
  FROM cont1 c1 JOIN piezas p USING (id) JOIN envolvente0 v ON v.id = p.id0;
-- (si el relleno deja un vértice fuera de la envolvente, porque el hueco estaba pellizcado contra el borde,
-- esa pieza se queda con el recorte sin rellenar)
CREATE OR REPLACE TEMP TABLE cont AS
  SELECT id, CASE WHEN list_bool_or(list_transform(ST_Dump(ST_Points(g2)), lambda x: NOT ST_DWithin(env, x.geom, 0.002))) THEN r ELSE g2 END AS g2
  FROM cont_r;
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE x.g2 END AS g) FROM piezas LEFT JOIN cont x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
CREATE OR REPLACE TEMP TABLE piezas2 AS
  SELECT row_number() OVER (ORDER BY id, ST_Area(pg) DESC) AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT * EXCLUDE (g), g AS g, unnest(poligonos(g)) AS pg FROM piezas WHERE g IS NOT NULL AND NOT ST_IsEmpty(g))
  WHERE ST_GeometryType(pg) = 'POLYGON' AND (ST_Area(pg) >= getvariable('minimo') OR (prio >= 1000 AND ST_Area(pg) >= getvariable('minimo') / 4))
    AND NOT ST_IsEmpty(buf(pg, -getvariable('r') * 0.98));
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas2;

-- Prueba 8: una construcción del umbral cuyo punto quedó dentro de un bloque (una parte chica de torre que
-- la apertura le quitó a su suelta y el cierre del bloque tapó) se le recorta al bloque con su huella.
CREATE OR REPLACE TEMP TABLE altas AS
  SELECT fid, g FROM orig WHERE dentro AND (pisos >= getvariable('umbral_pisos') OR area_m2 >= getvariable('umbral_area'));
CREATE OR REPLACE TEMP TABLE alta_par AS SELECT p.id, a.fid FROM piezas p JOIN altas a ON ST_Intersects(p.g, a.g) WHERE p.tipo = 'bloque';
CREATE OR REPLACE TEMP TABLE alta_en_bloque AS
  SELECT x.id, rp(ST_Union_Agg(a.g)) AS corte FROM alta_par x JOIN piezas p ON p.id = x.id JOIN altas a ON a.fid = x.fid
  WHERE ST_Contains(p.g, ST_PointOnSurface(a.g)) GROUP BY x.id;
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE rp(ST_Difference(piezas.g, x.corte)) END AS g) FROM piezas LEFT JOIN alta_en_bloque x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;

-- Repaso final de las pruebas 4 y 3: dos piezas que se montan (lo agregado por el cierre de dos vecinas que
-- se tocaban) se resuelven por prioridad, y lo que eso o el repaso 3b deje con apéndice se abre otra vez.
CREATE OR REPLACE TEMP TABLE monta AS
  SELECT a.id, rp(ST_Union_Agg(rp(b.g))) AS corte FROM piezas a JOIN piezas b ON ST_Intersects(a.g, b.g)
  WHERE a.id <> b.id AND ST_Area(ST_Intersection(a.g, b.g)) > 1e-4
    AND (a.prio < b.prio OR (a.prio = b.prio AND (ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id))))
  GROUP BY a.id;
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE rp(ST_Difference(piezas.g, x.corte)) END AS g) FROM piezas LEFT JOIN monta x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
CREATE OR REPLACE TEMP MACRO falla3() AS TABLE
  SELECT id, rp(ST_Intersection(g, ab)) AS g2 FROM (SELECT id, g, rp(buf(buf(g, -getvariable('r')), getvariable('r'))) AS ab FROM piezas WHERE NOT ST_IsEmpty(g))
  WHERE ST_Area(ST_Intersection(g, ab)) < 0.975 * ST_Area(g)
     OR coalesce(list_max(list_transform(ST_Dump(ST_Difference(g, ab)), lambda x: ST_Area(x.geom))), 0) > getvariable('minimo') * 0.9;
CREATE OR REPLACE TEMP TABLE apendice2 AS FROM falla3();
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE x.g2 END AS g) FROM piezas LEFT JOIN apendice2 x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
CREATE OR REPLACE TEMP TABLE apendice3 AS FROM falla3();
CREATE OR REPLACE TEMP TABLE piezas_n AS SELECT piezas.* REPLACE (CASE WHEN x.id IS NULL THEN piezas.g ELSE x.g2 END AS g) FROM piezas LEFT JOIN apendice3 x ON x.id = piezas.id;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas_n;
-- (una pieza tan angosta como 2r, la apertura no se estabiliza: tras dos pasadas, la que siga fallando se
-- quita y su huella queda en quitadas.csv)
CREATE OR REPLACE TEMP TABLE sin_estabilizar AS SELECT id FROM falla3();
DELETE FROM piezas WHERE id IN (SELECT id FROM sin_estabilizar);
CREATE OR REPLACE TEMP TABLE piezas2 AS
  SELECT row_number() OVER (ORDER BY id, ST_Area(pg) DESC) AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT * EXCLUDE (g), g AS g, unnest(poligonos(g)) AS pg FROM piezas WHERE g IS NOT NULL AND NOT ST_IsEmpty(g))
  WHERE ST_GeometryType(pg) = 'POLYGON' AND (ST_Area(pg) >= getvariable('minimo') OR (prio >= 1000 AND ST_Area(pg) >= getvariable('minimo') / 4))
    AND NOT ST_IsEmpty(buf(pg, -getvariable('r') * 0.98));
CREATE OR REPLACE TEMP TABLE piezas AS SELECT * FROM piezas2;

-- Si después de todo queda un par a menos de sep (dos partes de una pieza que la apertura partió), la menor
-- se quita y se registra.
CREATE OR REPLACE TEMP TABLE pz_b AS SELECT id, buf(g, getvariable('sep')) AS bg FROM piezas;
CREATE OR REPLACE TEMP TABLE pz_par AS SELECT a.id AS ia, b.id AS ib FROM pz_b a JOIN piezas b ON ST_Intersects(a.bg, b.g);
CREATE OR REPLACE TEMP TABLE par_ultimo AS
  SELECT DISTINCT CASE WHEN ST_Area(a.g) < ST_Area(b.g) OR (ST_Area(a.g) = ST_Area(b.g) AND a.id > b.id) THEN a.id ELSE b.id END AS id
  FROM pz_par x JOIN piezas a ON a.id = x.ia JOIN piezas b ON b.id = x.ib
  WHERE a.id < b.id AND NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999);
CREATE OR REPLACE TEMP TABLE quitadas_ultimo AS SELECT g FROM piezas WHERE id IN (SELECT id FROM par_ultimo);
DELETE FROM piezas WHERE id IN (SELECT id FROM par_ultimo);

-- ── 17. Salida ────────────────────────────────────────────────────────────
COPY (
  SELECT id, tipo, tipo = 'afuera' AS afuera, fuente, manzana, pisos, reg, engrosada,
         concat_ws(' ', CASE WHEN reg = 'compuesta' THEN 'compuesta' END, CASE WHEN reg = 'repuesta' THEN 'repuesta' END,
                   CASE WHEN serrucho THEN 'serrucho' END, CASE WHEN cerrada THEN 'cierre' END) AS causa,
         area_original AS area_original_m2, ST_Area(g) AS area_m2, 'catastro-const-10.26' AS origen, ST_AsText(g) AS wkt
  FROM piezas ORDER BY id
) TO (getvariable('dir') || '/piezas.csv') (HEADER);

-- Huellas de 1 mm² o más que quedaron sin cubrir (algún vértice a más de contencion, los 0,3 mm de la
-- prueba 7, de toda pieza), con su causa
-- probable: el par final a menos de sep, el mínimo (la manzana no tiene pieza), la separación (hay una
-- pieza de otra manzana a menos de 2 sep) o la apertura.
CREATE OR REPLACE TEMP TABLE vo AS
  SELECT row_number() OVER () AS k, fid, v FROM (
    SELECT o.fid, unnest(ST_Dump(ST_Points(o.g))).geom AS v FROM orig o WHERE o.dentro AND o.area_m2 >= getvariable('minimo_huella'));
CREATE OR REPLACE TEMP TABLE vo_c AS
  SELECT v.k, v.v, p.g FROM (SELECT k, v, ST_Buffer(v, getvariable('contencion') * 1.1) AS c FROM vo) v JOIN piezas p ON ST_Intersects(v.c, p.g);
CREATE OR REPLACE TEMP TABLE vo_cerca AS SELECT DISTINCT k FROM vo_c WHERE ST_DWithin(v, g, getvariable('contencion'));
CREATE OR REPLACE TEMP TABLE lejos AS
  SELECT fid, count(*) AS vertices_lejos FROM vo WHERE k NOT IN (SELECT k FROM vo_cerca) GROUP BY fid;
CREATE OR REPLACE TEMP TABLE etq AS SELECT DISTINCT unnest(string_split(manzana, '+')) AS manzana FROM piezas WHERE tipo <> 'afuera';
CREATE OR REPLACE TEMP TABLE par_final AS
  SELECT ST_GeomFromText(wkt) AS g FROM read_csv(getvariable('dir') || '/quitadas-par.csv', types = {'manzana': 'VARCHAR', 'wkt': 'VARCHAR'})
  UNION ALL SELECT g FROM e3a WHERE id IN (SELECT id FROM siguen_cerca)
  UNION ALL SELECT g FROM quitadas_ultimo;
CREATE OR REPLACE TEMP TABLE q0 AS SELECT o.fid, o.manzana, o.pisos, o.area_m2, l.vertices_lejos, o.g, buf(o.g, 2 * getvariable('sep')) AS bg FROM orig o JOIN lejos l USING (fid);
CREATE OR REPLACE TEMP TABLE q_pieza AS SELECT q.fid, p.id, p.tipo, p.manzana, p.g FROM q0 q JOIN piezas p ON ST_Intersects(q.bg, p.g);
CREATE OR REPLACE TEMP TABLE q_cubre AS
  SELECT q.fid, rp(ST_Union_Agg(x.g)) AS u FROM q0 q JOIN q_pieza x USING (fid) WHERE ST_Intersects(x.g, q.g) GROUP BY q.fid;
CREATE OR REPLACE TEMP TABLE q_otra AS
  SELECT DISTINCT q.fid FROM q0 q JOIN q_pieza x USING (fid) WHERE x.tipo <> 'afuera' AND NOT list_contains(string_split(x.manzana, '+'), q.manzana);
CREATE OR REPLACE TEMP TABLE q_par AS SELECT DISTINCT q.fid FROM q0 q JOIN par_final f ON ST_Intersects(q.g, f.g);
CREATE OR REPLACE TEMP TABLE quitadas AS
  SELECT q.fid, q.manzana, q.pisos, q.area_m2, q.vertices_lejos, q.g,
    CASE WHEN c.u IS NULL THEN ST_Area(q.g) ELSE ST_Area(ST_Difference(q.g, c.u)) END AS area_sin_cubrir_m2,
    CASE WHEN q.fid IN (SELECT fid FROM q_par) THEN 'separacion'
         WHEN q.manzana NOT IN (SELECT manzana FROM etq) THEN 'minimo'
         WHEN q.fid IN (SELECT fid FROM q_otra) THEN 'separacion'
         ELSE 'apertura' END AS causa
  FROM q0 q LEFT JOIN q_cubre c USING (fid);
COPY (SELECT fid, manzana, pisos, area_m2, area_sin_cubrir_m2, vertices_lejos, causa, ST_AsText(g) AS wkt FROM quitadas ORDER BY fid)
  TO (getvariable('dir') || '/quitadas.csv') (HEADER);

COPY (
  SELECT (SELECT count(*) FROM e) AS entrada,
         (SELECT count(*) FROM cand) AS serruchos_probados, (SELECT count(*) FROM serrucho_ok) AS serruchos_aceptados,
         (SELECT count(*) FROM e3 WHERE cerrada) AS piezas_con_cierre_final,
         (SELECT count(*) FROM malos) AS retrocesos_finales, (SELECT count(*) FROM apendice) AS abiertas_al_final, (SELECT count(*) FROM siguen_cerca) AS quitadas_por_guarda_final,
         (SELECT coalesce(sum(ST_Area(extra)), 0) FROM agregado_ok) AS area_cierre_final_m2,
         (SELECT count(*) FROM e3) - (SELECT count(DISTINCT fuente || id) FROM piezas) AS bajo_el_minimo_aprox, (SELECT count(*) FROM tope_cierre) AS manzanas_sin_cierre_por_tope, (SELECT count(*) FROM ensanchar) AS piezas_con_ranura_ensanchada, (SELECT count(*) FROM par_ultimo) AS quitadas_por_par_ultimo, (SELECT count(*) FROM r3b) + (SELECT count(*) FROM r3b_2) AS repasos_3b, (SELECT count(*) FROM cont) AS contenidas_al_final, (SELECT count(*) FROM monta) AS resueltas_por_monta, (SELECT count(*) FROM alta_en_bloque) AS bloques_con_alta_recortada, (SELECT count(*) FROM apendice2) + (SELECT count(*) FROM apendice3) AS abiertas_repaso_final, (SELECT count(*) FROM sin_estabilizar) AS quitadas_sin_estabilizar,
         (SELECT count(*) FROM piezas) AS piezas,
         (SELECT count(*) FROM piezas WHERE tipo = 'bloque') AS piezas_bloque,
         (SELECT count(*) FROM piezas WHERE tipo = 'suelta') AS piezas_sueltas,
         (SELECT count(*) FROM piezas WHERE tipo = 'afuera') AS piezas_afuera,
         (SELECT count(*) FROM piezas WHERE engrosada) AS piezas_engrosadas,
         (SELECT sum(ST_NPoints(g)::BIGINT - 1 - ST_NumInteriorRings(g)) FROM piezas) AS vertices,
         (SELECT count(*) FROM quitadas) AS huellas_quitadas,
         (SELECT coalesce(sum(area_sin_cubrir_m2), 0) FROM quitadas) AS area_quitada_m2,
         (SELECT sum(area_m2) FROM orig WHERE dentro) AS area_huellas_m2
) TO (getvariable('dir') || '/etapa3.json') (FORMAT JSON);
