'use strict';
// node catalogar.js <carpeta de exportar.py> <carpeta con las teselas> [hito ...]
// Copia los modelos a site/hitos, escribe su procedencia y su entrada en catalogo.json. Reemplaza la entrada si ya estaba.
const fs = require('fs'), path = require('path');
const { idsBajo } = require('../catastro-ids'), { envolvente } = require('../modelar'), { abrir } = require('../../../pruebas/pmtiles-leer');
const [exp, teselas, ...solo] = process.argv.slice(2), SITIO = path.join(__dirname, '../../../site/hitos'), RAD = Math.PI / 180, K = 6378137 * RAD;
// Los apuntes de trabajo de la ficha no se publican.
const publica = (a) => { if (!a) return a; const { conflictos, ...o } = a; return o; };
const FECHA = '2026-12-27', CC = { nombre: 'CC BY 4.0', url: 'https://creativecommons.org/licenses/by/4.0/deed.es' };
const pisos = abrir(path.join(teselas, 'catastro-pisos-bogota.pmtiles')), osm = abrir(path.join(teselas, 'osm-3d-bogota.pmtiles'));
const cf = path.join(SITIO, 'catalogo.json'), cat = JSON.parse(fs.readFileSync(cf, 'utf8'));
const r1 = (v) => Math.round(v * 10) / 10, coma = (v) => String(v).replace('.', ',');
for (const f of fs.readdirSync(exp).filter((x) => x.endsWith('.info.json')).sort()) {
  const id = f.replace('.info.json', ''); if (solo.length && !solo.includes(id)) continue;
  if (id === 'virgilio-barco') continue;   // se queda la fotogrametría que ya estaba: es el edificio real
  const n = JSON.parse(fs.readFileSync(path.join(exp, f), 'utf8')), [lon0, lat0] = n.origen, kx = K * Math.cos(lat0 * RAD);
  const cerca = n.cerca.triangulos > n.lejos.triangulos, [x0, y0, x1, y1] = n.caja, d = n.datos;
  for (const a of [id + '.glb.gz', ...(cerca ? [id + '-cerca.glb.gz'] : [])]) fs.copyFileSync(path.join(exp, a), path.join(SITIO, a));
  const huella = n.anillos.map((r) => [r.map(([x, y]) => [lon0 + x / kx, lat0 + y / K])]);
  const ocultar = { cerca: idsBajo(pisos, 16, huella, 'centro').ids, lejos: [...new Set([14, 15].flatMap((z) => idsBajo(pisos, z, huella, 'cubre', 0.7).ids))].sort((a, b) => a - b), osm: idsBajo(osm, 16, huella, 'centro', null, 'partes', 'id_osm').ids };
  // Las construcciones propias del hito se esconden siempre, aunque su centro caiga fuera de ellas (plantas en media luna).
  ocultar.cerca = [...new Set([...ocultar.cerca, ...n.huellas])].sort((a, b) => a - b);
  ocultar.osm = [...new Set([...ocultar.osm, ...(n.ocultar_osm || [])])].sort();
  // Sin huella en Catastro, la planta es de OpenStreetMap: cambia el crédito y su licencia.
  const deOsm = !n.huellas.length && /OpenStreetMap/.test(d.procedencia || '');
  if (!deOsm && !/Catastro/.test(d.procedencia || '')) throw new Error(id + ': la procedencia no dice de dónde sale la planta');
  const planta = deOsm ? '© colaboradores de OpenStreetMap (planta, ODbL 1.0)' : 'UAECD, Catastro Bogotá';
  // Un piso plano (cancha, pista) es parte del hito aunque Catastro solo dibuje las tribunas.
  const cont = envolvente([...n.anillos.flat(), ...(n.suelo || []).filter((q) => q.length < 3).map(([x, y]) => [x * 1.05, y * 1.05])].map(([x, y]) => [r1(x), r1(y)]));
  d.arquitectura = publica(d.arquitectura);
  const pr = d.procedencia || '', parte = (a, b) => (pr.split(a + ':')[1] || '').split(b + ':')[0].trim().replace(/[;,]\s*$/, '');
  const medida = ['medida', 'citada'].includes(d.altura_tipo), sup = [parte('DEDUCIDO', 'SUPUESTO'), parte('SUPUESTO', '\u0000')].filter(Boolean);
  const commons = n.fotos.filter((f) => f.startsWith('File:')), otras = n.fotos.filter((f) => !f.startsWith('File:')).map((f) => f.replace(/ \(referencia, no Commons\)/, ''));
  const proc = { hito: n.nombre, archivo: id + '.glb.gz', ...(cerca ? { archivo_cerca: id + '-cerca.glb.gz' } : {}), fecha: FECHA, autor: 'Bogotwin (modelado en Blender por código: pipelines/hitos/piloto)', licencia: CC,
    atribucion: deOsm ? 'Bogotwin, a partir de la planta de © colaboradores de OpenStreetMap (ODbL 1.0)' : 'Bogotwin, a partir de la huella de UAECD, Catastro Bogotá (CC BY 4.0)', tipo: 'modelado a partir de huella y fotos (supuesto ilustrativo, no medido)', arquitectura: d.arquitectura, patrimonio: d.patrimonio,
    fuentes: [deOsm ? { que: 'Planta', de: '© colaboradores de OpenStreetMap', licencia: 'ODbL 1.0', url: 'https://www.openstreetmap.org/copyright' } : { que: 'Huella', de: 'UAECD, Catastro Bogotá, construcciones (CONST_V2)' + (n.huellas.length ? ', ' + n.huellas.join(', ') : ''), licencia: 'CC BY 4.0', url: 'https://datosabiertos.bogota.gov.co/' }, { que: 'Medido o citado', de: parte('MEDIDO', 'DEDUCIDO') }],
    supuestos: ['Deducido de fotos: ' + sup[0], ...(sup[1] ? ['Supuesto: ' + sup[1]] : [])], referencias_visuales: 'Fotos consultadas solo para mirar la forma; ninguna va dentro del modelo.' + (commons.length ? ' De Wikimedia Commons: ' + commons.join('; ') + '.' : '') + (otras.length ? ' De otras páginas: ' + otras.join('; ') + '.' : commons.length ? '' : ' Son las de las páginas citadas arriba.'),
    cambios: 'Huella simplificada; sombra de los rincones en el color de cada vértice; sin texturas.', origen: { lon: lon0, lat: lat0, ejes: 'x este, y arriba, z sur, en metros; y = 0 en el suelo' },
    triangulos: n.lejos.triangulos, vertices: n.lejos.vertices, bytes: n.lejos.bytes, ...(cerca ? { triangulos_cerca: n.cerca.triangulos, bytes_cerca: n.cerca.bytes } : {}) };
  fs.writeFileSync(path.join(SITIO, id + '.procedencia.json'), JSON.stringify(proc, null, 1) + '\n');
  const e = { id, nombre: n.nombre, lon: lon0, lat: lat0, glb: `hitos/${id}.glb.gz`, bytes: n.lejos.bytes, triangulos: n.lejos.triangulos, ...(cerca ? { cerca: { glb: `hitos/${id}-cerca.glb.gz`, bytes: n.cerca.bytes, triangulos: n.cerca.triangulos } } : {}),
    alto: n.alto, altoTexto: `${coma(medida && d.altura_m || Math.round(n.alto))} m (${medida ? 'de fuente' : 'aproximado, sin medir'})`, altos: [medida ? { que: 'Alto', valor: coma(d.altura_m || n.alto) + ' m', tipo: 'de_fuente', de: d.altura_fuente || parte('MEDIDO', 'DEDUCIDO') } : { que: 'Alto', valor: coma(Math.round(n.alto)) + ' m', tipo: 'supuesto' }],
    tipo: 'modelado', fuente: deOsm ? 'Bogotwin, con la planta de ' + planta : 'Bogotwin, con la huella de ' + planta, licencia: CC, procedencia: `hitos/${id}.procedencia.json`, contorno: cont, ...(n.suelo && n.suelo.length ? { sueloEn: n.suelo } : {}), ocultar, sombra: n.sombra, arquitectura: d.arquitectura };
  // Si lo más alto es una pieza aparte (torres de luz, una cruz), el texto dice las dos alturas.
  if (d.altura_que) {
    const a = coma(d.altura_m), b = Math.round(n.alto), de = d.altura_fuente || parte('MEDIDO', 'DEDUCIDO');
    e.altoTexto = `${a} m${medida ? ' (de fuente)' : ''}, y ${b} m con ${d.altura_que} (aproximado, sin medir)`;
    e.altos = [medida ? { que: 'Alto', valor: a + ' m', tipo: 'de_fuente', de } : { que: 'Alto', valor: a + ' m', tipo: 'supuesto' }, { que: 'Con ' + d.altura_que, valor: b + ' m', tipo: 'supuesto' }];
  }
  if (!ocultar.cerca.length && !ocultar.lejos.length) e.sinCaja = true;
  const i = cat.hitos.findIndex((x) => x.id === id); if (i >= 0) cat.hitos[i] = e; else cat.hitos.push(e);
  console.log(id.padEnd(22), 'lejos', e.bytes, '· cerca', n.cerca.bytes, '· oculta', ocultar.cerca.length, ocultar.lejos.length, ocultar.osm.length, '· sombras', n.sombra.length, '· centro a', Math.round(Math.hypot((x0 + x1) / 2, (y0 + y1) / 2)), 'm');
}
for (const h of cat.hitos) if (h.arquitectura) h.arquitectura = publica(h.arquitectura);
// Un hito por renglón: pesa la mitad y se compara bien en git.
fs.writeFileSync(cf, JSON.stringify({ ...cat, hitos: 0 }, null, 1).replace('"hitos": 0', () => '"hitos": [\n' + cat.hitos.map((h) => JSON.stringify(h)).join(',\n') + '\n]') + '\n');
