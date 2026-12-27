// USDZ armado en el teléfono para Quick Look (un hito suelto, hito.js). Sin dependencias y sin DOM: se prueba
// en Node (pruebas/ar-hito.prueba.js). Es un zip sin comprimir con un USDA y sus texturas, cada archivo
// alineado a 64 bytes, como pide el formato.
// Quick Look no garantiza el color por vértice: los colores van en un atlas, media celda por triángulo.

const CRC = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n; });
function crc32(b) { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }

export function empacar(archivos) {
  const te = new TextEncoder(), partes = [], indice = [];
  let pos = 0;
  const poner = (b) => { partes.push(b); pos += b.length; };
  for (const [nombre, datos] of archivos) {
    const nom = te.encode(nombre), ini = pos, sinRelleno = pos + 30 + nom.length;
    // el campo extra lleva su propia cabecera de 4 bytes
    let extra = (64 - (sinRelleno % 64)) % 64; if (extra > 0 && extra < 4) extra += 64;
    const cab = new Uint8Array(30 + nom.length + extra), v = new DataView(cab.buffer), crc = crc32(datos);
    v.setUint32(0, 0x04034b50, true); v.setUint16(4, 20, true); v.setUint16(12, 33, true); v.setUint32(14, crc, true);
    v.setUint32(18, datos.length, true); v.setUint32(22, datos.length, true); v.setUint16(26, nom.length, true); v.setUint16(28, extra, true);
    cab.set(nom, 30);
    if (extra) { v.setUint16(30 + nom.length, 0x1986, true); v.setUint16(32 + nom.length, extra - 4, true); }
    poner(cab); poner(datos);
    indice.push({ nom, crc, largo: datos.length, ini });
  }
  const iniIndice = pos;
  for (const { nom, crc, largo, ini } of indice) {
    const c = new Uint8Array(46 + nom.length), v = new DataView(c.buffer);
    v.setUint32(0, 0x02014b50, true); v.setUint16(4, 20, true); v.setUint16(6, 20, true); v.setUint16(14, 33, true); v.setUint32(16, crc, true);
    v.setUint32(20, largo, true); v.setUint32(24, largo, true); v.setUint16(28, nom.length, true); v.setUint32(42, ini, true);
    c.set(nom, 46); poner(c);
  }
  const f = new Uint8Array(22), v = new DataView(f.buffer);
  v.setUint32(0, 0x06054b50, true); v.setUint16(8, indice.length, true); v.setUint16(10, indice.length, true);
  v.setUint32(12, pos - iniIndice, true); v.setUint32(16, iniIndice, true);
  poner(f);
  const todo = new Uint8Array(pos);
  let q = 0; for (const p of partes) { todo.set(p, q); q += p.length; }
  return todo;
}

// Atlas de color: cada celda de s px guarda dos triángulos separados por la diagonal, con su degradado de
// esquina a esquina. col: rojo, verde y azul de 0 a 1 por vértice, tal como se ven (sRGB).
// Devuelve { lado, pixeles (RGBA), st (dos por esquina de triángulo) }.
export function atlas(idx, col, tope = 2048) {
  const nt = idx.length / 3, cols = Math.max(1, Math.ceil(Math.sqrt(nt / 2)));
  let lado = 256; while (lado < tope && lado / cols < 14) lado *= 2;
  const s = Math.min(64, Math.floor(lado / cols)), k = s - 5;
  if (k < 1) throw new Error('demasiados triángulos para el atlas: ' + nt);
  const px = new Uint8ClampedArray(lado * lado * 4).fill(255), st = new Float32Array(nt * 6);
  for (let t = 0; t < nt; t++) {
    const celda = t >> 1, x0 = (celda % cols) * s, y0 = Math.floor(celda / cols) * s, vuelta = t & 1;
    const [a, b, c] = [0, 1, 2].map((i) => 3 * idx[3 * t + i]);
    const enX = (x) => x0 + (vuelta ? s - 1 - x : x), enY = (y) => y0 + (vuelta ? s - 1 - y : y);
    for (let y = 0; y < s; y++) for (let x = 0; x < s - y - (vuelta ? 1 : 0); x++) {
      let u = Math.max(0, (x - 1) / k), v = Math.max(0, (y - 1) / k);
      if (u + v > 1) { const m = u + v; u /= m; v /= m; }
      const q = 4 * (enY(y) * lado + enX(x));
      for (let i = 0; i < 3; i++) px[q + i] = 255 * (col[a + i] * (1 - u - v) + col[b + i] * u + col[c + i] * v);
    }
    [[1, 1], [1 + k, 1], [1, 1 + k]].forEach(([x, y], i) => { st[6 * t + 2 * i] = (enX(x) + 0.5) / lado; st[6 * t + 2 * i + 1] = 1 - (enY(y) + 0.5) / lado; });
  }
  return { lado, pixeles: px, st };
}

