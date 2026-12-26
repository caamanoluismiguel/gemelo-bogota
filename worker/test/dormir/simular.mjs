// El objeto de los buses cuando Cloudflare lo saca de la memoria a los 10 s sin eventos. No instala
// nada: corre el código de src/buses.ts con un almacenamiento y un reloj de mentira.
//   node worker/test/dormir/simular.mjs .        (Node 22.18 o más nuevo, desde la raíz del repo)
import { register } from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
register('./hook.mjs', import.meta.url);
const raiz = path.resolve(process.argv[2] ?? '.');
const M = await import(path.join(raiz, 'worker/src/buses.ts'));
const dir = path.join(raiz, 'site/datos/transporte'); const idx = fs.readFileSync(path.join(dir, 'tm-shapes.json')); const J = JSON.parse(idx);
const bin = fs.readFileSync(path.join(dir, `tm-shapes-${J.version}.bin`)); import { createRequire } from 'node:module'; const F = createRequire(import.meta.url)(path.join(raiz, 'site/buses-vivo.js')).leerFormas(new Uint8Array(bin).buffer);
// Fuente de mentira: 300 buses que avanzan a 6 m/s sobre su forma, encabezado cada 30 s.
const vi = (n) => { const o = []; n = Math.round(n); while (n > 127) { o.push((n % 128) | 128); n = Math.floor(n / 128); } o.push(n); return o; };
const tag = (c, w) => vi(c * 8 + w), len = (c, b) => [...tag(c, 2), ...vi(b.length), ...b], str = (s) => [...Buffer.from(s)], f32 = (v) => [...new Uint8Array(new Float32Array([v]).buffer)];
let reloj = 1.8e12; Date.now = () => reloj;
const rutas = F.rutas; const punto = (f, m) => { let i = 1; const a = f.acum ?? f.m; while (i < a.length - 1 && a[i] < m) i++; const u = (m - a[i-1]) / ((a[i]-a[i-1])||1); return [f.lon[i-1]+u*(f.lon[i]-f.lon[i-1]), f.lat[i-1]+u*(f.lat[i]-f.lat[i-1])]; };
const feed = () => { const h = Math.floor(reloj / 30000) * 30 - 15; const out = [...len(1, [...len(1, str('2.0')), ...tag(3, 0), ...vi(h)])];
  for (let b = 0; b < 300; b++) { const r = rutas[b % rutas.length], f = F.formas[r.forma], ts = h - (b % 20); const [lon, lat] = punto(f, 200 + b * 3 + (ts - 1.8e9 + 1000) * 0 + 6 * ((ts - 1799999000) % 700));
    out.push(...len(2, [...len(1, str('e' + b)), ...len(4, [...len(1, [...len(5, str(r.id))]), ...len(2, [...tag(1, 5), ...f32(lat), ...tag(2, 5), ...f32(lon)]), ...tag(5, 0), ...vi(ts), ...len(8, len(1, str('BUS-' + b)))])])); }
  return new Uint8Array(out); };
const cuenta = { fuente: 0, formas: 0 }; let caida = false;
globalThis.fetch = async (u) => { u = String(u); if (u.includes('positions.pb')) { cuenta.fuente++; return caida ? new Response('x', { status: 500 }) : new Response(feed()); }
  cuenta.formas++; if (u.endsWith('tm-shapes.json')) return new Response(idx); if (u.endsWith('.bin')) return new Response(bin); return new Response('', { status: 404 }); };
const timers = new Set(); globalThis.setTimeout = ((o) => (f, ms, ...a) => { const t = o(() => {}, 0); timers.add(t); return t; })(setTimeout); globalThis.clearTimeout = (t) => timers.delete(t);
AbortSignal.timeout = () => new AbortController().signal; let av = 0; console.warn = (x) => { if (av++ < 2) console.log('aviso', x); };
const datos = new Map(); let escrituras = 0, alarma = null; const env = { BASES_TM: 'https://sitio.prueba/', BUSES_ACTIVO: 'si', TOPE_REFRESCOS_DIA: '1500' };
const storage = { kv: { get: (k) => { const v = datos.get(k); return v === undefined ? undefined : structuredClone(v); }, put: (k, v) => { escrituras++; datos.set(k, structuredClone(v)); }, delete: (k) => datos.delete(k) }, getAlarm: async () => alarma, setAlarm: async (t) => { escrituras++; alarma = t; } };
let obj = null, ultimoEvento = 0, despertares = 0;
const vivo = () => { if (!obj || (reloj - ultimoEvento > 10000 && !timers.size)) { obj = new M.BusesVivo({ storage }, env); despertares++; } ultimoEvento = reloj; return obj; };
const leer = (p) => { const d = new DataView(p.cuerpo.buffer, p.cuerpo.byteOffset, p.cuerpo.byteLength); const n = d.getUint16(20, true); let mueven = 0; for (let i = 0; i < n; i++) if (d.getUint16(32 + 4 * n + 2 * i, true) > 0) mueven++; return { hora: d.getUint32(4, true), previa: d.getUint32(8, true), n, mueven, fuente: p.fuente }; };
const correr = async (min, cadaS) => { const res = []; for (let s = 0; s < min * 60; s++) { reloj += 1000; if (alarma !== null && reloj >= alarma) { alarma = null; await vivo().alarm(); } if (cadaS && s % cadaS === 0) { const p = await vivo().buses(); if (p) res.push(leer(p)); } } return res; };
const r = await correr(8, 60);
console.log('8 min, un pedido por minuto:'); for (const x of r) console.log('  previa', x.previa ? 'hace ' + (x.hora - x.previa) + ' s' : '0', '| buses', x.n, '| se mueven', x.mueven);
console.log('despertares', despertares, '| pedidos a la fuente', cuenta.fuente, '| a recorridos', cuenta.formas, '| escrituras', escrituras);
const txt = JSON.stringify([...datos].map(([k, v]) => [k, k === 'foto' ? [...(v.estados?.keys?.() ?? [])].slice(0, 3) : typeof v])); console.log('guardado', txt, 'hay ids:', /BUS-/.test(JSON.stringify([...datos.values()].map((v) => v.estados ? [...v.estados] : v.otras ?? v))));
caida = true; const a = cuenta.fuente; const c = await correr(5, 60); console.log('fuente caída 5 min: intentos', cuenta.fuente - a, '| marca', c.at(-1).fuente); caida = false;
await correr(20, 0); console.log('sin pedidos 20 min: alarma', alarma, '| filas', [...datos.keys()].join(','));
const z = await correr(3, 60); console.log('vuelven a pedir:', z.map((x) => (x.previa ? 'par' : 'sin par') + '/' + x.mueven).join(' '));
