# Recorridos troncales y duales para los buses de hace unos 2 min

`tm_shapes.py` lee el GTFS estático que TransMilenio publica cada día en el bucket público `gtfs-estaticos` y escribe:

* `tm-shapes-<version>.bin`: la forma de cada ruta troncal (agencia 1) y dual (agencia 6), simplificada a 5 m, y la lista de rutas con su nombre corto. Formato en la cabecera del script.
* `tm-shapes.json`: índice con la versión, el sha256 del binario, la licencia, la fuente con su fecha y el sha256 de `shapes.txt`, el largo de cada forma y las demás rutas del GTFS (para contar aparte los buses cuya ruta no está en el horario publicado).

La versión son los 8 primeros caracteres del sha256 **del binario**, no de `shapes.txt`: si cambian las formas o qué rutas entran, cambia el nombre del archivo, y un mismo nombre nunca trae dos contenidos distintos. El sha256 de `shapes.txt` queda en el índice como referencia.

Lo usan los dos lados del vivo, que tienen que leer exactamente la misma geometría:

* el Durable Object `BusesVivo` del Worker (`worker/src/buses.ts`), que lo baja de la primera base de `BASES_TM` que responda;
* el visor (`site/buses-vivo.js`), que baja el binario de la versión que trae cada respuesta.

Con el GTFS del 4 dic 2026: 153 formas, 11.565 puntos, 95 KB (15,8 KB gzip).

## Correr

En el repo vivo, una vez al día (baja el zip solo si hay uno nuevo; si las formas no cambiaron, no escribe otro binario):

```
python3 -I pipelines/tm-buses/tm_shapes.py --salida _site/tm
```

Para la copia que viene con el sitio:

```
python3 -I pipelines/tm-buses/tm_shapes.py --zip GTFS_AAAAMMDD.zip --salida site/datos/transporte
```

Si el binario cambió, borra el anterior de `site/datos/transporte/` (la prueba exige uno solo) y deja la copia nueva en el mismo commit que el índice.

Solo biblioteca estándar, sin claves. Con el zip ya bajado tarda un par de segundos.

## En el repo vivo (pendiente, este repo no lo toca)

Paso sugerido en `cosecha.yml`, junto al de `frecuencia`, detrás de `toca.py` con cadencia de 1440 min y `continue-on-error`:

```yaml
- name: Recorridos de TransMilenio para los buses (1 vez al día)
  continue-on-error: true
  run: |
    if python3 -I pipelines/vivo/toca.py _site/tm/tm-shapes.json 1440; then
      python3 -I pipelines/tm-buses/tm_shapes.py --salida _site/tm
    fi
```

`recuperar.py` ya trae cada corrida todo lo que lista el `indice.json` publicado, binarios de `tm/` incluidos. Para que no se acumulen, `tm_shapes.py` deja solo la versión de ahora y la anterior: un visor abierto con la versión de ayer todavía la encuentra. Si el paso falla, el Worker y el visor usan la última copia publicada o la del sitio: las rutas nuevas que traiga el GTFS se cuentan como «sin ruta» y no se dibujan, y un bus cuya ruta cambió de forma queda a más de 50 m y se descarta. Nunca se dibuja en un lugar inventado.

## Licencia

CC BY-SA 4.0, como el GTFS de TransMilenio S.A. Va aparte; no se mezcla con datos CC BY-NC ni con OpenStreetMap.

Pruebas: `node pruebas/buses-vivo.prueba.js` (incluye `pruebas/tm_shapes_gtfs.py`, un GTFS de juguete sin red).
