// «Bogotwin en tu mesa», modo en grupo: el rompecabezas del centro (panel/ar/ROMPECABEZAS.md). Solo se pide
// con ?modo=rompecabezas: el modo solo no carga este archivo.
//
// Cada persona elige su pieza. En Android la pone con dos toques: (1) la esquina de la mesa que eligieron
// juntos y (2) un punto del borde largo que, mirando esa esquina desde afuera, queda a la izquierda. Con esa
// regla la mesa queda siempre a la derecha del borde: la esquina es la esquina suroeste del rompecabezas y el
// borde va de sur a norte. Cada teléfono calcula solo dónde va su pieza; no hay servidor ni conexión.
// En iPhone, Quick Look no recibe una posición: la pieza se pone a ojo con el mismo dibujo.
import { ROMPECABEZAS as RC, MOMENTOS } from './zonas.js';

export { RC };
const NS = 'http://www.w3.org/2000/svg';
export const total = RC.piezas.length;
export const momento = MOMENTOS.find((m) => m.id === RC.momento);
const filaTxt = (f) => (RC.filas === 3 ? ['la del sur', 'la del medio', 'la del norte'][f] : `la ${f + 1}`);

// La pieza de ?pieza=, con lo que ar.js espera de una zona.
export function piezaPedida(params) {
  const p = RC.piezas.find((x) => x.id === params.get('pieza'));
  return p ? { ...p, tipo: 'pieza', escala: RC.escala, modelos: RC.modelos, momentos: [RC.momento], momento_inicial: RC.momento } : null;
}

// Las piezas de los demás que esta persona marcó (?con=rompecabezas-4,rompecabezas-5): solo ids que existen y
// que no son la propia, en el orden de la lista. Los teléfonos no se hablan: cada quien marca las que pusieron.
export function otrasPedidas(params, mia) {
  const pedidas = new Set((params.get('con') || '').split(','));
  return RC.piezas.filter((p) => p.id !== mia?.id && pedidas.has(p.id)).map((p) => p.id);
}
// Dónde queda otra pieza desde el centro de la propia, en metros de la maqueta: [este, sur] (norte = −Z).
export function desplazamiento(mia, otraId) {
  const o = RC.piezas.find((p) => p.id === otraId), lado = RC.pieza_cm / 100;
  return [(o.columna - mia.columna) * lado, -(o.fila - mia.fila) * lado];
}
const numeros = (ids) => {
  const n = ids.map((id) => RC.piezas.find((p) => p.id === id).numero).sort((a, b) => a - b);
  return n.length < 2 ? String(n[0]) : `${n.slice(0, -1).join(', ')} y ${n.at(-1)}`;
};

// Dónde va: fila contada desde la esquina y columna contada desde el borde largo.
export function dondeVa(p) {
  const fila = p.fila === 0 ? 'en la primera fila, la que toca la esquina' : p.fila === RC.filas - 1 ? 'en la última fila, la más lejos de la esquina' : 'en la fila del medio';
  const col = p.columna === 0 ? 'pegada al borde largo' : 'del lado de adentro de la mesa';
  return `Tu pieza va ${fila}, ${col}.`;
}

