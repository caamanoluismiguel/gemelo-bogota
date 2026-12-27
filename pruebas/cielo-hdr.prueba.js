'use strict';
// El cielo calculado (site/cielo-hdr.js), el acabado (acabado.js), los materiales y las partículas.
const fs = require('fs'), path = require('path');
const { revisar, cierre } = require('./util.js');
const SITE = path.join(__dirname, '..', 'site'), leer = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
const C = require('../site/cielo-hdr.js'), A = require('../site/acabado.js'), P = require('../site/particulas.js'), M = require('../site/materiales.js');
const ver = (alt, az, D) => { const h = C.hora(alt, az, 0.2); return C.radiancia(D, h.S, h.mie).map((v) => C.curva(v * h.exposicion)); };
{
  const cenit = ver(55, 180, [0, 0, 1]), oeste = ver(1, 246, [-0.914, 0.405, 0.03]), este = ver(1, 246, [0.914, -0.405, 0.03]);
  revisar('al mediodía el cielo de arriba es azul', cenit[2] > cenit[1] && cenit[1] > cenit[0] && cenit[2] > 0.4, cenit.map((v) => v.toFixed(2)).join());
  revisar('al atardecer, el lado del sol es cálido y más claro que el contrario', oeste[0] > oeste[2] + 0.2 && oeste[0] > este[0]);
  const claro = (a) => ver(a, 246, [0, 0, 1])[2];
  revisar('la penumbra se oscurece sin saltos', [10, 5, 0, -3, -6, -9, -12].every((a, i, v) => !i || claro(a) <= claro(v[i - 1]) + 1e-6) && claro(-12) < 0.05);
  revisar('de noche no hay sol directo', C.hora(-15, 250, 0).sol.every((v) => v === 0));
}
revisar('la cantidad de nubes sale del aeropuerto solo en «Ahora»', C.cobertura('cubierto', true) === 1 && C.cobertura('cubierto', false) === C.COBERTURA.sinDato && C.cobertura(undefined, true) === C.COBERTURA.sinDato);
{
  // Luna llena del 24 de diciembre de 2026, 01:28 UT: a medianoche está alta y al norte de Bogotá.
  const l = C.luna(Date.UTC(2026, 11, 24, 5)), n = C.luna(Date.UTC(2026, 11, 24, 17));
  revisar('la luna llena está alta a medianoche y bajo el horizonte al mediodía', l[2] > 0.85 && l[1] < 0 && n[2] < 0);
  const g = C.giroCielo(Date.UTC(2026, 11, 27, 5)), pol = [g[6], g[7], g[8]];
  revisar('el polo norte celeste queda al norte, a 4,65° del horizonte', Math.abs(Math.asin(pol[2]) * 180 / Math.PI - 4.65) < 0.01 && pol[1] < -0.99);
  const d = [0, 3, 6].map((i) => Math.hypot(g[i], g[i + 1], g[i + 2]));
  revisar('el giro no estira el cielo', d.every((v) => Math.abs(v - 1) < 1e-9));
}
{
  const e = JSON.parse(leer('estrellas.json'));
  revisar('estrellas: completas, visibles a simple vista y con su fuente', e.e.length % 4 === 0 && e.e.length / 4 > 900 && e.e.every((v, i) => i % 4 !== 2 || v <= 46) && /d3-celestial/.test(e.fuente) && /Olaf Frohn/.test(leer('estrellas-licencia.txt')) && /estrellas-licencia\.txt/.test(leer('fuentes.html')));
  revisar('estrellas: archivo liviano', fs.statSync(path.join(SITE, 'estrellas.json')).size < 20000);
}
{
  const r = C.ruido(64);
  let salto = 0; for (let y = 0; y < 64; y++) salto = Math.max(salto, Math.abs(r[y * 64 * 4] - r[(y * 64 + 63) * 4]));
  revisar('el ruido se repite sin costura', salto < 60, `${salto}`);
  const b = C.ruido(64); revisar('y sale igual cada vez', r.every((v, i) => v === b[i]));
}
revisar('mirando hacia abajo no se pinta cielo', !C.seVe({ pitch: 30, fov: 36.87, width: 800, height: 600, centerOffset: { x: 0, y: 0 } }) && C.seVe({ pitch: 78, fov: 36.87, width: 800, height: 600, centerOffset: { x: 0, y: 0 } }));
{
  const g = A.grado(50), t = A.grado(3), n = A.grado(-15);
  revisar('color: mediodía neutro, tarde con luces cálidas y sombras frías', g.luces.every((v) => Math.abs(v - 1) < 0.02) && t.luces[0] > t.luces[2] && t.sombras[2] > t.sombras[0] && n.contraste > g.contraste);
  revisar('la luz en el aire pide sol directo y bajo', A.cuantoRayo(3, 0.5, 1) > A.cuantoRayo(50, 0.5, 1) && A.cuantoRayo(3, 0.5, 0.5) === 0 && A.cuantoRayo(-3, 0.5, 1) === 0);
  revisar('de noche brillan las ventanas; de día, casi nada', A.umbral(-10) < 0.5 && A.umbral(40) > 0.9);
}
{
  const cam = { x: 0.29, y: 0.487 }, cerca = [{ x: 0.29, y: 0.487, f: 0.8 }], lejos = [{ x: 0.2905, y: 0.487, f: 1 }];
  revisar('llueve solo junto a un pluviómetro con lluvia', P.lluviaAqui(cerca, cam, [1200, 2800]) === 0.8 && P.lluviaAqui(lejos, cam, [1200, 2800]) === 0 && P.lluviaAqui([], cam, [1200, 2800]) === 0);
  revisar('sin dato de aire no hay polvo', P.polvo(5, 0, 1, 10) === 0 && P.polvo(5, 0.5, 1, 10) > 0 && P.polvo(5, 0.5, 1, 100) === 0);
}
const src = Object.fromEntries(['cielo-hdr.js', 'acabado.js', 'materiales.js', 'particulas.js'].map((f) => [f, leer(f)]));
revisar('no piden cuadros por su cuenta ni usan relojes', Object.values(src).every((s) => !/requestAnimationFrame|setInterval/.test(s)));
revisar('las gotas paran solas y respetan «menos movimiento»', /ahora < hasta/.test(src['particulas.js']) && P.SEGUNDOS <= 10 && [src['particulas.js'], src['acabado.js']].every((s) => /prefers-reduced-motion/.test(s)));
revisar('si la copia de la profundidad falla, sigue sin ella', /gl\.getError\(\)\)/.test(src['acabado.js']) && /est\.profundidad = !!prof/.test(src['acabado.js']));
revisar('dicen qué es supuesto', Object.values(src).every((s) => /supuest/i.test(s) || /Es solo aspecto/.test(s)));
revisar('materiales: cuatro, con normal y aspereza, y las hiladas cierran la textura', M.CAPAS === 4 && /rugosidad/.test(src['materiales.js']) && Math.abs(M.ALTO_M / 0.085 - 24) < 1e-9 && M.ANCHO_M / 0.25 === 8);
const mapa = leer('mapa.js');
revisar('se bajan con la luz y, si falta uno, el mapa sigue', ['cielo-hdr.js', 'materiales.js', 'particulas.js', 'acabado.js'].every((f) => mapa.includes(`'${f}'`)) && /traerJs\('acabado\.js'\)\.catch/.test(mapa));
revisar('la página explica qué es dibujo', /la luna y las estrellas van donde están/.test(leer('index.html')));
cierre('Cielo calculado y acabado');
