"""Edificio principal de Ecopetrol, carrera 13 con calle 36. Planta: Catastro. Módulo, pisos y remate contados en las fotos."""
import math, os
from piezas import Malla, Muro, Marco, barra

PROCEDENCIA = ('MEDIDO: planta del bloque (39,8 por 16,3 m), de la torre de ascensores y de los anexos, Catastro Bogotá (563829 a 563834 y 563837), con 12 y 13 pisos declarados. '
               'DEDUCIDO: módulo de 1,8 m (21 vanos al sur, 8 al occidente), once pisos sobre pilotes, volumen vidriado del remate, torre estriada y altura de 42 m, por proporción con ese módulo en las fotos de Commons. '
               'SUPUESTO: fachada oriental, vestíbulo, anexos de un piso y tamaño de la antena.')
HUELLAS = [563829, 563830, 563831, 563832, 563833, 563834, 563835, 563836, 563837]
FOTOS = ['File:Av 13 calle 36 edificio Ecopetrol Bogotá.JPG', 'File:Edi 7 Bog oct 2019.jpg']
ORIGEN = (-74.06746, 4.62419)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 42.1, 'altura_tipo': 'deducida'}
COLORES = {'concreto': ((206, 200, 184), .95, 0), 'concreto-pilotes': ((160, 154, 138), .95, 0), 'concreto-estriado': ((186, 183, 174), .95, 0), 'ladrillo-ocre': ((142, 94, 58), .9, 0),
           'vidrio': ((92, 116, 114), .12, .2), 'vidrio-verde': ((64, 128, 118), .12, .2), 'vidrio-oscuro': ((40, 46, 48), .15, .2), 'metal': ((206, 208, 206), .45, .4), 'cubierta': ((128, 126, 120), .95, 0)}
m = Marco(-21.11, -9.51, -10.1)            # u por la fachada sur hacia el oriente, v hacia el norte
U, D, P = 39.8, 16.3, 1.8
Z0, Z1, H, T10, T11 = 4.3, 5.25, 3.4, 38.3, 41.7   # placa sobre pilotes, primer antepecho, piso, tope del piso 10 y del 11
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-34, -38, 1.7), cam(9, 2, 20), 36), (cam(-45, -45, 75), cam(16, 10, 18), 36), (cam(-14, 44, 1.7), cam(12, 14, 20), 34)]
SOL = 215