// Dibujo de la mesa vista desde arriba: la esquina abajo a la izquierda, el borde largo subiendo por la
// izquierda, las piezas con su número (norte arriba). Con «elegida», esa pieza resalta; las de «otras» (las que
// esta persona también va a ver) van en un tono más claro.
export function dibujo({ elegida = null, enlaces = true, extra = '', otras = [] } = {}) {
  const C = RC.columnas, F = RC.filas, k = 2.2, m = RC.margen_cm, lado = RC.pieza_cm;
  const mesaW = C * lado + 2 * m + 12, mesaH = F * lado + 2 * m + 18;   // una mesa de ejemplo, con aire
  const W = mesaW * k + 40, H = mesaH * k + 40, x0 = 30, y0 = 10;
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.setAttribute('width', String(Math.round(W))); svg.setAttribute('height', String(Math.round(H)));
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `La mesa vista desde arriba con las ${total} piezas. La esquina que eligieron va abajo a la izquierda y el borde largo sube por la izquierda.`);
  const el = (tag, at, padre = svg) => { const e = document.createElementNS(NS, tag); for (const [a, v] of Object.entries(at)) e.setAttribute(a, v); padre.appendChild(e); return e; };
  el('rect', { x: x0, y: y0, width: mesaW * k, height: mesaH * k, class: 'rc-mesa', rx: 6 });
  el('line', { x1: x0, y1: y0 + mesaH * k, x2: x0, y2: y0, class: 'rc-borde' });
  el('circle', { cx: x0, cy: y0 + mesaH * k, r: 7, class: 'rc-esquina' });
  const t1 = el('text', { x: x0 + 12, y: y0 + mesaH * k + 22, class: 'rc-rotulo' }); t1.textContent = 'esquina';
  const t2 = el('text', { x: x0 - 10, y: y0 + mesaH * k / 2, class: 'rc-rotulo', transform: `rotate(-90 ${x0 - 10} ${y0 + mesaH * k / 2})`, 'text-anchor': 'middle' }); t2.textContent = 'borde largo';
  for (const p of RC.piezas) {
    const x = x0 + (m + p.columna * lado) * k, y = y0 + (mesaH - m - (p.fila + 1) * lado) * k;
    const g = enlaces ? el('a', { href: `?modo=rompecabezas&pieza=${p.id}${extra}`, 'aria-label': `Pieza ${p.numero}: ${p.lugar}` }) : el('g', {});
    el('rect', { x: x + 1.5, y: y + 1.5, width: lado * k - 3, height: lado * k - 3, rx: 4, class: 'rc-pieza' + (p.id === elegida ? ' rc-tuya' : otras.includes(p.id) ? ' rc-otra' : '') }, g);
    const n = el('text', { x: x + lado * k / 2, y: y + lado * k / 2 + 4, class: 'rc-numero', 'text-anchor': 'middle' }, g); n.textContent = String(p.numero);
    const l = el('text', { x: x + lado * k / 2, y: y + lado * k / 2 + 26, class: 'rc-lugar', 'text-anchor': 'middle' }, g); l.textContent = p.lugar.split(' y ')[0];
  }
  const nx = x0 + (m + C * lado) * k + 14, ny = y0 + (mesaH - m - F * lado) * k + 4;
  el('path', { d: `M${nx} ${ny} l6 14 h-12 z`, class: 'rc-norte' });
  const tn = el('text', { x: nx, y: ny + 28, class: 'rc-rotulo', 'text-anchor': 'middle' }); tn.textContent = 'N';
  return svg;
}

// ---------- geometría de los dos toques (en metros, ejes de three: Y arriba, norte del modelo −Z) ----------
// C: esquina, P: punto del borde. Devuelve el giro de la maqueta y el centro de cada pieza, o el motivo por el
// que el segundo toque no sirve.
export const MIN_BORDE_M = 0.2, MAX_DESNIVEL_M = 0.03;
export function calibrar(C, P) {
  const dx = P.x - C.x, dz = P.z - C.z, L = Math.hypot(dx, dz);
  if (L < MIN_BORDE_M) return { error: 'cerca', distancia: L };
  if (Math.abs(P.y - C.y) > MAX_DESNIVEL_M) return { error: 'altura', desnivel: P.y - C.y };
  const u = { x: dx / L, z: dz / L };                  // de sur a norte, a lo largo del borde
  const theta = Math.atan2(-u.x, -u.z);                // rotation.y que lleva el −Z del modelo a u
  const e = { x: Math.cos(theta), z: -Math.sin(theta) };   // el +X (este) del modelo: a la derecha de u
  const m = RC.margen_cm / 100, p = RC.pieza_cm / 100, y = (C.y + P.y) / 2;
  const so = { x: C.x + m * u.x + m * e.x, z: C.z + m * u.z + m * e.z };
  const centro = (pz) => ({ x: so.x + (pz.columna + 0.5) * p * e.x + (pz.fila + 0.5) * p * u.x, y, z: so.z + (pz.columna + 0.5) * p * e.z + (pz.fila + 0.5) * p * u.z });
  return { theta, u, e, y, centros: Object.fromEntries(RC.piezas.map((pz) => [pz.id, centro(pz)])) };
}

