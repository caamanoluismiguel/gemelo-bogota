'use strict';
// Buses de TransMilenio de hace unos 2 min (site/buses-vivo.js, worker/src/buses.ts y
// pipelines/tm-buses): formato binario, ajuste a la forma, regla de 95 s, sin extrapolar, sin
// placas ni códigos de bus en el repo, sin rojos de la marca, textos aprobados y peso.
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { spawnSync } = require('child_process');
const { revisar, cierre } = require('./util');

const raiz = path.join(__dirname, '..');
const leer = (r) => fs.readFileSync(path.join(raiz, r), 'utf8');
const P = require('../site/buses-vivo.js');
const T = P.TEXTOS;

// ── 1. Recorridos del sitio ──
const dirT = path.join(raiz, 'site/datos/transporte');
const idx = JSON.parse(fs.readFileSync(path.join(dirT, 'tm-shapes.json'), 'utf8'));
const bins = fs.readdirSync(dirT).filter((f) => /^tm-shapes-[0-9a-f]{8}\.bin$/.test(f));
revisar('un solo binario de recorridos en el sitio, el que nombra el índice', bins.length === 1 && bins[0] === idx.archivo, bins.join());
const bin = fs.readFileSync(path.join(dirT, idx.archivo));
const ab = (b) => b.buffer.slice(b.byteOffset, b.byteOffset + b.length);
const F = P.leerFormas(ab(bin));
revisar('la versión es el sha256 del binario', require('crypto').createHash('sha256').update(bin).digest('hex').startsWith(idx.version) && idx.archivo === `tm-shapes-${idx.version}.bin`);
revisar('153 formas troncales y duales, una por ruta', F.formas.length === idx.formas.length && F.rutas.length === idx.rutas && F.formas.length > 100, `${F.formas.length} / ${F.rutas.length}`);
revisar('los metros del visor son los del pipeline (y del Worker)', F.formas.every((f, i) => Math.abs(f.largo - idx.formas[i].m) < 1));
revisar('ninguna forma pasa de 65 535 m (caben en u16)', F.formas.every((f) => f.largo < 65535));
revisar('cada ruta tiene nombre corto', F.rutas.every((r) => r.nombre && r.nombre.length <= 12));
revisar('índice: CC BY-SA 4.0, fuente GTFS de TransMilenio S.A. y fecha', idx.licencia.id === 'CC-BY-SA-4.0' && idx.fuente.nombre === 'GTFS de TransMilenio S.A.' && /^\d{4}-\d{2}-\d{2}$/.test(idx.fuente.fecha));
revisar('índice: lista de las demás rutas para contar las que no están en el GTFS', Array.isArray(idx.otras_rutas) && idx.otras_rutas.length > 500);
const gzBin = zlib.gzipSync(bin, { level: 9 }).length;
revisar('recorridos livianos: menos de 20 KB comprimidos', gzBin < 20000, `${gzBin} B`);
revisar('coordenadas dentro de Bogotá', F.formas.every((f) => f.lon.every((x) => x > -74.35 && x < -73.95) && f.lat.every((y) => y > 4.4 && y < 4.9)));

// ── 2. Ajuste a la forma: metro → punto y de vuelta ──
const f0 = F.formas[0];
const proyectar = (f, lon, lat) => {
  let mejor = Infinity, m = 0;
  for (let i = 1; i < f.lon.length; i++) {
    const ax = f.lon[i - 1] * P.KX, ay = f.lat[i - 1] * P.KY, dx = f.lon[i] * P.KX - ax, dy = f.lat[i] * P.KY - ay, l2 = dx * dx + dy * dy;
    let u = l2 ? ((lon * P.KX - ax) * dx + (lat * P.KY - ay) * dy) / l2 : 0; u = Math.max(0, Math.min(1, u));
    const d = Math.hypot(ax + u * dx - lon * P.KX, ay + u * dy - lat * P.KY);
    if (d < mejor) { mejor = d; m = f.acum[i - 1] + u * Math.sqrt(l2); }
  }
  return { d: mejor, m };
};
let peor = 0;
for (let m = 0; m < f0.largo; m += 997) { const [lon, lat] = P.puntoEn(f0, m); const p = proyectar(f0, lon, lat); peor = Math.max(peor, p.d, Math.abs(p.m - m) > 2 && f0.largo > 0 ? Math.abs(p.m - m) : 0); }
revisar('un metro sobre la forma da un punto sobre ella, y ese punto vuelve a su metro', peor < 2, `${peor.toFixed(2)} m`);
const fin = P.puntoEn(f0, f0.largo + 500);
revisar('más allá del final, en la punta (no se sale de la ruta)', fin[0] === f0.lon[f0.lon.length - 1] && fin[1] === f0.lat[f0.lat.length - 1]);

