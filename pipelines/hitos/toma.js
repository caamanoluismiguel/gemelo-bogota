'use strict';
// node toma.js <tomas.json> <carpeta de fotos> [ids...]   (con el sitio servido en SITIO, por defecto http://localhost:8797/)
// Resuelve cada toma escrita como foto y la deja como cámara exacta en <carpeta>/<id>.fija.json:
//   { "<id>": { "hora": "16:30", "nota": "por qué", "ancha": T, "alta": T } }
//   T = { giro: hacia dónde mira la cámara (0 norte, 90 oriente), inclinacion: 0 a 85 (85 casi a ras),
//         llena: parte del alto o del ancho libre que ocupa el hito, x, y: dónde cae su centro en la parte libre (0 a 1; y crece hacia abajo) }
// «ancha» es 1200x800 con el panel a la izquierda; «alta» es el teléfono, 390x844 con la ficha abajo.
const fs = require('fs'), path = require('path');
const R = Math.PI / 180, T = 40075016.686, RAIZ = path.join(__dirname, '..', '..');
const LIBRE = { ancha: [1200, 800, { x0: 382, x1: 1140, y0: 90, y1: 680 }], alta: [390, 844, { x0: 0, x1: 390, y0: 56, y1: 600 }] };
// h: {lon, lat, alto, contorno, suelo}; piso: metros sobre el mar del centro del mapa.
function resolver(h, W, H, L, v, piso) {
  const b = v.giro * R, t = v.inclinacion * R, F = H / 2 / Math.tan(36.87 * R / 2), dz = h.suelo - piso;
  const mpp = (z) => T * Math.cos(h.lat * R) / 512 / 2 ** z, q = [];
  for (const [e, n] of h.contorno) for (const z of [0, h.alto]) q.push([e * Math.sin(b) + n * Math.cos(b), e * Math.cos(b) - n * Math.sin(b), z + dz]);
  const lw = L.x1 - L.x0, lh = L.y1 - L.y0, cx = L.x0 + lw * (v.x ?? 0.5) - W / 2, cy = H / 2 - (L.y0 + lh * (v.y ?? 0.5)), min = F * mpp(19.8 - Math.log2(H / 800));
  let D = Math.max(min, 3 * h.alto, 2 * Math.max(...h.contorno.map((c) => Math.hypot(...c)))), a = 0, d = 0;
  for (let i = 0; i < 400; i++) {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const [f, r, z] of q) {
      const u = f - a, k = F / Math.max(5, D + u * Math.sin(t) - z * Math.cos(t)), x = (r - d) * k, y = (u * Math.cos(t) + z * Math.sin(t)) * k;
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    const s = Math.max((x1 - x0) / lw, (y1 - y0) / lh) / (v.llena ?? 0.6), m = Math.hypot(d, a);
    D = Math.max(min, D * Math.min(1.3, Math.max(0.77, s)) ** 0.3);
    d += ((x0 + x1) / 2 - cx) * D / F * 0.3;
    a += Math.max(-0.1 * D, Math.min(0.1 * D, ((y0 + y1) / 2 - cy) * D / F / Math.max(0.12, Math.cos(t)) * 0.12));
    if (!isFinite(a + d) || m > 5000) throw new Error('no converge: baja la inclinación o cambia y');
  }
  const e = a * Math.sin(b) + d * Math.cos(b), n = a * Math.cos(b) - d * Math.sin(b);
  // El zoom se guarda para una pantalla de 800 de alto; entrada.js lo corrige con el alto real.
  return { centro: [+(h.lon + e / 111319.49 / Math.cos(h.lat * R)).toFixed(6), +(h.lat + n / 111319.49).toFixed(6)], zoom: +(Math.log2(T * Math.cos(h.lat * R) / 512 / (D / F)) - Math.log2(H / 800)).toFixed(3), pitch: v.inclinacion, bearing: v.giro };
}
module.exports = { resolver, LIBRE };
if (require.main !== module) return;
(async () => {
  const [ent, sal, ...ids] = process.argv.slice(2), tomas = JSON.parse(fs.readFileSync(ent, 'utf8')), sitio = process.env.SITIO || 'http://localhost:8797/';
  const cual = ids.length ? ids : Object.keys(tomas), cat = new Map(JSON.parse(fs.readFileSync(path.join(RAIZ, 'site/hitos/catalogo.json'))).hitos.map((h) => [h.id, h])), suelos = JSON.parse(fs.readFileSync(path.join(__dirname, 'suelos.json')));
  const { chromium } = require(process.env.PLAYWRIGHT || 'playwright'); fs.mkdirSync(sal, { recursive: true });
  const nav = await chromium.launch({ headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
  const fijas = {};
  for (const forma of ['ancha', 'alta']) {
    const [W, H, L] = LIBRE[forma], pend = cual.filter((i) => tomas[i][forma]); if (!pend.length) continue;
    const c = await nav.newContext({ viewport: { width: W, height: H }, reducedMotion: 'reduce', serviceWorkers: 'block', ...(forma === 'alta' ? { isMobile: true, hasTouch: true } : {}) }), p = await c.newPage();
    p.on('pageerror', (e) => console.log('ERR', String(e).slice(0, 200)));
    await p.goto(sitio + '?hito=san-ignacio', { waitUntil: 'load' });
    await p.waitForFunction(() => window.Bogotwin && Bogotwin.hitosLista && Bogotwin.solBarra && Bogotwin.hitosCapa && Bogotwin.hitosCapa() && Bogotwin.mapaApi.mapa.getTerrain(), null, { timeout: 30000 });
    for (const id of pend) try {
      const k = cat.get(id), h = { lon: k.lon, lat: k.lat, alto: k.alto, contorno: k.contorno, suelo: suelos[id] }, [hh, mm] = (tomas[id].hora || '16:30').split(':').map(Number), hora = hh * 60 + mm;
      await p.evaluate((i) => Bogotwin.hitosLista.ir(i, { sinVuelo: true, quieto: true }), id);
      let suelo = h.suelo, v, dif = 99;
      for (let n = 0; n < 6 && dif > 0.6; n++) {
        v = { ...resolver(h, W, H, L, tomas[id][forma], suelo), suelo };
        await p.evaluate(({ v, hora }) => Bogotwin.camara.foto({ hora, tope: 20.6, ancha: v, alta: v }, { sinVuelo: true }), { v, hora });
        await p.waitForTimeout(n ? 350 : 900);
        await p.waitForFunction(() => Bogotwin.mapaApi.mapa.areTilesLoaded(), null, { timeout: 6000 }).catch(() => {});
        const s = await p.evaluate((q) => Bogotwin.mapaApi.mapa.queryTerrainElevation(q), v.centro);
        if (s == null) break;
        dif = Math.abs(s - suelo); suelo = +(suelo + (s - suelo) * (n < 3 ? 1 : 0.5)).toFixed(1);
      }
      v.suelo = suelo;
      await p.evaluate(({ v, hora }) => Bogotwin.camara.foto({ hora, tope: 20.6, ancha: v, alta: v }, { sinVuelo: true }), { v, hora });
      await p.waitForFunction((i) => Bogotwin.hitosCapa().estadoDe(i) === 'listo' && Bogotwin.mapaApi.mapa.areTilesLoaded(), id, { timeout: 8000 }).catch(() => console.log('lento', id));
      await p.waitForTimeout(900);
      await p.screenshot({ path: path.join(sal, `${id}-${forma}.jpg`), type: 'jpeg', quality: 82 });
      (fijas[id] = fijas[id] || { hora, tope: 20.6 })[forma] = v;
      console.log(id, forma, 'zoom', v.zoom, 'suelo', v.suelo, dif > 3 ? 'OJO: el terreno del centro no cuadra, cambia y o la inclinación' : '');
    } catch (e) { console.log('FALLA', id, forma, String(e).slice(0, 160)); }
    await c.close();
  }
  await nav.close();
  for (const i in fijas) fs.writeFileSync(path.join(sal, i + '.fija.json'), JSON.stringify(fijas[i]));
})();
