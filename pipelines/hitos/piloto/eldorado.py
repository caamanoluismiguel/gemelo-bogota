"""Aeropuerto El Dorado, terminal 1: volumen exterior general. Planta: Catastro. Cubierta metálica en L con esquina curva,
vidrio al frente público y viaducto de salidas: fotos de Commons. Sin interiores, puentes de abordaje, pistas ni operación."""
import math
from piezas import Malla, Muro, Marco, barra, revolucion

PROCEDENCIA = 'MEDIDO: ancho y largo de la terminal y de sus muelles, Catastro Bogotá (medidas tomadas de las 20 piezas citadas, con contorno simplificado). DEDUCIDO: aleros cerca de 14 m, cubierta inclinada, vidrio, celosía y viaducto, de las fotos de Commons desde el andén público. SUPUESTO: alto de los muelles y del cuerpo occidental, pendiente de sus techos, recorrido y rampas del viaducto.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.6, 'altura_tipo': 'deducida'}
COLORES = {'metal-cubierta': ((178, 183, 188), .5, .3), 'metal-blanco': ((226, 229, 230), .5, .1), 'vidrio': ((74, 112, 116), .15, .2),
           'metal-perfil': ((150, 158, 162), .5, .4), 'metal-celosia': ((112, 112, 114), .6, .4), 'metal-cielo': ((92, 96, 100), .7, .1),
           'concreto': ((166, 162, 152), .9, 0), 'concreto-via': ((112, 112, 112), .95, 0), 'pintura-amarilla': ((226, 172, 34), .8, 0)}
ORIGEN = (-74.1405, 4.6975)
HUELLAS = [1002194, 1002165, 1002281, 1002254, 1002238, 1002221, 1002107, 1002203, 1002115, 1433629, 1002261, 1002282, 1433642, 1002154, 1002235, 1002122, 1002125, 1002129, 1433657, 1433660]
FOTOS = ['File:Aeropuerto Internacional El Dorado 10.jpg', 'File:Aeropuerto el dorado5.jpg', 'File:Aeropuerto el dorado 4.jpg', 'File:Aeropuerto el dorado6.jpg']
E = Marco(0, 0, -37)                                 # u a lo largo de la terminal, hacia el suroriente; v hacia el nororiente
g = lambda u, v, z: (*E(u, v), z)
CAMARAS = [(g(132, 30, 1.7), g(62, 50, 7.5), 24), (g(330, -420, 330), g(-120, 10, 0), 36), (g(-128, -85, 24), g(-85, 60, 6), 22)]
SOL = 10
RC, UC, VC = 32.0, -125.0, -5.0                      # curva cóncava del frente público


