'use strict';
// Buscador de sitios, calles y esquinas (site/lugares.js y site/datos/calles.json).
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { revisar, cierre } = require('./util');
const L = require('../site/lugares.js');
const P = require('../site/preguntar-logica.js');
const leer = (r) => fs.readFileSync(path.join(__dirname, '..', r), 'utf8');
const json = (r) => JSON.parse(leer(r));

// 1. Leer lo que la persona escribe.
const dir = (t) => { const d = L.leerDireccion(t); return d ? d.via.clave + (d.cruce ? ' × ' + d.cruce.clave : '') + (d.placa != null ? ' #' + d.placa : '') : null; };
const CASOS = [
  ['Calle 82', 'calle 82'], ['cll 82', 'calle 82'], ['CL. 82', 'calle 82'], ['Av. Calle 72', 'calle 72'], ['AK 7', 'carrera 7'], ['cra 7', 'carrera 7'], ['Kr 7', 'carrera 7'],
  ['calle 72 con carrera 7', 'calle 72 × carrera 7'], ['la 72 con séptima', 'calle 72 × carrera 7'], ['72 con 7', 'calle 72 × carrera 7'], ['calle 72 y 7', 'calle 72 × carrera 7'],
  ['Carrera 11 # 82-71', 'carrera 11 × calle 82 #71'], ['Carrera 11 No. 82 - 71', 'carrera 11 × calle 82 #71'], ['cra 11 82-71', 'carrera 11 × calle 82 #71'],
  ['Calle 26 Sur # 10-20', 'calle 26 sur × carrera 10 #20'], ['Carrera 1 # 18A-12', 'carrera 1 × calle 18a #12'], ['Dg 61c # 26-36', 'diagonal 61c × carrera 26 #36'],
  ['Calle 8 Bis B', 'calle 8 bis b'], ['transv 78 L', 'transversal 78l'], ['Avenida Caracas con calle 45', 'carrera 14 × calle 45'], ['autopista norte con 100', 'carrera 45 × calle 100'],
  ['calle 1000', null], ['Plaza de Bolívar', null], ['20 de julio', null], ['parque de la 93', null], ['¿Va a llover hoy?', null], ['', null]
];
for (const [t, q] of CASOS) revisar(`«${t}» se lee como ${q || 'texto'}`, dir(t) === q, String(dir(t)));
revisar('«Avenida Calle 72» y «Calle 72» son la misma vía', L.claveVia('Avenida Calle 72') === 'calle 72' && L.claveVia('Calle 72') === 'calle 72');
revisar('«Avenida Jiménez» no es numerada', L.claveVia('Avenida Jiménez') === null);

// 2. Cruces.
const via = (...trazos) => ({ trazos });
const g = 0.001;
const c1 = L.cruces(via([[-74.1, 4.6], [-74.1 + g, 4.6]]), via([[-74.1 + g / 2, 4.6 - g], [-74.1 + g / 2, 4.6 + g]]));
revisar('dos vías que se cortan dan un punto', c1.length === 1 && Math.abs(c1[0].x + 74.1 - g / 2) < 1e-9 && Math.abs(c1[0].y - 4.6) < 1e-9);
revisar('una vía que casi llega (menos de 60 m) también cuenta', L.cruces(via([[-74.1, 4.6], [-74.1 + g, 4.6]]), via([[-74.1, 4.6 + 0.0004], [-74.1, 4.61]])).length === 1);
revisar('dos vías lejanas no se cruzan', L.cruces(via([[-74.1, 4.6], [-74.1 + g, 4.6]]), via([[-74.1, 4.62], [-74.1, 4.63]])).length === 0);
revisar('las dos calzadas de una avenida son una sola esquina', L.cruces(via([[-74.1, 4.6], [-74.09, 4.6]]), via([[-74.095, 4.59], [-74.095, 4.61]], [[-74.0952, 4.59], [-74.0952, 4.61]])).length === 1);

// 3. Con los datos publicados.
const caja = {};
vm.runInNewContext(leer('site/comun.js'), { window: caja, setInterval: () => 0, document: { querySelectorAll: () => [] }, Intl, Date, Math, Number, String, Object });
const calles = json('site/datos/calles.json');
const X = L.crear({ limites: json('site/datos/buscador.json').filas, calles, hitos: json('site/hitos/catalogo.json').hitos,
  estaciones: json('site/datos/transporte/troncales.geojson').features.map((f) => ({ nombre: f.properties.nombre, tipo: 'Estación de TransMilenio', fuente: 'TransMilenio S.A.', lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] })), propio: caja.Bogotwin.nombrePropio });
