"""Archivo General de la Nación. Planta, patio circular y ochave de entrada: Catastro. Vanos, frisos y pasaje: fotos de Commons.
Trae tres piezas que también usan otros hitos: muro_vanos (vanos con fondo real), cuerpo (volumen con antepecho y huecos) y anillo_piso."""
import json, math, os
from piezas import Malla, Muro, area

PROCEDENCIA = ('MEDIDO: planta de los dos edificios, patio circular de 11,4 m de radio y ochave de entrada de 4,8 m, Catastro Bogotá. '
               'DEDUCIDO: alturas del edificio norte (pasaje de 7,4 m, antepecho a 10,4 m del andén) por el ancho del pasaje y la gente en fotos de Commons; '
               'galería alta, ventanas y frisos contados en las mismas fotos. '
               'SUPUESTO: fachadas noroccidental y suroccidental, y todo el edificio sur, que no sale en las fotos: volumen sobrio con 4,3 m por piso de Catastro.')
HUELLAS = [599429, 599430, 599441, 599433, 599434, 599438, 599462, 599439, 599436, 599437, 599464, 599463, 599465]
FOTOS = ['Archivo General de la Nación, Bogotá.JPG', 'Archivo General de la Nación 1.jpg', 'Archivo General de la Nación, Bogotá (03-07-2011).jpg']
ORIGEN = (-74.0771, 4.5937)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 10.4, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((200, 160, 124), .92, 0), 'marco': ((172, 122, 84), .92, 0), 'terraza': ((186, 128, 100), .95, 0), 'piso': ((208, 164, 126), .95, 0),
           'piso-oscuro': ((122, 84, 74), .95, 0), 'vidrio': ((62, 80, 94), .2, .2), 'hueco': ((84, 58, 44), .95, 0), 'concreto': ((176, 134, 104), .9, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'archivo-general-huella.json')))
CAMARAS = [((70, 33, 2), (45, 31.0, 5), 27), ((95, 75, 70), (12, 2, 0), 32), ((16, 23.5, 2.7), (45, 31.8, 5), 20)]
SOL = 100


def muro_vanos(M, mat, a, b, z0, z1, vanos=(), jamba=None, seg=12):
    """Muro plano con vanos de fondo real. vano = (s0, s1, z0, z1, fondo, material del fondo o None). Devuelve el Muro."""
    W = Muro(M, a, b, seg); g, L = W.g, W.L; j = jamba or mat
    V = [(max(0, v[0]), min(L, v[1]), max(z0, v[2]), min(z1, v[3]), *v[4:]) for v in vanos]
    zs = sorted({z0, z1, *[v[2] for v in V], *[v[3] for v in V]})
    for za, zb in zip(zs, zs[1:]):
        if zb - za < 1e-4: continue
        s = 0
        for v in sorted((v for v in V if v[2] < zb - 1e-4 and v[3] > za + 1e-4), key=lambda v: v[0]):
            if v[0] - s > 1e-3: M.cara(mat, [g(s, 0, za), g(v[0], 0, za), g(v[0], 0, zb), g(s, 0, zb)])
            s = v[1]
        if L - s > 1e-3: M.cara(mat, [g(s, 0, za), g(L, 0, za), g(L, 0, zb), g(s, 0, zb)])
    for s0, s1, a0, a1, f, m in V:
        if s0 > .001: M.cara(j, [g(s0, 0, a0), g(s0, -f, a0), g(s0, -f, a1), g(s0, 0, a1)])
        if s1 < L - .001: M.cara(j, [g(s1, -f, a0), g(s1, 0, a0), g(s1, 0, a1), g(s1, -f, a1)])
        M.cara(j, [g(s0, 0, a0), g(s1, 0, a0), g(s1, -f, a0), g(s0, -f, a0)])
        M.cara(j, [g(s0, -f, a1), g(s1, -f, a1), g(s1, 0, a1), g(s0, 0, a1)])
        if m:                                                     # en curvas, el fondo se alarga para cerrar la junta
            x0, x1 = s0 - (f * .12 if s0 <= .001 else 0), s1 + (f * .12 if s1 >= L - .001 else 0)
            M.cara(m, [g(x0, -f, a0), g(x1, -f, a0), g(x1, -f, a1), g(x0, -f, a1)])
    return W


def adentro(p, d):
    """Planta antihoraria corrida d metros hacia adentro."""
    q, n = [], len(p)
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = [((y[0] - x[0]) / (math.dist(x, y) or 1), (y[1] - x[1]) / (math.dist(x, y) or 1)) for x, y in ((a, b), (b, c))]
        k = d / max(.35, 1 + u[0] * v[0] + u[1] * v[1])
        q.append((b[0] - (u[1] + v[1]) * k, b[1] + (u[0] + v[0]) * k))
    return q


