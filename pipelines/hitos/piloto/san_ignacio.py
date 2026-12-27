"""Iglesia de San Ignacio. Planta: Catastro. Fachada, torre y cúpula: forma tomada de fotos de Commons.
Las alturas son deducidas por proporción con el ancho de Catastro; el lugar exacto de la cúpula es supuesto."""
import json, math, os
from piezas import Malla, Lado, area

PROCEDENCIA = 'MEDIDO: planta de iglesia y alas, y lugar de la torre, Catastro Bogotá. DEDUCIDO: alturas y fachada por proporción con el ancho de 25,5 m en fotos de Commons. SUPUESTO: lugar y tamaño de la cúpula, ancho final de la torre y caras que no se ven desde la calle.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((236, 226, 200), .9, 0), 'coral': ((190, 98, 80), .9, 0), 'piedra': ((158, 146, 126), .95, 0),
           'puerta': ((84, 52, 34), .7, 0), 'hueco': ((34, 32, 34), .9, 0), 'teja': ((150, 84, 60), .95, 0),
           'reloj': ((240, 238, 230), .5, 0), 'hierro': ((40, 40, 42), .5, .6), 'adentro': ((205, 194, 168), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-ignacio-huella.json')))
G = math.radians(H['giro_grados'])


def R(u, v):
    return (u * math.cos(G) - v * math.sin(G), u * math.sin(G) + v * math.cos(G))


def cam(u, v, z):
    return (*R(u, v), z)


ORIGEN = (-74.0754925, 4.5970294)
HUELLAS = [600660, 600661, 600653, 600662]
ANILLOS = [[R(*p) for p in H[k]] for k in ('iglesia', 'ala_occidental', 'ala_oriental')]
CAMARAS = [(cam(19, 30, 1.8), cam(10.5, 0, 10.5), 24), (cam(-42, 48, 45), cam(12, -26, 8), 32), (cam(12.7, 17, 6), cam(12.7, 0, 8.6), 24)]
SOL = 150


def hacer(cerca=True):
    M = Malla('san-ignacio')
    SEG = 14 if cerca else 7
    pl = lambda P: [R(*p) for p in P]
    caja = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, pl([(u0, v0), (u1, v0), (u1, v1), (u0, v1)]), z0, z1, t, base=z0 > 0)

    class Muro:
        """Fachada en un plano: s a la derecha de quien la mira, d hacia quien la mira."""
        def __init__(self, a, b):
            self.l = Lado(R(*a), R(*b)); self.L = self.l.L
        def g(self, s, d, z): return (*self.l.p(s, d), z)
        def bloque(self, m, s0, s1, z0, z1, d, d0=0.0):
            M.prisma(m, [self.l.p(s0, d0), self.l.p(s1, d0), self.l.p(s1, d), self.l.p(s0, d)], z0, z1, base=True)
        def plano(self, m, pts, d): M.cara(m, [self.g(s, d, z) for s, z in pts])
        def arco(self, c, z0, zi, r, k=1.0):
            return [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / SEG), zi + k * r * math.sin(math.pi * i / SEG)) for i in range(SEG + 1)]
        def vano(self, m, c, z0, zi, r, d=.03): self.plano(m, self.arco(c, z0, zi, r), d)
        def anillo(self, m, c, zi, r, w, d, t0=0.0, t1=math.pi, k=1.0):
            n = SEG if t1 - t0 < 4 else SEG * 2
            q = lambda R_, i: (c + R_ * math.cos(t0 + (t1 - t0) * i / n), zi + k * R_ * math.sin(t0 + (t1 - t0) * i / n))
            for i in range(n):
                a, b, e, f = q(r, i), q(r + w, i), q(r + w, i + 1), q(r, i + 1)
                self.plano(m, [a, b, e, f], d)
                M.cara(m, [self.g(b[0], 0, b[1]), self.g(e[0], 0, e[1]), self.g(e[0], d, e[1]), self.g(b[0], d, b[1])])
                M.cara(m, [self.g(a[0], d, a[1]), self.g(f[0], d, f[1]), self.g(f[0], 0, f[1]), self.g(a[0], 0, a[1])])
        def pilastra(self, c, z0, z1, w=1.15, d=.32):
            if cerca:
                self.bloque('piedra', c - w / 2 - .14, c + w / 2 + .14, z0, z0 + 1.1, d + .14)
                for i, (h, x) in enumerate(((.3, .06), (.25, .14), (.2, .24))):
                    self.bloque('coral', c - w / 2 - x, c + w / 2 + x, z1 - .75 + i * .25, z1 - .75 + i * .25 + .25, d + x)
            self.bloque('coral', c - w / 2, c + w / 2, z0, z1, d)
        def cornisa(self, s0, s1, z, d=0.0, alto=1.3, esquina=False):   # esquina: solo dobla por un extremo, sin caras encimadas
            pasos = ((0, .3, .12), (.3, .5, .3), (.62, 1, .62)) if cerca else ((0, 1, .4),)
            for a, b, x in pasos:
                self.bloque('coral', s0 - (0 if esquina else x), s1 + x, z + a * alto, z + b * alto, d + x)
            if cerca:
                s = s0
                while s < s1:
                    self.bloque('coral', s, s + .2, z + .5 * alto, z + .62 * alto, d + .48); s += .45

    # Volúmenes de Catastro
    P = H['iglesia']
    M.prisma('cal', pl(P), -6, 12.6, 'teja')
    C, Z1, Z2, Z3 = 12.75, 12.2, 17.0, 20.6            # eje, cornisa principal, cornisa del ático, vértice del frontón
    A0, A1 = C - 7.3, C + 7.3
    caja('cal', A0 + .4, A1 - .4, -56, 0, 10, Z2, 'teja')      # nave mayor con techo a dos aguas
    for lado in (-1, 1):
        e = C + lado * 7.5
        q = [(*R(e, -56), Z2 - .1), (*R(e, -.4), Z2 - .1), (*R(C, -.4), Z3 - .3), (*R(C, -56), Z3 - .3)]
        M.cara('teja', q if lado > 0 else q[::-1])
    M.cara('cal', [(*R(A0, -56), Z2), (*R(C, -56), Z3 - .3), (*R(A1, -56), Z2)])

    # Fachada principal. s va de oriente (izquierda de quien mira) a occidente.
    F = Muro((25.5, 0), (0, 0)); X = 25.5 - C
    for s in (X - 6.6, X - 3.95, X + 3.95, X + 6.6):
        F.pilastra(s, 0, Z1)
        F.pilastra(s, Z1 + 1.3, Z2 - .1, 1.05, .25)
    F.cornisa(.1, 25.4, Z1)
    F.bloque('cal', X - 7.2, X + 7.2, Z1, Z2, .06, -.6)
    F.cornisa(X - 7.2, X + 7.2, Z2 - .5, alto=.8)
    F.plano('cal', [(X - 7.4, Z2 + .2), (X + 7.4, Z2 + .2), (X, Z3)], .1)
    for sg in (-1, 1):                                  # cornisas inclinadas del frontón
        for w0, w1, d in (((0, .35, .35), (.35, .75, .7)) if cerca else ((0, .7, .6),)):
            a, b = (X + sg * 8.0, Z2 + .15), (X, Z3 + .1)
            q = [(a[0], a[1] + w0), (b[0], b[1] + w0), (b[0], b[1] + w1), (a[0], a[1] + w1)]
            if sg > 0: q = q[::-1]
            F.plano('coral', q, d)
            for i in (0, 2):
                m, n = q[i], q[i + 1]
                M.cara('coral', [F.g(m[0], -.5, m[1]), F.g(n[0], -.5, n[1]), F.g(n[0], d, n[1]), F.g(m[0], d, m[1])])
    F.vano('hueco', X, Z1 + 1.7, Z1 + 3.4, .75, .1); F.anillo('coral', X, Z1 + 3.4, .8, .3, .22)
    # Portada: arco grande, fondo, nichos, óvalo con escudo y puerta de piedra
    F.vano('adentro', X, 0, 7.6, 2.95, .02); F.anillo('cal', X, 7.6, 2.75, .55, .22); F.anillo('coral', X, 7.6, 3.3, .2, .3)
    for s in (X - 3.05, X + 3.05): F.bloque('coral', s - .3, s + .3, 0, 7.2, .24); F.bloque('coral', s - .42, s + .42, 7.2, 7.6, .38)
    F.bloque('piedra', X - 2.1, X + 2.1, 0, 5.6, .3); F.bloque('piedra', X - 2.4, X + 2.4, 5.6, 6.1, .6)
    F.plano('puerta', [(X - 1.35, 0), (X + 1.35, 0), (X + 1.35, 4.6), (X - 1.35, 4.6)], .33)
    F.anillo('coral', X, 8.5, .72, .16, .16, 0, 2 * math.pi, 1.3)
    F.plano('hueco', [(X + .72 * math.cos(2 * math.pi * i / 16), 8.5 + .94 * math.sin(2 * math.pi * i / 16)) for i in range(16)], .06)
    if cerca:
        F.plano('piedra', [(X - .35, 8.0), (X, 7.8), (X + .35, 8.0), (X + .38, 8.7), (X + .25, 9.1), (X - .25, 9.1), (X - .38, 8.7)], .2)
    for s in (X - 1.65, X + 1.65):
        F.vano('adentro', s, 6.5, 8.0, .42, .05); F.vano('cal', s, 6.6, 8.0, .3, .08); F.anillo('coral', s, 8.0, .42, .14, .14)
    for s in (X - 5.28, X + 5.28):                      # nichos entre pilastras
        for z in (2.0, 5.4, 8.8):
            F.vano('adentro', s, z, z + 1.5, .5, .05); F.anillo('cal', s, z + 1.5, .5, .14, .12)
            F.bloque('piedra', s - .6, s + .6, z - .2, z, .2)
    for s in (2.9, 25.5 - 2.9):                         # calles laterales
        F.vano('adentro', s, 0, 4.6, 2.0, .02); F.anillo('coral', s, 4.6, 2.0, .28, .2)
        F.bloque('piedra', s - 1.2, s + 1.2, 0, 3.6, .22); F.plano('puerta', [(s - .85, 0), (s + .85, 0), (s + .85, 3.1), (s - .85, 3.1)], .25)
        F.plano('hueco', [(s - .45, 4.3), (s + .45, 4.3), (s + .45, 5.6), (s - .45, 5.6)], .06)
        F.bloque('coral', s - 2.6, s + 2.6, 7.1, 7.45, .2)
        F.anillo('coral', s, 9.4, 1.7, .16, .14); F.plano('hueco', [(s - .5, 8.6), (s + .5, 8.6), (s + .5, 10), (s - .5, 10)], .06)
    # Espadaña pequeña sobre la esquina oriental del ático
    caja('cal', 18.6, 19.8, -1.6, -.4, Z2, Z2 + 2.2); caja('coral', 18.45, 19.95, -1.75, -.25, Z2 + 2.2, Z2 + 2.5); caja('cal', 18.9, 19.5, -1.3, -.7, Z2 + 2.5, Z2 + 3.3)

    # Alas del atrio
    for n, z in (('ala_occidental', 10.4), ('ala_oriental', 9.5)):
        p = H[n]; q = pl(p); q = q if area(q) > 0 else q[::-1]
        M.prisma('cal', q, -6, z, 'teja')
        inv = lambda x, y: (x * math.cos(-G) - y * math.sin(-G), x * math.sin(-G) + y * math.cos(-G))
        for i in range(len(q)):
            a, b = inv(*q[i]), inv(*q[(i + 1) % len(q)])
            if max(a[1], b[1]) < .3: continue
            W = Muro(a, b)
            if W.L < 3: continue
            W.cornisa(0, W.L, z - .3, alto=.9, esquina=True)
            n_ = max(2, round(W.L / 4.6) + 1)
            for k in range(n_): W.pilastra(.7 + k * (W.L - 1.4) / (n_ - 1), 0, z - .3, 1.1, .25)
            for k in range(n_ - 1):
                s = .7 + (k + .5) * (W.L - 1.4) / (n_ - 1)
                W.anillo('coral', s, 4.2, 1.15, .22, .16); W.vano('adentro', s, 1.2, 4.2, 1.1, .03)

    # Torre del reloj: planta de Catastro (unos 5,2 por 5,3 m)
    T = H['torre']; u0, u1 = min(p[0] for p in T), max(p[0] for p in T); v0, v1 = min(p[1] for p in T), max(p[1] for p in T)
    u1 = max(u1, u0 + 6); v0 = min(v0, v1 - 6); ZT = 26.0
    caja('cal', u0, u1, v0, v1, -6, ZT, 'teja')
    for a, b in (((u1, v1), (u0, v1)), ((u0, v1), (u0, v0)), ((u0, v0), (u1, v0)), ((u1, v0), (u1, v1))):
        W = Muro(a, b); m = W.L / 2
        W.cornisa(0, W.L, 16.2, alto=.7, esquina=True); W.cornisa(0, W.L, ZT - .9, alto=1.2, esquina=True)
        for s in (.75, m - 1.65, m + 1.65, W.L - .75): W.pilastra(s, 16.9, ZT - .9, .62, .2)
        W.vano('hueco', m, 18.6, 21.6, .85, .04); W.anillo('coral', m, 21.6, .85, .26, .18)
        n = 20 if cerca else 10
        W.plano('reloj', [(m + .95 * math.cos(2 * math.pi * i / n), 23.7 + .95 * math.sin(2 * math.pi * i / n)) for i in range(n)], .32)
        W.anillo('hierro', m, 23.7, .92, .1, .34, 0, 2 * math.pi)
        if cerca: W.plano('hierro', [(m - .05, 23.6), (m + .05, 23.6), (m + .05, 24.4), (m - .05, 24.4)], .35); W.plano('hierro', [(m, 23.64), (m + .5, 23.95), (m + .47, 24.02), (m - .03, 23.72)], .35)

    def revolucion(m, u, v, perfil, n, costillas=None, giro=0.0):
        for i in range(n):
            t0, t1 = giro + 2 * math.pi * i / n, giro + 2 * math.pi * (i + 1) / n
            for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
                q = [(*R(u + r0 * math.cos(t0), v + r0 * math.sin(t0)), z0), (*R(u + r0 * math.cos(t1), v + r0 * math.sin(t1)), z0),
                     (*R(u + r1 * math.cos(t1), v + r1 * math.sin(t1)), z1), (*R(u + r1 * math.cos(t0), v + r1 * math.sin(t0)), z1)]
                M.cara(m, q[:2] + q[2:3] if r1 < .01 else q)
        if costillas:
            for i in range(n if n <= 8 else 8):
                t = giro + 2 * math.pi * i / (n if n <= 8 else 8)
                for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
                    lados = [(r0 + .1, z0, -.13), (r0 + .1, z0, .13), (r1 + .1, z1, .13), (r1 + .1, z1, -.13)]
                    M.cara(costillas, [(*R(u + r * math.cos(t) - x * math.sin(t), v + r * math.sin(t) + x * math.cos(t)), z + .05) for r, z, x in lados])

    tu, tv = (u0 + u1) / 2, (v0 + v1) / 2                # chapitel ochavado de curva doble
    revolucion('coral', tu, tv, [(3.1, ZT + .3), (2.7, ZT + 1.0), (1.75, ZT + 2.2), (.9, ZT + 3.4), (.35, ZT + 4.3), (.2, ZT + 4.7), (0, ZT + 4.9)], 8, 'cal' if cerca else None, math.pi / 8)
    for w, h0, h1 in ((.05, 4.7, 7.0),): caja('hierro', tu - w, tu + w, tv - w, tv + w, ZT + h0, ZT + h1)
    caja('hierro', tu - .5, tu + .5, tv - .05, tv + .05, ZT + 6.0, ZT + 6.12)
    # Cúpula: tambor coral con vanos, casquete y linterna. Lugar y medidas supuestos.
    cu, cv, N = C, -37.0, 24 if cerca else 12
    caja('cal', cu - 6.6, cu + 6.6, cv - 6.6, cv + 6.6, 10, 18.6, 'teja')
    revolucion('coral', cu, cv, [(5.9, 18.5), (5.9, 22.6), (6.4, 22.7), (6.4, 23.2), (5.7, 23.3)], N)
    for i in range(8):
        t = 2 * math.pi * (i + .5) / 8; r = 5.96
        a, b = [(cu + r * math.cos(t + s * .2), cv + r * math.sin(t + s * .2)) for s in (-1, 1)]
        W = Muro(a, b); W.vano('hueco', W.L / 2, 19.4, 21.2, .6, .05); W.anillo('cal', W.L / 2, 21.2, .6, .22, .12)
    revolucion('teja', cu, cv, [(5.7 * math.cos(x), 23.3 + 4.6 * math.sin(x)) for x in [math.pi / 2 * k / 7 * .9 for k in range(8)]], N, 'coral' if cerca else None)
    revolucion('cal', cu, cv, [(1.0, 27.6), (1.0, 29.6), (1.25, 29.7), (1.1, 29.9), (.5, 30.6), (0, 30.9)], 12 if cerca else 8)
    return M
