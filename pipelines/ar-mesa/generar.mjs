// Generador de las maquetas de «Bogotwin en tu mesa» (panel/ar/SINTESIS.md, decisión del crítico).
//
// Uso:  node pipelines/ar-mesa/generar.mjs [zona ...]     (sin zona: todas las de zonas.json)
//
// Por zona escribe en pipelines/ar-mesa/salida/ (no va a git):
//   <zona>.glb               Android y Mac: geometría cuantizada (KHR_mesh_quantization, sin
//                            decodificador), textura sin sombra; el sol lo pone three en vivo
//   <zona>-<momento>.usdz    iPhone: USDC binario con la sombra de ese momento horneada
// y copia todo a site/ar/modelos/ (tampoco va a git) para probar en local. Al final reescribe
// pipelines/ar-mesa/procedencia.json con fuentes, versiones, cifras y sha256.
//
// De dónde sale cada capa:
//   construcciones  catastro-pisos-bogota.pmtiles PUBLICADO (release teselas-2026-11-25), con su
//                   sha256 comprobado contra mapa-base/teselas-publicadas.json antes de usar los ids
//                   de las cajas que tapan los hitos. Alto = pisos × 3 m (supuesto, como el visor).
//   terreno         MDT 2025 a 10 m (exportes locales) o el mosaico de 30 m; sin exagerar.
//   foto del piso   ortoimagen IDECA 2025: cerros z16 debajo, urbana z17 o z18 encima.
//   hitos           site/hitos/*.glb (Bogotwin, con la huella de Catastro).
//   sol y cerros    site/sol.js, site/horizonte.js (horizonte-bogota.hzn.gz publicado).
// Nada de OSM ni de TransMilenio: no se abre ningún archivo de esas fuentes (la prueba lo revisa).
//
// Proyección: metros locales desde el centro de la zona (x este, n norte). Ejes three y glTF:
// Y arriba, -Z norte, +X este. El modelo va ya a escala de mesa (metros de la maqueta).
import { aligerar } from './hitos.mjs';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';
import { momento as sombraMomento, rejillaCerros } from './sombras.mjs';
import { limpiarAnillo, revisarAnillo, anilloInvalido, revisarTriangulos, simplificarAnillo, clavePunto, anguloMinimo, dedupe, medianeras, enAnillo } from './geometria.mjs';
import { generalizar, procedenciaCorte, versionDuckdb, limiteDe, LIMITES, CORTE } from './generalizar.mjs';
import { leerCsv, wktAnillos } from './regularizar.mjs';
import { piezasDe } from './rompecabezas.mjs';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const RAIZ = path.join(AQUI, '..', '..');
const require = createRequire(import.meta.url);
const sol = require('../../site/sol.js');
const horizonte = require('../../site/horizonte.js');
const hitosPuro = require('../../site/hitos.js');
const mvt = require('../../site/mvt.js');
const { objetosConId } = require('../hitos/catastro-ids.js');
const { abrir: abrirPmtiles } = require('../../pruebas/pmtiles-leer.js');
// Lector de PMTiles instrumentado (SINTESIS-LOCALIDADES.md §5.1 n.º 5): cuenta cada tesela pedida del
// archivo de construcciones. Las localidades no deben pedir ninguna.
const PETICIONES = { construcciones: 0 };
const abrir = (ruta) => {
  const pm = abrirPmtiles(ruta);
  if (!/catastro/.test(path.basename(ruta))) return pm;
  return { ...pm, tesela: (...a) => { PETICIONES.construcciones++; return pm.tesela(...a); }, cerrar: () => pm.cerrar() };
};
const { ShapeUtils, Vector2 } = await import('three');
const { Document, NodeIO } = await import('@gltf-transform/core');
const { KHRMeshQuantization, EXTTextureWebP } = await import('@gltf-transform/extensions');
const { quantize, prune, dedup, weld } = await import('@gltf-transform/functions');
const { MeshoptSimplifier } = await import('meshoptimizer');
await MeshoptSimplifier.ready;

const ZONAS = JSON.parse(fs.readFileSync(path.join(AQUI, 'zonas.json'), 'utf8'));
const ANCLA = JSON.parse(fs.readFileSync(path.join(RAIZ, 'mapa-base', 'teselas-publicadas.json'), 'utf8'));
const CATALOGO = JSON.parse(fs.readFileSync(path.join(RAIZ, 'site', 'hitos', 'catalogo.json'), 'utf8'));
const SALIDA_MAPA = process.env.BOGOTWIN_SALIDA || path.join(process.env.HOME, 'projects', 'gemelo-bogota', 'mapa-base', 'salida');
const ENTRADA = path.join(AQUI, 'entrada');
const TRABAJO = path.join(AQUI, 'trabajo');
const SALIDA = path.join(AQUI, 'salida');
const SITIO_MODELOS = path.join(RAIZ, 'site', 'ar', 'modelos');
const R = 6378137, RAD = Math.PI / 180;
const PISO_M = 3;           // mapa.js: alto = 3 m por piso (supuesto)
const FALDA_M = 6;          // los muros bajan 6 m bajo el punto más bajo de la huella (como hitos.js)
const PASO_CERROS_VIVO = 100, PASO_CERROS_HORNEADO = 25;
const COLORES = {
  muro: '#d9d1c3', 'techo-gris': '#9a958f', hito: '#efe7d8', papel: '#efe9de',
  // localidades: las torres de afuera de la localidad, en gris neutro (SINTESIS-LOCALIDADES.md §1.1)
  afuera: '#a4a4a4',
  // site/comun.js TECHO_COLOR: color mediano de techo medido en la foto 2025 (campo «techo» de z12 a z15)
  techo: ['#494549', '#5c5658', '#6f6a6b', '#858082', '#a19b9e', '#bebabd', '#6d4c4d', '#916a67', '#914954', '#466191', '#6e7f9b'],
};
const CREDITOS = 'Construcciones: Catastro Bogotá (UAECD), Datos Abiertos Bogotá. Foto y terreno: IDECA, SDP y UAECD (ortoimagen y MDT 2025). Licencia CC BY 4.0. Sombra de los cerros: horizonte de Bogotwin con el MDT 2025 y, fuera del Distrito, Copernicus DEM GLO-30: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30. El programa Copernicus no respalda Bogotwin. Hitos: Bogotwin con la huella de Catastro, CC BY 4.0. Alturas a 3 m por piso, una aproximación. Bogotwin es un gemelo digital abierto e independiente: no es de la Alcaldía de Bogotá ni de sus entidades.';
const COPYRIGHT = 'Catastro Bogotá (UAECD); IDECA, SDP y UAECD. CC BY 4.0. Modelo: Bogotwin (independiente), CC BY 4.0. Sombra de los cerros: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved';
// La rejilla de horizonte mezcla el MDT 2025 (CC BY 4.0) con Copernicus DEM GLO-30 fuera del Distrito
// (mapa-base/terreno/PROCEDENCIA.md, «Licencia de los productos»): la sombra horneada y el campo de
// cerros que va en el GLB llevan también el aviso y la exención de Copernicus.
// Bogotá entera usa además Copernicus DEM GLO-30 en el relieve fuera del Distrito (el mosaico de 30 m): su
// copyright lo dice para el relieve y no solo para la sombra (VERIFICACION-3 §7).
const COPYRIGHT_RELIEVE = COPYRIGHT.replace('Sombra de los cerros: produced', 'Relieve fuera del Distrito y sombra de los cerros: produced');
const LICENCIA = 'CC BY 4.0 (Catastro, IDECA, SDP y UAECD; modelo Bogotwin) y, en la sombra de los cerros, la licencia de Copernicus DEM GLO-30';

const sha = (b) => crypto.createHash('sha256').update(b).digest('hex');
const shaArchivo = (p) => {
  // por partes: el mosaico urbano pesa 400 MB y no tiene que entrar entero en memoria
  const h = crypto.createHash('sha256'), fd = fs.openSync(p, 'r'), b = Buffer.alloc(1 << 22);
  let n; while ((n = fs.readSync(fd, b, 0, b.length, null)) > 0) h.update(b.subarray(0, n));
  fs.closeSync(fd); return h.digest('hex');
};
const hexLineal = (h) => [1, 3, 5].map((i) => { const c = parseInt(h.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
const hexSrgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
const oscurecer = (h, k) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * (1 - k)).toString(16).padStart(2, '0')).join('');

// ── Entradas comprobadas ──────────────────────────────────────────────────
function entradaPublicada(nombre) {
  const p = path.join(ENTRADA, nombre);
  const esp = ANCLA.archivos[nombre];
  if (!fs.existsSync(p)) throw new Error(`Falta ${p}. Bájalo del release ${ANCLA.release}: gh release download ${ANCLA.release} -R ${ANCLA.repo} -p ${nombre} -D ${ENTRADA}`);
  const h = shaArchivo(p);
  if (h !== esp.sha256 || fs.statSync(p).size !== esp.bytes) throw new Error(`${nombre}: la huella no casa con mapa-base/teselas-publicadas.json (${h}); no se usan sus ids.`);
  return { ruta: p, sha256: h, bytes: esp.bytes, release: ANCLA.release, licencia: esp.licencia };
}
function entradaLocal(p, nota) {
  if (!fs.existsSync(p)) throw new Error(`Falta ${p}`);
  return { ruta: p, sha256: shaArchivo(p), bytes: fs.statSync(p).size, nota };
}

// ── Zona: proyección y caja ───────────────────────────────────────────────
function prepararZona(z) {
  const [lon0, lat0] = z.centro, cosl = Math.cos(lat0 * RAD), k = R * RAD;
  const aM = (lon, lat) => [(lon - lon0) * k * cosl, (lat - lat0) * k];
  const deM = (x, n) => [lon0 + x / (k * cosl), lat0 + n / k];
  const [Wm, Hm] = z.tamano_m;
  const [W] = deM(-Wm / 2, 0), [E] = deM(Wm / 2, 0), [, S] = deM(0, -Hm / 2), [, N] = deM(0, Hm / 2);
  const s = 1 / z.escala;
  return { ...z, aM, deM, caja: [W, S, E, N], s, Wm, Hm, zocaloM: (z.zocalo_cm / 100) * z.escala };
}

// ── Teselas de Catastro → piezas en metros ────────────────────────────────
const teselaXY = (lon, lat, zz) => { const n = 2 ** zz; return [(lon + 180) / 360 * n, (1 - Math.log(Math.tan(lat * RAD) + 1 / Math.cos(lat * RAD)) / Math.PI) / 2 * n]; };
function recortar(anillo, x0, y0, x1, y1) {
  let p = anillo;
  const lados = [
    [(q) => q[0] >= x0, (a, b) => [x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])]],
    [(q) => q[0] <= x1, (a, b) => [x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])]],
    [(q) => q[1] >= y0, (a, b) => [a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0]],
    [(q) => q[1] <= y1, (a, b) => [a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1]],
  ];
  for (const [den, corte] of lados) {
    const out = [];
    for (let i = 0; i < p.length; i++) {
      const a = p[i], b = p[(i + 1) % p.length], da = den(a), db = den(b);
      if (da) out.push(a);
      if (da !== db) out.push(corte(a, b));
    }
    p = out;
    if (p.length < 3) return [];
  }
  return p;
}
const areaFirmada = (r) => { let s = 0; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; s += a[0] * b[1] - b[0] * a[1]; } return s / 2; };

