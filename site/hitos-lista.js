'use strict';
// Los 100 hitos en 3D: la lista por zonas y la ficha corta con «Anterior» y «Siguiente». Baja la
// primera vez que alguien la abre (o con ?hito=<id>). Vive dentro de #panel y tapa lo demás mientras
// está abierta. La cámara la pone entrada.js (B.camara); los datos, hitos/visitas.json.
(function (raiz) {
  // ── Cuentas sin pantalla (se prueban en pruebas/hitos-lista.prueba.js) ──
  const seguidos = (zonas) => zonas.flatMap((z) => z.hitos.map((h) => Object.assign({ zona: z.nombre }, h)));
  // El de al lado, dando la vuelta: después del último va el primero.
  const vecino = (lista, id, paso) => {
    const i = lista.findIndex((h) => h.id === id);
    return i < 0 ? null : lista[(i + paso + lista.length) % lista.length];
  };
  // La dirección con el hito puesto (o sin él) y todo lo demás igual.
  function direccion(href, id, hash) {
    const u = new URL(href);
    if (id) u.searchParams.set('hito', id); else u.searchParams.delete('hito');
    if (hash != null) u.hash = hash;
    return u.pathname + u.search + u.hash;
  }
  // Hasta dónde se deja inclinar el mapa según el zoom: la misma cuenta de mapa.js (pitchMax).
  const topePitch = (z) => z <= 17.5 ? 85 : z >= 18 ? 72 : 85 - (z - 17.5) * 26;
  // Encuadre: proyecta el volumen del hito (contorno por alto) con la cámara del mapa y busca a qué
  // distancia y con qué centro cabe en la parte libre de la pantalla. h: {lon, lat, alto, contorno en
  // metros [este, norte], vista: {giro, inclinacion?, zoom?}}. libre: {x0, x1, y0, y1} en píxeles.
  // Una torre (más alta que ancha) baja la cámara; un edificio bajo la sube.
  function encuadre(h, W, H, libre) {
    const R = Math.PI / 180, T = 40075016.686, v = h.vista, b = v.giro * R, al = h.alto, L = libre;
    const an = Math.max(...h.contorno.map(([e, n]) => Math.abs(e * Math.cos(b) - n * Math.sin(b)))) * 2;
    const pitch = v.inclinacion ?? Math.round(Math.min(74, Math.max(60, 60 + 14 * (al / an - 0.4) / 1.1)));
    const t = pitch * R, F = H / 2 / Math.tan(36.87 * R / 2), porPx = (z) => T * Math.cos(h.lat * R) / 512 / 2 ** z;
    const q = [];
    for (const [e, n] of h.contorno) for (const z of [0, al]) q.push([e * Math.sin(b) + n * Math.cos(b), e * Math.cos(b) - n * Math.sin(b), z]);
    const cx = (L.x0 + L.x1) / 2 - W / 2, cy = H / 2 - (L.y0 + L.y1) / 2;
    const lw = (L.x1 - L.x0) * (W < H * 0.8 ? 0.86 : 0.62), lh = (L.y1 - L.y0) * (al > an ? 0.8 : 0.62);
    const cerca = F * porPx(18.9);
    let D = Math.max(cerca, 3 * Math.max(an, al)), a = 0, d = 0;
    for (let i = 0; i < 80; i++) {
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (const [f, r, z] of q) {
        const u = f - a, k = F / (D + u * Math.sin(t) - z * Math.cos(t)), x = (r - d) * k, y = (u * Math.cos(t) + z * Math.sin(t)) * k;
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
      D = v.zoom ? F * porPx(v.zoom + Math.log2(H / 800)) : Math.max(cerca, D * Math.max((x1 - x0) / lw, (y1 - y0) / lh) ** 0.5);
      d += ((x0 + x1) / 2 - cx) * D / F * 0.7;
      a += ((y0 + y1) / 2 - cy) * D / F / Math.cos(t) * 0.35;
    }
    const zoom = Math.log2(T * Math.cos(h.lat * R) / 512 / (D / F));
    const e = a * Math.sin(b) + d * Math.cos(b), n = a * Math.cos(b) - d * Math.sin(b);
    return { suelo: h.suelo, vista: { center: [h.lon + e / 111319.49 / Math.cos(h.lat * R), h.lat + n / 111319.49], zoom, pitch: Math.min(pitch, topePitch(zoom)), bearing: v.giro } };
  }
  // Milisegundos de vuelo: el vecino no se siente brusco y el más lejano no pasa de 6 segundos.
  function duracion([lon, lat], giro, vista) {
    const km = Math.hypot((vista.center[0] - lon) * 110.95, (vista.center[1] - lat) * 111.32);
    const gira = Math.abs(((vista.bearing - giro) % 360 + 540) % 360 - 180);
    return Math.round(1000 * Math.min(6, Math.max(1.6 + Math.log2(1 + km), 0.015 * gira)));
  }
  const puro = { seguidos, vecino, direccion, encuadre, topePitch, duracion };
  if (typeof module === 'object' && module.exports) { module.exports = puro; return; }

  const B = raiz.Bogotwin, api = B.mapaApi, mapa = api.mapa, el = B.el;
  const panel = document.getElementById('panel');
  const caja = el('section', { id: 'hitos-panel', 'aria-label': '100 hitos en 3D' });
  caja.hidden = true;
  const voz = el('p', { clase: 'oculto', role: 'status' });
  caja.append(voz);
  const dentro = el('div', { clase: 'hl' });
  caja.append(dentro);
  panel.append(caja);

  let datos = null, lista = [], actual = null, vista = null, volverA = null, corrido = 0, turno = 0;

  const boton = (texto, alTocar, clase) => {
    const b = el('button', { type: 'button', clase: 'boton-edn ' + (clase || 'secundario'), texto });
    b.addEventListener('click', alTocar);
    return b;
  };
  // vista: null (cerrado), 'lista' o 'ficha'. mapa.js vuelve a medir lo que tapa el panel.
  function poner(v) {
    vista = v;
    caja.hidden = !v;
    if (v) panel.dataset.hitos = v; else delete panel.dataset.hitos;
    document.body.classList.toggle('con-hitos', !!v);
    document.body.classList.toggle('con-ficha-hito', v === 'ficha');
    if (v !== 'ficha') B.mapaApi.limpiarFoto(false);
    const hoja = B.panelUi ? B.panelUi.estado.hoja : 'asomada';
    raiz.dispatchEvent(new CustomEvent('bogotwin:panel', { detail: { plegado: hoja === 'asomada', hoja } }));
  }

  // ── Historia: atrás va de la ficha a la lista y de la lista al mapa ──
  const hashAhora = () => (mapa._hash && mapa._hash.getHashString ? mapa._hash.getHashString() : location.hash);
  function anotar(estado, id, nueva) {
    history[nueva ? 'pushState' : 'replaceState'](estado, '', direccion(location.href, id, hashAhora()));
  }
  addEventListener('popstate', (e) => {
    const s = e.state && e.state.hitos;
    // MapLibre lee la dirección vieja y saltaría a esa vista: se le deja la de ahora.
    if (s || vista) history.replaceState(e.state, '', direccion(location.href, s && s !== 'lista' ? s : null, hashAhora()));
    if (!s) { if (vista) cerrar(true); } else if (s === 'lista') verLista(true); else ir(s, { callado: true });
  });

  function traer() {
    if (datos) return Promise.resolve(datos);
    return fetch('hitos/visitas.json').then((r) => { if (!r.ok) throw new Error('visitas: ' + r.status); return r.json(); })
      .then((d) => { lista = seguidos(d.zonas); return datos = d; });
  }

  // ── Lista ──
  function cabeza(titulo) {
    const t = el('h2', { clase: 'hl-titulo', tabIndex: -1, texto: titulo });
    return [t, el('div', { clase: 'hl-cabeza' }, t, boton('Cerrar', () => cerrar()))];
  }
  function abrir() {
    if (!vista) { volverA = document.activeElement; anotar({ hitos: 'lista' }, null, true); }
    verLista();
  }
  function verLista(callado) {
    const [t, arriba] = cabeza('100 hitos en 3D');
    const cuerpo = el('div', { clase: 'hl-cuerpo' });
    dentro.replaceChildren(arriba, cuerpo);
    poner('lista');
    if (!datos) {
      cuerpo.append(el('p', { clase: 'nota', texto: 'Cargando los hitos…' }));
      if (!callado) t.focus();
      traer().then(() => { if (vista === 'lista') verLista(callado); }).catch(() => {
        if (vista !== 'lista') return;
        cuerpo.replaceChildren(el('p', { clase: 'nota', texto: 'No pudimos traer la lista. Revisa la conexión.' }), boton('Intentar de nuevo', () => verLista()));
      });
      return;
    }
    let elegido = null;
    for (const z of datos.zonas) {
      const ul = el('ul', { clase: 'hl-lista' });
      for (const h of z.hitos) {
        const b = el('button', { type: 'button', clase: 'hl-renglon' }, el('b', { texto: h.nombre }), h.de ? el('span', { texto: h.de }) : null);
        if (h.id === actual) { b.setAttribute('aria-current', 'true'); elegido = b; }
        b.addEventListener('click', () => { corrido = cuerpo.scrollTop; ir(h.id); });
        ul.append(el('li', null, b));
      }
      if (z.plaza) {
        const b = el('button', { type: 'button', clase: 'hl-renglon' }, el('b', { texto: 'Plaza de Bolívar' }), el('span', { texto: 'Aparte de los 100: la plaza y lo que la rodea, 9 piezas' }));
        b.addEventListener('click', () => { cerrar(); B.camara.lugar('plaza'); });
        ul.append(el('li', null, b));
      }
      cuerpo.append(el('h3', { clase: 'hl-zona' }, z.nombre + ' ', el('span', { texto: String(z.hitos.length) })), ul);
    }
    cuerpo.scrollTop = corrido;
    if (elegido) { elegido.focus({ preventScroll: true }); elegido.scrollIntoView({ block: 'nearest' }); } else t.focus();
  }

  // ── Ficha ──
  function pintarFicha(h, mio) {
    const n = lista.findIndex((x) => x.id === h.id) + 1;
    const titulo = el('h2', { clase: 'hl-titulo', tabIndex: -1, texto: h.nombre });
    const estado = el('p', { clase: 'nota hl-estado', role: 'status' });
    estado.hidden = true;
    const datosH = el('p', { clase: 'hl-datos' }, h.de || null);
    for (const a of h.altos || []) datosH.append(h.de || datosH.childNodes.length > 1 ? el('br') : '', `${a.que || 'Alto'}: ${a.valor} `, B.marca(a.tipo));
    const mas = el('details', { clase: 'hl-mas' }, el('summary', { texto: 'Más sobre el modelo' }), el('div'));
    mas.addEventListener('toggle', () => {
      const c = mas.lastElementChild;
      if (mas.open && !c.dataset.listo) masDatos(h.id, c);
      raiz.dispatchEvent(new CustomEvent('bogotwin:panel', { detail: { plegado: true, hoja: 'asomada' } }));
    });
    const paso = (texto, d) => { const b = boton(texto, () => mover(d), 'secundario'); b.dataset.paso = d; return b; };
    // En el teléfono la ficha esconde la fila de arriba, donde está «Compartir»: aquí va el suyo.
    const compartir = boton('Compartir', () => B.entrada.compartir((t) => { compartir.textContent = 'Listo'; voz.textContent = t; if (/^No/.test(t)) { compartir.textContent = 'Compartir'; estado.hidden = false; estado.textContent = t; } }), 'secundario hl-compartir');
    // A la mesa (ar/): un enlace simple; al tocarlo lleva la vista de ahora para poder volver.
    const mesa = el('a', { clase: 'hl-mesa', href: 'ar/?hito=' + h.id, 'aria-label': 'Ponlo en tu mesa' }, el('span', { clase: 'hl-largo', texto: 'Ponlo en tu mesa' }), el('span', { clase: 'hl-corto', texto: 'En tu mesa' }));
    mesa.addEventListener('click', () => { mesa.href = 'ar/?hito=' + h.id + '&volver=' + encodeURIComponent(location.search + hashAhora()); });
    const luz = el('p', { clase: 'nota hl-luz' });
    luz.hidden = true;
    dentro.replaceChildren(
      el('div', { clase: 'hl-cabeza' }, el('p', { clase: 'hl-donde', texto: `${h.zona}, ${n}\u00a0de\u00a0${lista.length}` }), compartir, boton('Cerrar', () => cerrar())),
      el('div', { clase: 'hl-ficha' }, titulo, datosH, luz, estado, mesa, mas),
      el('div', { clase: 'hl-botones', role: 'group', 'aria-label': 'Pasar de un hito a otro' }, boton('Lista', alaLista), paso('Anterior', -1), paso('Siguiente', 1)));
    dentro.querySelector('[data-paso="1"]').classList.remove('secundario');
    // Mientras baja el modelo se ve la caja de Catastro: se dice, y se quita al llegar.
    const desde = Date.now();
    (function mirar() {
      if (mio !== turno || vista !== 'ficha') return;
      const capa = B.hitosCapa && B.hitosCapa(), e = capa && capa.estadoDe ? capa.estadoDe(h.id) : null;
      const seg = (Date.now() - desde) / 1000;
      const texto = !B.hitosCapa ? 'Este navegador no muestra los modelos 3D. Ves el volumen de Catastro.'
        : e === 'listo' ? '' : e === 'caida' || e === 'falla' || seg > 25 ? 'El modelo no cargó. Ves el volumen de Catastro.' : seg > 1.5 ? 'Trayendo el modelo…' : '';
      if (estado.textContent !== texto) {
        estado.textContent = texto; estado.hidden = !texto;
        raiz.dispatchEvent(new CustomEvent('bogotwin:panel', { detail: { plegado: true, hoja: 'asomada' } }));
      }
      if (e !== 'listo' && B.hitosCapa && seg < 60) setTimeout(mirar, 500);
    })();
    return titulo;
  }
  function masDatos(id, c) {
    c.replaceChildren(el('p', { clase: 'nota', texto: 'Trayendo los datos…' }));
    const capa = B.hitosCapa && B.hitosCapa(), ya = capa && capa.catalogo();
    (ya ? Promise.resolve(ya) : fetch('hitos/catalogo.json').then((r) => r.json())).then((cat) => {
      const h = cat.hitos.find((x) => x.id === id), a = h.arquitectura || {};
      const filas = [['Materiales', a.materiales], ['Estilo', a.estilo], ['Uso', a.uso_actual], ['Fuente del modelo', h.fuente]];
      c.replaceChildren(...filas.filter(([, v]) => v && v.length).map(([k, v]) => el('div', null, el('b', { texto: k + ': ' }), Array.isArray(v) ? v.join(', ') : String(v))));
      if (h.licencia) c.append(B.meta({ tipo: h.tipo === 'fotogrametria' ? 'medido' : 'supuesto', fuente: h.autor || 'Bogotwin', licencia: h.licencia }));
      if (h.procedencia) c.append(B.enlace(new URL(h.procedencia, location.href).href, 'Cómo se hizo este modelo'));
      c.dataset.listo = '1';
    }).catch(() => c.replaceChildren(el('p', { clase: 'nota', texto: 'No pudimos traer los datos. Cierra y abre este bloque para intentar de nuevo.' }))).finally(() => {
      raiz.dispatchEvent(new CustomEvent('bogotwin:panel', { detail: { plegado: true, hoja: 'asomada' } }));
    });
  }
  // opciones: callado (no toca la historia), sinVuelo (salta), quieto (deja la cámara donde está),
  // inicio (viene del enlace: no roba el foco ni suma un paso a la historia).
  function ir(id, o = {}) {
    const mio = ++turno;
    return traer().then(() => {
      if (mio !== turno) return false;
      const h = lista.find((x) => x.id === id);
      if (!h) { if (o.inicio) anotar(null, null, false); return false; }
      const antes = vista;
      if (!antes) volverA = document.activeElement;
      actual = id;
      if (!o.callado) anotar({ hitos: id, desdeLista: antes === 'lista' || !!(antes === 'ficha' && history.state && history.state.desdeLista) }, id, antes !== 'ficha' && !o.inicio);
      const titulo = pintarFicha(h, mio);
      poner('ficha');
      const n = lista.indexOf(h) + 1;
      voz.textContent = `${h.nombre}, ${n} de ${lista.length}`;
      if (o.paso) dentro.querySelector(`[data-paso="${o.paso}"]`).focus(); else if (!o.quieto && !o.inicio) titulo.focus();
      if (!o.quieto) volarA(h, o.sinVuelo);
      return true;
    });
  }
  // Lo que el panel y los botones dejan libre, medido con la ficha ya pintada.
  function libre() {
    const c = mapa.getContainer(), W = c.clientWidth, H = c.clientHeight, p = panel.getBoundingClientRect();
    if (api.movil.matches) return [W, H, { x0: 16, x1: W - 16, y0: 56, y1: Math.max(200, p.top - 12) }];
    const s = document.getElementById('sol-barra');
    return [W, H, { x0: p.right + 12, x1: W - 60, y0: 100, y1: s && !s.hidden ? s.getBoundingClientRect().top - 12 : H - 40 }];
  }
  function volarA(h, sinVuelo) {
    B.camara.en3d(() => {
      if (actual !== h.id || vista !== 'ficha') return;
      const lente = document.querySelector('input[name="lente"][value="como-se-ve"]');
      if (lente && !lente.checked) { lente.checked = true; lente.dispatchEvent(new Event('change', { bubbles: true })); }
      const c = mapa.getCenter(), dura = (v) => duracion([c.lng, c.lat], mapa.getBearing(), v);
      // La toma de director de fotografía (pipelines/hitos/tomas.json); sin ella, el encuadre calculado.
      if (h.toma) { B.camara.foto(h.toma, { sinVuelo, duracion: dura }); decirLuz(h); return; }
      const e = encuadre(h, ...libre());
      B.camara.volar(e, { sinVuelo, duracion: dura(e.vista) });
    });
  }
  // La hora la escogió la foto: se dice en la ficha y se puede volver a la de verdad.
  function decirLuz(h, n = 0) {
    if (actual !== h.id || vista !== 'ficha') return;   // ya va en otro hito
    const hora = h.toma.hora;
    const p = dentro.querySelector('.hl-luz'), s = B.solBarra && B.solBarra.estado;
    if (!p) return;
    if ((!s || B.camara.horaDeFoto() !== hora || s.min !== hora) && n < 20) { setTimeout(() => decirLuz(h, n + 1), 400); return; }
    p.hidden = !s || !s.activo || s.ahora || s.min !== hora;
    if (p.hidden) return;
    const h12 = Math.floor(hora / 60) % 12 || 12, m = String(hora % 60).padStart(2, '0');
    const ahora = boton('Ver con la luz de ahora', () => { B.camara.soltarLuz(); p.hidden = true; }, 'hl-ahora');
    ahora.setAttribute('aria-label', 'Ver con la luz de ahora');
    ahora.replaceChildren(el('span', { clase: 'hl-largo', texto: 'Ver con la luz de ahora' }), el('span', { clase: 'hl-corto', texto: 'Luz de ahora' }));
    p.replaceChildren(el('span', { texto: `Luz de las ${h12}:${m}\u00a0${hora < 720 ? 'a' : 'p'}.\u00a0m. ` }), ahora);
  }
  function mover(paso) { const v = vecino(lista, actual, paso); if (v) ir(v.id, { paso }); }
  function alaLista() {
    if (history.state && history.state.desdeLista) history.back();
    else { anotar({ hitos: 'lista' }, null, false); verLista(); }
  }
  function cerrar(callado) {
    turno++;
    if (!callado) anotar(null, null, false);
    poner(null);
    B.camara.soltarLuz();
    dentro.replaceChildren();
    const f = volverA && volverA.isConnected && volverA.offsetParent ? volverA : document.getElementById('entrada-hitos');
    volverA = null;
    if (f) f.focus();
  }
  caja.addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    e.stopPropagation();
    if (vista === 'ficha') alaLista(); else cerrar();
  });

  B.hitosLista = { abrir, ir, cerrar, vista: () => vista, tiene: (id) => lista.some((h) => h.id === id), actual: () => actual };
})(typeof window !== 'undefined' ? window : globalThis);
