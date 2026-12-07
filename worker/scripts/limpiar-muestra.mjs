// Arma muestras de positions.pb SIN placas ni códigos de bus para las pruebas del Worker.
//
// Uso: node scripts/limpiar-muestra.mjs <salida-prefijo> <foto1.pb> [<foto2.pb> …]
//
// Lee fotos reales de https://gtfs.transmilenio.gov.co/positions.pb y escribe una copia que
// solo trae lo que usa src/gtfsrt.ts: hora del encabezado y, por vehículo, route_id, lat, lon y
// su marca de tiempo. El id de cada vehículo se cambia por un número de orden («v1», «v2»…),
// el mismo en todas las fotos de una corrida, para poder probar el emparejamiento. El id
// real, la placa, la etiqueta, el trip_id y el id de la entidad no se copian; el id real solo
// vive en la memoria de este script mientras corre.
import fs from 'node:fs';

const [prefijo, ...fotos] = process.argv.slice(2);
if (!prefijo || !fotos.length) { console.error('uso: node scripts/limpiar-muestra.mjs <salida-prefijo> <foto.pb>…'); process.exit(2); }

function leer(buf) {
  let pos = 0;
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength), td = new TextDecoder();
  const vi = () => { let r = 0, s = 0, b; do { b = buf[pos++]; r += (b & 0x7f) * 2 ** s; s += 7; } while (b & 0x80); return r; };
  const salta = (w) => { if (w === 0) vi(); else if (w === 1) pos += 8; else if (w === 2) { const l = vi(); pos += l; } else if (w === 5) pos += 4; };
  const str = () => { const l = vi(); const s = td.decode(buf.subarray(pos, pos + l)); pos += l; return s; };
  let hora = 0; const veh = [];
  while (pos < buf.length) {
    const k = vi(), f = k >>> 3, w = k & 7;
    if (f === 1 && w === 2) { const fin = pos + vi(); while (pos < fin) { const k2 = vi(); if (k2 >>> 3 === 3) hora = vi(); else salta(k2 & 7); } }
    else if (f === 2 && w === 2) {
      const fin = pos + vi();
      while (pos < fin) {
        const k2 = vi();
        if (k2 >>> 3 !== 4) { salta(k2 & 7); continue; }
        const f3 = pos + vi(); const v = { ruta: '', lat: 0, lon: 0, ts: 0, id: '' };
        while (pos < f3) {
          const k3 = vi(), c3 = k3 >>> 3, w3 = k3 & 7;
          if (c3 === 1 && w3 === 2) { const f4 = pos + vi(); while (pos < f4) { const k4 = vi(); if (k4 >>> 3 === 5) v.ruta = str(); else salta(k4 & 7); } }
          else if (c3 === 2 && w3 === 2) { const f4 = pos + vi(); while (pos < f4) { const k4 = vi(), c4 = k4 >>> 3; if ((c4 === 1 || c4 === 2) && (k4 & 7) === 5) { const x = dv.getFloat32(pos, true); pos += 4; if (c4 === 1) v.lat = x; else v.lon = x; } else salta(k4 & 7); } }
          else if (c3 === 5 && w3 === 0) v.ts = vi();
          else if (c3 === 8 && w3 === 2) { const f4 = pos + vi(); while (pos < f4) { const k4 = vi(); if (k4 >>> 3 === 1) v.id = str(); else salta(k4 & 7); } }
          else salta(w3);
        }
        veh.push(v);
      }
    } else salta(w);
  }
  return { hora, veh };
}

// Codificador mínimo.
const varint = (n) => { const o = []; while (n > 127) { o.push((n % 128) | 128); n = Math.floor(n / 128); } o.push(n); return o; };
const llave = (c, w) => varint(c * 8 + w);
const bytes = (c, b) => [...llave(c, 2), ...varint(b.length), ...b];
const texto = (c, s) => bytes(c, [...new TextEncoder().encode(s)]);
const f32 = (c, x) => { const b = new Uint8Array(4); new DataView(b.buffer).setFloat32(0, x, true); return [...llave(c, 5), ...b]; };
const ent = (c, n) => [...llave(c, 0), ...varint(n)];

const numero = new Map();
fotos.forEach((ruta, i) => {
  const { hora, veh } = leer(new Uint8Array(fs.readFileSync(ruta)));
  const partes = [...bytes(1, [...texto(1, '2.0'), ...ent(2, 0), ...ent(3, hora)])];
  veh.forEach((v, j) => {
    if (!numero.has(v.id)) numero.set(v.id, numero.size + 1);
    const vp = [...bytes(1, texto(5, v.ruta)), ...bytes(2, [...f32(1, v.lat), ...f32(2, v.lon)]), ...ent(5, v.ts), ...bytes(8, texto(1, 'v' + numero.get(v.id)))];
    partes.push(...bytes(2, [...texto(1, 'e' + (j + 1)), ...bytes(4, vp)]));
  });
  const salida = `${prefijo}-${i + 1}.pb`;
  fs.writeFileSync(salida, Uint8Array.from(partes));
  console.log(`${salida}: ${veh.length} vehículos, hora ${hora}, ${partes.length} B`);
});
