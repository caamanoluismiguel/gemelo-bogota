"""blender -b -P exportar.py -- <carpeta de salida> <hito> [...]
Pasa cada hito al formato del visor: una malla en 16 bits, color por vértice con la sombra de los rincones y la
clase de material (ladrillo, teja, vidrio...) que dibuja site/hitos.js. También saca las piezas de sombra."""
import gzip, importlib, json, math, os, re, struct, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from piezas import limpia, area

# 1 sillar, 2 ladrillo, 3 mampostería, 4 teja, 5 vidrio, 6 pañete, 7 pizarra, 8 madera
CLASES = [(r'ladrillo|calado', 2), (r'teja', 4), (r'vidrio|cristal|ventana|vitral', 5), (r'madera|puerta', 8), (r'pizarra', 7), (r'sillar|piedra', 1),
          (r'mamposter|tapia', 3), (r'cal\b|panete|pañete|muro|blanco|crema|coral|encalado|estuco|concreto|hormigon', 6)]
KY = 111319.4908 / 110574.0          # el visor mide con la esfera de Web Mercator; planta.json, con el elipsoide


def clase(n, H):
    n = n.lower()
    if n in getattr(H, 'CLASES', {}): return H.CLASES[n]
    return next((c for r, c in CLASES if re.search(r, n)), 0)


def esfera(n):
    g = math.pi * (3 - math.sqrt(5)); o = []
    for i in range(n):
        z = 1 - (i + .5) / n; r = math.sqrt(1 - z * z)
        o.append((r * math.cos(g * i), r * math.sin(g * i), z))
    return o


def partir(caras, lado, tope):
    """Parte las caras largas para que la sombra de los rincones no se estire; respeta el tope de triángulos."""
    lista = list(caras); sobra = tope - len(lista)
    pend = sorted(range(len(lista)), key=lambda i: -max((lista[i][0][a] - lista[i][0][a - 1]).length for a in range(3)))
    cola = [lista[i] for i in pend]; fin = []
    import heapq
    h = [(-max((t[0][a] - t[0][a - 1]).length for a in range(3)), k, t) for k, t in enumerate(cola)]; heapq.heapify(h); k = len(h)
    while h:
        L, _, t = heapq.heappop(h)
        if -L <= lado or sobra <= 0: fin.append(t); continue
        p, mat = t; a = max(range(3), key=lambda i: (p[i] - p[i - 1]).length)
        A, B, C = p[a - 1], p[a], p[(a + 1) % 3]; m = (A + B) / 2
        for q in ((A, m, C), (m, B, C)):
            k += 1; heapq.heappush(h, (-max((q[i] - q[i - 1]).length for i in range(3)), k, (q, mat)))
        sobra -= 1
    return fin


CIELO = [Vector(d) for d in esfera(24)]


def voltear(t, base):
    """Deja cada cara mirando al lado que ve el cielo. Blender pinta los dos lados iguales; el visor toma una cubierta volteada por alero."""
    (a, b, c), mat = t; n = (b - a).cross(c - a).normalized(); m = (a + b + c) / 3
    frente, detras = (sum(base.ray_cast(m + n * s * .04, d, 300)[0] is None for d in CIELO if d.dot(n) * s > .05) for s in (1, -1))
    return ((a, c, b), mat) if detras > frente + 1 else t


