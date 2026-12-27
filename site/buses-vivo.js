'use strict';
// Buses troncales y duales de TransMilenio de hace unos 2 minutos.
//
// El Worker (worker/src/buses.ts) pide la posición de cada bus a TransMilenio una vez por minuto,
// la pega al recorrido de su ruta y entrega, por bus, dónde estaba antes y dónde está ahora
// sobre ese recorrido, con la hora propia de cada medida. Aquí cada bus se desliza por su ruta
// entre sus posiciones medidas, con el reloj del dibujo atrasado: lo que ves pasó hace unos 2 min.
// Al llegar a la última posición medida se queda quieto hasta la respuesta siguiente. Nunca se adelanta (no se extrapola) ni dice en qué estación está un bus.
//
// Los recorridos (datos/transporte/tm-shapes-<versión>.bin, pipelines/tm-buses) son los mismos
// que usa el Worker: un metro solo vale sobre esa línea. Se bajan solo al prender la capa.
// Capa WebGL propia (puntos), repintada 1 o 2 veces por segundo, no a 60 cuadros. Con
// «reducir movimiento» del sistema no hay animación: cada bus salta a su última posición.
// Las funciones puras se prueban en Node (pruebas/buses-vivo.prueba.js).
(function (raiz) {
  // ── Lo que se puede cambiar en un solo lugar ──
  // Si la medición de la tarde no sostiene la troncal (panel/transmilenio/12), queda en false y
  // la capa muestra solo los duales.
  const MOSTRAR_TRONCAL = true;
  // Textos aprobados (panel/transmilenio/12-rotulo-final.md). {h} es una hora de Bogotá.
  const TEXTOS = {
    casilla: 'Buses de TransMilenio, hace unos 2 min',
    titulo: 'Buses de TransMilenio, hace unos 2 min',
    sello: 'Así iban a las {h}. Posición aproximada: una estación más o menos.',
    selloSoloDual: 'Así iban a las {h}. Posición aproximada.',
    fichaRuta: 'Ruta {r}. Así iba a las {h}.',
    fichaQuieto: 'Ruta {r}. Sin dato nuevo desde las {h}',
    notaTroncal: 'Posición aproximada: puede ir una estación antes o después. Entre dos posiciones medidas, el camino es dibujado. No sirve para saber cuándo llega tu bus ni dice si va lleno. Solo troncales y duales; faltan los buses cuya ruta no está en el horario publicado.',
    notaDualFuera: 'Posición aproximada. Entre dos posiciones medidas, el camino es dibujado. No sirve para saber cuándo llega tu bus ni dice si va lleno. Solo troncales y duales; faltan los buses cuya ruta no está en el horario publicado.',
    credito: 'Datos abiertos de TransMilenio S.A., CC BY-SA 4.0, posiciones ajustadas a la ruta. No es de TransMilenio S.A. ni tiene su aval.',
    fuenteQuieta: 'Sin posiciones nuevas desde las {h}. Los buses quedan quietos.',
    noDisponible: 'Buses no disponibles por ahora.',
    trayendo: 'Trayendo los buses…',
    sinWebgl: 'Este navegador no puede dibujar los buses (le falta WebGL2).',
    troncal: 'Troncal',
    dual: 'Dual',
    fuente: 'TransMilenio S.A., GTFS Realtime'
  };
  const LICENCIA = { nombre: 'CC BY‑SA 4.0', url: 'https://creativecommons.org/licenses/by-sa/4.0/deed.es' };
  // Rojo ladrillo propio (decisión de LM, 2026-12-07): se reconoce como bus rojo sin copiar el
  // rojo de la marca de TransMilenio. Lejos, troncal: círculo; dual: rombo y un tono más claro.
  // Cerca, modelos 3D: vidrio, techo y chasis planos, sin degradados. De noche, ventanas con luz.
  const COLORES = {
    dia: { troncal: '#8a3324', dual: '#b5573f', borde: '#ffffff', contorno: '#ffffff', vidrio: '#25303a', techo: '#d8d2c8', chasis: '#1c2127', fuelle: '#3a3d42' },
    noche: { troncal: '#e0806a', dual: '#f2b3a2', borde: '#1b212c', contorno: '#f4efe6', vidrio: '#f1d48a', techo: '#9a948c', chasis: '#14171b', fuelle: '#2c2f33' }
  };
  // Modelos 3D (metros; +x es el frente, centro en 0). Troncal: articulado de 18 m con fuelle;
  // dual: padrón de 12 m. Cajas sencillas, iluminación plana. Desde el zoom ZOOM_3D se dibujan en
  // 3D; más lejos, puntos. Si el bus queda más corto que LARGO_MIN_PX en pantalla, se agranda
  // (solo de tamaño, nunca de posición) para que se vea. Un borde claro de BORDE_PX lo separa de los
  // techos de ladrillo: se dibuja la misma malla inflada, sin escribir profundidad, y el bus encima.
  const MODELO = { ZOOM_3D: 15, LARGO_MIN_PX: 36, BORDE_PX: 2, ANCHO: 2.55, ALTO: 3.15 };
  const MAT = { cuerpo: 0, vidrio: 1, techo: 2, chasis: 3, fuelle: 4 };
  function mallaBus(articulado) {
    const v = [];
    const cara = (p, n, mat) => { for (const i of [0, 1, 2, 0, 2, 3]) v.push(p[i][0], p[i][1], p[i][2], n[0], n[1], n[2], mat); };
    const caja = (x0, x1, y0, y1, z0, z1, mat) => {
      cara([[x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [x1, y0, z1]], [1, 0, 0], mat);
      cara([[x0, y1, z0], [x0, y0, z0], [x0, y0, z1], [x0, y1, z1]], [-1, 0, 0], mat);
      cara([[x0, y1, z0], [x0, y1, z1], [x1, y1, z1], [x1, y1, z0]], [0, 1, 0], mat);
      cara([[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]], [0, -1, 0], mat);
      cara([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1], mat);
      cara([[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0]], [0, 0, -1], mat);
    };
    const a = MODELO.ANCHO / 2, h = MODELO.ALTO;
    const tramo = (x0, x1, frente) => {
      caja(x0 + 0.6, x1 - 0.6, -a + 0.15, a - 0.15, 0.05, 0.55, MAT.chasis);
      caja(x0, x1, -a, a, 0.55, h, MAT.cuerpo);
      caja(x0 + 0.4, frente ? x1 + 0.02 : x1 - 0.4, -a - 0.02, a + 0.02, 1.65, 2.65, MAT.vidrio);
      caja(x0 + 1.8, x1 - 1.8, -a + 0.75, a - 0.75, h, h + 0.3, MAT.techo);   // equipo del techo; el techo es rojo
    };
    if (articulado) {
      tramo(-0.4, 9, true);
      caja(-1.3, -0.4, -a + 0.12, a - 0.12, 0.6, h - 0.1, MAT.fuelle);
      tramo(-9, -1.3, false);
    } else {
      tramo(-6, 6, true);
    }
    return new Float32Array(v);
  }
  // inactivoMs: sin tocar la página en 30 min, deja de pedir hasta que vuelvan a tocarla.
  const REGLAS = { huecoMaxS: 95, quietaS: 180, apagadaS: 600, pedirCadaMs: 60000, inactivoMs: 30 * 60000, suaveMs: 2 * 60000, retrasoS: 145 };

  // ── Geometría (la misma cuenta que worker/src/formas.ts y pipelines/tm-buses) ──
  const LAT0 = 4.65, KX = 111320 * Math.cos(LAT0 * Math.PI / 180), KY = 110574;

  function leerFormas(ab) {
    const buf = new Uint8Array(ab), dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
    if (String.fromCharCode(buf[0], buf[1], buf[2], buf[3]) !== 'TMS1') throw new Error('no es TMS1');
    const n = dv.getUint16(4, true);
    let o = 8;
    const cuantos = [];
    for (let i = 0; i < n; i++, o += 4) cuantos.push(dv.getUint32(o, true));
    const tipos = buf.slice(o, o + n);
    o += n; o += (4 - (o % 4)) % 4;
    let px = 0, py = 0;
    const formas = [];
    for (let k = 0; k < n; k++) {
      const c = cuantos[k];
      if (o + c * 8 > buf.length) throw new Error('corto');
      const lon = new Float64Array(c), lat = new Float64Array(c), acum = new Float64Array(c);
      for (let i = 0; i < c; i++, o += 8) {
        px += dv.getInt32(o, true); py += dv.getInt32(o + 4, true);
        lon[i] = px * 1e-5; lat[i] = py * 1e-5;
        if (i) acum[i] = acum[i - 1] + Math.hypot((lon[i] - lon[i - 1]) * KX, (lat[i] - lat[i - 1]) * KY);
      }
      formas.push({ tipo: tipos[k], lon, lat, acum, largo: c ? acum[c - 1] : 0 });
    }
    const td = new TextDecoder();
    const nr = dv.getUint16(o, true); o += 2;
    const rutas = [];
    for (let i = 0; i < nr; i++) {
      const forma = dv.getUint16(o, true), li = buf[o + 2]; o += 3;
      const id = td.decode(buf.subarray(o, o + li)); o += li;
      const ln = buf[o]; o += 1;
      const nombre = td.decode(buf.subarray(o, o + ln)); o += ln;
      if (forma >= n) throw new Error('forma fuera de rango');
      rutas.push({ id, nombre, forma });
    }
    if (o !== buf.length) throw new Error('sobran bytes');
    return { formas, rutas };
  }

  // Respuesta TMB1 del Worker (formato en worker/src/buses.ts).
  function leerRespuesta(ab) {
    const buf = new Uint8Array(ab), dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
    if (buf.length < 32 || String.fromCharCode(buf[0], buf[1], buf[2], buf[3]) !== 'TMB1') throw new Error('no es TMB1');
    const hora = dv.getUint32(4, true), n = dv.getUint16(20, true), C = 32;
    if (buf.length !== C + 11 * n) throw new Error('largo');
    const ruta = new Uint16Array(n), m0 = new Float64Array(n), m1 = new Float64Array(n), t0 = new Float64Array(n), t1 = new Float64Array(n), banderas = new Uint8Array(n);
    for (let i = 0; i < n; i++) {
      ruta[i] = dv.getUint16(C + 2 * i, true);
      const antes = i > 0 && ruta[i - 1] === ruta[i] ? m1[i - 1] : 0;
      m1[i] = antes + dv.getUint16(C + 2 * n + 2 * i, true);
      m0[i] = m1[i] - dv.getUint16(C + 4 * n + 2 * i, true);
      t1[i] = hora - dv.getUint16(C + 6 * n + 2 * i, true);
      t0[i] = t1[i] - dv.getUint16(C + 8 * n + 2 * i, true);
      banderas[i] = buf[C + 10 * n + i];
    }
    return { hora, horaPrevia: dv.getUint32(8, true), version: String.fromCharCode(...buf.subarray(12, 20)),
      sinRuta: dv.getUint16(22, true), descartados: dv.getUint16(24, true), n, ruta, m0, m1, t0, t1, banderas };
  }

  // Metro sobre la forma → [lon, lat, índice del tramo, fracción]. Fuera de la forma, a su punta.
  function puntoEn(f, m) {
    const a = f.acum, ult = a.length - 1;
    if (m <= 0) return [f.lon[0], f.lat[0], 0, 0];
    if (m >= a[ult]) return [f.lon[ult], f.lat[ult], Math.max(0, ult - 1), 1];
    let lo = 0, hi = ult;
    while (hi - lo > 1) { const md = (lo + hi) >> 1; if (a[md] <= m) lo = md; else hi = md; }
    const u = (m - a[lo]) / ((a[hi] - a[lo]) || 1);
    return [f.lon[lo] + u * (f.lon[hi] - f.lon[lo]), f.lat[lo] + u * (f.lat[hi] - f.lat[lo]), lo, u];
  }

  // Metro que se dibuja a la hora T (segundos). Entre las dos medidas, proporcional al tiempo;
  // antes de la primera, en la primera; después de la segunda, quieto en la segunda. Nunca más
  // allá de m1: no se extrapola. Con «quietos» (reducir movimiento o fuente parada), en m1.
  function metroA(m0, m1, t0, t1, T, quietos) {
    if (quietos || !(t1 > t0)) return m1;
    if (T <= t0) return m0;
    if (T >= t1) return m1;
    return m0 + (m1 - m0) * (T - t0) / (t1 - t0);
  }

  // Reloj del dibujo: siempre REGLAS.retrasoS detrás del presente, así nunca salta. Medido con la
  // fuente real (26 dic 2026): con 103 s cada bus llegaba a su última marca y paraba (avanzaba el
  // 41 % del tiempo); con 145 s avanza el 95 %. Desde 150 ya no serían «unos 2 min».

  // Une cada bus con la respuesta anterior: si su primera medida es la última de entonces (misma
  // ruta, hora y metro), recuerda también la de antes. Tres medidas reales, sin saber qué bus es.
  // Si había parado en su última marca, alcanza en 15 s el sitio que le toca (dm) en vez de saltar.
  function enlazar(antes, d, T) {
    d.mp = d.m0.slice(); d.tp = d.t0.slice(); d.dm = new Float64Array(d.n); d.tm = T;
    if (!antes || antes.version !== d.version) return d;
    const clave = (x, i, t, m) => x.ruta[i] + '|' + t[i] + '|' + m[i], fin = new Map();
    for (let j = 0; j < antes.n; j++) fin.set(clave(antes, j, antes.t1, antes.m1), j);
    for (let i = 0; i < d.n; i++) {
      if (!(d.t1[i] > d.t0[i])) continue;
      let j = fin.get(clave(d, i, d.t1, d.m1));
      if (j !== undefined) { d.mp[i] = antes.mp[j]; d.tp[i] = antes.tp[j]; }
      else if ((j = fin.get(clave(d, i, d.t0, d.m0))) !== undefined) { d.mp[i] = antes.m0[j]; d.tp[i] = antes.t0[j]; }
      else continue;
      const falta = metroDe(antes, j, T, false) - metroDe(d, i, T, false);
      if (Math.abs(falta) < 500) d.dm[i] = falta;
    }
    return d;
  }
  // Metro del bus i a la hora T, con sus dos o tres medidas.
  function metroDe(d, i, T, quietos) {
    if (quietos) return d.m1[i];
    const m = T < d.t0[i] && d.tp[i] < d.t0[i] ? metroA(d.mp[i], d.m0[i], d.tp[i], d.t0[i], T) : metroA(d.m0[i], d.m1[i], d.t0[i], d.t1[i], T);
    return m + (d.dm[i] ? d.dm[i] * Math.min(1, Math.max(0, 1 - (T - d.tm) / 15)) : 0);
  }

  // Cuándo volver a preguntar (ms). El Worker trae una foto por minuto. Si la que llegó ya venía
  // vieja, se pregunta antes para caer justo después de la foto; si llega repetida, se insiste
  // pronto; si la fuente sigue parada, otra vez cada minuto.
  const proximoPedido = (repetidas, edad) => [edad > 70 ? 45000 : 0, 8000, 8000, 12000, 20000][repetidas] || REGLAS.pedirCadaMs;

  // Estado de la fuente según la edad del encabezado: 'ok', 'quieta' (> 3 min) o 'apagada' (> 10 min).
  function estadoFuente(edadS) {
    if (!(edadS >= 0) && edadS !== 0) return 'apagada';
    if (edadS > REGLAS.apagadaS) return 'apagada';
    if (edadS > REGLAS.quietaS) return 'quieta';
    return 'ok';
  }

  // «a las 8:28 a. m.» seguido de punto no repite el punto.
  const conHora = (t, h) => t.replace(/\{h\}(\.?)/, (_, p) => h + (p && !/\.$/.test(h) ? p : ''));
  const DUAL = 1, HUECO = 2;
  // Dónde y cómo va el bus en el metro m de su recorrido. El rumbo no es el del tramo (giraba de
  // golpe en cada vértice): sale de dos puntos de la ruta, como los ejes de un bus de verdad. El
  // articulado va anclado en el fuelle, y sus dos cuerpos miran cada uno a su punto: se dobla solo
  // en la curva. Devuelve { lon, lat, seg, u, del: [x, y], tras: [x, y] }; las direcciones van en el
  // plano de Mercator (x al este, y al sur).
  const FUELLE = -0.85;   // m del modelo: donde se unen los dos cuerpos
  function poseEn(f, m, articulado) {
    const c = articulado ? puntoEn(f, m + FUELLE) : puntoEn(f, m);
    const a = puntoEn(f, m + (articulado ? 6.5 : 3.5)), b = puntoEn(f, m - (articulado ? 7.5 : 3.5));
    const dir = (p, q) => {
      const x = (q[0] - p[0]) * KX, y = -(q[1] - p[1]) * KY, l = Math.hypot(x, y);
      return l > 0.5 ? [x / l, y / l] : null;
    };
    const largo = dir(b, a) || [1, 0];
    const del = articulado ? dir(c, a) || largo : largo, tras = articulado ? dir(b, c) || largo : largo;
    return { lon: c[0], lat: c[1], seg: c[2], u: c[3], del, tras };
  }
  // La versión de los recorridos llega del Worker: solo 8 hex antes de armar una URL con ella.
  const versionValida = (v) => typeof v === 'string' && /^[0-9a-f]{8}$/.test(v);
  const puro = { versionValida, leerFormas, leerRespuesta, puntoEn, poseEn, FUELLE, metroA, metroDe, enlazar, proximoPedido, estadoFuente, conHora, TEXTOS, COLORES, REGLAS, MODELO, mallaBus, MOSTRAR_TRONCAL, KX, KY };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }

  // ── Capa ──
  const B = raiz.Bogotwin = raiz.Bogotwin || {};
  const el = B.el;
  const ID = 'buses-vivo';
  const caja = () => document.getElementById('buses-leyenda');
  const metaWorker = document.querySelector('meta[name="bogotwin-worker"]');
  const WORKER = metaWorker ? String(metaWorker.content || '').replace(/\/+$/, '') : '';
  const reducido = raiz.matchMedia ? raiz.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  const entero = new Intl.NumberFormat('es-CO');
  const horaDe = (s) => B.horaLocal(new Date(s * 1000).toISOString());
  const isoDe = (s) => new Date(s * 1000).toISOString();

  // Bases donde buscar los recorridos: el repo vivo (al día con el GTFS) y la copia del sitio.
  function bases() {
    const b = [];
    if (B.vivo && B.vivo.url) b.push(B.vivo.url('tm/').replace(/\?.*$/, ''));
    b.push(new URL('datos/transporte/', raiz.location.href).href);
    return b;
  }

  let pr3 = null, mallas = null;
  let mapa = null, gl = null, pr = null, vao = null, vbo = null, encendida = false, popup = null;
  let formas = null, version = '', datos = null, skew = 0, repetidas = 0, fuente = 'ok';
  let pos = new Float32Array(0), lonlat = new Float64Array(0), visibles = 0, cuantosTipo = [0, 0];
  // Por bus visible, para los modelos 3D: unidades de Mercator por metro, tipo (1 troncal, 2 dual) y
  // dos estados, el de ahora y el de ADELANTO_MS después: x, y, z de Mercator (doble precisión), rumbo
  // del cuerpo de adelante y del de atrás. Cada cuadro mezcla los dos y el bus avanza sin saltos; los
  // dos salen de las mismas dos posiciones medidas, nunca más allá de la última.
  const POR_BUS = 16, ADELANTO_MS = 600;
  let inst = new Float64Array(0), horaInst = 0, cercanos = 0, ultimaCuenta = 0, pasoReloj = 0;
  let reloj = null, sondeo = null, pidiendo = null, ultimoPedido = 0, falla = false, ley = null;
  let ultimaInteraccion = 0;
  const elev = new Map();   // forma → Float32Array de alturas del relieve cada 20 m (NaN = sin dato)

  const ahoraServidor = () => Date.now() / 1000 + skew;
  const horaDibujo = () => (datos ? ahoraServidor() - REGLAS.retrasoS : 0);
  const edadFuente = () => (datos ? ahoraServidor() - datos.hora : Infinity);
  const noche = () => { const api = B.mapaApi; const n = api && api.noche ? api.noche() : 0; return n > 0.5; };
  const inactiva = () => Date.now() - ultimaInteraccion >= REGLAS.inactivoMs;
  const mostrar = (i) => MOSTRAR_TRONCAL || (datos.banderas[i] & DUAL);

  async function traerFormas(v) {
    if (!versionValida(v)) throw new Error('versión rara');
    for (const base of bases()) {
      try {
        const r = await fetch(base + 'tm-shapes-' + v + '.bin');
        if (!r.ok) continue;
        const f = leerFormas(await r.arrayBuffer());
        return f;
      } catch (e) { /* la otra base */ }
    }
    throw new Error('sin recorridos ' + v);
  }

  async function pedir() {
    if (pidiendo) return pidiendo;
    ultimoPedido = Date.now();
    pidiendo = (async () => {
      try {
        const r = await fetch(WORKER + '/tm/buses', { cache: 'no-store', credentials: 'omit', mode: 'cors' });
        if (!r.ok) throw new Error(String(r.status));
        const ab = await r.arrayBuffer();
        const d = leerRespuesta(ab);
        const ahoraS = Number(r.headers.get('x-tm-ahora'));
        if (Number.isFinite(ahoraS) && ahoraS > 1e9) skew = ahoraS - Date.now() / 1000;
        fuente = r.headers.get('x-tm-fuente') === 'falla' ? 'falla' : 'ok';
        if (!formas || d.version !== version) { formas = await traerFormas(d.version); version = d.version; elev.clear(); }
        repetidas = datos && d.hora === datos.hora ? repetidas + 1 : 0;
        datos = enlazar(datos, d, ahoraServidor() - REGLAS.retrasoS);
        falla = false;
      } catch (e) {
        falla = true; repetidas = 9;
      } finally {
        pidiendo = null;
      }
      if (encendida) { programarSondeo(proximoPedido(repetidas, edadFuente())); actualizar(); pintarLeyenda(); }
    })();
    return pidiendo;
  }

  // Relieve: con 3D, cada bus va a la altura del suelo bajo su ruta. Se mide una vez cada 20 m de
  // recorrido; con solo los vértices, en un tramo largo y recto el bus quedaba hundido en la foto.
  const CIRC = 40075016.686;
  const RADIO_ML = 6371008.8;   // la Tierra con que MapLibre mide alturas: con la otra, a 2.600 m los buses se hundían 2,9 m
  const mercX = (lon) => (lon + 180) / 360;
  const mercY = (lat) => { const s = Math.sin(lat * Math.PI / 180); return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI); };
  const PASO_ALTURA = 20;
  function alturaEn(fi, f, i) {
    let a = elev.get(fi);
    if (!a) { a = new Float32Array(Math.ceil(f.largo / PASO_ALTURA) + 2).fill(NaN); elev.set(fi, a); }
    if (Number.isNaN(a[i])) {
      const q = puntoEn(f, i * PASO_ALTURA), v = mapa.queryTerrainElevation([q[0], q[1]]);
      if (v != null && Number.isFinite(v) && v !== 0) a[i] = v;
    }
    return a[i];
  }

  function actualizar() {
    if (!encendida || !datos || !formas || !mapa) return;
    const est = estadoFuente(edadFuente());
    const quietos = reducido.matches || est !== 'ok';
    const T = horaDibujo();
    const conRelieve = !!(mapa.getTerrain && mapa.getTerrain());
    const n = datos.n;
    if (pos.length < n * 4) { pos = new Float32Array(n * 4); lonlat = new Float64Array(n * 2); inst = new Float64Array(n * POR_BUS); }
    let k = 0;
    cuantosTipo = [0, 0];
    horaInst = ultimaCuenta = Date.now();
    cercanos = 0;
    const centro = !quietos && mapa.getZoom() >= MODELO.ZOOM_3D ? mapa.getCenter() : null;
    for (let i = 0; i < n; i++) {
      lonlat[2 * i] = NaN;
      if (est === 'apagada' || !mostrar(i)) continue;
      const ru = formas.rutas[datos.ruta[i]];
      if (!ru) continue;
      const f = formas.formas[ru.forma], dual = !!(datos.banderas[i] & DUAL), o = POR_BUS * k;
      // Dos estados: el de ahora (e = 0) y el de un momento después (e = 1).
      let lon = 0, lat = 0, z0 = 0, listo = true;
      for (let e = 0; e < 2; e++) {
        const m = metroDe(datos, i, T + e * ADELANTO_MS / 1000, quietos);
        const q = poseEn(f, m, !dual);
        let z = 0;
        if (conRelieve) {
          const w = Math.max(0, Math.min(m, f.largo)) / PASO_ALTURA, wi = Math.floor(w);
          const a = alturaEn(ru.forma, f, wi), b = alturaEn(ru.forma, f, wi + 1);
          if (Number.isNaN(a) || Number.isNaN(b)) { if (!e) { listo = false; break; } z = z0; }   // sin suelo todavía: no se dibuja flotando
          else z = a + (b - a) * (w - wi);
        }
        const kz = 1 / (2 * Math.PI * RADIO_ML * Math.cos(q.lat * Math.PI / 180)), w = o + 2 + 7 * e;
        if (!e) { lon = q.lon; lat = q.lat; z0 = z; inst[o] = kz; inst[o + 1] = dual ? 2 : 1; }
        inst[w] = mercX(q.lon); inst[w + 1] = mercY(q.lat); inst[w + 2] = z * kz;
        inst[w + 3] = q.del[0]; inst[w + 4] = q.del[1]; inst[w + 5] = q.tras[0]; inst[w + 6] = q.tras[1];
      }
      if (!listo) continue;
      pos[4 * k] = inst[o + 2];
      pos[4 * k + 1] = inst[o + 3];
      pos[4 * k + 2] = (z0 + 2) * inst[o];
      pos[4 * k + 3] = dual ? 2 : 1;
      // Solo cuentan los que avanzan: con todos quietos no hace falta repintar.
      if (centro && T < datos.t1[i] && datos.m1[i] > (T < datos.t0[i] ? datos.mp[i] : datos.m0[i]) && Math.abs(lon - centro.lng) < 0.012 && Math.abs(lat - centro.lat) < 0.012) cercanos++;
      lonlat[2 * i] = lon; lonlat[2 * i + 1] = lat;
      cuantosTipo[datos.banderas[i] & DUAL ? 1 : 0]++;
      k++;
    }
    visibles = k;
    if (gl && vbo && !gl.isContextLost()) {
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(gl.ARRAY_BUFFER, pos.subarray(0, k * 4), gl.DYNAMIC_DRAW);
      gl.bindBuffer(gl.ARRAY_BUFFER, null);
    }
    mapa.triggerRepaint();
    if (reloj && pasoReloj !== paso()) programarReloj();
  }

  // ── WebGL ──
  const VERTICE = `
attribute vec4 a_pos;
uniform mat4 u_matriz;
uniform float u_tam;
varying float v_tipo;
void main() {
  gl_Position = u_matriz * vec4(a_pos.xyz, 1.0);
  gl_PointSize = u_tam * (a_pos.w > 1.5 ? 1.2 : 1.0);
  v_tipo = a_pos.w;
}`;
  const FRAGMENTO = `
precision mediump float;
varying float v_tipo;
uniform vec3 u_troncal;
uniform vec3 u_dual;
uniform vec3 u_borde;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0;
  float r = v_tipo > 1.5 ? abs(p.x) + abs(p.y) : length(p);
  if (r > 1.0) discard;
  gl_FragColor = vec4(r > 0.62 ? u_borde : (v_tipo > 1.5 ? u_dual : u_troncal), 1.0);
}`;
  // Modelos 3D: cada bus es una instancia de la malla de su tipo. La posición llega relativa al
  // centro del mapa (la matriz lleva el centro en doble precisión), así float32 no deforma la malla.
  const VERTICE_3D = `
attribute vec3 a_v;
attribute vec3 a_n;
attribute float a_mat;
attribute vec4 a_i;
attribute vec2 a_d;
attribute vec2 a_r;
uniform mat4 u_matriz;
uniform float u_exag;
uniform float u_fuelleX;
uniform float u_noche;
uniform float u_infla;
uniform float u_contorno;
uniform vec3 u_colorContorno;
uniform vec3 u_cuerpo;
uniform vec3 u_vidrio;
uniform vec3 u_techo;
uniform vec3 u_chasis;
uniform vec3 u_fuelle;
varying vec3 v_color;
void main() {
  // Lo que va detrás del fuelle sigue el rumbo del cuerpo de atrás.
  vec2 f = a_v.x < u_fuelleX ? a_r : a_d;
  vec2 l = vec2(-f.y, f.x);
  vec3 v = a_v - vec3(u_fuelleX > -50.0 ? u_fuelleX : 0.0, 0.0, 0.0);
  if (u_contorno > 0.5) v += vec3(sign(a_v.x), sign(a_v.y), a_v.z > 0.1 ? 1.0 : 0.0) * u_infla;
  vec3 o = vec3(f * v.x + l * v.y, v.z) * (a_i.w * u_exag);
  gl_Position = u_matriz * vec4(a_i.xyz + o, 1.0);
  vec3 n = vec3(f * a_n.x + l * a_n.y, a_n.z);
  vec3 c = a_mat < 0.5 ? u_cuerpo : a_mat < 1.5 ? u_vidrio : a_mat < 2.5 ? u_techo : a_mat < 3.5 ? u_chasis : u_fuelle;
  float luz = 0.62 + 0.38 * max(dot(n, normalize(vec3(-0.35, -0.55, 0.76))), 0.0);
  bool encendida = u_noche > 0.5 && a_mat > 0.5 && a_mat < 1.5;
  if (a_mat > 4.5) { v_color = vec3(0.0); return; }   // la mancha de sombra
  v_color = u_contorno > 0.5 ? u_colorContorno : (encendida ? c : c * luz);
}`;
  const FRAGMENTO_3D = `
precision mediump float;
varying vec3 v_color;
uniform float u_alfa;
void main() { gl_FragColor = vec4(v_color * u_alfa, u_alfa); }`;
  const UNIF_3D = ['u_matriz', 'u_exag', 'u_noche', 'u_infla', 'u_contorno', 'u_colorContorno', 'u_cuerpo', 'u_vidrio', 'u_techo', 'u_chasis', 'u_fuelle', 'u_fuelleX', 'u_alfa'];
  const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  function compilar(tipo, src) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('sombreador: ' + gl.getShaderInfoLog(s));
    return s;
  }
  function programa(vs, fs, atributos, uniformes) {
    const p = gl.createProgram();
    gl.attachShader(p, compilar(gl.VERTEX_SHADER, vs));
    gl.attachShader(p, compilar(gl.FRAGMENT_SHADER, fs));
    atributos.forEach((a, i) => gl.bindAttribLocation(p, i, a));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa: ' + gl.getProgramInfoLog(p));
    const u = {};
    for (const k of uniformes) u[k] = gl.getUniformLocation(p, k);
    return { p, u };
  }
  // Una malla por tipo (troncal, dual): su VBO, el de sus instancias y el VAO que los une.
  // La sombra del bus en el piso: una mancha plana un poco más ancha que él, debajo de cada cuerpo.
  // Es un dibujo (supuesto): sin ella el bus parece flotar sobre la foto.
  function mallaSombra(articulado) {
    const v = [], a = MODELO.ANCHO / 2 + 0.45;
    const piso = (x0, x1) => { for (const [x, y] of [[x0, -a], [x1, -a], [x1, a], [x0, -a], [x1, a], [x0, a]]) v.push(x, y, 0.25, 0, 0, 1, 5); };
    if (articulado) { piso(FUELLE, 9.4); piso(-9.4, FUELLE - 1e-3); } else piso(-6.4, 6.4);
    return new Float32Array(v);
  }
  function crearMalla(articulado) {
    const cuerpo = mallaBus(articulado), mancha = mallaSombra(articulado);
    const datosMalla = new Float32Array(cuerpo.length + mancha.length);
    datosMalla.set(cuerpo); datosMalla.set(mancha, cuerpo.length);
    const vboM = gl.createBuffer(), vboI = gl.createBuffer(), va = gl.createVertexArray();
    gl.bindVertexArray(va);
    gl.bindBuffer(gl.ARRAY_BUFFER, vboM);
    gl.bufferData(gl.ARRAY_BUFFER, datosMalla, gl.STATIC_DRAW);
    for (let i = 0; i < 3; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 28, 0);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 12);
    gl.vertexAttribPointer(2, 1, gl.FLOAT, false, 28, 24);
    gl.bindBuffer(gl.ARRAY_BUFFER, vboI);
    gl.enableVertexAttribArray(3);
    gl.enableVertexAttribArray(4);
    gl.enableVertexAttribArray(5);
    gl.vertexAttribPointer(3, 4, gl.FLOAT, false, 32, 0);
    gl.vertexAttribPointer(4, 2, gl.FLOAT, false, 32, 16);
    gl.vertexAttribPointer(5, 2, gl.FLOAT, false, 32, 24);
    for (const a of [3, 4, 5]) gl.vertexAttribDivisor(a, 1);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
    return { vboM, vboI, va, articulado, vertices: cuerpo.length / 7, mancha: mancha.length / 7, n: 0, buf: new Float32Array(0) };
  }
  function crearRecursos() {
    pr = programa(VERTICE, FRAGMENTO, ['a_pos'], ['u_matriz', 'u_tam', 'u_troncal', 'u_dual', 'u_borde']);
    pr3 = programa(VERTICE_3D, FRAGMENTO_3D, ['a_v', 'a_n', 'a_mat', 'a_i', 'a_d', 'a_r'], UNIF_3D);
    mallas = [crearMalla(true), crearMalla(false)];
    vbo = gl.createBuffer();
    vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 16, 0);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
  }
  function sinWebgl() {
    gl = null; pr = null; vbo = null; vao = null; pr3 = null; mallas = null;
    const c = caja();
    if (c) c.replaceChildren(el('p', { clase: 'nota', texto: TEXTOS.sinWebgl }));
  }
  // El teléfono puede perder el contexto WebGL (poca memoria, otra app). Lo que se creó en él
  // ya no vale: se suelta y, cuando vuelve, se crea de nuevo con el mismo contexto.
  const alPerderContexto = () => { pr = null; vbo = null; vao = null; pr3 = null; mallas = null; };
  const alRecuperarContexto = () => {
    if (!gl || pr) return;
    try { crearRecursos(); actualizar(); } catch (e) { sinWebgl(); }
  };
  const m32 = new Float32Array(16);
  const capa = {
    id: ID,
    type: 'custom',
    renderingMode: '3d',
    onAdd(m, contexto) {
      gl = contexto;
      m.on('webglcontextlost', alPerderContexto);
      m.on('webglcontextrestored', alRecuperarContexto);
      try {
        if (typeof WebGL2RenderingContext === 'undefined' || !(gl instanceof WebGL2RenderingContext)) throw new Error('sin WebGL2');
        if (!pr) crearRecursos();
      } catch (e) {
        sinWebgl();
      }
    },
    onRemove(m) {
      if (m) { m.off('webglcontextlost', alPerderContexto); m.off('webglcontextrestored', alRecuperarContexto); }
      if (gl && !gl.isContextLost()) {
        if (pr) gl.deleteProgram(pr.p); if (vbo) gl.deleteBuffer(vbo); if (vao) gl.deleteVertexArray(vao);
        if (pr3) gl.deleteProgram(pr3.p);
        for (const ms of mallas || []) { gl.deleteBuffer(ms.vboM); gl.deleteBuffer(ms.vboI); gl.deleteVertexArray(ms.va); }
      }
      gl = null; pr = null; vbo = null; vao = null; pr3 = null; mallas = null;
    },
    render(glr, args) {
      if (!gl || !pr || !vao || !visibles || gl.isContextLost()) return;
      const z = mapa.getZoom();
      if (z >= MODELO.ZOOM_3D && pr3 && mallas && mapa.getCenter) { dibujar3D(z, args); return; }
      const px = (z < 11 ? 6 : z < 13 ? 8 : z < 15 ? 11 : 14) * (mapa.getPixelRatio ? mapa.getPixelRatio() : raiz.devicePixelRatio || 1);
      const c = noche() ? COLORES.noche : COLORES.dia;
      gl.useProgram(pr.p);
      m32.set(args.defaultProjectionData.mainMatrix);
      gl.uniformMatrix4fv(pr.u.u_matriz, false, m32);
      gl.uniform1f(pr.u.u_tam, px);
      gl.uniform3fv(pr.u.u_troncal, rgb(c.troncal));
      gl.uniform3fv(pr.u.u_dual, rgb(c.dual));
      gl.uniform3fv(pr.u.u_borde, rgb(c.borde));
      gl.disable(gl.DEPTH_TEST);
      gl.disable(gl.STENCIL_TEST);
      gl.disable(gl.CULL_FACE);
      gl.disable(gl.BLEND);
      gl.bindVertexArray(vao);
      gl.drawArrays(gl.POINTS, 0, visibles);
      gl.bindVertexArray(null);
      gl.enable(gl.BLEND);
    }
  };

  // Cerca: modelos 3D con profundidad (se esconden tras los edificios y el relieve).
  const m64 = new Float64Array(16);
  function dibujar3D(z, args) {
    const ctr = mapa.getCenter();
    const rx = mercX(ctr.lng), ry = mercY(ctr.lat);
    const mPorPx = CIRC * Math.cos(ctr.lat * Math.PI / 180) / (512 * Math.pow(2, z));
    const exag = Math.max(1, MODELO.LARGO_MIN_PX * mPorPx / 18);
    for (const ms of mallas) ms.n = 0;
    for (const ms of mallas) if (ms.buf.length < visibles * 8) ms.buf = new Float32Array(visibles * 8);
    const t = Math.min(1, Math.max(0, (Date.now() - horaInst) / ADELANTO_MS));
    for (let k = 0; k < visibles; k++) {
      const o = POR_BUS * k, ms = mallas[inst[o + 1] > 1.5 ? 1 : 0], b = ms.buf, j = 8 * ms.n++;
      const v = (i) => inst[o + 2 + i] + (inst[o + 9 + i] - inst[o + 2 + i]) * t;
      b[j] = v(0) - rx; b[j + 1] = v(1) - ry; b[j + 2] = v(2); b[j + 3] = inst[o];
      for (const i of [3, 5]) { const x = v(i), y = v(i + 1), l = Math.hypot(x, y) || 1; b[j + 1 + i] = x / l; b[j + 2 + i] = y / l; }
    }
    // Matriz con el centro adentro, en doble precisión: M · traslación(rx, ry, 0).
    const M = args.defaultProjectionData.mainMatrix;
    for (let i = 0; i < 12; i++) m64[i] = M[i];
    for (let i = 0; i < 4; i++) m64[12 + i] = M[i] * rx + M[4 + i] * ry + M[12 + i];
    m32.set(m64);
    const c = noche() ? COLORES.noche : COLORES.dia;
    gl.useProgram(pr3.p);
    gl.uniformMatrix4fv(pr3.u.u_matriz, false, m32);
    gl.uniform1f(pr3.u.u_exag, exag);
    // Borde en metros del modelo para que mida BORDE_PX en pantalla, con un mínimo de 0,3 m.
    const infla = Math.max(0.3, MODELO.BORDE_PX * mPorPx / exag);
    gl.uniform3fv(pr3.u.u_colorContorno, rgb(c.contorno));
    gl.uniform1f(pr3.u.u_noche, noche() ? 1 : 0);
    gl.uniform3fv(pr3.u.u_vidrio, rgb(c.vidrio));
    gl.uniform3fv(pr3.u.u_techo, rgb(c.techo));
    gl.uniform3fv(pr3.u.u_chasis, rgb(c.chasis));
    gl.uniform3fv(pr3.u.u_fuelle, rgb(c.fuelle));
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.depthMask(true);
    gl.disable(gl.STENCIL_TEST);
    gl.disable(gl.CULL_FACE);
    gl.disable(gl.BLEND);
    mallas.forEach((ms) => {
      if (!ms.n) return;
      gl.bindBuffer(gl.ARRAY_BUFFER, ms.vboI);
      gl.bufferData(gl.ARRAY_BUFFER, ms.buf.subarray(0, ms.n * 8), gl.DYNAMIC_DRAW);
    });
    const nocheYa = noche();
    gl.uniform1f(pr3.u.u_infla, 0);
    gl.uniform1f(pr3.u.u_contorno, 0);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    gl.uniform1f(pr3.u.u_alfa, nocheYa ? 0.25 : 0.4);
    mallas.forEach((ms) => {
      if (!ms.n) return;
      gl.uniform1f(pr3.u.u_fuelleX, ms.articulado ? FUELLE : -100);
      gl.bindVertexArray(ms.va);
      gl.drawArraysInstanced(gl.TRIANGLES, ms.vertices, ms.mancha, ms.n);
    });
    gl.disable(gl.BLEND);
    gl.uniform1f(pr3.u.u_alfa, 1);
    gl.uniform1f(pr3.u.u_infla, infla);
    // Primero todos los bordes (sin escribir profundidad: ningún borde tapa un bus), luego los buses.
    for (const pasada of [1, 0]) {
      gl.uniform1f(pr3.u.u_contorno, pasada);
      gl.depthMask(!pasada);
      mallas.forEach((ms, t) => {
        if (!ms.n) return;
        gl.uniform3fv(pr3.u.u_cuerpo, rgb(t ? c.dual : c.troncal));
        gl.uniform1f(pr3.u.u_fuelleX, ms.articulado ? FUELLE : -100);
        gl.bindVertexArray(ms.va);
        gl.drawArraysInstanced(gl.TRIANGLES, 0, ms.vertices, ms.n);
      });
    }
    gl.depthMask(true);
    gl.bindVertexArray(null);
    gl.bindBuffer(gl.ARRAY_BUFFER, null);
    gl.enable(gl.BLEND);
  }

  // ── Leyenda ──
  function armarLeyenda(c) {
    const sello = el('p', { clase: 'nota frec-aviso' });
    const aviso = el('p', { clase: 'nota buses-aviso', hidden: true });
    const filas = el('ul', { clase: 'bicis-ley buses-ley' });
    const lineaT = el('li', null, el('span', { clase: 'buses-sw buses-sw-troncal', 'aria-hidden': 'true' }), TEXTOS.troncal);
    const lineaD = el('li', null, el('span', { clase: 'buses-sw buses-sw-dual', 'aria-hidden': 'true' }), TEXTOS.dual);
    if (MOSTRAR_TRONCAL) filas.append(lineaT);
    filas.append(lineaD);
    const cuenta = el('p', { clase: 'nota' });
    const meta = el('div');
    c.replaceChildren(sello, aviso, filas, cuenta, meta, el('p', { clase: 'nota buses-credito', texto: TEXTOS.credito }));
    ley = { caja: c, sello, aviso, cuenta, meta, hora: null };
  }
  // Con la leyenda plegada (en el teléfono arranca así) el subtítulo dice el estado de ahora,
  // para que «no disponibles» o «sin posiciones nuevas» se vean sin abrirla.
  function resumen(texto) {
    const s = document.querySelector('#ley-buses .ley-sub');
    if (s && s.textContent !== texto) s.textContent = texto;
  }
  function pintarLeyenda() {
    const c = caja();
    if (!c || !encendida) return;
    c.hidden = false;
    if (!datos) {
      if (falla) c.replaceChildren(el('p', { clase: 'nota', texto: TEXTOS.noDisponible }));
      else if (!c.firstChild) c.replaceChildren(el('p', { clase: 'nota', texto: TEXTOS.trayendo }));
      resumen(falla ? TEXTOS.noDisponible : TEXTOS.trayendo);
      ley = null;
      return;
    }
    if (!ley || ley.caja !== c || !c.contains(ley.sello)) armarLeyenda(c);
    const est = estadoFuente(edadFuente());
    const T = horaDibujo();
    const h = horaDe(est === 'ok' ? T : datos.hora);
    ley.sello.textContent = conHora(MOSTRAR_TRONCAL ? TEXTOS.sello : TEXTOS.selloSoloDual, h);
    ley.sello.hidden = est === 'apagada';
    ley.aviso.hidden = est === 'ok';
    ley.aviso.textContent = est === 'apagada' ? TEXTOS.noDisponible : conHora(TEXTOS.fuenteQuieta, horaDe(datos.hora));
    resumen(est === 'ok' ? ley.sello.textContent : ley.aviso.textContent);
    const total = (MOSTRAR_TRONCAL ? cuantosTipo[0] : 0) + cuantosTipo[1];
    ley.cuenta.replaceChildren();
    if (est !== 'apagada') {
      ley.cuenta.append(B.valor(entero.format(total), 'medido'), ' buses en el mapa');
      if (datos.sinRuta) ley.cuenta.append('; ', B.valor(entero.format(datos.sinRuta), 'medido'), ' más con una ruta que no está en el horario publicado, sin dibujar');
      ley.cuenta.append('.');
    }
    // La edad del sello sale de la hora del dibujo; se rehace solo cuando cambia el minuto.
    const minuto = Math.floor(T / 60);
    if (ley.hora !== minuto) {
      ley.hora = minuto;
      ley.meta.replaceChildren(B.meta({ tipo: 'medido', hora: isoDe(est === 'ok' ? T : datos.hora), viejoMin: 3, licencia: LICENCIA, fuente: TEXTOS.fuente }));
    } else if (est === 'ok') {
      // comun.js rehace el texto de la edad por su cuenta: que lo haga con la hora de este momento.
      const s = ley.meta.querySelector('.edad');
      if (s) s.dataset.hora = isoDe(T);
    }
  }

  // ── Toque: el bus más cercano al dedo ──
  function distTroncal(lon, lat) {
    let mejor = Infinity;
    const x = lon * KX, y = lat * KY;
    for (const f of formas.formas) {
      if (f.tipo !== 1) continue;
      for (let i = 1; i < f.lon.length; i++) {
        const ax = f.lon[i - 1] * KX, ay = f.lat[i - 1] * KY, dx = f.lon[i] * KX - ax, dy = f.lat[i] * KY - ay, l2 = dx * dx + dy * dy;
        let u = l2 ? ((x - ax) * dx + (y - ay) * dy) / l2 : 0; u = u < 0 ? 0 : u > 1 ? 1 : u;
        const d = Math.hypot(ax + u * dx - x, ay + u * dy - y);
        if (d < mejor) mejor = d;
      }
    }
    return mejor;
  }
  function tocar(ev) {
    if (!encendida || !datos || !formas || !mapa) return false;
    const radio = 16;
    let mejor = -1, dMejor = radio * radio;
    for (let i = 0; i < datos.n; i++) {
      if (Number.isNaN(lonlat[2 * i])) continue;
      const p = mapa.project([lonlat[2 * i], lonlat[2 * i + 1]]);
      const d = (p.x - ev.point.x) ** 2 + (p.y - ev.point.y) ** 2;
      if (d < dMejor) { dMejor = d; mejor = i; }
    }
    if (mejor < 0) return false;
    const i = mejor, ru = formas.rutas[datos.ruta[i]];
    const nombre = ru ? ru.nombre || ru.id : '';
    const dual = !!(datos.banderas[i] & DUAL);
    const T = horaDibujo();
    const quieto = !(datos.t1[i] > datos.t0[i]) && ((datos.banderas[i] & HUECO) || T - datos.t1[i] > REGLAS.huecoMaxS);
    const fuera = dual && distTroncal(lonlat[2 * i], lonlat[2 * i + 1]) > 30;
    const caja2 = el('div', { clase: 'bicis-pop buses-pop' });
    caja2.append(el('div', { clase: 'bicis-nombre', texto: quieto ? conHora(TEXTOS.fichaQuieto.replace('{r}', nombre), horaDe(datos.t1[i])) : conHora(TEXTOS.fichaRuta.replace('{r}', nombre), horaDe(T)) }));
    caja2.append(el('div', { clase: 'nota', texto: dual ? TEXTOS.dual : TEXTOS.troncal }));
    caja2.append(el('p', { clase: 'nota', texto: fuera ? TEXTOS.notaDualFuera : TEXTOS.notaTroncal }));
    caja2.append(B.meta({ tipo: 'medido', hora: isoDe(datos.t1[i]), viejoMin: 3, licencia: LICENCIA, fuente: TEXTOS.fuente }));
    if (popup) popup.remove();
    const angosta = mapa.getContainer().clientWidth < 600;
    popup = new raiz.maplibregl.Popup({ maxWidth: angosta ? 'min(280px, calc(100vw - 32px))' : '280px' })
      .setLngLat([lonlat[2 * i], lonlat[2 * i + 1]]).setDOMContent(caja2).addTo(mapa);
    return true;
  }

  // ── Prender y apagar ──
  function ponerCredito(m) {
    if (!m.getSource(ID + '-credito')) m.addSource(ID + '-credito', { type: 'geojson', data: { type: 'FeatureCollection', features: [] }, attribution: TEXTOS.credito });
    if (!m.getLayer(ID + '-credito')) m.addLayer({ id: ID + '-credito', type: 'circle', source: ID + '-credito' });
  }
  const antesDe = (m) => (m.getLayer('rotulos') ? 'rotulos' : undefined);

  // Cada cuánto corre el reloj. De cerca, con buses a la vista y alguien mirando (tocó algo en los
  // últimos 2 min), el mapa se vuelve a pintar unas 15 veces por segundo (10 en pantallas angostas)
  // para que avancen suave; las posiciones se siguen calculando dos veces por segundo. Si no, 2 veces
  // por segundo de cerca y 1 de lejos: de lejos un bus no avanza ni medio píxel.
  function paso() {
    const z = mapa ? mapa.getZoom() : 0;
    if (z >= MODELO.ZOOM_3D && cercanos && Date.now() - ultimaInteraccion < REGLAS.suaveMs) return mapa.getContainer().clientWidth < 600 ? 100 : 66;
    return z >= 13 ? 500 : 1000;
  }
  // MapLibre 5.24: si se pinta otra vez antes de que termine el fundido de los rótulos (0,3 s), vuelve
  // a empezar y el mapa se queda pintando a 60 cuadros. Mientras los buses van suaves se quita ese
  // fundido (medido: de 56 a 15 cuadros por segundo) y después vuelve al de siempre.
  let fundido = null;
  function sinFundido(si) {
    if (!mapa) return;
    if (si && fundido === null && typeof mapa._fadeDuration === 'number') { fundido = mapa._fadeDuration; mapa._fadeDuration = 0; }
    if (!si && fundido !== null) { mapa._fadeDuration = fundido; fundido = null; }
  }
  function pararReloj() { clearInterval(reloj); reloj = null; sinFundido(false); }
  function programarReloj() {
    pararReloj();
    if (!encendida || reducido.matches || document.hidden || inactiva()) return;
    pasoReloj = paso();
    sinFundido(pasoReloj < 300);
    reloj = setInterval(() => {
      if (pasoReloj < 500 && Date.now() - ultimaCuenta < 490) { mapa.triggerRepaint(); return; }
      actualizar();
      if (Math.floor(Date.now() / 5000) !== programarReloj.t) { programarReloj.t = Math.floor(Date.now() / 5000); pintarLeyenda(); }
    }, pasoReloj);
  }
  function alCambiarVista() {
    if (!encendida) return;
    if (document.hidden || inactiva()) { pararReloj(); return; }
    if (Date.now() - ultimoPedido >= REGLAS.pedirCadaMs - 1000) pedir();
    actualizar();
    programarReloj();
  }
  const alZoom = () => programarReloj();
  // Al terminar de moverse ya cargó más relieve: los buses que esperaban su suelo aparecen.
  const alMovimiento = () => { actualizar(); if (reloj && pasoReloj !== paso()) programarReloj(); };
  const alTerreno = () => { elev.clear(); actualizar(); };
  // Cualquier toque, tecla, rueda o movimiento del mapa cuenta como alguien mirando. Si venía de
  // 30 min sin nadie, vuelve a pedir enseguida.
  const alInteractuar = () => {
    const dormida = inactiva();
    ultimaInteraccion = Date.now();
    if (dormida) alCambiarVista();
  };
  // Volver a la pestaña también es alguien mirando.
  const alVisibilidad = () => { if (!document.hidden) ultimaInteraccion = Date.now(); alCambiarVista(); };
  const INTERACCIONES = ['pointerdown', 'keydown', 'wheel', 'touchstart'];
  // Oculta o sin nadie tocando en 30 min: no se pide nada y el reloj del dibujo para.
  const sondear = () => {
    programarSondeo(REGLAS.pedirCadaMs);
    if (document.hidden) return;
    if (inactiva()) { pararReloj(); return; }
    pedir();
  };
  function programarSondeo(ms) { clearTimeout(sondeo); sondeo = setTimeout(sondear, ms); }

  function prender(m) {
    mapa = m; encendida = true;
    const c = caja();
    if (c) { c.hidden = false; if (!datos) { ley = null; c.replaceChildren(el('p', { clase: 'nota', texto: WORKER ? TEXTOS.trayendo : TEXTOS.noDisponible })); } }
    if (!WORKER) return;
    const poner = () => {
      if (!encendida) return;
      try { ponerCredito(m); if (!m.getLayer(ID)) m.addLayer(capa, antesDe(m)); } catch (e) { /* el mapa cambió de estilo */ }
      actualizar();
    };
    if (m.isStyleLoaded()) poner(); else m.once('idle', poner);
    ultimaInteraccion = Date.now();
    repetidas = 0;
    programarSondeo(REGLAS.pedirCadaMs);
    pedir();
    document.addEventListener('visibilitychange', alVisibilidad);
    for (const t of INTERACCIONES) document.addEventListener(t, alInteractuar, { capture: true, passive: true });
    m.on('movestart', alInteractuar);
    m.on('zoomend', alZoom);
    m.on('terrain', alTerreno);
    m.on('moveend', alMovimiento);
    if (reducido.addEventListener) reducido.addEventListener('change', alCambiarVista);
    programarReloj();
  }
  function apagar(m) {
    encendida = false;
    pararReloj(); clearTimeout(sondeo); sondeo = null;
    document.removeEventListener('visibilitychange', alVisibilidad);
    for (const t of INTERACCIONES) document.removeEventListener(t, alInteractuar, { capture: true });
    if (reducido.removeEventListener) reducido.removeEventListener('change', alCambiarVista);
    try {
      m.off('zoomend', alZoom); m.off('terrain', alTerreno); m.off('moveend', alMovimiento); m.off('movestart', alInteractuar);
      if (m.getLayer(ID)) m.removeLayer(ID);
      if (m.getLayer(ID + '-credito')) m.removeLayer(ID + '-credito');
      if (m.getSource(ID + '-credito')) m.removeSource(ID + '-credito');
    } catch (e) { /* el mapa ya no está */ }
    elev.clear();
    const c = caja(); if (c) c.hidden = true;
    if (popup) { popup.remove(); popup = null; }
  }

  B.busesVivo = Object.assign({ prender, apagar, tocar, disponible: !!WORKER, estado: () => ({ visibles, version, fuente, falla, n: datos ? datos.n : 0, hora: datos ? datos.hora : null, horaDibujo: horaDibujo() }) }, puro);
})(typeof window !== 'undefined' ? window : globalThis);
