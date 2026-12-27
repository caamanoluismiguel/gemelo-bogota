'use strict';
// Cuánto cielo tapan los vecinos (site/cielo-tapado.js): la cuenta del cielo y el mapa.
const fs = require('fs'), path = require('path');
const { revisar, cierre } = require('./util.js');
const T = require('../site/cielo-tapado.js');
const plano = () => 0, muro = (dx) => (dx > 0 ? 30 : 0);
const calle = (ancho, alto) => (dx) => (Math.abs(dx) > ancho / 2 ? alto : 0);
revisar('en campo abierto se ve todo el cielo', T.cieloVisto(plano, 0) === 1);
revisar('al pie de un muro alto se ve cerca de medio cielo', Math.abs(T.cieloVisto(muro, 0) - 0.5) < 0.08, T.cieloVisto(muro, 0).toFixed(2));
revisar('una calle angosta ve menos cielo que una ancha', T.cieloVisto(calle(8, 18), 0) < T.cieloVisto(calle(30, 18), 0) - 0.15);
revisar('más arriba se ve más cielo', T.cieloVisto(calle(8, 18), 8) > T.cieloVisto(calle(8, 18), 0) && T.cieloVisto(calle(8, 18), 24) === 1);
const o = T.origen(0.3, 0.5, 0, 1e-5), o2 = T.origen(0.3 + 1e-8, 0.5, 0, 1e-5);
revisar('el mapa no se mueve por un paso corto', o[0] === o2[0] && o[1] === o2[1]);
revisar('la cámara queda dentro del mapa', o[0] < 0.3 && o[0] + 1e-5 > 0.3 && o[1] < 0.5 && o[1] + 1e-5 > 0.5);
const src = fs.readFileSync(path.join(__dirname, '..', 'site', 'cielo-tapado.js'), 'utf8');
revisar('dice que es aspecto y qué supone', /Es aspecto/.test(src) && /3 m por piso \(supuesto\)/.test(src));
revisar('no pide cuadros por su cuenta', !/requestAnimationFrame|setInterval/.test(src));
const mapa = fs.readFileSync(path.join(__dirname, '..', 'site', 'mapa.js'), 'utf8');
revisar('se baja con la luz y, si falta, la luz sigue', /\['cielo-tapado\.js'[^\]]*\]\.map\(\(f\) => traerJs\(f\)\.catch\(\(\) => \{\}\)\)/.test(mapa));
const hitos = fs.readFileSync(path.join(__dirname, '..', 'site', 'hitos.js'), 'utf8');
revisar('los hitos entran al mapa de alturas', /modelos\.set\(op\.id, paraAlturas\)/.test(hitos));
const luz = fs.readFileSync(path.join(__dirname, '..', 'site', 'edificios-luz.js'), 'utf8');
revisar('el número de color es la misma cuenta en los dos sombreadores', (src.match(/vec3\(0\.1031, 0\.2371, 0\.3717\)/g) || []).length === 2);
revisar('las culatas no llevan ventanas y dicen que es inferido', /\* \(1\.0 - culata\)/.test(luz) && /culata/.test(fs.readFileSync(path.join(__dirname, '..', 'site', 'index.html'), 'utf8')));
revisar('el agua usa los cuerpos de agua de OSM y deja por fuera los humedales', /\['==', \['get', 'clase'\], 'cuerpo'\]/.test(luz) && /'fill-opacity': 0/.test(luz));
revisar('con cielo cubierto el agua no brilla con el sol', /brillo = sol\.intensidad < 0\.75 \? 0 : 1/.test(luz));
{
  const t = Date.parse('2026-12-26T15:00:00Z'), hace = (m) => new Date(t - m * 60000).toISOString();
  const e = (x) => Object.assign({ lat: 4.6, lon: -74.1, hora_dato: hace(10), acumulado_hoy_mm: 3, ultimo_minuto_mm: 0 }, x);
  const f = (x) => (T.mojadas({ estaciones: [e(x)] }, t)[0] || { f: 0 }).f;
  revisar('mojado: sin lluvia reciente, seco aunque haya acumulado de hoy', f({}) === 0);
  revisar('mojado: llueve en el último minuto', f({ ultimo_minuto_mm: 0.2 }) > 0.7);
  revisar('mojado: llovió entre dos lecturas y se va secando', f({ ultima_lluvia: hace(20), lluvia_tramo_mm: 1 }) > f({ ultima_lluvia: hace(70), lluvia_tramo_mm: 1 }) && f({ ultima_lluvia: hace(95), lluvia_tramo_mm: 5 }) === 0);
  revisar('mojado: con dato viejo, seco', f({ hora_dato: hace(80), ultimo_minuto_mm: 1 }) === 0 && f({ sin_dato_hoy: true, ultimo_minuto_mm: 1 }) === 0);
  revisar('mojado: sin datos del SAB no falla', T.mojadas(null, t).length === 0 && T.mojadas({}, t).length === 0);
}
cierre('Cielo tapado');
