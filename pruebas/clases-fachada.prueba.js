'use strict';
// Clase de fachada de Catastro: de los códigos de uso al dibujo. node pruebas/clases-fachada.prueba.js
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { revisar, cierre } = require('./util');
const C = require('../mapa-base/scripts/clases-fachada');
const L = require('../site/edificios-luz');
const sitio = (n) => fs.readFileSync(path.join(__dirname, '..', 'site', n), 'utf8');
const ventana = {};
vm.runInNewContext(sitio('comun.js'), { window: ventana, setInterval: () => 0, document: { querySelectorAll: () => [] }, Intl, Date, Math, Number, String, Object });
const B = ventana.Bogotwin;

// Del código a la clase.
const k = (...a) => B.claseFachada(C.clase(...a));
revisar('casa de 1985 sin local', JSON.stringify(k(1, 0, 0, 1985)) === '{"uso":1,"epoca":2,"local":false}');
revisar('casa con comercio en el lote lleva local', k(1, 4, 12, 1960).local && !k(1, 4, 3, 1960).local);
revisar('apartamentos con mucho parqueadero: manda la vivienda', k(49, 38, 40, 2010).uso === 2);
revisar('corredor comercial: comercio con local', k(4, 0, 0, 1970).uso === 4 && k(4, 0, 0, 1970).local);
revisar('centro comercial: comercio sin local a la calle', k(42, 0, 0, 1993).uso === 4 && !k(42, 0, 0, 1993).local);
revisar('las épocas cortan en 1951, 1980 y 2000', [1950, 1951, 1979, 1980, 1999, 2000].map(C.epocaDe).join() === '0,1,1,2,2,3');
revisar('los muros de adobe o tapia van con lo más viejo', k(1, 0, 0, 1998, 122).epoca === 0 && k(1, 0, 0, 1998, 125).epoca === 2);
revisar('sin uso, sin año o con código desconocido no hay clase', [C.clase(0, 0, 0, 1990), C.clase(1, 0, 0, 0), C.clase(499, 0, 0, 1990)].every((c) => c === 0));
revisar('los nombres de uso del visor van en el orden del script', B.CLASE_USO.length === C.NUMERO.length && ['casa', 'apartamentos', 'oficinas', 'comercio', 'bodega', '', 'hotel'].every((n, i) => B.CLASE_USO[i + 1].startsWith(n)) && B.CLASE_EPOCA.length === C.EPOCAS.length + 1);
const vistos = Object.values(C.GRUPOS).flat();
revisar('ningún código de uso está en dos grupos', new Set(vistos).size === vistos.length);

// De la clase al dibujo.
const tipos = (clase, torre) => { const n = {}; for (let s = 0; s < 997; s++) { const t = L.TIPOS_FACHADA[L.fachada(s, torre, torre ? 60 : 9, clase).tipo]; n[t] = (n[t] || 0) + 1; } return n; };
revisar('las bodegas salen ciegas y nunca con balcones', Object.keys(tipos(5 + 16, false)).join() === 'ciega');
revisar('las casas de antes de 1950 salen antiguas', Object.keys(tipos(1, false)).join() === 'antigua');
revisar('las torres de apartamentos no salen con muro cortina', !tipos(2 + 24, true).cortina && tipos(2 + 24, true).balcones > 600);
revisar('las torres de oficinas recientes, sobre todo muro cortina', tipos(3 + 24, true).cortina > 600);
revisar('el local sale solo donde Catastro lo registra', [0, 100, 500].every((s) => L.fachada(s, false, 9, 1 + 16 + 32).tienda && !L.fachada(s, false, 9, 1 + 16).tienda));
revisar('sin clase, el reparto de siempre', [0, 7, 300, 996].every((s) => JSON.stringify(L.fachada(s, false, 9, 0)) === JSON.stringify(L.fachada(s, false, 9))));
let mal = 0;
for (let c = 0; c < 64; c++) for (let p = 1; p < 40; p += 3) for (let t = 0; t < 16; t++) if (!B.PALETA_FACHADA.includes(B.colorFachada(p, t, c))) mal++;
revisar('todos los colores por clase están en la paleta del sombreador', mal === 0);
revisar('la clase viaja en la base, en negativo, y el sombreador la lee', /'fill-extrusion-base': \['\*', \['to-number', \['get', 'clase'\], 0\], -0\.01\]/.test(sitio('mapa.js')) && /a_base < 0\.0 \? floor\(-a_base \* 100\.0 \+ 0\.5\)/.test(sitio('edificios-luz.js')));
revisar('la ficha marca uso y época como inferidos', /Uso del lote: [\s\S]{0,260}B\.marca\('inferido'\)/.test(sitio('mapa.js')));

// Geometría del script.
revisar('un punto en el patio no está dentro', C.dentro([[0, 0, 10, 0, 10, 10, 0, 10], [3, 3, 3, 7, 7, 7, 7, 3]], 1, 5) && !C.dentro([[0, 0, 10, 0, 10, 10, 0, 10], [3, 3, 3, 7, 7, 7, 7, 3]], 5, 5));
// El archivo publicado: huella del ancla, tamaño y reparto.
{
  const raiz = path.join(__dirname, '..');
  const info = JSON.parse(fs.readFileSync(path.join(raiz, 'mapa-base', 'teselas-publicadas.json'), 'utf8')).archivos['catastro-pisos-bogota.pmtiles'];
  const ruta = path.join(raiz, info.clases.archivo), bytes = fs.readFileSync(ruta);
  revisar('la huella de las clases es la del ancla', require('crypto').createHash('sha256').update(bytes).digest('hex') === info.clases.sha256);
  const { cerca, lejos } = C.leerClases(ruta);
  const con = cerca.filter(Boolean).length;
  revisar('más de 2,4 millones de construcciones con clase', con > 2.4e6 && con < 2.45e6, String(con));
  revisar('todas las clases son válidas', cerca.every((c) => c === 0 || B.claseFachada(c)) && lejos.every((c) => c === 0 || B.claseFachada(c)));
  const S = require('../mapa-base/sellar-sw');
  const h = S.mapaTeselas({ archivos: { a: { sha256: info.sha256 }, b: info } });
  revisar('al cambiar las clases, el visitante baja la tesela nueva', h.a !== h.b && /^[0-9a-f]{12}$/.test(h.b));
}
cierre('Clases de fachada');
