'use strict';
// «Bogotwin en tu mesa» (panel/ar/SINTESIS.md §5, pruebas 1 a 7 y 9). Lee los modelos que deja
// pipelines/ar-mesa/generar.mjs en pipelines/ar-mesa/salida/ (no van a git). Si no están, las pruebas
// de los modelos se saltan y lo dicen; las de textos, zonas y código corren siempre.
// La 8 (service worker) está en sw.prueba.js; la 10 (usdchecker) en ar-mesa-usd.sh; de la 11 a la 17,
// en ar-mesa-xr.mjs (navegador).
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { execFileSync } = require('child_process');
const { revisar, cierre } = require('./util');
const sol = require('../site/sol.js');
const horizonte = require('../site/horizonte.js');

const RAIZ = path.join(__dirname, '..');
const AR = path.join(RAIZ, 'pipelines', 'ar-mesa');
const SALIDA = path.join(AR, 'salida');
const leer = (p) => fs.readFileSync(path.join(RAIZ, p), 'utf8');
const ZONAS = JSON.parse(leer('pipelines/ar-mesa/zonas.json'));
const ANCLA = JSON.parse(leer('mapa-base/teselas-publicadas.json'));
const RAD = Math.PI / 180;

const { leerGlb, cajaDe, entradasZip } = require('./ar-mesa-glb.js');

