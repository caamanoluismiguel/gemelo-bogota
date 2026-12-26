# Worker del asistente «Pregúntale a Bogotá»

Servidor pequeño en Cloudflare Workers que guarda la clave de Anthropic y responde las preguntas del visor del gemelo digital con el modelo `claude-opus-5-5`. El sitio es estático; la clave nunca llega al navegador.

Licencia AGPL-3.0, como el resto del repositorio.

## Qué hace

| Ruta | Método | Qué devuelve |
|---|---|---|
| `/preguntar` | POST | La respuesta en vivo, una línea JSON por trozo (NDJSON) |
| `/salud` | GET | `{"ok":true,"activo":true}`, sin cifras de gasto |
| `/mcp` | POST | 501 por ahora. Es un esqueleto documentado en `src/mcp.ts` |
| `/tm/buses` | GET | Buses troncales y duales de TransMilenio de hace unos 2 min, binario (ver abajo) |

Cuerpo de `/preguntar`:

```json
{
  "pregunta": "¿Cómo estuvo el aire en Kennedy esta semana?",
  "turnstile": "<token del widget>",
  "contexto": { "localidad": "Kennedy", "capa": "pm25", "fecha": "2026-11-20", "escenario": "base" }
}
```

`contexto` es opcional. Cualquier campo de más se rechaza.

Líneas que devuelve, en orden:

```
{"tipo":"texto","texto":"En Kennedy "}
{"tipo":"texto","texto":"el PM2,5 …"}
{"tipo":"fin"}
```

Otras posibles: `{"tipo":"corte"}` (el modelo principal declinó y sigue el de respaldo; el visor debe borrar lo que llevaba), `{"tipo":"rechazo","mensaje":"…"}` y `{"tipo":"error","mensaje":"…"}`.

Si algo se rechaza antes de llamar al modelo, la respuesta es JSON con `error` y `mensaje` en español:

| Estado | `error` | Cuándo |
|---|---|---|
| 403 | `origen` | El pedido no viene del sitio |
| 415 | `tipo` | No es JSON |
| 413 | `muyGrande` | Más de 800 caracteres o más de 8 KB |
| 400 | `invalida` | No cumple el esquema |
| 403 | `turnstile` | Turnstile no aprobó |
| 429 | `limite` | Más de 5 preguntas por hora del mismo visitante (trae `Retry-After`) |
| 503 | `tope` | Se acabó el presupuesto del mes |
| 503 | `apagado` / `noDisponible` | Interruptor apagado o falta un secreto |

## Barreras, de la más barata a la más cara

1. Origen exacto en `ORIGENES_PERMITIDOS`.
2. Interruptor `ASISTENTE_ACTIVO`.
3. Tipo, tamaño (leído con tope, aunque el cliente mienta) y esquema con zod.
4. Turnstile del lado del servidor: además de `success`, se exige `action = "preguntar"` y que el `hostname` esté en `HOSTS_TURNSTILE`.
5. Límite por visitante: un Durable Object por visitante, nombrado con el hash de su IP (en IPv6, del prefijo /64). Guarda solo las horas de sus preguntas y una alarma lo borra al cerrar la hora.
6. Tope mensual: antes de llamar al modelo se **reserva** una cota superior del costo; si no cabe, se responde 503 sin llamar. Al terminar se **liquida** con el costo real.
7. Modelo.

## Presupuesto

