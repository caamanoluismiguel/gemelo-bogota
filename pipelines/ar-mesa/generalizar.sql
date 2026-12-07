-- Generalización de una localidad para «Bogotwin en tu mesa» (panel/ar/SINTESIS-LOCALIDADES.md §2).
-- La corre generalizar.mjs con DuckDB spatial sobre el caché de CONST.gpkg corte 10.26 (Catastro Bogotá,
-- UAECD, CC BY 4.0). Ninguna geometría sale de teselas z14, z15 ni z16.
--
-- Todo se hace en metros, en la proyección local de generar.mjs (equirectangular con origen en el centro
-- de la caja: x = (lon − lon0) · kx, y = (lat − lat0) · ky). Así cada milímetro de mesa es exacto en la
-- maqueta; en 9 km se separa de EPSG:3116 en menos de 0,01 %. Los parámetros llegan en metros reales
-- (generalizar.mjs los pasa de milímetros de mesa con la escala). Buffers CAP_FLAT, JOIN_MITRE, inglete 5.
--
-- Variables (SET VARIABLE): lon0 lat0 kx ky W H retiro codigo nivel umbral_pisos umbral_area c r patio
-- tol prec minimo afuera_pisos hitos limites salida originales resumen lon_w lon_e lat_s lat_n.
-- Niveles: E (cada construcción una por una, sin juntar por manzana: corren la prioridad, el engrosado,
-- la apertura, las rendijas y la simplificación de cobertura, porque sin eso La Candelaria no pasa las
-- pruebas 2 a 4 de la síntesis; ver panel/ar/PILOTO.md), M2 (dos franjas por manzana: 1 a 2 pisos y 3 al
-- umbral) y M1 (una franja por manzana).
LOAD spatial;
SET geometry_always_xy = true;
SET preserve_insertion_order = true;

CREATE OR REPLACE TEMP MACRO buf(g, d) AS ST_Buffer(g, d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
CREATE OR REPLACE TEMP MACRO aloc(g) AS ST_Affine(g, getvariable('kx'), 0, 0, getvariable('ky'),
  -getvariable('lon0') * getvariable('kx'), -getvariable('lat0') * getvariable('ky'));
CREATE OR REPLACE TEMP MACRO alonlat(g) AS ST_Affine(g, 1 / getvariable('kx'), 0, 0, 1 / getvariable('ky'),
  getvariable('lon0'), getvariable('lat0'));
-- Polígonos de una geometría cualquiera (lo que no es polígono se descarta).
CREATE OR REPLACE TEMP MACRO poligonos(g) AS list_transform(ST_Dump(ST_CollectionExtract(ST_MakeValid(g), 3)), lambda x: x.geom);
-- Rellena los huecos de menos de a m².
CREATE OR REPLACE TEMP MACRO sin_patios(p, a) AS ST_MakePolygon(ST_ExteriorRing(p),
  list_filter(list_transform(range(1, ST_NumInteriorRings(p) + 1), lambda i: ST_InteriorRingN(p, i)::GEOMETRY),
              lambda h: ST_Area(ST_MakePolygon(h)) >= a));

-- ── 1. Entrada ────────────────────────────────────────────────────────────
CREATE OR REPLACE TEMP TABLE caja AS
  SELECT ST_MakeEnvelope(-getvariable('W') / 2 + getvariable('retiro'), -getvariable('H') / 2 + getvariable('retiro'),
                         getvariable('W') / 2 - getvariable('retiro'), getvariable('H') / 2 - getvariable('retiro')) AS g;
CREATE OR REPLACE TEMP TABLE loc AS
  SELECT aloc(geom) AS g FROM ST_Read(getvariable('limites')) WHERE codigo = getvariable('codigo');
CREATE OR REPLACE TEMP TABLE hito AS SELECT aloc(ST_GeomFromText(getvariable('hitos'))) AS g;

CREATE OR REPLACE TEMP TABLE bruto AS
  SELECT k.fid, k.manzana, k.pisos, aloc(k.geom) AS g, aloc(k.pt) AS p
  FROM construcciones k
  WHERE k.x1 >= getvariable('lon_w') AND k.x0 <= getvariable('lon_e') AND k.y1 >= getvariable('lat_s') AND k.y0 <= getvariable('lat_n');

CREATE OR REPLACE TEMP TABLE ent AS
  WITH dentro_caja AS (
    SELECT b.fid, b.manzana, b.pisos, ST_Contains(l.g, b.p) AS dentro, ST_Intersection(b.g, caja.g) AS g
    FROM bruto b, caja, loc l, hito h
    WHERE ST_Contains(caja.g, b.p) AND (ST_IsEmpty(h.g) OR NOT ST_Intersects(h.g, b.p))
  )
  SELECT fid, manzana, pisos, dentro, pg AS g, ST_Area(pg) AS area
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM dentro_caja)
  WHERE ST_Area(pg) >= 0.5;

