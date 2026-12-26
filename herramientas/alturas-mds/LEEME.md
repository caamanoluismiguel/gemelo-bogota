# Alturas de Bogotwin contra el modelo del Acueducto

`comparar_alturas.py` compara la altura con que el visor dibuja cada edificio con la que midió el Modelo Digital de Superficie (MDS) de la EAAB-ESP, en un sector. De fábrica viene el Centro Internacional.

Solo lee el modelo. No cambia el sitio ni sube nada: los resultados quedan en `~/Bogotwin-alturas`.

## Correrlo (Mac, con el disco conectado)

```
mkdir -p ~/Bogotwin-alturas && cd ~/Bogotwin-alturas
curl -fsSLO https://raw.githubusercontent.com/caamanoluismiguel/gemelo-bogota/herramienta/alturas-mds/herramientas/alturas-mds/comparar_alturas.py
python3 -m venv entorno
./entorno/bin/pip install --only-binary :all: "rasterio>=1.3"
./entorno/bin/python -I comparar_alturas.py
```

Si no encuentra el modelo solo, agrega `--mds "/Volumes/TuDisco/carpeta"`. Otro sector: `--bbox=oeste,sur,este,norte --nombre "Chapinero"`.

## Qué deja

- `mapa.html`: mapa y tabla, se abre sin internet.
- `alturas.csv`: todos los edificios, para Excel o Numbers.
- `resumen.txt`: las cuentas y cómo se midió.

## Cómo mide

- Altura dibujada: pisos de Catastro por 3 m (`PISO_M` en `site/mapa.js`), o el alto de OpenStreetMap donde el visor lo usa. Los hitos modelados a mano no entran.
- Techo: mediana del MDS dentro de la huella, sin 1 m de borde.
- Suelo: MDT 2025 de la SDP y la UAECD (CC BY 4.0), corregido con la diferencia constante medida en calles y plazas. Si el servicio no responde, sale del propio MDS y ninguna confianza queda alta.
- Antes de medir busca cuánto están corridas las huellas frente al modelo, y lo dice.
- Causa probable y confianza: reglas en `explicar()`. No son verdades. El vuelo es de diciembre de 2020: lo que se construyó o demolió después sale distinto sin ser error.

## Licencia de los resultados

El MDS es de la EAAB-ESP, CC BY-NC-SA 4.0 (carta de entrega de diciembre de 2026). El modelo y las alturas que salen de él no van en este repo (`mapa-base/FUENTES.md`: un archivo, una licencia). El código es AGPL-3.0, como el resto.

## Prueba

`prueba_sintetica.py CARPETA` inventa un modelo con alturas conocidas sobre las huellas públicas y revisa que el script las recupere. No usa datos de la EAAB-ESP. Es más limpia que un LiDAR real, así que su error no es el que habrá en la ciudad.