const metros = (a, b) => Math.hypot((a[0] - b[0]) * 110950, (a[1] - b[1]) * 110574);
const medio = (o) => o.centro || [(o.bbox[0] + o.bbox[2]) / 2, (o.bbox[1] + o.bbox[3]) / 2];
const primero = (q) => X.buscar(q)[0] || { nombre: 'nada' };
revisar('calles.json declara ODbL y su fuente', calles.licencia.nombre === 'ODbL 1.0' && /OpenStreetMap/.test(calles.fuente));
revisar('calles.json trae miles de vías y no lleva CC BY', calles.calles.length > 6000 && !/CC BY/.test(leer('site/datos/calles.json')));
// La plaza está entre la Catedral y el Capitolio, dos hitos con su propia ubicación.
const cat = json('site/hitos/catalogo.json').hitos, h = (id) => { const x = cat.find((y) => y.id === id); return [x.lon, x.lat]; };
const plaza = primero('Plaza de Bolívar');
revisar('«Plaza de Bolívar» queda a menos de 150 m de la Catedral y del Capitolio', plaza.nombre === 'Plaza de Bolívar' && metros(medio(plaza), h('catedral-primada')) < 150 && metros(medio(plaza), h('capitolio')) < 150, plaza.centro && plaza.centro.map((v) => v.toFixed(4)).join());
revisar('«Calle 82» da la vía, no «Calle 82 Sur»', primero('Calle 82').nombre === 'Calle 82');
revisar('«calle 72 con 7» da una esquina, con su marca', primero('calle 72 con 7').clase === 'esquina' && primero('calle 72 con 7').marca === 'inferido');
revisar('escrita al revés es la misma esquina', metros(medio(primero('calle 72 con 7')), medio(primero('carrera 7 con 72'))) < 40);
const tm = X.buscar('Calle 72 - Areandina')[0];
revisar('la Caracas con 72 queda junto a la estación de la Calle 72', tm && metros(medio(primero('caracas con 72')), medio(tm)) < 250);
revisar('una vía en obra se ubica entre las vecinas y lo dice', /entre la carrera 13 y la 15/.test(primero('caracas con 72').detalle) && P.responderSitio(primero('caracas con 72')).notas[0].includes('entre la carrera 13 y la 15'));
revisar('un cruce que no existe no se inventa', primero('calle 72 con carrera 200').clase === 'calle');
revisar('una vía con nombre también cruza («Av. Jiménez con carrera 7»)', primero('Av. Jiménez con carrera 7').clase === 'esquina');
revisar('siguen los barrios, las UPL y las localidades', primero('chapinero').clase === 'localidad' && X.buscar('restrepo').some((o) => o.clase === 'upl') && X.buscar('marichuela').length > 0);
revisar('un hito y una estación con el mismo nombre salen los dos', X.buscar('museo nacional').some((o) => o.detalle === 'Edificio con modelo propio') && X.buscar('museo nacional').some((o) => o.clase === 'estacion'));
revisar('un sitio que ya tiene modelo sale una vez, y abre su ficha', primero('museo del oro').hito === 'museo-oro' && X.buscar('museo del oro').filter((o) => o.clase === 'conocido').length === 1);
revisar('las estaciones salen con su fuente', X.buscar('museo nacional').some((o) => o.clase === 'estacion' && o.fuente === 'TransMilenio S.A.'));
revisar('todos los sitios ubicados por dirección se hallaron', L.CONOCIDOS.every((c) => X.exacto(c[0]) && X.exacto(c[0]).nombre === c[0]), L.CONOCIDOS.filter((c) => !X.exacto(c[0])).map((c) => c[0]).join());
revisar('nunca más de 8 resultados', ['calle', 'parque', 'san', 'carrera 7'].every((q) => X.buscar(q).length <= 8));
revisar('todo cae en Bogotá', X.buscar('parque').concat(X.buscar('torre')).every((o) => { const m = medio(o); return m[0] > -74.5 && m[0] < -73.95 && m[1] > 3.7 && m[1] < 4.9; }));
revisar('exacto() no toma una pregunta por un sitio', X.exacto('¿Va a llover hoy?') === null && X.exacto('aire en Kennedy') === null && X.exacto('72') === null);
const solo = L.crear({ limites: json('site/datos/buscador.json').filas, propio: (s) => s });
revisar('sin calles.json siguen los barrios', solo.buscar('chapinero').length > 0 && solo.buscar('calle 82 con 11').length === 0);

// Al llegar a una esquina la cámara mira a lo largo de la primera calle.
{
  const este = [[[-74.06, 4.65], [-74.05, 4.65]]], dif = (a, b) => Math.abs(((a - b) % 360 + 540) % 360 - 180);
  revisar('rumbo de una calle de occidente a oriente, en el sentido más parecido al de ahora', dif(L.rumboEn(este, [-74.055, 4.6501], 60, 60), 90) < 0.01 && dif(L.rumboEn(este, [-74.055, 4.6501], 200, 60), 270) < 0.01);
  revisar('sin calle cerca no hay rumbo', L.rumboEn(este, [-74.055, 4.66], 0, 60) === null);
  const por72 = X.rumbo(primero('calle 72 con 7'), 0), por7 = X.rumbo(primero('carrera 7 con 72'), 0);
  revisar('«calle 72 con 7» mira por la 72 y «carrera 7 con 72» por la séptima', Math.min(dif(por72, por7), dif(por72 + 180, por7)) > 60, `${por72.toFixed(0)}° y ${por7.toFixed(0)}°`);
  revisar('un sitio sin calle dicha usa la más cercana', X.rumbo(primero('Museo del Oro'), 0) !== null);
}

// 4. «Pregúntale a Bogotá» y el visor.
revisar('«Torre Colpatria» se busca como sitio y «el edificio más alto» no', P.pareceSitio('Torre Colpatria', P.detectarIntencion('Torre Colpatria').intencion) && !P.pareceSitio('¿Cuál es el edificio más alto?', 'edificio_alto') && !P.pareceSitio('¿Va a llover hoy?', 'lluvia'));
const r = P.responderSitio(primero('calle 72 con 7'));
revisar('la respuesta de una esquina va marcada como inferida y con su fuente', r.bloques[0].some((b) => b.m === 'inferido') && r.procedencia[0].licencia.nombre === 'ODbL 1.0' && r.notas.length === 1);
const M = leer('site/mapa.js');
revisar('el índice baja solo al buscar', M.includes("bajarScript('lugares.js')") && !leer('site/index.html').includes('lugares.js') && !leer('site/index.html').includes('calles.json'));
revisar('lo que se escribe no sale a la red', !/fetch\([^)]*(texto|entrada|q\b)/.test(leer('site/lugares.js')));
cierre('Buscador de sitios');
