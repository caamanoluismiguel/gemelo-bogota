// «Bogotwin en tu mesa» (panel/ar/SINTESIS.md). Tres caminos con la misma maqueta:
//  · Android con Chrome: WebXR immersive-ar con hit-test. Retícula con la huella real, toque, norte
//    (brújula o a mano), maqueta anclada si el teléfono da anchors, un dedo la mueve y dos la giran.
//    El sol es el de sol.js para la fecha y la hora que elijas; la sombra de los cerros, la de horizonte.js.
//  · iPhone: Quick Look con el USDZ publicado del momento que elijas (la sombra va horneada).
//  · Computador o «Verla sin cámara»: la misma escena con OrbitControls; en escritorio, un QR.
// La escala es fija y está escrita. Nada de la cámara sale del teléfono.
import * as THREE from 'three';
import { crearEscena } from './escena.js';
import { ZONAS, MOMENTOS, LOCALIDADES } from './zonas.js';

const $ = (id) => document.getElementById(id);
const B = window.Bogotwin;
const RAD = Math.PI / 180;
const params = new URLSearchParams(location.search);
const estado = { capacidad: null, fase: 'inicio', modo: null, zona: null, norte: null, anclas: null, ancla: false, errores: [], enApp: null };
window.__ar = estado;            // para las pruebas automáticas (pruebas/ar-mesa-xr.mjs)
const ua = navigator.userAgent;
const tactil = matchMedia('(pointer: coarse)').matches;
// Modo en grupo, el rompecabezas (?modo=rompecabezas, panel/ar/ROMPECABEZAS.md). Su código va en otro archivo
// y solo se pide en ese modo: el modo solo no carga nada de más ni cambia de pasos.
const RC = params.get('modo') === 'rompecabezas' ? await import('./rompecabezas.js') : null;
estado.grupo = !!RC;
// Un hito suelto (?hito=<id>): también en su archivo, que solo se pide aquí y en el selector.
const HI = !RC && params.get('hito') ? await import('./hito.js') : null;
let sinHito = false;
async function hitoPedido() { try { return await HI.pedido(params.get('hito')); } catch (e) { console.warn(e); return null; } finally { sinHito = true; } }