// ---------- en la cámara: retícula de punto y contornos de las piezas de los demás ----------
export function crearAyudas(THREE, escena, piezaId) {
  const blanco = new THREE.MeshBasicMaterial({ color: 0xffffff }), acento = new THREE.MeshBasicMaterial({ color: 0x2f4f73 });
  const plano = (w, h, mat) => new THREE.Mesh(new THREE.PlaneGeometry(w, h).rotateX(-Math.PI / 2), mat);
  // Punto de mira: un aro y una cruz de 6 cm, para apuntar a la esquina y al borde.
  const mira = new THREE.Group(); mira.name = 'mira'; mira.visible = false;
  const aro = new THREE.Mesh(new THREE.RingGeometry(0.022, 0.03, 32).rotateX(-Math.PI / 2), blanco); aro.position.y = 0.001; mira.add(aro);
  for (const [w, h] of [[0.06, 0.004], [0.004, 0.06]]) { const t = plano(w, h, blanco); t.position.y = 0.001; mira.add(t); }
  escena.add(mira);
  // Marca de la esquina ya tocada.
  const marca = new THREE.Mesh(new THREE.CircleGeometry(0.012, 24).rotateX(-Math.PI / 2), acento); marca.name = 'marca-esquina'; marca.visible = false; escena.add(marca);
  // Contornos: un grupo con el marco de cada pieza y su número, en el marco del rompecabezas (origen en la esquina
  // suroeste, +X al este, −Z al norte).
  const otras = new THREE.Group(); otras.name = 'otras-piezas'; otras.visible = false;
  const p = RC.pieza_cm / 100, t = 0.003;
  for (const pz of RC.piezas) {
    const cx = (pz.columna + 0.5) * p, cz = -(pz.fila + 0.5) * p, mat = pz.id === piezaId ? acento : blanco;
    for (const [w, h, x, z] of [[p, t, cx, cz - p / 2], [p, t, cx, cz + p / 2], [t, p, cx - p / 2, cz], [t, p, cx + p / 2, cz]]) { const b = plano(w, h, mat); b.position.set(x, 0.0015, z); otras.add(b); }
    if (pz.id === piezaId) continue;
    const lienzo = document.createElement('canvas'); lienzo.width = lienzo.height = 128;
    const c = lienzo.getContext('2d'); c.fillStyle = '#ffffff'; c.font = '600 96px system-ui, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(String(pz.numero), 64, 70);
    const n = plano(0.08, 0.08, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(lienzo), transparent: true, depthWrite: false }));
    n.position.set(cx, 0.002, cz); otras.add(n);
  }
  escena.add(otras);
  return { mira, marca, otras };
}

// Textos en pantalla (panel/ar/ROMPECABEZAS.md, «Texto en pantalla de los dos toques»).
export const TEXTOS = {
  esquina: '1 de 2. Apunta a la esquina que eligieron y toca la pantalla.',
  borde: '2 de 2. Ahora apunta al borde largo, a un palmo o más de la esquina, y toca.',
  cerca: 'Ese punto quedó muy cerca de la esquina. Toca más lejos, sobre el mismo borde.',
  altura: 'Ese punto no está a la altura de la mesa. Toca sobre el borde de la mesa.',
  buscar: 'Mueve el teléfono despacio sobre la mesa.',
  puesta: (n, otras = []) => {
    const quedan = total - 1 - otras.length;
    const ves = otras.length ? ` También ves ${otras.length === 1 ? 'la' : 'las'} ${numeros(otras)}.` : '';
    return `Tu pieza es la ${n}.${ves}${quedan ? ` Las líneas blancas son ${otras.length ? 'las que faltan' : 'las piezas de los demás'}.` : ''}`;
  },
};
export { filaTxt };
