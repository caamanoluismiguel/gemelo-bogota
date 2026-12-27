'use strict';
// Menú «100 hitos en 3D» (site/hitos-lista.js y site/hitos/visitas.json): datos, orden, dirección y
// encuadre. El recorrido en pantalla se revisa aparte, con un navegador.
const fs = require('fs');
const path = require('path');
const { revisar, cierre } = require('./util');
const leer = (r) => fs.readFileSync(path.join(__dirname, '..', r), 'utf8');
const { seguidos, vecino, direccion, encuadre, topePitch, duracion } = require('../site/hitos-lista.js');
const V = JSON.parse(leer('site/hitos/visitas.json')), cat = JSON.parse(leer('site/hitos/catalogo.json')).hitos;
const L = seguidos(V.zonas), deCat = new Map(cat.map((h) => [h.id, h]));

revisar('son 100, sin repetir, y son los mismos 100 del catálogo', L.length === 100 && new Set(L.map((h) => h.id)).size === 100
  && cat.filter((h) => h.arquitectura).every((h) => L.some((x) => x.id === h.id)));
revisar('ocho zonas, con lo que dice cada una', V.zonas.map((z) => z.hitos.length).join() === '20,15,15,8,2,13,19,8');
revisar('nombre, sitio, alto y contorno, iguales al catálogo', L.every((h) => { const c = deCat.get(h.id); return c && h.nombre === c.nombre && h.lon === c.lon && h.lat === c.lat && h.alto === c.alto && JSON.stringify(h.contorno) === JSON.stringify(c.contorno); }));
revisar('cada alto lleva su marca', L.every((h) => h.altos.every((a) => a.valor && a.tipo)));
revisar('el suelo de cada uno es de Bogotá', L.every((h) => h.suelo > 2530 && h.suelo < 3400));
revisar('el renglón no trae guiones largos ni puntos de adorno', L.every((h) => !/[—·]/.test(h.de || '')));
revisar('«Siguiente» en el último vuelve al primero, y «Anterior» al revés', vecino(L, L.at(-1).id, 1).id === L[0].id && vecino(L, L[0].id, -1).id === L.at(-1).id && vecino(L, 'nada', 1) === null);
revisar('la dirección gana y pierde el hito sin tocar lo demás', direccion('https://x.co/a/?3d=1#17/4/-74', 'bosa', '#16/4/-74/0/60') === '/a/?3d=1&hito=bosa#16/4/-74/0/60'
  && direccion('https://x.co/a/?3d=1&hito=bosa#17/4/-74', null) === '/a/?3d=1#17/4/-74');

// Vuelve a proyectar el volumen con la cámara que salió: tiene que caber en la parte libre.
function caja(h, W, H, v) {
  const R = Math.PI / 180, b = v.bearing * R, t = v.pitch * R, F = H / 2 / Math.tan(18.435 * R), kx = 111319.49 * Math.cos(h.lat * R);
  const D = F * 40075016.686 * Math.cos(h.lat * R) / 512 / 2 ** v.zoom, xs = [], ys = [];
  for (const [e0, n0] of h.contorno) for (const z of [0, h.alto]) {
    const e = e0 + (h.lon - v.center[0]) * kx, n = n0 + (h.lat - v.center[1]) * 111319.49;
    const f = e * Math.sin(b) + n * Math.cos(b), r = e * Math.cos(b) - n * Math.sin(b), k = F / (D + f * Math.sin(t) - z * Math.cos(t));
    xs.push(W / 2 + r * k); ys.push(H / 2 - (f * Math.cos(t) + z * Math.sin(t)) * k);
  }
  return [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
}
for (const [W, H, libre] of [[1200, 800, { x0: 384, x1: 1140, y0: 100, y1: 675 }], [390, 844, { x0: 16, x1: 374, y0: 56, y1: 600 }], [1728, 1050, { x0: 384, x1: 1668, y0: 100, y1: 925 }]]) {
  const mal = L.filter((h) => {
    const { vista } = encuadre(h, W, H, libre), [x0, x1, y0, y1] = caja(h, W, H, vista);
    return !(vista.zoom <= 19 && vista.zoom > 13 && vista.pitch <= topePitch(vista.zoom) && x0 >= libre.x0 - 4 && x1 <= libre.x1 + 4 && y0 >= libre.y0 - 4 && y1 <= libre.y1 + 4);
  }).map((h) => h.id);
  revisar(`a ${W}×${H} los 100 caben en la parte libre${mal.length ? ' (no: ' + mal.join(', ') + ')' : ''}`, !mal.length);
}
const d = (a, b, g) => duracion([L.find((h) => h.id === a).lon, L.find((h) => h.id === a).lat], g, { center: [L.find((h) => h.id === b).lon, L.find((h) => h.id === b).lat], bearing: 10 });
revisar('el vuelo dura entre 1,6 y 6 segundos y no gira de golpe', d('san-ignacio', 'teatro-colon', 10) >= 1600 && d('san-ignacio', 'eldorado', 10) <= 6000 && d('egipto', 'egipto', 190) === 2700 && d('egipto', 'egipto', 350) === 1600);
const tomas = L.filter((h) => h.toma), vistas = tomas.flatMap((h) => [h.toma.ancha, h.toma.alta].map((v) => [h, v]));
revisar('los hitos abren en su foto, de día, una para computador y otra para teléfono', tomas.length === L.length && tomas.every((h) => h.toma.hora >= 390 && h.toma.hora <= 1050) && vistas.every(([, v]) => v.zoom > 14 && v.zoom <= 19.81 && v.pitch >= 45 && v.pitch <= 85));
// Desde la cámara, el hito (su centro o una esquina, si es largo) queda delante y dentro del ancho de la foto.
const desvio = (h, v) => Math.min(...[[0, 0], ...h.contorno].map(([x, y]) => angulo(h, v, x, y)));
function angulo(h, v, x, y) { const R = Math.PI / 180, D = 1200 * 40075016.686 * Math.cos(h.lat * R) / 512 / 2 ** v.zoom * Math.sin(v.pitch * R);
  const e = (h.lon - v.centro[0]) * 110900 + x + D * Math.sin(v.bearing * R), n = (h.lat - v.centro[1]) * 111319 + y + D * Math.cos(v.bearing * R);
  return Math.abs(((Math.atan2(e, n) / R - v.bearing) % 360 + 540) % 360 - 180);
}
const fuera = vistas.filter(([h, v]) => desvio(h, v) > 24).map(([h]) => h.id);
revisar(`cada foto tiene a su hito en el cuadro${fuera.length ? ' (no: ' + fuera.join(', ') + ')' : ''}`, !fuera.length);
const mapa = leer('site/mapa.js'), html = leer('site/index.html');
revisar('las dos puertas dicen lo mismo', html.split('>100 hitos en 3D<').length === 3 && /id="entrada-hitos"/.test(html) && /id="ir-hitos"/.test(html));
revisar('la lista no baja con la página: solo al abrirla o con el enlace', !/hitos-lista\.js/.test(html) && /bajarScript\('hitos-lista\.js'\)/.test(mapa));
revisar('el tope de inclinación es la misma cuenta de mapa.js', /z <= 17\.5 \? 85 : z >= 18 \? 72 : 85 - \(z - 17\.5\) \* 26/.test(mapa) && topePitch(18.5) === 72 && topePitch(17) === 85);
cierre('Hitos, lista');