def malla(M, H, rayos, lado, tope):
    tri = []
    for mat, caras in M.c.items():
        v = [Vector(p) for p in M.v[mat]]
        for c in caras:
            q = [v[i] for i in c]
            if len(q) > 4 or len(q) == 4:
                from mathutils.geometry import tessellate_polygon
                n0 = Vector((0, 0, 0))
                for i in range(len(q)): n0 += q[i].cross(q[(i + 1) % len(q)])
                for a, b, d in tessellate_polygon([q]):
                    t = (q[a], q[b], q[d])
                    if (t[1] - t[0]).cross(t[2] - t[0]).dot(n0) < 0: t = (t[0], t[2], t[1])
                    tri.append((t, mat))
            else: tri.append((tuple(q), mat))
    tri = [t for t in tri if (t[0][1] - t[0][0]).cross(t[0][2] - t[0][0]).length > 1e-5]
    base = BVHTree.FromPolygons([p for t in tri for p in t[0]], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tri))])
    tri = [voltear(t, base) for t in tri]
    tri = partir(tri, lado, tope)
    dirs = [Vector(d) for d in esfera(rayos)]
    ya, P, N, K, I, suma = {}, [], [], [], [], {}
    filas = []
    for p, mat in tri:
        n = (p[1] - p[0]).cross(p[2] - p[0]).normalized(); c = (p[0] + p[1] + p[2]) / 3
        u = n.orthogonal().normalized(); w = n.cross(u); ks = []
        for q in p:
            cl = (*(round(x * 100) for x in q), *(round(x * 24) for x in n), mat)
            ks.append(cl)
            s = suma.setdefault(cl, [0, 0])
            if s[1] >= 2: continue
            o = q + (c - q) * min(.3, 1.6 / max((c - q).length, .01)) + n * .04; libre = 0
            for d in dirs:
                r = u * d.x + w * d.y + n * d.z
                hit = base.ray_cast(o, r, 14)
                libre += 1 if hit[0] is None else min(1, hit[3] / 14) ** .7
            s[0] += libre / len(dirs); s[1] += 1
        filas.append((p, n, mat, ks))
    col = {m: (H.COLORES[m][0], clase(m, H)) for m in M.c}
    for p, n, mat, ks in filas:
        for q, cl in zip(p, ks):
            i = ya.get(cl)
            if i is None:
                i = ya[cl] = len(P); ao = suma[cl][0] / suma[cl][1]; luz = .34 + .66 * min(1, ao * 1.08); rgb, k = col[mat]
                P.append((q.x, q.z, -q.y * KY)); N.append((n.x, n.z, -n.y)); K.append((*(round(x * luz) for x in rgb), 255 - 8 * k))
            I.append(i)
    return np.array(P), np.array(N), np.array(K, np.uint8), np.array(I), base


def glb(hito, P, N, K, I, extras):
    lo, hi = P.min(0), P.max(0); cen, esc = (lo + hi) / 2, float((hi - lo).max() / 2)
    p = np.zeros((len(P), 4), np.int16); p[:, :3] = np.round((P - cen) / esc * 32767)
    n = np.zeros((len(P), 4), np.int8); n[:, :3] = np.round(N * 127)
    i = I.astype(np.uint16 if len(P) < 65536 else np.uint32); b = b''; bv = []
    for a, x in ((p, dict(byteStride=8, target=34962)), (n, dict(byteStride=4, target=34962)), (K, dict(byteStride=4, target=34962)), (i, dict(target=34963))):
        b += b'\0' * (-len(b) % 4); d = a.tobytes(); bv.append(dict(buffer=0, byteOffset=len(b), byteLength=len(d), **x)); b += d
    b += b'\0' * (-len(b) % 4); q = len(P)
    ac = [dict(bufferView=0, componentType=5122, normalized=True, count=q, type='VEC3', min=p[:, :3].min(0).tolist(), max=p[:, :3].max(0).tolist()),
          dict(bufferView=1, componentType=5120, normalized=True, count=q, type='VEC3'), dict(bufferView=2, componentType=5121, normalized=True, count=q, type='VEC4'),
          dict(bufferView=3, componentType=5123 if q < 65536 else 5125, count=len(I), type='SCALAR')]
    js = dict(asset=dict(version='2.0', generator='Bogotwin, pipelines/hitos/piloto', copyright='Bogotwin, CC BY 4.0. Huella: UAECD, Catastro Bogotá (CC BY 4.0)'),
              extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=[0])],
              nodes=[dict(mesh=0, name=hito, translation=cen.tolist(), scale=[esc] * 3, extras=extras)],
              meshes=[dict(name=hito, primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, COLOR_0=2), indices=3, material=0)])],
              materials=[dict(pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.9), doubleSided=True)],
              accessors=ac, bufferViews=bv, buffers=[dict(byteLength=len(b))], extras=dict(procedencia=hito + '.procedencia.json', datos=extras))
    j = json.dumps(js, ensure_ascii=False, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    return struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(b)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(b), 0x004E4942) + b


def casco(p):
    p = sorted(set(p)); lados = []
    for sent in (p, p[::-1]):
        h = []
        for q in sent:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
            h.append(q)
        lados += h[:-1]
    return lados


