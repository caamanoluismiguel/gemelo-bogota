// Kit de prueba en aparato (panel/ar/SINTESIS.md, sección 6): tabla de funciones, contador de cuadros
// durante 60 s con sombras, cronómetro hasta la maqueta puesta, enlaces de Quick Look (archivo y blob).
import * as THREE from 'three';
import { crearEscena } from './escena.js';
import { ZONAS, MOMENTOS } from './zonas.js';

const $ = (id) => document.getElementById(id);
const fila = (k, v) => { const tr = document.createElement('tr'); tr.innerHTML = '<th></th><td></td>'; tr.children[0].textContent = k; tr.children[1].textContent = v; $('tabla').tBodies[0].append(tr); };
$('ua').textContent = navigator.userAgent;

// ---------- tabla ----------
(async () => {
  let ar = false, vr = false;
  try { ar = !!navigator.xr && await navigator.xr.isSessionSupported('immersive-ar'); } catch { ar = false; }
  try { vr = !!navigator.xr && await navigator.xr.isSessionSupported('immersive-vr'); } catch { vr = false; }
  fila('WebXR immersive-ar', ar ? 'sí' : 'no');
  fila('WebXR immersive-vr', vr ? 'sí' : 'no');
  fila('Quick Look (a rel=ar)', document.createElement('a').relList.supports?.('ar') ? 'sí' : 'no');
  fila('Brújula (deviceorientationabsolute)', 'ondeviceorientationabsolute' in window ? 'evento existe' : 'no');
  fila('Pantalla', `${screen.width} × ${screen.height}, ${devicePixelRatio}x`);
  const gl = document.createElement('canvas').getContext('webgl2');
  fila('WebGL2', gl ? `sí, textura máx ${gl.getParameter(gl.MAX_TEXTURE_SIZE)}` : 'no');
})();

// ---------- iPhone ----------
for (const z of ZONAS) for (const m of MOMENTOS.filter((x) => z.momentos.includes(x.id))) {
  const li = document.createElement('li');
  li.innerHTML = '<a rel="ar"><img alt="" width="120" height="80"></a>';
  li.firstChild.href = `${z.modelos}${z.id}-${m.id}.usdz#allowsContentScaling=0`;
  li.querySelector('img').src = `vista/${z.id}.jpg`;
  li.append(` ${z.nombre} · ${m.texto}`);
  $('usdz').append(li);
}
// Prueba de variantes (SINTESIS-LOCALIDADES.md §1.4): un solo USDZ de La Candelaria con los cuatro momentos
// como variantes. Solo está en el kit: no va a la página pública ni al release.
{
  const li = document.createElement('li');
  li.innerHTML = '<a rel="ar"><img alt="" width="120" height="80"></a>';
  li.firstChild.href = 'modelos/la-candelaria-variantes.usdz#allowsContentScaling=0';
  li.querySelector('img').src = 'vista/la-candelaria.jpg';
  li.append(' La Candelaria · los cuatro momentos como variantes (¿sale el selector?, ¿abre en 8 s o menos?)');
  $('usdz').append(li);
}
// Selector de zona del Android: todas las que tienen GLB
$('zona').innerHTML = ZONAS.map((z) => `<option value="${z.id}">${z.lista}</option>`).join('');
{
  const li = document.createElement('li');
  li.innerHTML = '<a rel="ar"><img alt="" width="120" height="80"></a>';
  li.querySelector('img').src = 'vista/centro.jpg';
  li.append(' Centro · 21 dic, 4:30 p. m. desde un blob');
  $('usdz').append(li);
  fetch(`modelos/centro-1221-1630.usdz`).then((r) => r.blob()).then((b) => {
    li.firstChild.href = URL.createObjectURL(new Blob([b], { type: 'model/vnd.usdz+zip' })) + '#allowsContentScaling=0';
  }).catch(() => li.append(' (no se pudo bajar)'));
}

