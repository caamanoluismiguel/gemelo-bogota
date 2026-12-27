"""Hospital San Juan de Dios: bloque central, torre de ladrillo, bloque de la carrera Décima y tres pabellones. Planta: Catastro. Fachadas: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, revolucion, area

PROCEDENCIA = ('MEDIDO: plantas y número de pisos del bloque central (9), la torre (13), el bloque de la carrera Décima (4), los basamentos y tres pabellones, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas a 3,3 m por piso; franjas de ladrillo y vidrio, pilastras, culata con letrero, bloque bajo y pabellones blancos de teja en las fotos «Bogotá, Hospital San Juan de Dios, carrera Décima», «Hospital San Juan de Dios. Visión desde Instituto Materno Infantil» y «Bogotá, av carrera Décima Hospital San Juan de Dios»; cubiertas en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: fachada suroccidental del bloque central, caras de la torre y vanos de los pabellones 659441 y 659657, repetidos del que sale en la foto. El complejo tiene muchos más edificios: aquí solo están el central y sus vecinos más reconocibles.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 43, 'altura_tipo': 'deducida', 'altura_que': 'torre de 13 pisos según Catastro; el bloque central mide unos 30 m'}
COLORES = {'concreto': ((196, 190, 172), .95, 0), 'concreto-gris': ((164, 160, 150), .95, 0), 'ladrillo': ((146, 78, 60), .9, 0), 'vidrio': ((58, 68, 76), .3, .1), 'cal': ((232, 230, 228), .9, 0),
           'teja': ((180, 98, 68), .95, 0), 'sombra': ((48, 48, 50), .95, 0), 'metal': ((112, 112, 110), .6, .3), 'cubierta-gris': ((120, 120, 116), .95, 0)}
ORIGEN = (-74.0873, 4.5895)
HUELLAS = [659422, 659426, 659425, 659421, 659419, 659440, 659437, 659433, 659436, 659441, 659657, 659658]
FOTOS = ['File:Bogotá, Hospital San Juan de Dios, carrera Décima.JPG', 'File:Hospital San Juan de Dios. Visión desde Instituto Materno Infantil.jpg', 'File:Bogotá, av carrera Décima Hospital San Juan de Dios.JPG']
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-juan-dios-huella.json')))['piezas']}
P = {k: p if area(p) > 0 else p[::-1] for k, p in P.items()}
CAMARAS = [((232, -128, 8), (140, -88, 14), 30), ((255, -190, 95), (110, -70, 6), 32), ((176, -128, 1.7), (150, -106, 8.5), 22)]
SOL = 100
T = Marco(47.29, -37.85, -31.52)            # u hacia la carrera Décima, v hacia el nororiente
FUENTE = {'H': '101101111101101', 'O': '111101101101111', 'S': '111100111001111', 'P': '111101111100100', 'I': '111010010010111', 'T': '111010010010010', 'A': '010101111101101', 'L': '100100100100111', 'J': '001001001101111', 'U': '101101101101111', 'N': '110101101101101', 'D': '110101101101110', 'E': '111100110100111'}


def hacer(cerca=True):
    M = Malla('san-juan-dios')
    # Basamentos
    for k, z in ((659422, 7.4), (659419, 10), (659440, 4), (659437, 11), (659433, 4.2)): M.prisma('concreto', P[k], -3, z, 'cubierta-gris')
    # Bloque central: dos tramos de nueve pisos a lado y lado de la circulación
    Z = 30.0; pi = 3.3; v0, v1 = -27.2, -14.6
    M.prisma('concreto', P[659426], -3, 7.4, 'cubierta-gris')
    def bloque(u0, u1):
        q = T.rect(u0, u1, v0, v1); M.prisma('concreto', q, 7.0, Z, 'cubierta-gris')
        q2 = [(a[0], a[1]) for a in q]
        for a, b in zip(q2, q2[1:] + q2[:1]):
            W = Muro(M, a, b); W.bloque('concreto-gris', 0, W.L, Z - .1, Z + .55, .12, -.25)
            if W.L < 20: continue
            # Bahía de vidrio oscuro junto a la culata, celosía y retícula de pilastras
            inv = T.inv(*a)[0] > T.inv(*b)[0]; X = (lambda s: s) if inv else (lambda s: W.L - s)
            r = lambda m, s0, s1, z0, z1, d: W.rect(m, *sorted((X(s0), X(s1))), z0, z1, d); bl = lambda m, s0, s1, z0, z1, d: W.bloque(m, *sorted((X(s0), X(s1))), z0, z1, d)
            zt = Z - pi - .2; n = round((W.L - 9.6) / 4.2); w = (W.L - 9.6) / n
            for p in range(6):
                z = 7.6 + (zt - 7.6) * p / 6; h = (zt - 7.6) / 6
                r('ladrillo', .6, 5.6, z, z + h * .42, .05); r('vidrio', .6, 5.6, z + h * .42, z + h, .04)
                r('ladrillo', 9.2, W.L - .4, z, z + h * .42, .05); r('vidrio', 9.2, W.L - .4, z + h * .42, z + h, .04)
                if cerca:
                    r('metal', 6.4, 8.4, z + .5, z + h - .3, .05); bl('concreto', 6.3, 8.5, z + .3, z + .5, .14)
                    for i in range(n):
                        for f in (.33, .66): s = 9.4 + w * (i + f); r('metal', s - .04, s + .04, z + h * .42, z + h, .07)
                    for s in (2.2, 3.9): r('metal', s - .04, s + .04, z + h * .42, z + h, .07)
            r('vidrio', .6, 5.6, zt + .5, Z - .5, .04)
            for i in range(n + 1): s = min(9.4 + w * i, W.L - .25); bl('concreto', s - .2, s + .2, 7.4, zt, .4)
            bl('concreto', 5.6, 6.2, 7.4, Z - .5, .2); bl('concreto', 8.6, 9.2, 7.4, Z - .5, .2)
            for i in range(n):
                for f in ((.3, .7) if cerca else (.5,)): s = 9.4 + w * (i + f); g = .55 if cerca else 1.4; r('vidrio', s - g, s + g, zt + 1.0, zt + 2.5, .04)
    bloque(56.5, 106); bloque(7, 48)
    M.prisma('ladrillo', T.rect(48, 56.5, v0 + .4, v1 + 3.2), 7.0, Z - 1.2, 'cubierta-gris'); M.prisma('concreto-gris', P[659421], 7.0, 35.5, 'cubierta-gris')
    W = Muro(M, T(56.5, v1 + 3.2), T(48, v1 + 3.2))
    for p in range(6): W.rect('vidrio', .6, 5, 9.4 + 3.2 * p, 11 + 3.2 * p, .04)
    M.prisma('ladrillo', T.rect(86, 94, v0 + 2.5, v0 + 9), Z, Z + 3.2, 'cubierta-gris')
    # Culata con el letrero
    C = Muro(M, T(106, v0), T(106, v1))
    if cerca:
        c = .27
        for f, l in enumerate(('HOSPITAL', 'SAN JUAN', 'DE DIOS')):
            s = C.L - .9 - len(l) * c * 4
            for i, ch in enumerate(l):
                for r in range(5) if ch != ' ' else ():
                    fila = FUENTE[ch][r * 3:r * 3 + 3]; j = 0
                    while j < 3:
                        k = j
                        while k < 3 and fila[k] == '1': k += 1
                        if k > j: C.rect('sombra', s + (i * 4 + j) * c, s + (i * 4 + k) * c, Z - 1.6 - f * 2.3 - (r + 1) * .34, Z - 1.6 - f * 2.3 - r * .34, .12)
                        j = max(k, j + 1)
    # Torre hexagonal de ladrillo
    hx = P[659425]; M.prisma('ladrillo', hx, -3, 43, 'cubierta-gris')
    for a, b in zip(hx, hx[1:] + hx[:1]):
        W = Muro(M, a, b)
        if W.L < 5: continue
        W.bloque('concreto', 0, W.L, 42.6, 43.3, .15, -.2)
        for p in range(12): z = 3.4 + 3.3 * p; W.rect('vidrio', .8, W.L - .8, z, z + 1.5, .05); cerca and W.rect('concreto', .6, W.L - .6, z - .25, z, .08)
        for s in (.35, W.L - .35): W.bloque('concreto', s - .22, s + .22, 0, 42.6, .22)
    # Bloque de cuatro pisos de la carrera Décima
    q = P[659436]; M.prisma('concreto', q, -3, 13.4, 'cubierta-gris')
    for a, b in zip(q, q[1:] + q[:1]):
        W = Muro(M, a, b); W.bloque('concreto-gris', 0, W.L, 13.3, 13.9, .1, -.3)
        if W.L < 20: continue
        n = round(W.L / 6.2); w = (W.L - 1.6) / n
        W.bloque('ladrillo', 0, W.L, -1, .75, .5)
        for i in range(n):
            s0, s1 = .8 + w * i + .35, .8 + w * (i + 1) - .35; k = (n - 1 - i) % 5
            V = [(1.2, 4.1, s0, s1), (5.4, 7.6, s0, s1)] + {0: [], 1: [(8.6, 10.3, s0 + .6, s1 - .2)], 2: [], 3: [(9.5, 10.4, s0, s1)], 4: [(9.0, 11.6, s0, s1)]}[k]
            for z0, z1, x0, x1 in V:
                W.rect('vidrio', x0, x1, z0, z1, .04)
                if cerca:
                    W.bloque('concreto', x0 - .12, x1 + .12, z0 - .18, z0, .2); W.bloque('concreto', x0 - .12, x1 + .12, z1, z1 + .12, .16); m = 5
                    for j in range(1, m): s = x0 + (x1 - x0) * j / m; W.rect('metal', s - .035, s + .035, z0, z1, .07)
                    if z1 - z0 > 2: W.rect('metal', x0, x1, z0 + (z1 - z0) * .62, z0 + (z1 - z0) * .62 + .07, .075)
    # Pabellones blancos de teja: cumbrera a lo largo y faldones hacia cada borde
    for k, h in ((659658, 10.6), (659657, 10.2), (659441, 10.6)):
        p = P[k]; M.prisma('cal', p, -3, h); cx, cy = sum(a[0] for a in p) / len(p), sum(a[1] for a in p) / len(p)
        A = Marco(cx, cy, 57.9 if k != 659658 else 57.6); uv = [A.inv(*a) for a in p]; u0, u1 = min(a[0] for a in uv) + 5.5, max(a[0] for a in uv) - 5.5; c = (min(a[1] for a in uv) + max(a[1] for a in uv)) / 2
        n = len(uv); al = []
        for i in range(n):                  # alero de 70 cm con esquinas a inglete
            a, b, e = uv[i - 1], uv[i], uv[(i + 1) % n]; L1, L2 = math.dist(a, b), math.dist(b, e); n1 = ((b[1] - a[1]) / L1, (a[0] - b[0]) / L1); n2 = ((e[1] - b[1]) / L2, (b[0] - e[0]) / L2); q = max(.35, 1 + n1[0] * n2[0] + n1[1] * n2[1])
            al.append((b[0] + (n1[0] + n2[0]) / q * .7, b[1] + (n1[1] + n2[1]) / q * .7))
        g = lambda a, z: (*A(*a), z); cl = lambda u: min(u1, max(u0, u)); zc = h + 3.4
        for i in range(n):
            a, b = al[i], al[(i + 1) % n]; ra, rb = (cl(a[0]), c), (cl(b[0]), c)
            M.cara('teja', [g(a, h), g(b, h), g(rb, zc)] + ([g(ra, zc)] if abs(ra[0] - rb[0]) > .05 else []))
            M.cara('concreto', [g(uv[(i + 1) % n], h - .06), g(uv[i], h - .06), g(a, h - .06), g(b, h - .06)][::-1]); M.cara('concreto', [g(a, h - .06), g(b, h - .06), g(b, h), g(a, h)])
        barra(M, 'teja', g((u0, c), zc), g((u1, c), zc), .2, 5 if cerca else 3)
        for f in (.15, .5, .85) if cerca else (): x, y = A(u0 + (u1 - u0) * f, c); revolucion(M, 'concreto', x, y, [(.22, zc - .2), (.22, zc + .7), (.34, zc + .75), (.2, zc + 1.1), (0, zc + 1.2)], 6 if cerca else 4)
        for a, b in zip(p, p[1:] + p[:1]):
            W = Muro(M, a, b)
            if W.L < 3.5: continue
            n = max(1, round(W.L / 2.9)) if W.L > 7 else 2 if W.L > 5 else 1
            for f in range(3):
                z = 1.3 + 3.2 * f
                if not cerca:
                    if W.L > 7: W.rect('sombra', .8, W.L - .8, z + .3, z + 1.4, .04)
                    continue
                for i in range(n): s = W.L * (i + .5) / n; W.bloque('concreto', s - .72, s + .72, z - .1, z + 1.82, .05); W.rect('vidrio', s - .58, s + .58, z, z + 1.7, .08); k == 659658 and W.rect('metal', s - .03, s + .03, z, z + 1.7, .11)
    return M
