'use strict';
// Buscar sitios, calles y esquinas. Entiende «Plaza de Bolívar», «cll 82», «la 72 con séptima» y
// una dirección como «Carrera 11 # 82-71». Todo se resuelve aquí, en el navegador: no se le manda
// a nadie lo que la persona escribe.
//
// Junta archivos que se publican aparte, cada uno con su licencia: límites y barrios
// (buscador.json, CC BY), calles, parques y edificios con nombre (calles.json, OSM, ODbL) y
// estaciones (TransMilenio, CC BY-SA; Metro, CC BY). Cada resultado dice de cuál salió.
//
// Una esquina se halla cruzando los trazos de las dos vías, simplificados a unos 12 m: es un
// punto inferido, no una dirección oficial. La placa («-71») no se usa para mover el punto.
(function (raiz) {
  const RAD = Math.PI / 180;
  const KX = 111320 * Math.cos(4.65 * RAD), KY = 110574;
  const sinTildes = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const limpio = (s) => sinTildes(s).replace(/[^a-z0-9ñ#]+/g, ' ').replace(/\s+/g, ' ').trim();

  // ── Leer una vía ──
  const TIPOS = [
    ['carrera', 'avenida carrera|av carrera|av cra|av kr|carrera|carr|cra|crr|kra|kr|cr|ak|k'],
    ['calle', 'avenida calle|av calle|av cll|av cl|calle|cll|cl|ac|c'],
    ['diagonal', 'avenida diagonal|diagonal|diag|dg'],
    ['transversal', 'avenida transversal|transversal|transv|trans|tranv|tv|tr']
  ];
  const TIPO = {};
  for (const [t, vs] of TIPOS) for (const v of vs.split('|')) TIPO[v] = t;
  const PALABRAS = Object.keys(TIPO).sort((a, b) => b.length - a.length).join('|');
  // Número con su letra, su «bis» y su orientación: 82, 82a, 18j bis a, 26 sur, 26a este.
  const NUM = '(\\d{1,3})(?!\\d)(?: ?(?![xy] )([a-z])(?![a-z0-9]))?( ?bis(?: ?([a-z])(?![a-z0-9]))?)?(?: (sur|este|norte|s|e)(?![a-z0-9]))?';
  const RE_VIA = new RegExp('^(?:(' + PALABRAS + ') ?)' + NUM);
  const RE_NUM = new RegExp('^' + NUM);
  // Vías con nombre propio y su número. Son los nombres de uso común en Bogotá.
  const APODOS = [
    [/\b(?:avenida |av |la |carrera )?septima\b/, 'carrera 7'],
    [/\b(?:avenida |av |la )?caracas\b/, 'carrera 14'],
    [/\b(?:avenida |av |la )?(?:nqs|norte quito sur)\b/, 'carrera 30'],
    [/\b(?:avenida |av |la )?boyaca\b/, 'carrera 72'],
    [/\b(?:avenida |av |la )?ciudad de cali\b/, 'carrera 86'],
    [/\b(?:la )?(?:autopista norte|autonorte|auto norte)\b/, 'carrera 45'],
    [/\b(?:avenida |av )el ?dorado\b/, 'calle 26']
  ];
  const armar = (tipo, m, i) => ({ tipo, n: Number(m[i]), clave: tipo + ' ' + Number(m[i]) + (m[i + 1] || '') + (m[i + 2] ? ' bis' + (m[i + 3] ? ' ' + m[i + 3] : '') : '') +
    ({ sur: ' sur', s: ' sur', este: ' este', e: ' este' }[m[i + 4]] || '') });
  // Una vía al comienzo del texto: { tipo, n, clave, resto } o null. sinTipo: el tipo si solo hay número.
  function leerVia(t, sinTipo) {
    let m = RE_VIA.exec(t);
    if (m) return Object.assign(armar(TIPO[m[1]], m, 2), { resto: t.slice(m[0].length).trim(), dicho: true });
    if (!sinTipo) return null;
    m = RE_NUM.exec(t);
    return m ? Object.assign(armar(sinTipo, m, 1), { resto: t.slice(m[0].length).trim(), dicho: false }) : null;
  }
  // La clave de un nombre de OSM: «Avenida Calle 72» y «Calle 72» son la misma. null si no es numerada.
  function claveVia(nombre) {
    const v = leerVia(limpio(nombre));
    return v && !v.resto ? v.clave : null;
  }
  const opuesto = (tipo) => (tipo === 'calle' || tipo === 'diagonal' ? 'carrera' : 'calle');

  // Lo que quiso decir el texto: { via }, { via, cruce, placa } o null si no nombra una vía numerada.
  function leerDireccion(texto) {
    let t = ' ' + sinTildes(texto).replace(/\b(?:numero|num|nro|no|n)\b\.?\s*(?=\d)|[°º]/g, ' # ') + ' ';
    t = limpio(t.replace(/-/g, ' - ').replace(/ - /g, ' guion '));
    for (const [re, v] of APODOS) t = t.replace(re, v);
    t = t.replace(/^(?:en|por|ir a|la direccion|direccion|esquina de|esquina) /, '').replace(/^(?:la|el) (?=\d)/, '').trim();
    const via = leerVia(t, 'calle');
    if (!via) return null;
    let r = via.resto;
    if (!r) return via.dicho ? { via, suelta: false } : { via, suelta: true };
    const j = /^(#|con|y|x|esquina|esquina con|por)\s+(?:la |el )?/.exec(r);
    // Un número sin tipo solo vale si lo que sigue lo vuelve esquina («72 con 7»); si no, es texto.
    if (!j && !via.dicho) return null;
    if (j) r = r.slice(j[0].length);
    const cruce = leerVia(r, opuesto(via.tipo));
    if (!cruce) return null;
    const p = /^(?:guion )?(\d{1,3})\b/.exec(cruce.resto);
    if (cruce.resto && !p && !/^(?:sur|bogota)\b/.test(cruce.resto)) return null;
    return { via, cruce, placa: p ? Number(p[1]) : null };
  }

  // ── Índice ──
  // Cada fila de calles.json es [nombre, trazo, trazo…]; aquí quedan en grados.
  function abrirCalles(j) {
    const vias = new Map(), lista = [];
    for (const fila of j.calles) {
      const trazos = fila.slice(1).map((d) => {
        const l = [];
        let x = 0, y = 0;
        for (let i = 0; i + 1 < d.length; i += 2) { x += d[i]; y += d[i + 1]; l.push([j.origen[0] + x * j.paso, j.origen[1] + y * j.paso]); }
        return l;
      });
      const v = { nombre: fila[0], n: limpio(fila[0]), clave: claveVia(fila[0]), trazos };
      lista.push(v);
      if (v.clave) vias.set(v.clave, v);
    }
    return { vias, lista };
  }
  function cajaDe(trazos) {
    const b = [Infinity, Infinity, -Infinity, -Infinity];
    for (const l of trazos) for (const [x, y] of l) { b[0] = Math.min(b[0], x); b[1] = Math.min(b[1], y); b[2] = Math.max(b[2], x); b[3] = Math.max(b[3], y); }
    return b;
  }

  // Punto más cercano entre dos segmentos, en metros: { d, x, y } con x, y en grados.
  function entreSegmentos(a, b, c, d) {
    const M = (p) => [p[0] * KX, p[1] * KY];
    const [A, B, C, D] = [M(a), M(b), M(c), M(d)];
    const r = [B[0] - A[0], B[1] - A[1]], s = [D[0] - C[0], D[1] - C[1]];
    const den = r[0] * s[1] - r[1] * s[0];
    if (den) {
      const t = ((C[0] - A[0]) * s[1] - (C[1] - A[1]) * s[0]) / den, u = ((C[0] - A[0]) * r[1] - (C[1] - A[1]) * r[0]) / den;
      if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return { d: 0, x: (A[0] + t * r[0]) / KX, y: (A[1] + t * r[1]) / KY };
    }
    let mejor = { d: Infinity };
    const prueba = (p, q0, q1) => {
      const v = [q1[0] - q0[0], q1[1] - q0[1]], L = v[0] ** 2 + v[1] ** 2;
      const t = L ? Math.max(0, Math.min(1, ((p[0] - q0[0]) * v[0] + (p[1] - q0[1]) * v[1]) / L)) : 0;
      const q = [q0[0] + t * v[0], q0[1] + t * v[1]], e = Math.hypot(p[0] - q[0], p[1] - q[1]);
      if (e < mejor.d) mejor = { d: e, x: (p[0] + q[0]) / 2 / KX, y: (p[1] + q[1]) / 2 / KY };
    };
    prueba(A, C, D); prueba(B, C, D); prueba(C, A, B); prueba(D, A, B);
    return mejor;
  }
  // Rumbo (grados desde el norte) del tramo más cercano a un punto, a menos de `maxM`; de sus dos
  // sentidos, el más parecido a `actual`, para que la cámara gire lo menos posible. null si no hay.
  function rumboEn(listaTrazos, c, actual, maxM) {
    let mejor = maxM, dx = 0, dy = 0;
    const m = maxM / KX;
    for (const l of listaTrazos) for (let i = 1; i < l.length; i++) {
      const a = l[i - 1], b = l[i];
      if (Math.max(a[0], b[0]) + m < c[0] || Math.min(a[0], b[0]) - m > c[0] || Math.max(a[1], b[1]) + m < c[1] || Math.min(a[1], b[1]) - m > c[1]) continue;
      const vx = (b[0] - a[0]) * KX, vy = (b[1] - a[1]) * KY, px = (c[0] - a[0]) * KX, py = (c[1] - a[1]) * KY, L = vx * vx + vy * vy;
      if (!L) continue;
      const t = Math.max(0, Math.min(1, (px * vx + py * vy) / L)), d = Math.hypot(px - t * vx, py - t * vy);
      if (d < mejor) { mejor = d; dx = vx; dy = vy; }
    }
    if (!dx && !dy) return null;
    const r = Math.atan2(dx, dy) * 180 / Math.PI, giro = (g) => Math.abs(((g - actual) % 360 + 540) % 360 - 180);
    return giro(r) <= giro(r + 180) ? r : (r + 360) % 360 - 180;
  }
  const CERCA_M = 60;   // el trazo va simplificado y las avenidas tienen dos calzadas
  // Donde se cruzan dos vías: los puntos a menos de 60 m, juntando los que son la misma esquina.
  function cruces(u, v) {
    const p = [];
    for (const a of u.trazos) for (const b of v.trazos) for (let i = 1; i < a.length; i++) for (let k = 1; k < b.length; k++) {
      const m = CERCA_M / KX;
      if (Math.max(a[i][0], a[i - 1][0]) + m < Math.min(b[k][0], b[k - 1][0]) || Math.max(b[k][0], b[k - 1][0]) + m < Math.min(a[i][0], a[i - 1][0]) ||
        Math.max(a[i][1], a[i - 1][1]) + m < Math.min(b[k][1], b[k - 1][1]) || Math.max(b[k][1], b[k - 1][1]) + m < Math.min(a[i][1], a[i - 1][1])) continue;
      const c = entreSegmentos(a[i - 1], a[i], b[k - 1], b[k]);
      if (c.d <= CERCA_M) p.push(c);
    }
    const g = [];
    for (const c of p.sort((a, b) => a.d - b.d)) {
      const s = g.find((h) => Math.hypot((h.x - c.x) * KX, (h.y - c.y) * KY) < 250);
      if (!s) g.push(c);
    }
    return g;
  }

  // ── Sitios conocidos que no están con nombre en nuestras teselas ──
  // Se ubican por su dirección, cruzando sus calles; las direcciones se leyeron en la página que
  // va en «de» el 26 dic 2026. [nombre, otros nombres, [[vía, cruce]…], de]. Con varias esquinas
  // el punto es el promedio (una plaza entre cuatro calles).
  const CONOCIDOS = [
    ['Plaza de Bolívar', 'plaza bolivar', [['carrera 7', 'calle 10'], ['carrera 7', 'calle 11'], ['carrera 8', 'calle 10'], ['carrera 8', 'calle 11']], 'bogota.gov.co'],
    ['Centro Comercial Andino', 'el andino|andino', [['carrera 11', 'calle 82']], 'lego.com'],
    ['Centro Comercial Unicentro', 'unicentro', [['carrera 15', 'calle 124']], 'lego.com'],
    ['Centro Comercial Gran Estación', 'gran estacion', [['calle 26', 'carrera 60'], ['calle 26', 'carrera 66']], 'visitbogota.co'],
    ['Universidad de los Andes', 'uniandes|los andes', [['carrera 1', 'calle 18a']], 'uniandes.edu.co'],
    ['Biblioteca Luis Ángel Arango', 'luis angel arango', [['calle 11', 'carrera 4']], 'banrep.gov.co'],
    ['Museo del Oro', '', [['carrera 6', 'calle 16']], 'banrep.gov.co']
  ];

  const OSM = { fuente: 'OpenStreetMap', licencia: 'ODbL' };
  const CLASE_NIVEL = { localidad: 'Localidad', upl: 'UPL', sector: 'Sector catastral', barrio: 'Barrio legalizado' };
  const ORDEN = { localidad: 0, conocido: 1, upl: 1, sitio: 2, estacion: 2, sector: 3, barrio: 4, calle: 5 };

  // datos: { limites (filas de buscador.json), calles (calles.json), estaciones [{nombre, tipo, lon, lat, fuente}],
  //   hitos [{nombre, lon, lat}], propio (nombrePropio de comun.js) }. Cualquiera puede faltar.
  function crear(datos) {
    const propio = datos.propio || ((s) => s);
    const C = datos.calles ? abrirCalles(datos.calles) : { vias: new Map(), lista: [] };
    const todo = [];
    const sumar = (o) => { o.n = limpio(o.nombre); o.otros = (o.otros || []).map(limpio).filter(Boolean); todo.push(o); };
    for (const [nombre, nivel, loc, x0, y0, x1, y1] of datos.limites || []) {
      sumar({ nombre: propio(nombre), clase: nivel, detalle: CLASE_NIVEL[nivel] + (loc && nivel !== 'localidad' ? ' en ' + propio(loc) : ''), bbox: [x0, y0, x1, y1], fuente: 'Datos Abiertos Bogotá' });
    }
    for (const [nombre, otros, esquinas, de] of CONOCIDOS) {
      const ps = esquinas.map(([a, b]) => C.vias.get(a) && C.vias.get(b) && cruces(C.vias.get(a), C.vias.get(b))[0]).filter(Boolean);
      if (ps.length !== esquinas.length) continue;
      sumar({ nombre, otros: otros.split('|'), clase: 'conocido', detalle: 'Sitio, ubicado por su dirección', marca: 'inferido', de,
        centro: [ps.reduce((s, p) => s + p.x, 0) / ps.length, ps.reduce((s, p) => s + p.y, 0) / ps.length], fuente: OSM.fuente });
    }
    for (const h of datos.hitos || []) {
      // Si el sitio ya estaba por su dirección, gana el edificio con modelo y hereda sus otros nombres.
      const k = todo.findIndex((t) => t.clase === 'conocido' && t.n === limpio(h.nombre));
      const otros = k < 0 ? [] : todo.splice(k, 1)[0].otros;
      sumar({ nombre: h.nombre, clase: 'conocido', detalle: 'Edificio con modelo propio', otros, hito: h.arquitectura ? h.id : null, centro: [h.lon, h.lat], fuente: 'Bogotwin' });
    }
    if (datos.calles) for (const [nombre, clase, x0, y0, x1, y1] of datos.calles.sitios) {
      if (todo.some((t) => t.clase === 'conocido' && t.n === limpio(nombre))) continue;
      sumar({ nombre, clase: 'sitio', detalle: clase, bbox: [x0, y0, x1, y1], fuente: OSM.fuente });
    }
    for (const e of datos.estaciones || []) sumar({ nombre: e.nombre, clase: 'estacion', detalle: e.tipo, centro: [e.lon, e.lat], fuente: e.fuente });
    for (const v of C.lista) if (!v.clave) sumar({ nombre: v.nombre, clase: 'calle', detalle: 'Vía', bbox: cajaDe(v.trazos), trazos: v.trazos, fuente: OSM.fuente });

    const deVia = (v) => ({ nombre: v.nombre, clase: 'calle', detalle: 'Vía', bbox: cajaDe(v.trazos), trazos: v.trazos, fuente: OSM.fuente });
    // La vía dicha, o la misma sin «bis» ni letra si no existe. Con el tipo supuesto prueba el pariente.
    function via(v) {
      const c = [v.clave];
      if (!v.dicho || v.tipo) c.push(v.clave.replace(/^calle/, 'diagonal').replace(/^carrera/, 'transversal'));
      for (const k of c) if (C.vias.has(k)) return C.vias.get(k);
      return null;
    }
    function esquina(d) {
      const u = via(d.via), w = via(d.cruce);
      const puntos = u && w ? cruces(u, w) : [];
      if (puntos.length) return { u, w, puntos };
      const entre = entreVecinas(d.via, w || via(d.cruce), d.cruce) || entreVecinas(d.cruce, u, d.via);
      return { u, w, puntos: entre ? [entre] : [] };
    }
    // Un tramo en obra no viene en OSM como vía (la Caracas, por el Metro). Si la otra vía sí cruza
    // con la numeración de antes y la de después, la esquina queda entre las dos.
    function entreVecinas(falta, otra, dicha) {
      if (!otra || !/^\w+ \d+$/.test(falta.clave)) return null;
      const lado = (s) => {
        for (const k of [1, 2, 3]) {
          const v = C.vias.get(falta.tipo + ' ' + (falta.n + s * k));
          const c = v && cruces(v, otra);
          if (c && c.length) return { c, n: falta.n + s * k };
        }
        return null;
      };
      const a = lado(-1), b = lado(1);
      if (!a || !b) return null;
      let mejor = null;
      for (const p of a.c) for (const q of b.c) {
        const m = Math.hypot((p.x - q.x) * KX, (p.y - q.y) * KY);
        if (m < 700 && (!mejor || m < mejor.m)) mejor = { m, x: (p.x + q.x) / 2, y: (p.y + q.y) / 2, d: 0 };
      }
      const cap = (t) => t[0].toUpperCase() + t.slice(1);
      return mejor && Object.assign(mejor, { entre: `entre la ${falta.tipo} ${a.n} y la ${b.n}`, nombre: cap(dicha.clave) + ' con ' + cap(falta.clave) });
    }

    // «Avenida Jiménez con carrera 7»: una de las dos vías va por su nombre, sin número.
    function porNombre(t) {
      let u = t;
      for (const [re, v] of APODOS) u = u.replace(re, v);
      const v = leerVia(u.replace(/^(?:la|el) /, ''), 'carrera');
      if (v && !v.resto) return via(v);
      const n = t.replace(/^(?:la|el) /, '').replace(/^av /, 'avenida ');
      return n.length < 4 ? null : C.lista.find((x) => !x.clave && (x.n === n || x.n === 'avenida ' + n || x.n === 'autopista ' + n)) || null;
    }
    function esquinaPorNombre(t) {
      const m = /^(.+?) (?:con|y|x|#) (.+)$/.exec(t);
      const u = m && porNombre(m[1]), w = u && porNombre(m[2]);
      return w && u !== w ? { u, w, puntos: cruces(u, w) } : null;
    }

    // Hasta 8 resultados: [{ nombre, detalle, clase, bbox | centro, trazos, marca, fuente }].
    function buscar(texto) {
      const t = limpio(texto);
      if (t.length < 2) return [];
      const salida = [];
      const d = leerDireccion(texto);
      const e = d && d.cruce ? esquina(d) : d ? null : esquinaPorNombre(t);
      if (e) {
        e.puntos.slice(0, 3).forEach((p, i) => salida.push({ nombre: p.nombre || e.u.nombre + ' con ' + e.w.nombre, clase: 'esquina', entre: p.entre,
          detalle: (p.entre ? 'Esquina aproximada, ' + p.entre : i ? 'Otro cruce de las mismas vías' : 'Esquina') + (d && d.placa != null && !i ? ', cerca de la placa ' + d.placa : ''), marca: 'inferido',
          centro: [p.x, p.y], mirar: (e.u || e.w).trazos, fuente: OSM.fuente }));
        if (!e.puntos.length) for (const v of [e.u, e.w]) if (v) salida.push(Object.assign(deVia(v), { detalle: 'Vía; no hallé ese cruce' }));
        if (salida.length) return salida;
      } else if (d) {
        const v = via(d.via);
        if (v) salida.push(deVia(v));
        const o = d.suelta && C.vias.get(d.via.clave.replace(/^calle/, 'carrera'));
        if (o) salida.push(deVia(o));
      }
      // Todas las palabras, en cualquier orden; primero el nombre igual y el que empieza así.
      const ps = t.replace(/#/g, ' ').split(' ').filter((p) => p && !/^(de|del|la|el|los|las|en|a)$/.test(p));
      const punt = (n) => {
        if (n === t) return 0;
        if (n.startsWith(t + ' ')) return 1;
        if (n.startsWith(t)) return 2;
        if ((' ' + n).includes(' ' + t)) return 3;
        return ps.length && ps.every((p) => (' ' + n).includes(' ' + p)) ? 4 : t.length > 3 && n.includes(t) ? 5 : 9;
      };
      const vistos = new Set(salida.map((s) => limpio(s.nombre)));
      const r = [];
      for (const o of todo) {
        const p = Math.min(punt(o.n), ...o.otros.map(punt));
        if (p < 9) r.push([p, ORDEN[o.clase], o]);
      }
      // Más calles numeradas que empiezan igual («Calle 82A», «Calle 82 Sur»).
      if (d && !d.cruce && !d.suelta) for (const v of C.lista) if (v.clave && v.clave !== d.via.clave && v.clave.startsWith(d.via.clave) && !/^\d/.test(v.clave.slice(d.via.clave.length))) r.push([1, 5, Object.assign(deVia(v), { n: v.n })]);
      r.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2].n.length - b[2].n.length || a[2].n.localeCompare(b[2].n));
      for (const [, , o] of r) {
        if (salida.length >= 8) break;
        // Una estación no se pierde porque un edificio se llame igual (Museo Nacional).
        const k = limpio(o.nombre) + '|' + (o.clase === 'estacion' ? 'estacion' : o.clase === 'barrio' || o.clase === 'sector' ? o.detalle : '');
        if (vistos.has(limpio(o.nombre)) && o.clase === 'calle') continue;
        if (vistos.has(k)) continue;
        vistos.add(k); vistos.add(limpio(o.nombre));
        salida.push(o);
      }
      return salida;
    }
    // El sitio que el texto nombra tal cual (para «Pregúntale a Bogotá»), o null.
    function exacto(texto) {
      const d = leerDireccion(texto);
      if (d && !d.suelta) { const r = buscar(texto)[0]; return r && (r.clase === 'esquina' || r.clase === 'calle') ? r : null; }
      if (esquinaPorNombre(limpio(texto))) return buscar(texto)[0] || null;
      const t = limpio(texto).replace(/^(?:donde (?:queda|esta)|llevame a|ir a|muestrame|ver) /, '').replace(/^(?:el|la|los|las) /, '');
      if (t.length < 4) return null;
      const r = todo.filter((o) => o.clase !== 'localidad' && o.clase !== 'upl' && o.clase !== 'sector' && o.clase !== 'barrio' && (o.n === t || o.otros.includes(t)));
      return r.sort((a, b) => ORDEN[a.clase] - ORDEN[b.clase])[0] || null;
    }
    // Hacia dónde corre la calle del resultado: la primera que dijeron en una esquina, o la más cercana.
    const rumbo = (o, actual) => {
      const c = o.centro || (o.bbox && [(o.bbox[0] + o.bbox[2]) / 2, (o.bbox[1] + o.bbox[3]) / 2]);
      if (!c) return null;
      if (o.mirar) { const r = rumboEn(o.mirar, c, actual, 400); if (r !== null) return r; }
      let mejor = null;
      for (const m of [40, 120]) { mejor = rumboEn(C.lista.flatMap((v) => v.trazos), c, actual, m); if (mejor !== null) break; }
      return mejor;
    };
    return { buscar, exacto, rumbo, vias: C.vias, cuantos: todo.length + C.vias.size };
  }

  // Lo que se baja, una sola vez, cuando alguien empieza a buscar. Si falta un archivo, se busca
  // en los demás; si faltan todos, falla y se puede volver a intentar.
  let pidiendo = null, indice = null;
  function cargar() {
    if (pidiendo) return pidiendo;
    const B = raiz.Bogotwin;
    const json = (u) => fetch(u).then((r) => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json(); });
    const punto = (tipo, fuente, filtro) => (j) => j.features.filter((f) => f.geometry && f.geometry.type === 'Point' && filtro(f.properties))
      .map((f) => ({ nombre: tipo === 'Estación del Metro, en obra' && B.estaciones ? B.estaciones.nombreMetro(f.properties.nombre) : f.properties.corto || f.properties.nombre, tipo, fuente, lon: f.geometry.coordinates[0], lat: f.geometry.coordinates[1] }));
    pidiendo = Promise.allSettled([
      json('datos/buscador.json').then((j) => j.filas),
      json('datos/calles.json'),
      json('datos/transporte/troncales.geojson').then(punto('Estación de TransMilenio', 'TransMilenio S.A.', (p) => !!p.nombre)),
      json('datos/transporte/metro-l1.geojson').then(punto('Estación del Metro, en obra', 'Empresa Metro de Bogotá', (p) => p.tipo === 'estacion')),
      json('hitos/catalogo.json').then((j) => j.hitos)
    ]).then((r) => {
      const v = r.map((x) => (x.status === 'fulfilled' ? x.value : null));
      if (!v[0] && !v[1]) { pidiendo = null; throw new Error('sin índice'); }
      return indice = crear({ limites: v[0], calles: v[1], estaciones: (v[2] || []).concat(v[3] || []), hitos: v[4], propio: B.nombrePropio });
    });
    return pidiendo;
  }

  // ── Ir ──
  let marca = null, tMarca = null;
  const CAPA = 'via-elegida';
  function quitar(mapa) {
    clearTimeout(tMarca);
    if (marca) { marca.remove(); marca = null; }
    if (mapa.getLayer(CAPA)) mapa.removeLayer(CAPA);
    if (mapa.getSource(CAPA)) mapa.removeSource(CAPA);
  }
  // Vuela al resultado, con un aro en el punto o la vía resaltada, por 20 s o hasta la siguiente búsqueda.
  function ir(o) {
    const B = raiz.Bogotwin, api = B.mapaApi;
    if (!api || !api.mapa) return;
    // Uno de los 50 hitos: abre su ficha con su encuadre (hitos-lista.js).
    if (o.hito && B.irAHito) { B.irAHito(o.hito); return; }
    const mapa = api.mapa, movil = api.movil.matches, H = mapa.getContainer().clientHeight;
    const tapa = movil ? (api.panel ? api.panel.offsetHeight : 200) : (api.panel ? api.panel.offsetWidth : 360) + 12;
    quitar(mapa);
    // Muy inclinada, la cámara mira el cielo y los edificios de adelante tapan el sitio.
    if (o.bbox && !(o.bbox[0] === o.bbox[2] && o.bbox[1] === o.bbox[3])) {
      const pad = movil ? { top: 48, left: 32, right: 32, bottom: Math.min(tapa + 32, H * 0.6) } : { top: 60, bottom: 60, right: 60, left: tapa + 40 };
      mapa.fitBounds([[o.bbox[0], o.bbox[1]], [o.bbox[2], o.bbox[3]]], { padding: pad, maxZoom: 16.8, pitch: Math.min(mapa.getPitch(), movil ? 35 : 50), freezeElevation: true });
    } else {
      const c = o.centro || [o.bbox[0], o.bbox[1]];
      // En 3D se llega mirando a lo largo de la calle: así la calle queda despejada y no la tapan
      // los edificios de adelante. En 2D el mapa no gira.
      const rumbo = indice && api.es3d && api.es3d() ? indice.rumbo(o, mapa.getBearing()) : null;
      mapa.flyTo({ center: c, zoom: rumbo === null ? 17 : 17.6, pitch: rumbo === null ? Math.min(mapa.getPitch(), 58) : 62, bearing: rumbo === null ? mapa.getBearing() : rumbo, offset: movil ? [0, -tapa / 3] : [tapa / 2, 0], freezeElevation: true });
      const aro = B.el('div', { clase: 'resp-marca', 'aria-hidden': 'true' });
      marca = new raiz.maplibregl.Marker({ element: aro, pitchAlignment: 'map', rotationAlignment: 'map' }).setLngLat(c).addTo(mapa);
    }
    if (o.trazos) {
      mapa.addSource(CAPA, { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'MultiLineString', coordinates: o.trazos } } });
      const antes = ['construcciones-3d', 'sectores', 'rotulos'].find((id) => mapa.getLayer(id));
      mapa.addLayer({ id: CAPA, type: 'line', source: CAPA, layout: { 'line-cap': 'round', 'line-join': 'round' },
        paint: { 'line-color': '#ffd23f', 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 3, 17, 10], 'line-opacity': 0.85 } }, antes);
    }
    tMarca = setTimeout(() => quitar(mapa), 20000);
  }

  const api = { limpio, leerVia, leerDireccion, claveVia, cruces, rumboEn, crear, cargar, ir, CONOCIDOS };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (raiz && typeof raiz === 'object' && typeof raiz.document !== 'undefined') {
    raiz.Bogotwin = raiz.Bogotwin || {};
    raiz.Bogotwin.lugares = api;
  }
})(typeof window !== 'undefined' ? window : globalThis);