// ── 9. Textos (corre siempre) ─────────────────────────────────────────────
// Voseo: formas con tilde final (tenés, mirá, poné) y enclíticos sin tilde (ponela, tocala); \b de JS no sirve con letras con tilde.
const VOSEO = /(?<!\p{L})(tenés|sabés|podés|querés|mirá|tocá|abrí|movés|girás|poné|hacé|vení|elegí|escaneá|andá|dejás|ponela|tocala|girala|movela|mirala|dejala|vos)(?!\p{L})/iu;
const textoDe = (html) => html.replace(/<script[\s\S]*?<\/script>/g, ' ').replace(/<style[\s\S]*?<\/style>/g, ' ').replace(/<[^>]+>/g, ' ');
const cadenasJs = (js) => [...js.matchAll(/(['`])((?:(?!\1)[^\\\n]|\\.)*?)\1/g)].map((m) => m[2]).filter((t) => /[a-záéíóúñ]{3,}\s[a-záéíóúñ]{2,}/i.test(t));
const htmlAr = leer('site/ar/index.html'), jsAr = leer('site/ar/ar.js'), escenaJs = leer('site/ar/escena.js'), zonasJs = leer('site/ar/zonas.js');
const visibles = [textoDe(htmlAr), ...cadenasJs(jsAr), ...[...ZONAS.zonas, ...ZONAS.localidades].flatMap((z) => [z.titulo, z.bajada, z.nombre, z.lista].filter(Boolean)), ...ZONAS.momentos.map((m) => m.texto)];
revisar('9. textos de site/ar/: cero rayas (— ni –)', visibles.every((t) => !/[—–]/.test(t)) && !/[—–]/.test(htmlAr));
const conVoseo = visibles.filter((t) => VOSEO.test(t));
revisar('9. textos de site/ar/: cero voseo', conVoseo.length === 0, conVoseo.slice(0, 3).join(' | '));
const puntoDecimal = visibles.filter((t) => /\b\d+\.\d+\s?(cm|mm|m|km|%)\b/.test(t));
revisar('9. textos de site/ar/: coma decimal', puntoDecimal.length === 0, puntoDecimal.slice(0, 3).join(' | '));
revisar('9. las frases clave de la síntesis están tal cual', ['Abrir la cámara', 'Verla sin cámara', 'El teléfono te va a pedir la cámara. La imagen se queda en tu teléfono: esta página no la guarda ni la envía.',
  'Mueve el teléfono despacio sobre la mesa.', '¿Cabe? Toca para ponerla aquí.', 'Gira la maqueta hasta que la flecha N mire al norte.', 'Usar la brújula', 'La giro yo',
  'Arrastra con un dedo para moverla. Con dos dedos la giras.', 'Correr el día', 'En el iPhone la sombra no cambia una vez abierta. Elige el momento y luego ábrela.',
  'Quick Look pone su propia luz y una sombra suave debajo. La sombra de los edificios es la del sol a esa hora, ya pintada en la maqueta.',
  'Escanéalo con tu teléfono para ponerla en tu mesa.', 'Verla aquí', 'Desde aquí no se puede abrir la cámara. Abre esta página en Chrome o en Safari.',
  'Cada piso se dibuja de 3 m. Es una aproximación, no una medida.', 'cielo despejado supuesto'].every((f) => htmlAr.includes(f) || jsAr.includes(f)));
// LM, 7 dic 2026: las maquetas largas van en dos mitades (Usaquén y Suba), así que ninguna manda a ponerla en el piso.
revisar('9. ninguna maqueta manda a ponerla en el piso (decisión de LM del 7 dic 2026)', ![htmlAr, jsAr, ...visibles].some((t) => /en el piso/.test(t)));
const avisoVisor = (leer('site/index.html').match(/<p class="nota">(Proyecto independiente\.[^<]+)<\/p>/) || [])[1];
revisar('9. el aviso de independencia es el mismo del visor, sin cambios', !!avisoVisor && htmlAr.includes(avisoVisor));
revisar('9. créditos CC BY de Catastro e IDECA en la página', /Catastro Bogotá \(UAECD\)/.test(htmlAr) && /IDECA, SDP y UAECD/.test(htmlAr) && /CC BY 4\.0/.test(htmlAr));
revisar('9. aviso y exención de Copernicus DEM GLO-30 en la página (la sombra de los cerros los usa)', /produced using Copernicus WorldDEM-30/.test(htmlAr) && /do not incur any liability/.test(htmlAr));

// ── Zonas de la página = zonas.json (una sola fuente) ─────────────────────
{
  const m = /export const ZONAS = (\[[\s\S]*?\]);\nexport const MOMENTOS = (\[[\s\S]*?\]);/.exec(zonasJs);
  const zj = m && JSON.parse(m[1]), mj = m && JSON.parse(m[2]);
  const todas = [...ZONAS.zonas, ...ZONAS.localidades];
  revisar('zonas.js de la página sale de zonas.json (ids, títulos, escalas, momentos; zonas y localidades)', !!zj && zj.length === todas.length
    && zj.every((z, i) => z.id === todas[i].id && z.titulo === todas[i].titulo && z.escala === todas[i].escala && z.bajada === todas[i].bajada)
    && JSON.stringify(mj) === JSON.stringify(ZONAS.momentos));
  revisar('zonas.js: cada zona dice de dónde bajar sus modelos (URL base configurable en zonas.json)', !!zj && zj.every((z) => z.modelos === (z.tipo === 'localidad' ? ZONAS.modelos_base_localidades : ZONAS.modelos_base)));
  // (desde la tanda 6 Chapinero tiene maqueta propia: ?zona=chapinero abre la localidad, porque ar.js prefiere el
  // id al alias viejo de la Calle 72; la Calle 72 de cerca es ?zona=calle72; SINTESIS-LOCALIDADES §1.9)
  revisar('?zona=chapinero abre la localidad de Chapinero y la Calle 72 de cerca se llama calle72', !!zj && zj.some((z) => z.id === 'calle72' && z.tipo === 'cerca')
    && zj.some((z) => z.id === 'chapinero' && z.tipo === 'localidad'));
}

// ── CSP de ar/: sin unpkg, sin wasm; el hash cubre el importmap ───────────
{
  const csp = (htmlAr.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/) || [])[1] || '';
  const im = (htmlAr.match(/<script type="importmap">([\s\S]*?)<\/script>/) || [])[1];
  const h = im && require('crypto').createHash('sha256').update(im).digest('base64');
  revisar('CSP de ar/: sin unpkg ni wasm-unsafe-eval ni unsafe-inline', csp && !/unpkg|wasm-unsafe-eval|unsafe-inline|unsafe-eval/.test(csp), csp);
  revisar('CSP de ar/: el hash del importmap casa', !!h && csp.includes(`'sha256-${h}'`));
  revisar('three va copiado en site/ar/vendor (0.187.0, sin modificar)', fs.existsSync(path.join(RAIZ, 'site/ar/vendor/three/three.core.js'))
    && /REVISION = '187'/.test(leer('site/ar/vendor/three/three.core.js')) && !/meshopt|draco|basis/i.test(fs.readdirSync(path.join(RAIZ, 'site/ar/vendor/three/addons'), { recursive: true }).join()));
  // presupuesto de la página sin el modelo (gzip)
  const archivos = ['site/ar/index.html', 'site/ar/ar.css', 'site/ar/ar.js', 'site/ar/escena.js', 'site/ar/zonas.js', 'site/sol.js', 'site/horizonte.js',
    'site/ar/vendor/three/three.module.js', 'site/ar/vendor/three/three.core.js', 'site/ar/vendor/three/addons/loaders/GLTFLoader.js',
    'site/ar/vendor/three/addons/utils/BufferGeometryUtils.js', 'site/ar/vendor/three/addons/utils/SkeletonUtils.js', 'site/ar/vendor/three/addons/controls/OrbitControls.js'];
  const gz = archivos.reduce((a, f) => a + zlib.gzipSync(fs.readFileSync(path.join(RAIZ, f)), { level: 9 }).length, 0);
  revisar('página ar/ sin el modelo ≤ 500 KB con gzip', gz <= 500 * 1024, `${(gz / 1024).toFixed(0)} KB con gzip, ${archivos.length} archivos`);
}

// ── 6 (código): el generador no abre nada de OSM ni de TransMilenio ───────
{
  const gen = leer('pipelines/ar-mesa/generar.mjs') + leer('pipelines/ar-mesa/sombras.mjs') + leer('pipelines/ar-mesa/textura.py');
  revisar('6. el generador no nombra archivos de OSM ni de TransMilenio', !/osm-bogota|osm-3d|partes-osm|osm[\w-]*\.(pmtiles|pbf|geojson|json)|transmilenio[\w-]*\.(pmtiles|json|geojson|zip|txt)|gtfs/i.test(gen));
}

// ── Modelos ───────────────────────────────────────────────────────────────
const PROC = fs.existsSync(path.join(AR, 'procedencia.json')) ? JSON.parse(fs.readFileSync(path.join(AR, 'procedencia.json'), 'utf8')) : null;
const faltan = ZONAS.zonas.filter((z) => !fs.existsSync(path.join(SALIDA, `${z.id}.glb`)));
if (faltan.length || !PROC) {
  console.log(`SALTA  pruebas de los modelos: faltan ${faltan.map((z) => z.id).join(', ') || 'procedencia.json'} (node pipelines/ar-mesa/generar.mjs los genera; no van a git)`);
} else {
  revisar('5. el PMTiles de Catastro usado es el publicado (sha256 de teselas-publicadas.json)', PROC.entradas.catastro.sha256 === ANCLA.archivos['catastro-pisos-bogota.pmtiles'].sha256
    && PROC.entradas.horizonte.sha256 === ANCLA.archivos['horizonte-bogota.hzn.gz'].sha256 && PROC.entradas.ortoCerros.sha256 === ANCLA.archivos['orto-cerros-bogota.pmtiles'].sha256);
  revisar('6. procedencia: la fuente del rótulo es OFL y está nombrada', /Open Font License/.test(PROC.entradas.fuente.nota) && /^[0-9a-f]{64}$/.test(PROC.entradas.fuente.sha256));
  for (const z of ZONAS.zonas) {
    const pz = PROC.zonas.find((x) => x.zona === z.id);
    const g = leerGlb(path.join(SALIDA, `${z.id}.glb`));
    const t = g.mallas.terreno, s = 1 / z.escala;
    const ct = cajaDe(t.P);
    // 1. escala
    const ancho = ct.mx[0] - ct.mn[0], fondo = ct.mx[2] - ct.mn[2];
    revisar(`1. ${z.id}: la base mide ${(z.base_cm[0] / 100).toFixed(3)} × ${(z.base_cm[1] / 100).toFixed(3)} m ± 1 mm`,
      Math.abs(ancho - z.base_cm[0] / 100) <= 0.001 && Math.abs(fondo - z.base_cm[1] / 100) <= 0.001, `${ancho.toFixed(4)} × ${fondo.toFixed(4)} m`);
    // 2. alturas: tres al azar de la muestra
    const muestra = g.escena.edificios_muestra.slice().sort(() => Math.random() - 0.5).slice(0, 3);
    const errs = muestra.map((e) => {
      const tri = (m, d, n) => { const out = []; const M = g.mallas[m]; for (let q = 3 * d; q < 3 * (d + n); q++) out.push(M.I[q]); return out.map((i) => M.P[3 * i + 1]); };
      const techoY = Math.max(...tri(e.techo.malla, e.techo.tri_desde, e.techo.tri_n));
      const sueloY = Math.min(...tri('muros', e.muro.tri_desde, e.muro.tri_n)) + g.escena.falda_m * s;
      // Techo a pisos × 3 m sobre el suelo del centro de la huella, y al menos un piso sobre su punto más
      // alto (regla de ladera, panel/ar/ARREGLO.md). Las alturas del suelo van en metros sobre el más bajo.
      const esperado = Math.max(e.suelo_centro_sobre_min_m + e.pisos * 3, e.suelo_max_sobre_min_m + 3) * s;
      return { id: e.id, pisos: e.pisos, regla: e.regla, err: Math.abs(techoY - sueloY - esperado) * 1000 };
    });
    revisar(`2. ${z.id}: tres construcciones al azar miden pisos × 3 m / ${z.escala} ± 0,1 mm (sobre el suelo del centro, o un piso sobre el más alto en ladera)`, errs.every((e) => e.err <= 0.1), errs.map((e) => `${e.pisos} pisos (${e.regla}): ${e.err.toFixed(3)} mm`).join(', '));
    // Geometría (ARREGLO.md): lo que dejó cuñas y astillas en el Centro con z15.
    {
      const G = require('../pipelines/ar-mesa/geometria.mjs');
      const rv = pz.construcciones.revision, n = rv.huellas;
      revisar(`G. ${z.id}: Catastro z16 (cada construcción, no las huellas unidas y simplificadas de z15)`, pz.zoom_catastro === 16, `z${pz.zoom_catastro}`);
      revisar(`G. ${z.id}: cero huellas inválidas (autointersección, menos de 3 puntos o sin área)`, rv.huellas_invalidas === 0, `${rv.huellas_invalidas} de ${n}`);
      revisar(`G. ${z.id}: huellas de 3 puntos ≤ 5 % (en z15 eran el 63 %)`, rv.huellas_triangulares / n <= 0.05, `${(100 * rv.huellas_triangulares / n).toFixed(1)} %`);
      revisar(`G. ${z.id}: huellas con una esquina de menos de 30° ≤ 10 % (en z15, el 35 %; las torres de Catastro traen balcones en punta)`, rv.huellas_con_esquina_menor_30 / n <= 0.10, `${(100 * rv.huellas_con_esquina_menor_30 / n).toFixed(1)} %`);
      revisar(`G. ${z.id}: ningún techo a menos de un piso del terreno (nada medio enterrado en la ladera)`, rv.techo_a_menos_de_un_piso_del_terreno === 0 && rv.holgura_min_m >= 3 - 1e-6, `holgura mínima ${rv.holgura_min_m} m`);
      // Independiente del generador: los triángulos del GLB tal como llegan al teléfono.
      const mu = G.revisarTriangulos(g.mallas.muros.P, g.mallas.muros.I, { verticales: true, tolVertical: 0.02 });
      revisar(`G. ${z.id}: ningún triángulo de muro inclinado en el GLB (|ny| ≤ 0,02)`, mu.noVerticales === 0 && mu.area0 === 0, `${mu.noVerticales} inclinados, ${mu.area0} sin área de ${mu.n}`);
      const te = Object.entries(g.mallas).filter(([k]) => k.startsWith('techo')).map(([, m]) => G.revisarTriangulos(m.P, m.I, { horizontales: true, tolVertical: 0.02, razon: 0.01, ladoMin: 0.002 }))
        .reduce((a, r) => ({ n: a.n + r.n, area0: a.area0 + r.area0, astillas: a.astillas + r.astillas, noH: a.noH + r.noHorizontales }), { n: 0, area0: 0, astillas: 0, noH: 0 });
      revisar(`G. ${z.id}: techos planos, sin triángulos sin área y astillas ≤ 3 % (alto < 1 % del lado mayor, lado > 2 mm)`, te.noH === 0 && te.area0 === 0 && te.astillas / te.n <= 0.03,
        `${te.noH} no planos, ${te.area0} sin área, ${te.astillas} astillas de ${te.n} (${(100 * te.astillas / te.n).toFixed(1)} %)`);
    }
    if (z.hitos.includes('colpatria')) {
      const h = g.escena.hitos.find((x) => x.id === 'colpatria'), M = g.mallas['hito-colpatria'];
      const alto = cajaDe(M.P).mx[1] - h.origenY, esperado = 196 / z.escala;
      revisar(`2. ${z.id}: la Colpatria mide 196 m / ${z.escala} ± 1 mm`, Math.abs(alto - esperado) <= 0.001, `${(alto * 1000).toFixed(2)} mm (esperado ${(esperado * 1000).toFixed(2)})`);
    }
    // 3. centrado, escalas, norte
    const todo = { mn: [Infinity, Infinity, Infinity], mx: [-Infinity, -Infinity, -Infinity] };
    for (const m of Object.values(g.mallas)) { const c = cajaDe(m.P); for (let k = 0; k < 3; k++) { todo.mn[k] = Math.min(todo.mn[k], c.mn[k]); todo.mx[k] = Math.max(todo.mx[k], c.mx[k]); } }
    const cx = (todo.mn[0] + todo.mx[0]) / 2, cz = (todo.mn[2] + todo.mx[2]) / 2;
    revisar(`3. ${z.id}: centrado en su caja real (< 1 mm), lo más bajo en y = 0, sin escalas negativas, norte en -Z`,
      Math.abs(cx) < 0.001 && Math.abs(cz) < 0.001 && Math.abs(todo.mn[1]) < 1e-5 && Object.values(g.mallas).every((m) => m.escala.every((v) => v > 0)) && g.escena.norte === '-Z',
      `centro (${(cx * 1000).toFixed(3)}, ${(cz * 1000).toFixed(3)}) mm, y mín ${todo.mn[1].toExponential(1)}`);
    // 4. sombra: azimut del vector de sombra contra el sol de horizonte.solNoaa (otra fórmula, otro código)
    const pzU = pz.usdz;
    const errAz = ['1221-0700', '1221-1200', '1221-1630'].map((id) => {
      const u = pzU.find((x) => x.momento === id), m = ZONAS.momentos.find((x) => x.id === id);
      const [y, mo, d] = m.fecha.split('-').map(Number), [hh, mm] = m.hora.split(':').map(Number);
      const doy = Math.round((Date.UTC(y, mo - 1, d) - Date.UTC(y, 0, 0)) / 864e5);
      const ref = horizonte.solNoaa(z.centro[1], z.centro[0], doy, hh + mm / 60);
      const azSombra = (Math.atan2(u.vector_sombra[0], u.vector_sombra[1]) / RAD + 360) % 360;
      let dif = Math.abs(((azSombra - (ref.azimut + 180)) % 360 + 540) % 360 - 180);
      return { id, dif };
    });
    revisar(`4. ${z.id}: la sombra cae al lado contrario del sol de la NOAA (camino aparte) ± 2° a las 7:00, 12:00 y 16:30`, errAz.every((e) => e.dif <= 2), errAz.map((e) => `${e.id}: ${e.dif.toFixed(2)}°`).join(', '));
    // 4. máscara de cerros nodo a nodo contra horizonte.js
    const hzn = horizonte.leer(zlib.gunzipSync(fs.readFileSync(path.join(AR, 'entrada', 'horizonte-bogota.hzn.gz'))));
    let peor = 0, nodos = 0;
    for (const id of ['1221-0700', '0621-0700', '1221-1630']) {
      const sj = JSON.parse(fs.readFileSync(path.join(AR, 'trabajo', z.id, `sombras-${id}.json`), 'utf8')).cerros;
      const m = ZONAS.momentos.find((x) => x.id === id), p = sol.posicion(new Date(`${m.fecha}T${m.hora}:00-05:00`), z.centro[1], z.centro[0]);
      const k = 6378137 * RAD, c = Math.cos(z.centro[1] * RAD), [Wm, Hm] = z.tamano_m;
      for (let j = 0; j < sj.ny; j += 3) for (let i = 0; i < sj.nx; i += 3) {
        const x = -Wm / 2 + (Wm * i) / (sj.nx - 1), n = Hm / 2 - (Hm * j) / (sj.ny - 1);
        const q = horizonte.consultar(hzn, z.centro[0] + x / (k * c), z.centro[1] + n / k);
        const esp = q ? horizonte.sombraEn(horizonte.enAzimut(q.az, q.hz, p.azimut), p.alturaGeometrica) : 0;
        peor = Math.max(peor, Math.abs(esp - sj.valores[j * sj.nx + i])); nodos++;
      }
    }
    revisar(`4. ${z.id}: la sombra de cerros horneada coincide nodo a nodo con horizonte.js`, peor < 1e-9, `${nodos} nodos, diferencia máxima ${peor}`);
    if (z.id === 'centro') {
      const man = pzU.find((u) => u.momento === z.momento_manana);
      revisar(`4. centro: a las ${ZONAS.momentos.find((m) => m.id === z.momento_manana).hora} del 21 dic una parte de la base queda a la sombra de los cerros (y no toda)`,
        man.textura.fraccion_sombra_cerros > 0.05 && man.textura.fraccion_sombra_cerros < 0.95, `${(man.textura.fraccion_sombra_cerros * 100).toFixed(1)} % de la base`);
      // la sombra horneada oscurece el piso al lado de la sombra de la Colpatria a las 4:30 p. m.
      const h = g.escena.hitos.find((x) => x.id === 'colpatria');
      const u = pzU.find((x) => x.momento === '1221-1630'), v = u.vector_sombra;
      const hit = PROC.zonas.find((x) => x.zona === 'centro').hitos.find((x) => x.id === 'colpatria');
      // Detrás: 60, 90 y 120 m en la dirección de la sombra. Del lado del sol: los tres primeros puntos (30 a 400 m) que la
      // máscara horneada deja al sol; al lado de la Colpatria hay otras torres y su sombra también cae ahí.
      const script = `
from PIL import Image, ImageDraw
import sys, json
a=Image.open(sys.argv[1]).convert('L'); b=Image.open(sys.argv[2]).convert('L'); sj=json.load(open(sys.argv[3]))
W,H=${z.tamano_m[0]},${z.tamano_m[1]}; px=a.width/W; alto=round(a.width*H/W)
m=Image.new('L',(a.width,alto),0); d=ImageDraw.Draw(m)
for p in sj['poligonos']:
  if len(p)>=6: d.polygon(list(zip(p[0::2],p[1::2])),fill=255)
def ij(x,n): return int((x+W/2)*px), int((H/2-n)*px)
def lum(im,x,n):
  i,j=ij(x,n); return sum(im.getpixel((i+di,j+dj)) for di in (-1,0,1) for dj in (-1,0,1))/9
def alSol(x,n):
  i,j=ij(x,n); return 0<=i<a.width and 0<=j<alto and all(m.getpixel((i+di,j+dj))==0 for di in (-2,0,2) for dj in (-2,0,2))
x0,n0=${hit.x},${hit.n}; ve,vn=${v[0]},${v[1]}
s=[lum(a,x0+ve*t,n0+vn*t)/max(1,lum(b,x0+ve*t,n0+vn*t)) for t in (60,90,120)]
ts=[t for t in range(30,401,10) if alSol(x0-ve*t,n0-vn*t)][:3]
c=[lum(a,x0-ve*t,n0-vn*t)/max(1,lum(b,x0-ve*t,n0-vn*t)) for t in ts] or [0]
print(sum(s)/3, sum(c)/len(c), ','.join(map(str,ts)))`;
      const salida = execFileSync('python3', ['-c', script, path.join(AR, 'trabajo', 'centro', 'atlas-1221-1630.jpg'), path.join(AR, 'trabajo', 'centro', 'atlas-vivo.jpg'), path.join(AR, 'trabajo', 'centro', 'sombras-1221-1630.json')], { encoding: 'utf8' }).trim().split(' ');
      const [enSombra, alSol] = salida.slice(0, 2).map(Number);
      revisar('4. centro: a las 4:30 p. m. el piso detrás de la Colpatria (hacia donde cae su sombra) sale oscurecido y el del lado del sol no', enSombra < 0.8 && alSol > 0.9, `relación con la foto sin sombra: ${enSombra.toFixed(2)} detrás, ${alSol.toFixed(2)} del lado del sol a ${salida[2]} m`);
    }
    // 5. hitos
    if (z.hitos.length) {
      revisar(`5. ${z.id}: las cajas de Catastro de los ${z.hitos.length} hitos no están en la malla`, pz.construcciones.cajas_de_hitos_en_el_modelo.length === 0 && pz.construcciones.cajas_de_hitos_quitadas > 0
        && z.hitos.every((id) => g.mallas['hito-' + id]), `${pz.construcciones.cajas_de_hitos_quitadas} cajas quitadas por id`);
    }
    revisar(`5. ${z.id}: el lector del visor (mvt.js) y el lector con ids ven los mismos objetos`, pz.construcciones.objetos === pz.construcciones.objetos_mvt_js, `${pz.construcciones.objetos}`);
    // 6. licencias
    const fuentes = Object.entries(g.mallas).map(([n, m]) => [n, m.extras.nodo?.fuente || m.extras.malla?.fuente]);
    revisar(`6. ${z.id}: cada malla dice su fuente`, fuentes.every(([, f]) => typeof f === 'string' && f.length > 3), fuentes.filter(([, f]) => !f).map(([n]) => n).join());
    const cuenta = {}; for (const [, f] of fuentes) cuenta[f] = (cuenta[f] || 0) + 1;
    revisar(`6. ${z.id}: cero mallas de OSM y de TransMilenio`, fuentes.every(([, f]) => !/osm|openstreetmap|odbl|transmilenio|by-sa/i.test(f)), JSON.stringify(cuenta));
    const cr = g.json.asset.copyright || '';
    revisar(`6. ${z.id}: asset.copyright nombra a Catastro Bogotá (UAECD), IDECA, SDP y CC BY 4.0`, ['Catastro Bogotá (UAECD)', 'IDECA', 'SDP', 'CC BY 4.0'].every((x) => cr.includes(x)), cr);
    revisar(`6. ${z.id}: asset.copyright lleva el aviso de Copernicus (relieve de la sombra de los cerros)`, cr.includes('produced using Copernicus WorldDEM-30'), cr);
    if (z.id === 'bogota') {
      // (el relieve fuera del Distrito es Copernicus DEM GLO-30, y la sombra en vivo solo es fiel en los cerros: VERIFICACION-3 §7)
      revisar('6. bogota: asset.copyright pone el aviso de Copernicus también para el relieve fuera del Distrito', cr.includes('Relieve fuera del Distrito y sombra de los cerros: produced using Copernicus'), cr);
      const rv = g.json.asset.extras?.rotulo || '';
      revisar('6. bogota: el rótulo del GLB dice que la sombra en vivo solo es fiel en los cerros', rv.includes('sol en vivo, la sombra solo es fiel en los cerros'), rv);
    }
    const atlas = JSON.parse(fs.readFileSync(path.join(AR, 'trabajo', z.id, 'atlas.json'), 'utf8'));
    revisar(`6. ${z.id}: el rótulo de procedencia.json es el que se dibujó`, pzU.every((u) => u.rotulo === atlas[`atlas-${u.momento}.jpg`].rotulo_dibujado.join(' · '))
      && pz.rotulo_vivo === atlas['atlas-vivo.jpg'].rotulo_dibujado.join(' · ') && pzU.every((u) => /Catastro Bogotá \(UAECD\)/.test(u.rotulo) && /independiente/.test(u.rotulo)));
    // 7. pesos y topes
    const T = { ...ZONAS.topes, ...(z.usdz_bytes ? { usdz_bytes: z.usdz_bytes } : {}) };   // (el Centro lleva 39 hitos)
    const mb = (b) => String(b / 1e6).replace('.', ',');
    revisar(`7. ${z.id}: GLB ≤ ${mb(T.glb_bytes)} MB`, g.bytes <= T.glb_bytes, `${(g.bytes / 1e6).toFixed(2)} MB`);
    const tri = Object.values(g.mallas).reduce((a, m) => a + m.I.length / 3, 0);
    revisar(`7. ${z.id}: triángulos ≤ ${T.triangulos.toLocaleString('es-CO')}`, tri <= T.triangulos, `${tri}`);
    revisar(`7. ${z.id}: GLB cuantizado sin decodificador (KHR_mesh_quantization, sin meshopt ni draco)`, (g.json.extensionsRequired || []).includes('KHR_mesh_quantization')
      && !(g.json.extensionsUsed || []).some((e) => /meshopt|draco/i.test(e)));
    let usdOk = true, maxU = 0, texOk = true;
    for (const m of ZONAS.momentos) {
      const f = path.join(SALIDA, `${z.id}-${m.id}.usdz`);
      if (!fs.existsSync(f)) { usdOk = false; continue; }
      const b = fs.readFileSync(f); maxU = Math.max(maxU, b.length);
      const e = entradasZip(b), tex = e.find((x) => /\.jpe?g$/.test(x.nombre));
      if (b.length > T.usdz_bytes || !e.length || !/\.usdc$/.test(e[0].nombre) || e.some((x) => x.metodo !== 0)) usdOk = false;
      // JPEG y lado mayor ≤ 2048 (marcador SOF0/SOF2)
      if (!tex || tex.datos[0] !== 0xff || tex.datos[1] !== 0xd8) { texOk = false; continue; }
      let q = 2, lado = 0;
      while (q < tex.datos.length) { if (tex.datos[q] !== 0xff) break; const mk = tex.datos[q + 1], L = tex.datos.readUInt16BE(q + 2); if (mk === 0xc0 || mk === 0xc2) { lado = Math.max(tex.datos.readUInt16BE(q + 5), tex.datos.readUInt16BE(q + 7)); break; } q += 2 + L; }
      if (!(lado > 0 && lado <= T.textura_lado)) texOk = false;
    }
    revisar(`7. ${z.id}: seis USDZ ≤ ${mb(T.usdz_bytes)} MB, binarios (usdc primero) y sin comprimir dentro del zip`, usdOk, `máx ${(maxU / 1e6).toFixed(2)} MB`);
    revisar(`7. ${z.id}: la textura dentro del USDZ es JPEG de 2048 px o menos de lado`, texOk);
    const img = g.imagenes[0];
    revisar(`7. ${z.id}: la textura del GLB es JPEG`, img && img.mimeType === 'image/jpeg');
  }
}
// publicadas.json: archivos = lo que pages.yml baja del release (Centro, Calle 72, Bogotá entera);
// en_bogotwin_mesa = las localidades, que viven en el Pages de bogotwin-mesa (pages.yml no las lee).
{
  const pub = JSON.parse(fs.readFileSync(path.join(AR, 'publicadas.json'), 'utf8'));
  const crypto = require('crypto');
  const deZonas = ZONAS.zonas.flatMap((z) => [`${z.id}.glb`, ...ZONAS.momentos.map((m) => `${z.id}-${m.id}.usdz`)]).sort();
  // (las de localidades_en_espera con lista_para_subir ya pasan la puerta: sus modelos van anotados en
  // en_bogotwin_mesa antes de subirlos, y entran a la página después, con qr.mjs)
  const paraMesa = [...ZONAS.localidades, ...(ZONAS.localidades_en_espera || []).filter((z) => z.lista_para_subir)];
  // (las piezas del rompecabezas también viven en bogotwin-mesa: un GLB y un USDZ de su único momento)
  const rc = ZONAS.rompecabezas;
  const dePiezas = rc ? rc.piezas.flatMap((pz) => [`${pz.id}.glb`, `${pz.id}-${rc.momento}.usdz`]) : [];
  const deLocalidades = [...paraMesa.flatMap((z) => [`${z.id}.glb`, ...ZONAS.momentos_localidades.map((m) => `${z.id}-${m}.usdz`)]), ...dePiezas].sort();
  const enMesa = pub.en_bogotwin_mesa || {};
  // (siguiente: el release que se prepara cuando cambian Centro, Calle 72 o Bogotá entera; pages.yml sigue con
  // release y archivos, que nombran el release que existe)
  const sig = pub.siguiente;
  if (sig) revisar(`publicadas.json: el release siguiente (${sig.release}) nombra los mismos ${deZonas.length} modelos, con bytes, sha256 y licencia, y no es el vivo`,
    sig.release !== pub.release && /^ar-mesa-\d{4}-\d{2}-\d{2}[a-z]?$/.test(sig.release) && JSON.stringify(Object.keys(sig.archivos).sort()) === JSON.stringify(deZonas)
    && Object.values(sig.archivos).every((a) => a.bytes > 0 && /^[0-9a-f]{64}$/.test(a.sha256) && /CC BY 4\.0/.test(a.licencia)));
  const todos = { ...(sig ? sig.archivos : pub.archivos), ...enMesa };
  const esperados = [...deZonas, ...deLocalidades].sort();
  const bien = (a) => a.bytes > 0 && /^[0-9a-f]{64}$/.test(a.sha256) && /CC BY 4\.0/.test(a.licencia);
  revisar(`publicadas.json: archivos (el release) nombra los ${deZonas.length} modelos de las zonas, cada uno con bytes, sha256 y licencia CC BY 4.0`, JSON.stringify(Object.keys(pub.archivos).sort()) === JSON.stringify(deZonas)
    && Object.values(pub.archivos).every(bien) && typeof pub.publicado === 'boolean');
  revisar(`publicadas.json: en_bogotwin_mesa nombra los ${deLocalidades.length} modelos de las localidades y del rompecabezas, con bytes, sha256 y licencia`, JSON.stringify(Object.keys(enMesa).sort()) === JSON.stringify(deLocalidades) && Object.values(enMesa).every(bien));
  revisar('las piezas del rompecabezas se piden a bogotwin-mesa (mismo origen)', !rc || rc.modelos_base === '/bogotwin-mesa/modelos/');
  revisar('las localidades se piden a bogotwin-mesa (mismo origen) y no al sitio', deLocalidades.length === 0 || ZONAS.modelos_base_localidades === '/bogotwin-mesa/modelos/');
  revisar('publicadas.json: release ar-mesa-2026-12-08', pub.release === 'ar-mesa-2026-12-08');
  revisar('publicadas.json: la prueba de variantes no va al release ni a bogotwin-mesa', !Object.keys(todos).some((f) => /variantes/.test(f)));
  if (!faltan.length && paraMesa.every((z) => fs.existsSync(path.join(SALIDA, `${z.id}.glb`)))) {
    const distintos = esperados.filter((f) => { const b = fs.readFileSync(path.join(SALIDA, f)); return !todos[f] || b.length !== todos[f].bytes || crypto.createHash('sha256').update(b).digest('hex') !== todos[f].sha256; });
    revisar(`publicadas.json tiene las huellas de los modelos de salida/${sig ? ` (zonas: las del release siguiente, ${sig.release})` : ''}`, distintos.length === 0, distintos.join(', ') || 'iguales');
  }
}
cierre('AR en la mesa (modelos, textos, CSP)');
