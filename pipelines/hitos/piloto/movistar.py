"""Movistar Arena (antiguo Coliseo El Campín). Planta: ortoimagen de Catastro. Fachada: fotos de Commons."""
import math
from piezas import Malla, barra, revolucion

PROCEDENCIA = ('MEDIDO: círculo de la fachada (radio 59,5 m), cubierta blanca, cuerpo central, cerchas, plataforma de parqueo oriental y rampa, leídos sobre la ortoimagen 2025 de Catastro Bogotá (UAECD, CC BY 4.0). La huella vectorial de Catastro conserva el contorno del coliseo anterior a la obra y no coincide con el cilindro actual. '
               'DEDUCIDO: siete hiladas de paneles, cerca de 54 por vuelta, y borde superior a 25,5 m por proporción en «Ma2 Bog agt 2019» y «Movistar-Arena-Bogota-2» (error cercano a 2 m); WSP publica 30 m para el edificio sin decir hasta dónde los mide. '
               'SUPUESTO: altura de la cubierta interior, de la plataforma oriental y de los dos anexos; posición exacta de la pantalla en el costado occidental, mostrada apagada y sin marca.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 25.5, 'altura_tipo': 'deducida', 'altura_que': 'borde superior de la fachada de paneles'}
HUELLAS = [436016, 436017, 436018, 436019]
FOTOS = ['File:Ma2 Bog agt 2019.jpg', 'File:Movistar-Arena-Bogota-2.jpg', 'File:Coliseo 3 Btá may 2018 Col.jpg', 'File:Movistar Arena, lugar de conciertos y eventos de todo tipo, en Bogotá.jpg']
ORIGEN = (-74.07735, 4.64922)
COLORES = {'membrana-panel': ((212, 214, 218), .38, .1), 'metal-perfil': ((150, 153, 158), .5, .5), 'metal-cubierta': ((226, 228, 230), .6, .1), 'metal-cercha': ((58, 58, 62), .6, .5), 'concreto': ((178, 172, 160), .9, 0),
           'concreto-piso': ((150, 144, 134), .95, 0), 'asfalto-terraza': ((78, 80, 84), .95, 0), 'vidrio-base': ((52, 70, 84), .2, .1), 'metal-puerta': ((222, 222, 218), .6, 0), 'vidrio-pantalla': ((26, 27, 32), .35, 0)}
CX, CY, R, Z0, Z1 = 7.3, 5.6, 59.5, 3.5, 25.5
P = lambda r, g, z: (CX + r * math.cos(math.radians(g)), CY + r * math.sin(math.radians(g)), z)
CAMARAS = [(P(133, 194, 2.2), P(20, 180, 10), 27), (P(175, 222, 105), P(5, 200, 4), 36), (P(92, 160, 1.8), P(50, 183, 12.5), 24)]
SOL = 215


def hacer(cerca=True):
    M = Malla('movistar'); N = 54 if cerca else 36; H = (Z1 - Z0) / 7; pg = 360 / N
    aro = lambda mat, perfil, n=N: revolucion(M, mat, CX, CY, perfil, n)

    # Fachada: siete hiladas de cojines tensados
    for i in range(N):
        a, b = i * pg, (i + 1) * pg
        for f in range(7):
            z = Z0 + f * H
            if not cerca:
                for z0, r0, z1, r1 in ((z, R, z + H / 2, R + .5), (z + H / 2, R + .5, z + H, R)): M.cara('membrana-panel', [P(r0, a, z0), P(r0, b, z0), P(r1, b, z1), P(r1, a, z1)])
                continue
            G = [a, a + pg * .22, b - pg * .22, b]; Z = [z, z + H * .25, z + H * .75, z + H]
            q = lambda j, k: P(R + (.5 if j in (1, 2) and k in (1, 2) else 0), G[j], Z[k])
            for j in range(3):
                for k in range(3): M.cara('membrana-panel', [q(j, k), q(j + 1, k), q(j + 1, k + 1), q(j, k + 1)])
        if cerca:                                        # perfiles verticales
            M.cara('metal-perfil', [P(R + .06, a - .1, Z0), P(R + .06, a + .1, Z0), P(R + .06, a + .1, Z1), P(R + .06, a - .1, Z1)])
    for f in range(8): aro('metal-perfil', [(R + .07, Z0 + f * H - .07), (R + .07, Z0 + f * H + .07)])
    aro('metal-perfil', [(R + .15, Z1), (R + .15, Z1 + .25), (R - .5, Z1 + .25), (R - .5, 14.2)])
    aro('metal-perfil', [(R - 1.6, Z0), (R + .02, Z0)][::-1])
    # Zócalo: vidrio y puertas bajo la fachada
    aro('vidrio-base', [(R - 1.6, -3), (R - 1.6, Z0)])
    if cerca:
        for i in range(N * 2):
            g = (i + .5) * pg / 2; r = R - 1.52
            if i % 8 in (6, 7): M.cara('concreto', [P(r, g - pg / 4, -.5), P(r, g + pg / 4, -.5), P(r, g + pg / 4, Z0), P(r, g - pg / 4, Z0)]); continue
            for d in (-.24, 0, .24):
                for w0, w1, z0, z1 in ((-.05, .05, 0, 2.9), ): M.cara('metal-puerta', [P(r, g + d * pg + w0, z0), P(r, g + d * pg + w1, z0), P(r, g + d * pg + w1, z1), P(r, g + d * pg + w0, z1)])
            M.cara('metal-puerta', [P(r, g - pg * .24, 2.2), P(r, g + pg * .24, 2.2), P(r, g + pg * .24, 2.35), P(r, g - pg * .24, 2.35)])
    # Pantalla al occidente: tres paneles de ancho y tres hiladas de alto
    a, n = 180 - 1.5 * 6.667, 3
    for j in range(n):
        g0, g1 = a + j * 20 / n, a + (j + 1) * 20 / n; z0, z1, r = Z0 + 2.45 * H, Z0 + 5.4 * H, R + 1.1
        M.cara('vidrio-pantalla', [P(r, g0, z0), P(r, g1, z0), P(r, g1, z1), P(r, g0, z1)])
        M.cara('metal-perfil', [P(R, g0, z1), P(r, g0, z1), P(r, g1, z1), P(R, g1, z1)]); M.cara('metal-perfil', [P(R, g1, z0), P(r, g1, z0), P(r, g0, z0), P(R, g0, z0)])
        if j == 0: M.cara('metal-perfil', [P(R, g0, z0), P(r, g0, z0), P(r, g0, z1), P(R, g0, z1)])
        if j == n - 1: M.cara('metal-perfil', [P(r, g1, z0), P(R, g1, z0), P(R, g1, z1), P(r, g1, z1)])

    # Terraza técnica y cubierta blanca a dos faldones, con el cuerpo central levantado
    aro('asfalto-terraza', [(R - .5, 14.0), (34, 14.0)], 36)
    K = 24; Q = [(6 + 42.5 * math.cos(2 * math.pi * (i + .5) / K), 6.5 + 52 * math.sin(2 * math.pi * (i + .5) / K)) for i in range(K)]
    zt = lambda y: 20.6 - max(0, abs(y - 7) - 7) * .1
    for i in range(K):
        (x0, y0), (x1, y1) = Q[i], Q[(i + 1) % K]
        M.cara('metal-cubierta', [(x0, y0, 13.9), (x1, y1, 13.9), (x1, y1, zt(y1)), (x0, y0, zt(y0))])
    I = sorted(range(K), key=lambda i: Q[i][1]); D = sorted({round(Q[i][1], 6) for i in I})
    for y0, y1 in zip(D, D[1:]):                         # franjas entre vértices de igual y
        w = lambda y: 42.5 * math.cos(math.asin((y - 6.5) / 52))
        for ya, yb in ([(y0, 7), (7, y1)] if y0 < 7 < y1 else [(y0, y1)]):
            xa, xb = w(y0) + (w(y1) - w(y0)) * (ya - y0) / (y1 - y0), w(y0) + (w(y1) - w(y0)) * (yb - y0) / (y1 - y0)
            M.cara('metal-cubierta', [(6 - xa, ya, zt(ya)), (6 + xa, ya, zt(ya)), (6 + xb, yb, zt(yb)), (6 - xb, yb, zt(yb))])
    if cerca:
        for x in range(-30, 44, 6):                      # juntas de la lámina
            h = 52 * math.sqrt(1 - ((x - 6) / 42.5) ** 2) - 1.2
            for s in (-1, 1): y0, y1 = sorted((7 + s * 6.8, 6.5 + s * h)); M.cara('metal-perfil', [(x - .12, y0, zt(y0) + .05), (x + .12, y0, zt(y0) + .05), (x + .12, y1, zt(y1) + .05), (x - .12, y1, zt(y1) + .05)])
    C = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    M.prisma('metal-cubierta', C(-35.5, -13, 2.5, 14.5), 19.5, 21.9); M.prisma('metal-cubierta', C(-13, 27, .5, 14), 19.5, 22.8); M.prisma('metal-cubierta', C(27, 48.5, -2, 9), 19.5, 21.9)
    # Torres de concreto con cerchas a oriente y occidente
    for x0, x1, y0, y1 in ((-50.5, -36, 3.5, 18.5), (48.5, 64.5, -3.5, 9.5)):
        for ya, yb in ((y0, y0 + 2), (y1 - 2, y1)): M.prisma('concreto', C(x0, x1, ya, yb), 13.9, 18.6)
        ys, xs = (y0 + 2, y1 - 2), [x0 + (x1 - x0) * i / 4 for i in range(5)]
        for y in ys:
            for z in (18.8, 23.6): barra(M, 'metal-cercha', (x0, y, z), (x1, y, z), .28)
            for i in range(4) if cerca else (): z = (18.8, 23.6) if i % 2 else (23.6, 18.8); barra(M, 'metal-cercha', (xs[i], y, z[0]), (xs[i + 1], y, z[1]), .2)
        for i, x in enumerate(xs):
            for z in (18.8, 23.6): barra(M, 'metal-cercha', (x, ys[0], z), (x, ys[1], z), .2)
            if cerca and i < 4: barra(M, 'metal-cercha', (x, ys[i % 2], 23.6), (xs[i + 1], ys[1 - i % 2], 23.6), .16)
    if cerca:                                            # tornapuntas que sostienen la fachada
        for i in range(0, 54): barra(M, 'metal-puerta', P(R - .55, i * pg, Z1 - .3), P(R - 4.6, i * pg, 14), .11, 3)

    # Plataforma de parqueo oriental, rampa y anexos
    O = [(50, -56), (58, -49), (65, -40), (71.5, -30), (76, -18), (79, -6), (79.7, 6), (78, 21), (73.5, 35), (67.5, 48), (60, 59), (51, 67.5), (41, 74)]
    I = [P(R + .9, g, 0)[:2] for g in range(57, -52, -9)]
    n = len(O)
    for i in range(n - 1): M.cara('concreto', [(*O[i], -3), (*O[i + 1], -3), (*O[i + 1], 6.4), (*O[i], 6.4)]); M.cara('concreto', [(*O[i + 1], 5.6), (*O[i], 5.6), (*O[i], 6.4), (*O[i + 1], 6.4)])
    J = I[::-1]; k = lambda i: J[min(len(J) - 1, i)]
    for i in range(n - 1): M.cara('concreto-piso', [(*O[i], 5.6), (*O[i + 1], 5.6), (*k(i + 1), 5.6), (*k(i), 5.6)])
    for a, b in ((k(0), O[0]), (O[-1], k(n - 1))): M.cara('concreto', [(*a, -3), (*b, -3), (*b, 5.6), (*a, 5.6)])
    if cerca:                                            # columnas marcadas en el borde
        for (x0, y0), (x1, y1) in zip(O, O[1:]):
            L = math.dist((x0, y0), (x1, y1)); ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for t in (.08, .54): p = [(x0 + ux * L * (t + a) + uy * .06, y0 + uy * L * (t + a) - ux * .06) for a in (0, .38)]; M.cara('vidrio-pantalla', [(*p[0], .2), (*p[1], .2), (*p[1], 4.6), (*p[0], 4.6)])
    revolucion(M, 'concreto', 36.5, -54.5, [(9, -3), (9, 6.4), (8.7, 6.4), (8.7, 5.5)], 24 if cerca else 14); revolucion(M, 'concreto-piso', 36.5, -54.5, [(8.7, 5.5), (4.2, 5.5), (4.2, 1)], 24 if cerca else 14)
    M.prisma('metal-cubierta', [(18.5, 63.5), (34.5, 59.5), (39.5, 72.5), (28.5, 77), (21, 78.5)], -3, 8.2, 'metal-perfil')
    M.prisma('concreto', [(10.5, -70), (30, -66.5), (27, -53), (10.5, -55.5)], -3, 4.2, 'concreto-piso')
    return M