def tapa(M, mat, planta, z, huecos=()):
    """Tapa plana de cualquier planta, con huecos, mirando hacia arriba."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    P = [planta, *huecos]; todos = [p for c in P for p in c]
    for t in tessellate_polygon([[Vector((*p, 0)) for p in c] for c in P]):
        q = [todos[i] for i in t]
        if abs(area(q)) > 1e-5: M.cara(mat, [(*p, z) for p in (q if area(q) > 0 else q[::-1])])


def cuerpo(M, mat, planta, z0, z1, vanos=None, huecos=(), piso='terraza', antepecho=.9, grueso=.4, jamba=None, ciegos=()):
    """Volumen con vanos por lado {i: [vano]}, antepecho con remate y patios (huecos). Planta antihoraria; huecos en cualquier sentido."""
    zt = z1 - antepecho; W = {}
    aros = [planta] + [h if area(h) < 0 else h[::-1] for h in huecos]; k = 0
    for aro in aros:
        n = len(aro); den = adentro(aro, grueso) if antepecho else aro
        for i in range(n):
            a, b, c, d = aro[i], aro[(i + 1) % n], den[(i + 1) % n], den[i]
            if k not in ciegos: W[k] = muro_vanos(M, mat, a, b, z0, z1, (vanos or {}).get(k, ()), jamba)
            if antepecho:
                M.cara(mat, [(*a, z1), (*b, z1), (*c, z1), (*d, z1)])
                M.cara(mat, [(*c, zt), (*d, zt), (*d, z1), (*c, z1)])
            k += 1
    tapa(M, piso, planta, zt, aros[1:])
    return W


def anillo_piso(M, mat, x, y, z, r0, r1, n=32, t0=0.0, t1=2 * math.pi):
    p = lambda r, i: (x + r * math.cos(t0 + (t1 - t0) * i / n), y + r * math.sin(t0 + (t1 - t0) * i / n), z)
    for i in range(n):
        M.cara(mat, [p(r1, i), p(r1, i + 1), p(r0, i + 1), p(r0, i)][::1] if r0 > .01 else [p(r1, i), p(r1, i + 1), (x, y, z)])


def friso(W, mat, z, s0=0.0, s1=None, paso=.42, filas=2, lado=.13):
    """Damero de ladrillo: huequitos en dos hiladas alternas."""
    s1 = W.L if s1 is None else s1
    for f in range(filas):
        for k in range(int((s1 - s0) / paso)):
            s = s0 + paso * (k + .25 + .5 * (f % 2)); W.rect(mat, s, s + lado, z + f * lado, z + (f + 1) * lado, .03)


def hacer(cerca=True):
    M = Malla('archivo-general')
    CX, CY, R = H['patio']; ZP, ZT, ZV = .95, 10.4, 8.4         # nivel del patio, antepecho y dintel del pasaje
    ext = [tuple(p) for p in H['norte']]                          # empieza y termina en la ochave de entrada
    B, A = ext[0], ext[-1]; t = math.atan2((A[1] + B[1]) / 2 - CY, (A[0] + B[0]) / 2 - CX)
    N = 30 if cerca else 20; da = math.asin(math.dist(A, B) / 2 / R)
    ang = [t - da - (2 * math.pi - 2 * da) * i / N for i in range(N + 1)]
    aro = [(CX + R * math.cos(x), CY + R * math.sin(x)) for x in ang]
    P = ext + aro; ne, V = len(ext), {}

    def galeria(L, s0, s1, paso=1.8):
        n = max(1, round((s1 - s0) / paso)); q = (s1 - s0) / n
        return [(s0 + q * k + .27, s0 + q * (k + 1) - .27, 6.5, 8.95, 1.1, 'hueco') for k in range(n)]
    ventana = lambda c, w=2.3, z=1.9, h=3.3: (c - w / 2, c + w / 2, z, z + h, .75, 'vidrio')
    grandes = []
    for i in range(ne - 1):
        a, b = ext[i], ext[i + 1]; L = math.dist(a, b)
        if L < 12: continue
        n = round(L / 8.6); v = [ventana(L * (k + .5) / n) for k in range(n)]
        V[i] = galeria(L, 2.2, L - 1.2) + v; grandes.append((i, v))
    LP = math.dist(A, aro[0])
    for i in (ne - 1, ne + N): V[i] = [(LP * .3, LP * .3 + 2, ZP + .9, ZP + 3.6, .5, 'vidrio')]     # pasaje
    par = lambda k: ne + k
    c = 2 * R * math.sin((2 * math.pi - 2 * da) / N / 2)          # cuerda de cada tramo del patio
    for k in range(1, N - 1):
        V[par(k)] = [(c / 2 - .62, c / 2 + .62, ZP + 5.1, ZP + 6.35, .4, 'vidrio')]
    m = N // 2
    for k in ([1, 5, 9] if cerca else [1, 6]):
        for q in (k, N - 2 - k):
            V[par(q)].append((c - 1.45, c, ZP + .6, ZP + 3.6, .3, 'vidrio')); V[par(q + 1)].append((0, 1.45, ZP + .6, ZP + 3.6, .3, 'vidrio'))
    V[par(m - 1)] = [(c - 1.3, c, ZP, ZP + 6.2, .5, 'vidrio')]; V[par(m)] = [(0, 1.3, ZP, ZP + 6.2, .5, 'vidrio')]
    W = cuerpo(M, 'ladrillo', P, -3, ZT, V, jamba='marco')
    u = lambda r, w: (CX + r * math.cos(t) - w * math.sin(t), CY + r * math.sin(t) + w * math.cos(t))
    r1, h = math.dist(((A[0] + B[0]) / 2, (A[1] + B[1]) / 2), (CX, CY)), math.dist(A, B) / 2 - .02
    caja = lambda m, a, b, w0, w1, z0, z1: M.prisma(m, [u(a, w0), u(b, w0), u(b, w1), u(a, w1)], z0, z1, base=True)
    ri = R * math.cos(da)
    # Techo del pasaje con lucernario, viga puente y escalinata
    for a, b, w0, w1 in ((ri + .03, ri + 3, -h, h), (r1 - 4, r1 - .03, -h, h), (ri + 3, r1 - 4, -h, -1.3), (ri + 3, r1 - 4, 1.3, h)):
        caja('ladrillo', a, b, w0, w1, ZV, ZT - .05)
    caja('concreto', r1 - 1.6, r1 - .5, -h, h, 5.9, 7.0)
    caja('piso', ri - .1, r1 - .4, -h, h, -3, ZP - .01)
    for k in range(1, 5): caja('piso-oscuro' if k % 2 else 'piso', r1 - .4 + (k - 1) * .55, r1 - .4 + k * .55, -h, h, -3, ZP - .19 * k)
    # Patio: rosetón de ladrillo
    anillo_piso(M, 'piso', CX, CY, ZP, 0, R + .02, 48 if cerca else 24)
    for r in (1.9, 4.6, 8.3): anillo_piso(M, 'piso-oscuro', CX, CY, ZP + .03, r, r + .45, 48 if cerca else 20)
    if cerca:
        for k in range(6):
            x = t + math.pi / 3 * k; anillo_piso(M, 'piso-oscuro', CX + 4.4 * math.cos(x), CY + 4.4 * math.sin(x), ZP + .06 + .03 * (k % 2), 3.45, 3.72, 28)
    if cerca:
        for i, F in W.items():
            pat = i >= ne; z = ZP + .75 if pat else 1.2
            if i in (ne - 1, ne + N): continue
            tr = [(0, F.L)]
            if pat and any(v[2] < z + .3 for v in V.get(i, [])):
                v = min(V[i], key=lambda v: v[2]); tr = [(0, v[0])] if v[1] > F.L - .01 else [(v[1], F.L)]
            for a, b in tr: friso(F, 'hueco', z, a, b)
            friso(F, 'hueco', ZT - .75, filas=1)
            if not pat: F.bloque('ladrillo', 0, F.L, 5.75, 5.95, .03)
            elif i not in (par(m - 1), par(m)): F.bloque('marco', 0, F.L, ZP + 4.3, ZP + 4.5, .03)
        for i, v in grandes:                                      # marcos escalonados de las ventanas bajas
            for q in v:
                s0, s1, z0, z1 = q[:4]; F = W[i]
                for x, d in ((.0, .06), (.16, .03)):
                    F.bloque('marco', s0 - x - .16, s0 - x, z0, z1 + x + .16, d); F.bloque('marco', s1 + x, s1 + x + .16, z0, z1 + x + .16, d)
                    F.bloque('marco', s0 - x, s1 + x, z1 + x, z1 + x + .16, d)
                F.bloque('marco', s0 - .1, s1 + .1, z0 - .14, z0, .12)
                F.bloque('ladrillo', (s0 + s1) / 2 - .3, (s0 + s1) / 2 + .3, z0, z1, -.35, -.75)
    # Edificio sur, sin fotos: volumen sobrio
    S = [tuple(p) for p in H['sur']]
    Ws = cuerpo(M, 'ladrillo', S, -3, 12.9)
    for F in Ws.values():
        for z in (4.3, 8.6): F.bloque('marco', 0, F.L, z, z + .22, .05)
        if cerca and F.L > 3: friso(F, 'hueco', 1.2); friso(F, 'hueco', 12.1, filas=1)
    cuerpo(M, 'ladrillo', [tuple(p) for p in H['sur_alto']], 11.9, 17.2)
    cuerpo(M, 'ladrillo', [tuple(p) for p in H['puente']], -3, 4.8, antepecho=.6, grueso=.3)
    return M