* La Console de Anthropic tiene el límite duro de 20 USD al mes en el espacio de trabajo. El Worker corta antes, en `TOPE_MENSUAL_USD` (18 por defecto, nunca más de 19,5).
* El contador vive en un Durable Object único (`ContadorGasto`). Se eligió Durable Object y no KV porque KV es de consistencia eventual y no tiene lectura y escritura atómicas: dos preguntas al mismo tiempo podrían leer el mismo saldo y pasarse. El Durable Object atiende una llamada a la vez y cada método usa la API síncrona de almacenamiento, así que reservar es atómico. Hay una prueba que lanza 10 reservas a la vez y solo pasan las que caben.
* La reserva cuenta los bytes de la entrada como tokens (un token nunca es menos de un byte) a tarifa de escritura de caché, más `MAX_TOKENS` de salida, más un posible intento de respaldo a precio conservador. Para una pregunta típica son unos 0,43 USD reservados y unos 0,04 a 0,08 USD cobrados.
* El costo real sale de `usage`. Si la respuesta trae `usage.iterations`, cada intento se cobra a la tarifa de su propio modelo (así se cobra bien el respaldo). Un modelo que no está en la tabla se cobra a precio conservador.
* Si el visitante cierra a mitad de camino, o algo falla después de empezar, se cobra la reserva entera. Si la API rechaza antes de generar, no se cobra. Una reserva que nadie liquida en 10 minutos se cobra entera.
* El mes es el mes UTC.
* Precios usados (USD por millón de tokens) en `src/costo.ts`: `claude-opus-5-5` entrada 4, salida 20, lectura de caché 0,20, escritura 5 (5 min) u 8 (1 h). Revisarlos si cambian.

## Llamada al modelo

* `client.beta.messages.stream` del SDK oficial `@anthropic-ai/sdk` (versión fija en `package.json`).
* Razonamiento adaptativo (`thinking: {type: "adaptive"}`) y `output_config.effort` desde `ESFUERZO`.
* Instrucciones fijas en `src/prompt.ts`, en el bloque `system` con `cache_control`. No deben cambiar entre preguntas.
* **Sin respaldo a otro modelo** (decisión de LM, 23 nov 2026: solo `claude-opus-5-5`). Si el modelo declina, el visitante recibe el mensaje de rechazo. Para encender el respaldo del servidor habría que agregar `betas: ["server-side-fallback-2026-07-01"]` y `fallbacks: "default"` en `src/asistente.ts`.
* Sin `temperature` ni respuesta precargada (el modelo no los acepta).

## Privacidad

* No se guarda ninguna pregunta, respuesta ni IP. El contador guarda solo montos y conteos por mes y por día; el límite por visitante guarda solo horas y se borra solo.
* Los registros solo tienen eventos como `fallo_modelo` con el tipo de error y el estado HTTP. Los registros automáticos de invocación están apagados en `wrangler.toml` porque traerían datos del pedido.

## Probar en local

```sh
cd worker
npm ci
npm run typecheck
npm test
```

Las pruebas corren dentro de workerd con `@cloudflare/vitest-plugin` y simulan Turnstile y la API de Anthropic. No llaman a nada real.

Para `wrangler dev`:

```sh
cp .dev.vars.example .dev.vars   # trae la clave de prueba pública de Turnstile
npm run dev
```

Sin `ANTHROPIC_API_KEY` en `.dev.vars`, `/preguntar` responde 503. Así debe ser mientras no haya clave.

## Desplegar (pasos pendientes, en orden)

1. **Turnstile**: en el panel de Cloudflare, crear un widget para el dominio del visor. Copiar la clave del sitio (pública, va en el HTML) y la clave secreta.
2. **Clave de Anthropic**: crear en la Console una clave **dentro del espacio de trabajo que ya tiene el límite de 20 USD**, solo para este Worker.
3. **Configurar** en `wrangler.toml` el dominio real en `ORIGENES_PERMITIDOS` y `HOSTS_TURNSTILE`. Correr `npm run cf-typegen` si cambian las variables.
4. **Secretos**, nunca en archivos:
   ```sh
   npx wrangler secret put ANTHROPIC_API_KEY
   npx wrangler secret put TURNSTILE_SECRET
   ```
5. **Desplegar**: `npx wrangler deploy`. La primera vez crea los dos Durable Objects (migración `v1`).
6. **Visor**: poner el widget de Turnstile con `data-action="preguntar"`, mandar el token en `turnstile` y leer el NDJSON línea por línea. Pedir un token nuevo para cada pregunta (cada token sirve una sola vez).
7. **Comprobar** con una pregunta real y mirar en la Console que el gasto coincida con el contador.

