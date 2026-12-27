"""Plaza de mercado de Las Cruces. Planta: Catastro. Fachada de ladrillo y molduras crema: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta en H con esquinas ochavadas, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: zócalo de ladrillo, vanos con reja, fajas crema, cornisa, portal en arco y ochavas por proporción con los tramos de 4 m en las fotos «Edificio de la Plaza Galería del Mercado del barrio Las Cruces 2» y «2018 Bogotá plaza de mercado de Las Cruces»; cubiertas rojas y claras con lucernario en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: alto de las cubiertas y fachadas a los dos patios y al oriente, repetidas de la principal; el escudo de piedra del portal es un volumen simple.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 11.4, 'altura_tipo': 'deducida', 'altura_que': 'lucernario de la cubierta'}
COLORES = {'ladrillo': ((178, 92, 62), .9, 0), 'cal': ((236, 228, 206), .9, 0), 'cal-sombra': ((206, 196, 172), .9, 0), 'sombra': ((44, 36, 34), .95, 0), 'hierro': ((112, 54, 42), .6, .3),
           'metal-rojo': ((172, 58, 62), .6, .1), 'metal-claro': ((232, 220, 218), .5, .1), 'piedra-oscura': ((104, 72, 58), .95, 0), 'concreto': ((160, 156, 148), .95, 0)}
ORIGEN = (-74.07816, 4.58752)
HUELLAS = [598218]
FOTOS = ['File:Edificio de la Plaza Galería del Mercado del barrio Las Cruces 2.jpg', 'File:2018 Bogotá plaza de mercado de Las Cruces.jpg']
PLANTA = [(-16.6, 25.4), (-16.5, 26.65), (-11.3, 29.1), (-4.85, 26.97), (-3.04, 25.53), (-.99, 22.25), (3.33, 20.84), (1.78, 15.71), (-3.01, 17.11), (-4.92, 8.83), (9.1, 4.75), (11.44, 13.03), (7.62, 14.21), (9.06, 19.21), (12.29, 18.17), (17.0, 20.78), (25.0, 18.5),
          (27.71, 13.63), (22.44, -4.99), (20.98, -9.95), (16.14, -26.24), (15.76, -27.12), (11.2, -29.7), (3.12, -27.29), (.45, -22.6), (-3.13, -21.6), (-1.59, -16.52), (3.19, -17.96), (5.16, -9.7), (-8.82, -5.51), (-11.23, -13.77), (-7.42, -14.98), (-8.86, -19.87), (-13.49, -18.58),
          (-17.4, -21.4), (-25.5, -19.2), (-28.4, -14.4), (-23.13, 2.37), (-23.5, 2.5), (-21.4, 9.8), (-21.18, 9.71)][::-1]
PATIOS = {(3.33, 20.84), (1.78, 15.71), (-3.01, 17.11), (-4.92, 8.83), (9.1, 4.75), (11.44, 13.03), (7.62, 14.21), (9.06, 19.21), (-3.13, -21.6), (-1.59, -16.52), (3.19, -17.96), (5.16, -9.7), (-8.82, -5.51), (-11.23, -13.77), (-7.42, -14.98), (-8.86, -19.87)}
CAMARAS = [((-38, -9, 1.7), (-21.8, 6.5, 5.0), 24), ((-52, 20, 36), (-2, 0, 3), 34), ((-38, -23.5, 1.7), (-26.2, -15.6, 4.8), 26)]
SOL = 200


def hacer(cerca=True):
    M = Malla('cruces'); seg = 8 if cerca else 4; n = len(PLANTA)
    M.prisma('cal', PLANTA, -3, 7.3, 'concreto')
    D = 0                                   # detalle del muro: 2 la fachada occidental de cerca, 1 los demás, 0 de lejos
    def poligono(W, m, pts, d, d0=0.0, frente=True):
        """Placa de contorno libre con sus cantos."""
        if frente: W.plano(m, pts, d)
        for a, b in zip(pts, pts[1:] + pts[:1]): M.cara(m, [W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d, b[1]), W.g(a[0], d, a[1])])
    def reja(W, s0, s1, z0, z1, d=.05):
        k = max(2, round((s1 - s0) / .34))
        for i in range(1, k): s = s0 + (s1 - s0) * i / k; W.rect('hierro', s - .022, s + .022, z0, z1, d + .03)
        for z in (z0 + .12, z1 - .16): W.rect('hierro', s0, s1, z, z + .05, d + .05)
        W.anillo('hierro', (s0 + s1) / 2, (z0 + z1) / 2, .34, .06, d + .07, 0, 2 * math.pi)
    def cornisa(W, a, b, D):
        W.bloque('cal', a, b, 7.35, 7.6, .4, -.35)
        if D == 1: W.rect('cal-sombra', a, b, 6.75, 7.1, .05)
        if D > 1:
            W.bloque('cal', a, b, 6.75, 6.95, .16)
            W.bloque('cal', a, b, 7.2, 7.35, .28)
            for i in range(int((b - a) / .4)): s = a + .1 + .4 * i; W.rect('cal-sombra', s, s + .2, 6.98, 7.18, .06)
    def pilastra(W, s, D, a=.24):
        if not D: return
        W.bloque('cal', s - a, s + a, 2.2, 6.75, .15)
        if D > 1:
            W.bloque('cal', s - a - .1, s + a + .1, 2.2, 2.75, .24); W.bloque('cal', s - a - .06, s + a + .06, 5.35, 5.7, .2)
            for z in (3.0, 3.75, 4.5, 5.85, 6.35): W.rect('ladrillo', s - a + .03, s + a - .03, z, z + .36, .18)
    def tramo(W, a, b, D):
        """Tramos de 4 m: faja, vano enrejado y antepecho de ladrillo."""
        k = max(1, round((b - a) / 4)); w = (b - a) / k
        for i in range(k):
            s0, s1 = a + w * i + .42, a + w * (i + 1) - .42
            if D: W.plano('sombra', [(s0, 3.85), (s1, 3.85), (s1, 5.45), (s1 - .3, 5.75), (s0 + .3, 5.75), (s0, 5.45)], .04); W.bloque('cal', s0 - .1, s1 + .1, 3.62, 3.85, .22)
            else: W.rect('sombra', s0, s1, 3.85, 5.75, .04)
            W.rect('ladrillo', s0 + .05, s1 - .05, 3.0, 3.45, .06); W.rect('ladrillo', s0, s1, 5.95, 6.65, .06)
            if D > 1: reja(W, s0, s1, 3.85, 5.72)
        for i in range(k + 1): pilastra(W, min(max(a + w * i, a + .26), b - .26), D)
        cornisa(W, a, b, D)
        for i in range(1, k) if D > 1 else (): revolucion(M, 'cal', *W.l.p(a + w * i, .1), [(.24, 7.6), (.2, 7.95), (0, 8.2)], 4)
    def ochava(W, D):
        L, c = W.L, W.L / 2; r = min(.95, L * .2)
        W.vano('sombra', c, 3.6, 5.2, r, .04); W.rect('ladrillo', c - r, c + r, 2.8, 3.2, .06)
        if D < 2: cornisa(W, 0, L, 0); W.plano('cal', [(.5, 7.6), (L - .5, 7.6), (L - 1.3, 8.2), (1.3, 8.2)], .1); W.M.cara('cal', [W.g(s, .06, z) for s, z in ((1.3, 8.2), (L - 1.3, 8.2), (L - .5, 7.6), (.5, 7.6))]); return
        W.anillo('cal', c, 5.2, r + .05, .3, .2); W.bloque('cal', c - r - .2, c + r + .2, 3.38, 3.6, .24)
        if D > 1:
            for s in (c - r - .2, c + r + .2): W.bloque('cal', s - .15, s + .15, 3.6, 5.2, .2)
            for i in range(1, 7): s = c - r + 2 * r * i / 7; W.rect('hierro', s - .022, s + .022, 3.6, 5.2 + math.sqrt(max(0, r * r - (s - c) ** 2)), .08)
            W.anillo('hierro', c, 4.5, .34, .06, .1, 0, 2 * math.pi); W.bloque('cal', c - .16, c + .16, 6.05, 6.75, .3)
        for s in (.32, L - .32): W.bloque('cal', s - .32, s + .32, 2.2, 7.6, .22, -.3); W.bloque('cal', s - .36, s + .36, 2.2, 2.8, .32)
        t = [(L - .5, 6.9), (L - .5, 7.6)] + [(c + (c - .5) * math.cos(math.pi * i / seg), 7.6 + .75 * math.sin(math.pi * i / seg)) for i in range(1, seg)] + [(.5, 7.6), (.5, 6.9)]
        poligono(W, 'cal', t, .16, -.3); M.cara('cal', [W.g(s, -.3, z) for s, z in t[::-1]])
        W.plano('ladrillo', [(c + 1.3 * math.cos(math.pi * i / 8), 7.0 + .75 * math.sin(math.pi * i / 8)) for i in range(9)], .19)
    def portal(W, a, b):
        c = (a + b) / 2; m = (b - a) / 2; o = lambda s: 7.6 + 1.75 * (.5 + .5 * math.cos(math.pi * min(1, abs(s - c) / m))) ** .8
        k = 12 if cerca else 4; t = [(b - (b - a) * i / k, o(b - (b - a) * i / k)) for i in range(k + 1)]
        poligono(W, 'cal', [(a, 6.7), (b, 6.7)] + t, .22, -.35); M.cara('cal', [W.g(s, -.35, z) for s, z in ([(a, 6.7), (b, 6.7)] + t)[::-1]])
        for p, q in zip(t, t[1:]): W.plano('cal-sombra', [(q[0], q[1] - .5), (p[0], p[1] - .5), (p[0], p[1] - .28), (q[0], q[1] - .28)], .3); poligono(W, 'cal', [(q[0], q[1] - .14), (p[0], p[1] - .14), (p[0], p[1] + .06), (q[0], q[1] + .06)], .46, .1)
        r = 1.35; W.bloque('cal', c - r - .75, c + r + .75, .5, 6.72, .2); W.vano('sombra', c, .75, 5.5, r, .24); W.anillo('cal', c, 5.5, r + .02, .34, .42); W.anillo('cal-sombra', c, 5.5, r + .42, .2, .34); W.bloque('cal', c - r - .1, c + r + .1, 4.75, 5.1, .4)
        for sg in (-1, 1):
            W.bloque('cal', *sorted((c + sg * r, c + sg * (r + .34))), .75, 5.5, .42); s = c + sg * (r + 1.0); W.bloque('cal', s - .26, s + .26, 2.2, 6.0, .5); W.bloque('cal', s - .34, s + .34, 2.2, 2.8, .62); W.bloque('ladrillo', s - .36, s + .36, -1, 2.2, .6); W.bloque('cal', s - .32, s + .32, 6.0, 6.2, .58)
            q = c + sg * (r + 1.9)
            if cerca:
                for z in (3.0, 3.75, 4.5, 5.25, 6.0): W.rect('ladrillo', q - .25, q + .25, z, z + .4, .05)
        W.rect('hierro', c - r, c + r, .75, 3.6, .27); W.bloque('piedra-oscura', c - .2, c + .2, 7.0, 8.7, .56, .2)
        if cerca:
            for i in range(1, 9): s = c - r + 2 * r * i / 9; W.rect('sombra', s - .03, s + .03, .8, 3.55, .3); W.rect('hierro', s - .022, s + .022, 3.6, 5.5 + math.sqrt(max(0, r * r - (s - c) ** 2)) * .97, .3)
        poligono(W, 'piedra-oscura', [(c - .75, 9.3), (c + .75, 9.3), (c + .6, 9.65), (c + .38, 9.8), (c + .4, 10.5), (c + .16, 10.95), (c - .16, 10.95), (c - .4, 10.5), (c - .38, 9.8), (c - .6, 9.65)], .3, -.2)
        for i in range(4): W.bloque('concreto', c - 2.2 + .15 * i, c + 2.2 - .15 * i, -1, .19 * (i + 1), 1.9 - .35 * i)
    for i in range(n):
        W = Muro(M, PLANTA[i], PLANTA[(i + 1) % n], seg); L = W.L
        D = 0 if not cerca or {PLANTA[i], PLANTA[(i + 1) % n]} <= PATIOS else 2 if min(PLANTA[i][0], PLANTA[(i + 1) % n][0]) < -16.4 else 1
        if L < 2: D and W.bloque('ladrillo', 0, L, -3, 2.2, .1); continue
        P = PLANTA[i]; principal = P == (-21.4, 9.8)
        if principal:
            c = L / 2; [W.bloque('ladrillo', a, b, -3, 2.2, .14) for a, b in ((0, c - 1.36), (c + 1.36, L))]; portal(W, 0, L); continue
        W.bloque('ladrillo', 0, L, -3, 2.2, .14) if D else W.rect('ladrillo', 0, L, -3, 2.2, .06); D > 1 and W.bloque('cal', 0, L, 2.2, 2.45, .1)
        if 3.7 < L < 5.9 and (P in ((27.71, 13.63), (17.0, 20.78), (.45, -22.6), (15.76, -27.12), (11.2, -29.7), (3.12, -27.29), (-13.49, -18.58), (-17.4, -21.4), (-25.5, -19.2), (-28.4, -14.4), (-11.3, 29.1), (-.99, 22.25), (25.0, 18.5))): ochava(W, D)
        elif P == (20.98, -9.95): cornisa(W, 0, L, D); W.vano('hierro', L / 2, .4, 4.6, 1.3, .16); D and W.anillo('cal', L / 2, 4.6, 1.3, .35, .24); pilastra(W, .5, D); pilastra(W, L - .5, D)
        elif L > 6.5: tramo(W, 0, L, D)
        else: cornisa(W, 0, L, D); pilastra(W, .3, D); pilastra(W, L - .3, D); W.rect('ladrillo', .8, L - .8, 3.0, 6.4, .06)
    # Cubiertas: dos naves de faldones radiales con lucernario, y el puente entre ellas
    def techo(C, u, v, oc, z0, z1):
        """Octágono alargado: faldones a cada borde desde la cumbrera."""
        E = [(-u + oc, -v), (u - oc, -v), (u, -v + oc), (u, v - oc), (u - oc, v), (-u + oc, v), (-u, v - oc), (-u, -v + oc)]; R = u - v; cl = lambda x: max(-R, min(R, x)); g = lambda p, z: (*C(*p), z)
        for a, b in zip(E, E[1:] + E[:1]):
            k = (6 if cerca else 4) if abs(a[1] - b[1]) < .1 else 3 if cerca else 1
            for i in range(k):
                p, q = [(a[0] + (b[0] - a[0]) * f / k, a[1] + (b[1] - a[1]) * f / k) for f in (i, i + 1)]; rp, rq = (cl(p[0]), 0), (cl(q[0]), 0)
                if k > 3 : rp, rq = (-R + 2 * R * (p[0] + u - oc) / (2 * (u - oc)), 0), (-R + 2 * R * (q[0] + u - oc) / (2 * (u - oc)), 0)
                M.cara('metal-rojo' if i % 3 != 1 or k <= 3 else 'metal-claro', [g(p, z0), g(q, z0), g(rq, z1)] + ([g(rp, z1)] if math.dist(rp, rq) > .05 else []))
        M.prisma('metal-claro', C.rect(-R, R, -1.5, 1.5), z1 - 1.0, z1 + .55); q = [(-R - .3, 1.9), (R + .3, 1.9)]
        for sg in (-1, 1):
            f = [g((-R - .3, 0), z1 + 1.1), g((-R - .3, sg * 1.9), z1 + .5), g((R + .3, sg * 1.9), z1 + .5), g((R + .3, 0), z1 + 1.1)]; M.cara('metal-rojo', f if sg < 0 else f[::-1])
        for x, s in ((-R, -1), (R, 1)): f = [g((x, -1.5), z1 + .5), g((x, 1.5), z1 + .5), g((x, 0), z1 + 1.0)]; M.cara('metal-claro', f if s > 0 else f[::-1])
    A = Marco(-14.4, 4.4, 73.4); B = Marco(13.6, -4.4, 73.4)
    techo(A, 23.2, 8.0, 4.6, 7.45, 10.3); techo(B, 23.0, 7.7, 4.6, 7.45, 10.3)
    K = Marco(-.2, -.3, -16.6); g = lambda u, v, z: (*K(u, v), z)
    for sg in (-1, 1):
        f = [g(-12.5, sg * 6.9, 7.45), g(12.5, sg * 6.9, 7.45), g(12.5, 0, 9.7), g(-12.5, 0, 9.7)]; M.cara('metal-claro', f if sg < 0 else f[::-1])
        for i in range(5 if cerca else 0): u = -5 + 2.5 * i; f = [g(u - .35, sg * 6.9, 7.5), g(u + .35, sg * 6.9, 7.5), g(u + .35, 0, 9.76), g(u - .35, 0, 9.76)]; M.cara('metal-rojo', f if sg < 0 else f[::-1])
    return M