CREATE OR REPLACE TEMP TABLE quitadas_hito AS
  SELECT count(*) AS n FROM bruto b, caja, hito h WHERE ST_Contains(caja.g, b.p) AND NOT ST_IsEmpty(h.g) AND ST_Intersects(h.g, b.p);

-- Originales (las huellas que se generalizan): las pruebas comparan contra ellas.
COPY (SELECT fid, manzana, pisos, dentro, area AS area_m2, alonlat(g) AS geom FROM ent)
  TO (getvariable('originales')) WITH (FORMAT GDAL, DRIVER 'GeoJSONSeq', SRS 'EPSG:4326');

-- ── 2. Clasificar ─────────────────────────────────────────────────────────
-- Una por una: el umbral de pisos o de planta, la más alta de la localidad, y afuera de la localidad las
-- torres de afuera_pisos o más. En el nivel E todas van una por una.
CREATE OR REPLACE TEMP TABLE mas_alta AS
  SELECT fid FROM ent WHERE dentro ORDER BY pisos DESC, area DESC LIMIT 1;
CREATE OR REPLACE TEMP TABLE clas AS
  SELECT e.*,
    CASE WHEN NOT dentro THEN 'afuera'
         WHEN getvariable('nivel') = 'E' OR pisos >= getvariable('umbral_pisos') OR area >= getvariable('umbral_area')
              OR fid IN (SELECT fid FROM mas_alta) THEN 'suelta'
         ELSE 'bloque' END AS tipo,
    CASE WHEN getvariable('nivel') = 'M2' AND pisos >= 3 THEN 2 ELSE 1 END AS franja
  FROM ent e
  WHERE dentro OR pisos >= getvariable('afuera_pisos');

-- ── 3 y 4. Cierre por manzana y franja; patios chicos rellenos ─────────────
CREATE OR REPLACE TEMP TABLE bloques AS
  WITH moda AS (
    SELECT manzana, franja, arg_max(pisos, a) AS pisos
    FROM (SELECT manzana, franja, pisos, sum(area) AS a FROM clas WHERE tipo = 'bloque' GROUP BY ALL)
    GROUP BY ALL
  ), unidos AS (
    SELECT manzana, franja, sum(area) AS area_original, count(*) AS n_original,
           buf(buf(ST_Union_Agg(g), getvariable('c')), -getvariable('c')) AS g
    FROM clas WHERE tipo = 'bloque' GROUP BY ALL
  )
  SELECT u.manzana, u.franja, m.pisos, u.area_original, u.n_original, sin_patios(pg, getvariable('patio')) AS g
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM unidos) u JOIN moda m USING (manzana, franja);

-- Todas las piezas con su prioridad: lo alto manda. Sueltas y torres de afuera por pisos; luego los
-- bloques de 3 pisos o más; al final los de 1 a 2 pisos.
CREATE OR REPLACE TEMP TABLE p0 AS
  SELECT row_number() OVER () AS id, * FROM (
    SELECT fid::VARCHAR AS fuente, tipo, manzana, franja, pisos, area AS area_original, 1 AS n_original, g,
           1000 + pisos AS prio FROM clas WHERE tipo <> 'bloque'
    UNION ALL
    SELECT 'manzana ' || manzana, 'bloque', manzana, franja, pisos, area_original, n_original, g, franja AS prio FROM bloques
  );

-- ── 5. Prioridad ──────────────────────────────────────────────────────────
-- Cada pieza menos la unión de las que la tocan y mandan sobre ella (más prioridad, o igual y id menor).
-- Los pares que se tocan van primero a una tabla propia con ST_Intersects solo: si el filtro de prioridad
-- va en la misma consulta, DuckDB lo junta con la condición y deja el join espacial en un bucle anidado
-- (82 millones de pares en Kennedy, más de 20 minutos). Con la tabla aparte tarda menos de un segundo.
CREATE OR REPLACE TEMP MACRO pares_que_tocan(t) AS TABLE
  SELECT a.id AS ida, b.id AS idb FROM query_table(t) a JOIN query_table(t) b ON ST_Intersects(a.g, b.g);
CREATE OR REPLACE TEMP MACRO resolver(t, pt) AS TABLE
  WITH cortes AS (
    SELECT a.id, ST_MakeValid(ST_Union_Agg(b.g)) AS corte
    FROM query_table(pt) p JOIN query_table(t) a ON a.id = p.ida JOIN query_table(t) b ON b.id = p.idb
    WHERE p.ida <> p.idb AND (b.prio > a.prio OR (b.prio = a.prio AND b.id < a.id))
    GROUP BY a.id
  )
  SELECT a.* EXCLUDE (g), CASE WHEN c.corte IS NULL THEN a.g ELSE ST_Difference(a.g, c.corte) END AS g
  FROM query_table(t) a LEFT JOIN cortes c USING (id);