// Las construcciones se recortan 1,5 m (reales) por dentro de la caja: así su corte no queda en el
// mismo plano que la cara del zócalo y no pelean por la profundidad.
const RETIRO_M = 1.5;
// Limpieza de huellas (ARREGLO.md): puntos a menos de 5 cm de la recta de sus vecinos y picos de menos de
// 3° se quitan; huellas y huecos de menos de 0,5 m² no entran.
const LIMPIEZA = { colinealM: 0.05, picoGrados: 3, areaMinM2: 0.5 };
function leerConstrucciones(zona, pm, zoom, ocultos) {
  const [W] = zona.deM(-zona.Wm / 2 + RETIRO_M, 0), [E] = zona.deM(zona.Wm / 2 - RETIRO_M, 0);
  const [, S] = zona.deM(0, -zona.Hm / 2 + RETIRO_M), [, N] = zona.deM(0, zona.Hm / 2 - RETIRO_M);
  const [fx0, fy0] = teselaXY(W, N, zoom), [fx1, fy1] = teselaXY(E, S, zoom);
  const piezas = [];
  const limpieza = { descartadas: 0, menores_que_minimo: 0, huecos: 0, invalidas: 0, bajo_pisos_min: 0 };
  let objetos = 0, quitados = 0, teselas = 0, conMvt = 0;
  for (let x = Math.floor(fx0); x <= Math.floor(fx1); x++) for (let y = Math.floor(fy0); y <= Math.floor(fy1); y++) {
    const b = pm.tesela(zoom, x, y);
    if (!b) continue;
    teselas++;
    const objs = objetosConId(b, 'construcciones');
    // Control cruzado con el lector del visor (site/mvt.js): mismo número de polígonos.
    conMvt += (mvt.leerCapa(new Uint8Array(b), 'construcciones', 3) || { objetos: [] }).objetos.length;
    const n = 2 ** zoom;
    for (const o of objs) {
      if (o.anillos.length === 0) continue;
      objetos++;
      if (ocultos.has(o.id)) { quitados++; continue; }
      // Bogotá entera: solo desde pisos_min (lo bajo mide décimas de milímetro y se ve en la foto)
      if (zona.pisos_min && Math.max(1, Number(o.props.pisos) || 1) < zona.pisos_min) { limpieza.bajo_pisos_min++; continue; }
      const ext = o.ext;
      const rx0 = Math.max(0, (fx0 - x) * ext), rx1 = Math.min(ext, (fx1 - x) * ext);
      const ry0 = Math.max(0, (fy0 - y) * ext), ry1 = Math.min(ext, (fy1 - y) * ext);
      if (rx1 <= rx0 || ry1 <= ry0) continue;
      const borde = { x0: rx0 > 0 ? null : 0, x1: rx1 < ext ? null : ext, y0: ry0 > 0 ? null : 0, y1: ry1 < ext ? null : ext };
      const aMet = ([u, v]) => {
        const lon = (x + u / ext) / n * 360 - 180;
        const lat = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + v / ext) / n))) / RAD;
        return zona.aM(lon, lat);
      };
      const polis = [];
      // m por unidad de tesela (para limpiar en unidades de tesela con umbrales en metros)
      const mU = 40075016.686 * Math.cos(zona.centro[1] * RAD) / n / ext;
      for (const an of o.anillos) {
        if (an.length < 3) continue;
        const ext0 = areaFirmada(an) > 0;
        // Huella limpia: sin puntos repetidos, sin colineales y sin picos de ida y vuelta (ARREGLO.md).
        const r = limpiarAnillo(recortar(limpiarAnillo(an, { colinealM: LIMPIEZA.colinealM / mU }), rx0, ry0, rx1, ry1), { colinealM: LIMPIEZA.colinealM / mU });
        if (r.length < 3) continue;
        // Bordes que van sobre el corte de la tesela (no de la caja): muros internos que no se ven.
        const enCorte = r.map((p, i) => {
          const q = r[(i + 1) % r.length];
          return (borde.x0 === 0 && p[0] === 0 && q[0] === 0) || (borde.x1 === ext && p[0] === ext && q[0] === ext)
            || (borde.y0 === 0 && p[1] === 0 && q[1] === 0) || (borde.y1 === ext && p[1] === ext && q[1] === ext);
        });
        const m = r.map(aMet);
        if (ext0) polis.push({ anillos: [m], corte: [enCorte] });
        else if (polis.length) { polis[polis.length - 1].anillos.push(m); polis[polis.length - 1].corte.push(enCorte); }
      }
      const pisos = Math.max(1, Number(o.props.pisos) || 1);
      const techo = Number.isInteger(o.props.techo) && o.props.techo >= 0 && o.props.techo < COLORES.techo.length ? 'techo-' + o.props.techo : 'techo-gris';
      for (const p of polis) {
        // En metros con el norte arriba el exterior queda en sentido del reloj: se lleva a antihorario
        // (y los huecos a horario) para que la normal de cada muro salga hacia afuera.
        p.anillos = p.anillos.map((r, i) => {
          const ccw = areaFirmada(r) > 0;
          if ((i === 0) !== ccw) { p.corte[i] = rotarCorte(p.corte[i]); return r.slice().reverse(); }
          return r;
        });
        if (Math.abs(areaFirmada(p.anillos[0])) < LIMPIEZA.areaMinM2) { limpieza.descartadas++; continue; }   // astillas del recorte
        // Lo que en la mesa mide menos de minimo_mm2 (ni se ve ni se puede tocar) no entra: ahorra muros.
        if (zona.minimo_mm2 && Math.abs(areaFirmada(p.anillos[0])) < zona.minimo_mm2 * 1e-6 * zona.escala ** 2) { limpieza.menores_que_minimo++; continue; }
        // huecos sin área o que no caben: fuera
        for (let i = p.anillos.length - 1; i > 0; i--) if (Math.abs(areaFirmada(p.anillos[i])) < LIMPIEZA.areaMinM2) { p.anillos.splice(i, 1); p.corte.splice(i, 1); limpieza.huecos++; }
        const malas = p.anillos.map((r) => revisarAnillo(r, { areaMin: 0 })).filter(anilloInvalido).length;
        if (malas) { limpieza.invalidas++; continue; }
        piezas.push({ id: o.id, pisos, alto: pisos * PISO_M, material: techo, anillos: p.anillos, corte: p.corte, tipo: 'catastro' });
      }
    }
  }
  return { piezas, objetos, quitados, teselas, conMvt, limpieza };
}
// Simplifica las huellas (Douglas-Peucker a tol metros) sin mover los vértices que comparten con otra
// huella ni los del corte de tesela, para que las medianeras sigan casando. Si un anillo simplificado
// sale inválido, se queda el original.
function simplificarHuellas(piezas, tol) {
  const usos = new Map();
  for (const [k, p] of piezas.entries()) for (const r of p.anillos) for (const q of r) { const c = clavePunto(q); const u = usos.get(c); if (!u) usos.set(c, k); else if (u !== k) usos.set(c, -1); }
  let antes = 0, despues = 0, revertidos = 0;
  for (const p of piezas) for (let ri = 0; ri < p.anillos.length; ri++) {
    const r = p.anillos[ri], c = p.corte[ri], n = r.length;
    antes += n;
    const fijo = r.map((q, i) => usos.get(clavePunto(q)) === -1 || c[i] || c[(i + n - 1) % n]);
    const idx = simplificarAnillo(r, fijo, tol);
    if (idx.length < n && idx.length >= 3) {
      const nr = idx.map((i) => r[i]);
      const nc = idx.map((i, q) => c[i] && idx[(q + 1) % idx.length] === (i + 1) % n);
      if (!anilloInvalido(revisarAnillo(nr, { areaMin: ri === 0 ? LIMPIEZA.areaMinM2 : 0 }))) { p.anillos[ri] = nr; p.corte[ri] = nc; despues += nr.length; continue; }
      revertidos++;
    }
    despues += n;
  }
  return { tolerancia_m: tol, vertices_antes: antes, vertices_despues: despues, anillos_revertidos: revertidos };
}
function techoDesdeZ15(zona, pm, piezas) {
  const lec = leerConstrucciones(zona, pm, 15, new Set());
  const conColor = lec.piezas.filter((q) => q.material !== 'techo-gris');
  const CEL = 50, celdas = new Map();
  for (const [k, q] of conColor.entries()) {
    let x0 = Infinity, n0 = Infinity, x1 = -Infinity, n1 = -Infinity;
    for (const [x, n] of q.anillos[0]) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); n0 = Math.min(n0, n); n1 = Math.max(n1, n); }
    for (let i = Math.floor(x0 / CEL); i <= Math.floor(x1 / CEL); i++) for (let j = Math.floor(n0 / CEL); j <= Math.floor(n1 / CEL); j++) {
      const c = i + ',' + j; if (!celdas.has(c)) celdas.set(c, []); celdas.get(c).push(k);
    }
  }
  let coloreadas = 0;
  for (const p of piezas) {
    let sx = 0, sn = 0; for (const [x, n] of p.anillos[0]) { sx += x; sn += n; }
    const cx = sx / p.anillos[0].length, cn = sn / p.anillos[0].length;
    const cand = celdas.get(Math.floor(cx / CEL) + ',' + Math.floor(cn / CEL)) || [];
    const q = cand.map((k) => conColor[k]).find((q) => enAnillo(q.anillos[0], cx, cn) && !q.anillos.slice(1).some((h) => enAnillo(h, cx, cn)));
    if (q) { p.material = q.material; coloreadas++; }
  }
  return { piezas: piezas.length, coloreadas, fraccion: +(coloreadas / Math.max(1, piezas.length)).toFixed(3) };
}
// Al invertir un anillo, el borde i (de p_i a p_i+1) pasa a ser el borde n-2-i.
function rotarCorte(c) { const n = c.length, o = new Array(n); for (let i = 0; i < n; i++) o[(n - 2 - i + n) % n] = c[i]; return o; }

// ── Terreno ───────────────────────────────────────────────────────────────
function python(paso, carpeta) {
  execFileSync(process.env.PYTHON || 'python3', [path.join(AQUI, 'textura.py'), paso, carpeta], { cwd: AQUI, stdio: ['ignore', 'inherit', 'inherit'] });
}
function prepararTerreno(zona, carpeta) {
  const paso = zona.terreno_paso_m;
  const nx = Math.round(zona.Wm / paso) + 1, ny = Math.round(zona.Hm / paso) + 1;
  const lons = [], lats = [];
  for (let i = 0; i < nx; i++) lons.push(zona.deM(-zona.Wm / 2 + (zona.Wm * i) / (nx - 1), 0)[0]);
  for (let j = 0; j < ny; j++) lats.push(zona.deM(0, zona.Hm / 2 - (zona.Hm * j) / (ny - 1))[1]);
  const mdt = path.join(SALIDA_MAPA, 'crudos', 'terreno', 'mdt2025');
  fs.writeFileSync(path.join(carpeta, 'terreno-trabajo.json'), JSON.stringify({
    lons, lats, mdt10: fs.readdirSync(mdt).filter((f) => f.endsWith('.tif')).map((f) => path.join(mdt, f)),
    mosaico: path.join(SALIDA_MAPA, 'terreno', 'mosaico.npy'), mosaico_json: path.join(SALIDA_MAPA, 'terreno', 'mosaico.json'),
    ...(zona.pieza ? { rellenar_huecos: true } : {}),
  }));
  python('terreno', carpeta);
  const info = JSON.parse(fs.readFileSync(path.join(carpeta, 'terreno.json'), 'utf8'));
  const b = fs.readFileSync(path.join(carpeta, 'terreno.bin'));
  const h = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
  const archivo = path.join(info.paso_fuente_m === 10 ? mdt : path.join(SALIDA_MAPA, 'terreno'), info.archivo);
  // Altura en (x, n) m: bilineal en la rejilla.
  const altura = (x, n) => {
    const cf = Math.min(Math.max(((x + zona.Wm / 2) / zona.Wm) * (nx - 1), 0), nx - 1);
    const ff = Math.min(Math.max(((zona.Hm / 2 - n) / zona.Hm) * (ny - 1), 0), ny - 1);
    const c0 = Math.min(Math.floor(cf), nx - 2), f0 = Math.min(Math.floor(ff), ny - 2), dc = cf - c0, df = ff - f0;
    const g = (i, j) => h[j * nx + i];
    return (g(c0, f0) * (1 - dc) + g(c0 + 1, f0) * dc) * (1 - df) + (g(c0, f0 + 1) * (1 - dc) + g(c0 + 1, f0 + 1) * dc) * df;
  };
  return { nx, ny, paso, h, info, altura, archivo: entradaLocal(archivo, info.fuente) };
}

// ── Geometría: acumuladores por material ──────────────────────────────────
function grupo() { return { pos: [], nor: [], uv: [], idx: [] }; }
function triangulo(g, a, b, c, nDeseada, uvs) {
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  const L = Math.hypot(nx, ny, nz);
  if (L < 1e-14) return 0;
  nx /= L; ny /= L; nz /= L;
  let pts = [a, b, c], uu = uvs;
  if (nDeseada && nx * nDeseada[0] + ny * nDeseada[1] + nz * nDeseada[2] < 0) { pts = [a, c, b]; uu = uvs && [uvs[0], uvs[2], uvs[1]]; nx = -nx; ny = -ny; nz = -nz; }
  const k = g.pos.length / 3;
  for (let i = 0; i < 3; i++) { g.pos.push(...pts[i]); g.nor.push(nx, ny, nz); if (uu) g.uv.push(...uu[i]); }
  g.idx.push(k, k + 1, k + 2);
  return 1;
}

