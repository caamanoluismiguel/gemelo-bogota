-- Generalización de una localidad para «Bogotwin en tu mesa», primera etapa: pasos 1 a 6 de
-- panel/ar/REPLAN-LOCALIDADES.md §4.2 (manda sobre SINTESIS-LOCALIDADES.md §2). Las otras etapas son la
-- regularización (paso 7, regularizar.mjs), generalizar-separar.sql (pasos 8 a 13) y
-- generalizar-cerrar.sql (pasos 14 a 17). Las corre generalizar.mjs con DuckDB spatial sobre el caché de
-- CONST.gpkg corte 10.26 (Catastro Bogotá, UAECD, CC BY 4.0). Ninguna geometría sale de teselas.
--
-- Todo va en metros, en la proyección local de generar.mjs (equirectangular con origen en el centro de la
-- caja: x = (lon − lon0) · kx, y = (lat − lat0) · ky): cada milímetro de mesa es exacto en la maqueta.
-- Toda superposición se hace sobre una rejilla de 1 mm (ST_ReducePrecision), y la salida entre etapas va en
-- WKT con precisión completa: sin eso la prueba 4 veía bordes corridos un centímetro.
--
-- Niveles: E (La Candelaria: cada construcción una por una) y M (un bloque regularizado por manzana; torres
-- y construcciones grandes una por una, con sus partes unidas). M1 y M2 ya no existen.
-- Variables (SET VARIABLE): lon0 lat0 kx ky W H retiro codigo nivel umbral_pisos umbral_area afuera_pisos c
-- patio tope_patio tol tol_rel rejilla hitos limites dir lon_w lon_e lat_s lat_n losa_max_m2 losa_manzanas losa_manzana_m2
-- y cortar_borde (opcional, solo las piezas del rompecabezas).
LOAD spatial;
SET geometry_always_xy = true;
SET preserve_insertion_order = true;

CREATE OR REPLACE TEMP MACRO buf(g, d) AS ST_Buffer(g, d, 4, 'CAP_FLAT', 'JOIN_MITRE', 5);
CREATE OR REPLACE TEMP MACRO rp(g) AS ST_ReducePrecision(ST_MakeValid(g), getvariable('rejilla'));
CREATE OR REPLACE TEMP MACRO aloc(g) AS ST_Affine(g, getvariable('kx'), 0, 0, getvariable('ky'),
  -getvariable('lon0') * getvariable('kx'), -getvariable('lat0') * getvariable('ky'));
CREATE OR REPLACE TEMP MACRO poligonos(g) AS list_transform(ST_Dump(ST_CollectionExtract(ST_MakeValid(g), 3)), lambda x: x.geom);
CREATE OR REPLACE TEMP MACRO sin_patios(p, a) AS ST_MakePolygon(ST_ExteriorRing(p),
  list_filter(list_transform(range(1, ST_NumInteriorRings(p) + 1), lambda i: ST_InteriorRingN(p, i)::GEOMETRY),
              lambda h: ST_Area(ST_MakePolygon(h)) >= a));
CREATE OR REPLACE TEMP MACRO simpl(g) AS ST_SimplifyPreserveTopology(g, least(getvariable('tol'), getvariable('tol_rel') * sqrt(ST_Area(g))));

-- ── 1. Entrada ────────────────────────────────────────────────────────────
-- Rejilla de 1 mm y ST_MakeValid antes de recortar: sin eso la unión daba TopologyException en Chapinero,
-- Fontibón, Engativá y Ciudad Bolívar (REPLAN §4.2.1).
CREATE OR REPLACE TEMP TABLE caja AS
  SELECT ST_MakeEnvelope(-getvariable('W') / 2 + getvariable('retiro'), -getvariable('H') / 2 + getvariable('retiro'),
                         getvariable('W') / 2 - getvariable('retiro'), getvariable('H') / 2 - getvariable('retiro')) AS g;
CREATE OR REPLACE TEMP TABLE loc AS
  SELECT aloc(geom) AS g FROM ST_Read(getvariable('limites')) WHERE codigo = getvariable('codigo');
CREATE OR REPLACE TEMP TABLE hito AS SELECT aloc(ST_GeomFromText(getvariable('hitos'))) AS g;
CREATE OR REPLACE TEMP TABLE bruto AS
  -- (23 construcciones del corte no tienen ni LOTECODIGO ni CONCODIGO, y en Engativá una tiene «+» de código, que es el separador de las etiquetas compuestas: cada una va como su propia manzana
  -- «sin-codigo-<fid>». Con la etiqueta vacía, las pruebas la leían como nula y no le encontraban causa ni altura)
  SELECT k.fid, coalesce(nullif(trim(replace(k.manzana, '+', '')), ''), 'sin-codigo-' || k.fid) AS manzana, k.pisos, aloc(k.geom) AS g, aloc(k.pt) AS p
  FROM construcciones k
  WHERE k.x1 >= getvariable('lon_w') AND k.x0 <= getvariable('lon_e') AND k.y1 >= getvariable('lat_s') AND k.y0 <= getvariable('lat_n');
