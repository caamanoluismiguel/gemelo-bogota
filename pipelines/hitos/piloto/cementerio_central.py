"""Cementerio Central: portada, galería elíptica de bóvedas y capilla. Planta: Catastro. Forma: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, dos_aguas, barra

PROCEDENCIA = ('MEDIDO: planta de la galería elíptica, saliente de 8,6 m de la portada y planta de la capilla, Catastro Bogotá. '
               'DEDUCIDO: alturas y composición de la portada (fotos «Cementerio Central de Bogotá 02» y «Alameda central»), de la capilla '
               '(«Parte Central 2») y de la galería por dentro y por fuera («Alameda central» y «Cementerio Central de Bogotá 05»). '
               'SUPUESTO: ritmo parejo de columnas en toda la vuelta, muros laterales y posterior de la capilla. No se modelan mausoleos ni tumbas.')
SOMBRA_ANILLO = 32                                   # hueco al centro: la sombra va por gajos, no como un bloque macizo
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 16.0, 'altura_tipo': 'deducida'}
HUELLAS = [611014]
FOTOS = ['Cementerio Central de Bogotá 02.jpg', 'Cementerio Central de Bogotá 05.jpg', 'Cementerio Central. Alameda central.jpg', 'Cementerio Central. Parte Central 2.jpg']
ORIGEN = (-74.0752, 4.6171)
COLORES = {'cal': ((238, 236, 228), .9, 0), 'cal-crema': ((214, 196, 166), .9, 0), 'piedra': ((196, 176, 136), .95, 0),
           'piedra-cornisa': ((142, 118, 94), .95, 0), 'piedra-lapida': ((168, 164, 154), .8, 0), 'teja': ((142, 90, 70), .95, 0),
           'hierro': ((38, 38, 42), .5, .6), 'vidrio-vitral': ((150, 60, 44), .3, 0), 'hueco': ((40, 38, 38), .9, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cementerio-central-huella.json')))
P = Marco(100.4, -35.8, 121.6)          # portada: v entra al cementerio, u va a la derecha de quien llega
K = Marco(-5.87, -109.47, 122.6)        # capilla: fachada en v = 0, mira a la portada
CAMARAS = [((*P(1.2, -15), 1.7), (*P(-.3, 0), 9.6), 26), ((*P(-52, -62), 62), (38, -78, 0), 28), ((*P(-7, 44), 1.7), (*P(-1, 8), 6.3), 34)]
SOL = 120
CX, CY = 37.0, -80.0
SUELO_EN = [(CX, CY)] + [(round(CX + k * math.cos(math.pi * i / 3), 1), round(CY + k * math.sin(math.pi * i / 3), 1)) for k in (15, 30) for i in range(6)]   # piso del ruedo elíptico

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


def corte(pol, t):
    """Distancia del centro al borde de la huella en el rumbo t."""
    dx, dy, r = math.cos(t), math.sin(t), []
    for a, b in zip(pol, pol[1:] + pol[:1]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        D = dx * ey - dy * ex
        if abs(D) < 1e-9: continue
        k = ((a[0] - CX) * ey - (a[1] - CY) * ex) / D; q = ((a[0] - CX) * dy - (a[1] - CY) * dx) / D
        if k > 0 and 0 <= q <= 1: r.append(k)
    return min(r)


def hacer(cerca=True):
    M = Malla('cementerio-central')
    SEG = 12 if cerca else 6; Muro.fino = cerca
    pz = H['piezas'][0]
    fuera = [p for p in pz['planta'] if not (p[0] > 89 and -51 < p[1] < -17)]
    dentro = [p for p in pz['huecos'][0] if not (p[0] < -1 and -124.5 < p[1] < -104)]

    def extrude(W, m, pts, d0, d1, canto=None, atras=False):
        """Perfil cerrado (s, z) antihorario visto de frente, con canto."""
        M.cara(m, [W.g(s, d1, z) for s, z in pts])
        if atras: M.cara(m, [W.g(s, d0, z) for s, z in pts[::-1]])
        for a, b in zip(pts, pts[1:] + pts[:1]):
            M.cara(canto or m, [W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d1, b[1]), W.g(a[0], d1, a[1])])

    def paso(W, m, s0, s1, z0, z1, c, zi, r, d0, d1):
        """Muro con un arco que lo atraviesa."""
        arco = [(c + r * math.cos(math.pi * i / SEG), zi + r * math.sin(math.pi * i / SEG)) for i in range(SEG + 1)]
        borde = [(c + r, z0)] + arco + [(c - r, z0)]
        for d, sg in ((d1, 1), (d0, -1)):
            for q in ([(s0, z0), (c - r, z0), (c - r, zi), (c - r, z1), (s0, z1)], [(c + r, z0), (s1, z0), (s1, z1), (c + r, z1), (c + r, zi)], [(c - r, z1)] + arco[::-1] + [(c + r, z1)]):
                M.cara(m, [W.g(s, d, z) for s, z in q[::sg]])
        for a, b in zip(borde, borde[1:]):
            M.cara(m, [W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d1, b[1]), W.g(a[0], d1, a[1])][::-1])
        for s, x in ((s0, 1), (s1, -1)):
            M.cara(m, [W.g(s, d1, z0), W.g(s, d1, z1), W.g(s, d0, z1), W.g(s, d0, z0)][::x])
        M.cara(m, [W.g(s0, d1, z1), W.g(s1, d1, z1), W.g(s1, d0, z1), W.g(s0, d0, z1)])

    # Galería elíptica: se recorre por rumbos desde el centro. f = 0 borde interior, f = 1 borde exterior.
    n = 64 if cerca else 32
    hu = lambda x, y: P.inv(x, y)
    def q(t, f, z):
        a, b = corte(dentro, t), corte(fuera, t); r = a + (b - a) * f
        return (CX + r * math.cos(t), CY + r * math.sin(t), z)
    t0 = math.atan2(P(4.0, 5)[1] - CY, P(4.0, 5)[0] - CX); t1 = math.atan2(P(-4.0, 5)[1] - CY, P(-4.0, 5)[0] - CX)
    ini, fin = max(t0, t1), min(t0, t1) + 2 * math.pi
    # perfil de la sección, de dentro hacia fuera: (f, z)
    tramos = [('piedra', -.02, -3, -.02, .06), ('piedra', -.02, .06, .3, .06), ('cal', .3, -3, .3, 4.0), ('cal', .3, 4.0, .1, 4.0), ('cal', .1, 4.0, .02, 4.0), ('cal', .02, 4.0, .02, 5.4), ('cal', .02, 5.4, -.03, 5.45), ('cal', -.03, 5.45, -.03, 5.65),
              ('cal', -.03, 5.65, .0, 5.65), ('cal', .0, 5.65, .0, 6.4), ('cal', .0, 6.4, .05, 6.4), ('cal', .05, 6.4, .05, 5.5), ('teja', .05, 5.5, .5, 7.3), ('teja', .5, 7.3, 1.06, 5.5), ('teja', 1.06, 5.5, 1.06, 5.36), ('cal', 1.06, 5.36, .97, 5.34), ('cal', .97, 5.34, .97, 4.7), ('cal', .97, 4.7, .7, 4.7),
              ('cal', .7, 4.7, .7, 1.5), ('cal', .7, 1.5, .99, 1.5), ('cal', .99, 1.5, .99, -3)]
    if not cerca: tramos = [t for t in tramos if t[1:] not in ((.3, 4.0, .1, 4.0), (.02, 5.4, -.03, 5.45), (-.03, 5.45, -.03, 5.65), (-.03, 5.65, .0, 5.65), (1.06, 5.5, 1.06, 5.36), (.05, 6.4, .05, 5.5))]
    ts = [ini + (fin - ini) * i / n for i in range(n + 1)]
    for a, b in zip(ts, ts[1:]):
        atrio = abs(hu(*q((a + b) / 2, 1, 0)[:2])[0]) < 14.2 and q((a + b) / 2, 1, 0)[0] > 80   # paredes lisas junto a la portada
        for m, f0, z0, f1, z1 in tramos:
            if atrio: f0, f1 = min(f0, .93), min(f1, .93)
            M.cara(m, [q(a, f0, z0), q(a, f1, z1), q(b, f1, z1), q(b, f0, z0)])
        ent = lambda x, f, z: tuple(c + (e - c) * x for c, e in zip(q(a, f, z), q(b, f, z)))
        capilla = abs(K.inv(*q((a + b) / 2, 0, 0)[:2])[0]) < 6 and q((a + b) / 2, 0, 0)[0] < 0
        if atrio:
            for m, f0, z0, f1, z1 in (('cal-crema', .97, -3, .97, 5.7), ('cal-crema', .97, 5.7, 1.01, 5.7), ('cal-crema', 1.01, 5.7, 1.01, 6.0), ('cal-crema', 1.01, 6.0, .85, 6.1)):
                M.cara(m, [q(a, f0, z0), q(a, f1, z1), q(b, f1, z1), q(b, f0, z0)][::-1])
        for d_, f, filas, cols, z, h, paso_z in ((-1, .295, 3, 3, .35, .95, 1.2), (1, .705, 2, 2, 1.85, 1.0, 1.35)) if cerca else ((-1, .295, 1, 1, .4, 3.3, 0), (1, .705, 1, 1, 1.8, 2.6, 0)):
            if (d_ > 0 and atrio) or (d_ < 0 and capilla): continue
            nv = 2 if cerca else 1
            for v in range(nv):                              # lápidas de las bóvedas
                for i in range(filas):
                    for k in range(cols):
                        w = [(v + (k + x) / cols) / nv for x in (.16, .84)]; y = z + i * paso_z
                        M.cara('piedra-lapida', [ent(w[0], f, y), ent(w[1], f, y), ent(w[1], f, y + h), ent(w[0], f, y + h)][::d_])
    nc = 122 if cerca else 50
    for i in range(nc + 1):
        t = ini + (fin - ini) * i / nc
        for f, z0, z1, r in ((.07, -.2, 4.0, .27), (.935, 1.5, 4.7, .3)):
            x, y, _ = q(t, f, 0)
            if (f > .5 and x > 80 and abs(hu(x, y)[0]) < 14.2) or (f < .5 and x < 0 and abs(K.inv(x, y)[0]) < 6): continue
            if not cerca:
                pl = [(x + 1.2 * r * math.cos(t + math.pi * k * 2 / 3), y + 1.2 * r * math.sin(t + math.pi * k * 2 / 3)) for k in range(3)]
                for g, h in zip(pl, pl[1:] + pl[:1]): M.cara('cal', [(*g, z0), (*h, z0), (*h, z1), (*g, z1)])
                continue
            revolucion(M, 'cal', x, y, [(r, z0), (r * .82, z1 - .3)], 6, t)
            c = [(x + r * 1.7 * math.cos(t + math.pi * (k * 2 + 1) / 4), y + r * 1.7 * math.sin(t + math.pi * (k * 2 + 1) / 4)) for k in range(4)]
            for g, h in zip(c, c[1:] + c[:1]): M.cara('cal', [(*g, z1 - .3), (*h, z1 - .3), (*h, z1 + .01), (*g, z1 + .01)])
    for t, sg in ((ini, 1), (fin, -1)):                      # remate de la galería contra la portada
        M.cara('cal', [q(t, f, z) for f, z in ((0, -3), (1, -3), (1, 5.4), (.5, 7.25), (0, 5.4))][::sg])

    # Portada: arco que atraviesa la galería
    B, ZC, FO = 4.1, 9.2, 10.6                              # medio ancho, cornisa, fondo
    W = Muro(M, P(-B, 0), P(B, 0), SEG); X = B
    I = Muro(M, P(B, FO), P(-B, FO), SEG)
    for s0, s1 in ((-1.6, .05), (2 * B - .05, 2 * B + 1.6)): W.bloque('cal-crema', s0, s1, -3, 6.05, -.7, -1.6)
    paso(W, 'cal-crema', 0, 2 * B, -3, ZC, X, 5.0, 1.8, -FO, 0)
    for V in (W, I):
        for s in (.42, 1.45, 2 * B - 1.45, 2 * B - .42):
            ext = s in (.42, 2 * B - .42)
            w, d = (.84, .16) if ext else (1.0, .42)
            V.bloque('cal-crema', s - w / 2, s + w / 2, -3, 8.0 if cerca else ZC - .02, d)
            if cerca: V.bloque('cal-crema', s - w / 2 - .06, s + w / 2 + .06, -3, .9, d + .1)
            if cerca: V.bloque('cal-crema', s - w / 2 - .05, s + w / 2 + .05, 8.0, ZC - .02, d - .04)
            for k in range(3 if cerca else 1): V.bloque('cal-crema', s - w / 2 - .08 - .06 * k, s + w / 2 + .08 + .06 * k, 7.3 + k * .18, 7.48 + k * .18, d + .08 + .08 * k)
        for r, w, d in ((1.8, .27, .12), (2.07, .27, .22), (2.34, .3, .32)) if cerca else ((1.8, .8, .25),):
            V.anillo('cal-crema', X, 5.0, r, w, d)
            for sg in (-1, 1): V.bloque('cal-crema', min(X + sg * r, X + sg * (r + w)), max(X + sg * r, X + sg * (r + w)), -3, 5.0, d - .01)
        V.bloque('piedra-cornisa', X - .17, X + .17, 6.75, 7.4, .42)
        for k, (z0, z1, d) in enumerate(((ZC, ZC + .2, .5), (ZC + .2, ZC + .42, .72), (ZC + .42, ZC + .6, .98))):
            V.bloque('piedra-cornisa' if k == 2 else 'cal-crema', -d + .35, 2 * B + d - .35, z0, z1, d, -5.31)
    if cerca: W.bloque('piedra', X - 2.05, X + 2.05, 8.35, 8.95, .1)
    Z = ZC + .6
    def segmento(c, z, a, f, w):
        """Arco rebajado de cuerda 2a y flecha f, con grueso w."""
        R = (a * a + f * f) / (2 * f); g = math.asin(min(1, a / R)); N = 10 if cerca else 4
        p = [(c + R * math.sin(g * (1 - 2 * i / N)), z + f - R + R * math.cos(g * (1 - 2 * i / N))) for i in range(N + 1)]
        return p, p + [(x, y - w) for x, y in p[::-1]]
    # ático de campana con frontón curvo
    N = 8 if cerca else 3
    lado = [(X + 1.15 + 1.7 * (1 - math.sin(math.pi / 2 * i / N)), Z + .25 + 2.3 * (1 - math.cos(math.pi / 2 * i / N))) for i in range(N + 1)]
    perf = [(X - 2.85, Z), (X + 2.85, Z)] + lado + [(X + 1.15, Z + 3.0), (X - 1.15, Z + 3.0)] + [(2 * X - s, z) for s, z in lado[::-1]]
    extrude(W, 'cal-crema', perf, -1.0, -.1, atras=True)
    W.bloque('cal-crema', X - 1.3, X + 1.3, Z + 2.65, Z + 2.8, .1, -1.1); W.bloque('piedra-cornisa', X - 1.45, X + 1.45, Z + 2.8, Z + 2.98, .3, -1.2)
    p, anillo = segmento(X, Z + 2.98, 1.5, .85, .2)
    extrude(W, 'cal-crema', [(X + 1.4, Z + 2.98)] + [(x, y - .15) for x, y in p[1:-1]] + [(X - 1.4, Z + 2.98)], -1.0, -.02, atras=True)
    extrude(W, 'piedra-cornisa', anillo, -1.2, .36, atras=True)
    # relieve del Tiempo: solo la masa de la figura con alas y la guadaña
    W.plano('piedra-cornisa', [(X - .95, Z + .75), (X + .95, Z + .75), (X + .8, Z + 1.3), (X + .72, Z + 2.35), (X - .72, Z + 2.35), (X - .8, Z + 1.3)], -.06)
    W.plano('cal', [(X - .85, Z + .8), (X + .85, Z + .8), (X + .72, Z + 1.3), (X + .64, Z + 2.28), (X - .64, Z + 2.28), (X - .72, Z + 1.3)], -.03)
    if cerca:
        for pts, d in (([(X - .3, Z + .75), (X + .35, Z + .6), (X + .55, Z + .8), (X + .3, Z + 1.5), (X - .2, Z + 1.9), (X - .4, Z + 1.4)], .16),
                       ([(X - .35, Z + 1.95), (X - .1, Z + 1.95), (X, Z + 2.1), (X - .1, Z + 2.3), (X - .35, Z + 2.3), (X - .42, Z + 2.1)], .18),
                       ([(X, Z + 1.7), (X + .45, Z + 1.3), (X + .62, Z + 1.9), (X + .4, Z + 2.4), (X + .1, Z + 2.35)], .08)):
            extrude(W, 'cal', pts, -.1, d)
        barra(M, 'hierro', W.g(X - .62, .22, Z + 1.75), W.g(X + .6, .22, Z + 1.1), .035); barra(M, 'hierro', W.g(X - .62, .22, Z + 1.75), W.g(X - .6, .22, Z + .95), .05)
    # medios frontones curvos a los lados y pináculos
    for sg in (-1, 1):
        A = [(X + sg * (4.35 - 2.0 * math.sin(math.pi / 2 * i / N * .8)), Z + 1.75 * (1 - math.cos(math.pi / 2 * i / N * .8)) * 1.0 + .0) for i in range(N + 1)]
        A = [(X + sg * (4.35 - 1.9 * (1 - math.cos(math.pi / 2 * i / N))), Z + 1.75 * math.sin(math.pi / 2 * i / N)) for i in range(N + 1)]
        cuerpo = A + [(A[-1][0], Z)]
        extrude(W, 'cal-crema', cuerpo[::sg], -1.0, .12, atras=True)
        c = (X + sg * 4.35, Z)
        gr = [(c[0] + (x - c[0]) * 1.0 + sg * .16, z + .16) for x, z in A] + [(x - sg * .0, z - .04) for x, z in A[::-1]]
        extrude(W, 'piedra-cornisa', gr[::sg], -1.1, .5, atras=True)
        px = X + sg * 3.55
        W.bloque('cal-crema', px - .55, px + .55, Z, Z + 2.35, -1.05, -2.15); W.bloque('piedra-cornisa', px - .7, px + .7, Z + 2.35, Z + 2.5, -.9, -2.3)
        W.bloque('cal-crema', px - .42, px + .42, Z + 2.5, Z + 2.9, -1.18, -2.02)
        x, y = W.l.p(px, -1.6)
        revolucion(M, 'piedra-cornisa', x, y, [(.55, Z + 2.9), (.09, Z + 4.4), (0, Z + 4.45)], 4, P.g + math.pi / 4)
        if cerca: barra(M, 'piedra-cornisa', (x, y, Z + 4.35), (x, y, Z + 4.8), .05); barra(M, 'piedra-cornisa', W.g(px - .16, -1.6, Z + 4.62), W.g(px + .16, -1.6, Z + 4.62), .05)
    # cruz trebolada
    zc = Z + 3.8
    W.bloque('piedra-cornisa', X - .45, X + .45, zc - .1, zc + .2, .1, -.9)
    W.bloque('piedra-cornisa', X - .13, X + .13, zc + .2, zc + 2.2, -.27, -.53); W.bloque('piedra-cornisa', X - .55, X + .55, zc + 1.4, zc + 1.66, -.28, -.52)
    for s, z in ((X - .58, zc + 1.53), (X + .58, zc + 1.53), (X, zc + 2.2)):
        extrude(W, 'piedra-cornisa', [(s + .24 * math.cos(math.pi * k / 4), z + .24 * math.sin(math.pi * k / 4)) for k in range(0, 8, 1 if cerca else 2)], -.5, -.3, atras=True)
    # cara interior: espadaña con arco entre dos dados
    paso(I, 'cal-crema', X - 1.55, X + 1.55, Z, Z + 2.7, X, Z + 1.35, .8, -1.1, -.2)
    I.anillo('cal-crema', X, Z + 1.35, .8, .2, -.08); I.bloque('piedra-cornisa', X - 1.75, X + 1.75, Z + 2.7, Z + 2.85, .05, -1.3)
    p, anillo = segmento(X, Z + 2.85, 1.75, .75, .16)
    extrude(I, 'cal-crema', [(X + 1.65, Z + 2.85)] + [(x, y - .12) for x, y in p[1:-1]] + [(X - 1.65, Z + 2.85)], -1.1, -.15, atras=True); extrude(I, 'piedra-cornisa', anillo, -1.3, .05, atras=True)
    for sg in (-1, 1):
        s = X + sg * 3.3
        I.bloque('cal-crema', s - .85, s + .85, Z, Z + 1.75, -.15, -1.6); I.bloque('piedra-cornisa', s - .98, s + .98, Z + 1.75, Z + 1.95, 0, -1.75)
    x, y = I.l.p(X, -.6); barra(M, 'piedra-cornisa', (x, y, Z + 3.5), (x, y, Z + 4.4), .07); barra(M, 'piedra-cornisa', I.g(X - .28, -.6, Z + 4.1), I.g(X + .28, -.6, Z + 4.1), .07)
    if cerca:                                                # reja de hierro
        for k in range(6): barra(M, 'hierro', W.g(X - 1.6 + k * 3.2 / 5, -5, 0), W.g(X - 1.6 + k * 3.2 / 5, -5, 3.4), .025, 3)
        for z in (.3, 1.6, 3.4): barra(M, 'hierro', W.g(X - 1.65, -5, z), W.g(X + 1.65, -5, z), .05)
        # muros bajos a los lados de la entrada, medidos en Catastro
    for a, b in (((106.64, -50.31), (114.04, -45.41)), ((90.65, -25.27), (96.25, -19.4))):
        L = math.dist(a, b); nx, ny = -(b[1] - a[1]) / L * .35, (b[0] - a[0]) / L * .35
        pl = [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]
        M.prisma('cal', pl, -3, 4.3); M.prisma('teja', [(x + (x - (a[0] + b[0]) / 2) * .02, y + (y - (a[1] + b[1]) / 2) * .02) for x, y in pl], 4.3, 4.5, base=True)

    # Capilla de piedra
    w, L, ZA, ZV = 5.6, 17.6, 9.4, 12.2
    F = Muro(M, K(-w, 0), K(w, 0), SEG)
    M.prisma('piedra', K.rect(-w, w, 0, L), -3, ZA)
    extrude(F, 'piedra', [(-.1, ZA), (2 * w + .1, ZA), (w, ZV + .1)], -.5, .04, 'piedra-cornisa', True)
    extrude(F, 'piedra-cornisa', [(-.25, ZA - .05), (0, ZA - .05), (w, ZV), (2 * w, ZA - .05), (2 * w + .25, ZA - .05), (w, ZV + .25)], -.55, .2, atras=True)
    dos_aguas(M, 'teja', K, -w - .7, w + .7, .5, L + .5, ZA - .35, ZV - ZA + .3, 'piedra', 'v')
    F.rect('hueco', w - 3.75, w + 3.75, 0, 2.95); F.bloque('piedra-cornisa', w - 4.0, w + 4.0, 2.95, 3.4, .25)
    for s in (w - 3.75, w - 1.25, w + 1.25, w + 3.75):
        x, y = F.l.p(s, .05); revolucion(M, 'piedra', x, y, [(.2, 0), (.17, 2.6), (.3, 2.75), (.3, 2.95)], 8 if cerca else 4)
    F.anillo('piedra-cornisa', w, 4.5, 3.95, .32, .14)
    for sg in (-1, 1): F.bloque('piedra-cornisa', w + sg * 4.1 - .35, w + sg * 4.1 + .35, 4.05, 4.5, .28)
    F.bloque('piedra', w - .72, w + .72, 4.65, 7.9, .1); F.rect('vidrio-vitral', w - .5, w + .5, 4.85, 7.7, .13); F.bloque('piedra-cornisa', w - .8, w + .8, 4.45, 4.65, .25)
    if cerca:
        F.rect('piedra-lapida', w - .26, w + .26, 5.0, 7.0, .16)
        for k in range(15): F.bloque('hierro', w - 3.5 + k * .5 - .03, w - 3.5 + k * .5 + .03, 0, 2.9, .08)
    # espadaña con dos campanas
    e = [(w - 1.55, ZV - .9), (w + 1.55, ZV - .9), (w + 1.1, ZV + 1.7), (w, ZV + 2.3), (w - 1.1, ZV + 1.7)]
    arc = [(w + .68 * math.cos(math.pi * i / SEG), ZV + .95 + .68 * math.sin(math.pi * i / SEG)) for i in range(SEG + 1)]
    h2 = SEG // 2
    for d, sg in ((-1.2, 1), (-1.9, -1)):
        for qd in ([e[0], (w - .68, ZV - .9)] + arc[h2:][::-1] + [e[3], e[4]], [(w + .68, ZV - .9), e[1], e[2], e[3]] + arc[:h2 + 1][::-1]):
            M.cara('cal', [F.g(s, d, z) for s, z in qd[::sg]])
    hoyo = [(w + .68, ZV - .9)] + arc + [(w - .68, ZV - .9)]
    for a, b in list(zip(hoyo, hoyo[1:])): M.cara('cal', [F.g(a[0], -1.2, a[1]), F.g(b[0], -1.2, b[1]), F.g(b[0], -1.9, b[1]), F.g(a[0], -1.9, a[1])])
    for a, b in ((e[1], e[2]), (e[4], e[0])): M.cara('cal', [F.g(a[0], -1.9, a[1]), F.g(b[0], -1.9, b[1]), F.g(b[0], -1.2, b[1]), F.g(a[0], -1.2, a[1])])
    extrude(F, 'teja', [(w - 1.35, ZV + 1.55), (w, ZV + 2.3), (w + 1.35, ZV + 1.55), (w + 1.35, ZV + 1.75), (w, ZV + 2.5), (w - 1.35, ZV + 1.75)], -2.1, -1.0, atras=True)
    for z, r in ((ZV + 1.0, .34), (ZV + .15, .22)) if cerca else ():
        x, y = F.l.p(w, -1.55); revolucion(M, 'hierro', x, y, [(r, z - r), (r * .7, z), (r * .55, z + r * .7), (0, z + r)], 8 if cerca else 5)
    if cerca: barra(M, 'hierro', F.g(w - .8, -1.55, ZV + 1.35), F.g(w + .8, -1.55, ZV + 1.35), .05); barra(M, 'hierro', F.g(w - .8, -1.55, ZV + .4), F.g(w + .8, -1.55, ZV + .4), .05)
    x, y = F.l.p(w, -1.55); barra(M, 'hierro', (x, y, ZV + 2.4), (x, y, ZV + 3.4), .04); barra(M, 'hierro', F.g(w - .3, -1.55, ZV + 3.05), F.g(w + .3, -1.55, ZV + 3.05), .04)
    return M
