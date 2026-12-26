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

  // Vistas elegidas a mano: [centro], zoom, inclinación y giro; en el teléfono, un poco más lejos.
  const LUGARES = [
    { id: 'plaza', nombre: 'Plaza de Bolívar', centro: [-74.0760, 4.5982], zoom: 17.9, pitch: 66, bearing: 130 },
    { id: 'centro', nombre: 'Centro Internacional', centro: [-74.0702, 4.6120], zoom: 16.6, pitch: 73, bearing: 25 },
    { id: 'barco', nombre: 'Virgilio Barco', centro: [-74.0885, 4.6570], zoom: 17.3, pitch: 64, bearing: 100 },
    { id: 'chapinero', nombre: 'Calle 72', centro: [-74.0585, 4.6535], zoom: 17.3, pitch: 79, bearing: 15 },
    { id: 'ladera', nombre: 'Ciudad Bolívar', centro: [-74.1600, 4.5475], zoom: 16.3, pitch: 74, bearing: 20, menos: 0 }
  ];

  function volar(l) {
    const movil = api.movil.matches;
    mapa.flyTo({ center: l.centro, zoom: l.zoom - (movil ? l.menos ?? 0.5 : 0), pitch: l.pitch, bearing: l.bearing, freezeElevation: true });
  }
  function ir(l) {
    if (api.es3d()) { volar(l); return; }
    // En 2D se prende el 3D: estas vistas son de pie en la ciudad. Al prender, mapa.js mueve la
    // cámara a su vista; la nuestra va después y gana.
    addEventListener('bogotwin:3d', () => volar(l), { once: true });
    const c = $('ver-3d');
    if (c) { c.checked = true; c.dispatchEvent(new Event('change', { bubbles: true })); }
  }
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
  async function compartir() {
    const url = enlace(location.href);
    // En el teléfono, la hoja de compartir del sistema; en el computador, copiar.
    if (api.movil.matches && navigator.share) {
      try { await navigator.share({ title: 'Bogotwin', url }); return; } catch (e) { if (e && e.name === 'AbortError') return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      decir('Copiamos el enlace de esta vista.');
    } catch {
      // Sin permiso del portapapeles: el enlace queda a la vista para copiarlo a mano.
      const c = el('input', { type: 'text', readOnly: true, value: url, 'aria-label': 'Enlace de esta vista' });
      decir('');
      aviso.replaceChildren('Copia este enlace: ', c);
      aviso.hidden = false;
      c.focus(); c.select();
    }
  }
  $('entrada-compartir').addEventListener('click', compartir);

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
  B.entrada = { LUGARES, ir, enlace, ponerFoto, pintarFoto };
})();
