"""Falcas y Cavas, lo que quedó de la fábrica de Bavaria en la carrera 13. Plantas: Catastro. Fachadas leídas en las fotos."""
import math, os
from piezas import Malla, Muro, Marco, barra, revolucion

PROCEDENCIA = ('MEDIDO: plantas de los dos edificios, Catastro Bogotá (610362 Falcas, 610364 Cavas), ubicados por la placa «Cavas, carrera 13 n.º 28A-81» de una de las fotos. '
               'DEDUCIDO: alturas (17,6 m a los pretiles, 21,9 m a la buhardilla), arcos, ventanas, reloj, piñones con óculo y almenas, por proporción con los frentes en las fotos de Commons. '
               'SUPUESTO: fachadas de atrás y costados nororientales, que repiten lo visible; cubierta de Cavas.')
HUELLAS = [610362, 610364]
FOTOS = ['File:Parque Central Bavaria frente Carrera 13.jpg', 'File:Antigua fábrica Bavaria Bogotá.JPG', 'File:2019 Bogotá - Ventana de las antiguas cavas de Bavaria - Avenida Carrera 13 con calle 28 A.jpg']
ORIGEN = (-74.069357, 4.616451)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 21.9, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((172, 92, 64), .95, 0), 'ladrillo-moldura': ((146, 72, 50), .95, 0), 'ladrillo-sombra': ((112, 54, 42), .95, 0), 'concreto': ((142, 136, 122), .95, 0), 'piedra': ((214, 206, 186), .95, 0),
           'vidrio': ((38, 46, 54), .15, .2), 'vidrio-azul': ((58, 78, 112), .2, .3), 'hierro': ((36, 38, 40), .5, .5), 'cal': ((236, 234, 226), .8, 0)}
F, C = Marco(-6.47, -16.05, 48.6), Marco(-1.31, 9.57, 49.4)      # u por la carrera 13 hacia el nororiente, v hacia adentro
FU, FV, CU, CV = 11.1, 16.4, 16.0, 12.3
cam = lambda m, u, v, z: (*m(u, v), z)
CAMARAS = [(cam(F, -21, -24, 4.5), cam(F, 8.5, 3, 10), 34), (cam(F, -30, -32, 36), cam(F, 14, 8, 6), 42), (cam(F, 3, -17, 1.7), cam(F, 6.2, 0, 9.0), 30)]
SOL = 170