// La construcción más alta de las de adentro (la que mide la prueba 11): más pisos y, a igual, el techo más alto.
const masAltaDe = (piezas) => piezas.filter((p) => !p.afuera).sort((a, b) => b.pisos - a.pisos || b.techoM - a.techoM)[0] || {};
// Alturas de una pieza sobre el terreno (suelo bajo la huella y techo).
function alturas(p, ter) {
  let suelo = Infinity, sueloMax = -Infinity, sx = 0, sn = 0, cnt = 0;
  // Suelo bajo la huella: vértices y puntos medios de cada borde (cada 10 m como mucho).
  const verSuelo = (x, n) => { const h = ter.altura(x, n); suelo = Math.min(suelo, h); sueloMax = Math.max(sueloMax, h); };
  for (const r of p.anillos) for (let i = 0; i < r.length; i++) {
    const a = r[i], b = r[(i + 1) % r.length], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 10));
    for (let q = 0; q < k; q++) verSuelo(a[0] + (b[0] - a[0]) * q / k, a[1] + (b[1] - a[1]) * q / k);
  }
  for (const [x, n] of p.anillos[0]) { sx += x; sn += n; cnt++; }
  p.centro = [sx / cnt, sn / cnt];
  const sueloCentro = ter.altura(p.centro[0], p.centro[1]);
  verSuelo(p.centro[0], p.centro[1]);
  p.suelo = suelo;
  // Ladera (ARREGLO.md): el techo va a pisos × 3 m sobre el suelo del centro de la huella, y nunca a menos
  // de un piso sobre el punto más alto del suelo. Así ninguna construcción queda medio enterrada en la
  // ladera (antes el techo iba a pisos × 3 m sobre el punto MÁS BAJO y, en la falda de los cerros, el
  // terreno lo cortaba en cuñas). Los muros siguen verticales y bajan FALDA_M bajo el punto más bajo.
  const techoM = Math.max(sueloCentro + p.alto, sueloMax + PISO_M);
  p.techoRegla = techoM === sueloCentro + p.alto ? 'centro' : 'ladera';
  p.sueloCentro = sueloCentro; p.sueloMax = sueloMax; p.techoM = techoM;
}
// Una pieza de Catastro levantada sobre el terreno (alturas() ya corrió). p.vecino[ri][i] es el techo (m)
// de la construcción pegada a ese borde, o null: la medianera solo se dibuja por encima del techo vecino.
function levantar(p, zona, ter, grupos, hbase) {
  const s = zona.s, suelo = p.suelo, techoM = p.techoM;
  const q = Math.max(zona.Wm, zona.Hm) * s / 65535;   // paso de la cuantización de posiciones (16 bits) en la mesa
  const yAbajo = (suelo - FALDA_M - hbase) * s, yArriba = (techoM - hbase) * s;
  const P = (x, n, y) => [x * s, y, -n * s];
  const muro = p.afuera ? grupos['muro-afuera'] : grupos.muro, techo = grupos[p.material];
  const m0 = muro.pos.length / 3, mt0 = muro.idx.length / 3, t0 = techo.pos.length / 3, tt0 = techo.idx.length / 3;
  for (let ri = 0; ri < p.anillos.length; ri++) {
    const r = p.anillos[ri];
    for (let i = 0; i < r.length; i++) {
      if (p.corte && p.corte[ri][i]) continue;
      const a = r[i], b = r[(i + 1) % r.length], dx = b[0] - a[0], dn = b[1] - a[1];
      // Lo que cuantizado a 16 bits (paso q en la mesa) queda sin área no se dibuja: ni se ve.
      if (Math.hypot(dx, dn) * s < 3 * q) continue;
      const nd = [dn, 0, dx];   // normal hacia afuera en ejes three (anillo antihorario en x-n)
      const v = p.vecino && !p.muroEntero && p.vecino[ri][i];
      let y0 = yAbajo;
      // menos de 30 cm de medianera a la vista: ni se ve, y cuantizada queda sin área
      if (v != null) { if (techoM <= v + 0.3 || (techoM - v) * s < 3 * q) continue; y0 = Math.max(yAbajo, (v - hbase) * s); }
      cuadro(muro, P(a[0], a[1], y0), P(b[0], b[1], y0), P(b[0], b[1], yArriba), P(a[0], a[1], yArriba), nd);
    }
  }
  // Techo: los vértices de la huella una sola vez (normal hacia arriba) y los triángulos de earcut.
  const tris = ShapeUtils.triangulateShape(p.anillos[0].map(([x, n]) => new Vector2(x, n)), p.anillos.slice(1).map((r) => r.map(([x, n]) => new Vector2(x, n))));
  const todos = [].concat(...p.anillos);
  for (const [x, n] of todos) { techo.pos.push(x * s, yArriba, -n * s); techo.nor.push(0, 1, 0); }
  for (const [i, j, k] of tris) {
    const A = todos[i], B = todos[j], C = todos[k];
    // en x-n, antihorario visto desde arriba = normal +Y en three
    const cr = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]);
    if (Math.abs(cr) < 0.02) continue;   // menos de 100 cm² reales: triángulo sin área (puntos casi alineados)
    // más angosto que 3 pasos de la cuantización en la mesa: cuantizado queda sin área
    const lmax = Math.max(Math.hypot(B[0] - A[0], B[1] - A[1]), Math.hypot(C[0] - A[0], C[1] - A[1]), Math.hypot(C[0] - B[0], C[1] - B[1]));
    if (Math.abs(cr) / lmax * s < 3 * q) continue;
    if (cr > 0) techo.idx.push(t0 + i, t0 + j, t0 + k); else techo.idx.push(t0 + i, t0 + k, t0 + j);
  }
  // Sin un solo triángulo de techo (pieza angostísima) la pieza no se dibuja: sería una caja abierta.
  if (techo.idx.length / 3 === tt0) {
    muro.pos.length = muro.nor.length = 3 * m0; muro.idx.length = 3 * mt0;
    techo.pos.length = techo.nor.length = 3 * t0;
    p.sinTecho = true; p.rango = null; return;
  }
  p.rango = { muro: { v: [m0, muro.pos.length / 3 - m0], t: [mt0, muro.idx.length / 3 - mt0] },
    techo: { v: [t0, techo.pos.length / 3 - t0], t: [tt0, techo.idx.length / 3 - tt0] } };
}
// Un cuadrilátero plano de 4 vértices y 2 triángulos (A B C, A C D), orientado hacia nDeseada.
function cuadro(g, A, B, C, D, nDeseada) {
  const ux = B[0] - A[0], uy = B[1] - A[1], uz = B[2] - A[2], vx = C[0] - A[0], vy = C[1] - A[1], vz = C[2] - A[2];
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
  const L = Math.hypot(nx, ny, nz);
  if (L < 1e-14) return;
  nx /= L; ny /= L; nz /= L;
  const k = g.pos.length / 3;
  const al = nx * nDeseada[0] + ny * nDeseada[1] + nz * nDeseada[2] < 0 ? -1 : 1;
  for (const q of [A, B, C, D]) { g.pos.push(...q); g.nor.push(al * nx, al * ny, al * nz); }
  if (al > 0) g.idx.push(k, k + 1, k + 2, k, k + 2, k + 3); else g.idx.push(k, k + 3, k + 2, k, k + 2, k + 1);
}

// Terreno simplificado + zócalo con la franja + fondo. UV en el atlas (origen arriba a la izquierda).
function terreno(zona, ter, hbase, atlas) {
  const s = zona.s, { nx, ny } = ter;
  const vPiso = atlas.altoPiso / atlas.altoTotal;
  const pos = new Float32Array(nx * ny * 3), uv = new Float32Array(nx * ny * 2);
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const k = j * nx + i, u = i / (nx - 1), v = j / (ny - 1);
    const x = -zona.Wm / 2 + zona.Wm * u, n = zona.Hm / 2 - zona.Hm * v;
    pos[3 * k] = x * s; pos[3 * k + 1] = (ter.h[k] - hbase) * s; pos[3 * k + 2] = -n * s;
    uv[2 * k] = u; uv[2 * k + 1] = v * vPiso;
  }
  const idx = [];
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, c = a + nx, d = c + 1; idx.push(a, c, b, b, c, d); }
  const extension = Math.max(zona.Wm, zona.Hm) * s;
  const [simp, err] = MeshoptSimplifier.simplify(new Uint32Array(idx), pos, 3, 0, (zona.terreno_error_mm / 1000) / extension, ['LockBorder']);
  // Normales suaves del terreno (con la malla simplificada) y vértices compactados.
  const usados = new Map(), g = grupo();
  const nor = new Float32Array(nx * ny * 3);
  for (let t = 0; t < simp.length; t += 3) {
    const [a, b, c] = [simp[t], simp[t + 1], simp[t + 2]];
    const ux = pos[3 * b] - pos[3 * a], uy = pos[3 * b + 1] - pos[3 * a + 1], uz = pos[3 * b + 2] - pos[3 * a + 2];
    const vx = pos[3 * c] - pos[3 * a], vy = pos[3 * c + 1] - pos[3 * a + 1], vz = pos[3 * c + 2] - pos[3 * a + 2];
    const n = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx];
    for (const q of [a, b, c]) for (let e = 0; e < 3; e++) nor[3 * q + e] += n[e];
  }
  let arriba = 0;
  for (let t = 0; t < simp.length; t += 3) {
    // a, c, b en la rejilla da normal hacia arriba (+Y); se revisa por si el simplificador la gira.
    const tri = [simp[t], simp[t + 1], simp[t + 2]];
    for (const q of tri) {
      if (!usados.has(q)) {
        usados.set(q, g.pos.length / 3);
        g.pos.push(pos[3 * q], pos[3 * q + 1], pos[3 * q + 2]);
        const L = Math.hypot(nor[3 * q], nor[3 * q + 1], nor[3 * q + 2]) || 1;
        g.nor.push(nor[3 * q] / L, nor[3 * q + 1] / L, nor[3 * q + 2] / L);
        g.uv.push(uv[2 * q], uv[2 * q + 1]);
      }
      g.idx.push(usados.get(q));
    }
    if (nor[3 * tri[0] + 1] > 0) arriba++;
  }
  const triTerreno = g.idx.length / 3;
  // Zócalo: muros de los cuatro lados hasta y = 0. La cara sur lleva la franja de papel en su parte
  // baja (de 0 al alto del zócalo); lo demás va en el papel liso del atlas.
  const zh = zona.zocalo_cm / 100;
  const papel = [atlas.papelU, atlas.papelV];
  const vF0 = atlas.altoPiso / atlas.altoTotal, vF1 = (atlas.altoPiso + atlas.altoFranja) / atlas.altoTotal;
  const nodo = (i, j) => { const k = j * nx + i; return [pos[3 * k], pos[3 * k + 1], pos[3 * k + 2]]; };
  const lado = (puntos, normal, conFranja) => {
    for (let q = 0; q + 1 < puntos.length; q++) {
      const a = puntos[q], b = puntos[q + 1];
      if (conFranja) {
        const ua = (a[0] / s / zona.Wm) + 0.5, ub = (b[0] / s / zona.Wm) + 0.5;
        const A0 = [a[0], 0, a[2]], B0 = [b[0], 0, b[2]], Az = [a[0], zh, a[2]], Bz = [b[0], zh, b[2]];
        triangulo(g, A0, B0, Bz, normal, [[ua, vF1], [ub, vF1], [ub, vF0]]);
        triangulo(g, A0, Bz, Az, normal, [[ua, vF1], [ub, vF0], [ua, vF0]]);
        if (a[1] > zh + 1e-7 || b[1] > zh + 1e-7) {
          triangulo(g, Az, Bz, [b[0], Math.max(b[1], zh), b[2]], normal, [papel, papel, papel]);
          triangulo(g, Az, [b[0], Math.max(b[1], zh), b[2]], [a[0], Math.max(a[1], zh), a[2]], normal, [papel, papel, papel]);
        }
      } else {
        const A0 = [a[0], 0, a[2]], B0 = [b[0], 0, b[2]];
        triangulo(g, A0, B0, b, normal, [papel, papel, papel]);
        triangulo(g, A0, b, a, normal, [papel, papel, papel]);
      }
    }
  };
  const fila = (j) => Array.from({ length: nx }, (_, i) => nodo(i, j));
  const col = (i) => Array.from({ length: ny }, (_, j) => nodo(i, j));
  lado(fila(ny - 1), [0, 0, 1], true);     // sur (+Z): la franja
  lado(fila(0), [0, 0, -1], false);        // norte
  lado(col(0), [-1, 0, 0], false);         // oeste
  lado(col(nx - 1), [1, 0, 0], false);     // este
  const hw = zona.Wm / 2 * s, hh = zona.Hm / 2 * s;
  triangulo(g, [-hw, 0, -hh], [hw, 0, -hh], [hw, 0, hh], [0, -1, 0], [papel, papel, papel]);
  triangulo(g, [-hw, 0, -hh], [hw, 0, hh], [-hw, 0, hh], [0, -1, 0], [papel, papel, papel]);
  return { g, triTerreno, errorSimplificacion: err * extension, arriba };
}

