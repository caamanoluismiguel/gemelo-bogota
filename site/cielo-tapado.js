'use strict';
// Cuánto cielo tapan los vecinos y hasta dónde sube su sombra (vista 3D «Cómo se ve»).
//
// Una calle angosta recibe menos cielo que un parque, y un edificio alto le hace sombra al de al
// lado. Para saberlo no se baja nada: con la misma geometría que MapLibre ya tiene en la GPU se
// dibuja la ciudad vista desde arriba, con el alto de cada edificio en vez de su color. Sobre ese
// mapa de alturas, una sola pasada saca en cada punto de la planta:
//   R, G, B: parte del cielo que se ve a 0, 8 y 24 m del suelo (1 = todo), mirando en 12
//            direcciones hasta 48 m (cada dirección cuenta como el coseno al cuadrado de lo que
//            tapa el horizonte, como en la cuenta del «sky view factor»).
//   A:       hasta qué altura llega la sombra de los vecinos con el sol de esa hora, en metros.
// Hay dos mapas: uno fino cerca de la cámara y otro que cubre más lejos. Se rehacen solo cuando la
// cámara avanza un trecho, llega una tesela o cambia el sol; en los demás cuadros solo se leen.
//
// Lo usan los edificios (edificios-luz.js), y una capa sobre el piso que asienta los edificios.
// Es aspecto: los altos van a 3 m por piso (supuesto) y no cuenta el desnivel entre vecinos.
(function (raiz) {
  const CIRC = 40075016.686, RAD = Math.PI / 180, EXT = 8192;
  const CASCADAS = [{ lado: 1100, px: 1024 }, { lado: 3600, px: 1024 }];
  const PX_MOVIL = 512;
  const RADIOS = [1.5, 4, 10, 22, 48];        // m donde se mira en cada dirección
  const AGUA = 'agua-espejo';                 // capa de OSM con los cuerpos de agua (sin humedales)
  const NIVELES = [0, 8, 24];                 // m sobre el suelo
  const LARGO_MAX = 260;                      // m de sombra que se siguen
  const ALTURA_MIN_SOL = 3;                   // grados; más abajo la sombra lo cubre todo

  // Espejo en JS de la cuenta del cielo, para las pruebas: alto(dx, dy) en m.
  function cieloVisto(alto, z) {
    let s = 0;
    for (let d = 0; d < 12; d++) {
      const a = (d + 0.5) * Math.PI / 6;
      let t = 0;
      for (const r of RADIOS) t = Math.max(t, (alto(Math.cos(a) * r, Math.sin(a) * r) - z) / r);
      s += 1 / (1 + t * t);
    }
    return s / 12;
  }
  // Origen del mapa: un poco adelante de la cámara, en pasos de un octavo del lado.
  function origen(cx, cy, rumbo, lado) {
    const b = rumbo * RAD, paso = lado / 8, ax = cx + Math.sin(b) * 0.3 * lado, ay = cy - Math.cos(b) * 0.3 * lado;
    return [paso * Math.round((ax - lado / 2) / paso), paso * Math.round((ay - lado / 2) / paso)];
  }

  // Dónde se ve mojado: cerca de un pluviómetro del SAB que midió lluvia hace poco. sab: el bloque
  // lluvia_sab de cielo.js; ahora: ms. Fuerza de 0 a 1 por estación. La lluvia es medida; hasta dónde
  // llega (ALCANCE, en m) es inferido y cuánto tarda en secar, supuesto. Con dato viejo, todo seco.
  //   ultima_lluvia: hora de la última lectura en que el acumulado subió (la pone cielo.py). Si el
  //   archivo no la trae, vale lo que diga el último minuto.
  const ALCANCE = [1200, 2800], SECO_MIN = [40, 90], DATO_VIEJO_MIN = 50, MOJA_MAX = 12;
  function mojadas(sab, ahora) {
    const min = (iso) => (ahora - Date.parse(iso)) / 60000;
    const r = [];
    for (const e of (sab && Array.isArray(sab.estaciones) ? sab.estaciones : [])) {
      if (!Number.isFinite(e.lat) || !Number.isFinite(e.lon) || e.sin_dato_hoy) continue;
      const edad = min(e.hora_dato);
      if (!(edad >= -5 && edad <= DATO_VIEJO_MIN)) continue;
      const desde = e.ultimo_minuto_mm > 0 ? edad : e.ultima_lluvia ? min(e.ultima_lluvia) : NaN;
      if (!(desde <= SECO_MIN[1])) continue;
      const mm = Math.max(Number(e.lluvia_tramo_mm) || 0, e.ultimo_minuto_mm > 0 ? 1 : 0);
      const f = Math.min(1, 0.45 + 0.35 * mm) * Math.min(1, (SECO_MIN[1] - desde) / (SECO_MIN[1] - SECO_MIN[0]));
      if (f > 0.02) r.push({ lon: e.lon, lat: e.lat, f });
    }
    return r;
  }

  // Lo que incluyen los sombreadores que lo leen. m: punto de la planta en metros desde la cámara.
  const GLSL = `
uniform sampler2D u_tapC;
uniform sampler2D u_tapL;
uniform vec3 u_tapUC;       // de metros desde la cámara al mapa fino: escala, corrimiento x, y
uniform vec3 u_tapUL;
uniform float u_tap;        // 0: sin mapa (nada tapa nada)
float tapDentro(vec2 u) { vec2 b = smoothstep(vec2(0.0), vec2(0.06), u) * (1.0 - smoothstep(vec2(0.94), vec2(1.0), u)); return b.x * b.y; }
vec4 leerTapado(vec2 m, vec2 gx, vec2 gy) {
  vec4 v = vec4(1.0, 1.0, 1.0, 0.0);
  if (u_tap < 0.5) return v;
  vec2 c = m * u_tapUC.x + u_tapUC.yz, l = m * u_tapUL.x + u_tapUL.yz;
  float wc = tapDentro(c), wl = tapDentro(l);
  if (wc < 0.999 && wl > 0.0) v = mix(v, textureGrad(u_tapL, l, gx * u_tapUL.x, gy * u_tapUL.x), wl);
  if (wc > 0.0) v = mix(v, textureGrad(u_tapC, c, gx * u_tapUC.x, gy * u_tapUC.x), wc);
  return v;
}
// Qué tan mojado está un punto, por los pluviómetros con lluvia reciente (x, y en m desde la cámara).
uniform vec3 u_moja[${MOJA_MAX}];
uniform float u_nmoja;
float mojado(vec2 m) {
  float w = 0.0;
  for (int i = 0; i < ${MOJA_MAX}; i++) { if (float(i) >= u_nmoja) break; w = max(w, u_moja[i].z * (1.0 - smoothstep(${ALCANCE[0]}.0, ${ALCANCE[1]}.0, distance(m, u_moja[i].xy)))); }
  return w;
}
// Cielo que ve un punto a z metros del suelo, junto a un muro o en la calle.
float cieloEn(vec4 t, float z) { return z < 8.0 ? mix(t.r, t.g, max(z, 0.0) / 8.0) : z < 24.0 ? mix(t.g, t.b, (z - 8.0) / 16.0) : mix(t.b, 1.0, clamp((z - 24.0) / 50.0, 0.0, 1.0)); }
// 1 si ese punto queda a la sombra de un vecino.
float sombraEn(vec4 t, float z) { return smoothstep(-0.6, 1.4, t.a * 255.0 - z); }
`;

  // El vecino de un muro (solo edificios-luz.js): alto en m y número de color del edificio que hay
  // en un punto. Sale del mapa fino, así que solo vale cerca; el tercer valor dice cuánto vale.
  const GLSL_VECINO = `
uniform sampler2D u_tapA;
vec3 vecinoEn(vec2 m) {
  if (u_tap < 0.5) return vec3(0.0);
  vec2 u = m * u_tapUC.x + u_tapUC.yz;
  float w = tapDentro(u);
  if (w <= 0.0) return vec3(0.0);
  vec2 v = texelFetch(u_tapA, ivec2(u * vec2(textureSize(u_tapA, 0))), 0).rg;
  return vec3(v * 255.0, w);
}
float numeroColor(vec3 c) { return floor(fract(dot(floor(c * 255.0 + 0.5), vec3(0.1031, 0.2371, 0.3717))) * 254.0) + 1.0; }
`;

  // Rojo, el alto; verde, el número de color (las construcciones de un lote comparten tono).
  const ALTO_V = `#version 300 es
precision highp float;
in vec2 a_pos;
in float a_height;
in vec2 a_color;
uniform vec3 u_uv;
flat out vec2 v_dato;
vec2 desempacar(float v) { int i = int(v); int a = i / 256; return vec2(float(a), float(i - a * 256)); }
void main() {
  vec3 c = vec3(desempacar(a_color.x), desempacar(a_color.y).x);
  float h = clamp(a_height, 0.0, 255.0) / 255.0;
  v_dato = vec2(h, (floor(fract(dot(c, vec3(0.1031, 0.2371, 0.3717))) * 254.0) + 1.0) / 255.0);
  gl_Position = vec4((a_pos * u_uv.x + u_uv.yz) * 2.0 - 1.0, 1.0 - 2.0 * h, 1.0);
}`;
  const ALTO_F = `#version 300 es
precision mediump float;
flat in vec2 v_dato;
out vec4 color;
void main() { color = vec4(v_dato, 0.0, 1.0); }`;
  // Los hitos (hitos.js): modelo en metros, x al este, y hacia arriba, z al sur, desde su suelo.
  const HITO_V = `#version 300 es
precision highp float;
in vec3 a_pos;
uniform vec3 u_uv;
out float v_alto;
void main() { v_alto = clamp(a_pos.y, 0.0, 255.0) / 255.0; gl_Position = vec4((a_pos.xz * u_uv.x + u_uv.yz) * 2.0 - 1.0, 1.0 - 2.0 * v_alto, 1.0); }`;
  const HITO_F = `#version 300 es
precision mediump float;
in float v_alto;
out vec4 color;
void main() { color = vec4(v_alto, 0.0, 0.0, 1.0); }`;
  // Lagos, embalses y ríos anchos de OpenStreetMap: marcan el azul del mapa de alturas donde no hay
  // un edificio. El piso los usa para reflejar el cielo.
  const AGUA_V = `#version 300 es
precision highp float;
in vec2 a_pos;
uniform vec3 u_uv;
void main() { gl_Position = vec4((a_pos * u_uv.x + u_uv.yz) * 2.0 - 1.0, 1.0, 1.0); }`;
  const AGUA_F = `#version 300 es
precision mediump float;
out vec4 color;
void main() { color = vec4(0.0, 0.0, 1.0, 1.0); }`;
  const TODO_V = `#version 300 es
out vec2 v_uv;
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); v_uv = p; gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
  const cieloF = (pasos) => `#version 300 es
precision highp float;
in vec2 v_uv;
uniform sampler2D u_alto;
uniform float u_lado;       // m que cubre el mapa
uniform vec3 u_sol;         // hacia el sol en planta (x al este, y al sur) y tangente de su altura; z = 0: sin sol
out vec4 color;
const float R[5] = float[5](1.5, 4.0, 10.0, 22.0, 48.0);
float alto(vec2 u) { return texture(u_alto, u).r * 255.0; }
void main() {
  vec3 s = vec3(0.0);
  for (int d = 0; d < 12; d++) {
    float a = (float(d) + 0.5) * 0.5235988;
    vec2 v = vec2(cos(a), sin(a)) / u_lado;
    vec3 t = vec3(0.0);
    for (int i = 0; i < 5; i++) t = max(t, (vec3(alto(v_uv + v * R[i])) - vec3(0.0, 8.0, 24.0)) / R[i]);
    s += 1.0 / (1.0 + t * t);
  }
  float sombra = 0.0;
  if (u_sol.z > 0.0) {
    float largo = min(${LARGO_MAX}.0, 200.0 / u_sol.z);
    for (int i = 0; i < ${pasos}; i++) {
      float f = float(i) / ${pasos - 1}.0, m = 1.2 + largo * f * sqrt(f);
      sombra = max(sombra, alto(v_uv + u_sol.xy * m / u_lado) - m * u_sol.z);
    }
  }
  color = vec4(s / 12.0, sombra / 255.0);
}`;
  // El piso: la malla del relieve de MapLibre, dibujada otra vez encima y multiplicando.
  const PISO_V = `#version 300 es
precision highp float;
in vec3 a_pos3d;
uniform mat4 u_matriz;
uniform sampler2D u_terrain;
uniform float u_terrain_dim;
uniform mat4 u_terrain_matrix;
uniform vec4 u_terrain_unpack;
uniform float u_terrain_exaggeration;
uniform float u_falda;
uniform vec2 u_camara;
uniform float u_unidades_m;
uniform float u_camara_alto;
out vec2 v_m;
out float v_z;
float ele(vec2 p) { vec4 c = (texture(u_terrain, p) * 255.0) * u_terrain_unpack; return c.r + c.g + c.b - u_terrain_unpack.a; }
float elevacion(vec2 pos) {
  vec2 coord = (u_terrain_matrix * vec4(pos, 0.0, 1.0)).xy * u_terrain_dim + 1.0;
  vec2 f = fract(coord), c = (floor(coord) + 0.5) / (u_terrain_dim + 2.0);
  float d = 1.0 / (u_terrain_dim + 2.0);
  return mix(mix(ele(c), ele(c + vec2(d, 0.0)), f.x), mix(ele(c + vec2(0.0, d)), ele(c + vec2(d, d)), f.x), f.y) * u_terrain_exaggeration;
}
void main() {
  float z = elevacion(a_pos3d.xy);
  gl_Position = u_matriz * vec4(a_pos3d.xy, z - (a_pos3d.z == 1.0 ? u_falda : 0.0), 1.0);
  v_z = z - u_camara_alto;
  v_m = (a_pos3d.xy - u_camara) / u_unidades_m;
}`;
  // Sale con mezcla (uno, alfa): lo que ya está pintado se multiplica por alfa y se le suma el color.
  const PISO_F = `#version 300 es
precision highp float;
in vec2 v_m;
in float v_z;
uniform float u_fuerza;
uniform sampler2D u_tapA;
uniform sampler2D u_tapB;
uniform vec2 u_ola;        // corrimiento del mapa fino en metros, para que las ondas no naden con la cámara
uniform float u_ladoC;
uniform vec3 u_bruma;      // color del horizonte y del cielo alto a esa hora
uniform vec3 u_alto_cielo;
uniform vec4 u_sol;        // hacia el sol (x al este, y al sur, z arriba) y cuánto brilla
uniform float u_sombraLejos;
out vec4 color;
${GLSL}
float azar2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float onda(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(azar2(i), azar2(i + vec2(1.0, 0.0)), f.x), mix(azar2(i + vec2(0.0, 1.0)), azar2(i + vec2(1.0, 1.0)), f.x), f.y); }
void main() {
  vec2 gx = dFdx(v_m), gy = dFdy(v_m);
  vec4 tp = leerTapado(v_m, gx, gy);
  float c = tp.r;
  // Al pie de un muro solo se ve medio cielo: esa mitad es la sombra de contacto.
  float k = mix(1.0, smoothstep(-0.1, 1.0, c), u_fuerza);
  k = mix(k * k * 0.25 + k * 0.75, 1.0, step(0.999, k));
  // La sombra de los edificios la dibuja sombras-capa.js hasta unos 600 m; de ahí en adelante sale de
  // este mapa de alturas, para que la ciudad lejana no quede plana.
  k *= 1.0 - u_sombraLejos * sombraEn(tp, 0.3) * smoothstep(260.0, 620.0, length(v_m)) * step(0.0001, u_sol.w);
  vec3 suma = vec3(0.0);
  vec2 uc = v_m * u_tapUC.x + u_tapUC.yz, ul = v_m * u_tapUL.x + u_tapUL.yz;
  float agua = mix(textureGrad(u_tapB, ul, gx * u_tapUL.x, gy * u_tapUL.x).b * tapDentro(ul), textureGrad(u_tapA, uc, gx * u_tapUC.x, gy * u_tapUC.x).b, tapDentro(uc)) * min(1.0, u_fuerza * 1.2);
  if (agua > 0.01) {
    // El agua: la foto queda como fondo y encima va el cielo, más mientras más de lado se mira.
    // Ondas quietas de unos metros rompen el reflejo; se van cuando un píxel las cubre.
    vec2 p = uc * u_ladoC + u_ola;
    float px = max(length(gx), length(gy)), cerca = 1.0 - smoothstep(0.4, 2.5, px);
    vec2 e = vec2(0.35, 0.0);
    float o0 = onda(p / 1.7) + 1.6 * onda(p / 5.3);
    vec2 n2 = vec2(onda((p + e) / 1.7) + 1.6 * onda((p + e) / 5.3) - o0, onda((p + e.yx) / 1.7) + 1.6 * onda((p + e.yx) / 5.3) - o0);
    vec3 n = normalize(vec3(-n2 * 0.16 * cerca, 1.0));
    vec3 V = normalize(vec3(v_m, v_z));
    float cosV = clamp(-dot(n, V), 0.0, 1.0);
    vec3 R = reflect(V, n);
    float refleja = mix(0.12, 0.9, pow(1.0 - cosV, 3.0));
    vec3 cielo = mix(u_bruma, u_alto_cielo, smoothstep(0.02, 0.75, R.z));
    float sol = u_sol.w * (pow(max(dot(R, u_sol.xyz), 0.0), 220.0) * 0.9 + pow(max(dot(R, u_sol.xyz), 0.0), 24.0) * 0.12);
    float ko = mix(1.0, (1.0 - refleja) * 0.82, agua);
    suma = agua * (cielo * refleja + vec3(1.0, 0.94, 0.82) * sol) * mix(0.6, 1.0, k);
    k *= ko;
  }
  // Mojado: el piso se oscurece y, visto de lado, toma algo del cielo. Sin charcos: parecerían una
  // inundación.
  float moja = u_nmoja > 0.5 ? mojado(v_m) * (1.0 - agua) * min(1.0, u_fuerza * 1.2) : 0.0;
  if (moja > 0.01) {
    vec3 V = normalize(vec3(v_m, v_z));
    float brilla = 0.05 + 0.4 * pow(1.0 - clamp(-V.z, 0.0, 1.0), 3.0);
    suma += moja * brilla * mix(u_bruma, u_alto_cielo, smoothstep(0.02, 0.75, -V.z)) * mix(0.5, 1.0, k);
    k *= mix(1.0, 0.62, moja);
  }
  color = vec4(suma, k);
}`;

  function compilar(gl, tipo, src) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('sombreador: ' + gl.getShaderInfoLog(s));
    return s;
  }
  function programa(gl, v, f, atributos) {
    const p = gl.createProgram(), u = {};
    gl.attachShader(p, compilar(gl, gl.VERTEX_SHADER, v));
    gl.attachShader(p, compilar(gl, gl.FRAGMENT_SHADER, f));
    for (const n in atributos) gl.bindAttribLocation(p, atributos[n], n);
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa: ' + gl.getProgramInfoLog(p));
    for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }
  const TIPOS = { Int8: 0x1400, Uint8: 0x1401, Int16: 0x1402, Uint16: 0x1403, Int32: 0x1404, Uint32: 0x1405, Float32: 0x1406 };

  // Uno por mapa. fuentes: capas de extrusión cuyos edificios cuentan ({ capaML, fuente }).
  function crear(mapa, gl) {
    const est = { listo: false, error: null, ms: 0, veces: 0, dibujos: 0 };
    const fuentes = new Map();
    const ids = new WeakMap();
    let sig = 0, ultimo = -1e9, prAlto = null, prHito = null, prAgua = null, prCielo = null, prPiso = null, vao = null, vaoVacio = null, vaoPiso = null, mapas = [], solAhora = [0, 0, 0];
    const idDe = (o) => { if (!ids.has(o)) ids.set(o, ++sig); return ids.get(o); };
    const m32 = new Float32Array(16), mojaGL = new Float32Array(MOJA_MAX * 3);

    function textura(px, filtro, conProf) {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texStorage2D(gl.TEXTURE_2D, filtro === gl.LINEAR_MIPMAP_LINEAR ? Math.log2(px) + 1 : 1, gl.RGBA8, px, px);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filtro);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const f = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, f);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      let prof = null;
      if (conProf) {
        prof = gl.createRenderbuffer();
        gl.bindRenderbuffer(gl.RENDERBUFFER, prof);
        gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, px, px);
        gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, prof);
        gl.bindRenderbuffer(gl.RENDERBUFFER, null);
      }
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('no se pudo armar el mapa de alturas');
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      return { t, f, prof };
    }
    function iniciar() {
      const movil = raiz.matchMedia && raiz.matchMedia('(max-width: 600px), (pointer: coarse)').matches;
      prAlto = programa(gl, ALTO_V, ALTO_F, { a_pos: 0, a_height: 1, a_color: 2 });
      prHito = programa(gl, HITO_V, HITO_F, { a_pos: 0 });
      prAgua = programa(gl, AGUA_V, AGUA_F, { a_pos: 0 });
      prCielo = programa(gl, TODO_V, cieloF(movil ? 56 : 104), {});
      prPiso = programa(gl, PISO_V, PISO_F, { a_pos3d: 0 });
      vao = gl.createVertexArray(); vaoVacio = gl.createVertexArray(); vaoPiso = gl.createVertexArray();
      mapas = CASCADAS.map((c) => {
        const px = movil ? PX_MOVIL : c.px;
        return { lado: c.lado, px, alto: textura(px, gl.LINEAR, true), cielo: textura(px, gl.LINEAR_MIPMAP_LINEAR), org: [0, 0], S: 1, clave: '' };
      });
      gl.bindTexture(gl.TEXTURE_2D, null);
    }
    function fallar(e) { est.error = String(e && e.message || e); est.listo = false; }
    function soltar() {
      if (!prAlto) return;
      for (const p of [prAlto, prHito, prAgua, prCielo, prPiso]) if (p) gl.deleteProgram(p.p);
      for (const v of [vao, vaoVacio, vaoPiso]) if (v) gl.deleteVertexArray(v);
      for (const m of mapas) for (const x of [m.alto, m.cielo]) { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.f); if (x.prof) gl.deleteRenderbuffer(x.prof); }
      prAlto = null; mapas = []; est.listo = false;
    }

    function piezas() {
      const r = [], s = mapa.style, tms = s.tileManagers || s.sourceCaches || {};
      for (const { capaML, fuente } of fuentes.values()) {
        const capa = s.getLayer ? s.getLayer(capaML) : mapa.getLayer(capaML), tm = tms[fuente];
        if (!capa || !tm || mapa.getLayoutProperty(capaML, 'visibility') === 'none') continue;
        for (const coord of tm.getVisibleCoordinates()) {
          const tile = tm.getTile(coord), b = tile && tile.getBucket(capa);
          if (!b || !b.layoutVertexBuffer || !b.indexBuffer) continue;
          let alto = null, tinta = null;
          for (const vb of b.programConfigurations.get(capa.id).getPaintVertexBuffers()) {
            const n = vb.attributes[0] && vb.attributes[0].name;
            if (n === 'a_height') alto = vb; else if (n === 'a_color') tinta = vb;
          }
          if (alto) r.push({ c: coord.canonical, wrap: coord.wrap || 0, b, alto, tinta, id: idDe(alto) + (tinta ? '.' + idDe(tinta) : '') });
        }
      }
      return r;
    }
    // Las teselas de agua que MapLibre ya tiene (capa «agua-espejo», que no pinta nada).
    function aguas() {
      const r = [], s = mapa.style, capa = s.getLayer ? s.getLayer(AGUA) : null, tm = capa && (s.tileManagers || s.sourceCaches || {}).osm;
      if (!tm) return r;
      for (const coord of tm.getVisibleCoordinates()) {
        const tile = tm.getTile(coord), b = tile && tile.getBucket(capa);
        if (b && b.layoutVertexBuffer && b.indexBuffer && b.segments) r.push({ c: coord.canonical, wrap: coord.wrap || 0, b, id: idDe(b) });
      }
      return r;
    }
    function atributo(vb, nombre, i, desde) {
      const a = vb.attributes.find((x) => x.name === nombre);
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, a.components, TIPOS[a.type], false, vb.itemSize, a.offset + vb.itemSize * desde);
    }

    // Antes del cuadro. cam: suelo bajo la cámara en Mercator; sol: { altura, azimut }.
    function componer(cam, sol) {
      if (est.error) return;
      try {
        if (!prAlto) iniciar();
        const ps = piezas();
        if (!ps.length) return;
        const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * cam.y))) / RAD, merc = 1 / (CIRC * Math.cos(lat * RAD));
        const alt = Math.round(sol.altura * 2) / 2, az = Math.round(sol.azimut * 2) / 2 * RAD;
        solAhora = alt >= ALTURA_MIN_SOL ? [Math.sin(az), -Math.cos(az), Math.tan(alt * RAD)] : [0, 0, 0];
        const hs = [];
        for (const f of api.modelos.values()) hs.push(...f());
        const as = aguas();
        const firma = ps.map((p) => p.id).concat(hs.map((h) => h.id), as.map((a) => 'a' + a.id)).join(',') + '|' + solAhora.map((v) => v.toFixed(3)).join(',');
        const pend = mapas.map((m) => { const S = m.lado * merc, org = origen(cam.x, cam.y, mapa.getBearing(), S); return { m, S, org, clave: org.join(',') + '|' + firma }; }).filter((p) => p.clave !== p.m.clave);
        if (!pend.length) return;
        const ahora = performance.now();
        if (est.listo && ahora - ultimo < 200) { mapa.triggerRepaint(); return; }
        ultimo = ahora;
        // Uno por cuadro: el fino primero; el otro, en el cuadro siguiente.
        rehacer(pend[0], ps, hs, as);
        if (pend.length > 1) { if (est.listo) { ultimo = -1e9; mapa.triggerRepaint(); } else for (const p of pend.slice(1)) rehacer(p, ps, hs, as); }
        est.listo = true;
        est.veces++;
        est.ms = performance.now() - ahora;
      } catch (e) { fallar(e); }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER, null);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, null);
    }
    function rehacer({ m, S, org, clave }, ps, hs, as) {
      gl.disable(gl.SCISSOR_TEST); gl.disable(gl.DEPTH_TEST); gl.disable(gl.STENCIL_TEST); gl.disable(gl.CULL_FACE);
      gl.colorMask(true, true, true, true);
      gl.viewport(0, 0, m.px, m.px);
      // 1. Altos vistos desde arriba: donde se cruzan dos piezas queda la más alta.
      gl.bindFramebuffer(gl.FRAMEBUFFER, m.alto.f);
      gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(true); gl.depthRange(0, 1);
      gl.clearColor(0, 0, 0, 0); gl.clearDepth(1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.disable(gl.BLEND);
      gl.useProgram(prAlto.p);
      gl.bindVertexArray(vao);
      for (const p of ps) {
        const n = 2 ** p.c.z, x0 = (p.c.x / n + p.wrap - org[0]) / S, y0 = (p.c.y / n - org[1]) / S, k = 1 / (n * S);
        if (x0 > 1 || y0 > 1 || x0 + k < 0 || y0 + k < 0) continue;
        gl.uniform3f(prAlto.u.u_uv, k / EXT, x0, y0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, p.b.indexBuffer.buffer);
        for (const g of p.b.segments.get()) {
          gl.bindBuffer(gl.ARRAY_BUFFER, p.b.layoutVertexBuffer.buffer);
          atributo(p.b.layoutVertexBuffer, 'a_pos', 0, g.vertexOffset);
          gl.bindBuffer(gl.ARRAY_BUFFER, p.alto.buffer);
          atributo(p.alto, 'a_height', 1, g.vertexOffset);
          if (p.tinta) { gl.bindBuffer(gl.ARRAY_BUFFER, p.tinta.buffer); atributo(p.tinta, 'a_color', 2, g.vertexOffset); }
          else { gl.disableVertexAttribArray(2); gl.vertexAttrib2f(2, 0, 0); }
          gl.drawElements(gl.TRIANGLES, g.primitiveLength * 3, gl.UNSIGNED_SHORT, g.primitiveOffset * 6);
        }
      }
      gl.useProgram(prHito.p);
      for (const h of hs) {
        const x0 = (h.x - org[0]) / S, y0 = (h.y - org[1]) / S, margen = 300 * h.s / S;
        if (x0 > 1 + margen || y0 > 1 + margen || x0 < -margen || y0 < -margen) continue;
        gl.uniform3f(prHito.u.u_uv, h.s / S, x0, y0);
        for (const q of h.partes) { gl.bindVertexArray(q.vao); gl.drawElements(gl.TRIANGLES, q.n, q.tipo, 0); }
      }
      gl.useProgram(prAgua.p);
      gl.bindVertexArray(vao);
      gl.disableVertexAttribArray(1); gl.disableVertexAttribArray(2);
      for (const a of as) {
        const n = 2 ** a.c.z, x0 = (a.c.x / n + a.wrap - org[0]) / S, y0 = (a.c.y / n - org[1]) / S, k = 1 / (n * S);
        if (x0 > 1 || y0 > 1 || x0 + k < 0 || y0 + k < 0) continue;
        gl.uniform3f(prAgua.u.u_uv, k / EXT, x0, y0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, a.b.indexBuffer.buffer);
        for (const g of a.b.segments.get()) {
          gl.bindBuffer(gl.ARRAY_BUFFER, a.b.layoutVertexBuffer.buffer);
          atributo(a.b.layoutVertexBuffer, 'a_pos', 0, g.vertexOffset);
          gl.drawElements(gl.TRIANGLES, g.primitiveLength * 3, gl.UNSIGNED_SHORT, g.primitiveOffset * 6);
        }
      }
      // 2. El cielo y la sombra, en una sola pasada.
      gl.disable(gl.DEPTH_TEST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, m.cielo.f);
      gl.useProgram(prCielo.p);
      gl.bindVertexArray(vaoVacio);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, m.alto.t);
      gl.uniform1i(prCielo.u.u_alto, 0);
      gl.uniform1f(prCielo.u.u_lado, m.lado);
      gl.uniform3fv(prCielo.u.u_sol, solAhora);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.bindTexture(gl.TEXTURE_2D, m.cielo.t);
      gl.generateMipmap(gl.TEXTURE_2D);
      Object.assign(m, { S, org, clave });
    }

    // Pone los uniformes de GLSL en el programa en uso (unidades 6 y 7).
    function usar(loc, cam) {
      const si = est.listo && !est.error;
      gl.uniform1f(loc.u_tap, si ? 1 : 0);
      const lm = loc.u_moja || loc['u_moja[0]'];
      if (lm) {
        const s = 1 / (CIRC * Math.cos(Math.atan(Math.sinh(Math.PI * (1 - 2 * cam.y)))));
        const cerca = api.lluvia.map((q) => [(q.x - cam.x) / s, (q.y - cam.y) / s, q.f]).filter((q) => Math.hypot(q[0], q[1]) < 12000)
          .sort((a, b) => Math.hypot(a[0], a[1]) - Math.hypot(b[0], b[1])).slice(0, MOJA_MAX);
        mojaGL.fill(0);
        cerca.forEach((q, i) => mojaGL.set(q, i * 3));
        gl.uniform3fv(lm, mojaGL);
        gl.uniform1f(loc.u_nmoja, cerca.length);
      }
      gl.uniform1i(loc.u_tapC, 6);
      gl.uniform1i(loc.u_tapL, 7);
      if (loc.u_tapA) gl.uniform1i(loc.u_tapA, 8);
      if (!si) return;
      const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * cam.y))) / RAD, merc = 1 / (CIRC * Math.cos(lat * RAD));
      mapas.forEach((m, i) => {
        gl.activeTexture(gl.TEXTURE6 + i);
        gl.bindTexture(gl.TEXTURE_2D, m.cielo.t);
        gl.uniform3f(i ? loc.u_tapUL : loc.u_tapUC, merc / m.S, (cam.x - m.org[0]) / m.S, (cam.y - m.org[1]) / m.S);
      });
      if (loc.u_tapA) { gl.activeTexture(gl.TEXTURE8); gl.bindTexture(gl.TEXTURE_2D, mapas[0].alto.t); }
      if (loc.u_tapB) { gl.uniform1i(loc.u_tapB, 9); gl.activeTexture(gl.TEXTURE9); gl.bindTexture(gl.TEXTURE_2D, mapas[1].alto.t); }
      gl.activeTexture(gl.TEXTURE0);
    }

    // La capa del piso, justo antes de los edificios.
    const capaPiso = {
      id: 'cielo-tapado-piso', type: 'custom', renderingMode: '2d', minzoom: 14.5,
      render(glr, args) {
        const ter = mapa.terrain, tm = ter && (ter.tileManager || ter.sourceCache);
        if (est.error || !est.listo || !tm || !tm.getRenderableTiles || !ter.getTerrainMesh) return;
        try {
          const cam = api.camara(), z = mapa.getZoom();
          gl.useProgram(prPiso.p);
          usar(prPiso.u, cam);
          gl.uniform1f(prPiso.u.u_fuerza, api.fuerzaPiso * Math.min(1, Math.max(0, (z - 14.5) / 0.7)));
          gl.uniform1i(prPiso.u.u_terrain, 3);
          gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(false);
          const r = mapa.painter && mapa.painter.depthRangeFor3D;
          gl.depthRange(r ? r[0] : 0, r ? r[1] : 1);
          gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(-1, -2);
          gl.disable(gl.STENCIL_TEST);
          gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK); gl.frontFace(gl.CCW);
          gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.SRC_ALPHA, gl.ZERO, gl.ONE);
          const h = api.cielo, u = prPiso.u, ns = Math.hypot(1, solAhora[2]) || 1;
          gl.uniform3fv(u.u_bruma, h.bruma.slice(0, 3));
          gl.uniform3fv(u.u_alto_cielo, h.alto);
          gl.uniform4f(u.u_sol, solAhora[0] / ns, solAhora[1] / ns, solAhora[2] / ns, solAhora[2] > 0 ? api.cielo.brillo : 0);
          gl.uniform1f(u.u_camara_alto, mapa.transform.getCameraAltitude ? mapa.transform.getCameraAltitude() : 300);
          gl.uniform1f(u.u_sombraLejos, solAhora[2] > 0 ? api.sombraLejos : 0);
          const mLado = mapas[0].lado;
          gl.uniform1f(u.u_ladoC, mLado);
          gl.uniform2f(u.u_ola, (mapas[0].org[0] / mapas[0].S * mLado) % 1024, (mapas[0].org[1] / mapas[0].S * mLado) % 1024);
          gl.bindVertexArray(vaoPiso);
          const lejos = mapas[1], falda = ter.getMeshFrameDelta ? ter.getMeshFrameDelta(z) : 0;
          est.dibujos = 0;
          for (const tile of tm.getRenderableTiles()) {
            const id = tile.tileID, c = id.canonical, n = 2 ** c.z;
            const x0 = (c.x / n + (id.wrap || 0) - lejos.org[0]) / lejos.S, y0 = (c.y / n - lejos.org[1]) / lejos.S, k = 1 / (n * lejos.S);
            if (x0 > 1 || y0 > 1 || x0 + k < 0 || y0 + k < 0) continue;
            const malla = ter.getTerrainMesh(id), td = ter.getTerrainData(id);
            const pd = mapa.transform.getProjectionData({ overscaledTileID: id, applyTerrainMatrix: false, applyGlobeMatrix: true });
            m32.set(pd.mainMatrix);
            gl.uniformMatrix4fv(prPiso.u.u_matriz, false, m32);
            gl.activeTexture(gl.TEXTURE3);
            gl.bindTexture(gl.TEXTURE_2D, td.texture);
            gl.uniform1f(prPiso.u.u_terrain_dim, td.u_terrain_dim);
            m32.set(td.u_terrain_matrix);
            gl.uniformMatrix4fv(prPiso.u.u_terrain_matrix, false, m32);
            gl.uniform4fv(prPiso.u.u_terrain_unpack, td.u_terrain_unpack);
            gl.uniform1f(prPiso.u.u_terrain_exaggeration, td.u_terrain_exaggeration);
            gl.uniform1f(prPiso.u.u_falda, falda);
            const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (c.y + 0.5) / n))) / RAD;
            gl.uniform1f(prPiso.u.u_unidades_m, EXT * n / (CIRC * Math.cos(lat * RAD)));
            gl.uniform2f(prPiso.u.u_camara, (cam.x * n - c.x) * EXT, (cam.y * n - c.y) * EXT);
            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, malla.indexBuffer.buffer);
            for (const g of malla.segments.get()) {
              gl.bindBuffer(gl.ARRAY_BUFFER, malla.vertexBuffer.buffer);
              atributo(malla.vertexBuffer, 'a_pos3d', 0, g.vertexOffset);
              gl.drawElements(gl.TRIANGLES, g.primitiveLength * 3, gl.UNSIGNED_SHORT, g.primitiveOffset * 6);
            }
            est.dibujos++;
          }
        } catch (e) { fallar(e); }
        gl.bindVertexArray(null);
        gl.bindBuffer(gl.ARRAY_BUFFER, null);
        gl.disable(gl.POLYGON_OFFSET_FILL);
        gl.disable(gl.CULL_FACE);
        gl.depthRange(0, 1);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.activeTexture(gl.TEXTURE0);
      }
    };

    const api = {
      estado: est, componer, usar, capaPiso, fuerzaPiso: 0.85, sombraLejos: 0.36,
      lluvia: [],                              // pluviómetros con lluvia reciente: { x, y (Mercator), f }
      cielo: { bruma: [0.78, 0.84, 0.9], alto: [0.45, 0.65, 0.85], brillo: 1 },   // lo pone edificios-luz.js en cada cuadro
      AGUA,
      // Otras piezas que cuentan en el mapa de alturas (los hitos): función que las lista.
      modelos: new Map(),
      camara: () => ({ x: 0, y: 0 }),          // la pone edificios-luz.js
      sumar(id, capaML, fuente) { fuentes.set(id, { capaML, fuente }); },
      quitar(id) { fuentes.delete(id); if (!fuentes.size) soltar(); }
    };
    return api;
  }

  const puro = { GLSL, GLSL_VECINO, crear, cieloVisto, origen, mojadas, ALCANCE, CASCADAS, RADIOS, NIVELES };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  raiz.Bogotwin = raiz.Bogotwin || {};
  raiz.Bogotwin.cieloTapado = puro;
})(typeof window !== 'undefined' ? window : globalThis);
