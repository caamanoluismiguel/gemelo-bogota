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
  const D = o.datos ? URL.createObjectURL(await fetch(o.datos).then((r) => r.blob())) : null;
  const pre = `<base href="${vivo}"><script>(()=>{const b=${JSON.stringify(blobs)},D=${JSON.stringify(D)};const T=D?fetch(D).then(r=>r.arrayBuffer()):null;
    const f0=window.fetch.bind(window);
    window.fetch=(u,i)=>{const s=typeof u==='string'?u:u.url||String(u);if(D&&s.endsWith('catastro-pisos-bogota.pmtiles')){const g=new Headers((i&&i.headers)||u.headers||{}).get('range');const m=/bytes=(\\d+)-(\\d+)/.exec(g||'');return T.then(a=>{if(!m)return new Response(a.slice(0));const z=Math.min(+m[2]+1,a.byteLength),p=a.slice(+m[1],z);return new Response(p,{status:206,headers:{'Content-Length':String(p.byteLength),'Content-Range':'bytes '+m[1]+'-'+(z-1)+'/'+a.byteLength,'ETag':'"p"'}});});}return f0(u,i);};
    const d=Object.getOwnPropertyDescriptor(HTMLScriptElement.prototype,'src');
    Object.defineProperty(HTMLScriptElement.prototype,'src',{get:d.get,set(v){const n=String(v).split('/').pop().split('?')[0];d.set.call(this,b[n]||v);}});
  })();<\/script>`;
  for (const n of nombres) h = h.split(`src="${n}"`).join(`src="${blobs[n]}"`);
  h = h.replace(/<head>/, '<head>' + pre);
  history.replaceState(null, '', '/gemelo-bogota/' + o.vista);
  document.open(); document.write(h); document.close();
};
