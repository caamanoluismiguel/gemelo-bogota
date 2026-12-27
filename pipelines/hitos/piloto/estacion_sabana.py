"""Estación de la Sabana: edificio de pasajeros. Planta: Catastro. Fachada: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, revolucion, limpia, barra

PROCEDENCIA = ('MEDIDO: planta, frente de 53,6 m y pabellones salientes, Catastro Bogotá. '
               'DEDUCIDO: alturas y vanos por proporción con ese frente en «Estación de la Sabana 2010 (retocada)»; costado occidental en «Estación de La Sabana.JPG»; techos rojos en la foto aérea de la Policía. '
               'SUPUESTO: costado oriental igual al occidental, forma de los techos y altura del cuerpo de atrás. No se modelan las bodegas ni los andenes.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 20.4, 'altura_tipo': 'deducida'}
HUELLAS = [656491, 656492]
FOTOS = ['Estación de la Sabana 2010 (retocada).jpg', 'Estación de La Sabana.JPG', 'DIRECCIÓN DE TRÁNSITO Y TRANSPORTE POLICÍA NACIONAL.JPG']
ORIGEN = (-74.08325, 4.60724)
COLORES = {'piedra': ((216, 200, 164), .9, 0), 'piedra-relieve': ((228, 214, 180), .9, 0), 'piedra-cornisa': ((186, 168, 134), .92, 0), 'piedra-zocalo': ((170, 156, 130), .95, 0),
           'vidrio': ((52, 58, 66), .25, 0), 'hierro': ((36, 38, 42), .5, .5), 'metal-teja': ((150, 66, 62), .7, 0), 'bronce': ((66, 62, 54), .5, .4)}
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'estacion-sabana-huella.json')))['piezas']}
A, B, C, D = (-26.0, 10.2), (17.68, -20.94), (30.84, -2.43), (-17.34, 23.81)
E = Marco(*A, math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])))
cam = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(cam(26.8, -44, 2.2), cam(26.8, 0, 8.2), 29), (cam(-14, -42, 34), cam(26, 6, 6), 34), (cam(6, -17, 1.8), cam(27, 0, 10.5), 24)]
SOL = -15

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
    M = Malla('estacion-sabana')
    SEG = 10 if cerca else 5; Muro.fino = cerca
    # Volúmenes
    M.prisma('piedra', [A, B, C, (28.15, -.58), (17.51, 6.73), (14.32, 1.99), (-15.74, 22.63), D], -3, 13.2, 'piedra-zocalo')
    M.prisma('piedra', P[656492], -3, 9.0, 'metal-teja')
    F = Muro(M, A, B, SEG)
    M.prisma('piedra', E.rect(15.8, 38, 0, 14), 13, 16.1, 'piedra-zocalo')
    for u0, u1, v0, v1, z, h in ((1.5, 15, 1.5, 14, 13.25, 3.2), (38.8, 52, 1.5, 17, 13.25, 3.2), (17, 36.8, 1.5, 13, 16.15, 2.6)):   # techos rojos a cuatro aguas
        k = min(u1 - u0, v1 - v0) / 2; m = (v0 + v1) / 2
        a, b, c, d = [(*E(*p), z) for p in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        if u1 - u0 > v1 - v0: e, f = (*E(u0 + k, m), z + h), (*E(u1 - k, m), z + h); q = ([a, b, f, e], [b, c, f], [c, d, e, f], [d, a, e])
        else: e, f = (*E((u0 + u1) / 2, v0 + k), z + h), (*E((u0 + u1) / 2, v1 - k), z + h); q = ([a, b, e], [b, c, f, e], [c, d, f], [d, a, e, f])
        for x in q: M.cara('metal-teja', x)

    def ventanal(W, c, z0, z1, a, d=.03, arco=False):
        """Ventana alta de hierro: paño de vidrio y rejilla."""
        if arco: W.vano('vidrio', c, z0, z1 - a, a, d)
        else: W.rect('vidrio', c - a, c + a, z0, z1, d)
        if not cerca: return
        for k in (-.5, 0, .5): W.rect('hierro', c + k * a - .035, c + k * a + .035, z0, z1 - (a * (.14 if k else 0) if arco else 0), d + .03)
        n = max(2, round((z1 - z0) / 1.1))
        for k in range(1, n): W.rect('hierro', c - a, c + a, z0 + (z1 - z0 - (a if arco else 0)) * k / n - .035, z0 + (z1 - z0 - (a if arco else 0)) * k / n + .035, d + .04)

    def ala(W, cols, vent, s0, s1):
        """Cuerpo de orden gigante: zócalo, columnas adosadas, ventanas corridas, cornisa y antepecho."""
        fr = W is F; e0, e1 = (fr and s0 == 0), (fr and s1 > W.L - .1)     # solo la fachada dobla las esquinas
        W.bloque('piedra-zocalo', s0 - .5 * e0, s1 + .5 * e1, -3, 1.9, .5)
        b = [s0] + [x for c in vent for x in (c - 1.15, c + 1.15)] + [s1]
        for i in range(0, len(b), 2): W.bloque('piedra', b[i], b[i + 1], 1.9, 11.75, .22)
        for c in vent:
            ventanal(W, c, 1.95, 11.75, 1.13)
            W.bloque('hierro', c - 1.13, c + 1.13, 6.3, 7.0, .12)
        for c in cols:
            if cerca:
                W.bloque('piedra-relieve', c - .68, c + .68, 1.9, 2.3, .62)
                x = [c - .55, c - .4, c - .14, c + .14, c + .4, c + .55]; h = [.24, .42, .5, .5, .42, .24]
                for k in range(5):
                    M.cara('piedra-relieve', [W.g(x[k], h[k], 2.3), W.g(x[k + 1], h[k + 1], 2.3), W.g(x[k + 1], h[k + 1], 11.3), W.g(x[k], h[k], 11.3)])
                for k in (-.27, 0, .27): W.rect('piedra-cornisa', c + k - .03, c + k + .03, 2.4, 11.2, .53 if k == 0 else .5)
            else: W.bloque('piedra-relieve', c - .55, c + .55, 1.9, 11.3, .45)
            W.bloque('piedra-relieve', c - .72, c + .72, 11.3, 11.75, .66)
        for z0, z1, d in ((12.55, 12.85, .75), (12.85, 13.2, 1.25)): W.bloque('piedra-cornisa', s0 - d * e0, s1 + d * e1, z0, z1, d)
        if fr: W.bloque('piedra', s0 - .5 * e0, s1 + .5 * e1, 11.75, 12.55, .5)
        else: W.bloque('piedra', s0, s1, 11.75, 12.55, .5)
        h = 0 if fr else .4
        W.bloque('piedra', s0 + h - .3 * e0, s1 - h + .3 * e1, 13.2, 14.6, .3, -.25); W.bloque('piedra-cornisa', s0 + h - .42 * e0, s1 - h + .42 * e1, 14.6, 14.8, .42, -.37)
        for c in cols: W.bloque('piedra', c - .55, c + .55, 13.2, 15.1, .4, -.35)
        if cerca:
            for a, c in zip(cols, cols[1:]):
                m = (a + c) / 2; g = (c - a - 1.5) / 4
                for x in (m - g, m + g): W.bloque('piedra-cornisa', x - g + .1, x + g - .1, 13.65, 14.3, .34)

    ala(F, (.8, 5.5, 10.3, 15.0), (3.2, 7.95, 12.65), 0, 15.8)
    ala(F, (38.7, 43.35, 48.1, 52.8), (41.0, 45.75, 50.45), 38.0, F.L)
    for a, b in ((B, C), (D, A)):
        W = Muro(M, a, b, SEG); n = round(W.L / 4.7); p = (W.L - 1.6) / n
        ala(W, [.8 + p * k for k in range(n + 1)], [.8 + p * (k + .5) for k in range(n)], 0, W.L)

    # Cuerpo central: planta baja almohadillada, columnata alta
    cen = (23.1, 26.6, 30.15)
    for s0, s1, d, vs, zv in ((15.8, 20.75, 1.95, (18.25,), 1.9), (20.75, 32.8, 1.0, cen, 0), (32.8, 38.0, 1.95, (35.4,), 1.9)):
        F.bloque('piedra', s0, s1, -3, 7.0, d - .3)
        b = [s0] + [x for c in vs for x in (c - 1.15, c + 1.15)] + [s1]
        W = Muro(M, F.l.p(0, d), F.l.p(F.L, d), SEG); V = Muro(M, F.l.p(0, d - .3), F.l.p(F.L, d - .3), SEG)
        for i, c in enumerate(vs):
            paso(M, W, 'piedra', s0 if i == 0 else (vs[i - 1] + c) / 2, s1 if i == len(vs) - 1 else (c + vs[i + 1]) / 2, zv - (3 if zv == 0 else 0), 7.0, c, 5.15, 1.12, -.3, 0)
            ventanal(V, c, max(zv, .02), 6.27, 1.12, .03, True)
            W.anillo('piedra-relieve', c, 5.15, 1.12, .28, .08); W.bloque('piedra-relieve', c - .17, c + .17, 6.2, 6.85, .18)
        if zv: W.bloque('piedra-zocalo', s0 - .1, s1 + .1, -3, 1.9, .12)
        if cerca:                                            # juntas del almohadillado
            for k in range(5):
                for i in range(0, len(b), 2): W.rect('piedra-cornisa', b[i] + (.3 if i else 0), b[i + 1] - (.3 if i + 2 < len(b) else 0), 2.3 + k * .62, 2.35 + k * .62, .02)
        W.bloque('piedra-cornisa', s0 - .1, s1 + .1, 7.0, 7.35, .3, -1.0)
        # baranda
        W.bloque('piedra-relieve', s0, s1, 8.2, 8.4, .1, -.3); W.bloque('piedra-relieve', s0, s1, 7.35, 7.5, .08, -.28)
        cs = ((16.3, 20.1) if s0 < 16 else (33.5, 37.4)) if zv else (21.45, 24.85, 28.4, 31.95)
        for a, c in zip(cs, cs[1:]):
            if not cerca: W.bloque('piedra-relieve', a + .5, c - .5, 7.5, 8.2, -.04, -.14); continue
            n = round((c - a - 1.2) / .34)
            for k in range(n):
                s = a + .6 + (c - a - 1.2) * (k + .5) / n
                W.bloque('piedra-relieve', s - .09, s + .09, 7.5, 8.2, 0, -.18)
        U = Muro(M, F.l.p(0, d - 1.0), F.l.p(F.L, d - 1.0), SEG)
        U.bloque('piedra', s0, s1, 7.0, 14.4, 0, -d - .1 + 1.0)
        for c in vs:
            ventanal(U, c, 8.0, 13.0, 1.1, .03, True); U.anillo('piedra-relieve', c, 11.9, 1.1, .25, .16)
            for sg in (-1, 1) if cerca else (): U.bloque('piedra-relieve', c + sg * 1.22 - .12, c + sg * 1.22 + .12, 8.4, 11.9, .15)
        for c in cs:                                         # columnas corintias
            x, y = W.l.p(c, -.12)
            W.bloque('piedra', c - .5, c + .5, 7.35, 8.45, .3, -.62)
            revolucion(M, 'piedra-relieve', x, y, [(.48, 8.45), (.48, 8.6), (.38, 8.7), (.33, 13.35), (.3, 13.4), (.42, 13.9), (.52, 14.2)] if cerca else [(.4, 8.45), (.33, 13.4), (.5, 14.2)], 10 if cerca else 4)
            W.bloque('piedra-relieve', c - .5, c + .5, 14.2, 14.4, .38, -.62)
            U.bloque('piedra', c - .36, c + .36, 7.4, 14.4, .14)
        W.bloque('piedra', s0, s1, 14.4, 15.35, .3, -d)
        for z0, z1, e in ((15.35, 15.6, .5), (15.6, 15.8, .75), (15.8, 16.1, 1.15)):
            q = e if zv else -e
            W.bloque('piedra-cornisa', s0 - q, s1 + q, z0, z1, e, -d)
        W.bloque('piedra', s0, s1, 16.1, 17.35 + (.3 if zv else 0), .1, -d if zv else -.6); W.bloque('piedra-cornisa', s0 - .1, s1 + .1, 17.35 + (.3 if zv else 0), 17.55 + (.3 if zv else 0), .24, -d if zv else -.75)
        if zv:                                               # remate rebajado de los pabellones, con el año
            m = (s0 + s1) / 2
            extrude(M, W, 'piedra-cornisa', [(s0 + .1, 17.85), (s1 - .1, 17.85), (s1 - 1.0, 18.2), (m, 18.35), (s0 + 1.0, 18.2)], -d, .1, atras=True)
            W.bloque('piedra-cornisa', m - 1.0, m + 1.0, 16.6, 17.3, .16); W.bloque('piedra-relieve', m - .88, m + .88, 16.7, 17.2, .2)
        elif cerca:
            for a, c in ((21.0, 22.2), (22.4, 24.6), (28.9, 31.0), (31.2, 32.5)): W.bloque('piedra-cornisa', a, c, 16.5, 17.1, .15)
    # letrero en relieve corrido, sin texto; marquesina de hierro y vidrio
    W = Muro(M, F.l.p(0, 1.0), F.l.p(F.L, 1.0), SEG)
    if cerca: W.bloque('piedra-cornisa', 23.0, 30.4, 14.8, 15.05, .32)
    W.bloque('hierro', 21.2, 32.4, 5.05, 5.22, 3.2); W.bloque('hierro', 21.2, 32.4, 5.22, 5.55, 3.25, 3.15)
    if cerca:
        for s in (21.4, 24.85, 28.4, 32.2): barra(M, 'hierro', W.g(s, .05, 7.6), W.g(s, 3.1, 5.3), .035, 3)
    # Escudo y cóndor
    X = 26.7
    W.bloque('piedra', X - 1.75, X + 1.75, 16.1, 17.9, .3, -.8)
    e = [(X - .85, 17.0), (X, 16.2), (X + .85, 17.0), (X + .95, 18.4), (X, 18.65), (X - .95, 18.4)]
    extrude(M, W, 'piedra-relieve', e, -.5, .55, atras=True)
    if cerca:
        extrude(M, W, 'piedra-cornisa', [(X + (s - X) * .72, 17.4 + (z - 17.4) * .72) for s, z in e], .5, .62)
        for sg in (-1, 1):
            for k in range(3): barra(M, 'piedra-relieve', W.g(X + sg * .7, .4, 16.8 + k * .3), W.g(X + sg * (1.7 - k * .1), .35, 17.2 + k * .5), .12)
    x, y = W.l.p(X, 0)
    revolucion(M, 'bronce', x, y, [(.0, 18.6), (.32, 18.8), (.36, 19.2), (.2, 19.6), (.13, 19.75), (.0, 19.8)], 8 if cerca else 5)
    barra(M, 'bronce', W.g(X - .05, 0, 19.65), W.g(X - .3, .3, 19.6), .08)
    for q in ([(X + .1, 18.95), (X + .35, 18.9), (X + 1.0, 19.7), (X + 1.45, 20.4), (X + 1.0, 20.25), (X + .6, 19.9), (X + .15, 19.45)],
              [(X - .1, 19.4), (X - .7, 19.55), (X - 1.4, 19.75), (X - 1.95, 19.6), (X - 1.2, 19.1), (X - .7, 18.95), (X - .1, 18.95)]):
        extrude(M, W, 'bronce', q, -.12, .04, atras=True)
    barra(M, 'bronce', W.g(X, -.1, 18.9), W.g(X + .1, -.9, 18.7), .15)
    return M
