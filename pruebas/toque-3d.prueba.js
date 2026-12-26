'use strict';
// El edificio que se toca con el relieve prendido (site/toque-3d.js).
const fs = require('fs');
const path = require('path');
const { revisar, cierre } = require('./util');
const T = require('../site/toque-3d.js');
const leer = (r) => fs.readFileSync(path.join(__dirname, '..', r), 'utf8');

// Cámara de prueba: en (0, -1000) a 2.700 m sobre el mar, mirando al norte (+y), en metros.
// Pantalla: x a la derecha, y hacia arriba, centro en 0, distancia focal 1.000.
// w = y + 1000; x' = 1000 x / w; y' = 1000 (z − 2700) / w; z' = 1 − 1 / w (crece con la distancia).
const m = [1000, 0, 0, 0, 0, 0, 1, 1, 0, 1000, 0, 0, 0, -2700000, 999, 1000];
const P = (x, y, z) => { const q = T.proyectar(m, x, y, z); return { x: q.x, y: q.y }; };
const caja = (x0, y0, x1, y1) => [[{ x: x0, y: y0 }, { x: x1, y: y0 }, { x: x1, y: y1 }, { x: x0, y: y1 }, { x: x0, y: y0 }]];
revisar('la cámara de prueba proyecta bien', Math.abs(P(100, 0, 2700).x - 100) < 1e-9 && Math.abs(P(0, 0, 2600).y + 100) < 1e-9);

const SUELO = 2600;
const torre = caja(-10, 0, 10, 20), casa = caja(-10, 300, 10, 320);
const medio = P(0, 0, SUELO + 40);         // un punto del frente de la torre, a 40 m del piso
revisar('el frente de una torre de 22 pisos se reconoce', T.tocar(m, torre, SUELO, SUELO + 66, medio) !== false);
revisar('sin sumar el relieve no la encuentra (el error de antes)', T.tocar(m, torre, 0, 66, medio) === false);
revisar('la casa de atrás no se cruza con ese punto', T.tocar(m, casa, SUELO, SUELO + 6, medio) === false);
const bajo = P(0, 300, SUELO + 3);
const zc = T.tocar(m, casa, SUELO, SUELO + 6, bajo), zt = T.tocar(m, torre, SUELO, SUELO + 66, bajo);
revisar('donde la torre tapa la casa, la torre está más cerca', zt !== false && zc !== false && zt < zc, `${zt} < ${zc}`);
revisar('por encima del techo no toca', T.tocar(m, torre, SUELO, SUELO + 66, P(0, 0, SUELO + 80)) === false);
revisar('una pieza en el aire no responde por debajo de su base', T.tocar(m, torre, SUELO + 30, SUELO + 66, P(0, 0, SUELO + 10)) === false);
revisar('detrás de la cámara no toca', T.tocar(m, caja(-10, -1100, 10, -1050), SUELO, SUELO + 6, { x: 0, y: 0 }) === false);
// Patio: el techo con un hueco no responde en el hueco (visto desde arriba de una mesa baja).
const patio = caja(-50, 0, 50, 100).concat(caja(-30, 20, 30, 80));
const enPatio = P(0, 79, SUELO + 3);
revisar('mirar dentro de un patio da la pared del fondo, no el techo', T.tocar(m, patio, SUELO, SUELO + 6, enPatio) > T.tocar(m, caja(-50, 0, 50, 100), SUELO, SUELO + 6, enPatio));
revisar('el centro no cuenta dos veces el vértice repetido', T.centro(torre[0]).x === 0 && T.centro(torre[0]).y === 10);

// Con un mapa de mentira: cambia la cuenta una sola vez y vuelve a la de siempre si falta algo.
const capa = (alto) => ({ veces: 0, paint: { get: (k) => ({ evaluate: () => (k.endsWith('height') ? alto : 0) }) }, queryIntersectsFeature() { this.veces++; return 'de siempre'; } });
const L = { a: capa(66) };
const mapa = { style: { _layers: L } };
const original = L.a.queryIntersectsFeature;
revisar('prepara la capa', T.preparar(mapa, ['a', 'no-esta']) === true && L.a.queryIntersectsFeature !== original);
const nueva = L.a.queryIntersectsFeature;
T.preparar(mapa, ['a']);
revisar('no la cambia dos veces', L.a.queryIntersectsFeature === nueva);
// El toque llega como punto del suelo: el rayo por «medio» toca el piso 667 m más allá de la torre.
const k = (2700 - SUELO) / (2700 - (SUELO + 40)), y = -1000 + 1000 * k;
const q = { pixelPosMatrix: m, queryGeometry: [{ x: 0, y }], geometry: torre, feature: {}, featureState: {}, getElevation: () => SUELO };
revisar('desde el punto del suelo de atrás se reconoce la torre', L.a.queryIntersectsFeature(q) !== false && L.a.queryIntersectsFeature(q) !== 'de siempre');
revisar('en 2D (sin relieve) queda la cuenta de MapLibre', L.a.queryIntersectsFeature(Object.assign({}, q, { getElevation: undefined })) === 'de siempre');
revisar('sin las piezas internas no falla', T.preparar({}, ['a']) === false && T.preparar({ style: { _layers: { a: {} } } }, ['a']) === false);

const M = leer('site/mapa.js'), H = leer('site/index.html');
revisar('mapa.js busca el edificio con toque-3d.js', M.includes('B.toque3d.buscar(mapa, e.point, solidas, 6)') && /SOLIDAS\.filter\(\(id\) => id !== 'construcciones-lejos-3d'\)/.test(M));
revisar('index.html lo carga antes de mapa.js', H.indexOf('src="toque-3d.js"') > 0 && H.indexOf('src="toque-3d.js"') < H.indexOf('src="mapa.js"'));
cierre('Tocar un edificio');