const n5 = (v) => { const r = Math.round(v * 1e5) / 1e5; return Object.is(r, -0) ? '0' : String(r); };
function tuplas(a, n) { const L = []; for (let i = 0; i < a.length; i += n) { let t = '('; for (let k = 0; k < n; k++) t += (k ? ',' : '') + n5(a[i + k]); L.push(t + ')'); } return L.join(','); }
const esc = (t) => String(t).replace(/\\/g, '\\\\').replace(/"/g, '\\"').replace(/\s+/g, ' ');
const lineal = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);

// mallas: [{ nombre, pos, nor, idx, st (por esquina) y textura (nombre de archivo) | color [r, g, b] en sRGB }], en
// metros de la mesa, con Y arriba. datos: textos que quedan en el archivo (créditos).
export function usda(mallas, datos = {}) {
  const L = ['#usda 1.0', '(', '    customLayerData = {'];
  for (const [k, v] of Object.entries(datos)) L.push(`        string ${k} = "${esc(v)}"`);
  L.push('    }', '    defaultPrim = "Hito"', '    metersPerUnit = 1', '    upAxis = "Y"', ')', '');
  L.push('def Xform "Hito" (', '    kind = "component"', ')', '{');
  L.push('    token preliminary:anchoring:type = "plane"', '    token preliminary:planeAnchoring:alignment = "horizontal"');
  L.push('    def Scope "Materiales"', '    {');
  for (const m of mallas) {
    const r = `/Hito/Materiales/${m.nombre}`;
    L.push(`        def Material "${m.nombre}"`, '        {', `            token outputs:surface.connect = <${r}/Superficie.outputs:surface>`);
    L.push('            def Shader "Superficie"', '            {', '                uniform token info:id = "UsdPreviewSurface"');
    L.push(m.textura ? `                color3f inputs:diffuseColor.connect = <${r}/Textura.outputs:rgb>` : `                color3f inputs:diffuseColor = (${m.color.map((c) => n5(lineal(c))).join(',')})`);
    L.push('                float inputs:metallic = 0', '                float inputs:roughness = 0.9', '                token outputs:surface', '            }');
    if (m.textura) {
      L.push('            def Shader "St"', '            {', '                uniform token info:id = "UsdPrimvarReader_float2"', '                string inputs:varname = "st"', '                float2 outputs:result', '            }');
      L.push('            def Shader "Textura"', '            {', '                uniform token info:id = "UsdUVTexture"', `                asset inputs:file = @${m.textura}@`,
        `                float2 inputs:st.connect = <${r}/St.outputs:result>`, '                token inputs:sourceColorSpace = "sRGB"', '                token inputs:wrapS = "clamp"', '                token inputs:wrapT = "clamp"', '                float3 outputs:rgb', '            }');
    }
    L.push('        }');
  }
  L.push('    }');
  for (const m of mallas) {
    const lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < m.pos.length; i++) { lo[i % 3] = Math.min(lo[i % 3], m.pos[i]); hi[i % 3] = Math.max(hi[i % 3], m.pos[i]); }
    L.push(`    def Mesh "Malla_${m.nombre}" (`, '        prepend apiSchemas = ["MaterialBindingAPI"]', '    )', '    {');
    L.push(`        float3[] extent = [${tuplas([...lo, ...hi], 3)}]`, `        int[] faceVertexCounts = [${Array(m.idx.length / 3).fill(3).join(',')}]`, `        int[] faceVertexIndices = [${Array.from(m.idx).join(',')}]`);
    L.push(`        rel material:binding = </Hito/Materiales/${m.nombre}>`, `        point3f[] points = [${tuplas(m.pos, 3)}]`);
    L.push(`        normal3f[] normals = [${tuplas(m.nor, 3)}] (`, '            interpolation = "vertex"', '        )');
    if (m.st) L.push(`        texCoord2f[] primvars:st = [${tuplas(m.st, 2)}] (`, '            interpolation = "faceVarying"', '        )');
    L.push('        uniform token subdivisionScheme = "none"', '    }');
  }
  L.push('}', '');
  return L.join('\n');
}
