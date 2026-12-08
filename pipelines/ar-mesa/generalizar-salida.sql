-- Generalización de una localidad, final: elección del paso 16b (juntar lo suelto) y paso 17 (salida). Corre
-- en la misma sesión que generalizar-cerrar.sql y las pasadas de generalizar-juntar.sql.
-- ── 16b (elección). Una pasada por manzana ────────────────────────────────
-- Lo juntado no lleva la manzana sobre tope_patio (115 %) de sus huellas, el mismo tope de los patios
-- rellenos. Una manzana que estaba bajo el 90 % vuelve a la mejor banda de la prueba 6 que alcance: entre 90 y
-- 119,5 % si puede, y si no entre 75 y 134 % (una pieza nueva mide al menos el mínimo, y en una manzana chica eso
-- pasa del 115 %). Cada manzana toma la pasada de mejor banda y, entre esas, la que más área devuelve (todas sus
-- candidatas que pasaron las reglas); si ninguna cabe entera, de la pasada que menos suma entran en orden
-- (primero los bloques que crecen, de la que más gana a la que menos) mientras quepan.
CREATE OR REPLACE TEMP MACRO banda(x) AS CASE WHEN x BETWEEN 0.9 AND 1.195 THEN 2 WHEN x BETWEEN 0.75 AND 1.34 THEN 1 ELSE 0 END;
CREATE OR REPLACE TEMP TABLE j_tot AS
  SELECT t.pasada, t.etiqueta, sum(t.gana) AS gana, any_value(h.a) AS huellas, any_value(coalesce(b.a, 0)) AS antes,
         any_value(coalesce(b.a, 0)) < 0.9 * any_value(h.a) AS rescate
  FROM j_todas t JOIN j_h h USING (etiqueta) LEFT JOIN j_antes b USING (etiqueta) WHERE t.ok GROUP BY t.pasada, t.etiqueta;
CREATE OR REPLACE TEMP TABLE j_tot2 AS
  SELECT *, CASE WHEN rescate THEN 1.195 ELSE getvariable('patio_tope') END * huellas AS tope, banda((antes + gana) / huellas) AS banda
  FROM j_tot;
CREATE OR REPLACE TEMP TABLE j_elige AS
  SELECT etiqueta, arg_max(pasada, banda * 1e9 + gana * 10 - pasada) AS pasada FROM j_tot2
  WHERE antes + gana <= tope OR (rescate AND banda >= 1 AND banda >= banda(antes / huellas)) GROUP BY etiqueta;
CREATE OR REPLACE TEMP TABLE j_ok AS
  SELECT t.id, t.etiqueta, t.pisos, t.engrosada, t.nueva, t.g, t.gana FROM j_todas t JOIN j_elige e USING (etiqueta, pasada) WHERE t.ok;
CREATE OR REPLACE TEMP TABLE j_resto AS
  SELECT t.*, x.tope, x.antes FROM j_todas t JOIN (SELECT etiqueta, arg_min(pasada, gana) AS pasada, any_value(tope) AS tope, any_value(antes) AS antes FROM j_tot2 GROUP BY etiqueta) x USING (etiqueta, pasada)
  WHERE t.ok AND t.etiqueta NOT IN (SELECT etiqueta FROM j_elige);
CREATE OR REPLACE TEMP TABLE j_acum AS
  SELECT id, etiqueta, pisos, engrosada, nueva, g, gana, tope, antes,
         sum(gana) OVER (PARTITION BY etiqueta ORDER BY nueva, gana DESC, id ROWS UNBOUNDED PRECEDING) AS acum
  FROM j_resto;
INSERT INTO j_ok SELECT id, etiqueta, pisos, engrosada, nueva, g, gana FROM j_acum WHERE antes + acum <= tope;
-- Tope de la localidad (prueba 6: entera entre 97 y 110 % de sus huellas): lo juntado no la lleva sobre
-- 108,5 %. Entran primero las manzanas que estaban bajo el 90 %, y luego de la más baja a la más alta.
CREATE OR REPLACE TEMP TABLE j_global AS
  SELECT (SELECT sum(area_m2) FROM orig WHERE dentro) AS huellas, (SELECT sum(ST_Area(g)) FROM piezas WHERE tipo <> 'afuera') AS piezas;
CREATE OR REPLACE TEMP TABLE j_orden AS
  WITH e AS (SELECT k.etiqueta, sum(k.gana) AS gana, any_value(h.a) AS huellas, any_value(coalesce(b.a, 0)) AS antes
             FROM j_ok k JOIN j_h h USING (etiqueta) LEFT JOIN j_antes b USING (etiqueta) GROUP BY k.etiqueta)
  SELECT etiqueta, sum(gana) OVER (ORDER BY antes >= 0.9 * huellas, antes / huellas, etiqueta ROWS UNBOUNDED PRECEDING) AS acum FROM e;