// ---------- zona ----------
// ?zona=<id> abre esa maqueta. Un id que es alias solo sirve si ninguna maqueta lleva ese id: ?zona=chapinero
// era la Calle 72 de cerca y, desde que Chapinero tiene maqueta (tanda 6), abre la localidad; la Calle 72 es
// ?zona=calle72 (SINTESIS-LOCALIDADES.md §1.9).
// ?en=lon,lat[&z=zoom] viene del visor: con zoom 15 o más dentro del Centro o de la Calle 72 propone la
// de cerca; si no, la localidad donde cae el punto (si ya tiene maqueta) y si no, Bogotá entera. El visor
// manda el zoom desde el 8 dic 2026; sin zoom (enlaces viejos) gana la de cerca, como antes.
const porId = (id) => ZONAS.find((z) => z.id === id) || ZONAS.find((z) => z.alias?.includes(id) && !ZONAS.some((x) => x.id === id)) || null;
const en = (params.get('en') || '').split(',').map(Number);
const hayEn = en.length === 2 && en.every(Number.isFinite);
const zoom = Number(params.get('z'));
const enCaja = (z, [lon, lat]) => lon >= z.caja[0] && lon <= z.caja[2] && lat >= z.caja[1] && lat <= z.caja[3];
// Punto en polígono (par-impar) con los límites simplificados de site/ar/localidades.json.
function enPoligono(tipo, coords, [lon, lat]) {
  const polis = tipo === 'Polygon' ? [coords] : coords;
  let d = false;
  for (const p of polis) for (const r of p) for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, yi] = r[i], [xj, yj] = r[j];
    if ((yi > lat) !== (yj > lat) && lon < (xj - xi) * (lat - yi) / (yj - yi) + xi) d = !d;
  }
  return d;
}
let limites = null;
async function cargarLimites() {
  if (!limites) limites = fetch('localidades.json').then((r) => { if (!r.ok) throw new Error('localidades.json ' + r.status); return r.json(); }).then((j) => j.localidades);
  return limites;
}
async function localidadEn(p) {
  try { return (await cargarLimites()).find((l) => enPoligono(l.tipo, l.coordenadas, p)) || null; } catch { return null; }
}
// Maquetas de una localidad: la suya o sus dos mitades (Usaquén y Suba van en norte y sur).
const deLocalidad = (id) => ZONAS.filter((z) => z.tipo === 'localidad' && (z.id === id || z.localidad === id));
async function resolverZona() {
  const pedida = params.get('zona');
  if (pedida) { const z = porId(pedida); estado.alias = z && z.id !== pedida ? pedida : null; return z; }
  if (!hayEn) return null;
  const cerca = ZONAS.filter((z) => z.tipo === 'cerca' && enCaja(z, en)).sort((a, b) => a.escala - b.escala)[0];
  if (cerca && (!Number.isFinite(zoom) || !params.get('z') || zoom >= 15)) return cerca;
  const loc = await localidadEn(en);
  estado.localidad = loc?.id ?? null;
  if (loc) {
    const zs = deLocalidad(loc.id);
    // (en dos mitades, la que tiene el punto; si cae justo en el borde simplificado, la primera)
    const mitad = loc.mitades?.find((m) => enPoligono(m.tipo, m.coordenadas, en));
    const z = (mitad && zs.find((x) => x.id === mitad.id)) || zs[0];
    if (z) return z;
  }
  // (una localidad sin maqueta abre Bogotá entera aunque el punto caiga fuera de su caja, como el sur rural de
  // Usme; Sumapaz no cabe en ella y va al selector)
  return ZONAS.find((z) => z.tipo === 'ciudad' && (enCaja(z, en) || (loc && loc.numero !== 20))) || null;
}
let zona = RC ? RC.piezaPedida(params) : HI ? await hitoPedido() : await resolverZona();
// En grupo: las piezas de los demás que esta persona marcó (?con=). Su teléfono también las pone en su lugar.
let otras = RC && zona ? RC.otrasPedidas(params, zona) : [];
estado.otras = otras;
// Vuelta al visor en la misma vista: ?volver= trae la parte ?… y #… del visor. Solo se acepta algo
// que empiece con ? o # (queda relativo a ../, nunca otra página ni otro sitio).
const volver = params.get('volver');
const volverOk = !!volver && /^[?#][^\s]*$/.test(volver) && !/^[?#]*\/\//.test(volver);
if (volverOk) $('volver').href = '../' + volver;
estado.volver = $('volver').getAttribute('href');
estado.zona = zona?.id ?? null;
const extra = volver ? '&volver=' + encodeURIComponent(volver) : '';
const conTilde = (id) => LOCALIDADES.find((l) => l.id === id)?.nombre;

if (!zona && RC) pintarGrupo();
else if (!zona) {
  $('modos').hidden = false;
  if (volverOk) $('a-grupo').href = '?modo=rompecabezas&volver=' + encodeURIComponent(volver);
  $('zonas').hidden = false;
  $('bajada').textContent = sinHito ? 'No pudimos traer ese hito. Elige otro o una maqueta.' : hayEn
    ? 'El centro del mapa no cae en ninguna maqueta. Elige una.'
    : 'Una maqueta de Bogotá a escala, con la sombra del sol y de los cerros.';
  pintarSelector();
} else {
  // Con una maqueta ya elegida, la sección de cada aparato dice qué hacer; abajo queda cómo cambiarla.
  $('como').hidden = true;
  $('otra').hidden = false;
  $('otra-enlace').href = './' + (volverOk ? '?volver=' + encodeURIComponent(volver) : '');
  $('titulo').textContent = zona.titulo;
  document.title = `${zona.titulo} · Bogotwin`;
  $('bajada').textContent = zona.bajada;
  if (HI) {
    $('otra-enlace').href += '#t-hitos'; $('otra-enlace').textContent = 'Elegir otro hito';
    for (const n of document.querySelectorAll('#android button, #iphone button, #iphone .ql-pie, #escritorio button, #escritorio p, #android-sin-ar button'))
      n.textContent = n.textContent.replace('Verla', 'Verlo').replace('ponerla', 'ponerlo');
    $('pie-maqueta').hidden = true; $('pie-hito').hidden = false;
    $('hito-fuente').textContent = `${zona.hito.tipo === 'fotogrametria' ? 'Modelo hecho con fotos.' : 'Modelo ilustrativo, no una medida.'} ${zona.hito.fuente}.`;
    $('hito-licencia').textContent = zona.hito.licencia.nombre; $('hito-licencia').href = zona.hito.licencia.url;
  }
  // De dónde venías: el visor (con ?en=) o un enlace viejo
  const loc = estado.localidad && conTilde(estado.localidad);
  if (hayEn && zona.tipo === 'localidad') $('venias').textContent = `Estabas mirando ${zona.nombre}.`;
  else if (hayEn && zona.tipo === 'ciudad' && loc) $('venias').textContent = `Estabas mirando ${loc}. Su maqueta todavía no está; por ahora puedes poner Bogotá entera.`;
  $('venias').hidden = !$('venias').textContent;
  if (RC) {
    $('otra-enlace').href = './?modo=rompecabezas' + extra;
    $('otra-enlace').textContent = 'Elegir otra pieza';
    $('rc-donde').hidden = false;
    $('rc-donde-txt').textContent = RC.dondeVa(zona);
    pintarOtras();
  }
}

// ---------- modo en grupo: las piezas de los demás ----------
// Casillas con las otras piezas. Lo marcado queda en la dirección (?con=), así sobrevive a recargar la página.
function pintarOtras() {
  $('rc-dibujo-tuya').replaceChildren(RC.dibujo({ elegida: zona.id, enlaces: false, otras }));
  const lista = $('rc-con-lista');
  if (!lista.childElementCount) {
    lista.innerHTML = RC.RC.piezas.filter((p) => p.id !== zona.id).map((p) => `<label class="rc-con-op"><input type="checkbox" value="${p.id}"> <span><strong>Pieza ${p.numero}</strong> ${p.lugar}</span></label>`).join('');
    lista.addEventListener('change', () => {
      otras = [...lista.querySelectorAll('input:checked')].map((i) => i.value);
      estado.otras = otras;
      const q = new URLSearchParams(location.search);
      if (otras.length) q.set('con', otras.join(',')); else q.delete('con');
      history.replaceState(null, '', '?' + q.toString().replaceAll('%2C', ','));
      pintarOtras();
      if (E?.estado.cargado) sincronizarOtras();
    });
  }
  for (const i of lista.querySelectorAll('input')) i.checked = otras.includes(i.value);
}
// Carga las piezas marcadas que faltan y quita las desmarcadas. No frena la pieza propia: llegan después.
function sincronizarOtras() {
  if (!RC || !E?.estado.cargado) return Promise.resolve();
  for (const id of E.estado.otras) if (!otras.includes(id)) E.quitar(id);
  estado.cargandoOtras = Promise.all(otras.map((id) => E.agregar(id, `${zona.modelos}${id}.glb`, RC.desplazamiento(zona, id))
    .catch((e) => console.warn('no cargó la pieza', id, e))))
    .then(() => { estado.otrasCargadas = [...E.estado.otras]; if (estado.modo === 'sin-camara') encuadre(); });
  return estado.cargandoOtras;
}

// ---------- modo en grupo: elegir pieza ----------
function pintarGrupo() {
  const R = RC.RC;
  $('titulo').textContent = R.titulo; document.title = `${R.titulo} · Bogotwin`;
  $('bajada').textContent = `${RC.total} piezas de ${R.pieza_cm} por ${R.pieza_cm} cm, a escala 1:${R.escala}. Armado mide ${R.columnas * R.pieza_cm} por ${R.filas * R.pieza_cm} cm y va de Monserrate y la Plaza de Bolívar al Parque Simón Bolívar y la Calle 72.`;
  $('como').hidden = true;
  $('rc-elegir').hidden = false;
  $('otra').hidden = false; $('otra-enlace').href = './' + (volverOk ? '?volver=' + encodeURIComponent(volver) : ''); $('otra-enlace').textContent = 'Volver a las maquetas para una persona';
  $('rc-dibujo').append(RC.dibujo({ extra }));
  $('rc-lista').innerHTML = R.piezas.map((p) => `<li><a href="?modo=rompecabezas&pieza=${p.id}${extra}"><img class="rc-qr" src="qr/${p.id}.svg" alt="" width="96" height="96" hidden><span><strong>Pieza ${p.numero}</strong><br>${p.lugar}</span></a></li>`).join('');
}

// ---------- selector: de cerca, Bogotá entera y las 20 localidades ----------
function fila(z) {
  return `<li><a href="?zona=${z.id}${extra}"><strong>${z.tipo === 'localidad' ? `${z.numero} · ${z.nombre}` : z.lista}</strong><span>${z.base_cm[0]} por ${z.base_cm[1]} cm, escala 1:${z.escala}</span></a></li>`;
}
function pintarSelector() {
  $('lista-cerca').innerHTML = ZONAS.filter((z) => z.tipo !== 'localidad').map(fila).join('');
  $('lista-localidades').innerHTML = LOCALIDADES.map((l) => {
    const zs = deLocalidad(l.id);
    if (zs.length) return zs.map(fila).join('');
    if (l.numero === 20) return `<li class="sin-maqueta"><strong>20 · Sumapaz</strong><span>Es casi la mitad de Bogotá y casi toda es páramo. Por ahora no tiene maqueta y no cabe en la de Bogotá entera.</span></li>`;
    return `<li class="sin-maqueta"><strong>${l.numero} · ${l.nombre}</strong><span>Todavía sin maqueta.</span></li>`;
  }).join('');
  pintarMapa();
  pintarHitos();
}
// Los hitos sueltos, plegados por zona. La lista se baja con el selector ya pintado.
async function pintarHitos() {
  const c = $('lista-hitos');
  try {
    const H = await import('./hito.js'), gs = H.grupos(await H.traer());
    for (const g of gs) {
      const d = document.createElement('details'), s = document.createElement('summary'), ul = document.createElement('ul'), n = document.createElement('span');
      s.textContent = g.nombre + ' '; n.textContent = g.hitos.length; s.append(n);
      for (const h of g.hitos) {
        const li = document.createElement('li'), a = document.createElement('a'), b = document.createElement('strong');
        a.href = `?hito=${encodeURIComponent(h.id)}${extra}`; b.textContent = h.nombre; a.append(b);
        if (h.de) { const q = document.createElement('span'); q.textContent = h.de; a.append(q); }
        li.append(a); ul.append(li);
      }
      d.append(s, ul); c.append(d);
    }
    if (location.hash === '#t-hitos') $('t-hitos').scrollIntoView();
    estado.hitos = gs.reduce((a, g) => a + g.hitos.length, 0);
  } catch (e) { console.warn(e); $('hitos').hidden = true; }
}
// Mapa de las 19 localidades (sin Sumapaz) en SVG: las que tienen maqueta se pueden tocar.
async function pintarMapa() {
  let ls;
  try { ls = (await cargarLimites()).filter((l) => l.numero !== 20); } catch { $('mapa-localidades').hidden = true; return; }
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const c = Math.cos(4.65 * RAD);
  const P = ([lon, lat]) => [lon * c, -lat];
  for (const l of ls) for (const p of (l.tipo === 'Polygon' ? [l.coordenadas] : l.coordenadas)) for (const q of p[0]) { const [x, y] = P(q); x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  const W = 300, k = W / (x1 - x0), H = Math.round((y1 - y0) * k);
  const d = (l) => (l.tipo === 'Polygon' ? [l.coordenadas] : l.coordenadas).map((p) => p.map((r) => 'M' + r.map((q) => { const [x, y] = P(q); return `${((x - x0) * k).toFixed(1)} ${((y - y0) * k).toFixed(1)}`; }).join('L') + 'Z').join('')).join('');
  const partes = ls.flatMap((l) => {
    const zs = deLocalidad(l.id);
    // (una localidad en dos maquetas se dibuja en sus dos mitades, cada una con su enlace)
    const trozos = l.mitades && zs.length > 1 ? l.mitades.map((m) => ({ forma: m, z: zs.find((x) => x.id === m.id), nombre: m.nombre })) : [{ forma: l, z: zs[0], nombre: l.nombre }];
    return trozos.map(({ forma, z, nombre }) => {
      const path = `<path d="${d(forma)}" class="${z ? 'con-maqueta' : 'sin-maqueta'}"><title>${l.numero} · ${nombre}</title></path>`;
      return z ? `<a href="?zona=${z.id}${extra}" aria-label="${l.numero} · ${nombre}">${path}</a>` : path;
    });
  });
  $('mapa-localidades').innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Mapa de las localidades de Bogotá">${partes.join('')}</svg>`;
}

// ---------- navegador dentro de una aplicación ----------
const app = /WhatsApp/i.test(ua) ? 'WhatsApp' : /Instagram/i.test(ua) ? 'Instagram' : /FBAN|FBAV|FB_IAB|FBIOS/.test(ua) ? 'Facebook'
  : /TikTok|musical_ly|Bytedance|trill_/i.test(ua) ? 'TikTok' : /LinkedInApp/i.test(ua) ? 'LinkedIn' : /Snapchat/i.test(ua) ? 'Snapchat'
  : /Telegram/i.test(ua) ? 'Telegram' : /\bLine\//.test(ua) ? 'LINE' : null;
estado.enApp = app;
if (app) $('en-app').hidden = false;
$('copiar').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(location.href.split('#')[0]); $('copiado').textContent = 'Enlace copiado.'; }
  catch { $('copiado').textContent = location.href.split('#')[0]; }
  $('copiado').hidden = false;
});