def hacer(cerca=True):
    M = Malla('eldorado')
    N = 12 if cerca else 7

    # Camino del frente público: brazo oriental, curva y brazo occidental. n = hacia adentro del edificio.
    def camino(ini=58.0, fin=-93.0, paso=14.0):
        c = [(ini - (ini - UC) * i / round((ini - UC) / paso), 27.0, 0.0, 1.0) for i in range(round((ini - UC) / paso))]
        c += [(UC - RC * math.sin(t), VC + RC * math.cos(t), -math.sin(t), math.cos(t)) for t in [math.pi / 2 * i / N for i in range(N + 1)]]
        k = round((VC - fin) / paso)
        return c + [(UC - RC, VC - (VC - fin) * i / k, -1.0, 0.0) for i in range(1, k + 1)]
    P = camino(paso=14 if cerca else 30)
    q = lambda p, d, z: g(p[0] + p[2] * d, p[1] + p[3] * d, z)

    def cinta(mat, d0, z0, d1, z1, C=P, inv=False):
        for a, b in zip(C, C[1:]):
            f = [q(a, d0, z0), q(b, d0, z0), q(b, d1, z1), q(a, d1, z1)]
            M.cara(mat, f if inv else f[::-1])

    # Terminal en L: perfil de la cubierta desde la punta del alero público hasta la fachada posterior
    PERF = [(-8, 14.6), (0, 15.2), (45, 18.6), (81, 15.2), (84, 15.0)]
    for (d0, z0), (d1, z1) in zip(PERF, PERF[1:]): cinta('metal-cubierta', d0, z0, d1, z1)
    cinta('metal-blanco', -8, 13.5, -8, 14.6); cinta('metal-cielo', 0, 13.2, -8, 13.5)
    cinta('metal-blanco', 84, 15.0, 84, 13.9); cinta('metal-cielo', 84, 13.9, 80.5, 13.6)
    cinta('concreto', 0, -3, 0, 5.2); cinta('vidrio', 0, 5.2, 0, 13.25)
    cinta('concreto', 80.5, 5.2, 80.5, -3); cinta('vidrio', 80.5, 13.65, 80.5, 5.2)
    for z, h in ((5.0, .5), (7.9, .45)): cinta('metal-perfil', -.35, z, -.35, z + h); cinta('metal-perfil', -.35, z + h, 0, z + h)
    for i, p in enumerate(P):                        # mástiles redondos y juntas de la cubierta
        if i % 2 == 0 or not cerca:
            c = E(p[0] - p[2] * .7, p[1] - p[3] * .7); revolucion(M, 'metal-perfil', *c, [(.42, 0), (.42, 13.4)], 8 if cerca else 4)
        if cerca and i % 2 == 0 and 0 < i < len(P) - 1:
            for (d0, z0), (d1, z1) in zip(PERF[:3], PERF[1:4]): barra(M, 'metal-blanco', q(p, d0, z0 + .05), q(p, d1, z1 + .05), .22)
    if cerca:                                        # montantes y travesaños del vidrio
        for a, b in zip(P, P[1:]):
            L = math.dist(a[:2], b[:2]); k = max(1, round(L / 3.5))
            for j in range(k):
                t = j / k; p = tuple(a[i] + (b[i] - a[i]) * t for i in range(4))
                M.cara('metal-perfil', [q(p, -.08, 5.5), q((p[0] - p[3] * .16, p[1] + p[2] * .16, p[2], p[3]), -.08, 5.5),
                                        q((p[0] - p[3] * .16, p[1] + p[2] * .16, p[2], p[3]), -.08, 13.25), q(p, -.08, 13.25)][::-1])
        cinta('metal-perfil', -.08, 10.6, -.08, 10.8)

    # Remates: extremo oriental de vidrio completo y extremo occidental
    def vidriera(W, s0, s1, z0, z1, pasos=3.0, pisos=2.05):
        W.rect('vidrio', s0, s1, z0, z1, .02)
        if cerca:
            k = round((s1 - s0) / pasos)
            for i in range(k + 1): s = s0 + .06 + (s1 - s0 - .12) * i / k; W.bloque('metal-perfil', s - .06, s + .06, z0, z1, .12)
            for i in range(1, int((z1 - z0) / pisos) + 1): W.bloque('metal-perfil', s0, s1, z0 + i * pisos - .05, z0 + i * pisos + .05, .1)
    for p, sg in ((P[0], 1), (P[-1], -1)):
        c = [q(p, d, z) for d, z in ((0, -3), (80.5, -3), (80.5, 13.6), (45, 17), (0, 13.6))]
        M.cara('concreto', c if sg > 0 else c[::-1])
        f = [(d, z) for d, z in PERF]; f2 = [(d, z - 1.5) for d, z in PERF]
        e = lambda d, z, x: (*E(p[0] + p[2] * d + (x if sg > 0 else 0), p[1] + p[3] * d - (0 if sg > 0 else x)), z)
        for (d0, z0), (d1, z1) in zip(f, f[1:]):     # faldón blanco del borde, volado 1,6 m
            t = [e(d0, z0 - 1.5, 1.6), e(d1, z1 - 1.5, 1.6), e(d1, z1, 1.6), e(d0, z0, 1.6)]; M.cara('metal-blanco', t if sg > 0 else t[::-1])
            t = [e(d0, z0, 0), e(d0, z0, 1.6), e(d1, z1, 1.6), e(d1, z1, 0)]; M.cara('metal-cubierta', t if sg > 0 else t[::-1])
            t = [e(d0, z0 - 1.5, 1.6), e(d0, z0 - 1.5, 0), e(d1, z1 - 1.5, 0), e(d1, z1 - 1.5, 1.6)]; M.cara('metal-cielo', t if sg > 0 else t[::-1])
        W = Muro(M, q(p, 0, 0)[:2], q(p, 80.5, 0)[:2]) if sg > 0 else Muro(M, q(p, 80.5, 0)[:2], q(p, 0, 0)[:2])
        if sg > 0: vidriera(W, .3, 30, .3, 13.5)
        else: vidriera(W, W.L - 45, W.L - .3, 5.2, 13.5)

    def nave(u0, u1, v0, v1, z, cumbre, bajo=5.2, vuelo=1.6, caras='nseo', eje='u', pie='concreto'):
        """Muelle o cuerpo recto: zócalo, banda de vidrio y cubierta metálica a dos aguas de poca pendiente."""
        R = E.rect(u0, u1, v0, v1); M.prisma(pie, R, -3, bajo); M.prisma('vidrio', R, bajo, z)
        a, b, c, d = u0 - vuelo, u1 + vuelo, v0 - vuelo, v1 + vuelo
        M.prisma('metal-blanco', E.rect(a, b, c, d), z, z + .9, 'metal-cubierta', base=True)
        m = (v0 + v1) / 2 if eje == 'u' else (u0 + u1) / 2
        if eje == 'u': t = [(a, c), (b, c), (b, m), (a, m), (b, d), (a, d)]
        else: t = [(b, c), (b, d), (m, d), (m, c), (a, d), (a, c)]
        o = lambda i, h: g(*t[i], z + .9 + h)
        M.cara('metal-cubierta', [o(0, .02), o(1, .02), o(2, cumbre), o(3, cumbre)]); M.cara('metal-cubierta', [o(3, cumbre), o(2, cumbre), o(4, .02), o(5, .02)])
        M.cara('metal-blanco', [o(1, 0), o(4, 0), o(2, cumbre)]); M.cara('metal-blanco', [o(5, 0), o(0, 0), o(3, cumbre)])
        lados = {'s': (R[0], R[1]), 'e': (R[1], R[2]), 'n': (R[2], R[3]), 'o': (R[3], R[0])}
        for k in caras:
            W = Muro(M, *lados[k]); W.bloque('metal-perfil', 0, W.L, bajo - .2, bajo + .3, .25)
            n = max(2, round(W.L / (6 if cerca else 24)))
            for i in range(n + 1): s = .15 + (W.L - .3) * i / n; W.rect('metal-perfil', s - .12, s + .12, bajo + .3, z, .06)
            if cerca: W.rect('metal-perfil', 0, W.L, (bajo + z) / 2 + .6, (bajo + z) / 2 + .8, .07)
        return R

    # Cuerpo oriental escalonado y volumen de celosía metálica (fotos del andén público)
    nave(59.7, 103, 77.5, 105, 15.0, 1.3, 5.2, 1.6, 'se')
    M.prisma('vidrio', E.rect(59.7, 68.6, 56, 75.8), -3, 14.6); M.prisma('metal-blanco', E.rect(59.7, 71.5, 53, 75.8), 14.6, 16.1, 'metal-cubierta', base=True)
    vidriera(Muro(M, E(59.8, 56), E(68.6, 56)), .1, 8.7, .3, 14.6)
    W = Muro(M, E(103, 77.5), E(103, 105)); vidriera(W, .3, 24, .3, 14.6)
    R = E.rect(69, 92.5, 55, 77.2); M.prisma('metal-celosia', R, -3, 11.2)
    for a, b in ((R[0], R[1]), (R[1], R[2]), (R[3], R[0])):
        W = Muro(M, a, b)
        n = 26 if cerca else 7
        for i in range(n): z = .4 + 10.7 * i / n; W.bloque('metal-perfil', 0, W.L, z, z + 10.7 / n * .4, .18)
        for i in range(5): s = .1 + (W.L - .2) * i / 4; W.bloque('metal-celosia', s - .1, s + .1, 0, 11.4, .28)
    # Muelles
    nave(105.5, 378, 83.5, 106, 11.0, 1.4)                                     # oriental
    nave(-530, -238, 73, 105, 11.2, 1.8, caras='sno')                          # norte
    M.prisma('metal-cubierta', E.rect(-529, -449, 76, 102), 11, 14.6); M.prisma('metal-cubierta', E.rect(-440, -390, 80, 98), 11, 14.4)
    nave(-570, -300, -246, -212, 11.2, 1.8, caras='sno')                       # sur
    nave(-237, -215, -152, -94, 11.2, 1.0, eje='v', caras='o')                 # unión de los dos brazos

    def codo(uc, vc, r0, r1, t0, t1, z, m0='vidrio'):
        k = 10 if cerca else 6; T = [t0 + (t1 - t0) * i / k for i in range(k + 1)]; p = lambda r, t: (uc + r * math.cos(t), vc + r * math.sin(t))
        pol = [E(*p(r0, t)) for t in T] + [E(*p(r1, t)) for t in T[::-1]]
        M.prisma('concreto', pol, -3, 5.2); M.prisma(m0, pol, 5.2, z)
        pol = [E(*p(r0 - 1.2, t)) for t in T] + [E(*p(r1, t)) for t in T[::-1]]
        M.prisma('metal-blanco', pol, z, z + .9, 'metal-cubierta', base=True)
        if cerca:
            for a, b in zip(T, T[1:]): barra(M, 'metal-perfil', g(*p(r0 - .1, a), 5.2), g(*p(r0 - .1, a), z), .14); barra(M, 'metal-perfil', g(*p(r0 - .1, a), 5.3), g(*p(r0 - .1, b), 5.3), .22)
    codo(-300, -149, 63, 82, -math.pi / 2, 0, 11.17)
    codo(-300, 13, 61, 100, .02, math.pi / 2, 11.17)
    # Cuerpo occidental: planta de Catastro con frente curvo hacia los muelles
    k = 8 if cerca else 5
    cur = [(-300 + 82.2 * math.cos(t), -149 + 82.2 * math.sin(t)) for t in [-math.pi / 2 + .02 + (math.pi / 2 - .04) * i / k for i in range(k + 1)]]
    pol = [E(*p) for p in cur + [(-214, -118), (-165, -118), (-163, -243), (-298, -245)]]
    M.prisma('concreto', pol, -3, 5.2); M.prisma('vidrio', pol, 5.2, 13.2); M.prisma('metal-blanco', pol, 13.2, 14.4, 'metal-cubierta')
    for a, b in ((pol[-3], pol[-2]), (pol[-2], pol[-1]), (pol[-4], pol[-3])):
        W = Muro(M, a, b); W = W if W.l.n[0] * (E(-190, -180)[0] - a[0]) + W.l.n[1] * (E(-190, -180)[1] - a[1]) < 0 else Muro(M, b, a)
        W.bloque('metal-blanco', 0, W.L, 13.2, 14.38, 1.2); W.bloque('metal-perfil', 0, W.L, 5.0, 5.5, .3); W.rect('metal-perfil', 0, W.L, 9.3, 9.6, .06)
        n = round(W.L / (6 if cerca else 20))
        for i in range(n + 1): s = .15 + (W.L - .3) * i / n; W.rect('metal-perfil', s - .12, s + .12, 5.5, 13.2, .07)

    # Viaducto público de salidas, con baranda amarilla y rampas en los extremos
    C = camino(paso=14 if cerca else 30); f = 95.0
    V = [((58 + f), 27., 0., 1., 0.)] + [(58 + f * .45, 27., 0., 1., 6.3)] + [(*p, 6.3) for p in C] + [(UC - RC, -93 - f * .5, -1., 0., 6.3), (UC - RC, -93 - f, -1., 0., 0.)]
    A, B = -9.5, -21.0
    for a, b in zip(V, V[1:]):
        za, zb = a[4], b[4]; c = lambda m, d0, h0, d1, h1: M.cara(m, [q(b, d0, zb + h0), q(b, d1, zb + h1), q(a, d1, za + h1), q(a, d0, za + h0)])
        c('concreto-via', A, .05, B, .05); c('concreto', B, -1.1, A, -1.1); c('concreto', A, -1.1, A, .9); c('concreto', B, .9, B, -1.1)
        c('concreto', A - .3, .9, A - .3, .05); c('concreto', B + .3, .05, B + .3, .9); c('concreto', A, .9, A - .3, .9); c('concreto', B + .3, .9, B, .9)
        if cerca: c('pintura-amarilla', B - .04, 1.2, B - .04, .3)
    for i, p in enumerate(C):
        if i % 2 == 0 or not cerca: revolucion(M, 'concreto', *E(p[0] + p[2] * -15, p[1] + p[3] * -15), [(.85, -3), (.85, 5.25)], 10 if cerca else 5)
    return M
