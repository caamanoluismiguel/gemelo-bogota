"""Maloka. Plataforma, domo y casetas: Catastro. Domo geodésico, prisma de vidrio y nave de lámina: fotos de Commons e imagen satelital."""
import json, math, os
from piezas import Malla, Muro, barra, revolucion, cupula, area

PROCEDENCIA = ('MEDIDO: plataforma, círculo de 28 m del domo y casetas, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: domo geodésico de media esfera con seis hileras de triángulos en «Domo de Maloka.jpg»; prisma de vidrio inclinado en «Maloka (168089261).jpg» y «HUERTA UAQUE MALOKA - BOGOTÁ.jpg»; gradas, cilindro de concreto y aro en «Maloka.jpg»; planta del prisma y de la nave de lámina en la imagen satelital World Imagery (Esri), corrida 2 m para casar con Catastro. '
               'SUPUESTO: alto del prisma (12 m sobre la plaza) y de la nave, caras de la nave que no salen en las fotos, y alto de las casetas. Las salas están bajo la plaza y no se modelan.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 17.3, 'altura_tipo': 'deducida'}
COLORES = {'metal-domo': ((150, 164, 184), .45, .25), 'metal-junta': ((84, 92, 104), .6, .3), 'vidrio': ((70, 146, 164), .18, .1), 'metal-lamina': ((188, 192, 192), .5, .2),
           'concreto': ((158, 153, 142), .95, 0), 'piedra-plaza': ((186, 180, 166), .95, 0), 'piedra-oscura': ((128, 126, 122), .95, 0), 'planta': ((78, 104, 52), .95, 0),
           'metal-naranja': ((186, 98, 48), .5, .2), 'metal-turquesa': ((66, 156, 172), .5, .1)}
ORIGEN = (-74.1095, 4.65538)
HUELLAS = [1077683, 1077677, 1077676, 1077678, 1077686, 1077685, 1078118, 1078120]
FOTOS = ['File:Maloka.jpg', 'File:Domo de Maloka.jpg', 'File:Maloka (168089261).jpg', 'File:Maloka - Cine domo (168089631).jpg', 'File:Maloka in Bogotá Colombia.jpg', 'File:HUERTA UAQUE MALOKA - BOGOTÁ.jpg']
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'maloka-huella.json')))['piezas']}
PLAZA = [(-57.57, 8.57), (-21.07, -48.29), (57.29, 2.0), (20.79, 58.86)]
Z = 1.8                                      # la plaza está ocho gradas arriba del andén
CX, CY, RD = -16.74, -29.12, 14.6
CAMARAS = [((-56, -40, 1.7), (-24, -20, 7.2), 24), ((-75, -60, 60), (-2, 0, 2), 34), ((46, 58, 1.8), (22, 34, 7), 24)]
SOL = -60


def geodesica(f):
    """Icosaedro con un vértice arriba, dividido en f y llevado a la esfera; media esfera superior."""
    a = math.atan(.5); V = [(0, 0, 1)] + [(math.cos(a) * math.cos(math.radians(72 * i)), math.cos(a) * math.sin(math.radians(72 * i)), math.sin(a)) for i in range(5)]
    V += [(math.cos(a) * math.cos(math.radians(72 * i + 36)), math.cos(a) * math.sin(math.radians(72 * i + 36)), -math.sin(a)) for i in range(5)]
    T = [(0, 1 + i, 1 + (i + 1) % 5) for i in range(5)] + [(1 + i, 6 + i, 1 + (i + 1) % 5) for i in range(5)] + [(1 + (i + 1) % 5, 6 + i, 6 + (i + 1) % 5) for i in range(5)]
    def q(t, i, j):
        k = f - i - j; p = [(V[t[0]][n] * k + V[t[1]][n] * i + V[t[2]][n] * j) for n in range(3)]; L = math.sqrt(sum(x * x for x in p))
        return tuple(round(x / L, 5) + 0.0 for x in p)
    c = []
    for t in T:
        for i in range(f):
            for j in range(f - i):
                c.append((q(t, i, j), q(t, i + 1, j), q(t, i, j + 1)))
                if i + j < f - 1: c.append((q(t, i + 1, j), q(t, i + 1, j + 1), q(t, i, j + 1)))
    return [x for x in c if min(p[2] for p in x) > -.02]