// ---------- qué puede hacer este aparato ----------
const IOS = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
async function capacidad() {
  let xr = false;
  try { xr = !!navigator.xr && await navigator.xr.isSessionSupported('immersive-ar'); } catch { xr = false; }
  return xr ? 'mesa' : IOS ? 'quicklook' : /Android/i.test(ua) ? 'android-sin-ar' : 'escritorio';
}

// ---------- iPhone: momentos y Quick Look ----------
function prepararIphone() {
  const lista = $('lista-momentos');
  if (HI) { prepararHitoIphone(); return; }
  if (RC) {
    // (un solo momento, el mismo para todas las piezas: no hay qué elegir)
    $('iphone-txt').textContent = `La sombra es la del ${RC.momento.texto}, la misma en todas las piezas. Abre tu pieza y ponla a ojo en su lugar, como en el dibujo.`;
    lista.closest('fieldset').hidden = true;
    $('rc-con').hidden = true;   // Quick Look abre un solo archivo: en iPhone se ve solo la pieza propia
  }
  lista.innerHTML = MOMENTOS.filter((m) => zona.momentos.includes(m.id)).map((m) => `<label><input type="radio" name="momento" value="${m.id}"${m.id === zona.momento_inicial ? ' checked' : ''}> ${m.texto}</label>`).join('');
  const poner = () => {
    const m = lista.querySelector('input:checked')?.value || zona.momento_inicial;
    $('quicklook').href = `${zona.modelos}${zona.id}-${m}.usdz#allowsContentScaling=0`;
    estado.quicklook = $('quicklook').getAttribute('href');
  };
  lista.addEventListener('change', poner);
  poner();
  $('ql-img').src = `vista/${zona.id}.jpg`;
  $('ql-img').height = Math.round(240 * zona.base_cm[1] / zona.base_cm[0]);
  $('ql-img').alt = `Vista de arriba de la maqueta: ${zona.nombre}`;
  $('ql-escala').textContent = zona.base_cm[1] > zona.base_cm[0] ? `Mide ${zona.base_cm[1]} cm de norte a sur y ${zona.base_cm[0]} de lado a lado.` : `Mide ${zona.base_cm[0]} cm de lado a lado.`;
}

