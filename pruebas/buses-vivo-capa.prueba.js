'use strict';
// La capa de buses (site/buses-vivo.js) corrida en Node con un mapa, un documento, un WebGL y un
// fetch de mentira: prender, apagar y volver a prender no deja escuchas ni relojes sueltos; si el
// teléfono pierde el contexto WebGL, se vuelve a armar; sin nadie tocando en 30 min deja de pedir;
// una versión de recorridos rara no llega a una URL.
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { revisar, cierre } = require('./util');

const raizRepo = path.join(__dirname, '..');
const codigoReal = fs.readFileSync(path.join(raizRepo, 'site/buses-vivo.js'), 'utf8');
// Estas pruebas miran la maquinaria (pedir, dibujar, apagar, perder el WebGL) con buses troncales
// de muestra: se corren con la troncal prendida, sea cual sea la bandera publicada.
const codigo = codigoReal.replace(/const MOSTRAR_TRONCAL = (true|false);/, 'const MOSTRAR_TRONCAL = true;');
const dirT = path.join(raizRepo, 'site/datos/transporte');
const idx = JSON.parse(fs.readFileSync(path.join(dirT, 'tm-shapes.json'), 'utf8'));
const bin = fs.readFileSync(path.join(dirT, idx.archivo));

// ── Respuesta TMB1 mínima (mismo formato que worker/src/buses.ts) ──
function tmb1(hora, version, buses) {
  const n = buses.length, out = Buffer.alloc(32 + 11 * n);
  out.write('TMB1', 0, 'latin1'); out.writeUInt32LE(hora, 4); out.writeUInt32LE(hora - 60, 8); out.write(version, 12, 'latin1');
  out.writeUInt16LE(n, 20);
  buses.forEach((b, i) => {
    const antes = i && buses[i - 1].ruta === b.ruta ? buses[i - 1].m1 : 0;
    out.writeUInt16LE(b.ruta, 32 + 2 * i); out.writeUInt16LE(b.m1 - antes, 32 + 2 * n + 2 * i); out.writeUInt16LE(b.m1 - b.m0, 32 + 4 * n + 2 * i);
    out.writeUInt16LE(20, 32 + 6 * n + 2 * i); out.writeUInt16LE(60, 32 + 8 * n + 2 * i); out[32 + 10 * n + i] = 0;
  });
  return out;
}

// ── Reloj, intervalos y fetch de mentira ──
let ahora = Date.UTC(2026, 11, 7, 13, 0, 0);
class FalsaFecha extends Date {
  constructor(...a) { if (a.length) super(...a); else super(ahora); }
  static now() { return ahora; }
}
const intervalos = new Map();
let nInt = 0;
const pedidos = [];
let versionRespuesta = idx.version;
async function falsoFetch(url) {
  pedidos.push(String(url));
  if (String(url).endsWith('/tm/buses')) {
    const cuerpo = tmb1(Math.floor(ahora / 1000) - 20, versionRespuesta, [{ ruta: 0, m0: 100, m1: 400 }, { ruta: 1, m0: 50, m1: 50 }]);
    return new Response(cuerpo, { headers: { 'x-tm-ahora': String(Math.floor(ahora / 1000)), 'x-tm-fuente': 'ok' } });
  }
  if (String(url) === 'https://sitio.prueba/datos/transporte/' + idx.archivo) return new Response(bin);
  return new Response('no', { status: 404 });
}
const pedidosBuses = () => pedidos.filter((u) => u.endsWith('/tm/buses')).length;

// ── Documento de mentira ──
function nodo() {
  return {
    hidden: false, hijos: [], textContent: '',
    get firstChild() { return this.hijos[0] || null; },
    replaceChildren(...k) { this.hijos = k; },
    append(...k) { this.hijos.push(...k); },
    querySelector: () => null,
    contains(x) { return this === x || this.hijos.some((h) => h && typeof h === 'object' && h.contains && h.contains(x)); },
  };
}
const leyenda = nodo();
const escuchasDoc = new Map();   // clave tipo|captura → Set de funciones
const claveDoc = (t, o) => t + '|' + !!(o === true || (o && o.capture));
const documento = {
  hidden: false,
  getElementById: (id) => (id === 'buses-leyenda' ? leyenda : null),
  querySelector: (s) => (s === 'meta[name="bogotwin-worker"]' ? { content: 'https://w.prueba/' } : null),
  addEventListener(t, f, o) { const k = claveDoc(t, o); if (!escuchasDoc.has(k)) escuchasDoc.set(k, new Set()); escuchasDoc.get(k).add(f); },
  removeEventListener(t, f, o) { const s = escuchasDoc.get(claveDoc(t, o)); if (s) s.delete(f); },
};
const nEscuchasDoc = () => [...escuchasDoc.values()].reduce((a, s) => a + s.size, 0);
const disparar = (t) => { for (const [k, s] of escuchasDoc) if (k.startsWith(t + '|')) for (const f of [...s]) f({ type: t }); };

