'use strict';
// Mapa de la ciudad por pisos, estaciones y buscador.
(function () {
  const B = window.Bogotwin;
  const movil = matchMedia('(max-width: 600px)');
  // La hoja de MapLibre entra con media="print" (index.html) para que no frene el primer pintado:
  // el panel no la usa. Se activa aquí, antes de crear el mapa, que es lo único que la necesita.
  const hojaMapa = document.querySelector('link[href*="maplibre-gl.css"]');
  if (hojaMapa) hojaMapa.media = 'all';

  // Teselas: por defecto ./teselas/ junto a esta página. Con ?datos=https://... se prueba otro servidor.
  const param = new URLSearchParams(location.search).get('datos');
  const base = (param && /^https:\/\//.test(param)) ? param.replace(/\/?$/, '/') : new URL('teselas/', location.href).href;
  const url = (f) => 'pmtiles://' + new URL(f, base).href;
  const protocolo = new pmtiles.Protocol({ metadata: true });
  // El archivo de Catastro se registra aparte para que las sombras puedan pedir teselas de margen.
  // Todos los archivos se abren con reintentos ante 5xx y fallas de red (pmtiles-red.js).
  const pmCat = B.red.abrir(pmtiles, protocolo, new URL('catastro-pisos-bogota.pmtiles', base).href);
  // Las teselas z16 de Catastro que baja el mapa se copian para las sombras (si están prendidas)
  // antes de que MapLibre las pase a su hilo de trabajo, donde el búfer queda inservible.
  const RE_CAT = /catastro-pisos-bogota\.pmtiles\/(\d+)\/(\d+)\/(\d+)$/;
  // Una tesela de foto que el archivo no tiene (los cerros siguen la forma de la montaña, no un
  // rectángulo) llega vacía; MapLibre no la puede leer como imagen y la deja «cargando» para
  // siempre, así el mapa nunca queda quieto. Va un pixel transparente en su lugar.
  const PIXEL_VACIO = Uint8Array.from(atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII='), (c) => c.charCodeAt(0));
  const RE_FOTO = /\.(webp|png|jpe?g)$/;
  // MapLibre pide 16 imágenes a la vez, y la foto aérea y el relieve comparten esa fila. Con la foto lenta el relieve
  // no llegaba, y sin relieve los hitos 3D no tienen piso donde ponerse.
  if (maplibregl.setMaxParallelImageRequests) maplibregl.setMaxParallelImageRequests(64);
  maplibregl.addProtocol('pmtiles', async (params, abort) => {
    // La urbana va en franjas: la tesela se pide a su archivo; fuera de la foto, transparente.
    const dir = B.red.rutaUrbana(params.url);
    if (!dir) return { data: PIXEL_VACIO.slice().buffer };
    const archivo = B.red.archivoDe(dir);
    if (archivo) B.red.abrir(pmtiles, protocolo, archivo);
    if (dir !== params.url) params = Object.assign({}, params, { url: dir });
    const r = await protocolo.tile(params, abort);
    if (RE_FOTO.test(params.url) && (!r || !r.data || !r.data.byteLength)) return { data: PIXEL_VACIO.slice().buffer };
    const m = B.recibirCatastro && RE_CAT.exec(params.url);
    if (m && m[1] === '16' && r && r.data) B.recibirCatastro(16, +m[2], +m[3], new Uint8Array(r.data.slice(0)));
    return r;
  });

  const PISOS_COLOR = ['#fbe3cf', '#f7c9a3', '#f2ad7e', '#e98d5e', '#d96a44', '#bd4a33', '#8f2d27'];
  const pasos = (campo) => ['step', ['to-number', ['get', campo], 0],
    PISOS_COLOR[0], 2, PISOS_COLOR[1], 3, PISOS_COLOR[2], 4, PISOS_COLOR[3], 6, PISOS_COLOR[4], 10, PISOS_COLOR[5], 20, PISOS_COLOR[6]];
  // Material de la lente «Cómo se ve»: color de fachada ilustrativo por número de pisos
  // (B.colorFachada, en comun.js). De noche baja a tonos oscuros que guardan algo del color.
  // En el crepúsculo civil (sol de 0 a −6°) se mezcla en línea recta.
  const NOCHE_MATERIAL = '#1c2230';
  let noche = 0;   // 0 de día, 1 de noche; en medio durante el crepúsculo civil (sol de 0 a −6°)
  const MAX_PISOS = 70;
  const GRIS_SUPUESTO = '#9a958f';
  const neutro = (campo) => {
    const exp = ['match', ['min', MAX_PISOS, ['max', 1, ['round', ['to-number', ['coalesce', ['get', campo], 1], 1]]]]];
    for (let p = 1; p <= MAX_PISOS; p++) exp.push(p, B.mezclarColor(B.colorFachada(p), NOCHE_MATERIAL, 0.62 * noche));
    exp.push(B.colorFachada(1));
    // Ronda 7: con «tono» en la tesela, un color por edificio (comun.js); sin él, por pisos.
    // Ronda 12: con «techo» (z12 a z15), el color medido en la foto 2025 va primero.
    const deNoche = (c) => B.mezclarColor(c, NOCHE_MATERIAL, 0.62 * noche);
    // De lejos (sin «techo» ni «tono») los techos medidos salen grises: el supuesto va apagado
    // hacia ese gris para que lo no medido no resalte más que lo medido.
    const apagado = exp.map((v, i) => (i > 1 && typeof v === 'string' ? B.mezclarColor(v, deNoche(GRIS_SUPUESTO), 0.55) : v));
    if (campo !== 'pisos') return exp;
    // De lejos (z13 o menos) todos los techos, medidos y supuestos, bajan algo de saturación por
    // igual: el dato no cambia, pero las tejas no compiten con las estaciones ni con el agua.
    const deLejos = (c) => B.mezclarColor(deNoche(c), deNoche(GRIS_SUPUESTO), 0.35);
    const apagadoLejos = exp.map((v, i) => (i > 1 && typeof v === 'string' ? B.mezclarColor(v, deNoche(GRIS_SUPUESTO), 0.7) : v));
    return ['interpolate', ['linear'], ['zoom'],
      13, B.exprTecho(B.exprFachada(apagadoLejos, deLejos), deLejos),
      14, B.exprTecho(B.exprFachada(apagado, deNoche), deNoche)];
  };
  const VERDE_2D = ['match', ['get', 'clase'], 'reserva', '#dde9d3', 'paramo', '#e3e8cf', 'bosque', '#bcd6b0', '#cfe3c4'];
  const VERDE_3D = ['match', ['get', 'clase'], 'reserva', '#9fc287', 'paramo', '#b3bf86', 'bosque', '#76a763', '#93c27c'];
  const leyenda = document.getElementById('leyenda');
  for (const c of PISOS_COLOR) { const s = document.createElement('span'); s.style.background = c; leyenda.append(s); }
  // Muestras de la leyenda «Color de las construcciones»: grises y tejas medidos, ladrillo supuesto.
  for (const [id, cs] of [['leyenda-techo-medido', [1, 2, 4, 7, 9].map((i) => B.TECHO_COLOR[i])], ['leyenda-techo-supuesto', ['#b4683f', '#8a4634', '#c28b58', '#e4d9c6', '#b8b2a8']]]) {
    const n = document.getElementById(id);
    if (n) for (const c of cs) { const s = document.createElement('span'); s.style.background = c; n.append(s); }
  }

  const OSM = '<a href="https://www.openstreetmap.org/copyright">© colaboradores de OpenStreetMap</a> (ODbL)';
  const LIM = 'Límites: SDP y UAECD, Datos Abiertos Bogotá (CC BY 4.0)';
  const CAT = 'Pisos: UAECD (Catastro Bogotá), Datos Abiertos Bogotá (CC BY 4.0). Color de techo: Ortoimagen 2025 SDP/IDECA, CC BY 4.0. Modificada: color mediano de techo derivado';
  const TM = 'Estaciones: TransMilenio S.A. (CC BY‑SA 4.0)';
  const MET = 'Metro L1: Empresa Metro de Bogotá vía IDECA (CC BY 4.0)';
  const SITP = 'Paraderos: GTFS de TransMilenio, 13 oct 2026 (CC BY‑SA 4.0)';
  const SAB = `Lluvia. ${B.FUENTE_SAB}. CC BY‑NC 4.0, uso no comercial`;
  // Texto provisional: el definitivo lo da la revisión de licencias (ver fuentes.html).
  const CAJA_REL = [-74.27, 4.43, -73.93, 4.87];   // donde el relieve tiene datos (oeste, sur, este, norte)
  const REL = 'Relieve: MDT 2025 © SDP y UAECD, IDECA (CC BY 4.0); produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved';
  const vacio = { type: 'FeatureCollection', features: [] };

  const estilo = {
    version: 8,
    glyphs: new URL('fuentes/{fontstack}/{range}.pbf', location.href).href.replace('%7Bfontstack%7D', '{fontstack}').replace('%7Brange%7D', '{range}'),
    sources: {
      osm: { type: 'vector', url: url('osm-bogota.pmtiles'), attribution: OSM },
      limites: { type: 'vector', url: url('limites-bogota.pmtiles'), attribution: LIM },
      catastro: { type: 'vector', url: url('catastro-pisos-bogota.pmtiles'), attribution: CAT },
      troncal: { type: 'geojson', data: 'datos/transporte/troncales.geojson', attribution: TM },
      metro: { type: 'geojson', data: 'datos/transporte/metro-l1.geojson', attribution: MET },
      paraderos: { type: 'geojson', data: vacio, attribution: SITP },
      lluvia: { type: 'geojson', data: vacio, attribution: SAB }
    },
    layers: [
      { id: 'fondo', type: 'background', paint: { 'background-color': '#f4f2ee' } },
      { id: 'verde', type: 'fill', source: 'osm', 'source-layer': 'verde', metadata: { grupo: 'base' },
        paint: { 'fill-color': VERDE_2D } },
      { id: 'agua', type: 'fill', source: 'osm', 'source-layer': 'agua', metadata: { grupo: 'base' },
        filter: ['==', ['geometry-type'], 'Polygon'], paint: { 'fill-color': '#a9cbe6' } },
      { id: 'agua-lineas', type: 'line', source: 'osm', 'source-layer': 'agua', metadata: { grupo: 'base' },
        filter: ['==', ['geometry-type'], 'LineString'],
        paint: { 'line-color': '#86b4da', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.6, 15, 2.5] } },
      { id: 'pisos-sector', type: 'fill', source: 'catastro', 'source-layer': 'pisos_sector', maxzoom: 16, metadata: { grupo: 'pisos' },
        paint: { 'fill-color': pasos('pisos_prom'), 'fill-opacity': 0.75 } },
      { id: 'construcciones', type: 'fill', source: 'catastro', 'source-layer': 'construcciones', minzoom: 16, metadata: { grupo: 'pisos' },
        paint: { 'fill-color': pasos('pisos'), 'fill-outline-color': '#7a6a5e' } },
      { id: 'vias', type: 'line', source: 'osm', 'source-layer': 'vias', metadata: { grupo: 'base' },
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: {
          'line-color': ['match', ['get', 'clase'], 'troncal', '#c9a24a', 'primaria', '#d6b46a', 'peatonal', '#b9b4aa', 'ciclorruta', '#5f9a6b', '#ffffff'],
          'line-width': ['interpolate', ['exponential', 1.6], ['zoom'],
            9, ['match', ['get', 'clase'], 'troncal', 1.6, 'primaria', 1.1, 0.5],
            16, ['match', ['get', 'clase'], 'troncal', 12, 'primaria', 9, 'secundaria', 7, 'terciaria', 6, 'local', 4.5, 'peatonal', 1.5, 'ciclorruta', 1.5, 3]],
          'line-dasharray': ['match', ['get', 'clase'], 'peatonal', ['literal', [2, 1]], ['literal', [1, 0]]]
        } },
      { id: 'sectores', type: 'line', source: 'limites', 'source-layer': 'sectores', metadata: { grupo: 'sectores' },
        layout: { visibility: 'none' }, paint: { 'line-color': '#6d6d6d', 'line-width': 0.7 } },
      { id: 'upl', type: 'line', source: 'limites', 'source-layer': 'upl', minzoom: 10, metadata: { grupo: 'localidades' },
        paint: { 'line-color': '#3d5a80', 'line-width': 1.2, 'line-dasharray': [3, 2] } },
      { id: 'localidades', type: 'line', source: 'limites', 'source-layer': 'localidades', metadata: { grupo: 'localidades' },
        paint: { 'line-color': '#2b2b2b', 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.2, 14, 2.5] } },
      { id: 'metro-trazado', type: 'line', source: 'metro', filter: ['==', ['get', 'tipo'], 'trazado'], metadata: { grupo: 'metro' },
        paint: { 'line-color': '#1d6a7a', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 2, 16, 6], 'line-dasharray': [2, 1] } },
      { id: 'paraderos', type: 'circle', source: 'paraderos', minzoom: 13, metadata: { grupo: 'paraderos' }, layout: { visibility: 'none' },
        paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 13, 2, 17, 5], 'circle-color': '#ffffff',
          'circle-stroke-color': '#3d5a80', 'circle-stroke-width': 1.4 } },
      // Estación de TransMilenio: punto blanco con borde rojo, plano sobre el suelo (el rojo
      // lleno chocaba con los pisos altos). Gris si el GTFS no le programa buses en día hábil
      // (estaciones.js pone sin_servicio cuando bajan los buses programados).
      { id: 'troncal', type: 'circle', source: 'troncal', minzoom: 11, metadata: { grupo: 'troncal' },
        paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 11, 1.5, 16, 5], 'circle-pitch-alignment': 'map',
          'circle-color': ['case', ['==', ['get', 'sin_servicio'], true], '#d9d5ce', '#ffffff'],
          'circle-stroke-color': ['case', ['==', ['get', 'sin_servicio'], true], '#8a857c', '#2f3a44'],
          'circle-stroke-width': ['interpolate', ['linear'], ['zoom'], 11, 1, 14, 2] } },
      { id: 'metro-estaciones', type: 'circle', source: 'metro', filter: ['==', ['get', 'tipo'], 'estacion'], metadata: { grupo: 'metro' },
        paint: { 'circle-radius': ['interpolate', ['linear'], ['zoom'], 10, 3.5, 16, 8], 'circle-color': '#ffffff',
          'circle-stroke-color': '#1d6a7a', 'circle-stroke-width': 2.5 } },
      { id: 'lluvia', type: 'circle', source: 'lluvia', metadata: { grupo: 'lluvia' }, layout: { visibility: 'none' },
        paint: {
          'circle-radius': ['interpolate', ['linear'], ['coalesce', ['get', 'mm'], 0], 0, 4, 5, 7, 20, 11, 50, 15],
          'circle-color': ['case', ['!', ['get', 'con_dato']], '#ffffff',
            ['step', ['get', 'mm'], '#e3eef7', 1, '#a9cbe6', 5, '#5b97c9', 20, '#24609b', 50, '#0e3a66']],
          'circle-stroke-color': ['case', ['!', ['get', 'con_dato']], '#8a857c', '#0e3a66'], 'circle-stroke-width': 1.2 } },
      { id: 'rotulos', type: 'symbol', source: 'limites', 'source-layer': 'rotulos', metadata: { grupo: 'localidades' },
        filter: ['!=', ['get', 'nivel'], 'sector'],
        layout: { 'text-field': ['get', 'nombre'], 'text-font': ['Noto Sans Medium'],
          'text-size': ['match', ['get', 'nivel'], 'localidad', 13, 11.5],
          'text-transform': ['match', ['get', 'nivel'], 'localidad', 'uppercase', 'none'], 'text-max-width': 8 },
        paint: { 'text-color': '#222', 'text-halo-color': '#fff', 'text-halo-width': 1.4 } },
      { id: 'estaciones-rotulo', type: 'symbol', source: 'troncal', minzoom: 15, metadata: { grupo: 'troncal' },
        layout: { 'text-field': ['coalesce', ['get', 'corto'], ['get', 'nombre']], 'text-font': ['Noto Sans Medium'],
          'text-size': ['interpolate', ['linear'], ['zoom'], 15, 10, 17, 12], 'text-offset': [0, 1.1],
          'text-anchor': 'top', 'text-max-width': 9, 'text-optional': true },
        paint: { 'text-color': '#2f3a44', 'text-halo-color': '#fff', 'text-halo-width': 1.4 } }
    ]
  };

  // Arranque (ronda 6). Sin enlace compartido, el visor abre en 3D, con «Cómo se ve» y la
  // barra del sol a la hora de ahora. Un enlace manda sobre eso: ?3d=1 o ?3d=0 dice si va en
  // 3D; si no lo dice pero trae la vista (#zoom/lat/lon/giro/inclinación), va en 3D solo si la
  // vista viene inclinada, así los enlaces de antes en 2D siguen abriendo en 2D.
  const q0 = new URLSearchParams(location.search);
  const vista0 = location.hash.replace(/^#/, '').split('/');
  // El rumbo del enlace va de −180 a 180: con 200 o 265 MapLibre descarta toda la vista y abre
  // la ciudad entera. Se normaliza antes de crear el mapa (265 es lo mismo que −95).
  if (vista0.length >= 4 && vista0[3] !== '' && Number.isFinite(Number(vista0[3]))) {
    const b = Number(vista0[3]);
    if (b < -180 || b > 180) {
      vista0[3] = String(Math.round((((b + 180) % 360 + 360) % 360 - 180) * 10) / 10);
      history.replaceState(history.state, '', location.pathname + location.search + '#' + vista0.join('/'));
    }
  }
  const conVista = vista0.length >= 3 && vista0.slice(0, 3).every((v) => v !== '' && Number.isFinite(Number(v)));
  const porDefecto = !q0.has('3d') && !conVista;
  const pide3d = q0.has('3d') ? q0.get('3d') === '1' : conVista ? Number(vista0[4]) > 0 : true;
  const VISTA_2D = { center: [-74.105, 4.65], zoom: movil.matches ? 9.9 : 10.4, pitch: 0, bearing: 0 };
  // Entrada al 3D y primer cuadro sin enlace: Chapinero por la Calle 72 mirando al norte,
  // con los cerros a la derecha.
  const VISTA_CALLE = {
    escritorio: { center: [-74.0585, 4.6535], zoom: 17.3, pitch: 79, bearing: 15 },
    movil: { center: [-74.0585, 4.6535], zoom: 17.0, pitch: 80, bearing: 15 }
  };
  const vistaArranque = porDefecto ? VISTA_CALLE[movil.matches ? 'movil' : 'escritorio'] : VISTA_2D;

  let mapa;
  try {
    mapa = new maplibregl.Map({
    container: 'mapa', style: estilo, center: vistaArranque.center, zoom: vistaArranque.zoom, pitch: vistaArranque.pitch, bearing: vistaArranque.bearing, minZoom: 8, maxZoom: 20.6, maxPitch: 85,
    maxBounds: [[-74.9, 3.4], [-73.6, 5.0]], hash: true, attributionControl: { compact: true },
    cooperativeGestures: false
    });
  } catch (e) {
    // Sin WebGL no hay mapa, pero la tarjeta del cielo sí funciona: lo decimos y seguimos.
    document.getElementById('mapa').append(B.el('p', { clase: 'sin-mapa',
      texto: 'Este navegador no pudo dibujar el mapa porque no tiene WebGL activo. Los datos del cielo y las noches frías siguen en el panel.' }));
    return;
  }
  mapa.addControl(new maplibregl.NavigationControl({ visualizePitch: false }), 'top-right');
  mapa.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-right');
  window.BogotwinMapa = mapa;
  // Muy cerca y muy inclinada, la cámara se mete en los edificios. Hasta z17,5 deja 85° (la
  // vista de arranque usa 79-80 a z17-17,3); de ahí baja suave hasta 72° en z18.
  const pitchMax = (z) => z <= 17.5 ? 85 : z >= 18 ? 72 : 85 - (z - 17.5) * 26;
  // Durante el vuelo de los encuadres (entrada.js) no se toca: cambiar el tope a mitad de camino
  // frena el vuelo.
  let pitchSuelto = false;
  // Una foto de hito (entrada.js) ya se miró: a su zoom, la cámara puede quedar tan baja como en la foto.
  let fotoFija = null;
  // Mientras se mira la foto no hay letreros del mapa ni botones encima; vuelven apenas alguien mueve el mapa.
  let letreros = null;
  function limpiarFoto(si) {
    document.body.classList.toggle('en-foto-hito', si);
    if (si && !letreros) {
      letreros = mapa.getStyle().layers.filter((c) => c.type === 'symbol' && (c.layout || {}).visibility !== 'none').map((c) => c.id);
      for (const id of letreros) mapa.setLayoutProperty(id, 'visibility', 'none');
    } else if (!si && letreros) {
      for (const id of letreros) if (mapa.getLayer(id)) mapa.setLayoutProperty(id, 'visibility', 'visible');
      letreros = null;
    }
  }
  mapa.on('movestart', (e) => { if (e.originalEvent && letreros) limpiarFoto(false); });
  const fijarFoto = (v) => { fotoFija = v; limpiarFoto(!!v); };
  const ajustarPitchMax = () => {
    if (pitchSuelto) return;
    const z = mapa.getZoom(), f = fotoFija && Math.abs(z - fotoFija.zoom) < 0.3 ? fotoFija.pitch : 0;
    const m = Math.max(f, Math.round(pitchMax(z) * 10) / 10);
    if (m !== mapa.getMaxPitch()) mapa.setMaxPitch(m);
  };
  mapa.on('zoom', ajustarPitchMax);
  ajustarPitchMax();
  let corrida = null;    // la ventana que tiene corrida la imagen (ver ventanaHito)
  const soltarPitch = (si) => { if (si && corrida) corrida.pop.remove(); pitchSuelto = si; if (si) mapa.setMaxPitch(85); else ajustarPitchMax(); };
  // 'load' sale una sola vez. Si algo llega después, isStyleLoaded() puede dar falso un rato
  // (una fuente nueva cargando) y esperar otro 'load' lo dejaba colgado para siempre.
  let mapaCargado = false;
  mapa.once('load', () => { mapaCargado = true; });
  // MapLibre no avisa 'load' hasta que llega la última tesela: si una se queda colgada, el mapa se
  // quedaba en 2D. A los 9 s, con el estilo ya listo, se sigue con lo que haya.
  setTimeout(() => {
    if (mapaCargado || !mapa.style || !mapa.style._loaded) return;
    mapa._loaded = true;
    mapa.fire('load');
  }, 9000);
  const trasCarga = (fn) => { if (mapaCargado || mapa.loaded()) fn(); else mapa.once('load', fn); };
  // Estaciones de TransMilenio y del Metro justo debajo de los rótulos: el 3D, los árboles y
  // las capas que llegan después se ponen antes de 'rotulos' y taparían los puntos.
  function subirEstaciones() {
    const orden = mapa.getLayersOrder ? mapa.getLayersOrder() : [];
    const i = orden.indexOf('rotulos');
    if (i < 2 || (orden[i - 2] === 'troncal' && orden[i - 1] === 'metro-estaciones')) return;
    mapa.moveLayer('troncal', 'rotulos');
    mapa.moveLayer('metro-estaciones', 'rotulos');
  }
  mapa.on('idle', subirEstaciones);
  if (B.estaciones) trasCarga(() => B.estaciones.poner(mapa));

  // Panel: la hoja y las pestañas viven en panel.js; aquí solo se mide lo que tapa del mapa.
  const panel = document.getElementById('panel');
  const boton = document.getElementById('plegar');
  const ui = B.panelUi;
  // --alto-panel: lo que tapa el borde de abajo del mapa (hoja del teléfono más la barra del sol),
  // para subir la escala y los créditos. --alto-cabeza: dónde se apoya la barra en el teléfono.
  const fijarAlto = () => {
    const barra = document.getElementById('sol-barra');
    const hb = barra && !barra.hidden ? barra.offsetHeight + 8 : 0;
    const raizCss = document.documentElement.style;
    raizCss.setProperty('--alto-cabeza', panel.offsetHeight + 'px');
    raizCss.setProperty('--alto-panel', movil.matches ? panel.offsetHeight + hb + 'px' : (hb ? hb + 24 + 'px' : '0px'));
  };
  // plegar(true) deja la hoja asomada (cabecera, franja y pestañas); plegar(false) la sube.
  const plegar = (si) => ui.abrir(!si);
  window.addEventListener('bogotwin:panel', fijarAlto);
  fijarAlto();
  movil.addEventListener('change', fijarAlto);
  addEventListener('resize', fijarAlto);

  // Capas por grupo.
  let paraderosCargados = false;
  const cajas = document.querySelectorAll('[data-grupo]');
  function aplicar(caja) {
    const g = caja.dataset.grupo;
    if (g === 'paraderos' && caja.checked && !paraderosCargados) {
      paraderosCargados = true;
      mapa.getSource('paraderos').setData('datos/transporte/paraderos-sitp.geojson');
      if (mapa.getZoom() < 13) mapa.easeTo({ zoom: 14, freezeElevation: true });
    }
    for (const capa of estilo.layers) {
      if (capa.metadata && capa.metadata.grupo === g && mapa.getLayer(capa.id)) {
        mapa.setLayoutProperty(capa.id, 'visibility', caja.checked ? 'visible' : 'none');
      }
    }
  }
  mapa.on('load', () => cajas.forEach(aplicar));
  // 3D: el alto es pisos × 3 m, un dibujo (supuesto), no una altura medida.
  const PISO_M = 3;
  const alto = (campo) => ['*', PISO_M, ['max', 1, ['to-number', ['coalesce', ['get', campo], 1]]]];
  const caja3d = document.getElementById('ver-3d');
  // «Llévalo a tu mesa» (ar/): un enlace simple, no baja nada hasta tocarlo. Al tocarlo lleva el centro
  // del mapa y su zoom (la página elige la maqueta: de cerca, el Centro o la Calle 72, desde zoom 15; si no, la
  // localidad donde cae el punto) y la vista actual para volver a ella.
  // Hay dos entradas iguales: la de la cabecera (siempre a la vista) y la de «La ciudad».
  for (const id of ['ir-mesa-cabeza', 'ir-mesa']) {
    const irMesa = document.getElementById(id);
    if (irMesa) irMesa.addEventListener('click', () => {
      const c = mapa.getCenter();
      irMesa.href = 'ar/?en=' + c.lng.toFixed(5) + ',' + c.lat.toFixed(5) + '&z=' + mapa.getZoom().toFixed(1) + '&volver=' + encodeURIComponent(location.search + location.hash);
    });
  }
  // Relieve (paso 4): solo con el 3D. La fuente se agrega la primera vez que se prende, así
  // que con el 3D apagado no se pide ni una tesela del terreno.
  function ponerTerreno(on) {
    if (on && !mapa.getSource('terreno')) {
      const dem = { type: 'raster-dem', url: url('terreno-bogota.pmtiles'), encoding: 'terrarium', tileSize: 256, attribution: REL };
      // Dos fuentes con el mismo archivo: MapLibre dibuja mejor el sombreado si no comparte
      // la fuente con el terreno. Las teselas son las mismas y salen de la misma caché.
      mapa.addSource('terreno', dem);
      mapa.addSource('terreno-sombreado', Object.assign({}, dem));
      // Sombreado suave del relieve, bajo el verde y el agua. Luz fija del noroccidente; con las
      // sombras prendidas la mueve sol-barra.js para que venga del sol.
      mapa.addLayer({ id: 'relieve', type: 'hillshade', source: 'terreno-sombreado', metadata: { grupo: 'relieve' },
        paint: { 'hillshade-exaggeration': 0.35, 'hillshade-illumination-direction': 315, 'hillshade-illumination-anchor': 'map',
          'hillshade-shadow-color': '#6f6a60', 'hillshade-highlight-color': '#ffffff', 'hillshade-accent-color': '#8c867a' } }, 'verde');
      // Fuera de la caja del relieve las teselas repiten el valor del borde y el sombreado sale
      // en rayas. Un velo lo tapa; el verde y el agua quedan encima. Solo se ve en 3D y siempre
      // muy lejos, más allá de la foto satelital: va en un tono de sabana apagado, no en el
      // blanco del fondo, para que el horizonte no quede con una franja clara.
      if (!mapa.getSource('relieve-fuera')) mapa.addSource('relieve-fuera', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [
        [[-76, 2.5], [-72, 2.5], [-72, 6.5], [-76, 6.5], [-76, 2.5]],
        [[CAJA_REL[0], CAJA_REL[1]], [CAJA_REL[0], CAJA_REL[3]], [CAJA_REL[2], CAJA_REL[3]], [CAJA_REL[2], CAJA_REL[1]], [CAJA_REL[0], CAJA_REL[1]]]] } } });
      if (!mapa.getLayer('relieve-fuera')) mapa.addLayer({ id: 'relieve-fuera', type: 'fill', source: 'relieve-fuera', metadata: { grupo: 'relieve' },
        paint: { 'fill-color': '#a3a594', 'fill-antialias': false } }, 'verde');
    }
    for (const id of ['relieve', 'relieve-fuera']) if (mapa.getLayer(id)) mapa.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
  }
  // Foto aérea del suelo (ronda 7): Ortoimagen urbana 2025 de la SDP, publicada por IDECA (CC BY 4.0).
  // Solo en 3D: en 2D el mapa es para leer datos (la coropleta de pisos, las capas) y la foto
  // les quitaría contraste; en 3D es la vista «cómo se ve». Las teselas se bajaron una sola vez
  // del servicio de IDECA, se pasaron a WebP y van en PMTiles propios junto a los edificios
  // (mapa-base/scripts/orto.sh): el visor no le pide nada a ningún servidor del Distrito.
  // La urbana tiene z16 a z18 en toda la ciudad y z19 solo en el centro (Chapinero, Teusaquillo
  // y el centro histórico), en un archivo aparte: fuera de esa caja se estira z18. Aparece desde
  // z15 (ronda 12): con teselas de 256 px el mapa en z15 ya pide la z16, así que no hay archivo
  // nuevo; antes, en z15, solo estaba la foto de lejos, más borrosa. Llega del todo en z15,5.
  // Medido el 25 nov 2026 en un teléfono de 390 px a z15,5: 22 pedidos y 475 KB, con la cabecera y los directorios. Si una tesela falla o tarda, debajo sigue el mapa de siempre (ver el
  // aviso de errores más abajo).
  const MODIFICADA = ' Modificada: reproyectada, recortada en teselas y comprimida.';
  const SDP = '<a href="https://www.sdp.gov.co/">SDP</a>';
  const CREDITO_ORTO = (nombre, titular) => nombre + ' © ' + (titular || SDP) + ', publicada por <a href="https://www.ideca.gov.co/">IDECA</a> (UAECD), <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>.' + MODIFICADA;
  const ORTO = CREDITO_ORTO('Ortoimagen urbana 2025');
  // Va en ocho archivos de menos de 60 MB (franjas de norte a sur): la N de la dirección la
  // cambia el protocolo por la franja de cada tesela (pmtiles-red.js, orto_partir.py).
  const ORTO_FUENTE = { type: 'raster', tiles: [url('orto-urbana-bogota-N.pmtiles') + '/{z}/{x}/{y}.webp'], tileSize: 256, minzoom: 16, maxzoom: 18,
    bounds: [-74.2292, 4.4833, -74.0148, 4.8393], attribution: ORTO };
  const ORTO_CERCA_FUENTE = { type: 'raster', url: url('orto-urbana-cerca-bogota.pmtiles'), tileSize: 256, minzoom: 19, maxzoom: 19,
    bounds: [-74.0857, 4.6263, -74.0341, 4.6805], attribution: ORTO };
  // Más apagada y menos saturada que la foto cruda, para que quede bajo las fachadas de
  // ladrillo y tome la luz de la hora (el tinte y la bruma la tocan como al resto). De noche
  // baja con NOCHE.orto.
  const ORTO_PINTURA = { 'raster-opacity': ['interpolate', ['linear'], ['zoom'], 15, 0, 15.5, 1],
    'raster-brightness-min': 0.05, 'raster-brightness-max': 1, 'raster-contrast': 0.06, 'raster-saturation': 0.06, 'raster-fade-duration': 250 };
  // Ronda 7b: los Cerros Orientales con la Ortoimagen Cerros 2025 (25 cm, 14 feb 2025, CC BY 4.0).
  // Desde la vista de calle los cerros quedan a 2,5 a 4 km y se dibujan con teselas z13 a z15,
  // así que el archivo va de z13 a z16 (más cerca se estira z16). El visor solo le pide la z16:
  // de z13 a z15 los cerros ya vienen en la foto de lejos y no se bajan dos veces. Es una franja: fuera
  // de ella la tesela es transparente y debajo sigue el mapa. Donde hay foto tapa el verde y el
  // sombreado del relieve; en 2D no se agrega.
  const ORTO_CERROS = CREDITO_ORTO('Ortoimagen Cerros Orientales 2025');
  const ORTO_CERROS_FUENTE = { type: 'raster', url: url('orto-cerros-bogota.pmtiles'), tileSize: 256, minzoom: 16, maxzoom: 16,
    bounds: [-74.1028, 4.4340, -73.9599, 4.8283], attribution: ORTO_CERROS };
  // Lejos de la cámara (de 1 a 20 km en la vista de calle) MapLibre pide teselas z10 a z15 y la
  // urbana empieza en z16: ahí se veía el color de fondo, una franja blanca al pie de los cerros.
  // Un archivo con la urbana, los cerros y la rural reducidas a z10 a z15 (mapa-base/scripts/
  // orto_lejos.py) cubre todo el Distrito de lejos; ya trae la rural del sur y los cerros del
  // norte que antes iban en archivos aparte.
  const ORTO_LEJOS = 'Ortoimágenes 2025 de Bogotá © ' + SDP + ' y UAECD, publicadas por <a href="https://www.ideca.gov.co/">IDECA</a>, <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>. Modificada: reproyectada, recortada en teselas, reducida, unida y comprimida.';
  const ORTO_LEJOS_FUENTE = { type: 'raster', url: url('orto-lejos-bogota.pmtiles'), tileSize: 256, minzoom: 10, maxzoom: 15,
    bounds: [-74.5313, 3.5134, -73.8281, 4.9158], attribution: ORTO_LEJOS };
  // Fuera del Distrito (la sabana al occidente y al norte, La Calera tras los cerros) no hay
  // foto de IDECA. Debajo de todo va el compuesto Sentinel-2 2021 de ESA WorldCover (CC BY 4.0),
  // bajado una vez (mapa-base/scripts/satelite_entorno.py), a 20 m: de lejos alcanza.
  const SATELITE = 'Sentinel-2 2021: <a href="https://esa-worldcover.org/">ESA WorldCover project 2021</a> / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, <a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a>. Modificada: recortada, rellenada, tono ajustado y comprimida.';
  const SATELITE_FUENTE = { type: 'raster', url: url('satelite-entorno-bogota.pmtiles'), tileSize: 256, minzoom: 9, maxzoom: 13,
    bounds: [-74.4500, 4.3000, -73.7500, 5.0000], attribution: SATELITE };
  // Los cerros, lo rural y lo que está lejos: un poco más claros, menos contraste y menos
  // saturados que la foto del suelo, como los vela el aire (la niebla de MapLibre sobre el
  // terreno es débil a 2.600 m de altura y no alcanza sola).
  const ORTO_CERROS_PINTURA = Object.assign({}, ORTO_PINTURA, { 'raster-opacity': 1, 'raster-brightness-min': 0.1,
    'raster-contrast': -0.14, 'raster-saturation': -0.12 });
  const ORTO_CAPAS = ['orto-satelite', 'orto-lejos', 'orto-cerros', 'orto', 'orto-cerca'];
  function ponerOrto(on) {
    if (on && !mapa.getSource('orto')) {
      mapa.addSource('orto-cerros', ORTO_CERROS_FUENTE);
      mapa.addSource('orto', ORTO_FUENTE);
      mapa.addSource('orto-cerca', ORTO_CERCA_FUENTE);
      // Sobre el mapa base (fondo, verde, agua, calles) y bajo todo lo demás; de abajo hacia
      // arriba: cerros, la urbana y su z19 del centro (debajo de los cerros, después, lo lejano).
      const capas = mapa.getStyle().layers.map((l) => l.id);
      const encima = capas[capas.indexOf('vias') + 1];
      mapa.addLayer({ id: 'orto-cerros', type: 'raster', source: 'orto-cerros', minzoom: 13, metadata: { grupo: 'orto' }, paint: Object.assign({}, ORTO_CERROS_PINTURA) }, encima);
      mapa.addLayer({ id: 'orto', type: 'raster', source: 'orto', minzoom: 15, metadata: { grupo: 'orto' }, paint: Object.assign({}, ORTO_PINTURA) }, encima);
      mapa.addLayer({ id: 'orto-cerca', type: 'raster', source: 'orto-cerca', minzoom: 19, metadata: { grupo: 'orto' }, paint: Object.assign({}, ORTO_PINTURA) }, encima);
      // La foto de lejos y el satélite llegan cuando el mapa queda quieto la primera vez (o a
      // los 12 s): así el arranque baja lo mismo que antes y el fondo lejano se completa después.
      let hecho = false;
      const luego = () => { if (!hecho) { hecho = true; ponerLejos(); } };
      mapa.once('idle', luego);
      setTimeout(luego, 12000);
    }
    for (const id of ORTO_CAPAS) if (mapa.getLayer(id)) mapa.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
  }
  // Debajo de los cerros: el satélite del entorno y encima la foto de lejos. Toman la visibilidad
  // de la foto (si el 3D se apagó entretanto quedan ocultas) y, si ya es de noche, su tono.
  function ponerLejos() {
    if (mapa.getSource('orto-lejos') || !mapa.getLayer('orto-cerros')) return;
    mapa.addSource('orto-satelite', SATELITE_FUENTE);
    mapa.addSource('orto-lejos', ORTO_LEJOS_FUENTE);
    mapa.addLayer({ id: 'orto-satelite', type: 'raster', source: 'orto-satelite', metadata: { grupo: 'orto' }, paint: Object.assign({}, ORTO_CERROS_PINTURA) }, 'orto-cerros');
    mapa.addLayer({ id: 'orto-lejos', type: 'raster', source: 'orto-lejos', metadata: { grupo: 'orto' }, paint: Object.assign({}, ORTO_CERROS_PINTURA) }, 'orto-cerros');
    const vis = mapa.getLayoutProperty('orto-cerros', 'visibility') || 'visible';
    for (const id of ['orto-satelite', 'orto-lejos']) mapa.setLayoutProperty(id, 'visibility', vis);
    if (noche) { const t = noche; noche = -1; fijarNoche(t); }
  }

  // Una tesela de la foto que falla no es un error del visor: queda el mapa de abajo. MapLibre
  // solo escribe los errores en la consola si nadie escucha, así que aquí se reescriben los demás.
  const esOrto = (e) => !!(e && /^orto/.test(e.sourceId || ''));
  function sinOrto(e) { if (!esOrto(e)) console.error((e && e.error) || e); }

  // Cielo estático por defecto (día pleno). sol-barra.js lo reemplaza cuando hay sombras activas.
  // Ronda 7: bruma azul pálida, la misma de edificios-luz.js a pleno día (brumaHex).
  const CIELO_DIA = { 'sky-color': '#89c2e8', 'sky-horizon-blend': 0.3, 'horizon-color': '#dbe3ea',
    'fog-color': '#c7d6e5', 'horizon-fog-blend': 0.2, 'fog-ground-blend': 0.05, 'atmosphere-blend': 0.75 };

  // Noche (solo con 3D y sombras, la pide sol-barra.js): el mapa base y los edificios bajan
  // a colores oscuros planos. Con 2D o de día, los colores de siempre.
  const NOCHE = {
    fondo: { 'background-color': '#1b212c' },
    verde: { 'fill-color': '#1f2a26' },
    agua: { 'fill-color': '#1a2c40' },
    'agua-lineas': { 'line-color': '#24405a' },
    vias: { 'line-color': ['match', ['get', 'clase'], 'troncal', '#5c4f33', 'primaria', '#4f4733', 'peatonal', '#30343c', 'ciclorruta', '#2a4030', '#343a46'] },
    localidades: { 'line-color': '#9aa0ab' },
    upl: { 'line-color': '#6c86ad' },
    rotulos: { 'text-color': '#dfe2e8', 'text-halo-color': '#1b212c' },
    'estaciones-rotulo': { 'text-color': '#c9d1da', 'text-halo-color': '#1b212c' },
    'relieve-fuera': { 'fill-color': '#1b212c' },
    orto: { 'raster-brightness-max': 0.32, 'raster-saturation': -0.6, 'raster-contrast': -0.2 },
    'orto-cerca': { 'raster-brightness-max': 0.32, 'raster-saturation': -0.6, 'raster-contrast': -0.2 },
    'orto-cerros': { 'raster-brightness-max': 0.3, 'raster-brightness-min': 0, 'raster-saturation': -0.6, 'raster-contrast': -0.2 },
    'orto-lejos': { 'raster-brightness-max': 0.3, 'raster-brightness-min': 0, 'raster-saturation': -0.6, 'raster-contrast': -0.2 },
    'orto-satelite': { 'raster-brightness-max': 0.3, 'raster-brightness-min': 0, 'raster-saturation': -0.6, 'raster-contrast': -0.2 },
    relieve: { 'hillshade-shadow-color': '#0c1017', 'hillshade-highlight-color': '#3a4252', 'hillshade-accent-color': '#161b24' }
  };
  // La noche llega de a poco (panel de textura, punto 3): t va de 0 (día) a 1 (noche) y los
  // colores se mezclan en línea recta. Se redondea a pasos de 1/20 para no repintar el estilo
  // en cada minuto de la barra. También acepta true o false.
  const DIA = {};
  // Fondo de día: en 3D, lo que aún no carga sale en el tono de sabana del velo del relieve
  // y no en blanco (los cerros sin cargar parecían nevados). En 2D, el claro de siempre.
  const FONDO_2D = '#f4f2ee', FONDO_3D = '#a3a594';
  const fondoDia = () => (caja3d.checked ? FONDO_3D : FONDO_2D);
  function fijarNoche(t) {
    t = Math.round(Math.min(1, Math.max(0, Number(t) || 0)) * 20) / 20;
    if (t === noche) return;
    noche = t;
    for (const id of Object.keys(NOCHE)) {
      if (!mapa.getLayer(id)) continue;
      for (const k of Object.keys(NOCHE[id])) {
        const clave = id + '|' + k;
        if (!(clave in DIA)) DIA[clave] = mapa.getPaintProperty(id, k);
        const dia = clave === 'fondo|background-color' ? fondoDia() : DIA[clave];
        mapa.setPaintProperty(id, k, t === 0 ? dia : t === 1 ? NOCHE[id][k] : B.mezclarValor(dia, NOCHE[id][k], t));
      }
    }
    ponerAlumbrado(t);
    aplicarLente();
  }

  // Alumbrado: de noche en 3D, las calles llevan un resplandor tibio sobre la foto, más fuerte en
  // las vías grandes, y la trama de la ciudad se lee hasta el horizonte. Es un dibujo sobre las
  // calles de OpenStreetMap (supuesto): no hay un dato abierto de cada lámpara. De día no existe.
  const ALUMBRADO = 'alumbrado';
  const anchoLuz = (k) => ['interpolate', ['exponential', 1.6], ['zoom'],
    12, ['match', ['get', 'clase'], 'troncal', 3 * k, 'primaria', 2.6 * k, 'secundaria', 2 * k, 1.2 * k],
    16, ['match', ['get', 'clase'], 'troncal', 22 * k, 'primaria', 18 * k, 'secundaria', 14 * k, 'terciaria', 12 * k, 9 * k],
    19, ['match', ['get', 'clase'], 'troncal', 110 * k, 'primaria', 90 * k, 'secundaria', 70 * k, 'terciaria', 60 * k, 46 * k]];
  function ponerAlumbrado(t) {
    const si = t > 0 && caja3d.checked;
    if (!si) { if (mapa.getLayer(ALUMBRADO)) mapa.setLayoutProperty(ALUMBRADO, 'visibility', 'none'); return; }
    if (!mapa.getLayer(ALUMBRADO)) {
      mapa.addLayer({ id: ALUMBRADO, type: 'line', source: 'osm', 'source-layer': 'vias', minzoom: 12, metadata: { grupo: 'orto' },
        filter: ['in', ['get', 'clase'], ['literal', ['troncal', 'primaria', 'secundaria', 'terciaria', 'local']]],
        layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': ['match', ['get', 'clase'], ['troncal', 'primaria'], '#ffc987', '#ffb164'],
          'line-width': anchoLuz(1), 'line-blur': anchoLuz(0.55), 'line-opacity': 0, 'line-opacity-transition': { duration: 0 } } },
      mapa.getLayer('sectores') ? 'sectores' : undefined);
    }
    mapa.setLayoutProperty(ALUMBRADO, 'visibility', 'visible');
    mapa.setPaintProperty(ALUMBRADO, 'line-opacity', ['match', ['get', 'clase'], ['troncal', 'primaria'], 0.42 * t, 'secundaria', 0.34 * t, 0.24 * t]);
  }

  // Lente del 3D: «como-se-ve» (neutro) o «pisos» (coropleta naranja).
  const lente3d = document.getElementById('lente-3d');
  function lenteActual() { const r = lente3d.querySelector('input[name="lente"]:checked'); return r ? r.value : 'como-se-ve'; }
  // partes-osm-3d: los edificios con forma de OpenStreetMap (partes-osm.js), con el mismo color.
  const CONSTRUCCIONES_3D = ['construcciones-3d', 'construcciones-lejos-3d', 'partes-osm-3d'];
  function colorPor3d(campo) { return lenteActual() === 'pisos' ? pasos(campo) : neutro(campo); }

  // Vista de calle (3D con «Cómo se ve»): la ciudad ocupa la pantalla. Al entrar, el panel se
  // pliega a su barra de título y la barra del sol queda en su forma corta; los dos se abren
  // con un toque. Si el foco estaba dentro del panel, pasa al botón que lo vuelve a abrir.
  let vistaCalle = false;
  let enArranque = false;   // al arrancar no se pliega lo que abrió un enlace con ?p=
  let alVistaCalle = () => {};   // luz propia de los edificios (más abajo, solo con WebGL2)
  function ponerVistaCalle() {
    const si = caja3d.checked && lenteActual() === 'como-se-ve';
    if (si === vistaCalle) return;
    vistaCalle = si;
    alVistaCalle(si);
    window.dispatchEvent(new CustomEvent('bogotwin:vista-calle', { detail: { on: si } }));
    document.body.classList.toggle('vista-calle', si);
    if (si && !enArranque && !panel.classList.contains('plegado')) {
      const conFoco = panel.querySelector('#cuerpo').contains(document.activeElement);
      plegar(true);
      if (conFoco) boton.focus();
    } else {
      fijarAlto();
    }
  }

  // Leyenda flotante única (#leyenda-mapa): muestra solo las capas de color que están a la vista.
  // Pisos: en 2D con su casilla, en 3D con la lente «pisos». Lluvia: con su casilla. Bicis,
  // canales y PM2,5: cuando su módulo muestra su caja (al prender o al fallar).
  const leyMapa = document.getElementById('leyenda-mapa');
  const avisoCapa = document.getElementById('capa-aviso');
  const cajaPisos = document.querySelector('[data-grupo="pisos"]');
  const cajaLluvia = document.querySelector('[data-grupo="lluvia"]');
  // En el teléfono la leyenda de pisos arranca plegada, como la de techos: tapa menos mapa.
  const leyPisos = document.getElementById('ley-pisos');
  if (leyPisos && movil.matches) leyPisos.open = false;
  // La de los buses también: abierta tapaba media pantalla a 390 px.
  const leyBuses = document.getElementById('ley-buses');
  if (leyBuses && movil.matches) leyBuses.open = false;
  function ponerLeyenda() {
    if (!leyMapa) return;
    let alguno = false;
    for (const b of leyMapa.querySelectorAll('.ley-bloque')) {
      const k = b.dataset.capa;
      let si;
      if (k === 'pisos') si = caja3d.checked ? lenteActual() === 'pisos' : !!(cajaPisos && cajaPisos.checked);
      // Techos: con «Cómo se ve», solo de lejos (z12 a z15), donde el color sale de «techo».
      // De noche (más de la mitad del crepúsculo) los colores de la foto ya no se ven: sin leyenda.
      else if (k === 'techos') { const z = mapa.getZoom(); si = caja3d.checked && lenteActual() === 'como-se-ve' && z >= 12 && z < 16 && !(noche > 0.5); }
      else if (k === 'lluvia') si = !!(cajaLluvia && cajaLluvia.checked);
      else { const c = b.querySelector('.bicis-caja'); si = !!c && !c.hidden; }
      b.hidden = !si;
      alguno = alguno || si;
    }
    const aviso3dVisible = !!document.getElementById('aviso-3d') && !document.getElementById('aviso-3d').hidden;
    leyMapa.hidden = !alguno && (!avisoCapa || avisoCapa.hidden) && !aviso3dVisible;
  }
  if (leyMapa) {
    // La de techos depende del zoom: se revisa al terminar cada movimiento.
    mapa.on('zoomend', ponerLeyenda);
    const vigia = new MutationObserver(ponerLeyenda);
    for (const c of leyMapa.querySelectorAll('.bicis-caja')) vigia.observe(c, { attributes: true, attributeFilter: ['hidden'] });
  }

  function aplicarLente() {
    ponerVistaCalle();
    if (caja3d.checked) {
      const esPisos = lenteActual() === 'pisos';
      if (mapa.getLayer('sectores-3d')) mapa.setPaintProperty('sectores-3d', 'fill-extrusion-color', esPisos ? pasos('pisos_prom') : neutro('pisos_prom'));
      for (const id of CONSTRUCCIONES_3D) if (mapa.getLayer(id)) mapa.setPaintProperty(id, 'fill-extrusion-color', esPisos ? pasos('pisos') : neutro('pisos'));
    }
    ponerLeyenda();
  }
  lente3d.addEventListener('change', aplicarLente);

  // El 3D queda en el enlace (?3d=1 o ?3d=0) para que quien lo abra vea lo mismo.
  function escribir3d(on) {
    const q = new URLSearchParams(location.search);
    if (q.get('3d') === (on ? '1' : '0')) return;
    q.set('3d', on ? '1' : '0');
    history.replaceState(history.state, '', location.pathname + '?' + q.toString() + location.hash);
  }
  // La ciudad entera (z12 y z13) también en 3D: las huellas unidas por manzana y pisos, en un
  // archivo aparte de 0,75 MB para toda Bogotá (catastro.sh). Antes, de z12 a z14 solo había
  // bloques por sector catastral, que tapaban la foto y se leían planos.
  function ponerCiudadLejos(antes) {
    if (!mapa.getSource('catastro-lejos')) mapa.addSource('catastro-lejos', { type: 'vector', url: url('catastro-lejos-bogota.pmtiles'), attribution: CAT });
    mapa.addLayer({ id: 'construcciones-lejos-3d', type: 'fill-extrusion', source: 'catastro-lejos', 'source-layer': 'construcciones', minzoom: 12, maxzoom: 14,
      paint: { 'fill-extrusion-color': colorPor3d('pisos'), 'fill-extrusion-height': alto('pisos'), 'fill-extrusion-opacity': 0.95,
        'fill-extrusion-vertical-gradient': false } }, antes);
  }
  // Edificios con forma de OSM (partes-osm.js): torres, puntas y cúpulas con su alto y su base.
  // Se agregan cuando el archivo responde; sin él, quedan las cajas de Catastro.
  function ponerPartesOsm(antes) {
    if (!B.partesOsm) return;
    B.partesOsm.poner(mapa, { pmtiles, protocolo, href: new URL('osm-3d-bogota.pmtiles', base).href, attribution: OSM,
      color: colorPor3d('pisos'), antes, visible: () => caja3d.checked })
      .then((ok) => { if (ok) { aplicarLente(); if (vistaCalle) alVistaCalle(true); } });
  }
  function poner3d(ev) {
    const on = caja3d.checked;
    const alArrancar = ev === 'arranque';
    enArranque = alArrancar && !!(ui && ui.porEnlace);
    ponerTerreno(on);
    ponerOrto(on);
    // Mostrar u ocultar el selector de lente.
    lente3d.hidden = !on;
    if (on && !mapa.getLayer('construcciones-3d')) {
      const antes = mapa.getLayer('rotulos') ? 'rotulos' : undefined;
      // Sin degradado vertical: cada fachada de un solo tono, la del sol y la de la sombra.
      mapa.addLayer({ id: 'sectores-3d', type: 'fill-extrusion', source: 'catastro', 'source-layer': 'pisos_sector', maxzoom: 12,
        paint: { 'fill-extrusion-color': colorPor3d('pisos_prom'), 'fill-extrusion-height': alto('pisos_prom'), 'fill-extrusion-opacity': 0.95,
          'fill-extrusion-vertical-gradient': false } }, antes);
      mapa.addLayer({ id: 'construcciones-3d', type: 'fill-extrusion', source: 'catastro', 'source-layer': 'construcciones', minzoom: 14,
        paint: { 'fill-extrusion-color': colorPor3d('pisos'), 'fill-extrusion-height': alto('pisos'), 'fill-extrusion-opacity': 0.95,
          // La clase de fachada (uso, época y local) viaja en la base, en negativo: MapLibre toma lo
          // negativo como 0, y edificios-luz.js la lee de ahí.
          'fill-extrusion-base': ['*', ['to-number', ['get', 'clase'], 0], -0.01],
          'fill-extrusion-vertical-gradient': false } }, antes);
      ponerCiudadLejos(antes);
      // Las cajas que esconden otras fuentes (cajas-ocultas.js) ya tienen dónde aplicarse.
      if (B.cajasOcultas) B.cajasOcultas.aplicar(mapa);
      ponerPartesOsm(antes);
    }
    for (const id of ['sectores-3d', ...CONSTRUCCIONES_3D]) if (mapa.getLayer(id)) mapa.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
    for (const id of ['pisos-sector', 'construcciones']) mapa.setLayoutProperty(id, 'visibility', on ? 'none' : (document.querySelector('[data-grupo="pisos"]').checked ? 'visible' : 'none'));
    // Cielo y atmósfera: con 3D el cielo estático de día; sol-barra.js lo anima si hay sombras.
    if (on) { mapa.setSky(CIELO_DIA); } else { mapa.setSky({}); }
    if (noche === 0) mapa.setPaintProperty('fondo', 'background-color', fondoDia());
    // De noche, el primer cuadro ya es de noche; la barra del sol sigue cuando llega.
    const arranqueNoche = alArrancar && on && cajaSombras.checked && !q0.has('sol') && B.cieloArranque(Date.now());
    if (arranqueNoche) { mapa.setSky(arranqueNoche.cielo); fijarNoche(arranqueNoche.noche); B.solArranque = arranqueNoche.sol; }
    else if (!alArrancar) B.solArranque = null;
    if (!on) fijarNoche(false);
    // Verdes: con 3D, más saturados para que los parques se lean verdes a la altura de la calle
    // (la bruma del horizonte los lava). En 2D, los de siempre.
    if (noche === 0) mapa.setPaintProperty('verde', 'fill-color', on ? VERDE_3D : VERDE_2D);
    // Leyenda según la lente activa.
    aplicarLente();
    enArranque = false;
    // Sin 3D vuelve el color de los pisos: si había otra capa de color, los pisos se apagan.
    if (!on && !alArrancar) unaDeColor(null);
    // freezeElevation y el terreno puesto después de arrancar el giro: sin eso MapLibre 5.24 deja
    // la altura de la cámara congelada en la de antes de llegar las teselas (0 m) y la cámara
    // queda bajo el suelo de la sabana, con el mapa en blanco. Así la altura sigue al terreno.
    if (alArrancar) {
      // Al arrancar la cámara ya está donde debe (la del enlace o la de inicio): no se mueve.
      // El giro sin movimiento basta para que la altura siga al terreno. Si el 3D ya se cayó
      // antes de cargar el mapa, la vista queda plana y sin giro.
      if (on) mapa.easeTo({ pitch: mapa.getPitch(), duration: 0, freezeElevation: true });
      else mapa.jumpTo({ pitch: 0, bearing: 0 });
    } else if (on) {
      const zoom = mapa.getZoom();
      if (zoom < 15) {
        // Chapinero, Calle 72, a la altura de la calle: se ven las fachadas, el cielo y los cerros.
        mapa.flyTo(Object.assign({ duration: 1800, freezeElevation: true }, VISTA_CALLE[movil.matches ? 'movil' : 'escritorio']));
      } else {
        mapa.easeTo({ pitch: Math.max(mapa.getPitch(), 75), duration: 900, freezeElevation: true });
      }
    } else {
      mapa.easeTo({ pitch: 0, bearing: 0, duration: 900, freezeElevation: true });
    }
    mapa.setTerrain(on ? { source: 'terreno', exaggeration: 1 } : null);
    escribir3d(on);
    window.dispatchEvent(new CustomEvent('bogotwin:3d', { detail: { on } }));
  }
  caja3d.addEventListener('change', () => {
    const a = document.getElementById('aviso-3d');
    if (a && caja3d.checked && !a.hidden) { a.hidden = true; ponerLeyenda(); }
    trasCarga(() => poner3d());
  });
  // Los créditos completos arrancan cerrados (botón ⓘ), en teléfono y en escritorio, para no
  // tapar la ciudad. OpenStreetMap queda siempre a la vista con su enlace a la licencia, como
  // pide la guía de atribución de la OSMF; el resto está a un toque en la ⓘ.
  // MapLibre vuelve a abrirlos cada vez que cambia el texto, y las fuentes PMTiles (la foto
  // aérea) suman su crédito después de la primera carga: se cierran de nuevo mientras la
  // persona no los haya abierto con la ⓘ.
  let abrioCreditos = false;
  const cerrarCreditos = () => {
    const c = document.querySelector('.maplibregl-ctrl-attrib');
    if (!c || abrioCreditos) return;
    c.classList.remove('maplibregl-compact-show'); c.removeAttribute('open');
  };
  mapa.on('sourcedata', cerrarCreditos);
  mapa.on('styledata', cerrarCreditos);
  // Lo que espera a que el mapa quede quieto entra igual a los 12 s si una tesela se demora.
  const cuandoQuieto = (fn) => { let hecho = false; const una = () => { if (!hecho) { hecho = true; fn(); } }; mapa.once('idle', una); setTimeout(una, 12000); };
  cuandoQuieto(() => {
    const c = document.querySelector('.maplibregl-ctrl-attrib');
    if (!c) return;
    const boton = c.querySelector('.maplibregl-ctrl-attrib-button');
    if (boton) boton.addEventListener('click', () => { abrioCreditos = true; });
    cerrarCreditos();
    const corto = document.createElement('div');
    corto.className = 'maplibregl-ctrl osm-corto';
    const a = document.createElement('a');
    a.href = 'https://www.openstreetmap.org/copyright';
    a.textContent = '© OpenStreetMap';
    corto.append(a);
    c.after(corto);
  });
  cajas.forEach(c => c.addEventListener('change', () => aplicar(c)));

  // Una capa de color a la vez (paso 10). Las casillas con data-tipo="color" se excluyen entre
  // sí; las referencias (líneas y puntos finos) se juntan sin límite. Prender una apaga la otra
  // y una línea sobre la leyenda dice qué se apagó y por qué. Los pisos cuentan solo en 2D: en
  // 3D su color sale de la lente, no de la casilla.
  const cajasColor = [...document.querySelectorAll('[data-tipo="color"] > input[type="checkbox"], input[type="checkbox"][data-tipo="color"]')];
  const NOMBRE_CAPA = { pisos: ['los pisos', 'n'], lluvia: ['los pluviómetros', 'n'], 'ver-bicis': ['las bicis', 'n'],
    'ver-canales': ['los niveles de los canales', 'n'], 'ver-pm25': ['el PM2,5 de 2025', ''],
    'ver-frecuencia': ['los buses programados', 'n'], 'ver-buses': ['los buses de hace unos 2 min', 'n'] };
  const claveCapa = (c) => c.dataset.grupo || c.id;
  const cuentaColor = (c) => c.checked && !(claveCapa(c) === 'pisos' && caja3d.checked);
  const juntar = (xs) => xs.length > 1 ? xs.slice(0, -1).join(', ') + ' y ' + xs[xs.length - 1] : xs[0];
  let tAviso = null;
  function decirCapa(texto) {
    if (!avisoCapa) return;
    clearTimeout(tAviso);
    avisoCapa.textContent = texto;
    avisoCapa.hidden = !texto;
    if (texto) tAviso = setTimeout(() => decirCapa(''), 10000);
    ponerLeyenda();
  }
  // nueva = la casilla que se acaba de prender; null = revisar que no queden dos (al volver a 2D).
  function unaDeColor(nueva) {
    let quedan = nueva;
    if (!nueva) {
      const prendidas = cajasColor.filter(cuentaColor);
      if (prendidas.length < 2) return;
      quedan = prendidas.find((c) => claveCapa(c) !== 'pisos') || prendidas[0];
    }
    if (!cuentaColor(quedan)) return;
    const apagadas = cajasColor.filter((c) => c !== quedan && cuentaColor(c));
    if (!apagadas.length) return;
    for (const c of apagadas) { c.checked = false; c.dispatchEvent(new Event('change')); }
    const [nombre, n] = NOMBRE_CAPA[claveCapa(quedan)] || ['la capa nueva', ''];
    decirCapa(B.frase(`Apagamos ${juntar(apagadas.map((c) => (NOMBRE_CAPA[claveCapa(c)] || ['la otra capa'])[0]))} para que se lea${n} ${nombre}.`));
  }
  for (const c of cajasColor) c.addEventListener('change', () => { if (c.checked) unaDeColor(c); ponerLeyenda(); });
  // Un enlace con ?bicis=1 (o canales, pm25) en 2D apaga los pisos al arrancar.
  trasCarga(() => { unaDeColor(null); ponerLeyenda(); });

  // Sombras de los edificios (pasos 8 a 12): los módulos se bajan solo al prenderlas.
  // Sin WebGL2 no hay sombras y la casilla no se muestra.
  const cajaSombras = document.getElementById('ver-sombras');
  const glMapa = mapa.painter && mapa.painter.context && mapa.painter.context.gl;
  const conWebGL2 = typeof WebGL2RenderingContext !== 'undefined' && glMapa instanceof WebGL2RenderingContext;
  // Arranque en 3D (o vuelta al 2D de siempre si no hay WebGL2 o si el relieve no carga).
  const arranca3d = pide3d && conWebGL2;
  if (!arranca3d && porDefecto) mapa.jumpTo(VISTA_2D);
  // Si el relieve no carga antes del primer cuadro en 3D, se vuelve al 2D con un aviso y un
  // botón para reintentar. Cuenta como caída que falle el encabezado del archivo del relieve,
  // o tres teselas; una tesela suelta no (MapLibre la vuelve a pedir). Mientras escucha, los
  // demás errores se siguen mostrando como siempre.
  const aviso3d = document.getElementById('aviso-3d');
  function quitarTerreno() {
    mapa.setTerrain(null);
    if (mapa.getLayer('relieve')) mapa.removeLayer('relieve');
    for (const id of ['terreno-sombreado', 'terreno']) if (mapa.getSource(id)) mapa.removeSource(id);
    // El archivo abierto guarda su encabezado fallido: al reintentar se abre de nuevo.
    if (protocolo.tiles && protocolo.tiles.delete) protocolo.tiles.delete(new URL('terreno-bogota.pmtiles', base).href);
  }
  function vigilar3d() {
    let listo = false, caido = false;
    const fallos = new Set();   // teselas distintas (las dos fuentes del relieve piden las mismas)
    const alFallar3d = (e) => {
      if (esOrto(e)) return;
      if (!e || !/^terreno/.test(e.sourceId || '')) { console.error((e && e.error) || e); return; }
      if (caido || listo) return;
      if (e.tile) {
        const t = e.tile.tileID && e.tile.tileID.canonical;
        fallos.add(t ? t.z + '/' + t.x + '/' + t.y : fallos.size);
        if (fallos.size < 3) return;
      }
      caido = true;
      mapa.off('error', alFallar3d); mapa.on('error', sinOrto);
      console.warn('El 3D no cargó; queda el mapa en 2D.');
      caja3d.checked = false;
      trasCarga(() => {
        poner3d();
        quitarTerreno();
        mapa.jumpTo(porDefecto ? VISTA_2D : { pitch: 0, bearing: 0 });
        if (porDefecto && B.quitarSombras) B.quitarSombras();
      });
      if (aviso3d) { aviso3d.hidden = false; ponerLeyenda(); }
    };
    mapa.off('error', sinOrto);
    mapa.on('error', alFallar3d);
    mapa.once('idle', () => { listo = true; if (!caido) { mapa.off('error', alFallar3d); mapa.on('error', sinOrto); } });
  }
  if (aviso3d) {
    const reintentar = aviso3d.querySelector('button');
    if (reintentar) reintentar.addEventListener('click', () => {
      aviso3d.hidden = true; ponerLeyenda();
      caja3d.checked = true;
      vigilar3d();
      trasCarga(() => poner3d());
    });
  }
  if (arranca3d) {
    caja3d.checked = true;
    mapa.once('load', () => poner3d('arranque'));
    vigilar3d();
  } else mapa.on('error', sinOrto);
  B.mapaApi = { mapa, movil, soltarPitch, fijarFoto, limpiarFoto, plegar, fijarAlto, pmCat, panel, teselaUrl: (f) => new URL(f, base).href, es3d: () => caja3d.checked, fijarNoche, panelAbierto: () => (movil.matches ? ui.estado.hoja === 'completa' : ui.abierto()), cieloDia: CIELO_DIA, noche: () => noche };
  // Luz propia de los edificios en la vista de calle (edificios-luz.js): cara al sol cálida,
  // cara a la sombra fría y el pie de las fachadas un poco más oscuro. Se baja solo al entrar a
  // la vista de calle y solo con WebGL2; si no carga o falla, queda la luz de MapLibre.
  if (conWebGL2) {
    let luz = null, bajando = null;
    const traerJs = (f) => new Promise((ok, mal) => {
      const s = document.createElement('script');
      s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f));
      document.head.append(s);
    });
    // Primero lo que tapan los vecinos (cielo-tapado.js): si no llega, la luz funciona sin él.
    const bajarLuz = () => bajando || (bajando = Promise.all(['cielo-tapado.js', 'cielo-hdr.js', 'materiales.js', 'particulas.js'].map((f) => traerJs(f).catch(() => {})))
      .then(() => traerJs('acabado.js').catch(() => {}))
      .then(() => traerJs('edificios-luz.js')).catch((e) => { bajando = null; throw e; }));
    // Una segunda luz para los edificios de OSM (sin tinte: el de la primera ya cubre la escena).
    let luzPartes = null;
    // Y una tercera para la ciudad lejana: la misma luz y la misma bruma, y releva a la cercana donde
    // esa no llega (más allá de las teselas de z14, o mientras bajan).
    let luzLejos = null;
    alVistaCalle = (si) => {
      if (!si) { if (luz) luz.apagar(mapa); if (luzPartes) luzPartes.apagar(mapa); if (luzLejos) luzLejos.apagar(mapa); return; }
      bajarLuz().then(() => {
        if (!vistaCalle || !mapa.getLayer('construcciones-3d')) return;
        if (!luz) luz = B.luzEdificios.crear({ alFallar: (m) => console.warn('Luz propia de los edificios apagada:', m) });
        if (!luz.estado.error) luz.prender(mapa);
        if (mapa.getLayer('construcciones-lejos-3d')) {
          if (!luzLejos) luzLejos = B.luzEdificios.crear({ capaML: 'construcciones-lejos-3d', fuente: 'catastro-lejos', id: 'luz-ciudad-lejos', tinte: false, fotos: [], relevo: 'catastro',
            alFallar: (m) => console.warn('Luz de la ciudad lejana apagada:', m) });
          if (!luzLejos.estado.error) luzLejos.prender(mapa);
        }
        if (B.partesOsm && mapa.getLayer(B.partesOsm.CAPA)) {
          if (!luzPartes) luzPartes = B.luzEdificios.crear({ capaML: B.partesOsm.CAPA, fuente: B.partesOsm.FUENTE, id: 'luz-partes-osm', tinte: false, muros: false,
            alFallar: (m) => console.warn('Luz de los edificios de OSM apagada:', m) });
          if (!luzPartes.estado.error) luzPartes.prender(mapa);
        }
      }).catch(() => {});
    };
    B.esperaLuz = bajarLuz;
    B.luzEdificios3d = () => luz;
    B.luzLejos3d = () => luzLejos;
    if (vistaCalle) alVistaCalle(true);
  }

  // Árboles de la calle (arboles.js, censo SIGAU del JBB): solo en la vista de calle y con
  // WebGL2. Se bajan al entrar; si el archivo no está o algo falla, el mapa sigue sin ellos.
  if (conWebGL2) {
    let arboles = null, bajandoArb = null;
    const bajarJs = (f) => new Promise((ok, mal) => {
      const s = document.createElement('script');
      s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f));
      document.head.append(s);
    });
    const bajarArboles = () => bajandoArb || (bajandoArb = (B.mvt ? Promise.resolve() : bajarJs('mvt.js'))
      .then(() => bajarJs('arboles.js')).catch((e) => { bajandoArb = null; throw e; }));
    const alArboles = (si) => {
      if (!si) { if (arboles) arboles.apagar(mapa); return; }
      // Después de la luz: las hojas usan el mismo cielo.
      Promise.all([bajarArboles(), B.esperaLuz ? B.esperaLuz().catch(() => {}) : null,
        arboles ? null : Promise.race([fetch('hitos/catalogo.json').then((r) => (r.ok ? r.json() : null)).catch(() => null), new Promise((ok) => setTimeout(() => ok(null), 4000))])]).then(([, , cat]) => {
        if (!vistaCalle) return;
        if (!arboles) arboles = B.arboles.crear({ url: B.mapaApi.teselaUrl('arboles-bogota.pmtiles'), techos: B.arboles.techosDe(cat), alFallar: (m) => console.warn('Árboles apagados:', m) });
        arboles.prender(mapa);
      }).catch(() => {});
    };
    window.addEventListener('bogotwin:vista-calle', (e) => alArboles(e.detail.on));
    B.arbolesCapa = () => arboles;
    if (vistaCalle) alArboles(true);
  }

  // Hitos 3D (hitos.js): la Colpatria, la Catedral Primada, el Capitolio y la Santamaría con su
  // forma, solo en la vista de calle, con WebGL2 y a menos de 2 km. Esconden su caja de
  // Catastro (cajas-ocultas.js) mientras se dibujan; si algo falla, vuelven las cajas.
  if (conWebGL2) {
    let hitos = null, bajandoHit = null;
    const bajarUno = (f) => new Promise((ok, mal) => {
      const s = document.createElement('script');
      s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f));
      document.head.append(s);
    });
    const bajarHitos = () => bajandoHit || (bajandoHit = (B.cajasOcultas ? Promise.resolve() : bajarUno('cajas-ocultas.js'))
      .then(() => bajarUno('hitos.js')).catch((e) => { bajandoHit = null; throw e; }));
    const alHitos = (si) => {
      if (!si) { if (hitos) hitos.apagar(mapa); return; }
      bajarHitos().then(() => {
        if (!vistaCalle) return;
        if (!hitos) hitos = B.hitos3d.crear({ catalogo: 'hitos/catalogo.json', alFallar: (m) => console.warn('Hitos 3D apagados:', m) });
        hitos.prender(mapa);
      }).catch(() => {});
    };
    window.addEventListener('bogotwin:vista-calle', (e) => alHitos(e.detail.on));
    B.hitosCapa = () => hitos;
    if (vistaCalle) alHitos(true);
  }

  if (cajaSombras) {
    if (!conWebGL2) {
      // Sin WebGL2 no hay sombras ni escenario; la pestaña «Probar» (.solo-sombras) se va con ellos.
      for (const n of document.querySelectorAll('.solo-sombras')) n.hidden = true;
    } else {
      const MODULOS = ['sombra-geom.js', 'mvt.js', 'sombras-capa.js', 'sol-texto.js', 'horizonte.js', 'sol-barra.js'];
      let cargando = null;
      const cargar = () => cargando || (cargando = MODULOS.reduce((p, f) => p.then(() => new Promise((ok, mal) => {
        const s = document.createElement('script');
        s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f));
        document.head.append(s);
      })), Promise.resolve()).catch((e) => { cargando = null; throw e; }));
      const ponerSombras = () => {
        // Si se apagan antes de que llegue la barra, se quita la noche del arranque.
        // La luz de los edificios y de los árboles también deja el sol del arranque.
        if (!cajaSombras.checked) { B.solArranque = null; if (B.solBarra) B.solBarra.apagar(); else if (noche) { fijarNoche(false); mapa.setSky(caja3d.checked ? CIELO_DIA : {}); } return; }
        cargar().then(() => {
          const ir = () => { if (cajaSombras.checked) B.solBarra.prender(); };
          trasCarga(ir);
        }).catch(() => {
          cajaSombras.checked = false;
          const n = document.getElementById('sombras-nota');
          if (n) n.textContent = 'No se pudieron bajar las sombras. Revisa la conexión e intenta de nuevo.';
        });
      };
      cajaSombras.addEventListener('change', ponerSombras);
      B.quitarSombras = () => { cajaSombras.checked = false; ponerSombras(); };
      // Para el escenario «Edificio nuevo»: prende las sombras y espera a que la barra esté lista.
      B.prenderSombras = () => {
        if (!cajaSombras.checked) { cajaSombras.checked = true; ponerSombras(); }
        return cargar().then(() => new Promise((ok) => trasCarga(ok)));
      };
      // Escenario «Edificio nuevo» (edificio-nuevo.js): se baja solo al abrirlo o con ?edificio=.
      const botonEdificio = document.getElementById('edificio-abrir');
      let bajandoEdificio = null;
      const abrirEdificio = () => {
        // Se anota si las sombras ya estaban: al quitar el edificio vuelven a como estaban.
        if (!(B.edificioNuevo && B.edificioNuevo.estado.esc) && B.sombrasAntesDelEdificio == null) B.sombrasAntesDelEdificio = cajaSombras.checked;
        if (!bajandoEdificio) {
          bajandoEdificio = B.prenderSombras()
            .then(() => ['edificio-calculo.js', 'edificio-nuevo.js'].reduce((p, f) => p.then(() => new Promise((ok, mal) => {
              const s = document.createElement('script');
              s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f));
              document.head.append(s);
            })), Promise.resolve()))
            .catch((e) => {
              bajandoEdificio = null;
              const n = document.getElementById('edificio-cuerpo');
              if (n) n.textContent = 'No se pudo abrir el escenario. Revisa la conexión e intenta de nuevo.';
              throw e;
            });
        }
        // El escenario vive en la pestaña «Probar».
        ui.elegir('probar');
        return bajandoEdificio.then(() => B.edificioNuevo.abrir());
      };
      if (botonEdificio) botonEdificio.addEventListener('click', () => { abrirEdificio().catch(() => {}); });
      // Un enlace con ?sombras=1 o ?sol=... abre con las sombras prendidas.
      const q = new URLSearchParams(location.search);
      if (q.has('edificio')) abrirEdificio().catch(() => {});
      else if (q.get('sombras') === '1' || q.has('sol')) { cajaSombras.checked = true; ponerSombras(); }
      // Al abrir sin enlace, la barra del sol entra cuando la ciudad ya está de pie: así el
      // primer cuadro 3D no compite con las teselas que piden las sombras.
      else if (porDefecto && arranca3d) { cajaSombras.checked = true; cuandoQuieto(() => { if (cajaSombras.checked) ponerSombras(); }); }
    }
  }

  // Leyenda de la lluvia de hoy: los mismos pasos y colores de la capa «lluvia».
  const PASOS_LLUVIA = [['menos de 1', '#e3eef7'], ['1 a 5', '#a9cbe6'], ['5 a 20', '#5b97c9'], ['20 a 50', '#24609b'], ['50 o más', '#0e3a66'], ['sin dato hoy', '#ffffff']];
  function pintarLeyendaLluvia(sab) {
    const caja = document.getElementById('lluvia-leyenda');
    if (!caja) return;
    if (!sab || sab.estado !== 'ok') { caja.replaceChildren(B.el('p', { clase: 'nota', texto: 'Sin dato de los pluviómetros en la última consulta.' })); return; }
    const filas = B.el('ul', { clase: 'bicis-ley' });
    for (const [t, c] of PASOS_LLUVIA) {
      const sw = B.el('span', { clase: 'bicis-sw' });
      sw.style.background = c;
      filas.append(B.el('li', null, sw, t === 'sin dato hoy' ? t : t + ' mm'));
    }
    caja.replaceChildren(filas, B.meta({ tipo: 'medido', hora: sab.hora_dato, viejoMin: 30, fuente: `${B.FUENTE_SAB}. ${B.AVISO_SAB}`,
      licencia: { nombre: 'CC BY‑NC 4.0', url: 'https://creativecommons.org/licenses/by-nc/4.0/deed.es' } }));
  }

  // Lluvia del SAB: la pone cielo.js cuando llega el JSON vivo.
  window.addEventListener('bogotwin:cielo', (ev) => {
    B.ultimoCielo = ev.detail;
    const sab = ev.detail && ev.detail.fuentes && ev.detail.fuentes.lluvia_sab;
    pintarLeyendaLluvia(sab);
    if (!sab || !Array.isArray(sab.estaciones)) return;
    const fc = { type: 'FeatureCollection', features: sab.estaciones
      .filter(e => Number.isFinite(e.lat) && Number.isFinite(e.lon))
      .map(e => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [e.lon, e.lat] },
        properties: { nombre: e.nombre, localidad: e.localidad, mm: e.acumulado_hoy_mm, con_dato: !e.sin_dato_hoy && e.acumulado_hoy_mm != null,
          hora: e.hora_dato, ultimo: e.ultimo_minuto_mm } })) };
    const poner = () => mapa.getSource('lluvia').setData(fc);
    trasCarga(poner);
  });

  // Capas del repo vivo (bicicletas y nivel de canales): vivo-datos.js y el script de la capa
  // bajan solo al prender. Un enlace con ?bicis=1 o ?canales=1 abre con la capa prendida.
  let bajandoVivo = null;
  const bajarScript = (f) => new Promise((ok, mal) => {
    const s = document.createElement('script'); s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f)); document.head.append(s);
  });
  const bajarVivo = () => B.vivo ? Promise.resolve() : (bajandoVivo || (bajandoVivo = bajarScript('vivo-datos.js').catch((e) => { bajandoVivo = null; throw e; })));
  function capaViva({ caja, leyenda, script, clave, param, falla }) {
    const casilla = document.getElementById(caja);
    if (!casilla) return;
    let bajando = null;
    const bajar = () => bajando || (bajando = bajarVivo().then(() => B[clave] || bajarScript(script)).catch((e) => { bajando = null; throw e; }));
    const poner = () => {
      if (!casilla.checked) { if (B[clave]) B[clave].apagar(mapa); return; }
      bajar().then(() => { if (casilla.checked) B[clave].prender(mapa); }).catch(() => {
        casilla.checked = false;
        const n = document.getElementById(leyenda);
        if (n) { n.hidden = false; n.textContent = falla; }
      });
    };
    casilla.addEventListener('change', poner);
    if (new URLSearchParams(location.search).get(param) === '1') { casilla.checked = true; trasCarga(poner); }
  }
  capaViva({ caja: 'ver-bicis', leyenda: 'bicis-leyenda', script: 'bicis.js', clave: 'bicis', param: 'bicis',
    falla: 'No se pudo bajar la capa de bicicletas. Revisa la conexión e intenta de nuevo.' });
  capaViva({ caja: 'ver-canales', leyenda: 'canales-leyenda', script: 'canales.js', clave: 'canales', param: 'canales',
    falla: 'No se pudo bajar la capa de niveles. Revisa la conexión e intenta de nuevo.' });
  capaViva({ caja: 'ver-frecuencia', leyenda: 'frecuencia-leyenda', script: 'frecuencia.js', clave: 'frecuencia', param: 'frecuencia',
    falla: 'No se pudo bajar la programación de los buses. Revisa la conexión e intenta de nuevo.' });
  // Buses de hace unos 2 min (Worker /tm/buses). Sin la dirección del Worker en la página
  // (<meta name="bogotwin-worker">) la casilla no se muestra.
  const metaWorker = document.querySelector('meta[name="bogotwin-worker"]');
  const casillaBuses = document.getElementById('ver-buses');
  if (casillaBuses && !(metaWorker && metaWorker.content)) casillaBuses.closest('label').hidden = true;
  else capaViva({ caja: 'ver-buses', leyenda: 'buses-leyenda', script: 'buses-vivo.js', clave: 'busesVivo', param: 'buses',
    falla: 'No se pudo bajar la capa de buses. Revisa la conexión e intenta de nuevo.' });

  // PM2,5 de todo 2025 (SDA) con colegios y sedes de salud: aire-anual-datos.js y aire-anual.js
  // bajan solo al prender la capa, y los datos salen de site/datos/aire/. ?pm25=1 la abre prendida.
  const cajaPm25 = document.getElementById('ver-pm25');
  if (cajaPm25) {
    let bajandoPm25 = null;
    const bajarPm25 = () => bajandoPm25 || (bajandoPm25 = ['aire-anual-datos.js', 'aire-anual.js'].reduce((p, f) => p.then(() => new Promise((ok, mal) => {
      const s = document.createElement('script'); s.src = f; s.onload = ok; s.onerror = () => mal(new Error(f)); document.head.append(s);
    })), Promise.resolve()).catch((e) => { bajandoPm25 = null; throw e; }));
    const ponerPm25 = () => {
      if (!cajaPm25.checked) { if (B.aireAnual) B.aireAnual.apagar(mapa); return; }
      bajarPm25().then(() => cajaPm25.checked && B.aireAnual.prender(mapa)).catch(() => {
        cajaPm25.checked = false;
        const n = document.getElementById('pm25-leyenda');
        if (n) { n.hidden = false; n.textContent = 'No se pudo bajar la capa de PM2,5. Revisa la conexión e intenta de nuevo.'; }
      });
    };
    cajaPm25.addEventListener('change', ponerPm25);
    if (new URLSearchParams(location.search).get('pm25') === '1') { cajaPm25.checked = true; trasCarga(ponerPm25); }
  }

  // «¿Qué pasa si…?» (pestaña Probar): el modelo y el panel bajan la primera vez que se abre la
  // pestaña, o al cargar con ?esc= en la URL.
  let bajandoEsc = null;
  const bajarEscenarios = () => bajandoEsc || (bajandoEsc = bajarVivo()
    .then(() => ['aire-anual-datos.js', 'escenarios-modelo.js', 'escenarios.js'].filter((f) => !(f === 'aire-anual-datos.js' && B.aireAnualDatos))
      .reduce((p, f) => p.then(() => bajarScript(f)), Promise.resolve()))
    .then(() => trasCarga(() => B.escenarios.iniciar(mapa)))
    .catch((e) => { bajandoEsc = null; const n = document.getElementById('escenarios-cuerpo'); if (n) n.textContent = 'No se pudo bajar esta herramienta. Revisa la conexión e intenta de nuevo.'; throw e; }));
  window.addEventListener('bogotwin:pestana', (ev) => { if (ev.detail && ev.detail.p === 'probar') bajarEscenarios().catch(() => {}); });
  if ((B.panelUi && B.panelUi.estado && B.panelUi.estado.pestana === 'probar') || new URLSearchParams(location.search).has('esc')) bajarEscenarios().catch(() => {});

  // Ventana con los datos de lo que se toca.
  const consultables = ['lluvia', 'metro-estaciones', 'troncal', 'paraderos', 'construcciones', 'pisos-sector', 'partes-osm-3d', 'construcciones-3d', 'construcciones-lejos-3d', 'sectores-3d'];
  const SOLIDAS = ['partes-osm-3d', 'construcciones-3d', 'construcciones-lejos-3d', 'sectores-3d'];
  mapa.on('idle', () => B.toque3d.preparar(mapa, SOLIDAS));   // para la manito al pasar el cursor
  function ventana(lngLat, filas, metaArgs, extra) {
    const caja = B.el('div');
    for (const [k, v] of filas) caja.append(B.el('div', null, B.el('b', { texto: k + ': ' }), B.valorFicha(v)));
    if (metaArgs) caja.append(B.meta(metaArgs));
    if (extra) caja.append(extra);
    new maplibregl.Popup({ maxWidth: '270px' }).setLngLat(lngLat).setDOMContent(caja).addTo(mapa);
  }
  // Ventana de un hito 3D: cada alto con su marca (de fuente o supuesto) y la ventana debajo o
  // encima de la silueta, nunca sobre ella; si no cabe, el mapa se corre lo que falte.
  // Correr el mapa de lado movía la cámara hacia adelante (con la vista casi horizontal, mucho). El
  // margen del mapa solo desliza la imagen; al cerrar la ventana vuelve a su sitio.
  function ventanaHito(e, hito) {
    const caja = B.el('div', { clase: 'ficha-hito' });
    for (const [k, v, tipo] of hito.filas) {
      if (v == null || v === '') continue;
      const fila = B.el('div', null, B.el('b', { texto: k + ': ' }), B.valorFicha(v));
      if (tipo) fila.append(' ', B.marca(tipo));
      caja.append(fila);
    }
    caja.append(B.meta(hito.meta));
    if (hito.procedencia) {
      const a = B.enlace(hito.procedencia, 'Cómo se hizo este modelo');
      a.classList.add('enlace-ficha');
      caja.append(a);
    }
    const pop = new maplibregl.Popup({ maxWidth: '270px', anchor: 'top' }).setLngLat(e.lngLat).setDOMContent(caja).addTo(mapa);
    const lienzo = mapa.getCanvas(), W = lienzo.clientWidth, H = lienzo.clientHeight;
    const tapa = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--alto-panel')) || 0;
    const marco = pop.getElement().getBoundingClientRect(), tam = marco.height + 12, panelR = document.getElementById('panel');
    const barra = document.getElementById('entrada'), techo = barra ? barra.getBoundingClientRect().bottom : 0;
    // Otra ventana puede tener ya corrida la imagen: se vuelve primero a su sitio.
    const centroY = (p) => ((p.top || 0) - (p.bottom || 0)) / 2, antes = mapa.getPadding();
    const base = corrida ? corrida.margen : { top: 0, bottom: 0, left: 0, right: 0, ...antes }, ya = centroY(antes) - centroY(base);
    if (corrida) { corrida = null; mapa.setPadding(base); }
    const l = B.hitos3d.lugarVentana(hito.silueta.map(([x, y]) => [x, y - ya]), W, Math.max(tam, H - tapa), tam, undefined, techo, marco.width + 12, panelR ? panelR.getBoundingClientRect().right : 0);
    if (!l) return;
    if (l.correr) {
      const lado = l.correr < 0 ? 'top' : 'bottom', esta = corrida = { pop, margen: base };
      mapa.setPadding({ ...base, [lado]: base[lado] + 2 * Math.abs(l.correr) });
      pop.on('close', () => { if (corrida === esta) { corrida = null; mapa.setPadding(base); } });
    }
    pop.options.anchor = l.anchor;
    pop.setLngLat(mapa.unproject([l.x, l.y]));
  }
  mapa.on('click', (e) => {
    if (B.edificioNuevo && B.edificioNuevo.tomaClic(e)) return;
    if (B.escenarios && B.escenarios.tomaClic(e)) return;
    if (B.bicis && B.bicis.tocar(e)) return;
    if (B.aireAnual && B.aireAnual.tocarPunto(e)) return;
    if (B.canales && B.canales.tocar(e)) return;
    if (B.frecuencia && B.frecuencia.tocar(e)) return;
    if (B.busesVivo && B.busesVivo.tocar(e)) return;
    // Un hito 3D no sale en queryRenderedFeatures (es una capa propia): se mira su silueta.
    const hito = B.hitosCapa && B.hitosCapa() && B.hitosCapa().tocar(e);
    // Con la ficha de los 50 abierta, tocar otro de ellos cambia la ficha y la cámara se queda quieta.
    if (hito && B.hitosLista && B.hitosLista.vista() === 'ficha' && B.hitosLista.tiene(hito.hito.id)) { B.hitosLista.ir(hito.hito.id, { quieto: true }); return; }
    if (hito) { ventanaHito(e, hito); return; }
    // Primero los puntos y zonas (con 6 px de margen) y luego el edificio que se ve bajo el dedo
    // (toque-3d.js: MapLibre no cuenta el relieve y respondía por una casa de atrás).
    const planas = consultables.filter(id => !SOLIDAS.includes(id) && mapa.getLayer(id) && mapa.getLayoutProperty(id, 'visibility') !== 'none');
    const caja = [[e.point.x - 6, e.point.y - 6], [e.point.x + 6, e.point.y + 6]];
    // De cerca la ciudad lejana solo asoma al fondo: el toque responde con la cercana.
    const solidas = mapa.getZoom() >= 14 ? SOLIDAS.filter((id) => id !== 'construcciones-lejos-3d') : SOLIDAS;
    const f = (planas.length ? mapa.queryRenderedFeatures(caja, { layers: planas })[0] : null) || B.toque3d.buscar(mapa, e.point, solidas, 6);
    // Sin nada más bajo el dedo, la franja de PM2,5 si la capa está prendida.
    if (!f) { if (B.aireAnual) B.aireAnual.tocarFranja(e); return; }
    const p = f.properties;
    const id = ({ 'construcciones-3d': 'construcciones', 'construcciones-lejos-3d': 'construcciones', 'sectores-3d': 'pisos-sector' })[f.layer.id] || f.layer.id;
    const ll = f.geometry.type === 'Point' ? f.geometry.coordinates : e.lngLat;
    if (id === 'partes-osm-3d') {
      // Edificio de OSM: cada fila con su marca (de fuente, inferido o supuesto).
      const caja = B.el('div');
      for (const [k, v, tipo] of B.partesOsm.filas(p)) {
        const fila = B.el('div', null, B.el('b', { texto: k + ': ' }), String(v));
        if (tipo) fila.append(' ', B.marca(tipo));
        caja.append(fila);
      }
      caja.append(B.meta({ tipo: 'de_fuente', fuente: 'OpenStreetMap, ODbL', licencia: B.partesOsm.ODBL }));
      new maplibregl.Popup({ maxWidth: '270px' }).setLngLat(ll).setDOMContent(caja).addTo(mapa);
    } else if (id === 'construcciones') {
      // Paso 12: con las sombras prendidas, cuánto mide la sombra a la hora elegida.
      const fila = B.solBarra && B.solBarra.filaPopup(p.pisos);
      let extra = null;
      if (fila) {
        const i = fila.indexOf(': ');
        extra = B.el('div', { clase: 'fila-sombra' }, B.el('b', { texto: fila.slice(0, i + 2) }), fila.slice(i + 2) + ' ', B.marca('inferido'));
      }
      // Lejos (teselas 14 y 15) la huella es la unión de las construcciones de la manzana con
      // los mismos pisos y no trae sótanos: se dice, en vez de un «sin dato» que confunde.
      const lejos = p.sotanos === undefined;
      // Uso y época: Catastro los da por predio; aquí van por lote, así que son inferidos.
      const k = lejos ? null : B.claseFachada(p.clase);
      if (k) {
        const uso = B.el('div', { clase: 'fila-sombra' }, B.el('b', { texto: 'Uso del lote: ' }), B.CLASE_USO[k.uso] + (k.local && k.uso !== 4 ? ', con comercio' : '') + '. ',
          B.el('b', { texto: 'Construcción: ' }), B.CLASE_EPOCA[k.epoca] + ' ', B.marca('inferido'));
        extra = extra ? B.el('div', null, uso, extra) : uso;
      }
      // Lo que decía la capa de construcciones (pisos-corregidos.js). pisos_const: manda la tabla de
      // predios. pisos_caja: los pisos estaban en la caja de al lado, inferido de la foto de 2025.
      const deDonde = p.pisos_const ? `tabla de predios de Catastro; su mapa de construcciones dice ${p.pisos_const}`
        : p.pisos_caja ? `Catastro, con los pisos corridos una caja al occidente según la foto de 2025; su mapa aquí dice ${p.pisos_caja}` : null;
      ventana(ll, [['Pisos', p.pisos], ...(deDonde ? [['De dónde sale', deDonde]] : []), lejos ? ['Huella', 'unida por manzana (vista lejana); acércate para ver cada construcción'] : ['Sótanos', p.sotanos], ['Altura en metros', 'no la publica Catastro'] ].concat(f.layer.id.endsWith('-3d') ? [['Alto dibujado', `${3 * Math.max(1, Number(p.pisos) || 1)} m (3 m por piso, supuesto)`]] : []),
        { tipo: p.pisos_caja ? 'inferido' : 'de_fuente', fuente: p.pisos_caja ? 'UAECD, Catastro Bogotá; foto: SDP e IDECA' : 'UAECD, Catastro Bogotá', licencia: { nombre: 'CC BY 4.0', url: 'https://creativecommons.org/licenses/by/4.0/deed.es' } }, extra);
    } else if (id === 'pisos-sector') {
      ventana(ll, [['Sector', B.nombrePropio(String(p.nombre || ''))], ['Pisos promedio', p.pisos_prom], ['Pisos máximo', p.pisos_max], ['Construcciones', p.construcciones]],
        { tipo: 'inferido', fuente: 'promedio ponderado por área, calculado aquí con datos de UAECD, Catastro Bogotá', licencia: { nombre: 'CC BY 4.0', url: 'https://creativecommons.org/licenses/by/4.0/deed.es' } });
    } else if (id === 'troncal') {
      // Sin estaciones.js (no debería pasar), la ficha simple de siempre.
      if (!B.estaciones) {
        ventana(ll, [['Estación de TransMilenio', p.nombre]], { tipo: 'de_fuente', fuente: 'TransMilenio S.A.', licencia: { nombre: 'CC BY 4.0', url: 'https://creativecommons.org/licenses/by/4.0/deed.es' } });
        return;
      }
      const pop = new maplibregl.Popup({ maxWidth: '270px' }).setLngLat(ll);
      pop.setDOMContent(B.estaciones.ventana(p, ll, () => {
        // «Ver buses por hora» prende la capa de frecuencia como si se tocara su casilla.
        const c = document.getElementById('ver-frecuencia');
        pop.remove();
        if (c && !c.checked) { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); }
      })).addTo(mapa);
    } else if (id === 'metro-estaciones') {
      // Nombre de presentación; el de la fuente queda a la vista si cambia, como en TransMilenio.
      const nombreM = B.estaciones ? B.estaciones.nombreMetro(p.nombre) : p.nombre;
      ventana(ll, [['Metro línea 1', nombreM], ['Estado', p.estado]].concat(nombreM !== p.nombre ? [['En la fuente', p.nombre]] : []), { tipo: 'de_fuente', fuente: 'Empresa Metro de Bogotá vía IDECA', licencia: { nombre: 'CC BY 4.0', url: 'https://creativecommons.org/licenses/by/4.0/deed.es' } });
    } else if (id === 'paraderos') {
      ventana(ll, [['Paradero', p.nombre], ['Código', p.codigo]], { tipo: 'de_fuente', fuente: 'GTFS del 13 oct 2026', licencia: { nombre: 'CC BY‑SA 4.0', url: 'https://creativecommons.org/licenses/by-sa/4.0/deed.es' } });
    } else if (id === 'lluvia') {
      const con = p.con_dato === true || p.con_dato === 'true';
      ventana(ll, [['Pluviómetro', p.nombre], ['Localidad', B.nombrePropio(String(p.localidad || ''))], ['Lluvia de hoy', con ? B.num(Number(p.mm)) + ' mm' : 'sin dato hoy']],
        { tipo: 'medido', hora: p.hora, viejoMin: 30, fuente: `${B.FUENTE_SAB}. Crudo sin validar. ${B.AVISO_SAB}`, licencia: { nombre: 'CC BY‑NC 4.0', url: 'https://creativecommons.org/licenses/by-nc/4.0/deed.es' } });
    }
  });
  for (const id of consultables) {
    mapa.on('mouseenter', id, () => { mapa.getCanvas().style.cursor = 'pointer'; });
    mapa.on('mouseleave', id, () => { mapa.getCanvas().style.cursor = ''; });
  }

  // Buscador de sitios, calles y esquinas (lugares.js). El código y los índices (unos 320 KB
  // comprimidos) bajan solo cuando alguien empieza a buscar.
  const entrada = document.getElementById('buscar');
  const lista = document.getElementById('resultados');
  let bajandoLugares = null;
  B.cargarLugares = () => bajandoLugares || (bajandoLugares = (B.lugares ? Promise.resolve() : bajarScript('lugares.js'))
    .then(() => B.lugares.cargar()).catch((e) => { bajandoLugares = null; throw e; }));
  entrada.addEventListener('focus', () => { B.cargarLugares().catch(() => {}); }, { once: true });
  let ultimo = '';
  const elegir = (o) => {
    B.lugares.ir(o);
    lista.replaceChildren();
    entrada.value = o.nombre;
    if (movil.matches) { entrada.blur(); plegar(true); }
  };
  entrada.addEventListener('input', async () => {
    const q = entrada.value.trim();
    ultimo = q;
    if (q.length < 2) { lista.replaceChildren(); return; }
    let indice;
    try { indice = await B.cargarLugares(); } catch { lista.replaceChildren(B.el('li', { clase: 'vacio', texto: 'No se pudo cargar el buscador. Intenta de nuevo.' })); return; }
    if (q !== ultimo) return;
    const hallados = indice.buscar(q);
    if (!hallados.length) { lista.replaceChildren(B.el('li', { clase: 'vacio', texto: 'No encontré ese sitio. Prueba con el barrio o con la esquina, por ejemplo «calle 82 con 11».' })); return; }
    lista.replaceChildren(...hallados.map((o) => {
      const sub = B.el('span', { clase: 'nivel', texto: o.detalle + ' · ' + o.fuente });
      if (o.marca) sub.append(' ', B.marca(o.marca));
      const b = B.el('button', { type: 'button' }, o.nombre, B.el('br'), sub);
      b.addEventListener('click', () => elegir(o));
      return B.el('li', null, b);
    }));
  });
  // Enter lleva al primer resultado.
  entrada.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    const b = lista.querySelector('button');
    if (b) { e.preventDefault(); b.click(); }
  });

  // Los 100 hitos en 3D: la lista (hitos-lista.js y sus datos, unos 10 KB comprimidos) baja al
  // abrirla o con un enlace ?hito=<id>. Si el enlace trae su vista (#…), se respeta.
  const puertas = [document.getElementById('entrada-hitos'), document.getElementById('ir-hitos')];
  let bajandoHitos = null;
  const cargarHitos = () => bajandoHitos || (bajandoHitos = (B.hitosLista ? Promise.resolve() : bajarScript('hitos-lista.js')).catch((e) => { bajandoHitos = null; throw e; }));
  const sinHitos = () => puertas.forEach((b) => { b.textContent = '100 hitos: intentar de nuevo'; });
  B.irAHito = (id, o) => cargarHitos().then(() => B.hitosLista.ir(id, o)).catch(sinHitos);
  for (const b of puertas) {
    if (!conWebGL2) { b.hidden = true; continue; }
    b.hidden = false;
    b.addEventListener('click', () => cargarHitos().then(() => { b.textContent = '100 hitos en 3D'; B.hitosLista.abrir(); }).catch(sinHitos));
  }
  const hito0 = q0.get('hito');
  if (hito0 && conWebGL2) trasCarga(() => B.irAHito(hito0, { inicio: true, quieto: conVista, sinVuelo: true }));
})();