// Un hito en el iPhone: el archivo se arma aquí mismo. El enlace aparece cuando ya se puede tocar.
async function prepararHitoIphone() {
  const ql = $('quicklook').closest('.ql'), txt = $('iphone-txt');
  $('lista-momentos').closest('fieldset').hidden = true; $('ql-nota').hidden = true; $('ql-escala').hidden = true; ql.hidden = true;
  txt.textContent = 'Preparando el hito…'; txt.setAttribute('role', 'status');
  $('sin-camara-ios').disabled = true;
  try {
    await cargar();
    const img = $('ql-img');
    E.ponerSol(B.sol.desdeBogota(S.fecha.y, S.fecha.m, S.fecha.d, Math.floor(zona.hora / 60), zona.hora % 60));
    img.src = HI.retrato(E, zona); img.width = 240; img.height = 180; img.alt = `Vista de ${zona.nombre}`;
    actualizar();
    const b = await HI.usdz(zona, E.modelo);
    estado.usdz = b.length;
    $('quicklook').href = URL.createObjectURL(new Blob([b], { type: 'model/vnd.usdz+zip' })) + '#allowsContentScaling=0';
    $('quicklook').download = `${zona.id}.usdz`;
    estado.quicklook = $('quicklook').getAttribute('href');
    txt.textContent = 'Quick Look le pone su propia luz. Para ver la sombra del sol de Bogotá, míralo sin cámara.';
    ql.hidden = false;
  } catch (e) { txt.textContent = ''; mostrarError(e, false); }
  finally { $('sin-camara-ios').disabled = false; }
}

// ---------- fecha y hora ----------
const ahora = B.sol.enBogota(Date.now());
const S = { fecha: { y: ahora.anio, m: ahora.mes, d: ahora.dia }, min: 990, corriendo: false };
const dos = (n) => String(n).padStart(2, '0');
const minAhora = () => { const a = B.sol.enBogota(Date.now()); return Math.round((a.hora * 60 + a.minuto) / 5) * 5; };
{
  const m = minAhora();
  if (m >= +$('hora').min && m <= +$('hora').max) S.min = m;
  // Un hito que se abre de noche llegaría negro a la mesa: arranca con la hora de su foto, y la barra lo dice.
  if (HI && zona && B.sol.posicion(B.sol.desdeBogota(S.fecha.y, S.fecha.m, S.fecha.d, Math.floor(S.min / 60), S.min % 60), 4.6, -74.07).altura < 5) S.min = zona.hora;
  $('hora').value = S.min;
  $('fecha').value = `${S.fecha.y}-${dos(S.fecha.m)}-${dos(S.fecha.d)}`;
}
if (RC) {
  // En grupo todos arrancan en el mismo momento (el del USDZ del iPhone), así las sombras casan entre piezas.
  const [y, m, d] = RC.momento.fecha.split('-').map(Number), [h, mi] = RC.momento.hora.split(':').map(Number);
  S.fecha = { y, m, d }; S.min = h * 60 + mi; $('hora').value = S.min; $('fecha').value = RC.momento.fecha;
}
export function hora12(min) {
  const h = Math.floor(min / 60), mm = dos(Math.round(min) % 60);
  if (h === 12 && mm === '00') return '12:00 m.';
  return `${h % 12 || 12}:${mm} ${h < 12 ? 'a. m.' : 'p. m.'}`;
}
function actualizar() {
  if (!E?.estado.cargado) return;
  const ms = B.sol.desdeBogota(S.fecha.y, S.fecha.m, S.fecha.d, Math.floor(S.min / 60), S.min % 60);
  const s = E.ponerSol(ms);
  $('linea').textContent = `${hora12(S.min)} · ${s.altura > 0 ? 'cielo despejado supuesto' : 'sin sol a esta hora'}`;
  $('hora').setAttribute('aria-valuetext', hora12(S.min));
  estado.hora = { fecha: { ...S.fecha }, min: S.min, linea: $('linea').textContent };
}
$('hora').addEventListener('input', (e) => { S.min = +e.target.value; parar(); actualizar(); });
$('fecha').addEventListener('change', (e) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(e.target.value);
  if (m) { S.fecha = { y: +m[1], m: +m[2], d: +m[3] }; actualizar(); }
});
$('b-ahora').addEventListener('click', () => {
  const a = B.sol.enBogota(Date.now());
  S.fecha = { y: a.anio, m: a.mes, d: a.dia }; $('fecha').value = `${a.anio}-${dos(a.mes)}-${dos(a.dia)}`;
  S.min = Math.min(Math.max(minAhora(), +$('hora').min), +$('hora').max); $('hora').value = S.min;
  parar(); actualizar();
});
// «Correr el día»: de la primera a la última hora del deslizador en unos 15 s.
let ultimoT = 0;
function parar() { S.corriendo = false; $('b-correr').setAttribute('aria-pressed', 'false'); $('b-correr').textContent = 'Correr el día'; }
$('b-correr').addEventListener('click', () => {
  if (S.corriendo) { parar(); return; }
  S.corriendo = true; ultimoT = 0;
  if (S.min >= +$('hora').max) S.min = +$('hora').min;
  $('b-correr').setAttribute('aria-pressed', 'true'); $('b-correr').textContent = 'Parar';
});
function pasoDelDia(t) {
  if (!S.corriendo) return;
  const dt = ultimoT ? Math.min(100, t - ultimoT) : 16; ultimoT = t;
  const total = +$('hora').max - +$('hora').min;
  S.min = Math.min(+$('hora').max, S.min + (total * dt) / 15000);
  if (S.min >= +$('hora').max) { S.min = +$('hora').max; parar(); }
  $('hora').value = Math.round(S.min / 5) * 5;
  actualizar();
  estado.corrio = (estado.corrio || 0) + 1;
}