def hacer(cerca=True):
    M = Malla('ecopetrol'); g = lambda *q: m(*q)
    S, E, N, O = Muro(M, g(0, 0), g(U, 0)), Muro(M, g(U, 0), g(U, D)), Muro(M, g(U, D), g(0, D)), Muro(M, g(0, D), g(0, 0))

    def reja(W, s0, n, ult, ciego=()):     # retícula: nervios de piso a techo, antepecho ocre y ventana hundida
        s1 = s0 + n * P; pisos = [(Z1, 7.7)] + [(7.7 + H * k + 1.7, 7.7 + H * (k + 1)) for k in range(ult - 1)]
        for k, (a, b) in enumerate(pisos):
            if k: W.rect('ladrillo-ocre', s0, s1, a - 1.7, a, 0)
            tramos = [(s0, s1)]
            if k == 10 and ciego: tramos = [(s0 + p * P, s0 + q * P) for p, q in ciego[1]]; [W.rect('ladrillo-ocre', s0 + p * P, s0 + q * P, a, b, 0) for p, q in ciego[0]]
            for p, q in tramos:
                W.rect('vidrio', p, q, a, b, -.16)
                M.cara('metal', [W.g(p, 0, a), W.g(q, 0, a), W.g(q, -.16, a), W.g(p, -.16, a)])
                if cerca:
                    M.cara('concreto', [W.g(p, -.16, b), W.g(q, -.16, b), W.g(q, 0, b), W.g(p, 0, b)])
                    for h, e in ((a, .1), (b - .42, .06), (b - .08, .08)) + (((a + .62, .06),) if not k else ()): W.rect('metal', p, q, h, h + e, -.12)
                    for i in range(round((q - p) / P)):
                        for t in (.12, P - .2): W.rect('metal', p + i * P + t, p + i * P + t + .08, a, b, -.11)
        top = pisos[-1][1]
        for i in range(n + 1): W.bloque('concreto', s0 + i * P - .085, s0 + i * P + .085, Z1 - .35, top, .24, -.16)

    # Bloque: placa, esquinas ciegas y cuatro fachadas
    C = 2.1; e0 = U - C - 21 * P
    for W, L in ((S, U), (E, D), (N, U), (O, D)): W.rect('concreto', 0, L, Z0, Z1, .06)
    M.cara('concreto', [(*g(*q), Z0) for q in ((-.06, -.06), (-.06, D + .06), (U + .06, D + .06), (U + .06, -.06))])
    reja(S, C, 21, 11, ([(10, 14), (18, 21)], [(7, 10), (14, 18)])); S.rect('concreto', C + 21 * P, U, Z1, T11, 0)
    S.rect('concreto', 0, C - .1, Z1, T10 + .9, .1); reja(O, .4, 8, 10); O.rect('concreto', 0, .4, Z1, T10 + .9, .1); O.rect('concreto', .4 + 8 * P, D - .55, Z1, T10, -.1); O.rect('concreto', D - .55, D, Z1, T10 + .9, .1)
    N.rect('concreto', U - C + .1, U, Z1, T10 + .9, .1); n0 = U - C - 8 * P; reja(N, n0, 8, 10); reja(N, .2, 5, 11); N.rect('ladrillo-ocre', .2 + 5 * P, U - 29.1, Z1, T11, 0)
    N.rect('ladrillo-ocre', U - 16.4, n0 + .1, Z1, T10, 0); reja(E, 1.0, 8, 11); [E.rect('concreto', a, b, Z1, T11, .1) for a, b in ((0, .9), (D - .9, D))]
    O.bloque('concreto', D - .55, D + .1, Z1, T10 + .9, .1, -.3); O.bloque('concreto', -.1, .4, Z1, T10 + .9, .1, -.3); S.bloque('concreto', C - .4, C - .1, Z1, T10 + .9, .1, -.3); N.bloque('concreto', U - C + .1, U - C + .4, Z1, T10 + .9, .1, -.3)
    for W in (S, E, N, O): W.bloque('concreto', -.06, W.L + .06, Z0, Z1, .06, -.3)
    if cerca:                              # juntas de las placas de la esquina
        for k in range(1, 11):
            z = Z1 + 3.4 * k; S.rect('concreto-pilotes', 0, C - .1, z, z + .035, .115); N.rect('concreto-pilotes', U - C + .1, U, z, z + .035, .115)
        for W, s in ((S, 1.0), (N, U - 1.0)): W.rect('concreto-pilotes', s, s + .03, Z1, T10 + .9, .115)

    # Remate: terraza con marco abierto, salón vidriado de techo curvo y piso once
    M.cara('cubierta', [(*g(*q), T10 + .02) for q in ((0, 0), (C, 0), (C, D), (0, D))]); a, b, V = C - .1, 14.1, 1.35
    O.bloque('concreto', 0, D, T10, T10 + .9, .1, -.25); [M.prisma('concreto', [g(*q) for q in ((-.35, v), (a, v), (a, v + .5), (-.35, v + .5))], T11 - .35, T11 + .35, base=True) for v in (-.1, D - .4)]
    M.prisma('concreto', [g(*q) for q in ((-.35, .4), (.25, .4), (.25, D - .4), (-.35, D - .4))], T11 - .35, T11 + .35, base=True)
    for v in (.05, D - .45): M.prisma('concreto', [g(*q) for q in ((0, v), (.4, v), (.4, v + .4), (0, v + .4))], T10 + .9, T11 - .3)
    for i in range(1, 9): v = .4 + (i - .0) * P - .1; M.prisma('concreto', [g(*q) for q in ((0, v), (.12, v), (.12, v + .12), (0, v + .12))], T10 + .9, T11 - .3)
    n = 10 if cerca else 6; zb = T10 - .55; arc = [(a + (b - a) * i / n, T11 - .1 + 1.15 * math.sin(math.pi * (.12 + .76 * i / n)) - .42) for i in range(n + 1)]
    for W, f in ((S, lambda u: u), (N, lambda u: U - u)):
        q = arc if W is S else arc[::-1]; ld = lambda x, y: (min(f(x), f(y)), max(f(x), f(y)))
        W.plano('concreto', [(f(a), zb), (f(b), zb)][::1 if W is S else -1] + [(f(b), zb + .75), (f(a), zb + .75)][::1 if W is S else -1], V)
        for (u0, z0), (u1, z1) in zip(arc, arc[1:]):    # vidrio hundido, marco y techo
            k = [(f(u0), z0), (f(u1), z1)]; c = [(k[0][0], zb + .75), (k[1][0], zb + .75), (k[1][0], k[1][1] - .3), (k[0][0], k[0][1] - .3)]; d = [(k[0][0], k[0][1] - .3), (k[1][0], k[1][1] - .3), k[1], k[0]]
            W.plano('vidrio-verde', c if W is S else c[::-1], V - .3); W.plano('concreto', d if W is S else d[::-1], V)
        for i in range(7):
            u = a + .15 + (b - a - .3) * i / 6; z = min(z for x, z in arc) + .1 if i in (0, 6) else T11 + .15; W.bloque('metal' if 0 < i < 6 else 'concreto', f(u) - (.05 if 0 < i < 6 else .15), f(u) + (.05 if 0 < i < 6 else .15), zb + .75, z, V - .02, V - .3)
        W.bloque('metal', *ld(a + .1, b - .1), zb + 2.3, zb + 2.4, V - .1, V - .3)
    for (u0, z0), (u1, z1) in zip(arc, arc[1:]): M.cara('concreto', [(*g(u0, -V), z0), (*g(u1, -V), z1), (*g(u1, D + V), z1), (*g(u0, D + V), z0)])
    M.cara('concreto', [(*g(*q), zb) for q in ((a, -V), (a, 0), (b, 0), (b, -V))][::1]); M.cara('concreto', [(*g(*q), zb) for q in ((a, D), (a, D + V), (b, D + V), (b, D))])
    M.cara('concreto', [(*g(a, D + V), zb), (*g(a, -V), zb), (*g(a, -V), arc[0][1]), (*g(a, D + V), arc[0][1])]); M.cara('concreto', [(*g(b, -V), zb), (*g(b, D + V), zb), (*g(b, D + V), arc[-1][1]), (*g(b, -V), arc[-1][1])])
    M.prisma('concreto', [g(*q) for q in ((b + .03, -.3), (U + .3, -.3), (U + .3, D + .3), (b + .03, D + .3))], T11, T11 + .4, tapa='cubierta', base=True)

    # Torre de ascensores: concreto estriado, junta en cada piso, ranuras y muro ocre perforado
    c0, c1, v1, zt = 16.2, 29.1, 30.0, 44.8; w = Muro(M, g(c0, v1), g(c0, D)); n_ = Muro(M, g(c1, v1), g(c0, v1)); e = Muro(M, g(c1, D), g(c1, v1)); X = 9.2
    for W, s1 in ((w, X), (n_, n_.L), (e, e.L)):
        W.rect('concreto-estriado', 0, s1, -3 if W is not w else 0, zt, 0)
        for k in range(13): z = 5.0 + 3.32 * k; W.bloque('concreto-pilotes', -.12, s1 + (.12 if W is not w else 0), z, z + .28, .12) if z < zt else None
        if cerca:                          # estrías del encofrado
            for i in range(1, int(s1 / .42)): W.bloque('concreto-estriado', i * .42 - .05, i * .42 + .05, 5.28, zt - .1, .05)
        s = X - 1.9 if W is w else s1 / 2
        if W is not e: [W.rect('vidrio-oscuro', s, s + .3, 5.3 + 3.32 * k, 8.3 + 3.32 * k, .075) for k in range(12)]
    w.rect('ladrillo-ocre', X, w.L, -3, zt, -.5); M.cara('concreto-estriado', [(*w.l.p(X, -.5), 0), (*w.l.p(X, 0), 0), (*w.l.p(X, 0), zt), (*w.l.p(X, -.5), zt)][::-1])
    for k in range(11):
        z = 7.0 + H * k - 1.3; w.rect('vidrio', X + .12, X + 1.0, z, z + 2.0, -.45)
        if cerca:
            for h in (0, 1.0, 1.95): w.rect('metal', X + .12, X + 1.0, z + h, z + h + .06, -.42)
            for i in range(7):
                for j in range(6):
                    if (i * 3 + j * 5 + k) % 7 > 1: s = X + 1.3 + .4 * i + .18 * (j % 2); w.rect('concreto', s, s + .15, z - .5 + .44 * j, z - .3 + .44 * j, -.45)
    M.cara('cubierta', [(*g(*q), zt) for q in ((c0, D - 3), (c1, D - 3), (c1, v1), (c0, v1))]); r = Muro(M, g(c0, D - 3), g(c1, D - 3)); r.rect('concreto-estriado', 0, r.L, T11, zt, 0)
    for A, B in (((c0, D), (c0, D - 3)), ((c1, D - 3), (c1, D))): t = Muro(M, g(*A), g(*B)); t.rect('concreto-estriado', 0, 3, T11, zt, 0)

    # Pilotes, vestíbulo retirado y cuerpo bajo del sur
    for u, v, a_, b_ in ((2.3, .15, 1.3, 1.9), (2.3, 7.2, 1.3, 1.9), (2.3, 14.2, 1.3, 1.9), (9.6, .15, 1.1, 1.6), (9.6, 14.5, 1.1, 1.6), (9.6, 7.2, 1.1, 1.6), (16.6, 14.5, 1.1, 1.6), (33, 14.5, 1.1, 1.6)):
        M.prisma('concreto-pilotes', [g(*q) for q in ((u, v), (u + a_, v), (u + a_, v + b_), (u, v + b_))], -3, Z0)
    q = [(15.2, 3.2), (18.1, 3.2), (18.1, .3), (U - .4, .3), (U - .4, D - .4), (15.2, D - 2.6)]
    for A, B in zip(q, q[1:] + q[:1]):
        t = Muro(M, g(*A), g(*B)); op = A in ((15.2, 3.2), (15.2, D - 2.6)); t.rect('vidrio-oscuro' if op else 'concreto-pilotes', 0, t.L, -3, Z0, 0)
        if op:
            for i in range(int(t.L / 1.45) + 1): t.bloque('metal', i * 1.45, i * 1.45 + .08, 0, Z0, .06)
            t.bloque('metal', 0, t.L, 2.4, 2.5, .06)
    bajo = [(-3.9, -16.21), (3.46, -18.56), (11.72, -18.72), (12.16, -15.44), (-3.31, -12.69)]; M.prisma('concreto-pilotes', bajo, -3, 3.17); M.prisma('concreto', bajo, 3.2, 3.65)
    t = Muro(M, bajo[4], bajo[0]); t.rect('vidrio-oscuro', .5, 3.1, .0, 2.7, .05)
    for A, B in ((0, 1), (1, 2)):          # muro calado del jardín
        t = Muro(M, bajo[A], bajo[B]); c = int(t.L / (.55 if cerca else 1.6))
        for i in range(1, c):
            for j in range(3 if cerca else 1): s = t.L * i / c; h = .5 + .85 * j + .3 * (i % 2); t.rect('vidrio-oscuro', s, s + .14, h, h + .6, .035)
    for A, h in (([(8.0, 2.31), (20.98, -.03), (22.27, 7.18), (17.15, 8.11), (18.19, 14.26), (12.83, 15.13)], 3.9), ([(-.2, 17.3), (12.83, 15.13), (13.91, 22.03), (1.34, 24.28)], 3.9), ([(1.34, 24.28), (13.91, 22.03), (45.43, 16.39), (46.18, 20.79), (36.18, 22.42), (38.39, 35.12), (4.25, 40.62)], 4.2)):
        M.prisma('concreto-pilotes', A, -3, h, tapa='cubierta')
    t = Muro(M, (4.25, 40.62), (1.34, 24.28)); t.rect('vidrio', .8, t.L - 1.2, .9, 3.5, .05); [t.bloque('metal', .8 + 2 * i, .9 + 2 * i, .9, 3.5, .09) for i in range(8)]

    # Antena parabólica
    k = 16 if cerca else 9; o = (*g(25.5, 7), T11 + 3.3); dr = m.giro if hasattr(m, 'giro') else 0; el = math.radians(48); az = math.radians(200); eje = (math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))
    e1 = (-math.sin(az), math.cos(az), 0); e2 = (-math.sin(el) * math.cos(az), -math.sin(el) * math.sin(az), math.cos(el)); an = lambda r_, h, i: tuple(o[j] + eje[j] * h + r_ * (e1[j] * math.cos(2 * math.pi * i / k) + e2[j] * math.sin(2 * math.pi * i / k)) for j in range(3))
    for (r0, h0), (r1, h1) in (((.3, 0), (1.6, .3)), ((1.6, .3), (2.8, .95))):
        for i in range(k): q = [an(r0, h0, i), an(r1, h1, i), an(r1, h1, i + 1), an(r0, h0, i + 1)]; M.cara('metal', q); M.cara('metal', [tuple(p[j] - .04 * eje[j] for j in range(3)) for p in q[::-1]])
    for s in ((-1, -1), (1, -1), (0, 1.2)): x, y = g(25.5 + s[0], 7 + s[1]); barra(M, 'metal', (x, y, T11 + .4), o, .09)
    barra(M, 'metal', o, tuple(o[j] + eje[j] * 2 for j in range(3)), .05)
    return M