// ── WebGL de mentira ──
class WebGL2RenderingContext {
  constructor() { this.perdido = false; this.programas = 0; this.dibujos = 0; this.dibujos3d = 0; }
  isContextLost() { return this.perdido; }
  createProgram() { this.programas++; return {}; }
  drawArrays() { if (this.perdido) throw new Error('dibujo con el contexto perdido'); this.dibujos++; }
  drawArraysInstanced() { if (this.perdido) throw new Error('dibujo con el contexto perdido'); this.dibujos3d++; }
}
const gl = new Proxy(new WebGL2RenderingContext(), {
  get(t, k) { if (k in t) return typeof t[k] === 'function' ? t[k].bind(t) : t[k]; return typeof k === 'string' && /^[A-Z_]+$/.test(k) ? 1 : () => ({}); },
  set(t, k, v) { t[k] = v; return true; },
});
gl.getShaderParameter = () => true;
gl.getProgramParameter = () => true;

// ── Mapa de mentira ──
const manejadores = new Map();
const capas = new Map();
const fuentes = new Map();
const mapa = {
  on(t, f) { if (!manejadores.has(t)) manejadores.set(t, new Set()); manejadores.get(t).add(f); },
  off(t, f) { const s = manejadores.get(t); if (s) s.delete(f); },
  once(t, f) { f(); },
  fire(t) { for (const f of [...(manejadores.get(t) || [])]) f({ type: t }); },
  isStyleLoaded: () => true,
  getLayer: (id) => capas.get(id),
  addLayer(l) { capas.set(l.id, l); if (l.onAdd) l.onAdd(mapa, gl); },
  removeLayer(id) { const l = capas.get(id); capas.delete(id); if (l && l.onRemove) l.onRemove(mapa, gl); },
  getSource: (id) => fuentes.get(id),
  addSource(id, s) { fuentes.set(id, s); },
  removeSource(id) { fuentes.delete(id); },
  zoom: 12,
  getZoom: () => mapa.zoom,
  getCenter: () => ({ lng: -74.08, lat: 4.65 }),
  getTerrain: () => null,
  triggerRepaint() {},
  getContainer: () => ({ clientWidth: 1200 }),
  project: () => ({ x: 0, y: 0 }),
};
const nManejadores = () => [...manejadores.values()].reduce((a, s) => a + s.size, 0);

// ── Ventana ──
const B = {
  el: () => nodo(),
  horaLocal: () => '8:00 a. m.',
  valor: (t) => t,
  meta: () => nodo(),
};
const ventana = {
  Bogotwin: B, document: documento, fetch: falsoFetch, Response, URL, TextDecoder, Date: FalsaFecha,
  setInterval: (f, ms) => { intervalos.set(++nInt, { f, ms }); return nInt; },
  clearInterval: (id) => { intervalos.delete(id); },
  setTimeout: (f, ms) => { intervalos.set(++nInt, { f, ms }); return nInt; },
  clearTimeout: (id) => { intervalos.delete(id); },
  matchMedia: () => ({ matches: false, addEventListener() {}, removeEventListener() {} }),
  location: { href: 'https://sitio.prueba/' },
  maplibregl: { Popup: class {} },
  devicePixelRatio: 1,
  WebGL2RenderingContext,
  console,
};
ventana.window = ventana;
vm.createContext(ventana);
vm.runInContext(codigo, ventana, { filename: 'buses-vivo.js' });
const capa = B.busesVivo;
const esperar = async () => { for (let i = 0; i < 20; i++) await new Promise((r) => setImmediate(r)); };
const fotografia = () => ({ doc: nEscuchasDoc(), mapa: nManejadores(), relojes: intervalos.size, capas: capas.size, fuentes: fuentes.size });