// ── Hitos ─────────────────────────────────────────────────────────────────
const HITOS_PROPIOS = JSON.parse(fs.readFileSync(path.join(AQUI, 'hitos', 'propios.json'), 'utf8'));
// Con hitos_error_mm (el Centro) los hitos van aligerados y con sus colores (hitos.mjs); sin él, enteros y crema.
function hitosDeZona(zona, ter, hbase, grupos) {
  const s = zona.s, out = [], conColor = zona.hitos_error_mm > 0;
  for (const id of zona.hitos) {
    const h = HITOS_PROPIOS[id] || CATALOGO.hitos.find((x) => x.id === id);
    if (!h) throw new Error('hito sin ficha: ' + id);
    if (/openstreetmap|odbl/i.test(h.fuente + h.licencia.nombre)) throw new Error(`${id}: usa OpenStreetMap y las maquetas no lo llevan`);
    const archivo = path.join(RAIZ, HITOS_PROPIOS[id] ? '' : 'site', h.glb);
    const crudo = fs.readFileSync(archivo), buf = crudo[0] === 0x1f && crudo[1] === 0x8b ? zlib.gunzipSync(crudo) : crudo;
    const glb = hitosPuro.leerGlb(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
    const [cx, cn] = zona.aM(h.lon, h.lat);
    let suelo = ter.altura(cx, cn);
    for (const [e, n] of h.contorno) suelo = Math.min(suelo, ter.altura(cx + e, cn + n));
    const g = grupo();
    const y0 = (suelo - hbase) * s;
    let caras = null, altoCuerpo = h.alto;
    if (conColor) {
      const a = aligerar(glb.partes, Math.min(zona.hitos_error_mm / 1000 / s, h.alto / 20), h.color);
      g.colores = a.color; caras = [];
      let areaT = 0, sumaT = 0;
      for (let t = 0; t < a.idx.length / 3; t++) {
        const v = [0, 1, 2].map((k) => { const q = 3 * a.idx[3 * t + k]; return [a.pos[q], a.pos[q + 1], a.pos[q + 2]]; });
        const [ux, uy, uz] = v[1].map((c, k) => c - v[0][k]), [wx, wy, wz] = v[2].map((c, k) => c - v[0][k]);
        const n = [uy * wz - uz * wy, uz * wx - ux * wz, ux * wy - uy * wx], l = Math.hypot(...n) || 1;
        for (const [x, y, z] of v) { g.idx.push(g.pos.length / 3); g.pos.push((cx + x) * s, y0 + y * s, (-cn + z) * s); g.nor.push(n[0] / l, n[1] / l, n[2] / l); }
        caras.push(v.map(([x, y, z]) => [cx + x, cn - z, Math.max(0, y)]));
        if (n[1] / l > 0.3) { areaT += n[1]; sumaT += n[1] * Math.max(0, (v[0][1] + v[1][1] + v[2][1]) / 3); }
      }
      if (areaT) altoCuerpo = sumaT / areaT;
    } else {
      for (const p of glb.partes) {
        const P = p.pos.datos, N = p.nor.datos, I = p.idx.datos, k0 = g.pos.length / 3;
        for (let v = 0; v < P.length / 3; v++) {
          g.pos.push((cx + P[3 * v]) * s, y0 + P[3 * v + 1] * s, (-cn + P[3 * v + 2]) * s);
          g.nor.push(N[3 * v], N[3 * v + 1], N[3 * v + 2]);
        }
        for (const q of I) g.idx.push(k0 + q);
      }
    }
    grupos['hito-' + id] = g;
    FUENTE_HITO[id] = h.fuente.startsWith('Modelo 3D de') ? h.fuente : null;
    out.push({ id, nombre: h.nombre, alto: h.alto, x: cx, n: cn, suelo, origenY: y0, archivo: path.relative(RAIZ, archivo), sha256: sha(crudo),
      triangulos: hitosPuro.triangulos(glb), ...(conColor ? { triangulos_maqueta: g.idx.length / 3, caras, altoCuerpo } : {}), licencia: h.licencia.nombre, fuente: h.fuente,
      ocultar: zona.zoom_catastro === 16 ? h.ocultar.cerca : h.ocultar.lejos,
      contorno: h.contorno.map(([e, n]) => [cx + e, cn + n]) });
  }
  return out;
}
const FUENTE_HITO = {};
// Una paleta corta para todos los hitos (k medias por área de cara igual; 32 colores) y su casilla en el atlas.
// La casilla del medio queda de papel: es la que ya usa el zócalo (papelU = 0,5).
function pintarHitos(grupos, atlas) {
  const gs = Object.entries(grupos).filter(([k, g]) => k.startsWith('hito-') && g.colores).map(([, g]) => g);
  const cs = gs.flatMap((g) => g.colores);
  if (!cs.length) return null;
  const d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2;
  const pal = [cs[0].slice()];
  const lejos = cs.map((c) => d2(c, pal[0]));
  while (pal.length < 32) { let m = 0; for (let i = 1; i < cs.length; i++) if (lejos[i] > lejos[m]) m = i; pal.push(cs[m].slice()); cs.forEach((c, i) => { lejos[i] = Math.min(lejos[i], d2(c, pal[pal.length - 1])); }); }
  const cerca = (c) => { let m = 0; for (let i = 1; i < pal.length; i++) if (d2(c, pal[i]) < d2(c, pal[m])) m = i; return m; };
  for (let v = 0; v < 12; v++) {
    const S = pal.map(() => [0, 0, 0, 0]);
    for (const c of cs) { const m = S[cerca(c)]; m[0] += c[0]; m[1] += c[1]; m[2] += c[2]; m[3]++; }
    S.forEach((q, i) => { if (q[3]) pal[i] = [q[0] / q[3], q[1] / q[3], q[2] / q[3]]; });
  }
  for (const g of gs) {
    // Se juntan los vértices iguales (sitio, normal y color) para que el USDZ no crezca.
    const m = new Map(), n = { pos: [], nor: [], uv: [], idx: [] };
    g.idx.forEach((q, i) => {
      const c = cerca(g.colores[Math.floor(i / 3)]), u = ((c < 16 ? c : c + 1) + 0.5) / 33;
      const k = [...g.pos.slice(3 * q, 3 * q + 3).map((x) => Math.round(x * 1e6)), ...g.nor.slice(3 * q, 3 * q + 3).map((x) => Math.round(x * 50)), c].join();
      let w = m.get(k);
      if (w === undefined) { w = n.pos.length / 3; m.set(k, w); n.pos.push(...g.pos.slice(3 * q, 3 * q + 3)); n.nor.push(...g.nor.slice(3 * q, 3 * q + 3)); n.uv.push(u, atlas.papelV); }
      n.idx.push(w);
    });
    Object.assign(g, n); delete g.colores;
  }
  const casillas = pal.map((c) => c.map((x) => Math.round(x)));
  casillas.splice(16, 0, [239, 233, 222]);
  return casillas;
}
const materialHito = (grupos) => (n) => (grupos[n].uv.length ? 'piso' : 'hito');

// ── GLB (gltf-transform, cuantizado) ──────────────────────────────────────
const FUENTE = { terreno: 'mdt2025-sdp-uaecd + ortoimagen-ideca-2025', muro: 'catastro-uaecd', techo: 'catastro-uaecd (color: ortoimagen-ideca-2025)', hito: 'hitos-bogotwin (huella catastro-uaecd)',
  muroConst: 'catastro-uaecd CONST.gpkg corte 10.26 (generalizado por Bogotwin)', techoConst: 'catastro-uaecd CONST.gpkg corte 10.26 (color: mediana de la ortoimagen-ideca-2025)' };
const esConstruccion = (n) => n.startsWith('muros') || n.startsWith('techo');
const fuenteDe = (nombre) => nombre === 'terreno' ? (ZONA_ACTUAL?.conGlo30 ? FUENTE.terreno + ' + copernicus-dem-glo30 (relieve fuera del Distrito)' : FUENTE.terreno)
  : nombre.startsWith('muros') ? (ZONA_ACTUAL?.tipo === 'localidad' ? FUENTE.muroConst : FUENTE.muro)
  : nombre.startsWith('techo') ? (ZONA_ACTUAL?.tipo === 'localidad' ? FUENTE.techoConst : FUENTE.techo) : nombre.startsWith('hito') ? FUENTE_HITO[nombre.slice(5)] || FUENTE.hito : null;

async function escribirGlb(mallas, texturaJpg, extras, salida, mime = 'image/jpeg') {
  const doc = new Document();
  doc.createExtension(KHRMeshQuantization);
  // Localidades: una textura WebP de 4096 px (EXT_texture_webp). La leen Chrome en Android y Safari y
  // Chrome en el Mac sin WebAssembly. Sin respaldo JPEG: la extensión va como requerida.
  if (mime === 'image/webp') doc.createExtension(EXTTextureWebP).setRequired(true);
  const buffer = doc.createBuffer();
  const escena = doc.createScene('maqueta');
  const tex = doc.createTexture('piso').setImage(texturaJpg).setMimeType(mime);
  const materiales = new Map();
  const material = (clave) => {
    if (materiales.has(clave)) return materiales.get(clave);
    const m = doc.createMaterial(clave).setRoughnessFactor(1).setMetallicFactor(0);
    if (clave === 'piso') m.setBaseColorTexture(tex).setBaseColorFactor([1, 1, 1, 1]);
    else m.setBaseColorFactor([...hexLineal(colorDe(clave)), 1]);
    materiales.set(clave, m); return m;
  };
  for (const [nombre, g] of mallas) {
    if (!g.idx.length) continue;
    const n = g.pos.length / 3;
    const prim = doc.createPrimitive()
      .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(g.pos)).setBuffer(buffer))
      .setIndices(doc.createAccessor().setType('SCALAR').setArray(n < 65536 ? new Uint16Array(g.idx) : new Uint32Array(g.idx)).setBuffer(buffer))
      .setMaterial(material(nombre === 'terreno' ? 'piso' : nombre.startsWith('hito') ? (g.uv.length ? 'piso' : 'hito') : nombre.endsWith('-afuera') ? 'afuera' : nombre === 'muros' ? 'muro' : nombre));
    // Las construcciones van sin normales: el visor las sombrea plano (glTF pide normales planas
    // cuando faltan) y así los vértices se comparten entre caras. Terreno e hitos llevan las suyas.
    // (los hitos con sus colores también van sin normales: caras planas)
    if (!esConstruccion(nombre) && !(nombre.startsWith('hito') && g.uv.length)) prim.setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(g.nor)).setBuffer(buffer));
    if (g.uv.length) prim.setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(new Float32Array(g.uv.map((v) => Math.min(1, Math.max(0, v))))).setBuffer(buffer));
    const ext = { fuente: fuenteDe(nombre) };
    const malla = doc.createMesh(nombre).addPrimitive(prim).setExtras(ext);
    escena.addChild(doc.createNode(nombre).setMesh(malla).setExtras(ext));
  }
  escena.setExtras(extras.escena);
  const asset = doc.getRoot().getAsset();
  asset.copyright = extras.copyright || COPYRIGHT;
  asset.generator = 'Bogotwin pipelines/ar-mesa/generar.mjs (gltf-transform 4.5.1)';
  asset.extras = extras.asset;
  await doc.transform(weld(), dedup(), prune(), quantize({ quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 14 }));
  const bytes = await new NodeIO().registerExtensions([KHRMeshQuantization, EXTTextureWebP]).writeBinary(doc);
  fs.writeFileSync(salida, bytes);
  return bytes.byteLength;
}
function colorDe(clave) {
  if (clave === 'muro') return COLORES.muro;
  if (clave === 'afuera' || clave === 'techo-afuera') return COLORES.afuera;
  if (clave === 'techo-afuera-sombra') return oscurecer(COLORES.afuera, ZONA_ACTUAL.oscuridad_sombra);
  if (clave === 'hito') return COLORES.hito;
  if (clave === 'techo-gris') return COLORES['techo-gris'];
  const m = /^techo-(\d+)(-sombra)?$/.exec(clave) || /^techo-gris(-sombra)$/.exec(clave);
  if (clave === 'techo-gris-sombra') return oscurecer(COLORES['techo-gris'], ZONA_ACTUAL.oscuridad_sombra);
  if (m) return m[2] ? oscurecer(COLORES.techo[+m[1]], ZONA_ACTUAL.oscuridad_sombra) : COLORES.techo[+m[1]];
  throw new Error('color sin definir: ' + clave);
}
let ZONA_ACTUAL = null;

// ── USDA a mano (control total: metros, Y arriba, sin doble cara, sin subdivisión) ──
const f5 = (v) => { const r = Math.round(v * 1e6) / 1e6; return Object.is(r, -0) ? '0' : String(r); };
const f3 = (v) => { const r = Math.round(v * 1e3) / 1e3; return Object.is(r, -0) ? '0' : String(r); };
const esc = (t) => t.replace(/\\/g, '\\\\').replace(/"/g, '\\"');
function escribirUsda(mallas, materialDe, textura, meta, salida) {
  const L = [];
  L.push('#usda 1.0', '(');
  L.push('    customLayerData = {');
  for (const [k, v] of Object.entries(meta.capa)) L.push(`        string ${k} = "${esc(v)}"`);
  L.push('    }', '    defaultPrim = "Maqueta"', '    metersPerUnit = 1', '    upAxis = "Y"', ')', '');
  L.push(`def Xform "Maqueta" (`, `    assetInfo = { string name = "${esc(meta.nombre)}" }`, '    kind = "component"', ')', '{');
  L.push('    token preliminary:anchoring:type = "plane"', '    token preliminary:planeAnchoring:alignment = "horizontal"', '');
  L.push('    def Scope "Materiales"', '    {');
  const usados = new Set([...mallas.keys()].map(materialDe));
  const prim = (m) => m.replace(/-/g, '_');
  for (const m of usados) {
    L.push(`        def Material "${prim(m)}"`, '        {', `            token outputs:surface.connect = </Maqueta/Materiales/${prim(m)}/Superficie.outputs:surface>`);
    L.push('            def Shader "Superficie"', '            {', '                uniform token info:id = "UsdPreviewSurface"');
    if (m === 'piso') L.push(`                color3f inputs:diffuseColor.connect = </Maqueta/Materiales/piso/Textura.outputs:rgb>`);
    else L.push(`                color3f inputs:diffuseColor = (${hexLineal(colorDe(m)).map(f3).join(', ')})`);
    L.push('                float inputs:metallic = 0', '                float inputs:roughness = 1', '                token outputs:surface', '            }');
    if (m === 'piso') {
      L.push('            def Shader "Lector"', '            {', '                uniform token info:id = "UsdPrimvarReader_float2"', '                string inputs:varname = "st"', '                float2 outputs:result', '            }');
      L.push('            def Shader "Textura"', '            {', '                uniform token info:id = "UsdUVTexture"', `                asset inputs:file = @${textura}@`,
        '                float2 inputs:st.connect = </Maqueta/Materiales/piso/Lector.outputs:result>', '                token inputs:sourceColorSpace = "sRGB"',
        '                token inputs:wrapS = "clamp"', '                token inputs:wrapT = "clamp"', '                float3 outputs:rgb', '            }');
    }
    L.push('        }');
  }
  L.push('    }', '');
  for (const [nombre, g] of mallas) {
    if (!g.idx.length) continue;
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let i = 0; i < g.pos.length; i += 3) { x0 = Math.min(x0, g.pos[i]); x1 = Math.max(x1, g.pos[i]); y0 = Math.min(y0, g.pos[i + 1]); y1 = Math.max(y1, g.pos[i + 1]); z0 = Math.min(z0, g.pos[i + 2]); z1 = Math.max(z1, g.pos[i + 2]); }
    let pts = [], nrm = [], st = [], indices = g.idx;
    const interp = 'vertex';
    {
      for (let i = 0; i < g.pos.length; i += 3) { pts.push(`(${f5(g.pos[i])}, ${f5(g.pos[i + 1])}, ${f5(g.pos[i + 2])})`); nrm.push(`(${f3(g.nor[i])}, ${f3(g.nor[i + 1])}, ${f3(g.nor[i + 2])})`); }
    }
    for (let i = 0; i < g.uv.length; i += 2) st.push(`(${f5(g.uv[i])}, ${f5(1 - g.uv[i + 1])})`);
    L.push(`    def Mesh "${nombre.replace(/-/g, '_')}" (`, '        prepend apiSchemas = ["MaterialBindingAPI"]', `        customData = { string fuente = "${esc(fuenteDe(nombre))}" }`, '    )', '    {');
    L.push('        uniform bool doubleSided = 0');
    L.push(`        float3[] extent = [(${f5(x0)}, ${f5(y0)}, ${f5(z0)}), (${f5(x1)}, ${f5(y1)}, ${f5(z1)})]`);
    L.push(`        int[] faceVertexCounts = [${new Array(indices.length / 3).fill(3).join(', ')}]`);
    L.push(`        int[] faceVertexIndices = [${indices.join(', ')}]`);
    L.push(`        rel material:binding = </Maqueta/Materiales/${prim(materialDe(nombre))}>`);
    L.push(`        normal3f[] normals = [${nrm.join(', ')}] (`, `            interpolation = "${interp}"`, '        )');
    L.push(`        point3f[] points = [${pts.join(', ')}]`);
    if (st.length) L.push(`        texCoord2f[] primvars:st = [${st.join(', ')}] (`, '            interpolation = "vertex"', '        )');
    L.push('        uniform token subdivisionScheme = "none"', '    }', '');
  }
  L.push('}', '');
  fs.writeFileSync(salida, L.join('\n'));
}

