'use strict';
// El acabado de la vista «Cómo se ve»: lo último que le pasa a la imagen antes de los rótulos.
//
// Toma el cuadro ya dibujado (color y profundidad) y, en la GPU:
//   1. Oclusión ambiental: oscurece los rincones que se ven en pantalla (pie de los árboles, encuentro
//      de muros, aleros). La del barrio entero ya la pone cielo-tapado.js; esta es la de cerca.
//   2. Luz volumétrica: con el sol bajo, el aire entre los edificios se enciende donde le da el sol y
//      queda oscuro donde hay sombra. La sombra sale del mapa de alturas (cielo-tapado.js) y la
//      cantidad de aire turbio, del dato de partículas de la hora si lo hay (la forma es estimada).
//   3. Resplandor de lo muy claro: ventanas y postes de noche, el reflejo del sol en un vidrio.
//   4. Desenfoque de movimiento, solo al girar o volar rápido; nunca si el equipo pide menos movimiento.
//   5. Bordes sin escalera (el lienzo va sin suavizado), contraste y color según la hora, y un grano
//      mínimo para que los degradados del cielo no salgan a franjas.
//
// Es solo aspecto: no cambia ningún dato y los rótulos, las troncales y los buses quedan encima, sin
// tocar. Cuesta por píxel, así que obedece a la calidad automática (calidad.js): primero se quitan los
// efectos y después la nitidez. Si algo falla, el mapa sigue como estaba.
(function (raiz) {
  const RAD = Math.PI / 180, CIRC = 40075016.686;
  const deps = () => ({
    cielo: (raiz.Bogotwin && raiz.Bogotwin.cieloHdr) || (typeof module === 'object' && module.exports ? require('./cielo-hdr.js') : null),
    tapado: (raiz.Bogotwin && raiz.Bogotwin.cieloTapado) || (typeof module === 'object' && module.exports ? require('./cielo-tapado.js') : null)
  });
  const { cielo: CIELO, tapado: TAPADO } = deps();
  const suave = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  // Color según la hora: sombras y luces, contraste y saturación. Mediodía limpio, tarde cálida con las
  // sombras frías, noche azul y con más contraste.
  function grado(altura) {
    const noche = 1 - suave(-10, 0, altura), bajo = suave(-6, 4, altura) * (1 - suave(8, 28, altura));
    return {
      sombras: [1 - 0.05 * bajo - 0.05 * noche, 1 - 0.01 * bajo - 0.01 * noche, 1 + 0.06 * bajo + 0.07 * noche],
      luces: [1 + 0.035 * bajo + 0.02 * noche, 1 + 0.005 * bajo, 1 - 0.05 * bajo - 0.03 * noche],
      contraste: 0.16 + 0.1 * bajo + 0.12 * noche,
      saturacion: 1.04 + 0.06 * bajo,
      vineta: 0.1 + 0.08 * noche
    };
  }
  // Cuánta luz volumétrica: sol bajo y aire turbio. Sin dato de aire, un aire limpio.
  const cuantoRayo = (altura, aire, directo) => (directo < 0.75 ? 0 : 1) * suave(-0.5, 2, altura) * (1 - 0.75 * suave(12, 40, altura)) * (0.4 + 1.1 * Math.min(1, Math.max(0, aire || 0)));
  // Desde dónde brilla algo: de día casi nada, de noche una ventana prendida.
  const umbral = (altura) => 0.42 + 0.52 * suave(-7, 3, altura);

  const COMUN = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_prof;
uniform vec3 u_ejeF;
uniform vec3 u_ejeX;
uniform vec3 u_ejeY;
uniform vec2 u_centro;
uniform vec4 u_np;       // cerca, lejos (m), tope de la profundidad 3D
float lejosM(float d) { float z = d / u_np.z * 2.0 - 1.0; return 2.0 * u_np.x * u_np.y / (u_np.x + u_np.y - z * (u_np.y - u_np.x)); }
vec3 rayo(vec2 uv) { vec2 q = uv * 2.0 - 1.0 + u_centro; return u_ejeF + u_ejeX * q.x + u_ejeY * q.y; }
float azarPx(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
`;
  // A media resolución: R lo tapado, G luz del aire, B y A la distancia, para no mezclar lo de cerca con lo de lejos.
  const AIRE_F = COMUN + (TAPADO ? TAPADO.GLSL : 'const float u_tap = 0.0; vec4 leerTapado(vec2 m, vec2 a, vec2 b) { return vec4(1.0, 1.0, 1.0, 0.0); }') + `
uniform vec2 u_px;       // un píxel de esta imagen
uniform vec3 u_S;
uniform float u_rayos;
uniform float u_camh;    // altura de la cámara sobre la calle
uniform float u_focal;   // píxeles por radián
void main() {
  float d = texture(u_prof, v_uv).r;
  bool fondo = d >= u_np.z;
  float z = fondo ? u_np.y : lejosM(d), ao = 0.0, luz = 0.0, r0 = azarPx(gl_FragCoord.xy);
  vec3 D = rayo(v_uv), P = D * z;
  if (!fondo && z < 1500.0) {
    vec3 px = rayo(v_uv + vec2(u_px.x, 0.0)) * lejosM(texture(u_prof, v_uv + vec2(u_px.x, 0.0)).r) - P;
    vec3 mx = P - rayo(v_uv - vec2(u_px.x, 0.0)) * lejosM(texture(u_prof, v_uv - vec2(u_px.x, 0.0)).r);
    vec3 py = rayo(v_uv + vec2(0.0, u_px.y)) * lejosM(texture(u_prof, v_uv + vec2(0.0, u_px.y)).r) - P;
    vec3 my = P - rayo(v_uv - vec2(0.0, u_px.y)) * lejosM(texture(u_prof, v_uv - vec2(0.0, u_px.y)).r);
    vec3 tx = dot(px, px) < dot(mx, mx) ? px : mx, ty = dot(py, py) < dot(my, my) ? py : my;
    vec3 N = normalize(cross(tx, ty));
    // Radio: 3 m de cerca y algo más de lejos, sin pasar de lo que se alcanza a ver.
    float R = 3.0 + z * 0.006, rp = clamp(R / z * u_focal, 3.0, 70.0), R2 = R * R, sesgo = 0.03 + z * 0.0012;
    for (int i = 0; i < 9; i++) {
      float a = (float(i) + r0) * 2.3999632, s = sqrt((float(i) + 0.5 + 0.5 * r0) / 9.5) * rp;
      vec2 q = v_uv + vec2(cos(a), sin(a)) * s * u_px;
      float dq = texture(u_prof, q).r;
      if (dq >= u_np.z) continue;
      vec3 v = rayo(q) * lejosM(dq) - P;
      float vv = dot(v, v), f = max(0.0, 1.0 - vv / R2);
      ao += f * f * max(0.0, dot(v, N) - sesgo) / (sqrt(vv) + 0.02);
    }
    ao = clamp(ao / 9.0 * 3.4, 0.0, 1.0) * (1.0 - smoothstep(700.0, 1500.0, z));
  }
  if (u_rayos > 0.0 && u_tap > 0.5) {
    // Solo el aire de los primeros 70 m sobre la calle, que es donde hay sombras.
    float zu = u_camh > 70.0 ? (D.z < -0.001 ? (u_camh - 70.0) / -D.z : 1e6) : 0.0, fin = min(z, zu + 650.0);
    if (D.z > 0.001) fin = min(fin, (70.0 - u_camh) / D.z);
    if (fin > zu) {
      const int N = 14;
      float dt = (fin - zu) / float(N), t = zu + dt * r0;
      for (int i = 0; i < N; i++, t += dt) {
        vec3 p = D * t;
        luz += 1.0 - smoothstep(-1.5, 2.5, leerTapado(p.xy, vec2(0.0), vec2(0.0)).a * 255.0 - (u_camh + p.z));
      }
      float nu = dot(normalize(D), u_S);
      luz *= dt / 650.0 * (0.06 + 0.1 / pow(1.5625 - 1.25 * nu, 1.5)) * u_rayos;
    }
  }
  float e = clamp(log2(1.0 + z) / 16.0, 0.0, 1.0) * 255.0;
  color = vec4(1.0 - ao, min(luz, 1.0), floor(e) / 255.0, fract(e));
}`;
  // Borra el grano de la muestra sin pasarse de un edificio a otro.
  const LIMPIA_F = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_img;
uniform vec2 u_px;
float dist(vec4 c) { return c.b * 255.0 + c.a; }
void main() {
  vec4 c = texture(u_img, v_uv);
  float d0 = dist(c), w = 1.0; vec2 s = c.rg;
  for (int j = -2; j <= 1; j++) for (int i = -2; i <= 1; i++) {
    vec4 q = textureLod(u_img, v_uv + (vec2(i, j) + 0.5) * u_px, 0.0);
    float k = max(0.0, 1.0 - abs(dist(q) - d0) * 3.0); s += q.rg * k; w += k;
  }
  color = vec4(s / w, c.ba);
}`;
  const BRILLO_F = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_img;
uniform vec2 u_px;
uniform float u_umbral;  // menor que cero: solo achicar o agrandar
vec3 lee(vec2 d) { vec3 c = texture(u_img, v_uv + d * u_px).rgb; if (u_umbral < 0.0) return c; float l = max(c.r, max(c.g, c.b)); return c * smoothstep(u_umbral, u_umbral + 0.22, l); }
void main() {
  vec3 s = lee(vec2(0.0)) * 4.0 + lee(vec2(-1.0, -1.0)) + lee(vec2(1.0, -1.0)) + lee(vec2(-1.0, 1.0)) + lee(vec2(1.0, 1.0));
  color = vec4(s / 8.0, 1.0);
}`;
  // Lo que necesita del cielo y de la bruma de los edificios (edificios-luz.js), que se baja después.
  const finalF = (LUZ) => COMUN + (TAPADO ? TAPADO.GLSL + 'uniform sampler2D u_tapA;\nuniform sampler2D u_tapB;\n#define CON_TAP 1\n' : '') + (LUZ ? LUZ.LUZ_GLSL + CIELO.GLSL + LUZ.BRUMA_GLSL : CIELO.VACIO + 'vec3 brumaCielo(vec3 b, vec2 m, vec2 s, float n) { return b; }') + `
uniform sampler2D u_img;
uniform sampler2D u_aire;
uniform sampler2D u_brillo;
uniform vec2 u_px;
uniform float u_hayAire;
uniform float u_fBrillo;
uniform vec3 u_colorRayo;
uniform vec3 u_gSombras;
uniform vec3 u_gLuces;
uniform vec3 u_g;         // contraste, saturación, viñeta
uniform float u_mueve;    // 0: quieto
uniform vec3 u_antesF;    // la cámara del cuadro anterior
uniform vec3 u_antesX;
uniform vec3 u_antesY;
uniform vec3 u_antesP;    // m entre las dos posiciones
uniform vec4 u_neblina;   // color de la bruma lejana y cuánta
uniform vec2 u_ola;
uniform float u_velo;     // lluvia medida cerca: el aire se cierra
uniform vec3 u_solN;      // hacia el sol en planta y qué tan de noche
float lumi(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
vec3 L(vec2 uv) { return textureLod(u_img, uv, 0.0).rgb; }
// Suaviza el borde en la dirección en que corre (FXAA, versión corta propia).
vec3 borde(vec2 uv) {
  vec3 m = L(uv);
  float a = lumi(L(uv + vec2(-0.5, -0.5) * u_px)), b = lumi(L(uv + vec2(0.5, -0.5) * u_px)), c = lumi(L(uv + vec2(-0.5, 0.5) * u_px)), d = lumi(L(uv + vec2(0.5, 0.5) * u_px)), l = lumi(m);
  float mn = min(l, min(min(a, b), min(c, d))), mx = max(l, max(max(a, b), max(c, d)));
  if (mx - mn < max(0.035, mx * 0.09)) return m;
  vec2 g = vec2((c + d) - (a + b), (a + c) - (b + d));
  g = clamp(vec2(-g.x, g.y) / (min(abs(g.x), abs(g.y)) + max((a + b + c + d) * 0.03, 0.008)), -7.0, 7.0) * u_px;
  vec3 x = 0.5 * (L(uv - g / 6.0) + L(uv + g / 6.0)), y = 0.5 * x + 0.25 * (L(uv - g * 0.5) + L(uv + g * 0.5));
  float ly = lumi(y);
  return ly < mn || ly > mx ? x : y;
}
#ifdef CON_TAP
// Reflejo plano: en el agua quieta y en el piso mojado se ve al revés lo que hay enfrente. Se sigue la
// mirada que rebota, paso a paso, sobre la profundidad de la pantalla. Lo que queda fuera de la pantalla
// no se puede reflejar: ahí queda el cielo, que ya viene puesto (cielo-tapado.js).
float azar2(vec2 p) { p = fract(p * vec2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float onda(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(azar2(i), azar2(i + vec2(1.0, 0.0)), f.x), mix(azar2(i + vec2(0.0, 1.0)), azar2(i + vec2(1.0, 1.0)), f.x), f.y); }
vec3 reflejar(vec3 c, float d) {
  float z = lejosM(d);
  vec3 P = rayo(v_uv) * z;
  if (u_tap < 0.5 || z > 1600.0) return c;
  vec2 uc = P.xy * u_tapUC.x + u_tapUC.yz, ul = P.xy * u_tapUL.x + u_tapUL.yz;
  float agua = mix(textureLod(u_tapB, ul, 0.0).b * tapDentro(ul), textureLod(u_tapA, uc, 0.0).b, tapDentro(uc)), moja = u_nmoja > 0.5 ? 0.13 * mojado(P.xy) : 0.0, cuanto = max(agua, moja);
  if (cuanto < 0.02) return c;
  vec3 px = rayo(v_uv + vec2(u_px.x, 0.0)) * lejosM(texture(u_prof, v_uv + vec2(u_px.x, 0.0)).r) - P, py = rayo(v_uv + vec2(0.0, u_px.y)) * lejosM(texture(u_prof, v_uv + vec2(0.0, u_px.y)).r) - P;
  if (abs(normalize(cross(px, py)).z) < 0.9) return c;
  vec2 q = P.xy + u_ola;
  float fino = 1.0 - smoothstep(60.0, 400.0, z);
  vec3 V = normalize(P), n = normalize(vec3((vec2(onda(q / 1.7), onda(q / 1.7 + 9.0)) - 0.5) * mix(0.10, 0.035, agua) * fino + (vec2(onda(q / 5.3), onda(q / 5.3 + 9.0)) - 0.5) * 0.02, 1.0));
  vec3 R = reflect(V, n); R.z = max(R.z, 0.01);
  float t = 0.4 + z * 0.004, t0 = 0.0, r0 = 0.6 + 0.8 * azarPx(gl_FragCoord.xy);
  vec2 da = vec2(-1.0);
  for (int i = 0; i < 26; i++) {
    vec3 Q = P + R * t * r0;
    float zf = dot(Q, u_ejeF);
    vec2 uv = (vec2(dot(Q, u_ejeX) / dot(u_ejeX, u_ejeX), dot(Q, u_ejeY) / dot(u_ejeY, u_ejeY)) / zf - u_centro) * 0.5 + 0.5;
    if (zf < 0.1 || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) break;
    float dq = texture(u_prof, uv).r, zq = lejosM(dq);
    if (dq < u_np.z && zf > zq && zf - zq < 2.0 + (t - t0) * 1.6 + zq * 0.01) {
      float a = t0, b = t;
      for (int j = 0; j < 5; j++) {
        float m = 0.5 * (a + b); Q = P + R * m * r0; zf = dot(Q, u_ejeF);
        vec2 u2 = (vec2(dot(Q, u_ejeX) / dot(u_ejeX, u_ejeX), dot(Q, u_ejeY) / dot(u_ejeY, u_ejeY)) / zf - u_centro) * 0.5 + 0.5;
        if (zf > lejosM(texture(u_prof, u2).r)) { b = m; uv = u2; } else a = m;
      }
      da = uv; break;
    }
    t0 = t; t *= 1.33;
  }
  if (da.x < 0.0) return c;
  vec2 b = smoothstep(vec2(0.0), vec2(0.07), da) * (1.0 - smoothstep(vec2(0.93), vec2(1.0), da));
  float refleja = mix(0.16, 0.92, pow(1.0 - clamp(-V.z, 0.0, 1.0), 3.0));
  return mix(c, L(da) * mix(vec3(0.8), vec3(0.78, 0.86, 0.84), agua), cuanto * refleja * b.x * b.y);
}
#endif
void main() {
  vec3 c = borde(v_uv);
  float d = 1.0;
  if (u_np.z > 0.0) d = texture(u_prof, v_uv).r;
  if (u_mueve > 0.0) {
    vec3 W = rayo(v_uv) * (d >= u_np.z ? 60000.0 : lejosM(d)) + u_antesP;
    float zf = dot(W, u_antesF);
    if (zf > 0.1) {
      vec2 antes = (vec2(dot(W, u_antesX) / dot(u_antesX, u_antesX), dot(W, u_antesY) / dot(u_antesY, u_antesY)) / zf - u_centro) * 0.5 + 0.5;
      vec2 v = (v_uv - antes) * u_mueve;
      float n = length(v / u_px);
      if (n > 2.5) {
        v *= min(1.0, 14.0 / n) * smoothstep(2.5, 7.0, n);
        float r = azarPx(gl_FragCoord.xy) - 0.5;
        vec3 s = c;
        for (int i = 0; i < 6; i++) s += L(clamp(v_uv + v * ((float(i) + 0.5 + r) / 6.0 - 0.5), vec2(0.0), vec2(1.0)));
        c = s / 7.0;
      }
    }
  }
#ifdef CON_TAP
  if (u_np.z > 0.0 && d < u_np.z) c = reflejar(c, d);
#endif
  if (u_velo > 0.0) {
    float z = d < u_np.z ? lejosM(d) : 20000.0;
    c = mix(c, mix(vec3(0.62, 0.65, 0.68), u_neblina.rgb, 0.4) * (0.35 + 0.65 * smoothstep(0.02, 0.5, u_neblina.g)), u_velo * 0.72 * (1.0 - exp(-z / 1500.0)));
  }
  if (u_neblina.a > 0.0 && d < u_np.z) {
    // Los cerros y la Sabana a lo lejos toman el color del cielo de ese lado, como los edificios.
    vec3 D = rayo(v_uv);
    float z = lejosM(d);
    if (z > 3000.0) c = mix(c, brumaCielo(u_neblina.rgb, D.xy, u_solN.xy, u_solN.z), u_neblina.a * (1.0 - exp(-(z - 3000.0) / 14000.0)));
  }
  if (u_hayAire > 0.5) {
    vec2 a = texture(u_aire, v_uv).rg;
    // Donde ya hay mucha luz, el rincón se nota menos.
    c *= mix(a.r, 1.0, 0.35 * lumi(c));
    vec3 r = u_colorRayo * a.g;
    c = c + (1.0 - c) * 0.42 * (1.0 - exp(-r * 1.4));
  }
  if (u_fBrillo > 0.0) { vec3 b = texture(u_brillo, v_uv).rgb * u_fBrillo; c = 1.0 - (1.0 - c) * (1.0 - clamp(b, 0.0, 1.0)); }
  float l = lumi(c);
  c = mix(vec3(l), c, u_g.y);
  c *= mix(u_gSombras, u_gLuces, smoothstep(0.1, 0.75, l));
  c = clamp(c, 0.0, 1.0);
  c = mix(c, c * c * (3.0 - 2.0 * c), u_g.x);
  vec2 q = v_uv - 0.5;
  c *= 1.0 - u_g.z * smoothstep(0.18, 0.62, dot(q, q) * 1.35);
  color = vec4(c + (azarPx(gl_FragCoord.xy + 17.0) - 0.5) / 255.0, 1.0);
}`;

  // Niveles: 2 todo, 1 sin lo que recorre la profundidad, 0 nada.
  function crear(mapa, gl, op) {
    const est = { listo: false, error: null, profundidad: false, nivel: 2, ms: 0, mueve: 0 };
    const TODO_V = CIELO.TODO_V;
    let pr = null, vao = null, T = null, antes = null, tAntes = 0;
    const quieto = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
    function programa(frag) {
      const p = gl.createProgram(), u = {};
      gl.attachShader(p, CIELO.compilar(gl, gl.VERTEX_SHADER, TODO_V));
      gl.attachShader(p, CIELO.compilar(gl, gl.FRAGMENT_SHADER, frag));
      gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa del acabado: ' + gl.getProgramInfoLog(p));
      for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
      return { p, u };
    }
    function textura(w, h, formato, filtro) {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texStorage2D(gl.TEXTURE_2D, 1, formato, w, h);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filtro); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filtro);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      return t;
    }
    const marco = (t) => { const b = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return b; };
    const pieza = (w, h) => { const t = textura(w, h, gl.RGBA8, gl.LINEAR); return { t, b: marco(t), w, h }; };
    function soltarT() {
      if (!T) return;
      for (const x of [T.color, T.aire, T.limpio, ...T.brillo]) { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.b); }
      if (T.prof) gl.deleteTexture(T.prof);
      T = null;
    }
    function medidas(w, h, conProf) {
      if (T && T.w === w && T.h === h && T.conProf === conProf) return;
      soltarT();
      const color = pieza(w, h), mw = Math.max(1, w >> 1), mh = Math.max(1, h >> 1);
      let prof = null;
      if (conProf) {
      prof = textura(w, h, gl.DEPTH24_STENCIL8, gl.NEAREST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, color.b);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_STENCIL_ATTACHMENT, gl.TEXTURE_2D, prof, 0);
      while (gl.getError()) { /* limpia lo de antes */ }
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, color.b);
      gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.DEPTH_BUFFER_BIT, gl.NEAREST);
      // Hay equipos que no dejan copiar la profundidad del lienzo: ahí van solo los efectos que no la usan.
      if (gl.checkFramebufferStatus(gl.DRAW_FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE || gl.getError()) {
        gl.framebufferTexture2D(gl.DRAW_FRAMEBUFFER, gl.DEPTH_STENCIL_ATTACHMENT, gl.TEXTURE_2D, null, 0);
        gl.deleteTexture(prof); prof = null;
      }
      }
      est.profundidad = !!prof;
      const brillo = [];
      for (let k = 2; k <= 5; k++) brillo.push(pieza(Math.max(1, w >> k), Math.max(1, h >> k)));
      T = { w, h, conProf, color, prof, aire: pieza(prof ? mw : 1, prof ? mh : 1), limpio: pieza(prof ? mw : 1, prof ? mh : 1), brillo };
    }
    const un = (u, n, v) => { if (u[n] == null) return; if (typeof v === 'number') gl.uniform1f(u[n], v); else gl['uniform' + v.length + 'fv'](u[n], v); };
    const pon = (unidad, t) => { gl.activeTexture(gl.TEXTURE0 + unidad); gl.bindTexture(gl.TEXTURE_2D, t); };
    const hacia = (x) => { gl.bindFramebuffer(gl.FRAMEBUFFER, x ? x.b : null); gl.viewport(0, 0, x ? x.w : T.w, x ? x.h : T.h); };
    const dibuja = () => gl.drawArrays(gl.TRIANGLES, 0, 3);

    function render() {
      const nivel = api.nivel();
      est.nivel = nivel;
      if (est.error || !nivel) { antes = null; return; }
      const t0 = performance.now(), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;
      try {
        if (!pr) { pr = { aire: programa(AIRE_F), limpia: programa(LIMPIA_F), brillo: programa(BRILLO_F), final: programa(finalF(raiz.Bogotwin && raiz.Bogotwin.luzEdificios)) }; vao = gl.createVertexArray(); }
        gl.disable(gl.SCISSOR_TEST); gl.disable(gl.DEPTH_TEST); gl.disable(gl.STENCIL_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND);
        gl.colorMask(true, true, true, true); gl.depthMask(true);
        medidas(W, H, nivel > 1);
        const sol = api.sol(), t = mapa.transform, e = CIELO.ejes(t), hondo = nivel > 1 && T.prof;
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, T.color.b);
        gl.blitFramebuffer(0, 0, W, H, 0, 0, W, H, gl.COLOR_BUFFER_BIT | (hondo ? gl.DEPTH_BUFFER_BIT : 0), gl.NEAREST);
        gl.depthMask(false);
        gl.bindVertexArray(vao);
        const ppm = (t._helper && t._helper._pixelPerMeter) || t.pixelsPerMeter, tope = mapa.painter && mapa.painter.depthRangeFor3D;
        const np = [t.height / 50 / ppm, t.farZ / ppm, tope ? tope[1] : 1, 0];
        const camara = (u) => { un(u, 'u_ejeF', e.F); un(u, 'u_ejeX', e.X); un(u, 'u_ejeY', e.Y); un(u, 'u_centro', e.centro); un(u, 'u_np', hondo ? np : [1, 2, 0, 0]); };
        const cam = api.camara(), alt = t.getCameraAltitude ? t.getCameraAltitude() : 300;
        if (hondo) {
          const u = pr.aire.u;
          hacia(T.aire);
          gl.useProgram(pr.aire.p);
          camara(u);
          pon(0, T.prof); gl.uniform1i(u.u_prof, 0);
          un(u, 'u_px', [1 / T.aire.w, 1 / T.aire.h]); un(u, 'u_S', CIELO.haciaSol(sol.altura, sol.azimut));
          un(u, 'u_rayos', cuantoRayo(sol.altura, sol.aire, sol.intensidad)); un(u, 'u_camh', Math.max(1.5, alt - (t.elevation || 0)));
          un(u, 'u_focal', T.aire.h / (2 * Math.tan(t.fov * RAD / 2)));
          if (op.tapado) op.tapado.usar(u, cam); else if (u.u_tap) gl.uniform1f(u.u_tap, 0);
          dibuja();
          hacia(T.limpio);
          gl.useProgram(pr.limpia.p);
          pon(0, T.aire.t); gl.uniform1i(pr.limpia.u.u_img, 0); un(pr.limpia.u, 'u_px', [1 / T.aire.w, 1 / T.aire.h]);
          dibuja();
        }
        // Resplandor: se achica cuatro veces y se vuelve a sumar de chico a grande.
        gl.useProgram(pr.brillo.p);
        gl.uniform1i(pr.brillo.u.u_img, 0);
        let de = T.color;
        T.brillo.forEach((b, i) => { hacia(b); pon(0, de.t); un(pr.brillo.u, 'u_px', i ? [1 / de.w, 1 / de.h] : [1.5 / de.w, 1.5 / de.h]); un(pr.brillo.u, 'u_umbral', i ? -1 : umbral(sol.altura)); dibuja(); de = b; });
        gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
        for (let i = T.brillo.length - 2; i >= 0; i--) { const b = T.brillo[i + 1]; hacia(T.brillo[i]); pon(0, b.t); un(pr.brillo.u, 'u_px', [1 / b.w, 1 / b.h]); dibuja(); }
        gl.disable(gl.BLEND);
        // Todo junto, de vuelta a la pantalla.
        const u = pr.final.u, g = grado(sol.altura), h = api.hora();
        hacia(null);
        gl.useProgram(pr.final.p);
        camara(u);
        pon(0, T.color.t); gl.uniform1i(u.u_img, 0);
        pon(1, hondo ? T.prof : T.color.t); gl.uniform1i(u.u_prof, 1);
        pon(2, T.limpio.t); gl.uniform1i(u.u_aire, 2);
        pon(3, T.brillo[0].t); gl.uniform1i(u.u_brillo, 3);
        un(u, 'u_px', [1 / W, 1 / H]); un(u, 'u_hayAire', hondo ? 1 : 0); un(u, 'u_fBrillo', 0.16 + 0.42 * (1 - suave(-7, 3, sol.altura)));
        const LE = raiz.Bogotwin && raiz.Bogotwin.luzEdificios, nb = api.bruma();
        if (LE && hondo) { if (op.cielo) op.cielo.usar(u); un(u, 'u_neblina', [...nb, 0.85]); un(u, 'u_solN', [...LE.haciaSol(sol.azimut), LE.deNoche(sol.altura)]); } else un(u, 'u_neblina', [0, 0, 0, 0]);
        const cs = h ? h.sol : [1, 0.9, 0.7], m = Math.max(cs[0], cs[1], cs[2], 1e-3);
        un(u, 'u_colorRayo', cs.map((v) => v / m));
        un(u, 'u_gSombras', g.sombras); un(u, 'u_gLuces', g.luces); un(u, 'u_g', [g.contraste, g.saturacion, g.vineta]);
        // Movimiento: lo que recorrió cada punto desde el cuadro anterior, por la parte del tiempo que
        // tendría abierto el obturador (media sesentava de segundo).
        const ahora = performance.now(), ms = ahora - tAntes, k = 1 / (CIRC * Math.cos(t.center.lat * RAD));
        let mueve = 0;
        if (hondo && antes && !quieto && ms < 120) {
          const dp = [(cam.x - antes.x) / k, (cam.y - antes.y) / k, alt - antes.alt];
          const gira = Math.hypot(e.F[0] - antes.e.F[0], e.F[1] - antes.e.F[1], e.F[2] - antes.e.F[2]);
          if ((gira > 1e-4 || Math.hypot(...dp) > 1e-3) && gira < 0.5) {
            mueve = Math.min(1, 9 / Math.max(1, ms));
            un(u, 'u_antesF', antes.e.F); un(u, 'u_antesX', antes.e.X); un(u, 'u_antesY', antes.e.Y); un(u, 'u_antesP', dp);
          }
        }
        est.mueve = mueve;
        un(u, 'u_mueve', mueve);
        un(u, 'u_velo', hondo ? api.lluvia(cam) : 0);
        un(u, 'u_ola', [(cam.x / k) % 1024, (cam.y / k) % 1024]);
        if (op.tapado) { op.tapado.usar(u, cam); if (!hondo && u.u_tap) gl.uniform1f(u.u_tap, 0); }
        antes = { x: cam.x, y: cam.y, alt, e }; tAntes = ahora;
        dibuja();
        for (let i = 3; i >= 0; i--) pon(i, null);
        gl.bindVertexArray(null);
        gl.enable(gl.BLEND);
        est.listo = true;
        // Que el último cuadro de un movimiento no se quede corrido.
        if (mueve && !mapa.isMoving()) mapa.triggerRepaint();
      } catch (x) {
        est.error = String(x && x.message || x); est.listo = false;
        gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindVertexArray(null); gl.viewport(0, 0, W, H);
      }
      est.ms = performance.now() - t0;
    }
    const alParar = () => { if (est.mueve) mapa.triggerRepaint(); };
    const capa = {
      id: 'acabado', type: 'custom', renderingMode: '3d',
      onAdd() { mapa.on('moveend', alParar); },
      onRemove() { mapa.off('moveend', alParar); soltar(); },
      render
    };
    function soltar() {
      soltarT();
      if (pr) for (const k in pr) gl.deleteProgram(pr[k].p);
      if (vao) gl.deleteVertexArray(vao);
      pr = null; vao = null; antes = null; est.listo = false;
    }
    const api = {
      capa, estado: est, soltar,
      camara: op.camara, sol: op.sol, hora: op.hora || (() => null), bruma: op.bruma || (() => [0.78, 0.84, 0.9]),
      lluvia: op.lluvia || (() => 0),
      nivel: () => { const C = raiz.Bogotwin && raiz.Bogotwin.calidad; return C && C.efectos ? C.efectos() : 2; }
    };
    return api;
  }

  const puro = { crear, grado, cuantoRayo, umbral, finalF, AIRE_F };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  raiz.Bogotwin = raiz.Bogotwin || {};
  raiz.Bogotwin.acabado = puro;
})(typeof window !== 'undefined' ? window : globalThis);
