'use strict';
// Relieve y aspereza de los muros (mapas de normales y de rugosidad), hechos por el código: no son
// fotos ni vienen de otro proyecto. Cuatro materiales supuestos, porque Catastro no dice de qué es cada
// fachada: ladrillo a la vista (piezas de 25 × 8,5 cm trabadas), pañete, concreto a la vista (tableros
// de 1 m con sus huecos) y cubierta. Los dibuja la GPU una sola vez al arrancar, en una lista de
// texturas de 512 × 512 que cubre 2 × 2,04 m y se repite sin costura.
//
// En cada punto: R y G, hacia dónde se inclina la superficie; B, qué tan áspera es (lo liso brilla con
// el sol rasante, lo áspero no); A, qué tanto se hunde (junta, poro), que oscurece.
(function (raiz) {
  const LADO = 512, CAPAS = 4, ANCHO_M = 2, ALTO_M = 2.04;
  const RUIDO = `
float azar(vec2 p, vec2 P) { p = mod(p, P); uvec2 q = uvec2(p) * uvec2(1597334673U, 3812015801U); uint n = (q.x ^ q.y) * 1597334673U; n ^= n >> 15U; n *= 2246822519U; n ^= n >> 13U; return float(n & 65535U) / 65535.0; }
float suave(vec2 p, vec2 P) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(azar(i, P), azar(i + vec2(1, 0), P), f.x), mix(azar(i + vec2(0, 1), P), azar(i + vec2(1, 1), P), f.x), f.y); }
float nube(vec2 uv, float f) { return 0.5 * suave(uv * f, vec2(f)) + 0.27 * suave(uv * f * 2.0 + 0.5, vec2(f * 2.0)) + 0.15 * suave(uv * f * 4.0, vec2(f * 4.0)) + 0.08 * suave(uv * f * 8.0 + 0.5, vec2(f * 8.0)); }`;
  const F = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
out vec4 color;
uniform int u_capa;
${RUIDO}
// Alto (m) y aspereza de cada material.
vec2 forma(vec2 uv) {
  if (u_capa == 0) {
    float fila = floor(uv.y * 24.0), x = uv.x * 8.0 + 0.5 * mod(fila, 2.0);
    vec2 en = vec2(fract(x) * 0.25, fract(uv.y * 24.0) * 0.085);
    float r = azar(vec2(floor(x), fila), vec2(8.0, 24.0)), r2 = azar(vec2(floor(x) + 3.0, fila + 7.0), vec2(8.0, 24.0));
    // La junta va arriba y a la izquierda de cada pieza, como en material() de edificios-luz.js.
    float b = min(min(en.x - 0.011, 0.25 - en.x), min(en.y - 0.011, 0.085 - en.y)) + 0.003 * (nube(uv, 64.0) - 0.5);
    float pieza = smoothstep(-0.001, 0.006, b);
    float inclina = (r - 0.5) * (en.x - 0.125) * 0.018 + (r2 - 0.5) * (en.y - 0.042) * 0.04;
    return vec2(pieza * (0.0065 + 0.0025 * r + inclina) + 0.0022 * nube(uv, 48.0), mix(0.95, 0.68 + 0.2 * r2, pieza));
  }
  if (u_capa == 1) { float n = nube(uv, 40.0), l = nube(uv + 0.37, 5.0); return vec2(0.0024 * n + 0.004 * l, 0.8 + 0.15 * n); }
  if (u_capa == 2) {
    vec2 t = abs(fract(uv * vec2(2.0, 1.0)) - 0.5) * vec2(1.0, 2.04);
    float raya = smoothstep(0.488, 0.5, t.x) + smoothstep(1.008, 1.02, t.y);
    vec2 h = (fract(uv * vec2(4.0, 4.0)) - 0.5) * vec2(0.5, 0.51);
    float hueco = 1.0 - smoothstep(0.011, 0.016, length(h)), poro = smoothstep(0.73, 0.82, suave(uv * 128.0, vec2(128.0)));
    return vec2(0.0018 * nube(uv, 24.0) - 0.004 * min(raya, 1.0) - 0.012 * hueco - 0.0025 * poro, 0.62 + 0.25 * nube(uv, 12.0));
  }
  float g = suave(uv * 256.0, vec2(256.0));
  return vec2(0.003 * g + 0.006 * nube(uv, 8.0), 0.9);
}
void main() {
  float e = 1.0 / ${LADO}.0;
  vec2 c = forma(v_uv);
  vec2 g = vec2(forma(fract(v_uv + vec2(e, 0.0))).x - forma(fract(v_uv - vec2(e, 0.0) + 1.0)).x, forma(fract(v_uv + vec2(0.0, e))).x - forma(fract(v_uv - vec2(0.0, e) + 1.0)).x) / (2.0 * e * vec2(${ANCHO_M}.0, ${ALTO_M}));
  vec2 n = clamp(-g, vec2(-1.2), vec2(1.2));
  float hondo = u_capa == 0 ? smoothstep(0.0065, 0.002, c.x) : u_capa == 2 ? smoothstep(-0.0005, -0.005, c.x) : 0.35 * (1.0 - nube(v_uv, 40.0));
  color = vec4(n / 2.4 + 0.5, c.y, hondo);
}`;
  // Para el sombreador que los usa. p: metros sobre el muro (a lo largo, hacia arriba).
  const GLSL = `
uniform mediump sampler2DArray u_mat;
uniform float u_con_mat;
vec4 leerMat(vec2 p, float capa) { vec4 t = texture(u_mat, vec3(p / vec2(${ANCHO_M}.0, ${ALTO_M}), capa)); return vec4((t.rg - 0.5) * 2.4, t.b, t.a); }
`;
  function crear(gl, CIELO) {
    const est = { listo: false, error: null }, UNIDAD = 11;
    let t = null;
    try {
      const p = gl.createProgram(), b = gl.createFramebuffer(), va = gl.createVertexArray();
      gl.attachShader(p, CIELO.compilar(gl, gl.VERTEX_SHADER, CIELO.TODO_V)); gl.attachShader(p, CIELO.compilar(gl, gl.FRAGMENT_SHADER, F));
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa de materiales');
      t = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + UNIDAD);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, t);
      gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.RGBA8, LADO, LADO, CAPAS);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(gl.TEXTURE_2D_ARRAY, gl.TEXTURE_WRAP_T, gl.REPEAT);
      // Un muro visto muy de lado se pone borroso sin esto.
      const an = gl.getExtension('EXT_texture_filter_anisotropic');
      if (an) gl.texParameterf(gl.TEXTURE_2D_ARRAY, an.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(4, gl.getParameter(an.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
      gl.bindFramebuffer(gl.FRAMEBUFFER, b);
      gl.disable(gl.SCISSOR_TEST); gl.disable(gl.DEPTH_TEST); gl.disable(gl.STENCIL_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND); gl.colorMask(true, true, true, true);
      gl.viewport(0, 0, LADO, LADO); gl.useProgram(p); gl.bindVertexArray(va);
      const u = gl.getUniformLocation(p, 'u_capa');
      for (let i = 0; i < CAPAS; i++) { gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, i); gl.uniform1i(u, i); gl.drawArrays(gl.TRIANGLES, 0, 3); }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindVertexArray(null);
      gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
      gl.bindTexture(gl.TEXTURE_2D_ARRAY, null); gl.activeTexture(gl.TEXTURE0);
      gl.deleteFramebuffer(b); gl.deleteProgram(p); gl.deleteVertexArray(va);
      gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
      est.listo = true;
    } catch (e) { est.error = String(e && e.message || e); gl.bindFramebuffer(gl.FRAMEBUFFER, null); }
    return {
      estado: est,
      usar(u, si) {
        if (!u.u_mat) return;
        gl.uniform1i(u.u_mat, UNIDAD);
        gl.uniform1f(u.u_con_mat, est.listo && si !== false ? 1 : 0);
        gl.activeTexture(gl.TEXTURE0 + UNIDAD); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.activeTexture(gl.TEXTURE0);
      },
      soltar() { if (t) gl.deleteTexture(t); t = null; est.listo = false; }
    };
  }
  const puro = { crear, GLSL, F, LADO, CAPAS, ANCHO_M, ALTO_M };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  raiz.Bogotwin = raiz.Bogotwin || {};
  raiz.Bogotwin.materiales = puro;
})(typeof window !== 'undefined' ? window : globalThis);
