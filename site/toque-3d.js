'use strict';
// Qué edificio se tocó, con el relieve prendido.
//
// MapLibre 5.24 calcula mal ese toque en una ciudad alta: para saber si el dedo cayó sobre una
// extrusión la proyecta como si naciera a 0 m sobre el mar, aunque la dibuje sobre el relieve
// (style-spec fill-extrusion, queryIntersectsFeature: usa base y alto, no la elevación). A
// 2.600 m el edificio que mira queda miles de píxeles lejos del que se ve, y lo que respondía
// era una casa del suelo de atrás: una torre de 22 pisos en Chapinero decía «Pisos: 2».
//
// Aquí se cambia solo esa cuenta, en las capas de edificios del visor: cada huella se proyecta
// sobre el relieve en su centroide, igual que se dibuja, y gana la cara más cercana a la cámara
// que tenga el punto adentro. No baja nada ni toca el dibujo. Usa piezas internas de MapLibre;
// si faltan (otra versión), no cambia nada y queda la respuesta de siempre.
(function (raiz) {
  // Punto (x, y, z en metros) de la tesela a la pantalla. m va por columnas, como en MapLibre.
  // w <= 0 es detrás de la cámara. z crece con la distancia.
  function proyectar(m, x, y, z) {
    const w = m[3] * x + m[7] * y + m[11] * z + m[15];
    return { x: (m[0] * x + m[4] * y + m[8] * z + m[12]) / w, y: (m[1] * x + m[5] * y + m[9] * z + m[13]) / w,
      z: (m[2] * x + m[6] * y + m[10] * z + m[14]) / w, w };
  }
  function dentro(p, r) {
    let d = false;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const a = r[i], b = r[j];
      if ((a.y > p.y) !== (b.y > p.y) && p.x < ((b.x - a.x) * (p.y - a.y)) / (b.y - a.y) + a.x) d = !d;
    }
    return d;
  }
  // Centro de la huella (promedio de vértices del anillo de afuera): donde se mide el suelo.
  function centro(anillo) {
    const n = anillo.length > 1 && anillo[0].x === anillo[anillo.length - 1].x && anillo[0].y === anillo[anillo.length - 1].y ? anillo.length - 1 : anillo.length;
    let x = 0, y = 0;
    for (let i = 0; i < n; i++) { x += anillo[i].x; y += anillo[i].y; }
    return { x: x / n, y: y / n };
  }
  // Profundidad del punto dentro de un plano dado por tres vértices de la cara (menos es más cerca).
  function profundidad(p, cara) {
    const a = cara[0];
    for (let i = 1; i + 1 < cara.length; i++) {
      const b = cara[i], c = cara[i + 1];
      const det = (b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y);
      if (Math.abs(det) < 1e-9) continue;
      const u = ((p.x - a.x) * (c.y - a.y) - (c.x - a.x) * (p.y - a.y)) / det;
      const v = ((b.x - a.x) * (p.y - a.y) - (p.x - a.x) * (b.y - a.y)) / det;
      return a.z + u * (b.z - a.z) + v * (c.z - a.z);
    }
    return Math.min(...cara.map((q) => q.z));
  }
  // ¿El punto cae sobre el bloque? Devuelve su profundidad, o false. anillos en unidades de tesela;
  // base y alto en metros sobre el mar.
  function tocar(m, anillos, base, alto, p) {
    let mejor = Infinity;
    const tapas = [];
    for (const r of anillos) {
      const T = r.map((q) => proyectar(m, q.x, q.y, alto)), P = r.map((q) => proyectar(m, q.x, q.y, base));
      if (T.some((q) => !(q.w > 0)) || P.some((q) => !(q.w > 0))) return false;
      tapas.push(T);
      for (let i = 0; i + 1 < r.length; i++) {
        const cara = [T[i], T[i + 1], P[i + 1], P[i]];
        if (dentro(p, cara)) mejor = Math.min(mejor, profundidad(p, cara));
      }
    }
    // El techo, sin los patios (regla par-impar).
    if (tapas.filter((T) => dentro(p, T)).length % 2 === 1) mejor = Math.min(mejor, profundidad(p, tapas[0]));
    // MapLibre lee 0 como «no tocó»: una profundidad de 0 exacto se corre un poco.
    return mejor === Infinity ? false : mejor || 1e-12;
  }

  const HECHO = Symbol('bogotwin-toque');
  // Cambia la cuenta en las capas que existan. Se puede llamar cada vez: solo actúa una.
  function preparar(mapa, ids) {
    const capas = mapa && mapa.style && mapa.style._layers;
    if (!capas) return false;
    let alguna = false;
    for (const id of ids) {
      const c = capas[id];
      if (!c || typeof c.queryIntersectsFeature !== 'function' || !c.paint || !c.paint.get) continue;
      alguna = true;
      if (c[HECHO]) continue;
      const deSiempre = c.queryIntersectsFeature;
      c[HECHO] = true;
      c.queryIntersectsFeature = function (q) {
        const m = q.pixelPosMatrix;
        if (!q.getElevation || !m || !q.queryGeometry || !q.queryGeometry.length || !q.geometry || !q.geometry[0]) return deSiempre.call(this, q);
        // El punto que se tocó llega ya puesto en el suelo; de vuelta a la pantalla, con su
        // elevación. Una caja (varios puntos) cuenta por su centro.
        const g = centro(q.queryGeometry);
        const p = proyectar(m, g.x, g.y, q.getElevation(g.x, g.y));
        if (!(p.w > 0) || !Number.isFinite(p.x) || !Number.isFinite(p.y)) return false;
        const c0 = centro(q.geometry[0]);
        const suelo = q.getElevation(c0.x, c0.y) || 0;
        const ev = (k) => Number(this.paint.get(k).evaluate(q.feature, q.featureState)) || 0;
        return tocar(m, q.geometry, suelo + ev('fill-extrusion-base'), suelo + ev('fill-extrusion-height'), p);
      };
    }
    return alguna;
  }

  // El edificio bajo el punto de pantalla, o null. margen: si el punto exacto no da en ninguno,
  // prueba alrededor (un dedo no es una aguja).
  function buscar(mapa, punto, ids, margen) {
    const hay = ids.filter((id) => mapa.getLayer(id) && mapa.getLayoutProperty(id, 'visibility') !== 'none');
    if (!hay.length) return null;
    preparar(mapa, hay);
    const r = margen || 0;
    for (const [dx, dy] of r ? [[0, 0], [0, -r], [-r, 0], [r, 0], [0, r]] : [[0, 0]]) {
      const f = mapa.queryRenderedFeatures([punto.x + dx, punto.y + dy], { layers: hay })[0];
      if (f) return f;
    }
    return null;
  }

  const api = { proyectar, dentro, centro, tocar, preparar, buscar };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (raiz && typeof raiz === 'object' && typeof raiz.document !== 'undefined') {
    raiz.Bogotwin = raiz.Bogotwin || {};
    raiz.Bogotwin.toque3d = api;
  }
})(typeof window !== 'undefined' ? window : globalThis);
