/* Conteo anónimo de visitas, sin cookies, con GoatCounter. Mismo esquema y misma cuenta que el visor del Edificio 106
   (docs/ANALITICA.md de ese repo). No se manda lo que la persona escribe ni busca. Solo cuenta en el sitio publicado. */
(function () {
  if (location.hostname !== 'caamanoluismiguel.github.io') return;
  var gc = window.goatcounter = window.goatcounter || {}, pre = 'bogotwin';
  if (location.hash === '#toggle-goatcounter') {   // excluir este navegador, o volver a contarlo
    try {
      var fuera = localStorage.getItem('skipgc') === 't';
      if (fuera) localStorage.removeItem('skipgc'); else localStorage.setItem('skipgc', 't');
      alert(fuera ? 'Este navegador vuelve a contarse en las visitas.' : 'Listo: las visitas de este navegador ya no se cuentan.');
    } catch (e) { }
    history.replaceState(null, '', location.pathname + location.search);
  }
  gc.path = function () { return location.pathname.replace(/index\.html$/, ''); };
  gc.referrer = function (r) { try { var u = new URL(r); return u.origin === location.origin ? r : u.origin + '/'; } catch (e) { return r; } };   // de otro sitio, solo el dominio
  var t = 0, marcas = [[30, '30s'], [120, '2min'], [300, '5min']];   // permanencia por tramos, solo con la página visible
  var reloj = setInterval(function () {
    if (document.visibilityState === 'hidden') return;
    t += 5;
    while (marcas.length && t >= marcas[0][0]) {
      var n = 'permanencia-' + marcas.shift()[1];
      if (gc.count) gc.count({ path: pre + '-' + n, title: n, event: true });
    }
    if (!marcas.length) clearInterval(reloj);
  }, 5000);
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://gc.zgo.at/count.v5.js';
  s.integrity = 'sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ';
  s.crossOrigin = 'anonymous';
  s.setAttribute('data-goatcounter', 'https://caamano.goatcounter.com/count');
  document.head.appendChild(s);
})();
