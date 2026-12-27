'use strict';
// Calidad automática (site/calidad.js): cuándo baja la nitidez y cuándo la devuelve.
const fs = require('fs');
const path = require('path');
const { revisar, cierre } = require('./util');
const C = require('../site/calidad.js');
const v = (ms, n = 60) => Array.from({ length: n }, () => ms);
{
  const r = C.crearRegla();
  revisar('a 40 cuadros por segundo no toca nada', [25, 25, 30, 38].every((ms, i) => r.movimiento(v(ms), i * 1000) === 0));
  revisar('un movimiento corto no decide', r.movimiento(v(90, 10), 5000) === 0);
  revisar('un tirón suelto no cuenta: manda la mediana', r.movimiento([...v(20, 50), ...v(300, 9)], 6000) === 0);
  revisar('lento de verdad: baja un paso por movimiento y se queda en el último', [1, 2, 3, 4, 4].every((p, i) => r.movimiento(v(80), 7000 + i) === p));
}
{
  const r = C.crearRegla();
  r.movimiento(v(60), 0);
  revisar('recién bajado no sube aunque vaya sobrado', [1, 2, 3, 4].every((i) => r.movimiento(v(15), i * 1000) === 1));
  revisar('pasada la espera, sube', r.movimiento(v(15), 40000) === 0);
  r.movimiento(v(60), 41000);
  revisar('si al subir vuelve a ir lento, espera el doble', [1, 2, 3].every((i) => r.movimiento(v(15), 41000 + i * 15000) === 1) && r.movimiento(v(15), 102000) === 0);
}
revisar('la resolución nunca baja de 0,75 en una pantalla normal ni se inventa puntos', C.razon(1, 4) === 0.75 && Math.abs(C.razon(3, 4) - 1.65) < 1e-9 && C.razon(0.5, 3) === 0.5);
revisar('primero se quitan efectos y después nitidez', C.PASOS[0].join() === '1,2' && C.PASOS[1].join() === '1,1' && C.PASOS.every((p, i) => !i || (p[0] <= C.PASOS[i - 1][0] && p[1] <= C.PASOS[i - 1][1])) && C.crearRegla(1).paso() === 1);
const html = fs.readFileSync(path.join(__dirname, '..', 'site', 'index.html'), 'utf8');
revisar('carga después de mapa.js y antes de la entrada', html.indexOf('src="calidad.js"') > html.indexOf('src="mapa.js"') && html.indexOf('src="calidad.js"') < html.indexOf('src="entrada.js"'));
const js = fs.readFileSync(path.join(__dirname, '..', 'site', 'calidad.js'), 'utf8');
revisar('no manda ni guarda nada', !/fetch|sendBeacon|XMLHttpRequest|localStorage|sessionStorage/.test(js));
cierre('Calidad automática');