DELETE FROM j_ok WHERE etiqueta IN (SELECT o.etiqueta FROM j_orden o, j_global gl WHERE gl.piezas + o.acum > 1.085 * gl.huellas);
-- dos candidatas que quedan a menos de sep o se montan: se queda la que más gana
CREATE OR REPLACE TEMP TABLE j_okb AS SELECT id, buf(g, getvariable('sep')) AS bg FROM j_ok;
CREATE OR REPLACE TEMP TABLE j_choque AS
  SELECT DISTINCT CASE WHEN ga < gb OR (ga = gb AND ia > ib) THEN ia ELSE ib END AS id FROM (
    SELECT a.id AS ia, b.id AS ib, ST_Area(a.g) - coalesce((SELECT ST_Area(g) FROM piezas WHERE id = a.id), 0) AS ga,
           ST_Area(b.g) - coalesce((SELECT ST_Area(g) FROM piezas WHERE id = b.id), 0) AS gb
    FROM j_okb x JOIN j_ok a ON a.id = x.id JOIN j_ok b ON ST_Intersects(x.bg, b.g)
    WHERE a.id < b.id AND ((NOT ST_Intersects(a.g, b.g) AND ST_DWithin(a.g, b.g, getvariable('sep') * 0.999)) OR (ST_Intersects(a.g, b.g) AND ST_Area(ST_Intersection(a.g, b.g)) > getvariable('minimo') * 0.001)));
DELETE FROM j_ok WHERE id IN (SELECT id FROM j_choque);
COPY (SELECT t.pasada, t.id, t.etiqueta, t.nueva, t.engrosada, t.ok, k.id IS NOT NULL AND e.etiqueta IS NOT NULL AND (e.pasada = t.pasada) AS elegida, t.area, t.area_antes,
             CASE WHEN NOT t.ok THEN t.motivo WHEN k.id IS NOT NULL THEN '' WHEN t.id IN (SELECT id FROM j_choque) THEN 'choque' WHEN e.etiqueta IS NULL THEN 'tope' WHEN e.pasada <> t.pasada THEN 'otra pasada' ELSE 'tope' END AS motivo, ST_AsText(t.g) AS wkt
      FROM j_todas t LEFT JOIN j_ok k ON k.id = t.id AND k.etiqueta = t.etiqueta LEFT JOIN j_elige e ON e.etiqueta = t.etiqueta ORDER BY t.etiqueta, t.pasada, t.id)
  TO (getvariable('dir') || '/juntar.csv') (HEADER);
CREATE OR REPLACE TEMP TABLE piezas_n AS
  SELECT piezas.* REPLACE (coalesce(k.g, piezas.g) AS g), k.id IS NOT NULL AS juntada FROM piezas LEFT JOIN j_ok k ON k.id = piezas.id
  UNION ALL BY NAME
  SELECT 0 AS id, 'juntada' AS fuente, 'bloque' AS tipo, k.etiqueta AS manzana, k.pisos, 1 AS prio, 0 AS area_original, 0 AS n_original, 'juntada' AS reg,
         0 AS vertices_simpl, k.engrosada, false AS serrucho, false AS cerrada, true AS juntada, k.g
  FROM j_ok k WHERE k.nueva;
CREATE OR REPLACE TEMP TABLE piezas AS SELECT row_number() OVER (ORDER BY id = 0, id) AS id, * EXCLUDE (id) FROM piezas_n;

-- (GEOS: el cierre de un polígono menos el mismo polígono a veces da el polígono entero cuando el cierre lo
-- devuelve con un pelo de diferencia en los decimales; la prueba 3b lo mide sin rejilla. Un anillo que cae en
-- eso se escribe al revés, que es la misma pieza y no tropieza.)
CREATE OR REPLACE TEMP TABLE num3b AS
  SELECT id FROM piezas
  WHERE ST_Area(ST_Difference(cerrar(g, getvariable('cierre')), g)) > 0.03 * ST_Area(g)
    AND ST_Area(ST_Difference(rp(cerrar(g, getvariable('cierre'))), g)) <= 0.03 * ST_Area(g);
UPDATE piezas SET g = ST_Reverse(g) WHERE id IN (SELECT id FROM num3b);
-- (lo mismo con la apertura de la prueba 3: en Suba sur, ST_Intersection(g, apertura) daba vacío en un bloque
-- de 4.284 m² con la apertura entera; con el anillo al revés da la pieza completa)
CREATE OR REPLACE TEMP TABLE num3 AS
  WITH a AS (SELECT id, g, ST_Reverse(g) AS gr FROM piezas)
  SELECT id FROM a
  WHERE TRY(ST_Area(ST_Intersection(g, buf(buf(g, -getvariable('r')), getvariable('r'))))) < 0.97 * ST_Area(g)
    AND TRY(ST_Area(ST_Intersection(gr, buf(buf(gr, -getvariable('r')), getvariable('r'))))) >= 0.97 * ST_Area(g)
    AND TRY(ST_Area(ST_Difference(cerrar(gr, getvariable('cierre')), gr))) <= 0.03 * ST_Area(g);
