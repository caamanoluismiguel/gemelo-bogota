// Solo para ensayar en el navegador: arma el sitio de un commit con las teselas de prueba.
window.__armar = async (o) => {
  const R = 'https://raw.githubusercontent.com/caamanoluismiguel/gemelo-bogota/';
  const vivo = 'https://caamanoluismiguel.github.io/gemelo-bogota/';
  const txt = (n) => fetch(R + o.commit + '/site/' + n).then((r) => { if (!r.ok) throw new Error(n + ' ' + r.status); return r.text(); });
  let h = await txt('index.html');
  h = h.replace(/<meta http-equiv="Content-Security-Policy"[^>]*>/, '').replace(/<script async src="registrar-sw.js"><\/script>/, '');
  const nombres = ['comun.js', 'mapa.js', 'edificios-luz.js', 'cielo-tapado.js', 'hitos.js'];
  const blobs = {};
  for (const n of nombres) blobs[n] = URL.createObjectURL(new Blob([await txt(n)], { type: 'text/javascript' }));
  const f0 = window.fetch.bind(window);
  window.__datos = o.datos; window.__pesos = {};
  const pre = `<base href="${vivo}"><script>(()=>{const b=${JSON.stringify(blobs)},D=${JSON.stringify(o.datos || null)};
    const f0=window.fetch.bind(window);
    window.fetch=(u,i)=>{const s=typeof u==='string'?u:u.url||String(u);if(D&&s.endsWith('catastro-pisos-bogota.pmtiles')){return f0(D,Object.assign({},i||{},u.headers?{headers:u.headers,signal:u.signal}:{}));}return f0(u,i);};
    const d=Object.getOwnPropertyDescriptor(HTMLScriptElement.prototype,'src');
    Object.defineProperty(HTMLScriptElement.prototype,'src',{get:d.get,set(v){const n=String(v).split('/').pop().split('?')[0];d.set.call(this,b[n]||v);}});
  })();<\/script>`;
  for (const n of nombres) h = h.split(`src="${n}"`).join(`src="${blobs[n]}"`);
  h = h.replace(/<head>/, '<head>' + pre);
  history.replaceState(null, '', '/gemelo-bogota/' + o.vista);
  document.open(); document.write(h); document.close();
};
