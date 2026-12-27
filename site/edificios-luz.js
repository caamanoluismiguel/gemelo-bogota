'use strict';
// Luz propia de los edificios en la vista 3D «Cómo se ve» (ronda 5).
//
// MapLibre pinta la cara al sol y la cara a la sombra con el mismo tono, solo más clara o más
// oscura. Aquí la cara al sol va cálida y la de la sombra fría, y la base de cada fachada se
// oscurece un poco cerca del suelo (una oclusión falsa y barata, por altura sobre el suelo).
// Lejos, los edificios se funden con la bruma del cielo.
//
// Cómo trabaja: no baja ni arma nada. Dibuja con los mismos búferes que MapLibre ya subió a la
// GPU para la capa «construcciones-3d» (misma geometría, mismo alto, mismo relieve), con un
// sombreador propio, y pone la opacidad de esa capa en 0 para que MapLibre no la dibuje dos
// veces. Eso usa piezas internas de MapLibre 5.24 (búferes de las teselas, datos del terreno y
// matrices por tesela). Si falta cualquiera de ellas, o no hay WebGL2, o algo falla al dibujar,
// la capa se quita sola y vuelve la luz de siempre de MapLibre.
(function (raiz) {
  const CIRC = 40075016.686;
  const RAD = Math.PI / 180;
  const EXT = 8192;              // unidades de tesela de MapLibre
  const OPACIDAD = 0.95;         // la de construcciones-3d en mapa.js

  // ── Paleta (pura, se prueba en Node) ────────────────────────────────────
  // Multiplicadores sobre el gris de cada edificio (el material lo pone mapa.js). El gris se
  // desatura casi del todo en el sombreador: el color viene de la luz, no de la pintura.
  const SOL_BAJO = [1.05, 1.0, 0.93];       // cara al sol con el sol bajo: gris claro tibio
  const SOL_ALTO = [1.0, 1.0, 0.99];        // al mediodía casi neutro
  const SOMBRA = [0.42, 0.435, 0.46];       // cara a la sombra: ~43 % de la del sol, apenas fría
  const CUBIERTO_SOL = [0.95, 0.95, 0.95];  // nublado: luz pareja
  const CUBIERTO_SOMBRA = [0.66, 0.66, 0.68];
  const CIELO = [0.5, 0.51, 0.54];          // sin sol directo (crepúsculo): solo la luz del cielo
  const NOCHE = [0.95, 0.96, 1.0];          // de noche el gris de noche de mapa.js, casi tal cual
  // Bruma de la distancia (ronda 7): azul pálido de día, más cálida con el sol bajo, oscura
  // de noche. La misma va al «fog-color» de MapLibre (sol-barra.js y mapa.js), así que los
  // edificios lejanos y los cerros se funden con el mismo aire.
  const BRUMA_DIA = [0.78, 0.84, 0.9];
  const BRUMA_CUBIERTO = [0.8, 0.82, 0.85];
  const BRUMA_ALBA = [0.86, 0.79, 0.72];
  const BRUMA_OCASO = [0.88, 0.73, 0.61];
  const BRUMA_NOCHE = [0.12, 0.15, 0.21];
  const BRUMA_MAX = 0.8;                    // ni los cerros más lejanos se borran del todo
  const CIELO_ALTO = [0.36, 0.55, 0.8], CIELO_BAJO = [0.5, 0.52, 0.62], CIELO_CUBIERTO = [0.62, 0.65, 0.69], CIELO_NOCHE = [0.05, 0.07, 0.12];
  // Bruma del aire (PM2,5 del pronóstico): un gris pardo que lava la distancia. sol-barra.js
  // pasa la parte de la extinción que pone el aire sucio (0 a 1, vivo-datos.js pesoBruma).
  // De noche se va al mismo oscuro de la bruma de noche. El color es un supuesto de dibujo.
  const BRUMA_AIRE = [0.7, 0.66, 0.59];
  const BRUMA_AIRE_MAX = 0.95;              // con el aire de verdad, lo muy lejano se borra casi todo
  // Tinte de la hora sobre toda la escena (multiplica; 1 = nada).
  const TINTE_MANANA = [1.0, 0.95, 0.86];   // ámbar
  const TINTE_TARDE = [1.0, 0.92, 0.87];    // naranja rosado
  const TINTE_NOCHE = [0.84, 0.88, 0.98];   // azul frío
  const NEUTRO = [1, 1, 1];

  const mezcla = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  function suave(e0, e1, x) {
    const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0)));
    return t * t * (3 - 2 * t);
  }
  // Cuánta noche hay: 0 con el sol arriba, 1 con el sol a −6° o más abajo (crepúsculo civil),
  // en línea recta. Es la misma cuenta que usa sol-barra.js para los colores del mapa.
  const deNoche = (altura) => Math.min(1, Math.max(0, -altura / 6));

  // Color de la bruma a esa hora. azimut en grados (menos de 180: mañana). aire: de 0 a 1.
  const aire01 = (a) => Math.min(1, Math.max(0, Number(a) || 0));
  const brumaAireColor = (altura) => mezcla(BRUMA_AIRE, BRUMA_NOCHE, deNoche(altura));
  function brumaHora(altura, azimut, intensidad, aire) {
    const k = suave(0.45, 1, intensidad == null ? 1 : intensidad);
    const dia = mezcla(BRUMA_CUBIERTO, BRUMA_DIA, k);
    const bajo = mezcla(dia, (azimut == null || azimut >= 180) ? BRUMA_OCASO : BRUMA_ALBA, 0.35 + 0.65 * k);
    const hora = mezcla(mezcla(bajo, dia, suave(2, 18, altura)), BRUMA_NOCHE, deNoche(altura));
    return mezcla(hora, brumaAireColor(altura), aire01(aire));
  }
  const aHex = (c) => '#' + c.map((v) => Math.round(Math.min(1, Math.max(0, v)) * 255).toString(16).padStart(2, '0')).join('');
  const brumaHex = (altura, azimut, intensidad, aire) => aHex(brumaHora(altura, azimut, intensidad, aire));
  const brumaAireHex = (altura) => aHex(brumaAireColor(altura));

  // Parte de las ventanas con luz de noche (0 a 1, antes de la variación por edificio y piso).
  // De día 0. Al caer la tarde se prenden en el crepúsculo (sol de −2° a −6°), quedan cerca de
  // un tercio en la noche temprana y bajan hacia la madrugada; antes del alba suben un poco.
  // Cada ventana tiene un umbral fijo: al cambiar la hora se prenden o apagan de a una, sin
  // parpadeo, y a la misma hora siempre son las mismas.
  function encendidas(altura, azimut) {
    if (!(altura < -2)) return 0;
    const entra = suave(-2, -6, altura);
    if (azimut == null || azimut >= 180) return entra * (0.32 - 0.18 * suave(-30, -60, altura));
    return entra * (0.12 + 0.12 * suave(-40, -8, altura));
  }

  // ── Foto aérea en los techos (ronda 10) ─────────────────────────────────
  // La ortofoto no es «verdadera»: cada edificio sale inclinado hacia afuera del centro de la
  // toma, tanto más cuanto más alto. Para casas y edificios bajos el techo de la foto cae casi
  // donde va (un edificio de 4 pisos se corre de 1 a 3 m); en una torre de 25 pisos el techo
  // fotografiado queda decenas de metros corrido y en su lugar se ve la calle o la fachada.
  // Por eso la foto va entera hasta FOTO_ALTO[0] m, cede hasta FOTO_ALTO[1] m y de ahí arriba
  // el techo es el tono de siempre. Medido en las capturas de la ronda 10 (ver pruebas).
  const FOTO_ALTO = [13, 25];
  const FOTO_PESO = 0.92;      // un poco del tono queda: el techo no se confunde con el piso
  function pesoFoto(alto, cobertura, opacidad) {
    if (!(cobertura > 0) || !(opacidad > 0)) return 0;
    return FOTO_PESO * Math.min(1, cobertura) * Math.min(1, opacidad) * (1 - suave(FOTO_ALTO[0], FOTO_ALTO[1], alto));
  }
  // El mismo ajuste de color que MapLibre le hace a la capa raster del piso (raster.fragment).
  const factorSaturacion = (s) => (s > 0 ? 1 - 1 / (1.001 - s) : -s);
  const factorContraste = (c) => (c > 0 ? 1 / (1 - c) : 1 + c);
  // Dos mosaicos de la foto en planta: uno cerca de la cámara (más detalle) y otro que cubre
  // hasta donde llega la foto del piso. lado en metros, px de lado de la textura.
  const CASCADAS = [{ lado: 720, px: 2048 }, { lado: 2600, px: 1024 }];
  const ENTRADA_MS = 300;      // una tesela que llega entra en 0,3 s, sin parpadeo
  // Origen del mosaico: adelante de la cámara (hacia donde mira), en pasos de un octavo del
  // lado, para que no se rehaga en cada cuadro. Todo en coordenadas Mercator (0 a 1).
  function origenCascada(camX, camY, rumboGrados, ladoMerc) {
    const b = rumboGrados * RAD, adelante = 0.3 * ladoMerc, paso = ladoMerc / 8;
    const cx = camX + Math.sin(b) * adelante, cy = camY - Math.cos(b) * adelante;
    return [paso * Math.round((cx - ladoMerc / 2) / paso), paso * Math.round((cy - ladoMerc / 2) / paso)];
  }

  // altura: grados del sol sobre el horizonte. intensidad: 1 con sol directo, 0,5 cubierto.
  // aire (0 a 1): la parte de la extinción que pone el PM2,5; tiñe la bruma de gris pardo.
  // escalaAireM: 1 / extinción del aire de esa hora (Koschmieder, vivo-datos.js), en metros.
  // Con ella la bruma lejana sigue a Beer-Lambert con el aire de verdad en vez de la escala fija.
  function paleta(altura, intensidad, azimut, aire, escalaAireM) {
    const conAire = escalaAireM > 0 && Number.isFinite(escalaAireM);
    const a = aire01(aire);
    const n = deNoche(altura);
    const sol = suave(-1, 4, altura);        // hay sol directo sobre las fachadas
    const k = suave(0.45, 1, intensidad == null ? 1 : intensidad);
    let calido = mezcla(CUBIERTO_SOL, mezcla(SOL_BAJO, SOL_ALTO, suave(6, 30, altura)), k);
    let frio = mezcla(CUBIERTO_SOMBRA, SOMBRA, k);
    const sinSol = mezcla(CIELO, NOCHE, n);
    return {
      calido: mezcla(sinSol, calido, sol),
      frio: mezcla(sinSol, frio, sol),
      techo: 1 + 0.12 * n,                  // de noche el techo recibe el cielo
      // Pie de la fachada (1 = nada). ao: oscurecimiento ancho y suave de los primeros 9 m
      // (abajo llega menos cielo). contacto: lo que se suma en el primer metro y medio, donde el
      // muro toca el piso (ronda 8): sin eso el edificio parece pegado encima de la foto. Los
      // dos son supuestos de aspecto, no una medida; la franja se apaga de lejos.
      ao: 0.58 + 0.14 * n,
      contacto: 0.2 - 0.1 * n,
      // El cielo alto que reflejan los vidrios (supuesto de aspecto).
      cieloAlto: mezcla(mezcla(CIELO_CUBIERTO, mezcla(CIELO_BAJO, CIELO_ALTO, suave(2, 20, altura)), k), CIELO_NOCHE, n),
      bruma: brumaHora(altura, azimut, intensidad, a).concat(conAire ? BRUMA_AIRE_MAX : BRUMA_MAX),
      // Multiplica el inicio de la bruma (no se mueve: la ciudad cercana sigue limpia) y, si hay
      // aire, da la escala en metros; si no, la escala fija de la capa.
      lejos: [1, 1],
      escalaM: conAire ? escalaAireM : 0,
      encendidas: encendidas(altura, azimut),
      noche: n
    };
  }

  // Tinte de la hora (panel de textura, punto 1): ámbar en la mañana, neutro al mediodía,
  // naranja rosado en la tarde, azul frío de noche. azimut en grados (menos de 180: mañana).
  function tinte(altura, azimut, intensidad) {
    const k = suave(0.45, 1, intensidad == null ? 1 : intensidad);
    const bajo = (azimut == null || azimut < 180) ? TINTE_MANANA : TINTE_TARDE;
    let t = mezcla(bajo, NEUTRO, suave(4, 30, altura));
    t = mezcla(mezcla(NEUTRO, t, 0.3), t, k);          // nublado: casi neutro
    return mezcla(t, TINTE_NOCHE, deNoche(altura));
  }

  // ── Tipo de fachada por edificio (ronda 10) ─────────────────────────────
  // Antes todos los edificios de ladrillo compartían una sola cuadrícula de ventanas y las torres
  // salían clonadas. Ahora cada edificio saca de su número fijo (semilla) un tipo de fachada y
  // sus medidas. Son supuestos de aspecto: Catastro no dice cómo es cada fachada.
  //
  // La semilla sale del color del edificio y su número de pisos. De noche mapa.js mezcla el
  // color hacia NOCHE_MATERIAL, así que el sombreador no usa el color tal cual: busca en la
  // paleta de día (comun.js) el color que apunta en la misma dirección desde NOCHE_MATERIAL
  // (la mezcla en línea recta no cambia esa dirección). Así el tipo y las ventanas no saltan
  // al mover la hora. Estas funciones son el espejo en JS del sombreador, para las pruebas.
  const NOCHE_MATERIAL = [0x1c / 255, 0x22 / 255, 0x30 / 255];   // el mismo de mapa.js
  const fr = (x) => x - Math.floor(x);
  const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  function indicePaleta(rgb, paleta) {
    const unit = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return v.map((x) => x / l); };
    const d = unit(rgb.map((v, i) => v - NOCHE_MATERIAL[i] + 1e-5));
    let mejor = -2, idx = 0;
    paleta.forEach((p, i) => {
      const q = unit(p.map((v, j) => v - NOCHE_MATERIAL[j]));
      const k = d[0] * q[0] + d[1] * q[1] + d[2] * q[2];
      if (k > mejor) { mejor = k; idx = i; }
    });
    return idx;
  }
  // Colores casi alineados desde NOCHE_MATERIAL (grises y concretos parecidos) se confunden de
  // noche al redondear a 8 bits: cuentan como uno solo. grupos[i] es el primero de su grupo.
  const UNIDOS = 0.9999;
  function gruposPaleta(paleta) {
    const unit = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return v.map((x) => x / l); };
    const q = paleta.map((p) => unit(p.map((v, j) => v - NOCHE_MATERIAL[j])));
    const g = paleta.map((_, i) => i);
    const raizDe = (i) => (g[i] === i ? i : (g[i] = raizDe(g[i])));
    for (let i = 0; i < q.length; i++) for (let j = 0; j < i; j++) {
      if (q[i][0] * q[j][0] + q[i][1] * q[j][1] + q[i][2] * q[j][2] > UNIDOS) { const a = raizDe(i), b = raizDe(j); g[Math.max(a, b)] = Math.min(a, b); }
    }
    return g.map((_, i) => raizDe(i));
  }
  const semilla = (indice, alto) => {
    const i = indice + 1, p = Math.floor(Math.max(0, alto) / 3 + 0.5);
    return Math.floor(fr(i * 0.754877 + p * 0.56984 + i * p * 0.0131) * 997);
  };
  // El lugar del edificio, en unidades de tesela de z16, cambia la semilla (ver el sombreador).
  const semillaLugar = (s, x, y) => Math.floor(fr(s * 0.3183099 + fr(Math.floor(x / 27) * 0.7548777) + fr(Math.floor(y / 27) * 0.5698403)) * 997);
  // Parte de un píxel de ancho w dentro del tramo [a, b] de un dibujo que se repite cada P.
  function cubre(t, a, b, P, w) {
    const suma = (x) => { const n = Math.floor(x / P); return n * (b - a) + Math.min(b - a, Math.max(0, x - n * P - a)); };
    return b <= a ? 0 : Math.min(1, Math.max(0, (suma(t + w / 2) - suma(t - w / 2)) / w));
  }
  // Tipos. Bajos (menos de 12 pisos): 0 ventanas sueltas, 1 ventanas corridas (cinta),
  // 2 balcones (franja hundida y losa), 3 sobria (pocas ventanas, chicas). Torres: 4 muro
  // cortina con antepecho, 5 retícula de concreto, 6 aletas verticales.
  // Con la clase de Catastro (uso, época y local del lote: inferidos) el tipo ya no sale al azar
  // entre todos, sino entre los que son comunes en ese uso y esa época, y se suman tres: 7 antigua
  // (vanos altos y angostos), 8 ciega (bodegas y centros comerciales) y 9 aulas (vanos anchos
  // iguales). El dibujo sigue siendo supuesto.
  const TIPOS_FACHADA = ['sueltas', 'cinta', 'balcones', 'sobria', 'cortina', 'reticula', 'aletas', 'antigua', 'ciega', 'aulas'];
  // Cada fila: hasta qué parte llega cada tipo, [parte, tipo, parte, tipo, tipo]. Por uso (1 casa,
  // 2 apartamentos, 3 oficinas, 4 comercio con local, 5 bodega, 6 institución, 7 hotel) y época.
  const BAJOS = {
    1: [[1, 7, 1, 7, 7], [0.45, 0, 0.8, 1, 3], [0.62, 0, 0.8, 2, 3], [0.5, 0, 0.75, 2, 3]],
    2: [[0.7, 7, 1, 0, 0], [0.4, 1, 0.7, 0, 2], [0.35, 0, 0.9, 2, 1], [0.8, 2, 1, 1, 1]],
    3: [[0.8, 7, 1, 0, 0], [0.3, 0, 0.75, 1, 5], [0.45, 1, 0.75, 5, 4], [0.65, 4, 0.85, 5, 1]],
    4: [[0.7, 7, 1, 0, 0], [0.5, 1, 1, 0, 0], [0.5, 1, 1, 0, 0], [0.6, 1, 1, 0, 0]],
    5: [[1, 8, 1, 8, 8], [1, 8, 1, 8, 8], [1, 8, 1, 8, 8], [1, 8, 1, 8, 8]],
    6: [[0.8, 7, 1, 9, 9], [0.8, 9, 1, 1, 1], [0.8, 9, 1, 1, 1], [0.7, 9, 1, 1, 1]],
    7: [[0.8, 7, 1, 0, 0], [0.6, 5, 1, 0, 0], [0.6, 5, 1, 0, 0], [0.6, 5, 1, 2, 2]]
  };
  const TORRES = {
    2: [[0.5, 0, 1, 5, 5], [0.45, 2, 0.8, 1, 5], [0.7, 2, 0.85, 1, 5], [0.75, 2, 1, 5, 5]],
    3: [[1, 5, 1, 5, 5], [0.7, 5, 1, 6, 6], [0.4, 4, 0.75, 6, 5], [0.75, 4, 1, 6, 6]],
    7: [[1, 5, 1, 5, 5], [0.7, 5, 1, 6, 6], [0.5, 5, 0.8, 6, 4], [0.5, 4, 1, 5, 5]]
  };
  function tipoFachada(hA, torre, clase) {
    const u = clase % 8, e = Math.floor(clase / 8) % 4;
    if (u === 4 && clase < 32 && !torre) return 8;       // centro o bodega comercial, sin local a la calle
    const f = u ? (torre ? TORRES[u === 1 ? 2 : u] : BAJOS[u]) : null;
    if (!f) return torre ? (hA < 0.4 ? 4 : hA < 0.75 ? 5 : 6) : (hA < 0.42 ? 0 : hA < 0.62 ? 1 : hA < 0.84 ? 2 : 3);
    const v = f[e];
    return hA < v[0] ? v[1] : hA < v[2] ? v[3] : v[4];
  }
  // La misma tabla para el sombreador: 0 a 27 los bajos, 28 a 39 las torres (usos 2, 3 y 7).
  const TABLA = [1, 2, 3, 4, 5, 6, 7].flatMap((u) => BAJOS[u]).concat([2, 3, 7].flatMap((u) => TORRES[u]));
  const TIPO_GLSL = `
const vec4 PARTES[${TABLA.length}] = vec4[](${TABLA.map((v) => `vec4(${v.slice(0, 4).map((x) => x.toFixed(2)).join(', ')})`).join(', ')});
const float RESTO[${TABLA.length}] = float[](${TABLA.map((v) => v[4].toFixed(1)).join(', ')});
int tipoFachada(float hA, bool torre, float clase) {
  int u = int(mod(clase, 8.0)), e = int(mod(floor(clase / 8.0), 4.0));
  if (u == 4 && clase < 32.0 && !torre) return 8;
  int fila = torre ? (u == 1 || u == 2 ? 28 : u == 3 ? 32 : u == 7 ? 36 : -1) : u > 0 ? (u - 1) * 4 : -1;
  if (fila < 0) return torre ? (hA < 0.4 ? 4 : hA < 0.75 ? 5 : 6) : (hA < 0.42 ? 0 : hA < 0.62 ? 1 : hA < 0.84 ? 2 : 3);
  vec4 v = PARTES[fila + e];
  return int(hA < v.x ? v.y : hA < v.z ? v.w : RESTO[fila + e]);
}
`;
  function fachada(s, torre, alto, clase) {
    const hA = fr(s * 0.6180339 + 0.13), k = clase || 0;
    const hD = fr(s * 0.236068 + 0.53), hE = fr(s * 0.5698403 + 0.91);
    return {
      tipo: tipoFachada(hA, torre, k),
      // Local a la calle: el primer piso con vitrina ancha y oscura y una franja de aviso encima.
      // Con clase, donde Catastro registra comercio o restaurante en el lote; sin ella, al azar.
      tienda: !torre && alto < 21.5 && (k % 8 ? k >= 32 : hE < 0.5),
      tinte: Math.floor(hD * 3.999)
    };
  }

  // ── Luz de cada cara y curva de cámara ──────────────────────────────────
  // La usan los edificios y los hitos (hitos.js), para que un modelo y una caja vecina reciban la
  // misma luz. n: normal horizontal con la convención de MapLibre (la cara que mira al sol tiene
  // el mismo sentido de L). Dos ideas:
  // - Luz por orientación: el cielo no alumbra igual por todos lados. La cara a la sombra que
  //   está de costado al sol recibe un poco más y más tibio; la de atrás, menos y más azul. Y la
  //   cara al sol de frente recibe más que la que el sol toca de lado. Así las cuatro caras de
  //   un edificio salen distintas y no en dos tonos.
  // - Curva de cámara: al final se abren las sombras (exponente menor que 1) y lo claro llega al
  //   blanco de a poco en vez de cortarse. De noche no actúa.
  // Es aspecto (supuesto); la posición del sol sí es la real.
  const LUZ_GLSL = `
// cielo: parte del cielo que ve el punto; sombra: 1 si un vecino le tapa el sol (cielo-tapado.js).
vec3 luzCaraTapada(vec2 n, vec3 L, vec3 frio, vec3 calido, float noche, float cielo01, float sombra) {
  float d = dot(n, normalize(L.xy + vec2(1e-6)));
  float lado = 0.5 + 0.5 * d;
  vec3 cielo = frio * mix(mix(vec3(0.9, 0.93, 1.0), vec3(1.2, 1.09, 0.95), lado), vec3(1.0), noche);
  vec3 sol = calido * mix(vec3(1.03, 1.0, 0.94) * (0.8 + 0.28 * max(d, 0.0)), vec3(1.0), noche);
  return mix(cielo * mix(0.42, 1.0, cielo01), sol * mix(0.84, 1.0, cielo01), smoothstep(-0.05, 0.2, d) * (1.0 - sombra * (1.0 - noche)));
}
vec3 luzCara(vec2 n, vec3 L, vec3 frio, vec3 calido, float noche) { return luzCaraTapada(n, L, frio, calido, noche, 1.0, 0.0); }
vec3 curvaCamara(vec3 c, float noche) {
  c = pow(max(c, vec3(0.0)), vec3(mix(0.8, 1.0, noche))) * mix(1.03, 1.0, noche);
  // El exponente lava un poco el color: se le devuelve.
  float g = dot(c, vec3(0.299, 0.587, 0.114));
  c = max(mix(vec3(g), c, mix(1.18, 1.0, noche)), vec3(0.0));
  vec3 alto = 0.78 + 0.22 * (1.0 - exp(-(c - 0.78) / 0.22));
  return mix(c, alto, step(vec3(0.78), c));
}
// Bruma según hacia dónde se mira: más tibia del lado del sol y más azul al otro lado.
vec3 brumaHacia(vec3 bruma, vec2 mirada, vec2 sol, float noche) {
  float k = 0.5 + 0.5 * dot(normalize(mirada + vec2(1e-4)), sol);
  return bruma * mix(mix(vec3(0.93, 0.97, 1.03), vec3(1.05, 1.01, 0.95), k), vec3(1.0), noche);
}
`;
  // La misma curva en JS, para las pruebas.
  function curvaCamara(c, noche) {
    const n = noche || 0;
    const y = c.map((v) => Math.pow(Math.max(v, 0), 0.8 + 0.2 * n) * (1.03 - 0.03 * n));
    const g = 0.299 * y[0] + 0.587 * y[1] + 0.114 * y[2];
    return y.map((v) => {
      const x = Math.max(0, g + (v - g) * (1.18 - 0.18 * n));
      return x < 0.78 ? x : 0.78 + 0.22 * (1 - Math.exp(-(x - 0.78) / 0.22));
    });
  }
  // Hacia el sol en planta: x al este, y al sur (como las teselas).
  const haciaSol = (azimut) => { const a = (azimut == null ? 180 : azimut) * RAD; return [Math.sin(a), -Math.cos(a)]; };

  // Lectura de lo que tapan los vecinos (cielo-tapado.js). Sin ese archivo, nada tapa nada.
  const TAPADO = (raiz.Bogotwin && raiz.Bogotwin.cieloTapado) || (typeof module === 'object' && module.exports ? require('./cielo-tapado.js') : null);
  const TAPADO_GLSL = TAPADO ? TAPADO.GLSL + TAPADO.GLSL_VECINO : `
const float u_tap = 0.0;
vec4 leerTapado(vec2 m, vec2 gx, vec2 gy) { return vec4(1.0, 1.0, 1.0, 0.0); }
float cieloEn(vec4 t, float z) { return 1.0; }
float sombraEn(vec4 t, float z) { return 0.0; }
const float u_nmoja = 0.0;
float mojado(vec2 m) { return 0.0; }
vec3 vecinoEn(vec2 m) { return vec3(0.0); }
float numeroColor(vec3 c) { return 0.0; }
`;

  // El cielo calculado (cielo-hdr.js): lo que reflejan los vidrios y el color de la bruma según hacia
  // dónde se mira. Sin ese archivo, el degradado de siempre.
  const CIELO_HDR = (raiz.Bogotwin && raiz.Bogotwin.cieloHdr) || (typeof module === 'object' && module.exports ? require('./cielo-hdr.js') : null);
  const CIELO_GLSL = CIELO_HDR ? CIELO_HDR.GLSL : `
const float u_con_env = 0.0;
const vec3 u_sol3 = vec3(0.0, 0.0, 1.0);
const vec3 u_solc = vec3(0.0);
vec3 cieloEnv(vec3 d, float rugoso) { return vec3(0.0); }
vec3 aPantalla(vec3 x) { return x; }
`;
  // Relieve y aspereza de los muros (materiales.js). Sin ese archivo, solo el dibujo de material().
  const MATERIALES = (raiz.Bogotwin && raiz.Bogotwin.materiales) || (typeof module === 'object' && module.exports ? require('./materiales.js') : null);
  const MAT_GLSL = MATERIALES ? MATERIALES.GLSL : 'const float u_con_mat = 0.0; vec4 leerMat(vec2 p, float capa) { return vec4(0.0, 0.0, 1.0, 0.0); }';
  // Bruma del lado hacia donde se mira: la del cielo calculado, justo encima del horizonte.
  const BRUMA_GLSL = `
vec3 brumaCielo(vec3 bruma, vec2 mirada, vec2 sol, float noche) {
  vec3 b = brumaHacia(bruma, mirada, sol, noche);
  if (u_con_env < 0.5) return b;
  vec3 c = aPantalla(cieloEnv(normalize(vec3(mirada, 0.05 * length(mirada) + 1e-3)), 0.3));
  // El brillo sigue siendo el de la bruma de la hora, para no perder la ciudad en un velo.
  float lb = dot(b, vec3(0.299, 0.587, 0.114)), lc = max(dot(c, vec3(0.299, 0.587, 0.114)), 1e-3);
  return mix(b, c * mix(1.0, lb / lc, 0.85), 0.8);
}
`;

  const VERTICE = `#version 300 es
precision highp float;${TIPO_GLSL}in vec2 a_pos;
in vec4 a_normal_ed;
in vec2 a_centroid;
in float a_height;
in vec2 a_color;
in float a_base;            // m donde arranca la pieza (partes de OSM). En Catastro, negativo: -clase / 100 (mapa.js)
uniform mat4 u_matriz;
uniform float u_con_terreno;
uniform sampler2D u_terrain;
uniform float u_terrain_dim;
uniform mat4 u_terrain_matrix;
uniform vec4 u_terrain_unpack;
uniform float u_terrain_exaggeration;
uniform vec2 u_camara;      // suelo bajo la cámara, en unidades de esta tesela
uniform float u_camara_alto; // altura de la cámara, en los mismos metros del relieve
uniform float u_unidades_m; // unidades de tesela por metro
uniform vec3 u_lugar;       // esquina de la tesela y escala, en unidades de z16 (para la semilla)
uniform vec4 u_paleta[24];  // colores de fachada de día (comun.js PALETA_FACHADA) y su grupo
uniform int u_npaleta;
uniform vec3 u_noche_mat;   // NOCHE_MATERIAL de mapa.js
uniform float u_muros;      // 1: esta tesela trae el color del techo y los muros van con la paleta de fachada
uniform float u_noche;
uniform vec3 u_uvC;         // de unidades de tesela a la foto cercana: escala, corrimiento x, y
uniform vec3 u_uvL;         // lo mismo para la foto lejana
out vec3 v_base;
out vec2 v_uvC;
out vec2 v_uvL;
out vec3 v_n;
out float v_h;
out float v_lejos;
out vec2 v_mirada;          // de la cámara al punto, en planta y en metros
out vec3 v_vista;           // lo mismo con la altura: x al este, y al sur, z arriba
out float v_techo;
out float v_u;              // metros a lo largo del muro (para las ventanas)
flat out float v_alto;      // alto del edificio en metros
flat out float v_semilla;   // número fijo por edificio para variar ventanas y luces
flat out float v_clase;     // uso, época y local (comun.js claseFachada); 0 si no se sabe
flat out int v_tipo;        // tipo de fachada (tipoFachada)
const float ESCALON = 1.5;  // medio piso (PISO_M = 3 en mapa.js)
// Lo mismo que el preludio de MapLibre: color empacado y alto del terreno en el centroide.
vec2 desempacar(float v) { int i = int(v); int a = i / 256; return vec2(float(a), float(i - a * 256)); }
float ele(vec2 p) { vec4 c = (texture(u_terrain, p) * 255.0) * u_terrain_unpack; return c.r + c.g + c.b - u_terrain_unpack.a; }
float elevacion(vec2 pos) {
  vec2 coord = (u_terrain_matrix * vec4(pos, 0.0, 1.0)).xy * u_terrain_dim + 1.0;
  vec2 f = fract(coord);
  vec2 c = (floor(coord) + 0.5) / (u_terrain_dim + 2.0);
  float d = 1.0 / (u_terrain_dim + 2.0);
  float tl = ele(c), tr = ele(c + vec2(d, 0.0)), bl = ele(c + vec2(0.0, d)), br = ele(c + vec2(d, d));
  return mix(mix(tl, tr, f.x), mix(bl, br, f.x), f.y) * u_terrain_exaggeration;
}
void main() {
  vec3 normal = a_normal_ed.xyz;
  float arriba = mod(normal.x, 2.0);
  bool terreno = u_con_terreno > 0.5;
  // El suelo de cada edificio es el relieve en su centroide, redondeado a medio piso. Sin
  // redondear, dos vecinos del mismo número de pisos quedaban a 0,1 a 0,6 m de diferencia (el
  // relieve medido en dos centroides a 10 m) y el muro de 30 cm entre los dos techos salía como
  // una raya clara. Medio piso está por debajo de lo que sabemos: el alto va de 3 en 3 m y el
  // relieve de 30 m tiene error de metros. Los escalones que quedan miden 1,5 m o más, como una
  // calle en pendiente de verdad. Los muros bajan 10 m bajo el suelo, así que nada flota.
  float suelo = terreno ? ESCALON * floor(elevacion(a_centroid) / ESCALON + 0.5) : 0.0;
  // Como MapLibre: con terreno la base baja 10 m para que no quede flotando en una ladera.
  // Una pieza que arranca en el aire (la torre sobre el zócalo, en OSM) baja hasta su base.
  float h = arriba > 0.0 ? max(0.0, a_height) : (a_base > 0.0 ? a_base : (terreno ? -10.0 : 0.0));
  gl_Position = u_matriz * vec4(a_pos, suelo + h, 1.0);
  v_base = vec3(desempacar(a_color.x), desempacar(a_color.y).x) / 255.0;
  v_n = normal / 16384.0;
  v_h = h;
  v_techo = (normal.x == 1.0 && normal.y == 0.0 && normal.z == 16384.0) ? 1.0 : 0.0;
  v_mirada = (a_pos - u_camara) / u_unidades_m;
  v_vista = vec3(v_mirada, suelo + h - u_camara_alto);
  v_lejos = length(v_mirada);
  // MapLibre guarda en a_normal_ed.w la distancia recorrida por el borde del polígono, en
  // unidades de tesela: sirve de coordenada horizontal continua al doblar la esquina.
  v_u = a_normal_ed.w / u_unidades_m;
  v_alto = max(0.0, a_height);
  v_clase = a_base < 0.0 ? floor(-a_base * 100.0 + 0.5) : 0.0;
  v_uvC = a_pos * u_uvC.x + u_uvC.yz;
  v_uvL = a_pos * u_uvL.x + u_uvL.yz;
  // Semilla fija por edificio: el color de día que le corresponde (de noche viene mezclado hacia
  // NOCHE_MATERIAL, pero apunta en la misma dirección) y su número de pisos. Ver semilla() en JS.
  vec3 d = normalize(v_base - u_noche_mat + 1e-5);
  float mejor = -2.0, idx = 0.0;
  for (int i = 0; i < 24; i++) {
    if (i >= u_npaleta) break;
    float k = dot(d, normalize(u_paleta[i].rgb - u_noche_mat));
    if (k > mejor) { mejor = k; idx = u_paleta[i].w; }
  }
  float ip = idx + 1.0, pisos = floor(v_alto / 3.0 + 0.5);
  v_semilla = floor(fract(ip * 0.754877 + pisos * 0.56984 + ip * pisos * 0.0131) * 997.0);
  // Y el lugar: sin él, todas las casas de 2 pisos se repartían en 16 fachadas y dos vecinos salían
  // clonados. Se usa el centro del edificio, en pasos de 2 m. Cerca del borde de la tesela no: ahí
  // un edificio puede venir partido en dos pedazos con centros distintos. Ver semillaLugar() en JS.
  vec2 borde = min(a_centroid, 8192.0 - a_centroid) / u_unidades_m;
  if (terreno && min(borde.x, borde.y) > 25.0) {
    vec2 q = floor((a_centroid * u_lugar.z + u_lugar.xy) / 27.0);
    v_semilla = floor(fract(v_semilla * 0.3183099 + fract(q.x * 0.7548777) + fract(q.y * 0.5698403)) * 997.0);
  }
  v_tipo = tipoFachada(fract(v_semilla * 0.6180339 + 0.13), v_alto > 35.5, v_clase);
  // Antes de z16 el color que llega es el del techo (la foto 2025), y los muros grises de lejos
  // cambiaban de golpe a ladrillo al acercarse. El techo se queda con su color y el muro toma uno de
  // los 16 tonos de fachada, como de cerca (ilustrativo, igual que allá).
  if (u_muros > 0.5 && terreno && v_techo < 0.5 && u_npaleta >= 21) {
    vec2 q = floor((a_centroid * u_lugar.z + u_lugar.xy) / 81.0);
    int i = int(floor(fract(q.x * 0.7548777 + q.y * 0.5698403) * 15.99));
    // Con clase, el mismo reparto de colorFachada() en comun.js: bodegas de concreto, lo de 1950 o
    // antes de pañete y parte de las torres de apartamentos de ladrillo.
    int uso = int(mod(v_clase, 8.0)), epoca = int(mod(floor(v_clase / 8.0), 4.0));
    bool pinta = v_alto < 35.5 || (uso == 2 && i < 9);
    if (v_alto < 35.5 && uso == 5 && i >= 5) i = 16 + i % 5;
    else if (v_alto < 35.5 && uso > 0 && uso != 5 && epoca == 0 && i < 12) i = 13 + i % 3;
    if (pinta) v_base = mix(v_base, mix(u_paleta[i].rgb, u_noche_mat, 0.85 * u_noche), 0.8);
  }
}`;

  const FRAGMENTO = `#version 300 es
precision highp float;
in vec3 v_base;
in vec3 v_n;
in float v_h;
in float v_lejos;
in vec2 v_mirada;
in vec3 v_vista;
in float v_techo;
in float v_u;
in vec2 v_uvC;
in vec2 v_uvL;
flat in float v_alto;
flat in float v_semilla;
flat in float v_clase;
flat in int v_tipo;
uniform float u_encendidas;
uniform vec3 u_luz;      // dirección de la luz de MapLibre (la pone sol-barra.js con el sol)
uniform vec3 u_calido;
uniform vec3 u_frio;
uniform float u_techo;
uniform float u_ao;
uniform float u_contacto;
uniform vec4 u_bruma;
uniform vec2 u_lejos_m;  // dónde empieza la bruma y su escala, en metros
uniform sampler2D u_fotoC;    // la foto del piso en planta, cerca de la cámara
uniform sampler2D u_fotoL;    // y hasta donde llega la foto
uniform float u_foto;         // opacidad de la foto del piso; 0 = sin foto (techo de siempre)
uniform vec4 u_orto_ajuste;   // el ajuste de la capa del piso: saturación, contraste, brillo mín y máx
uniform vec2 u_foto_alto;     // la foto va entera hasta x m de alto y se va del todo en y m
uniform vec2 u_solh;          // hacia el sol, en planta
uniform float u_noche;
uniform vec3 u_cielo;         // el cielo alto, para el reflejo de los vidrios
out vec4 color;` + LUZ_GLSL + TAPADO_GLSL + CIELO_GLSL + BRUMA_GLSL + MAT_GLSL + `
float azar(vec3 p) { p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
// 1 dentro de [a, b] con borde suavizado de un píxel (aa en metros).
float caja(float x, float a, float b, float aa) { return smoothstep(a - aa, a + aa, x) * (1.0 - smoothstep(b - aa, b + aa, x)); }
// Parte de un píxel de ancho w que cae dentro del tramo [a, b] de un dibujo que se repite cada P.
// suma(t) es lo cubierto entre 0 y t; la diferencia entre los dos bordes del píxel es exacta, y con
// un píxel muy ancho da (b - a) / P, el promedio. Espejo: cubre() en JS.
float suma(float t, float a, float b, float P) { float n = floor(t / P); return n * (b - a) + clamp(t - n * P - a, 0.0, b - a); }
float cubre(float t, float a, float b, float P, float w) { return b <= a ? 0.0 : clamp((suma(t + 0.5 * w, a, b, P) - suma(t - 0.5 * w, a, b, P)) / w, 0.0, 1.0); }
// Manchas suaves de tamaño 1 sobre el muro.
float mancha(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(azar(vec3(i, 1.0)), azar(vec3(i + vec2(1.0, 0.0), 1.0)), f.x), mix(azar(vec3(i + vec2(0.0, 1.0), 1.0)), azar(vec3(i + 1.0, 1.0)), f.x), f.y);
}
// Material del muro (supuesto): 1 es sin cambio. Ladrillo: hiladas de 8,5 cm con piezas de 25 cm
// trabadas y cada pieza con su tono. Pañete y concreto: grano y manchas grandes. Cada detalle se
// va solo cuando un píxel lo cubre (cubre() da el promedio), así que de lejos no titila ni oscurece.
float material(float u, float h, float s, vec2 w, float ladrillo) {
  float px = max(w.x, w.y);
  float r = 1.0 + 0.1 * (mancha(vec2(u, h * 0.7) / 3.1 + s) - 0.5) * (1.0 - smoothstep(0.8, 3.0, px));
  if (px > 0.35) return r;
  float cerca = 1.0 - smoothstep(0.12, 0.35, px);
  if (ladrillo > 0.5) {
    float fila = floor(h / 0.085), corre = 0.125 * mod(fila, 2.0) + 0.06 * azar(vec3(s, 3.0, 5.0));
    float pieza = azar(vec3(floor((u + corre) / 0.25), fila, s));
    float uno = 1.0 - smoothstep(0.03, 0.1, px);
    float junta = 1.0 - (1.0 - cubre(h, 0.0, 0.012, 0.085, w.y)) * (1.0 - cubre(u + corre, 0.0, 0.012, 0.25, w.x));
    r *= 1.0 + 0.24 * (pieza - 0.5) * uno + 0.14 * (mancha(vec2(u, h) / 0.45 + s) - 0.5) * cerca;
    r *= 1.0 + 0.2 * (junta - 0.18) * (1.0 - smoothstep(0.02, 0.07, px));
  } else r *= 1.0 + 0.09 * (mancha(vec2(u, h) / 0.3 + s) - 0.5) * cerca + 0.07 * (mancha(vec2(u * 2.3, h * 0.35) + s) - 0.5) * cerca;
  return r;
}
// 1 dentro del mosaico, bajando a 0 en el 4 % del borde (sin corte duro donde termina).
float dentro(vec2 uv) { vec2 b = smoothstep(vec2(0.0), vec2(0.04), uv) * (1.0 - smoothstep(vec2(0.96), vec2(1.0), uv)); return b.x * b.y; }
void main() {
  // Las derivadas de la foto se toman aquí, fuera de los «if», y se usan con textureGrad.
  vec2 gCx = dFdx(v_uvC), gCy = dFdy(v_uvC), gLx = dFdx(v_uvL), gLy = dFdy(v_uvL);
  vec2 gVx = dFdx(v_vista.xy), gVy = dFdy(v_vista.xy), gU = vec2(dFdx(v_u), dFdy(v_u));
  vec3 L = normalize(u_luz);
  // La fachada que mira hacia el sol, aunque el sol esté alto, va a la luz.
  // Lo que tapan los vecinos se mira metro y medio afuera del muro, en la calle, y no adentro.
  vec2 nMuro = normalize(v_n.xy + vec2(1e-6));
  vec2 afuera = v_techo > 0.5 ? vec2(0.0) : (dot(nMuro, v_vista.xy) > 0.0 ? -nMuro : nMuro) * 1.6;
  vec4 tap = leerTapado(v_mirada + afuera, gVx, gVy);
  // Un muro solo puede ver medio cielo: esa mitad cuenta como todo.
  float cieloV = v_techo > 0.5 ? (v_alto < 8.0 ? tap.g : v_alto < 24.0 ? tap.b : 1.0) : clamp(cieloEn(tap, v_h) * 1.9, 0.0, 1.0);
  float tapaSol = sombraEn(tap, v_techo > 0.5 ? v_alto + 0.8 : max(v_h, 0.0));
  // La luz que no viene del sol llega teñida por la parte del cielo que ve esa cara: al atardecer, la
  // que mira al occidente sale dorada y la que mira al oriente, azul.
  vec3 frio = u_frio;
  if (u_con_env > 0.5) {
    vec3 ve = cieloEnv(normalize(vec3(v_techo > 0.5 ? vec2(0.0) : afuera, 0.7)), 0.82), todo = cieloEnv(vec3(0.0, 0.0, 1.0), 1.0);
    float lt = max(dot(todo, vec3(0.333)), 1e-3);
    vec3 k = clamp(ve / lt, vec3(0.45), vec3(1.7));
    frio *= mix(vec3(1.0), mix(vec3(dot(k, vec3(0.333))), k, 0.75), 0.6 * (1.0 - u_noche));
  }
  vec3 luz = v_techo > 0.5 ? mix(frio, u_calido * (0.88 + 0.14 * L.z), smoothstep(0.03, 0.3, L.z) * (1.0 - tapaSol * (1.0 - u_noche))) * mix(0.7, 1.0, cieloV)
    : luzCaraTapada(nMuro, L, frio, u_calido, u_noche, cieloV, tapaSol);
  // El color de fachada (ladrillo, pañete o concreto) se queda; la luz lo calienta o lo enfría.
  // La cubierta va un poco más oscura y menos saturada que los muros.
  float gris = dot(v_base, vec3(0.299, 0.587, 0.114));
  vec3 base = v_techo > 0.5 ? mix(vec3(gris), v_base, 0.55) * 0.86 : mix(vec3(gris), v_base, 0.92);
  // Mojado (cielo-tapado.js): el ladrillo, el pañete y las cubiertas se oscurecen; el vidrio no.
  float moja = u_nmoja > 0.5 ? mojado(v_mirada) : 0.0;
  base *= mix(1.0, 0.7, moja);
  vec3 c = base * luz;
  if (v_techo < 0.5 && v_h > 0.0) {
    // Pisos cada 3 m (el mismo supuesto del alto) y ventanas. Torres: 12 pisos o más.
    // Cada línea de la fachada (ventana, losa, antepecho) se calcula como la parte del píxel que
    // cubre (cubre(), más arriba), con el ancho y el alto del píxel por separado. De cerca da
    // bordes nítidos; de lejos llega sola al promedio, sin titilar y sin borrar la fachada. En
    // una calle vista de lado se juntan las ventanas pero los pisos se siguen viendo.
    vec2 w = vec2(max(fwidth(v_u), 0.02), max(fwidth(v_h), 0.02));   // metros que cubre un píxel
    float torre = step(35.5, v_alto);
    float piso = floor(v_h / 3.0), y = v_h - piso * 3.0;
    // Tipo y medidas de la fachada de este edificio (ronda 10; espejo: fachada() en JS).
    float s = v_semilla;
    float hB = fract(s * 0.4142136 + 0.71), hC = fract(s * 0.7320508 + 0.37);
    float hD = fract(s * 0.236068 + 0.53), hE = fract(s * 0.5698403 + 0.91);
    int tipo = v_tipo;
    // Local a la calle: solo el primer piso de edificios bajos (no sabemos qué muro da a la calle).
    bool tienda = torre < 0.5 && v_alto < 21.5 && (mod(v_clase, 8.0) > 0.5 ? v_clase > 31.5 : hE < 0.5) && v_h < 3.0;
    bool porton = tipo == 8 && v_h < 3.0;                              // entrada de bodega: también hacia la calle
    // hondo: cuánto queda el vidrio detrás del muro.
    // La mirada contra este muro: hacia afuera (nO) y a lo largo (T, en el sentido en que crece v_u).
    vec3 V = normalize(v_vista);
    vec2 nO = nMuro;
    if (dot(nO, V.xy) > 0.0) nO = -nO;
    vec2 T = vec2(-nO.y, nO.x);
    if (dot(gVx, T) * gU.x + dot(gVy, T) * gU.y < 0.0) T = -T;
    // Culata: si pegado al muro hay un vecino más bajo, lo que asoma por encima no lleva ventanas
    // (el muro da a otro lote). Se mira cada metro y medio a lo largo del muro. El mismo número de
    // color es el mismo lote (un volumen más alto de la misma construcción) y ese sí las lleva.
    // Local: solo donde el muro da a un espacio abierto de unos 9 m, la calle. Las dos cosas se
    // deducen de las huellas (inferido); el acabado del muro es supuesto.
    float culata = 0.0, abierto = 1.0;
    if (torre < 0.5) {
      vec2 pm = v_mirada + T * ((floor(v_u / 1.5) + 0.5) * 1.5 - v_u);
      vec3 pega = vecinoEn(pm + nO * 1.35);
      culata = pega.z * step(2.0, pega.x) * step(pega.x, v_h + 1.5) * step(1.5, abs(pega.y - numeroColor(v_base)));
      if (tienda || porton) {
        vec3 a1 = vecinoEn(v_mirada + nO * 4.5), a2 = vecinoEn(v_mirada + nO * 9.0);
        abierto = a1.z > 0.0 ? step(a1.x, 1.0) * step(a2.x, 1.0) : 1.0;
        tienda = tienda && abierto > 0.5 && culata < 0.5;
        porton = porton && !tienda && abierto > 0.5 && culata < 0.5;
      }
    }
    float paso, ancho, y0, y1, falta = 0.0, hondo = 0.06, repisa = 0.0;
    if (tienda) { paso = 4.2 + 0.8 * hB; ancho = paso - 0.3; y0 = 0.15; y1 = 2.4; hondo = 0.25; }
    else if (porton) { paso = 6.5 + 2.0 * hB; ancho = 3.6 + hC; y0 = -0.05; y1 = 2.75; falta = 0.35; hondo = 0.12; }
    else if (tipo == 0) { paso = 3.0 + 0.8 * hB; ancho = (0.38 + 0.2 * hC) * paso; y0 = 1.0; y1 = 2.17; falta = 0.14; hondo = 0.2; repisa = 1.0; }
    else if (tipo == 1) { paso = 2.0 + 1.0 * hB; ancho = paso - 0.14; y0 = 1.0; y1 = 2.15; hondo = 0.12; }
    else if (tipo == 2) { paso = 2.6 + 1.0 * hB; ancho = (0.55 + 0.15 * hC) * paso; y0 = 0.2; y1 = 2.45; falta = 0.06; hondo = 0.3; }
    else if (tipo == 3) { paso = 3.8 + 0.8 * hB; ancho = (0.28 + 0.12 * hC) * paso; y0 = 1.1; y1 = 2.0; falta = 0.3; hondo = 0.2; repisa = 1.0; }
    else if (tipo == 4) { paso = 1.2 + 0.3 * floor(hB * 4.0); ancho = paso - 0.08; y0 = 0.25 + 0.7 * hC; y1 = 2.95; }
    else if (tipo == 5) { paso = 1.5 + 0.3 * hB; ancho = 0.88 * paso; y0 = 0.35; y1 = 2.75; hondo = 0.25; }
    else if (tipo == 7) { paso = 2.5 + 0.9 * hB; ancho = 0.95 + 0.2 * hC; y0 = 0.5; y1 = 2.5; falta = 0.1; hondo = 0.28; repisa = 1.0; }
    else if (tipo == 8) { paso = 4.6 + 0.8 * hB; ancho = paso - 0.7; y0 = 2.05; y1 = 2.6; falta = 0.25; hondo = 0.1; }
    else if (tipo == 9) { paso = 3.2 + 0.5 * hB; ancho = paso - 0.5; y0 = 0.95; y1 = 2.55; hondo = 0.22; }
    else { paso = 1.4 + 0.3 * hB; ancho = paso - 0.1; y0 = 0.3; y1 = 2.8; }
    // Lo que varía ventana por ventana solo vale mientras una ventana ocupa más de un píxel o
    // dos; de ahí en adelante, el promedio.
    float celda = 1.0 - smoothstep(0.35, 0.9, max(w.x / paso, w.y / 3.0));
    float col = floor(v_u / paso);
    float r1 = azar(vec3(col, piso, v_semilla)), r2 = azar(vec3(col + 0.5, piso, v_semilla + 3.0));
    // Las ventanas sueltas de ladrillo salen desiguales, como en la r9.
    if (tipo == 0 && !tienda) { ancho *= 1.0 + (0.3 * r1 - 0.15) * celda; y0 += (0.2 * r2 - 0.1) * celda; y1 += (0.25 * r1 - 0.12) * celda; }
    float hay = mix(1.0 - falta, step(falta, r2), celda) * step(piso * 3.0 + y1 + 0.1, v_alto) * (1.0 - culata);
    // Bodegas: una sola franja de ventanas, arriba.
    if (tipo == 8 && !porton && !tienda) hay *= step(v_alto - 3.5, piso * 3.0);
    float x0 = 0.5 * (paso - ancho), x1 = x0 + ancho;

    // Cuánto se corre lo que está hondo detrás del muro.
    float frente = clamp(-dot(nO, V.xy), 0.0, 1.0);
    vec2 corre = clamp(hondo * vec2(dot(V.xy, T), V.z) / max(frente, 0.12), vec2(-0.45 * ancho, -0.45), vec2(0.45 * ancho, 0.45));
    float hueco = hay * cubre(v_u, x0, x1, paso, w.x) * cubre(v_h, y0, y1, 3.0, w.y);
    float vent = hay * cubre(v_u, max(x0, x0 - corre.x), min(x1, x1 - corre.x), paso, w.x) * cubre(v_h, max(y0, y0 - corre.y), min(y1, y1 - corre.y), 3.0, w.y);

    // Vidrio: detrás, un cuarto oscuro; encima, el reflejo. El reflejo de un muro vertical sube o
    // baja lo mismo que la mirada: con eso se estima a qué altura daría 28 m más allá, el ancho
    // de una calle. Si da por debajo de los vecinos se ve ciudad; por encima, el aire y el cielo.
    // Mientras más de lado se mira, más refleja (Fresnel). Es aspecto (supuesto), no un espejo.
    float luzMedia = dot(luz, vec3(0.333));
    float subida = V.z / max(length(V.xy), 0.05);
    float llega = v_h + 28.0 * subida + 5.0 * (r1 - 0.5) * celda;
    vec3 aire = mix(u_bruma.rgb, u_cielo, 0.4 + 0.5 * smoothstep(0.0, 0.5, subida)), chispa = vec3(0.0);
    if (u_con_env > 0.5 && !porton) {
      // Cada vidrio queda montado un poco distinto: el reflejo del cielo y el del sol cambian de uno a otro.
      vec3 nv = normalize(vec3(nO + T * (r1 - 0.5) * 0.05 * celda, (r2 - 0.5) * 0.04 * celda));
      vec3 R = reflect(V, nv);
      aire = aPantalla(cieloEnv(normalize(vec3(R.xy, abs(R.z) + 0.02)), mix(0.3, 0.12, torre)));
      float b = max(dot(R, u_sol3), 0.0);
      chispa = u_solc * (18.0 * pow(b, 1400.0) + 1.1 * pow(b, 90.0)) * (1.0 - tapaSol) * step(0.0, u_sol3.z);
    }
    vec3 ciudad = vec3(0.34, 0.3, 0.27) * luzMedia;
    vec3 reflejo = mix(ciudad, aire * 0.86, smoothstep(3.0, 26.0, llega));
    float fres = 0.05 + 0.95 * pow(1.0 - frente, 5.0);
    vec3 vidrio = mix(mix(base * 0.3, vec3(0.09, 0.1, 0.115), 0.5) * luzMedia, reflejo, mix(mix(0.22, 0.45, torre), 0.85, fres));
    vidrio += aPantalla(chispa * (0.12 + 0.88 * fres));
    // Tinte propio del vidrio de cada torre (neutro, azul, verde o bronce, unos ±6 %).
    if (torre > 0.5) vidrio *= hD < 0.25 ? vec3(1.0) : hD < 0.5 ? vec3(0.95, 0.99, 1.06) : hD < 0.75 ? vec3(0.96, 1.04, 0.99) : vec3(1.06, 1.0, 0.93);
    // El portón de una bodega no es vidrio: lámina con canales, gris o de color apagado.
    if (porton) vidrio = mix(vec3(0.42, 0.44, 0.46), hD < 0.4 ? vec3(0.24, 0.33, 0.42) : vec3(0.45, 0.3, 0.24), 0.6 * step(0.35, hD) + 0.3) * luz * (0.92 + 0.12 * cubre(v_h, 0.0, 0.12, 0.24, w.y));
    // La sombra del dintel cae sobre la parte de arriba del vidrio.
    vidrio *= 1.0 - 0.3 * celda * caja(y, y1 - 0.12 - hondo, y1 + 0.1, w.y);

    // El muro: un tono propio por edificio y lo que trae cada tipo de fachada.
    vec3 muro = c * (0.95 + 0.1 * hB);
    float esLadrillo = step(0.3, (max(v_base.r, max(v_base.g, v_base.b)) - min(v_base.r, min(v_base.g, v_base.b))) / max(v_base.r, 0.01)) * (1.0 - u_noche), sm = fract(v_semilla * 0.137) * 40.0;
    muro *= material(v_u, v_h, sm, w, esLadrillo);
    // Relieve: la luz sobre cada pieza según hacia dónde se inclina, y el brillo según su aspereza. Se
    // va cuando un píxel cubre más de lo que mide: de ahí en adelante solo queda el promedio.
    float px = max(w.x, w.y), relieve = u_con_mat * (1.0 - smoothstep(0.3, 0.8, px)), fino = 1.0 - smoothstep(0.05, 0.2, px);
    if (relieve > 0.01) {
      float capa = esLadrillo > 0.5 ? 0.0 : hC < 0.6 ? 1.0 : 2.0;
      vec2 pm = vec2(v_u, v_h);
      if (capa < 0.5) pm.x += 0.06 * azar(vec3(sm, 3.0, 5.0)); else pm += sm;
      // Dos escalas: la pieza (hiladas, poros) y, cuatro veces más grande, lo disparejo del muro entero.
      vec4 m = leerMat(pm, capa) * vec4(fino, fino, 1.0, fino), g = leerMat(pm / 4.0 + 0.3, 1.0);
      m.xy += g.xy * 1.6; m.z = clamp(m.z + (g.z - 0.87) * 1.5, 0.3, 1.0);
      vec3 N0 = vec3(nO, 0.0), N = normalize(vec3(nO + T * m.x, m.y));
      float d0 = dot(N0, u_sol3), dn = dot(N, u_sol3), sol = u_con_env * step(0.01, u_sol3.z) * (1.0 - tapaSol) * smoothstep(0.0, 0.08, d0);
      float parte = 0.62 * sol, rel = clamp(max(dn, 0.0) / max(d0, 0.12), 0.35, 1.9);
      muro *= mix(1.0, (1.0 - parte) * (1.0 + 0.35 * N.z) + parte * rel, relieve) * (1.0 - 0.28 * m.a * relieve);
      // Brillo del sol y del cielo sobre lo menos áspero (GGX con la rugosidad del mapa).
      float a = max(0.09, m.z * m.z * mix(1.0, 0.35, moja)), nv = max(dot(N, -V), 0.05);
      vec3 H = normalize(u_sol3 - V);
      float nh = max(dot(N, H), 0.0), q = nh * nh * (a * a - 1.0) + 1.0, f = 0.04 + 0.96 * pow(1.0 - max(dot(H, -V), 0.0), 5.0);
      vec3 brillo = u_solc * sol * f * a * a / (3.1416 * q * q) * 0.25 * max(dn, 0.0) / (max(dn, 0.0) * nv + 0.12);
      if (u_con_env > 0.5) { vec3 R = reflect(V, N); brillo += cieloEnv(normalize(vec3(R.xy, abs(R.z) + 0.05)), m.z) * (0.02 + 0.3 * pow(1.0 - nv, 5.0)) * (1.0 - 0.6 * m.z) * cieloV; }
      muro += min(brillo, vec3(1.0)) * relieve * (1.0 - u_noche);
    }
    // La culata va sin acabado: pañete gris en unos, ladrillo tolete más apagado en otros.
    muro = mix(muro, mix(vec3(dot(c, vec3(0.299, 0.587, 0.114))) * vec3(1.03, 1.0, 0.95), c, hC < 0.45 ? 0.25 : 0.75) * (hC < 0.45 ? 1.12 : 0.9), culata);
    if (tienda) {
      muro *= 1.0 - 0.28 * caja(y, 2.45, 3.0, w.y);                    // franja de aviso
    } else if (tipo == 2 && culata < 0.5) {
      // Balcones: el piso va hundido (más oscuro) menos el canto de la losa y la baranda.
      muro *= mix(0.8, 1.1, cubre(v_h, 0.0, 0.16, 3.0, w.y));
    } else if (tipo == 4) {
      muro = mix(muro, vidrio * 1.12, 0.5);                            // antepecho de vidrio opaco
    } else if (tipo == 6) {
      // Aletas: un pilar de 45 cm cada tres montantes, un poco más claro.
      float aleta = cubre(v_u, 0.0, 0.45, 3.0 * paso, w.x);
      vent *= 1.0 - aleta; hueco *= 1.0 - aleta;
      muro *= 1.0 + 0.1 * aleta;
    } else if (tipo == 7 && culata < 0.5) {
      // Casa antigua: marco claro en cada vano, zócalo oscuro y cornisa.
      float marco = hay * cubre(v_u, x0 - 0.16, x1 + 0.16, paso, w.x) * cubre(v_h, y0 - 0.02, y1 + 0.18, 3.0, w.y);
      muro *= 1.0 + 0.12 * marco;
      muro *= 1.0 - 0.3 * (1.0 - smoothstep(0.6 - w.y, 0.6 + w.y, v_h));
      muro *= 1.0 + 0.14 * caja(v_alto - v_h, 0.05, 0.5, w.y);
    } else if (tipo == 8 && hE < 0.6) {
      muro *= 0.95 + 0.1 * cubre(v_u, 0.0, 0.13, 0.26, w.x);           // lámina acanalada
    } else if (tipo == 9) {
      muro *= 1.0 + 0.07 * (1.0 - cubre(v_u, 0.25, paso - 0.25, paso, w.x)); // columnas entre vanos
    }
    // La unión entre pisos, una raya apenas más oscura.
    muro *= 1.0 - 0.13 * cubre(v_h + 0.07, 0.0, 0.14, 3.0, w.y);
    // Alféizar de las ventanas sueltas: una repisa clara bajo el vano.
    muro *= 1.0 + 0.16 * repisa * hay * cubre(v_u, x0 - 0.08, x1 + 0.08, paso, w.x) * cubre(v_h, y0 - 0.12, y0, 3.0, w.y);
    // Remate: el borde de arriba más claro y su sombra debajo.
    float deArriba = v_alto - v_h;
    muro *= 1.0 + 0.1 * caja(deArriba, -1.0, 0.32, w.y) - 0.14 * caja(deArriba, 0.32, 0.6, w.y);
    // Luces de noche: un umbral fijo por ventana; la parte encendida varía por edificio y piso.
    float cuota = u_encendidas * (0.7 + 0.6 * fract(v_semilla * 0.618)) * (0.8 + 0.4 * azar(vec3(piso, v_semilla, 7.0)));
    float prendida = step(azar(vec3(col, piso, v_semilla + 17.0)), cuota);
    if (porton) { cuota = 0.0; prendida = 0.0; }
    // De lejos, cuando una ventana mide menos de un píxel, el promedio las apagaba: brillan más.
    vec3 calida = vec3(1.0, 0.8, 0.56) * (0.6 + 0.25 * r1) * (1.0 + 0.9 * (1.0 - celda) * u_noche);
    c = mix(muro, muro * 0.66, max(hueco - vent, 0.0));               // el canto del vano, a la sombra
    c = c * (1.0 - vent) + mix(vidrio, calida, mix(cuota, prendida, celda)) * vent;
    if (tipo == 2 && !tienda && culata < 0.5) c *= 1.0 + 0.12 * cubre(v_h, 0.96, 1.06, 3.0, w.y);   // baranda
  }
  if (v_techo > 0.5) c *= u_techo;
  else {
    // Pie de la fachada: el ancho sube con la raíz del alto (rápido al principio) y el de
    // contacto es una franja corta y suave pegada al piso. La franja se va cuando un píxel
    // cubre más de medio metro (como las ventanas): de lejos mediría un píxel y sería una raya.
    float hs = max(v_h, 0.0);
    // Con el cielo tapado de verdad, el oscurecido fijo del pie sobra en buena parte.
    float pie = mix(mix(u_ao, 1.0, 0.6 * u_tap), 1.0, sqrt(clamp(hs / 9.0, 0.0, 1.0)));
    float franja = 1.0 - smoothstep(0.25, 0.6, fwidth(v_h));
    pie *= 1.0 - u_contacto * franja * (1.0 - smoothstep(0.0, 1.5, hs));
    c *= pie;
  }
  // La foto del techo ya es una foto: la curva va solo sobre lo que pintamos nosotros.
  c = curvaCamara(c, u_noche);
  // Foto aérea en el techo (ronda 10): la misma foto del piso, en el mismo punto de la planta y
  // con el mismo ajuste de color. Sin foto (2D, error, tesela que no llegó) queda el tono.
  // Para ahorrar: el techo alto (sin foto) no lee nada, y el mosaico de lejos solo se lee
  // donde el de cerca no alcanza.
  float fotoAlto = 1.0 - smoothstep(u_foto_alto.x, u_foto_alto.y, v_alto);
  if (v_techo > 0.5 && u_foto > 0.0 && fotoAlto > 0.0) {
    vec4 fs = textureGrad(u_fotoC, v_uvC, gCx, gCy) * dentro(v_uvC);
    if (fs.a < 0.999) fs += textureGrad(u_fotoL, v_uvL, gLx, gLy) * dentro(v_uvL) * (1.0 - fs.a);
    vec3 foto = fs.rgb / max(fs.a, 1e-3);
    foto += (dot(foto, vec3(1.0 / 3.0)) - foto) * u_orto_ajuste.x;
    foto = (foto - 0.5) * u_orto_ajuste.y + 0.5;
    foto = mix(vec3(u_orto_ajuste.z), vec3(u_orto_ajuste.w), foto);
    float peso = 0.92 * u_foto * clamp(fs.a, 0.0, 1.0) * fotoAlto;
    foto *= mix(vec3(1.0), vec3(0.56, 0.59, 0.66), tapaSol * (1.0 - u_noche)) * mix(0.72, 1.0, cieloV);
    foto *= mix(1.0, 0.68, moja);
    c = mix(c, foto, peso);
  }
  if (v_techo > 0.5 && moja > 0.01) c += moja * (0.04 + 0.34 * pow(1.0 - clamp(-normalize(v_vista).z, 0.0, 1.0), 3.0)) * mix(u_bruma.rgb, u_cielo, 0.4) * mix(1.0, 0.35, u_noche);
  // Bruma que crece con la distancia: la cuadra de enfrente limpia, los cerros a 8 km velados.
  c = mix(c, brumaCielo(u_bruma.rgb, v_mirada, u_solh, u_noche), u_bruma.a * (1.0 - exp(-max(v_lejos - u_lejos_m.x, 0.0) / u_lejos_m.y)));
  color = vec4(min(c, vec3(1.0)), 1.0);
}`;

  // Tinte de la hora: un cuadro de pantalla completa que multiplica lo ya dibujado.
  const TINTE_V = `#version 300 es
in vec2 a_pos;
void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }`;
  const TINTE_F = `#version 300 es
precision mediump float;
uniform vec3 u_tinte;
out vec4 color;
void main() { color = vec4(u_tinte, 1.0); }`;

  // Mosaico de la foto: copia cada tesela de la foto del piso a su lugar en planta.
  const FOTO_V = `#version 300 es
in vec2 a_pos;
uniform vec4 u_rect;   // esquinas de la tesela dentro del mosaico (0 a 1)
out vec2 v_uv;
void main() { v_uv = a_pos; gl_Position = vec4(mix(u_rect.xy, u_rect.zw, a_pos) * 2.0 - 1.0, 0.0, 1.0); }`;
  const FOTO_F = `#version 300 es
precision mediump float;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform float u_alfa;   // la tesela recién llegada entra de a poco
out vec4 color;
void main() { color = texture(u_tex, v_uv) * u_alfa; }`;   // MapLibre la guarda premultiplicada

  const TIPOS = { Int8: 0x1400, Uint8: 0x1401, Int16: 0x1402, Uint16: 0x1403, Int32: 0x1404, Uint32: 0x1405, Float32: 0x1406 };
  const LUGAR = { a_pos: 0, a_normal_ed: 1, a_centroid: 2, a_height: 3, a_color: 4, a_base: 5 };

  function compilar(gl, tipo, src) {
    const s = gl.createShader(tipo);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error('sombreador: ' + gl.getShaderInfoLog(s));
    return s;
  }

  function programa(gl, v, f, atributos) {
    const p = gl.createProgram();
    gl.attachShader(p, compilar(gl, gl.VERTEX_SHADER, v));
    gl.attachShader(p, compilar(gl, gl.FRAGMENT_SHADER, f));
    for (const n in atributos) gl.bindAttribLocation(p, atributos[n], n);
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa: ' + gl.getProgramInfoLog(p));
    return p;
  }

  // Relevo entre la ciudad lejana y la cercana. La lejana (un archivo liviano, z12 y z13) se ve donde
  // la cercana todavía no llegó o ya no alcanza, y se deshace en puntos durante RELEVO_MS cuando
  // llega. Se decide por celdas de z14: hasta 16 por tesela lejana, cada una con su peso en
  // u_relevo. Así una cuadra que tarda se ve simple, nunca vacía. Solo la luz de lejos lleva este
  // «discard»; la de cerca no, porque frenaría la prueba de profundidad.
  const RELEVO_MS = 450;
  const FRAGMENTO_RELEVO = FRAGMENTO.replace('void main() {', `in vec2 v_celda;
uniform float u_celdas;
uniform mat4 u_relevo;
void main() {
  ivec2 celda = ivec2(clamp(floor(v_celda * u_celdas), 0.0, u_celdas - 1.0));
  float peso = u_relevo[celda.x][celda.y];
  if (peso < 0.999 && fract(52.9829189 * fract(dot(floor(gl_FragCoord.xy), vec2(0.06711056, 0.00583715)))) >= peso) discard;`);
  const VERTICE_RELEVO = VERTICE.replace('void main() {', 'out vec2 v_celda;\nvoid main() {\n  v_celda = a_pos / 8192.0;');
  // Qué celdas de z14 ya cubre la capa cercana. visibles: teselas que se dibujan; faltan: teselas
  // pedidas que no han llegado (ambas { z, x, y }). Una celda se cubre si la dibuja una tesela de
  // z14, o si la dibujan sus hijas y no falta ninguna.
  function celdasCubiertas(visibles, faltan) {
    const clave = (c) => { const k = 2 ** (c.z - 14); return Math.floor(c.x / k) + '/' + Math.floor(c.y / k); };
    const pend = new Set(faltan.filter((c) => c.z >= 14).map(clave)), r = new Set();
    for (const c of visibles) if (c.z >= 14 && (c.z === 14 || !pend.has(clave(c)))) r.add(clave(c));
    return r;
  }

  // opciones: { capaML ('construcciones-3d'), fuente ('catastro'), id ('luz-edificios'),
  //   lejos ([250, 5000] m: dónde empieza la bruma y su escala), alFallar(motivo),
  //   fotos (['orto', 'orto-cerca']: capas raster de la foto del piso, de fuente con el mismo id),
  //   tinte (true: pone también el tinte de la hora; una segunda luz, la de las partes de OSM,
  //   va con false para no teñir la escena dos veces),
  //   relevo (fuente de la ciudad cercana: esta luz pinta la lejana solo donde la otra no llega),
  //   muros (true: antes de z16, los muros bajos con la paleta de fachada y no con el color del techo) }
  function crear(opciones) {
    const op = Object.assign({ capaML: 'construcciones-3d', fuente: 'catastro', id: 'luz-edificios', lejos: [250, 5000], fotos: ['orto', 'orto-cerca'], tinte: true, relevo: null, muros: true }, opciones);
    const celdas = new Map();       // celda de z14 → { v: peso de la ciudad lejana, t }
    let mapa = null, gl = null, prog = null, vao = null, loc = {}, caida = false, tapado = null, cielo = null, acabado = null, material = null;
    const est = { activa: false, sinWebGL2: false, error: null, teselas: 0, segmentos: 0, ms: 0, foto: 'sin foto', fotoTeselas: 0, fotoMs: 0, fotoVeces: 0 };
    const m32 = new Float32Array(16);
    const paletaGL = new Float32Array(24 * 4);
    let nPaleta = 0;

    // Lo que dice el sol: de sol-barra.js si está prendido; si no, un día claro.
    function solActual() {
      const sb = raiz.Bogotwin && raiz.Bogotwin.solBarra;
      const S = sb && sb.estado;
      if (S && S.activo && S.sol) return { activo: true, altura: S.sol.altura, azimut: S.sol.azimut, intensidad: S.ahora && S.cielo ? S.cielo.intensidad : 1, aire: S.brumaAire || 0, escalaAireM: S.escalaAireM || 0 };
      // De noche, antes de que llegue la barra, el sol del arranque (mapa.js, B.solArranque).
      const A = raiz.Bogotwin && raiz.Bogotwin.solArranque;
      if (A) return { activo: true, altura: A.altura, azimut: A.azimut, intensidad: 1, aire: 0, escalaAireM: 0 };
      return { activo: false, altura: 45, azimut: 180, intensidad: 1, aire: 0, escalaAireM: 0 };
    }

    // Lluvia medida hace poco, solo en «Ahora»: una hora que la persona elige se dibuja seca.
    let lluviaT = -1e9, lluviaDe = null;
    function ponerLluvia() {
      const B = raiz.Bogotwin || {}, S = B.solBarra && B.solBarra.estado, t = performance.now();
      const sab = !S || !S.activo || S.ahora ? B.ultimoCielo && B.ultimoCielo.fuentes && B.ultimoCielo.fuentes.lluvia_sab : null;
      if (sab === lluviaDe && t - lluviaT < 60000) return;
      lluviaT = t; lluviaDe = sab;
      tapado.lluvia = TAPADO.mojadas(sab, Date.now()).map((e) => { const c = raiz.maplibregl.MercatorCoordinate.fromLngLat(e); return { x: c.x, y: c.y, f: e.f }; });
    }

    // El cielo de esta hora: las nubes de «Ahora» son las del aeropuerto; a otra hora, unas pocas.
    function componerCielo() {
      const sol = solActual(), B = raiz.Bogotwin || {}, S = B.solBarra && B.solBarra.estado;
      const t = sol.activo ? tinte(sol.altura, sol.azimut, sol.intensidad) : [1, 1, 1];
      cielo.bruma = paleta(sol.altura, sol.intensidad, sol.azimut, sol.aire, sol.escalaAireM).bruma.slice(0, 3).map((v, i) => v * t[i]);
      cielo.componer({ ms: S && S.activo ? Date.UTC(S.anio, S.mes - 1, S.dia, 5, S.min) : 0, altura: sol.altura, azimut: sol.azimut, aire: sol.aire, ahora: !!(S && S.activo && S.ahora), clave: S && S.cielo ? S.cielo.clave : 'sinDato' });
    }

    // La luz de MapLibre, como la usa su sombreador de extrusiones (ancla «viewport» gira con el mapa).
    function luzML() {
      const L = mapa.style.light;
      const p = L.properties.get('position');
      let x = p.x, y = p.y;
      if (L.properties.get('anchor') === 'viewport') {
        const b = mapa.transform.bearingInRadians || 0, c = Math.cos(b), s = Math.sin(b);
        [x, y] = [x * c - y * s, x * s + y * c];
      }
      return [x, y, p.z];
    }

    function caminoCamara() {
      const t = mapa.transform;
      let ll = null;
      try { ll = t && t.getCameraLngLat ? t.getCameraLngLat() : null; } catch (e) { ll = null; }
      return raiz.maplibregl.MercatorCoordinate.fromLngLat(ll || mapa.getCenter());
    }

    function apuntar(vb, desde) {
      for (const a of vb.attributes) {
        const i = LUGAR[a.name];
        if (i === undefined) continue;
        gl.enableVertexAttribArray(i);
        gl.vertexAttribPointer(i, a.components, TIPOS[a.type], false, vb.itemSize, a.offset + vb.itemSize * desde);
      }
    }

    // Vuelve a pintar MapLibre: con su opacidad y, la ciudad lejana, solo hasta z14.
    function soltarCapa(m) {
      if (!m.getLayer(op.capaML)) return;
      m.setPaintProperty(op.capaML, 'fill-extrusion-opacity', OPACIDAD);
      if (op.relevo) m.setLayerZoomRange(op.capaML, 12, 14);
    }

    // Pesos de las celdas de z14 en este cuadro. Lo que aparece de nuevo sale completo; lo que la
    // ciudad cercana cubre se va en RELEVO_MS (de una vez si se pidió reducir movimiento).
    let quieto = null, cubiertas = null, antes = 0;
    function prepararRelevo(tms) {
      const ahora = performance.now(), dt = Math.min(100, ahora - antes);
      antes = ahora;
      if (!quieto) quieto = raiz.matchMedia ? raiz.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
      const tm = tms[op.relevo];
      cubiertas = new Set();
      if (tm && mapa.getZoom() >= 14) {
        const vis = tm.getVisibleCoordinates().map((c) => c.canonical), faltan = [];
        for (const id of tm.getIds()) { const t = tm.getTileByID(id); if (t && !t.hasData()) faltan.push(t.tileID.canonical); }
        cubiertas = celdasCubiertas(vis, faltan);
      }
      for (const k of celdas.keys()) if (!cubiertas.has(k)) celdas.delete(k);
      let cambia = false;
      for (const k of cubiertas) {
        const v = celdas.has(k) ? celdas.get(k) : (vistas.has(k) && !quieto.matches ? 1 : 0);
        const w = Math.max(0, v - dt / RELEVO_MS);
        celdas.set(k, w);
        if (w > 0) cambia = true;
      }
      vistas.clear();
      if (cambia) mapa.triggerRepaint();
    }
    const vistas = new Set();       // celdas que la ciudad lejana pintó en el cuadro anterior
    const m4 = new Float32Array(16);
    function pesosDe(c) {
      const n = 2 ** (14 - c.z);
      let alguno = false;
      m4.fill(0);
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const k = (c.x * n + i) + '/' + (c.y * n + j), v = celdas.has(k) ? celdas.get(k) : 1;
        m4[i * 4 + j] = v;
        if (v > 0) { alguno = true; vistas.add(k); }
      }
      return alguno ? n : 0;
    }

    function fallar(motivo) {
      if (caida) return;
      caida = true;
      est.error = String(motivo && motivo.message || motivo);
      est.activa = false;
      // Vuelve la capa de MapLibre; la nuestra se quita fuera del cuadro que se está dibujando.
      if (mapa) soltarCapa(mapa);
      const m = mapa;
      setTimeout(() => { if (m && m.getLayer(op.id)) m.removeLayer(op.id); }, 0);
      if (op.alFallar) op.alFallar(est.error);
    }

    const capa = {
      id: op.id,
      type: 'custom',
      renderingMode: '3d',
      minzoom: op.relevo ? 12 : 14,
      onAdd(m, contexto) {
        mapa = m;
        gl = contexto;
        caida = false;
        est.error = null;
        try {
          if (typeof WebGL2RenderingContext === 'undefined' || !(gl instanceof WebGL2RenderingContext)) { est.sinWebGL2 = true; throw new Error('sin WebGL2'); }
          const s = mapa.style;
          const tm = s && (s.tileManagers || s.sourceCaches || {})[op.fuente];
          if (!tm || typeof tm.getVisibleCoordinates !== 'function' || !mapa.transform || typeof mapa.transform.getProjectionData !== 'function' || !s.light) {
            throw new Error('esta versión de MapLibre no expone lo que hace falta');
          }
          prog = programa(gl, op.relevo ? VERTICE_RELEVO : VERTICE, op.relevo ? FRAGMENTO_RELEVO : FRAGMENTO, LUGAR);
          for (const u of ['u_matriz', 'u_con_terreno', 'u_terrain', 'u_terrain_dim', 'u_terrain_matrix', 'u_terrain_unpack', 'u_terrain_exaggeration',
            'u_camara', 'u_unidades_m', 'u_luz', 'u_calido', 'u_frio', 'u_techo', 'u_ao', 'u_contacto', 'u_bruma', 'u_lejos_m', 'u_encendidas',
            'u_paleta', 'u_npaleta', 'u_noche_mat', 'u_uvC', 'u_uvL', 'u_fotoC', 'u_fotoL', 'u_foto', 'u_orto_ajuste', 'u_foto_alto', 'u_solh', 'u_noche', 'u_cielo', 'u_camara_alto', 'u_lugar', 'u_tap', 'u_tapC', 'u_tapL', 'u_tapUC', 'u_tapUL', 'u_tapA', 'u_celdas', 'u_relevo', 'u_muros', 'u_moja', 'u_nmoja', 'u_env', 'u_con_env', 'u_sol3', 'u_solc', 'u_mat', 'u_con_mat']) loc[u] = gl.getUniformLocation(prog, u);
          vao = gl.createVertexArray();
          const pal = (raiz.Bogotwin && raiz.Bogotwin.PALETA_FACHADA) || [];
          nPaleta = Math.min(24, pal.length);
          const rgb = pal.slice(0, nPaleta).map(hexRgb), grupos = gruposPaleta(rgb);
          for (let i = 0; i < nPaleta; i++) paletaGL.set(rgb[i].concat(grupos[i]), i * 4);
          if (op.fotos.length) try { prepararFoto(); } catch (e) { apagarFoto(e); }
          // Una sola cuenta de lo que tapan los vecinos para las dos luces (Catastro y OSM).
          if (TAPADO && TAPADO.crear) {
            if (!mapa._bogotwinTapado) mapa._bogotwinTapado = TAPADO.crear(mapa, gl);
            tapado = mapa._bogotwinTapado;
            tapado.camara = caminoCamara;
            if (!op.relevo) tapado.sumar(op.id, op.capaML, op.fuente);
          }
          if (CIELO_HDR && CIELO_HDR.crear) {
            if (!mapa._bogotwinCielo) mapa._bogotwinCielo = CIELO_HDR.crear(mapa, gl, { fino: !matchMedia('(pointer: coarse)').matches, estrellas: () => fetch('estrellas.json').then((q) => { if (!q.ok) throw new Error('estrellas'); return q.json(); }) });
            cielo = mapa._bogotwinCielo;
            if (MATERIALES && MATERIALES.crear) {
              if (!mapa._bogotwinMateriales) mapa._bogotwinMateriales = MATERIALES.crear(gl, CIELO_HDR);
              material = mapa._bogotwinMateriales;
            }
          }
          est.activa = true;
          mapa.setPaintProperty(op.capaML, 'fill-extrusion-opacity', 0);
          if (op.relevo) mapa.setLayerZoomRange(op.capaML, 12, 24);
        } catch (e) {
          gl = gl instanceof (raiz.WebGL2RenderingContext || Object) ? gl : null;
          fallar(e);
        }
      },
      onRemove() {
        if (gl && prog) gl.deleteProgram(prog);
        if (gl && vao) gl.deleteVertexArray(vao);
        prog = null; vao = null;
        if (gl) soltarFoto();
        if (tapado) { tapado.quitar(op.id); tapado = null; }
        if (cielo && op.tinte) { cielo.soltar(); delete mapa._bogotwinCielo; }
        if (material && op.tinte) { material.soltar(); delete mapa._bogotwinMateriales; }
        cielo = null; material = null;
        if (mapa) soltarCapa(mapa);
        est.activa = false;
        mapa = null; gl = null;
      },
      // Antes del cuadro, fuera de la pantalla: arma los mosaicos de la foto de los techos.
      prerender() {
        if (caida || !prog || !mapa) return;
        if (F.prog) try { componerFoto(); } catch (e) { apagarFoto(e); }
        if (cielo && op.tinte) componerCielo();
        if (tapado && op.tinte) {
          const sol = solActual(), p = paleta(sol.altura, sol.intensidad, sol.azimut, sol.aire, sol.escalaAireM);
          tapado.cielo.bruma = p.bruma; tapado.cielo.alto = p.cieloAlto; tapado.cielo.brillo = sol.intensidad < 0.75 ? 0 : 1;
          tapado.sombraLejos = mapa.getLayer('sombras') ? 0.36 : 0;
          ponerLluvia();
          tapado.componer(caminoCamara(), sol);
        }
      },
      render() {
        if (caida || !prog || !mapa) return;
        try { dibujar(); } catch (e) { fallar(e); }
      }
    };

    // ── Foto aérea en los techos ─────────────────────────────────────────
    // Las teselas de la foto que MapLibre ya tiene en la GPU para pintar el piso se copian, cada
    // una en su lugar, a dos mosaicos en planta (cerca y lejos de la cámara). El techo de cada
    // edificio lee el mosaico en su punto de la planta. No se baja nada aparte: si la foto del
    // piso cambia de origen, los techos la siguen. Si algo de esto falla, solo se apaga la foto.
    const F = { prog: null, vao: null, buf: null, loc: null, mos: [], visto: new Map(), ultimo: -1e9, pendiente: false, lista: false, ajuste: [0, 1, 0, 1], opacidad: 0, aniso: null };
    function prepararFoto() {
      F.prog = programa(gl, FOTO_V, FOTO_F, { a_pos: 0 });
      F.loc = { u_rect: gl.getUniformLocation(F.prog, 'u_rect'), u_tex: gl.getUniformLocation(F.prog, 'u_tex'), u_alfa: gl.getUniformLocation(F.prog, 'u_alfa') };
      F.vao = gl.createVertexArray();
      gl.bindVertexArray(F.vao);
      F.buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, F.buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER, null);
      F.aniso = gl.getExtension('EXT_texture_filter_anisotropic');
      F.mos = CASCADAS.map((c) => {
        const tex = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, tex);
        gl.texStorage2D(gl.TEXTURE_2D, Math.log2(c.px) + 1, gl.RGBA8, c.px, c.px);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        if (F.aniso) gl.texParameterf(gl.TEXTURE_2D, F.aniso.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(8, gl.getParameter(F.aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
        const fbo = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
        const ok = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE;
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        if (!ok) throw new Error('el mosaico de la foto no se pudo armar');
        return { lado: c.lado, px: c.px, tex, fbo, org: [0, 0], S: 1, clave: '', lleno: false };
      });
      gl.bindTexture(gl.TEXTURE_2D, null);
      est.foto = 'lista';
    }
    function soltarFoto() {
      if (F.prog) gl.deleteProgram(F.prog);
      if (F.vao) gl.deleteVertexArray(F.vao);
      if (F.buf) gl.deleteBuffer(F.buf);
      for (const m of F.mos) { gl.deleteTexture(m.tex); gl.deleteFramebuffer(m.fbo); }
      F.prog = null; F.vao = null; F.buf = null; F.mos = []; F.lista = false; F.visto.clear();
    }
    function apagarFoto(e) {
      est.foto = 'apagada: ' + String(e && e.message || e);
      try { if (gl) { gl.bindFramebuffer(gl.FRAMEBUFFER, null); soltarFoto(); } } catch (e2) { /* nada */ }
      F.lista = false;
    }
    // Las capas de la foto que se ven ahora (existen, visibles y dentro de su zoom).
    function capasFoto() {
      const z = mapa.getZoom(), s = mapa.style, tms = s.tileManagers || s.sourceCaches || {};
      const r = [];
      for (const id of op.fotos) {
        const l = mapa.getLayer(id);
        if (!l || mapa.getLayoutProperty(id, 'visibility') === 'none') continue;
        if (z < (l.minzoom || 0) || z >= (l.maxzoom || 99)) continue;
        const tm = tms[l.source || id];
        if (tm && typeof tm.getVisibleCoordinates === 'function') r.push({ id, l, tm });
      }
      return r;
    }
    function componerFoto() {
      const t0 = performance.now();
      const capas = capasFoto();
      if (!capas.length) { F.lista = false; F.opacidad = 0; est.foto = 'sin foto'; est.fotoTeselas = 0; return; }
      // El color y la opacidad de la foto del piso, tal como los pinta MapLibre ahora (de día o de noche).
      const pint = capas[0].l.paint;
      const g = (k, d) => { const v = pint && pint.get ? pint.get(k) : d; return typeof v === 'number' ? v : d; };
      F.opacidad = g('raster-opacity', 1);
      F.ajuste = [factorSaturacion(g('raster-saturation', 0)), factorContraste(g('raster-contrast', 0)), g('raster-brightness-min', 0), g('raster-brightness-max', 1)];
      const ahora = performance.now();
      const teselas = [], vivas = new Set();
      for (const { id, tm } of capas) {
        for (const coord of tm.getVisibleCoordinates()) {
          const t = tm.getTile(coord);
          const tex = t && t.texture && t.texture.texture;
          if (!tex) continue;
          const clave = id + '/' + coord.key;
          vivas.add(clave);
          if (!F.visto.has(clave)) F.visto.set(clave, ahora);
          teselas.push({ coord, tex, clave, alfa: Math.min(1, (ahora - F.visto.get(clave)) / ENTRADA_MS) });
        }
      }
      for (const k of F.visto.keys()) if (!vivas.has(k)) F.visto.delete(k);
      teselas.sort((a, b) => a.coord.canonical.z - b.coord.canonical.z || a.clave.localeCompare(b.clave));
      const entrando = teselas.some((t) => t.alfa < 1);
      const cam = caminoCamara();
      const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * cam.y))) / RAD;
      const merc = 1 / (CIRC * Math.cos(lat * RAD));       // Mercator por metro
      const firma = teselas.map((t) => t.clave).join(',');
      const pendientes = F.mos.map((m) => {
        const S = m.lado * merc;
        const org = origenCascada(cam.x, cam.y, mapa.getBearing(), S);
        const clave = org.join(',') + '|' + firma;
        return { m, S, org, cambio: clave !== m.clave || entrando, clave };
      }).filter((p) => p.cambio);
      F.lista = F.mos.some((m) => m.lleno);
      est.fotoTeselas = teselas.length;
      if (!pendientes.length) { est.foto = 'lista'; return; }
      // Rehacer el mosaico cuesta: como mucho cada 100 ms, y se pide otro cuadro si quedó algo.
      if (ahora - F.ultimo < 100 && F.lista) { mapa.triggerRepaint(); return; }
      F.ultimo = ahora;
      gl.disable(gl.SCISSOR_TEST);
      gl.disable(gl.DEPTH_TEST);
      gl.disable(gl.STENCIL_TEST);
      gl.disable(gl.CULL_FACE);
      gl.depthMask(false);
      gl.colorMask(true, true, true, true);
      gl.enable(gl.BLEND);
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.useProgram(F.prog);
      gl.uniform1i(F.loc.u_tex, 0);
      gl.activeTexture(gl.TEXTURE0);
      gl.bindVertexArray(F.vao);
      gl.clearColor(0, 0, 0, 0);
      for (const { m, S, org, clave } of pendientes) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, m.fbo);
        gl.viewport(0, 0, m.px, m.px);
        gl.clear(gl.COLOR_BUFFER_BIT);
        for (const t of teselas) {
          const c = t.coord.canonical, n2 = 2 ** c.z;
          const x0 = (c.x / n2 + (t.coord.wrap || 0) - org[0]) / S, y0 = (c.y / n2 - org[1]) / S, k = 1 / (n2 * S);
          if (x0 > 1 || y0 > 1 || x0 + k < 0 || y0 + k < 0) continue;
          gl.bindTexture(gl.TEXTURE_2D, t.tex);
          gl.uniform4f(F.loc.u_rect, x0, y0, x0 + k, y0 + k);
          gl.uniform1f(F.loc.u_alfa, t.alfa);
          gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
        }
        gl.bindTexture(gl.TEXTURE_2D, m.tex);
        gl.generateMipmap(gl.TEXTURE_2D);
        m.S = S; m.org = org; m.clave = clave; m.lleno = true;
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.bindVertexArray(null);
      gl.bindTexture(gl.TEXTURE_2D, null);
      F.lista = true;
      if (entrando) mapa.triggerRepaint();
      est.foto = 'lista';
      est.fotoMs = performance.now() - t0; est.fotoVeces++;
    }

    function dibujar() {
      const t0 = performance.now();
      const s = mapa.style;
      const capaML = s.getLayer ? s.getLayer(op.capaML) : mapa.getLayer(op.capaML);
      const tm = (s.tileManagers || s.sourceCaches)[op.fuente];
      if (!capaML || !tm) throw new Error('falta la capa o la fuente');
      if (mapa.getLayoutProperty(op.capaML, 'visibility') === 'none') return;
      const ter = mapa.terrain || null;
      const sol = solActual();
      const p = paleta(sol.altura, sol.intensidad, sol.azimut, sol.aire, sol.escalaAireM);
      const cam = caminoCamara();

      gl.useProgram(prog);
      gl.uniform3fv(loc.u_luz, luzML());
      gl.uniform3fv(loc.u_calido, p.calido);
      gl.uniform3fv(loc.u_frio, p.frio);
      gl.uniform1f(loc.u_techo, p.techo);
      gl.uniform1f(loc.u_ao, p.ao);
      gl.uniform1f(loc.u_contacto, p.contacto);
      gl.uniform4fv(loc.u_bruma, p.bruma);
      gl.uniform2f(loc.u_lejos_m, op.lejos[0] * p.lejos[0], p.escalaM || op.lejos[1] * p.lejos[1]);
      gl.uniform1f(loc.u_encendidas, p.encendidas);
      gl.uniform2fv(loc.u_solh, haciaSol(sol.azimut));
      gl.uniform1f(loc.u_noche, p.noche);
      gl.uniform3fv(loc.u_cielo, p.cieloAlto);
      gl.uniform1f(loc.u_camara_alto, mapa.transform.getCameraAltitude ? mapa.transform.getCameraAltitude() : 300);
      gl.uniform1f(loc.u_con_terreno, ter ? 1 : 0);
      gl.uniform1i(loc.u_terrain, 3);
      gl.uniform4fv(loc.u_paleta, paletaGL);
      gl.uniform1i(loc.u_npaleta, nPaleta);
      gl.uniform3fv(loc.u_noche_mat, NOCHE_MATERIAL);
      // La foto de los techos: siempre hay una textura en las unidades 4 y 5 (aunque no se use).
      const conFoto = F.lista && F.mos.length === 2 && F.opacidad > 0;
      gl.uniform1f(loc.u_foto, conFoto ? F.opacidad : 0);
      gl.uniform4fv(loc.u_orto_ajuste, F.ajuste);
      gl.uniform2f(loc.u_foto_alto, FOTO_ALTO[0], FOTO_ALTO[1]);
      if (tapado) tapado.usar(loc, cam);
      if (cielo) cielo.usar(loc, sol.intensidad < 0.75 ? 0 : 1);
      if (material) material.usar(loc);
      gl.uniform1i(loc.u_fotoC, 4);
      gl.uniform1i(loc.u_fotoL, 5);
      if (F.mos.length === 2) {
        gl.activeTexture(gl.TEXTURE4);
        gl.bindTexture(gl.TEXTURE_2D, F.mos[0].tex);
        gl.activeTexture(gl.TEXTURE5);
        gl.bindTexture(gl.TEXTURE_2D, F.mos[1].tex);
      }
      // Lo mismo que MapLibre para las extrusiones: se descartan las caras de atrás.
      gl.enable(gl.CULL_FACE);
      gl.cullFace(gl.BACK);
      gl.frontFace(gl.CCW);
      gl.bindVertexArray(vao);

      let nt = 0, ns = 0;
      if (op.relevo) prepararRelevo(s.tileManagers || s.sourceCaches);
      for (const coord of tm.getVisibleCoordinates()) {
        const tile = tm.getTile(coord);
        const bucket = tile && tile.getBucket(capaML);
        if (!bucket || !bucket.layoutVertexBuffer || !bucket.indexBuffer) continue;
        const pc = bucket.programConfigurations.get(capaML.id);
        let alto = null, color = null, base = null;
        for (const vb of pc.getPaintVertexBuffers()) {
          const n = vb.attributes[0] && vb.attributes[0].name;
          if (n === 'a_height') alto = vb; else if (n === 'a_color') color = vb; else if (n === 'a_base') base = vb;
        }
        if (!alto || !color) throw new Error('el alto o el color no vienen por edificio');
        if (op.relevo) {
          const n = pesosDe(coord.canonical);
          if (!n) continue;
          gl.uniform1f(loc.u_celdas, n);
          gl.uniformMatrix4fv(loc.u_relevo, false, m4);
        }
        const pd = mapa.transform.getProjectionData({ overscaledTileID: coord, applyGlobeMatrix: true, applyTerrainMatrix: true });
        m32.set(pd.mainMatrix);
        gl.uniformMatrix4fv(loc.u_matriz, false, m32);
        const c = coord.canonical, n2 = 2 ** c.z;
        const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (c.y + 0.5) / n2))) / RAD;
        gl.uniform1f(loc.u_unidades_m, EXT * n2 / (CIRC * Math.cos(lat * RAD)));
        gl.uniform2f(loc.u_camara, (cam.x * n2 - c.x) * EXT, (cam.y * n2 - c.y) * EXT);
        const e16 = 2 ** (16 - c.z);
        gl.uniform3f(loc.u_lugar, ((c.x * e16) % 64) * EXT, ((c.y * e16) % 64) * EXT, e16);
        // De unidades de esta tesela al mosaico de la foto: (x / EXT + c.x) / 2^z, menos el origen, entre el lado.
        for (let i = 0; i < 2; i++) {
          const m = F.mos[i];
          const u = i ? loc.u_uvL : loc.u_uvC;
          if (m) gl.uniform3f(u, 1 / (EXT * n2 * m.S), ((c.x / n2 + (coord.wrap || 0)) - m.org[0]) / m.S, (c.y / n2 - m.org[1]) / m.S);
          else gl.uniform3f(u, 0, -1, -1);
        }
        const conCentroide = !!(ter && bucket.centroidVertexBuffer);
        if (conCentroide) {
          const td = ter.getTerrainData(coord);
          gl.activeTexture(gl.TEXTURE3);
          gl.bindTexture(gl.TEXTURE_2D, td.texture);
          gl.uniform1f(loc.u_terrain_dim, td.u_terrain_dim);
          m32.set(td.u_terrain_matrix);
          gl.uniformMatrix4fv(loc.u_terrain_matrix, false, m32);
          gl.uniform4fv(loc.u_terrain_unpack, td.u_terrain_unpack);
          gl.uniform1f(loc.u_terrain_exaggeration, td.u_terrain_exaggeration);
        }
        gl.uniform1f(loc.u_con_terreno, conCentroide ? 1 : 0);
        gl.uniform1f(loc.u_muros, op.muros && c.z < 16 ? 1 : 0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, bucket.indexBuffer.buffer);
        for (const seg of bucket.segments.get()) {
          gl.bindBuffer(gl.ARRAY_BUFFER, bucket.layoutVertexBuffer.buffer);
          apuntar(bucket.layoutVertexBuffer, seg.vertexOffset);
          gl.bindBuffer(gl.ARRAY_BUFFER, alto.buffer);
          apuntar(alto, seg.vertexOffset);
          gl.bindBuffer(gl.ARRAY_BUFFER, color.buffer);
          apuntar(color, seg.vertexOffset);
          if (base) {
            gl.bindBuffer(gl.ARRAY_BUFFER, base.buffer);
            apuntar(base, seg.vertexOffset);
          } else {
            gl.disableVertexAttribArray(LUGAR.a_base);
            gl.vertexAttrib1f(LUGAR.a_base, 0);
          }
          if (conCentroide) {
            gl.bindBuffer(gl.ARRAY_BUFFER, bucket.centroidVertexBuffer.buffer);
            apuntar(bucket.centroidVertexBuffer, seg.vertexOffset);
          } else {
            gl.disableVertexAttribArray(LUGAR.a_centroid);
            gl.vertexAttrib2f(LUGAR.a_centroid, 0, 0);
          }
          gl.drawElements(gl.TRIANGLES, seg.primitiveLength * 3, gl.UNSIGNED_SHORT, seg.primitiveOffset * 6);
          ns++;
        }
        nt++;
      }
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER, null);
      gl.activeTexture(gl.TEXTURE5);
      gl.bindTexture(gl.TEXTURE_2D, null);
      gl.activeTexture(gl.TEXTURE4);
      gl.bindTexture(gl.TEXTURE_2D, null);
      gl.activeTexture(gl.TEXTURE0);
      gl.disable(gl.CULL_FACE);
      est.teselas = nt; est.segmentos = ns; est.ms = performance.now() - t0;
    }

    // ── Tinte de la hora ─────────────────────────────────────────────────
    // Un cuadro de pantalla completa que multiplica toda la escena (cielo, relieve, calles y
    // edificios; los rótulos quedan encima, sin teñir). Un solo dibujo, sin descarga. Solo con
    // la barra del sol prendida: sin hora elegida no hay tinte.
    const IDT = op.id + '-tinte', IDP = 'cielo-tapado-piso';
    let tg = null, tprog = null, tvao = null, tbuf = null, tloc = null;
    const capaTinte = {
      id: IDT,
      type: 'custom',
      renderingMode: '3d',
      onAdd(m, contexto) {
        tg = contexto;
        try {
          if (typeof WebGL2RenderingContext === 'undefined' || !(tg instanceof WebGL2RenderingContext)) throw new Error('sin WebGL2');
          tprog = tg.createProgram();
          tg.attachShader(tprog, compilar(tg, tg.VERTEX_SHADER, TINTE_V));
          tg.attachShader(tprog, compilar(tg, tg.FRAGMENT_SHADER, TINTE_F));
          tg.bindAttribLocation(tprog, 0, 'a_pos');
          tg.linkProgram(tprog);
          if (!tg.getProgramParameter(tprog, tg.LINK_STATUS)) throw new Error('programa del tinte');
          tloc = tg.getUniformLocation(tprog, 'u_tinte');
          tvao = tg.createVertexArray();
          tg.bindVertexArray(tvao);
          tbuf = tg.createBuffer();
          tg.bindBuffer(tg.ARRAY_BUFFER, tbuf);
          tg.bufferData(tg.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), tg.STATIC_DRAW);
          tg.enableVertexAttribArray(0);
          tg.vertexAttribPointer(0, 2, tg.FLOAT, false, 0, 0);
          tg.bindVertexArray(null);
        } catch (e) {
          est.errorTinte = String(e && e.message || e);
          tprog = null;
          setTimeout(() => { if (m.getLayer(IDT)) m.removeLayer(IDT); }, 0);
        }
      },
      onRemove() {
        if (tg && tprog) tg.deleteProgram(tprog);
        if (tg && tvao) tg.deleteVertexArray(tvao);
        if (tg && tbuf) tg.deleteBuffer(tbuf);
        tprog = null; tvao = null; tbuf = null; tg = null;
      },
      render() {
        if (!tprog) return;
        const sol = solActual();
        if (!sol.activo) { est.tinte = null; return; }
        const t = tinte(sol.altura, sol.azimut, sol.intensidad);
        est.tinte = t;
        if (t.every((v) => v > 0.995)) return;
        tg.useProgram(tprog);
        tg.uniform3fv(tloc, t);
        tg.disable(tg.DEPTH_TEST);
        tg.disable(tg.STENCIL_TEST);
        tg.disable(tg.CULL_FACE);
        tg.enable(tg.BLEND);
        tg.blendFunc(tg.DST_COLOR, tg.ZERO);    // multiplicar
        tg.bindVertexArray(tvao);
        tg.drawArrays(tg.TRIANGLE_STRIP, 0, 4);
        tg.bindVertexArray(null);
      }
    };

    // El tinte y el cielo van después de todo lo sólido (la ciudad lejana y los árboles llegan más
    // tarde y quedaban encima) y antes de las troncales y los rótulos. El cielo no se tiñe: su color
    // ya es el de la hora.
    function ordenar() {
      const m = mapa;
      if (!m || !m.getLayer(IDT)) return;
      const ids = m.getLayersOrder(), fin = ids.findIndex((x) => x === 'troncal' || x === 'metro-estaciones' || x === 'rotulos');
      const van = [IDT, 'cielo-hdr', 'particulas', 'acabado'].filter((x) => m.getLayer(x)), corte = fin < 0 ? ids.length : fin;
      if (ids.slice(corte - van.length, corte).join() === van.join()) return;
      for (const x of van) m.moveLayer(x, fin < 0 ? undefined : ids[fin]);
    }

    return {
      capa,
      capaTinte,
      estado: est,
      acabado: () => acabado,
      // Pone la capa sobre construcciones-3d. Devuelve false si no se pudo.
      prender(m) {
        if (m.getLayer(op.id) || !m.getLayer(op.capaML)) return !!m.getLayer(op.id);
        if (est.error) return false;
        const capas = m.getStyle().layers.map((l) => l.id);
        const sig = capas[capas.indexOf(op.capaML) + 1];
        m.addLayer(capa, sig);
        if (op.tinte && tapado && !m.getLayer(IDP)) {
          m.addLayer(tapado.capaPiso, op.capaML);
          // Lagos, embalses y ríos anchos, para el reflejo. No pinta nada: solo deja su forma en la GPU.
          if (m.getSource('osm') && !m.getLayer(tapado.AGUA)) m.addLayer({ id: tapado.AGUA, type: 'fill', source: 'osm', 'source-layer': 'agua', minzoom: 14,
            filter: ['all', ['==', ['geometry-type'], 'Polygon'], ['==', ['get', 'clase'], 'cuerpo']], paint: { 'fill-opacity': 0 } }, IDP);
        }
        if (op.tinte) {
          const antes = m.getLayer('rotulos') ? 'rotulos' : undefined;
          if (!m.getLayer(IDT)) m.addLayer(capaTinte, antes);
          if (cielo && !m.getLayer(cielo.capa.id)) m.addLayer(cielo.capa, antes);
          const A = raiz.Bogotwin && raiz.Bogotwin.acabado;
          const PA = raiz.Bogotwin && raiz.Bogotwin.particulas, C = raiz.Bogotwin && raiz.Bogotwin.calidad;
          if (cielo && PA && !m.getLayer('particulas')) m.addLayer(PA.crear(m, gl, { camara: caminoCamara, sol: solActual, hora: cielo.hora, lluvia: () => (tapado ? tapado.lluvia : []), alcance: TAPADO ? TAPADO.ALCANCE : [1200, 2800],
            nivel: () => (C && C.efectos ? C.efectos() : 2) }).capa, antes);
          if (cielo && A && !m.getLayer('acabado')) {
            acabado = A.crear(m, gl, { tapado, camara: caminoCamara, sol: solActual, hora: cielo.hora, cielo, bruma: () => cielo.bruma, lluvia: (c) => (PA && tapado ? PA.lluviaAqui(tapado.lluvia, c, TAPADO.ALCANCE) : 0) });
            m.addLayer(acabado.capa, antes);
          }
          ordenar();
          m.off('idle', ordenar); m.on('idle', ordenar);
        }
        return est.activa;
      },
      apagar(m) {
        if (op.tinte) m.off('idle', ordenar);
        if (m.getLayer(IDT)) m.removeLayer(IDT);
        for (const x of ['acabado', 'particulas', 'cielo-hdr']) if (op.tinte && m.getLayer(x)) m.removeLayer(x);
        if (op.tinte && m.getLayer(IDP)) m.removeLayer(IDP);
        if (op.tinte && m.getLayer('agua-espejo')) m.removeLayer('agua-espejo');
        if (m.getLayer(op.id)) m.removeLayer(op.id);
        soltarCapa(m);
      }
    };
  }

  const luzEdificios = { crear, paleta, tinte, deNoche, brumaHora, brumaHex, brumaAireHex, encendidas,
    pesoFoto, FOTO_ALTO, factorSaturacion, factorContraste, CASCADAS, origenCascada,
    indicePaleta, gruposPaleta, semilla, fachada, TIPOS_FACHADA, NOCHE_MATERIAL, hexRgb,
    LUZ_GLSL, BRUMA_GLSL, celdasCubiertas, curvaCamara, haciaSol, semillaLugar, cubre };
  if (typeof module === 'object' && module.exports) module.exports = luzEdificios;
  if (raiz && typeof raiz === 'object' && typeof raiz.document !== 'undefined') {
    raiz.Bogotwin = raiz.Bogotwin || {};
    raiz.Bogotwin.luzEdificios = luzEdificios;
  }
})(typeof window !== 'undefined' ? window : globalThis);
