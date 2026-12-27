"""Estadio El Campín. Borde exterior: Catastro. Dos graderías de concreto, puntales en V, tribuna occidental más alta y cuatro torres de luz: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, revolucion

PROCEDENCIA = 'MEDIDO: borde exterior y fondo de las graderías, Catastro Bogotá (436022). DEDUCIDO: anillo de unos 13 m y tribuna occidental de unos 17 m, por comparación con personas y puertas en fotos de Commons; módulo de pórticos de 10,4 m, puntales en V, pasarela y colores de sillas. SUPUESTO: alto exacto de las torres de luz (unos 38 m), lugar de las dos torres orientales, número total de pórticos y posición de la cancha dentro del óvalo.'
SOMBRA_ANILLO = 32                                   # hueco al centro: la sombra va por gajos, no como un bloque macizo
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 17.2, 'altura_que': 'las torres de luz', 'altura_tipo': 'deducida'}
COLORES = {'concreto': ((168, 162, 150), .9, 0), 'concreto-crema': ((222, 204, 152), .9, 0), 'concreto-claro': ((214, 212, 204), .9, 0),
           'silla-amarilla': ((232, 176, 34), .6, 0), 'silla-roja': ((196, 52, 50), .6, 0), 'metal-reja': ((92, 84, 78), .7, .3),
           'metal-torre': ((150, 152, 150), .5, .4), 'cesped': ((74, 122, 50), .95, 0), 'cesped-claro': ((98, 146, 62), .95, 0), 'vidrio': ((96, 128, 140), .2, .2)}
ORIGEN = (-74.0775, 4.64589)
HUELLAS = [436022]
FOTOS = ['File:BOG Estadio El Campin.jpg', 'File:Bogotá Estadio.JPG', 'File:Estadio El Campin costado suroccidental.JPG', 'File:Estadio El Campin vacío.jpg', 'File:Estadio El Campin.jpg']
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'campin-huella.json')))
CAMARAS = [((-128, -128, 1.8), (-52, -66, 11), 24), ((210, -190, 150), (-8, 0, 0), 34), ((-128, 98, 1.8), (-84, 42, 9), 26)]
SOL = -60
CANCHA = Marco(-1, 3, 95.6)
SOMBRA_EXTRA = [(x, y, 2.4, 38.8) for x, y in ((-91, -64), (-79, 88), (84, 79), (76, -68))]   # torres de luz
SUELO_EN = [CANCHA(u, v) for u in (-52, 0, 52) for v in (-33, 0, 33)] + [CANCHA(u, v) for u in (-70, 70) for v in (-20, 0, 20)]
# Perfil de cada gradería: d metros hacia la cancha desde el borde de Catastro, z alto.
ANILLO = dict(tope=13.0, a=(.8, 10.9), b=(12.0, 6.9), paso=5.9, vuelo=1.0, bajo=(13.2, 5.6), fin=(27.0, 1.3), piso=0.0, crema='concreto-crema')
OCCID = dict(tope=17.2, a=(.8, 14.6), b=(14.0, 8.6), paso=7.0, vuelo=2.6, bajo=(18.5, 7.2), fin=(34.5, 1.3), piso=3.6, crema='concreto-claro')


def hacer(cerca=True):
    M = Malla('campin')

    def graderia(P, k):
        n = len(P)
        nor = []
        for i in range(n):
            a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]; L = math.dist(a, b)
            nor.append((-(b[1] - a[1]) / L, (b[0] - a[0]) / L))        # hacia la cancha
        q = lambda i, d, z, s=0.0: (P[i][0] + nor[i][0] * d + nor[i][1] * s, P[i][1] + nor[i][1] * d - nor[i][0] * s, z)
        salto = 1 if cerca else 2
        I = list(range(0, n, salto))
        def cinta(mat, d0, z0, d1, z1, tramos=None):                    # de d0 a d1: la cara mira a la izquierda del avance en la sección
            for i, j in zip(I, I[1:]):
                if tramos is None or tramos(i): M.cara(mat, [q(i, d0, z0), q(j, d0, z0), q(j, d1, z1), q(i, d1, z1)])
        (ax, az), (bx, bz), T, Z = k['a'], k['b'], k['tope'], k['piso']
        # Visera, reja superior y remate
        cinta('concreto', -.3, T - .75, -.3, T); cinta('concreto-claro', -.3, T, 4.2, T + .25)
        cinta('concreto', 4.2, T + .25, 4.2, T - .05); cinta('concreto', 4.2, T - .05, -.3, T - .75)
        cinta('metal-reja', .5, az + .7, .5, T - .7); cinta('metal-reja', .55, T - .7, .55, az + .7)
        # Gradería alta: vigas escalonadas por debajo, grada por encima
        m = (8 if cerca else 1)
        for i in range(m):
            d0, d1 = bx + (ax - bx) * i / m, bx + (ax - bx) * (i + 1) / m; z0, z1 = bz + (az - bz) * i / m, bz + (az - bz) * (i + 1) / m
            if cerca: cinta('concreto', d0, z0, d1, z0 + .02); cinta(k['crema'], d1, z0 + .02, d1 - .0, z1)
            else: cinta(k['crema'], d0, z0, d1, z1)
        cinta('concreto', .3, az, .3, az + .7)
        if cerca: cinta('concreto', .3, az + .7, 1.2, az + .7); cinta('concreto', ax, az, .3, az)
        if cerca:
            cinta('concreto', 1.2, az + .4, bx - .6, bz + 1.0); cinta('concreto', bx - .6, bz + 1.0, bx - .6, bz + 1.7)
            cinta('concreto', bx - .6, bz + 1.7, bx, bz + 1.7); cinta('concreto', bx, bz + 1.7, bx, bz)
        else: cinta('concreto', .3, az + .7, bx, bz + 1.0); cinta('concreto', bx, bz + 1.0, bx, bz)
        # Gradería baja: sillas amarillas y franja roja junto a la cancha
        (cx, cz), (fx, fz) = k['bajo'], k['fin']; rx, rz = cx + (fx - cx) * .68, cz + (fz - cz) * .68
        cinta('concreto', bx - 2, cz, cx, cz)
        cinta('silla-roja' if k is OCCID else 'silla-amarilla', cx, cz, rx, rz); cinta('silla-roja', rx, rz, fx, fz); cinta('concreto', fx, fz, fx, 0)
        if cerca: cinta('concreto', bx - 2, cz, bx - 2, bz - .02); cinta('concreto', 1.2, az + .7, 1.2, az + .4); cinta('concreto', fx - 6, .3, cx - 1, cz - .7)     # envés
        cinta('concreto', cx - 1, Z, cx - 1, cz)                   # muro del fondo
        # Pasarela con baranda de concreto
        p, v = k['paso'], k['vuelo']
        cinta('concreto', v, p - .5, v, p + 1.0)
        if cerca: cinta('concreto', v, p + 1.0, v + .25, p + 1.0); cinta('concreto', v + .25, p + 1.0, v + .25, p)
        cinta('concreto', v + .25, p, bx, p); cinta('concreto', bx, p - .5, v, p - .5)
        if cerca: cinta('metal-reja', v - .03, p + .25, v - .03, p + .72)
        # Cerramiento de reja sobre muro (anillo) o plataforma de concreto con locales (occidente)
        if k is ANILLO:
            cinta('metal-reja', 2.6, -3, 2.6, 2.6); cerca and cinta('metal-reja', 2.7, 2.6, 2.7, 0)
        else:
            cinta('concreto-claro', -3.5, -3, -3.5, Z); cinta('concreto', -3.5, Z, cx - 1, Z)
        # Pórticos: viga ahusada, columna y puntales en V
        for i in range(0, n, salto):
            w = .35; e = (az - bz) / (ax - bx)
            c = [(ax - .2, az + .65), (ax - .2, az - .75), (bx + .2, bz - 1.5), (bx + .2, bz)]
            for a, b in zip(c, c[1:] + c[:1]) if cerca else ((c[1], c[2]),): M.cara('concreto', [q(i, *a, -w), q(i, *b, -w), q(i, *b, w), q(i, *a, w)])
            M.cara('concreto', [q(i, *a, -w) for a in c[::-1]]); M.cara('concreto', [q(i, *a, w) for a in c])
            r = .42 if cerca else .6
            h = q(i, v + 1.2, p - .5); L_ = (math.dist(P[0], P[1])) * .36
            for s in (-1, 1):
                if (i == 0 and s < 0) or (i == n - 1 and s > 0): continue
                barra(M, 'concreto', q(i, v + 3.2, Z - .5, s * L_ * salto), h, r, 4 if cerca else 3)
            if cerca:
                M.prisma('concreto', [q(i, d, 0, s)[:2] for d, s in ((bx - .6, -.4), (bx + .3, -.4), (bx + .3, .4), (bx - .6, .4))], Z, bz)
                barra(M, 'concreto', q(i, .3, az + .6), q(i, .3, T - .4), .22)
                if 0 < i < n - 1:                                       # pasillos entre sillas
                    for s in (0, 5.2):
                        a, b = q(i, cx, cz + .06, s), q(i, fx - .1, fz + .06, s); t = nor[i]
                        M.cara('concreto' if k is OCCID else 'silla-amarilla', [(a[0] - t[1] * .5, a[1] + t[0] * .5, a[2]), (a[0] + t[1] * .5, a[1] - t[0] * .5, a[2]),
                                                       (b[0] + t[1] * .5, b[1] - t[0] * .5, b[2]), (b[0] - t[1] * .5, b[1] + t[0] * .5, b[2])])
        for i, sg in ((0, 1), (n - 1, -1)):                             # tapas en los extremos
            for c in ([(ax, az), (.3, az), (.3, az + .7), (1.2, az + .7), (bx, bz + 1.7), (bx, bz)], [(cx - 1, Z), (cx - 1, cz), (cx, cz), (fx, fz), (fx, 0)]) + (([(-3.5, -3), (-3.5, Z), (cx - 1, Z), (cx - 1, -3)],) if k is OCCID else ()):
                M.cara('concreto', [q(i, *a) for a in (c if sg > 0 else c[::-1])])
        return q, n

    qa, na = graderia([tuple(p) for p in H['anillo']], ANILLO)
    qo, no = graderia([tuple(p) for p in H['occidental']], OCCID)

    # Cancha dentro del óvalo
    borde = [qa(i, 26.9, 0)[:2] for i in range(na)] + [qo(i, 34.4, 0)[:2] for i in range(1, no - 1)]
    M.prisma('cesped', borde, -3, .05, 'cesped')
    E = CANCHA
    M.prisma('cesped', E.rect(-58, 58, -40, 40), .05, .4)
    for i in range(6 if cerca else 0): M.prisma('cesped-claro', E.rect(-52.5 + i * 17.5, -43.75 + i * 17.5, -34, 34), .4, .75)
    def linea(u0, u1, v0, v1): M.cara('concreto-claro', [(*E(u, v), .28) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))])
    if cerca:
        for a in ((-52.5, 52.5, -34, -33.7), (-52.5, 52.5, 33.7, 34), (-52.5, -52.2, -34, 34), (52.2, 52.5, -34, 34), (-.15, .15, -34, 34),
                  (-36, -35.7, -20, 20), (35.7, 36, -20, 20), (-52.5, -36, -20.2, -19.9), (-52.5, -36, 19.9, 20.2), (36, 52.5, -20.2, -19.9), (36, 52.5, 19.9, 20.2)): linea(*a)
        for i in range(16):
            t0, t1 = 2 * math.pi * i / 16, 2 * math.pi * (i + 1) / 16
            M.cara('concreto-claro', [(*E(r * math.cos(t), r * math.sin(t)), .28) for r, t in ((9, t0), (9.3, t0), (9.3, t1), (9, t1))])

    # Occidente: escaleras, ascensores de vidrio en los dos extremos, torre blanca con mirador y palcos
    for i, s0 in ((1, 0), (no - 3, 0)):
        for j in range(10 if cerca else 3):
            k = 10 if cerca else 3; z = 3.6 * (k - j) / k
            M.prisma('concreto-claro', [qo(i, d, 0, s)[:2] for d, s in ((-3.6 - 6 * j / k, -4), (-3.6 - 6 * (j + 1) / k, -4), (-3.6 - 6 * (j + 1) / k, 4), (-3.6 - 6 * j / k, 4))], -3, z)
        for s in (-4.5, 4.5) if cerca else (): M.prisma('concreto-claro', [qo(i, d, 0, s + x)[:2] for d, x in ((-3.6, -.45), (-9.8, -.45), (-9.8, .45), (-3.6, .45))], -3, 2.4)
    for i, s in ((0, -3.2), (no - 1, 3.2)):
        R = [qo(i, d, 0, s + x)[:2] for d, x in ((-.5, -2), (4.5, -2), (4.5, 2), (-.5, 2))]
        M.prisma('vidrio', R, 0, 17.6, 'concreto-claro')
        for (x, y) in R: barra(M, 'metal-torre', (x, y, 0), (x, y, 17.9), .2)
        for a, b in zip(R, R[1:] + R[:1]):
            for z in range(0, 18, 3) if cerca else ():
                barra(M, 'metal-torre', (*a, z + .1), (*b, z + .1), .1)
                if cerca and z < 15: barra(M, 'metal-torre', (*a, z), (*b, z + 3), .08)
    i = no // 2
    caja = lambda m, d0, d1, s0, s1, z0, z1, t=None: M.prisma(m, [qo(i, d, 0, s)[:2] for d, s in ((d0, s0), (d1, s0), (d1, s1), (d0, s1))], z0, z1, t, base=z0 > 0)
    caja('concreto-claro', -6.5, -.5, -2.2, 2.2, -3, 14.4); caja('concreto-claro', -6, .5, 2.2, 9.5, 6.4, 7.6); caja('vidrio', -5.7, .5, 2.2, 9.2, 7.6, 10.2); caja('concreto-claro', -6, .5, 2.2, 9.5, 10.2, 11.0)
    for j in range(1, no - 2, 1 if cerca else 3):                       # casetas blancas de la pasarela y persianas de los locales
        M.prisma('concreto-claro', [qo(j, d, 0, s)[:2] for d, s in ((6, 2), (9, 2), (9, 8), (6, 8))], 7.0, 9.6)
        if cerca:
            a, b = qo(j, -3.55, 0, 3)[:2], qo(j, -3.55, 0, 5.6)[:2]; W = Muro(M, a, b) ; W.rect('metal-torre', 0, W.L, .2, 2.7, .12)
    for a, b in zip(range(1, no - 2), range(2, no - 1)):                # cubierta metálica de palcos
        M.cara('metal-torre', [qo(a, 15.5, 10.2), qo(b, 15.5, 10.2), qo(b, 24, 9.3), qo(a, 24, 9.3)]); M.cara('metal-torre', [qo(a, 24, 9.2), qo(b, 24, 9.2), qo(b, 15.5, 10.1), qo(a, 15.5, 10.1)])
        if cerca: barra(M, 'metal-torre', qo(a, 23.6, 5), qo(a, 23.6, 9.25), .12)

    # Torres de luz: tres tubos, plataformas y marco de reflectores mirando a la cancha
    for x, y in ((-91, -64), (-79, 88), (84, 79), (76, -68)):
        G = Marco(x, y, math.degrees(math.atan2(3 - y, -1 - x)))
        M.prisma('concreto', G.rect(-3, 3, -3, 3), -3, 3.2)
        for j in range(3):
            t = 2 * math.pi * j / 3; c = G(1.3 * math.cos(t), 1.3 * math.sin(t)); barra(M, 'metal-torre', (*c, 3.2), (*c, 38), .3, 5 if cerca else 3)
        for j in range(7 if cerca else 3): revolucion(M, 'metal-torre', x, y, [(0, 8 + j * (4 if cerca else 11)), (2.0, 8 + j * (4 if cerca else 11)), (2.0, 8.35 + j * (4 if cerca else 11)), (0, 8.35 + j * (4 if cerca else 11))], 6)
        for j in range(4 if cerca else 1):
            z = 33.2 + j * 1.6; h = 1.0 if cerca else 5.6
            M.prisma('concreto-claro', G.rect(1.9, 2.4, -4, 4), z, z + h, base=True)
        for v in (-4.1, 4.1) if cerca else (): barra(M, 'metal-torre', G(1.7, v) + (32.6,), G(1.7, v) + (39.0,), .16)
        for z in (32.6, 39.0) if cerca else (): barra(M, 'metal-torre', G(1.7, -4.1) + (z,), G(1.7, 4.1) + (z,), .16)
    M.prisma('metal-reja', Marco(-91, -64, 60).rect(-2.7, 2.7, 1.9, 2.5), 17.5, 27.5, base=True)     # pantalla de la torre suroccidental
    return M