(async () => {
  revisar('se carga sin el módulo de Node y deja la capa en Bogotwin', capa && typeof capa.prender === 'function' && capa.disponible === true);

  // ── 1. Prender ──
  capa.prender(mapa);
  await esperar();
  const p1 = fotografia();
  revisar('prender: capa y crédito en el mapa, un pedido, recorridos bajados', p1.capas === 2 && p1.fuentes === 1 && pedidosBuses() === 1 && pedidos.some((u) => u.endsWith(idx.archivo)), JSON.stringify(p1));
  revisar('prender: buses dibujables', capa.estado().n === 2 && capa.estado().visibles === 2, JSON.stringify(capa.estado()));
  revisar('prender: dos relojes (pedir cada minuto y repintar)', p1.relojes === 2);
  revisar('prender: escucha pestaña y toques (5) y el mapa (6)', p1.doc === 5 && p1.mapa === 6, `${p1.doc} / ${p1.mapa}`);
  const programas1 = gl.programas;
  const PROG = 2;   // puntos (lejos) y modelos 3D (cerca)

  // ── 2. Apagar ──
  capa.apagar(mapa);
  const a1 = fotografia();
  revisar('apagar: sin escuchas, sin relojes, sin capa ni fuente', a1.doc === 0 && a1.mapa === 0 && a1.relojes === 0 && a1.capas === 0 && a1.fuentes === 0, JSON.stringify(a1));
  revisar('apagar: la leyenda se esconde', leyenda.hidden === true);

  // ── 3. Prender otra vez ──
  const binsAntes = pedidos.filter((u) => u.endsWith(idx.archivo)).length;
  capa.prender(mapa);
  await esperar();
  const p2 = fotografia();
  revisar('prender otra vez: lo mismo que la primera, nada repetido', JSON.stringify(p2) === JSON.stringify(p1), JSON.stringify(p2));
  revisar('prender otra vez: el WebGL se vuelve a crear y los recorridos no se bajan de nuevo', gl.programas === programas1 + PROG && pedidos.filter((u) => u.endsWith(idx.archivo)).length === binsAntes);
  revisar('prender otra vez: pide de nuevo y dibuja', pedidosBuses() === 2 && capa.estado().visibles === 2);

  // ── 4. Contexto WebGL perdido y recuperado ──
  const c = capas.get('buses-vivo');
  const args = { defaultProjectionData: { mainMatrix: new Float32Array(16) } };
  gl.perdido = true;
  mapa.fire('webglcontextlost');
  let sinError = true;
  try { c.render(gl, args); } catch (e) { sinError = false; }
  revisar('con el contexto perdido no dibuja ni falla', sinError && gl.dibujos === 0);
  gl.perdido = false;
  mapa.fire('webglcontextrestored');
  c.render(gl, args);
  revisar('al recuperarlo arma de nuevo programa y búferes y vuelve a dibujar', gl.programas === programas1 + 2 * PROG && gl.dibujos === 1, `${gl.programas} programas, ${gl.dibujos} dibujos`);
  mapa.zoom = 16;
  c.render(gl, args);
  revisar('de cerca dibuja modelos 3D por instancias y no puntos', gl.dibujos === 1 && gl.dibujos3d >= 1, `${gl.dibujos} puntos, ${gl.dibujos3d} 3D`);
  mapa.zoom = 12;

  // ── 5. Sin nadie tocando en 30 min ──
  const sondeo = [...intervalos.values()].find((x) => x.ms >= 10000);
  ahora += 10 * 60000;
  sondeo.f();
  await esperar();
  revisar('a los 10 min sin tocar sigue pidiendo', pedidosBuses() === 3);
  ahora += 21 * 60000;
  sondeo.f();
  await esperar();
  revisar('a los 31 min sin tocar deja de pedir y para el reloj del dibujo', pedidosBuses() === 3 && intervalos.size === 1, `${pedidosBuses()} pedidos, ${intervalos.size} relojes`);
  ahora += 60000;
  sondeo.f();
  await esperar();
  revisar('y sigue sin pedir mientras nadie toque', pedidosBuses() === 3);
  disparar('pointerdown');
  await esperar();
  revisar('al tocar la página vuelve a pedir enseguida y el reloj arranca', pedidosBuses() === 4 && intervalos.size === 2);

  // ── 6. Versión de recorridos rara ──
  revisar('versión válida: 8 hex en minúscula', capa.versionValida(idx.version) && !capa.versionValida('../../x') && !capa.versionValida('18EC46EC') && !capa.versionValida(undefined));
  versionRespuesta = '../../xx';
  capa.apagar(mapa);
  // Al prender en un estado sin recorridos cargados con esa versión, no se arma ninguna URL con ella.
  capa.prender(mapa);
  await esperar();
  revisar('una versión rara del Worker no llega a ninguna URL', !pedidos.some((u) => u.includes('..')), pedidos.filter((u) => u.includes('..')).join());
  versionRespuesta = idx.version;

  capa.apagar(mapa);
  const a2 = fotografia();
  revisar('al final todo limpio otra vez', a2.doc === 0 && a2.mapa === 0 && a2.relojes === 0 && a2.capas === 0, JSON.stringify(a2));
  cierre('Capa de buses: prender, apagar, contexto WebGL e inactividad');
})();
