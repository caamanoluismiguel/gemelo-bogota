-- Generalización de una localidad, paso 16b (juntar lo suelto), una pasada: generalizar-cerrar.sql deja las
-- piezas y lo que falta de cada manzana (j_falta); aquí se arma y se comprueba una candidata por bloque que
-- crece o pieza nueva, con el cierre de juntar_f × contencion, y se guarda en j_todas. generalizar-salida.sql
-- elige una pasada por manzana. Variables: las de generalizar-cerrar.sql más juntar_f y pasada.
CREATE OR REPLACE TEMP TABLE j_base AS
  SELECT f.etiqueta, rp(ST_Union_Agg(p.g)) AS g FROM j_falta f JOIN piezas p ON p.manzana = f.etiqueta AND p.tipo = 'bloque' GROUP BY f.etiqueta;
-- cierre de lo que falta con el bloque, recortado a la envolvente; menos el bloque
CREATE OR REPLACE TEMP TABLE j_x AS
  SELECT f.etiqueta, f.a, b.g AS base,
         rp(ST_Difference(rp(ST_Intersection(rp(ST_SimplifyPreserveTopology(cerrar(ST_Union(f.falta, coalesce(b.g, 'POLYGON EMPTY'::GEOMETRY)), getvariable('juntar_f') * getvariable('contencion')),
                                                                               0.5 * getvariable('tol'))), f.env)),
                          coalesce(b.g, 'POLYGON EMPTY'::GEOMETRY))) AS x
  FROM j_falta f LEFT JOIN j_base b USING (etiqueta);
-- las otras piezas cerca (todo lo que no es bloque de esa manzana), dilatadas sep
CREATE OR REPLACE TEMP TABLE j_xb AS SELECT etiqueta, buf(x, 2 * getvariable('sep') + 2 * getvariable('r')) AS bx FROM j_x WHERE NOT ST_IsEmpty(x);
CREATE OR REPLACE TEMP TABLE j_otras AS
  SELECT x.etiqueta, p.id FROM j_xb x JOIN piezas p ON ST_Intersects(x.bx, p.g) WHERE NOT (p.tipo = 'bloque' AND p.manzana = x.etiqueta);
CREATE OR REPLACE TEMP TABLE j_corte AS
  SELECT o.etiqueta, rp(ST_Union_Agg(rp(buf(p.g, getvariable('sep'))))) AS corte FROM j_otras o JOIN piezas p ON p.id = o.id GROUP BY o.etiqueta;
CREATE OR REPLACE TEMP TABLE j_partes AS
  SELECT row_number() OVER () AS k, etiqueta, a, base, pg AS g FROM (
    SELECT x.etiqueta, x.a, x.base, unnest(poligonos(rp(CASE WHEN c.corte IS NULL THEN x.x ELSE ST_Difference(x.x, c.corte) END))) AS pg
    FROM j_x x LEFT JOIN j_corte c USING (etiqueta) WHERE NOT ST_IsEmpty(x.x))
  WHERE ST_Area(pg) > 0.01;
-- parte que toca un bloque de su manzana: se suma al más grande que toca
CREATE OR REPLACE TEMP TABLE j_toca AS
  SELECT k.k, arg_max(p.id, ST_Area(p.g)) AS id FROM j_partes k JOIN piezas p ON p.manzana = k.etiqueta AND p.tipo = 'bloque' AND ST_DWithin(k.g, p.g, 2 * getvariable('rejilla'))
  GROUP BY k.k;
-- bloques que crecen: lo agregado se aleja sep de toda otra pieza (también de los otros bloques de su
-- manzana), y queda lo que aguanta la apertura de r, más el bloque de antes
CREATE OR REPLACE TEMP TABLE j_crece0 AS
  SELECT p.id, p.manzana AS etiqueta, p.pisos, p.engrosada, rp(p.g) AS b, rp(ST_Union_Agg(k.g)) AS add
  FROM j_toca t JOIN j_partes k USING (k) JOIN piezas p ON p.id = t.id GROUP BY p.id, p.manzana, p.pisos, p.engrosada, p.g;
CREATE OR REPLACE TEMP TABLE j_crece_b AS SELECT id, buf(add, getvariable('sep')) AS bg FROM j_crece0;
CREATE OR REPLACE TEMP TABLE j_crece_par AS SELECT c.id, p.id AS pid FROM j_crece_b c JOIN piezas p ON ST_Intersects(c.bg, p.g) WHERE p.id <> c.id;
CREATE OR REPLACE TEMP TABLE j_crece_corte AS
  SELECT x.id, rp(ST_Union_Agg(rp(buf(p.g, getvariable('sep'))))) AS corte FROM j_crece_par x JOIN piezas p ON p.id = x.pid GROUP BY x.id;
