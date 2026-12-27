"""Santuario de Monserrate. Planta: Catastro. Fachada, torre y costado de la ciudad: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, dos_aguas, barra, limpia, muros

PROCEDENCIA = ('MEDIDO: planta del santuario, frente de 24,1 m, saliente de la torre y el mirador y remate curvo del norte, Catastro Bogotá. '
               'DEDUCIDO: alturas y vanos del frente en «Iglesia Moserrate.jpg» y «Church at Monserrate.JPG»; torre, arcos, mirador y cubiertas del costado occidental en «2019 Bogotá - Iglesia de Monserrate» y «2017 Bogotá Basílica del Señor Caído de Monserrate». '
               'SUPUESTO: costado oriental, reparto interior de las cubiertas y pisos bajos del remate norte, que la vegetación tapa. También es supuesto el basamento de piedra que lo asienta en la ladera. No se modela la escalinata de la plaza.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 34.5, 'altura_tipo': 'deducida'}
HUELLAS = [575804]
FOTOS = ['Iglesia Moserrate.jpg', 'Church at Monserrate.JPG', '2019 Bogotá - Iglesia de Monserrate.jpg', '2017 Bogotá Basílica del Señor Caído de Monserrate.jpg']
SUELO_EN = [(-10, -20), (-5, -20), (-10, -25)]   # a media ladera: el basamento baja al frente y el remate norte no se entierra
OCULTAR_OSM = ['way/767942145', 'way/767942146', 'way/767942152', 'way/767942153', 'way/767942175', 'way/767942176', 'way/767942177']
ORIGEN = (-74.05542, 4.60563)
COLORES = {'cal': ((240, 238, 232), .9, 0), 'madera-roja': ((132, 52, 44), .75, 0), 'teja': ((142, 86, 66), .95, 0), 'piedra': ((206, 178, 128), .9, 0), 'piedra-zocalo': ((172, 156, 128), .95, 0),
           'madera': ((112, 66, 42), .7, 0), 'vidrio': ((44, 48, 56), .3, 0), 'hierro': ((40, 40, 44), .5, .5)}
PL = [tuple(p) for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'monserrate-huella.json')))['piezas'][0]['planta']]
E = Marco(-9.82, -42.15, -1.38)          # u hacia el oriente, v hacia el norte, desde el centro del frente
cam = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(cam(-1, -32, 1.2), cam(-.5, 0, 10.5), 21), (cam(-105, -4, 3), cam(-8, 33, 13), 38), (cam(-62, -42, 40), cam(-2, 26, 6), 34)]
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


def hacer(cerca=True):
    M = Malla('monserrate')
    SEG = 14 if cerca else 6; Muro.fino = cerca
    R = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, E.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    W_ = lambda u0, v0, u1, v1: Muro(M, E(u0, v0), E(u1, v1), SEG)
    def faldon(m, u0, v0, z0, u1, v1, z1, eje):
        """Techo de una sola agua entre dos bordes paralelos, con canto rojo."""
        q = [(u0, v0, z0), (u1, v0, z0), (u1, v1, z1), (u0, v1, z1)] if eje == 'v' else [(u0, v0, z0), (u1, v0, z1), (u1, v1, z1), (u0, v1, z0)]
        p = [(*E(a, b), c) for a, b, c in q]; M.cara(m, p); b = [(x, y, z - .22) for x, y, z in p]; M.cara('madera-roja', b[::-1])
        for i in range(4): j = (i + 1) % 4; M.cara('madera-roja', [b[i], b[j], p[j], p[i]])
    def ventana(W, c, z0, z1, a, rejas=2, m='piedra', d=.03):
        W.rect('vidrio', c - a, c + a, z0, z1, d)
        W.bloque(m, c - a - .15, c + a + .15, z0 - .18, z0, .16); W.bloque(m, c - a - .15, c + a + .15, z1, z1 + .18, .16)
        if cerca:
            for sg in (-1, 1): W.bloque(m, c + sg * (a + .07) - .07, c + sg * (a + .07) + .07, z0, z1, .12)
            for k in range(1, rejas): x = c - a + 2 * a * k / rejas; W.rect('madera-roja', x - .03, x + .03, z0, z1, d + .03)
            W.rect('madera-roja', c - a, c + a, (z0 + z1) / 2 - .03, (z0 + z1) / 2 + .03, d + .03)

    # ---- pórtico: muro con ventana, vano con dos pilares de piedra, muro corto; galería de tres arcos al occidente
    H, FV = 6.0, 7.2
    F = W_(-12.05, 0, 12.05, 0); L = F.L
    R('piedra-zocalo', -12.05, 12.05, 0, 17.5, -3, .02)
    for s0, s1, z0, z1 in ((0, 2.35, 0, H), (3.75, 5.2, 0, H), (2.35, 3.75, 0, 1.15), (2.35, 3.75, 3.7, H), (L - 1.7, L, 0, H)): F.bloque('cal', s0, s1, z0, z1, 0, -.6)
    F.bloque('cal', -.04, L + .04, H, 6.55, .04, -.64); F.bloque('madera-roja', -.3, L + .3, 6.55, 6.75, .45, -.6)
    F.bloque('piedra', 2.1, 4.0, 3.7, 3.95, .12); F.bloque('piedra', 2.1, 4.0, .95, 1.15, .15)
    for x in (2.35, 3.75): F.bloque('piedra', x - .1, x + .1, 1.15, 3.7, .08)
    F.bloque('piedra-zocalo', 0, 4.4, 0, .5, .06); F.bloque('piedra-zocalo', 4.4, 5.26, 0, 1.4, .1, -.66)
    for s in (10.7, 16.95): F.bloque('piedra', s - .62, s + .62, 0, H, .03, -1.2); cerca and [F.bloque('piedra-zocalo', s - .63, s + .63, z, z + .03, .045, -1.21) for z in (1.2, 2.4, 3.6, 4.8)]
    faldon('teja', -12.45, -.55, 6.72, 12.45, FV, 7.9, 'v')
    R('cal', -12, 12, .6, FV, H - .12, H - .02)
    if cerca:                                                # casetones del cielo raso
        for i in range(22):
            for j in range(6): u, v = -10.9 + i * 1.04, 1.2 + j * 1.0; M.cara('piedra-zocalo', [(*E(a, b), H - .15) for a, b in ((u - .34, v - .34), (u - .34, v + .34), (u + .34, v + .34), (u + .34, v - .34))])
    O = W_(-12.05, 17.5, -12.05, 0)
    for i, (a, b) in enumerate(((0, 6.5), (6.5, 10.7), (10.7, 17.5))): c = 4.5 + i * 4.2; paso(M, O, 'cal', a, b, 0, H + .55, c, 2.35, 1.45, -.6, 0, False)
    O.bloque('madera-roja', 0, O.L - .5, 6.4, 6.6, .4); W_(-12.05, 17.5, -12.05, 0)
    faldon('teja', -12.45, FV, 6.72, -8.9, 17.7, 7.6, 'u')
    S = W_(12.05, 0, 12.05, FV); paso(M, S, 'cal', 0, S.L, 0, H + .55, 3.4, 2.35, 1.45, -.6, 0, False)
    R('cal', 7.9, 12.05, FV, 17.5, -3, 6.5, 'teja')
    B = W_(-12, 17.3, -8.9, 17.3); B.rect('cal', 0, B.L, 0, 6.5, 0)
    # fondo del pórtico
    D = W_(-8.9, FV, 12.0, FV); X = 10.8
    D.bloque('piedra-zocalo', 0, D.L, 0, 1.25, .1)
    D.bloque('cal', X - 4.4, X + 4.4, 0, H - .1, .5); D.bloque('piedra', X - 4.45, X + 4.45, 0, 1.25, .56)
    D.bloque('cal', X - 2.4, X + 2.4, 0, 3.6, .7); D.rect('madera', X - 1.35, X + 1.35, 0, 3.0, .74); D.bloque('cal', X - 2.4, X - 1.35, 0, 3.3, 1.1, .5); D.bloque('cal', X + 1.35, X + 2.4, 0, 3.3, 1.1, .5); D.bloque('cal', X - 2.4, X + 2.4, 3.0, 3.6, 1.1, .5)
    for s in (X - 3.0, X + 3.0): D.rect('vidrio', s - .28, s + .28, 0, 2.2, .6)
    D.rect('vidrio', X - 6.8, X - 5.9, 2.4, 3.7, .03); D.rect('madera', X + 6.6, X + 8.2, 0, 2.2, .13)
    if cerca:
        for i in range(4):
            for j in range(4): D.bloque('madera', X - 1.2 + i * .62, X - .7 + i * .62, .2 + j * .7, .75 + j * .7, .8, .74)

    # ---- fachada alta: hastial con óculo, ventanal de cinco paños y hombro inclinado a la izquierda
    Z, ZV, A = 13.3, 15.3, 1.9
    R('cal', -4.1, 7.9, FV, 62, -3, 12.2)
    T = W_(-8.9, FV - .05, 7.9, FV - .05); X = 10.8
    perf = [(0, 6.4), (T.L, 6.4), (T.L, Z), (T.L - 2.1, Z), (X, ZV), (X - 3.9, Z), (4.8, Z), (4.8, 11.9), (2.6, 10.5), (0, 10.5)]
    extrude(M, T, 'cal', perf, -.8, .05, atras=True)
    def filete(a, b, d=.3):
        q = [a, b, (b[0], b[1] + .2), (a[0], a[1] + .2)]; extrude(M, T, 'madera-roja', q, -.9, d, atras=True)
    for a, b in (((4.7, Z), (X - 3.9, Z)), ((X - 3.9, Z), (X, ZV)), ((X, ZV), (T.L - 2.1, Z)), ((T.L - 2.1, Z), (T.L + .12, Z)), ((-.1, 10.5), (2.6, 10.5)), ((2.6, 10.5), (4.95, 11.95))): filete(a, b)
    T.anillo('madera-roja', X, 13.3, .42, .24, .16, 0, 2 * math.pi)
    T.plano('vidrio', [(X + .42 * math.cos(math.pi * k / 6), 13.3 + .42 * math.sin(math.pi * k / 6)) for k in range(12)], .08)
    T.rect('vidrio', X - 3.9, X + 3.9, 8.5, 10.6, .08); T.bloque('piedra', X - 4.1, X + 4.1, 10.6, 10.8, .25); T.bloque('piedra', X - 4.1, X + 4.1, 8.3, 8.5, .28)
    for k in range(6): c = X - 3.95 + k * 1.58; T.bloque('piedra', c - .16, c + .16, 8.5, 10.6, .22)
    if cerca:
        for k in range(5):
            for j in (1, 2): x = X - 3.95 + k * 1.58 + j * .527; T.rect('madera-roja', x - .025, x + .025, 8.5, 10.6, .11)
        for j in (1, 2, 3): T.rect('madera-roja', X - 3.9, X + 3.9, 8.5 + j * .52, 8.55 + j * .52, .12)
    n = 26 if cerca else 1                                   # alero de teja sobre el ventanal
    for k in range(n): a, w = X - 4.6 + 9.2 * k / n, 9.2 / n; extrude(M, T, 'teja', [(a, 11.15), (a + w * (.72 if n > 1 else 1), 11.15), (a + w * (.72 if n > 1 else 1), 11.45), (a, 11.45)], .05, .75)
    T.bloque('madera-roja', X - 4.6, X + 4.6, 11.0, 11.15, .65)

    # ---- nave, naves laterales y cuerpos del costado de la ciudad
    dos_aguas(M, 'teja', E, -4.5, 8.3, 8.05, 52, 12.15, 2.0, 'cal', 'v')
    R('cal', -8.9, -4.1, FV + .6, 60, -3, 8.2); faldon('teja', -9.3, FV + .8, 8.2, -4.1, 60, 9.5, 'u')
    R('cal', 7.9, 11.7, 17.5, 42.7, -3, 7.2); faldon('teja', 7.9, 17.5, 8.4, 12.1, 42.8, 7.2, 'u')
    N = W_(-4.1, 52, -4.1, 8); Q = W_(7.9, 8, 7.9, 52)
    for W in (N, Q):
        for s in (6, 31, 36, 40.6): ventana(W, s, 9.7, 11.3, .75)
        W.bloque('madera-roja', 0, W.L, 11.95, 12.12, .32)
    R('cal', -12.35, -8.9, 17.3, 25.6, -5, 4.7); faldon('teja', -12.7, 17.4, 4.7, -8.9, 25.6, 6.0, 'u')
    P = W_(-12.35, 25.4, -12.35, 17.4); ventana(P, 2.5, 1.2, 2.6, .5); ventana(P, 5.8, 1.2, 2.6, .5)
    # torre escalonada
    u0, v0, B_ = -12.8, 25.45, 5.8
    def cuerpo(h, z0, z1, m='cal'): c, k = u0 + B_ / 2, v0 + B_ / 2; R(m, c - h, c + h, k - h, k + h, z0, z1)
    cuerpo(2.9, -5, 21.0)
    for h, z0, z1, m in ((3.15, 21.0, 21.2, 'madera-roja'), (2.75, 21.2, 22.1, 'cal'), (2.92, 22.1, 22.25, 'madera-roja'), (2.45, 22.25, 24.4, 'cal'), (2.7, 24.4, 24.6, 'madera-roja'), (1.85, 24.6, 25.4, 'cal'), (1.65, 25.4, 28.2, 'cal'), (1.8, 28.2, 28.36, 'madera-roja')): cuerpo(h, z0, z1, m)
    x, y = E(u0 + B_ / 2, v0 + B_ / 2)
    revolucion(M, 'cal', x, y, [(1.5, 28.36), (1.35, 29.4)], 8, E.g + math.pi / 8); revolucion(M, 'madera-roja', x, y, [(1.5, 29.4), (1.5, 29.55), (1.2, 29.6)], 8, E.g + math.pi / 8)
    revolucion(M, 'cal', x, y, [(1.3, 29.58), (.75, 30.9), (0, 32.2)], 8, E.g + math.pi / 8)
    barra(M, 'hierro', (x, y, 32.0), (x, y, 34.5), .05); barra(M, 'hierro', (*E(u0 + B_ / 2 - .6, v0 + B_ / 2), 33.7), (*E(u0 + B_ / 2 + .6, v0 + B_ / 2), 33.7), .05)
    for h, tipo in ((2.9, 0), (2.45, 1), (1.65, 2)):
        c, k = u0 + B_ / 2, v0 + B_ / 2; q = [(c - h, k - h), (c + h, k - h), (c + h, k + h), (c - h, k + h)]
        for i in range(4):
            W = W_(*q[i], *q[(i + 1) % 4]); m = W.L / 2
            if tipo == 0:
                if i == 1: continue
                W.rect('madera-roja', m - .55, m + .55, 13.4, 15.2, .05); W.vano('vidrio', m, 15.35, 15.6, .55, .05); W.bloque('cal', m - .95, m + .95, 15.2, 15.38, .22); W.bloque('cal', m - .95, m + .95, 13.1, 13.4, .25)
                if cerca:
                    W.anillo('cal', m, 15.6, .55, .14, .12)
                    for sg in (-1, 1): W.bloque('cal', m + sg * .68 - .12, m + sg * .68 + .12, 13.4, 15.2, .14)
                    for z in range(6): W.rect('madera', m - .5, m + .5, 13.5 + z * .28, 13.6 + z * .28, .08)
            elif tipo == 1: W.vano('vidrio', m, 22.6, 23.0, .68, .05); cerca and W.anillo('cal', m, 23.0, .68, .14, .1)
            else: W.rect('vidrio', m - .28, m + .28, 26.4, 27.1, .05); W.bloque('cal', m - .42, m + .42, 26.25, 26.4, .1); W.bloque('cal', m - .42, m + .42, 27.1, 27.22, .1)
    # crucero alto y mirador volado
    R('cal', -8.5, 8.6, 31.2, 41, 5, 13.0); M_ = [(-8.8, 30.9), (8.9, 41.3)]
    dos_aguas(M, 'teja', E, -8.9, 9.0, 31.0, 41.3, 12.95, 1.5, 'cal', 'u'); W = W_(-8.5, 41, -8.5, 31.2); W.bloque('madera-roja', 0, W.L, 12.75, 12.93, .35)
    R('cal', -12.6, -8, 31.2, 39.5, -5, 5.2)
    R('cal', -13.7, -8, 28.2, 41.2, 5.2, 7.2)                # losa y antepecho
    R('vidrio', -13.3, -8, 28.6, 40.8, 7.2, 9.2); faldon('teja', -14.1, 27.8, 9.4, -8, 41.6, 10.3, 'u')
    W = W_(-13.5, 41, -13.5, 28.4)
    for k in range(6): s = .15 + k * (W.L - .3) / 5; W.bloque('madera-roja', s - .13, s + .13, 7.2, 9.3, .1, -.2)
    W.bloque('madera-roja', 0, W.L, 9.0, 9.25, .12, -.2)
    # ala norte y remate curvo sobre la ladera
    R('cal', -11.2, -8.9, 39.5, 60, -5, 4.3); faldon('teja', -11.8, 39.5, 4.3, -8.9, 60, 5.4, 'u')
    W = W_(-11.2, 60, -11.2, 39.5)
    for a, b in ((3, 6.5), (8.5, 14.5), (17, 20)): W.rect('vidrio', a, b, .9, 3.3, .04); W.bloque('cal', a - .2, b + .2, .2, .9, .5)
    c = E(0, 60); norte = [p for p in PL if E.inv(*p)[1] > 57 and p[0] < 5]
    base = [E(4.5, 55), *norte[::-1], E(-11.2, 55)] if norte[0][0] < norte[-1][0] else [E(4.5, 55), *norte, E(-11.2, 55)]
    base = limpia(sorted(set(base), key=lambda p: math.atan2(p[1] - E(-3, 62)[1], p[0] - E(-3, 62)[0])))
    cx, cy = E(-3, 60)
    esc = lambda k: [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in base]
    M.prisma('cal', esc(.98), -8, 3.0); M.prisma('vidrio', esc(.96), 3.0, 4.1); M.prisma('cal', esc(1.0), 4.1, 4.4, 'teja', base=True); M.prisma('cal', esc(1.03), 1.6, 2.9, base=True)
    M.prisma('cal', esc(.62), 4.4, 7.0); M.prisma('teja', esc(.67), 7.0, 7.25, base=True)
    for W in muros(M, esc(.98), SEG, 2.0): W.rect('vidrio', .15, W.L - .15, -2.6, -1.4, .04); W.bloque('cal', 0, W.L, -3.1, -2.8, .35)
    for W in muros(M, esc(.62), 8 if cerca else 4, 1.2):
        n = max(1, round(W.L / 1.1))
        for k in range(n): s = W.L * (k + .5) / n; W.vano('vidrio', s, 5.1, 6.0, .3, .04)
    M.prisma('piedra-zocalo', PL, -16, -.02)          # basamento sobre la ladera
    return M