def horadado(W, mat, cont, H, d, hondo, detras=None):
    """Muro con vanos de verdad: cont y cada vano son contornos (s, z) antihorarios. H = [(contorno, material del fondo o None)]."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    anillos = [cont] + [h for h, _ in H]; P = [q for a in anillos for q in a]
    T = tessellate_polygon([[Vector((*q, 0)) for q in a] for a in anillos])
    for t in T:
        a, b, c = (P[i] for i in t); k = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(k) < 1e-6: continue
        t = [a, b, c] if k > 0 else [a, c, b]
        W.plano(mat, t, d)
        if detras is not None: W.M.cara(mat, [W.g(s, detras, z) for s, z in t[::-1]])
    for h, f in H:
        f, y = f if isinstance(f, tuple) else (f, hondo); e = d - y     # cada vano puede traer su propia hondura
        for a, b in zip(h, h[1:] + h[:1]): W.M.cara(mat, [W.g(a[0], e, a[1]), W.g(a[0], d, a[1]), W.g(b[0], d, b[1]), W.g(b[0], e, b[1])])
        if f: W.plano(f, h, e)


def arco(c, z0, zi, r, n):
    return [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


class Pared(Muro):
    """Muro que se dibuja completo de cerca y por la calle; de lejos y por detrás, solo con lo que se alcanza a leer."""
    det = True

    def bloque(W, mat, s0, s1, z0, z1, d, d0=0):
        if W.det: return super().bloque(mat, s0, s1, z0, z1, d, d0)
        a, h = s1 - s0, z1 - z0
        if min(a, h) < .19 or (max(a, h) < 1.2 and min(a, h) < .5): return
        W.rect(mat, s0, s1, z0, z1, d)
        q = [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]
        for i in (0, 2) if a > 5 else (1, 3) if h > 5 else (1, 2, 3) if d0 < 0 else ():
            b, c = q[i], q[(i + 1) % 4]; W.M.cara(mat, [W.g(b[0], d0, b[1]), W.g(c[0], d0, c[1]), W.g(c[0], d, c[1]), W.g(b[0], d, b[1])])


def hacer(cerca=True):
    M = Malla('bavaria'); n = 8 if cerca else 3; LM = 'ladrillo-moldura'

    def pared(a, b, visible): W = Pared(M, a, b, 10 if cerca else 4); W.det = cerca and visible; return W

    def aro(W, c, z, r, w, d, k):           # anillo completo
        p = lambda q, i: (c + q * math.cos(2 * math.pi * i / k), z + q * math.sin(2 * math.pi * i / k))
        for i in range(k):
            a, b, e, g = p(r, i), p(r + w, i), p(r + w, i + 1), p(r, i + 1); W.plano(LM, [a, b, e, g], d)
            if W.det: [M.cara(LM, [W.g(*u[:1], 0, u[1]), W.g(v[0], 0, v[1]), W.g(v[0], d, v[1]), W.g(u[0], d, u[1])]) for u, v in ((b, e), (g, a))]

    def cerco(W, c, zi, r, w, d, z0=None):  # arquivolta con jambas
        if not W.det and r < .8: return
        W.anillo(LM, c, zi, r, w, d)
        if z0 is not None and W.det: [W.bloque(LM, *q, z0, zi, d) for q in ((c - r - w, c - r), (c + r, c + r + w))]

    def cuadros(W, c, z0, zi, r, d, k=2):   # marco de hierro de una ventana en arco
        if not W.det: return
        for i in range(k + 1): s = c - r + 2 * r * i / k; W.rect('hierro', s - .03, s + .03, z0, zi if i in (0, k) else zi + r * .97, d)
        for i in range(int((zi - z0) / .55) + 1): W.rect('hierro', c - r, c + r, z0 + .55 * i, z0 + .55 * i + .045, d)

    def frente(W, principal):               # frente de Falcas sobre la carrera 13
        L = W.L; H = [(arco(c, 0, 6.05, 1.38, n + 2 if cerca else 4), 'vidrio') for c in (3.45, 7.75)] if principal else []
        V = [(s, 13.35, 14.65, .46) for s in (2.35, 5.55, 8.75)] + [(2.35, 10.15, 11.35, .46), (5.55, 10.15, 10.9, .38), (8.75, 10.15, 11.35, .46)]
        horadado(W, 'ladrillo', [(0, -3), (L, -3), (L, 17.0), (0, 17.0)], ([(p, ('vidrio', 1.1)) for p, _ in H]) + [(arco(s, a, b, r, n), 'vidrio') for s, a, b, r in V], 0, .3)
        for (p, _), c in zip(H, (3.45, 7.75)):   # arcos hondos, con el ventanal al fondo
            cerco(W, c, 6.05, 1.38, .32, .16, 5.6)
            for h in (.0, 2.9, 5.6): W.bloque('hierro', c - 1.38, c + 1.38, h, h + .14, -.95, -1.1)
            if cerca:
                for i in range(1, 5): s = c - 1.38 + 2.76 * i / 5; W.bloque('hierro', s - .035, s + .035, 0, 6.05 + math.sqrt(1.38 ** 2 - (s - c) ** 2), -1.0, -1.1)
                W.anillo('hierro', c, 6.05, .7, .06, -1.03)
        for s, a, b, r in V:
            cerco(W, s, b, r, .16, .1); W.bloque(LM, s - r - .28, s + r + .28, a - .2, a, .16); cuadros(W, s, a, b, r, -.26)
            if cerca: [W.bloque(LM, *q, b - .12, b + .02, .15) for q in ((s - r - .3, s - r), (s + r, s + r + .3))]
        g = .47 if cerca else 1.6               # almohadillado del cuerpo bajo
        for i in range(int(9.3 / g) if W.det else 0):
            z = .35 + g * i; t = [(1.15, L - 1.15)]
            if principal:
                t = []; x = 1.15
                for c in (3.45, 7.75): w = 1.72 if z < 6.05 else (math.sqrt(max(0, 1.72 ** 2 - (z - 6.05) ** 2))); t.append((x, c - w)) if w else None; x = c + w if w else x
                t.append((x, L - 1.15))
            for a, b in t: W.bloque('ladrillo', a, b, z, z + g * .8, .06) if b - a > .1 else None
        for a, b in ((0, 1.1), (L - 1.1, L)): W.bloque('ladrillo', a, b, -3, 9.75, .22); W.bloque(LM, a, b, 9.75, 10.0, .3)
        for a, b in ((0, .42), (L - .42, L)): W.bloque('ladrillo', a, b, 10, 15.6, .16)
        for s in (3.7, 7.05): [W.bloque('ladrillo', q, q + .22, 9.95, 15.6, .1) for q in ((s, s + .32) if W.det else (s,))]
        for z, h, v in ((9.6, .22, .16), (12.55, .28, .24), (15.6, .2, .2), (16.35, .16, .34)): W.bloque(LM, -v if z > 12 else 1.1, L + v if z > 12 else L - 1.1, z, z + h, v)
        for i in range(int(L / .34) if W.det else 0): W.bloque(LM, .06 + .34 * i, .22 + .34 * i, 15.95, 16.35, .22)
        pretil(W, L, 16.51, .75, .3)
        W.bloque('ladrillo', 4.15, 6.95, 17.0, 18.0, .12, -.35)
        for s in (.3, 4.15, 6.95, L - .3): poste(W, s, 17.0, 17.75 if s in (.3, L - .3) else 18.15, .3)
        W.bloque(LM, 5.0, 6.1, 18.0, 18.6, .2, -.4); W.bloque(LM, 4.85, 6.25, 18.6, 18.78, .32, -.5)

    def poste(W, s, z0, z1, r): W.bloque('ladrillo', s - r, s + r, z0, z1, .2, -.4); W.bloque(LM, s - r - .12, s + r + .12, z1, z1 + .16, .32, -.52); W.bloque(LM, s - r * .6, s + r * .6, z1 + .16, z1 + .36, .1, -.3)

    def pretil(W, L, z, h, d):              # antepecho calado con remate de dientes
        W.bloque('ladrillo', 0, L, z, z + .2, .1, -.25); W.bloque(LM, 0, L, z + h - .16, z + h, .14, -.29)
        if not W.det: W.bloque('ladrillo', 0, L, z, z + h - .16, .04, -.2); return
        for i in range(int(L / .4) + 1): s = min(.02 + .4 * i, L - .2); W.bloque('ladrillo', s, s + .2, z + .2, z + h - .16, .06, -.2); W.bloque(LM, s, s + .2, z + h, z + h + .12, .1, -.25)

    def pinones(W, inv):                    # costado de Falcas: tres piñones y la buhardilla
        b = 4.1; x = lambda s: W.L - s if inv else s       # s=0 al fondo, donde va la buhardilla
        P = [(0, 17.7), (.55, 20.4), (2.05, 21.9), (3.55, 20.4), (4.1, 17.7)] + [q for i in (1, 2, 3) for q in ((b * i + 2.05, 19.2), (b * i + 4.1, 17.7))]
        P = [(x(s), z) for s, z in P]; P = [(0, -3), (W.L, -3)] + (P[::-1] if P[0][0] < P[-1][0] else P); k = 14 if cerca else 5
        O = [(2.05, 18.9, .66)] + [(b * i + 2.05, 16.05, .62) for i in (1, 2, 3)]; rec = lambda s, h, a, c: [(x(s) - h, a), (x(s) + h, a), (x(s) + h, c), (x(s) - h, c)]
        H = [([(x(s) + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)], 'vidrio') for s, z, r in O]
        H += [(rec(b * i + 2.05, .68, a, c), 'vidrio') for i in (1, 2) for a, c in ((9.9, 11.4), (6.9, 8.5))] + [(rec(b * i + 2.05, .85, 3.2, 6.1), 'ladrillo') for i in (1, 2)] + [(rec(b * i + 2.05, 1.5, 0, 2.5), 'vidrio') for i in (1, 2)]
        horadado(W, 'ladrillo', P, H, 0, .3)
        for s, z, r in O: aro(W, x(s), z, r, .3, .14, k)
        for i in range(5):                  # machones entre naves
            s = x(b * i); a, c = (max(0, s - .32), min(W.L, s + .32)); W.bloque('ladrillo', a, c, -3, 12.55, .24); W.bloque('ladrillo', a + .06, c - .06, 12.8, 17.2, .15)
        W.bloque(LM, -.1, W.L + .1, 12.55, 12.83, .32)
        for i in (0, 3):                    # paños almohadillados de los extremos
            s = x(b * i + 2.05); W.bloque(LM, s - 1.73, s + 1.73, 9.6, 9.85, .2)
            for j in range(20 if W.det else 0): h = .47; W.bloque('ladrillo', s - 1.73, s + 1.73, .3 + h * j, .3 + h * j + h * .8, .07)
        for i in (1, 2):
            s = x(b * i + 2.05); W.bloque(LM, s - 1.73, s + 1.73, 2.55, 2.75, .26)
            for z0, z1, h in ((9.7, 11.65, .95), (6.65, 8.75, .95)) + (((3.0, 6.3, 1.1),) if cerca else ()):
                [W.bloque(LM, *q, z0, z1, .1) for q in ((s - h, s - h + .2), (s + h - .2, s + h))]; W.bloque(LM, s - h, s + h, z0 - .15, z0 + .05, .18); W.bloque(LM, s - h, s + h, z1 - .05, z1 + .1, .14)
            if cerca: [W.rect('hierro', s - .03, s + .03, a, c, -.26) for a, c in ((9.9, 11.4), (6.9, 8.5))]
        if W.det:                           # molduras escalonadas bajo los piñones
            for i in (1, 2, 3):
                for q, d in ((.0, .22), (.42, .13)):
                    for e in (-1, 1): s = b * i + 2.05; p = [(x(s), 19.1 - q), (x(s + e * 1.95), 17.68 - q), (x(s + e * 1.95), 17.42 - q), (x(s), 18.84 - q)]; W.plano(LM, p if area2(p) > 0 else p[::-1], d); M.cara(LM, [W.g(p[3][0], 0, p[3][1]), W.g(p[2][0], 0, p[2][1]), W.g(p[2][0], d, p[2][1]), W.g(p[3][0], d, p[3][1])][::1 if (e > 0) ^ inv else -1])

    area2 = lambda p: sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    f = [F(0, 0), F(FU, 0), F(FU, FV), F(0, FV)]
    frente(pared(f[0], f[1], True), True); frente(pared(f[2], f[3], False), False); pinones(pared(f[3], f[0], True), False); pinones(pared(f[1], f[2], False), True)
    # Cubiertas de Falcas, con las limas a lo ancho
    q = [(FV, 17.7, 'concreto'), (FV - .55, 20.4, 'vidrio-azul'), (FV - 2.05, 21.9, 'vidrio-azul'), (FV - 3.55, 20.4, 'concreto'), (FV - 4.1, 17.7, '')]
    for (v0, z0, mt), (v1, z1, _) in zip(q, q[1:]):
        for a, b, mat in ((-.25, 1.1, 'concreto'), (1.1, FU - 1.1, mt), (FU - 1.1, FU + .25, 'concreto')): e = .1 if mat == 'concreto' else 0; M.cara(mat, [(*F(a, v1), z1 + e), (*F(b, v1), z1 + e), (*F(b, v0), z0 + e), (*F(a, v0), z0 + e)])
    for i in range(3):
        v0 = FV - 4.1 * (i + 1); [M.cara('concreto', [(*F(-.25, b), zb), (*F(FU + .25, b), zb), (*F(FU + .25, a), za), (*F(-.25, a), za)]) for a, za, b, zb in ((v0, 17.75, v0 - 2.05, 19.28), (v0 - 2.05, 19.28, v0 - 4.1, 17.75))]
    for u, v in ((2.2, 2.0), (7.4, 2.0)): x, y = F(u, v); revolucion(M, 'concreto', x, y, [(.2, 18.4), (.2, 20.3), (.34, 20.35), (.24, 21.0), (.12, 21.05), (.12, 21.2), (.42, 21.25), (.3, 21.4), (0, 21.45)] if cerca else [(.28, 18.4), (.28, 21), (.42, 21.2), (0, 21.4)], 10 if cerca else 4)

    def cavas(W, principal):                # frente de Cavas: tres calles, con el reloj en la del centro
        L = W.L; X = (2.95, 8.0, 13.05); H, K = [], 0
        for c in X:
            H += [(arco(c, .95, 1.5, .8, n), 'vidrio'), (arco(c, 3.6, 6.0, .85, n), 'vidrio'), (arco(c, 14.0, 14.35, .55, n), 'vidrio')]
            if c != 8 or not principal: H.append((arco(c, 9.0, 11.6, .85, n), 'vidrio'))
        horadado(W, 'ladrillo', [(0, -3), (L, -3), (L, 16.4), (0, 16.4)], H, 0, .32)
        for c in X:
            cerco(W, c, 1.5, .8, .24, .12, .95); W.bloque(LM, c - 1.25, c + 1.25, .72, .95, .2); W.rect('piedra', c - .8, c + .8, .3, .62, .035) if cerca else None
            for zi, z0 in ((6.0, 3.6),) + (((11.6, 9.0),) if c != 8 or not principal else ()):
                cerco(W, c, zi, .85, .24, .16, z0); W.bloque(LM, c - 1.3, c + 1.3, z0 - .24, z0, .22); W.bloque('piedra', c - .95, c + .95, zi + 1.2, zi + 1.65, .1); W.bloque(LM, c - .16, c + .16, zi + .8, zi + 1.7, .22) if cerca else None
                cuadros(W, c, z0, zi, .85, -.28, 3)
                if cerca: [W.bloque(LM, *q, zi - .1, zi + .06, .24) for q in ((c - 1.25, c - .85), (c + .85, c + 1.25))]
            cuadros(W, c, .95, 1.5, .8, -.28, 3); cerco(W, c, 14.35, .55, .18, .1); W.anillo('piedra', c, 14.35, 1.05, .16, .12) if cerca else None; (W.bloque(LM, c - .95, c + .95, 13.82, 14.0, .16) if cerca else None)
            W.bloque(LM, c - 1.35, c + 1.35, 8.1, 8.35, .2); W.bloque(LM, c - 1.35, c + 1.35, 2.55, 2.78, .16)
        if principal:                       # reloj
            c, z, k = 8.0, 11.3, 24 if cerca else 8; disco = lambda r, d, m_: W.plano(m_, [(c + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)], d)
            disco(1.02, .12, 'cal'); aro(W, c, z, 1.02, .26, .2, k); W.bloque('piedra', c - .95, c + .95, 12.8, 13.25, .1); W.bloque(LM, c - 1.3, c + 1.3, 8.76, 9.0, .22)
            ag = lambda t, r0, r1, w: [(c + r * math.sin(t) + e * w * math.cos(t), z + r * math.cos(t) - e * w * math.sin(t)) for r, e in ((r0, -1), (r0, 1), (r1, 1), (r1, -1))]
            for t, r0, r1, w in [(math.radians(305), 0, .55, .05), (math.radians(60), 0, .8, .035)] + ([(math.pi * i / 6, .78, .95, .035) for i in range(12)] if cerca else []): q = ag(t, r0, r1, w); W.plano('hierro', q if area2(q) > 0 else q[::-1], .16)
        for a, b in ((0, .75), (L - .75, L)): W.bloque('ladrillo', a, b, -3, 15.9, .2)
        for s in (5.05, 10.45): [W.bloque('ladrillo', q, q + .2, 1.0, 15.9, .12) for q in ((s, s + .32) if W.det else (s + .1,))]
        W.bloque(LM, -.02, L + .02, -3, .2, .3); W.bloque(LM, -.3, L + .3, 13.35, 13.62, .3); W.bloque('piedra', -.2, L + .2, 15.55, 15.9, .22); W.bloque('concreto', -.35, L + .35, 15.9, 16.12, .36)
        for i in range(int(L / .4) if W.det else 0): W.bloque(LM, .05 + .4 * i, .25 + .4 * i, 16.12, 16.4, .28)
        pretil(W, L, 16.4, .7, .3); [poste(W, s, 16.4, 17.6, .36) for s in (.36, 5.3, 10.7, L - .36)]

    def lado(W):                            # costado de Cavas: calle central con medallón y ventanitas pareadas
        L = W.L; c = L / 2; H = [(arco(c, 9.0, 11.6, .6, n), 'vidrio')] + [([(c - .5, a), (c + .5, a), (c + .5, a + 1.6), (c - .5, a + 1.6)], 'vidrio') for a in (5.6, 2.0)]
        horadado(W, 'ladrillo', [(0, -3), (L, -3), (L, 16.4), (0, 16.4)], H, 0, .3); cerco(W, c, 11.6, .6, .22, .12, 9.0)
        for a in (9.0, 5.6, 2.0): W.bloque(LM, c - .95, c + .95, a - .2, a, .16)
        aro(W, c, 14.4, .75, .2, .12, 16 if cerca else 8)
        for z in (.8, 4.0, 7.2, 10.4, 14.0):
            for s in (2.2, 3.0, L - 3.6, L - 2.8): W.rect('vidrio', s, s + .5, z, z + 1.0, .035) if cerca else None; W.bloque(LM, s - .06, s + .56, z - .12, z, .1) if cerca else None
        for s in (c - 1.75, c + 1.3): W.bloque('ladrillo', s, s + .45, -3, 15.9, .16)
        for a, b in ((0, .75), (L - .75, L)): W.bloque('ladrillo', a, b, -3, 15.9, .2)
        W.bloque(LM, -.3, L + .3, 13.35, 13.62, .3); W.bloque('piedra', -.2, L + .2, 15.55, 15.9, .22); W.bloque('concreto', -.35, L + .35, 15.9, 16.12, .36); pretil(W, L, 16.4, .7, .3)

    c = [C(0, 0), C(CU, 0), C(CU, CV), C(0, CV)]
    cavas(pared(c[0], c[1], True), True); cavas(pared(c[2], c[3], False), False); lado(pared(c[1], c[2], False)); lado(pared(c[3], c[0], True)); M.cara('concreto', [(*p, 16.35) for p in c])
    # Antepecho de ladrillo del andén
    for a, b in ((F(-1.4, -1.3), F(FU + .6, -1.3)), (F(-1.4, 5.0), F(-1.4, -1.3))): w = Muro(M, a, b); w.bloque('ladrillo', 0, w.L, -3, .55, 0, -.3); w.bloque('hierro', 0, w.L, .8, .85, -.12, -.17)
    return M
