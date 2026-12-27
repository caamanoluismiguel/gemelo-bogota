'use strict';
// Un hito suelto en la mesa (site/ar/hito.js y usdz.js): el USDZ que se arma en el iPhone, sin navegador.
// Lo que se ve y el flujo de Android van en ar-mesa-xr.mjs. node pruebas/ar-hito.prueba.js
const fs = require('fs'), path = require('path');
const RAIZ = path.join(__dirname, '..');
const leer = (f) => fs.readFileSync(path.join(RAIZ, f), 'utf8');
let pasan = 0, fallan = 0;
const revisar = (t, ok, d) => { console.log(`${ok ? 'PASA ' : 'FALLA'}  ${t}${d ? `  (${d})` : ''}`); ok ? pasan++ : fallan++; };

(async () => {
  const U = await import('data:text/javascript;base64,' + fs.readFileSync(path.join(RAIZ, 'site/ar/usdz.js')).toString('base64'));

  // Zip: cada archivo empieza en un múltiplo de 64, sin comprimir, y su suma cuadra
  const zlib = require('zlib'), a = new TextEncoder().encode('#usda 1.0\n'), b = new Uint8Array(1000).map((_, i) => i * 7);
  for (const nombre of ['hito.usda', 'hito_0.png', 'x'.repeat(33)]) {
    const z = U.empacar([[nombre, a], ['hito_0.png', b]]), v = new DataView(z.buffer);
    let p = 0, bien = true;
    for (const d of [a, b]) {
      const ini = p + 30 + v.getUint16(p + 26, true) + v.getUint16(p + 28, true);
      bien = bien && v.getUint32(p, true) === 0x04034b50 && ini % 64 === 0 && v.getUint16(p + 8, true) === 0 && v.getUint32(p + 14, true) === zlib.crc32(d) && Buffer.compare(Buffer.from(z.subarray(ini, ini + d.length)), Buffer.from(d)) === 0;
      p = ini + d.length;
    }
    revisar(`el zip va alineado a 64 bytes, sin comprimir y con su suma (${nombre.length} letras)`, bien && v.getUint32(p, true) === 0x02014b50);
  }

  // Atlas: en las esquinas y en el centro de cada triángulo se lee el color que toca, y dos vecinos no se pisan
  for (const nt of [1, 2, 7, 3000, 37267]) {
    const idx = Uint32Array.from({ length: nt * 3 }, (_, i) => i), col = Float32Array.from({ length: nt * 9 }, (_, i) => ((i * 7919) % 256) / 255);
    const { lado, pixeles, st } = U.atlas(idx, col);
    const lee = (s, t) => { const x = Math.floor(s * lado), y = Math.floor((1 - t) * lado); return pixeles.subarray(4 * (y * lado + x), 4 * (y * lado + x) + 3); };
    let peor = 0, dentro = true;
    for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) {
      const s = st[6 * t + 2 * k], u = st[6 * t + 2 * k + 1], c = lee(s, u);
      if (!(s > 0 && s < 1 && u > 0 && u < 1)) dentro = false;
      for (let i = 0; i < 3; i++) peor = Math.max(peor, Math.abs(c[i] - 255 * col[9 * t + 3 * k + i]));
    }
    revisar(`atlas de ${nt} triángulos: cada esquina con su color y todo dentro de la imagen`, peor <= 1 && dentro && lado <= 2048, `${lado} px, error ${peor.toFixed(1)} de 255`);
  }

  const t = U.usda([{ nombre: 'base', pos: [0, 0, 0, 1, 0, 0, 0, 0, -1], nor: [0, 1, 0, 0, 1, 0, 0, 1, 0], idx: [0, 1, 2], color: [1, 1, 1] }], { fuente: 'di "ce"\ny más' });
  revisar('el USDA va en metros, con Y arriba, apoyado en un plano, sin subdivisión y con los créditos escapados',
    t.startsWith('#usda 1.0') && /metersPerUnit = 1/.test(t) && /upAxis = "Y"/.test(t) && /planeAnchoring:alignment = "horizontal"/.test(t) && /subdivisionScheme = "none"/.test(t) && t.includes('fuente = "di \\"ce\\" y más"') && !/doubleSided/.test(t));

  // Los datos: todos los hitos tienen lo que pide la mesa, y los de la plaza su frente
  const cat = JSON.parse(leer('site/hitos/catalogo.json')).hitos, vis = JSON.parse(leer('site/hitos/visitas.json')).zonas.flatMap((z) => z.hitos), H = leer('site/ar/hito.js');
  const van = cat.filter((h) => h.id !== 'plaza-bolivar');
  revisar('cada hito tiene modelo, contorno, alto, fuente y licencia', van.every((h) => fs.existsSync(path.join(RAIZ, 'site', h.cerca ? h.cerca.glb : h.glb)) && h.contorno?.length > 2 && h.alto > 0 && h.fuente && h.licencia?.nombre && h.licencia?.url), String(van.length));
  const frente = H.match(/DE_FRENTE = \{(.*)\};/)[1];
  revisar('el que no tiene toma en el visor tiene su frente aquí', van.every((h) => { const v = vis.find((x) => x.id === h.id); return v ? v.toma || v.vista : frente.includes(h.id); }));
  revisar('la ficha del visor lleva a la mesa', /'ar\/\?hito=' \+ h\.id/.test(leer('site/hitos-lista.js')));
  revisar('hito.js solo se pide para un hito o para la lista', !/^import .*hito\.js/m.test(leer('site/ar/ar.js')));
  revisar('el QR se arma con la copia propia', fs.existsSync(path.join(RAIZ, 'site/ar/vendor/qrcode/qrcode.mjs')) && /qrcode-generator 2\.0\.4/.test(leer('site/ar/vendor/VERSIONES.txt')));
  console.log(`Un hito en la mesa: ${pasan} pasan, ${fallan} fallan`);
  process.exitCode = fallan ? 1 : 0;
})();