// ---------- escena ----------
let E = null, cargaModelo = null, camara = null, orbita = null;
function escena() {
  if (!E) {
    E = crearEscena($('escena'));
    camara = new THREE.PerspectiveCamera(40, 1, 0.01, 50);
    addEventListener('resize', ajustar);
  }
  return E;
}
function cargar() {
  cargaModelo ??= (HI ? HI.modelo(zona).then((g) => escena().montar(g)) : escena().cargar(`${zona.modelos}${zona.id}.glb`)).then((info) => { reticula = hacerReticula(info); if (RC) { ayudas = RC.crearAyudas(THREE, E.scene, zona.id); sincronizarOtras(); } actualizar(); return info; })
    .catch((e) => { cargaModelo = null; throw e; });
  return cargaModelo;
}
function bucle(t, frame) {
  if (frame) cuadroMesa(frame);
  pasoDelDia(t);
  orbita?.update();
  E.antesDeDibujar();
  E.renderer.render(E.scene, camara);
  estado.cuadros = (estado.cuadros || 0) + 1;
}
function ajustar() {
  if (!E) return;
  if (estado.modo === 'mesa') return;      // en la AR el tamaño lo pone WebXR
  E.renderer.setSize(innerWidth, innerHeight);
  if (estado.modo === 'sin-camara') encuadre();
}

// ---------- errores ----------
function mostrarError(e, mesa) {
  console.warn(e);
  estado.fase = 'error'; estado.errores.push(String(e?.name || e?.message || e));
  const msg = mesa && (e?.name === 'NotAllowedError' || e?.name === 'SecurityError')
    ? 'El teléfono no dio permiso para usar la cámara. En Chrome: Más (⋮), Configuración, Configuración de sitios, Cámara, este sitio, Permitir. Después vuelve a intentar, o mira la maqueta sin cámara.'
    : mesa && e?.name === 'NotSupportedError' ? 'Este teléfono no puede poner la maqueta sobre la mesa desde el navegador. Puedes verla sin cámara.'
    : 'No se pudo abrir la cámara o cargar la maqueta. Recarga la página para intentarlo de nuevo.';
  document.body.classList.remove('con-escena', 'sin-camara', 'en-mesa');
  $('error').textContent = msg; $('error').hidden = false;
  for (const id of ['abrir-camara', 'sin-camara', 'sin-camara-ios', 'ver-aqui', 'sin-camara-2']) $(id).disabled = false;
  if (mesa) $('abrir-camara').textContent = 'Intentar de nuevo';
  $('error').scrollIntoView({ block: 'center' }); $('error').focus({ preventScroll: true });
}

// ---------- sin cámara ----------
async function verSinCamara(boton) {
  $('error').hidden = true;
  const texto = boton.textContent; boton.disabled = true; boton.textContent = 'Cargando la maqueta…';
  try {
    estado.fase = 'cargando'; estado.modo = 'sin-camara';
    escena();
    const [{ OrbitControls }] = await Promise.all([import('three/addons/controls/OrbitControls.js'), cargar()]);
    document.body.classList.add('con-escena', 'sin-camara');
    $('barra').hidden = false; $('paso-norte').hidden = true; $('aviso').hidden = true;
    E.maqueta.position.set(0, 0, 0); E.maqueta.rotation.set(0, 0, 0); E.maqueta.visible = true;
    if (reticula) reticula.visible = false;
    E.renderer.setSize(innerWidth, innerHeight);
    orbita?.dispose();
    orbita = new OrbitControls(camara, E.renderer.domElement);
    orbita.enableDamping = true; orbita.maxPolarAngle = Math.PI * 0.47; orbita.enablePan = true;
    encuadre(true);
    estado.fase = 'sin-camara';
    actualizar();
    E.renderer.setAnimationLoop(bucle);
    if (!tactil) $('hora').focus();
  } catch (e) { estado.modo = null; mostrarError(e, false); }
  finally { boton.disabled = false; boton.textContent = texto; }
}
// La cámara se aleja hasta que la base entera (con lo más alto) quepa en lo que la barra deja libre.
function encuadre(nuevo) {
  const W = innerWidth, H = innerHeight;
  const r = $('barra').getBoundingClientRect(), abajo = r.width > W * 0.6;
  const libreH = abajo ? r.top - 8 : H, libreW = abajo ? W : r.left - 8;
  camara.aspect = W / H;
  camara.setViewOffset(W, H, abajo ? 0 : (W - libreW) / 2, abajo ? (H - libreH) / 2 : 0, W, H);
  camara.updateProjectionMatrix();
  const { x0: cx0, x1: cx1, z0: cz0, z1: cz1 } = E.estado.caja, alto = E.info.alto_m || 0.15;
  const objetivo = new THREE.Vector3((cx0 + cx1) / 2, alto * (HI ? 0.45 : 0.15), (cz0 + cz1) / 2);
  const dir = nuevo || !orbita ? (HI ? new THREE.Vector3(-Math.sin(zona.rumbo), 0.45, Math.cos(zona.rumbo)) : new THREE.Vector3(0, 0.95, 0.8)).normalize() : camara.position.clone().sub(orbita.target).normalize();
  const esquinas = [];
  for (const x of [cx0, cx1]) for (const z of [cz0, cz1]) for (const y of [0, alto]) esquinas.push(new THREE.Vector3(x, y, z));
  const m = 14, x1 = abajo ? W : libreW, y1 = abajo ? libreH : H;
  const cabe = (d) => {
    camara.position.copy(objetivo).addScaledVector(dir, d); camara.lookAt(objetivo); camara.updateMatrixWorld(true);
    return esquinas.every((q) => { const p = q.clone().project(camara); const x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H; return p.z < 1 && x >= m && x <= x1 - m && y >= m && y <= y1 - m; });
  };
  let lo = 0.05, hi = 20;
  for (let i = 0; i < 40; i++) { const d = (lo + hi) / 2; if (cabe(d)) hi = d; else lo = d; }
  cabe(hi);
  if (orbita) { orbita.target.copy(objetivo); orbita.minDistance = hi * 0.25; orbita.maxDistance = hi * 3; orbita.update(); }
  estado.vista = { distancia: hi, libreH, abajo };
}
estado.baseEnPantalla = () => {
  if (!E?.estado.base || !camara) return null;
  const { ancho, fondo } = E.estado.base, alto = E.info.alto_m || 0;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  E.maqueta.updateMatrixWorld(true);
  for (const x of [-ancho / 2, ancho / 2]) for (const z of [-fondo / 2, fondo / 2]) for (const y of [0, alto]) {
    const p = new THREE.Vector3(x, y, z).applyMatrix4(E.maqueta.matrixWorld).project(camara);
    const sx = (p.x + 1) / 2 * innerWidth, sy = (1 - p.y) / 2 * innerHeight;
    x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
  }
  return { x0, y0, x1, y1, barraTop: $('barra').getBoundingClientRect().top, W: innerWidth, H: innerHeight };
};
// (para las pruebas: el centro en el mundo de cada pieza de los demás que está cargada)
estado.posOtras = () => { if (!E) return {}; E.maqueta.updateMatrixWorld(true); return Object.fromEntries(E.estado.otras.map((id) => [id, E.maqueta.getObjectByName('otra-' + id).getWorldPosition(new THREE.Vector3()).toArray()])); };
estado.medir = () => (E?.estado.cargado ? { ...E.medir(), reticula: reticula?.userData.medida ?? null, info: { base_m: E.info.base_m, escala: E.info.escala } } : null);