def dentro(x, y, r):
    d = False
    for i in range(len(r)):
        (a, b), (c, e) = r[i], r[i - 1]
        if (b > y) != (e > y) and x < (c - a) * (y - b) / (e - b) + a: d = not d
    return d


def gajos(base, r, n):
    """Sombra de un edificio en anillo (galería, estadio): un cuadrilátero por gajo, del borde de afuera al de adentro."""
    xs, ys = [p[0] for p in r], [p[1] for p in r]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2; L = math.hypot(max(xs) - cx, max(ys) - cy)
    def corte(t):
        h = []
        for i in range(int(L / .5)):
            x, y = cx + (i + .5) * .5 * math.cos(t), cy + (i + .5) * .5 * math.sin(t); q = base.ray_cast(Vector((x, y, 900)), Vector((0, 0, -1)))
            if q[0] is not None and q[0].z > 2: h.append(((i + .5) * .5, q[0].z))
        if not h: return None
        a = float(np.percentile([z for _, z in h], 85)); d = [s for s, z in h if z > a * .6]
        return min(d), max(d), a
    out = []
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; c = corte((t0 + t1) / 2)
        if c: out.append(dict(anillo=[[round(cx + d * math.cos(t), 1), round((cy + d * math.sin(t)) * KY, 1)] for d, t in ((c[0], t0), (c[1], t0), (c[1], t1), (c[0], t1))], alto=round(c[2], 1)))
    return out