// ── Localidades: piezas de CONST.gpkg 10.26 generalizadas (generalizar.mjs) ──
// Lee trabajo/<id>/piezas.csv: WKT en metros locales con precisión completa, el mismo marco que zona.aM
// (equirectangular con origen en el centro de la caja). Las piezas ya salen limpias, sin montarse y con
// los bordes compartidos exactos: aquí solo se quitan puntos repetidos y se orienta cada anillo. Ninguna
// tesela de construcciones se abre en este camino.
function leerPiezas(zona, gen) {
  const piezas = [], limpieza = { invalidas: 0, menos_de_3_puntos: 0 };
  let objetos = 0;
  for (const pr of leerCsv(gen.piezas)) {
    objetos++;
    const anillos = wktAnillos(pr.wkt).map((r) => dedupe(r)).filter((r, i) => i === 0 || r.length >= 3);
    if (anillos[0].length < 3) { limpieza.menos_de_3_puntos++; continue; }
    for (let i = 0; i < anillos.length; i++) { const ccw = areaFirmada(anillos[i]) > 0; if ((i === 0) !== ccw) anillos[i] = anillos[i].slice().reverse(); }
    if (anillos.some((r) => anilloInvalido(revisarAnillo(r, { areaMin: 0 })))) { limpieza.invalidas++; continue; }
    const afuera = pr.afuera === 'true', pisos = Math.max(1, +pr.pisos);
    piezas.push({ id: 'p' + pr.id, pisos, alto: pisos * PISO_M, material: afuera ? 'techo-afuera' : 'techo-gris', anillos,
      corte: anillos.map((r) => r.map(() => false)), tipo: pr.tipo === 'bloque' ? 'bloque' : 'suelta', afuera, manzana: pr.manzana, origen: pr.origen });
  }
  return { piezas, objetos, limpieza };
}
// Color de techo por pieza: la mediana de la orto dentro de su huella (textura.py techos).
function colorearTechos(zona, carpeta, piezas, ortoPx) {
  const pxm = ortoPx[0] / zona.Wm;
  const adentro = piezas.filter((p) => !p.afuera);
  fs.writeFileSync(path.join(carpeta, 'techos-trabajo.json'), JSON.stringify({
    escala_px: 0.5, paleta: COLORES.techo,
    piezas: adentro.map((p) => p.anillos[0].map(([x, n]) => [Math.round((x + zona.Wm / 2) * pxm * 10) / 10, Math.round((zona.Hm / 2 - n) * pxm * 10) / 10])),
  }));
  python('techos', carpeta);
  const t = JSON.parse(fs.readFileSync(path.join(carpeta, 'techos.json'), 'utf8'));
  adentro.forEach((p, i) => { p.material = t.indices[i] == null ? 'techo-gris' : 'techo-' + t.indices[i]; });
  return { piezas: adentro.length, con_color: t.medidas, fraccion: +(t.medidas / Math.max(1, adentro.length)).toFixed(3) };
}
// Polígonos de la localidad y del Distrito (las 20 localidades) en píxeles de la orto, para el velo y el límite.
function mascaraLocalidad(zona, ortoPx) {
  const pxm = ortoPx[0] / zona.Wm, px = ([lon, lat]) => { const [x, n] = zona.aM(lon, lat); return [Math.round((x + zona.Wm / 2) * pxm * 10) / 10, Math.round((zona.Hm / 2 - n) * pxm * 10) / 10]; };
  const feats = fs.readFileSync(LIMITES, 'utf8').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l.replace(/^\x1e/, '')));
  const polis = (f) => (f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates).map((p) => p.map((r) => r.map(px)));
  const G = ZONAS.generalizacion;
  // (las localidades en dos maquetas: el límite es el de su mitad; lo de la otra mitad lleva el velo de afuera)
  const propia = zona.recorte ? JSON.parse(fs.readFileSync(limiteDe(zona), 'utf8')).features[0] : feats.find((f) => f.properties.codigo === zona.codigo);
  return {
    localidad: polis(propia), distrito: feats.flatMap(polis),
    velo: G.velo_afuera, limite_px: G.limite_mm * ortoPx[0] / (zona.base_cm[0] * 10),
  };
}
const dentroDe = (anillo, x, n) => enAnillo(anillo, x, n);

// ── Prueba de variantes (SINTESIS-LOCALIDADES.md §1.4) ─────────────────────
// Un solo USDZ con los momentos como variantes del prim por defecto: los techos en una malla con un
// GeomSubset por material, cuyas caras cambian en cada variante, y la sombra del piso en la textura de
// cada variante. Va al kit de aparato, no a la página.
function escribirUsdaVariantes(base, techos, momentos, materialDe, meta, salida) {
  const L = [];
  const prim = (m) => m.replace(/-/g, '_');
  const vid = (id) => 'm' + id.replace(/-/g, '_');
  L.push('#usda 1.0', '(', '    customLayerData = {');
  for (const [k, v] of Object.entries(meta.capa)) L.push(`        string ${k} = "${esc(v)}"`);
  L.push('    }', '    defaultPrim = "Maqueta"', '    metersPerUnit = 1', '    upAxis = "Y"', ')', '');
  L.push('def Xform "Maqueta" (', `    assetInfo = { string name = "${esc(meta.nombre)}" }`, '    kind = "component"',
    `    variants = { string momento = "${vid(momentos[0].id)}" }`, '    prepend variantSets = "momento"', ')', '{');
  L.push('    token preliminary:anchoring:type = "plane"', '    token preliminary:planeAnchoring:alignment = "horizontal"', '');
  const mats = new Set([...base.keys()].map(materialDe));
  const claves = new Set(); for (const m of momentos) for (const k of m.subsets.keys()) claves.add(k);
  for (const k of claves) mats.add(k);
  L.push('    def Scope "Materiales"', '    {');
  for (const m of mats) {
    L.push(`        def Material "${prim(m)}"`, '        {', `            token outputs:surface.connect = </Maqueta/Materiales/${prim(m)}/Superficie.outputs:surface>`);
    L.push('            def Shader "Superficie"', '            {', '                uniform token info:id = "UsdPreviewSurface"');
    if (m === 'piso') L.push('                color3f inputs:diffuseColor.connect = </Maqueta/Materiales/piso/Textura.outputs:rgb>');
    else L.push(`                color3f inputs:diffuseColor = (${hexLineal(colorDe(m)).map(f3).join(', ')})`);
    L.push('                float inputs:metallic = 0', '                float inputs:roughness = 1', '                token outputs:surface', '            }');
    if (m === 'piso') {
      L.push('            def Shader "Lector"', '            {', '                uniform token info:id = "UsdPrimvarReader_float2"', '                string inputs:varname = "st"', '                float2 outputs:result', '            }');
      L.push('            def Shader "Textura"', '            {', '                uniform token info:id = "UsdUVTexture"', `                asset inputs:file = @${momentos[0].textura}@`,
        '                float2 inputs:st.connect = </Maqueta/Materiales/piso/Lector.outputs:result>', '                token inputs:sourceColorSpace = "sRGB"',
        '                token inputs:wrapS = "clamp"', '                token inputs:wrapT = "clamp"', '                float3 outputs:rgb', '            }');
    }
    L.push('        }');
  }
  L.push('    }', '');
  const malla = (nombre, g, mat, subsets) => {
    let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
    for (let i = 0; i < g.pos.length; i += 3) { x0 = Math.min(x0, g.pos[i]); x1 = Math.max(x1, g.pos[i]); y0 = Math.min(y0, g.pos[i + 1]); y1 = Math.max(y1, g.pos[i + 1]); z0 = Math.min(z0, g.pos[i + 2]); z1 = Math.max(z1, g.pos[i + 2]); }
    const pts = [], nrm = [], st = [];
    for (let i = 0; i < g.pos.length; i += 3) { pts.push(`(${f5(g.pos[i])}, ${f5(g.pos[i + 1])}, ${f5(g.pos[i + 2])})`); nrm.push(`(${f3(g.nor[i])}, ${f3(g.nor[i + 1])}, ${f3(g.nor[i + 2])})`); }
    for (let i = 0; i < g.uv.length; i += 2) st.push(`(${f5(g.uv[i])}, ${f5(1 - g.uv[i + 1])})`);
    L.push(`    def Mesh "${prim(nombre)}" (`, '        prepend apiSchemas = ["MaterialBindingAPI"]', `        customData = { string fuente = "${esc(fuenteDe(nombre))}" }`, '    )', '    {');
    L.push('        uniform bool doubleSided = 0', `        float3[] extent = [(${f5(x0)}, ${f5(y0)}, ${f5(z0)}), (${f5(x1)}, ${f5(y1)}, ${f5(z1)})]`);
    L.push(`        int[] faceVertexCounts = [${new Array(g.idx.length / 3).fill(3).join(', ')}]`, `        int[] faceVertexIndices = [${g.idx.join(', ')}]`);
    if (mat) L.push(`        rel material:binding = </Maqueta/Materiales/${prim(mat)}>`);
    L.push(`        normal3f[] normals = [${nrm.join(', ')}] (`, '            interpolation = "vertex"', '        )', `        point3f[] points = [${pts.join(', ')}]`);
    if (st.length) L.push(`        texCoord2f[] primvars:st = [${st.join(', ')}] (`, '            interpolation = "vertex"', '        )');
    L.push('        uniform token subdivisionScheme = "none"');
    if (subsets) {
      L.push('        uniform token subsetFamily:materialBind:familyType = "nonOverlapping"');
      for (const k of subsets) L.push(`        def GeomSubset "${prim(k)}" (`, '            prepend apiSchemas = ["MaterialBindingAPI"]', '        )', '        {',
        '            uniform token elementType = "face"', '            uniform token familyName = "materialBind"', `            int[] indices = [${(momentos[0].subsets.get(k) || []).join(', ')}]`,
        `            rel material:binding = </Maqueta/Materiales/${prim(k)}>`, '        }');
    }
    L.push('    }', '');
  };
  for (const [n, g] of base) if (g.idx.length) malla(n, g, materialDe(n), null);
  malla('techos', techos, null, [...claves].sort());
  L.push('    variantSet "momento" = {');
  for (const m of momentos) {
    L.push(`        "${vid(m.id)}" {`, '            over "Materiales"', '            {', '                over "piso"', '                {', '                    over "Textura"', '                    {',
      `                        asset inputs:file = @${m.textura}@`, '                    }', '                }', '            }', '            over "techos"', '            {');
    for (const k of [...claves].sort()) L.push(`                over "${prim(k)}"`, '                {', `                    int[] indices = [${(m.subsets.get(k) || []).join(', ')}]`, '                }');
    L.push('            }', '        }');
  }
  L.push('    }', '}', '');
  fs.writeFileSync(salida, L.join('\n'));
}

// Cota base común del rompecabezas: el punto más bajo del terreno de todas las piezas (la misma rejilla de
// prepararTerreno en cada una). Se calcula una vez por corrida, aunque se pida una sola pieza.
let cotaComun = null;
function cotaBase() {
  if (cotaComun != null) return cotaComun;
  let min = Infinity;
  for (const p of piezasDe(ZONAS)) {
    const carpeta = path.join(TRABAJO, p.id);
    fs.mkdirSync(carpeta, { recursive: true });
    for (const v of prepararTerreno(prepararZona(p), carpeta).h) if (v < min) min = v;
  }
  cotaComun = min;
  console.log(`rompecabezas: cota base común ${min.toFixed(2)} m (el punto más bajo del terreno de las ${piezasDe(ZONAS).length} piezas)`);
  return cotaComun;
}

