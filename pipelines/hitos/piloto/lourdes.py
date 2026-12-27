"""Basílica de Nuestra Señora de Lourdes. Planta: Catastro. Fachada y torre: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, dos_aguas, barra

PROCEDENCIA = ('MEDIDO: planta de la basílica, torre de 12,6 m de frente que sale 8,4 m, frente total de 31 m, costados salientes y ábside redondo, Catastro Bogotá. '
               'DEDUCIDO: vanos, arquivoltas, gabletes, pináculos y alturas de la fachada por proporción con ese frente en «Chapinero lourdes.JPG» y «2019 Bogotá - Nuestra Señora de Lourdes.jpg»; costado de la torre en «Bogotá Iglesia de Lourdes.JPG». '
               'SUPUESTO: alturas y ventanas de las naves, brazos, ábside y cubiertas, que ninguna foto muestra completos.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 46.1, 'altura_tipo': 'deducida'}
HUELLAS = [533273]
FOTOS = ['Chapinero lourdes.JPG', '2019 Bogotá - Nuestra Señora de Lourdes.jpg', 'Basílica de Ntra Sra de Lourdes - detalle torre.jpg', 'Bogotá Iglesia de Lourdes.JPG']
ORIGEN = (-74.0625, 4.64944)
COLORES = {'piedra': ((210, 182, 134), .9, 0), 'piedra-clara': ((218, 202, 164), .9, 0), 'piedra-cornisa': ((136, 120, 96), .95, 0), 'piedra-fondo': ((196, 176, 138), .95, 0), 'madera': ((138, 72, 38), .7, 0),
           'vidrio': ((40, 46, 62), .25, 0), 'cal': ((236, 234, 226), .8, 0), 'hierro': ((32, 32, 36), .6, .4), 'teja': ((134, 92, 74), .95, 0), 'concreto': ((150, 146, 140), .95, 0)}
E = Marco(-27.15, 16.245, -99.5)          # u a la derecha de quien mira la fachada, v hacia adentro
G = .8                                    # piso de la iglesia sobre el andén
cam = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(cam(-2, -44, 1.7), cam(0, 2, 21), 27), (cam(48, -44, 46), cam(0, 20, 14), 34), (cam(-15, -19, 1.7), cam(0, 5, 21), 21)]
SOL = -60


class Muro(Muro):
    """Igual que el común, sin caras escondidas contra el muro; en la versión liviana tampoco lleva la cara de abajo."""
    fino = True

    def bloque(self, m, s0, s1, z0, z1, d, d0=0.0):
        g = self.g
        self.M.cara(m, [g(s0, d, z0), g(s1, d, z0), g(s1, d, z1), g(s0, d, z1)])
        self.M.cara(m, [g(s0, d0, z0), g(s0, d, z0), g(s0, d, z1), g(s0, d0, z1)])
        self.M.cara(m, [g(s1, d, z0), g(s1, d0, z0), g(s1, d0, z1), g(s1, d, z1)])
        self.M.cara(m, [g(s0, d, z1), g(s1, d, z1), g(s1, d0, z1), g(s0, d0, z1)])
        if self.fino: self.M.cara(m, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d, z0), g(s0, d, z0)])
        if d0: self.M.cara(m, [g(s1, d0, z0), g(s0, d0, z0), g(s0, d0, z1), g(s1, d0, z1)])

    def anillo(self, m, c, zi, r, w, d, t0=0.0, t1=math.pi, k=1.0):
        if self.fino: return super().anillo(m, c, zi, r, w, d, t0, t1, k)
        n = self.seg * (2 if t1 - t0 > 4 else 1); q = lambda x, i: (c + x * math.cos(t0 + (t1 - t0) * i / n), zi + k * x * math.sin(t0 + (t1 - t0) * i / n))
        for i in range(n):
            a, b, e, f = q(r, i), q(r + w, i), q(r + w, i + 1), q(r, i + 1)
            self.plano(m, [a, b, e, f], d); self.M.cara(m, [self.g(b[0], 0, b[1]), self.g(e[0], 0, e[1]), self.g(e[0], d, e[1]), self.g(b[0], d, b[1])])


def extrude(M, W, m, pts, d0, d1, canto=None, atras=False):
    """Perfil cerrado (s, z), antihorario visto de frente, con canto."""
    M.cara(m, [W.g(s, d1, z) for s, z in pts])
    if atras: M.cara(m, [W.g(s, d0, z) for s, z in pts[::-1]])
    for a, b in zip(pts, pts[1:] + pts[:1]):
        M.cara(canto or m, [W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d1, b[1]), W.g(a[0], d1, a[1])])


def paso(M, W, m, s0, s1, z0, z1, c, zi, r, d0, d1, lados=True):
    """Muro atravesado por un arco."""
    n = W.seg
    arco = [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    borde = [(c + r, z0)] + arco + [(c - r, z0)]
    for d, sg in ((d1, 1), (d0, -1)):
        for q in ([(s0, z0), (c - r, z0), (c - r, zi), (c - r, z1), (s0, z1)], [(c + r, z0), (s1, z0), (s1, z1), (c + r, z1), (c + r, zi)], [(c - r, z1)] + arco[::-1] + [(c + r, z1)]):
            M.cara(m, [W.g(s, d, z) for s, z in q[::sg]])
    for a, b in zip(borde, borde[1:]):
        M.cara(m, [W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d1, b[1]), W.g(a[0], d1, a[1])][::-1])
    if lados:
        for s, x in ((s0, 1), (s1, -1)):
            M.cara(m, [W.g(s, d1, z0), W.g(s, d1, z1), W.g(s, d0, z1), W.g(s, d0, z0)][::x])
        M.cara(m, [W.g(s0, d1, z1), W.g(s1, d1, z1), W.g(s1, d0, z1), W.g(s0, d0, z1)])


class Piso(Malla):
    """Malla cuyas alturas se cuentan desde el piso de la iglesia."""
    def cara(self, m, pts): super().cara(m, [(x, y, z + G) for x, y, z in pts])


def apuntado(c, zi, r, e, n):
    """Arco apuntado de derecha a izquierda; e = cuánto pasa el centro del eje (arcos concéntricos)."""
    t = math.acos(e / (r + e)); d = [(-e + (r + e) * math.cos(t * i / n), (r + e) * math.sin(t * i / n)) for i in range(n + 1)]
    return [(c + a, zi + b) for a, b in d] + [(c - a, zi + b) for a, b in d[-2::-1]]


def orden(M, W, m, c, z0, zi, r0, r1, e, d0, d1, n, fuera=False):
    """Una arquivolta con sus jambas: cara de frente y canto interior (y exterior si resalta)."""
    I = [(c + r0, z0)] + apuntado(c, zi, r0, e, n) + [(c - r0, z0)]; O = [(c + r1, z0)] + apuntado(c, zi, r1, e, n) + [(c - r1, z0)]; g = W.g
    for i in range(len(I) - 1):
        a, b, p, q = I[i], I[i + 1], O[i], O[i + 1]
        M.cara(m, [g(a[0], d1, a[1]), g(p[0], d1, p[1]), g(q[0], d1, q[1]), g(b[0], d1, b[1])])
        M.cara(m, [g(a[0], d0, a[1]), g(a[0], d1, a[1]), g(b[0], d1, b[1]), g(b[0], d0, b[1])])
        if fuera: M.cara(m, [g(p[0], d1, p[1]), g(p[0], d0, p[1]), g(q[0], d0, q[1]), g(q[0], d1, q[1])])


def placa(M, W, m, s0, s1, z0, techo, d0, d1, c=0, zh=0, zi=0, r=0, e=1, n=4, atras=False):
    """Paño entre z0 y el perfil techo [(s, z), ...], con un hueco apuntado desde zh. Lleva cantos arriba y a los lados."""
    A = apuntado(c, zi, r, e, n)[::-1] if r else []
    alto = lambda P, s: next((a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0]) for a, b in zip(P, P[1:]) if a[0] - 1e-9 <= s <= b[0] + 1e-9 and b[0] > a[0]), P[-1][1])
    S = sorted({round(s, 5) for s in [s0, s1] + [p[0] for p in techo] + [p[0] for p in A] if s0 - 1e-6 <= s <= s1 + 1e-6}); g = W.g
    for a, b in zip(S, S[1:]):
        ta, tb, h = alto(techo, a), alto(techo, b), bool(r) and c - r - 1e-6 <= a and b <= c + r + 1e-6
        ba, bb = (alto(A, a), alto(A, b)) if h else (z0, z0)
        for d in ((d1, d0) if atras else (d1,)):
            q = [g(a, d, ba), g(b, d, bb), g(b, d, tb), g(a, d, ta)]; M.cara(m, q if d == d1 else q[::-1])
            if h and zh > z0: q = [g(a, d, z0), g(b, d, z0), g(b, d, zh), g(a, d, zh)]; M.cara(m, q if d == d1 else q[::-1])
        M.cara(m, [g(a, d1, ta), g(b, d1, tb), g(b, d0, tb), g(a, d0, ta)])
    for s, k in ((s0, 1), (s1, -1)): M.cara(m, [g(s, d0, z0), g(s, d1, z0), g(s, d1, alto(techo, s)), g(s, d0, alto(techo, s))][::k])


def banda(M, W, m, P, w, d0, d1):
    """Moldura de ancho w que sigue una línea quebrada (s, z); el ancho va hacia la izquierda del recorrido."""
    N = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; L = math.dist(a, b); N.append((P[i][0] - (b[1] - a[1]) / L * w, P[i][1] + (b[0] - a[0]) / L * w))
    g = W.g
    for a, b, p, q in zip(P, P[1:], N, N[1:]):
        M.cara(m, [g(*[a[0], d1, a[1]]), g(b[0], d1, b[1]), g(q[0], d1, q[1]), g(p[0], d1, p[1])])
        M.cara(m, [g(p[0], d1, p[1]), g(q[0], d1, q[1]), g(q[0], d0, q[1]), g(p[0], d0, p[1])])
        M.cara(m, [g(a[0], d0, a[1]), g(b[0], d0, b[1]), g(b[0], d1, b[1]), g(a[0], d1, a[1])])


def pinaculo(M, u, v, a, z0, z1, z2, cerca, m='piedra-clara'):
    """Fuste con nicho y gablete en las cuatro caras, y aguja con ganchos. a = medio ancho."""
    R = E.rect(u - a, u + a, v - a, v + a); h = a * 1.7; x, y = E(u, v)
    M.prisma(m, R, z0, z1)
    b = a * .8; Q = E.rect(u - b, u + b, v - b, v + b)
    for i in range(4): M.cara(m, [(*Q[i], z1 - .02), (*Q[(i + 1) % 4], z1 - .02), (x, y, z2)])
    P = R if (R[1][0] - R[0][0]) * (R[2][1] - R[1][1]) - (R[1][1] - R[0][1]) * (R[2][0] - R[1][0]) > 0 else R[::-1]
    for i in range(4):
        W = Muro(M, P[i], P[(i + 1) % 4], 4); L = W.L
        if cerca:
            extrude(M, W, m, [(-.06, z1 - .1), (L + .06, z1 - .1), (L / 2, z1 + h)], -a * .7, .07)
            orden(M, W, 'piedra-cornisa', L / 2, z0 + .3, z1 - a * 1.0, a * .42, a * .58, a * .5, 0, .06, 2); W.plano('piedra-fondo', [(L / 2 - a * .42, z0 + .3), (L / 2 + a * .42, z0 + .3)] + apuntado(L / 2, z1 - a, a * .42, a * .5, 2), .03)
        else: W.plano(m, [(0, z1), (L, z1), (L / 2, z1 + h)], 0)
    if cerca:                                                 # ganchos en las cuatro aristas y remate
        n = max(3, int((z2 - z1 - h * .5) / (a * .86)))
        for q in Q:
            for k in range(1, n):
                t = .22 + .7 * k / n; r = a * .2 * (1.25 - t * .6); p = (q[0] + (x - q[0]) * t, q[1] + (y - q[1]) * t, z1 + (z2 - z1) * t); L = math.dist(q, (x, y)); o = ((q[0] - x) / L, (q[1] - y) / L); w = (-o[1], o[0])
                f = [(p[0] + w[0] * r, p[1] + w[1] * r, p[2] - r * .4), (p[0] - w[0] * r, p[1] - w[1] * r, p[2] - r * .4), (p[0], p[1], p[2] + r)]; s = (p[0] + o[0] * r * 1.8, p[1] + o[1] * r * 1.8, p[2] + r * .9)
                for i in range(3): M.cara('piedra-cornisa', [f[i], s, f[(i + 1) % 3]])
        r = a * .24; revolucion(M, 'piedra-cornisa', x, y, [(0, z2 - r * 2), (r, z2 - r), (0, z2 + r * .4)], 5)


def rosa(M, W, c, z, r, d, cerca, fondo='vidrio', m='piedra-cornisa', petalos=10):
    """Rosetón: aro con relieve, disco oscuro, radios y ojo central."""
    n = 20 if cerca else 8; P = lambda k, q: [(c + q * math.cos(2 * math.pi * i / k), z + q * math.sin(2 * math.pi * i / k)) for i in range(k)]
    W.plano(fondo, P(n, r), d); W.anillo(m, c, z, r, r * .2, d + .12, 0, 2 * math.pi)
    if not cerca: return
    W.anillo(m, c, z, r * .16, r * .12, d + .08, 0, 2 * math.pi)
    for k in range(petalos):
        t = 2 * math.pi * k / petalos; a, b = math.cos(t), math.sin(t); q = r * .035
        W.plano(m, [(c + a * r * .28 + b * q, z + b * r * .28 - a * q), (c + a * r + b * q, z + b * r - a * q), (c + a * r - b * q, z + b * r + a * q), (c + a * r * .28 - b * q, z + b * r * .28 + a * q)], d + .05)
        t += math.pi / petalos; a, b = math.cos(t), math.sin(t); W.plano(m, [(c + a * r * .8 + r * .11 * math.cos(i * math.pi / 2 + t), z + b * r * .8 + r * .11 * math.sin(i * math.pi / 2 + t)) for i in range(4)], d + .05)


def cruz(M, W, c, z, d, h, m='piedra-cornisa'):
    W.bloque(m, c - .2, c + .2, z - .1, z + .12, d + .2, d - .2); W.bloque(m, c - h * .07, c + h * .07, z, z + h, d + h * .07, d - h * .07)
    W.bloque(m, c - h * .3, c + h * .3, z + h * .55, z + h * .7, d + h * .06, d - h * .06)


def hacer(cerca=True):
    M = Piso('lourdes')
    SEG = 12 if cerca else 5; Muro.fino = cerca; n = 6 if cerca else 3
    R = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, E.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    W_ = lambda u0, v0, u1, v1: Muro(M, E(u0, v0), E(u1, v1), SEG)

    def portal(W, c, z0, zi, r0, r1, e, d0, d1, puerta, k):
        """Arquivoltas en degradé hasta el vano; k órdenes."""
        for i in range(k):
            a, b = r1 - (r1 - r0) * i / k, r1 - (r1 - r0) * (i + 1) / k; p = (d1 - d0 - .12) / k
            orden(M, W, 'piedra' if i % 2 else 'piedra-clara', c, z0, zi, b, a, e, d1 - p * (i + 1), d1 - p * i - .001, n)
        if cerca: W.bloque('piedra-cornisa', c - r1 + .06, c - r0, zi - .28, zi, d1 - .1, d0); W.bloque('piedra-cornisa', c + r0, c + r1 - .06, zi - .28, zi, d1 - .1, d0)
        A = apuntado(c, zi, r0, e, n)
        if puerta:
            W.plano('madera', [(c - r0, z0), (c + r0, z0)] + A, d0 + .04); zd = zi - .15
            W.bloque('madera', c - r0, c + r0, zd - .1, zd + .15, d0 + .12); r = r0 * .62
            rosa(M, W, c, zi + r * 1.12, r, d0 + .07, cerca, 'vidrio', 'madera', 8)
            if cerca:
                W.rect('hierro', c - .03, c + .03, z0, zd - .1, d0 + .06)
                for sg in (-1, 1):
                    for a, b in ((.06, .34), (.38, .66), (.7, .96)): W.bloque('madera', *sorted((c + sg * r0 * .12, c + sg * r0 * .9)), z0 + (zd - z0) * a, z0 + (zd - z0) * b, d0 + .1)
        else:
            W.plano('vidrio', [(c - r0, z0), (c + r0, z0)] + A, d0 + .04)
            if cerca:
                for x in (-r0 / 3, r0 / 3): W.rect('hierro', c + x - .02, c + x + .02, z0, zi + r0 * .9, d0 + .07)
                for j in range(1, 7): z = z0 + (zi + r0 - z0) * j / 7; W.rect('hierro', c - r0, c + r0, z - .02, z + .02, d0 + .07)

    def ciego(W, c, z0, zi, r, d=0):
        """Panel ciego apuntado en los contrafuertes."""
        if cerca: orden(M, W, 'piedra-cornisa', c, z0, zi, r, r + .07, r, d, d + .05, 3); W.plano('piedra-fondo', [(c - r, z0), (c + r, z0)] + apuntado(c, zi, r, r, 3), d + .02)

    # ---- plataforma y gradas
    for i in range(5 if cerca else 2): k = (4.2 - i * .7) if cerca else 3.6 - i * 1.6; M.prisma('concreto', [E(*p) for p in ((-15.4 - k, 14), (-15.4 - k, 5.9 - k), (-6.3 - k, -.1 - k), (6.3 + k, -.1 - k), (15.4 + k, 5.9 - k), (15.4 + k, 14))], -4, -.8 + (.16 if cerca else .4) * (i + 1) - .02)

    # ---- torre: planta en cruz con contrafuertes dobles en cada esquina
    CT = 6.3; giro = [lambda s, d: (s, CT - d), lambda s, d: (d, CT + s), lambda s, d: (-s, CT + d), lambda s, d: (-d, CT - s)]
    def planta(e, w=4.6):
        q = [(-5.1 - e, 5.1 + e), (-5.1 - e, 6.3 + e), (-3.5 + e, 6.3 + e), (-3.5 + e, 5.5 + e), (-2.65 + e, 5.5 + e), (-2.65 + e, w + e), (2.65 - e, w + e), (2.65 - e, 5.5 + e), (3.5 - e, 5.5 + e), (3.5 - e, 6.3 + e), (5.1 + e, 6.3 + e)]
        return [E(*f(*p)) for f in giro for p in q]
    M.prisma('piedra', planta(0), -3, 6.4); M.prisma('piedra', planta(-.12), 6.7, 11.8); M.prisma('piedra-clara', planta(-.18), 11.8, 19.3, 'concreto')
    if cerca: M.prisma('piedra', planta(.1), -3, .7); M.prisma('piedra-cornisa', planta(.12), 6.3, 6.45, base=True); M.prisma('piedra-cornisa', planta(.12), 19.1, 19.35, base=True)
    M.prisma('piedra-cornisa', planta(.28), 6.45, 6.8, base=True); M.prisma('piedra-cornisa', planta(.26), 19.35, 19.75, base=True)
    caras = [W_(-8, CT - 4.6, 8, CT - 4.6), W_(4.6, CT - 8, 4.6, CT + 8), None, W_(-4.6, CT + 8, -4.6, CT - 8)]; c = 8
    for i, W in enumerate(caras):
        if not W: continue
        k = 5 if cerca else 2; kk = k if i == 0 else (4 if cerca else 1)
        # portada con gablete
        placa(M, W, 'piedra', c - 2.68, c + 2.68, -.6, [(c - 2.68, 6.5), (c, 11.1), (c + 2.68, 6.5)], 0, 1.4, c, 0, 4.6, 2.5, 1.0, n)
        W.rect('piedra', c - 2.5, c + 2.5, -.5, 0, 1.2)
        portal(W, c, 0, 4.6, 1.47, 2.5, 1.0, .1, 1.38, True, kk)
        banda(M, W, 'piedra-cornisa', [(c - 2.85, 6.45), (c, 11.1)], .22, .6, 1.55); banda(M, W, 'piedra-cornisa', [(c, 11.1), (c + 2.85, 6.45)], .22, .6, 1.55)
        cruz(M, W, c, 11.35, 1.1, 1.4)
        # ventana alta con conopio
        placa(M, W, 'piedra-clara', c - 2.8, c + 2.8, 11.8, [(c - 2.8, 19.4), (c + 2.8, 19.4)], 0, .62, c, 11.8, 12.9, 1.95, 1.0, n)
        placa(M, W, 'piedra', c - 2.8, c - 1.95, 6.5, [(c - 2.8, 11.8), (c - 1.95, 11.8)], 0, .62); placa(M, W, 'piedra', c + 1.95, c + 2.8, 6.5, [(c + 1.95, 11.8), (c + 2.8, 11.8)], 0, .62)
        W.bloque('piedra', c - 1.95, c + 1.95, 6.5, 9.25, .61); portal(W, c, 9.2, 12.9, .75, 1.95, 1.0, .06, .6, False, kk)
        L = [(2.15, 12.3), (2.12, 13.2), (1.85, 14.2), (1.3, 15.2), (.7, 16.1), (.28, 16.9), (.06, 17.9)][::1 if cerca else 2]
        banda(M, W, 'piedra-clara', [(c + a, z) for a, z in L[::1]][::-1], .2, .55, .95); banda(M, W, 'piedra-clara', [(c - a, z) for a, z in L], .2, .55, .95)
        if cerca:
            for sg in (-1, 1):
                W.bloque('piedra-cornisa', c + sg * 2.24 - .2, c + sg * 2.24 + .2, 12.1, 12.35, 1.0, .5)
                for j in (1.05, 1.6, 2.15): ciego(W, c + sg * j, 15.9 if j > 1.2 else 16.6, 18.4, .17, .62)
        # gran gablete cóncavo con rosetón, delante del campanario
        G_ = [(2.65, 19.2), (1.75, 20.0), (1.15, 21.2), (.72, 22.8), (.45, 24.6), (.3, 26.2), (.3, 28.3)][::1 if cerca else 3]; T = [(c - a, z) for a, z in G_] + [(c + a, z) for a, z in G_[::-1]]
        extrude(M, W, 'piedra-clara', [T[0], T[-1]] + T[-2:0:-1], .05, .5, atras=True)
        m = len(G_); banda(M, W, 'piedra-cornisa', T[:m], .14, .0, .68); banda(M, W, 'piedra-cornisa', T[m:], .14, .0, .68)
        W.bloque('piedra-cornisa', c - .42, c + .42, 28.3, 28.6, .7, -.1); extrude(M, W, 'piedra-clara', [(c - .36, 28.6), (c + .36, 28.6), (c, 29.5)], -.1, .6, atras=True)
        rosa(M, W, c, 20.2, .85, .54, cerca)
    if cerca:
        for i, f in enumerate(giro):
            if i == 2: continue
            for sg in (-1, 1):
                a, b = f(sg * 4.3 - .8, 6.12), f(sg * 4.3 + .8, 6.12); W = W_(*a, *b); ciego(W, .8, 12.2, 17.9, .45)

    # ---- campanario octogonal abierto
    H, K = 4.25, 2.9; oct_ = lambda e: [E(*f(s, H + e)) for f in giro for s in (-K - e * .41, K + e * .41)]
    M.prisma('piedra-clara', oct_(.15), 19.6, 21.2); M.prisma('piedra-clara', oct_(0), 32.4, 33.4, base=True)
    for i, f in enumerate(giro):
        W = W_(*f(-K, H), *f(K, H)); D = W_(*f(K, H), *giro[(i + 1) % 4](-K, H))
        for sg in (-1, 1):
            b = K + sg * 1.12; s0, s1 = sorted((K, K + sg * 2.9))
            placa(M, W, 'piedra-clara', s0, s1, 21.1, [(s0, 32.5), (s1, 32.5)], -.7, 0, b, 21.1, 30.2, .84, .5, n, True)
            for d1, r0, r1 in ((.14, .84, 1.02),) if cerca else (): orden(M, W, 'piedra-cornisa', b, 29.9, 30.2, r0, r1, .5, -.05, d1, n, True)
            for x in (-.84, .84): M.cara('piedra-clara', [W.g(b + x, -.7, 21.1), W.g(b + x, 0, 21.1), W.g(b + x, 0, 30.2), W.g(b + x, -.7, 30.2)][::1 if x > 0 else -1])
            # tracería: parteluz, dos lancetas y cuatrifolio
            for d, q in ((-.25, 1), (-.45, -1)): M.cara('piedra-clara', [W.g(s, d, z) for s, z in ([(b - .84, 29.9), (b + .84, 29.9)] + apuntado(b, 30.2, .84, .5, n))[::q]])
            M.cara('piedra-clara', [W.g(b - .84, -.45, 29.9), W.g(b + .84, -.45, 29.9), W.g(b + .84, -.25, 29.9), W.g(b - .84, -.25, 29.9)])
            if cerca:
                for x in (-.42, .42): W.plano('piedra-fondo', apuntado(b + x, 29.92, .3, .3, 3), -.22)
                for t in range(4): t = math.pi / 2 * t; W.plano('vidrio', [(b + .16 * math.cos(t) + .15 * math.cos(j * math.pi / 3), 30.78 + .16 * math.sin(t) + .15 * math.sin(j * math.pi / 3)) for j in range(6)], -.21)
                for x in (-.76, 0, .76): revolucion(M, 'piedra-clara', *W.l.p(b + x, -.35), [(.1, 21.1), (.085, 29.4), (.17, 29.9)], 6)
            W.bloque('piedra-clara', b - .84, b + .84, 21.15, 22.4, -.3, -.5)
        W.bloque('piedra-cornisa', K - .3, K + .3, 29.55, 29.95, .22)
        ciego(D, D.L / 2, 22, 30.6, .42); D.rect('piedra-clara', 0, D.L, 21.1, 32.5, 0)
        # reloj
        t = lambda r, k=16 if cerca else 8: [(K + r * math.cos(2 * math.pi * j / k), 32.55 + r * math.sin(2 * math.pi * j / k)) for j in range(k)]
        W.plano('cal', t(.72), .3); W.anillo('piedra-cornisa', K, 32.55, .72, .1, .38, 0, 2 * math.pi)
        if cerca:
            for j in range(12): a = math.pi * j / 6; W.plano('hierro', [(K + r * math.cos(a + o), 32.55 + r * math.sin(a + o)) for r, o in ((.5, -.05), (.66, -.05), (.66, .05), (.5, .05))], .33)
            W.plano('hierro', [(K - .03, 32.5), (K + .03, 32.5), (K + .02, 33.05), (K - .02, 33.05)], .35); W.plano('hierro', [(K, 32.52), (K, 32.58), (K - .36, 32.72), (K - .37, 32.68)], .36)
            for V in (W, D):                                  # friso de arquillos y canes
                q = max(2, round(V.L / .62))
                for j in range(q):
                    s = V.L * (j + .5) / q; V.bloque('piedra-cornisa', s - .13, s + .13, 33.7, 34.05, .5)
                    if V is D or abs(s - K) > 1.0: orden(M, V, 'piedra-clara', s, 32.55, 32.85, .17, .27, .15, 0, .16, 2, True)
    M.prisma('piedra-cornisa', oct_(.22), 33.35, 33.7, base=True); M.prisma('piedra-clara', oct_(.02), 33.65, 34.1); M.prisma('piedra-cornisa', oct_(.6), 34.05, 34.4, base=True); M.prisma('piedra-cornisa', oct_(.85), 34.4, 34.8, 'concreto', base=True)
    for a in (-1, 1):
        for b in (-1, 1): pinaculo(M, a * 3.45, CT + b * 3.45, .82, 34.7, 38.6, 45.3, cerca)
    for i, f in enumerate(giro):                              # baranda calada entre los pináculos
        W = W_(*f(-2.65, 3.75), *f(2.65, 3.75)); L = W.L
        for z0, z1, d in ((34.8, 35.1, .14), (36.9, 37.1, .12), (37.75, 37.95, .14)): W.bloque('piedra-clara', 0, L, z0, z1, d, -d); M.cara('piedra-clara', [W.g(0, -d, z0), W.g(0, -d, z1), W.g(L, -d, z1), W.g(L, -d, z0)])
        if cerca:
            W.seg = 4
            for k in range(8): s = L * (k + .5) / 8; revolucion(M, 'piedra-clara', *W.l.p(s, 0), [(.09, 35.1), (.08, 36.9)], 4); W.anillo('piedra-clara', s, 37.42, .2, .07, .05, 0, 2 * math.pi); W.bloque('piedra-cornisa', s - .07, s + .07, 37.95, 38.2, .07, -.07)
        else:
            for k in range(5): s = L * (k + .5) / 5; W.bloque('piedra-clara', s - .1, s + .1, 35.1, 37.8, .06, -.06)
    # pináculos escalonados sobre los contrafuertes
    for i, f in enumerate(giro):
        for sg in (-1, 1):
            pinaculo(M, *f(sg * 4.35, 5.55), .62, 19.7, 23.0, 26.9, cerca)
        if cerca: pinaculo(M, *f(3.0, 5.0), .3, 19.7, 22.4, 24.8, False); pinaculo(M, *f(-3.0, 5.0), .3, 19.7, 22.4, 24.8, False)
    for a in (-1, 1):
        for b in (-1, 1): pinaculo(M, a * 4.15, CT + b * 4.15, .66, 19.7, 27.2, 31.2, cerca)

    # ---- frentes de las naves laterales con gablete, y torrecillas de esquina
    for sg in (-1, 1):
        W = W_(*((-12.7, 9.2) if sg < 0 else (6.2, 9.2)), *((-6.2, 9.2) if sg < 0 else (12.7, 9.2))); c = 3.1 if sg < 0 else 3.4
        R('piedra', *sorted((sg * 6.0, sg * 15.3)), 9.2, 11, -3, 12.2)
        placa(M, W, 'piedra', 0, W.L, -.6, [(0, 6.5), (c - 2.4, 6.5), (c, 9.9), (c + 2.4, 6.5), (W.L, 6.5)], 0, .95, c, 0, 4.0, 2.3, .9, n)
        portal(W, c, 0, 4.0, 1.3, 2.3, .9, .08, .93, True, 5 if cerca else 2)
        placa(M, W, 'piedra', 0, W.L, 6.4, [(0, 12.4), (c - 2.9, 12.4), (c - .35, 18.6), (c + .35, 18.6), (c + 2.9, 12.4), (W.L, 12.4)], -.6, .6, c, 6.4, 11.4, 2.05, .8, n, True)
        for k in range(3 if cerca else 1): kk = 3 if cerca else 1; a, b = 2.05 - .75 * k / kk, 2.05 - .75 * (k + 1) / kk; orden(M, W, 'piedra-clara', c, 6.4, 11.4, b, a, .8, .55 - .5 * (k + 1) / kk, .58 - .5 * k / kk, n)
        W.plano('piedra-clara', [(c - 1.3, 6.4), (c + 1.3, 6.4)] + apuntado(c, 11.4, 1.3, .8, n), .06); W.anillo('piedra', c, 11.7, .55, .12, .16, 0, 2 * math.pi)
        W.plano('vidrio', [(c + .42 * math.cos(2 * math.pi * j / 12), 15.9 + .42 * math.sin(2 * math.pi * j / 12)) for j in range(12)], .64); W.anillo('piedra-cornisa', c, 15.9, .42, .14, .74, 0, 2 * math.pi)
        for a, b in (((c - 3.05, 12.35), (c - .35, 18.75)), ((c + .35, 18.75), (c + 3.05, 12.35))): banda(M, W, 'piedra-cornisa', [a, b], .2, -.65, .75)
        for a, b in (((c - 2.55, 6.45), (c, 9.95)), ((c, 9.95), (c + 2.55, 6.45))): banda(M, W, 'piedra-cornisa', [a, b], .2, .3, 1.08)
        if cerca:
            for k in range(7):
                for q in (-1, 1): s, z = c + q * (2.7 - .33 * k), 13.35 + .8 * k; W.bloque('piedra-cornisa', s - .1, s + .1, z, z + .24, .2, -.1)
        W.bloque('piedra-clara', c - .34, c + .34, 18.6, 19.5, .34, -.34); W.bloque('piedra-cornisa', c - .46, c + .46, 19.5, 19.7, .46, -.46); revolucion(M, 'piedra-cornisa', *W.l.p(c, 0), [(.12, 19.7), (.3, 20.1), (0, 20.6)], 6)
        cruz(M, W, c, 10.1, .8, 1.3)
        # torrecilla: contrafuertes escalonados en planta
        def cruz_(e): return [E(sg * a, v) for a, v in ((12.6 - e, 11), (12.6 - e, 7.6 - e), (13.7 - e, 7.6 - e), (13.7 - e, 6.45 - e), (15.3 + e, 6.45 - e), (15.3 + e, 11))]
        for m, e, z0, z1 in (('piedra', 0, -3, 6.2), ('piedra-cornisa', .2, 6.2, 6.5), ('piedra', -.1, 6.5, 12.0), ('piedra-cornisa', .1, 12.0, 12.3), ('piedra-clara', -.2, 12.3, 14.6), ('piedra-cornisa', .02, 14.6, 14.9)): M.prisma(m, cruz_(e), z0, z1, base=z0 > 0)
        for a, v, h, z1, z2 in ((14.5, 7.3, .6, 17.0, 20.0), (13.3, 8.5, .5, 17.0, 19.6), (14.6, 9.9, .55, 17.0, 19.8), (14.0, 8.7, .55, 19.2, 23.9)): pinaculo(M, sg * a, v, h, 14.8, z1, z2, cerca)

    # ---- naves, brazos, ábside y cubiertas (sobrios: sin foto completa)
    R('piedra', -15.1, 15.1, 11, 48.1, -3, 12.2); R('piedra-clara', -6.6, 6.6, 10.5, 48, 12, 18.4)
    dos_aguas(M, 'teja', E, -7.0, 7.0, 10.9, 48.3, 18.4, 4.4, 'piedra-clara', 'v')
    for sg in (-1, 1):
        q = [E(sg * a, v) for a, v in ((6.5, 11.05), (15.35, 11.05), (15.35, 48.2), (6.5, 48.2))]; z = (15.6, 12.3, 12.3, 15.6); t = [(*p, h) for p, h in zip(q, z)][::sg]; M.cara('teja', t)
        for v in (11.05, 48.2): M.cara('piedra', [(*E(sg * a, v), h) for a, h in ((6.5, 12.1), (15.35, 12.1), (15.35, 12.3), (6.5, 15.6))][::-sg if v > 20 else sg])
        W = W_(*((15.1, 11) if sg > 0 else (-15.1, 48)), *((15.1, 48) if sg > 0 else (-15.1, 11))); V = lambda v: v - 11 if sg > 0 else 48 - v
        W.bloque('piedra-cornisa', 0, W.L, 11.9, 12.2, .3); C = W_(*((6.6, 11) if sg > 0 else (-6.6, 48)), *((6.6, 48) if sg > 0 else (-6.6, 11))); C.bloque('piedra-cornisa', 0, C.L, 18.1, 18.38, .3)
        for k in range(4):
            v = 20.0 + 4.7 * k; s = V(v)
            if not cerca: W.plano('vidrio', [(s - .9, 3.2), (s + .9, 3.2)] + apuntado(s, 7.4, .9, .8, 3), .05)
            else: portal(W, s, 3.2, 7.4, .8, 1.3, .8, .02, .3, False, 2); placa(M, W, 'piedra', s - 1.5, s + 1.5, 3.0, [(s - 1.5, 9.6), (s + 1.5, 9.6)], 0, .3, s, 3.2, 7.4, 1.3, .8, n)
            C.plano('vidrio', [(s - .6, 15.7), (s + .6, 15.7)] + apuntado(s, 16.6, .6, .5, n), .04); cerca and orden(M, C, 'piedra-clara', s, 15.7, 16.6, .6, .78, .5, 0, .16, n, True)
            b = V(v + (2.35 if v < 34 else 2.2)); W.bloque('piedra', b - .45, b + .45, -3, 12.4, .6 if v < 34 else .3); u, w = E.inv(*W.l.p(b, 0)); pinaculo(M, sg * 15.0, w, .42, 12.35, 14.2, 16.6, cerca)
        # portada de costado
        v0, v1 = (12.7, 17.3) if sg > 0 else (14.1, 18.4); u = 18.9 if sg > 0 else 17.6; vm = (v0 + v1) / 2
        R('piedra', *sorted((sg * 15, sg * u)), v0, v1, -3, 8.0); dos_aguas(M, 'teja', E, *sorted((sg * 14.9, sg * u)), v0 - .15, v1 + .15, 8.0, 2.6, 'piedra', 'u')
        W = W_(*((u, v0) if sg > 0 else (-u, v1)), *((u, v1) if sg > 0 else (-u, v0))); W.plano('madera', [(W.L / 2 - 1.0, -.1), (W.L / 2 + 1.0, -.1)] + apuntado(W.L / 2, 3.6, 1.0, .8, n), .04); orden(M, W, 'piedra-clara', W.L / 2, -.1, 3.6, 1.0, 1.4, .8, 0, .2, n, True)
    R('piedra', 14.9, 22.5, 37.3, 48.1, -3, 11.0); dos_aguas(M, 'teja', E, 6.6, 22.8, 37.0, 48.4, 11.0, 5.0, 'piedra', 'u')
    W = W_(22.5, 37.3, 22.5, 48.1); c = W.L / 2; placa(M, W, 'piedra', c - 1.7, c + 1.7, 2.6, [(c - 1.7, 10.4), (c + 1.7, 10.4)], 0, .28, c, 3, 7, 1.45, .8, n); portal(W, c, 3, 7, .95, 1.45, .8, .02, .28, False, 2 if cerca else 1)
    x, y = E(-14.6, 43.1); a = 20 if cerca else 9; revolucion(M, 'piedra', x, y, [(5.2, -3), (5.2, 10)], a, E.g); revolucion(M, 'piedra-cornisa', x, y, [(5.2, 9.9), (5.45, 10), (5.45, 10.3)], a, E.g); revolucion(M, 'teja', x, y, [(5.6, 10.3), (0, 14.2)], a, E.g)
    return M
