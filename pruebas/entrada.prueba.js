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
function abrir({ es3d = true, movil = false, conMapa = true, ancho = 1440, alto = 800, sol = null } = {}) {
  const ids = {}, vuelos = [], ventana = { oyentes: {} };
  const $ = (id) => ids[id] || (ids[id] = nodo());
  const saltos = [], alLlegar = [], suelto = [], fotos = [];
  // Mapa de mentira: guarda el vuelo; terminar(k) lo lleva hasta el paso k y avisa la llegada.
  const mapa = { flyTo: (o) => vuelos.push(o), jumpTo: (o) => saltos.push(o), stop() {}, getCenterElevation: () => 2550, getContainer: () => ({ clientWidth: ancho, clientHeight: alto }),
    once: (t, f) => { if (t === 'moveend') alLlegar.push(f); }, transformCameraUpdate: null };
  const terminar = (t) => { vuelos[vuelos.length - 1].easing(t); const e = mapa.transformCameraUpdate && mapa.transformCameraUpdate().elevation; alLlegar.splice(0).forEach((f) => f()); return e; };
  const caja = { URL, setTimeout: () => 0, clearTimeout() {}, Event: function (t) { this.type = t; }, CustomEvent: function (t) { this.type = t; }, navigator: {}, console,
    location: { href: 'https://x.co/?3d=1&p=ciudad&q=hola&sombras=1#17/4.6/-74/15/79' }, document: { getElementById: $, body: nodo(), querySelector: () => null },
    addEventListener: (t, f) => { ventana.oyentes[t] = f; } };
  caja.window = { Bogotwin: { el: (t, p) => Object.assign(nodo(), { textContent: p && p.texto }), solBarra: sol || undefined, mapaApi: conMapa ? { mapa, soltarPitch: (si) => suelto.push(si), fijarFoto: (v) => fotos.push(v), es3d: () => es3d, movil: { matches: movil } } : undefined }, dispatchEvent() {} };
  vm.runInNewContext(codigo, caja);
  return { B: caja.window.Bogotwin, fotos, mapa, saltos, suelto, terminar, ids, vuelos, ventana, cuerpo: caja.document.body };
}
const a = abrir();
const L = a.B.entrada.LUGARES;
revisar('son cinco lugares con su botón', L.length === 5 && a.ids['entrada-lugares'].hijos.length === 5);
const V = L.flatMap((l) => [l.ancha, l.alta]);
revisar('todos caen en Bogotá y a la altura de la ciudad', V.every((v) => v.centro[0] > -74.25 && v.centro[0] < -74.0 && v.centro[1] > 4.45 && v.centro[1] < 4.84 && v.zoom >= 16 && v.zoom <= 17.5));
// El horizonte queda (90 − inclinación) grados sobre el centro; el campo de visión es de 36,87°.
const cielo = (v) => 0.5 - Math.tan((90 - v.pitch) * Math.PI / 180) / (2 * Math.tan(18.435 * Math.PI / 180));
revisar('en todos entra el cielo: el horizonte deja arriba de una quinta a dos quintas partes', V.every((v) => cielo(v) > 0.2 && cielo(v) < 0.4));
revisar('todos miran al oriente, donde están los cerros', V.every((v) => v.bearing > 20 && v.bearing < 140));
a.ids['entrada-lugares'].hijos[0].click();
revisar('un toque lleva al lugar', a.vuelos.length === 1 && a.vuelos[0].center === L[0].ancha.centro && a.vuelos[0].zoom === L[0].ancha.zoom);
revisar('mientras vuela, la inclinación queda libre', a.suelto.join() === 'true');
revisar('al llegar, la altura es la del lugar y la vista queda clavada', a.terminar(1) === L[0].ancha.suelo && a.saltos.length === 1 && a.saltos[0].center === L[0].ancha.centro && a.mapa.transformCameraUpdate === null && a.suelto.join() === 'true,false');
a.ids['entrada-lugares'].hijos[1].click();
a.terminar(0.4);
revisar('si alguien frena el vuelo, la cámara se queda donde la dejó', a.saltos.length === 1 && a.mapa.transformCameraUpdate === null);
const m = abrir({ movil: true, ancho: 412, alto: 800 });
m.ids['entrada-lugares'].hijos[0].click();
revisar('en el teléfono parado, el encuadre alto', m.vuelos[0].center.join() === L[0].alta.centro.join());
const g = abrir({ ancho: 2560, alto: 1600 });
revisar('en pantallas altas acerca lo justo para que la foto sea la misma, sin pasar de 17,5', L.every((l) => g.B.entrada.encuadre(l).vista.zoom === Math.min(17.5, l.ancha.zoom + 1)));
const hora = (estado) => { const e = Object.assign({ activo: true }, estado); const x = abrir({ sol: { estado: e, ponerHora: (q) => { e.ahora = false; e.min = q; } } }); return { e, tocar: (n) => { x.ids['entrada-lugares'].hijos[n].click(); x.terminar(1); } }; };
const h1 = hora({ ahora: true, min: 520 });
h1.tocar(0);
revisar('con el sol en «Ahora», la foto pone su hora', h1.e.ahora === false && h1.e.min === L[0].hora);
h1.tocar(1);
revisar('de un lugar a otro, la hora de la foto cambia', h1.e.min === 1020); h1.e.min = 700; h1.tocar(2);
revisar('una hora puesta a mano se respeta', h1.e.min === 700);
// La foto de un hito va más cerca que la de un lugar y puede quedar más baja.
const T = { hora: 975, tope: 20.6, ancha: { centro: [-74.07, 4.6], zoom: 19.5, pitch: 80, bearing: 10, suelo: 2600 }, alta: { centro: [-74.07, 4.6], zoom: 19, pitch: 78, bearing: 20, suelo: 2600 } };
const f = abrir({ alto: 1600 });
f.B.camara.foto(T);
revisar('la foto de un hito se acerca hasta su propio tope y el mapa recibe su inclinación', f.vuelos[0].zoom === 20.5 && f.fotos[0].pitch === 80);
f.ids['entrada-lugares'].hijos[0].click();
revisar('la de un lugar no deja nada fijo', f.fotos[1] === null);
{ const e = { activo: true, ahora: true, min: 520 }; let ahora = 0;
  const x = abrir({ sol: { estado: e, ponerHora: (q) => { e.ahora = false; e.min = q; }, ponerAhora: () => { ahora++; e.ahora = true; } } });
  x.B.camara.foto(T); x.terminar(1);
  revisar('la foto del hito pone su hora', e.min === 975 && x.B.camara.horaDeFoto() === 975);
  x.B.camara.soltarLuz();
  revisar('al cerrar vuelve la hora de verdad', ahora === 1 && x.B.camara.horaDeFoto() === null);
  x.B.camara.foto(T); x.terminar(1); e.min = 700; x.B.camara.soltarLuz();
  revisar('si alguien movió la hora, al cerrar se respeta', ahora === 1); }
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