// ── 3. Respuesta binaria TMB1: ida y vuelta con un codificador igual al del Worker ──
function codificar(c, buses) {
  const l = [...buses].sort((a, b) => a.ruta - b.ruta || a.m1 - b.m1), n = l.length, out = Buffer.alloc(32 + 11 * n);
  out.write('TMB1', 0, 'latin1'); out.writeUInt32LE(c.hora, 4); out.writeUInt32LE(c.horaPrevia, 8); out.write(c.version, 12, 'latin1');
  out.writeUInt16LE(n, 20); out.writeUInt16LE(c.sinRuta, 22); out.writeUInt16LE(c.descartados, 24);
  l.forEach((b, i) => {
    const antes = i && l[i - 1].ruta === b.ruta ? l[i - 1].m1 : 0;
    out.writeUInt16LE(b.ruta, 32 + 2 * i); out.writeUInt16LE(b.m1 - antes, 32 + 2 * n + 2 * i); out.writeUInt16LE(b.m1 - b.m0, 32 + 4 * n + 2 * i);
    out.writeUInt16LE(c.hora - b.t1, 32 + 6 * n + 2 * i); out.writeUInt16LE(b.t1 - b.t0, 32 + 8 * n + 2 * i); out[32 + 10 * n + i] = b.banderas;
  });
  return out;
}
const H = 1796648000;
const buses = [
  { ruta: 3, m0: 1000, m1: 1400, t0: H - 80, t1: H - 20, banderas: 0 },
  { ruta: 3, m0: 5000, m1: 5000, t0: H - 30, t1: H - 30, banderas: 2 },
  { ruta: 120, m0: 200, m1: 260, t0: H - 70, t1: H - 10, banderas: 1 },
];
const cuerpo = codificar({ hora: H, horaPrevia: H - 61, version: idx.version, sinRuta: 35, descartados: 2 }, buses);
const R = P.leerRespuesta(ab(cuerpo));
revisar('cabecera: hora del feed, la anterior, versión de las formas y conteos', R.hora === H && R.horaPrevia === H - 61 && R.version === idx.version && R.sinRuta === 35 && R.descartados === 2 && R.n === 3);
revisar('columnas: ruta, metros, horas propias de cada bus y banderas', buses.every((b, i) => R.ruta[i] === b.ruta && R.m0[i] === b.m0 && R.m1[i] === b.m1 && R.t0[i] === b.t0 && R.t1[i] === b.t1 && R.banderas[i] === b.banderas));
let roto = false; try { P.leerRespuesta(ab(cuerpo.subarray(0, cuerpo.length - 1))); } catch { roto = true; }
revisar('una respuesta cortada se rechaza', roto);
const src = leer('worker/src/buses.ts');
revisar('el Worker escribe el mismo formato (TMB1, cabecera de 32 B, 11 B por bus)', /0x54, 0x4d, 0x42, 0x31/.test(src) && /CAB_BYTES = 32/.test(src) && /n \* 11/.test(src));

