// «Bogotwin en tu mesa», los dos modos (panel/ar/ROMPECABEZAS.md): el modo solo sigue igual que en main (mismas
// maquetas, mismos pasos, sin pedir el código del rompecabezas) y el modo en grupo (elegir pieza, dos toques en la
// esquina y el borde largo, la pieza en su lugar, «Marcar otra vez», iPhone y computador). Con el WebXR falso de
// pruebas/ar-mesa-xr.mjs (arnés copiado tal cual, para no tocar esa prueba). Al final, los bordes entre piezas en
// los GLB (terreno, cota base y construcciones partidas) y el peso del juego.
// No prueba el rastreo de ARCore, la precisión del hit-test en el borde de una mesa real ni Quick Look de verdad.
// Uso: node pruebas/ar-mesa-rompecabezas.mjs [--capturas=carpeta]
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const raiz = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
// Localidades con maqueta, y las que van en dos mitades (Usaquén y Suba, decisión de LM del 7 dic 2026)
const ZJ0 = JSON.parse(fs.readFileSync(path.join(raiz, 'pipelines', 'ar-mesa', 'zonas.json'), 'utf8'));
const deLoc = (id) => ZJ0.localidades.filter((z) => z.id === id || z.localidad === id).map((z) => z.id);
const filasLoc = 20 + ZJ0.localidades.length - new Set(ZJ0.localidades.map((z) => z.localidad || z.id)).size;
const unaMitad = ZJ0.localidades.find((z) => z.recorte)?.id;
const requerir = createRequire(path.join(raiz, 'pipelines', 'ar-mesa', 'package.json'));
const pw = requerir('playwright');
const solJs = createRequire(import.meta.url)('../site/sol.js');
const arg = (k) => process.argv.find((a) => a.startsWith(`--${k}=`))?.slice(k.length + 3);
const capturas = arg('capturas'); if (capturas) fs.mkdirSync(capturas, { recursive: true });
// La captura de Playwright en WebKit mete un <style> propio que la CSP rechaza: ese rechazo es de la prueba, no de
// la página, y se descuenta (solo el de style-src que aparece durante la captura).
const foto = async (p, n, v) => {
  if (!capturas) return;
  await p.evaluate(() => { window.__cspAntes = (window.__csp || []).length; });
  const e0 = v ? v.errores.length : 0;
  await p.screenshot({ path: path.join(capturas, n), caret: 'initial' });
  await espera(100);
  await p.evaluate(() => { const a = window.__csp || []; window.__csp = a.slice(0, window.__cspAntes).concat(a.slice(window.__cspAntes).filter((x) => !/^style-src/.test(x))); });
  if (v) v.errores.splice(e0, v.errores.length - e0, ...v.errores.slice(e0).filter((x) => !/Refused to apply a stylesheet/.test(x)));
};
let pasan = 0, fallan = 0;
const res = (ok, txt, extra) => { console.log(`${ok ? 'PASA ' : 'FALLA'}  ${txt}${extra !== undefined ? `  (${extra})` : ''}`); ok ? pasan++ : fallan++; };
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const RAD = Math.PI / 180;

if (!fs.existsSync(path.join(raiz, 'site', 'ar', 'modelos', 'centro.glb'))) {
  console.log('SALTA  faltan los modelos en site/ar/modelos (node pipelines/ar-mesa/generar.mjs)');
  process.exit(0);
}

// ---------- servidor estático del sitio ----------
const sitio = path.join(raiz, 'site');
const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.usdz': 'model/vnd.usdz+zip', '.webmanifest': 'application/manifest+json' };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  // /bogotwin-mesa/modelos/ es otro repo en el mismo origen github.io: aquí se sirve la copia local de site/ar/modelos/.
  let f = u.startsWith('/bogotwin-mesa/modelos/') ? path.join(sitio, 'ar', 'modelos', path.basename(u)) : path.join(sitio, u);
  if (f.endsWith(path.sep) || u.endsWith('/')) f = path.join(f, 'index.html');
  if (!f.startsWith(sitio) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': tipos[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);
const URL0 = `http://localhost:${srv.address().port}`;

const UA_ANDROID = 'Mozilla/5.0 (Linux; Android 15; SM-S936B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
const UA_IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1';
const TELEFONO = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA_ANDROID };

