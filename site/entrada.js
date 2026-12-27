'use strict';
// Entrada: cinco lugares de un toque, compartir la vista y modo foto.
// La dirección del navegador ya guarda la vista (#zoom/lat/lon/giro/inclinación, ?3d y la hora
// del sol), así que compartir es pasar esa dirección. No se manda nada a ningún servidor.
(function () {
  const B = window.Bogotwin;
  const barra = document.getElementById('entrada');
  const api = B && B.mapaApi;
  if (!barra || !api || !api.mapa) return;   // sin WebGL no hay mapa que mostrar: la barra no sale
  const mapa = api.mapa, el = B.el, $ = (id) => document.getElementById(id);

  // Encuadres: cada botón abre una foto compuesta, con cielo arriba, los cerros detrás, la ciudad
  // en medio y un motivo claro. Hay dos por lugar, uno para pantalla ancha (el motivo queda a la
  // derecha, porque el panel tapa la izquierda) y otro para el teléfono parado, donde cabe poco
  // a los lados y el motivo va al centro.
  // Cada uno: [lon, lat] a donde mira la cámara, zoom para una pantalla de 800 px de alto,
  // inclinación, giro y suelo (metros sobre el mar en ese punto, leídos del mismo relieve del mapa).
  // El punto cae detrás del motivo, no encima: así la cámara queda baja y entra el cielo.
  const LUGARES = [
    // La catedral de tres cuartos, con la plaza delante y el corte entre Monserrate y Guadalupe detrás.
    // En el teléfono la mirada entra por la esquina entre el Palacio Liévano y el Capitolio.
    { id: 'plaza', nombre: 'Plaza de Bolívar', hora: 16.5 * 60,
      ancha: { centro: [-74.07245, 4.59832], zoom: 17.41, pitch: 85, bearing: 87.5, suelo: 2614 },
      alta: { centro: [-74.07443, 4.59813], zoom: 17.5, pitch: 83.5, bearing: 82.7, suelo: 2611 } },
    // La Colpatria contra el boquerón entre Monserrate y Guadalupe; el BD Bacatá equilibra a la derecha.
    { id: 'centro', nombre: 'Centro Internacional',
      ancha: { centro: [-74.06769, 4.60913], zoom: 16.42, pitch: 85, bearing: 132, suelo: 2617 },
      alta: { centro: [-74.06949, 4.61044], zoom: 16.47, pitch: 85, bearing: 134, suelo: 2603 } },
    // La biblioteca abajo, el parque que lleva la mirada y los Cerros Orientales de lado a lado.
    { id: 'barco', nombre: 'Virgilio Barco', hora: 16.25 * 60,
      ancha: { centro: [-74.08578, 4.65542], zoom: 17.25, pitch: 84, bearing: 126, suelo: 2551 },
      alta: { centro: [-74.08784, 4.65644], zoom: 17.5, pitch: 82, bearing: 133, suelo: 2551 } },
    // La avenida como línea que entra hasta el pie de los cerros.
    { id: 'chapinero', nombre: 'Calle 72',
      ancha: { centro: [-74.05506, 4.6562], zoom: 16.78, pitch: 85, bearing: 112, suelo: 2584 },
      alta: { centro: [-74.057, 4.65637], zoom: 16.85, pitch: 85, bearing: 120, suelo: 2575 } },
    // El barrio en primer plano, la sabana llena de ciudad y los cerros al otro lado.
    { id: 'ladera', nombre: 'Ciudad Bolívar',
      ancha: { centro: [-74.15858, 4.54869], zoom: 16.95, pitch: 79, bearing: 37, suelo: 2788 },
      alta: { centro: [-74.15951, 4.5491], zoom: 17, pitch: 82, bearing: 28, suelo: 2830 } }
  ];
  // Las cinco de la tarde: sol bajo desde el occidente, que da de frente a los cerros y a las
  // fachadas que se ven, porque todas las fotos miran al oriente. Donde el motivo queda en sombra a esa hora, un poco antes («hora»).
  const HORA_FOTO = 17 * 60;

  // La hora de la foto se pone si el sol va en «Ahora» o si la había puesto otro de estos botones.
  // Una hora elegida a mano (o que venía en el enlace) se respeta.
  let horaMia = null;
  function luz(l) {
    const quiero = l.hora || HORA_FOTO;
    const sb = B.solBarra, s = sb && sb.estado;
    if (!s) {
      // La barra del sol todavía no ha llegado (enlace sin sombras, o primer segundo de la visita).
      // Si la persona ya la quitó, no se vuelve a prender.
      if (B.prenderSombras) B.prenderSombras().then(() => { if (B.solBarra) { B.solBarra.prender(); luz(l); } }).catch(() => {});
      return;
    }
    if (!s.activo) return;
    if (s.ahora || s.min === horaMia) { sb.ponerHora(quiero); horaMia = s.min; } else horaMia = null;
  }

  // El campo de visión del mapa es fijo de arriba abajo, así que el zoom se corrige con el alto de
  // la pantalla: la misma foto sale en cualquier aparato. Tope 17,5: más cerca, el mapa no deja
  // inclinar tanto y se pierde el cielo.
  function encuadre(l) {
    const c = mapa.getContainer(), an = c.clientWidth, al = c.clientHeight;
    const v = an < al * 0.8 ? l.alta : l.ancha;
    return { suelo: v.suelo, vista: { center: v.centro, zoom: Math.min(l.tope || 17.5, v.zoom + Math.log2(al / 800)), pitch: v.pitch, bearing: v.bearing } };
  }

  // Con la cámara casi acostada, un error de 10 m en la altura del suelo corre la foto más de 100 m.
  // MapLibre 5.24 vuela con la altura del punto de salida y al llegar corrige moviendo el centro:
  // desde lejos la cámara caía en otro barrio. Por eso la altura se lleva aquí, paso a paso, del
  // suelo de salida al de llegada, y al final se clava la vista exacta.
  function volar({ suelo, vista }, { alEmpezar, alLlegar, sinVuelo, duracion } = {}) {
    mapa.stop();                       // un vuelo anterior termina aquí y suelta lo suyo
    if (alEmpezar) alEmpezar();
    // Con movimiento reducido MapLibre salta sin pasar por el vuelo: se salta aquí, con su altura.
    if (sinVuelo || (typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches)) {
      api.soltarPitch(true);
      mapa.transformCameraUpdate = () => ({ elevation: suelo });
      mapa.jumpTo(vista);
      mapa.transformCameraUpdate = null;
      api.soltarPitch(false);
      if (alLlegar) alLlegar(true);
      return;
    }
    const alt = mapa.getCenterElevation();
    const desde = alt > 1000 ? alt : suelo;   // recién prendido el 3D todavía no hay relieve
    let k = 0;
    api.soltarPitch(true);
    mapa.transformCameraUpdate = () => ({ elevation: desde + (suelo - desde) * k });
    mapa.once('moveend', () => {
      mapa.transformCameraUpdate = null;
      if (k === 1) mapa.jumpTo(vista);
      api.soltarPitch(false);
      if (alLlegar) alLlegar(k === 1);
    });
    mapa.flyTo(Object.assign({ freezeElevation: true, easing: (t) => (k = t < 0.5 ? 4 * t * t * t : 1 - (2 - 2 * t) ** 3 / 2) }, duracion ? { duration: duracion } : null, vista));
  }
  function en3d(hacer) {
    if (api.es3d()) { hacer(); return; }
    // En 2D se prende el 3D: estas vistas son de pie en la ciudad. Al prender, mapa.js mueve la
    // cámara a su vista; la nuestra va después y gana.
    addEventListener('bogotwin:3d', hacer, { once: true });
    const c = $('ver-3d');
    if (c) { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  const ir = (l, o) => en3d(() => verFoto(l, o));
  // Una foto: la vista exacta de l y su hora de luz. Las de los hitos van más cerca que las de los
  // lugares (tope 20,6: en una ventana alta se acerca más y es la misma foto); ahí el mapa deja la cámara baja solo mientras nadie cambie el zoom.
  function verFoto(l, o) {
    const e = encuadre(l);
    api.fijarFoto(l.tope ? e.vista : null);
    volar(e, Object.assign({ alEmpezar: () => luz(l), alLlegar: () => luz(l) }, o && o.duracion ? Object.assign({}, o, { duracion: o.duracion(e.vista) }) : o));
  }
  // Deja la hora como va de verdad, si la que hay la puso una foto.
  function soltarLuz() {
    const s = B.solBarra && B.solBarra.estado;
    if (s && s.activo && !s.ahora && s.min === horaMia) B.solBarra.ponerAhora();
    horaMia = null;
  }
  B.camara = { volar, en3d, foto: verFoto, soltarLuz, horaDeFoto: () => horaMia, lugar: (id) => ir(LUGARES.find((l) => l.id === id)) };
  const lugares = $('entrada-lugares');
  for (const l of LUGARES) {
    const b = el('button', { clase: 'chip', type: 'button', texto: l.nombre });
    b.addEventListener('click', () => ir(l));
    lugares.append(b);
  }

  // ── Compartir ──
  const aviso = $('entrada-aviso');
  let tAviso = null;
  function decir(texto) {
    clearTimeout(tAviso);
    aviso.textContent = texto;
    aviso.hidden = !texto;
    if (texto) tAviso = setTimeout(() => decir(''), 5000);
  }
  // La vista de ahora. Se quitan la pestaña del panel y la pregunta: quien abre el enlace quiere
  // ver la ciudad, no el panel de otra persona.
  function enlace(href) {
    const u = new URL(href);
    for (const k of ['p', 'q', 'sw']) u.searchParams.delete(k);
    return u.href;
  }
  async function compartir(avisar = decir) {
    const url = enlace(location.href);
    // En el teléfono, la hoja de compartir del sistema; en el computador, copiar.
    if (api.movil.matches && navigator.share) {
      try { await navigator.share({ title: 'Bogotwin', url }); return; } catch (e) { if (e && e.name === 'AbortError') return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      avisar('Copiamos el enlace de esta vista.');
    } catch {
      if (avisar !== decir) { avisar('No pudimos copiar. Copia la dirección del navegador.'); return; }
      // Sin permiso del portapapeles: el enlace queda a la vista para copiarlo a mano.
      const c = el('input', { type: 'text', readOnly: true, value: url, 'aria-label': 'Enlace de esta vista' });
      decir('');
      aviso.replaceChildren('Copia este enlace: ', c);
      aviso.hidden = false;
      c.focus(); c.select();
    }
  }
  $('entrada-compartir').addEventListener('click', () => compartir());

  // ── Modo foto ──
  // Quita todo lo que tapa la ciudad menos el crédito de OpenStreetMap, que su licencia pide a la vista.
  const foto = $('foto-barra');
  function ponerFoto(si) {
    document.body.classList.toggle('modo-foto', si);
    if (B.calidad) B.calidad.ponerEntera(si);   // la foto sale con toda la nitidez
    foto.hidden = !si;
    window.dispatchEvent(new CustomEvent('bogotwin:panel', { detail: { plegado: true, hoja: B.panelUi ? B.panelUi.estado.hoja : 'asomada' } }));
    if (si) $('foto-guardar').focus(); else $('entrada-foto').focus();
  }
  $('entrada-foto').addEventListener('click', () => ponerFoto(true));
  $('foto-salir').addEventListener('click', () => ponerFoto(false));
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && document.body.classList.contains('modo-foto')) ponerFoto(false); });

  // La foto lleva su pie con las fuentes: las licencias (ODbL y CC BY) piden el crédito también
  // en la imagen, y así se sabe qué es medido y qué es dibujo.
  const CREDITO = ['Bogotwin, gemelo digital abierto e independiente de Bogotá',
    'Datos: © OpenStreetMap (ODbL); UAECD, SDP, IDECA y Jardín Botánico (CC BY 4.0); Copernicus. Alturas a 3 m por piso y fachadas supuestas.'];
  function hora() {
    const f = document.querySelector('#sol-barra:not([hidden]) .sb-fecha');
    return f ? f.textContent.replace(/\s+/g, ' ').trim() : '';
  }
  // Parte un texto en renglones que quepan en el ancho.
  function renglones(g, texto, ancho) {
    const r = [];
    let act = '';
    for (const w of texto.split(' ')) {
      if (act && g.measureText(act + ' ' + w).width > ancho) { r.push(act); act = w; } else act = act ? act + ' ' + w : w;
    }
    return act ? r.concat(act) : r;
  }
  function pintarFoto(lienzo) {
    const W = lienzo.width, H = lienzo.height;
    const k = Math.max(1, Math.min(W, H) / 700), m = Math.round(14 * k), letra = Math.round(13 * k);
    const c = document.createElement('canvas');
    const g = c.getContext('2d');
    const fuente = (peso) => `${peso} ${letra}px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif`;
    c.width = W;
    const h = hora();
    const partir = (peso, texto) => { g.font = fuente(peso); return [fuente(peso), renglones(g, texto, W - 2 * m)]; };
    const lineas = [partir(700, CREDITO[0] + (h ? '. ' + h : '')), partir(400, CREDITO[1])];
    const n = lineas.reduce((s, l) => s + l[1].length, 0), paso = Math.round(letra * 1.45);
    const pie = n * paso + 2 * m - (paso - letra);
    c.height = H + pie;               // cambiar el alto borra el lienzo: se pinta después
    g.drawImage(lienzo, 0, 0);
    g.fillStyle = '#ffffff';
    g.fillRect(0, H, W, pie);
    g.fillStyle = '#1f1f1f';
    g.textBaseline = 'top';
    let y = H + m;
    for (const [f, ls] of lineas) { g.font = f; for (const l of ls) { g.fillText(l, m, y, W - 2 * m); y += paso; } }
    return c;
  }
  function guardar() {
    const b = $('foto-guardar');
    b.disabled = true;
    const listo = (texto) => { b.disabled = false; b.textContent = texto; setTimeout(() => { b.textContent = 'Guardar foto'; }, 3000); };
    // El lienzo del mapa solo se puede leer dentro del cuadro en que se dibuja.
    mapa.once('render', () => {
      try {
        pintarFoto(mapa.getCanvas()).toBlob((blob) => {
          if (!blob) { listo('No se pudo guardar'); return; }
          const a = el('a', { href: URL.createObjectURL(blob) });
          a.download = 'bogotwin-' + new Date(Date.now() - 5 * 3600000).toISOString().slice(0, 16).replace(/[T:]/g, '-') + '.jpg';
          document.body.append(a);
          a.click();
          a.remove();
          setTimeout(() => URL.revokeObjectURL(a.href), 10000);
          listo('Foto guardada');
        }, 'image/jpeg', 0.92);
      } catch { listo('No se pudo guardar'); }
    });
    mapa.triggerRepaint();
  }
  $('foto-guardar').addEventListener('click', guardar);

  barra.hidden = false;
  B.entrada = { LUGARES, encuadre, ir, enlace, compartir, ponerFoto, pintarFoto };
})();
