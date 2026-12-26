# Cómo colaborar

## Dónde está cada cosa

- `site/`: el visor. JavaScript sin compilar, un archivo por tema. `mapa.js` arma el mapa; los demás se bajan cuando hacen falta.
- `site/edificios-luz.js`: luz, fachadas, techos y ventanas de los edificios.
- `site/cielo-tapado.js`: sombras entre edificios, calles angostas, agua y aspecto mojado. Todo sale de un mapa de alturas visto desde arriba.
- `site/arboles.js`, `site/hitos.js`, `site/buses-vivo.js`: árboles del censo, hitos modelados y buses.
- `pipelines/` y `mapa-base/`: los guiones que preparan los datos.
- `worker/`: el servicio de buses y preguntas en Cloudflare.
- `pruebas/`: las pruebas.

## Antes de proponer un cambio

1. Corre `node pruebas/correr.js`. Tarda unos segundos y no instala nada. GitHub la corre otra vez en cada cambio.
2. Mira el cambio en el mapa, de día y de noche, cerca y lejos: Calle 72, Centro Internacional, Plaza de Bolívar, Virgilio Barco y Ciudad Bolívar.
3. Adjunta una imagen de antes y una de después de la misma vista.
4. Revisa que el mapa no se mueva más lento.

## Reglas del proyecto

- **Cada dato dice de dónde viene.** Usa las marcas: medido, de fuente, inferido, estimado o supuesto. Lo que es solo aspecto es supuesto y se dice en el panel.
- **No se inventan cosas que parezcan datos:** ni tráfico, ni personas, ni locales.
- **Un archivo, una licencia.** No mezcles en un mismo archivo datos con licencias distintas.
- **Si algo falla, el mapa sigue.** Cada capa propia se apaga sola y queda lo que había.
- **Código propio.** Puedes usar una técnica conocida, pero no copies código, texturas ni modelos de otro proyecto sin su licencia y su crédito.

El código es AGPL-3.0. Para fallas de seguridad, lee `SECURITY.md`.
