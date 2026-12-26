'use strict';
// Edificios con forma de OpenStreetMap: las partes (building:part) con alto y base que la gente
// de OSM dibujó a mano, como las dos torres del BD Bacatá sobre su plataforma, la punta de la
// Torre Bancolombia o la cúpula del Planetario. Salen de osm-3d-bogota.pmtiles (scripts/osm3d.sh).
//
// Cada pieza trae: alto y base (metros, lo que se dibuja), alto_total (el alto del edificio en
// OSM), pisos y tono (para el mismo color de fachada que Catastro), techo (forma en OSM),
// pieza («cuerpo» o «techo»: el techo inclinado va en cuatro escalones, aproximado), decision
// (por qué se usa el alto de OSM y no el de Catastro) y, si hace falta, aviso. Los valores de
// Catastro no viajan en este archivo (es ODbL y no se mezcla con CC BY): la comparación pieza
// por pieza queda en el reporte de osm3d.py.
//
// El archivo trae en sus metadatos las cajas de Catastro que quedan debajo («ocultas»); se
// esconden con cajas-ocultas.js. Si el archivo no está o no se puede leer, el mapa sigue como
// antes: no se agrega nada y no se esconde nada.
(function (raiz) {
  const CAPA = 'partes-osm-3d';
  const FUENTE = 'osm-3d';
  const CAPA_TESELA = 'partes';
  const ODBL = { nombre: 'ODbL 1.0', url: 'https://opendatacommons.org/licenses/odbl/1-0/' };
  // Bloques de OSM que no se dibujan aunque vengan en el archivo: su alto no cuadra con los pisos
  // de Catastro ni con la foto aérea 2025 (el porqué de cada uno, en mapa-base/FUENTES.md). Vuelven
  // las cajas de Catastro de debajo: cerca y lejos son sus ids en las teselas publicadas, y solo
  // valen para el archivo que esconde «de» cajas. osm3d.py ya los deja por fuera del próximo.
  const DESCARTADAS = {
    osm: ['way/528467446', 'way/463347462', 'way/24368604', 'way/24368605', 'way/74113020', 'way/680409184'],
    de: [4469, 548],
    cerca: [564268, 564269, 564270, 564271, 564272, 564273, 564274, 564275, 564276, 564277, 564282, 564284, 564285, 564286,
      564287, 564288, 564289, 564290, 564291, 564292, 564293, 564294, 564295, 564296, 564297, 564298, 564299, 564300,
      564301, 564302, 564303, 564304, 564480, 564481, 564525, 564552, 564565, 564566, 564567, 564568, 564569, 564570,
      564571, 564572, 564573, 564574, 564575, 564576, 564577, 564599, 564600, 564714, 564825, 564826, 610431, 614521, 614523],
    lejos: [45178, 45179, 45180, 45182, 45183, 45184, 45185, 45186, 45187, 45189, 45190, 45191, 45221, 45242, 45248, 45249,
      45274, 45309, 45310, 50810, 50812, 50813]
  };
  let pm = null, listo = false, pidiendo = null;

  const num = (v) => { const n = Number(v); return Number.isFinite(n) ? n : null; };
  const metros = (v) => { const n = num(v); return n === null ? null : (Math.round(n * 10) / 10).toLocaleString('es-CO') + ' m'; };

  // Filas de la ventana al tocar una pieza: [rótulo, valor, tipo] con tipo «de_fuente», «inferido»
  // o «supuesto» (B.marca). Se separa para poder probarla sin mapa.
  function filas(p) {
    p = p || {};
    const out = [];
    out.push(['Edificio', p.nombre ? String(p.nombre) : 'sin nombre en OSM', null]);
    const total = metros(p.alto_total);
    if (total) {
      if (p.fuente_alto === 'height') out.push(['Alto en OSM', total, 'de_fuente']);
      else out.push(['Alto dibujado', total + ' (pisos de OSM × 3 m' + (p.fuente_alto === 'niveles+techo' ? ' más el techo' : '') + ')', 'supuesto']);
    }
    const base = num(p.base_osm);
    if (base && base > 0) out.push(['Empieza a', metros(base) + ' del piso' + (p.fuente_base === 'min_level' ? ' (pisos de OSM × 3 m)' : ''), p.fuente_base === 'min_level' ? 'supuesto' : 'de_fuente']);
    if (p.techo && p.techo !== 'flat') out.push(['Techo', NOMBRE_TECHO[p.techo] || String(p.techo), p.pieza === 'techo' || p.techo_supuesto ? 'supuesto' : 'de_fuente']);
    const dec = TEXTO_DECISION[p.decision];
    if (dec) out.push(['Por qué este alto', dec, null]);
    if (p.aviso) out.push(['Ojo', String(p.aviso), null]);
    return out;
  }
  const NOMBRE_TECHO = { hipped: 'a cuatro aguas', gabled: 'a dos aguas', skillion: 'a un agua', round: 'redondo',
    pyramidal: 'en pirámide', mansard: 'mansarda', dome: 'cúpula', onion: 'cúpula de bulbo', gambrel: 'holandés',
    'half-hipped': 'a cuatro aguas recortado', cone: 'cono' };
  const TEXTO_DECISION = {
    osm: 'OSM y Catastro dicen casi lo mismo',
    'osm-coherente': 'OSM y Catastro no coinciden; el de OSM cuadra con sus pisos',
    'osm-conjunto': 'es parte de un edificio armado en OSM pieza por pieza',
    'osm-sin-catastro': 'Catastro no tiene construcción aquí'
  };

  // Las cajas por esconder sin las que tapaban los bloques descartados.
  function sinDescartadas(oc) {
    if (oc.cerca.length !== DESCARTADAS.de[0] || oc.lejos.length !== DESCARTADAS.de[1]) return oc;
    const quitar = (lista, fuera) => { const s = new Set(fuera); return lista.filter((id) => !s.has(id)); };
    return { cerca: quitar(oc.cerca, DESCARTADAS.cerca), lejos: quitar(oc.lejos, DESCARTADAS.lejos) };
  }

  // Lo que necesitan las sombras (sombras-capa.js): el archivo abierto, cuando ya se leyó bien, y
  // los id_osm que no se dibujan.
  function paraSombras() { return listo && pm ? { pmtiles: pm, capa: CAPA_TESELA, sin: DESCARTADAS.osm } : null; }

  // op: { pmtiles (la librería), protocolo, href (dirección del archivo), color (expresión),
  //   alto (no se usa: el alto viene en la tesela), antes (capa de arriba), visible() }
  // Devuelve una promesa que se cumple con true si la capa quedó puesta.
  function poner(mapa, op) {
    const B = raiz.Bogotwin;
    if (mapa.getLayer(CAPA)) return Promise.resolve(true);
    if (!pidiendo) {
      pm = B.red.abrir(op.pmtiles, op.protocolo, op.href);
      pidiendo = pm.getMetadata().then((meta) => {
        const ocultas = leerOcultas(meta);
        listo = true;
        return ocultas;
      }).catch((e) => { pidiendo = null; pm = null; throw e; });
    }
    return pidiendo.then((ocultas) => {
      if (mapa.getLayer(CAPA)) return true;
      if (!mapa.getSource(FUENTE)) mapa.addSource(FUENTE, { type: 'vector', url: 'pmtiles://' + op.href, attribution: op.attribution });
      const antes = op.antes && mapa.getLayer(op.antes) ? op.antes : undefined;
      mapa.addLayer({ id: CAPA, type: 'fill-extrusion', source: FUENTE, 'source-layer': CAPA_TESELA, minzoom: 14,
        layout: { visibility: !op.visible || op.visible() ? 'visible' : 'none' },
        paint: { 'fill-extrusion-color': op.color, 'fill-extrusion-height': ['to-number', ['get', 'alto'], 0],
          'fill-extrusion-base': ['to-number', ['get', 'base'], 0], 'fill-extrusion-opacity': 0.95,
          'fill-extrusion-vertical-gradient': false } }, antes);
      const C = B.cajasOcultas;
      if (C) { C.agregar('osm', Object.assign({ osm: DESCARTADAS.osm }, sinDescartadas(ocultas))); C.aplicar(mapa); }
      return true;
    }).catch((e) => { console.warn('Edificios de OSM apagados:', e && e.message || e); return false; });
  }

  // Los ids de Catastro que se esconden, de los metadatos del archivo. Acepta el texto JSON o
  // el objeto; si falta o viene mal, no se esconde nada.
  function leerOcultas(meta) {
    let o = meta && meta.ocultas;
    if (typeof o === 'string') { try { o = JSON.parse(o); } catch (e) { o = null; } }
    const lista = (v) => (Array.isArray(v) ? v.map(Number).filter(Number.isFinite) : []);
    return { cerca: lista(o && o.cerca), lejos: lista(o && o.lejos) };
  }

  const api = { poner, paraSombras, filas, leerOcultas, sinDescartadas, DESCARTADAS, CAPA, FUENTE, ODBL };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (raiz && typeof raiz === 'object' && typeof raiz.document !== 'undefined') {
    raiz.Bogotwin = raiz.Bogotwin || {};
    raiz.Bogotwin.partesOsm = api;
  }
})(typeof window !== 'undefined' ? window : globalThis);
