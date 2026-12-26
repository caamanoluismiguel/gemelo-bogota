'use strict';
// Entrada (site/entrada.js): lugares, enlace para compartir y modo foto. Corre el archivo en una
// caja con un DOM mínimo; lo que se ve en pantalla se revisa aparte.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { revisar, cierre } = require('./util');
const leer = (r) => fs.readFileSync(path.join(__dirname, '..', r), 'utf8');
const codigo = leer('site/entrada.js');

function nodo() {
  const n = { oyentes: {}, hijos: [], hidden: true, clases: new Set(), addEventListener(t, f) { n.oyentes[t] = f; }, append(...h) { n.hijos.push(...h); }, focus() {}, click() { n.oyentes.click && n.oyentes.click(); },
    dispatchEvent(e) { n.oyentes[e.type] && n.oyentes[e.type](e); }, classList: { toggle: (c, si) => (si ? n.clases.add(c) : n.clases.delete(c)), contains: (c) => n.clases.has(c) } };
  return n;
}
function abrir({ es3d = true, movil = false, conMapa = true } = {}) {
  const ids = {}, vuelos = [], ventana = { oyentes: {} };
  const $ = (id) => ids[id] || (ids[id] = nodo());
  const mapa = { flyTo: (o) => vuelos.push(o) };
  const caja = { URL, setTimeout: () => 0, clearTimeout() {}, Event: function (t) { this.type = t; }, CustomEvent: function (t) { this.type = t; }, navigator: {}, console,
    location: { href: 'https://x.co/?3d=1&p=ciudad&q=hola&sombras=1#17/4.6/-74/15/79' }, document: { getElementById: $, body: nodo(), querySelector: () => null },
    addEventListener: (t, f) => { ventana.oyentes[t] = f; } };
  caja.window = { Bogotwin: { el: (t, p) => Object.assign(nodo(), { textContent: p && p.texto }), mapaApi: conMapa ? { mapa, es3d: () => es3d, movil: { matches: movil } } : undefined }, dispatchEvent() {} };
  vm.runInNewContext(codigo, caja);
  return { B: caja.window.Bogotwin, ids, vuelos, ventana, cuerpo: caja.document.body };
}
const a = abrir();
const L = a.B.entrada.LUGARES;
revisar('son cinco lugares con su botón', L.length === 5 && a.ids['entrada-lugares'].hijos.length === 5);
revisar('todos caen en Bogotá y a la altura de la ciudad', L.every((l) => l.centro[0] > -74.25 && l.centro[0] < -74.0 && l.centro[1] > 4.45 && l.centro[1] < 4.84 && l.zoom >= 15 && l.zoom <= 18 && l.pitch <= 80));
a.ids['entrada-lugares'].hijos[0].click();
revisar('un toque lleva al lugar', a.vuelos.length === 1 && a.vuelos[0].center === L[0].centro);
const m = abrir({ movil: true });
m.ids['entrada-lugares'].hijos[0].click();
revisar('en el teléfono, medio paso más lejos', m.vuelos[0].zoom === L[0].zoom - 0.5);
const p = abrir({ es3d: false });
p.ids['entrada-lugares'].hijos[0].click();
revisar('desde el 2D prende el 3D y vuela después', p.ids['ver-3d'].checked === true && p.vuelos.length === 0);
p.ventana.oyentes['bogotwin:3d']();
revisar('la vista elegida llega después de la del 3D', p.vuelos.length === 1);
revisar('el enlace guarda la vista y la hora, y suelta el panel y la pregunta', a.B.entrada.enlace('https://x.co/?3d=1&p=ciudad&q=hola&sombras=1&sol=2026-12-26T17:00#17/4.6/-74/15/79') === 'https://x.co/?3d=1&sombras=1&sol=2026-12-26T17%3A00#17/4.6/-74/15/79');
a.ids['entrada-foto'].click();
revisar('el modo foto se prende', a.cuerpo.clases.has('modo-foto') && a.ids['foto-barra'].hidden === false);
a.ventana.oyentes.keydown({ key: 'Escape' });
revisar('Esc lo cierra', !a.cuerpo.clases.has('modo-foto') && a.ids['foto-barra'].hidden === true);
const s = abrir({ conMapa: false });
revisar('sin mapa la barra no sale', !s.B.entrada && (!s.ids.entrada || s.ids.entrada.hidden === true));

const css = leer('site/estilo.css'), html = leer('site/index.html');
revisar('el modo foto no esconde el crédito de OpenStreetMap', !/modo-foto[^{]*(attrib|osm-corto|ctrl-bottom)/.test(css));
revisar('la foto guardada lleva las fuentes y dice qué es supuesto', /OpenStreetMap \(ODbL\)/.test(codigo) && /UAECD/.test(codigo) && /Copernicus/.test(codigo) && /supuestas/.test(codigo));
revisar('nada de esto sale a la red', !/fetch\(|XMLHttp|sendBeacon/.test(codigo));
revisar('la barra arranca escondida y el archivo carga después de mapa.js', /id="entrada"[^>]*hidden/.test(html) && html.indexOf('src="entrada.js"') > html.indexOf('src="mapa.js"'));
cierre('Entrada');
