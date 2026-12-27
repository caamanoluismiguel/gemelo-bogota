'use strict';
// Hitos 3D en la vista «Cómo se ve»: la Torre Colpatria, la Plaza de toros La Santamaría, la
// Biblioteca Virgilio Barco y la Plaza de Bolívar con lo que la rodea (la Catedral Primada, la
// Capilla del Sagrario, el Palacio Arzobispal, el Capitolio, el Palacio Liévano, el de Justicia, la
// Casa del Florero y el monumento a Bolívar), con su forma, en vez de la caja de Catastro.
//
// Qué es cada modelo lo dice hitos/catalogo.json y el archivo de procedencia de cada uno. Los dos
// primeros están modelados en código a partir de la huella de Catastro y de un alto con fuente
// pública (pipelines/hitos/modelar.js): son un supuesto ilustrativo, no una medida. La Virgilio
// Barco es una fotogrametría CC BY 4.0 de arielbustamanteg (GLB con textura), recortada y ubicada
// por pipelines/hitos/fotogrametria.js. La plaza y sus edificios son el modelo 3D de Luis Miguel
// Caamaño, aligerado por pipelines/hitos/catedral-luis: cada uno en dos versiones, una liviana y
// otra completa que solo baja cuando la cámara está a menos de 420 m (200 m en el teléfono).
//
// Cómo trabaja: una capa propia de MapLibre en 3D (comparte la profundidad con los edificios).
// Solo baja lo que la cámara tiene al frente (zoom 14 o más y a menos de 2 km), de lo que se ve más
// grande a lo más chico y de a pocos; lo que queda atrás se guarda un rato, con un tope de memoria.
// Con la cámara de prisa no baja nada, salvo el hito escogido en el menú, que va siempre de primero.
// El suelo sale del relieve (queryTerrainElevation) en el centro y el contorno del hito: el más
// bajo, y los muros bajan 6 m más, así nada queda flotando en una ladera. La luz es la misma de
// edificios-luz.js (cara al sol cálida, a la sombra fría, pie oscuro, bruma de lejos).
// Mientras el modelo se dibuja, la caja de Catastro de ese edificio se esconde
// (cajas-ocultas.js); si el modelo se va, la caja vuelve.
//
// Su sombra en el suelo la dibuja sombras-capa.js con las piezas «sombra» del catálogo.
//
// Si no hay WebGL2, si falta el catálogo o algo falla al dibujar, la capa se quita sola, las
// cajas vuelven y el visor queda como antes.
(function (raiz) {
  const CIRC = 40075016.686;
  const RAD = Math.PI / 180;
  const R_TIERRA = 6378137;

  // ── Piezas puras (se prueban en Node) ───────────────────────────────────

  // Lee un GLB (glTF 2.0 binario). Devuelve las partes de dibujo (un primitivo de triángulos
  // cada una) con sus atributos tal como vienen: { pos, nor, col, uv, idx, imagen }.
  // No aplica las transformaciones de los nodos: los modelos del catálogo vienen ya en metros,
  // con y arriba y el origen en el suelo del hito.
  const COMPONENTES = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
  const TIPOS = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
  function leerGlb(buf) {
    const ab = buf instanceof ArrayBuffer ? buf : buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
    const dv = new DataView(ab);
    if (ab.byteLength < 20 || dv.getUint32(0, true) !== 0x46546c67) throw new Error('no es un GLB');
    if (dv.getUint32(4, true) !== 2) throw new Error('GLB de una versión que no es la 2');
    let p = 12, json = null, bin = null;
    while (p + 8 <= ab.byteLength) {
      const largo = dv.getUint32(p, true), tipo = dv.getUint32(p + 4, true);
      const datos = new Uint8Array(ab, p + 8, largo);
      if (tipo === 0x4e4f534a) json = JSON.parse(new TextDecoder().decode(datos));
      else if (tipo === 0x004e4942) bin = datos;
      p += 8 + largo;
    }
    if (!json) throw new Error('GLB sin JSON');
    const vista = (i) => {
      const v = json.bufferViews[i];
      if (!bin || v.buffer !== 0) throw new Error('GLB con datos fuera del archivo');
      return { off: bin.byteOffset + (v.byteOffset || 0), largo: v.byteLength, paso: v.byteStride || 0 };
    };
    function accesor(i) {
      if (i === undefined) return null;
      const a = json.accessors[i];
      const T = TIPOS[a.componentType], n = COMPONENTES[a.type];
      if (!T || !n || a.bufferView === undefined || a.sparse) throw new Error('accesor que este lector no abre');
      const v = vista(a.bufferView);
      const tam = T.BYTES_PER_ELEMENT, ini = v.off + (a.byteOffset || 0);
      let datos;
      if (!v.paso || v.paso === n * tam) {
        if (ini % tam) datos = new T(ab.slice(ini, ini + a.count * n * tam));
        else datos = new T(ab, ini, a.count * n);
      } else {
        datos = new T(a.count * n);
        const src = new DataView(ab);
        const get = { 1: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32', 5120: 'getInt8' }[a.componentType];
        for (let k = 0; k < a.count; k++) for (let c = 0; c < n; c++) datos[k * n + c] = src[get](ini + k * v.paso + c * tam, true);
      }
      return { datos, n, tipo: a.componentType, normalizado: !!a.normalized, min: a.min, max: a.max };
    }
    function imagenDe(material) {
      const m = json.materials && json.materials[material];
      const t = m && m.pbrMetallicRoughness && m.pbrMetallicRoughness.baseColorTexture;
      if (!t || !json.textures) return null;
      const im = json.images && json.images[json.textures[t.index].source];
      if (!im || im.bufferView === undefined) return null;
      const v = vista(im.bufferView);
      return { bytes: new Uint8Array(ab, v.off, v.largo), mime: im.mimeType || 'image/jpeg' };
    }
    // Posiciones en 16 bits (KHR_mesh_quantization): el nodo trae la escala y el centro.
    function aMetros(pos, iMalla) {
      if (!pos || pos.n !== 3 || pos.tipo !== 5122 || !pos.normalizado) return pos;
      const n = (json.nodes || []).find((x) => x.mesh === iMalla) || {}, e = n.scale || [1, 1, 1], t = n.translation || [0, 0, 0];
      const d = new Float32Array(pos.datos.length);
      for (let i = 0; i < d.length; i++) d[i] = pos.datos[i] / 32767 * e[i % 3] + t[i % 3];
      return { datos: d, n: 3, tipo: 5126 };
    }
    const partes = [];
    for (const [iMalla, malla] of (json.meshes || []).entries()) {
      for (const pr of malla.primitives) {
        if (pr.mode !== undefined && pr.mode !== 4) continue;
        const at = pr.attributes;
        const pos = aMetros(accesor(at.POSITION), iMalla);
        if (!pos || pos.n !== 3 || pos.tipo !== 5126) throw new Error('posiciones que no son float32');
        let idx = accesor(pr.indices);
        if (!idx) { const d = new Uint32Array(pos.datos.length / 3); for (let i = 0; i < d.length; i++) d[i] = i; idx = { datos: d, n: 1, tipo: 5125 }; }
        let nor = accesor(at.NORMAL);
        if (!nor) nor = { datos: normales(pos.datos, idx.datos), n: 3, tipo: 5126 };
        partes.push({ pos, nor, col: accesor(at.COLOR_0), uv: accesor(at.TEXCOORD_0), idx, imagen: imagenDe(pr.material) });
      }
    }
    if (!partes.length) throw new Error('GLB sin triángulos');
    return { partes, asset: json.asset || {}, extras: json.extras || null };
  }

  // Normales por vértice (promedio de las caras) para los modelos que no las traen.
  function normales(pos, idx) {
    const n = new Float32Array(pos.length);
    for (let i = 0; i < idx.length; i += 3) {
      const a = 3 * idx[i], b = 3 * idx[i + 1], c = 3 * idx[i + 2];
      const ux = pos[b] - pos[a], uy = pos[b + 1] - pos[a + 1], uz = pos[b + 2] - pos[a + 2];
      const vx = pos[c] - pos[a], vy = pos[c + 1] - pos[a + 1], vz = pos[c + 2] - pos[a + 2];
      const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
      for (const k of [a, b, c]) { n[k] += nx; n[k + 1] += ny; n[k + 2] += nz; }
    }
    for (let i = 0; i < n.length; i += 3) {
      const L = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1;
      n[i] /= L; n[i + 1] /= L; n[i + 2] /= L;
    }
    return n;
  }

  function triangulos(glb) { return glb.partes.reduce((s, p) => s + p.idx.datos.length / 3, 0); }

  // Distancia en metros entre dos puntos cercanos (plano local; sobra para 2 km).
  function distanciaM(lon1, lat1, lon2, lat2) {
    const k = R_TIERRA * RAD;
    return Math.hypot((lon2 - lon1) * k * Math.cos((lat1 + lat2) / 2 * RAD), (lat2 - lat1) * k);
  }

  // Hitos a menos de radio metros de (lon, lat), del más cercano al más lejano.
  function cercanos(hitos, lon, lat, radio) {
    return hitos.map((h) => ({ h, d: distanciaM(lon, lat, h.lon, h.lat) })).filter((x) => x.d <= radio)
      .sort((a, b) => a.d - b.d).map((x) => x.h);
  }

  // Del modelo (metros: x este, y arriba, z sur, origen en el suelo del hito) al espacio de
  // recorte, con la matriz de MapLibre (que toma Mercator de 0 a 1 y la altura en las mismas
  // unidades). La traslación se suma en doble precisión, como en arboles.js.
  function matrizModelo(M, mx, my, sueloM, s, salida) {
    const o = salida || new Float64Array(16);
    for (let f = 0; f < 4; f++) {
      o[f] = M[f] * s;                  // x (este) → Mercator x
      o[4 + f] = M[8 + f] * s;          // y (arriba) → altura
      o[8 + f] = M[4 + f] * s;          // z (sur) → Mercator y
      o[12 + f] = M[f] * mx + M[4 + f] * my + M[8 + f] * sueloM * s + M[12 + f];
    }
    return o;
  }
  // Metros por unidad Mercator a esa latitud, al revés: unidades Mercator por metro.
  const mercPorMetro = (lat) => 1 / (CIRC * Math.cos(lat * RAD));

  // MapLibre mide las alturas con una Tierra de 6.371.008,8 m de radio y las distancias, como todos,
  // con la de Web Mercator (6.378.137 m). A 2.600 m de altura son 2,9 m: sin esto el hito se hunde.
  const ALTURA_ML = CIRC / (2 * Math.PI * 6371008.8);

  // Punto del modelo a píxeles de pantalla (o null si queda detrás de la cámara).
  function aPantalla(F, x, y, z, ancho, alto) {
    const cx = F[0] * x + F[4] * y + F[8] * z + F[12];
    const cy = F[1] * x + F[5] * y + F[9] * z + F[13];
    const cw = F[3] * x + F[7] * y + F[11] * z + F[15];
    if (!(cw > 1e-6)) return null;
    return [(cx / cw + 1) / 2 * ancho, (1 - cy / cw) / 2 * alto];
  }

  // Envolvente convexa de puntos en la pantalla.
  function envolvente(pts) {
    const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    if (p.length < 3) return p;
    const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lo = [], hi = [];
    for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
    for (let i = p.length - 1; i >= 0; i--) { const q = p[i]; while (hi.length >= 2 && cr(hi[hi.length - 2], hi[hi.length - 1], q) <= 0) hi.pop(); hi.push(q); }
    return lo.slice(0, -1).concat(hi.slice(0, -1));
  }
  function dentro(pt, r) {
    let d = false;
    for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
      const [xi, yi] = r[i], [xj, yj] = r[j];
      if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi) d = !d;
    }
    return d;
  }

  // Silueta del hito en la pantalla: el contorno de su planta (metros este y norte) abajo y
  // arriba, proyectado, y su envolvente. null si el hito queda detrás de la cámara.
  function silueta(F, contorno, altoM, ancho, alto) {
    const pts = [];
    for (const [e, n] of contorno) for (const y of [0, altoM]) { const q = aPantalla(F, e, y, -n, ancho, alto); if (q) pts.push(q); }
    return pts.length >= 3 ? envolvente(pts) : null;
  }

  // Lo que dice la ventana al tocar el hito.
  // Filas de la ventana: [rótulo, valor, tipo], con tipo «de_fuente», «medido» o «supuesto»
  // (B.marca) o null. Cada alto dice de dónde sale: «altos» del catálogo, uno por parte.
  function ficha(h) {
    const medido = h.tipo === 'fotogrametria', deAutor = h.tipo === 'autor';
    const filas = [['Hito', h.nombre, null],
      ['Modelo', medido ? 'fotogrametría' : deAutor ? 'hecho por su autor, ilustrativo' : h.arquitectura ? 'modelado a partir de huella y fotos, ilustrativo' : 'modelado a partir de huella y altura, ilustrativo', medido ? 'medido' : 'supuesto']];
    const altos = Array.isArray(h.altos) && h.altos.length ? h.altos
      : [{ que: 'Alto', valor: h.altoTexto || (h.alto ? h.alto + ' m' : null), tipo: 'supuesto' }];
    for (const a of altos) if (a && a.valor) filas.push([a.que || 'Alto', a.de ? a.valor + ' (' + a.de + ')' : a.valor, a.tipo || 'supuesto']);
    filas.push(['Fuente', h.fuente, null]);
    return { filas, meta: { tipo: medido ? 'medido' : 'supuesto', fuente: h.autor || 'Bogotwin', licencia: h.licencia } };
  }

  // Dónde poner la ventana para que no tape el hito: debajo de su silueta en pantalla si cabe,
  // si no encima, si no a un lado, y si no cabe en ninguno, donde haya más espacio y se corre el
  // mapa lo que falte. sil: polígono en píxeles; ancho y alto de la pantalla; tam: alto de la ventana.
  // techo: píxeles de arriba que ocupa la barra de lugares.
  // ladoAncho: ancho de la ventana (sin él no se prueba a los lados); izq: hasta dónde llega el panel.
  // Devuelve { x, y, anchor ('top', 'bottom', 'left' o 'right'), correr (px para mapa.panBy en y) }.
  function lugarVentana(sil, ancho, alto, tam, margen, techo, ladoAncho, izq) {
    const m = margen == null ? 8 : margen;
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [x, y] of sil || []) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    if (!Number.isFinite(x0)) return null;
    const cx = Math.min(ancho - m, Math.max(m, (x0 + x1) / 2));
    const abajo = alto - m - Math.min(alto, y1 + m), arriba = Math.max(0, y0 - m) - Math.max(m, techo || 0);
    if (abajo >= tam) return { x: cx, y: y1 + m, anchor: 'top', correr: 0 };
    if (arriba >= tam) return { x: cx, y: y0 - m, anchor: 'bottom', correr: 0 };
    if (ladoAncho) {
      const alMedio = Math.min(alto - m - tam / 2, Math.max(Math.max(m, techo || 0) + tam / 2, (Math.max(0, y0) + Math.min(alto, y1)) / 2));
      if (tam <= alto - m - Math.max(m, techo || 0)) {
        if (x1 + m + ladoAncho <= ancho - m) return { x: x1 + m, y: alMedio, anchor: 'left', correr: 0 };
        if (x0 - m - ladoAncho >= (izq || 0) + m) return { x: x0 - m, y: alMedio, anchor: 'right', correr: 0 };
      }
    }
    if (abajo >= arriba) {
      const falta = tam - Math.max(0, abajo);
      return { x: cx, y: y1 + m - falta, anchor: 'top', correr: falta };
    }
    const falta = tam - Math.max(0, arriba);
    return { x: cx, y: y0 - m + falta, anchor: 'bottom', correr: -falta };
  }

  // Tamaño con que se ve de frente: raíz de su alto por su medio ancho. Un edificio alto y ancho gana sobre uno bajo y extendido.
  const tamano = (h) => Math.sqrt(Math.max(h.alto || 0, 5) * Math.max(10, ...(h.contorno || []).map(([e, n]) => Math.hypot(e, n))));
  // Lo que la cámara tiene al frente. cam: { lon, lat, z (altura de la cámara) y piso (del centro), en metros sobre el
  // mar; rumbo, pitch y fov (vertical) en radianes; ancho y alto en píxeles }. z: suelo del hito, o null si no ha llegado
  // el relieve (entonces no se descarta por alto ni por bajo). Devuelve { ve: si cae en la vista, con 15 grados de
  // margen; pleno: si cae sin el margen; px: tamaño en pantalla; d: metros por el suelo hasta la cámara }.
  const MARGEN = 15 * RAD;
  function enVista(cam, h, z) {
    const k = R_TIERRA * RAD, e = (h.lon - cam.lon) * k * Math.cos(cam.lat * RAD), n = (h.lat - cam.lat) * k;
    const u = (z == null ? cam.piso : z) + (h.alto || 0) / 2 - cam.z, D = Math.max(1, Math.hypot(e, n, u)), R = radio(h);
    const sb = Math.sin(cam.rumbo), cb = Math.cos(cam.rumbo), st = Math.sin(cam.pitch), ct = Math.cos(cam.pitch);
    const a = e * sb + n * cb, fondo = a * st - u * ct, f = cam.alto / 2 / Math.tan(cam.fov / 2);
    const cabe = (v, medio, margen) => { const t = Math.atan(medio / f) + margen; return Math.abs(v) * Math.cos(t) - fondo * Math.sin(t) <= R; };
    const vista = (g) => D <= R || (cabe(e * cb - n * sb, cam.ancho / 2, g) && (z == null || cabe(a * ct + u * st, cam.alto / 2, g)));
    return { ve: vista(MARGEN), pleno: vista(0), px: f * tamano(h) / D, d: Math.hypot(e, n) };
  }
  // Radio de la esfera que encierra el hito.
  const radio = (h) => Math.hypot((h.alto || 0) / 2, Math.max(0, ...(h.contorno || []).map(([e, n]) => Math.hypot(e, n))));
  // Los livianos que hacen falta: los que se ven de PX píxeles o más, del más grande al más chico, hasta llenar el tope de
  // triángulos; los del margen cuentan la mitad. El escogido en el menú va siempre, y de primero. El que ya está puesto aguanta hasta que se ve un poco más chico.
  const PX = 12, valor = (o) => o.px * (o.pleno === false ? 0.5 : 1);
  function elegirLivianos(lista, tope) {
    let tri = 0;
    return lista.filter((o) => o.elegido || (o.ve && o.px >= PX * (o.puesto ? 0.8 : 1))).sort((a, b) => !!b.elegido - !!a.elegido || valor(b) - valor(a))
      .filter((o) => { if (!o.elegido && tri + o.h.triangulos > tope) return false; tri += o.h.triangulos; return true; });
  }
  // Los que se sueltan: los que hace más de «guardar» ms no se ven y, si aún no cabe, los menos usados. lista: { id, tri,
  // bytes, uso (cuándo se vio por última vez), hace (si hace falta ahora: ese no se toca) }.
  function sobran(lista, tope, ahora, guardar) {
    let tri = lista.reduce((s, o) => s + o.tri, 0), bytes = lista.reduce((s, o) => s + o.bytes, 0);
    const van = [];
    for (const o of lista.filter((o) => !o.hace).sort((a, b) => a.uso - b.uso)) {
      if (ahora - o.uso <= guardar && tri <= tope.triangulos && bytes <= tope.bytes) break;
      van.push(o.id); tri -= o.tri; bytes -= o.bytes;
    }
    return van;
  }
  // Si la cámara va de prisa entre a y b ({ t en ms, lon, lat, zoom, rumbo en grados }): más de media pantalla, medio zoom
  // o 45 grados por segundo.
  function deprisa(a, b, altoPx) {
    const s = Math.max(1, b.t - a.t) / 1000, pantalla = CIRC * Math.cos(b.lat * RAD) / 512 / 2 ** b.zoom * altoPx;
    return distanciaM(a.lon, a.lat, b.lon, b.lat) / pantalla / s > 0.5 || Math.abs(b.zoom - a.zoom) / s > 0.5 || Math.abs(((b.rumbo - a.rumbo) % 360 + 540) % 360 - 180) / s > 45;
  }
  // Si una esfera de radio R metros, a y metros sobre el pie del hito, queda toda fuera del cuadro. F: la de matrizModelo.
  function fuera(F, y, R) {
    for (const i of [0, 1]) for (const s of [1, -1]) {
      const a = F[3] + s * F[i], b = F[7] + s * F[4 + i], c = F[11] + s * F[8 + i];
      if (b * y + F[15] + s * F[12 + i] < -R * Math.hypot(a, b, c)) return true;
    }
    return false;
  }

  // Cuáles se ven completos: los que se ven más grandes, hasta llenar el cupo de triángulos y de bytes. En el centro hay
  // más de diez hitos en unas cuadras. El que ya está puesto cuenta un poco más cerca, para que no entre y salga. Los que
  // quedaron a la espalda (ve: false) solo ocupan lo que sobre, y el escogido en el menú va de primero.
  function elegirCerca(lista, cupo) {
    const van = new Set();
    let tri = 0, bytes = 0;
    for (const o of lista.map((o) => ({ ...o, v: o.d / tamano(o.h) * (o.puesto ? 0.8 : 1) })).sort((a, b) => !!b.elegido - !!a.elegido || (a.ve === false) - (b.ve === false) || a.v - b.v)) {
      if (tri + o.h.cerca.triangulos > cupo.triangulos || bytes + o.h.cerca.bytes > cupo.bytes) continue;
      van.add(o.h.id); tri += o.h.cerca.triangulos; bytes += o.h.cerca.bytes;
    }
    return van;
  }
  const CUPO = { triangulos: 160000, bytes: 2.6 * 1024 * 1024 }, CUPO_MOVIL = { triangulos: 90000, bytes: 1.8 * 1024 * 1024 };
  // Lo que puede haber en la tarjeta de video, con lo guardado: livianos y completos, sus búferes y sus texturas. Y
  // «livianos»: cuánto pueden pesar los archivos de los livianos que están a la vez.
  const TOPE = { triangulos: 280000, bytes: 24 * 1024 * 1024, livianos: 2.5 * 1024 * 1024 }, TOPE_MOVIL = { triangulos: 160000, bytes: 14 * 1024 * 1024, livianos: 2 * 1024 * 1024 };

  const puro = { elegirCerca, CUPO, CUPO_MOVIL, enVista, elegirLivianos, sobran, deprisa, fuera, TOPE, TOPE_MOVIL, PX, leerGlb, normales, triangulos, distanciaM, cercanos, matrizModelo, mercPorMetro, ALTURA_ML, aPantalla, envolvente, dentro, silueta, ficha, lugarVentana };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }

  const B = raiz.Bogotwin = raiz.Bogotwin || {};

  const VERTICE = `#version 300 es
in vec3 a_pos;
in vec3 a_nor;
in vec4 a_col;
in vec2 a_uv;
uniform mat4 u_matriz;
uniform vec3 u_camara;     // suelo bajo la cámara, en metros del modelo
out vec3 v_pos;
out vec3 v_base;
out float v_clase;
out vec3 v_n;
out float v_h;
out float v_lejos;
out vec2 v_mirada;
out vec2 v_uv;
void main() {
  // glTF: x este, y arriba, z sur. La luz de MapLibre viene en x este, y sur, z arriba.
  v_n = vec3(a_nor.x, a_nor.z, a_nor.y);
  v_h = a_pos.y;
  v_pos = a_pos;
  v_mirada = a_pos.xz - u_camara.xz;
  v_lejos = length(v_mirada);
  v_base = a_col.rgb;
  v_clase = floor((1.0 - a_col.a) * 31.875 + 0.5);   // de qué es: ver detalle()
  v_uv = a_uv;
  gl_Position = u_matriz * vec4(a_pos, 1.0);
}`;

  // La misma luz de edificios-luz.js, sin las ventanas dibujadas (el modelo trae su forma).
  // La luz por orientación, la curva de cámara y la bruma vienen de edificios-luz.js (LUZ_GLSL). Si
  // ese archivo no está, la cuenta simple: sol y sombra, sin curva.
  const LUZ_SIMPLE = `
vec3 luzCaraTapada(vec2 n, vec3 L, vec3 frio, vec3 calido, float noche, float cielo01, float sombra) { return mix(frio, calido, smoothstep(-0.05, 0.2, dot(n, normalize(L.xy + vec2(1e-6))))); }
vec3 curvaCamara(vec3 c, float noche) { return c; }
vec3 brumaHacia(vec3 bruma, vec2 mirada, vec2 sol, float noche) { return bruma; }
`;
  // Lo que tapan los vecinos y el propio hito (cielo-tapado.js): rincones, patios y sombra.
  const TAPADO_SIMPLE = `
vec4 leerTapado(vec2 m, vec2 gx, vec2 gy) { return vec4(1.0, 1.0, 1.0, 0.0); }
float cieloEn(vec4 t, float z) { return 1.0; }
float sombraEn(vec4 t, float z) { return 0.0; }
`;
  const fragmento = (luzGlsl) => `#version 300 es
precision highp float;
in vec3 v_pos;
in vec3 v_base;
in float v_clase;
in vec3 v_n;
in float v_h;
in float v_lejos;
in vec2 v_mirada;
in vec2 v_uv;
uniform sampler2D u_tex;
uniform float u_con_tex;
uniform vec3 u_luz;
uniform vec3 u_calido;
uniform vec3 u_frio;
uniform float u_techo;
uniform float u_ao;
uniform float u_contacto;
uniform vec4 u_bruma;
uniform vec2 u_lejos_m;
uniform vec3 u_noche_mat;
uniform float u_noche;
uniform vec2 u_solh;
uniform float u_ventanas;    // 1 en las torres: ventanas prendidas de noche
uniform float u_encendidas;
uniform float u_autor;       // 1 en los modelos de autor: traen su color, y su material en el alfa
out vec4 color;
float azarH(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
${luzGlsl}
float mancha(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(azarH(i), azarH(i + vec2(1.0, 0.0)), f.x), mix(azarH(i + vec2(0.0, 1.0)), azarH(i + vec2(1.0, 1.0)), f.x), f.y); }
// Piezas trabadas de t metros con su junta: x, tono de la pieza; y, cuánto es junta. Se apaga cuando
// la pieza ya no se distingue, para que de lejos no titile.
vec2 piezas(vec2 p, vec2 t, float junta) {
  vec2 q = p / t; q.x += 0.5 * mod(floor(q.y), 2.0);
  vec2 w = fwidth(q), e = min(fract(q), 1.0 - fract(q)) * t, an = max(fwidth(p), vec2(1e-3));
  float ver = 1.0 - smoothstep(0.2, 0.6, max(w.x, w.y));
  vec2 j = (1.0 - smoothstep(vec2(junta), vec2(junta) + an, e)) * min(vec2(1.0), junta * 2.0 / an);
  return vec2(azarH(floor(q)) - 0.5, max(j.x, j.y)) * ver;
}
// Lo que en Blender eran materiales de nodos, rehecho aquí (supuesto): 1 sillar, 2 ladrillo,
// 3 mampostería, 4 teja, 5 vidrio, 6 pañete, 7 pizarra, 8 madera.
vec3 detalle(vec3 b, float clase, vec3 nn, bool techo) {
  vec2 h = normalize(nn.xy + vec2(1e-6)), p = vec2(dot(v_pos.xz, vec2(-h.y, h.x)), techo ? dot(v_pos.xz, h) : v_pos.y);
  if (clase < 0.5) return b;
  if (clase < 1.5 || (clase > 5.5 && clase < 6.5)) {
    float s = mancha(p * vec2(0.9, 0.22)) * 0.6 + mancha(p * vec2(3.1, 0.9)) * 0.4;     // lluvia que escurre
    b *= 0.9 + 0.2 * s;
    if (clase < 1.5 && !techo) { vec2 z = piezas(p, vec2(0.95, 0.48), 0.012); b *= (1.0 + 0.13 * z.x) * (1.0 - 0.3 * z.y); }
    return b;
  }
  if (clase < 2.5) { vec2 z = piezas(p, vec2(0.25, 0.085), 0.006); return b * (1.0 + 0.3 * z.x) * (1.0 - 0.25 * z.y) * (0.93 + 0.14 * mancha(p * 0.7)); }
  if (clase < 3.5) {
    vec2 z = piezas(p + 0.12 * vec2(mancha(p * 2.3), mancha(p * 2.3 + 9.0)), vec2(0.62, 0.34), 0.02);
    float piedra = smoothstep(0.42, 0.62, mancha(p * 0.9));
    return mix(b, vec3(0.6, 0.55, 0.47), piedra * 0.8) * (1.0 + 0.35 * z.x) * (1.0 - 0.3 * z.y);
  }
  if (clase < 4.5) {      // en una cúpula las hileras no van derechas: ahí solo queda el color
    vec2 q = vec2(p.x / 0.24, p.y / 0.36), w = fwidth(q);
    float ver = (1.0 - smoothstep(0.25, 0.7, max(w.x, w.y))) * (1.0 - smoothstep(0.0005, 0.004, length(fwidth(h)))), canal = abs(fract(q.x) - 0.5) * 2.0;
    b *= 0.88 + 0.24 * mancha(p * 0.35 + 3.0);
    return b * mix(1.0, (1.14 - 0.5 * canal * canal) * (0.9 + 0.2 * azarH(floor(q))) * (1.0 - 0.25 * smoothstep(0.8, 1.0, fract(q.y))), ver);
  }
  if (clase < 5.5) return mix(b, u_bruma.rgb * 0.62, 0.3 + 0.25 * mancha(p * 0.5));      // el cielo en el vidrio
  if (clase < 7.5) { vec2 z = piezas(p, vec2(0.3, 0.22), 0.008); return b * (1.0 + 0.3 * z.x) * (1.0 - 0.3 * z.y); }
  float v = fract(p.x / 0.16), aw = fwidth(p.x / 0.16);
  return b * (1.0 - 0.35 * (1.0 - smoothstep(0.0, 0.08 + aw, min(v, 1.0 - v))) * (1.0 - smoothstep(0.2, 0.6, aw)));
}
void main() {
  vec3 L = normalize(u_luz);
  vec3 nn = normalize(v_n);
  bool techo = nn.z > 0.5;
  vec3 luz;
  bool abajo = nn.z < -0.5;
  vec4 tap = leerTapado(v_mirada + (techo || abajo ? vec2(0.0) : normalize(nn.xy + vec2(1e-6)) * 1.8), dFdx(v_mirada), dFdy(v_mirada));
  float cieloV = techo ? cieloEn(tap, v_h + 1.0) : clamp(cieloEn(tap, v_h) * 1.9, 0.0, 1.0);
  float tapaSol = sombraEn(tap, max(v_h, 0.0) + (techo ? 1.4 : 0.3));
  if (techo) luz = mix(u_frio, u_calido * (0.88 + 0.14 * L.z), smoothstep(0.03, 0.3, L.z) * (1.0 - tapaSol * (1.0 - u_noche))) * mix(0.7, 1.0, cieloV);
  else if (abajo) luz = u_frio * 0.8;    // caras que miran abajo (aleros): a la sombra
  else {
    // Las normales de las cajas de MapLibre (las que usa edificios-luz.js) miran hacia adentro y
    // la luz va con ellas; las del modelo miran hacia afuera: se dan vuelta para que la misma
    // luz deje la misma cara al sol.
    vec2 n = -normalize(nn.xy + vec2(1e-6));
    luz = luzCaraTapada(n, L, u_frio, u_calido, u_noche, cieloV, tapaSol);
  }
  vec3 b = v_base;
  if (u_con_tex > 0.5) b = texture(u_tex, v_uv).rgb;
  else if (u_autor > 0.5) b = detalle(b, v_clase, nn, techo);
  bool deAutor = u_autor > 0.5;
  float gris = dot(b, vec3(0.299, 0.587, 0.114));
  vec3 base = u_con_tex > 0.5 ? b : (techo && !deAutor ? mix(vec3(gris), b, 0.55) * 0.86 : mix(vec3(gris), b, 0.92));
  // De noche el material va hacia el gris de noche de mapa.js, como el de las cajas.
  base = mix(base, u_noche_mat, 0.85 * u_noche);
  vec3 c = base * luz;
  if (techo) c *= deAutor ? mix(1.0, u_techo, 0.5) : u_techo;
  else {
    float hs = max(v_h, 0.0);
    float pie = mix(u_ao, 1.0, sqrt(clamp(hs / 9.0, 0.0, 1.0)));
    float franja = 1.0 - smoothstep(0.25, 0.6, fwidth(v_h));
    pie *= 1.0 - u_contacto * franja * (1.0 - smoothstep(0.0, 1.5, hs));
    c *= pie;
  }
  // De noche (supuesto): los hitos reciben una luz tibia desde el pie, como el alumbrado de un
  // monumento, y las torres tienen ventanas prendidas, una de cada tantas y siempre las mismas.
  if (u_noche > 0.0 && !techo && !abajo) {
    c += mix(vec3(gris), b, 0.45) * vec3(1.0, 0.8, 0.56) * u_noche * (0.3 * exp(-max(v_h, 0.0) / 9.0) + 0.09);
    if (u_ventanas > 0.5 && v_h > 4.0 && b.b > b.r + 0.03) {      // solo el vidrio, no las aletas
      vec2 t = normalize(vec2(-nn.y, nn.x) + vec2(1e-6));
      vec2 q = vec2(dot(v_pos.xz, t) / 1.6, v_h / 3.7), w = max(fwidth(q), vec2(1e-3));
      float cerca = 1.0 - smoothstep(0.35, 0.9, max(w.x, w.y));
      vec2 f = abs(fract(q) - 0.5), a = 0.5 * clamp(w, 0.02, 1.0);
      float hueco = (1.0 - smoothstep(0.4 - a.x, 0.4 + a.x, f.x)) * (1.0 - smoothstep(0.3 - a.y, 0.3 + a.y, f.y));
      float cuota = min(0.7, 1.7 * u_encendidas) * (0.75 + 0.5 * azarH(vec2(floor(q.y), 7.0)));
      float r = azarH(floor(q) + floor(nn.xy * 3.0 + 0.5) * 17.0);
      float luzV = mix(cuota * 0.9, step(r, cuota) * hueco, cerca);
      c = mix(c, vec3(1.0, 0.8, 0.56) * (0.75 + 0.25 * fract(r * 7.3)), clamp(luzV, 0.0, 1.0) * u_noche);
    }
  }
  c = curvaCamara(c, u_noche);
  c = mix(c, brumaHacia(u_bruma.rgb, v_mirada, u_solh, u_noche), u_bruma.a * (1.0 - exp(-max(v_lejos - u_lejos_m.x, 0.0) / u_lejos_m.y)));
  color = vec4(min(c, vec3(1.0)), 1.0);
}`;

  const NOCHE_MATERIAL = [0x1c / 255, 0x22 / 255, 0x30 / 255];   // el de mapa.js y edificios-luz.js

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
    atributos.forEach((n, i) => gl.bindAttribLocation(p, i, n));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error('programa: ' + gl.getProgramInfoLog(p));
    const u = {};
    for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) {
      const nombre = gl.getActiveUniform(p, i).name;
      u[nombre] = gl.getUniformLocation(p, nombre);
    }
    return { p, u };
  }

  // opciones: { catalogo (URL de hitos/catalogo.json), radio (2000 m), zoomMin (14), guardar (ms), aLaVez (descargas), alFallar }
  function crear(opciones) {
    const op = Object.assign({ id: 'hitos-3d', catalogo: 'hitos/catalogo.json', radio: 2000, guardar: 60000, aLaVez: 4, zoomMin: 14, torre: 100, radioTorre: 3500,
      lejos: [250, 5000], cerca: 420, cercaMovil: 200, radioMovil: 1200, credito: 'Hitos 3D: Bogotwin y Luis Miguel Caamaño, con huellas de UAECD, Catastro Bogotá (CC BY 4.0) y plantas de OpenStreetMap (ODbL)' }, opciones);
    let mapa = null, gl = null, pr = null, caida = false, catalogo = null, base = null;
    const hitos = new Map();   // id → { h, estado: 'bajando'|'listo'|'falla', partes, suelo, intentos, F, uso, cerca, partesCerca }
    const bajando = new Map(); // archivo → AbortController
    let previo = null, vuela = false, relojes = {}, escogido = null;
    const est = { activa: false, error: null, cargados: 0, dibujados: 0, ms: 0, triangulos: 0, bytes: 0, ocultos: [] };
    const m32 = new Float32Array(16);

    function fallar(motivo) {
      if (caida) return;
      caida = true;
      est.error = String(motivo && motivo.message || motivo);
      try { if (op.alFallar) op.alFallar(est.error); } catch (e) { /* nada */ }
      const m = mapa;
      if (m) setTimeout(() => apagar(m), 0);
    }

    function solActual() {
      const S = B.solBarra && B.solBarra.estado;
      if (S && S.activo && S.sol) return { altura: S.sol.altura, azimut: S.sol.azimut, intensidad: S.ahora && S.cielo ? S.cielo.intensidad : 1, aire: S.brumaAire || 0, escalaAireM: S.escalaAireM || 0 };
      if (B.solArranque) return { altura: B.solArranque.altura, azimut: B.solArranque.azimut, intensidad: 1, aire: 0, escalaAireM: 0 };
      return { altura: 45, azimut: 180, intensidad: 1, aire: 0, escalaAireM: 0 };
    }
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
    function sueloBajoCamara() {
      const t = mapa.transform;
      let ll = null;
      try { ll = t && t.getCameraLngLat ? t.getCameraLngLat() : null; } catch (e) { ll = null; }
      return ll || mapa.getCenter();
    }

    const origen = (h) => 'hitos:' + h.id;

    // Suelo del hito: el más bajo del relieve en el centro y en el contorno. Si el catálogo trae
    // «sueloEn» (un piso plano del hito, como el ruedo de la plaza), el más alto de esos puntos:
    // así ese piso queda encima del relieve y los muros de abajo cubren la ladera. Un punto
    // [e, n, d] suma d metros al relieve de ese punto. null si el relieve de ese lugar todavía no
    // llegó (se vuelve a intentar).
    function suelo(h) {
      if (!mapa.terrain) return 0;
      const k = R_TIERRA * RAD, kx = k * Math.cos(h.lat * RAD);
      const alto = Array.isArray(h.sueloEn) && h.sueloEn.length > 0;
      let r = alto ? -Infinity : Infinity;
      for (const [e, n, d] of alto ? h.sueloEn : [[0, 0]].concat(h.contorno || [])) {
        const v = mapa.queryTerrainElevation([h.lon + e / kx, h.lat + n / k]);
        if (v == null || !Number.isFinite(v) || v === 0) return null;
        r = alto ? Math.max(r, v + (d || 0)) : Math.min(r, v);
      }
      return r;
    }

    // Un GLB, comprimido o no. Un servidor puede entregar el .gz ya abierto: lo dicen sus dos primeros bytes.
    function traer(ruta, signal, priority) {
      return fetch(new URL(ruta, base).href, { signal, priority }).then((r) => {
        if (!r.ok) throw new Error(ruta + ': ' + r.status);
        return r.arrayBuffer();
      }).then((ab) => {
        const u = new Uint8Array(ab, 0, 2);
        if (u[0] !== 0x1f || u[1] !== 0x8b) return ab;
        if (typeof raiz.DecompressionStream !== 'function') throw new Error('este navegador no abre gzip');
        return new Response(new Blob([ab]).stream().pipeThrough(new raiz.DecompressionStream('gzip'))).arrayBuffer();
      });
    }

    // El piso de la plaza sigue el relieve: cada vértice sube lo que sube el suelo en ese punto.
    function seguirSuelo(h, partes) {
      if (!mapa.terrain) return true;
      const k = R_TIERRA * RAD, kx = k * Math.cos(h.lat * RAD), s0 = suelo(h);
      if (s0 === null) return false;
      const ya = new Map(), nuevas = [];
      for (const p of partes) {
        const o = p.pos.datos, d = new Float32Array(o);
        for (let i = 0; i < d.length; i += 3) {
          const cl = Math.round(o[i] * 2) + ',' + Math.round(o[i + 2] * 2);
          let v = ya.get(cl);
          if (v === undefined) {
            v = mapa.queryTerrainElevation([h.lon + o[i] / kx, h.lat - o[i + 2] / k]);
            if (v == null || !Number.isFinite(v) || v === 0) return false;
            ya.set(cl, v);
          }
          d[i + 1] += v - s0 + h.sigueElSuelo;
        }
        nuevas.push(d);
      }
      partes.forEach((p, i) => { p.yaEnSuelo = nuevas[i]; });
      return true;
    }
    function subirTodas(h, partes) {
      return partes.map((p) => subir(p.yaEnSuelo ? Object.assign({}, p, { pos: { datos: p.yaEnSuelo, n: 3, tipo: 5126 } }) : p));
    }
    function borrar(partes) {
      if (gl && partes) for (const p of partes) {
        p.borrada = true;
        gl.deleteVertexArray(p.vao);
        for (const b of p.bufs) gl.deleteBuffer(b);
        if (p.tex) gl.deleteTexture(p.tex);
      }
    }

    // Baja un archivo y lo entrega a «usar». Si falla, el hito se queda como estaba: con el liviano o con la caja de
    // Catastro. Al terminar se mira qué sigue; si se canceló, quien canceló ya dejó todo en su sitio.
    function pedir(ruta, primero, usar, alFallo) {
      const c = new AbortController();
      bajando.set(ruta, c);
      traer(ruta, c.signal, primero ? 'high' : 'auto').then((ab) => { if (!c.signal.aborted && mapa && !caida) usar(ab); })
        .catch((e) => { if (!c.signal.aborted) alFallo(e); })
        .then(() => { if (bajando.get(ruta) === c) { bajando.delete(ruta); luego('sigue', 0); } });
    }
    function cancelar(ruta) {
      const c = bajando.get(ruta);
      if (c) { bajando.delete(ruta); c.abort(); }
    }

    // El modelo completo, solo mientras la cámara está cerca. El liviano se queda: sirve de relevo y
    // para el mapa de alturas de cielo-tapado.js.
    function bajarCerca(x, primero) {
      x.cerca = 'bajando';
      pedir(x.h.cerca.glb, primero, (ab) => {
        const g = leerGlb(ab);
        if (x.h.sigueElSuelo && !seguirSuelo(x.h, g.partes)) { x.cerca = null; return; }
        x.partesCerca = subirTodas(x.h, g.partes);
        x.triCerca = triangulos(g);
        x.cerca = 'listo';
        contar();
        mapa.triggerRepaint();
      }, (e) => { console.warn('Hito 3D sin su modelo de cerca:', x.h.id, e && e.message); x.cerca = 'falla'; });
    }
    function soltarCerca(x) {
      if (x.h.cerca) cancelar(x.h.cerca.glb);
      borrar(x.partesCerca);
      x.partesCerca = null; x.triCerca = 0;
      if (x.cerca !== 'falla') x.cerca = null;
    }

    function bajar(h, primero) {
      const x = { h, estado: 'bajando', partes: null, suelo: null, intentos: 0, F: null, uso: performance.now(), cerca: null, partesCerca: null, triCerca: 0 };
      hitos.set(h.id, x);
      pedir(h.glb, primero, (ab) => {
        const g = leerGlb(ab);
        x.piezas = h.sigueElSuelo ? g.partes : null;   // el piso se rehace si cambia el relieve
        x.partes = subirTodas(h, g.partes);
        x.triangulos = triangulos(g);
        x.bytes = ab.byteLength;
        x.estado = 'listo';
        ponerSuelo(x);
        contar();
        mapa.triggerRepaint();
      }, (e) => {
        // Un hito que no baja no tumba la capa: se queda la caja de Catastro.
        console.warn('Hito 3D sin modelo:', h.id, e && e.message);
        x.estado = 'falla';
      });
    }

    function ponerSuelo(x) {
      const s = suelo(x.h);
      if (s === null || (x.piezas && !seguirSuelo(x.h, x.piezas))) { x.intentos++; return; }
      if (x.piezas) { borrar(x.partes); x.partes = subirTodas(x.h, x.piezas); soltarCerca(x); }
      x.suelo = s;
      x.conTerreno = !!mapa.terrain;
      // Desde aquí el modelo se dibuja: la caja de Catastro se esconde y su sombra entra. Cada cambio rehace los
      // edificios y las sombras de toda la vista, así que los que llegan casi juntos van en uno solo.
      if (!x.conSombra) luego('cajas', 150);
    }
    function esconderCajas() {
      let hay = false;
      for (const x of hitos.values()) if (x.suelo !== null && !x.conSombra) {
        if (B.cajasOcultas && x.h.ocultar && !x.h.sinCaja) B.cajasOcultas.agregar(origen(x.h), x.h.ocultar);
        x.conSombra = hay = true;
      }
      if (hay) { avisarSombra(); contar(); }
    }
    // Un solo reloj por oficio: 'cajas', 'sombra' y los que vuelven a revisar.
    function luego(que, ms) {
      if (relojes[que]) return;
      relojes[que] = setTimeout(() => {
        relojes[que] = 0;
        if (!mapa || caida) return;
        if (que === 'cajas') esconderCajas(); else if (que === 'sombra') avisarSombra(); else revisar();
      }, ms);
    }

    // Piezas de sombra de los hitos que se dibujan (sombras-capa.js las suma a las de Catastro).
    function sombras() {
      const r = [];
      for (const x of hitos.values()) if (x.conSombra && Array.isArray(x.h.sombra)) r.push({ id: x.h.id, lon: x.h.lon, lat: x.h.lat, piezas: x.h.sombra });
      return r;
    }
    function avisarSombra() {
      try { raiz.dispatchEvent(new raiz.CustomEvent('bogotwin:hitos-sombra')); } catch (e) { /* sin ventana */ }
    }

    function subir(p) {
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const bufs = [];
      const atr = (i, a, porDefecto) => {
        if (!a) { gl.disableVertexAttribArray(i); gl.vertexAttrib4f(i, ...porDefecto); return; }
        const b = gl.createBuffer();
        bufs.push(b);
        gl.bindBuffer(gl.ARRAY_BUFFER, b);
        gl.bufferData(gl.ARRAY_BUFFER, a.datos, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(i);
        gl.vertexAttribPointer(i, a.n, a.tipo, a.tipo !== 5126 && (a.normalizado || i === 2 || i === 3), 0, 0);
      };
      atr(0, p.pos);
      atr(1, p.nor);
      atr(2, p.col, [0.8, 0.8, 0.8, 1]);
      atr(3, p.uv, [0, 0, 0, 0]);
      const ib = gl.createBuffer();
      bufs.push(ib);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, p.idx.datos, gl.STATIC_DRAW);
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ARRAY_BUFFER, null);
      const parte = { vao, bufs, n: p.idx.datos.length, tipoIdx: p.idx.tipo, tex: null, bytes: [p.pos, p.nor, p.col, p.uv, p.idx].reduce((t, a) => t + (a ? a.datos.byteLength : 0), 0) };
      if (p.imagen && raiz.createImageBitmap) {
        raiz.createImageBitmap(new Blob([p.imagen.bytes], { type: p.imagen.mime }), { imageOrientation: 'none' }).then((im) => {
          if (!gl || caida || parte.borrada) { im.close(); return; }   // se soltó mientras se abría la imagen
          const t = gl.createTexture();
          gl.bindTexture(gl.TEXTURE_2D, t);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
          gl.generateMipmap(gl.TEXTURE_2D);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
          gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
          gl.bindTexture(gl.TEXTURE_2D, null);
          parte.tex = t;
          parte.bytes += im.width * im.height * 16 / 3;
          im.close();
          if (mapa) mapa.triggerRepaint();
        }).catch(() => {});
      }
      return parte;
    }

    function soltar(id) {
      const x = hitos.get(id);
      if (!x) return;
      cancelar(x.h.glb);
      soltarCerca(x);
      borrar(x.partes);
      // Si el estilo se está deshaciendo, el filtro no se puede poner: ese error no puede cortar a MapLibre.
      try { if (B.cajasOcultas) B.cajasOcultas.quitar(origen(x.h)); } catch (e) { /* se aplica al volver */ }
      hitos.delete(id);
      if (x.conSombra) luego('sombra', 0);
    }

    function contar() {
      est.cargados = 0; est.triangulos = 0; est.bytes = 0;
      for (const x of hitos.values()) if (x.estado === 'listo') { est.cargados++; est.triangulos += x.partesCerca ? x.triCerca : x.triangulos; est.bytes += x.bytes; }
      est.ocultos = B.cajasOcultas ? B.cajasOcultas.origenes().filter((o) => o.startsWith('hitos:')) : [];
    }

    // Una torre se reconoce desde lejos: su modelo (20 KB) llega a 3,5 km (más lejos sus aletas miden menos de un píxel y titilan); los demás, a 2 km.
    // En el teléfono, a 1,2 km: en el centro caben cuarenta hitos en 2 km.
    const esMovil = () => !!(raiz.matchMedia && raiz.matchMedia('(max-width: 600px)').matches);
    const ahorra = () => !!(raiz.navigator && raiz.navigator.connection && raiz.navigator.connection.saveData);
    const radioDe = (h) => (h.alto >= op.torre ? op.radioTorre : esMovil() ? op.radioMovil : op.radio);
    // El que está abierto en el menú (hitos-lista.js), aunque la cámara apenas vaya en camino.
    const delMenu = () => { const L = B.hitosLista; return L && L.vista && L.vista() === 'ficha' ? L.actual() : null; };
    function alMenu() {
      const id = delMenu(), x = id && hitos.get(id);
      if (id === escogido) return;
      escogido = id;
      if (x && x.estado === 'falla') hitos.delete(id);   // lo pidieron otra vez: se intenta otra vez
      revisar();
    }
    // Mientras la cámara se mueve se mira cinco veces por segundo: si va despacio, se trae lo que aparece; si va de
    // prisa, solo se cancela lo que quedó atrás.
    function alMover() {
      const t = performance.now();
      if (previo && t - previo.t < 200) return;
      const c = mapa.getCenter(), a = { t, lon: c.lng, lat: c.lat, zoom: mapa.getZoom(), rumbo: mapa.getBearing() };
      if (previo) { vuela = deprisa(previo, a, mapa.transform.height); revisar(); }
      previo = a;
    }
    function alQuedarQuieto() { previo = null; vuela = false; revisar(true); }

    function camara() {
      const t = mapa.transform, c = sueloBajoCamara(), piso = t.elevation || 0;
      return { lon: c.lng, lat: c.lat, z: t.getCameraAltitude ? t.getCameraAltitude() : piso + 1000, piso, rumbo: mapa.getBearing() * RAD, pitch: mapa.getPitch() * RAD, fov: (t.fov || 36.87) * RAD, ancho: t.width, alto: t.height };
    }
    // Qué hace falta, qué sobra y qué se baja ahora. quieto: la cámara paró, y se vuelve a medir el suelo de todos.
    function revisar(quieto) {
      if (!mapa || caida || !catalogo) return;
      const ahora = performance.now(), movil = esMovil(), tope = movil ? TOPE_MOVIL : TOPE, cupo = movil ? CUPO_MOVIL : CUPO;
      const cam = camara(), m = mapa.getCenter(), zoomOk = mapa.getZoom() >= op.zoomMin;
      escogido = delMenu();
      const lista = [];
      for (const h of catalogo.hitos) {
        const x = hitos.get(h.id), elegido = h.id === escogido;
        if (!zoomOk && !elegido && !x) continue;
        const z = x && x.suelo !== null && x.suelo !== undefined ? x.suelo : mapa.terrain ? mapa.queryTerrainElevation([h.lon, h.lat]) || null : 0;
        const o = Object.assign(enVista(cam, h, z), { h, x, elegido, puesto: !!x });
        // Con la vista muy inclinada la cámara queda lejos de lo que se mira: cuenta también el centro de la pantalla.
        o.ve = o.ve && zoomOk && Math.min(o.d, distanciaM(m.lng, m.lat, h.lon, h.lat)) <= radioDe(h);
        if (o.ve && x) x.uso = ahora;
        lista.push(o);
      }
      const livianos = elegirLivianos(lista, tope.triangulos - cupo.triangulos), faltan = new Set(livianos.map((o) => o.h.id));
      // De cerca manda la cámara, no el centro de la pantalla. Con ahorro de datos, solo los livianos.
      const cerca = ahorra() ? 0 : movil ? op.cercaMovil : op.cerca;
      const completos = elegirCerca(lista.filter((o) => o.h.cerca && cerca && (o.elegido || (o.d <= cerca * (o.x && o.x.cerca ? 1.6 : 1) && (o.ve || (o.x && o.x.partesCerca)))))
        .map((o) => ({ ...o, puesto: !!(o.x && o.x.cerca) })), cupo);

      // Lo que ya está: se cancela lo que dejó de importar y se suelta lo que sobra.
      for (const { h, x, elegido, ve } of lista) {
        if (!x) continue;
        if (x.estado === 'bajando') { if (!faltan.has(h.id)) soltar(h.id); continue; }
        if (x.cerca === 'bajando' ? !completos.has(h.id) || !(ve || elegido) : x.partesCerca && !completos.has(h.id)) soltarCerca(x);
        if (x.estado !== 'listo') continue;
        // El relieve pudo llegar o cambiar (3D prendido o apagado): se vuelve a medir el suelo.
        // También cuando llega el relieve fino: al saltar de lejos, el primero es grueso y el modelo
        // quedaba enterrado en los cerros.
        if (x.suelo === null) {
          if ((ve || elegido) && (quieto || x.intentos < 100)) { ponerSuelo(x); if (x.suelo === null && x.intentos < 100) luego('suelo', 200); }
        } else if (quieto) {
          if (x.conTerreno !== !!mapa.terrain) ponerSuelo(x);
          else { const s = suelo(h); if (s !== null && Math.abs(s - x.suelo) > 0.5) ponerSuelo(x); }
        }
      }
      const pesa = (ps) => (ps || []).reduce((t, p) => t + p.bytes, 0);
      const puestos = [...hitos.values()].filter((x) => x.estado !== 'bajando');
      for (const id of sobran(puestos.map((x) => ({ id: x.h.id, tri: (x.triangulos || 0) + x.triCerca, bytes: pesa(x.partes) + pesa(x.partesCerca), uso: x.uso, hace: faltan.has(x.h.id) })), tope, ahora, op.guardar)) soltar(id);
      // Lo mismo con el peso de los livianos, contando los que hacen falta y aún no llegan: se les hace campo antes de traerlos.
      const liviano = lista.filter((o) => faltan.has(o.h.id) || hitos.has(o.h.id)).map((o) => ({ id: o.h.id, tri: 0, bytes: o.h.bytes, uso: o.x ? o.x.uso : ahora, hace: faltan.has(o.h.id) }));
      for (const id of sobran(liviano, { triangulos: 0, bytes: tope.livianos }, ahora, op.guardar)) soltar(id);

      // Lo que falta: de a pocos y primero lo que se ve más grande. El completo de un hito va antes que el liviano de otro
      // que se ve cuatro veces más chico. De prisa, solo el escogido.
      const cola = [];
      for (const o of livianos) {
        const x = hitos.get(o.h.id), v = o.elegido ? Infinity : valor(o);
        if (vuela && !o.elegido) continue;
        const conCerca = completos.has(o.h.id), yaCerca = o.elegido && conCerca && !o.h.sigueElSuelo;   // el escogido trae los dos a la vez
        if (!x) cola.push({ v: v * 4, traer: (primero) => { bajar(o.h, primero); if (yaCerca) bajarCerca(hitos.get(o.h.id), true); } });
        else if (conCerca && !x.cerca && (yaCerca ? x.estado !== 'falla' : x.estado === 'listo' && x.suelo !== null)) cola.push({ v, traer: (primero) => bajarCerca(x, primero) });
      }
      cola.sort((a, b) => (a.v === b.v ? 0 : b.v - a.v));
      for (const c of cola) { if (bajando.size >= op.aLaVez && c.v !== Infinity) break; c.traer(c === cola[0]); }
      if (hitos.size > livianos.length) luego('guardados', op.guardar + 1000);
      contar();
    }

    // Al perder el contexto de video MapLibre deshace el estilo y quita esta capa; al volver no la pone. Aquí se vuelve a
    // poner, si seguía prendida, y las cajas quedan como toca.
    function volver() {
      const m = this;
      if (est.activa) m.once('idle', () => { if (!est.activa) return; apagar(m); if (B.cajasOcultas) B.cajasOcultas.aplicar(m); prender(m); });
    }

    const capa = {
      id: op.id,
      type: 'custom',
      renderingMode: '3d',
      onAdd(m, contexto) {
        mapa = m;
        gl = contexto;
        try {
          if (typeof WebGL2RenderingContext === 'undefined' || !(gl instanceof WebGL2RenderingContext)) throw new Error('sin WebGL2');
          pr = programa(gl, VERTICE, fragmento(((B.luzEdificios && B.luzEdificios.LUZ_GLSL) || LUZ_SIMPLE) + ((B.cieloTapado && B.cieloTapado.GLSL) || TAPADO_SIMPLE)), ['a_pos', 'a_nor', 'a_col', 'a_uv']);
          mapa.on('idle', alQuedarQuieto);
          mapa.on('moveend', alQuedarQuieto);
          mapa.on('move', alMover);
          mapa.off('webglcontextrestored', volver); mapa.on('webglcontextrestored', volver);
          raiz.addEventListener('bogotwin:panel', alMenu);
          alQuedarQuieto();
        } catch (e) { gl = null; fallar(e); }
      },
      onRemove() {
        if (mapa && mapa._bogotwinTapado) mapa._bogotwinTapado.modelos.delete(op.id);
        const habia = [...hitos.values()].some((x) => x.conSombra);
        for (const id of [...hitos.keys()]) soltar(id);
        if (habia) avisarSombra();
        for (const k in relojes) clearTimeout(relojes[k]);
        relojes = {}; previo = null; vuela = false;
        if (gl && pr) gl.deleteProgram(pr.p);
        pr = null;
        if (mapa) { mapa.off('idle', alQuedarQuieto); mapa.off('moveend', alQuedarQuieto); mapa.off('move', alMover); }
        raiz.removeEventListener('bogotwin:panel', alMenu);
        mapa = null; gl = null;
        contar();
      },
      render(glr, args) {
        if (!gl || caida || mapa.getZoom() < op.zoomMin || !hitos.size) return;
        const t0 = performance.now();
        try { dibujar(args); } catch (e) { fallar(e); }
        est.ms = performance.now() - t0;
      }
    };

    // Los hitos que se ven, para el mapa de alturas de cielo-tapado.js.
    function paraAlturas() {
      const r = [];
      for (const x of hitos.values()) {
        if (x.estado !== 'listo' || x.suelo === null) continue;
        const mc = raiz.maplibregl.MercatorCoordinate.fromLngLat([x.h.lon, x.h.lat]);
        r.push({ id: 'h' + x.h.id, x: mc.x, y: mc.y, s: mercPorMetro(x.h.lat),
          partes: x.partes.map((q) => ({ vao: q.vao, n: q.n, tipo: q.tipoIdx === 5125 ? 5125 : q.tipoIdx === 5121 ? 5121 : 5123 })) });
      }
      return r;
    }

    function dibujar(args) {
      const M = args.defaultProjectionData.mainMatrix;
      const luz = B.luzEdificios;
      const sol = solActual();
      const p = luz ? luz.paleta(sol.altura, sol.intensidad, sol.azimut, sol.aire, sol.escalaAireM) : null;
      const cam = raiz.maplibregl.MercatorCoordinate.fromLngLat(sueloBajoCamara());
      gl.useProgram(pr.p);
      const u = pr.u;
      gl.uniform3fv(u.u_luz, luzML());
      gl.uniform3fv(u.u_calido, p ? p.calido : [1, 1, 1]);
      gl.uniform3fv(u.u_frio, p ? p.frio : [0.55, 0.56, 0.58]);
      gl.uniform1f(u.u_techo, p ? p.techo : 1);
      gl.uniform1f(u.u_ao, p ? p.ao : 0.6);
      gl.uniform1f(u.u_contacto, p ? p.contacto : 0.2);
      gl.uniform4fv(u.u_bruma, p ? p.bruma : [0.78, 0.84, 0.9, 0.8]);
      gl.uniform2f(u.u_lejos_m, op.lejos[0] * (p ? p.lejos[0] : 1), (p && p.escalaM) || op.lejos[1] * (p ? p.lejos[1] : 1));
      gl.uniform3fv(u.u_noche_mat, NOCHE_MATERIAL);
      gl.uniform1f(u.u_noche, p ? p.noche : 0);
      if (u.u_solh) gl.uniform2fv(u.u_solh, luz && luz.haciaSol ? luz.haciaSol(sol.azimut) : [0, 1]);
      gl.uniform1i(u.u_tex, 0);
      gl.uniform1f(u.u_encendidas, p ? p.encendidas : 0);
      const tapado = mapa._bogotwinTapado;
      if (tapado) { tapado.modelos.set(op.id, paraAlturas); tapado.usar(u, cam); }
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.depthMask(true);
      gl.disable(gl.STENCIL_TEST);
      gl.disable(gl.CULL_FACE);
      gl.disable(gl.BLEND);
      gl.activeTexture(gl.TEXTURE0);
      est.dibujados = 0;
      for (const x of hitos.values()) {
        if (x.estado !== 'listo' || x.suelo === null) continue;
        const h = x.h;
        const mc = raiz.maplibregl.MercatorCoordinate.fromLngLat([h.lon, h.lat]);
        const s = mercPorMetro(h.lat);
        x.F = matrizModelo(M, mc.x, mc.y, x.suelo * ALTURA_ML, s, x.F);
        if (fuera(x.F, (h.alto || 0) / 2, radio(h) + 10)) continue;   // a la espalda: guardado, sin dibujar
        m32.set(x.F);
        gl.uniformMatrix4fv(u.u_matriz, false, m32);
        gl.uniform1f(u.u_ventanas, h.alto >= op.torre ? 1 : 0);
        gl.uniform3f(u.u_camara, (cam.x - mc.x) / s, 0, (cam.y - mc.y) / s);
        gl.uniform1f(u.u_autor, h.tipo === 'autor' ? 1 : 0);
        for (const q of x.partesCerca || x.partes) {
          gl.uniform1f(u.u_con_tex, q.tex ? 1 : 0);
          gl.bindTexture(gl.TEXTURE_2D, q.tex);
          gl.bindVertexArray(q.vao);
          gl.drawElements(gl.TRIANGLES, q.n, q.tipoIdx === 5125 ? gl.UNSIGNED_INT : q.tipoIdx === 5121 ? gl.UNSIGNED_BYTE : gl.UNSIGNED_SHORT, 0);
        }
        est.dibujados++;
      }
      gl.bindVertexArray(null);
      gl.bindTexture(gl.TEXTURE_2D, null);
      gl.enable(gl.BLEND);
    }

    // Toque: el hito cuya silueta en la pantalla cubre el punto (el más cercano a la cámara).
    // Una capa propia no responde a queryRenderedFeatures; por eso se mira aquí. Devuelve lo
    // que va en la ventana ({ filas, meta, procedencia }) o null; la ventana la abre mapa.js.
    function tocar(e) {
      if (!mapa || caida || !est.activa) return null;
      const W = mapa.transform.width, H = mapa.transform.height;
      let mejor = null;
      for (const x of hitos.values()) {
        if (!x.F || x.estado !== 'listo' || x.suelo === null) continue;
        const sil = silueta(x.F, x.h.contorno || [[0, 0]], x.h.sigueElSuelo ? 0.5 : x.h.alto || 10, W, H);
        if (!sil || !dentro([e.point.x, e.point.y], sil)) continue;
        const w = x.F[15];   // distancia del pie del hito a la cámara (w del origen)
        if (!mejor || w < mejor.w) mejor = { x, w, sil };
      }
      if (!mejor) return null;
      const h = mejor.x.h;
      return Object.assign(ficha(h), { hito: h, silueta: mejor.sil, procedencia: h.procedencia ? new URL(h.procedencia, base).href : null });
    }

    function ponerCredito(m) {
      if (!m.getSource(op.id + '-credito')) m.addSource(op.id + '-credito', { type: 'geojson', data: { type: 'FeatureCollection', features: [] }, attribution: op.credito });
      if (!m.getLayer(op.id + '-credito')) m.addLayer({ id: op.id + '-credito', type: 'circle', source: op.id + '-credito' });
    }

    // Va justo después de los edificios (y de su luz), antes del tinte de la hora y de los
    // rótulos: así el tinte de edificios-luz.js también le llega al hito.
    function antesDe(m) {
      const ids = m.getStyle().layers.map((l) => l.id);
      for (const ref of ['luz-edificios', 'construcciones-3d']) {
        const i = ids.indexOf(ref);
        if (i >= 0 && ids[i + 1]) return ids[i + 1];
      }
      return m.getLayer('rotulos') ? 'rotulos' : undefined;
    }

    function prender(m) {
      if (caida || est.activa) return;
      base = raiz.location ? raiz.location.href : 'http://localhost/';
      const listo = catalogo ? Promise.resolve(catalogo) : fetch(new URL(op.catalogo, base).href).then((r) => {
        if (!r.ok) throw new Error('catálogo de hitos: ' + r.status);
        return r.json();
      });
      listo.then((c) => {
        if (caida || est.activa) return;
        catalogo = c;
        try {
          ponerCredito(m);
          m.addLayer(capa, antesDe(m));
          est.activa = true;
        } catch (e) { fallar(e); }
      }).catch(fallar);
    }

    function apagar(m) {
      est.activa = false;
      try {
        if (m.getLayer(op.id)) m.removeLayer(op.id);
        if (m.getLayer(op.id + '-credito')) m.removeLayer(op.id + '-credito');
        if (m.getSource(op.id + '-credito')) m.removeSource(op.id + '-credito');
      } catch (e) { /* el mapa ya no está */ }
      // Por si la capa nunca llegó a quitarse: ninguna caja queda escondida.
      if (B.cajasOcultas) for (const o of B.cajasOcultas.origenes()) if (o.startsWith('hitos:')) B.cajasOcultas.quitar(o);
      let habia = false;
      for (const x of hitos.values()) if (x.conSombra) { x.conSombra = false; habia = true; }
      if (habia) avisarSombra();
      contar();
    }

    // 'bajando', 'listo', 'falla', 'caida' (la capa entera) o null (aún no se pide).
    const estadoDe = (id) => { const x = hitos.get(id); return caida ? 'caida' : x ? x.estado : null; };
    return { prender, apagar, tocar, sombras, estado: est, estadoDe, catalogo: () => catalogo };
  }

  B.hitos3d = Object.assign({ crear }, puro);
})(typeof window !== 'undefined' ? window : globalThis);
