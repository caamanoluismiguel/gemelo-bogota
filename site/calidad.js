'use strict';
// Calidad automática: en un equipo lento el mapa baja de a poco la nitidez para moverse sin tirones.
//
// Se mide solo mientras el mapa se mueve (quieto, MapLibre no dibuja): el tiempo entre cuadro y
// cuadro de ese movimiento, por la mediana, para que una tesela que llega no cuente como lentitud.
// Si va por debajo de unos 24 cuadros por segundo, al soltar el mapa baja un paso la resolución del
// lienzo. Si va sobrado varios movimientos seguidos, la devuelve; y si al devolverla vuelve a ir
// lento, espera el doble antes de volver a intentarlo. Los datos y las capas no cambian, y nada de
// lo que se mide sale del navegador.
(function (raiz) {
  // Cada paso: resolución del lienzo y efectos del acabado (acabado.js): 2 todos, 1 sin los que
  // recorren la profundidad (rincones, luz en el aire, movimiento), 0 ninguno.
  const PASOS = [[1, 2], [1, 1], [0.85, 1], [0.7, 0], [0.55, 0]];
  const REGLAS = { lentoMs: 42, sobradoMs: 21, minCuadros: 20, seguidos: 3, esperaMs: 30000, esperaMaxMs: 480000, minimo: 0.75 };

  const mediana = (v) => { const o = v.slice().sort((a, b) => a - b); return o[o.length >> 1]; };

  // La decisión, sin mapa: recibe los tiempos de un movimiento y dice en qué paso queda.
  function crearRegla(inicio) {
    let paso = inicio || 0, sobrados = 0, espera = REGLAS.esperaMs, hasta = 0, recienSubido = false;
    return {
      paso: () => paso,
      movimiento(tiempos, ahora) {
        if (tiempos.length < REGLAS.minCuadros) return paso;
        const m = mediana(tiempos);
        if (m > REGLAS.lentoMs) {
          sobrados = 0;
          if (recienSubido) espera = Math.min(REGLAS.esperaMaxMs, espera * 2);
          recienSubido = false;
          if (paso < PASOS.length - 1) paso++;
          hasta = ahora + espera;
        } else if (m < REGLAS.sobradoMs && paso > 0) {
          if (++sobrados >= REGLAS.seguidos && ahora >= hasta) { paso--; sobrados = 0; recienSubido = true; }
        } else { sobrados = 0; recienSubido = false; }
        return paso;
      }
    };
  }
  // Resolución del lienzo para un paso: nunca por debajo de 0,75 puntos por punto de pantalla.
  const razon = (dpr, paso) => Math.max(Math.min(dpr, REGLAS.minimo), dpr * PASOS[paso][0]);

  function crear(mapa) {
    if (typeof mapa.setPixelRatio !== 'function') return null;
    // Con pantalla táctil arranca un paso abajo y sube solo si va sobrado.
    const regla = crearRegla(typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches ? 1 : 0);
    let tiempos = null, ultimo = 0, entera = false, puesto = regla.paso();
    function poner() {
      const p = entera ? 0 : regla.paso();
      if (p === puesto) return;
      puesto = p;
      // Con «undefined» MapLibre vuelve a seguir la densidad de la pantalla.
      mapa.setPixelRatio(PASOS[p][0] < 1 ? razon(raiz.devicePixelRatio || 1, p) : undefined);
      mapa.triggerRepaint();
    }
    mapa.on('movestart', () => { tiempos = []; ultimo = 0; });
    mapa.on('render', () => {
      if (!tiempos) return;
      const t = performance.now();
      // Una pausa larga con el dedo quieto no es un cuadro lento.
      if (ultimo && t - ultimo < 400 && !document.hidden) tiempos.push(t - ultimo);
      ultimo = t;
    });
    mapa.on('moveend', () => {
      const v = tiempos;
      tiempos = null;
      if (!v || entera) return;
      regla.movimiento(v, Date.now());
      poner();
    });
    return {
      paso: () => puesto,
      efectos: () => PASOS[puesto][1],
      // El modo foto pide la nitidez entera mientras dure.
      ponerEntera(si) { entera = !!si; poner(); }
    };
  }

  const puro = { crearRegla, razon, crear, PASOS, REGLAS };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  const B = raiz.Bogotwin = raiz.Bogotwin || {};
  if (raiz.BogotwinMapa) B.calidad = crear(raiz.BogotwinMapa);
})(typeof window !== 'undefined' ? window : globalThis);
