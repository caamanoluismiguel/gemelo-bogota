-- Propone la caja de cada localidad para «Bogotwin en tu mesa» (panel/ar/REPLAN-LOCALIDADES.md §3.4 y §4.3,
-- que manda sobre SINTESIS-LOCALIDADES.md §1.1 y §1.2).
-- La corre generalizar.mjs (node generalizar.mjs cajas) sobre el caché de CONST.gpkg 10.26. Su salida se
-- revisa a mano y se copia a zonas.json: la caja no cambia sola.
--
-- Caja = mancha urbana de la localidad, más un margen por lado, más la falda de los cerros al oriente.
-- Mancha urbana por densidad: las celdas de 250 m (rejilla en metros sobre el centro de Bogotá) con 20
-- construcciones o más de la localidad. Solo cuentan las construcciones de esas celdas, y de ellas se toman
-- los percentiles 0,5 y 99,5, para que un caserío suelto no estire la caja (la caja de las celdas sola daba
-- Usaquén de 88 × 186 cm a 1:20.000: los caseríos densos del norte rural también tienen celdas de 20).
-- Así Usme y Ciudad Bolívar dejan la cola rural.
-- Margen: 500 m, o 300 m si con 500 la localidad salta de escala. Falda: 2 km al oriente en Usaquén,
-- Chapinero, Santa Fe, San Cristóbal y La Candelaria; se baja a 1 km o 500 m solo si con 2 km salta de
-- escala. Escalera: 1:5000, 1:7500, 1:10.000, 1:15.000 y 1:20.000 (1:25.000 ya no va: a esa escala la
-- separación de 0,3 mm son 7,5 m y se come la trama). Toma la más detallada cuyo lado largo quepa en
-- 80 cm; si ninguna cabe, sale con escala NULL (va en dos maquetas). El tamaño se redondea hacia arriba a
-- centímetros enteros de mesa. Los triángulos y la forma los mide después generalizar.mjs.
-- Variables: limites (localidades.geojsonseq de la SDP, o las mitades que escribe generalizar.mjs con su id como
-- codigo), con_falda (los codigos con falda de cerros) y escala_fija (0, o la escala ya decidida de las mitades:
-- entonces solo se mide la caja a esa escala).
LOAD spatial;
SET geometry_always_xy = true;
CREATE OR REPLACE TEMP TABLE loc AS
  SELECT codigo, nombre, geom AS g FROM ST_Read(getvariable('limites')) WHERE codigo <> '20';
CREATE OR REPLACE TEMP TABLE k AS
  SELECT 111319.49079327357 AS k, cos(radians(4.65)) AS c, 250.0 AS celda;
CREATE OR REPLACE TEMP TABLE en_loc AS
  SELECT l.codigo, l.nombre, c.px, c.py,
         floor(c.px * k.k * k.c / k.celda)::BIGINT AS ix, floor(c.py * k.k / k.celda)::BIGINT AS iy
  FROM loc l JOIN construcciones c ON ST_Contains(l.g, c.pt), k;
CREATE OR REPLACE TEMP TABLE celdas AS
  SELECT codigo, ix, iy, count(*) AS n FROM en_loc GROUP BY ALL HAVING count(*) >= 20;
WITH p AS (
  SELECT e.codigo, any_value(e.nombre) AS nombre,
         (SELECT count(*) FROM en_loc x WHERE x.codigo = e.codigo) AS construcciones, count(DISTINCT (c.ix, c.iy)) AS celdas_densas,
         count(*) AS en_celdas_densas,
         quantile_cont(e.px, 0.005) AS lon_o, quantile_cont(e.px, 0.995) AS lon_e,
         quantile_cont(e.py, 0.005) AS lat_s, quantile_cont(e.py, 0.995) AS lat_n
  FROM en_loc e JOIN celdas c USING (codigo, ix, iy)
  GROUP BY e.codigo
), d AS (
  SELECT *, (lat_s + lat_n) / 2 AS lat0, 111319.49079327357 AS k,
         (lon_e - lon_o) * 111319.49079327357 * cos(radians((lat_s + lat_n) / 2)) AS ancho_m, (lat_n - lat_s) * 111319.49079327357 AS alto_m,
         list_contains(getvariable('con_falda'), codigo) AS con_falda
  FROM p
), opc AS (
  SELECT d.*, mg.margen, f.falda, esc.escala,
         ancho_m + 2 * mg.margen + CASE WHEN con_falda THEN f.falda ELSE 0 END AS ancho_caja,
         alto_m + 2 * mg.margen AS alto_caja
  FROM d, (VALUES (500), (300)) mg(margen), (VALUES (2000), (1000), (500)) f(falda),
       (VALUES (5000), (7500), (10000), (15000), (20000), (NULL)) esc(escala)
  WHERE con_falda OR f.falda = 2000
), elegida AS (
  SELECT * FROM opc WHERE getvariable('escala_fija') = 0 AND (escala IS NULL AND margen = 500 AND falda = 2000 OR greatest(ancho_caja, alto_caja) / escala <= 0.8)
     OR getvariable('escala_fija') > 0 AND escala = getvariable('escala_fija') AND (greatest(ancho_caja, alto_caja) / escala <= 0.8 OR margen = 300 AND falda = 500)
  QUALIFY row_number() OVER (PARTITION BY codigo ORDER BY escala NULLS LAST, margen DESC, falda DESC) = 1
)
SELECT codigo, nombre, construcciones, celdas_densas, en_celdas_densas, escala, margen AS margen_m, CASE WHEN con_falda THEN falda ELSE 0 END AS falda_m,
       ceil(ancho_caja / coalesce(escala, 20000) * 100)::INTEGER AS base_ancho_cm, ceil(alto_caja / coalesce(escala, 20000) * 100)::INTEGER AS base_alto_cm,
       ceil(ancho_caja / coalesce(escala, 20000) * 100) * coalesce(escala, 20000) / 100 AS tamano_ancho_m, ceil(alto_caja / coalesce(escala, 20000) * 100) * coalesce(escala, 20000) / 100 AS tamano_alto_m,
       round((lon_o + lon_e) / 2 + (CASE WHEN con_falda THEN falda ELSE 0 END / 2) / (k * cos(radians(lat0))), 6) AS centro_lon,
       round(lat0, 6) AS centro_lat
FROM elegida ORDER BY codigo;
