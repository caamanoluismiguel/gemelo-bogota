'use strict';
// El cielo de la vista 3D «Cómo se ve»: calculado con el sol de cada hora y en alto rango (HDR).
//
// En vez de un degradado de dos colores, aquí se suma lo que el aire dispersa a lo largo de cada
// mirada (dispersión de Rayleigh, de Mie y ozono, con la Tierra redonda y el ojo a 2.620 m, la altura
// de Bogotá). El azul del mediodía, el naranja del ocaso y la franja del crepúsculo salen de esa
// cuenta con la posición real del sol. No es una foto.
//   Calculado: el color del aire. De fuente: cuántas nubes hay, si se mira «Ahora» y el aeropuerto
//   reporta. Supuesto: la forma y el lugar de cada nube, el resplandor de la ciudad de noche.
//
// Se guarda en un mapa chico de 256 × 128 (cielo entero, valores mayores que 1) que además alumbra:
// los vidrios, el agua y el piso mojado reflejan ese mismo cielo, más borroso mientras más áspera es
// la superficie (niveles del mapa). Se rehace solo cuando cambia el sol o las nubes; en los demás
// cuadros solo se lee. Las nubes que se ven se dibujan con todo el detalle en la pantalla.
//
// Si el equipo no puede con texturas de punto flotante o algo falla, queda el cielo de MapLibre.
(function (raiz) {
  const RAD = Math.PI / 180;
  // ── La atmósfera (metros). La misma cuenta está abajo en el sombreador ──
  const RT = 6371e3, RA = 6451e3, OJO = 2620;
  const BR = [5.802e-6, 13.558e-6, 33.1e-6], BM = 3.996e-6, BMA = 4.4e-6, BO = [0.65e-6, 1.881e-6, 0.085e-6];
  const FUERZA = 20;
  const densidad = (h) => [Math.exp(-h / 8500), Math.exp(-h / 1200), Math.max(0, 1 - Math.abs(h - 25e3) / 15e3)];
  const salida = (r, mu, R) => -r * mu + Math.sqrt(Math.max(0, r * r * (mu * mu - 1) + R * R));
  // Cuánta luz del sol llega a un punto a radio r (tres colores). mu: coseno entre el cenit y el sol.
  function luzSolar(r, mu, mie) {
    const t = salida(r, mu, RA), od = [0, 0, 0], N = 8;
    for (let i = 0; i < N; i++) {
      const s = t * ((i + 0.5) / N) ** 2, ds = t * (((i + 1) / N) ** 2 - (i / N) ** 2);
      const d = densidad(Math.max(0, Math.sqrt(r * r + s * s + 2 * r * s * mu) - RT));
      for (let k = 0; k < 3; k++) od[k] += (d[0] * BR[k] + d[1] * BMA * mie + d[2] * BO[k]) * ds;
    }
    const tapa = Math.min(1, Math.max(0, (mu + Math.sqrt(Math.max(0, 1 - (RT / r) ** 2))) * 60 + 0.5));
    return od.map((v) => Math.exp(-v) * tapa);
  }
  const haciaSol = (altura, azimut) => { const h = altura * RAD, a = azimut * RAD; return [Math.sin(a) * Math.cos(h), -Math.cos(a) * Math.cos(h), Math.sin(h)]; };
  // Luz del aire en una dirección (x al este, y al sur, z arriba).
  function radiancia(D, S, mie) {
    const z = Math.max(0, D[2]), r0 = RT + OJO, t = salida(r0, z, RA), N = 16, nu = D[0] * S[0] + D[1] * S[1] + D[2] * S[2], g = 0.76;
    const fR = 3 / (16 * Math.PI) * (1 + nu * nu);
    const fM = 3 / (8 * Math.PI) * (1 - g * g) * (1 + nu * nu) / ((2 + g * g) * Math.max(1e-4, 1 + g * g - 2 * g * nu) ** 1.5);
    const L = [0, 0, 0], od = [0, 0, 0], varias = 0.085 * Math.min(1, Math.max(0, (S[2] + 0.2) / 0.5)) ** 1.3;
    for (let i = 0; i < N; i++) {
      const s = t * ((i + 0.5) / N) ** 2, ds = t * (((i + 1) / N) ** 2 - (i / N) ** 2);
      const r = Math.sqrt(r0 * r0 + s * s + 2 * r0 * s * z), d = densidad(r - RT), T = luzSolar(r, (r0 * S[2] + s * nu) / r, mie);
      for (let k = 0; k < 3; k++) {
        const e = d[0] * BR[k] + d[1] * BMA * mie + d[2] * BO[k], pasa = Math.exp(-od[k] - e * ds * 0.5);
        L[k] += pasa * (d[0] * BR[k] * (fR * T[k] + varias * (0.3 + 0.7 * T[k])) + d[1] * BM * mie * (fM * T[k] + varias * (0.3 + 0.7 * T[k]))) * ds;
        od[k] += e * ds;
      }
    }
    return L.map((v) => v * FUERZA);
  }
  const lum = (c) => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
  const escalon = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
  // Lo que depende solo de la hora: color del sol, luz media del cielo y exposición (el ojo se
  // acostumbra a la penumbra, pero no del todo: el crepúsculo se ve más oscuro que el día).
  function hora(altura, azimut, aire) {
    const mie = 1 + 2.5 * Math.min(1, Math.max(0, Number(aire) || 0));
    const S = haciaSol(altura, azimut), dirs = [[0, 0, 1], [0.9, 0, 0.43], [-0.9, 0, 0.43], [0, 0.9, 0.43], [0, -0.9, 0.43]];
    const amb = [0, 0, 0];
    for (const d of dirs) radiancia(d, S, mie).forEach((v, k) => { amb[k] += v / dirs.length; });
    const sol = luzSolar(RT + OJO, S[2], mie).map((v) => v * 1.5), solNube = luzSolar(RT + OJO + 1600, S[2], mie).map((v) => v * 1.5);
    const k = 0.05 + 0.13 * escalon(-7, 12, altura);
    return { S, mie, amb, sol, solNube, exposicion: k / (Math.max(0, lum(amb)) ** 0.78 + 0.004), noche: 1 - escalon(-13, -4, altura) };
  }
  // De luz a color de pantalla: curva de película (más contraste en lo oscuro, lo claro no se corta).
  const curva = (x) => Math.min(1, Math.max(0, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))) ** (1 / 2.2);

  // Nubes: parte del cielo tapada (0 a 1). «Ahora» sale del reporte del aeropuerto; a otra hora no hay
  // dato y va un cielo con pocas nubes (supuesto).
  const COBERTURA = { despejado: 0.28, nubes: 0.6, cubierto: 1, sinDato: 0.45 };
  const cobertura = (clave, ahora) => (ahora && clave in COBERTURA ? COBERTURA[clave] : COBERTURA.sinDato);

  // ── Ruido que se repite sin costura (procedural), una sola textura para todo ─────
  // R: ondas suaves en varias escalas; G: grumos (celdas); B: grano fino; A: azar puro.
  const LADO_RUIDO = 256;
  function ruido(n) {
    let s = 20261227;
    const azar = () => { s = (Math.imul(s, 1103515245) + 12345) >>> 0; return s / 4294967296; };
    const suaviza = (t) => t * t * t * (t * (t * 6 - 15) + 10);
    function ondas(f) {
      const gx = new Float32Array(f * f), gy = new Float32Array(f * f), r = new Float32Array(n * n);
      for (let i = 0; i < f * f; i++) { const a = azar() * 6.2831853; gx[i] = Math.cos(a); gy[i] = Math.sin(a); }
      for (let y = 0; y < n; y++) {
        const v = y / n * f, j = Math.floor(v), dv = v - j, sv = suaviza(dv), j0 = (j % f) * f, j1 = ((j + 1) % f) * f;
        for (let x = 0; x < n; x++) {
          const u = x / n * f, i = Math.floor(u), du = u - i, su = suaviza(du), i0 = i % f, i1 = (i + 1) % f;
          const a = gx[j0 + i0] * du + gy[j0 + i0] * dv, b = gx[j0 + i1] * (du - 1) + gy[j0 + i1] * dv;
          const c = gx[j1 + i0] * du + gy[j1 + i0] * (dv - 1), d = gx[j1 + i1] * (du - 1) + gy[j1 + i1] * (dv - 1);
          r[y * n + x] = (a + (b - a) * su) * (1 - sv) + (c + (d - c) * su) * sv;
        }
      }
      return r;
    }
    function celdas(f) {
      const p = new Float32Array(f * f * 2), r = new Float32Array(n * n);
      for (let i = 0; i < p.length; i++) p[i] = azar();
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const u = x / n * f, v = y / n * f, i = Math.floor(u), j = Math.floor(v);
        let d = 9;
        for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) {
          const q = (((j + b + f) % f) * f + (i + a + f) % f) * 2, dx = i + a + p[q] - u, dy = j + b + p[q + 1] - v, e = dx * dx + dy * dy;
          if (e < d) d = e;
        }
        r[y * n + x] = Math.max(0, 1 - Math.sqrt(d));
      }
      return r;
    }
    function suma(capas) {
      const r = new Float32Array(n * n);
      for (const [c, w] of capas) for (let i = 0; i < r.length; i++) r[i] += c[i] * w;
      let a = Infinity, b = -Infinity;
      for (const v of r) { if (v < a) a = v; if (v > b) b = v; }
      for (let i = 0; i < r.length; i++) r[i] = (r[i] - a) / (b - a);
      return r;
    }
    const R = suma([[ondas(4), 1], [ondas(8), 0.5], [ondas(16), 0.25], [ondas(32), 0.125], [ondas(64), 0.06]]);
    const G = suma([[celdas(8), 0.62], [celdas(16), 0.25], [celdas(32), 0.13]]);
    const F = suma([[ondas(32), 1], [ondas(64), 0.7], [celdas(64), 0.5]]);
    const px = new Uint8Array(n * n * 4);
    for (let i = 0; i < n * n; i++) { px[i * 4] = R[i] * 255; px[i * 4 + 1] = G[i] * 255; px[i * 4 + 2] = F[i] * 255; px[i * 4 + 3] = azar() * 255; }
    return px;
  }

  // ── Lo que incluyen los sombreadores que leen el cielo ──────────────────
  const GLSL = `
uniform highp sampler2D u_env;     // el cielo entero, ya expuesto (puede pasar de 1)
uniform float u_con_env;     // 0: no hay cielo calculado
uniform vec3 u_sol3;         // hacia el sol: x al este, y al sur, z arriba
uniform vec3 u_solc;         // color del sol ya expuesto; negro de noche o con el cielo cubierto
vec2 envUV(vec3 d) { float e = asin(clamp(d.z, -1.0, 1.0)) / 1.5707963; return vec2(atan(d.x, -d.y) / 6.2831853, 0.5 + 0.5 * sign(e) * sqrt(abs(e))); }
vec3 cieloEnv(vec3 d, float rugoso) { return textureLod(u_env, envUV(d), rugoso * 6.0).rgb; }
vec3 aPantalla(vec3 x) { return pow(clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0), vec3(1.0 / 2.2)); }
`;
  const VACIO = `
const float u_con_env = 0.0;
const vec3 u_sol3 = vec3(0.0, 0.0, 1.0);
const vec3 u_solc = vec3(0.0);
vec3 cieloEnv(vec3 d, float rugoso) { return vec3(0.0); }
vec3 aPantalla(vec3 x) { return x; }
`;

  const TODO_V = `#version 300 es
out vec2 v_uv;
uniform float u_z;
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); v_uv = p; gl_Position = vec4(p * 2.0 - 1.0, u_z, 1.0); }`;
  const f = (x) => (Number.isInteger(x) ? x.toFixed(1) : String(x));
  const ATM_GLSL = `
const float RT = ${f(RT)}, RA = ${f(RA)};
const vec3 BR = vec3(5.802e-6, 13.558e-6, 33.1e-6), BO = vec3(0.65e-6, 1.881e-6, 0.085e-6);
const float BM = 3.996e-6, BMA = 4.4e-6;
vec3 densidad(float h) { return vec3(exp(-h / 8500.0), exp(-h / 1200.0), max(0.0, 1.0 - abs(h - 25e3) / 15e3)); }
float salida(float r, float mu, float R) { return -r * mu + sqrt(max(0.0, r * r * (mu * mu - 1.0) + R * R)); }
vec3 luzSolar(float r, float mu, float mie) {
  float t = salida(r, mu, RA); vec3 od = vec3(0.0);
  for (int i = 0; i < 8; i++) {
    float a = (float(i) + 0.5) / 8.0, s = t * a * a, ds = t * (2.0 * float(i) + 1.0) / 64.0;
    vec3 d = densidad(max(0.0, sqrt(r * r + s * s + 2.0 * r * s * mu) - RT));
    od += (d.x * BR + d.y * BMA * mie + d.z * BO) * ds;
  }
  return exp(-od) * clamp((mu + sqrt(max(0.0, 1.0 - (RT / r) * (RT / r)))) * 60.0 + 0.5, 0.0, 1.0);
}
vec3 radiancia(vec3 D, vec3 S, float mie) {
  float z = max(D.z, 0.0), r0 = RT + ${f(OJO)}, t = salida(r0, z, RA), nu = dot(D, S), g = 0.76;
  float fR = 0.0596831 * (1.0 + nu * nu), fM = 0.1193662 * (1.0 - g * g) * (1.0 + nu * nu) / ((2.0 + g * g) * pow(max(1e-4, 1.0 + g * g - 2.0 * g * nu), 1.5));
  vec3 L = vec3(0.0), od = vec3(0.0);
  float varias = 0.085 * pow(clamp((S.z + 0.2) / 0.5, 0.0, 1.0), 1.3);
  for (int i = 0; i < 16; i++) {
    float a = (float(i) + 0.5) / 16.0, s = t * a * a, ds = t * (2.0 * float(i) + 1.0) / 256.0;
    float r = sqrt(r0 * r0 + s * s + 2.0 * r0 * s * z);
    vec3 d = densidad(r - RT), T = luzSolar(r, (r0 * S.z + s * nu) / r, mie), e = d.x * BR + d.y * BMA * mie + d.z * BO, v = varias * (0.3 + 0.7 * T);
    L += exp(-od - e * ds * 0.5) * (d.x * BR * (fR * T + v) + d.y * BM * mie * (fM * T + v)) * ds;
    od += e * ds;
  }
  return L * ${f(FUERZA)};
}`;
  // ── Nubes con volumen ───────────────────────────────────────────────
  // Entre 1,3 y 2,5 km sobre la ciudad (supuesto). Cada mirada recorre esa capa y suma cuánta agua
  // encuentra y cuánta luz del sol le llega a través del resto de la nube: por eso tienen panza oscura
  // y borde encendido. Es caro, así que no se hace en cada cuadro: se guarda una sola vez en un mapa
  // de todo el cielo, por franjas, y mirar alrededor solo lo lee.
  // En el mapa: R luz del sol que sale de la nube, G luz del cielo, B aire de por medio, A cuánto tapa.
  const RUIDO3_F = `#version 300 es
precision highp float;
precision highp int;
in vec2 v_uv;
out vec4 color;
uniform float u_w;
vec3 azar(vec3 p, float f) { p = mod(p, f); uvec3 q = uvec3(p) * uvec3(1597334673U, 3812015801U, 2798796415U); q = (q.x ^ q.y ^ q.z) * uvec3(1597334673U, 3812015801U, 2798796415U); q ^= q >> 15U; return vec3(q & 65535U) / 65535.0; }
float ondas(vec3 p, float f) {
  p *= f; vec3 i = floor(p), g = fract(p), u = g * g * g * (g * (g * 6.0 - 15.0) + 10.0); float r = 0.0;
  for (int k = 0; k < 8; k++) { vec3 o = vec3(k & 1, (k >> 1) & 1, k >> 2), w = mix(1.0 - u, u, o); r += w.x * w.y * w.z * dot(azar(i + o, f) * 2.0 - 1.0, g - o); }
  return r;
}
float celdas(vec3 p, float f) {
  p *= f; vec3 i = floor(p), g = fract(p); float d = 1.0;
  for (int k = 0; k < 27; k++) { vec3 o = vec3(k % 3, (k / 3) % 3, k / 9) - 1.0, q = o + azar(i + o, f) - g; d = min(d, dot(q, q)); }
  return 1.0 - sqrt(d);
}
void main() {
  vec3 p = vec3(v_uv, u_w);
  float o = 0.5 + 0.75 * (ondas(p, 4.0) + 0.5 * ondas(p, 8.0) + 0.25 * ondas(p, 16.0));
  float c = 0.6 * celdas(p, 4.0) + 0.27 * celdas(p, 8.0) + 0.13 * celdas(p, 16.0);
  float d = 0.6 * celdas(p, 8.0) + 0.27 * celdas(p, 16.0) + 0.13 * celdas(p, 24.0);
  color = vec4(clamp(mix(o, c, 0.6) * 1.35 - 0.18, 0.0, 1.0), clamp(d, 0.0, 1.0), o, 1.0);
}`;
  const NUBES_F = `#version 300 es
precision highp float;
precision highp sampler3D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_ruido;
uniform sampler3D u_ruido3;
uniform float u_cobertura;
uniform vec2 u_corre;        // km que las ha corrido el viento
uniform vec3 u_S;
const float RK = 6373.6, H0 = 1.3, H1 = 2.5;
float agua(vec3 p, float h, float lod) {
  vec2 q = p.xy + u_corre;
  float w = textureLod(u_ruido, q / 47.0, 0.0).r, b = textureLod(u_ruido, q / 21.0 + 0.3 * w, 0.0).g;
  float c = clamp((0.5 * b + 0.62 * w - 0.95 + 0.72 * u_cobertura) / 0.3, 0.0, 1.0);
  if (c <= 0.0) return 0.0;
  // Panza plana y copete redondo; donde hay más nube, más alta.
  float d = c * 1.15 - 0.95 * pow(h, 1.25), panza = smoothstep(0.0, 0.09, h);
  if (d <= 0.0) return 0.0;
  vec3 v = vec3(q, p.z);
  d -= (1.0 - textureLod(u_ruido3, v / 3.4, lod).r) * 0.62;
  if (d <= 0.0) return 0.0;
  d -= (1.0 - textureLod(u_ruido3, v / 0.95 + 0.13, lod + 1.8).g) * 0.2 * (1.0 - d);
  return clamp(d * 3.2, 0.0, 1.0) * panza;
}
void main() {
  float a = v_uv.x * 6.2831853, e = v_uv.y * v_uv.y * 1.5707963;
  vec3 D = vec3(sin(a) * cos(e), -cos(a) * cos(e), sin(e));
  float b = RK * D.z, t0 = -b + sqrt(b * b + 2.0 * RK * H0 + H0 * H0), t1 = -b + sqrt(b * b + 2.0 * RK * H1 + H1 * H1);
  t1 = min(t1, t0 + 26.0);
  const int N = 96;
  float dt = (t1 - t0) / float(N), T = 1.0, sol = 0.0, cielo = 0.0, aire = 0.0;
  float t = t0 + dt * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  vec3 S = normalize(vec3(u_S.xy, max(u_S.z, 0.12)));
  for (int i = 0; i < N; i++, t += dt) {
    vec3 p = D * t;
    float alt = p.z + dot(p.xy, p.xy) / (2.0 * RK), h = (alt - H0) / (H1 - H0), lod = max(0.0, log2(t / 26.0));
    if (h < 0.0 || h > 1.0) continue;
    float d = agua(vec3(p.xy, alt), h, lod);
    if (d <= 0.002) continue;
    // Cuánta nube hay entre este punto y el sol.
    float od = 0.0, ds = 0.05, s = 0.0;
    for (int k = 0; k < 6; k++) { vec3 q = vec3(p.xy, alt) + S * (s + ds * 0.5); float hq = (q.z - H0) / (H1 - H0); if (hq < 1.0) od += agua(q, clamp(hq, 0.0, 1.0), lod + 0.3 * float(k)) * ds; s += ds; ds *= 1.75; }
    float luz = 0.62 * exp(-od * 11.0) + 0.27 * exp(-od * 3.2) + 0.11 * exp(-od * 0.9);
    luz *= 1.0 - 0.45 * exp(-d * 5.0 - h);              // el borde fino dispersa menos hacia acá
    float pasa = exp(-d * dt * 13.0), pesa = T * (1.0 - pasa);
    sol += pesa * luz; cielo += pesa * (0.35 + 0.65 * h); aire += pesa * exp(-t / 48.0);
    T *= pasa;
    if (T < 0.01) break;
  }
  color = vec4(sqrt(sol), sqrt(cielo), aire, 1.0 - T);
}`;
  const NUBES_GLSL = `
uniform sampler2D u_nubes;
uniform vec3 u_solNube;
uniform vec3 u_ambiente;
uniform float u_expo;
uniform float u_noche;
// Color de la nube (sin exponer, ya pesado por lo que tapa) y cuánto tapa.
vec4 nubes(vec3 D, vec3 S, float lod) {
  if (D.z <= 0.0) return vec4(0.0);
  vec4 n = textureLod(u_nubes, vec2(atan(D.x, -D.y) / 6.2831853, sqrt(asin(min(D.z, 1.0)) / 1.5707963)), lod);
  float nu = dot(D, S), fase = 0.13 / pow(1.42 - 1.3 * nu, 1.5) + 0.5 + 0.12 * nu * nu, lejos = n.b / max(n.a, 1e-3);
  return vec4((n.r * n.r * fase * u_solNube * 2.2 + n.g * n.g * u_ambiente * 1.05) * lejos, n.a * lejos);
}
// De noche las nubes reciben desde abajo la luz de la ciudad, y el horizonte brilla (supuesto).
vec3 resplandor(vec3 D) { float z = max(D.z, 0.0); return vec3(0.0035, 0.0065, 0.017) + vec3(0.05, 0.031, 0.018) * exp(-z * 11.0) + vec3(0.011, 0.0105, 0.013) * exp(-z * 2.6); }
`;
  const ATM_F = `#version 300 es
precision highp float;
in vec2 v_uv;
out vec4 color;
uniform vec3 u_S;
uniform float u_mie;
uniform float u_expo;
${ATM_GLSL}
void main() {
  float a = v_uv.x * 6.2831853, q = v_uv.y * 2.0 - 1.0, e = sign(q) * q * q * 1.5707963;
  vec3 D = vec3(sin(a) * cos(e), -cos(a) * cos(e), sin(e));
  color = vec4(min(radiancia(normalize(vec3(D.xy, max(D.z, 0.0))), u_S, u_mie) * u_expo, vec3(60.0)), 1.0);
}`;
  // El mapa que alumbra: aire, nubes, el sol como una mancha y el suelo de la ciudad por debajo.
  const ENV_F = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_atm;
