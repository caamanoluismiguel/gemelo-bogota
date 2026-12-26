# Uso, año y materiales de cada construcción, según Catastro

`resumir_predios.py` lee la tabla pública de predios de Catastro Bogotá (UAECD) y deja un archivo pequeño con lo que el visor necesita para dibujar fachadas: uso, año, código de muros y código de fachada de cada construcción.

No salen direcciones, CHIP, cédulas catastrales, códigos de lote ni valores. La tabla original no trae nombres de dueños.

## Correrlo

```
python3 -I resumir_predios.py
```

Sin dependencias. Busca `tpredio.csv…zip` en Descargas y las construcciones donde estén; lo que falte lo baja del portal (172 MB y 393 MB). Necesita unos 4 GB libres mientras corre. Deja `~/Bogotwin-fachadas/bogotwin-fachadas.zip`, y no toca los originales.

## Qué es dato y qué no

Catastro da uso y año por predio. Aquí se juntan por lote y gana lo que cubre más área construida, así que en un lote con varias construcciones todas quedan iguales. Eso es inferido y así debe marcarse en el sitio.

## Licencia de los datos

Predios y Construcción: UAECD, Datos Abiertos Bogotá, CC BY 4.0 (fichas leídas el 26 dic 2026). El archivo derivado va aparte, con su propia licencia CC BY 4.0. El código es AGPL-3.0, como el resto.

## Prueba

`python3 prueba.py` inventa una ciudad con respuestas conocidas y revisa que salgan. No usa datos reales.