// ---------- el WebXR falso (del 106), con anclas ----------
function xrFalso() {
  const d = Math.PI / 180;
  const F = window.__xrFalso = { cam: { x: 0, y: 0.45, z: 0.45, yaw: 0, pitch: -45 }, mesa: true, soporta: true, anclas: true, negar: null, sesion: null, init: null, anclasHechas: [] };
  const matCam = () => {
    const { x, y, z, yaw, pitch } = F.cam, cy = Math.cos(yaw * d), sy = Math.sin(yaw * d), cp = Math.cos(pitch * d), sp = Math.sin(pitch * d);
    return new Float32Array([cy, 0, -sy, 0, sy * sp, cp, cy * sp, 0, sy * cp, -sp, cy * cp, 0, x, y, z, 1]);
  };
  const proy = () => {
    const a = innerWidth / innerHeight, f = 1 / Math.tan(30 * d), n = 0.02, l = 50;
    return new Float32Array([f / a, 0, 0, 0, 0, f, 0, 0, 0, 0, (l + n) / (n - l), -1, 0, 0, 2 * l * n / (n - l), 0]);
  };
  const hit = () => {
    if (!F.mesa) return null;
    const m = matCam(), fx = -m[8], fy = -m[9], fz = -m[10];
    if (fy > -0.05) return null;
    const t = -m[13] / fy;
    return { x: m[12] + fx * t, y: 0, z: m[14] + fz * t };
  };
  const pose = (x, y, z) => ({ transform: { position: { x, y, z, w: 1 }, orientation: { x: 0, y: 0, z: 0, w: 1 }, matrix: new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, x, y, z, 1]) } });
  const frame = (sesion) => ({
    session: sesion,
    trackedAnchors: new Set(F.anclasHechas.filter((a) => !a._borrada)),
    getViewerPose() { const m = matCam(); const t = { matrix: m, position: { x: m[12], y: m[13], z: m[14], w: 1 }, orientation: { x: 0, y: 0, z: 0, w: 1 } }; return { transform: t, views: [{ eye: 'none', projectionMatrix: proy(), transform: t }] }; },
    getHitTestResults() {
      const h = hit(); if (!h) return [];
      const r = { getPose: () => pose(h.x, h.y, h.z) };
      if (F.anclas) r.createAnchor = async () => { const a = { anchorSpace: { ancla: true }, p: { ...h }, delete() { this._borrada = true; } }; F.anclasHechas.push(a); return a; };
      return [r];
    },
    getPose(espacio) { const a = F.anclasHechas.find((x) => x.anchorSpace === espacio); return a ? pose(a.p.x, a.p.y, a.p.z) : null; },
  });
  class Sesion extends EventTarget {
    constructor(init) { super(); this.renderState = { depthNear: 0.1, depthFar: 1000, baseLayer: null };
      this.enabledFeatures = ['hit-test', 'dom-overlay', ...(F.anclas && init?.optionalFeatures?.includes('anchors') ? ['anchors'] : [])];
      this.environmentBlendMode = 'alpha-blend'; this.inputSources = []; this.visibilityState = 'visible'; this.domOverlayState = { type: 'screen' }; this._r = new Map(); this._n = 0; }
    updateRenderState(s) { Object.assign(this.renderState, s); }
    async requestReferenceSpace(tipo) { return { tipo }; }
    async requestHitTestSource() { return { cancel() {} }; }
    requestAnimationFrame(cb) { const id = ++this._n; this._r.set(id, requestAnimationFrame((t) => { this._r.delete(id); if (!this._fin) cb(t, frame(this)); })); return id; }
    cancelAnimationFrame(id) { cancelAnimationFrame(this._r.get(id)); }
    async end() { if (this._fin) return; this._fin = true; this.dispatchEvent(new Event('end')); }
  }
  window.XRWebGLLayer = class {
    constructor(s, gl) { this._gl = gl; this.framebuffer = null; this.ignoreDepthValues = true; this.framebufferWidth = gl.drawingBufferWidth; this.framebufferHeight = gl.drawingBufferHeight; }
    getViewport() { return { x: 0, y: 0, width: this._gl.drawingBufferWidth, height: this._gl.drawingBufferHeight }; }
  };
  Object.defineProperty(window, 'XRWebGLBinding', { configurable: true, value: undefined });
  for (const C of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) if (C) C.prototype.makeXRCompatible = async function () {};
  Object.defineProperty(navigator, 'xr', { configurable: true, value: {
    isSessionSupported: async (m) => F.soporta && m === 'immersive-ar',
    requestSession: async (m, init) => { if (F.negar) throw new DOMException('prueba', F.negar); F.init = init; return (F.sesion = new Sesion(init)); },
  } });
  F.tocar = () => { const e = new Event('select'); e.inputSource = {}; F.sesion.dispatchEvent(e); };
  // brújula: rumbo h de la cámara con el teléfono derecho (beta 90, gamma 0): alfa = 360 − h
  F.brujula = (h) => dispatchEvent(Object.assign(new Event('deviceorientationabsolute'), { alpha: (360 - h) % 360, beta: 90, gamma: 0, absolute: true }));
}

