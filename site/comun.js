'use strict';
// Piezas comunes. Todo lo que viene de un dato entra como texto (textContent), nunca como HTML.
(function () {
  const MARCAS = {
    medido: 'medido',
    de_fuente: 'de fuente',
    estimado: 'estimado',
    inferido: 'inferido',
    supuesto: 'supuesto'
  };
  // Marcas viejas que todavía pueden venir en un JSON ya guardado: se leen con la marca de hoy.
  const MARCAS_VIEJAS = { pronostico: 'estimado' };

  // Marca segura para un valor que viene de un JSON: la de hoy, la vieja traducida o la que se pida por defecto.
  function marcaDe(tipo, porDefecto) {
    if (MARCAS[tipo]) return tipo;
    if (MARCAS_VIEJAS[tipo]) return MARCAS_VIEJAS[tipo];
    return MARCAS[porDefecto] ? porDefecto : 'de_fuente';
  }

  function el(tag, props, ...hijos) {
    const n = document.createElement(tag);
    if (props) {
      for (const [k, v] of Object.entries(props)) {
        if (v == null) continue;
        if (k === 'clase') n.className = v;
        else if (k === 'texto') n.textContent = String(v);
        else if (k.startsWith('data-') || k.startsWith('aria-') || k === 'alt' || k === 'title' || k === 'loading' || k === 'decoding') n.setAttribute(k, String(v));
        else n[k] = v;
      }
    }
    for (const h of hijos) if (h != null) n.append(h instanceof Node ? h : document.createTextNode(String(h)));
    return n;
  }

  // Solo enlaces https o del mismo sitio: un dato nunca puede meter javascript: ni otro esquema.
  function enlace(url, texto) {
    try {
      const u = new URL(url);
      const mismo = typeof location === 'object' && /^https?:$/.test(u.protocol) && u.origin === location.origin;
      if (u.protocol !== 'https:' && !mismo) return el('span', { texto });
      return el('a', { href: u.href, texto, rel: 'noopener noreferrer', target: '_blank' });
    } catch { return el('span', { texto }); }
  }

  function marca(tipo) {
    const t = MARCAS[tipo] ? tipo : 'de_fuente';
    return el('span', { clase: 'marca', 'data-marca': t, texto: MARCAS[t] });
  }

  function minutosDesde(iso, ahora) {
    const t = Date.parse(iso);
    if (Number.isNaN(t)) return null;
    return Math.round(((ahora ?? Date.now()) - t) / 60000);
  }

  function edadTexto(min) {
    if (min == null) return 'hora desconocida';
    if (min < 0) return 'en ' + edadTexto(-min).replace(/^hace /, '');
    if (min < 1) return 'hace menos de 1 min';
    if (min < 60) return `hace ${min} min`;
    const h = Math.floor(min / 60), m = min % 60;
    if (h < 48) return m ? `hace ${h} h ${m} min` : `hace ${h} h`;
    return `hace ${Math.floor(h / 24)} días`;
  }

  // Edad que se recalcula sola cada minuto con la hora del dato, no con la de cuando se armó el JSON.
  function edad(iso, viejoMin) {
    const s = el('span', { clase: 'edad', 'data-hora': iso || '' });
    if (viejoMin) s.dataset.viejo = String(viejoMin);
    pintarEdad(s);
    return s;
  }
  function pintarEdad(s) {
    const min = minutosDesde(s.dataset.hora);
    const lim = Number(s.dataset.viejo || 0);
    const viejo = lim && min != null && min > lim;
    s.textContent = edadTexto(min) + (viejo ? ', dato viejo' : '');
    s.classList.toggle('viejo', !!viejo);
  }
  setInterval(() => document.querySelectorAll('.edad[data-hora]').forEach(pintarEdad), 60000);

  // Sello: la marca y la edad del dato en una sola píldora, «medido · hace 37 min». Si el dato
  // pasó su umbral, la edad dice «dato viejo» y el borde va en ámbar (.sello:has(.edad.viejo)).
  function sello({ tipo, hora, viejoMin }) {
    const t = MARCAS[tipo] ? tipo : 'de_fuente';
    const s = el('span', { clase: 'marca sello', 'data-marca': t, texto: MARCAS[t] });
    if (hora !== undefined) s.append(' · ', edad(hora, viejoMin));
    return s;
  }

  // Línea de procedencia: sello (marca y edad), licencia y fuente.
  function meta({ tipo, hora, viejoMin, licencia, fuente }) {
    const m = el('div', { clase: 'meta' }, sello({ tipo, hora, viejoMin }));
    if (licencia && licencia.nombre) m.append(licencia.url ? enlace(licencia.url, licencia.nombre) : el('span', { texto: licencia.nombre }));
    if (fuente) m.append(el('span', { texto: fuente }));
    return m;
  }

  // Valor con su marca: cada número visible lleva data-marca para la prueba de marcas.
  function valor(texto, tipo, chico) {
    return el('span', { clase: 'valor' + (chico ? ' chico' : ''), 'data-marca': MARCAS[tipo] ? tipo : 'de_fuente', texto });
  }

  const fmt1 = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 1 });
  const num = (x) => fmt1.format(x);
  // Un rango con los dos extremos en el mismo formato: «10,3 a 24,0», no «10,3 a 24».
  const fmtFijo1 = new Intl.NumberFormat('es-CO', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const numPar = (a, b) => (Number.isInteger(Math.round(a * 10) / 10) && Number.isInteger(Math.round(b * 10) / 10) ? [num(a), num(b)] : [fmtFijo1.format(a), fmtFijo1.format(b)]);
  // Lo que va en una fila de ficha: los decimales con coma (3,4 y no 3.4) y lo vacío dice «sin
  // dato». Los enteros quedan tal cual, para no meterle puntos de miles a un código.
  function valorFicha(v) {
    if (v === null || v === undefined || v === '') return 'sin dato';
    if (typeof v === 'number') return Number.isFinite(v) && !Number.isInteger(v) ? num(v) : String(v);
    // Un texto como «3.4» también; «1.624» no, que puede ser un mil con punto.
    return /^-?\d+\.\d{1,2}$/.test(String(v)) ? num(Number(v)) : String(v);
  }
  // Con espacios duros: «9:32 p. m.» nunca se parte entre dos renglones.
  const horaLocal = (iso) => new Date(iso).toLocaleTimeString('es-CO', { hour: 'numeric', minute: '2-digit', timeZone: 'America/Bogota' }).replace(/\s/g, '\u00a0');
  const fechaLocal = (iso) => new Date(iso).toLocaleDateString('es-CO', { weekday: 'long', day: 'numeric', month: 'short', timeZone: 'America/Bogota' });

  const sinTildes = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  // Los datos traen las localidades sin tilde; las ponemos con su nombre oficial.
  const TILDES = { Usaquen: 'Usaquén', Bolivar: 'Bolívar', Engativa: 'Engativá', Fontibon: 'Fontibón', Cristobal: 'Cristóbal', Martires: 'Mártires', Narino: 'Nariño',
    Maria: 'María', Jose: 'José', Republica: 'República', America: 'América', Panama: 'Panamá', Simon: 'Simón', Fatima: 'Fátima', Belen: 'Belén', Lucia: 'Lucía', Garces: 'Garcés', Galan: 'Galán', Rincon: 'Rincón', Colon: 'Colón', Jardin: 'Jardín', Union: 'Unión', Mexico: 'México', Peru: 'Perú', Japon: 'Japón', Bogota: 'Bogotá' };
  // Los números romanos de los sectores («Tibabuyes II») quedan en mayúscula.
  const ROMANO = /^(?:i{1,3}|iv|vi{0,3}|ix|xi{0,3})$/i;
  const nombrePropio = (s) => s.toLowerCase().replace(/(^|[\s(\-/.])(\p{L})/gu, (_, a, b) => a + b.toUpperCase())
    .replace(/\p{L}+/gu, (w) => TILDES[w] || (ROMANO.test(w) ? w.toUpperCase() : w));
  // «p. m.» ya trae su punto: evita «p. m..» al final de una frase.
  const frase = (s) => s.replace(/\.\./g, '.');

  // Mezcla en línea recta de dos colores #rrggbb (t de 0 a 1). Para la noche que llega de a poco.
  const HEX = /^#[0-9a-f]{6}$/i;
  function mezclarColor(a, b, t) {
    const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
    const c = (s) => Math.round(((pa >> s) & 255) * (1 - t) + ((pb >> s) & 255) * t);
    return '#' + ((c(16) << 16) | (c(8) << 8) | c(0)).toString(16).padStart(6, '0');
  }
  // Lo mismo para un valor de estilo: colores sueltos o dentro de una expresión con la misma
  // forma de día y de noche (un «match» de vías, por ejemplo). Si no se pueden mezclar, cambia
  // a la mitad del camino.
  function mezclarValor(a, b, t) {
    if (typeof a === 'string' && typeof b === 'string' && HEX.test(a) && HEX.test(b)) return mezclarColor(a, b, t);
    if (Array.isArray(a) && Array.isArray(b) && a.length === b.length) return a.map((v, i) => mezclarValor(v, b[i], t));
    if (a === b) return a;
    if (typeof a === 'number' && typeof b === 'number') return a + (b - a) * t;
    return t < 0.5 ? a : b;
  }

  // Colores de fachada (ronda 6), ilustrativos: Bogotá es de ladrillo, pero Catastro no dice
  // el color de cada edificio. Hasta 11 pisos, ladrillo y terracota con algo de pañete claro;
  // de 12 pisos para arriba, concreto y vidrio. La clave es el número de pisos, lo único que
  // las teselas traen igual en todas las escalas (de lejos se unen construcciones con los
  // mismos pisos), así que el color no cambia entre teselas ni al acercarse.
  // Uno por cada número de pisos hasta 11. Las casas de 1 a 3 pisos son la mayoría de la
  // ciudad, así que llevan ladrillo; el pañete claro queda en 6 y 10 pisos, que son pocos.
  const LADRILLO = ['#b4683f', '#a65a3e', '#8a4634', '#b9804e', '#9c513b', '#e4d9c6', '#7b4031', '#c28b58',
    '#ae6545', '#ece6db', '#93503a'];
  const CONCRETO = ['#b8b2a8', '#a4aeb8', '#dedbd4', '#c4bfb6', '#b0b8c0'];
  // Ronda 7: las teselas nuevas traen «tono» (0 a 15, sacado del código de lote), así que cada
  // edificio tiene su color dentro de la misma paleta y dos casas vecinas de iguales pisos ya
  // no salen iguales. Sin tono (teselas viejas, o de lejos en z14 y z15) sigue la clave por pisos.
  // 13 ladrillos y terracotas y 3 pañetes claros: la ciudad baja sigue siendo de ladrillo.
  const TONO_LADRILLO = ['#b4683f', '#a65a3e', '#8a4634', '#b9804e', '#9c513b', '#7b4031', '#c28b58', '#ae6545',
    '#93503a', '#a8603f', '#8f4a35', '#b87048', '#9e5a40', '#e4d9c6', '#ece6db', '#d9c8ae'];
  // Clase de fachada: uso, época y local de la construcción, en un número (mapa-base/scripts/
  // clases-fachada.js). Uso y año vienen de la tabla de predios de Catastro, que los da por predio:
  // aquí van por lote, así que son inferidos. El color y el dibujo que salen de ahí, supuestos.
  const CLASE_USO = ['', 'casa', 'apartamentos', 'oficinas', 'comercio', 'bodega o industria', 'institución (colegio, iglesia, hospital u otra)', 'hotel'];
  const CLASE_EPOCA = ['1950 o antes, o muros de adobe o tapia', 'entre 1951 y 1979', 'entre 1980 y 1999', 'de 2000 en adelante'];
  function claseFachada(n) {
    const c = Math.round(Number(n) || 0);
    return c > 0 && c < 64 && c % 8 ? { uso: c % 8, epoca: Math.floor(c / 8) % 4, local: c >= 32 } : null;
  }
  // Lo de 1950 o antes va casi todo de pañete claro u ocre; las bodegas, de concreto o lámina; y más
  // de la mitad de las torres de apartamentos, de ladrillo.
  const PANETE = ['#e4d9c6', '#ece6db', '#d9c8ae', '#d9b777', '#cdbb9d'];
  function colorFachada(pisos, tono, clase) {
    const p = Math.max(1, Math.round(Number(pisos) || 1));
    const t = tono == null || tono === '' ? NaN : Math.round(Number(tono));
    if (Number.isFinite(t)) {
      const i = ((t % 16) + 16) % 16, k = claseFachada(clase);
      if (k && p < 12 && k.uso === 5 && i >= 5) return CONCRETO[i % CONCRETO.length];
      if (k && p < 12 && k.uso !== 5 && k.epoca === 0 && i < 12) return PANETE[i % PANETE.length];
      if (k && p >= 12 && k.uso === 2 && i < 9) return TONO_LADRILLO[i];
      return p < 12 ? TONO_LADRILLO[i] : CONCRETO[i % CONCRETO.length];
    }
    if (p < 12) return LADRILLO[p - 1];
    const h = (Math.imul(p, 2654435761) >>> 0) ^ (p * 40503);
    return CONCRETO[(h >>> 3) % CONCRETO.length];
  }
  // Todos los colores de fachada de día, sin repetir (ronda 10). edificios-luz.js los usa para
  // reconocer el color de cada edificio aunque de noche venga mezclado hacia el oscuro: así el
  // tipo de fachada y sus ventanas no cambian al mover la hora.
  const PALETA_FACHADA = [...new Set([...TONO_LADRILLO, ...CONCRETO, ...LADRILLO, ...PANETE])];
  // La misma regla como expresión de MapLibre para «construcciones». porPisos: la expresión de
  // siempre (por pisos), que queda para las teselas sin tono. cambiar(color): la mezcla de noche.
  function exprFachada(porPisos, cambiar) {
    const c = cambiar || ((x) => x);
    const tono = ['%', ['to-number', ['get', 'tono'], 0], 16];
    const bajo = ['<', ['to-number', ['coalesce', ['get', 'pisos'], 1], 1], 11.5];
    const clase = ['to-number', ['get', 'clase'], 0], uso = ['%', clase, 8], epoca = ['%', ['floor', ['/', clase, 8]], 4];
    return ['case', ['!', ['has', 'tono']], porPisos,
      ['all', bajo, ['==', uso, 5], ['>=', tono, 5]],
      ['to-color', ['at', ['%', tono, CONCRETO.length], ['literal', CONCRETO.map(c)]]],
      ['all', bajo, ['>', uso, 0], ['!=', uso, 5], ['==', epoca, 0], ['<', tono, 12]],
      ['to-color', ['at', ['%', tono, PANETE.length], ['literal', PANETE.map(c)]]],
      ['all', ['!', bajo], ['==', uso, 2], ['<', tono, 9]],
      ['to-color', ['at', tono, ['literal', TONO_LADRILLO.map(c)]]],
      ['>=', ['to-number', ['coalesce', ['get', 'pisos'], 1], 1], 11.5],
      ['to-color', ['at', ['%', tono, CONCRETO.length], ['literal', CONCRETO.map(c)]]],
      ['to-color', ['at', tono, ['literal', TONO_LADRILLO.map(c)]]]];
  }

  // Color de techo medido (ronda 12): para las construcciones de hasta 4 pisos, la mediana del
  // color dentro de la huella en la Ortoimagen urbana 2025 (SDP/IDECA, CC BY 4.0), pasada a
  // esta paleta corta (mapa-base/scripts/techos.py, que tiene la misma lista; la prueba
  // pruebas/techos.prueba.js revisa que coincidan). Llega como «techo» (índice) solo en las
  // teselas de lejos, z12 a z15; desde z16 se ve la foto misma. Bogotá baja es más gris de lo
  // que la pintaba la paleta de ladrillo: fibrocemento, placa y lámina.
  const TECHO_COLOR = ['#494549', '#5c5658', '#6f6a6b', '#858082', '#a19b9e', '#bebabd', '#6d4c4d', '#916a67',
    '#914954', '#466191', '#6e7f9b'];
  // Envuelve la expresión de fachada: con «techo», el color medido; sin él, la de siempre.
  function exprTecho(sinTecho, cambiar) {
    const c = cambiar || ((x) => x);
    const i = ['min', TECHO_COLOR.length - 1, ['max', 0, ['round', ['to-number', ['get', 'techo'], 0]]]];
    return ['case', ['has', 'techo'], ['to-color', ['at', i, ['literal', TECHO_COLOR.map(c)]]], sinTecho];
  }

  // Cielo del primer cuadro en 3D. La barra del sol llega cuando la ciudad ya está quieta (hasta
  // 12 s en un teléfono); antes de eso, si el sol está bajo el horizonte, el cielo y el mapa ya
  // van de noche. Los colores son los de cieloPorAltura en sol-barra.js, que toma el relevo.
  // Devuelve null de día o si sol.js no está.
  const CENTRO_SOL = [4.6097, -74.0817];   // el mismo de sol-barra.js
  const CIELO_NOCHE = { 'sky-color': '#0a1628', 'sky-horizon-blend': 0.4, 'horizon-color': '#1a2a40',
    'fog-color': '#141e2e', 'horizon-fog-blend': 0.3, 'fog-ground-blend': 0.6, 'atmosphere-blend': 1.0 };
  const CIELO_OCASO = { 'sky-color': '#2a4a7a', 'sky-horizon-blend': 0.5, 'horizon-color': '#d4956a',
    'fog-color': '#8a7060', 'horizon-fog-blend': 0.3, 'fog-ground-blend': 0.3, 'atmosphere-blend': 1.0 };
  function cieloArranque(ms) {
    const sol = window.Bogotwin && window.Bogotwin.sol;
    if (!sol) return null;
    const pos = sol.posicion(ms, CENTRO_SOL[0], CENTRO_SOL[1]);
    const alt = pos.altura;
    if (!(alt < 0)) return null;
    // noche: de 0 (sol en el horizonte) a 1 (sol a 6° bajo él), igual que ponerCielo.
    const noche = Math.min(1, -alt / 6);
    const cielo = {};
    for (const k of Object.keys(CIELO_NOCHE)) cielo[k] = mezclarValor(CIELO_OCASO[k], CIELO_NOCHE[k], noche);
    // sol: para la luz de los edificios y de los árboles mientras la barra no ha llegado.
    return { noche, cielo, sol: { altura: alt, azimut: pos.azimut } };
  }

  // Lo que pide el IDIGER (oficio 2026EE25108, 7 dic 2026) para usar los datos del SAB: el crédito
  // tal cual y el aviso de iniciativa independiente, no oficial y no comercial. Lo usan la lluvia
  // (cielo.js, mapa.js) y el nivel de los ríos (canales.js).
  const FUENTE_SAB = 'Fuente: Instituto Distrital de Gestión de Riesgos y Cambio Climático - IDIGER / Sistema de Alerta de Bogotá (SAB)';
  const AVISO_SAB = 'Bogotwin es una iniciativa independiente y no comercial. No es un canal oficial del IDIGER ni lo reemplaza.';

  // Se suma a lo que ya haya (sol.js y sombra-geom.js cuelgan sus piezas aquí también).
  window.Bogotwin = Object.assign(window.Bogotwin || {}, { el, enlace, marca, marcaDe, sello, meta, valor, edad, edadTexto, minutosDesde, num, numPar, valorFicha, horaLocal, fechaLocal, sinTildes, nombrePropio, frase, MARCAS, mezclarColor, mezclarValor, cieloArranque, colorFachada, claseFachada, CLASE_USO, CLASE_EPOCA, exprFachada, PALETA_FACHADA, TECHO_COLOR, exprTecho, FUENTE_SAB, AVISO_SAB });
})();