// ── 4. Sin extrapolar y regla de 95 s ──
revisar('antes de la primera medida: en la primera', P.metroA(1000, 1400, 100, 160, 50, false) === 1000);
revisar('en medio: proporcional al tiempo de cada bus', P.metroA(1000, 1400, 100, 160, 130, false) === 1200);
revisar('después de la última medida: quieto en ella, nunca más allá', P.metroA(1000, 1400, 100, 160, 1e9, false) === 1400);
let nunca = true;
for (let T = 0; T < 400; T += 7) { const m = P.metroA(1000, 1400, 100, 160, T, false); if (m > 1400 || m < 1000) nunca = false; }
revisar('en ningún instante sale del tramo medido', nunca);
revisar('reducir movimiento: salta a la última medida', P.metroA(1000, 1400, 100, 160, 130, true) === 1400);
revisar('un bus sin par (t0 = t1) queda quieto', P.metroA(1400, 1400, 160, 160, 130, false) === 1400);
const wsrc = src;
revisar('el Worker no empareja huecos de más de 95 s', /huecoMaxS: 95/.test(wsrc) && /a\.ts - p\.t1 > REGLAS\.huecoMaxS/.test(wsrc));
revisar('el Worker no anima retrocesos de más de 30 m ni más de 80 km/h', /atrasMaxM: 30/.test(wsrc) && /velMaxMS: 80 \/ 3\.6/.test(wsrc));
revisar('el visor marca «sin dato nuevo» pasados 95 s', P.REGLAS.huecoMaxS === 95 && /T - datos\.t1\[i\] > REGLAS\.huecoMaxS/.test(leer('site/buses-vivo.js')));

// ── 5. Reloj del dibujo y fuente parada ──
revisar('el dibujo va siempre igual de atrasado, y sigue siendo «unos 2 min»', P.REGLAS.retrasoS >= 90 && P.REGLAS.retrasoS < 150);
{
  const foto = (t0, m0, t1, m1, mas) => Object.assign({ n: t0.length, version: 'aaaaaaaa', ruta: t0.map((_, i) => i), t0, m0, t1, m1 }, mas);
  const a = P.enlazar(null, foto([0, 0], [100, 100], [80, 80], [500, 500]), 0);
  revisar('sin respuesta anterior: solo sus dos medidas', P.metroDe(a, 0, -10, false) === 100 && P.metroDe(a, 0, 40, false) === 300);
  // El bus 0 sigue; el 1 trae una primera medida que no es la última de antes.
  const b = P.enlazar(a, foto([80, 80], [500, 520], [120, 120], [700, 700]), 40);
  revisar('tres medidas seguidas: recorre los dos tramos', P.metroDe(b, 0, 40, false) === 300 && P.metroDe(b, 0, 80, false) === 500 && P.metroDe(b, 0, 100, false) === 600);
  revisar('si las medidas no empatan, no se une', P.metroDe(b, 1, 40, false) === 520);
  revisar('nunca más allá de la última', P.metroDe(b, 0, 1e9, false) === 700 && P.metroDe(b, 0, 40, true) === 700);
  const c = P.enlazar(b, foto([80, 80], [500, 520], [120, 120], [700, 700]), 40);
  revisar('la misma foto otra vez conserva el tramo de antes', P.metroDe(c, 0, 40, false) === 300);
  revisar('con otros recorridos no se une', P.metroDe(P.enlazar(a, foto([80], [500], [120], [700], { version: 'bbbbbbbb' }), 40), 0, 40, false) === 500);
  // Una fuente como la real del 26 dic: el bus marca cada 40 s, la marca sale 20 s después, la
  // respuesta llega cada 60 s, 43 s después de su encabezado, y el par une las dos últimas vistas.
  let previa = null, quieto = 0, total = 0, salto = 0, antes = null, t0 = 0, t1 = 0;
  for (let ahora = 600; ahora < 2000; ahora += 60) {
    t0 = t1; t1 = Math.floor((ahora - 63 - 18) / 40) * 40 + 18;
    previa = P.enlazar(previa, foto([t0], [t0 * 6], [t1], [t1 * 6]), ahora - P.REGLAS.retrasoS);
    if (ahora < 720) continue;
    for (let s = 0; s < 60; s++) {
      const m = P.metroDe(previa, 0, ahora + s - P.REGLAS.retrasoS, false);
      if (antes !== null) { total++; if (m === antes) quieto++; salto = Math.max(salto, Math.abs(m - antes)); }
      antes = m;
    }
  }
  revisar('con la cadencia real el bus avanza casi siempre y sin saltos', quieto / total < 0.15 && salto < 6 * 2.3);
  revisar('pregunta cada minuto; si la foto llega repetida, insiste pronto y luego se calma',
    P.proximoPedido(0, 45) === 60000 && P.proximoPedido(0, 80) === 45000 && P.proximoPedido(1, 90) === 8000 && P.proximoPedido(4, 150) === 20000 && P.proximoPedido(5, 200) === 60000 && P.proximoPedido(9, 1e9) === 60000);
  if (quieto / total >= 0.15 || salto >= 6 * 2.3) console.log({ quieto: quieto / total, salto });
}
revisar('fuente parada más de 3 min: quietos', P.estadoFuente(181) === 'quieta' && P.estadoFuente(170) === 'ok');
revisar('más de 10 min: capa apagada', P.estadoFuente(601) === 'apagada');