// ---------- cronómetro a mano ----------
let c0 = null, cAcum = 0, cId = 0;
const fmt = (ms) => (ms / 1000).toFixed(1).replace('.', ',') + ' s';
$('crono-b').addEventListener('click', () => {
  if (c0 == null) { c0 = performance.now(); $('crono-b').textContent = 'Parar'; cId = setInterval(() => { $('crono').textContent = fmt(cAcum + performance.now() - c0); }, 100); }
  else { cAcum += performance.now() - c0; c0 = null; clearInterval(cId); $('crono-b').textContent = 'Seguir'; $('crono').textContent = fmt(cAcum); }
});
$('crono-0').addEventListener('click', () => { c0 = null; cAcum = 0; clearInterval(cId); $('crono-b').textContent = 'Empezar'; $('crono').textContent = fmt(0); });

// ---------- Android: maqueta, cuadros, cronómetro ----------
let E = null, sesion = null, fuente = null, hit = null, puesta = false, t0 = 0, cuadros = [], tPuesta = null;
const camara = new THREE.PerspectiveCamera();
const aviso = (t) => { $('aviso-txt').textContent = t; };
$('abrir').addEventListener('click', async () => {
  t0 = performance.now(); puesta = false; cuadros = []; tPuesta = null;
  try {
    sesion = await navigator.xr.requestSession('immersive-ar', { requiredFeatures: ['hit-test'],
      optionalFeatures: ['anchors', 'plane-detection', 'light-estimation', 'depth-sensing', 'dom-overlay'],
      depthSensing: { usagePreference: ['cpu-optimized', 'gpu-optimized'], dataFormatPreference: ['luminance-alpha', 'float32'] }, domOverlay: { root: $('capa') } });
  } catch (e) { fila('requestSession', `falló: ${e.name}`); return; }
  fila('Funciones que dio la sesión', (sesion.enabledFeatures || ['(el navegador no lo dice)']).join(', '));
  E ??= crearEscena($('escena'));
  E.renderer.setSize(innerWidth, innerHeight);
  E.renderer.xr.enabled = true; E.renderer.xr.setReferenceSpaceType('local');
  await E.renderer.xr.setSession(sesion);
  document.body.classList.add('con-escena', 'en-mesa');
  const viewer = await sesion.requestReferenceSpace('viewer');
  fuente = await sesion.requestHitTestSource({ space: viewer });
  sesion.addEventListener('select', () => { if (hit && !puesta) { const p = hit.getPose(E.renderer.xr.getReferenceSpace()).transform.position; E.maqueta.position.set(p.x, p.y, p.z); E.maqueta.visible = true; puesta = true; tPuesta = performance.now() - t0; } });
  sesion.addEventListener('end', () => { E.renderer.setAnimationLoop(null); document.body.classList.remove('con-escena', 'en-mesa'); fila('Resultado', $('cuadros').textContent); });
  aviso('Cargando la maqueta…');
  E.maqueta.visible = false;
  if (!E.estado.cargado) { const z = ZONAS.find((x) => x.id === $('zona').value); await E.cargar(`${z.modelos}${z.id}.glb`); }
  const ahora = Date.now(); E.ponerSol(ahora);
  aviso(`Maqueta cargada en ${fmt(performance.now() - t0)}. Toca para ponerla.`);
  let planos = 0;
  E.renderer.setAnimationLoop((t, frame) => {
    if (frame) {
      const r = frame.getHitTestResults(fuente); hit = r[0] || null;
      if (frame.detectedPlanes) planos = frame.detectedPlanes.size;
    }
    cuadros.push(t); while (cuadros.length && t - cuadros[0] > 60000) cuadros.shift();
    const ultimo = cuadros.filter((x) => t - x <= 1000).length, dur = (cuadros.at(-1) - cuadros[0]) / 1000;
    $('cuadros').textContent = `${ultimo} cuadros/s · promedio ${dur > 0 ? (cuadros.length / dur).toFixed(1).replace('.', ',') : '…'} en ${Math.round(dur)} s · planos ${planos}${tPuesta ? ` · puesta en ${fmt(tPuesta)}` : ''}`;
    E.antesDeDibujar(); E.renderer.render(E.scene, camara);
  });
});
$('salir').addEventListener('click', () => sesion?.end());
