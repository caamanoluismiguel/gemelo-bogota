"""Ermita y estatua de Nuestra Señora de Guadalupe. Planta: Catastro. Frente, estatua y costado: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, dos_aguas, barra

PROCEDENCIA = ('MEDIDO: planta de la ermita y sus ampliaciones, frente de 8,7 m, Catastro Bogotá. Estatua de 15 m: ficha del IDPC (sisbic.idpc.gov.co/Fichas_606/Ficha__101405000018.pdf). '
               'DEDUCIDO: frente blanco que sirve de base, puerta, pilastras y proporción de la estatua frente a esos 8,7 m en «Ilgesia de Ntra Sra de Guadalupe - 2a.jpg»; muro de ladrillo, ventanas y alero en «Bog - Ermita de Guadalupe.JPG». '
               'SUPUESTO: espalda de la figura, costado nororiental y techos de las ampliaciones blancas. También es supuesto el basamento que la asienta en la ladera. La figura va simplificada, sin rasgos.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.6, 'altura_tipo': 'deducida'}
HUELLAS = [575822]
FOTOS = ['Cerro de Guadalupe - Ilgesia de Ntra Sra de Guadalupe - 2a.jpg', 'Bog - Ermita de Guadalupe.JPG', 'Cerro de Guadalupe - Ilgesia de Ntra Sra de Guadalupe - 7a.jpg']
PL = [tuple(p) for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guadalupe-huella.json')))['piezas'][0]['planta']]
SUELO_EN = [(5, -13), (8, -15), (12, -16)]   # al nivel de la puerta; el basamento baja por la ladera
ORIGEN = (-74.0544, 4.5919)
COLORES = {'cal': ((236, 236, 232), .85, 0), 'ladrillo': ((158, 98, 76), .95, 0), 'piedra': ((160, 146, 124), .95, 0), 'concreto': ((150, 146, 138), .95, 0), 'teja': ((128, 78, 60), .95, 0),
           'madera-roja': ((178, 34, 34), .7, 0), 'hierro': ((34, 34, 38), .6, .4), 'vidrio': ((62, 78, 108), .25, 0)}
E = Marco(2.015, -12.67, -124.07)         # u a la derecha de quien mira el frente, v hacia adentro
cam = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(cam(-3, -13, 1.6), cam(0, 1, 11.2), 20), (cam(38, -30, 30), cam(-2, 12, 7), 34), (cam(17, 17, 1.7), cam(2, 5, 7), 22)]
SOL = -100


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


def tubo(M, m, anillos):
    """Une anillos de puntos con caras y tapa los extremos."""
    for A, B in zip(anillos, anillos[1:]):
        for i in range(len(A)): j = (i + 1) % len(A); M.cara(m, [A[i], A[j], B[j]]); M.cara(m, [A[i], B[j], B[i]])
    M.cara(m, anillos[0][::-1]); M.cara(m, anillos[-1])


def estatua(M, u, v, z, cerca):
    """Virgen de brazos abiertos, túnica con pliegues, velo y manto. Sin rasgos."""
    m = 'cal'; q = lambda a, b, c: (*E(u + a, v + b), z + c); x, y = E(u, v)
    t = E.g + math.pi / 2                                     # fx aplana el fondo
    pliegue(M, m, x, y, [(r, z + h) for r, h in (((1.62, 0), (1.5, 2.2), (1.36, 5), (1.2, 7.4), (1.1, 8.5), (1.2, 8.62), (1.22, 9.6), (1.3, 10.5), (1.05, 11.2), (.45, 11.7), (.4, 12.2)) if cerca else ((1.55, 0), (1.12, 8.4), (1.3, 10.5), (.4, 11.8)))], 36 if cerca else 10, .075 if cerca else 0, t, .8)
    # manto: tubos de tela escalonados bajo los brazos y paño de la espalda
    for sg in (-1, 1):
        for a, b, r, z0, z1 in (((1.25, .35, .42, .9, 10.4), (1.55, .3, .4, 3.4, 10.5), (1.85, .3, .36, 5.6, 10.5), (2.15, .3, .3, 7.4, 10.4)) if cerca else ((1.45, .35, .5, 2.6, 10.4), (1.95, .3, .36, 6.4, 10.4))):
            revolucion(M, m, *E(u + sg * a, v + b), [(0, z + z0), (r, z + z0 + .06), (r * .92, z + z1 - .5), (0, z + z1)], 9 if cerca else 5)
        # manga: ancha en el puño, con la tela colgando
        n = 12 if cerca else 6; A = []
        for a, c, h, w, cae in ((.55, 10.75, .75, .7, .2), (1.6, 10.8, .72, .62, .5), (2.8, 11.05, .62, .52, .5), (3.9, 11.4, .56, .46, .42), (4.5, 11.62, .54, .44, .36))[::1 if cerca else 2]:
            f = lambda k: (math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n))
            A.append([q(sg * a, w * f(k)[0] * (1 if not cerca or k % 2 else .93), c + h * f(k)[1] - (cae if f(k)[1] < -.1 else 0)) for k in range(n)][::sg])
        tubo(M, m, A)
        barra(M, m, q(sg * 4.4, 0, 11.6), q(sg * 4.95, -.05, 11.8), .2, 6 if cerca else 4)
        P = [q(sg * a, b, c) for a, b, c in ((4.9, -.24, 11.68), (4.9, .2, 11.72), (5.42, .28, 11.98), (5.42, -.3, 11.94))]; Q = [q(sg * a, b, c) for a, b, c in ((4.9, -.24, 11.92), (4.9, .2, 11.96), (5.42, .28, 12.12), (5.42, -.3, 12.08))]
        tubo(M, m, [P[::-sg], Q[::-sg]])
        if cerca:
            for b, da, dc in ((-.24, .42, .3), (-.08, .56, .28), (.08, .56, .2), (.23, .44, .12)): barra(M, m, q(sg * 5.38, b, 12.03), q(sg * (5.38 + da), b * 1.35, 12.03 + dc), .062, 5)
            barra(M, m, q(sg * 5.05, -.2, 11.9), q(sg * 5.2, -.42, 12.42), .068, 5)
        else: tubo(M, m, [[q(sg * 5.4, -.25, 11.95), q(sg * 5.4, .25, 11.95), q(sg * 5.4, 0, 12.1)][::sg], [q(sg * 5.9, -.28, 12.2), q(sg * 5.9, .28, 12.2), q(sg * 5.9, 0, 12.28)][::sg]])
    # velo que cae sobre los hombros y óvalo liso de la cara
    n = 18 if cerca else 7; R = []
    for a, b, c, d in ((1.35, .72, 10.9, .12), (1.0, .7, 11.5, .12), (.72, .66, 12.1, .12), (.7, .68, 12.8, .1), (.62, .64, 13.35, .1), (.38, .42, 13.8, .12), (.1, .1, 13.98, .12))[::1 if cerca else 3]:
        R.append([q(a * math.cos(2 * math.pi * k / n), d + b * math.sin(2 * math.pi * k / n) * (.72 if math.sin(2 * math.pi * k / n) < 0 else 1), c) for k in range(n)])
    tubo(M, m, R)
    if cerca:
        F = []
        for a, c in ((.1, 12.05), (.3, 12.2), (.41, 12.6), (.42, 12.95), (.32, 13.3), (.1, 13.5)): F.append([q(a * math.cos(2 * math.pi * k / 10), -.3 + a * .72 * math.sin(2 * math.pi * k / 10), c) for k in range(10)])
        tubo(M, m, F)


def hacer(cerca=True):
    M = Malla('guadalupe')
    SEG = 14 if cerca else 6; Muro.fino = cerca
    R = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, E.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    W_ = lambda u0, v0, u1, v1: Muro(M, E(u0, v0), E(u1, v1), SEG)
    # frente blanco: base de la estatua, con arco y haces de pilastras
    R('cal', -4.35, 4.35, 0, 4.2, -3, 7.6)
    W = W_(-4.35, 0, 4.35, 0); c = W.L / 2
    W.vano('hierro', c, 0, 3.3, 1.5, .06); W.rect('madera-roja', c - 1.5, c + 1.5, 0, 3.25, .1)
    W.plano('hierro', [(c, 1.7), (c + 1.0, 3.25), (c - 1.0, 3.25)], .14)
    for sg in (-1, 1): W.plano('hierro', [(c + sg * 1.5, 0), (c + sg * 1.5, 1.3), (c + sg * .65, 0)][::sg], .14)
    W.anillo('cal', c, 3.3, 1.5, .5, .22); cerca and W.anillo('cal', c, 3.3, 1.72, .16, .32)
    for sg in (-1, 1):
        W.bloque('cal', *sorted((c + sg * 1.5, c + sg * 2.0)), 0, 3.3, .22)
        for a in ((2.2, 2.75, 3.3, 3.85) if cerca else (2.5, 3.6)): h = .24 if cerca else .4; W.bloque('cal', c + sg * a - h * (sg > 0) * 0 - h / 1, c + sg * a + h, 0, 5.75, .16); W.bloque('cal', c + sg * a - h - .07, c + sg * a + h + .07, 5.75, 6.0, .27)
    W.bloque('cal', 0, W.L, 6.0, 6.2, .34); W.bloque('cal', c - .28, c + .28, 4.7, 5.3, .42); W.bloque('cal', -.05, W.L + .05, 7.45, 7.62, .1, -.1)
    W.bloque('piedra', c - .55, c + .55, 5.36, 5.86, .07)
    if cerca:
        for k in range(1, 10): t = math.pi * k / 10; W.plano('piedra', [(c + r * math.cos(t + e), 3.32 + r * math.sin(t + e)) for r, e in ((.5, -.03), (1.45, -.012), (1.45, .012), (.5, .03))], .09)
        W.anillo('piedra', c, 3.32, .46, .06, .1)
    R('cal', -1.9, 1.9, .55, 4.0, 7.5, 7.8)
    n = len(M.v['cal']); estatua(M, 0, 2.2, 7.6, cerca)
    x, y = E(0, 2.2); k = 15 / 13.98                       # 15 m de estatua, ficha del IDPC
    M.v['cal'][n:] = [(x + (a - x) * k, y + (b - y) * k, 7.6 + (c - 7.6) * k) for a, b, c in M.v['cal'][n:]]
    # nave de ladrillo con zócalo, fajas y ventanas de arco
    R('ladrillo', -4.12, 4.12, 4.2, 23, -3, 7.0); dos_aguas(M, 'teja', E, -4.75, 4.75, 4.2, 23.3, 7.0, 2.3, 'ladrillo', 'v')
    for a, b, vs in (((4.12, 4.2), (4.12, 23), (2.2, 5.9, 9.6, 13.3, 16.9)), ((-4.12, 10.2), (-4.12, 4.2), (1.5, 4.5))):
        W = W_(*a, *b)
        W.bloque('concreto', 0, W.L, -1, 1.25, .16); W.bloque('piedra', 0, W.L, 1.25, 2.1, .1)
        for s in vs:
            W.vano('vidrio', s, 2.15, 4.7, .8, .04); W.anillo('ladrillo', s, 4.7, .8, .36, .14)
            if cerca:
                for sg in (-1, 1): W.bloque('ladrillo', *sorted((s + sg * .8, s + sg * 1.05)), 2.1, 4.7, .14)
                for k in (-.4, 0, .4): W.rect('hierro', s + k - .025, s + k + .025, 2.15, 5.35, .07)
                for k in range(6): W.rect('hierro', s - .8, s + .8, 2.6 + k * .45, 2.64 + k * .45, .07)
        for i in range(len(vs) + 1):
            s = (vs[0] - 1.8 if i == 0 else (vs[-1] + 1.8 if i == len(vs) else (vs[i - 1] + vs[i]) / 2)); s = min(max(s, .2), W.L - .2); W.bloque('ladrillo', s - .18, s + .18, 2.1, 6.7, .16)
        W.bloque('ladrillo', 0, W.L, 6.7, 6.95, .22)
        if cerca:
            for k in range(int(W.L / .9)): W.bloque('concreto', .3 + k * .9, .42 + k * .9, 6.8, 6.94, .56, .2)
    # ampliaciones blancas, sobrias
    R('cal', -14.35, -4.12, 10.2, 27.5, -3, 6.2); dos_aguas(M, 'teja', E, -14.8, -4.3, 9.8, 27.6, 6.2, 2.2, 'cal', 'v')
    R('cal', -4.12, 2.3, 23, 27.5, -3, 5.4, 'teja'); R('cal', -20.2, -2.45, 27.5, 32, -3, 4.8); dos_aguas(M, 'teja', E, -20.5, -2.1, 27.62, 32.5, 4.8, 1.5, 'cal', 'u')
    W = W_(-14.35, 10.2, -4.35, 10.2)
    for k in range(3): W.vano('vidrio', 2 + 3 * k, 1.2, 3, .6, .04); W.anillo('cal', 2 + 3 * k, 3, .6, .18, .12)
    W = W_(-14.35, 27.5, -14.35, 10.2)
    for k in range(4): W.vano('vidrio', 2.4 + 4.1 * k, 1.2, 3, .6, .04); W.anillo('cal', 2.4 + 4.1 * k, 3, .6, .18, .12)
    M.prisma('piedra', PL, -18, -.02)                 # basamento sobre la ladera
    return M