CREATE OR REPLACE TEMP TABLE t0 AS FROM pares_que_tocan('p0');
CREATE OR REPLACE TEMP TABLE p1r AS FROM resolver('p0', 't0');
CREATE OR REPLACE TEMP TABLE p1 AS
  SELECT row_number() OVER () AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM p1r) WHERE ST_Area(pg) > 0;

-- ── 7. Engrosar antes que borrar ─────────────────────────────────────────
-- Si el círculo inscrito tiene radio menor que r (0,2 mm de mesa), la pieza se dilata lo que falta
-- (con un 5 % de holgura para que la apertura no la deje en una raya).
CREATE OR REPLACE TEMP TABLE p2a AS
  SELECT * EXCLUDE (g), ST_MaximumInscribedCircle(g, getvariable('r') / 50).radius AS radio_mic, g AS g0
  FROM p1;
CREATE OR REPLACE TEMP TABLE p2b AS
  SELECT * EXCLUDE (g0, radio_mic), radio_mic < getvariable('r') * 1.05 AS engrosada,
         ST_MakeValid(CASE WHEN radio_mic < getvariable('r') * 1.05 THEN buf(g0, getvariable('r') * 1.05 - radio_mic) ELSE g0 END) AS g
  FROM p2a;
CREATE OR REPLACE TEMP TABLE t2 AS FROM pares_que_tocan('p2b');
CREATE OR REPLACE TEMP TABLE p2r AS FROM resolver('p2b', 't2');

-- ── 8. Apertura: quita picos y cuñas pegados a un bloque ─────────────────
CREATE OR REPLACE TEMP TABLE p3 AS
  SELECT row_number() OVER () AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT *, unnest(poligonos(buf(buf(g, -getvariable('r')), getvariable('r')))) AS pg FROM p2r)
  WHERE ST_Area(pg) > 0;

-- ── 9. Regularizar ────────────────────────────────────────────────────────
-- La pieza pasa a su rectángulo mínimo rotado si llena el 85 % o más de él, el área cambia 10 % o menos,
-- ninguna esquina del rectángulo se aleja más de 0,1 mm de la pieza y el rectángulo no pisa a otra pieza.
CREATE OR REPLACE TEMP TABLE rect AS
  SELECT id, ST_MinimumRotatedRectangle(g) AS rg FROM p3;
CREATE OR REPLACE TEMP TABLE rect_ok AS
  WITH cand AS (
    SELECT p.id, r.rg FROM p3 p JOIN rect r USING (id)
    WHERE ST_Area(r.rg) > 0 AND ST_Area(p.g) / ST_Area(r.rg) >= 0.85 AND (ST_Area(r.rg) - ST_Area(p.g)) / ST_Area(p.g) <= 0.10
      AND list_max(list_transform(ST_Dump(ST_Points(r.rg)), lambda q: ST_Distance(q.geom, p.g))) <= getvariable('r') / 2
  )
  SELECT * FROM cand;
-- (mismo cuidado: el join espacial solo, el filtro después)
CREATE OR REPLACE TEMP TABLE rect_toca AS
  SELECT c.id, o.id AS oid, c.rg, o.g FROM rect_ok c JOIN p3 o ON ST_Intersects(c.rg, o.g);
DELETE FROM rect_ok WHERE id IN (SELECT id FROM rect_toca WHERE oid <> id AND ST_Area(ST_Intersection(rg, g)) > 1e-6);
CREATE OR REPLACE TEMP TABLE p4 AS
  SELECT p.* EXCLUDE (g), r.id IS NOT NULL AS regularizada, coalesce(r.rg, p.g) AS g
  FROM p3 p LEFT JOIN rect_ok r USING (id);

-- ── 6. Rendijas entre piezas (después de engrosar y abrir, para que nada abra una rendija nueva) ──
-- Unión de todo y cierre de c: cada rendija que aparece se suma a la pieza más baja que la toca.
-- Cruza callejones y calles de menos de 2c (0,3 mm de mesa).
CREATE OR REPLACE TEMP TABLE todo AS SELECT ST_Union_Agg(g) AS u FROM p4;
CREATE OR REPLACE TEMP TABLE rendijas AS
  SELECT row_number() OVER () AS rid, pg AS g
  FROM (SELECT unnest(poligonos(ST_Difference(buf(buf(u, getvariable('c')), -getvariable('c')), u))) AS pg FROM todo)
  WHERE ST_Area(pg) > 1e-6;
CREATE OR REPLACE TEMP TABLE rendija_toca AS
  SELECT r.rid, p.id, p.pisos, r.g AS rg, p.g FROM rendijas r JOIN p4 p ON ST_Intersects(buf(r.g, 1e-3), p.g);
