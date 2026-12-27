'use strict';
// Partículas de la vista «Cómo se ve», las dos atadas a un dato:
//   Lluvia: solo en «Ahora» y solo cerca de un pluviómetro del SAB que midió lluvia hace poco. La
//   cantidad de gotas sale de ese dato; el lugar de cada gota no (es dibujo).
//   Polvo en el aire: motas que se encienden a contraluz con el sol bajo, a la altura de la calle. Hay
//   más mientras más material particulado diga el pronóstico de esa hora. Tamaño y lugar, supuestos.
// Sin dato, no hay partículas.
//
// Las gotas caen mientras el mapa se mueve y unos segundos más; después el mapa queda quieto, como
// siempre, para no gastar batería. Con «menos movimiento» en el equipo, no se animan.
(function (raiz) {
  const RAD = Math.PI / 180, CIRC = 40075016.686;
  const GOTAS = 5000, MOTAS = 900, CAJA_G = [46, 46, 34], CAJA_M = [44, 44, 18], SEGUNDOS = 6;
  const COMUN = `#version 300 es
precision highp float;
uniform vec3 u_ejeF;
uniform vec3 u_ejeX;
uniform vec3 u_ejeY;
uniform vec2 u_centro;
uniform vec4 u_np;
uniform vec3 u_caja;
uniform vec3 u_lugar;     // la cámara dentro de la caja que se repite, m
uniform float u_t;
uniform vec2 u_px;
uniform vec3 u_S;
out vec4 v_c;
out vec2 v_q;
vec3 azar(float n) { return fract(sin(vec3(n, n + 17.3, n + 41.9) * vec3(12.9898, 78.233, 37.719)) * 43758.5453); }
vec4 pantalla(vec3 p) {
  float z = dot(p, u_ejeF);
  vec2 q = vec2(dot(p, u_ejeX) / dot(u_ejeX, u_ejeX), dot(p, u_ejeY) / dot(u_ejeY, u_ejeY)) - u_centro * z;
  float d = ((u_np.y + u_np.x) - 2.0 * u_np.x * u_np.y / max(z, u_np.x)) / (u_np.y - u_np.x);
  return vec4(q, d * z, z);
}`;
  const GOTA_V = COMUN + `
uniform float u_f;
uniform float u_escala;   // desde el aire la caja crece con la altura, para que la lluvia se siga viendo
void main() {
  int e = gl_VertexID; vec2 k = vec2(float(e & 1), float(e >> 1));
  vec3 r = azar(float(gl_InstanceID)), cae = vec3(0.9, 0.5, -8.0 - 1.5 * r.x) * u_escala;
  vec3 p = mod(r * u_caja + cae * u_t - u_lugar, u_caja) - 0.5 * u_caja;
  p += u_ejeF * 0.42 * u_caja.x;
  vec4 a = pantalla(p), b = pantalla(p - cae * 0.08);
  float lejos = length(p) / u_escala;
  if (min(a.w, b.w) < u_np.x * 1.02 || lejos < 1.2) { gl_Position = vec4(0.0, 0.0, 2.0, 1.0); return; }
  vec2 dir = normalize((a.xy / a.w - b.xy / b.w) / u_px + 1e-5), lado = vec2(-dir.y, dir.x) * u_px * clamp(11.0 / lejos, 0.8, 2.4);
  vec4 c = mix(a, b, k.y);
  c.xy += lado * (k.x * 2.0 - 1.0) * c.w;
  v_q = k;
  v_c = vec4(vec3(1.0), (0.24 + 0.34 * r.z) * u_f * smoothstep(1.2, 4.0, lejos) * (1.0 - smoothstep(24.0, 40.0, lejos)));
  gl_Position = c;
}`;
  const MOTA_V = COMUN + `
uniform float u_f;
void main() {
  vec3 r = azar(float(gl_VertexID) + 0.5), p = mod(r * u_caja - u_lugar, u_caja) - 0.5 * u_caja;
  p += u_ejeF * 0.4 * u_caja.x;
  float lejos = length(p), nu = dot(p / max(lejos, 0.1), u_S);
  v_c = vec4(vec3(1.0), u_f * (0.1 / pow(1.36 - 1.2 * nu, 1.5)) * smoothstep(0.6, 2.5, lejos) * (1.0 - smoothstep(16.0, 34.0, lejos)));
  v_q = vec2(-1.0);
  gl_PointSize = clamp((6.0 + 14.0 * r.z) / lejos, 1.0, 5.0) * (0.0011 / max(u_px.y, 1e-5) + 0.4);
  vec4 c = pantalla(p);
  gl_Position = c.w < u_np.x * 1.02 ? vec4(0.0, 0.0, 2.0, 1.0) : c;
}`;
  const FRAG = `#version 300 es
precision highp float;
in vec4 v_c;
in vec2 v_q;
uniform vec3 u_color;
uniform float u_mota;
out vec4 color;
void main() {
  float a;
  if (u_mota > 0.5) { float r = length(gl_PointCoord * 2.0 - 1.0); a = exp(-r * r * 3.0); }
  else a = (1.0 - abs(v_q.x * 2.0 - 1.0)) * smoothstep(0.0, 0.3, v_q.y) * (1.0 - v_q.y);
  a = min(a * v_c.a, 0.8);
  color = vec4(u_color * a, a);
}`;
  // Cuánta lluvia cae sobre la cámara (0 a 1), por los pluviómetros con lluvia reciente.
  function lluviaAqui(pluvios, cam, alcance) {
    const m = CIRC * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - 2 * cam.y))));
    let w = 0;
    for (const q of pluvios || []) { const d = Math.hypot(q.x - cam.x, q.y - cam.y) * m, t = Math.min(1, Math.max(0, (d - alcance[0]) / (alcance[1] - alcance[0]))); w = Math.max(w, q.f * (1 - t * t * (3 - 2 * t))); }
    return w;
  }
  const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // Cuántas motas se encienden: sol bajo y directo, cámara cerca de la calle y aire con partículas.
  const polvo = (altura, aire, directo, alto) => (directo < 0.75 || !(aire > 0) ? 0 : 1) * suave(0, 2, altura) * (1 - suave(16, 34, altura)) * (1 - suave(25, 60, alto)) * Math.min(1, 0.25 + 1.2 * aire);

  function crear(mapa, gl, op) {
    const CIELO = raiz.Bogotwin.cieloHdr, est = { error: null, gotas: 0, motas: 0 };
    const quieto = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    let pr = null, vao = null, hasta = 0, reloj = 0, antes = 0;
    function programa(v) {
      const p = gl.createProgram(), u = {};
      gl.attachShader(p, CIELO.compilar(gl, gl.VERTEX_SHADER, v)); gl.attachShader(p, CIELO.compilar(gl, gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa de partículas: ' + gl.getProgramInfoLog(p));
      for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
      return { p, u };
    }
    const alMover = () => { hasta = performance.now() + SEGUNDOS * 1000; };
    function render() {
      if (est.error || op.nivel() < 1) return;
      const sol = op.sol(), cam = op.camara(), t = mapa.transform, alt = t.getCameraAltitude ? t.getCameraAltitude() : 300;
      const f = op.lluvia ? lluviaAqui(op.lluvia(), cam, op.alcance) : 0, m = polvo(sol.altura, sol.aire, sol.intensidad, alt - (t.elevation || 0));
      est.gotas = Math.round(GOTAS * Math.min(1, 0.35 + f) * (f > 0.02 ? 1 : 0)); est.motas = m > 0.02 ? Math.round(MOTAS * Math.min(1, 0.4 + m)) : 0;
      if (!est.gotas && !est.motas) return;
      try {
        if (!pr) { pr = { gota: programa(GOTA_V), mota: programa(MOTA_V) }; vao = gl.createVertexArray(); }
        const ahora = performance.now(), e = CIELO.ejes(t), ppm = (t._helper && t._helper._pixelPerMeter) || t.pixelsPerMeter, r = mapa.painter && mapa.painter.depthRangeFor3D;
        const anda = !quieto && ahora < hasta && !document.hidden;
        if (anda) reloj += Math.min(0.05, (ahora - antes) / 1000);
        antes = ahora;
        const mm = CIRC * Math.cos(t.center.lat * RAD);
        gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(false); gl.disable(gl.CULL_FACE); gl.disable(gl.STENCIL_TEST);
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        if (r) gl.depthRange(r[0], r[1]);
        gl.bindVertexArray(vao);
        const pon = (q, caja, fuerza, color, mota) => {
          const u = q.u;
          gl.useProgram(q.p);
          gl.uniform3fv(u.u_ejeF, e.F); gl.uniform3fv(u.u_ejeX, e.X); gl.uniform3fv(u.u_ejeY, e.Y); gl.uniform2fv(u.u_centro, e.centro);
          gl.uniform4f(u.u_np, t.height / 50 / ppm, t.farZ / ppm, 1, 0);
          gl.uniform3fv(u.u_caja, caja);
          gl.uniform3f(u.u_lugar, (cam.x * mm) % caja[0], (cam.y * mm) % caja[1], alt % caja[2]);
          if (u.u_t) gl.uniform1f(u.u_t, reloj % 1000);
          gl.uniform2f(u.u_px, 2 / gl.drawingBufferWidth, 2 / gl.drawingBufferHeight);
          if (u.u_S) gl.uniform3fv(u.u_S, CIELO.haciaSol(sol.altura, sol.azimut));
          gl.uniform1f(u.u_f, fuerza); gl.uniform3fv(u.u_color, color); gl.uniform1f(u.u_mota, mota);
        };
        const escala = Math.min(4, Math.max(1, (alt - (t.elevation || 0)) / 70)), caja = CAJA_G.map((v) => v * escala);
        const de = 1 - 0.75 * Math.min(1, Math.max(0, -sol.altura / 6));
        if (est.gotas) { pon(pr.gota, caja, Math.min(1, 0.4 + f), [0.82 * de, 0.87 * de, 0.93 * de], 0); gl.uniform1f(pr.gota.u.u_escala, escala); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, est.gotas); }
        if (est.motas) { const h = op.hora(), s = h ? h.sol : [1, 0.85, 0.6], k = Math.max(...s, 1e-3); pon(pr.mota, CAJA_M, m, s.map((v) => Math.min(1, 0.25 + v / k)), 1); gl.drawArrays(gl.POINTS, 0, est.motas); }
        gl.bindVertexArray(null);
        gl.depthRange(0, 1);
        if (est.gotas && anda) mapa.triggerRepaint();
      } catch (x) { est.error = String(x && x.message || x); gl.bindVertexArray(null); }
    }
    const capa = {
      id: 'particulas', estado: est, type: 'custom', renderingMode: '3d', render,
      onAdd() { alMover(); mapa.on('move', alMover); },
      onRemove() { mapa.off('move', alMover); if (pr) for (const k in pr) gl.deleteProgram(pr[k].p); if (vao) gl.deleteVertexArray(vao); pr = null; vao = null; }
    };
    return { capa, estado: est };
  }
  const puro = { crear, lluviaAqui, polvo, GOTAS, MOTAS, SEGUNDOS };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  raiz.Bogotwin = raiz.Bogotwin || {};
  raiz.Bogotwin.particulas = puro;
})(typeof window !== 'undefined' ? window : globalThis);
