// Un hito suelto sobre la mesa (?hito=<id>): el mismo modelo del visor (site/hitos), en una base redonda y a una
// escala redonda para que quepa en la mesa. No hay archivos nuevos: baja el modelo del hito escogido y ninguno más.
//   Android y computador: la escena de siempre (escena.js), con el sol en vivo.
//   iPhone: el USDZ se arma en el teléfono (usdz.js) y se abre en Quick Look.
// Los colores del modelo vienen como se ven (sRGB); three los quiere lineales.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { atlas, usda, empacar } from './usdz.js';

const ESCALAS = [100, 150, 200, 250, 300, 400, 500, 600, 750, 1000, 1250, 1500, 2000, 2500, 3000, 4000, 5000];
const DIAMETRO = 0.30, ALTO = 0.38;      // lo más que ocupa el hito en la mesa, en metros
const MARGEN = 0.012, BASE = 0.014;      // borde y grueso de la base
const PAPEL = [0.93, 0.91, 0.87];
const RAD = Math.PI / 180;
// Los de la Plaza de Bolívar no tienen toma propia en el visor: rumbo de quien los mira de frente desde la plaza.
const DE_FRENTE = { 'catedral-primada': 122, 'capilla-sagrario': 122, 'palacio-arzobispal': 122, 'casa-florero': 122, capitolio: 212, 'palacio-lievano': 302, 'palacio-justicia': 32, 'monumento-bolivar': 212 };
// La catedral trae el atrio que comparte con sus vecinos: se centra en el edificio y el atrio se corta en la base.
const RECORTE = { 'catedral-primada': { centro: [-8.6, 4.9], radio: 58.7 } };

let datos = null;
export function traer() {
  datos ??= Promise.all(['catalogo', 'visitas'].map((n) => fetch(`../hitos/${n}.json`).then((r) => { if (!r.ok) throw new Error(`${n}.json ${r.status}`); return r.json(); })))
    .then(([c, v]) => ({ catalogo: c.hitos, zonas: v.zonas })).catch((e) => { datos = null; throw e; });
  return datos;
}
// La lista del selector: los 100 por zonas y, aparte, lo que rodea la Plaza de Bolívar (el piso solo no va).
export function grupos({ catalogo, zonas }) {
  const en = new Set(zonas.flatMap((z) => z.hitos.map((h) => h.id)));
  return [...zonas.map((z) => ({ nombre: z.nombre, hitos: z.hitos })),
    { nombre: 'Plaza de Bolívar', hitos: catalogo.filter((h) => !en.has(h.id) && h.id !== 'plaza-bolivar') }];
}

const cm = (m) => { const v = m * 100; return (v < 10 ? Math.round(v * 10) / 10 : Math.round(v)).toString().replace('.', ','); };
export function escalaPara(radioM, altoM) { return ESCALAS.find((e) => 2 * radioM / e <= DIAMETRO && altoM / e <= ALTO) || ESCALAS.at(-1); }

export async function pedido(id) {
  const d = await traer(), h = d.catalogo.find((x) => x.id === id);
  if (!h) return null;
  const v = d.zonas.flatMap((z) => z.hitos).find((x) => x.id === id);
  const xs = h.contorno.map((p) => p[0]), ns = h.contorno.map((p) => p[1]);
  const corte = RECORTE[id];
  const centro = corte?.centro ?? [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ns) + Math.max(...ns)) / 2];
  const radio = corte?.radio ?? Math.max(...h.contorno.map(([e, n]) => Math.hypot(e - centro[0], n - centro[1])));
  const escala = escalaPara(radio, h.alto), diam = 2 * (radio / escala + MARGEN);
  return { id, tipo: 'hito', nombre: h.nombre, titulo: h.nombre,
    bajada: `${v?.de ? v.de + '. ' : ''}La base mide ${cm(diam)} cm y el hito ${cm(h.alto / escala)} de alto, a escala 1:${escala}.`,
    escala, corte: corte?.radio, base_cm: [Math.round(diam * 100), Math.round(diam * 100)], hito: h, centro,
    // desde dónde se mira: el rumbo de la toma del visor
    rumbo: (v?.toma?.ancha?.bearing ?? v?.vista?.giro ?? DE_FRENTE[id] ?? 0) * RAD,
    // la hora de la foto, para el retrato
    hora: v?.toma?.hora ?? 15 * 60 };
}