// ── Una zona ──────────────────────────────────────────────────────────────
async function generarZona(zBase, entradas, zoomForzado) {
  const zona = prepararZona(zoomForzado ? { ...zBase, zoom_catastro: zoomForzado } : zBase);
  ZONA_ACTUAL = zona;
  const esLoc = zona.tipo === 'localidad';
  // Localidades: cuatro momentos, sin mediodía (SINTESIS-LOCALIDADES.md §1.4)
  // Piezas del rompecabezas: un solo momento, el mismo para todas (panel/ar/ROMPECABEZAS.md)
  const MOMS = zona.pieza ? ZONAS.momentos.filter((m) => m.id === ZONAS.rompecabezas.momento)
    : esLoc ? ZONAS.momentos.filter((m) => ZONAS.momentos_localidades.includes(m.id)) : ZONAS.momentos;
  const TOPES = esLoc ? { glb_bytes: ZONAS.topes_localidades.glb_bytes, usdz_bytes: ZONAS.topes_localidades.usdz_bytes, triangulos: ZONAS.topes_localidades.triangulos, textura_lado: ZONAS.topes_localidades.textura_usdz_lado } : ZONAS.topes;
  const peticiones0 = PETICIONES.construcciones;
  const t0 = performance.now(), tiempos = {};
  const carpeta = path.join(TRABAJO, zona.id);
  fs.mkdirSync(carpeta, { recursive: true });
  console.log(`\n== ${zona.nombre} (${zona.id}) · 1:${zona.escala} · ${esLoc ? `localidad ${zona.numero}, nivel ${zona.nivel}, CONST.gpkg ${CORTE.id}` : `Catastro z${zona.zoom_catastro}`}`);

  // Terreno
  const ter = prepararTerreno(zona, carpeta);
  tiempos.terreno = performance.now() - t0;
  let hmin = Infinity, hmax = -Infinity; for (const v of ter.h) { if (v < hmin) hmin = v; if (v > hmax) hmax = v; }
  // Con el mosaico de 30 m (Bogotá entera) el relieve fuera del Distrito es Copernicus DEM GLO-30: se dice.
  zona.conGlo30 = ter.info.paso_fuente_m === 30;
  let creditosZona = (esLoc ? CREDITOS.replace('Construcciones: Catastro Bogotá (UAECD), Datos Abiertos Bogotá.', `Construcciones: Catastro Bogotá (UAECD), ${CORTE.texto} (CONST.gpkg ${CORTE.id}), Datos Abiertos Bogotá, generalizadas por manzana por Bogotwin.`)
      + ' Límites de localidades: Secretaría Distrital de Planeación (SDP), Datos Abiertos Bogotá, CC BY 4.0.' : CREDITOS)
   
    + (zona.conGlo30 ? ' Relieve fuera del Distrito: Copernicus DEM GLO-30, con el mismo aviso y la misma exención.' : '');
  const licenciaZona = zona.conGlo30 ? LICENCIA.replace('en la sombra de los cerros', 'en la sombra de los cerros y en el relieve fuera del Distrito') : LICENCIA;
  // (piezas del rompecabezas: una sola cota base para todas, así el piso y el zócalo casan en los bordes)
  const hbase = zona.pieza ? cotaBase() - zona.zocaloM : hmin - zona.zocaloM;

  // Hitos (antes de leer Catastro: dan los ids de las cajas que se quitan)
  const grupos = { muro: grupo(), 'techo-gris': grupo() };
  COLORES.techo.forEach((_, i) => { grupos['techo-' + i] = grupo(); });
  if (esLoc) { grupos['muro-afuera'] = grupo(); grupos['techo-afuera'] = grupo(); }
  const hitos = hitosDeZona(zona, ter, hbase, grupos);
  creditosZona += hitos.some((h) => FUENTE_HITO[h.id]) ? ` Hitos: Bogotwin, sobre la huella de Catastro. ${hitos.filter((h) => FUENTE_HITO[h.id]).map((h) => h.nombre).join(', ')}: modelos 3D de Luis Miguel Caamaño.` : '';
  const ocultos = new Set(hitos.flatMap((h) => h.ocultar));

  // Atlas: piso + franja + papel
  // Todo el atlas (piso + franja + papel) cabe en el tope de lado: en las zonas cuadradas el ancho baja (múltiplo de 16).
  const lado = TOPES.textura_lado, papelPx = zona.hitos_error_mm ? 24 : 8;
  const altoPorAncho = zona.Hm / zona.Wm + zona.zocalo_cm / zona.base_cm[0];
  const ancho = Math.min(lado, Math.floor((lado - papelPx) / altoPorAncho / 16) * 16);
  const altoPiso = Math.round(ancho * zona.Hm / zona.Wm);
  const altoFranja = Math.round(ancho * zona.zocalo_cm / zona.base_cm[0]);
  const atlasInfo = { altoPiso, altoFranja, altoTotal: altoPiso + altoFranja + papelPx, papelU: 0.5, papelV: (altoPiso + altoFranja + papelPx / 2) / (altoPiso + altoFranja + papelPx) };
  const paleta = pintarHitos(grupos, atlasInfo);
  // Localidades: la orto va al doble de lado (la textura WebP de 4096 del GLB); el USDZ la reduce a 2048.
  const kVivo = esLoc ? ZONAS.topes_localidades.textura_glb_lado / ZONAS.topes_localidades.textura_usdz_lado : 1;
  const ortoPx = [ancho * kVivo, altoPiso * kVivo];

  // Terreno y zócalo
  const t2 = performance.now();
  const terr = terreno(zona, ter, hbase, atlasInfo);
  tiempos.malla_terreno = performance.now() - t2;

  // Ortoimagen
  const hacerOrto = () => {
    const t3 = performance.now();
    fs.writeFileSync(path.join(carpeta, 'orto-trabajo.json'), JSON.stringify({
      // orto «lejos» (Bogotá entera): la vista lejana publicada (urbana, cerros y rural de IDECA reducidas, z10 a z15)
      caja: zona.caja, zoom: zona.zoom_orto, zoom_max_cerros: zona.orto === 'lejos' ? zona.zoom_orto : 16, salida_px: ortoPx,
      cerros: zona.orto === 'lejos' ? entradas.ortoLejos.ruta : entradas.ortoCerros.ruta, urbana: zona.orto === 'lejos' ? entradas.ortoLejos.ruta : entradas.ortoUrbana.ruta,
      mascara: esLoc && !zona.pieza ? mascaraLocalidad(zona, ortoPx) : null,   // (la pieza no tiene afuera: sin velo ni límite)
    }));
    python('orto', carpeta);
    tiempos.orto = performance.now() - t3;
    return JSON.parse(fs.readFileSync(path.join(carpeta, 'orto.json'), 'utf8'));
  };
  const ortoInfo = esLoc ? hacerOrto() : null;

  // Construcciones
  const t1 = performance.now();
  let cons;
  if (esLoc) {
    // Escalera de umbral (REPLAN-LOCALIDADES.md §3.2): si el modelo pasa de 150 mil triángulos, «una por
    // una» sube de 8 a 10 pisos a la misma escala. Si con eso no baja, toca la escala siguiente: eso lo
    // decide una persona en zonas.json (como la caja), así que aquí solo queda escrito. Nunca se bajan las
    // pruebas.
    const escalera = zona.nivel === 'E' ? [{}] : ZONAS.generalizacion.escalera.filter((p) => p.umbral_pisos != null);
    const historia = [];
    const triHitos = Object.entries(grupos).filter(([k]) => k.startsWith('hito-')).reduce((a, [, g]) => a + g.idx.length / 3, 0);
    let umbralAnterior = null;
    for (const [i, peldano] of escalera.entries()) {
      const gen = (process.env.GENERAR_SIN_GENERALIZAR && i === 0 && fs.existsSync(path.join(TRABAJO, zona.id, 'generalizar.json')))
        ? JSON.parse(fs.readFileSync(path.join(TRABAJO, zona.id, 'generalizar.json'), 'utf8')) : generalizar(zBase, peldano);
      if (gen.parametros_m.umbral_pisos === umbralAnterior) continue;   // el peldaño no cambia nada a esta escala
      umbralAnterior = gen.parametros_m.umbral_pisos;
      const leidas = leerPiezas(zona, gen);
      const color = colorearTechos(zona, carpeta, leidas.piezas, ortoPx);
      for (const p of leidas.piezas) alturas(p, ter);
      const med = medianeras(leidas.piezas);
      for (const [k, g] of Object.entries(grupos)) if (!k.startsWith('hito-')) grupos[k] = grupo();
      // La más alta lleva sus muros enteros hasta el suelo aunque esté pegada a otra pieza (en Suba norte, una torre
      // de 28 pisos en el hueco de un bloque de 1 piso): lo que queda dentro del bloque no se ve, y la prueba 11
      // puede medir su altura desde el pie del muro.
      masAltaDe(leidas.piezas).muroEntero = true;
      for (const p of leidas.piezas) levantar(p, zona, ter, grupos, hbase);
      const triCons = Object.entries(grupos).filter(([k]) => !k.startsWith('hito-')).reduce((a, [, g]) => a + g.idx.length / 3, 0);
      const total = triCons + triHitos + terr.g.idx.length / 3;
      const est = gen.resumen.triangulos_estimados.triangulos;
      historia.push({ peldano: i, ...peldano, umbral_pisos: gen.parametros_m.umbral_pisos, piezas: leidas.piezas.length, triangulos: total,
        triangulos_construcciones: triCons, triangulos_estimados: est, diferencia_estimador: +((est - triCons) / triCons).toFixed(4), ms: gen.ms });
      console.log(`peldaño ${i}: ${JSON.stringify(peldano)} → ${leidas.piezas.length} piezas, ${total} triángulos (construcciones ${triCons}, estimados ${est})`);
      cons = { piezas: leidas.piezas, objetos: leidas.objetos, conMvt: leidas.objetos, quitados: gen.resumen.quitadas_por_hito, teselas: 0, limpieza: leidas.limpieza,
        simplificacion: null, medianeras: med, color, generalizacion: gen, historia, triCons, triEst: est };
      if (total <= ZONAS.topes_localidades.triangulos_meta) break;
    }
    if (historia.at(-1).triangulos > ZONAS.topes_localidades.triangulos_meta)
      console.log(`${zona.id}: al final de la escalera de umbral quedan ${historia.at(-1).triangulos} triángulos, más que la meta de ${ZONAS.topes_localidades.triangulos_meta}: toca revisar la escala siguiente en zonas.json`);
  } else {
  const pm = abrir(entradas.catastro.ruta);
  cons = leerConstrucciones(zona, pm, zona.zoom_catastro, ocultos);
  // z16 no trae el color de techo: se toma de la huella unida de z15 que contiene el centro de cada
  // construcción (el color es un dato de la foto 2025 por grupo; ver mapa-base/FUENTES.md, «techo»).
  if (zona.zoom_catastro === 16 && zona.techo_de_z15) cons.techoDeZ15 = techoDesdeZ15(zona, pm, cons.piezas);
  pm.cerrar();
  cons.simplificacion = simplificarHuellas(cons.piezas, (zona.simplificar_mm / 1000) * zona.escala);
  for (const p of cons.piezas) alturas(p, ter);
  // Una construcción partida por el borde de tesela queda en dos piezas con el mismo id: van al mismo
  // techo (el más alto de las dos), porque el muro sobre el corte no se dibuja.
  const porId = new Map();
  for (const p of cons.piezas) { if (!porId.has(p.id)) porId.set(p.id, []); porId.get(p.id).push(p); }
  for (const grupoId of porId.values()) if (grupoId.length > 1) {
    const t = Math.max(...grupoId.map((p) => p.techoM));
    for (const p of grupoId) { if (p.techoM !== t) p.techoRegla = 'partida'; p.techoM = t; p.partida = true; }
  }
  cons.medianeras = medianeras(cons.piezas);
  for (const p of cons.piezas) levantar(p, zona, ter, grupos, hbase);
  }
  tiempos.construcciones = performance.now() - t1;
  // Revisión geométrica (ARREGLO.md): huellas válidas, muros verticales, techos planos, astillas y techos
  // por encima del terreno.
  const revisionGeometrica = (() => {
    const tri = { muros: revisarTriangulos([...grupos.muro.pos, ...(grupos['muro-afuera']?.pos || [])], [...grupos.muro.idx, ...(grupos['muro-afuera']?.idx || []).map((i) => i + grupos.muro.pos.length / 3)], { verticales: true, razon: 0.01, ladoMin: 0.002 }) };
    const techos = Object.entries(grupos).filter(([k]) => k.startsWith('techo'));
    const t = techos.reduce((a, [, g]) => { const r = revisarTriangulos(g.pos, g.idx, { horizontales: true, razon: 0.01, ladoMin: 0.002 }); for (const k in r) a[k] = (a[k] || 0) + r[k]; return a; }, {});
    tri.techos = t;
    let huellasInvalidas = 0, techoBajoTerreno = 0, holguraMin = Infinity, triangulares = 0, agudas = 0;
    for (const p of cons.piezas) {
      // huellas de 3 puntos o con una esquina de menos de 30°: en z15 eran el 63 % y el 35 % (las cuñas)
      if (dedupe(p.anillos[0]).length === 3) triangulares++;
      if (anguloMinimo(p.anillos[0]) < 30) agudas++;
      if (p.anillos.some((r) => anilloInvalido(revisarAnillo(r, { areaMin: 0 })))) huellasInvalidas++;
      for (const r of p.anillos) for (const [x, n] of r) { const hol = p.techoM - ter.altura(x, n); holguraMin = Math.min(holguraMin, hol); if (hol < PISO_M - 1e-6) techoBajoTerreno++; }
    }
    return { huellas: cons.piezas.length, huellas_invalidas: huellasInvalidas, huellas_triangulares: triangulares, huellas_con_esquina_menor_30: agudas, techo_a_menos_de_un_piso_del_terreno: techoBajoTerreno, holgura_min_m: +holguraMin.toFixed(3), triangulos: tri };
  })();
  console.log('revisión geométrica', JSON.stringify(revisionGeometrica));
  // ¿Quedó alguna caja de los hitos? (no debe: se quitaron por id)
  const idsEnModelo = new Set(cons.piezas.map((p) => p.id));
  const cajasHitoEnModelo = [...ocultos].filter((id) => idsEnModelo.has(id));


  // Cerros: horizonte publicado
  const hzn = horizonte.leer(await horizonte.descomprimir(fs.readFileSync(entradas.horizonte.ruta)));
  const consultarEn = (lon, lat) => horizonte.consultar(hzn, lon, lat);
  const vivo = campoVivo(zona, consultarEn, zona.cerros_paso_vivo_m || PASO_CERROS_VIVO);

  const ortoFin = ortoInfo || hacerOrto();

  // Sombras de cada momento (iPhone)
  const pxm = ancho / zona.Wm;
  const aPx = (x, n) => [Math.round((x + zona.Wm / 2) * pxm * 10) / 10, Math.round((zona.Hm / 2 - n) * pxm * 10) / 10];
  const piezasSombra = [
    ...cons.piezas.map((p) => ({ anillos: p.anillos, alto: p.techoM - p.sueloCentro, centro: p.centro, techo: true })),
    ...hitos.map((h) => ({ anillos: [h.contorno], caras: h.caras, alto: h.altoCuerpo ?? h.alto, centro: [h.x, h.n], techo: false })),
  ];
  const momentos = [];
  const t4 = performance.now();
  for (const m of MOMS) {
    const fecha = new Date(`${m.fecha}T${m.hora}:00-05:00`);
    const pos = sol.posicion(fecha, zona.centro[1], zona.centro[0]);
    const r = sombraMomento({ zona, piezas: piezasSombra, sol: pos, consultarEn, aPx, pasoCerros: zona.cerros_paso_horneado_m || PASO_CERROS_HORNEADO });
    fs.writeFileSync(path.join(carpeta, `sombras-${m.id}.json`), JSON.stringify({ poligonos: r.poligonos, cerros: r.cerros }));
    momentos.push({ ...m, sol: { altura: pos.altura, alturaGeometrica: pos.alturaGeometrica, azimut: pos.azimut }, vector: r.vector,
      techosSombra: new Set(r.techosSombra), cerros: r.cerros });
  }
  tiempos.sombras = performance.now() - t4;

  // Rótulos y atlas
  const umbralFinal = esLoc ? cons.generalizacion.parametros_m.umbral_pisos : null;
  const rotulo = (m) => zona.pieza ? [
    `${ZONAS.rompecabezas.titulo} · pieza ${zona.numero} de ${ZONAS.rompecabezas.piezas.length}, ${zona.lugar} · ${m ? m.texto : 'sol en vivo'} · escala 1:${zona.escala} · N ↑ · Casas juntadas por manzana; torres de ${umbralFinal} pisos o más, una por una`,
    `Catastro Bogotá (UAECD), ${CORTE.texto}, e IDECA, CC BY 4.0 · Bogotwin, gemelo abierto e independiente`,
  ] : esLoc ? [
    `${zona.nombre} · localidad ${zona.numero} · ${m ? m.texto : 'sol en vivo'} · escala 1:${zona.escala} · N ↑ · ${zona.nivel === 'E' ? zona.rotulo_detalle : `Casas juntadas por manzana; torres de ${umbralFinal} pisos o más, una por una`}`,
    `Catastro Bogotá (UAECD), ${CORTE.texto}, e IDECA, CC BY 4.0 · Límites: SDP · Bogotwin, gemelo abierto e independiente`,
  ] : [
    `${zona.nombre} · ${m ? m.texto : (zona.rotulo_vivo || 'sol en vivo')} · escala 1:${zona.escala} · N ↑ · ${zona.rotulo_alturas || 'Alturas a 3 m por piso'} · Bogotwin, gemelo abierto e independiente`,
    zona.rotulo_creditos || 'Construcciones: Catastro Bogotá (UAECD). Foto y terreno: IDECA, SDP y UAECD. CC BY 4.0',
  ];
  const vivoNombre = esLoc ? 'atlas-vivo.webp' : 'atlas-vivo.jpg';
  const escribirAtlas = (kv) => {
    fs.writeFileSync(path.join(carpeta, 'atlas-trabajo.json'), JSON.stringify({
      franja_px: altoFranja, papel_px: papelPx, barra_m: zona.barra_m || 100, oscuridad: zona.oscuridad_sombra, calidad: zona.calidad_jpeg || 80, px_por_m: pxm,
      calidad_webp: zona.calidad_webp || 80, piso_px: esLoc ? [ancho, altoPiso] : undefined,
      fuente: entradas.fuente.ruta, paleta: paleta || undefined,
      atlas: [{ salida: vivoNombre, sombras: null, rotulo: rotulo(null), escala: kv },
        ...momentos.map((m) => ({ salida: `atlas-${m.id}.jpg`, sombras: `sombras-${m.id}.json`, rotulo: rotulo(m), escala: 1 }))],
    }));
    const t5 = performance.now();
    python('atlas', carpeta);
    tiempos.atlas = performance.now() - t5;
    return JSON.parse(fs.readFileSync(path.join(carpeta, 'atlas.json'), 'utf8'));
  };
  let atlasSal = escribirAtlas(kVivo);

  // Centrar en la caja real de lo generado (x, z al origen; lo más bajo en y = 0)
  const todas = [['terreno', terr.g], ['muros', grupos.muro], ...Object.entries(grupos).filter(([k]) => k !== 'muro' && k !== 'muro-afuera'), ...(grupos['muro-afuera'] ? [['muros-afuera', grupos['muro-afuera']]] : [])];
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
  for (const [, g] of todas) for (let i = 0; i < g.pos.length; i += 3) { x0 = Math.min(x0, g.pos[i]); x1 = Math.max(x1, g.pos[i]); y0 = Math.min(y0, g.pos[i + 1]); y1 = Math.max(y1, g.pos[i + 1]); z0 = Math.min(z0, g.pos[i + 2]); z1 = Math.max(z1, g.pos[i + 2]); }
  const corr = [-(x0 + x1) / 2, -y0, -(z0 + z1) / 2];
  for (const [, g] of todas) for (let i = 0; i < g.pos.length; i += 3) { g.pos[i] += corr[0]; g.pos[i + 1] += corr[1]; g.pos[i + 2] += corr[2]; }
  hitos.forEach((h) => { h.origenY += corr[1]; });
  const caja = { min: [x0 + corr[0], 0, z0 + corr[2]], max: [x1 + corr[0], y1 + corr[1], z1 + corr[2]] };

  // Muestra de construcciones para la prueba de alturas (determinista)
  const muestra = [];
  let semilla = 7;
  const azar = () => { semilla = (semilla * 16807) % 2147483647; return semilla / 2147483647; };
  for (let i = 0, intentos = 0; i < 40 && cons.piezas.length && intentos < 4000; i++, intentos++) {
    const p = cons.piezas[Math.floor(azar() * cons.piezas.length)];
    if (p.partida || !p.rango || !p.rango.muro.t[1]) { i--; continue; }   // las partidas por el borde de tesela llevan el techo de su otra mitad
    muestra.push({ id: p.id, pisos: p.pisos, suelo_centro_sobre_min_m: p.sueloCentro - p.suelo, suelo_max_sobre_min_m: p.sueloMax - p.suelo, regla: p.techoRegla, techo: { malla: p.material, tri_desde: p.rango.techo.t[0], tri_n: p.rango.techo.t[1] }, muro: { malla: 'muros', tri_desde: p.rango.muro.t[0], tri_n: p.rango.muro.t[1] } });
  }

  // La construcción más alta del modelo (localidades): la prueba 11 la mide en el GLB.
  const masAlta = (() => {
    const c = cons.piezas.filter((p) => p.rango && !p.afuera && p.rango.muro.t[1]).sort((a, b) => b.pisos - a.pisos || b.techoM - a.techoM)[0];
    const posicion = (() => { const g = grupos[c.material], [v0, vn] = c.rango.techo.v; let x = 0, z = 0, y = -Infinity; for (let v = v0; v < v0 + vn; v++) { x += g.pos[3 * v]; z += g.pos[3 * v + 2]; y = Math.max(y, g.pos[3 * v + 1]); } return [x / vn, y, z / vn]; })();
    return c ? { id: c.id, pisos: c.pisos, posicion_m: posicion, suelo_centro_sobre_min_m: c.sueloCentro - c.suelo, suelo_max_sobre_min_m: c.sueloMax - c.suelo, regla: c.techoRegla,
      techo: { malla: c.material, tri_desde: c.rango.techo.t[0], tri_n: c.rango.techo.t[1] }, muro: { malla: 'muros', tri_desde: c.rango.muro.t[0], tri_n: c.rango.muro.t[1] } } : null;
  })();
  const mallasBase = [['terreno', terr.g], ['muros', grupos.muro], ...(grupos['muro-afuera']?.idx.length ? [['muros-afuera', grupos['muro-afuera']]] : []),
    ...Object.entries(grupos).filter(([k, g]) => k !== 'muro' && k !== 'muro-afuera' && g.idx.length)];
  const triangulos = mallasBase.reduce((a, [, g]) => a + g.idx.length / 3, 0);
  const porFuente = {};
  for (const [n, g] of mallasBase) { const f = fuenteDe(n); porFuente[f] = (porFuente[f] || 0) + g.idx.length / 3; }

  // GLB
  fs.mkdirSync(SALIDA, { recursive: true });
  const t6 = performance.now();
  const glbRuta = path.join(SALIDA, `${zona.id}.glb`);
  const extras = {
    copyright: zona.conGlo30 ? COPYRIGHT_RELIEVE : COPYRIGHT,
    asset: { creditos: creditosZona, licencia: licenciaZona, rotulo: rotulo(null).join(' · '), independencia: 'Bogotwin es un proyecto independiente.' },
    escena: {
      zona: zona.id, nombre: zona.nombre, escala: zona.escala, base_m: [zona.Wm * zona.s, zona.Hm * zona.s], tamano_real_m: zona.tamano_m,
      centro_lonlat: zona.centro, caja_lonlat: zona.caja, norte: '-Z', piso_m: PISO_M, falda_m: FALDA_M, barra_m: zona.barra_m || 100,
      alturas: zona.rotulo_alturas || 'Alturas a 3 m por piso', pisos_min: zona.pisos_min || 1,
      cerros: vivo, edificios_muestra: muestra,
      hitos: hitos.map((h) => ({ id: h.id, alto_m: h.alto, origenY: h.origenY, malla: 'hito-' + h.id })),
      ...(esLoc ? { localidad: { numero: zona.numero, nombre: zona.nombre, nivel: zona.nivel, umbral_pisos: umbralFinal }, corte: CORTE.id, mas_alta: masAlta } : {}),
      ...(zona.pieza ? { pieza: { rompecabezas: zona.rompecabezas, numero: zona.numero, columna: zona.columna, fila: zona.fila, columnas: ZONAS.rompecabezas.columnas, filas: ZONAS.rompecabezas.filas, pieza_m: ZONAS.rompecabezas.pieza_m, cota_base_m: hbase } } : {}),
    },
  };
  let glbBytes = await escribirGlb(mallasBase, fs.readFileSync(path.join(carpeta, vivoNombre)), extras, glbRuta, esLoc ? 'image/webp' : 'image/jpeg');
  // Si el GLB pasa de 6 MB, la textura del GLB baja a 3072 px (SINTESIS-LOCALIDADES.md §1.3)
  let texturaGlbRespaldo = false;
  if (esLoc && glbBytes > TOPES.glb_bytes) {
    atlasSal = escribirAtlas(ZONAS.topes_localidades.textura_glb_lado_respaldo / ZONAS.topes_localidades.textura_usdz_lado);
    glbBytes = await escribirGlb(mallasBase, fs.readFileSync(path.join(carpeta, vivoNombre)), extras, glbRuta, 'image/webp');
    texturaGlbRespaldo = true;
  }
  tiempos.glb = performance.now() - t6;

  // USDZ por momento
  const t7 = performance.now();
  const usdz = [];
  for (const m of momentos) {
    const mallas = new Map([['terreno', terr.g], ['muros', grupos.muro]]);
    if (grupos['muro-afuera']?.idx.length) mallas.set('muros-afuera', grupos['muro-afuera']);
    for (const [k, g] of Object.entries(grupos)) if (k.startsWith('hito-') && g.idx.length) mallas.set(k, g);
    // techos repartidos entre sol y sombra
    const techos = new Map();
    for (const [i, p] of cons.piezas.entries()) {
      if (!p.rango) continue;
      const clave = p.material + (m.techosSombra.has(i) ? '-sombra' : '');
      if (!techos.has(clave)) techos.set(clave, grupo());
      const src = grupos[p.material], dst = techos.get(clave), [v0, vn] = p.rango.techo.v, [q0, qn] = p.rango.techo.t, k0 = dst.pos.length / 3;
      for (let v = v0; v < v0 + vn; v++) { dst.pos.push(src.pos[3 * v], src.pos[3 * v + 1], src.pos[3 * v + 2]); dst.nor.push(src.nor[3 * v], src.nor[3 * v + 1], src.nor[3 * v + 2]); }
      for (let q = 3 * q0; q < 3 * (q0 + qn); q++) dst.idx.push(src.idx[q] - v0 + k0);
    }
    for (const [k, g] of [...techos].sort()) mallas.set(k, g);
    const dir = path.join(carpeta, `usd-${m.id}`);
    fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir);
    fs.copyFileSync(path.join(carpeta, `atlas-${m.id}.jpg`), path.join(dir, 'textura.jpg'));
    const texto = rotulo(m).join(' · ');
    escribirUsda(mallas, (n) => n === 'terreno' ? 'piso' : n === 'muros' ? 'muro' : n === 'muros-afuera' ? 'afuera' : n.startsWith('hito') ? materialHito(grupos)(n) : n, 'textura.jpg', {
      nombre: `${zona.nombre}, ${m.texto}`,
      capa: { creditos: creditosZona, licencia: licenciaZona, rotulo: texto, escala: `1:${zona.escala}`, momento: `${m.fecha} ${m.hora} (hora de Bogotá)`,
        sombra: 'Sombra del sol horneada en la textura del piso y en los techos; cielo despejado supuesto', generador: 'Bogotwin pipelines/ar-mesa/generar.mjs' },
    }, path.join(dir, 'modelo.usda'));
    const sal = path.join(SALIDA, `${zona.id}-${m.id}.usdz`);
    const chk = execFileSync('bash', [path.join(AQUI, 'empacar.sh'), dir, sal], { encoding: 'utf8' });
    usdz.push({ momento: m.id, archivo: path.basename(sal), bytes: fs.statSync(sal).size, sha256: shaArchivo(sal),
      triangulos: [...mallas.values()].reduce((a, g) => a + g.idx.length / 3, 0), usdchecker: chk.trim().split('\n').slice(-1)[0],
      techos_a_la_sombra: m.techosSombra.size, textura: atlasSal[`atlas-${m.id}.jpg`], sol: m.sol, vector_sombra: m.vector, rotulo: texto });
  }
  tiempos.usdz = performance.now() - t7;

  // Prueba de variantes (solo donde zonas.json lo pide): kit de aparato, no la página.
  let variantes = null;
  if (zona.variantes) {
    const dir = path.join(carpeta, 'usd-variantes');
    fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir);
    const base = new Map([['terreno', terr.g], ['muros', grupos.muro]]);
    if (grupos['muro-afuera']?.idx.length) base.set('muros-afuera', grupos['muro-afuera']);
    for (const [k, g] of Object.entries(grupos)) if (k.startsWith('hito-') && g.idx.length) base.set(k, g);
    const techos = grupo(), caras = [];   // caras[i] = [índice de pieza, primera cara, n caras]
    for (const [i, p] of cons.piezas.entries()) {
      if (!p.rango) continue;
      const src = grupos[p.material], [v0, vn] = p.rango.techo.v, [q0, qn] = p.rango.techo.t, k0 = techos.pos.length / 3, f0 = techos.idx.length / 3;
      for (let v = v0; v < v0 + vn; v++) { techos.pos.push(src.pos[3 * v], src.pos[3 * v + 1], src.pos[3 * v + 2]); techos.nor.push(src.nor[3 * v], src.nor[3 * v + 1], src.nor[3 * v + 2]); }
      for (let q = 3 * q0; q < 3 * (q0 + qn); q++) techos.idx.push(src.idx[q] - v0 + k0);
      caras.push([i, f0, qn]);
    }
    const ms = momentos.map((m) => {
      const subsets = new Map();
      for (const [i, f0, n] of caras) {
        const k = cons.piezas[i].material + (m.techosSombra.has(i) ? '-sombra' : '');
        if (!subsets.has(k)) subsets.set(k, []);
        for (let f = f0; f < f0 + n; f++) subsets.get(k).push(f);
      }
      fs.copyFileSync(path.join(carpeta, `atlas-${m.id}.jpg`), path.join(dir, `textura-${m.id}.jpg`));
      return { id: m.id, textura: `textura-${m.id}.jpg`, subsets };
    });
    escribirUsdaVariantes(base, techos, ms, (n) => n === 'terreno' ? 'piso' : n === 'muros' ? 'muro' : n === 'muros-afuera' ? 'afuera' : n.startsWith('hito') ? materialHito(grupos)(n) : n, {
      nombre: `${zona.nombre}, cuatro momentos`,
      capa: { creditos: creditosZona, licencia: licenciaZona, rotulo: rotulo(null).join(' · '), escala: `1:${zona.escala}`, momentos: MOMS.map((m) => `${m.fecha} ${m.hora}`).join(', '),
        sombra: 'Variantes «momento»: la sombra del sol de cada momento horneada en la textura del piso y en los techos; cielo despejado supuesto', generador: 'Bogotwin pipelines/ar-mesa/generar.mjs (prueba de variantes, kit de aparato)' },
    }, path.join(dir, 'modelo.usda'));
    const sal = path.join(SALIDA, `${zona.id}-variantes.usdz`);
    const chk = execFileSync('bash', [path.join(AQUI, 'empacar.sh'), '--variantes', dir, sal], { encoding: 'utf8' });
    variantes = { archivo: path.basename(sal), bytes: fs.statSync(sal).size, sha256: shaArchivo(sal), usdchecker: chk.trim().split('\n').slice(-1)[0], momentos: ms.map((m) => m.id), destino: 'kit de aparato (site/ar/prueba-aparato.html), no la página ni el release' };
  }
  tiempos.total = performance.now() - t0;

  const vista = path.join(RAIZ, 'site', 'ar', 'vista', `${zona.id}.jpg`);
  fs.mkdirSync(path.dirname(vista), { recursive: true });
  execFileSync('sips', ['-Z', '480', '-s', 'format', 'jpeg', '-s', 'formatOptions', '55', path.join(carpeta, esLoc ? `atlas-${(MOMS[1] || MOMS[0]).id}.jpg` : 'atlas-vivo.jpg'), '--out', vista], { stdio: 'ignore' });
  // la tira de papel con la paleta de los hitos es del atlas: en la miniatura sobra
  if (paleta) execFileSync(process.env.PYTHON || 'python3', ['-c', 'import sys\nfrom PIL import Image\nim = Image.open(sys.argv[1]); im.load()\nim.crop((0, 0, im.width, int(im.height * float(sys.argv[2])) - 1)).save(sys.argv[1], quality=60)', vista, String((altoPiso + altoFranja) / atlasInfo.altoTotal)]);

  // Procedencia propia de las localidades
  function localidadProc() {
    const enHito = cons.piezas.filter((p) => hitos.some((h) => enAnillo(h.contorno, p.centro[0], p.centro[1]))).length;
    const af = cons.piezas.filter((p) => p.afuera);
    Object.assign(cons, { piezas_en_hitos: enHito, afuera: af.length, afuera_pisos_min: af.length ? Math.min(...af.map((p) => p.pisos)) : null });
    return {
      tipo: 'localidad', localidad: { numero: zona.numero, codigo: zona.codigo, nombre: zona.nombre, nivel: zona.nivel,
        ...(zona.recorte ? { de: zona.localidad, mitad: zona.mitad, recorte: zona.recorte, limite: JSON.parse(fs.readFileSync(limiteDe(zona), 'utf8')).features[0].properties } : {}),
        ...(zona.pieza ? { pieza: { rompecabezas: zona.rompecabezas, columna: zona.columna, fila: zona.fila, lugar: zona.lugar, cota_base_m: hbase, cortar_borde: true } } : {}) },
      corte: procedenciaCorte(), duckdb: versionDuckdb(),
      generalizacion: { escalera: cons.historia, elegido: cons.generalizacion.peldano, parametros_m: cons.generalizacion.parametros_m, resumen: cons.generalizacion.resumen,
        manzanas_fuera: cons.generalizacion.manzanas_fuera ?? null,
        receta: ['pipelines/ar-mesa/generalizar.sql', 'pipelines/ar-mesa/regularizar.mjs', 'pipelines/ar-mesa/generalizar-separar.sql', 'pipelines/ar-mesa/generalizar-cerrar.sql'], ms: cons.generalizacion.ms,
        triangulos_estimados: cons.triEst, triangulos_construcciones: cons.triCons },
      techos: cons.color,
    };
  }
  const locProc = esLoc ? localidadProc() : {};
  return {
    zona: zona.id, nombre: zona.nombre, escala: zona.escala, zoom_catastro: esLoc ? null : zona.zoom_catastro, caja_lonlat: zona.caja, tamano_m: zona.tamano_m,
    base_m: [caja.max[0] - caja.min[0], caja.max[2] - caja.min[2]], alto_m: caja.max[1], hbase, terreno: { ...ter.info, min: hmin, max: hmax, archivo: ter.archivo,
      triangulos: terr.triTerreno, error_simplificacion_mm: +(terr.errorSimplificacion * 1000).toFixed(3) },
    construcciones: { teselas: cons.teselas, objetos: cons.objetos, objetos_mvt_js: cons.conMvt, piezas: cons.piezas.length, cajas_de_hitos_quitadas: cons.quitados, cajas_de_hitos_en_el_modelo: cajasHitoEnModelo,
      limpieza: cons.limpieza, simplificacion: cons.simplificacion, medianeras: cons.medianeras, techo_de_z15: cons.techoDeZ15 || null, techo_por_ladera: cons.piezas.filter((p) => p.techoRegla === 'ladera').length,
      sin_techo_no_dibujadas: cons.piezas.filter((p) => p.sinTecho).length,
      pisos_max: Math.max(...cons.piezas.map((p) => p.pisos)), alto_max_m: +Math.max(...cons.piezas.map((p) => p.techoM - p.sueloCentro)).toFixed(1),
      techo_por_ladera_mas_de_1m: cons.piezas.filter((p) => p.techoM - (p.sueloCentro + p.alto) > 1).length, revision: revisionGeometrica,
      peticiones_teselas_construcciones: PETICIONES.construcciones - peticiones0,
      ...(esLoc ? { origen: [...new Set(cons.piezas.map((p) => p.origen))], piezas_en_hitos: cons.piezas_en_hitos ?? null, afuera: cons.afuera ?? null, afuera_pisos_min: cons.afuera_pisos_min ?? null,
        triangulos_construcciones: cons.triCons, triangulos_estimados: cons.triEst } : {}) },
    hitos: hitos.map(({ contorno, ocultar, caras, altoCuerpo, ...h }) => ({ ...h, ids_quitados: ocultar.length })),
    orto: ortoFin, triangulos, triangulos_por_fuente: porFuente,
    glb: { archivo: path.basename(glbRuta), bytes: glbBytes, sha256: shaArchivo(glbRuta), textura: atlasSal[vivoNombre], textura_respaldo_3072: texturaGlbRespaldo },
    ...locProc,
    usdz, rotulo_vivo: rotulo(null).join(' · '), ...(variantes ? { variantes } : {}),
    tiempos_ms: Object.fromEntries(Object.entries(tiempos).map(([k, v]) => [k, Math.round(v)])),
    memoria_mb: Math.round(process.memoryUsage().rss / 1048576),
  };
}

