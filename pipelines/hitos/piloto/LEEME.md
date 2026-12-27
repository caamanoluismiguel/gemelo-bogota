# Cómo se modela un hito

Un archivo `<hito>.py` por hito (guiones del id pasan a `_`). Ejemplos: `san_ignacio.py` (el más completo), `torres_parque.py`, `colpatria.py`. Las piezas comunes están en `piezas.py`; no se edita desde un hito: si falta algo, la función va en el archivo del hito.

## Insumos de cada hito (`$INSUMOS/<hito>/`)
- `planta.json` y `planta.png`: huellas de Catastro en metros, x oriente, y norte, origen en `origen_lonlat`. Hay vecinos: hay que escoger las piezas que son del hito por su `id`.
- `hoja.jpg`: fotos con número. `fotos/NN.jpg` en grande y `fotos.json` con autor, licencia y página.
  Las fotos son solo referencia para mirar. No se usan como textura. Puede haber fotos de otro edificio: descartarlas.
- `pipelines/hitos/fichas/arquitectura.json`: autor, fechas, nivel.

## Qué debe tener el módulo
- `PROCEDENCIA`: texto con tres partes, `MEDIDO:`, `DEDUCIDO:` y `SUPUESTO:`. Medido = Catastro o fuente citada con dirección. Deducido = proporción sacada de una foto, diciendo cuál. Supuesto = lo que no se pudo ver. Nunca se presenta un supuesto como medida.
- `HUELLAS = [ids de Catastro usados]`, `FOTOS = [títulos de Commons mirados]`, `ORIGEN = (lon, lat)`.
- `DATOS = {'procedencia': PROCEDENCIA, 'altura_m': ..., 'altura_tipo': 'medida' | 'deducida' | 'supuesta'}`: queda dentro del modelo.
- `COLORES = {nombre: ((r, g, b), rugosidad, metal)}`, máximo 10. Colores mirados en las fotos con luz pareja.
- `CAMARAS = [(pos, mira, lente_mm)] * 3`: la primera imita la mejor foto (mismo ángulo), la segunda es aérea, la tercera un detalle.
- `hacer(cerca)`: devuelve `Malla`. `cerca=False` es la versión liviana, sin detalle menor.

Las coordenadas del modelo son las de `planta.json` sin mover ni girar: así cae solo en su sitio del mapa. La planta se copia dentro de un `<hito>-huella.json` en esta carpeta (solo las piezas usadas).

## Topes (GLB con gzip)
| Nivel | Lejos | Cerca |
|---|---|---|
| A | 180 KB, 6.000 triángulos | 500 KB, 30.000 |
| B | 90 KB, 3.000 | 250 KB, 14.000 |
| C | 45 KB, 1.500 | 120 KB, 6.000 |

`INSUMOS=<carpeta> python3 hito.py <hito>` arma, renderiza `sal/vista.jpg` y revisa los topes.

## Calidad
- Se tiene que reconocer de un vistazo: silueta, proporciones, ritmo de vanos y color antes que detalle.
- Contar en las fotos: número de vanos, columnas, pisos, torres. No inventar adornos, letreros ni personas.
- Relieve real en lo que da sombra: cornisas, marcos, columnas, retranqueos. Evitar cajas lisas con rectángulos pegados.
- Dos caras nunca en el mismo plano (parpadean): separar al menos 3 cm. Nada flotando ni huecos negros.
- La base baja unos metros (`z0 = -3`) para el terreno en pendiente. z = 0 es el andén de la entrada principal.
- Solo lo que existe hoy. Nada de información que no sea del exterior público.

- `SUELO_EN = [(x, y), ...]` (opcional): si el hito tiene un piso plano que debe verse (un ruedo, una cancha, una plaza), pon ahí unos puntos de ese piso. El visor apoya el modelo en el más alto y el relieve no lo tapa. Sin esto se apoya en el punto más bajo del contorno.