// ── 6. Textos aprobados (panel/transmilenio/12-rotulo-final.md) ──
revisar('casilla «Buses de TransMilenio, hace unos 2 min»', T.casilla === 'Buses de TransMilenio, hace unos 2 min' && /id="ver-buses"> Buses de TransMilenio, hace unos 2 min </.test(leer('site/index.html')));
revisar('sello con la hora del dibujo', T.sello === 'Así iban a las {h}. Posición aproximada: una estación más o menos.');
revisar('ficha de un bus: ruta y hora', T.fichaRuta === 'Ruta {r}. Así iba a las {h}.' && T.fichaQuieto === 'Ruta {r}. Sin dato nuevo desde las {h}');
revisar('nota troncal y variante del dual fuera de la troncal', T.notaTroncal.startsWith('Posición aproximada: puede ir una estación antes o después.') && T.notaDualFuera.startsWith('Posición aproximada. Entre dos') && !/estación/.test(T.notaDualFuera));
revisar('crédito con «No es de TransMilenio S.A. ni tiene su aval»', T.credito === 'Datos abiertos de TransMilenio S.A., CC BY-SA 4.0, posiciones ajustadas a la ruta. No es de TransMilenio S.A. ni tiene su aval.');
revisar('fuente parada y capa apagada', T.fuenteQuieta === 'Sin posiciones nuevas desde las {h}. Los buses quedan quietos.' && T.noDisponible === 'Buses no disponibles por ahora.');
revisar('«a las 8:28 a. m.» no repite el punto', P.conHora(T.sello, '8:28 a. m.').startsWith('Así iban a las 8:28 a. m. Posición'));
const visibles = Object.values(T).join(' ') + ' ' + (leer('site/index.html').match(/id="ver-buses">[^<]*/) || [''])[0];
revisar('nunca «llega en», «en la estación» ni minutos de llegada', !/llega en|en la estaci[oó]n|llegar[aá] en|\d+\s*min(utos)? para llegar|pr[oó]ximo bus/i.test(visibles));
revisar('nada de ocupación, retrasos, cancelados, desvíos ni velocidad', !/ocupaci|retras|cancelad|desv[ií]o|velocidad|km\/h/i.test(visibles));
revisar('nada de «en vivo» ni «tiempo real»', !/en vivo|tiempo real/i.test(visibles));
revisar('sin rayas largas en los textos', !/—|–/.test(visibles));
revisar('la troncal se puede apagar en un solo lugar', (leer('site/buses-vivo.js').match(/MOSTRAR_TRONCAL = /g) || []).length === 1 && typeof P.MOSTRAR_TRONCAL === 'boolean');

