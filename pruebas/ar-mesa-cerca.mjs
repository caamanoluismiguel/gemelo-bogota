// «Bogotwin en tu mesa»: render de cerca de cada zona con la GPU (Chromium con ANGLE/Metal), con la
// misma escena de la página (site/ar/escena.js). Lo pidió el arreglo de las cuñas del Centro
// (panel/ar/ARREGLO.md): la prueba de navegador miraba la maqueta entera desde lejos y no las veía.
//
// Uso: node pruebas/ar-mesa-cerca.mjs [--modelos=carpeta] [--capturas=carpeta] [--sufijo=despues]
//   --modelos   de dónde salen los GLB (por omisión pipelines/ar-mesa/salida)
//   --capturas  guarda arreglo-<zona>-<vista>-<sufijo>.png para mirarlas
//   --capturas-piloto  guarda piloto2-<localidad>-<cenital|oblicua|rasante>.png de las localidades
//   --capturas-tanda=carpeta --tanda=n  guarda tanda-<n>-<localidad>-<cenital|oblicua|rasante>.png
//   --solo=id,id  solo esas zonas o localidades
// Revisa que cada vista cargue sin errores, que no salga en blanco y que las construcciones ocupen
// parte de la imagen. La forma de las huellas se revisa en ar-mesa.prueba.js (prueba G).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const raiz = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire(path.join(raiz, 'pipelines', 'ar-mesa', 'package.json'));
const { leerGlb } = createRequire(import.meta.url)('./ar-mesa-glb.js');
const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`)) || '').split('=')[1] || d;
const modelos = path.resolve(arg('modelos', path.join(raiz, 'pipelines', 'ar-mesa', 'salida')));
const capturas = arg('capturas', null), sufijo = arg('sufijo', 'despues');
const ZJ = JSON.parse(fs.readFileSync(path.join(raiz, 'pipelines', 'ar-mesa', 'zonas.json'), 'utf8'));
const pedidas = (arg('solo', '') || '').split(',').filter(Boolean);
const ZONAS = ZJ.zonas.filter((z) => !pedidas.length || pedidas.includes(z.id));
// Localidades (SINTESIS-LOCALIDADES.md §5.4): tres vistas fijas en metros de mesa. Cenital a 30 cm sobre el
// centro, oblicua a 25 cm de la torre más alta (desde el lado del centro, a 15 cm o más de los bordes) y rasante desde el borde más bajo (los cerros quedan al fondo). Las capturas van a --capturas-piloto como piloto2-<id>-<vista>.png.
// (con las de localidades_en_espera que ya pasan y esperan la subida: lista_para_subir)
const LOCALIDADES = [...ZJ.localidades, ...(ZJ.localidades_en_espera || []).filter((z) => z.lista_para_subir)].filter((z) => !pedidas.length || pedidas.includes(z.id));
// --extra=id:nombre:cx,cy,cz:mx,my,mz[;…] agrega vistas de cerca (cámara y punto mirado, en metros de mesa) que
// se guardan como tanda-<n>-<id>-<nombre>.png (por ejemplo, para mirar un detalle)
const EXTRA = (arg('extra', '') || '').split(';').filter(Boolean).map((t) => { const [id, nombre, c, m] = t.split(':'); return { id, nombre, c: c.split(',').map(Number), m: m.split(',').map(Number) }; });
const capturasPiloto = arg('capturas-piloto', null), capturasTanda = arg('capturas-tanda', null), tanda = arg('tanda', '1');
let pasan = 0, fallan = 0;
const res = (ok, txt, det = '') => { console.log(`${ok ? 'PASA ' : 'FALLA'}  ${txt}${det ? `  (${det})` : ''}`); ok ? pasan++ : fallan++; };

let pw;
try { pw = require('playwright'); } catch { console.log('SALTA  falta playwright (npm ci en pipelines/ar-mesa)'); process.exit(0); }
const faltan = [...ZONAS, ...LOCALIDADES].filter((z) => !fs.existsSync(path.join(modelos, `${z.id}.glb`)));
if (faltan.length) { console.log(`SALTA  faltan modelos en ${modelos}: ${faltan.map((z) => z.id).join(', ')}`); process.exit(0); }

// Vistas en fracciones de la base (x hacia el este, z hacia el sur; y en fracciones del lado mayor).
// «cerros»: baja y mirando al oriente, donde la ladera cortaba las construcciones; «ciudad»: oblicua.
const VISTAS = {
  centro: { cerros: [[0.05, 0.2, 0.3], [0.25, 0.05, 0]], ciudad: [[-0.2, 0.13, 0.25], [-0.03, 0, -0.05]] },
  chapinero: { cerros: [[-0.05, 0.16, 0.2], [0.3, 0.02, -0.1]], ciudad: [[-0.25, 0.2, 0.3], [0, 0, 0]] },
  bogota: { cerros: [[0.1, 0.12, 0.05], [0.4, 0.02, -0.05]], torres: [[-0.08, 0.06, 0.08], [0.12, 0, -0.08]] },
};

const PAGINA = `<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#f3f1ec}</style>
<script type="importmap">{"imports":{"three":"./vendor/three/three.module.js","three/addons/":"./vendor/three/addons/"}}</script>
<script src="../sol.js"></script><script src="../horizonte.js"></script></head><body><div id="c" style="width:1600px;height:1000px"></div>
<script type="module">
import * as THREE from 'three'; import { crearEscena } from './escena.js';
let E = null, zona = null;
// alto del modelo (terreno o techo) bajo un punto de la mesa, en metros de mesa
window.suelo = (x, z) => { const h = new THREE.Raycaster(new THREE.Vector3(x, 2, z), new THREE.Vector3(0, -1, 0)).intersectObject(E.scene, true)[0]; return h ? h.point.y : 0; };
window.ver = async (glb, cam, obj, ms) => {
  if (zona !== glb) { const c = document.getElementById('c'); c.innerHTML = ''; E = crearEscena(c); E.renderer.setPixelRatio(1); E.renderer.setSize(1600, 1000); await E.cargar(glb); zona = glb; }
  const [W, H] = E.info.base_m, L = Math.max(W, H);
  E.ponerSol(ms);
  const k = new THREE.PerspectiveCamera(35, 1.6, 0.002, 10);
  // cam y obj en fracciones de la base, o en metros de mesa si vienen como { m: [x, y, z] }
  const aV = (v) => v.m ? new THREE.Vector3(...v.m) : new THREE.Vector3(v[0] * W, v[1] * L, v[2] * H);
  if (cam.m && Math.abs(cam.m[0] - obj.m[0]) < 1e-6 && Math.abs(cam.m[2] - obj.m[2]) < 1e-6) k.up.set(0, 0, -1);
  k.position.copy(aV(cam)); k.lookAt(aV(obj));
  E.antesDeDibujar(); E.renderer.render(E.scene, k);
  const gl = E.renderer.getContext(), px = new Uint8Array(1600 * 1000 * 4);
  gl.readPixels(0, 0, 1600, 1000, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let llenos = 0, claros = 0, suma = 0, suma2 = 0;
  for (let i = 0; i < px.length; i += 16) {
    const a = px[i + 3], y = (px[i] + px[i + 1] + px[i + 2]) / 3;
    if (a > 0) { llenos++; suma += y; suma2 += y * y; }
    // muros y techos claros de la maqueta (#d9d1c3 sombreado): grises cálidos, poco saturados
    if (a > 0 && y > 120 && Math.max(px[i], px[i + 1], px[i + 2]) - Math.min(px[i], px[i + 1], px[i + 2]) < 40) claros++;
  }
  const n = px.length / 16, m = suma / Math.max(1, llenos);
  return { info: { base_m: E.info.base_m, mas_alta: E.info.mas_alta || null }, llenos: llenos / n, claros: claros / n, desviacion: Math.sqrt(Math.max(0, suma2 / Math.max(1, llenos) - m * m)), renderer: (() => { const x = gl.getExtension('WEBGL_debug_renderer_info'); return x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER); })() };
};
</script></body></html>`;

const tipos = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.glb': 'model/gltf-binary' };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname);
  if (u === '/ar/cerca.html') { r.writeHead(200, { 'content-type': tipos['.html'] }); r.end(PAGINA); return; }
  const f = u.startsWith('/modelos/') ? path.join(modelos, path.basename(u)) : path.join(raiz, 'site', u);
  if (!f.startsWith(raiz) && !f.startsWith(modelos) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': tipos[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r);
}).listen(0);

const nav = await pw.chromium.launch({ args: ['--use-angle=metal', '--ignore-gpu-blocklist', '--enable-gpu'] });
const p = await nav.newPage({ viewport: { width: 1600, height: 1000 } });
const errores = [];
p.on('console', (m) => { if (m.type() === 'error') errores.push(m.text()); });
p.on('pageerror', (e) => errores.push(String(e)));
await p.goto(`http://localhost:${srv.address().port}/ar/cerca.html`);
await p.waitForFunction(() => typeof window.ver === 'function');
if (capturas) fs.mkdirSync(capturas, { recursive: true });
let gpu = '';
for (const z of ZONAS) {
  const vistas = VISTAS[z.id] || { ciudad: [[-0.2, 0.15, 0.25], [0, 0, 0]] };
  for (const [nombre, [cam, obj]] of Object.entries(vistas)) {
    const r = await p.evaluate(([g, c, o]) => window.ver(g, c, o, Date.parse('2026-12-07T09:40:00-05:00')), [`/modelos/${z.id}.glb`, cam, obj]);
    gpu = r.renderer;
    res(r.llenos > 0.6 && r.desviacion > 10 && r.claros > 0.01, `${z.id}, de cerca (${nombre}): la maqueta se dibuja y las construcciones se ven`,
      `${(r.llenos * 100).toFixed(0)} % dibujado, ${(r.claros * 100).toFixed(1)} % de muros y techos claros`);
    if (capturas) await p.screenshot({ path: path.join(capturas, `arreglo-${z.id}-${nombre}-${sufijo}.png`) });
  }
}
if (capturasPiloto) fs.mkdirSync(capturasPiloto, { recursive: true });
if (capturasTanda) fs.mkdirSync(capturasTanda, { recursive: true });
for (const z of LOCALIDADES) {
  const glb = `/modelos/${z.id}.glb`;
  // primero se carga para saber la base y la torre más alta
  const r0 = await p.evaluate(([g]) => window.ver(g, [0, 0.5, 0.01], [0, 0, 0], Date.parse('2026-12-07T09:40:00-05:00')), [glb]);
  const [W, H] = r0.info.base_m, t1 = r0.info.mas_alta?.posicion_m || [0, 0.01, 0];
  // Rasante desde el borde con el camino más bajo hacia el centro: así los cerros quedan al fondo y no tapan la
  // ciudad (en La Candelaria, la toma desde el borde de los cerros salía casi tapada, y en Tunjuelito una loma
  // cerca del borde más bajo tapaba todo). Por cada borde se mide el suelo (el rayo también pega en techos) en
  // la primera mitad del camino al centro, y la cámara va 2 cm sobre lo más alto de ese tramo. Sin un borde más
  // bajo por 1 cm o más, la del sur, como antes.
  const bordes = { sur: [0, 1], norte: [0, -1], oriente: [1, 0], occidente: [-1, 0] };
  const altoDe = {};
  for (const [k, [dx, dz]] of Object.entries(bordes)) {
    const hs = [];
    for (let i = 0; i <= 10; i++) {
      const f = 0.5 - 0.025 * i;   // de 2 cm del borde (casi) a medio camino del centro
      for (const g of [-0.4, -0.2, 0, 0.2, 0.4]) hs.push(await p.evaluate(([a, b]) => window.suelo(a, b), [dx ? dx * (f * W - 0.02 * (i === 0)) : g * W, dz ? dz * (f * H - 0.02 * (i === 0)) : g * H]));
    }
    altoDe[k] = Math.max(0.05, Math.max(...hs) + 0.02);
  }
  const borde = Object.keys(bordes).reduce((a, k) => (altoDe[k] < altoDe[a] - 0.01 ? k : a), 'sur');
  const [bx, bz] = bordes[borde];
  // Oblicua: mira a la torre más alta desde 25 cm, con la cámara del lado del centro de la maqueta (así lo que
  // queda detrás de la torre es ciudad y no el zócalo ni el papel). Si la torre está a menos de 15 cm de un
  // borde, el punto mirado se corre hacia adentro hasta 15 cm (en Fontibón la torre está junto al borde y la
  // toma salía casi toda zócalo).
  const dentro = (v, L) => Math.max(-L / 2 + 0.15, Math.min(L / 2 - 0.15, v));
  const t = [W > 0.3 ? dentro(t1[0], W) : 0, t1[1], H > 0.3 ? dentro(t1[2], H) : 0];
  const sx = t[0] > 0 ? -1 : t[0] < 0 ? 1 : -1, sz = t[2] > 0 ? -1 : t[2] < 0 ? 1 : 1;
  const ob = [t[0] + sx * 0.13, t[1] + 0.12, t[2] + sz * 0.17], d = Math.hypot(ob[0] - t[0], ob[1] - t[1], ob[2] - t[2]);
  const cc = (() => { const P = leerGlb(path.join(modelos, `${z.id}.glb`)).mallas.muros.P; let x = 0, zz = 0; const n = P.length / 3;
    for (let i = 0; i < P.length; i += 3) { x += P[i]; zz += P[i + 2]; } return [W > 0.3 ? dentro(x / n, W) : 0, H > 0.3 ? dentro(zz / n, H) : 0]; })();
  const vistas = {
    // (cenital sobre el centro de las construcciones, el promedio de los vértices de los muros, y no sobre el de
    // la caja: en San Cristóbal el centro de la caja cae en los cerros y la toma salía casi sin construcciones)
    cenital: [{ m: [cc[0], 0.30, cc[1]] }, { m: [cc[0], 0, cc[1]] }],
    oblicua: [{ m: [t[0] + (ob[0] - t[0]) * 0.25 / d, t[1] + (ob[1] - t[1]) * 0.25 / d, t[2] + (ob[2] - t[2]) * 0.25 / d] }, { m: t }],
    // (2 cm afuera del borde elegido, mirando al centro y un poco hacia abajo)
    rasante: [{ m: [bx * (W / 2 + 0.02), altoDe[borde], bz * (H / 2 + 0.02)] }, { m: [0, Math.max(0.005, altoDe[borde] - 0.045), 0] }],
  };
  for (const [nombre, [cam, obj]] of Object.entries(vistas)) {
    const r = await p.evaluate(([g, c, o]) => window.ver(g, c, o, Date.parse('2026-12-21T16:30:00-05:00')), [glb, cam, obj]);
    gpu = r.renderer;
    res(r.llenos > 0.6 && r.desviacion > 10 && r.claros > 0.005, `${z.id}, ${nombre}: la maqueta se dibuja y las construcciones se ven`,
      `${(r.llenos * 100).toFixed(0)} % dibujado, ${(r.claros * 100).toFixed(1)} % de muros y techos claros`);
    if (capturasPiloto) await p.screenshot({ path: path.join(capturasPiloto, `piloto2-${z.id}-${nombre}.png`) });
    if (capturasTanda) await p.screenshot({ path: path.join(capturasTanda, `tanda-${tanda}-${z.id}-${nombre}.png`) });
  }
  for (const x of EXTRA.filter((x) => x.id === z.id)) {
    await p.evaluate(([g, c, o]) => window.ver(g, c, o, Date.parse('2026-12-21T16:30:00-05:00')), [glb, x.c, x.m]);
    if (capturasTanda) await p.screenshot({ path: path.join(capturasTanda, `tanda-${tanda}-${z.id}-${x.nombre}.png`) });
  }
}
res(errores.length === 0, 'render de cerca: cero errores de consola', errores.slice(0, 3).join(' | '));
console.log(`GPU: ${gpu}`);
await nav.close(); srv.close();
console.log(`AR en la mesa (render de cerca): ${pasan} pasan, ${fallan} fallan`);
process.exit(fallan ? 1 : 0);