def sombra(base, anillos):
    """Sube cada huella a su alto típico y agrega, por escalones, lo que sobresale (torres, cúpulas, agujas)."""
    out = []
    def sube(z, paso, x0, y0, piso, nivel):
        alto = {c for c, h in z.items() if h > piso + 4}
        while alto:
            g, pila = [], [alto.pop()]
            while pila:
                c = pila.pop(); g.append(c)
                for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    e = (c[0] + d[0], c[1] + d[1])
                    if e in alto: alto.remove(e); pila.append(e)
            if len(g) * paso * paso < 2: continue
            e = [(round(x0 + (i + a) * paso, 1), round((y0 + (k + b) * paso) * KY, 1)) for i, k in g for a in (0, 1) for b in (0, 1)]
            v = {c: z[c] for c in g}; h = float(np.percentile(list(v.values()), 35 if nivel < 3 else 90)); r = casco(e)
            if len(r) >= 3: out.append(dict(anillo=[list(q) for q in r], alto=round(h, 1)))
            antes = len(out)
            if nivel < 3: sube(v, paso, x0, y0, h, nivel + 1)
            if len(out) == antes and len(r) >= 3: out[-1]['alto'] = round(float(np.percentile(list(v.values()), 90)), 1)
    for r in anillos:
        xs, ys = [p[0] for p in r], [p[1] for p in r]; x0, y0 = min(xs), min(ys); paso = max(.7, math.sqrt((max(xs) - x0) * (max(ys) - y0)) / 60); z = {}
        for i in range(int((max(xs) - x0) / paso) + 1):
            for k in range(int((max(ys) - y0) / paso) + 1):
                x, y = x0 + (i + .5) * paso, y0 + (k + .5) * paso
                if not dentro(x, y, r): continue
                h = base.ray_cast(Vector((x, y, 900)), Vector((0, 0, -1)))
                if h[0] is not None and h[0].z > 1: z[i, k] = h[0].z
        if not z: continue
        al = float(np.percentile(list(z.values()), 35)); out.append(dict(anillo=[[round(a, 1), round(b * KY, 1)] for a, b in r], alto=round(al, 1)))
        sube(z, paso, x0, y0, al, 0)
    return out


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; S = a[0]; os.makedirs(S, exist_ok=True)
    F = {h['id']: h for h in json.load(open(f'{AQUI}/../fichas/arquitectura.json'))['hitos']}
    for hito in a[1:]:
        H = importlib.import_module(hito.replace('-', '_')); f = F[hito]; nv = f['nivel']
        ex = {k: v for k, v in {'nombre': f['nombre'], 'arquitectura': {k: v for k, v in f['obra'].items() if k != 'conflictos'}, 'patrimonio': f['patrimonio'], 'familia': f['familia'], **getattr(H, 'DATOS', {})}.items() if v}
        inf = {}
        for v, rayos, lado, tope in (('lejos', 40, 12, {'A': 6000, 'B': 3000, 'C': 1500}[nv]), ('cerca', 40, 3, {'A': 30000, 'B': 14000, 'C': 6000}[nv])):
            M = H.hacer(v == 'cerca'); t = M.triangulos()
            P, N, K, I, base = malla(M, H, rayos, lado, min(tope, int(t * (1.25 if v == 'lejos' else 1.8)) + 200))
            if v == 'lejos':                              # origen al centro del hito si quedó lejos: el visor vuela y mide desde ahí
                Q = np.array(P); c = [(Q[:, 0].min() + Q[:, 0].max()) / 2, -(Q[:, 2].min() + Q[:, 2].max()) / 2]
                dx, dy = [round(float(q), 1) for q in c] if math.hypot(*c) > 40 else (0, 0)
            P = np.array(P) - np.array([dx, 0, -dy])
            b = glb(hito, P, N, K, I, ex)
            b = gzip.compress(b, 9, mtime=0)
            open(f'{S}/{hito}' + ('-cerca' if v == 'cerca' else '') + '.glb.gz', 'wb').write(b)
            inf[v] = dict(bytes=len(b), triangulos=len(I) // 3, vertices=len(P))
        hu = next((json.load(open(p)) for p in (f'{AQUI}/plantas/{hito}.json', f'{AQUI}/{hito}-huella.json') if os.path.exists(p)), {})
        an = getattr(H, 'ANILLOS', None) or [p['planta'] for p in hu.get('piezas', [])]
        an = [limpia(r, .3) for r in an]
        som = sombra(base, an)
        if getattr(H, 'SOMBRA_ANILLO', 0):
            lado = lambda s: max(max(q[k] for q in s['anillo']) - min(q[k] for q in s['anillo']) for k in (0, 1)); r = max(an, key=lambda q: max(p[0] for p in q) - min(p[0] for p in q))
            som = gajos(base, r, H.SOMBRA_ANILLO) + [s for s in som if lado(s) < .3 * max(map(lado, som))]
        inf.update(origen=H.ORIGEN, nombre=f['nombre'], alto=round(float(P[:, 1].max()), 1), sombra=som, anillos=[[[round(x, 2), round(y * KY, 2)] for x, y in r] for r in an],
                   caja=[round(float(x), 1) for x in (P[:, 0].min(), -P[:, 2].max(), P[:, 0].max(), -P[:, 2].min())], datos=ex, fotos=getattr(H, 'FOTOS', []), suelo=[[p[0], round(p[1] * KY, 2), *p[2:]] for p in getattr(H, 'SUELO_EN', [])], huellas=getattr(H, 'HUELLAS', []), ocultar_osm=getattr(H, 'OCULTAR_OSM', []))
        # Lo delgado y alto que la malla de alturas no ve (torres de luz): (x, y, radio, alto).
        inf['sombra'] += [dict(anillo=[[round(x - r, 1), round((y - r) * KY, 1)], [round(x + r, 1), round((y - r) * KY, 1)], [round(x + r, 1), round((y + r) * KY, 1)], [round(x - r, 1), round((y + r) * KY, 1)]], alto=al) for x, y, r, al in getattr(H, 'SOMBRA_EXTRA', [])]
        if dx or dy:
            lo, la = H.ORIGEN; corre = lambda r: [[round(q[0] - dx, 2), round(q[1] - dy, 2), *q[2:]] for q in r]
            inf['origen'] = [round(lo + dx / (111319.4908 * math.cos(math.radians(la))), 7), round(la + dy / 111319.4908, 7)]
            inf['anillos'] = [corre(r) for r in inf['anillos']]; inf['suelo'] = corre(inf['suelo'])
            for q in inf['sombra']: q['anillo'] = [[round(a, 1), round(b, 1)] for a, b in corre(q['anillo'])]
        json.dump(inf, open(f'{S}/{hito}.info.json', 'w'), ensure_ascii=False)
        print('EXPORTADO', hito, inf['lejos'], inf['cerca'], 'alto', inf['alto'], 'sombras', len(inf['sombra']))