CREATE OR REPLACE TEMP TABLE asignadas AS
  SELECT rid, arg_min(id, pisos * 100000 + id) AS id FROM rendija_toca WHERE ST_DWithin(rg, g, 1e-3) GROUP BY rid;
CREATE OR REPLACE TEMP TABLE p5 AS
  WITH suma AS (SELECT a.id, ST_Union_Agg(r.g) AS extra, count(*) AS n FROM asignadas a JOIN rendijas r USING (rid) GROUP BY a.id)
  SELECT p.* EXCLUDE (g), coalesce(s.n, 0) AS rendijas,
         CASE WHEN s.extra IS NULL THEN p.g ELSE ST_Union(p.g, s.extra) END AS g
  FROM p4 p LEFT JOIN suma s USING (id);
-- Una rendija tocada por varias piezas puede dejar una pieza en dos partes unidas por un punto: se parte.
CREATE OR REPLACE TEMP TABLE p6 AS
  SELECT row_number() OVER () AS id, * EXCLUDE (id, g, pg), pg AS g
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM p5) WHERE ST_Area(pg) > 0;

-- ── 10. Simplificar sin abrir rendijas ────────────────────────────────────
-- ST_CoverageSimplify sobre todas las piezas a la vez: los bordes compartidos quedan intactos. Luego la
-- rejilla de 0,02 mm y ST_MakeValid.
CREATE OR REPLACE TEMP TABLE orden AS SELECT row_number() OVER (ORDER BY id) AS k, * FROM p6;
CREATE OR REPLACE TEMP TABLE simpl AS
  SELECT unnest(ST_Dump(ST_CoverageSimplify(list(g ORDER BY k), getvariable('tol'), true)), recursive := true) FROM orden;
CREATE OR REPLACE TEMP TABLE p7 AS
  SELECT o.* EXCLUDE (g), pg AS g
  FROM simpl s JOIN orden o ON o.k = s.path[1],
       LATERAL (SELECT unnest(poligonos(ST_ReducePrecision(s.geom, getvariable('prec')))) AS pg);

-- ── 11 y 12. Mínimo y salida ─────────────────────────────────────────────
CREATE OR REPLACE TEMP TABLE piezas AS
  SELECT row_number() OVER () AS id, * EXCLUDE (id) FROM (
    SELECT id, tipo, fuente, manzana, franja, pisos, area_original, n_original, engrosada, regularizada, rendijas, g FROM p7
  ) WHERE ST_Area(g) >= getvariable('minimo');

COPY (
  SELECT id, CASE WHEN tipo = 'bloque' THEN 'bloque' ELSE 'suelta' END AS tipo, tipo = 'afuera' AS afuera, fuente, manzana, franja, pisos,
         round(ST_Area(g), 2) AS area_real_m2, round(area_original, 2) AS area_original_m2, n_original, engrosada, regularizada, rendijas,
         'catastro-const-10.26' AS origen, alonlat(g) AS geom
  FROM piezas ORDER BY id
) TO (getvariable('salida')) WITH (FORMAT GDAL, DRIVER 'GeoJSONSeq', SRS 'EPSG:4326');

COPY (
  SELECT (SELECT count(*) FROM bruto) AS leidas_en_la_caja,
         (SELECT n FROM quitadas_hito) AS quitadas_por_hito,
         (SELECT count(*) FROM ent) AS huellas_en_la_caja,
         (SELECT count(*) FROM ent WHERE dentro) AS huellas_en_la_localidad,
         (SELECT count(*) FROM clas WHERE tipo = 'suelta') AS sueltas,
         (SELECT count(*) FROM clas WHERE tipo = 'afuera') AS torres_afuera,
         (SELECT count(*) FROM clas WHERE tipo = 'bloque') AS huellas_en_bloques,
         (SELECT count(*) FROM bloques) AS bloques_cerrados,
         (SELECT count(*) FROM p2b WHERE engrosada) AS engrosadas,
         (SELECT count(*) FROM p1) - (SELECT count(*) FROM p3) AS quitadas_por_la_apertura,
         (SELECT count(*) FROM rect_ok) AS regularizadas,
         (SELECT count(*) FROM rendijas) AS rendijas,
         (SELECT count(*) FROM p7) - (SELECT count(*) FROM piezas) AS bajo_el_minimo,
         (SELECT count(*) FROM piezas) AS piezas,
         (SELECT count(*) FROM piezas WHERE tipo = 'bloque') AS piezas_bloque,
         (SELECT sum(ST_NPoints(g)) FROM piezas) AS vertices,
         (SELECT fid FROM mas_alta) AS fid_mas_alta
) TO (getvariable('resumen')) WITH (FORMAT JSON);