// CSP y errores: se cuentan en cada página
function vigilar(p) {
  const v = { errores: [], csp: [] };
  p.on('console', (m) => { if (m.type() === 'error') v.errores.push(m.text()); });
  p.on('pageerror', (e) => v.errores.push(e.message));
  return v;
}
const initCsp = () => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`)); };
async function cspDe(p) { return p.evaluate(() => window.__csp || []); }

// Botones visibles de 44 px o más (los de la página y la capa)
async function botonesChicos(p) {
  return p.evaluate(() => [...document.querySelectorAll('button, .zonas a, .arriba a, #quicklook, input[type=date], input[type=range], .momentos label')]
    .filter((b) => b.offsetParent !== null || getComputedStyle(b).position === 'fixed')
    .map((b) => ({ id: b.id || b.textContent.trim().slice(0, 20), r: b.getBoundingClientRect() }))
    .filter((x) => x.r.width > 0 && (x.r.height < 44 || x.r.width < 44)).map((x) => `${x.id} ${Math.round(x.r.width)}×${Math.round(x.r.height)}`));
}

// Toques con TouchEvent sobre la escena (no sobre un control)
async function toques(p, pasos) {
  await p.evaluate(async (pasos) => {
    const el = document.getElementById('escena');
    const mk = (pts) => pts.map(([x, y], i) => new Touch({ identifier: i + 1, target: el, clientX: x, clientY: y }));
    for (const [tipo, pts] of pasos) {
      const t = mk(pts);
      el.dispatchEvent(new TouchEvent(tipo, { touches: tipo === 'touchend' ? [] : t, targetTouches: tipo === 'touchend' ? [] : t, changedTouches: t, bubbles: true }));
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    }
  }, pasos);
}

const nav = { chromium: await pw.chromium.launch({ args: ['--use-angle=metal', '--ignore-gpu-blocklist'] }), webkit: await pw.webkit.launch() };
const nuevo = async (n, opciones, xr = true) => {
  const c = await nav[n].newContext(opciones);
  if (xr) await c.addInitScript(xrFalso);
  await c.addInitScript(initCsp);
  await c.route((u) => !u.href.startsWith(URL0) && u.protocol !== 'blob:', (r) => r.abort());   // nada de afuera; los blob: de las texturas sí
  return c;
};
const listo = (p) => p.waitForFunction(() => window.__ar?.listo, null, { timeout: 15000 });

// ---------- lo de main que el modo solo no puede cambiar ----------
// Maquetas del modo solo en main (71b25e2), en orden: el selector y ZONAS de zonas.js deben ser estos.
const ZONAS_MAIN = ['centro', 'calle72', 'bogota', 'tunjuelito', 'bosa', 'kennedy', 'fontibon', 'barrios-unidos', 'teusaquillo', 'los-martires', 'antonio-narino', 'puente-aranda', 'la-candelaria', 'rafael-uribe-uribe', 'santa-fe', 'usaquen-norte', 'usaquen-sur', 'chapinero', 'san-cristobal', 'usme', 'engativa', 'suba-norte', 'suba-sur'];
const FASES_SOLO = ['inicio', 'camara', 'buscar', 'norte', 'puesta'];
const RCJ = ZJ0.rompecabezas;
const verPedidos = (p) => { const l = []; p.on('request', (q) => l.push(new URL(q.url()).pathname)); return l; };
// Graba cada fase distinta de window.__ar.fase
const grabarFases = (p) => p.evaluate(() => {
  const e = window.__ar; let f = e.fase; window.__fases = [f];
  Object.defineProperty(e, 'fase', { configurable: true, enumerable: true, get: () => f, set: (x) => { if (x !== f) window.__fases.push(x); f = x; } });
});
// Pone la cámara falsa en «desde» mirando a «hacia» (el hit-test cae ahí)
const apuntar = (p, desde, hacia) => p.evaluate(([d, h]) => {
  const dx = h[0] - d[0], dy = h[1] - d[1], dz = h[2] - d[2];
  Object.assign(window.__xrFalso.cam, { x: d[0], y: d[1], z: d[2], yaw: Math.atan2(-dx, -dz) * 180 / Math.PI, pitch: Math.atan2(dy, Math.hypot(dx, dz)) * 180 / Math.PI });
}, [desde, hacia]);
const cerca = (a, b, tol) => a.every((x, i) => Math.abs(x - b[i]) <= tol);

try {
  // ═══ 0. Geometría de los dos toques, en Node (sin navegador) ═══
  {
    const RC = await import(path.join(raiz, 'site', 'ar', 'rompecabezas.js'));
    const c = RC.calibrar({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: -0.6 });
    const cs = RCJ.piezas.map((p) => [p, c.centros[p.id]]);
    let pegadas = 0, pares = 0;
    for (const [a, ca] of cs) for (const [b, cb] of cs) if (a.numero < b.numero && Math.abs(a.columna - b.columna) + Math.abs(a.fila - b.fila) === 1) { pares++; if (Math.abs(Math.hypot(ca.x - cb.x, ca.z - cb.z) - 0.4) < 1e-9) pegadas++; }
    res(pares === 7 && pegadas === 7, 'calibrar: las 6 piezas quedan en una cuadrícula de 40 cm, cada par de vecinas pegado (7 bordes)', `${pegadas} de ${pares}`);
    const minX = Math.min(...cs.map(([, q]) => q.x)) - 0.2, maxZ = Math.max(...cs.map(([, q]) => q.z)) + 0.2;
    res(Math.abs(minX - 0.05) < 1e-9 && Math.abs(maxZ - (-0.05)) < 1e-9 && c.theta === 0, 'calibrar: la esquina es la suroeste del rompecabezas, a 5 cm de los dos bordes, y el borde largo va al norte', `oeste ${minX.toFixed(3)}, sur ${maxZ.toFixed(3)}`);
    const g = RC.calibrar({ x: 1, y: 0.7, z: 1 }, { x: 1 + 0.5 * Math.cos(0.7), y: 0.71, z: 1 + 0.5 * Math.sin(0.7) });
    const e = g.e, u = g.u;
    res(Math.abs(e.x * u.x + e.z * u.z) < 1e-12 && Math.abs(u.x * e.z - u.z * e.x) > 0.999 && (u.x * e.z - u.z * e.x) > 0, 'calibrar: con el borde en cualquier dirección, la mesa (el este del rompecabezas) queda a la derecha del borde');
    res(RC.calibrar({ x: 0, y: 0, z: 0 }, { x: 0.1, y: 0, z: 0 }).error === 'cerca' && RC.calibrar({ x: 0, y: 0, z: 0 }, { x: 0.5, y: 0.05, z: 0 }).error === 'altura',
      'calibrar: rechaza el segundo toque a menos de 20 cm de la esquina o a más de 3 cm de altura');
  }

  // ═══ 1. Modo solo: la entrada y las mismas maquetas que main ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p); const ped = verPedidos(p);
    await p.goto(`${URL0}/ar/`); await listo(p);
    const zs = await p.evaluate(async () => (await import('./zonas.js')).ZONAS.map((z) => z.id));
    res(JSON.stringify(zs) === JSON.stringify(ZONAS_MAIN), 'solo: ZONAS de zonas.js son las mismas 23 maquetas de main, en el mismo orden', zs.length);
    const enlaces = await p.evaluate(() => [...document.querySelectorAll('#zonas li a')].map((a) => new URLSearchParams(a.getAttribute('href').slice(1)).get('zona')));
    res(enlaces.length === ZONAS_MAIN.length && ZONAS_MAIN.every((id) => enlaces.includes(id)) && !enlaces.some((id) => /rompecabezas/.test(id)), 'solo: el selector lista las mismas maquetas y ninguna pieza', `${enlaces.length} filas`);
    const modos = await p.evaluate(() => ({ ve: !document.getElementById('modos').hidden, h: [...document.querySelectorAll('#modos h2')].map((x) => x.textContent), boton: document.getElementById('a-grupo').getAttribute('href'), solo: document.getElementById('a-solo')?.getAttribute('href'),
      antes: document.getElementById('modos').compareDocumentPosition(document.getElementById('zonas')) & Node.DOCUMENT_POSITION_FOLLOWING }));
    res(modos.ve && JSON.stringify(modos.h) === '["Solo","En grupo"]' && modos.boton === '?modo=rompecabezas' && modos.solo === '#zonas' && !!modos.antes, 'entrada: dos modos, cada uno con su botón (Solo baja a la lista de siempre, En grupo abre el rompecabezas)', JSON.stringify(modos.h));
    res(await p.isHidden('#rc-elegir') && await p.isHidden('#rc-donde'), 'solo: nada del rompecabezas en la entrada');
    // (sin las áreas del mapa SVG de localidades, que vienen así de main: se tocan también desde la lista)
    const chicosEntrada = (await botonesChicos(p)).filter((x) => !/^\d+ · /.test(x));
    res(chicosEntrada.length === 0, 'entrada a 390 px: botones de 44 px o más (sin el mapa SVG de main)', chicosEntrada.join(', ') || 'todos');
    const altoBoton = await p.evaluate(() => document.getElementById('a-grupo').getBoundingClientRect().height);
    res(altoBoton >= 44, 'entrada: «Armar el rompecabezas» mide 44 px o más', `${Math.round(altoBoton)} px`);
    await foto(p, 'rc-01-entrada-390.png', v);
    // Con una maqueta elegida (visor o QR): igual que main, sin los modos
    await p.goto(`${URL0}/ar/?zona=centro`); await listo(p);
    res(await p.isHidden('#modos') && await p.isHidden('#rc-donde') && await p.isVisible('#android'), 'solo con ?zona=: sin los modos, la sección del aparato de siempre');
    // Los pasos en la cámara
    await grabarFases(p);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.fase === 'buscar' && window.__ar.aviso?.startsWith('¿Cabe?'), null, { timeout: 20000 });
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    await p.click('#b-giro'); await espera(300);
    const fases = await p.evaluate(() => window.__fases);
    res(JSON.stringify(fases) === JSON.stringify(FASES_SOLO), 'solo: los mismos pasos que main (inicio, cámara, buscar, norte, puesta)', fases.join(' → '));
    const xyz0 = await p.evaluate(() => window.__ar.mesa.offset);
    await toques(p, [['touchstart', [[195, 420]]], ['touchmove', [[235, 470]]], ['touchend', [[235, 470]]]]);
    res(!cerca(await p.evaluate(() => window.__ar.mesa.offset), xyz0, 1e-6), 'solo: un dedo sigue moviendo la maqueta');
    res(await p.isHidden('#b-marcar'), 'solo: no aparece «Marcar otra vez»');
    res(!ped.some((u) => u.endsWith('/rompecabezas.js')), 'solo: la página nunca pide rompecabezas.js', ped.filter((u) => u.endsWith('.js')).map((u) => path.basename(u)).join(', '));
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'solo: cero errores de consola y de CSP', v.errores.concat(await cspDe(p)).join(' | '));
    await c.close();
  }

  // ═══ 2. En grupo: elegir pieza (teléfono y computador) ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?modo=rompecabezas`); await listo(p);
    const e = await p.evaluate(() => ({ titulo: document.getElementById('titulo').textContent, lista: document.querySelectorAll('#rc-lista a').length, mapa: document.querySelectorAll('#rc-dibujo a').length,
      zonas: document.getElementById('zonas').hidden, modos: document.getElementById('modos').hidden, qr: [...document.querySelectorAll('.rc-qr')].every((i) => i.hidden), bajada: document.getElementById('bajada').textContent }));
    res(e.titulo === RCJ.titulo && e.lista === 6 && e.mapa === 6 && e.zonas && e.modos, 'grupo: la entrada muestra el dibujo y la lista de las 6 piezas, sin la lista del modo solo', JSON.stringify({ lista: e.lista, mapa: e.mapa }));
    res(e.qr, 'grupo en el teléfono: sin códigos QR');
    const textos = await p.evaluate(() => document.getElementById('inicio').innerText);
    res(!/[—–]/.test(textos) && !/(?<!\p{L})(tenés|podés|querés|mirá|poné|tocá|vos)(?!\p{L})/iu.test(textos), 'grupo: textos sin rayas ni voseo');
    res((await botonesChicos(p)).length === 0, 'grupo a 390 px: botones de 44 px o más', (await botonesChicos(p)).join(', ') || 'todos');
    const chicas = await p.evaluate(() => [...document.querySelectorAll('#rc-lista a')].filter((a) => a.getBoundingClientRect().height < 44).length);
    res(chicas === 0, 'grupo: cada fila de la lista mide 44 px o más');
    await foto(p, 'rc-02-grupo-elegir-390.png', v);
    await p.click('#rc-lista a >> nth=2');
    await listo(p);
    res(new URL(p.url()).searchParams.get('pieza') === 'rompecabezas-3' && await p.isVisible('#rc-donde') && await p.isVisible('#android'), 'grupo: tocar la pieza 3 abre su página con dónde va y la cámara');
    res(/fila del medio, pegada al borde largo/.test(await p.textContent('#rc-donde-txt')), 'grupo: la pieza 3 dice que va en la fila del medio, pegada al borde largo', await p.textContent('#rc-donde-txt'));
    res(await p.textContent('#otra-enlace') === 'Elegir otra pieza', 'grupo: abajo, «Elegir otra pieza»');
    await foto(p, 'rc-03-grupo-pieza-390.png', v);
    // Las piezas de los demás: casillas con las otras cinco; marcar la 4 la deja en la dirección y en el dibujo
    const con0 = await p.evaluate(() => ({ n: document.querySelectorAll('#rc-con-lista input').length, marcadas: document.querySelectorAll('#rc-con-lista input:checked').length }));
    res(await p.isVisible('#rc-con') && con0.n === 5 && con0.marcadas === 0, 'grupo: la pieza 3 pregunta qué piezas ponen los demás (las otras cinco, ninguna marcada)', JSON.stringify(con0));
    await p.click('#rc-con-lista input[value="rompecabezas-4"]');
    const con1 = await p.evaluate(() => ({ con: new URL(location.href).searchParams.get('con'), otra: [...document.querySelectorAll('#rc-dibujo-tuya .rc-otra')].length, estado: window.__ar.otras }));
    res(con1.con === 'rompecabezas-4' && con1.otra === 1 && JSON.stringify(con1.estado) === '["rompecabezas-4"]', 'grupo: marcar la 4 la deja en la dirección (?con=) y en el dibujo', JSON.stringify(con1));
    await foto(p, 'rc-03b-grupo-pieza-con-otra-390.png', v);
    await p.reload(); await listo(p);
    res(await p.isChecked('#rc-con-lista input[value="rompecabezas-4"]'), 'grupo: al recargar, la 4 sigue marcada');
    await p.click('#rc-con-lista input[value="rompecabezas-4"]');
    res(new URL(p.url()).searchParams.get('con') === null, 'grupo: desmarcarla la quita de la dirección');
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'grupo (teléfono): cero errores de consola y de CSP', v.errores.concat(await cspDe(p)).join(' | '));
    await c.close();
    const d = await nuevo('chromium', { viewport: { width: 1440, height: 900 } }, false); const q = await d.newPage(); const w = vigilar(q);
    await q.goto(`${URL0}/ar/?modo=rompecabezas`); await listo(q);
    // (un SVG con solo viewBox da naturalWidth 0 aunque cargue: se comprueba que el navegador la pueda decodificar)
    const qrs = await q.evaluate(async () => (await Promise.all([...document.querySelectorAll('.rc-qr')].map(async (i) => {
      if (i.hidden || i.getBoundingClientRect().width < 90) return false;
      const im = new Image(); im.src = i.src; try { await im.decode(); return true; } catch { return false; }
    }))).filter(Boolean).length);
    res(qrs === 6, 'grupo en el computador: cada pieza muestra su QR', `${qrs} de 6`);
    await foto(q, 'rc-04-grupo-elegir-1440.png', w);
    await q.goto(`${URL0}/ar/?modo=rompecabezas&pieza=rompecabezas-1`); await listo(q);
    const qrOk = await q.evaluate(async () => { const i = document.getElementById('qr'); if (i.getAttribute('src') !== 'qr/rompecabezas-1.svg') return false; const im = new Image(); im.src = i.src; try { await im.decode(); return true; } catch { return false; } });
    res(qrOk, 'grupo en el computador: la pieza trae su QR y la imagen se puede leer');
    await q.click('#ver-aqui');
    await q.waitForFunction(() => window.__ar.fase === 'sin-camara' && window.__ar.medir?.(), null, { timeout: 30000 });
    const m = await q.evaluate(() => window.__ar.medir());
    res(Math.abs(m.info.base_m[0] - 0.4) < 0.001 && Math.abs(m.info.base_m[1] - 0.4) < 0.001 && m.info.escala === 10000, 'grupo: la pieza mide 40 × 40 cm a 1:10000', `${m.info.base_m.map((x) => x.toFixed(3)).join(' × ')} m`);
    res((await q.textContent('#linea')).startsWith('7:00 a. m.') && await q.inputValue('#fecha') === '2026-12-21', 'grupo: la hora arranca en el momento común (21 dic, 7:00 a. m.)', await q.textContent('#linea'));
    await espera(500);
    await foto(q, 'rc-05-grupo-pieza-sin-camara-1440.png', w);
    res(w.errores.length === 0 && (await cspDe(q)).length === 0, 'grupo (computador): cero errores de consola y de CSP', w.errores.concat(await cspDe(q)).join(' | '));
    await d.close();
  }

  // ═══ 3. En grupo, Android: los dos toques ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?modo=rompecabezas&pieza=rompecabezas-3`); await listo(p);
    await grabarFases(p);
    await apuntar(p, [-0.3, 0.45, 0.4], [0, 0, 0]);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.fase === 'esquina' && window.__ar.medir?.() && window.__ar.aviso?.startsWith('1 de 2'), null, { timeout: 20000 });
    res(true, 'grupo: con la cámara abierta pide la esquina («1 de 2»)');
    await foto(p, 'rc-06-grupo-esquina-390.png', v);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(200);
    res(await p.evaluate(() => window.__ar.fase === 'borde' && window.__ar.aviso.startsWith('2 de 2')), 'grupo: tocar marca la esquina y pide el borde largo («2 de 2»)');
    await apuntar(p, [-0.3, 0.45, 0.4], [0, 0, -0.1]); await espera(150);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(200);
    res(await p.evaluate(() => window.__ar.fase === 'borde' && window.__ar.aviso.startsWith('Ese punto quedó muy cerca')), 'grupo: un segundo toque a 10 cm se rechaza con su motivo');
    await apuntar(p, [-0.3, 0.45, 0.0], [0, 0, -0.6]); await espera(2700);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    const st = await p.evaluate(() => ({ fase: window.__ar.fase, m: window.__ar.medir(), cal: window.__ar.calibracion, marcar: !document.getElementById('b-marcar').hidden, barra: !document.getElementById('barra').hidden, aviso: window.__ar.aviso, linea: document.getElementById('linea').textContent }));
    res(st.fase === 'puesta' && cerca(st.m.posicion, [0.25, 0, -0.65], 0.001) && Math.abs(st.m.giro) < 1e-6, 'grupo: la pieza 3 queda en su lugar (columna oeste, fila del medio: 25 y 65 cm de la esquina) y con el norte a lo largo del borde', st.m.posicion.map((x) => x.toFixed(3)).join(', '));
    res(st.marcar && st.barra && st.aviso === 'Tu pieza es la 3. Las líneas blancas son las piezas de los demás.' && st.linea.startsWith('7:00 a. m.'), 'grupo: sale la barra a las 7:00 a. m., «Marcar otra vez» y el aviso de la pieza', st.aviso);
    const fases = await p.evaluate(() => window.__fases);
    res(JSON.stringify(fases) === '["inicio","camara","esquina","borde","puesta"]', 'grupo: los pasos son inicio, cámara, esquina, borde y puesta (sin norte)', fases.join(' → '));
    await foto(p, 'rc-07-grupo-puesta-390.png', v);
    const off0 = await p.evaluate(() => window.__ar.mesa.offset);
    await toques(p, [['touchstart', [[195, 420]]], ['touchmove', [[260, 480]]], ['touchend', [[260, 480]]]]);
    res(cerca(await p.evaluate(() => window.__ar.mesa.offset), off0, 1e-9), 'grupo: arrastrar no mueve la pieza (saldría de su lugar)');
    // Marcar otra vez, con el borde hacia el este del mundo
    await p.click('#b-marcar'); await espera(200);
    res(await p.evaluate(() => window.__ar.fase === 'esquina' && window.__ar.aviso.startsWith('1 de 2')) && await p.isHidden('#barra') && await p.isHidden('#b-marcar'), '«Marcar otra vez» vuelve a pedir la esquina y esconde la barra');
    await apuntar(p, [0.3, 0.45, 0.7], [0.3, 0, 0.2]); await espera(150);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(200);
    await apuntar(p, [0.6, 0.45, 0.7], [1.0, 0, 0.2]); await espera(150);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    const st2 = await p.evaluate(() => window.__ar.medir());
    res(cerca(st2.posicion, [0.95, 0, 0.45], 0.001) && Math.abs(st2.giro + Math.PI / 2) < 1e-6, 'grupo: con otra esquina y el borde hacia otro lado, la pieza se va con ellos (giro de 90°)', `${st2.posicion.map((x) => x.toFixed(3)).join(', ')}, giro ${(st2.giro * 180 / Math.PI).toFixed(1)}°`);
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'grupo (cámara): cero errores de consola y de CSP', v.errores.concat(await cspDe(p)).join(' | '));
    await p.click('#b-salir'); await espera(300);
    res(await p.evaluate(() => window.__ar.fase === 'inicio'), 'grupo: «Salir» vuelve al inicio');
    await c.close();
    const posDe = async (id) => {
      const c2 = await nuevo('chromium', TELEFONO); const q = await c2.newPage();
      await q.goto(`${URL0}/ar/?modo=rompecabezas&pieza=${id}`); await listo(q);
      await apuntar(q, [-0.3, 0.45, 0.4], [0, 0, 0]); await q.click('#abrir-camara');
      await q.waitForFunction(() => window.__ar.fase === 'esquina' && window.__ar.medir?.(), null, { timeout: 20000 });
      await q.evaluate(() => window.__xrFalso.tocar()); await espera(150);
      await apuntar(q, [-0.3, 0.45, 0.0], [0, 0, -0.6]); await espera(150);
      await q.evaluate(() => window.__xrFalso.tocar()); await espera(250);
      const r = await q.evaluate(() => window.__ar.medir().posicion); await c2.close(); return r;
    };
    const p3 = await posDe('rompecabezas-3'), p4 = await posDe('rompecabezas-4');
    // La pieza 3 con la 4 marcada: su teléfono pone la 4 justo donde la pone el teléfono de la 4
    {
      const c3 = await nuevo('chromium', TELEFONO); const q = await c3.newPage(); const v3 = vigilar(q);
      await q.goto(`${URL0}/ar/?modo=rompecabezas&pieza=rompecabezas-3&con=rompecabezas-4`); await listo(q);
      await apuntar(q, [-0.3, 0.45, 0.4], [0, 0, 0]); await q.click('#abrir-camara');
      await q.waitForFunction(() => window.__ar.fase === 'esquina' && window.__ar.medir?.(), null, { timeout: 20000 });
      await q.evaluate(() => window.__xrFalso.tocar()); await espera(150);
      await apuntar(q, [-0.3, 0.45, 0.0], [0, 0, -0.6]); await espera(150);
      await q.evaluate(() => window.__xrFalso.tocar()); await espera(250);
      await q.waitForFunction(() => window.__ar.otrasCargadas?.length === 1, null, { timeout: 20000 });
      const r = await q.evaluate(() => ({ pos: window.__ar.posOtras(), mia: window.__ar.medir().posicion, aviso: window.__ar.aviso }));
      const p4b = r.pos['rompecabezas-4'];
      res(!!p4b && cerca(p4b, p4, 1e-6) && cerca(r.mia, p3, 1e-6), 'grupo: con la 4 marcada, el teléfono de la 3 pone la 4 donde la pone el teléfono de la 4', p4b ? `Δ ${Math.hypot(p4b[0] - p4[0], p4b[2] - p4[2]).toExponential(1)} m` : 'sin la 4');
      res(/También ves la 4\./.test(r.aviso) && /las que faltan/.test(r.aviso), 'grupo: el aviso dice qué otras piezas se ven', r.aviso);
      await foto(q, 'rc-07b-grupo-puesta-con-otra-390.png', v3);
      res(v3.errores.length === 0 && (await cspDe(q)).length === 0, 'grupo con otra pieza: cero errores de consola y de CSP', v3.errores.concat(await cspDe(q)).join(' | '));
      await c3.close();
    }
    res(Math.abs(p4[0] - p3[0] - 0.4) < 1e-6 && Math.abs(p4[2] - p3[2]) < 1e-6, 'grupo: dos teléfonos con la misma esquina y el mismo borde ponen las piezas 3 y 4 lado a lado, a 40 cm', `Δx ${(p4[0] - p3[0]).toFixed(4)} m`);
  }

  // ═══ 4. En grupo, iPhone ═══
  {
    const c = await nuevo('webkit', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA_IPHONE }, false); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?modo=rompecabezas&pieza=rompecabezas-6`); await listo(p);
    const ql = await p.evaluate(() => ({ cap: window.__ar.capacidad, href: document.getElementById('quicklook').getAttribute('href'), momentos: document.querySelector('.momentos').hidden, txt: document.getElementById('iphone-txt').textContent, img: document.getElementById('ql-img').getAttribute('src') }));
    res(ql.cap === 'quicklook' && ql.href === `${RCJ.modelos_base}rompecabezas-6-${RCJ.momento}.usdz#allowsContentScaling=0` && ql.momentos && /21 dic, 7:00 a\. m\./.test(ql.txt) && ql.img === 'vista/rompecabezas-6.jpg',
      'grupo en iPhone: Quick Look con el USDZ del momento común a tamaño real, sin elegir momento, y el texto de ponerla a ojo', ql.href);
    res(await p.isHidden('#rc-con'), 'grupo en iPhone: no pregunta por las piezas de los demás (Quick Look abre una sola)');
    res(fs.existsSync(path.join(raiz, 'site', 'ar', 'modelos', `rompecabezas-6-${RCJ.momento}.usdz`)) && fs.existsSync(path.join(raiz, 'site', 'ar', 'vista', 'rompecabezas-6.jpg')), 'grupo en iPhone: el USDZ y la vista existen');
    await foto(p, 'rc-08-grupo-iphone-390.png', v);
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'grupo (iPhone): cero errores de consola y de CSP', v.errores.concat(await cspDe(p)).join(' | '));
    await c.close();
  }
} catch (e) {
  res(false, 'la prueba se cayó', e.stack?.split('\n').slice(0, 3).join(' / '));
} finally {
  await nav.chromium.close(); await nav.webkit.close(); srv.close();
}