// ---------- sobre la mesa (WebXR) ----------
const M = { sesion: null, viewer: null, fuente: null, hit: null, fwd: new THREE.Vector3(0, 0, -1), base: new THREE.Vector3(), offset: new THREE.Vector3(), theta: 0, ancla: null };
let reticula = null, ayudas = null;
const angXZ = (v) => Math.atan2(-v.z, v.x);   // antihorario visto desde arriba, como rotation.y
const NORTE_MODELO = Math.PI / 2;             // el norte del modelo es -Z
// Cómo queda al ponerla: el norte al frente o, en un hito, con la cara de su toma mirando a la persona.
const alPoner = () => angXZ(M.fwd) - NORTE_MODELO + (HI ? zona.rumbo : 0);

// Retícula: el contorno de la base a su tamaño real, la flecha N y la escala gráfica (100 m, o la de la zona).
function hacerReticula(info) {
  const g = new THREE.Group(); g.name = 'reticula'; g.visible = false;
  const [W, H] = info.base_m, t = 0.004;
  const blanco = new THREE.MeshBasicMaterial({ color: 0xffffff }), tinta = new THREE.MeshBasicMaterial({ color: 0x1d1d1b });
  const tira = (w, h, x, z, mat) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h).rotateX(-Math.PI / 2), mat); m.position.set(x, 0.001, z); g.add(m); };
  tira(W + t, t, 0, -H / 2, blanco); tira(W + t, t, 0, H / 2, blanco); tira(t, H, -W / 2, 0, blanco); tira(t, H, W / 2, 0, blanco);
  // flecha al norte en el borde norte
  const L = Math.min(W, H) * 0.08;
  const fl = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([0, 0.002, -H / 2 - L * 1.2, L * 0.45, 0.002, -H / 2 - L * 0.2, -L * 0.45, 0.002, -H / 2 - L * 0.2], 3));
  fl.setIndex([0, 2, 1]);
  g.add(new THREE.Mesh(fl, blanco));
  // escala gráfica en la esquina suroeste: 100 m, o lo que diga la zona (5 km en Bogotá entera)
  const barraM = info.barra_m || 100, barra = barraM / info.escala;
  tira(barra, t * 1.5, -W / 2 + barra / 2 + 0.01, H / 2 - 0.015, tinta);
  g.userData.medida = { ancho: W + t, fondo: H, barra100m: 100 / info.escala, barra, barra_m: barraM };
  E.scene.add(g);
  return g;
}

let brujula = null;
function enOrientacion(e) {
  if (e.alpha == null || e.beta == null || e.gamma == null) return;
  const [a, b, g] = [e.alpha * RAD, e.beta * RAD, e.gamma * RAD];
  const este = -(Math.cos(a) * Math.sin(g) + Math.sin(a) * Math.sin(b) * Math.cos(g));
  const nor = -(Math.sin(a) * Math.sin(g) - Math.cos(a) * Math.sin(b) * Math.cos(g));
  brujula = { h: ((Math.atan2(este, nor) / RAD) + 360) % 360, horizontal: Math.hypot(este, nor), t: performance.now() };
  estado.brujula = brujula.h;
}
const brujulaLista = () => brujula && brujula.horizontal > 0.4 && performance.now() - brujula.t < 1500;

function avisar(texto) { $('aviso-txt').textContent = texto; $('aviso').hidden = !texto; estado.aviso = texto; }

async function abrirCamara() {
  for (const id of ['abrir-camara', 'sin-camara']) $(id).disabled = true;
  $('error').hidden = true;
  estado.modo = 'mesa'; estado.fase = 'camara';
  let sesion;
  try {
    // Se pide primero, con el toque todavía vigente; el modelo se baja después.
    sesion = await navigator.xr.requestSession('immersive-ar', { requiredFeatures: ['hit-test'], optionalFeatures: ['dom-overlay', 'anchors'], domOverlay: { root: $('capa') } });
  } catch (e) { estado.modo = null; mostrarError(e, true); return; }
  try {
    escena();
    M.sesion = sesion; M.hit = null; M.ancla = null; M.offset.set(0, 0, 0); estado.norte = null; estado.ancla = false;
    sesion.addEventListener('end', finMesa, { once: true });
    E.renderer.setSize(innerWidth, innerHeight);   // antes de la sesión (durante la sesión el tamaño lo pone WebXR)
    E.renderer.xr.enabled = true; E.renderer.xr.setReferenceSpaceType('local');
    await E.renderer.xr.setSession(sesion);
    M.viewer = await sesion.requestReferenceSpace('viewer');
    M.fuente = await sesion.requestHitTestSource({ space: M.viewer });
    estado.anclas = Array.isArray(sesion.enabledFeatures) ? sesion.enabledFeatures.includes('anchors') : false;
    sesion.addEventListener('select', tocar);
    document.body.classList.add('con-escena', 'en-mesa');
    $('barra').hidden = true; $('paso-norte').hidden = true; $('b-cerrar').hidden = false;
    E.maqueta.visible = false;
    estado.fase = RC ? 'esquina' : 'buscar';
    avisar('Cargando la maqueta…');
    addEventListener('deviceorientationabsolute', enOrientacion);
    E.renderer.setAnimationLoop(bucle);
    await cargar();
    avisar('Mueve el teléfono despacio sobre la mesa.');
  } catch (e) { mostrarError(e, true); sesion.end().catch(() => {}); }
}

