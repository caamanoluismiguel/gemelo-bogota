-- Propone la caja de cada localidad para «Bogotwin en tu mesa» (panel/ar/SINTESIS-LOCALIDADES.md §1.1 y §1.2).
-- La corre generalizar.mjs (node generalizar.mjs cajas) sobre el caché de CONST.gpkg 10.26. Su salida se
-- revisa a mano y se copia a zonas.json: la caja no cambia sola.
--
-- Caja = mancha urbana de la localidad, más un margen por lado, más la falda de los cerros al oriente.
-- Mancha urbana: percentiles 0,5 % y 99,5 % del punto interior de las construcciones que caen en la
-- localidad. Es el respaldo de la síntesis, porque el diccionario de UAECD no confirma que los
-- sectores tipo 0 y 2 sean urbano y expansión: SECTOR.gpkg 10.26 solo trae SCATIPO 1 (139) y 2 (91).
-- Margen: 500 m, o 300 m si con 500 la localidad salta de escala. Falda: 2 km al oriente en Usaquén,
-- Chapinero, Santa Fe, San Cristóbal y La Candelaria; se baja a 1 km o 500 m solo si con 2 km salta de
-- escala (La Candelaria). Escala: la más detallada de 1:5000, 1:7500, 1:10.000, 1:15.000 y 1:25.000 cuyo
-- lado largo quepa en 80 cm. El tamaño se redondea hacia arriba a centímetros enteros de mesa.
-- Variables: limites (localidades.geojsonseq de la SDP).
LOAD spatial;
SET geometry_always_xy = true;
CREATE OR REPLACE TEMP TABLE loc AS
  SELECT codigo, nombre, geom AS g FROM ST_Read(getvariable('limites')) WHERE codigo <> '20';
WITH p AS (
  SELECT l.codigo, l.nombre, count(*) AS construcciones,
         quantile_cont(c.px, 0.005) AS lon_o, quantile_cont(c.px, 0.995) AS lon_e,
         quantile_cont(c.py, 0.005) AS lat_s, quantile_cont(c.py, 0.995) AS lat_n
  FROM loc l JOIN construcciones c ON ST_Contains(l.g, c.pt)
  GROUP BY ALL
), d AS (
  SELECT *, (lat_s + lat_n) / 2 AS lat0, 111319.49079327357 AS k,
         (lon_e - lon_o) * 111319.49079327357 * cos(radians((lat_s + lat_n) / 2)) AS ancho_m, (lat_n - lat_s) * 111319.49079327357 AS alto_m,
         codigo IN ('01', '02', '03', '04', '17') AS con_falda
  FROM p
), opc AS (
  SELECT d.*, mg.margen, f.falda, esc.escala,
         ancho_m + 2 * mg.margen + CASE WHEN con_falda THEN f.falda ELSE 0 END AS ancho_caja,
         alto_m + 2 * mg.margen AS alto_caja
  FROM d, (VALUES (500), (300)) mg(margen), (VALUES (2000), (1000), (500)) f(falda),
       (VALUES (5000), (7500), (10000), (15000), (25000)) esc(escala)
  WHERE con_falda OR f.falda = 2000
), elegida AS (
  SELECT * FROM opc WHERE greatest(ancho_caja, alto_caja) / escala <= 0.8
  QUALIFY row_number() OVER (PARTITION BY codigo ORDER BY escala, margen DESC, falda DESC) = 1
)
SELECT codigo, nombre, construcciones, escala, margen AS margen_m, CASE WHEN con_falda THEN falda ELSE 0 END AS falda_m,
       ceil(ancho_caja / escala * 100)::INTEGER AS base_ancho_cm, ceil(alto_caja / escala * 100)::INTEGER AS base_alto_cm,
       ceil(ancho_caja / escala * 100) * escala / 100 AS tamano_ancho_m, ceil(alto_caja / escala * 100) * escala / 100 AS tamano_alto_m,
       round((lon_o + lon_e) / 2 + (CASE WHEN con_falda THEN falda ELSE 0 END / 2) / (k * cos(radians(lat0))), 6) AS centro_lon,
       round(lat0, 6) AS centro_lat
FROM elegida ORDER BY codigo;