UPDATE piezas SET g = ST_Reverse(g) WHERE id IN (SELECT id FROM num3);

-- Último repaso de la prueba 3b, para lo que dejaron los repasos de después del 16 (contención, montadas y
-- apertura final): una pieza a la que el cierre de r_cierre todavía le agrega más del 3 % se cambia por su
-- cierre, si así no se acerca a menos de sep de otra pieza, no deja un vértice de bloque a más de contencion de
-- las huellas y aguanta la apertura (pruebas 2, 3, 4 y 7). Si no, queda como estaba.
-- (lo que agrega el cierre se recorta a las huellas dilatadas 0,98 × contencion, como en el 16b)
CREATE OR REPLACE TEMP MACRO cerrar_contenido(u) AS rp(ST_Union(rp(ST_Intersection(rp(cerrar(u, getvariable('cierre'))),
  coalesce((SELECT rp(ST_Buffer(rp(ST_Union_Agg(rp(o.g))), 0.98 * getvariable('contencion'), 1)) FROM orig o WHERE ST_DWithin(o.g, u, 2 * getvariable('cierre'))), u))), u));
CREATE OR REPLACE TEMP TABLE f3b AS
  SELECT id, tipo, engrosada, g, cerrar_contenido(g) AS g2 FROM piezas
  WHERE ST_Area(ST_Difference(cerrar(g, getvariable('cierre')), g)) > 0.03 * ST_Area(g);
CREATE OR REPLACE TEMP TABLE f3b_mal AS
  SELECT DISTINCT f.id FROM f3b f JOIN piezas p ON p.id <> f.id AND ST_DWithin(f.g2, p.g, getvariable('sep'))
  WHERE (NOT ST_Intersects(f.g2, p.g) AND ST_DWithin(f.g2, p.g, getvariable('sep') * 0.999)) OR (ST_Intersects(f.g2, p.g) AND ST_Area(ST_Intersection(f.g2, p.g)) > getvariable('minimo') * 0.001)
  UNION
  SELECT id FROM (SELECT f.id, unnest(ST_Dump(ST_Points(f.g2))).geom AS v FROM f3b f WHERE f.tipo = 'bloque' AND NOT f.engrosada) x
  WHERE NOT EXISTS (SELECT 1 FROM orig o WHERE ST_DWithin(x.v, o.g, 0.995 * getvariable('contencion')))
  UNION
  SELECT id FROM f3b WHERE ST_IsEmpty(buf(g2, -getvariable('r'))) OR ST_GeometryType(g2) <> 'POLYGON'
    OR ST_Area(ST_Intersection(g2, rp(abrir_r(g2)))) < 0.975 * ST_Area(g2)
    OR ST_Area(ST_Difference(cerrar(g2, getvariable('cierre')), g2)) > 0.028 * ST_Area(g2);
UPDATE piezas SET g = (SELECT g2 FROM f3b WHERE f3b.id = piezas.id) WHERE id IN (SELECT id FROM f3b) AND id NOT IN (SELECT id FROM f3b_mal);
-- Si su cierre no sirve y toca otro bloque de su manzana con la misma altura, se junta con él y se cierra (la
-- misma regla del 16b: una sola pieza por manzana y altura), con las mismas comprobaciones.
CREATE OR REPLACE TEMP TABLE f3u AS
  SELECT f.id, arg_max(p.id, ST_Area(p.g)) AS nid FROM f3b f JOIN piezas q ON q.id = f.id
  JOIN piezas p ON p.id <> f.id AND p.tipo = 'bloque' AND q.tipo = 'bloque' AND p.manzana = q.manzana AND p.pisos = q.pisos AND ST_DWithin(p.g, q.g, 2 * getvariable('rejilla'))
  WHERE f.id IN (SELECT id FROM f3b_mal) GROUP BY f.id;
CREATE OR REPLACE TEMP TABLE f3u2 AS
  SELECT u.id, u.nid, n.engrosada OR q.engrosada AS engrosada, cerrar_contenido(rp(ST_Union(q.g, n.g))) AS g2
  FROM f3u u JOIN piezas q ON q.id = u.id JOIN piezas n ON n.id = u.nid;