CREATE OR REPLACE TEMP TABLE j_cand AS
  SELECT c.id, c.etiqueta, c.pisos, c.engrosada, false AS nueva,
         simpl_j(rp(ST_Union(rp(abrir_r(rp(ST_Union(c.b, rp(CASE WHEN k.corte IS NULL THEN c.add ELSE ST_Difference(c.add, k.corte) END))))), c.b))) AS g
  FROM j_crece0 c LEFT JOIN j_crece_corte k USING (id);
-- partes solas: piezas nuevas a la altura con más huella de la manzana. Las de menos del mínimo de una manzana
-- se juntan en una sola: la más grande crece hasta sumar el área de todas (y al menos el mínimo).
CREATE OR REPLACE TEMP TABLE j_solas AS
  SELECT k.k, k.etiqueta, a.pisos, k.g, ST_Area(k.g) AS area FROM j_partes k JOIN j_alto a USING (etiqueta) WHERE k.k NOT IN (SELECT k FROM j_toca);
CREATE OR REPLACE TEMP TABLE j_nuevas AS
  SELECT -(getvariable('pasada') * 10000000 + k) AS id, etiqueta, pisos, g AS g0, area AS meta FROM j_solas WHERE area >= getvariable('minimo')
  UNION ALL
  SELECT -(getvariable('pasada') * 10000000 + arg_max(k, area)) AS id, etiqueta, any_value(pisos) AS pisos, arg_max(g, area) AS g0, sum(area) AS meta
  FROM j_solas WHERE area < getvariable('minimo') GROUP BY etiqueta;
-- (meta: lo que le falta a la manzana para el 100 % de sus huellas, sin pasar del área de las partes; al
-- menos el mínimo)
CREATE OR REPLACE TEMP TABLE j_nuevas_m AS
  SELECT n.* REPLACE (greatest(getvariable('minimo') * 1.02, least(n.meta, f.a - coalesce(b.a, 0))) AS meta)
  FROM j_nuevas n JOIN j_falta f USING (etiqueta) LEFT JOIN j_antes b USING (etiqueta);
CREATE OR REPLACE TEMP TABLE j_nuevas AS SELECT * FROM j_nuevas_m;
-- (al ancho mínimo y luego a la meta: A + P d + 4 d² = meta)
CREATE OR REPLACE TEMP TABLE j_nuevas1 AS
  SELECT id, etiqueta, pisos, g0, meta, CASE WHEN mic_j(g0) < getvariable('r') * 1.05 THEN buf(g0, getvariable('r') * 1.05 - mic_j(g0)) ELSE g0 END AS g1 FROM j_nuevas;
CREATE OR REPLACE TEMP TABLE j_nuevas2 AS
  SELECT id, etiqueta, pisos, g0, CASE WHEN ST_Area(g1) < meta
    THEN buf(g1, 1.03 * (-ST_Perimeter(g1) + sqrt(ST_Perimeter(g1) ^ 2 + 16 * (meta - ST_Area(g1)))) / 8) ELSE g1 END AS g2
  FROM j_nuevas1;
CREATE OR REPLACE TEMP TABLE j_nb AS SELECT id, buf(g2, getvariable('sep')) AS bg FROM j_nuevas2;
CREATE OR REPLACE TEMP TABLE j_npar AS SELECT n.id, p.id AS pid FROM j_nb n JOIN piezas p ON ST_Intersects(n.bg, p.g);
CREATE OR REPLACE TEMP TABLE j_nuevas3 AS
  SELECT n.id, n.etiqueta, n.pisos, n.g0,
         simpl_j(rp(mayor(rp(abrir_r(rp(ST_Difference(n.g2, coalesce((SELECT rp(ST_Union_Agg(rp(buf(p.g, getvariable('sep'))))) FROM j_npar x JOIN piezas p ON p.id = x.pid WHERE x.id = n.id), 'POLYGON EMPTY'::GEOMETRY)))))))) AS g
  FROM j_nuevas2 n;
CREATE OR REPLACE TEMP TABLE j_c AS
  SELECT id, etiqueta, pisos, engrosada, nueva, g FROM j_cand WHERE NOT nueva
  UNION ALL
  SELECT n.id, n.etiqueta, n.pisos, NOT ST_Equals(n.g, n.g0) AS engrosada, true AS nueva, n.g FROM j_nuevas3 n WHERE n.g IS NOT NULL AND NOT ST_IsEmpty(n.g);
