// «Bogotwin en tu mesa» sin teléfono: Chromium como Android de 390 × 844 con un WebXR falso (el del 106,
// ar/probar-mesa.mjs, con anclas), WebKit como iPhone y los dos navegadores como computador.
// No prueba el rastreo de ARCore, la cámara ni Quick Look de verdad: eso queda para el S25+ y el iPhone.
// Sí prueba el flujo (inicio, permiso, retícula a tamaño real, toque, norte con brújula y a mano, barra,
// Correr el día, mover con un dedo, girar con dos, Salir, volver), que el sol caiga desde el norte real,
// la sombra de los cerros en las construcciones, la cámara de sombra, el iPhone, el QR, el navegador de
// una aplicación, que a 390 px nada tape la base, botones de 44 px, cero errores de consola y de CSP, y
// que el visor muestre el botón sin pedir nada de ar/ en la primera vista.
// Necesita los modelos generados (node pipelines/ar-mesa/generar.mjs) y playwright de pipelines/ar-mesa.
// Uso: node pruebas/ar-mesa-xr.mjs [--capturas=carpeta]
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

try {
  // ═══ 1. Android con WebXR, con anclas: el flujo completo ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?zona=centro&volver=${encodeURIComponent('?pestana=ciudad#16/4.61/-74.07')}`); await listo(p);
    res(await p.evaluate(() => window.__ar.capacidad) === 'mesa' && await p.isVisible('#android') && await p.isVisible('#abrir-camara'), 'Android con WebXR: inicio con «Abrir la cámara» y «Verla sin cámara»');
    res(await p.textContent('#android p') === 'El teléfono te va a pedir la cámara. La imagen se queda en tu teléfono: esta página no la guarda ni la envía.', 'Android: el aviso de la cámara va antes del permiso');
    res((await botonesChicos(p)).length === 0, 'inicio a 390 px: botones de 44 px o más', (await botonesChicos(p)).join(', ') || 'todos');
    await foto(p, '01-android-inicio-390.png', typeof v === 'undefined' ? null : v);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.fase === 'buscar' && window.__ar.medir?.(), null, { timeout: 20000 });
    await p.waitForFunction(() => window.__ar.aviso?.startsWith('¿Cabe?'), null, { timeout: 10000 });
    const init = await p.evaluate(() => ({ req: window.__xrFalso.init?.requiredFeatures, opt: window.__xrFalso.init?.optionalFeatures, raiz: window.__xrFalso.init?.domOverlay?.root?.id }));
    res(JSON.stringify(init.req) === '["hit-test"]' && init.opt.includes('dom-overlay') && init.opt.includes('anchors') && init.raiz === 'capa', 'la sesión pide hit-test, y dom-overlay y anchors como opcionales', JSON.stringify(init));
    const med = await p.evaluate(() => window.__ar.medir());
    res(Math.abs(med.reticula.ancho - 0.604) < 0.002 && Math.abs(med.reticula.fondo - 0.4) < 0.001 && Math.abs(med.reticula.barra100m - 0.02) < 1e-6,
      'la retícula es la huella real (60 × 40 cm) con la barra de 100 m (2 cm a 1:5.000)', `${med.reticula.ancho.toFixed(3)} × ${med.reticula.fondo.toFixed(3)} m, barra ${(med.reticula.barra100m * 100).toFixed(1)} cm`);
    await foto(p, '02-android-reticula-390.png', typeof v === 'undefined' ? null : v);
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    res(await p.evaluate(() => window.__ar.fase) === 'norte' && await p.isVisible('#paso-norte'), 'tocar pone la maqueta y pide el norte');
    res(await p.evaluate(() => window.__ar.ancla), 'con anchors la maqueta queda anclada');
    // brújula: cámara mirando a 30° de yaw y rumbo 75°
    const YAW = 30, H = 75;
    await p.evaluate(([y, h]) => { window.__xrFalso.cam.yaw = y; window.__xrFalso.brujula(h); }, [YAW, H]); await espera(200);
    await p.click('#b-brujula'); await espera(300);
    res(await p.evaluate(() => window.__ar.norte) === 'brujula' && await p.isVisible('#barra') && !(await p.isVisible('#paso-norte')), 'con la brújula el norte queda puesto y sale la barra');
    // el sol cae desde el norte real: camino aparte con la cámara y el rumbo
    await p.fill('#fecha', '2026-12-21'); await p.dispatchEvent('#fecha', 'change');
    await p.evaluate(() => { const h = document.getElementById('hora'); h.value = 960; h.dispatchEvent(new Event('input')); }); await espera(200);
    const m1 = await p.evaluate(() => window.__ar.medir());
    {
      const ms = solJs.desdeBogota(2026, 12, 21, 16, 0), s = solJs.posicion(ms, 4.6046, -74.068);
      const fwd = [-Math.sin(YAW * RAD) * Math.cos(-45 * RAD), 0, -Math.cos(YAW * RAD) * Math.cos(-45 * RAD)];
      const ang = Math.atan2(-fwd[2], fwd[0]) + H * RAD - s.azimut * RAD;
      const esp = [Math.cos(ang) * Math.cos(s.altura * RAD), Math.sin(s.altura * RAD), -Math.sin(ang) * Math.cos(s.altura * RAD)];
      const dif = Math.acos(Math.min(1, esp.reduce((a, x, i) => a + x * m1.solMundo[i], 0))) / RAD;
      res(dif < 1, 'el sol de la escena cae desde el azimut y la altura de sol.js medidos desde el norte real (rumbo de la brújula)', `diferencia ${dif.toFixed(2)}°, azimut ${s.azimut.toFixed(1)}°, altura ${s.altura.toFixed(1)}°`);
    }
    res(m1.sombra.cubre && m1.sombra.right >= Math.hypot(0.6, 0.4) / 2, 'la cámara de sombra cubre toda la base', `r = ${m1.sombra.right.toFixed(3)} m`);
    await p.evaluate(() => { const h = document.getElementById('hora'); h.value = 420; h.dispatchEvent(new Event('input')); }); await espera(200);
    const m7 = await p.evaluate(() => window.__ar.medir());
    res(m7.multiplicador.min < 1 && m7.multiplicador.bajo > 0, '21 dic a las 7:00 a. m.: la sombra de los cerros oscurece construcciones (multiplicador < 1)', `mín ${m7.multiplicador.min.toFixed(2)}, ${m7.multiplicador.bajo} de ${m7.multiplicador.total} vértices`);
    res(await p.textContent('#linea') === '7:00 a. m. · cielo despejado supuesto', 'la línea de la barra dice la hora y «cielo despejado supuesto»', await p.textContent('#linea'));
    res((await botonesChicos(p)).length === 0, 'barra a 390 px: botones de 44 px o más', (await botonesChicos(p)).join(', ') || 'todos');
    await foto(p, '03-android-puesta-7am-390.png', typeof v === 'undefined' ? null : v);
    // Correr el día
    await p.click('#b-correr'); await espera(1200);
    const corrio = await p.evaluate(() => ({ n: window.__ar.corrio, min: window.__ar.hora.min, txt: document.getElementById('b-correr').textContent }));
    res(corrio.n > 10 && corrio.min > 420 && corrio.txt === 'Parar', '«Correr el día» avanza la hora y el botón dice «Parar»', `${corrio.n} pasos, va en ${Math.round(corrio.min)} min`);
    await p.click('#b-correr');
    // un dedo mueve, dos giran
    const antes = await p.evaluate(() => ({ ...window.__ar.mesa }));
    await toques(p, [['touchstart', [[195, 300]]], ['touchmove', [[215, 300]]], ['touchmove', [[245, 300]]], ['touchend', [[245, 300]]]]);
    const trasMover = await p.evaluate(() => ({ ...window.__ar.mesa }));
    const dx = trasMover.offset[0] - antes.offset[0], dz = trasMover.offset[2] - antes.offset[2];
    res(Math.hypot(dx, dz) > 0.01 && Math.abs(trasMover.theta - antes.theta) < 1e-9, 'un dedo arrastra la maqueta sobre la mesa sin girarla', `se movió ${(Math.hypot(dx, dz) * 100).toFixed(1)} cm`);
    await toques(p, [['touchstart', [[150, 400], [250, 400]]], ['touchmove', [[150, 380], [250, 420]]], ['touchmove', [[150, 350], [250, 450]]], ['touchend', [[150, 350], [250, 450]]]]);
    const trasGirar = await p.evaluate(() => ({ ...window.__ar.mesa, giros: window.__ar.giros, norte: window.__ar.norte }));
    const dTheta = (trasGirar.theta - trasMover.theta) / RAD;
    res(Math.abs(dTheta) > 10 && trasGirar.giros > 0 && trasGirar.norte === 'mano', 'dos dedos giran la maqueta (y el norte pasa a «a mano»)', `giró ${dTheta.toFixed(1)}°`);
    // el ancla manda la posición
    await p.evaluate(() => { window.__xrFalso.anclasHechas[0].p.x += 0.05; }); await espera(200);
    const trasAncla = await p.evaluate(() => window.__ar.mesa);
    res(Math.abs(trasAncla.base[0] - trasGirar.base[0] - 0.05) < 1e-4, 'si el ancla se corrige, la maqueta la sigue', `base x ${trasGirar.base[0].toFixed(3)} → ${trasAncla.base[0].toFixed(3)}`);
    // Salir y volver
    await p.click('#b-salir'); await espera(300);
    res(await p.evaluate(() => window.__ar.fase === 'inicio' && !!window.__xrFalso.sesion._fin) && await p.isVisible('#abrir-camara'), 'Salir cierra la sesión y vuelve al inicio');
    res(await p.getAttribute('#volver', 'href') === '../?pestana=ciudad#16/4.61/-74.07', '«Volver al visor» lleva a la misma vista del visor', await p.getAttribute('#volver', 'href'));
    res(v.errores.length === 0, 'Android con anclas: cero errores en la consola', v.errores.slice(0, 3).join(' | '));
    res((await cspDe(p)).length === 0, 'Android con anclas: cero violaciones de CSP', (await cspDe(p)).join(' | '));
    await c.close();
  }

  // ═══ 2. Android sin anclas, norte a mano y brújula que no responde ═══
  {
    const c = await nuevo('chromium', TELEFONO); await c.addInitScript(() => { window.__xrFalso.anclas = false; });
    const p = await c.newPage(); const v = vigilar(p);
    // (desde la tanda 6, ?zona=chapinero abre la localidad de Chapinero; la Calle 72 de cerca es ?zona=calle72)
    await p.goto(`${URL0}/ar/?zona=chapinero`); await listo(p);
    res(await p.evaluate(() => window.__ar.zona) === 'chapinero' && (await p.textContent('#titulo')) === 'Chapinero en tu mesa', '?zona=chapinero abre la localidad de Chapinero, no la Calle 72');
    await p.goto(`${URL0}/ar/?zona=calle72`); await listo(p);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.aviso?.startsWith('¿Cabe?'), null, { timeout: 20000 });
    const med = await p.evaluate(() => window.__ar.medir());
    res(await p.evaluate(() => window.__ar.zona) === 'calle72', '?zona=calle72 abre la Calle 72 de cerca');
    res(Math.abs(med.reticula.fondo - 0.5) < 0.001 && Math.abs(med.reticula.barra100m - 0.05) < 1e-6, 'Calle 72: retícula de 50 × 50 cm y barra de 100 m de 5 cm (1:2.000)');
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    res(await p.evaluate(() => window.__ar.anclas === false && window.__ar.ancla === false && window.__ar.fase === 'norte'), 'sin anchors la maqueta se pone igual, sin ancla');
    await p.click('#b-brujula'); await espera(300);
    res(await p.evaluate(() => window.__ar.norte) === 'mano' && (await p.textContent('#norte-txt')).includes('La brújula no responde'), 'si la brújula no da lectura, lo dice y queda a mano');
    await p.click('#b-salir'); await espera(200);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.aviso?.startsWith('¿Cabe?'), null, { timeout: 20000 });
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(200);
    await p.click('#b-giro'); await espera(200);
    res(await p.evaluate(() => window.__ar.norte) === 'mano' && await p.isVisible('#barra'), '«La giro yo» deja la barra y el norte a mano');
    // sin mesa a la vista, la retícula se esconde y vuelve el aviso
    await p.click('#b-salir'); await espera(200);
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.fase === 'buscar' && window.__ar.medir?.(), null, { timeout: 20000 });
    await p.evaluate(() => { window.__xrFalso.mesa = false; }); await espera(300);
    res(await p.evaluate(() => window.__ar.aviso) === 'Mueve el teléfono despacio sobre la mesa.', 'sin mesa a la vista: «Mueve el teléfono despacio sobre la mesa.»');
    res(await p.isVisible('#b-cerrar'), 'mientras busca la mesa hay un «Salir» a la vista');
    await p.click('#b-cerrar'); await espera(200);
    res(await p.evaluate(() => window.__ar.fase === 'inicio' && !!window.__xrFalso.sesion._fin), '«Salir» mientras busca cierra la sesión');
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'Android sin anclas: cero errores de consola y de CSP', [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    await c.close();
  }

  // ═══ 2b. un hito suelto: Android, iPhone y lista ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    const pedidos = []; p.on('request', (r) => { if (/\.(glb\.gz|glb|usdz)$/.test(r.url())) pedidos.push(r.url().split('/').pop()); });
    await p.goto(`${URL0}/ar/?hito=colpatria&volver=${encodeURIComponent('?hito=colpatria#17/4.61/-74.07')}`); await listo(p);
    res(pedidos.length === 0, 'hito, Android: no baja el modelo hasta abrirlo', pedidos.join(', '));
    await p.click('#abrir-camara');
    await p.waitForFunction(() => window.__ar.aviso?.startsWith('¿Cabe?'), null, { timeout: 20000 });
    await p.evaluate(() => window.__xrFalso.tocar()); await espera(300);
    const e = await p.evaluate(() => ({ fase: window.__ar.fase, theta: window.__ar.mesa.theta, m: window.__ar.medir() }));
    const rumbo = JSON.parse(fs.readFileSync(path.join(sitio, 'hitos', 'visitas.json'), 'utf8')).zonas.flatMap((z) => z.hitos).find((h) => h.id === 'colpatria').toma.ancha.bearing;
    res(e.fase === 'puesta' && await p.isVisible('#barra') && !(await p.isVisible('#paso-norte')), 'hito: queda puesto con un toque, sin pedir el norte');
    res(Math.abs(Math.sin((e.theta - rumbo * RAD) / 2)) < 1e-3, 'hito: mira a la persona por el lado de su toma', `${(e.theta / RAD).toFixed(0)}° y ${rumbo}°`);
    res(e.m.sombra.right > 0.6, 'hito: la cámara de sombra cubre la sombra que cae en la mesa', `r = ${e.m.sombra.right.toFixed(2)} m`);
    res(pedidos.length === 1 && pedidos[0] === 'colpatria-cerca.glb.gz', 'hito: baja un solo modelo, el suyo', pedidos.join(', '));
    await foto(p, '02b-android-hito-390.png', v);
    await p.click('#b-salir'); await espera(200);
    res(await p.getAttribute('#volver', 'href') === '../?hito=colpatria#17/4.61/-74.07', 'hito: se vuelve a la misma ficha del visor');
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'hito, Android: cero errores de consola y de CSP', [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    await p.goto(`${URL0}/ar/?hito=no-existe`); await listo(p);
    res(await p.isVisible('#zonas') && (await p.textContent('#bajada')).startsWith('No pudimos traer ese hito'), 'un hito que no existe lleva a la lista y lo dice');
    await p.waitForFunction(() => window.__ar.hitos > 100, null, { timeout: 10000 });
    await p.click('#lista-hitos summary >> nth=0');
    const bajos = await p.$$eval('#lista-hitos summary, #lista-hitos details[open] a', (l) => l.map((e) => e.getBoundingClientRect()).filter((r) => r.height < 44 || r.width < 44).length);
    res(bajos === 0 && await p.locator('#lista-hitos details[open] a').count() > 5, 'lista de hitos: renglones de 44 px o más', `${bajos} bajos`);
    await c.close();
    const ci = await nuevo('webkit', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, userAgent: UA_IPHONE }, false);
    const q = await ci.newPage(); const w = vigilar(q);
    await q.goto(`${URL0}/ar/?hito=san-francisco`);
    await q.waitForFunction(() => window.__ar?.quicklook, null, { timeout: 20000 });
    const ql = await q.evaluate(() => { const a = document.getElementById('quicklook'); return { rel: a.rel, href: a.href, hijos: [...a.children].map((x) => x.tagName).join(), img: a.firstElementChild.src.slice(0, 21), peso: window.__ar.usdz }; });
    res(ql.rel === 'ar' && ql.hijos === 'IMG' && ql.href.startsWith('blob:') && ql.href.endsWith('#allowsContentScaling=0') && ql.img === 'data:image/png;base64' && ql.peso > 1e5, 'hito, iPhone: el USDZ se arma en el teléfono y queda en el enlace de Quick Look', `${(ql.peso / 1e6).toFixed(1)} MB`);
    res(w.errores.length === 0 && (await cspDe(q)).length === 0, 'hito, iPhone: cero errores de consola y de CSP', w.errores.slice(0, 3).join(' | '));
    await ci.close();
  }

  // ═══ 3. permiso negado y teléfono sin WebXR ═══
  {
    const c = await nuevo('chromium', TELEFONO); await c.addInitScript(() => { window.__xrFalso.negar = 'NotAllowedError'; });
    const p = await c.newPage(); vigilar(p);
    await p.goto(`${URL0}/ar/?zona=centro`); await listo(p);
    await p.click('#abrir-camara'); await espera(300);
    const err = await p.textContent('#error');
    res(await p.isVisible('#error') && err.startsWith('El teléfono no dio permiso para usar la cámara.') && await p.textContent('#abrir-camara') === 'Intentar de nuevo' && await p.isEnabled('#sin-camara'),
      'permiso negado: explica cómo darlo, «Intentar de nuevo» y queda «Verla sin cámara»');
    await foto(p, '04-android-permiso-negado-390.png', typeof v === 'undefined' ? null : v);
    await c.close();
    const c2 = await nuevo('chromium', TELEFONO); await c2.addInitScript(() => { window.__xrFalso.soporta = false; });
    const p2 = await c2.newPage();
    await p2.goto(`${URL0}/ar/?zona=centro`); await listo(p2);
    res(await p2.evaluate(() => window.__ar.capacidad) === 'android-sin-ar' && await p2.isVisible('#android-sin-ar') && !(await p2.isVisible('#android')), 'Android sin WebXR: lo dice y ofrece «Verla sin cámara»');
    await c2.close();
  }

  // ═══ 4. sin cámara a 390 px (Chromium y WebKit): nada tapa la base ═══
  for (const n of ['chromium', 'webkit']) {
    const c = await nuevo(n, n === 'chromium' ? TELEFONO : { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, userAgent: UA_IPHONE }, n === 'chromium');
    const p = await c.newPage(); const v = vigilar(p);
    for (const z of ['centro', 'calle72', 'bogota', 'kennedy', unaMitad || 'teusaquillo']) {
      await p.goto(`${URL0}/ar/?zona=${z}`); await listo(p);
      await p.click(n === 'chromium' ? '#sin-camara' : '#sin-camara-ios');
      await p.waitForFunction(() => window.__ar.fase === 'sin-camara' || window.__ar.fase === 'error', null, { timeout: 30000 }); await espera(800);
      const b = await p.evaluate(() => window.__ar.baseEnPantalla());
      res(b && b.y1 <= b.barraTop && b.y0 >= 0 && b.x0 >= 0 && b.x1 <= b.W, `sin cámara 390 px (${n}, ${z}): la base entera queda arriba de la barra`, b && `base ${Math.round(b.x0)}..${Math.round(b.x1)} × ${Math.round(b.y0)}..${Math.round(b.y1)}, barra en ${Math.round(b.barraTop)}`);
      const chicos = await botonesChicos(p);
      res(chicos.length === 0, `sin cámara 390 px (${n}, ${z}): botones de 44 px o más`, chicos.join(', ') || 'todos');
      if (z === 'centro') await foto(p, `05-sin-camara-390-${n}.png`, typeof v === 'undefined' ? null : v);
      await p.click('#b-salir'); await espera(200);
    }
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, `sin cámara (${n}): cero errores de consola y de CSP`, [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    await c.close();
  }

  // ═══ 5. iPhone (WebKit): Quick Look con seis momentos ═══
  {
    const c = await nuevo('webkit', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, userAgent: UA_IPHONE }, false);
    const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?zona=centro`); await listo(p);
    const ios = await p.evaluate(() => ({ xr: 'xr' in navigator, cap: window.__ar.capacidad, n: document.querySelectorAll('#lista-momentos input').length,
      hijos: [...document.getElementById('quicklook').children].map((e) => e.tagName), rel: document.getElementById('quicklook').rel, href: document.getElementById('quicklook').getAttribute('href') }));
    res(!ios.xr && ios.cap === 'quicklook' && await p.isVisible('#iphone') && !(await p.isVisible('#abrir-camara')), 'iPhone: no ofrece WebXR y va por Quick Look');
    res(ios.n === 6, 'iPhone: muestra los seis momentos', ios.n);
    res(ios.rel === 'ar' && JSON.stringify(ios.hijos) === '["IMG"]' && /^modelos\/centro-1221-0700\.usdz#allowsContentScaling=0$/.test(ios.href), 'iPhone: <a rel="ar"> con un solo <img> dentro y href terminado en #allowsContentScaling=0', ios.href);
    await p.check('#lista-momentos input[value="0621-1630"]');
    const href2 = await p.getAttribute('#quicklook', 'href');
    res(href2 === 'modelos/centro-0621-1630.usdz#allowsContentScaling=0', 'iPhone: elegir otro momento cambia el archivo', href2);
    const r = await p.request.get(`${URL0}/ar/modelos/centro-0621-1630.usdz`);
    res(r.ok() && (await r.body()).length > 1e6, 'el USDZ del momento existe y se sirve', `${((await r.body()).length / 1e6).toFixed(2)} MB`);
    res((await p.textContent('#ql-escala')) === 'Mide 60 cm de lado a lado.', 'iPhone: dice cuánto mide (sin mandar la maqueta al piso)');
    const chicos = await botonesChicos(p);
    res(chicos.length === 0, 'iPhone: controles de 44 px o más', chicos.join(', ') || 'todos');
    await foto(p, '06-iphone-quicklook-390.png', typeof v === 'undefined' ? null : v);
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'iPhone: cero errores de consola y de CSP', [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    await c.close();
  }

  // ═══ 6. computador: QR y «Verla aquí» (Chromium y WebKit) ═══
  for (const n of ['chromium', 'webkit']) {
    const c = await nuevo(n, { viewport: { width: 1280, height: 800 } }, false); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/?zona=centro`); await listo(p);
    res(await p.evaluate(() => window.__ar.capacidad) === 'escritorio' && await p.isVisible('#qr') && (await p.getAttribute('#qr', 'src')) === 'qr/centro.svg', `computador (${n}): QR de la zona`);
    if (n === 'chromium') await foto(p, '07-escritorio-qr.png', typeof v === 'undefined' ? null : v);
    await p.click('#ver-aqui');
    await p.waitForFunction(() => window.__ar.fase === 'sin-camara' || window.__ar.fase === 'error', null, { timeout: 30000 }); await espera(800);
    const b = await p.evaluate(() => window.__ar.baseEnPantalla());
    res(await p.evaluate(() => window.__ar.fase) === 'sin-camara' && b.x1 <= (await p.evaluate(() => document.getElementById('barra').getBoundingClientRect().left)) + 1, `computador (${n}): «Verla aquí» abre la maqueta sin que la barra la tape`);
    await p.fill('#fecha', '2026-12-21'); await p.dispatchEvent('#fecha', 'change');
    await p.evaluate(() => { const h = document.getElementById('hora'); h.value = 990; h.dispatchEvent(new Event('input')); }); await espera(500);
    if (n === 'chromium') await foto(p, '08-escritorio-sin-camara-430pm.png', typeof v === 'undefined' ? null : v);
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, `computador (${n}): cero errores de consola y de CSP`, [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    await c.close();
  }

  // ═══ 7. navegador de una aplicación y página sin zona ═══
  {
    // los navegadores dentro de aplicaciones de la lista del 106
    const apps = { WhatsApp: ' WhatsApp/2.24.1', Instagram: ' Instagram 350.0.0.0', Facebook: ' [FBAN/FB4A;FBAV/450.0]', TikTok: ' musical_ly_2024 BytedanceWebview', LinkedIn: ' LinkedInApp', Snapchat: ' Snapchat/12.0', Telegram: ' Telegram-Android/10.0', LINE: ' Line/13.0' };
    const vistos = [];
    for (const [nombre, sufijo] of Object.entries(apps)) {
      const ca = await nuevo('chromium', { ...TELEFONO, userAgent: UA_ANDROID + sufijo }); const pa = await ca.newPage();
      await pa.goto(`${URL0}/ar/?zona=centro`); await listo(pa);
      if (await pa.isVisible('#en-app') && (await pa.textContent('#en-app p')) === 'Desde aquí no se puede abrir la cámara. Abre esta página en Chrome o en Safari.' && await pa.evaluate(() => window.__ar.enApp) === nombre) vistos.push(nombre);
      if (nombre === 'Instagram') await foto(pa, '09-en-app-390.png');
      await ca.close();
    }
    res(vistos.length === Object.keys(apps).length, 'navegadores dentro de aplicaciones: avisan que se abra en Chrome o Safari', vistos.join(', '));
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage();
    await p.goto(`${URL0}/ar/?en=-74.30,4.40`); await listo(p);
    const zjEn = JSON.parse(fs.readFileSync(path.join(raiz, 'pipelines', 'ar-mesa', 'zonas.json'), 'utf8'));
    const conMaqueta = zjEn.localidades.map((l) => l.localidad || l.id);
    res(await p.isVisible('#zonas') && (await p.$$('#lista-cerca a')).length === 3 && (await p.$$('#lista-localidades li')).length === filasLoc && (await p.$$('#lista-localidades a')).length === zjEn.localidades.length,
      `si el centro del mapa no cae en una maqueta, deja elegir: dos de cerca y la ciudad, y las 20 localidades en ${filasLoc} filas (las de dos mitades, una fila por mitad; solo las que tienen maqueta se tocan)`);
    await p.goto(`${URL0}/ar/?en=-74.055,4.6535`); await listo(p);
    res(await p.evaluate(() => window.__ar.zona) === 'calle72', 'desde el visor, ?en=lon,lat dentro de la Calle 72 abre la maqueta de cerca');
    await p.goto(`${URL0}/ar/?en=-74.15,4.62&z=13`); await listo(p);
    res(await p.evaluate(() => window.__ar.zona) === 'kennedy' && (await p.textContent('#venias')) === 'Estabas mirando Kennedy.', 'un punto en Kennedy abre la maqueta de Kennedy y dice de dónde venías', await p.textContent('#venias'));
    await p.goto(`${URL0}/ar/?en=-74.0735,4.5975&z=16`); await listo(p);
    const z16 = await p.evaluate(() => window.__ar.zona);
    await p.goto(`${URL0}/ar/?en=-74.0735,4.5975&z=13`); await listo(p);
    const z13 = await p.evaluate(() => window.__ar.zona);
    res(z16 === 'centro' && z13 === 'la-candelaria', 'el mismo punto de La Candelaria: de cerca (z 16) abre el Centro; de lejos (z 13) la localidad', `${z16}, ${z13}`);
    await p.goto(`${URL0}/ar/?en=-74.0585,4.6535&z=16`); await listo(p);
    const c16 = await p.evaluate(() => window.__ar.zona);
    await p.goto(`${URL0}/ar/?en=-74.0585,4.6535&z=13`); await listo(p);
    const c13 = await p.evaluate(() => window.__ar.zona);
    res(c16 === 'calle72' && c13 === 'chapinero', 'el mismo punto de la Calle 72: de cerca (z 16) abre la Calle 72; de lejos (z 13) la localidad de Chapinero', `${c16}, ${c13}`);
    // 20 puntos, uno por localidad: un punto interior de cada polígono (buscado aquí con el rayo) abre su
    // maqueta si la tiene, y si no Bogotá entera (o el selector, en Sumapaz), recordando la localidad.
    const lj = JSON.parse(fs.readFileSync(path.join(raiz, 'site', 'ar', 'localidades.json'), 'utf8')).localidades;
    const enAnillo = (r, [x, y]) => { let d = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [xi, yi] = r[i], [xj, yj] = r[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) d = !d; } return d; };
    const enPoli = (pol, q) => enAnillo(pol[0], q) && !pol.slice(1).some((h) => enAnillo(h, q));
    const dentroDe = (l, q) => (l.tipo === 'Polygon' ? [l.coordenadas] : l.coordenadas).some((pol) => enPoli(pol, q));
    const malos = [];
    for (const l of lj) {
      const pol = (l.tipo === 'Polygon' ? l.coordenadas : l.coordenadas.slice().sort((a, b) => b[0].length - a[0].length)[0]);
      const xs = pol[0].map((q) => q[0]), ys = pol[0].map((q) => q[1]);
      let pt = null;
      for (let f = 0.5; !pt && f < 1; f += 0.02) for (const fx of [f, 1 - f]) for (const fy of [0.5, f, 1 - f]) {
        const q = [Math.min(...xs) + fx * (Math.max(...xs) - Math.min(...xs)), Math.min(...ys) + fy * (Math.max(...ys) - Math.min(...ys))];
        if (!pt && dentroDe(l, q) && lj.filter((o) => dentroDe(o, q)).length === 1) pt = q;
      }
      if (!pt) { malos.push(`${l.id} sin punto`); continue; }
      await p.goto(`${URL0}/ar/?en=${pt[0].toFixed(5)},${pt[1].toFixed(5)}&z=12`); await listo(p);
      const z = await p.evaluate(() => ({ zona: window.__ar.zona, loc: window.__ar.localidad }));
      // (en las de dos mitades, la mitad donde cae el punto según el límite de esa mitad)
      const mitad = l.mitades?.find((m) => dentroDe(m, pt))?.id;
      const ok = conMaqueta.includes(l.id) ? (l.mitades ? z.zona === mitad : z.zona === l.id) : z.loc === l.id && (z.zona === 'bogota' || (l.numero === 20 && z.zona === null));
      if (!ok) malos.push(`${l.id}→${z.zona}/${z.loc}`);
    }
    res(malos.length === 0 && lj.length === 20, '20 puntos, uno por localidad: cada uno abre su maqueta, o Bogotá entera diciendo en qué localidad estabas', malos.join(', ') || '20 de 20');

    await p.goto(`${URL0}/ar/?zona=bogota`); await listo(p);
    const baj = await p.textContent('#bajada');
    res(/sin exagerar/.test(baj) && /solo es fiel en los cerros/.test(baj) && /10 pisos o más/.test(baj), 'Bogotá entera dice que las alturas no se exageran, qué edificios van y que la sombra solo es fiel en los cerros', baj);
    await p.goto(`${URL0}/ar/?zona=centro&volver=${encodeURIComponent('//malo.example/x')}`); await listo(p);
    res(await p.getAttribute('#volver', 'href') === '../', '?volver no acepta otro sitio');
    await c.close();
  }

  // ═══ 7c. selector a 390 px y modelos de las localidades ═══
  {
    const zj7 = JSON.parse(fs.readFileSync(path.join(raiz, 'pipelines', 'ar-mesa', 'zonas.json'), 'utf8'));
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/`); await listo(p); await espera(500);
    const sel = await p.evaluate(() => {
      const filas = [...document.querySelectorAll('#lista-cerca li, #lista-localidades li')];
      return { n: filas.length,
        bajas: filas.map((f) => ({ t: f.textContent.trim().slice(0, 24), h: f.getBoundingClientRect().height })).filter((x) => x.h < 44).map((x) => `${x.t} ${Math.round(x.h)}`),
        letra: Math.min(...filas.flatMap((f) => [...f.querySelectorAll('strong, span')].map((e) => parseFloat(getComputedStyle(e).fontSize)))),
        ancho: document.documentElement.scrollWidth, mapa: document.querySelectorAll('#mapa-localidades a').length,
        texto: document.getElementById('zonas').textContent };
    });
    res(sel.n === 3 + filasLoc && sel.bajas.length === 0, `selector a 390 px: ${3 + filasLoc} filas (Calle 72, Centro, Bogotá entera y las 20 localidades, una fila por mitad), todas de 44 px o más`, sel.bajas.join(', ') || `${sel.n} filas`);
    res(sel.letra >= 14 && sel.ancho <= 390, 'selector a 390 px: letra de 14 px o más y nada se sale de lado', `letra ${sel.letra}, ancho ${sel.ancho}`);
    res(sel.mapa === zj7.localidades.length && sel.texto.includes('Tócala en el mapa o búscala en la lista.') && sel.texto.includes('Sumapaz'), 'el mapa deja tocar las localidades con maqueta y la lista dice qué pasa con Sumapaz', `${sel.mapa} en el mapa`);
    await foto(p, '11-selector-390.png', v);
    res(v.errores.length === 0 && (await cspDe(p)).length === 0, 'selector: cero errores de consola y de CSP', [...v.errores, ...(await cspDe(p))].slice(0, 3).join(' | '));
    // modelos de cada localidad: GLB y 4 USDZ, con su tipo MIME
    const faltan = [];
    for (const l of zj7.localidades) for (const f of [`${l.id}.glb`, ...zj7.momentos_localidades.map((m) => `${l.id}-${m}.usdz`)]) {
      const r = await p.request.head(`${URL0}${zj7.modelos_base_localidades.startsWith('/') ? '' : '/ar/'}${zj7.modelos_base_localidades}${f}`);
      const tipo = r.headers()['content-type'];
      if (!r.ok() || tipo !== (f.endsWith('.glb') ? 'model/gltf-binary' : 'model/vnd.usdz+zip')) faltan.push(`${f} ${r.status()} ${tipo}`);
    }
    res(faltan.length === 0, `cada localidad sirve su GLB y sus ${zj7.momentos_localidades.length} USDZ con el tipo correcto`, faltan.slice(0, 3).join(', ') || `${zj7.localidades.length * 5} archivos`);
    // Ninguna maqueta manda a ponerla en el piso; las de dos mitades dicen que son mitades y por dónde se parten.
    const piso = zj7.localidades.filter((l) => /en el piso/.test(l.bajada)).map((l) => l.id);
    const malMitad = zj7.localidades.filter((l) => l.recorte && !(l.bajada.includes(`va en dos maquetas, norte y sur, partidas por`) && l.nombre.endsWith(' ' + l.mitad))).map((l) => l.id);
    if (unaMitad) { await p.goto(`${URL0}/ar/?zona=${unaMitad}`); await listo(p); }
    const bajMitad = unaMitad ? await p.textContent('#bajada') : '';
    res(piso.length === 0 && malMitad.length === 0 && (!unaMitad || /va en dos maquetas, norte y sur/.test(bajMitad)), 'ninguna maqueta manda al piso; las de dos mitades dicen que son mitades y por dónde se parten', [...piso, ...malMitad].join(', ') || (unaMitad ? bajMitad.slice(0, 80) : 'sin mitades en la lista'));
    await c.close();
    // iPhone en Kennedy: cuatro momentos y el archivo de la tarde de diciembre
    const ci = await nuevo('webkit', { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, userAgent: UA_IPHONE }, false);
    const pi = await ci.newPage(); const vi = vigilar(pi);
    await pi.goto(`${URL0}/ar/?zona=kennedy`); await listo(pi);
    const nk = await pi.evaluate(() => document.querySelectorAll('#lista-momentos input').length);
    const hk = await pi.getAttribute('#quicklook', 'href');
    res(nk === 4 && hk === `${zj7.modelos_base_localidades}kennedy-1221-1630.usdz#allowsContentScaling=0`, 'iPhone en Kennedy: cuatro momentos y arranca en la tarde de diciembre', `${nk} momentos, ${hk}`);
    const chicos = await botonesChicos(pi);
    res(chicos.length === 0 && vi.errores.length === 0 && (await cspDe(pi)).length === 0, 'iPhone en Kennedy: controles de 44 px o más y cero errores', [...chicos, ...vi.errores].slice(0, 3).join(' | ') || 'todo bien');
    await ci.close();
  }

  // ═══ 7b. el kit de prueba en aparato carga sin errores ═══
  {
    const c = await nuevo('chromium', TELEFONO); const p = await c.newPage(); const v = vigilar(p);
    await p.goto(`${URL0}/ar/prueba-aparato.html`); await espera(1500);
    const filas = await p.evaluate(() => document.querySelectorAll('#tabla tr').length), enlaces = await p.evaluate(() => document.querySelectorAll('#usdz a[rel=ar]').length);
    // un enlace por zona y momento, uno en blob y la prueba de variantes de La Candelaria
    const zj = JSON.parse(fs.readFileSync(path.join(raiz, 'pipelines', 'ar-mesa', 'zonas.json'), 'utf8'));
    const esperados = zj.zonas.length * 6 + zj.localidades.length * zj.momentos_localidades.length + 2;
    res(filas >= 6 && enlaces === esperados && v.errores.length === 0 && (await cspDe(p)).length === 0, `kit de prueba: tabla de funciones, ${esperados} enlaces de Quick Look, sin errores ni CSP`, `${filas} filas, ${enlaces} enlaces ${[...v.errores, ...(await cspDe(p))].slice(0, 2).join(' | ')}`);
    await c.close();
  }

  // ═══ 8. el visor: botón en «La ciudad» y nada de ar/ en la primera vista ═══
  {
    const c = await nav.chromium.newContext(TELEFONO); await c.route((u) => !u.href.startsWith(URL0), (r) => r.abort());
    const p = await c.newPage(); const pedidos = [];
    p.on('request', (q) => pedidos.push(new URL(q.url()).pathname));
    await p.goto(`${URL0}/`); await p.waitForLoadState('networkidle').catch(() => {}); await espera(1500);
    const deAr = pedidos.filter((u) => u.startsWith('/ar/'));
    res(deAr.length === 0, 'visor: la primera vista no pide nada de ar/', `${pedidos.length} pedidos, ${deAr.length} de ar/`);
    // La entrada de la cabecera se ve sin abrir el panel, mide 44 px o más y cabe en la fila de «Bogotwin» a 390 px.
    const cab = await p.evaluate(() => {
      const a = document.getElementById('ir-mesa-cabeza'), h = document.querySelector('.cabeza h1'), m = document.getElementById('plegar');
      const r = a.getBoundingClientRect(), rh = h.getBoundingClientRect(), rm = m.getBoundingClientRect();
      return { tag: a.tagName, href: a.getAttribute('href'), texto: a.textContent.replace(/\s+/g, ' ').trim(), alto: r.height, dentro: r.left >= 0 && r.right <= innerWidth,
        fila: Math.abs((r.top + r.bottom) / 2 - (rh.top + rh.bottom) / 2) < 12, solapa: r.left < rh.right || r.right > rm.left, h1Entero: h.scrollWidth <= h.clientWidth + 1 };
    });
    res(await p.isVisible('#ir-mesa-cabeza') && cab.tag === 'A' && cab.href === 'ar/' && cab.texto === 'Bogotá en tu mesa con la cámara o sin ella',
      'visor: «Bogotá en tu mesa» se ve en la cabecera sin abrir el panel', JSON.stringify(cab));
    res(cab.alto >= 44 && cab.dentro && cab.fila && !cab.solapa && cab.h1Entero, 'visor: la entrada de la cabecera mide 44 px o más y cabe junto a «Bogotwin» y «Más datos» a 390 px', `${Math.round(cab.alto)} px`);
    await p.click('#pe-ciudad'); await espera(300);
    res(await p.isVisible('#ir-mesa') && (await p.textContent('#ir-mesa')) === 'Llévalo a tu mesa', 'visor: «Llévalo a tu mesa» está en «La ciudad»');
    const r = await p.evaluate(() => document.getElementById('ir-mesa').getBoundingClientRect().height);
    res(r >= 44, 'visor: el botón mide 44 px o más de alto', `${Math.round(r)} px`);
    await p.locator('#ir-mesa').scrollIntoViewIfNeeded();
    await foto(p, '10-visor-boton-390.png', typeof v === 'undefined' ? null : v);
    res(pedidos.filter((u) => u.startsWith('/ar/')).length === 0, 'visor: abrir «La ciudad» tampoco pide nada de ar/');
    // El botón manda el zoom (mapa.js arma el enlace al tocarlo; aquí el mapa no arranca porque maplibre viene de
    // unpkg y las pruebas no salen a la red, así que se lee el código), y ar/ lo usa: el mismo punto de La
    // Candelaria, dentro de la caja del Centro, abre la localidad de lejos (z 13) y el Centro de cerca (z 16) o sin z.
    const mapaJs = fs.readFileSync(path.join(raiz, 'site', 'mapa.js'), 'utf8');
    res(/for \(const id of \['ir-mesa-cabeza', 'ir-mesa'\]\)/.test(mapaJs), 'visor: las dos entradas a la mesa (cabecera y «La ciudad») arman el mismo enlace');
    res(/irMesa\.href = 'ar\/\?en=' \+ c\.lng\.toFixed\(5\) \+ ',' \+ c\.lat\.toFixed\(5\) \+ '&z=' \+ mapa\.getZoom\(\)\.toFixed\(1\) \+ '&volver='/.test(mapaJs),
      'visor: «Llévalo a tu mesa» manda el centro y el zoom del mapa (?en=…&z=…)');
    const zonaEn = async (q) => { await p.goto(`${URL0}/ar/?en=-74.07350,4.59750${q}&volver=`); await listo(p); return p.evaluate(() => window.__ar.zona); };
    const d13 = await zonaEn('&z=13.0'), d16 = await zonaEn('&z=16.0'), dSin = await zonaEn('');
    res(d13 === 'la-candelaria' && d16 === 'centro' && dSin === 'centro', 'visor → ar/: La Candelaria de lejos abre la localidad, y de cerca o sin zoom el Centro', `${d13}, ${d16}, ${dSin}`);
    // La dirección corta …/mesa/ lleva a ar/ (meta refresh, sin JS: la CSP no deja nada en línea).
    await p.goto(`${URL0}/mesa/`); await p.waitForURL(/\/ar\/$/, { timeout: 5000 }).catch(() => {});
    res(new URL(p.url()).pathname === '/ar/', 'mesa/ lleva a ar/', p.url());
    // Con una maqueta abierta se puede volver a la lista sin perder la vuelta al visor.
    await p.goto(`${URL0}/ar/?zona=centro&volver=${encodeURIComponent('?pestana=ciudad')}`); await listo(p);
    const otra = await p.evaluate(() => ({ ve: !document.getElementById('otra').hidden, href: document.getElementById('otra-enlace').getAttribute('href'), como: document.getElementById('como').hidden }));
    res(otra.ve && otra.href === './?volver=%3Fpestana%3Dciudad' && otra.como, 'ar/: con una maqueta abierta, «Elegir otra maqueta» vuelve a la lista y guarda la vuelta al visor', JSON.stringify(otra));
    await c.close();
  }
} catch (e) {
  res(false, 'la prueba se cayó', e.stack?.split('\n').slice(0, 3).join(' / '));
} finally {
  await nav.chromium.close(); await nav.webkit.close(); srv.close();
}
console.log(`AR en la mesa (navegador): ${pasan} pasan, ${fallan} fallan`);
process.exitCode = fallan ? 1 : 0;