Para apagar el asistente sin desplegar código: cambiar `ASISTENTE_ACTIVO` en el panel de Cloudflare.

## Archivos

| Archivo | Qué tiene |
|---|---|
| `src/index.ts` | Rutas y orden de las barreras |
| `src/asistente.ts` | Llamada al modelo en vivo, NDJSON y liquidación |
| `src/presupuesto.ts` | Durable Object del tope mensual |
| `src/limite.ts` | Durable Object del límite por visitante |
| `src/costo.ts` | Precios, costo real y cota de reserva |
| `src/turnstile.ts` | Verificación de Turnstile |
| `src/entrada.ts` | Lectura con tope y esquema zod |
| `src/prompt.ts` | Instrucciones fijas del asistente |
| `src/mcp.ts` | Esqueleto del servidor MCP |
| `test/worker.test.ts` | Pruebas |

## Buses de TransMilenio (`GET /tm/buses`)

Código en `src/buses.ts`, `src/gtfsrt.ts` y `src/formas.ts`; pruebas en `test/buses.test.ts` y, para el sueño del objeto, `test/dormir/simular.mjs` (sin instalar nada).

* **Un solo Durable Object** (`BusesVivo`, nombre `bogota`) le pide `https://gtfs.transmilenio.gov.co/positions.pb` a TransMilenio, como mucho una vez por minuto para todo el mundo. Mientras alguien haya pedido buses en los últimos 10 min, una alarma lo despierta cada 60 s; si nadie pidió, la alarma no se vuelve a programar y el objeto se duerme. Así no gasta duración de Durable Objects (el tope gratis se comparte con el asistente) cuando nadie mira.
* **Recorridos:** el objeto baja `tm-shapes.json` y `tm-shapes-<version>.bin` de la primera base de `BASES_TM` que responda (repo vivo, luego la copia del sitio), comprueba el sha256 y los guarda en memoria 6 h. Son los mismos archivos que baja el visor; la respuesta lleva la versión, así los dos usan la misma geometría. Se eligió bajarlos y no empacarlos en el Worker para no tener que desplegar cada vez que cambia el GTFS (lo genera `pipelines/tm-buses/tm_shapes.py`).
* **Cada foto:** decodifica (lector propio, sin dependencias), deja solo rutas troncales y duales, descarta posiciones con más de 300 s, fuera de Bogotá o a más de 50 m de su forma, pega cada bus a su forma y lo empareja con su foto anterior. Reglas (panel/transmilenio/07): marca de tiempo de cada bus, no se empareja si el hueco pasa de 95 s, nunca se extrapola, un salto hacia atrás de más de 30 m o a más de 80 km/h no se anima. Si el encabezado no cambió, no rehace nada.
* **Qué guarda.** Cloudflare saca el objeto de la memoria a los 10 s sin eventos ([ciclo de vida](https://developers.cloudflare.com/durable-objects/concepts/durable-object-lifecycle/)). Antes la foto anterior vivía solo en memoria: se perdía siempre, `horaPrevia` salía en 0 y todos los buses quedaban quietos en el visor. Ahora guarda en su almacenamiento la última foto, los recorridos ya comprobados, la hora del último pedido, su alarma y la cuenta de refrescos del día. Son unas 4 escrituras por minuto mientras alguien mira.
* **Privacidad:** `vehicle.id` no se guarda. Para emparejar se cambia por un número revuelto con una sal al azar (`claveBus`), que se borra con la foto cuando nadie pide buses en 10 min. Placa, etiqueta, `trip_id` e id de la entidad ni se leen. Nada de eso va a la respuesta, que nombra cada bus por el índice de su ruta.
* **Fuente caída:** sirve el último dato con `x-tm-fuente: falla` (el visor muestra la edad, deja los buses quietos a los 3 min y apaga la capa a los 10). Sin ningún dato: 503 con «Buses no disponibles por ahora.». Un 429 de TransMilenio se respeta: espera `Retry-After` o 2, 4, 8… min, hasta 30. Cualquier otra falla (5xx, tiempo agotado, red, archivo roto o de más de 8 MB, encabezado increíble) retrocede 1, 2, 4… min, hasta 15. Sin ningún dato, el objeto intenta como mucho una vez cada 15 s y cada isolate guarda también el 503 15 s: con la fuente caída, muchos pedidos son un solo fetch. Sin recorridos, Pages se vuelve a consultar como mucho una vez por minuto.
* **Encabezado raro:** si la hora del encabezado no es un entero en segundos a menos de 10 min del reloj del Worker (milisegundos, futuro, roto) es una falla y no se guarda. Un encabezado más viejo que lo guardado se ignora, salvo que lo guardado tenga más de 10 min: entonces se empieza de cero, sin pares.
* **Respuesta:** binario `TMB1` en columnas (formato en `src/buses.ts`), `Content-Encoding: gzip`, `Cache-Control: max-age=15`, CORS solo para `ORIGENES_PERMITIDOS` (otro origen o sin origen: 403). Cada isolate guarda la respuesta 15 s para no tocar el objeto en cada pedido. Cabeceras expuestas: `x-tm-ahora` (hora del servidor, para que el visor no dependa del reloj del teléfono) y `x-tm-fuente`.
* **Cifras medidas** (lunes 7 dic, 7:57, hora pico; Node 22 en el Mac): `positions.pb` de 736 KB con 6.361 vehículos, decodificar 3,2 ms, emparejar 0,6 ms, codificar 0,6 ms. 1.457 buses troncales y duales, 1.427 con pareja, 35 con ruta fuera del GTFS. Respuesta 16,1 KB, **7,5 KB gzip**.
* **Costo y cómo apagarlo.** El objeto duerme entre foto y foto y así no gasta duración. Con unos 5 s despierto por minuto y alguien mirando todo el día serían 128 MB × 7.200 s ≈ 900 GB-s (estimado), de 13.000 gratis por día que se **comparten con el asistente** (contador de gasto y límite por visitante). Dejarlo despierto costaría unos 11.000. Las escrituras son unas 6.000 al día, de 100.000 gratis. Los pedidos cuentan en los **100.000 por día** de Workers, también compartidos: cada visor abierto pide una vez por minuto (1.440 al día por pestaña visible). El visor deja de pedir si la pestaña está oculta o si pasan 30 min sin que nadie toque la página. Topes en `wrangler.toml`:
  * `TOPE_REFRESCOS_DIA` (por defecto 1500): refrescos contra TransMilenio por día, hora de Bogotá. Al llegar, los buses quedan quietos en lo último medido hasta el día siguiente (se guarda una fila en el almacenamiento del objeto).
  * `BUSES_ACTIVO` (por defecto `si`): cualquier otro valor apaga `/tm/buses` (503 «Buses no disponibles por ahora.», sin despertar al objeto) y el objeto no reprograma su alarma.
  * **Apagar sin desplegar:** panel de Cloudflare → Workers & Pages → `gemelo-bogota-asistente` → Settings → Variables and Secrets → `BUSES_ACTIVO` = `no` → Deploy (solo guarda la variable, no sube código). El visor muestra «Buses no disponibles por ahora.». Ojo: el siguiente `npx wrangler deploy` vuelve a poner lo que diga `wrangler.toml`; si los buses deben seguir apagados, cámbialo también ahí.
* Las muestras `test/posiciones-muestra-*.pb` son dos fotos reales seguidas, limpiadas con `scripts/limpiar-muestra.mjs`: sin placas, sin códigos de bus (cada id real se cambió por un número de orden) y sin `trip_id`.