DELETE FROM j_c WHERE g IS NULL OR ST_IsEmpty(g) OR ST_GeometryType(g) <> 'POLYGON';
-- comprobar cada candidata con las reglas de las pruebas
CREATE OR REPLACE TEMP TABLE j_cb AS SELECT id, buf(g, getvariable('sep')) AS bg FROM j_c;
CREATE OR REPLACE TEMP TABLE j_cpar AS SELECT c.id, p.id AS pid FROM j_cb c JOIN piezas p ON ST_Intersects(c.bg, p.g) WHERE p.id <> c.id;
CREATE OR REPLACE TEMP TABLE j_mal4 AS
  SELECT DISTINCT c.id FROM j_cpar x JOIN j_c c ON c.id = x.id JOIN piezas p ON p.id = x.pid
  WHERE (NOT ST_Intersects(c.g, p.g) AND ST_DWithin(c.g, p.g, getvariable('sep') * 0.999)) OR (ST_Intersects(c.g, p.g) AND ST_Area(ST_Intersection(c.g, p.g)) > getvariable('minimo') * 0.001);
CREATE OR REPLACE TEMP TABLE j_v AS
  SELECT row_number() OVER () AS kv, id, v FROM (SELECT c.id, unnest(ST_Dump(ST_Points(c.g))).geom AS v FROM j_c c WHERE NOT c.engrosada);
CREATE OR REPLACE TEMP TABLE j_vc AS
  SELECT DISTINCT v.kv FROM (SELECT kv, v, ST_Buffer(v, getvariable('contencion') * 1.1) AS cb FROM j_v) v JOIN orig o ON ST_Intersects(v.cb, o.g)
  WHERE ST_DWithin(v.v, o.g, 0.995 * getvariable('contencion'));
CREATE OR REPLACE TEMP TABLE j_mal7 AS SELECT DISTINCT id FROM j_v WHERE kv NOT IN (SELECT kv FROM j_vc);
CREATE OR REPLACE TEMP TABLE j_mal8 AS
  SELECT DISTINCT c.id FROM j_c c JOIN altas a ON ST_Intersects(c.g, a.g) WHERE ST_Contains(c.g, ST_PointOnSurface(a.g));
CREATE OR REPLACE TEMP TABLE j_ok AS
  WITH f AS (
    SELECT id, etiqueta, pisos, engrosada, nueva, g, rp(abrir_r(g)) AS ab, rp(cerrar(g, getvariable('cierre'))) AS cg FROM j_c
    WHERE id NOT IN (SELECT id FROM j_mal4) AND id NOT IN (SELECT id FROM j_mal7) AND id NOT IN (SELECT id FROM j_mal8)
      AND NOT ST_IsEmpty(buf(g, -getvariable('r'))) AND ST_Area(g) >= getvariable('minimo'))
  SELECT id, etiqueta, pisos, engrosada, nueva, g FROM f
  WHERE ST_Area(ST_Intersection(g, ab)) >= 0.975 * ST_Area(g)
    AND coalesce(list_max(list_transform(ST_Dump(ST_Difference(g, ab)), lambda x: ST_Area(x.geom))), 0) <= 0.9 * getvariable('minimo')
    AND ST_Area(cg) - ST_Area(g) <= 0.028 * ST_Area(g)
    AND coalesce(list_max(list_transform(ST_Dump(ST_Difference(cg, g)), lambda x: ST_Area(x.geom))), 0) <= 0.9 * getvariable('minimo');
-- (con el porqué de las que no pasan: trabajo/<id>/juntar.csv)
INSERT INTO j_todas
  SELECT getvariable('pasada'), c.id, c.etiqueta, c.pisos, c.engrosada, c.nueva, c.id IN (SELECT id FROM j_ok),
    ST_Area(c.g) - coalesce(ST_Area(p.g), 0), ST_Area(c.g), coalesce(ST_Area(p.g), 0),
    concat_ws(' ', CASE WHEN c.id IN (SELECT id FROM j_mal4) THEN 'p4' END, CASE WHEN c.id IN (SELECT id FROM j_mal7) THEN 'p7' END,
      CASE WHEN c.id IN (SELECT id FROM j_mal8) THEN 'p8' END, CASE WHEN ST_IsEmpty(buf(c.g, -getvariable('r'))) THEN 'p2' END,
      CASE WHEN ST_Area(c.g) < getvariable('minimo') THEN 'minimo' END,
      CASE WHEN c.id NOT IN (SELECT id FROM j_ok) AND c.id NOT IN (SELECT id FROM j_mal4) AND c.id NOT IN (SELECT id FROM j_mal7) AND c.id NOT IN (SELECT id FROM j_mal8)
           AND ST_Area(c.g) >= getvariable('minimo') AND NOT ST_IsEmpty(buf(c.g, -getvariable('r'))) THEN 'p3/p3b' END), c.g
  FROM j_c c LEFT JOIN piezas p ON p.id = c.id;