// Rejilla de horizonte para el sol en vivo (Android y Mac): ángulos en nodos cada 100 m alineados
// con la caja, cuantizados a un byte como HZN2 (255 = sin dato). escena.js arma con eso el campo
// de horizonte.alfas() sin bajar los 219 KB del horizonte entero.
function campoVivo(zona, consultarEn, paso) {
  const nx = Math.round(zona.Wm / paso) + 1, ny = Math.round(zona.Hm / paso) + 1;
  let az = null; const filas = [];
  let lo = Infinity, hi = -Infinity;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const [lon, lat] = zona.deM(-zona.Wm / 2 + (zona.Wm * i) / (nx - 1), zona.Hm / 2 - (zona.Hm * j) / (ny - 1));
    const p = consultarEn(lon, lat);
    if (p) { az = az || Array.from(p.az); for (const v of p.hz) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }
    filas.push(p ? Array.from(p.hz) : null);
  }
  const nd = az.length, tam = nx * ny, escH = (hi - lo) / 254 || 1;
  const q = new Uint8Array(nd * tam);
  for (let i = 0; i < tam; i++) for (let d = 0; d < nd; d++) q[d * tam + i] = filas[i] ? Math.round((filas[i][d] - lo) / escH) : 255;
  return { nx, ny, paso_m: paso, az, escala: escH, desplazamiento: lo, datos: Buffer.from(q).toString('base64'),
    nota: 'Ángulo del horizonte (grados) = byte × escala + desplazamiento; 255 = sin dato. Orden: dirección, fila (de norte a sur), columna (de oeste a este). Fuente: horizonte-bogota.hzn.gz publicado (MDT 2025 SDP/UAECD, CC BY 4.0; fuera del Distrito, Copernicus DEM GLO-30: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30).' };
}