CREATE OR REPLACE TEMP TABLE ent AS
  WITH d AS (
    -- (lo que se mete en el contorno de un hito se recorta: el modelo del hito ocupa ese lugar)
    -- (piezas del rompecabezas, cortar_borde: la construcción que cruza el borde de la caja entra con su parte,
    -- aunque su punto interior caiga en la pieza vecina; sin la variable, como siempre)
    SELECT b.fid, b.manzana, b.pisos, ST_Contains(l.g, b.p) OR (coalesce(getvariable('cortar_borde'), false) AND ST_Intersects(l.g, b.g)) AS dentro,
           CASE WHEN ST_IsEmpty(h.g) OR NOT ST_Intersects(h.g, b.g) THEN ST_Intersection(rp(b.g), caja.g)
                ELSE ST_Difference(ST_Intersection(rp(b.g), caja.g), h.g) END AS g
    FROM bruto b, caja, loc l, hito h
    WHERE (ST_Contains(caja.g, b.p) OR (coalesce(getvariable('cortar_borde'), false) AND ST_Intersects(caja.g, b.g))) AND (ST_IsEmpty(h.g) OR NOT ST_Intersects(h.g, b.p))
      -- (las losas de un piso de más de losa_max_m2 no son techos: son las pistas y plataformas de El Dorado,
      -- que Catastro registra como construcción en la manzana 005624001; en la maqueta salían como una losa
      -- gris de 3 m del tamaño del aeropuerto. Quedan en la foto.)
      -- (y en las manzanas de losa_manzanas, el aeropuerto, tampoco las de un piso de más de losa_manzana_m2: las
      -- plataformas y calles de rodaje más chicas que se unían en una losa en L de 222.808 m²)
      AND NOT (b.pisos <= 1 AND ST_Area(b.g) > getvariable('losa_max_m2'))
      AND NOT (b.pisos <= 1 AND ST_Area(b.g) > getvariable('losa_manzana_m2') AND list_contains(string_split(getvariable('losa_manzanas'), ','), b.manzana))
  )
  SELECT fid, manzana, pisos, dentro, pg AS g, ST_Area(pg) AS area
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM d) WHERE ST_Area(pg) >= 0.5;
CREATE OR REPLACE TEMP TABLE quitadas_hito AS
  SELECT count(*) AS n FROM bruto b, caja, hito h WHERE ST_Contains(caja.g, b.p) AND NOT ST_IsEmpty(h.g) AND ST_Intersects(h.g, b.p);
-- Originales en metros locales con precisión completa: las pruebas comparan contra ellos.
COPY (SELECT fid, manzana, pisos, dentro, area AS area_m2, ST_AsText(g) AS wkt FROM ent ORDER BY fid)
  TO (getvariable('dir') || '/originales.csv') (HEADER);

-- ── 2. Clasificar ─────────────────────────────────────────────────────────
-- Una por una: el umbral de pisos o de planta, o la más alta de la localidad; afuera, solo las torres de
-- afuera_pisos o más. En E todas van una por una.
CREATE OR REPLACE TEMP TABLE mas_alta AS SELECT fid FROM ent WHERE dentro ORDER BY pisos DESC, area DESC LIMIT 1;
CREATE OR REPLACE TEMP TABLE clas AS
  SELECT e.*,
    CASE WHEN NOT dentro THEN 'afuera'
         WHEN getvariable('nivel') = 'E' OR pisos >= getvariable('umbral_pisos') OR area >= getvariable('umbral_area')
              OR fid IN (SELECT fid FROM mas_alta) THEN 'suelta'
         ELSE 'bloque' END AS tipo
  FROM ent e WHERE dentro OR pisos >= getvariable('afuera_pisos');

-- ── 3. Juntar las partes de un mismo edificio ─────────────────────────────
-- Catastro parte muchas torres en varias huellas con los mismos pisos; la prioridad entre partes iguales las
-- recortaba unas contra otras y dejaba cuñas. En M, las sueltas de la misma manzana y los mismos pisos se
-- unen con cierre c. En E no: ahí cada construcción va sola (casas vecinas con los mismos pisos se
-- juntarían).
CREATE OR REPLACE TEMP TABLE sueltas AS
  WITH u AS (
    SELECT tipo, manzana, pisos, CASE WHEN getvariable('nivel') = 'E' THEN fid::VARCHAR ELSE '' END AS parte,
           sum(area) AS area_original, count(*) AS n_original,
           buf(buf(rp(ST_Union_Agg(g)), getvariable('c')), -getvariable('c')) AS g
    FROM clas WHERE tipo <> 'bloque' GROUP BY ALL
  )
  SELECT tipo, manzana, pisos, area_original, n_original, CASE WHEN getvariable('nivel') = 'E' THEN pg ELSE sin_patios(pg, getvariable('patio')) END AS g
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM u);