uniform vec3 u_S;
uniform vec3 u_solSuelo;
${NUBES_GLSL}
void main() {
  float a = v_uv.x * 6.2831853, q = v_uv.y * 2.0 - 1.0, e = sign(q) * q * q * 1.5707963;
  vec3 D = vec3(sin(a) * cos(e), -cos(a) * cos(e), sin(e));
  vec3 c = textureLod(u_atm, vec2(v_uv.x, max(v_uv.y, 0.505)), 0.0).rgb;
  vec4 n = nubes(D, u_S, 3.0);
  c = c * (1.0 - n.a) + n.rgb * u_expo + resplandor(D) * u_noche * (1.0 + 0.8 * n.a);
  if (D.z < 0.0) c = mix(c, (u_ambiente * 0.2 + u_solSuelo * max(u_S.z, 0.0) * 0.16) * u_expo + vec3(0.02, 0.014, 0.01) * u_noche, smoothstep(0.0, 0.12, -D.z));
  color = vec4(c, 1.0);
}`;
  // Lo que se ve: el aire del mapa y las nubes con todo el detalle, solo donde no hay nada delante.
  const VER_F = `#version 300 es
precision highp float;
precision highp sampler2D;
in vec2 v_uv;
out vec4 color;
uniform sampler2D u_atm;
uniform vec3 u_S;
uniform vec3 u_solSuelo;
uniform vec3 u_ejeF;
uniform vec3 u_ejeX;
uniform vec3 u_ejeY;
uniform vec2 u_centro;
uniform vec3 u_bruma;        // la bruma de los edificios lejanos: el horizonte se funde con ella
uniform vec4 u_luna;         // hacia la luna; w: si está sobre el horizonte
uniform sampler2D u_ruido;
${NUBES_GLSL}
${GLSL}
void main() {
  vec2 q = v_uv * 2.0 - 1.0 + u_centro;
  vec3 D = normalize(u_ejeF + u_ejeX * q.x + u_ejeY * q.y);
  vec3 c = textureLod(u_atm, vec2(envUV(vec3(D.xy, max(D.z, 0.0))).x, max(envUV(D).y, 0.505)), 0.0).rgb;
  vec4 n = nubes(D, u_S, 0.0);
  // El disco del sol mide medio grado, como el de verdad, con el velo que le pone el aire.
  float ang = acos(clamp(dot(D, u_S), -1.0, 1.0));
  vec3 sol = u_solSuelo * u_expo * (90.0 * (1.0 - smoothstep(0.0042, 0.0054, ang)) + 1.6 * exp(-ang * 55.0) + 0.35 * exp(-ang * 11.0));
  c += sol * (1.0 - n.a) * (1.0 - n.a);
  c = c * (1.0 - n.a) + n.rgb * u_expo + sol * 0.06 * n.a * exp(-n.a * 2.0);
  if (u_luna.w > 0.5) {
    // La luna donde está esa noche, de su tamaño (medio grado) y con la parte alumbrada que le toca.
    float al = acos(clamp(dot(D, u_luna.xyz), -1.0, 1.0)), rl = al / 0.0046;
    vec3 lado = normalize(D - u_luna.xyz * dot(D, u_luna.xyz) + 1e-7), nl = rl < 1.0 ? lado * rl - u_luna.xyz * sqrt(1.0 - rl * rl) : vec3(0.0);
    float cara = (1.0 - smoothstep(0.9, 1.05, rl)) * smoothstep(-0.05, 0.15, dot(nl, u_S));
    float mares = 0.8 + 0.35 * smoothstep(0.35, 0.65, textureLod(u_ruido, vec2(dot(lado, vec3(0.7, 0.7, 0.0)), lado.z) * rl * 0.11 + 0.4, 0.0).r);
    c += (vec3(1.0, 0.96, 0.88) * (1.5 * cara * mares * u_noche + 0.35 * cara * (1.0 - u_noche)) + vec3(0.05, 0.055, 0.07) * exp(-al * 14.0) * u_noche) * (1.0 - n.a);
  }
  c += resplandor(D) * u_noche * (1.0 + 1.6 * n.a);
  vec3 p = aPantalla(c);
  float lb = dot(u_bruma, vec3(0.299, 0.587, 0.114)), lp = max(dot(p, vec3(0.299, 0.587, 0.114)), 1e-3);
  p = mix(p, mix(u_bruma, p * mix(1.0, lb / lp, 0.85), 0.8), 0.85 * (1.0 - smoothstep(-0.004, 0.05, D.z)));
  color = vec4(p + (fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0, 1.0);
}`;

  // Las estrellas en su sitio, vistas desde Bogotá a esa hora. Con la luz de la ciudad se ven pocas y
  // las del horizonte se pierden: esa atenuación es supuesta, la posición y el brillo no.
  const ESTRELLA_V = `#version 300 es
layout(location = 0) in vec4 a_e;     // hacia la estrella (ecuatoriales) y magnitud
layout(location = 1) in float a_bv;
uniform mat3 u_giro;
uniform vec3 u_ejeF;
uniform vec3 u_ejeX;
uniform vec3 u_ejeY;
uniform vec2 u_centro;
uniform float u_px;
out vec3 v_c;
out vec3 v_D;
void main() {
  vec3 D = u_giro * a_e.xyz; v_D = D;
  float f = dot(D, u_ejeF), brillo = pow(2.512, -0.62 * a_e.w);
  v_c = mix(mix(vec3(0.72, 0.82, 1.0), vec3(1.0, 0.97, 0.92), smoothstep(-0.1, 0.6, a_bv)), vec3(1.0, 0.76, 0.55), smoothstep(0.7, 1.8, a_bv)) * min(1.0, 0.34 + 0.9 * brillo) * smoothstep(0.015, 0.2, D.z);
  gl_PointSize = u_px * clamp(1.35 + 1.5 * brillo, 1.4, 3.6);
  gl_Position = f <= 0.0 || D.z < 0.01 ? vec4(0.0, 0.0, 2.0, 1.0) : vec4(vec2(dot(D, u_ejeX) / dot(u_ejeX, u_ejeX), dot(D, u_ejeY) / dot(u_ejeY, u_ejeY)) / f - u_centro, 1.0, 1.0);
}`;
  const ESTRELLA_F = `#version 300 es
precision highp float;
in vec3 v_c;
in vec3 v_D;
out vec4 color;
uniform sampler2D u_nubes;
uniform float u_noche;
void main() {
  float r = length(gl_PointCoord * 2.0 - 1.0), n = textureLod(u_nubes, vec2(atan(v_D.x, -v_D.y) / 6.2831853, sqrt(asin(clamp(v_D.z, 0.0, 1.0)) / 1.5707963)), 1.0).a;
  color = vec4(v_c * exp(-r * r * 2.2) * u_noche * u_noche * (1.0 - n), 0.0);
}`;
  // Tiempo sidéreo local (grados) y posición de la luna (Meeus, versión corta: error de unos 0,3°).
  const LAT = 4.65, LON = -74.08, dias = (ms) => ms / 864e5 + 2440587.5 - 2451545;
  const sidereo = (ms) => ((280.46062 + 360.98564737 * dias(ms) + LON) % 360 + 360) % 360;
  // De ecuatoriales a la calle (x al este, y al sur, z arriba), por columnas para WebGL.
  function giroCielo(ms) {
    const t = sidereo(ms) * RAD, c = Math.cos(t), s = Math.sin(t), f = LAT * RAD, cf = Math.cos(f), sf = Math.sin(f);
    return [-s, sf * c, cf * c, c, sf * s, cf * s, 0, -cf, sf];
  }
  function luna(ms) {
    const d = dias(ms), s = (g) => Math.sin(g * RAD), M = 134.963 + 13.064993 * d, D = 297.850 + 12.190749 * d, F = 93.272 + 13.229350 * d;
    const l = (218.316 + 13.176396 * d + 6.289 * s(M) + 1.274 * s(2 * D - M) + 0.658 * s(2 * D) + 0.214 * s(2 * M) - 0.186 * s(357.529 + 0.98560028 * d)) * RAD, b = 5.128 * s(F) * RAD, e = 23.439 * RAD;
    const x = Math.cos(b) * Math.cos(l), y = Math.cos(b) * Math.sin(l), z = Math.sin(b), v = [x, y * Math.cos(e) - z * Math.sin(e), y * Math.sin(e) + z * Math.cos(e)], g = giroCielo(ms);
    const p = [0, 1, 2].map((i) => g[i] * v[0] + g[3 + i] * v[1] + g[6 + i] * v[2]);
    p[2] -= 0.0166;                                    // vista desde la superficie, no desde el centro de la Tierra
    const n = Math.hypot(...p);
    return p.map((q) => q / n);
  }

  function compilar(gl, tipo, src) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('sombreador del cielo: ' + gl.getShaderInfoLog(s));
    return s;
  }
  function programa(gl, frag, vert) {
    const p = gl.createProgram(), u = {};
    gl.attachShader(p, compilar(gl, gl.VERTEX_SHADER, vert || TODO_V));
    gl.attachShader(p, compilar(gl, gl.FRAGMENT_SHADER, frag));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa del cielo: ' + gl.getProgramInfoLog(p));
    for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }

  // Ejes de la cámara para sacar la mirada de cada píxel (los mismos signos que v_vista).
  function ejes(t) {
    const P = t.pitch * RAD, B = t.bearing * RAD, ty = Math.tan(t.fov * RAD / 2), tx = ty * t.width / t.height, o = t.centerOffset || { x: 0, y: 0 };
    return {
      F: [Math.sin(B) * Math.sin(P), -Math.cos(B) * Math.sin(P), -Math.cos(P)],
      X: [Math.cos(B) * tx, Math.sin(B) * tx, 0],
      Y: [Math.sin(B) * Math.cos(P) * ty, -Math.cos(B) * Math.cos(P) * ty, Math.sin(P) * ty],
      centro: [-2 * o.x / t.width, 2 * o.y / t.height]
    };
  }
  // ¿Se ve algo por encima del horizonte? Con la cámara mirando hacia abajo no hay nada que pintar.
  const seVe = (t) => t.pitch + t.fov / 2 + Math.atan(2 * Math.abs((t.centerOffset || { y: 0 }).y) / t.height * Math.tan(t.fov * RAD / 2)) / RAD > 88.5;

  const ANCHO = 256, ALTO = 128;
  // Uno por mapa.
  function crear(mapa, gl, op) {
    const fino = !(op && op.fino === false), FRANJAS = 24;
    const est = { listo: false, error: null, veces: 0, ms: 0, cobertura: 0 };
    let pr = null, vao = null, atm = null, env = null, nub = null, otra = null, franja = -1, claveNub = '', tRuido = null, tRuido3 = null, est8 = null, pideEst = false, clave = '', H = null, G = null;
    function textura(niveles, formato, w, h) {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texStorage2D(gl.TEXTURE_2D, niveles, formato || gl.RGBA16F, w || ANCHO, h || ALTO);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, niveles > 1 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      const b = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, b);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      const bien = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      if (!bien) throw new Error('sin texturas de punto flotante');
      return { t, b };
    }
    // Ruido en tres dimensiones para las nubes: lo dibuja la GPU, tajada por tajada.
    function ruido3() {
      const n = 64, t = gl.createTexture(), b = gl.createFramebuffer(), q = programa(gl, RUIDO3_F);
      gl.bindTexture(gl.TEXTURE_3D, t);
      gl.texStorage3D(gl.TEXTURE_3D, 7, gl.RGBA8, n, n, n);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      for (const e of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, e, gl.REPEAT);
      gl.bindFramebuffer(gl.FRAMEBUFFER, b);
      gl.useProgram(q.p); gl.viewport(0, 0, n, n);
      for (let i = 0; i < n; i++) {
        gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, t, 0, i);
        gl.uniform1f(q.u.u_w, (i + 0.5) / n);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.generateMipmap(gl.TEXTURE_3D);
      gl.bindTexture(gl.TEXTURE_3D, null);
      gl.deleteFramebuffer(b); gl.deleteProgram(q.p);
      return t;
    }
    function iniciar() {
      if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw new Error('sin texturas de punto flotante');
      pr = { atm: programa(gl, ATM_F), env: programa(gl, ENV_F), nub: programa(gl, NUBES_F), ver: programa(gl, VER_F) };
      vao = gl.createVertexArray();
      atm = textura(1); env = textura(8);
      // En el celular, un mapa de nubes más chico.
      const w = Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE), fino ? 4096 : 2048), h = w / 4;
      nub = Object.assign(textura(6, gl.RGBA8, w, h), { w, h }); otra = Object.assign(textura(6, gl.RGBA8, w, h), { w, h });
      gl.clearColor(0, 0, 0, 0);
      gl.bindFramebuffer(gl.FRAMEBUFFER, nub.b); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.bindTexture(gl.TEXTURE_2D, nub.t); gl.generateMipmap(gl.TEXTURE_2D);
      tRuido = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tRuido);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
      gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, LADO_RUIDO, LADO_RUIDO, 0, gl.RGBA, gl.UNSIGNED_BYTE, ruido(LADO_RUIDO));
      gl.generateMipmap(gl.TEXTURE_2D);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.bindTexture(gl.TEXTURE_2D, null);
      tRuido3 = ruido3();
    }
    function soltar() {
      if (pr) for (const k in pr) gl.deleteProgram(pr[k].p);
      if (vao) gl.deleteVertexArray(vao);
      for (const x of [atm, env, nub, otra]) if (x) { gl.deleteTexture(x.t); gl.deleteFramebuffer(x.b); }
      if (est8) { gl.deleteProgram(est8.q.p); gl.deleteBuffer(est8.vb); gl.deleteVertexArray(est8.va); est8 = null; }
      pideEst = false;
      if (tRuido) gl.deleteTexture(tRuido);
      if (tRuido3) gl.deleteTexture(tRuido3);
      pr = null; vao = null; atm = null; env = null; nub = null; otra = null; franja = -1; claveNub = ''; tRuido = null; tRuido3 = null; clave = ''; est.listo = false;
    }
    const un = (u, n, v) => { if (u[n] === undefined) return; if (typeof v === 'number') gl.uniform1f(u[n], v); else gl['uniform' + v.length + 'fv'](u[n], v); };
    function comunes(u) {
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, atm.t);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, nub.t);
      if (u.u_atm) gl.uniform1i(u.u_atm, 0);
      gl.uniform1i(u.u_nubes, 1);
      un(u, 'u_S', H.S); un(u, 'u_expo', H.exposicion); un(u, 'u_noche', H.noche);
      un(u, 'u_solNube', H.solNube); un(u, 'u_ambiente', H.amb); un(u, 'u_solSuelo', H.sol);
    }
    // Las nubes de la hora, una franja del cielo por cuadro; las de antes se siguen viendo hasta que
    // las nuevas están completas. Devuelve true en el cuadro en que quedan listas.
    function nubesPorFranjas(cob, corre) {
      const S = H.S, k = [Math.round(Math.max(H.S[2], 0.12) * 25), Math.round(Math.atan2(S[0], -S[1]) * 14), cob, Math.round(corre[0] * 5), Math.round(corre[1] * 5)].join('|');
      if (H.S[2] < -0.12 && claveNub.endsWith(k.split('|').slice(2).join('|'))) { franja = -1; return false; }
      if (k !== claveNub) { claveNub = k; franja = 0; }
      if (franja < 0) return false;
      const y = Math.round(otra.h * franja / FRANJAS), y1 = Math.round(otra.h * (franja + 1) / FRANJAS), u = pr.nub.u;
      gl.bindFramebuffer(gl.FRAMEBUFFER, otra.b);
      gl.viewport(0, 0, otra.w, otra.h);
      gl.enable(gl.SCISSOR_TEST); gl.scissor(0, y, otra.w, y1 - y);
      gl.useProgram(pr.nub.p);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, tRuido3);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tRuido);
      gl.uniform1i(u.u_ruido, 0); gl.uniform1i(u.u_ruido3, 1);
      un(u, 'u_S', S); un(u, 'u_cobertura', cob); un(u, 'u_corre', corre);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.disable(gl.SCISSOR_TEST);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, null);
      gl.activeTexture(gl.TEXTURE0);
      if (++franja < FRANJAS) { mapa.triggerRepaint(); gl.bindTexture(gl.TEXTURE_2D, null); return false; }
      gl.bindTexture(gl.TEXTURE_2D, otra.t); gl.generateMipmap(gl.TEXTURE_2D); gl.bindTexture(gl.TEXTURE_2D, null);
      const x = nub; nub = otra; otra = x; franja = -1;
      return true;
    }
    // Antes del cuadro, fuera de la pantalla. s: { altura, azimut, aire, clave, ahora, corre: [km, km] }.
    function componer(s) {
      if (est.error) return;
      const cob = cobertura(s.clave, s.ahora), corre = s.corre || [3.1, 7.7];
      const c = [Math.round(s.altura * 5), Math.round(s.azimut * 2), Math.round((s.aire || 0) * 10), cob, Math.round(corre[0] * 5), Math.round(corre[1] * 5)].join('|');
      G = { cob, corre, ms: s.ms || 0 };
      if (c === clave && franja < 0) return;
      const t0 = performance.now();
      try {
        if (!pr) iniciar();
        const cambia = c !== clave;
        if (cambia) H = hora(s.altura, s.azimut, s.aire);
        gl.disable(gl.SCISSOR_TEST); gl.disable(gl.DEPTH_TEST); gl.disable(gl.STENCIL_TEST); gl.disable(gl.CULL_FACE); gl.disable(gl.BLEND);
        gl.depthMask(false); gl.colorMask(true, true, true, true);
        gl.bindVertexArray(vao);
        const termino = nubesPorFranjas(cob, corre);
        if (cambia || termino) {
        gl.viewport(0, 0, ANCHO, ALTO);
        gl.bindFramebuffer(gl.FRAMEBUFFER, atm.b);
        gl.useProgram(pr.atm.p);
        un(pr.atm.u, 'u_S', H.S); un(pr.atm.u, 'u_mie', H.mie); un(pr.atm.u, 'u_expo', H.exposicion);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        gl.bindFramebuffer(gl.FRAMEBUFFER, env.b);
        gl.useProgram(pr.env.p);
        comunes(pr.env.u);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, env.t);
        gl.generateMipmap(gl.TEXTURE_2D);
        gl.bindTexture(gl.TEXTURE_2D, null);
        }
        clave = c; est.listo = true; est.veces++; est.cobertura = cob;
      } catch (e) { est.error = String(e && e.message || e); est.listo = false; }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.bindVertexArray(null);
      est.ms = performance.now() - t0;
    }
    // Pone los uniformes de GLSL en el programa en uso (unidad 10).
    function usar(u, directo) {
      const si = est.listo && !est.error;
      gl.uniform1i(u.u_env, 10);
      gl.uniform1f(u.u_con_env, si ? 1 : 0);
      if (!si) return;
      gl.uniform3fv(u.u_sol3, H.S);
      const k = H.exposicion * (directo == null ? 1 : directo);
      gl.uniform3f(u.u_solc, H.sol[0] * k, H.sol[1] * k, H.sol[2] * k);
      gl.activeTexture(gl.TEXTURE10);
      gl.bindTexture(gl.TEXTURE_2D, env.t);
      gl.activeTexture(gl.TEXTURE0);
    }
    function estrellas(e) {
      if (!est8) {
        if (!pideEst && op && op.estrellas) {
          pideEst = true;
          op.estrellas().then((d) => {
            if (!pr) return;
            const n = d.e.length / 4, v = new Float32Array(n * 5);
            for (let i = 0; i < n; i++) { const a = d.e[i * 4] / 10 * RAD, b = d.e[i * 4 + 1] / 10 * RAD; v.set([Math.cos(b) * Math.cos(a), Math.cos(b) * Math.sin(a), Math.sin(b), d.e[i * 4 + 2] / 10, d.e[i * 4 + 3] / 10], i * 5); }
            const q = programa(gl, ESTRELLA_F, ESTRELLA_V), vb = gl.createBuffer(), va = gl.createVertexArray();
            gl.bindVertexArray(va); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, v, gl.STATIC_DRAW);
            gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 20, 0);
            gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 1, gl.FLOAT, false, 20, 16);
            gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
            est8 = { q, vb, va, n }; est.estrellas = n;
            mapa.triggerRepaint();
          }).catch(() => {});
        }
        return;
      }
      const u = est8.q.u;
      gl.useProgram(est8.q.p);
      gl.uniform1i(u.u_nubes, 1); gl.uniformMatrix3fv(u.u_giro, false, giroCielo(G.ms));
      un(u, 'u_ejeF', e.F); un(u, 'u_ejeX', e.X); un(u, 'u_ejeY', e.Y); un(u, 'u_centro', e.centro); un(u, 'u_noche', H.noche); un(u, 'u_px', Math.max(1, gl.drawingBufferHeight / mapa.transform.height));
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
      gl.bindVertexArray(est8.va);
      gl.drawArrays(gl.POINTS, 0, est8.n);
    }
    // El cielo que se ve. Va después de todo lo sólido: con la profundidad al fondo solo pinta donde no
    // hay nada, y así cada píxel de cielo se calcula una vez.
    const capa = {
      id: 'cielo-hdr', type: 'custom', renderingMode: '3d',
      render() {
        if (!est.listo || est.error || !seVe(mapa.transform)) return;
        const t = mapa.transform, e = ejes(t), u = pr.ver.u, r = mapa.painter && mapa.painter.depthRangeFor3D;
        gl.useProgram(pr.ver.p);
        comunes(u);
        un(u, 'u_ejeF', e.F); un(u, 'u_ejeX', e.X); un(u, 'u_ejeY', e.Y); un(u, 'u_centro', e.centro); un(u, 'u_bruma', api.bruma); un(u, 'u_z', 1);
        const L = G.ms ? luna(G.ms) : null;
        un(u, 'u_luna', L && L[2] > -0.01 ? [...L, 1] : [0, 0, -1, 0]);
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, tRuido); if (u.u_ruido) gl.uniform1i(u.u_ruido, 2);
        gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.depthMask(false); gl.depthRange(0, 1);
        gl.disable(gl.BLEND); gl.disable(gl.CULL_FACE); gl.disable(gl.STENCIL_TEST);
        gl.bindVertexArray(vao);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        if (H.noche > 0.02 && G.ms) estrellas(e);
        gl.bindVertexArray(null);
        gl.enable(gl.BLEND);
        gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, null);
        if (r) gl.depthRange(r[0], r[1]);
        gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, null);
      }
    };
    const api = { estado: est, componer, usar, capa, soltar, bruma: [0.78, 0.84, 0.9], ruido: () => tRuido, hora: () => H };
    return api;
  }

  const puro = { GLSL, VACIO, TODO_V, crear, hora, radiancia, luzSolar, haciaSol, curva, cobertura, COBERTURA, ruido, ejes, seVe, compilar, luna, sidereo, giroCielo };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }
  raiz.Bogotwin = raiz.Bogotwin || {};
  raiz.Bogotwin.cieloHdr = puro;
})(typeof window !== 'undefined' ? window : globalThis);