function cuadroMesa(frame) {
  const ref = E.renderer.xr.getReferenceSpace(), vp = ref && frame.getViewerPose(ref);
  if (vp) { const m = vp.transform.matrix, f = new THREE.Vector3(-m[8], 0, -m[10]); if (f.lengthSq() > 1e-4) M.fwd.copy(f.normalize()); }
  if (estado.fase === 'buscar' && M.fuente && reticula) {
    const r = frame.getHitTestResults(M.fuente);
    M.hit = r.length ? r[0] : null;
    if (M.hit) {
      const p = M.hit.getPose(ref).transform.matrix;
      reticula.position.set(p[12], p[13], p[14]);
      reticula.rotation.set(0, alPoner(), 0);
    }
    reticula.visible = !!M.hit;
    avisar(M.hit ? '¿Cabe? Toca para ponerla aquí.' : 'Mueve el teléfono despacio sobre la mesa.');
  }
  if (RC) cuadroGrupo(frame, ref);
  if (M.ancla && frame.trackedAnchors?.has(M.ancla)) {
    const p = frame.getPose(M.ancla.anchorSpace, ref);
    if (p) M.base.set(p.transform.position.x, p.transform.position.y, p.transform.position.z);
  }
  if (estado.fase === 'norte' || estado.fase === 'puesta') {
    E.maqueta.position.copy(M.base).add(M.offset);
    E.maqueta.rotation.set(0, M.theta, 0);
  }
  if (RC && ayudas && estado.fase === 'puesta' && M.so) {
    ayudas.otras.position.copy(M.base).add(M.so); ayudas.otras.rotation.set(0, M.theta, 0);
  }
  estado.mesa = { fase: estado.fase, hit: !!M.hit, base: M.base.toArray(), offset: M.offset.toArray(), theta: M.theta, norte: estado.norte, ancla: !!M.ancla };
}

// ---------- modo en grupo: dos toques (esquina y borde largo) ----------
function cuadroGrupo(frame, ref) {
  if (!(estado.fase === 'esquina' || estado.fase === 'borde') || !M.fuente || !ayudas) return;
  const r = frame.getHitTestResults(M.fuente);
  M.hit = r.length ? r[0] : null;
  if (M.hit) { const p = M.hit.getPose(ref).transform.matrix; ayudas.mira.position.set(p[12], p[13], p[14]); }
  ayudas.mira.visible = !!M.hit;
  if (performance.now() > (M.avisoHasta || 0)) avisar(M.hit ? RC.TEXTOS[estado.fase] : RC.TEXTOS.buscar);
}
function tocarGrupo() {
  if (!(estado.fase === 'esquina' || estado.fase === 'borde') || !M.hit || !E?.estado.cargado) return;
  const m = M.hit.getPose(E.renderer.xr.getReferenceSpace()).transform.matrix, q = new THREE.Vector3(m[12], m[13], m[14]);
  if (estado.fase === 'esquina') {
    M.esquina = q; M.ancla = null;
    // (el ancla va en la esquina: la pieza se mueve con ella si el teléfono corrige el rastreo)
    if (estado.anclas && typeof M.hit.createAnchor === 'function') M.hit.createAnchor().then((a) => { M.ancla = a; estado.ancla = true; }).catch(() => { estado.ancla = false; });
    ayudas.marca.position.copy(q); ayudas.marca.visible = true;
    estado.fase = 'borde'; M.avisoHasta = 0; avisar(RC.TEXTOS.borde);
    return;
  }
  const c = RC.calibrar(M.esquina, q);
  if (c.error) { M.avisoHasta = performance.now() + 2500; avisar(RC.TEXTOS[c.error]); estado.rechazos = (estado.rechazos || 0) + 1; return; }
  const centro = c.centros[zona.id], mm = RC.RC.margen_cm / 100;
  M.base.copy(M.esquina);
  M.offset.set(centro.x - M.esquina.x, c.y - M.esquina.y, centro.z - M.esquina.z);
  M.so = new THREE.Vector3(mm * (c.u.x + c.e.x), c.y - M.esquina.y, mm * (c.u.z + c.e.z));
  M.theta = c.theta;
  ayudas.mira.visible = false; ayudas.marca.visible = false; ayudas.otras.visible = true;
  E.maqueta.position.copy(M.base).add(M.offset); E.maqueta.rotation.set(0, M.theta, 0); E.maqueta.visible = true;
  $('b-cerrar').hidden = true; $('barra').hidden = false; $('b-marcar').hidden = false;
  estado.fase = 'puesta'; estado.norte = 'mesa';
  estado.calibracion = { esquina: M.esquina.toArray(), borde: q.toArray(), theta: c.theta, centro: [centro.x, centro.y, centro.z] };
  avisar(RC.TEXTOS.puesta(zona.numero, otras));
  actualizar();
}
function marcarOtraVez() {
  M.ancla?.delete?.(); M.ancla = null; M.so = null; M.esquina = null; M.offset.set(0, 0, 0);
  E.maqueta.visible = false; ayudas.otras.visible = false; ayudas.marca.visible = false;
  $('barra').hidden = true; $('b-marcar').hidden = true; $('b-cerrar').hidden = false; parar();
  estado.fase = 'esquina'; M.avisoHasta = 0; avisar(RC.TEXTOS.esquina);
}
$('b-marcar').addEventListener('click', () => { if (RC && estado.modo === 'mesa') marcarOtraVez(); });

function tocar() {
  if (RC) { tocarGrupo(); return; }
  if (estado.fase !== 'buscar' || !M.hit || !E?.estado.cargado) return;
  const p = M.hit.getPose(E.renderer.xr.getReferenceSpace()).transform.matrix;
  M.base.set(p[12], p[13], p[14]);
  M.theta = alPoner();
  if (estado.anclas && typeof M.hit.createAnchor === 'function') {
    M.hit.createAnchor().then((a) => { M.ancla = a; estado.ancla = true; }).catch(() => { estado.ancla = false; });
  }
  reticula.visible = false; E.maqueta.visible = true; $('b-cerrar').hidden = true;
  E.maqueta.position.copy(M.base); E.maqueta.rotation.set(0, M.theta, 0);
  if (HI) { estado.norte = 'mano'; ponerListo(); return; }   // un hito se mira por su mejor cara: no pide el norte
  estado.fase = 'norte';
  avisar('');
  $('norte-txt').textContent = '';
  $('paso-norte').hidden = false;
  actualizar();
}