// ── 7. Colores y modelos: planos, rojo propio, sin el rojo de la marca ──
const hex = [...Object.values(P.COLORES.dia), ...Object.values(P.COLORES.noche)];
const cssBuses = leer('site/estilo.css').split('buses-vivo.js')[1] || '';
const todos = hex.concat(cssBuses.match(/#[0-9a-f]{6}\b/gi) || []);
function hsl(h) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
  const s = d ? d / (1 - Math.abs(2 * l - 1)) : 0;
  let hue = 0;
  if (d) hue = mx === r ? 60 * (((g - b) / d) % 6) : mx === g ? 60 * ((b - r) / d + 2) : 60 * ((r - g) / d + 4);
  return { h: (hue + 360) % 360, s, l };
}
// LM (2026-12-07): buses rojos, pero un rojo propio. Ningún color de la capa queda cerca (distancia
// RGB < 40) de los rojos de la marca ni del rojo de estaciones que se quitó en la Fase 0.
const MARCA = ['#b8312f', '#b82020', '#dc212c', '#c60c30', '#e30613', '#ff0000'];
const dist = (a, b) => Math.hypot(...[1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16) - parseInt(b.slice(i, i + 2), 16)));
const cercaMarca = todos.filter((c) => MARCA.some((m) => dist(c, m) < 40));
revisar('rojo propio: ningún color cerca del rojo de la marca de TransMilenio', cercaMarca.length === 0 && !new RegExp(MARCA.map((m) => m.slice(1)).join('|'), 'i').test(leer('site/buses-vivo.js') + cssBuses), cercaMarca.join());
revisar('los buses son rojos (decisión de LM)', [P.COLORES.dia.troncal, P.COLORES.dia.dual].every((c) => { const x = hsl(c); return x.s > 0.3 && (x.h < 20 || x.h > 340); }));
revisar('todos los colores son #rrggbb', hex.every((c) => /^#[0-9a-f]{6}$/i.test(c)));
// Modelos 3D: articulado de 18 m y dual de 12 m, mallas cerradas de triángulos con normal unitaria.
const mT = P.mallaBus(true), mD = P.mallaBus(false);
const largo = (m) => { let a = Infinity, b = -Infinity; for (let i = 0; i < m.length; i += 7) { a = Math.min(a, m[i]); b = Math.max(b, m[i]); } return b - a; };
revisar('malla: triángulos completos de 7 números por vértice', mT.length % 21 === 0 && mD.length % 21 === 0);
revisar('troncal articulado de unos 18 m y dual de unos 12 m', Math.abs(largo(mT) - 18) < 0.1 && Math.abs(largo(mD) - 12) < 0.1, largo(mT) + ' ' + largo(mD));
revisar('normales unitarias y materiales válidos', [mT, mD].every((m) => { for (let i = 0; i < m.length; i += 7) { if (Math.abs(Math.hypot(m[i + 3], m[i + 4], m[i + 5]) - 1) > 1e-6 || !(m[i + 6] >= 0 && m[i + 6] <= 4)) return false; } return true; }));
revisar('el troncal trae fuelle y el dual no', [...Array(mT.length / 7).keys()].some((v) => mT[7 * v + 6] === 4) && ![...Array(mD.length / 7).keys()].some((v) => mD[7 * v + 6] === 4));
revisar('borde claro: de día y de noche, y el borde no escribe profundidad', hsl(P.COLORES.dia.contorno).l > 0.9 && hsl(P.COLORES.noche.contorno).l > 0.9 && /gl\.depthMask\(!pasada\)/.test(leer('site/buses-vivo.js')) && P.MODELO.BORDE_PX > 0);
revisar('mallas livianas (menos de 600 vértices)', mT.length / 7 < 600 && mD.length / 7 < 600);
revisar('el agrandado solo cambia tamaño, nunca posición', /vec4\(a_i\.xyz \+ o, 1\.0\)/.test(leer('site/buses-vivo.js')) && P.MODELO.LARGO_MIN_PX > 0);
revisar('sin degradados', !/gradient/i.test(leer('site/buses-vivo.js') + cssBuses));
revisar('troncal y dual se distinguen por forma (círculo y rombo) y por tono', /abs\(p\.x\) \+ abs\(p\.y\)/.test(leer('site/buses-vivo.js')) && P.COLORES.dia.troncal !== P.COLORES.dia.dual && P.COLORES.noche.troncal !== P.COLORES.noche.dual);

// ── 8. Ninguna placa ni código de bus en el repo ──
// Patrón de placa colombiana: tres letras y tres números. Se descartan códigos que no son
// placas y que el repo sí trae: nubes del METAR (FEW015…), modelos de geoide (EGM200, COL200),
// y binarios de terceros (fuentes del mapa, hashes de npm, tipos generados).
const PLACA = /[A-Z]{3}\d{3}/g;
const NO_PLACA = /^(FEW|SCT|BKN|OVC)\d{3}$|^(EGM|COL)200$/;
// site/ar/vendor: three sin modificar (sus colores en hexadecimal y nombres de espacios de color parecen placas)
const SALTAR = /^mapa-base\/salida|^site\/ar\/vendor\/|^site\/fuentes\/.*\.pbf$|package-lock\.json$|worker-configuration\.d\.ts$|\.(png|jpg|jpeg|webp|pmtiles|gz|glb|ico|blend)$/;
const archivos = spawnSync('git', ['ls-files', '--cached', '--others', '--exclude-standard'], { cwd: raiz, encoding: 'utf8' }).stdout.split('\n').filter((f) => f && !SALTAR.test(f));
const conPlaca = [];
for (const f of archivos) {
  let t; try { t = fs.readFileSync(path.join(raiz, f)).toString('latin1'); } catch { continue; }
  const m = (t.match(PLACA) || []).filter((x) => !NO_PLACA.test(x));
  if (m.length) conPlaca.push(`${f}: ${m[0]}`);
}
revisar(`ningún archivo del repo trae algo con forma de placa (${archivos.length} archivos)`, conPlaca.length === 0, conPlaca.slice(0, 5).join('; '));
const muestras = ['worker/test/posiciones-muestra-1.pb', 'worker/test/posiciones-muestra-2.pb'];
const idsMuestra = muestras.map((f) => (fs.readFileSync(path.join(raiz, f)).toString('latin1').match(/v\d+/g) || []).length);
revisar('las muestras del Worker traen ids de orden («v1», «v2»…), no códigos de bus', idsMuestra.every((n) => n > 5000));
const lector = leer('worker/src/gtfsrt.ts');
revisar('el lector del Worker solo lee vehicle.id, nunca la placa ni la etiqueta', /campoDe\(k4\) === 1 && tipoDe\(k4\) === 2\) v\.id = texto\(f4\)/.test(lector) && !/license_plate\s*=|v\.placa|v\.label/.test(lector));
revisar('la respuesta del Worker no lleva textos del bus (solo números)', !/texto|TextEncoder/.test(src.split('export function codificar')[1].split('export interface BusLeido')[0]));

// ── 9. Cableado, CSP, service worker y peso ──
const html = leer('site/index.html');
const mapa = leer('site/mapa.js');
revisar('casilla de color en la pestaña Ahora, junto a la frecuencia', /data-pestana="ahora" data-tipo="color"><input type="checkbox" id="ver-buses">/.test(html) && html.indexOf('ver-frecuencia') < html.indexOf('ver-buses'));
revisar('bloque propio en la leyenda', html.includes('data-capa="buses"') && html.includes('id="buses-leyenda"'));
revisar('mapa.js la carga perezosa con capaViva, la consulta al tocar y la nombra en el aviso', /capaViva\(\{ caja: 'ver-buses'[^)]*script: 'buses-vivo\.js'/.test(mapa) && mapa.includes('B.busesVivo.tocar(e)') && mapa.includes("'ver-buses': ['los buses de hace unos 2 min'"));
const meta = (html.match(/<meta name="bogotwin-worker" content="([^"]*)">/) || [])[1];
const csp = (html.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/) || [])[1] || '';
const connect = (csp.match(/connect-src ([^;]+)/) || [])[1] || '';
revisar('la dirección del Worker está en un solo lugar (meta bogotwin-worker)', meta !== undefined);
// Con la meta llena, la CSP tiene que dejar conectar a ese origen exacto; vacía, la casilla se esconde.
function cspDejaWorker(h) {
  const me = (h.match(/<meta name="bogotwin-worker" content="([^"]*)">/) || [])[1];
  const cs = (h.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/) || [])[1] || '';
  const co = (cs.match(/connect-src ([^;]+)/) || [])[1] || '';
  if (!me) return /casillaBuses\.closest\('label'\)\.hidden = true/.test(mapa);
  let origen; try { origen = new URL(me).origin; } catch { return false; }
  return co.split(/\s+/).includes(origen);
}
revisar('si hay Worker, su origen está en connect-src; si no, la casilla se esconde', cspDejaWorker(html), meta || '(vacía)');
const W = 'https://gemelo-bogota-asistente.ejemplo.workers.dev';
const conMeta = (h, url) => h.replace(/<meta name="bogotwin-worker" content="[^"]*">/, `<meta name="bogotwin-worker" content="${url}">`);
const conConnect = (h, extra) => h.replace(/connect-src ([^;]+)/, (_, c) => 'connect-src ' + c + extra);
revisar('la prueba de la CSP muerde: meta llena sin su origen en connect-src falla', !cspDejaWorker(conMeta(html, W)) && cspDejaWorker(conConnect(conMeta(html, W), ' ' + W)) && !cspDejaWorker(conConnect(conMeta(html, W + '/'), ' https://otro.workers.dev')));
revisar('la dirección del Worker es https o está vacía', !meta || /^https:\/\//.test(meta));
const sw = require('../site/sw.js');
const ctx = { origen: 'https://caamanoluismiguel.github.io', base: 'https://caamanoluismiguel.github.io/gemelo-bogota/', version: 'c8e307957490', teselas: {} };
revisar('el service worker no guarda /tm/buses (ni de otro origen ni del mismo)', sw.clasificar('GET', 'https://gemelo-bogota-asistente.ejemplo.workers.dev/tm/buses', ctx) === null && sw.clasificar('GET', 'https://caamanoluismiguel.github.io/gemelo-bogota/tm/buses', ctx) === null);
const js = leer('site/buses-vivo.js');
revisar('pide cada 60 s, solo con la pestaña a la vista y alguien tocando en los últimos 30 min', /pedirCadaMs: 60000/.test(js) && /inactivoMs: 30 \* 60000/.test(js) && /if \(document\.hidden\) return;\s*if \(inactiva\(\)\)/.test(js));
revisar('repinta 1 o 2 veces por segundo; de cerca, con buses a la vista y alguien mirando, hasta 15, nunca a 60', /return z >= 13 \? 500 : 1000;/.test(js)
  && /cercanos && Date\.now\(\) - ultimaInteraccion < REGLAS\.suaveMs\) return .*\? 100 : 66;/.test(js) && P.REGLAS.suaveMs <= 120000 && !/requestAnimationFrame/.test(js));
{
  // Pose por dos puntos de la ruta: una esquina en ángulo recto, 100 m al este y 100 m al sur.
  const gx = 100 / P.KX, gy = 100 / P.KY;
  const f = { lon: [-74, -74 + gx, -74 + gx], lat: [4.65, 4.65, 4.65 - gy], acum: [0, 100, 200] };
  const g = (d) => Math.atan2(d[1], d[0]) * 180 / Math.PI;
  const recta = P.poseEn(f, 50, true), esquina = P.poseEn(f, 100, true);
  revisar('en la recta los dos cuerpos del articulado van derechos', Math.abs(g(recta.del)) < 1e-6 && Math.abs(g(recta.tras)) < 1e-6);
  revisar('en la esquina el articulado se dobla: adelante ya mira al sur y atrás todavía al este', g(esquina.del) > 70 && g(esquina.tras) < 10, `${g(esquina.del).toFixed(0)}° y ${g(esquina.tras).toFixed(0)}°`);
  const giros = Array.from({ length: 81 }, (_, i) => g(P.poseEn(f, 90 + i * 0.25, false).del));
  revisar('el rumbo gira de a poco, sin salto en el vértice', Math.max(...giros.slice(1).map((v, i) => Math.abs(v - giros[i]))) < 8 && giros[0] < 1 && giros[80] > 89, `paso mayor ${Math.max(...giros.slice(1).map((v, i) => Math.abs(v - giros[i]))).toFixed(1)}° cada 25 cm`);
  revisar('en la punta de la ruta también hay rumbo', [0, 200].every((m) => { const q = P.poseEn(f, m, true); return [q.del, q.tras].every((d) => Math.abs(Math.hypot(...d) - 1) < 1e-9); }));
}
revisar('respeta «reducir movimiento»', /prefers-reduced-motion: reduce/.test(js) && /reducido\.matches/.test(js));
revisar('capa WebGL propia (custom) con atribución en el mapa', /type: 'custom'/.test(js) && /attribution: TEXTOS\.credito/.test(js));
revisar('ficha y sello con marca «medido», licencia y fuente', (js.match(/B\.meta\(\{ tipo: 'medido'/g) || []).length >= 2);
const gzJs = zlib.gzipSync(fs.readFileSync(path.join(raiz, 'site/buses-vivo.js')), { level: 9 }).length;
const dicho = Number((html.match(/hace unos 2 min <span class="nota-inline">\((\d+) KB/) || [])[1]);
revisar('script liviano: menos de 16 KB comprimido (con los modelos 3D)', gzJs < 16000, `${gzJs} B`);
revisar('el peso de la casilla se parece a script + recorridos', Math.abs(dicho * 1000 - (gzJs + gzBin)) / (gzJs + gzBin) < 0.15, `${dicho} KB / ${((gzJs + gzBin) / 1000).toFixed(1)} KB`);
revisar('no se baja antes de prender la capa', !/buses-vivo\.js/.test(html));

// ── 10. Fuentes y llms.txt ──
const fu = leer('site/fuentes.html');
const fila = (fu.match(/<tr><td>Buses de TransMilenio, hace unos 2 min[\s\S]*?<\/tr>/) || [''])[0];
revisar('fila en fuentes.html: medido, CC BY-SA 4.0, cada minuto, sin aval', fila.includes('data-marca="medido"') && fila.includes('by-sa/4.0') && /cada minuto/.test(fila) && /ni tiene su aval/.test(fila));
const noTiene = (fu.match(/<li><strong>Tráfico de carros[\s\S]*?<\/li>/) || [''])[0];
revisar('«Lo que este visor no tiene» dice lo que sí y lo que no', (P.MOSTRAR_TRONCAL ? /troncales y duales/.test(noTiene) : /buses duales/.test(noTiene) && /troncales, cuando terminemos de medir/.test(noTiene)) && /lleno/.test(noTiene) && /retrasos/.test(noTiene) && /zonales/.test(noTiene) && /tráfico de carros/.test(noTiene) && !/Posición de los buses ni tráfico/.test(fu));
const llms = leer('site/llms.txt');
revisar('llms.txt: los recorridos sí, el vivo sin enlace de descarga', llms.includes('datos/transporte/tm-shapes.json') && !/\]\([^)]*tm\/buses/.test(llms));

// ── 11. Pipeline en Python sobre un GTFS de juguete ──
const r = spawnSync('python3', ['-I', path.join(__dirname, 'tm_shapes_gtfs.py')], { encoding: 'utf8' });
process.stdout.write(r.stdout || '');
revisar('pipeline de recorridos: pruebas de Python', r.status === 0, (r.stderr || '').slice(-300));

cierre('Buses de TransMilenio, hace unos 2 min');