// ── Principal ─────────────────────────────────────────────────────────────
const pedidas = process.argv.slice(2);
const entradas = {
  catastro: entradaPublicada('catastro-pisos-bogota.pmtiles'),
  horizonte: entradaPublicada('horizonte-bogota.hzn.gz'),
  ortoCerros: entradaPublicada('orto-cerros-bogota.pmtiles'),
  ortoLejos: entradaPublicada('orto-lejos-bogota.pmtiles'),
  ortoUrbana: entradaLocal(path.join(SALIDA_MAPA, 'orto-urbana-bogota.pmtiles'), 'Ortoimagen urbana IDECA 2025, z16 a z18, copia local de mapa-base (la publicada va partida en 8 archivos; esta no se comparó byte a byte con ellos)'),
  fuente: entradaLocal(path.join(ENTRADA, 'NotoSans-Medium.ttf'), 'Noto Sans Medium, SIL Open Font License 1.1 (notofonts/notofonts.github.io), para el rótulo'),
};
const resultados = [];
// (las de localidades_en_espera solo si se piden por su id: así se arma el modelo de una que ya pasa la puerta
// antes de subirla a bogotwin-mesa, sin que entre a la página)
// (las piezas del rompecabezas, solo si se piden: «rompecabezas» las arma todas, o una por su id)
const PIEZAS = piezasDe(ZONAS);
if (pedidas.includes('rompecabezas')) pedidas.splice(pedidas.indexOf('rompecabezas'), 1, ...PIEZAS.map((p) => p.id));
const TODAS = [...ZONAS.zonas, ...ZONAS.localidades.map((l) => ({ ...l, tipo: 'localidad' })),
  ...(ZONAS.localidades_en_espera || []).filter((l) => pedidas.includes(l.id)).map((l) => ({ ...l, tipo: 'localidad' })),
  ...PIEZAS.filter((p) => pedidas.includes(p.id))];
for (const z of TODAS.filter((z) => !pedidas.length || pedidas.includes(z.id))) {
  let r = await generarZona(z, entradas);
  const T = z.tipo === 'localidad' ? ZONAS.topes_localidades : ZONAS.topes;
  const pasa = (x) => x.glb.bytes <= T.glb_bytes && x.usdz.every((u) => u.bytes <= (z.usdz_bytes || T.usdz_bytes)) && x.triangulos <= T.triangulos;
  if (!pasa(r) && z.zoom_catastro_respaldo) {
    const antes = { zoom: r.zoom_catastro, glb: r.glb.bytes, usdz_max: Math.max(...r.usdz.map((u) => u.bytes)), triangulos: r.triangulos };
    console.log(`${z.id}: z${z.zoom_catastro} se pasa de un tope (${JSON.stringify(antes)}); se rehace con z${z.zoom_catastro_respaldo}`);
    r = await generarZona(z, entradas, z.zoom_catastro_respaldo);
    r.respaldo = { motivo: 'z' + antes.zoom + ' pasaba un tope', antes };
  }
  r.cumple_topes = pasa(r);
  resultados.push(r);
  fs.mkdirSync(SITIO_MODELOS, { recursive: true });
  for (const f of [r.glb.archivo, ...r.usdz.map((u) => u.archivo), ...(r.variantes ? [r.variantes.archivo] : [])]) fs.copyFileSync(path.join(SALIDA, f), path.join(SITIO_MODELOS, f));
  console.log(`${r.zona}: GLB ${r.glb.bytes} B · USDZ máx ${Math.max(...r.usdz.map((u) => u.bytes))} B · ${r.triangulos} triángulos · ${r.tiempos_ms.total} ms`);
}

// Procedencia: se conserva lo de las zonas que no se rehicieron.
const procRuta = path.join(AQUI, 'procedencia.json');
const CONOCIDAS = [...ZONAS.zonas, ...ZONAS.localidades, ...(ZONAS.localidades_en_espera || []), ...PIEZAS];
const previa = fs.existsSync(procRuta) ? JSON.parse(fs.readFileSync(procRuta, 'utf8')) : { zonas: [] };
const zonasProc = [...previa.zonas.filter((z) => !resultados.some((r) => r.zona === z.zona)), ...resultados]
  .filter((z) => CONOCIDAS.some((t) => t.id === z.zona))
  .sort((a, b) => CONOCIDAS.findIndex((z) => z.id === a.zona) - CONOCIDAS.findIndex((z) => z.id === b.zona));
const pkg = JSON.parse(fs.readFileSync(path.join(AQUI, 'package.json'), 'utf8'));
const proc = {
  _nota: 'Escrito por pipelines/ar-mesa/generar.mjs. Los modelos no van a git: se publican en un release y pages.yml los comprueba contra publicadas.json.',
  generado: new Date().toISOString(),
  script: { archivos: Object.fromEntries(['generar.mjs', 'generalizar.mjs', 'generalizar.sql', 'regularizar.mjs', 'generalizar-separar.sql', 'generalizar-cerrar.sql', 'generalizar-juntar.sql', 'generalizar-salida.sql', 'cajas.sql', 'rompecabezas.mjs', 'sombras.mjs', 'textura.py', 'empacar.sh', 'zonas.json', 'nombres.json', 'package.json'].map((f) => [f, shaArchivo(path.join(AQUI, f))])),
    node: process.version, dependencias: pkg.devDependencies, usd: (() => { try { return execFileSync('usdcat', ['--version'], { encoding: 'utf8' }).trim(); } catch { return 'usdcat, usdzip y usdchecker de macOS (/usr/bin)'; } })() },
  entradas: Object.fromEntries(Object.entries(entradas).map(([k, v]) => [k, { ...v, ruta: path.relative(RAIZ, v.ruta).startsWith('..') ? v.ruta.replace(process.env.HOME, '~') : path.relative(RAIZ, v.ruta) }])),
  hitos_catalogo: { archivo: 'site/hitos/catalogo.json', sha256: shaArchivo(path.join(RAIZ, 'site', 'hitos', 'catalogo.json')) },
  creditos: CREDITOS, copyright_glb: COPYRIGHT, copyright_glb_con_glo30: COPYRIGHT_RELIEVE,
  fuera_del_modelo: 'OSM (ODbL), TransMilenio (CC BY-SA), árboles, capas de color, ventanas, persona y cielo: no se abren ni se incluyen.',
  supuestos: ['Alto de cada construcción = pisos × 3 m (como el visor).', 'Los muros bajan 6 m bajo el punto más bajo de la huella para no flotar en la ladera.',
    'Sombra horneada sobre suelo plano y con cielo despejado; no se pinta sobre las fachadas.', 'Hitos modelados por Bogotwin a partir de la huella y un alto con fuente pública: ilustrativos.'],
  zonas: zonasProc,
};
// Ninguna ruta de la máquina local sale en el archivo (va a git): la carpeta de usuario se escribe ~.
fs.writeFileSync(procRuta, JSON.stringify(proc, null, 1).split(process.env.HOME).join('~') + '\n');
console.log('\nprocedencia.json escrita');