-- ── 4. Bloque por manzana: unión y cierre c ───────────────────────────────
-- La altura del bloque es la que más área cubre en la manzana.
CREATE OR REPLACE TEMP TABLE bloques0 AS
  WITH moda AS (
    SELECT manzana, arg_max(pisos, a) AS pisos
    FROM (SELECT manzana, pisos, sum(area) AS a FROM clas WHERE tipo = 'bloque' GROUP BY ALL) GROUP BY ALL
  ), u AS (
    SELECT manzana, sum(area) AS area_original, count(*) AS n_original,
           buf(buf(rp(ST_Union_Agg(g)), getvariable('c')), -getvariable('c')) AS g
    FROM clas WHERE tipo = 'bloque' GROUP BY ALL
  )
  SELECT row_number() OVER () AS bid, u.manzana, m.pisos, u.area_original, u.n_original, pg AS g
  FROM (SELECT *, unnest(poligonos(g)) AS pg FROM u) u JOIN moda m USING (manzana);

-- ── 5. Patios con tope ────────────────────────────────────────────────────
-- Los huecos de menos de patio se rellenan de menor a mayor mientras la manzana quede en tope_patio (115 %)
-- o menos del área de sus huellas.
CREATE OR REPLACE TEMP TABLE huecos AS
  SELECT bid, manzana, i, h, ST_Area(ST_MakePolygon(h)) AS ah FROM (
    SELECT b.bid, b.manzana, x.i, ST_InteriorRingN(b.g, x.i)::GEOMETRY AS h
    FROM bloques0 b, LATERAL (SELECT unnest(range(1, ST_NumInteriorRings(b.g) + 1)) AS i) x
  ) WHERE ST_NPoints(h) >= 4;
CREATE OR REPLACE TEMP TABLE marca AS
  WITH m AS (SELECT manzana, sum(ST_Area(g)) AS a, any_value(area_original) AS a0 FROM bloques0 GROUP BY manzana)
  SELECT h.bid, h.i, h.h,
         h.ah < getvariable('patio') AND m.a + sum(CASE WHEN h.ah < getvariable('patio') THEN h.ah ELSE 0 END)
           OVER (PARTITION BY h.manzana ORDER BY h.ah, h.bid, h.i) <= getvariable('tope_patio') * m.a0 AS rellena
  FROM huecos h JOIN m USING (manzana);
CREATE OR REPLACE TEMP TABLE bloques AS
  SELECT b.bid, b.manzana, b.pisos, b.area_original, b.n_original,
    ST_MakePolygon(ST_ExteriorRing(b.g), coalesce((SELECT list(h ORDER BY i) FROM marca k WHERE k.bid = b.bid AND NOT k.rellena), [])) AS g
  FROM bloques0 b;

-- ── 6. Simplificar ────────────────────────────────────────────────────────
-- Tolerancia topada por el tamaño de la pieza: min(tol, tol_rel · √área). A 1:25.000 los 0,3 mm eran 7,5 m y
-- Douglas-Peucker volvía una casa un triángulo. Se guarda el rectángulo mínimo rotado para el paso 7.
COPY (
  SELECT 'S' || row_number() OVER () AS id, tipo, manzana, pisos, area_original, n_original,
         ST_NPoints(g) AS vertices_antes, ST_AsText(simpl(g)) AS wkt, ST_AsText(ST_MinimumRotatedRectangle(g)) AS mrr
  FROM sueltas
  UNION ALL
  SELECT 'B' || bid, 'bloque', manzana, pisos, area_original, n_original,
         ST_NPoints(g), ST_AsText(simpl(g)), ST_AsText(ST_MinimumRotatedRectangle(g))
  FROM bloques
) TO (getvariable('dir') || '/etapa1.csv') (HEADER);

COPY (
  SELECT (SELECT count(*) FROM bruto) AS leidas_en_la_caja,
         (SELECT n FROM quitadas_hito) AS quitadas_por_hito,
         (SELECT count(*) FROM ent) AS huellas_en_la_caja,
         (SELECT count(*) FROM ent WHERE dentro) AS huellas_en_la_localidad,
         (SELECT count(*) FROM clas WHERE tipo = 'suelta') AS sueltas,
         (SELECT count(*) FROM clas WHERE tipo = 'afuera') AS torres_afuera,
         (SELECT count(*) FROM clas WHERE tipo = 'bloque') AS huellas_en_bloques,
         (SELECT count(*) FROM sueltas) AS sueltas_juntadas,
         (SELECT count(*) FROM bloques) AS bloques_cerrados,
         (SELECT count(*) FROM marca WHERE rellena) AS patios_rellenos,
         (SELECT count(*) FROM marca WHERE NOT rellena) AS patios_que_quedan,
         (SELECT fid FROM mas_alta) AS fid_mas_alta
) TO (getvariable('dir') || '/etapa1.json') (FORMAT JSON);