def hacer(cerca=True):
    M = Malla('maloka'); seg = 40 if cerca else 20
    # Plataforma, piso en paños oscuros y gradas
    M.prisma('concreto', PLAZA, -3, Z, 'piedra-plaza')
    S = Muro(M, PLAZA[0], PLAZA[1])          # frente a la avenida
    for s0, s1 in ((1, 28.2), (33.2, 38.5)):
        for k in range(7 if cerca else 4):
            n = 8 if cerca else 5; S.bloque('piedra-plaza', s0, s1, -1, Z * (n - 1 - k) / n, .42 * (k + 1) * 8 / n, .42 * k * 8 / n)
    for i in range(12 if cerca else 0):
        for j in range(6):
            s, t = 1.2 + 5.2 * i, -1.2 - 5.2 * j
            if not (s + 5 < 33 and t - 5 > -36) or math.dist(S.l.p(s + 2.4, t - 2.4), (CX, CY)) < 20: continue
            a, b, c, d = [(*S.l.p(x, y), Z + .03) for x, y in ((s, t - 4.7), (s, t), (s + 4.7, t), (s + 4.7, t - 4.7))]
            M.cara('piedra-oscura', [d, a, b]); (i + j) % 3 and M.cara('piedra-oscura', [d, b, c])
    # Domo geodésico sobre su jardinera
    zb = Z + .9
    revolucion(M, 'concreto', CX, CY, [(16.6, -3), (16.6, Z + .75), (16.0, Z + .75), (16.0, Z + .55)], seg)
    revolucion(M, 'planta', CX, CY, [(16.0, Z + .55), (15.3, Z + 1.0), (14.2, Z + .8)], seg)
    G = geodesica(4); e = lambda p, r=RD: (CX + p[0] * r, CY + p[1] * r, zb + p[2] * r)
    aristas, nudos = set(), set()
    for t in G:
        M.cara('metal-domo', [e(p) for p in t]); nudos.update(t)
        for a, b in zip(t, t[1:] + t[:1]): aristas.add((min(a, b), max(a, b)))
        if not cerca:                         # junta oscura: una tira por lado
            c = [sum(p[k] for p in t) / 3 for k in range(3)]
            for a, b in ((t[0], t[1]),): M.cara('metal-junta', [e(a, RD + .06), e(b, RD + .06), e([b[k] * .93 + c[k] * .07 for k in range(3)], RD + .1), e([a[k] * .93 + c[k] * .07 for k in range(3)], RD + .1)])
    if cerca:
        for a, b in aristas: barra(M, 'metal-junta', e(a, RD + .02), e(b, RD + .02), .085, 3)
        for p in nudos:
            h = math.hypot(p[0], p[1]); u = (-p[1] / h, p[0] / h, 0) if h > .01 else (1, 0, 0); v = (p[1] * u[2] - p[2] * u[1], p[2] * u[0] - p[0] * u[2], p[0] * u[1] - p[1] * u[0]); c = e(p, RD + .16)
            M.cara('metal-domo', [tuple(c[k] + .34 * (u[k] * math.cos(math.pi * i / 3) + v[k] * math.sin(math.pi * i / 3)) for k in range(3)) for i in range(6)])
        # escalera de servicio curva
        t = math.radians(150)
        for s in (-.28, .28):
            q = [(CX + math.cos(t) * RD * 1.02 * math.cos(x) - s * math.sin(t), CY + math.sin(t) * RD * 1.02 * math.cos(x) + s * math.cos(t), zb + RD * 1.02 * math.sin(x)) for x in [math.radians(4 + 12 * i) for i in range(7)]]
            for a, b in zip(q, q[1:]): barra(M, 'metal-junta', a, b, .05, 3)
        for i in range(36):
            x = math.radians(5 + 2 * i); c = [CX + math.cos(t) * RD * 1.02 * math.cos(x), CY + math.sin(t) * RD * 1.02 * math.cos(x), zb + RD * 1.02 * math.sin(x)]
            barra(M, 'metal-junta', (c[0] + .28 * math.sin(t), c[1] - .28 * math.cos(t), c[2]), (c[0] - .28 * math.sin(t), c[1] + .28 * math.cos(t), c[2]), .03, 3)
    # Cilindro de concreto con banda turquesa y aro
    x, y = S.l.p(30.7, 0.2); n = 24 if cerca else 12
    revolucion(M, 'concreto', x, y, [(2.5, -3), (2.5, 5.0), (2.3, 5.0)], n); revolucion(M, 'metal-turquesa', x, y, [(2.36, 5.0), (2.36, 5.6), (0, 5.6)], n)
    if cerca:
        for z in (1.4, 3.2): revolucion(M, 'metal-junta', x, y, [(2.505, z), (2.53, z + .02), (2.505, z + .04)], n)
    q = [(x + 2.0 * math.cos(t), y + 2.0 * math.sin(t), 7.2 + 1.55 * math.sin(t + .6) + .5 * math.cos(2 * t)) for t in [2 * math.pi * i / (18 if cerca else 8) for i in range(19 if cerca else 9)]]
    for a, b in zip(q, q[1:]): barra(M, 'metal-naranja', a, b, .1, 5 if cerca else 3)
    # Prisma de vidrio: gablete vertical al norte, plano empinado al oriente y plano largo hacia el jardín
    A, B, C, D, E = (16, 45.7), (30.5, 43.7), (38, 31), (2.5, 11.5), (3.5, 25); R1, R2 = (23.2, 44.7, Z + 12), (30.6, 31.8, Z + 12)
    g = lambda p: (*p, Z)
    mz = lambda a, b, t: tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
    M.cara('vidrio', [g(C), g(B), R1, R2]); M.cara('vidrio', [g(B), g(A), R1]); M.cara('vidrio', [g(A), g(E), R1]); M.cara('vidrio', [g(E), g(D), R2, R1]); M.cara('vidrio', [g(D), g(C), R2])
    for a, b in ((g(B), R1), (g(A), R1), (R1, R2), (g(C), R2), (g(D), R2), (g(C), g(B)), (g(B), g(A)), (g(A), g(E)), (g(E), g(D))): barra(M, 'metal-lamina', a, b, .13, 4 if cerca else 3)
    m = 8 if cerca else 4
    def malla(a, b, c, d, n1, n2, r=.07):    # correas de a-b hacia d-c
        for i in range(1, n1): barra(M, 'metal-lamina', mz(a, b, i / n1), mz(d, c, i / n1), r, 3)
        for i in range(1, n2): barra(M, 'metal-lamina', mz(a, d, i / n2), mz(b, c, i / n2), r * .8, 3)
    malla(g(C), g(B), R1, R2, m + 1, m); malla(g(E), g(D), R2, R1, m, m + 2)
    for i in range(1, m):
        t = i / m; barra(M, 'metal-lamina', mz(g(E), g(A), t), mz(g(E), R1, t), .05, 3)
        p = mz(g(B), g(A), t); h = 12 * (t * 2 if t < .5 else 2 - 2 * t); barra(M, 'metal-lamina', p, (p[0], p[1], Z + h), .05, 3)
        barra(M, 'metal-lamina', mz(g(B), R1, t), mz(g(A), R1, t), .04, 3); barra(M, 'metal-lamina', mz(g(A), R1, t), mz(g(E), R1, t), .04, 3)
    # Nave de lámina: cumbrera corrida, alero bajo hacia el suroriente
    a, b, c, d = (-6, 3.5), (37.5, 28.5), (50, 9), (6.5, -16); k = .36
    f = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    r0, r1, ze, zr, zs = f(a, d, k), f(b, c, k), Z + 5.2, Z + 8.6, Z + 3.4
    for p, q, z0, z1, pr in ((a, d, ze, zs, r0), (c, b, zs, ze, r1)):
        M.cara('metal-lamina', [(*p, Z - .1), (*q, Z - .1), (*q, z1), (*pr, zr), (*p, z0)])
    M.cara('metal-turquesa', [(*a, Z - .1), (*b, Z - .1), (*b, ze), (*a, ze)][::-1]); M.cara('metal-turquesa', [(*d, Z - .1), (*c, Z - .1), (*c, zs), (*d, zs)])
    M.cara('metal-lamina', [(*b, ze), (*a, ze), (*r0, zr), (*r1, zr)]); M.cara('metal-lamina', [(*d, zs), (*c, zs), (*r1, zr), (*r0, zr)])
    barra(M, 'metal-junta', (*r0, zr + .05), (*r1, zr + .05), .14, 4)
    for i in range(17 if cerca else 9):      # nervaduras del techo
        t = i / (16 if cerca else 8)
        barra(M, 'metal-junta', (*f(r0, r1, t), zr + .04), (*f(d, c, t), zs + .04), .07, 3); barra(M, 'metal-junta', (*f(r0, r1, t), zr + .04), (*f(a, b, t), ze + .04), .06, 3)
    if cerca:
        for p, q, z0, z1 in ((a, d, ze, zs), (c, b, zs, ze)):
            W = Muro(M, p, q); fr = k if p == a else 1 - k; tope = lambda s: z0 + (zr - z0) * s / (W.L * fr) if s < W.L * fr else zr + (z1 - zr) * (s - W.L * fr) / (W.L * (1 - fr))
            for i in range(1, 12): s = W.L * i / 12; W.bloque('metal-junta', s - .05, s + .05, Z, tope(s) - .05, .07)
            for z in (Z + 2.2, Z + 3.4): W.bloque('metal-junta', 0, W.L, z - .05, z + .05, .08)
            z = Z + 5; W.bloque('metal-junta', W.L * (.03 if p == a else .32), W.L * (.68 if p == a else .97), z - .05, z + .05, .08)
        for W, h in ((Muro(M, d, c), zs),):
            for i in range(17): s = W.L * i / 16; W.bloque('metal-junta', max(0, s - .06), min(W.L, s + .06), Z, h, .08)
    # Jardín hundido, visto desde arriba como una masa verde
    J = [(-22, 7), (-17, -.6), (.6, 10.6), (-4.4, 18.4)]; M.prisma('concreto', J, Z, Z + .5); n = 5 if cerca else 3
    for i in range(n):
        for j in range(3 if cerca else 2):
            t, w = (i + .5) / n, (j + .5) / (3 if cerca else 2); p, q = f(J[0], J[3], t), f(J[1], J[2], t); x, y = f(p, q, w)
            revolucion(M, 'planta', x, y, [(1.5, Z + .5), (1.9 + .2 * ((i + j) % 2), Z + 1.6), (1.1, Z + 2.6 + .5 * ((i * 2 + j) % 3)), (0, Z + 3 + .5 * ((i * 2 + j) % 3))], 7 if cerca else 5, i + j)
    # Casetas: la del domo pequeño, la de servicios y la cubierta de paneles
    M.prisma('metal-turquesa', P[1077678], Z, Z + 4.2, 'metal-lamina')
    c = [sum(p[i] for p in P[1077678]) / 4 for i in (0, 1)]; revolucion(M, 'vidrio', *c, cupula(3.1, 2.0, Z + 4.2, 5 if cerca else 3), 16 if cerca else 8)
    M.prisma('concreto', [(54.76, 5.95), (57.29, 2.0), (43.41, -6.91), (38.23, 1.17), (52.11, 10.07)], Z, Z + 4.4, 'metal-lamina')
    p = P[1077685] if area(P[1077685]) > 0 else P[1077685][::-1]
    M.prisma('metal-junta', p, Z + 2.9, Z + 3.15, 'vidrio', base=True)
    for q in p: x, y = [q[i] * .94 + sum(r[i] for r in p) * .015 for i in (0, 1)]; barra(M, 'metal-junta', (x, y, Z), (x, y, Z + 2.9), .12, 4)
    for p in (P[1077678], [(54.76, 5.95), (57.29, 2.0), (43.41, -6.91), (38.23, 1.17), (52.11, 10.07)]):
        p = p if area(p) > 0 else p[::-1]
        for a, b in zip(p, p[1:] + p[:1]):
            W = Muro(M, a, b); m = max(1, int(W.L / 3))
            for i in range(m if cerca else 0): s = W.L * (i + .5) / m; W.rect('vidrio', s - 1, s + 1, Z + 1.2, Z + 3.2, .05); W.bloque('metal-lamina', s - 1.1, s + 1.1, Z + 1.05, Z + 1.2, .14)
    return M
