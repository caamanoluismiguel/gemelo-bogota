"""Basílica del Voto Nacional. Planta: Catastro. Fachada, torre del reloj y cúpula: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, dos_aguas, barra

PROCEDENCIA = ('MEDIDO: planta de la basílica, frente de 27 m, cuerpo de fachada de 5,5 m de fondo y crucero, Catastro Bogotá. '
               'DEDUCIDO: vanos, columnas y alturas de la fachada por proporción con ese frente en «Fachada principal 3c», «Panorámica 3» y «Basílica del Voto Nacional.JPG»; '
               'cúpula y linterna en «Cúpula exterior» y su altura frente a la torre en «Bogotá - Basílica del Voto Nacional.JPG». '
               'SUPUESTO: centro exacto de la cúpula sobre el crucero, muros laterales de la nave y costados que tapan los vecinos. Estatuas y escudos van como masa, sin rasgos.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 49.7, 'altura_tipo': 'deducida'}
HUELLAS = [657322]
FOTOS = ['Basílica del Voto Nacional - Fachada principal 3c.jpg', 'Basílica del Voto Nacional - Panorámica 3.jpg', 'Basílica del Voto Nacional - Cúpula exterior.jpg', 'Basílica del Voto Nacional - Fachada detalle 1c.jpg',
         'Basílica del Voto Nacional - Fachada principal 3f.jpg', 'Basílica del Voto Nacional.JPG', 'Bogotá - Basílica del Voto Nacional.JPG']
ORIGEN = (-74.08241, 4.60233)
COLORES = {'piedra': ((214, 192, 148), .9, 0), 'piedra-cornisa': ((172, 146, 108), .92, 0), 'piedra-rosa': ((198, 164, 134), .9, 0), 'cal': ((226, 215, 194), .9, 0), 'cal-amarilla': ((224, 184, 92), .85, 0),
           'madera': ((106, 58, 44), .7, 0), 'vidrio': ((46, 52, 64), .25, 0), 'teja': ((146, 88, 66), .95, 0), 'pizarra': ((58, 58, 62), .5, .2), 'bronce': ((196, 126, 52), .5, .3)}
PZ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'voto-nacional-huella.json')))['piezas'][0]
E = Marco(28.45, -23.445, 51.67)        # u a lo largo de la fachada (derecha de quien mira), v hacia adentro
cam = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(cam(-3, -37, 1.7), cam(0, 0, 16.5), 26), (cam(62, -52, 48), cam(2, 30, 14), 34), (cam(16, -24, 1.7), cam(0, 2, 19), 28)]
SOL = 75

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


def escalon(M, W, m, tramos, z0, z1, e, fondo, lados=True):
    """Faja de cornisa que sigue los resaltos sin encimar caras. tramos = [(s0, s1, d), ...] seguidos; e = vuelo."""
    p = [(tramos[0][0] - e * lados, fondo), (tramos[0][0] - e * lados, tramos[0][2] + e)]
    for (a0, a1, d), (b0, b1, k) in zip(tramos, tramos[1:]):
        s = a1 - e if k > d else a1 + e
        p += [(s, d + e), (s, k + e)]
    p += [(tramos[-1][1] + e * lados, tramos[-1][2] + e), (tramos[-1][1] + e * lados, fondo)]
    M.prisma(m, [W.l.p(*q) for q in p], z0, z1, base=True)


def pliegue(M, m, x, y, perfil, n=12, hondo=.1, giro=0.0, fx=1.0):
    """Cuerpo de revolución con estrías o pliegues: un punto de cada dos entra. fx aplana en el eje perpendicular al giro."""
    def g(r, z, i):
        t, k = 2 * math.pi * (i % n) / n, r * (1 - hondo * (i % 2))
        a, b = k * math.cos(t) * fx, k * math.sin(t)
        return (x + a * math.cos(giro) - b * math.sin(giro), y + a * math.sin(giro) + b * math.cos(giro), z)
    for i in range(n):
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            q = [g(r0, z0, i), g(r0, z0, i + 1), g(r1, z1, i + 1), g(r1, z1, i)]
            M.cara(m, q[:3] if r1 < .01 else ([q[0], q[2], q[3]] if r0 < .01 else q))


def corintia(M, W, m, s, d, z0, z1, r, cerca, mc=None):
    """Columna estriada con basa y capitel de hojas."""
    x, y = W.l.p(s, d); h = r * 2.3
    if not cerca:
        revolucion(M, m, x, y, [(r, z0), (r * .86, z1 - h), (r * 1.45, z1)], 5); return
    revolucion(M, mc or m, x, y, [(r * 1.4, z0), (r * 1.4, z0 + r * .35), (r * 1.12, z0 + r * .7)], 12)
    pliegue(M, m, x, y, [(r * 1.04, z0 + r * .7), (r * .86, z1 - h)], 24, .1)
    pliegue(M, mc or m, x, y, [(r * .92, z1 - h), (r * 1.2, z1 - h * .62), (r * .98, z1 - h * .58), (r * 1.36, z1 - h * .25), (r * 1.1, z1 - h * .2), (r * 1.6, z1 - r * .22)], 12, .16)
    W.bloque(mc or m, s - r * 1.35, s + r * 1.35, z1 - r * .22, z1, d + r * 1.35, d - r * 1.35)


def estriada(M, W, m, s, z0, z1, a, d, cerca, mc=None):
    """Pilastra estriada de medio ancho a, con basa y capitel."""
    h = a * 2.2
    W.bloque(m, s - a, s + a, z0, z1 - h * .9, d)
    if not cerca: W.bloque(mc or m, s - a * 1.3, s + a * 1.3, z1 - h * .9, z1, d + a * .4); return
    W.bloque(mc or m, s - a * 1.25, s + a * 1.25, z0, z0 + a * .6, d + a * .28)
    for k in (-.6, -.2, .2, .6): W.bloque(m, s + (k - .1) * a, s + (k + .1) * a, z0 + a * .9, z1 - h, d + .06)
    for i, (e, k) in enumerate(((.08, .1), (.2, .22), (.36, .4))): W.bloque(mc or m, s - a * (1 + e), s + a * (1 + e), z1 - h + h * .3 * i, z1 - h + h * (.3 * i + .26), d + a * k)
    W.bloque(mc or m, s - a * 1.45, s + a * 1.45, z1 - h * .12, z1, d + a * .5)


def figura(M, m, x, y, z, h, giro, cerca, brazo=0):
    """Figura de pie con túnica, sin rasgos: solo masa y pliegues. Mira hacia el giro (radianes)."""
    k = h / 2.2; n = 14 if cerca else 6
    P_ = [(.36, 0), (.3, .5), (.27, 1.0), (.25, 1.25), (.33, 1.6), (.3, 1.75), (.12, 1.86), (.1, 1.9)]
    pliegue(M, m, x, y, [(r * k, z + q * k) for r, q in (P_ if cerca else P_[::3] + [(.1, 1.9)])], n, .16 if cerca else 0, giro, .72)
    revolucion(M, m, x, y, [(.0, z + 1.86 * k), (.13 * k, z + 1.95 * k), (.14 * k, z + 2.06 * k), (.09 * k, z + 2.17 * k), (0, z + 2.2 * k)], 8 if cerca else 4)
    if not cerca: return
    f = lambda a, b, c: (x + (a * math.cos(giro) - b * math.sin(giro)) * k, y + (a * math.sin(giro) + b * math.cos(giro)) * k, z + c * k)
    for sg in (-1, 1):
        if brazo == sg: barra(M, m, f(0, sg * .3, 1.62), f(.15, sg * .55, 1.75), .09 * k, 5); barra(M, m, f(.15, sg * .55, 1.75), f(.25, sg * .62, 2.15), .065 * k, 5)
        else: barra(M, m, f(0, sg * .31, 1.6), f(.1, sg * .36, 1.2), .1 * k, 5); barra(M, m, f(.1, sg * .36, 1.2), f(.3, sg * .1, 1.32), .075 * k, 5)


def hacer(cerca=True):
    M = Malla('voto-nacional')
    SEG = 16 if cerca else 5; Muro.fino = cerca
    G = E.g - math.pi / 2                                    # rumbo hacia el que mira la fachada
    R = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, E.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    # Fachada: s = u + 13.5; d = 0 en el muro, las columnas salen hacia la plaza
    W = Muro(M, E(-13.5, 1.2), E(13.5, 1.2), SEG); X = 13.5; FO = -4.3
    Z1, Z2, Z3, Z4, Z5, Z6 = 2.6, 10.9, 13.0, 15.4, 21.6, 23.6      # zócalo, capitel, cornisa, ático, capitel alto, cornisa alta
    espejo = lambda s0, s1, sg: (X + min(sg * s0, sg * s1), X + max(sg * s0, sg * s1))

    # ---- cuerpo bajo
    R('piedra', -13.5, 13.5, 1.8, 5.5, -3, Z3)
    paso(M, W, 'piedra', X - 5.0, X + 5.0, 0, Z2, X, 6.9, 1.75, -.62, 0, False)
    W.vano('madera', X, 0, 6.9, 1.75, -.57); W.vano('vidrio', X, 6.95, 6.96, 1.5, -.5)
    for sg in (-1, 1):
        c = X + sg * 6.95
        paso(M, W, 'piedra', *espejo(5.0, 9.2, sg), 0, Z2, c, 6.9, 1.42, -.62, 0, False)
        W.rect('madera', c - 1.42, c + 1.42, 0, 6.6, -.55); W.vano('cal', c, 6.6, 6.9, 1.42, -.5)
        a, b = espejo(9.2, 13.5, sg); c = X + sg * 11.0      # calle de la ventana con balcón
        for s0, s1, z0, z1 in ((a, c - .72, 0, Z2), (c + .72, b, 0, Z2), (c - .72, c + .72, 0, 3.7), (c - .72, c + .72, 6.4, 8.7), (c - .72, c + .72, 10.1, Z2)): W.bloque('piedra', s0, s1, z0, z1, 0, -.62)
        W.rect('vidrio', c - .72, c + .72, 3.7, 6.4, -.4); W.rect('vidrio', c - .72, c + .72, 8.7, 10.1, -.4)
        W.bloque('piedra', c - 1.15, c + 1.15, 6.5, 7.0, .4); W.bloque('piedra-cornisa', c - 1.3, c + 1.3, 7.0, 7.25, .6)
        N = 8 if cerca else 4
        ar = [(c + 1.3 * math.cos(math.pi * i / N), 7.25 + .72 * math.sin(math.pi * i / N)) for i in range(N + 1)]
        extrude(M, W, 'piedra-cornisa', ar, 0, .5); extrude(M, W, 'piedra', [(c + (s - c) * .8, 7.27 + (z - 7.25) * .74) for s, z in ar], .4, .53)
        W.bloque('piedra', c - 1.25, c + 1.25, Z1, 2.85, .42); W.bloque('piedra', c - 1.25, c + 1.25, 3.55, 3.72, .42, .12)
        if cerca:
            pliegue(M, 'piedra-cornisa', *W.l.p(c, .55), [(.1, 7.7), (.3, 8.0), (.22, 8.35), (0, 8.5)], 8, .2)
            for k in range(6): x, y = W.l.p(c - .85 + k * .34, .28); revolucion(M, 'piedra', x, y, [(.06, 2.85), (.11, 3.05), (.05, 3.4), (.08, 3.55)], 6)
            for x in (c - .98, c + .98): corintia(M, W, 'piedra', x, .2, 3.72, 6.5, .15, True)
            for k in range(1, 5): W.rect('pizarra', c - .72 + k * .288 - .02, c - .72 + k * .288 + .02, 3.7, 6.4, -.36)
            for k in range(1, 6): W.rect('pizarra', c - .72, c + .72, 3.7 + k * .45 - .02, 3.7 + k * .45 + .02, -.34)
            for x0, x1, z0, z1 in ((c - .92, c - .72, 8.6, 10.2), (c + .72, c + .92, 8.6, 10.2), (c - 1.0, c + 1.0, 10.2, 10.4)): W.bloque('piedra', x0, x1, z0, z1, .12)
        # arco de la puerta lateral
        c = X + sg * 6.95
        for r, w, d in ((1.42, .22, .1), (1.64, .26, .2)) if cerca else ((1.42, .45, .16),): W.anillo('piedra', c, 6.9, r, w, d)
        for q in (-1, 1): W.bloque('piedra', min(c + q * 1.42, c + q * 1.9), max(c + q * 1.42, c + q * 1.9), 0, 6.6, .12); W.bloque('piedra-cornisa', min(c + q * 1.42, c + q * 2.0), max(c + q * 1.42, c + q * 2.0), 6.6, 6.9, .26)
        W.bloque('piedra-cornisa', c - .22, c + .22, 8.25, 9.1, .42)
        if cerca:                                            # puerta de tableros
            for q in (-1, 1):
                for z0, z1 in ((.4, 2.2), (2.5, 4.2), (4.5, 5.9)): W.bloque('madera', c + q * .7 - .5, c + q * .7 + .5, z0, z1, -.45, -.56); W.bloque('madera', c + q * .7 - .3, c + q * .7 + .3, z0 + .25, z1 - .25, -.4, -.46)
            W.bloque('madera', c - 1.42, c + 1.42, 6.2, 6.6, -.35, -.56)
    for r, w, d in ((1.75, .3, .12), (2.05, .3, .24)) if cerca else ((1.75, .55, .2),): W.anillo('piedra', X, 6.9, r, w, d)
    W.bloque('piedra-cornisa', X - .3, X + .3, 8.55, 9.75, .5)
    for q in (-1, 1):
        a, b = sorted((X + q * 1.78, X + q * 2.5)); W.bloque('piedra', a, b, 0, 1.6, .5); W.bloque('piedra-cornisa', a - .05, b + .05, 6.5, 6.9, .55)
        corintia(M, W, 'piedra', X + q * 2.15, .22, 1.6, 6.5, .24, cerca)
    if cerca:                                                # portón con tableros y abanico de vidrio
        W.bloque('madera', X - 1.75, X + 1.75, 6.4, 6.9, -.3, -.56); W.bloque('madera', X - .05, X + .05, 0, 6.4, -.42, -.56)
        for i in range(4):
            for j in range(5): W.bloque('madera', X - 1.6 + i * .82, X - .92 + i * .82, .35 + j * 1.22, 1.35 + j * 1.22, -.46, -.56)
        for i in range(1, 6): t = math.pi * i / 6; barra(M, 'madera', W.g(X, -.45, 6.96), W.g(X + 1.5 * math.cos(t), -.45, 6.96 + 1.5 * math.sin(t)), .04, 4)
        W.anillo('madera', X, 6.96, .75, .07, -.44)
    # zócalos y orden gigante
    COLS = ((3.1, 2.0), (4.25, 1.15))
    for sg in (-1, 1):
        for a, b, d in ((2.55, 3.7, 2.55), (3.7, 4.8, 1.75), (4.8, 5.5, .7), (8.55, 9.9, .7), (9.9, 12.0, .3), (12.0, 13.5, .7)):
            s0, s1 = espejo(a, b, sg); W.bloque('piedra', s0, s1, -3, Z1 - .25, d); W.bloque('piedra-cornisa', s0 - (.06 if d != .3 else 0), s1 + (.06 if d != .3 else 0), Z1 - .25, Z1, d + .1)
        for u, d in COLS: corintia(M, W, 'piedra', X + sg * u, d, Z1, Z2, .47, cerca, 'piedra-cornisa')
        for u in (5.05, 9.25, 12.85): estriada(M, W, 'piedra', X + sg * u, Z1, Z2, .5 if u > 6 else .4, .35, cerca, 'piedra-cornisa')
    for a, sg in ((-13.5, -1), (13.5, 1)):                   # costados del cuerpo de fachada
        S = Muro(M, *((E(-13.5, 5.5), E(-13.5, 1.2)) if sg < 0 else (E(13.5, 1.2), E(13.5, 5.5))), SEG)
        for s in (.65, S.L - .65): estriada(M, S, 'piedra', s, Z1, Z2, .5, .3, cerca, 'piedra-cornisa')
        S.bloque('piedra', 0, S.L, -3, Z1, .5); S.rect('vidrio', S.L / 2 - .6, S.L / 2 + .6, 3.7, 6.4, .04); S.rect('vidrio', S.L / 2 - .4, S.L / 2 + .4, 8.7, 10.0, .04)
        S.bloque('piedra-cornisa', S.L / 2 - 1.1, S.L / 2 + 1.1, 7.0, 7.3, .5)
        for q in (-1, 1): S.bloque('piedra', S.L / 2 + q * .85 - .15, S.L / 2 + q * .85 + .15, 3.2, 7.0, .3)
    # planta de resaltos: calles y columnas
    def resaltos(ext, borde):
        r = [(0, 1.0, .85)] if ext else []
        der = [(-13.5, -12.2, .5), (-12.2, -9.9, .12), (-9.9, -8.6, .5), (-8.6, -5.6, .12), (-5.6, -4.85, .6), (-4.85, -3.7, 1.75), (-3.7, -2.5, 2.6)] if ext else [(-9.75, -8.5, .5), (-8.5, -5.6, .12), (-5.6, -4.85, .6), (-4.85, -3.7, 1.45), (-3.7, -2.5, 2.2)]
        t = der + [(-2.5, 2.5, .3)] + [(-b, -a, d) for a, b, d in der[::-1]]
        return [(X + a, X + b, d) for a, b, d in t]
    def entablamento(t, z0, z1, fondo, m='piedra'):
        h = z1 - z0
        for a, b, e, mm in (((0, .22, .05, m), (.22, .5, 0, m), (.5, .6, .15, 'piedra-cornisa'), (.6, .72, .28, m), (.72, .87, .7, 'piedra-cornisa'), (.87, 1, .85, 'piedra-cornisa')) if cerca else ((0, .6, 0, m), (.6, 1, .75, 'piedra-cornisa'))):
            escalon(M, W, mm, t, z0 + a * h, z0 + b * h, e, fondo)
        if cerca:                                            # modillones bajo la cornisa
            for a, b, d in t:
                n = max(2, round((b - a) / .55))
                for k in range(n): s = a + (b - a) * (k + .5) / n; W.bloque(m, s - .1, s + .1, z0 + .61 * h, z0 + .72 * h, d + .6, d + .2)
    T1, T2 = resaltos(True, 0), resaltos(False, 0)
    entablamento(T1, Z2, Z3, FO)
    if cerca:
        for z, a in ((12.0, 2.2), (11.35, 1.6)): W.bloque('piedra-cornisa', X - a, X + a, z - .03, z + .03, .36)

    # ---- ático y cuerpo alto
    AT = [(a, b, d * .8 - .1) for a, b, d in T2]
    AN = [(0, 1.5, .35), (1.5, 3.75, -.1)] + AT[:] + [(23.25, 25.5, -.1), (25.5, 27.0, .35)]
    AN[2] = (3.75, 5.0, .35); AN[-3] = (22.0, 23.25, .35)
    escalon(M, W, 'piedra', AN, Z3, Z4 - .3 * cerca, 0, FO); cerca and escalon(M, W, 'piedra-cornisa', AN, Z4 - .3, Z4, .14, FO)
    R('cal', -9.5, 9.5, 1.8, 5.5, Z4 - .1, Z6 - .1); R('cal', -4.4, 4.4, 5.5, 7.2, 12, Z6 + .7)
    for sg in (-1, 1):
        c = X + sg * 6.95                                    # arcos ciegos
        paso(M, W, 'cal', *espejo(5.0, 9.5, sg), Z4, Z5, c, 18.6, 1.0, -.62, 0, False); W.vano('cal', c, Z4, 18.6, 1.0, -.4)
        for r, w, d in ((1.0, .25, .1), (1.25, .35, .22)) if cerca else ((1.0, .5, .15),): W.anillo('cal', c, 18.6, r, w, d)
        for q in (-1, 1): W.bloque('cal', *sorted((c + q * 1.0, c + q * 1.6)), Z4 + .5, 18.4, .14); W.bloque('cal', *sorted((c + q * .98, c + q * 1.7)), 18.35, 18.6, .26)
        W.bloque('cal', c - 1.3, c + 1.3, 15.9, 16.1, .3); W.bloque('cal', c - 1.1, c + 1.1, Z4, 15.9, .16)
        for u, d in COLS: corintia(M, W, 'piedra-rosa', X + sg * u, d * .82, Z4, Z5, .38, cerca, 'piedra-cornisa')
        for u in (5.05, 9.05): estriada(M, W, 'piedra-rosa', X + sg * u, Z4, Z5, .4, .32, cerca, 'piedra-cornisa')
        S = Muro(M, *((E(-9.5, 5.5), E(-9.5, 1.2)) if sg < 0 else (E(9.5, 1.2), E(9.5, 5.5))), SEG)
        for s in (.5, S.L - .5): estriada(M, S, 'piedra-rosa', s, Z4, Z5, .4, .25, cerca, 'piedra-cornisa')
        S.anillo('cal', S.L / 2, 18.6, 1.0, .4, .15)
    entablamento(T2, Z5, Z6, FO, 'cal')
    # calle central: muro, nicho con escudo, celosías
    W.bloque('cal', X - 5.0, X + 5.0, Z3, Z5, -.02, -.62)
    for sg in (-1, 1): W.rect('madera', X + sg * 1.75 - .35, X + sg * 1.75 + .35, 17.6, 19.6, .02); W.bloque('cal', X + sg * 1.75 - .5, X + sg * 1.75 + .5, 19.6, 19.85, .15)
    for r, w, d in ((1.0, .25, .15), (1.25, .35, .3)) if cerca else ((1.0, .55, .25),): W.anillo('cal', X, 19.6, r, w, d)
    for q in (-1, 1): W.bloque('cal', *sorted((X + q * .95, X + q * 1.4)), 17.4, 19.6, .28)
    W.vano('piedra', X, 17.3, 19.6, .95, .02)
    def escudo(V, c, z, a, h, d0, d1):
        """Escudo: solo la masa, con borde de rocalla."""
        if not cerca: extrude(M, V, 'piedra-cornisa', [(c, z), (c + a, z + h * .3), (c + a * .8, z + h * .85), (c, z + h), (c - a * .8, z + h * .85), (c - a, z + h * .3)], d0, d1, atras=True); return
        p = [(c + a * (1 if i % 2 else .82) * math.cos(t), z + h / 2 + h / 2 * (1 if i % 2 else .86) * math.sin(t)) for i, t in enumerate(-math.pi / 2 + 2 * math.pi * k / 18 for k in range(18))]
        extrude(M, V, 'piedra-cornisa', p, d0, d1, atras=True)
        extrude(M, V, 'piedra', [(c, z + h * .18), (c + a * .5, z + h * .38), (c + a * .5, z + h * .72), (c - a * .5, z + h * .72), (c - a * .5, z + h * .38)], d1 - .02, d1 + .12)
        extrude(M, V, 'piedra-cornisa', [(c - a * .3, z + h * .78), (c + a * .3, z + h * .78), (c + a * .22, z + h * 1.02), (c, z + h * 1.1), (c - a * .22, z + h * 1.02)], d1 - .02, d1 + .1)
    escudo(W, X, 17.5, .85, 2.9, 0, .3)
    # edículo de la ventana central, sobre la cornisa
    V = Muro(M, W.l.p(0, .9), W.l.p(27, .9), SEG)
    paso(M, V, 'piedra', X - 1.75, X + 1.75, Z3, 16.5, X, 14.9, .78, -.95, 0); V.vano('vidrio', X, Z3, 14.9, .78, -.4)
    V.anillo('piedra-cornisa', X, 14.9, .78, .28, .1); V.bloque('piedra-cornisa', X - .25, X + .25, 15.65, 16.3, .25)
    for q in (-1, 1): V.bloque('piedra', X + q * 1.45 - .22, X + q * 1.45 + .22, Z3, 16.0, .2); V.bloque('piedra-cornisa', X + q * 1.45 - .3, X + q * 1.45 + .3, 15.5, 16.2, .32)
    V.bloque('piedra-cornisa', X - 1.95, X + 1.95, 16.5, 16.8, .5, -.95)
    N = 10 if cerca else 5
    ar = [(X + 1.6 * math.cos(math.pi * i / N), 16.8 + .85 * math.sin(math.pi * i / N)) for i in range(N + 1)]
    extrude(M, V, 'piedra', [(X + (s - X) * .85, 16.8 + (z - 16.8) * .8) for s, z in ar], -.9, .2); extrude(M, V, 'piedra-cornisa', ar + [(X + (s - X) * .84, 16.8 + (z - 16.8) * .78) for s, z in ar[::-1]], -.9, .45, atras=True)
    if cerca:
        pliegue(M, 'piedra', *V.l.p(X, .3), [(.1, 16.85), (.36, 17.05), (.36, 17.3), (0, 17.6)], 10, .1)
        for k in (-.4, 0, .4): V.rect('pizarra', X + k - .02, X + k + .02, Z3, 15.5 if k == 0 else 15.35, -.36)
        for k in range(1, 5): V.rect('pizarra', X - .78, X + .78, Z3 + k * .45 - .02, Z3 + k * .45 + .02, -.35)
    # frontón curvo partido
    for sg in (-1, 1):
        q = [(X + sg * (5.55 - 2.95 * (1 - math.cos(math.pi / 2 * i / N * .86))), Z3 + 2.6 * math.sin(math.pi / 2 * i / N * .86)) for i in range(N + 1)]
        q2 = [(s - sg * .3, z - .42) for s, z in q]
        dentro = [(X + sg * 5.2, Z3)] + [p for p in q2 if p[1] > Z3] + [(q2[-1][0], Z3)]
        extrude(M, W, 'piedra', dentro[::sg], .3, 2.2, atras=True)
        banda = q + [(s, max(z, Z3)) for s, z in q2[::-1]]
        extrude(M, W, 'piedra-cornisa', banda[::sg], .3, 3.1, atras=True)
        if cerca:
            for i in range(1, N, 2): s, z = q2[i]; W.bloque('piedra', s - .12, s + .12, max(Z3, z - .22), z + .1, 2.75, 2.2)
    # estatuas, pedestales y escudos de coronación
    for sg, u, z, h, hp in [(s, u, z, h, hp) for s in (-1, 1) for u, z, h, hp in ((12.75, Z4, 2.6, 1.15), (9.05, Z6, 2.5, .95))]:
        d = -.1; s = X + sg * u
        W.bloque('piedra', s - .6, s + .6, z, z + .25, d + .6, d - .6); W.bloque('piedra', s - .45, s + .45, z + .25, z + hp - .15, d + .45, d - .45); W.bloque('piedra-cornisa', s - .56, s + .56, z + hp - .15, z + hp, d + .56, d - .56)
        figura(M, 'piedra', *W.l.p(s, d), z + hp, h, G, cerca, sg if sg < 0 else 0)
    for sg in (-1, 1):
        c = X + sg * 10.75
        W.bloque('piedra-cornisa', c - 1.0, c + 1.0, Z4, Z4 + .55, .15, -.6); escudo(W, c, Z4 + .5, .8, 1.75, -.35, 0)

    # ---- torre del reloj
    ZA, ZB, ZC = 25.4, 29.4, 30.5; tv = 3.85
    W.bloque('cal', X - 5.2, X + 5.2, Z6, Z6 + .8, .2, FO + .2); W.bloque('cal', X - 4.4, X + 4.4, Z6 + .8, ZA - .25, .75, -6.2); W.bloque('piedra-cornisa', X - 4.5, X + 4.5, ZA - .25, ZA, .85, -6.3)
    H = 3.25; q = [E(-H, tv - H), E(H, tv - H), E(H, tv + H), E(-H, tv + H)]
    M.prisma('cal', E.rect(-H + .3, H - .3, tv - H + .3, tv + H - .3), ZA - .1, ZC)
    escudo(Muro(M, E(-H, tv - H), E(H, tv - H), SEG), H, Z6 + .15, 1.05, 3.0, 0, 1.1)
    for i in range(4):
        T = Muro(M, q[i], q[(i + 1) % 4], SEG); m = T.L / 2
        paso(M, T, 'cal', m - .95, m + .95, ZA, ZB, m, 27.7, .72, -.32, 0, False); T.vano('cal-amarilla' if i == 0 else 'madera', m, ZA, 27.7, .72, -.2)
        for sg in (-1, 1):
            a = lambda x, y: sorted((m + sg * x, m + sg * y))
            T.bloque('cal', *a(.95, 1.25), ZA, ZB, 0, -.32); T.bloque('cal', *a(2.1, H), ZA, ZB, 0, -.32); T.bloque('cal', *a(1.25, 2.1), ZA, 26.1, 0, -.32); T.bloque('cal', *a(1.25, 2.1), 28.2, ZB, 0, -.32)
            T.rect('madera', *a(1.25, 2.1), 26.1, 28.2, -.2)
            if cerca:
                for k in range(8): T.bloque('madera', *a(1.27, 2.08), 26.16 + k * .25, 26.26 + k * .25, -.08, -.21)
                T.bloque('piedra-cornisa', *a(.95, 2.1), 28.45, 29.1, .08)
            T.bloque('cal', *a(2.4, 3.05), ZA, ZB, .2); T.bloque('piedra-cornisa', *a(2.32, 3.13), ZB - .35, ZB - .02, .3); T.bloque('cal', *a(2.32, 3.13), ZA, ZA + .3, .28)
        T.anillo('cal', m, 27.7, .72, .3, .14); T.bloque('cal', m - 1.05, m + 1.05, 26.0, 26.15, .16)
        t = [(0, .95, .3), (.95, T.L - .95, .02), (T.L - .95, T.L, .3)]
        n = 24 if cerca else 10
        T.anillo('cal', m, 30.55, .98, .22, .75, 0, 2 * math.pi)
        T.plano('cal', [(m + .98 * math.cos(2 * math.pi * k / n), 30.55 + .98 * math.sin(2 * math.pi * k / n)) for k in range(n)], .66)
        if cerca:
            for k in range(12):
                t_ = math.pi * k / 6; ca, sa = math.cos(t_), math.sin(t_)
                T.plano('pizarra', [(m + .62 * ca + .045 * sa, 30.55 + .62 * sa - .045 * ca), (m + .9 * ca + .06 * sa, 30.55 + .9 * sa - .06 * ca), (m + .9 * ca - .06 * sa, 30.55 + .9 * sa + .06 * ca), (m + .62 * ca - .045 * sa, 30.55 + .62 * sa + .045 * ca)], .69)
            for t_, r in ((2.35, .5), (-2.0, .72)):
                ca, sa = math.cos(t_), math.sin(t_); T.plano('pizarra', [(m + .05 * sa, 30.55 - .05 * ca), (m + r * ca, 30.55 + r * sa), (m - .05 * sa, 30.55 + .05 * ca)], .71)
        x, y = E(0, tv); a = E.g + math.pi / 2 * i
        # tímpano detrás del reloj, metido en la cúpula
        T.bloque('cal', m - .8, m + .8, ZC, 31.3, .6, -1.2)
    F1 = Muro(M, q[0], q[1], SEG)
    for z0, z1, e in ((ZB, ZB + .35, .1), (ZB + .35, ZB + .75, .02), (ZB + .75, ZB + .92, .35), (ZB + .92, ZC, .55)):
        M.prisma('piedra-cornisa' if e > .3 else 'cal', E.rect(-H - e, H + e, tv - H - e, tv + H + e), z0, z1, base=True)
        if e < .3 or cerca:
            for su in (-1, 1):
                for sv in (-1, 1): cu, cv = su * (H - .42), tv + sv * (H - .42); M.prisma('piedra-cornisa' if e > .3 else 'cal', E.rect(cu - .55 - e, cu + .55 + e, cv - .55 - e, cv + .55 + e), z0 + .035, z1 + .035, base=True)
    x, y = E(0, tv); n = 24 if cerca else 10
    revolucion(M, 'pizarra', x, y, [(3.0 * math.cos(t), ZC + 2.5 * math.sin(t)) for t in [math.pi / 2 * k / 7 * .86 for k in range(8 if cerca else 0)]] or [(3.0, ZC), (2.6, ZC + 1.3), (1.6, ZC + 2.1), (.6, ZC + 2.45)], n)
    R('cal', -.75, .75, tv - .75, tv + .75, ZC + 2.0, 33.5); R('piedra-cornisa', -.95, .95, tv - .95, tv + .95, 33.5, 33.7)
    if cerca:                                                # baranda de hierro
        b = [E(*p) for p in ((-1.4, tv - 1.4), (1.4, tv - 1.4), (1.4, tv + 1.4), (-1.4, tv + 1.4))]
        for a, c in zip(b, b[1:] + b[:1]):
            for z in (33.1, 33.8): barra(M, 'pizarra', (*a, z), (*c, z), .03, 3)
            for k in range(4): p = [a[i] + (c[i] - a[i]) * k / 4 for i in (0, 1)]; barra(M, 'pizarra', (*p, 32.5), (*p, 33.8), .025, 3)
    figura(M, 'bronce', x, y, 33.7, 2.9, G, cerca, -1)       # Cristo con la cruz
    c = lambda u, z: (*E(u, tv - .1), z)
    barra(M, 'pizarra', c(.45, 33.7), c(.85, 37.8), .09); barra(M, 'pizarra', c(.1, 36.75), c(1.5, 37.05), .09)

    # ---- nave, crucero y cúpula
    NV, TR = (-10.6, 9.5), (-11.6, 13.5)
    R('cal', *NV, 5.5, 57.3, -3, 12.4, 'teja'); dos_aguas(M, 'teja', E, NV[0] - .4, NV[1] + .4, 5.6, 57.4, 12.3, 4.0, 'cal', 'v')
    R('cal', *TR, 57.3, 69.65, -3, 12.4, 'teja'); dos_aguas(M, 'teja', E, TR[0] - .4, TR[1] + .4, 57.0, 69.9, 12.3, 3.4, 'cal', 'u')
    for u, a, b in ((NV[0], 1, 0), (NV[1], 0, 1)):           # ventanas altas de la nave
        S = Muro(M, *((E(u, 57.3), E(u, 5.5)) if a else (E(u, 5.5), E(u, 57.3))), SEG)
        for k in range(8): s = S.L * (k + .5) / 8; S.vano('vidrio', s, 8.4, 9.9, .8, .04); cerca and (S.anillo('piedra', s, 9.9, .8, .2, .12), S.bloque('cal', s - S.L / 16 - .35, s - S.L / 16 + .35, -3, 11.6, .3))
        S.bloque('piedra-cornisa', 0, S.L, 11.7, 12.1, .35)
    cu, cv, b, Y = .95, 63.4, 6.15, 16.2
    R('cal-amarilla', cu - b, cu + b, cv - b, cv + b, 11.5, Y); R('cal-amarilla', cu - b - .2, cu + b + .2, cv - b - .2, cv + b + .2, Y - .3, Y + .02)
    cx, cy = E(cu, cv)
    q = [E(cu - b, cv - b), E(cu + b, cv - b), E(cu + b, cv + b), E(cu - b, cv + b)]
    for i in range(4):
        T = Muro(M, q[i], q[(i + 1) % 4], SEG); m = T.L / 2
        extrude(M, T, 'cal-amarilla', [(0, Y), (T.L, Y), (m, Y + 3.6)], -2.6, 0, 'cal-amarilla')
        for sg in (-1, 1):
            p = [(m + sg * (m + .3), Y - .05), (m, Y + 3.65), (m, Y + 4.0), (m + sg * (m + .3), Y + .3)]
            extrude(M, T, 'cal-amarilla', p if sg < 0 else p[::-1], -2.6, .25)
        T.vano('vidrio', m, Y + .3, Y + .35, .95, .04); T.anillo('cal-amarilla', m, Y + .35, .95, .16, .1)
        # masa de los ángeles de las esquinas, con las alas hacia los lados
        x, y = q[i]; dx, dy = (x - cx) / (b * 1.414), (y - cy) / (b * 1.414); a = math.atan2(dy, dx); x, y = x - dx * .5, y - dy * .5
        pliegue(M, 'piedra', x, y, [(.75, Y), (.6, Y + 1.2), (.62, Y + 1.9), (.25, Y + 2.2), (.34, Y + 2.55), (.3, Y + 2.95), (0, Y + 3.15)][::1 if cerca else 3], 10 if cerca else 5, .12 if cerca else 0, a)
        for sg in (-1, 1):
            t = a + sg * 2.356; w = lambda r, z, k=0: (x + r * math.cos(t) - dx * k, y + r * math.sin(t) - dy * k, z)
            for k in (0, .35): f = [w(.3, Y + .3, k), w(2.9, Y + 1.5, k), w(2.6, Y + 1.9, k), w(.3, Y + 2.0, k)]; M.cara('piedra', f if (sg > 0) == (k > 0) else f[::-1])
            M.cara('piedra', [w(.3, Y + 2.0), w(2.6, Y + 1.9), w(2.6, Y + 1.9, .35), w(.3, Y + 2.0, .35)][::-sg])
    N12 = 24 if cerca else 12; g0 = E.g + math.pi / 12
    revolucion(M, 'cal-amarilla', cx, cy, [(5.75, Y), (5.75, Y + 4.4), (5.95, Y + 4.5), (5.95, Y + 4.8), (5.45, Y + 4.85)], N12, g0)
    D0, D1 = Y + 4.85, Y + 14.4
    revolucion(M, 'cal-amarilla', cx, cy, [(5.3, D0), (5.3, D1 - .6)], 12, g0)
    revolucion(M, 'cal-amarilla', cx, cy, [(5.3, D1 - .6), (5.6, D1 - .5), (5.75, D1 - .2), (5.85, D1), (5.2, D1 + .05)], 12, g0)
    pt = lambda r, t: (cx + r * math.cos(t), cy + r * math.sin(t))
    for i in range(12):
        t0, t1 = g0 + math.pi * i / 6, g0 + math.pi * (i + 1) / 6
        T = Muro(M, pt(5.3, t0), pt(5.3, t1), 10 if cerca else 5); m = T.L / 2
        T.vano('vidrio', m, D0 + .5, D0 + 6.9, .55, .04)
        if cerca:
            T.anillo('cal-amarilla', m, D0 + 6.9, .55, .2, .14); T.bloque('cal-amarilla', m - .04, m + .04, D0 + .5, D0 + 7.0, .1)
            for q_ in (-.7, .7): T.bloque('cal-amarilla', m + q_ - .1, m + q_ + .1, D0, D0 + 6.9, .14)
            T.bloque('cal-amarilla', m - .55, m + .55, D0 + 1.95, D0 + 2.15, .12); T.anillo('cal-amarilla', m, D0 + 6.95, .2, .07, .1, 0, 2 * math.pi)
            for s0, s1 in ((0, .42), (T.L - .42, T.L)): T.bloque('piedra-rosa', s0, s1, D0, D1 - .75, .22); T.bloque('piedra-cornisa', s0, s1, D0 + 1.9, D0 + 2.1, .28); T.bloque('piedra-rosa', s0, s1, D1 - .75, D1 - .6, .3)
        else: T.bloque('piedra-rosa', T.L - .42, T.L + .3, D0, D1 - .6, .22)
        F2 = Muro(M, pt(5.85, t0), pt(5.85, t1), 8)
        extrude(M, F2, 'cal-amarilla', [(.1, D1), (F2.L - .1, D1), (F2.L / 2, D1 + .95)], -.9, .02)
    CU = [(5.35, 0), (5.3, 1.4), (5.05, 2.9), (4.6, 4.4), (3.95, 5.8), (3.1, 7.1), (2.2, 8.2), (1.45, 9.0)]
    CU = CU if cerca else CU[::2] + CU[-1:]
    revolucion(M, 'pizarra', cx, cy, [(r, D1 + z) for r, z in CU], N12, g0)
    for i in range(12):                                      # nervios dorados
        t = g0 + math.pi * i / 6; ca, sa = math.cos(t), math.sin(t)
        f = lambda r, z, x: (cx + r * ca - x * sa, cy + r * sa + x * ca, D1 + z)
        for (r0, z0), (r1, z1) in zip(CU, CU[1:]):
            a0, a1 = .34 * r0 / 5.35 + .1, .34 * r1 / 5.35 + .1
            M.cara('cal-amarilla', [f(r0 + .16, z0, -a0), f(r0 + .16, z0, a0), f(r1 + .16, z1 + .06, a1), f(r1 + .16, z1 + .06, -a1)])
            if cerca:
                M.cara('cal-amarilla', [f(r0 - .1, z0, a0), f(r1 - .1, z1, a1), f(r1 + .16, z1 + .06, a1), f(r0 + .16, z0, a0)]); M.cara('cal-amarilla', [f(r1 - .1, z1, -a1), f(r0 - .1, z0, -a0), f(r0 + .16, z0, -a0), f(r1 + .16, z1 + .06, -a1)])
    L0 = D1 + 9.0                                            # corona, linterna, bulbo y custodia
    revolucion(M, 'piedra-cornisa', cx, cy, [(1.45, L0 - .1), (1.6, L0 + .1), (1.6, L0 + .7), (1.15, L0 + .75)], N12)
    if cerca:
        for i in range(12): t = math.pi * i / 6; T = Muro(M, pt(1.75, t - .2), pt(1.75, t + .2)); T.plano('piedra-cornisa', [(.05, L0 + .6), (T.L - .05, L0 + .6), (T.L, L0 + 1.2), (T.L / 2, L0 + 1.55), (0, L0 + 1.2)], .02); T.plano('piedra-cornisa', [(.05, L0 + .6), (T.L - .05, L0 + .6), (T.L, L0 + 1.2), (T.L / 2, L0 + 1.55), (0, L0 + 1.2)][::-1], -.03)
    revolucion(M, 'cal-amarilla', cx, cy, [(1.1, L0 + .7), (1.1, L0 + 3.5), (1.3, L0 + 3.6), (1.3, L0 + 3.75), (1.0, L0 + 3.8)], 8, E.g)
    for i in range(8 if cerca else 0): T = Muro(M, pt(1.1, E.g + math.pi * i / 4), pt(1.1, E.g + math.pi * (i + 1) / 4), 6); T.vano('vidrio', T.L / 2, L0 + 1.4, L0 + 2.9, .26, .03)
    revolucion(M, 'pizarra', cx, cy, [(1.0, L0 + 3.75), (1.22, L0 + 4.5), (1.1, L0 + 5.3), (.7, L0 + 5.9), (.4, L0 + 6.2), (.35, L0 + 6.5), (.12, L0 + 6.8), (.12, L0 + 7.4)], 12 if cerca else 6)
    z = L0 + 8.45; T = Muro(M, E(cu - 1, cv), E(cu + 1, cv)); n = 24 if cerca else 8
    extrude(M, T, 'pizarra', [(1 + (.8 if k % 2 or not cerca else .62) * math.cos(2 * math.pi * k / n), z + (1.0 if k % 2 or not cerca else .8) * math.sin(2 * math.pi * k / n)) for k in range(n)], -.1, .1, atras=True)
    if cerca:
        for d, sg in ((.13, 1), (-.13, -1)): T.plano('cal', [(1 + .22 * math.cos(math.pi * k / 5), z + .22 * math.sin(math.pi * k / 5)) for k in range(10)][::sg], d)
    barra(M, 'pizarra', (cx, cy, z + .9), (cx, cy, z + 1.6), .06)
    return M
