"""Edificio UGI. Torre de pisos colgados: el núcleo se ve desnudo abajo y los pisos flotan sobre la plataforma. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, muros
from archivo_general import adentro, tapa

PROCEDENCIA = ('MEDIDO: planta de la torre con sus dos entrantes, de la plataforma y del cuerpo de la punta sur, y 20 pisos, Catastro Bogotá (563554, 563555, 563556). '
               'DEDUCIDO: 19 franjas de antepecho contadas en «Edificio UGI.jpg», corona de aletas en dos filas, hueco bajo los pisos y plataforma con remate inclinado por proporción en esa foto y en «2018 Bogotá edificio UGI.jpg». '
               'SUPUESTO: alto total de 75 m, que Wikipedia da sin referencia y que cuadra con 19 pisos de 3,25 m; medida del núcleo en planta y cubierta. No se modela el letrero.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 75, 'altura_tipo': 'supuesta', 'altura_fuente': 'Wikipedia, sin referencia'}
HUELLAS = [563554, 563555, 563556]
FOTOS = ['File:Edificio UGI.jpg', 'File:2018 Bogotá edificio UGI.jpg', 'File:Edificio UGI (torre).jpg', 'File:Edificio UGI (Esquina Carrera 13 con Calle 39).jpg', 'File:Edificio UGI construccion.jpg']
ORIGEN = (-74.06733, 4.62761)
COLORES = {'piedra-clara': ((206, 206, 198), .85, 0), 'piedra-junta': ((120, 120, 114), .95, 0), 'vidrio': ((38, 44, 52), .2, .1), 'vidrio-entrante': ((24, 28, 40), .15, .1), 'concreto': ((142, 140, 132), .95, 0),
           'concreto-nucleo': ((104, 100, 94), .95, 0), 'hierro': ((36, 37, 40), .6, .3), 'terraza': ((118, 116, 110), .95, 0), 'piedra-escalera': ((132, 104, 90), .95, 0)}
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ugi-huella.json')))['piezas']}
ORI = [(-3.11, 16.16), (.56, 12.83), (6.04, 24.52), (6.06, 38.37), (.6, 36.76)]          # las dos alas, entre entrante y entrante
OCC = [(-5.72, 37.99), (-10.7, 42.15), (-16.09, 29.55), (-14.49, 15.77), (-9.61, 17.89)]
ZB, N, H = 8.9, 19, 3.25                 # bajo la primera franja, pisos colgados, alto de piso
ZC = ZB + N * H                          # arranque de la corona
ALTO, ANT = 75.0, 1.5
CAMARAS = [((22, -46, 1.7), (-5, 14, 31), 24), ((52, 92, 70), (-5, 20, 32), 34), ((36, 62, 1.7), (-3, 24, 22), 24)]
SOL = 60


def corrida(L, d):
    """Línea abierta (antihoraria) corrida d metros hacia adentro, con ingletes."""
    r = []
    for i, p in enumerate(L):
        T = [(L[j + 1][0] - L[j][0], L[j + 1][1] - L[j][1]) for j in (i - 1, i) if 0 <= j < len(L) - 1]
        n = [(-y / math.hypot(x, y), x / math.hypot(x, y)) for x, y in T]; a, b = n[0], n[-1]; k = d / (1 + a[0] * b[0] + a[1] * b[1])
        r.append((p[0] + (a[0] + b[0]) * k, p[1] + (a[1] + b[1]) * k))
    return r


def franja(M, mat, L, z0, z1, grueso, abajo=None):
    """Antepecho corrido: cara, canto de abajo, repisa de arriba y puntas."""
    D = corrida(L, grueso)
    for a, b, c, d in zip(L, L[1:], D[1:], D):
        M.cara(mat, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]); M.cara(mat, [(*a, z1), (*b, z1), (*c, z1), (*d, z1)]); M.cara(abajo or mat, [(*d, z0), (*c, z0), (*b, z0), (*a, z0)])
    for a, d, k in ((L[0], D[0], 1), (L[-1], D[-1], -1)): M.cara(mat, [(*d, z0), (*a, z0), (*a, z1), (*d, z1)][::k])


def hacer(cerca=True):
    M = Malla('ugi'); T = P[563554]
    dentro = adentro(T if sum(T[i][0] * T[(i + 1) % len(T)][1] - T[(i + 1) % len(T)][0] * T[i][1] for i in range(len(T))) > 0 else T[::-1], .75)
    # Núcleo desnudo y pisos colgados
    nuc = [(-9.3, 19.5), (-2.4, 18.3), (.6, 24), (.4, 35.2), (-6.6, 36.6), (-10.3, 29.5)]
    M.prisma('concreto-nucleo', nuc, -3, ZB + .4)
    for W in muros(M, dentro):
        for i in range(4): W.M.cara('vidrio' if W.L > 3.2 else 'vidrio-entrante', [W.g(0, 0, z) if s == 0 else W.g(W.L, 0, z) for s, z in ((0, ZB + .3), (1, ZB + .3), (1, ZC), (0, ZC))]); break
    tapa(M, 'terraza', dentro, ALTO - 2.6)
    q = [(x, -y) for x, y in dentro]; C = type('R', (), {'cara': lambda s, m, p: M.cara(m, [(x, -y, z) for x, y, z in p])})(); tapa(C, 'concreto-nucleo', q[::-1], ZB + .3)
    if cerca:                                                   # vigas radiales que se ven por debajo
        for a in ORI + OCC: c = (-4.6 + (a[0] + 4.6) * .45, 27.5 + (a[1] - 27.5) * .45); w = Muro(M, c, a); w.bloque('concreto-nucleo', 0, w.L - 1.1, ZB - .05, ZB + .35, .25, -.25)
    for L in (ORI, OCC):
        for i in range(N):
            z = ZB + i * H; franja(M, 'piedra-clara', L, z, z + ANT, .95, 'concreto')
            for a, b in zip(L, L[1:]) if cerca else ():
                W = Muro(M, a, b); n = round(W.L / .82)
                for k in range(1, n): s = W.L * k / n; W.rect('piedra-junta', s - .022, s + .022, z, z + ANT, .012)
        for a, b in zip(corrida(L, .75), corrida(L, .75)[1:]) if cerca else ():
            W = Muro(M, a, b); n = max(1, round(W.L / 2.7))
            for k in range(1, n): s = W.L * k / n; W.rect('hierro', s - .05, s + .05, ZB + ANT, ZC, .05)
    for a, b in ((ORI[-1], OCC[0]), (OCC[-1], ORI[0])):         # entrantes de vidrio oscuro con viga en cada piso
        t = Muro(M, a, b); f = [p for p in dentro if -1.5 < (p[0] - a[0]) * t.l.u[0] + (p[1] - a[1]) * t.l.u[1] < t.L + 1.5 and abs((p[0] - a[0]) * t.l.n[0] + (p[1] - a[1]) * t.l.n[1]) < 3.5]
        W = max((w for w in muros(M, dentro) if w.l.a in f), key=lambda w: w.L, default=None)
        for i in range(N) if W else (): W.bloque('hierro', .02, W.L - .02, ZB + i * H, ZB + i * H + .75, .22)

    # Corona: esquinas macizas y aletas verticales en dos filas
    R = ORI + OCC; F = Muro(M, R[0], R[1])
    piso = [p for p in R]; base = corrida(R + [R[0]], .02)[:-1]
    M.prisma('hierro', adentro(R, .8), ZC - .3, ALTO - 1.0, 'terraza', base=True); M.prisma('piedra-clara', R, ZC, ZC + .75, 'terraza', base=True)
    macizo = {0: (0, 1), 3: (0, 1), 5: (0, 1), 8: (0, 1), 1: (0, .16), 2: (.88, 1), 6: (0, .12), 7: (.9, 1)}
    for i in range(len(R)):
        W = Muro(M, R[i], R[(i + 1) % len(R)]); a, b = [x * W.L for x in macizo.get(i, (0, 0))]
        if b - a > .1:
            W.bloque('piedra-clara', a, b, ZC + .75, ALTO, 0, -.5)
            if cerca:
                for z in (ZC + 1.75, ZC + 3.1): W.rect('piedra-junta', a, b, z, z + .07, .02)
        s0, s1 = (0, W.L) if b - a <= .1 else ((b, W.L) if a == 0 else (0, a))
        if s1 - s0 < .5: continue
        for z0, z1 in ((ZC + .8, ZC + 2.05), (ZC + 2.75, ALTO - .15)):
            W.bloque('piedra-clara', s0, s1, z0 + .15, z1 - .3, -.45, -.6)
            n = round((s1 - s0) / (.42 if cerca else 1.6))
            for k in range(n):
                s = s0 + (s1 - s0) * (k + .5) / n; g = W.g; e = .05 if cerca else .2
                M.cara('piedra-clara', [g(s - e, -.5, z0), g(s - e, .22, z0), g(s - e, .22, z1), g(s - e, -.5, z1)]); M.cara('piedra-clara', [g(s + e, -.5, z0), g(s + e, .22, z0), g(s + e, .22, z1), g(s + e, -.5, z1)][::-1]); W.rect('piedra-clara', s - e, s + e, z0, z1, .22)

    # Plataforma triangular: vitrina, franja blanca, y punta sur de concreto con la cubierta que baja hacia la torre
    A, B, C1, D = (-11.65, -8.82), (-.66, -10.29), (5.6, 19.6), (-14.4, 15.0)
    pl = [(-10.66, -17.43), (-2.26, -17.94), C1, (.6, 24.6), (-12.6, 21), D]
    M.prisma('vidrio', adentro(pl, .9), -3, 3.4, 'terraza'); M.prisma('piedra-escalera', pl, -3, .35)
    M.prisma('piedra-clara', pl, 3.3, 5.0, 'terraza', base=True)
    Zp, Zq, Yf = 9.4, 5.02, 5.0                                  # alto en la punta, donde muere la cubierta
    izq = Muro(M, pl[1], C1); der = Muro(M, D, pl[0]); La = 21.5
    for W, s0, s1, z0, z1 in ((izq, 1.2, La, Zp, Zq), (der, der.L - 1.2, der.L - La, Zp, Zq)):
        q = [(s0, 5.0), (s1, 5.0), (s0, z0 - .7)]; q = q if s1 > s0 else q[::-1]; W.plano('piedra-clara', q, -.25)
        if cerca:
            n = 24
            for k in range(1, n): s = s0 + (s1 - s0) * k / n; W.rect('piedra-junta', s - .03, s + .03, 5.0, z0 - .7 + (5.0 - z0 + .7) * k / n, -.23)
        q = [(s0, z0 - .85), (s1, z1 - .1), (s1, z1 + .35), (s0, z0)]; q = q if s1 > s0 else q[::-1]; W.plano('concreto', q, .1); g = W.g    # viga inclinada de borde
        a, b = ((s0, z0 - .85), (s1, z1 - .1)); e = [g(a[0], -.3, a[1]), g(b[0], -.3, b[1]), g(b[0], .1, b[1]), g(a[0], .1, a[1])]; M.cara('concreto', e if s1 > s0 else e[::-1])
        W.rect('hierro', *sorted((s0, s1)), 3.25, 3.5, .04)
    a, b, c, d = izq.g(1.2, .1, Zp), izq.g(La, .1, Zq + .35), der.g(der.L - La, .1, Zq + .35), der.g(der.L - 1.2, .1, Zp); M.cara('concreto', [a, b, c, d])
    f0, f1, m = pl[0], pl[1], (-5.94, -17.17)
    x = lambda p, q, t: (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
    for p, q in ((x(f0, f1, -.02), x(f0, f1, .43)), (x(f0, f1, .53), x(f0, f1, 1.02))):   # dos planchas de concreto recostadas
        r = 2.6; lo = [(*p, 2.7), (*q, 2.7)]; hi = [(q[0], q[1] + r, Zp + .05), (p[0], p[1] + r, Zp + .05)]; hb = [(x_, y_ + 1.1, z_) for x_, y_, z_ in hi]; lb = [(x_, y_ + 1.1, z_) for x_, y_, z_ in lo]
        M.cara('concreto', lo + hi); M.cara('concreto', [hi[1], hi[0], hb[0], hb[1]]); M.cara('concreto', [lo[1], lb[1], hb[0], hi[0]]); M.cara('concreto', [lb[0], lo[0], hi[1], hb[1]]); M.cara('concreto', [lb[0], lb[1], lo[1], lo[0]])
    M.prisma('concreto-nucleo', [x(f0, f1, .05), x(f0, f1, .95), (-2.6, -14.2), (-10.2, -14.2)], -3, 2.7); M.cara('hierro', [(-10.3, -15.6, 2.7), (-2.3, -15.9, 2.7), (-2.3, -14.6, Zp - .3), (-10.3, -14.4, Zp - .3)])
    return M