async function bajar(h) {
  const r = await fetch('../' + (h.cerca ? h.cerca.glb : h.glb));
  if (!r.ok) throw new Error('modelo ' + r.status);
  const ab = await r.arrayBuffer(), u = new Uint8Array(ab, 0, 2);
  if (u[0] !== 0x1f || u[1] !== 0x8b) return ab;
  return new Response(new Blob([ab]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

// Arma el grupo que recibe escena.js, en metros de la mesa: la base apoyada en y = 0 y el suelo del hito encima.
// Los muros del modelo bajan varios metros bajo el suelo (para las laderas): lo que queda enterrado se quita.
export async function modelo(z) {
  const gltf = await new GLTFLoader().parseAsync(await bajar(z.hito), '');
  gltf.scene.updateMatrixWorld(true);
  const s = 1 / z.escala, tope = z.corte ? z.corte * s : Infinity, grupo = new THREE.Group(), piezas = [], p = new THREE.Vector3(), q = new THREE.Vector3(), c = new THREE.Color();
  let radio = 0, alto = 0;
  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry, P = g.attributes.position, N = g.attributes.normal, C = g.attributes.color, U = g.attributes.uv, mapa = o.material.map;
    const n = P.count, pos = new Float32Array(3 * n), nor = new Float32Array(3 * n), ver = new Float32Array(3 * n).fill(1), lin = new Float32Array(3 * n).fill(1);
    const mn = new THREE.Matrix3().getNormalMatrix(o.matrixWorld);
    for (let i = 0; i < n; i++) {
      p.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld);
      p.set((p.x - z.centro[0]) * s, p.y * s, (p.z + z.centro[1]) * s);
      const d = Math.hypot(p.x, p.z), k = d > tope ? tope / d : 1;
      pos.set([p.x * k, BASE + Math.max(p.y, -BASE * 0.8), p.z * k], 3 * i);
      if (N) nor.set(q.fromBufferAttribute(N, i).applyMatrix3(mn).normalize().toArray(), 3 * i);
      if (C && !mapa) { const v = [C.getX(i), C.getY(i), C.getZ(i)]; ver.set(v, 3 * i); c.setRGB(...v, THREE.SRGBColorSpace); lin.set([c.r, c.g, c.b], 3 * i); }
    }
    const I = g.index ? g.index.array : Uint32Array.from({ length: n }, (_, i) => i), idx = [];
    for (let i = 0; i < I.length; i += 3) if (Math.max(pos[3 * I[i] + 1], pos[3 * I[i + 1] + 1], pos[3 * I[i + 2] + 1]) > BASE + 1e-6) idx.push(I[i], I[i + 1], I[i + 2]);
    if (!idx.length) return;
    for (const i of idx) { radio = Math.max(radio, Math.hypot(pos[3 * i], pos[3 * i + 2])); alto = Math.max(alto, pos[3 * i + 1]); }
    const G = new THREE.BufferGeometry();
    G.setAttribute('position', new THREE.BufferAttribute(pos, 3)).setAttribute('color', new THREE.BufferAttribute(lin, 3)).setIndex(idx);
    if (N) G.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); else { G.computeVertexNormals(); nor.set(G.attributes.normal.array); }
    if (U && mapa) G.setAttribute('uv', U);
    const m = new THREE.Mesh(G, new THREE.MeshStandardMaterial({ vertexColors: true, map: mapa || null, roughness: 0.9, metalness: 0, side: o.material.side }));
    m.name = 'hito'; m.userData.colorPropio = true;
    grupo.add(m);
    piezas.push({ pos, nor, idx, col: ver, uv: U && mapa ? U : null, mapa });
  });
  if (!piezas.length) throw new Error('modelo sin triángulos');
  const rb = radio + MARGEN, base = new THREE.Mesh(new THREE.CylinderGeometry(rb, rb, BASE, 96).translate(0, BASE / 2, 0),
    new THREE.MeshStandardMaterial({ color: new THREE.Color().setRGB(...PAPEL, THREE.SRGBColorSpace), roughness: 1, metalness: 0 }));
  base.name = 'base'; base.userData.colorPropio = true;
  grupo.add(base);
  // Recibe en la mesa la sombra que se sale de la base (una torre la echa lejos).
  const rs = rb + Math.min(3 * alto, 0.6), mesa = new THREE.Mesh(new THREE.CircleGeometry(rs, 96).rotateX(-Math.PI / 2).translate(0, 0.0004, 0), new THREE.ShadowMaterial({ opacity: 0.32 }));
  mesa.name = 'mesa'; mesa.userData.colorPropio = mesa.userData.soloRecibe = true;
  grupo.add(mesa);
  const barra = [100, 50, 20, 10, 5, 2].find((m) => m * s <= rb) || 1;
  grupo.userData = { zona: z.id, escala: z.escala, base_m: [2 * rb, 2 * rb], redonda: true, sombra_m: 2 * rs, alto_m: alto, barra_m: barra, centro_lonlat: [z.hito.lon, z.hito.lat] };
  return Object.assign(grupo, { piezas });
}

