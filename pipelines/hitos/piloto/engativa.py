"""Catedral San Juan Bautista de la Estrada, diócesis de Engativá. Planta y campanario: Catastro. Fachada plegada, vitrales y techo: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro

PROCEDENCIA = ('MEDIDO: planta de la nave con sus muros en diente de sierra y cuadro del campanario, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas, nicho central, vitrales, parteluces, puertas y campanario por proporción con la fachada de 22 m en las fotos «Catedral San Juan Bautista de la Estrada» y «CampanarioSJB»; dos aguas en teja gris y aleros en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: reparto de ladrillo y vidrio en los dientes laterales, según el modelo volumétrico publicado en Commons («Catedral San Juan Bautista.png»), y fachada de atrás ciega. No se modelan la reja ni las figuras de los vitrales.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15.9, 'altura_tipo': 'deducida', 'altura_que': 'campanario'}
COLORES = {'ladrillo': ((166, 94, 66), .9, 0), 'concreto': ((186, 176, 158), .9, 0), 'cal': ((224, 204, 172), .9, 0), 'teja-fibrocemento': ((124, 126, 118), .95, 0), 'metal': ((158, 156, 148), .6, .2),
           'vidrio-vitral': ((38, 50, 92), .2, .2), 'vidrio-ambar': ((206, 150, 60), .3, .1), 'vidrio-verde': ((70, 130, 120), .3, .1), 'sombra': ((44, 40, 40), .95, 0), 'metal-blanco': ((222, 220, 214), .6, .1)}
ORIGEN = (-74.09276, 4.67922)
HUELLAS = [407167, 407098]
FOTOS = ['File:Catedral San Juan Bautista de la Estrada.jpg', 'File:CampanarioSJB.JPG', 'File:Fachada2SJB.JPG', 'File:Catedral San Juan Bautista.png']
CAMARAS = [((30.5, 42.5, 1.7), (17.5, 21.5, 6.2), 24), ((46, 62, 34), (6, 4, 4), 36), ((21.5, 33.5, 1.7), (10, 22, 6.8), 22)]
SOL = 75
T = Marco(-10.6, -20.4, 55.07)
SE, C1, C2, NO = (26.95, 14.13), (21.08, 19.84), (16.27, 23.26), (8.9, 26.85)
OESTE = [(8.47, 26.14), (7.15, 26.83), (4.42, 21.6), (3.74, 21.78), (.96, 16.59), (.28, 16.77), (-2.51, 11.57), (-3.18, 11.75), (-5.97, 6.55), (-6.65, 6.72), (-9.43, 1.53), (-10.11, 1.71), (-12.9, -3.49), (-13.57, -3.32), (-16.36, -8.51), (-17, -8.28), (-19.66, -13.54), (-19.07, -13.95), (-19.59, -15.46)]
ESTE = [(-1.98, -26.02), (-1.42, -26.41), (2.64, -22.14), (2.21, -21.61), (6.17, -17.24), (5.78, -16.67), (9.72, -12.29), (9.32, -11.71), (13.28, -7.33), (12.88, -6.76), (16.84, -2.39), (16.44, -1.8), (20.4, 2.56), (20.0, 3.14), (23.96, 7.52), (23.56, 8.1), (27.52, 12.46), (26.42, 13.46)]


def alto(p):
    return 8.7 + 2.9 * (1 - abs(T.inv(*p)[1]) / 11)


def hacer(cerca=True):
    M = Malla('engativa')
    def pared(m, p, q, z0=-3): M.cara(m, [(*p, z0), (*q, z0), (*q, alto(q) - .1), (*p, alto(p) - .1)])
    # Muros laterales: cada diente lleva ladrillo y un vitral alto
    for L in ([NO] + OESTE, ESTE + [SE]):
        for p, q in zip(L, L[1:]):
            pared('ladrillo', p, q); W = Muro(M, p, q)
            if W.L < 4: continue
            z = min(alto(p), alto(q)) - .5; a, b = W.L * .45, W.L - .15
            W.bloque('concreto', a, b, .5, z, .1)
            for i in range(3): h = (z - .7) / 3; W.rect('vidrio-vitral', a + .15, b - .15, .7 + h * i, .55 + h * (i + 1), .13)
            if cerca:
                for i in range(1, 4): s = a + (b - a) * i / 4; W.rect('concreto', s - .025, s + .025, .7, z - .15, .16)
    p, q = OESTE[-1], ESTE[0]; m = T(0, 0)
    M.cara('ladrillo', [(*p, -3), (*q, -3), (*q, alto(q) - .1), (*m, alto(m) - .1), (*p, alto(p) - .1)])

    def ala(W, inv):
        """Ala de la fachada: ladrillo afuera, tres vitrales junto al nicho y marco de concreto."""
        X = (lambda s: W.L - s) if inv else (lambda s: s); h = lambda s: alto(W.l.p(X(s), 0))
        def pl(m, pts, d): W.plano(m, [(X(s), z) for s, z in (pts[::-1] if inv else pts)], d)
        def blo(m, a, b, z0, z1, d, d0=0): W.bloque(m, *sorted((X(a), X(b))), z0, z1, d, d0)
        L = W.L; pared('concreto', W.l.p(0, 0), W.l.p(L, 0)); k = L * .5
        pl('ladrillo', [(.18, .75), (k - .15, .75), (k - .15, h(k) - .35), (.18, h(0) - .35)], .06); blo('sombra', k * .5 - .05, k * .5 + .05, 3.9, 4.35, .1)
        a, b = k + .08, L - .5
        for z0, z1 in ((.8, 3.05), (3.45, 5.75), (6.1, None)):
            t = [(b, z1), (a, z1)] if z1 else [(b, h(b) - .55), (a, h(a) - .55)]
            pl('vidrio-vitral', [(a, z0), (b, z0)] + t, .04)
            if cerca:
                for i in range(1, 4): s = a + (b - a) * i / 4; zt = z1 or h(s) - .55; blo('metal', s - .02, s + .02, z0, zt, .08, .04)
                z = z0 + .55
                while z < (z1 or h(a) - .6) - .2: blo('metal', a, b, z - .02, z + .02, .075, .04); z += .56
        # Manchas de color de los vitrales, sin figura
        for i, (s, z, r, c) in enumerate([(.25, 1.2, .5, 'vidrio-ambar'), (.6, 1.3, .55, 'vidrio-verde'), (.35, 7.6, .34, 'vidrio-ambar'), (.65, 6.9, .3, 'vidrio-verde'), (.45, 4.6, .26, 'vidrio-ambar')]):
            s = a + (b - a) * s; pl(c, [(s - r, z), (s + r * .4, z - r * .3), (s + r, z + r), (s - r * .2, z + r * 2.2)], .06)
        blo('concreto', a - .14, b + .1, 3.08, 3.42, .16); blo('concreto', a - .14, b + .1, 5.78, 6.07, .16)
        for s, w in ((a - .14, .13), (b, .42)): zt = h(s) - .3; blo('concreto', s, s + w, 0, zt, .22)
        blo('concreto', 0, L, -.5, .72, .14)
    ala(Muro(M, SE, C1), False); ala(Muro(M, C2, NO), True)
    # Nicho central: costados abiertos, cielo inclinado y parteluces
    N = Muro(M, C1, C2); L = N.L; c = L / 2; f = 1.7; za = alto(N.l.p(0, 0)) - .1; zc = alto(N.l.p(c, 0)) - .1; i0, i1 = .75, L - .75; ha, hc = 8.0, 9.4; g = N.g
    M.cara('cal', [g(0, 0, -3), g(i0, -f, -3), g(i0, -f, ha), g(0, 0, za)]); M.cara('cal', [g(i1, -f, -3), g(L, 0, -3), g(L, 0, za), g(i1, -f, ha)])
    M.cara('cal', [g(0, 0, za), g(i0, -f, ha), g(c, -f, hc), g(c, 0, zc)]); M.cara('cal', [g(c, 0, zc), g(c, -f, hc), g(i1, -f, ha), g(L, 0, za)])
    M.cara('concreto', [g(i0, -f, -3), g(i1, -f, -3), g(i1, -f, ha), g(c, -f, hc), g(i0, -f, ha)])
    N.plano('vidrio-vitral', [(i0 + .1, 3.6), (i1 - .1, 3.6), (i1 - .1, ha - .1), (c, hc - .12), (i0 + .1, ha - .1)], -f + .04)
    N.bloque('concreto', i0, i1, 5.6, 5.9, -f + .2, -f); N.bloque('concreto', i0, i1, 3.2, 3.55, -f + 1.0, -f)
    n = 11
    for i in range(n) if cerca else range(0, n, 2):
        s = i0 + .15 + (i1 - i0 - .3) * i / (n - 1); N.bloque('concreto', s - .05, s + .05, 3.55, ha + (hc - ha) * (1 - abs(s - c) / (c - i0)) - .02, -f + .42, -f)
    N.rect('sombra', i0, i1, .1, 3.2, -f + .05); N.bloque('concreto', 0, L, -3, .1, .02, -f)
    for s0, s1 in ((i0 + 1.0, i0 + 2.05), (i0 + 2.15, i0 + 3.4), (i0 + 3.5, i1 - .05)):
        for a, b, z0, z1 in ((s0, s0 + .09, .1, 3.1), (s1 - .09, s1, .1, 3.1), (s0, s1, .1, .2), (s0, s1, 1.0, 1.12), (s0, s1, 2.95, 3.1)): N.bloque('metal-blanco', a, b, z0, z1, -f + .16, -f + .05)
    # Dos aguas con alero y frontal grueso
    R = [T.inv(*p) for p in (SE, C1, C2, NO)]; vuelo = .9; e = 11.6
    A = [(-.6, -e), (R[0][0] + vuelo, -e), (R[1][0] + vuelo, R[1][1]), (R[1][0] / 2 + R[2][0] / 2 + vuelo, 0), (-.6, 0)]
    B = [(-.6, 0), A[3], (R[2][0] + vuelo, R[2][1]), (R[3][0] + vuelo, e), (-.6, e)]
    z = lambda p, d: (*T(*p), 8.7 + 2.9 * (1 - abs(p[1]) / 11) + d)
    for P in (A, B):
        M.cara('teja-fibrocemento', [z(p, .42) for p in P]); M.cara('concreto', [z(p, -.02) for p in P[::-1]])
        for p, q in zip(P, P[1:] + P[:1]):
            if p[1] == 0 and q[1] == 0: continue
            M.cara('metal', [z(p, -.02), z(q, -.02), z(q, .42), z(p, .42)])
    k = T(0, 0); q = [T(-.5, -.18), T(R[1][0] + .7, -.18), T(R[1][0] + .7, .18), T(-.5, .18)]; M.prisma('metal', q, 11.9, 12.1)
    # Campanario: fuste de ladrillo con parteluces en lo alto
    K = [(-.82, 28.7), (-3.74, 24.64), (.18, 21.87), (3.1, 25.94)]; cx, cy = sum(p[0] for p in K) / 4, sum(p[1] for p in K) / 4
    M.prisma('ladrillo', K, -3, .7, 'concreto'); r = lambda f: [(cx + (x - cx) * f, cy + (y - cy) * f) for x, y in K]
    M.prisma('ladrillo', r(.68), .7, 15.5); M.prisma('concreto', r(.84), 15.5, 15.9, base=True); Q = r(.68)
    for a, b in zip(Q, Q[1:] + Q[:1]):
        W = Muro(M, a, b); l = W.L; W.rect('sombra', .55, l - .55, 9.4, 15.45, .03); W.rect('sombra', l / 2 - .1, l / 2 + .1, .8, 9.4, .03); W.bloque('concreto', .1, l - .1, 7.2, 7.35, .08)
        for i in range(5): s = .62 + (l - 1.24) * i / 4; W.bloque('concreto', s - .05, s + .05, 9.3, 15.5, .3)
        if cerca: W.bloque('concreto', .55, l - .55, 9.9, 10.05, .12)
    return M