// ═══ 5. Los bordes entre piezas y el peso (con los modelos generados) ═══
{
  const salida = path.join(raiz, 'pipelines', 'ar-mesa', 'salida'), trabajo = path.join(raiz, 'pipelines', 'ar-mesa', 'trabajo');
  const faltan = RCJ.piezas.filter((p) => !fs.existsSync(path.join(salida, `${p.id}.glb`)));
  if (faltan.length) console.log(`SALTA  bordes y peso: faltan ${faltan.map((p) => p.id).join(', ')} (node pipelines/ar-mesa/generar.mjs rompecabezas)`);
  else {
    const { leerGlb } = createRequire(import.meta.url)('./ar-mesa-glb.js');
    const g = Object.fromEntries(RCJ.piezas.map((p) => [p.id, leerGlb(path.join(salida, `${p.id}.glb`))]));
    // borde de la superficie del terreno de una pieza: nodos en x o z = ±20 cm, alto máximo (sin el pie del zócalo)
    const borde = (id, lado) => {
      // (el borde real de la malla: la cuantización del GLB lo corre unas 15 µm de ±20 cm)
      const P = g[id].mallas.terreno.P, m = new Map();
      let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
      for (let i = 0; i < P.length; i += 3) { x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); z0 = Math.min(z0, P[i + 2]); z1 = Math.max(z1, P[i + 2]); }
      for (let i = 0; i < P.length; i += 3) {
        const [x, y, z] = [P[i], P[i + 1], P[i + 2]];
        const en = lado === 'este' ? Math.abs(x - x1) < 1e-6 : lado === 'oeste' ? Math.abs(x - x0) < 1e-6 : lado === 'norte' ? Math.abs(z - z0) < 1e-6 : Math.abs(z - z1) < 1e-6;
        if (!en) continue;
        const k = Math.round((lado === 'este' || lado === 'oeste' ? z - (z0 + z1) / 2 : x - (x0 + x1) / 2) * 1e3);   // al milímetro: los nodos van cada 2 mm
        m.set(k, Math.max(m.get(k) ?? -Infinity, y));
      }
      return m;
    };
    let peor = 0, nodos = 0, bordes = 0;
    const porPos = (c, f) => RCJ.piezas.find((p) => p.columna === c && p.fila === f);
    for (const a of RCJ.piezas) for (const [b, la, lb] of [[porPos(a.columna + 1, a.fila), 'este', 'oeste'], [porPos(a.columna, a.fila + 1), 'norte', 'sur']]) {
      if (!b) continue;
      bordes++;
      const A = borde(a.id, la), B = borde(b.id, lb);
      for (const [k, y] of A) if (B.has(k)) { nodos++; peor = Math.max(peor, Math.abs(y - B.get(k))); }
    }
    res(bordes === 7 && nodos > 7 * 150 && peor <= 0.0001, 'bordes: el terreno de dos piezas vecinas mide lo mismo en el borde común (7 bordes, ≤ 0,1 mm)', `${nodos} nodos, diferencia máxima ${(peor * 1000).toFixed(4).replace('.', ',')} mm`);
    const cotas = new Set(RCJ.piezas.map((p) => g[p.id].escena.pieza?.cota_base_m?.toFixed(3)));
    res(cotas.size === 1 && !cotas.has(undefined), 'bordes: una sola cota base para las 6 piezas', [...cotas].join(', '));
    // corrimiento del borde por la proyección de cada pieza (kx en su latitud)
    const R = 6378137, RAD = Math.PI / 180;
    let corr = 0;
    for (const a of RCJ.piezas) { const b = porPos(a.columna + 1, a.fila); if (!b) continue;
      const kx = (lat) => R * RAD * Math.cos(lat * RAD), ea = a.centro[0] + 2000 / kx(a.centro[1]), ob = b.centro[0] - 2000 / kx(b.centro[1]);
      corr = Math.max(corr, Math.abs(ea - ob) * kx(a.centro[1]) / RCJ.receta.escala * 1000); }
    res(corr <= 0.05, 'bordes: el borde este de una pieza y el oeste de su vecina caen en el mismo lugar ± 0,05 mm de mesa', `${corr.toFixed(4).replace('.', ',')} mm`);
    // construcciones partidas por el borde: entran a las dos piezas
    const leer = (id) => fs.readFileSync(path.join(trabajo, id, 'originales.csv'), 'utf8').split('\n').slice(1).map((l) => l.split(',')[0]).filter(Boolean);
    let partidas = 0;
    for (const a of RCJ.piezas) { const b = porPos(a.columna + 1, a.fila) || porPos(a.columna, a.fila + 1); if (!b || !fs.existsSync(path.join(trabajo, a.id, 'originales.csv'))) continue;
      const sa = new Set(leer(a.id)); partidas += leer(b.id).filter((f) => sa.has(f)).length; }
    res(partidas > 0, 'bordes: las construcciones que cruzan el borde entran a las dos piezas, cada una con su parte', `${partidas} construcciones en dos piezas`);
    // peso del juego entero
    let bytes = 0;
    for (const p of RCJ.piezas) { bytes += fs.statSync(path.join(salida, `${p.id}.glb`)).size; bytes += fs.statSync(path.join(salida, `${p.id}-${RCJ.momento}.usdz`)).size; }
    res(bytes <= 150e6, 'peso: el juego entero (6 GLB y 6 USDZ) pesa 150 MB o menos', `${(bytes / 1e6).toFixed(1).replace('.', ',')} MB`);
  }
}
console.log(`AR en la mesa (los dos modos y el rompecabezas): ${pasan} pasan, ${fallan} fallan`);
process.exitCode = fallan ? 1 : 0;