async function imagen(ancho, alto, pintar, tipo, calidad) {
  const l = document.createElement('canvas'); l.width = ancho; l.height = alto;
  pintar(l.getContext('2d'));
  const b = await new Promise((si) => l.toBlob(si, tipo, calidad));
  if (!b) throw new Error('no se pudo armar la textura');
  return new Uint8Array(await b.arrayBuffer());
}
// El USDZ del hito: Uint8Array listo para un Blob.
export async function usdz(z, grupo) {
  const mallas = [], archivos = [];
  for (const [i, p] of grupo.piezas.entries()) {
    const nombre = 'hito_' + i;
    if (p.mapa) {
      const im = p.mapa.image, st = new Float32Array(p.idx.length * 2);
      p.idx.forEach((v, k) => { st[2 * k] = p.uv.getX(v); st[2 * k + 1] = 1 - p.uv.getY(v); });
      archivos.push([nombre + '.jpg', await imagen(im.width, im.height, (x) => x.drawImage(im, 0, 0), 'image/jpeg', 0.88)]);
      mallas.push({ nombre, pos: p.pos, nor: p.nor, idx: p.idx, st, textura: nombre + '.jpg' });
    } else {
      const a = atlas(p.idx, p.col);
      archivos.push([nombre + '.png', await imagen(a.lado, a.lado, (x) => x.putImageData(new ImageData(a.pixeles, a.lado, a.lado), 0, 0), 'image/png')]);
      mallas.push({ nombre, pos: p.pos, nor: p.nor, idx: p.idx, st: a.st, textura: nombre + '.png' });
    }
  }
  const b = grupo.getObjectByName('base').geometry;
  mallas.push({ nombre: 'base', pos: b.attributes.position.array, nor: b.attributes.normal.array, idx: b.index.array, color: PAPEL });
  const h = z.hito;
  const texto = usda(mallas, { titulo: `${h.nombre}, escala 1:${z.escala}`, fuente: h.fuente, licencia: `${h.licencia.nombre} ${h.licencia.url}`, hecho_por: 'Bogotwin (independiente)' });
  return empacar([['hito.usda', new TextEncoder().encode(texto)], ...archivos]);
}

// Retrato del hito ya cargado en la escena, desde el lado de su toma: la imagen que se toca en el iPhone.
export function retrato(E, z, ancho = 480, alto = 360) {
  const [W] = E.info.base_m, h = E.info.alto_m, r = Math.hypot(W / 2, h / 2) * 1.02, cam = new THREE.PerspectiveCamera(28, ancho / alto, 0.01, 50);
  const d = r / Math.sin(14 * RAD), el = 22 * RAD, m = new THREE.Vector3(0, h / 2, 0);
  cam.position.set(-Math.sin(z.rumbo) * Math.cos(el), Math.sin(el), Math.cos(z.rumbo) * Math.cos(el)).multiplyScalar(d).add(m);
  cam.lookAt(m);
  E.renderer.setSize(ancho, alto); E.antesDeDibujar(); E.renderer.render(E.scene, cam);
  return E.renderer.domElement.toDataURL('image/png');
}

export async function qr(url) {
  const { default: qrcode } = await import('./vendor/qrcode/qrcode.mjs');
  const q = qrcode(0, 'M'); q.addData(url); q.make();
  return 'data:image/svg+xml;utf8,' + encodeURIComponent(q.createSvgTag({ cellSize: 4, margin: 8, scalable: true }));
}