function fijarNorte(conBrujula) {
  if (conBrujula && brujulaLista()) {
    // La cámara apunta h grados al este del norte: el norte queda h grados a su izquierda.
    M.theta = angXZ(M.fwd) + brujula.h * RAD - NORTE_MODELO;
    estado.norte = 'brujula';
  } else {
    estado.norte = 'mano';
    if (conBrujula) { $('norte-txt').textContent = 'La brújula no responde en este teléfono. Gírala tú con dos dedos.'; }
  }
  $('paso-norte').hidden = conBrujula && estado.norte === 'mano' ? false : true;
  if (estado.norte === 'mano' && conBrujula) setTimeout(() => { $('paso-norte').hidden = true; }, 2500);
  ponerListo();
}
function ponerListo() {
  estado.fase = 'puesta';
  $('barra').hidden = false;
  avisar(HI ? 'Arrastra con un dedo para moverlo. Con dos dedos lo giras.' : 'Arrastra con un dedo para moverla. Con dos dedos la giras.');
  setTimeout(() => { if (estado.fase === 'puesta' && estado.aviso?.startsWith('Arrastra')) avisar(''); }, 6000);
  actualizar();
}
$('b-brujula').addEventListener('click', () => fijarNorte(true));
$('b-giro').addEventListener('click', () => fijarNorte(false));

// Gestos sobre la capa: un dedo arrastra sobre el plano de la mesa, dos dedos giran.
const rayo = new THREE.Raycaster(), plano = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0), _p = new THREE.Vector3();
let gesto = null;
const enControl = (t) => !!(t && t.closest && t.closest('button, a, input, select, label, .barra, .tarjeta-norte'));
function puntoMesa(x, y) {
  const cam = E.renderer.xr.isPresenting ? E.renderer.xr.getCamera() : camara;
  const c = cam.cameras?.length ? cam.cameras[0] : cam;
  rayo.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1), c);
  plano.constant = -M.base.y;
  return rayo.ray.intersectPlane(plano, _p) ? _p.clone() : null;
}
addEventListener('touchstart', (e) => {
  // (en grupo la pieza no se arrastra ni se gira: saldría de su lugar respecto a la esquina)
  if (RC || estado.modo !== 'mesa' || !(estado.fase === 'norte' || estado.fase === 'puesta') || enControl(e.target)) return;
  const t = e.touches;
  if (t.length === 1) gesto = { tipo: 'mover', p: puntoMesa(t[0].clientX, t[0].clientY) };
  else if (t.length >= 2) gesto = { tipo: 'girar', a: Math.atan2(t[1].clientY - t[0].clientY, t[1].clientX - t[0].clientX) };
}, { passive: true });
addEventListener('touchmove', (e) => {
  if (!gesto) return;
  const t = e.touches;
  if (gesto.tipo === 'mover' && t.length === 1 && gesto.p) {
    const q = puntoMesa(t[0].clientX, t[0].clientY);
    if (q) { M.offset.add(q.clone().sub(gesto.p)); gesto.p = q; }
  } else if (t.length >= 2) {
    const a = Math.atan2(t[1].clientY - t[0].clientY, t[1].clientX - t[0].clientX);
    if (gesto.tipo !== 'girar') gesto = { tipo: 'girar', a };
    let d = a - gesto.a; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI;
    M.theta -= d; gesto.a = a;
    if (estado.norte === 'brujula') estado.norte = 'mano';
    estado.giros = (estado.giros || 0) + 1;
  }
}, { passive: true });
addEventListener('touchend', (e) => { if (!e.touches.length) gesto = null; }, { passive: true });
$('capa').addEventListener('beforexrselect', (e) => { if (enControl(e.target)) e.preventDefault(); });

function finMesa() {
  M.fuente?.cancel?.(); M.fuente = null; M.sesion = null; M.hit = null; M.ancla = null;
  removeEventListener('deviceorientationabsolute', enOrientacion);
  E.renderer.setAnimationLoop(null); E.renderer.xr.enabled = false;
  E.maqueta.position.set(0, 0, 0); E.maqueta.rotation.set(0, 0, 0);
  if (reticula) reticula.visible = false;
  if (ayudas) { ayudas.mira.visible = ayudas.otras.visible = ayudas.marca.visible = false; $('b-marcar').hidden = true; M.so = null; }
  parar();
  volverAlInicio();
}
function volverAlInicio() {
  document.body.classList.remove('con-escena', 'sin-camara', 'en-mesa');
  $('barra').hidden = true; $('paso-norte').hidden = true; $('b-cerrar').hidden = true; avisar('');
  const habiaError = estado.fase === 'error';
  estado.modo = null; if (!habiaError) estado.fase = 'inicio';
  for (const id of ['abrir-camara', 'sin-camara', 'sin-camara-ios', 'ver-aqui', 'sin-camara-2']) $(id).disabled = false;
  if (!habiaError) $('abrir-camara').textContent = 'Abrir la cámara';
}
$('b-cerrar').addEventListener('click', () => M.sesion?.end());
$('b-salir').addEventListener('click', () => {
  if (estado.modo === 'mesa') { M.sesion?.end(); return; }
  E?.renderer.setAnimationLoop(null); orbita?.dispose(); orbita = null; parar();
  volverAlInicio();
  $('volver').focus();
});

document.addEventListener('visibilitychange', () => {
  if (estado.modo !== 'sin-camara' || !E) return;
  E.renderer.setAnimationLoop(document.hidden ? null : bucle);
});

// ---------- inicio ----------
$('abrir-camara').addEventListener('click', abrirCamara);
for (const id of ['sin-camara', 'sin-camara-ios', 'ver-aqui', 'sin-camara-2']) $(id).addEventListener('click', (e) => verSinCamara(e.currentTarget));
(async () => {
  if (!zona) {
    estado.capacidad = await capacidad();
    // (en grupo, en un computador: cada pieza muestra su QR para escanearlo con el celular)
    if (RC && estado.capacidad === 'escritorio') { for (const i of document.querySelectorAll('.rc-qr')) i.hidden = false; $('rc-qr-nota').hidden = false; }
    estado.listo = true; return;
  }
  estado.capacidad = await capacidad();
  const secciones = { mesa: 'android', quicklook: 'iphone', escritorio: 'escritorio', 'android-sin-ar': 'android-sin-ar' };
  $(secciones[estado.capacidad]).hidden = false;
  if (estado.capacidad === 'quicklook') prepararIphone();
  if (estado.capacidad === 'escritorio') { $('qr').src = HI ? await HI.qr(new URL(`?hito=${zona.id}`, location.href).href) : `qr/${zona.id}.svg`; $('qr').alt = `Código QR para abrir «${zona.titulo}» en el teléfono`; }
  estado.listo = true;
})();