CREATE OR REPLACE TEMP TABLE f3u_mal AS
  SELECT DISTINCT f.id FROM f3u2 f JOIN piezas p ON p.id <> f.id AND p.id <> f.nid AND ST_DWithin(f.g2, p.g, getvariable('sep'))
  WHERE (NOT ST_Intersects(f.g2, p.g) AND ST_DWithin(f.g2, p.g, getvariable('sep') * 0.999)) OR (ST_Intersects(f.g2, p.g) AND ST_Area(ST_Intersection(f.g2, p.g)) > getvariable('minimo') * 0.001)
  UNION
  SELECT id FROM (SELECT f.id, unnest(ST_Dump(ST_Points(f.g2))).geom AS v FROM f3u2 f WHERE NOT f.engrosada) x
  WHERE NOT EXISTS (SELECT 1 FROM orig o WHERE ST_DWithin(x.v, o.g, 0.995 * getvariable('contencion')))
  UNION
  SELECT id FROM f3u2 WHERE ST_IsEmpty(buf(g2, -getvariable('r'))) OR ST_GeometryType(g2) <> 'POLYGON'
    OR ST_Area(ST_Intersection(g2, rp(abrir_r(g2)))) < 0.975 * ST_Area(g2)
    OR ST_Area(ST_Difference(cerrar(g2, getvariable('cierre')), g2)) > 0.028 * ST_Area(g2)
  UNION
  -- (una pieza no se junta dos veces en la misma pasada)
  SELECT a.id FROM f3u2 a JOIN f3u2 b ON a.id > b.id AND (a.nid = b.nid OR a.nid = b.id OR a.id = b.nid);
UPDATE piezas SET g = (SELECT g2 FROM f3u2 WHERE f3u2.nid = piezas.id AND f3u2.id NOT IN (SELECT id FROM f3u_mal)),
                  engrosada = (SELECT f3u2.engrosada FROM f3u2 WHERE f3u2.nid = piezas.id AND f3u2.id NOT IN (SELECT id FROM f3u_mal))
  WHERE id IN (SELECT nid FROM f3u2 WHERE id NOT IN (SELECT id FROM f3u_mal));
DELETE FROM piezas WHERE id IN (SELECT id FROM f3u2 WHERE id NOT IN (SELECT id FROM f3u_mal));

-- (GEOS: en unas pocas piezas la intersección o la diferencia con su apertura lanza TopologyException, porque
-- la apertura de inglete cruza la pieza en una esquina aguda casi en el mismo punto; la prueba 3 lo mide sin
-- rejilla y se cae. Esas piezas se pasan a una rejilla de 2 mm, o de 5 mm, la primera con la que las pruebas 3 y
-- 3b se pueden medir y pasan. En Ciudad Bolívar fue una pieza compuesta de 1.941 m².)
CREATE OR REPLACE TEMP MACRO mide3(g) AS
  TRY(ST_Area(ST_Intersection(g, buf(buf(g, -getvariable('r')), getvariable('r')))) / ST_Area(g)
      + 0 * ST_Area(ST_Difference(g, buf(buf(g, -getvariable('r')), getvariable('r'))))
      + 0 * ST_Area(ST_Difference(cerrar(g, getvariable('cierre')), g)));
CREATE OR REPLACE TEMP MACRO mide3b(g) AS TRY(ST_Area(ST_Difference(cerrar(g, getvariable('cierre')), g)) / ST_Area(g));
CREATE OR REPLACE TEMP TABLE f_geos AS
  WITH a AS (SELECT id, g FROM piezas WHERE mide3(g) IS NULL),
       b AS (SELECT id, k, ST_ReducePrecision(g, k * getvariable('rejilla')) AS g2 FROM a, (VALUES (2), (5)) v(k))
  SELECT id, arg_min(g2, k) AS g2 FROM b
  WHERE ST_GeometryType(g2) = 'POLYGON' AND mide3(g2) >= 0.97 AND mide3b(g2) <= 0.03 GROUP BY id;
UPDATE piezas SET g = (SELECT g2 FROM f_geos WHERE f_geos.id = piezas.id) WHERE id IN (SELECT id FROM f_geos);

-- ── 17. Salida ────────────────────────────────────────────────────────────
COPY (
  SELECT id, tipo, tipo = 'afuera' AS afuera, fuente, manzana, pisos, reg, engrosada,
         concat_ws(' ', CASE WHEN reg = 'compuesta' THEN 'compuesta' END, CASE WHEN reg = 'repuesta' THEN 'repuesta' END,
                   CASE WHEN serrucho THEN 'serrucho' END, CASE WHEN cerrada THEN 'cierre' END, CASE WHEN juntada THEN 'juntada' END) AS causa,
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
         (SELECT count(*) FROM j_falta) AS manzanas_con_faltante, (SELECT count(*) FROM j_c) AS juntadas_probadas,
         (SELECT count(*) FROM piezas WHERE juntada AND reg <> 'juntada') AS bloques_que_crecen_al_juntar, (SELECT count(*) FROM piezas WHERE reg = 'juntada') AS piezas_juntadas_nuevas,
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
