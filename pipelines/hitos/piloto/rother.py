"""Museo de Arquitectura Leopoldo Rother (antigua Imprenta), Universidad Nacional. Planta: Catastro y ortoimagen. Alzados: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro as MuroP, barra, limpia, revolucion

PROCEDENCIA = ('MEDIDO: planta del edificio y del corredor cubierto, Catastro Bogotá (UAECD, CC BY 4.0); bordes de las dos cubiertas, de la marquesina y su color rojo en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: cubierta baja a 6,9 m y alta a 9,8 m, ritmo de pilares, vidrieras, ladrillo y calados por proporción en «Edificio de La imprenta», «Museo de Arquitectura-127-a» y «Gomez J fachada Museo Leopoldo Rother 2011», con el frente de Catastro como escala (error cercano a 0,5 m). '
               'SUPUESTO: costados sur y occidental y ala del sur, casi sin fotos: ladrillo y franjas de ventana sobrias.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 9.8, 'altura_tipo': 'deducida'}
HUELLAS = [639548, 639549]
FOTOS = ['File:Edificio de La imprenta, Museo de Arquitectura Leopoldo Rother. Universidad Nacional de Colombia..JPG', 'File:Museo de arquitectura Leopoldo Rother.jpg', 'File:Museo de Arquitectura-127-a.JPG', 'File:Gomez J fachada Museo Leopoldo Rother 2011.jpg']
ORIGEN = (-74.08317, 4.63396)
COLORES = {'cal-blanca': ((234, 234, 228), .85, 0), 'ladrillo': ((178, 94, 70), .95, 0), 'metal-cubierta-roja': ((136, 50, 52), .7, .1), 'metal-borde': ((98, 40, 44), .7, .1), 'vidrio': ((62, 76, 86), .15, .1),
           'metal-ventana': ((38, 40, 42), .6, .4), 'vidrio-bloque': ((142, 156, 154), .35, 0), 'concreto-piso': ((140, 120, 108), .95, 0)}
m = Marco(0, 0, -15.7)                                  # u a lo largo de la fachada (oriente), v hacia la fachada (norte)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-15.5, 38, 1.7), c3(-6.6, 14, 4.6), 25), (c3(40, 48, 34), c3(0, 2, 2), 34), (c3(35, 20, 1.8), c3(8, 1, 4.6), 26)]
SOL = 60
CUERPO = [(-18.9, 14.2), (-19.4, 13.6), (-18.0, 5.0), (-13.7, 4.7), (-13.7, -5.3), (3.2, -5.5), (4.3, -15.7), (16.0, -15.8), (16.0, -4.9), (9.6, -4.9), (9.6, 7.8), (6.6, 7.8), (6.6, 14.2)]
PERFIL = [(-16.8, 6.75), (-11, 6.75), (-7, 6.95), (-4, 7.5), (-1, 8.5), (2, 9.3), (5, 9.7), (8, 9.75), (10.0, 9.6)]


def zt(v):
    for (a, x), (b, y) in zip(PERFIL, PERFIL[1:]):
        if v <= b: return x + (y - x) * (max(v, a) - a) / (b - a)
    return PERFIL[-1][1]


def hacer(cerca=True):
    M = Malla('rother')

    class Muro(MuroP):
        def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
            if cerca or d > .4: super().bloque(mat, s0, s1, z0, z1, d, d0)
            else: self.rect(mat, s0, s1, z0, z1, d)
    muro = lambda a, b: Muro(M, m(*a), m(*b))

    def losa(p, e, mat='metal-cubierta-roja'):
        """Cubierta delgada: p = contorno antihorario (u, v, z) de la cara superior; e = espesor. Blanca por debajo."""
        M.cara(mat, [c3(*q) for q in p]); M.cara('cal-blanca', [c3(u, v, z - e) for u, v, z in p[::-1]])
        for (a, b, z), (c, d, w) in zip(p, p[1:] + p[:1]): M.cara('metal-borde', [c3(a, b, z - e), c3(c, d, w - e), c3(c, d, w), c3(a, b, z)])

    def vidriera(W, a, b, z0, z1, d=.04, nh=8, nv=2):
        W.rect('vidrio', a, b, z0, z1, d)
        if cerca:
            for i in range(1, nh): z = z0 + (z1 - z0) * i / nh; W.rect('metal-ventana', a, b, z - .02, z + .02, d + .03)
            for i in range(1, nv): s = a + (b - a) * i / nv; W.rect('metal-ventana', s - .02, s + .02, z0, z1, d + .03)

    # Muros de ladrillo; por encima van calados y vidrio
    ZL = 5.0
    P = [m(*p) for p in CUERPO]; n = len(P)
    for i in range(n): a, b = P[i], P[(i + 1) % n]; M.cara('ladrillo', [(*a, -3), (*b, -3), (*b, ZL), (*a, ZL)])
    alto = [(9.6, -4.9), (9.6, 7.8), (-13.7, 7.8), (-13.7, -5.3)]; ala = [(4.3, -15.7), (16.0, -15.8), (16.0, -4.9), (3.2, -5.5)]
    baja = [(-19.4, 13.6), (-18.0, 5.0), (-13.7, 4.7), (-13.7, 7.8), (6.6, 7.8), (6.6, 14.2), (-18.9, 14.2)]
    for Q, f in ((alto, lambda v: zt(v) - .2), (ala, lambda v: 7.0 if v > -6 else 6.5), (baja, lambda v: 6.7 + (14.2 - v) * .055 - .22)):
        for a, b in zip(Q, Q[1:] + Q[:1]):
            N = [a]                                       # el borde sigue la curva de la cubierta
            for v, _ in (PERFIL if a[1] < b[1] else PERFIL[::-1]) if Q is alto and abs(a[1] - b[1]) > 1 else ():
                if min(a[1], b[1]) + .1 < v < max(a[1], b[1]) - .1: t = (v - a[1]) / (b[1] - a[1]); N.append((a[0] + (b[0] - a[0]) * t, v))
            N.append(b)
            M.cara('ladrillo' if (Q is baja and a[0] < -13) else 'vidrio-bloque', [c3(*a, ZL), c3(*b, ZL)] + [c3(*q, f(q[1])) for q in N[::-1]])

    # Cubierta alta curva
    borde = lambda v: (4.6, 18.5) if v < -3.2 else (-13.6, 12.3)
    V = sorted({v for v, _ in PERFIL} | {-6.2, -3.0}); e = .2
    for a, b in zip(V, V[1:]):
        for u0, u1 in ([(4.4, 18.5)] if b <= -6.2 else [(-13.8, 18.5)] if b <= -3.0 else [(-13.8, 12.3)]):
            M.cara('metal-cubierta-roja', [c3(u0, a, zt(a)), c3(u1, a, zt(a)), c3(u1, b, zt(b)), c3(u0, b, zt(b))]); M.cara('cal-blanca', [c3(u0, b, zt(b) - e), c3(u1, b, zt(b) - e), c3(u1, a, zt(a) - e), c3(u0, a, zt(a) - e)])
            M.cara('metal-borde', [c3(u1, a, zt(a) - e), c3(u1, b, zt(b) - e), c3(u1, b, zt(b)), c3(u1, a, zt(a))]); M.cara('metal-borde', [c3(u0, b, zt(b) - e), c3(u0, a, zt(a) - e), c3(u0, a, zt(a)), c3(u0, b, zt(b))])
    for u0, u1, v, s in ((-13.8, 12.3, 10.0, 1), (4.4, 18.5, -16.8, -1), (-13.8, 4.4, -6.2, -1), (12.3, 18.5, -3.0, 1)):
        q = [c3(u0, v, zt(v) - e), c3(u0, v, zt(v)), c3(u1, v, zt(v)), c3(u1, v, zt(v) - e)]; M.cara('metal-borde', q if s > 0 else q[::-1])
    losa([(-19.9, 5.6, 7.1), (-19.3, 4.0, 7.2), (-13.9, 4.0, 7.2), (-13.9, 7.7, 7.05), (6.7, 7.7, 7.05), (8.8, 9.6, 6.9), (8.8, 15.2, 6.62), (8.3, 15.7, 6.6), (-19.6, 15.7, 6.6), (-20.2, 15.1, 6.62)], .16)

    # Fachada norte: ocho tramos de pilares blancos, doble altura en los tres del occidente y la entrada en el cuarto
    W = muro((6.6, 14.2), (-18.9, 14.2)); s = lambda u: 6.6 - u; paso = 3.1; Z = 6.42
    W.rect('vidrio', .15, s(-18.2), .5, Z, .02); W.rect('ladrillo', .15, s(-18.2), -3, .5, .06)
    for k in range(9):
        c = s(6.6 - paso * k) + (.2 if k == 0 else 0); W.bloque('cal-blanca', c - .22, c + .22, -.5, Z, .55)
        if k == 8: break
        a, b = c + .22, c + paso - .22 - (.2 if k == 0 else 0); w = .48; pisos = ((.5, 3.0), (3.65, Z)) if k < 4 else ((.5, Z),)
        if k < 4: W.bloque('cal-blanca', a, b, 3.05, 3.6, .3)
        for q in (a + w, b - w): W.bloque('cal-blanca', q - .07, q + .07, .1, Z, .36)
        for z0, z1 in pisos:
            if k == 4: vidriera(W, a + w, b - w, 3.6, Z, .05, 5, 2); W.rect('metal-ventana', a, b, .1, 3.3, .09); cerca and [W.rect('vidrio', a + .1 + i * (b - a - .1) / 4, a + i * (b - a - .1) / 4 + (b - a) / 4 - .05, .3, 3.1, .12) for i in range(4)]; continue
            vidriera(W, a + w + .07, b - w - .07, z0, z1, .05, 4 if k < 4 else 9, 2)
            if cerca:                                     # persianas angostas a cada lado
                for x0, x1 in ((a, a + w - .07), (b - w + .07, b)):
                    j = 5 if k < 4 else 12
                    for i in range(1, j): z = z0 + (z1 - z0) * i / j; W.rect('metal-ventana', x0, x1, z - .035, z + .035, .05)
    revolucion(M, 'ladrillo', *m(-18.6, 13.75), [(.72, -3), (.72, 6.5)], 10 if cerca else 6, math.radians(-15.7))
    # Lucernario entre las dos cubiertas
    W = muro((9.6, 7.8), (-13.7, 7.8)); W.rect('cal-blanca', 0, W.L, 6.95, 9.5, .03)
    for i in range(8):
        a = W.L * i / 8; b = a + W.L / 8; vidriera(W, a + .65, b - .65, 7.75, 9.1, .07, 1, 1); W.bloque('cal-blanca', a - .1 if i else a, a + .12, 7.2, 9.5, .25)
        for x0, x1 in ((a + .18, a + .55), (b - .55, b - .1)): W.rect('vidrio', x0, x1, 7.75, 9.1, .07)

    # Costado oriental: calados de vidrio entre postes blancos
    W = muro((9.6, -4.9), (9.6, 7.8))
    for i in range(6):
        c = W.L * i / 5; c = min(max(c, .12), W.L - .12); v = -4.9 + c; W.bloque('cal-blanca', c - .13, c + .13, ZL, zt(v) - .22, .2)
        if i < 5: W.bloque('cal-blanca', c, c + W.L / 5, ZL - .05, ZL + .12, .22)
    for z in (6.2, 7.4, 8.5): W.bloque('cal-blanca', 0 if z < 7 else 2.6 if z < 8 else 5.4, W.L, z, z + .13, .28)
    W.rect('vidrio', 3.6, 4.6, 2.6, 4.7, .03); W.rect('vidrio', 5.0, 5.5, .6, 1.2, .03); W.rect('vidrio', 7.2, 7.7, .6, 1.2, .03)
    W = muro((9.6, 7.8), (6.6, 7.8)); W.rect('vidrio-bloque', .1, 2.9, 1.9, 4.6, .03); vidriera(W, .35, 2.1, 2.9, 4.55, .06, 3, 2); W.rect('vidrio', .1, 2.0, .3, 1.3, .03)
    W = muro((6.6, 7.8), (6.6, 14.2)); W.bloque('cal-blanca', 0, W.L - .4, ZL - .05, ZL + .1, .2)
    for c in (2.0, 4.1): W.bloque('cal-blanca', c - .1, c + .1, ZL, 6.7, .18)
    W.rect('ladrillo', 5.3, W.L, ZL, 6.4, .05)
    for c in (1.0, 2.6, 4.7): W.rect('vidrio', c - .45, c + .45, 1.7, 2.3, .03)
    W = muro((16.0, -4.9), (9.6, -4.9)); W.rect('vidrio-bloque', 0, W.L, 3.5, ZL, .03)
    for i in range(3): c = .15 + (W.L - .3) * i / 2; W.bloque('cal-blanca', c - .15, c + .15, 3.45, 6.7, .2)
    for z in (3.4, 4.3, 5.2, 6.1): W.bloque('cal-blanca', 0, W.L, z, z + .13, .28)
    for c in (1.6, 4.4): W.rect('vidrio-bloque', c - .5, c + .5, .2, 1.6, .03)
    # Costados sur y occidental, sobrios
    for a, b, j in (((-13.7, -5.3), (3.2, -5.5), 6), ((4.3, -15.7), (16.0, -15.8), 4), ((16.0, -15.8), (16.0, -4.9), 4), ((3.2, -5.5), (4.3, -15.7), 3), ((-13.7, 4.7), (-13.7, -5.3), 3)):
        W = muro(a, b); W.bloque('cal-blanca', 0, W.L, ZL - .05, ZL + .1, .15)
        for i in range(j): c = W.L * (i + .5) / j; vidriera(W, c - .9, c + .9, 2.0, 3.8, .03, 3, 2); W.bloque('cal-blanca', c - W.L / j / 2 + .02, c - W.L / j / 2 + .22, ZL, 6.5, .15)

    # Marquesina de la entrada y corredor cubierto
    losa([(-11.0, 14.1, 4.0), (-5.5, 14.1, 4.0), (-5.5, 19.0, 4.55), (-11.0, 18.6, 4.55)], .2)
    col = lambda u, v, z, r=.14: revolucion(M, 'cal-blanca', *m(u, v), [(r, -.5), (r, z)], 10 if cerca else 5)
    for u, v in ((-10.2, 17.6), (-6.3, 17.6), (-6.3, 15.6)): col(u, v, 4.3)
    losa([(-5.7, 14.1, 3.0), (7.1, 14.1, 3.0), (7.1, 31.0, 3.0), (2.7, 31.0, 3.0), (2.7, 18.2, 3.0), (-5.7, 18.2, 3.0)], .2)
    for u in (-4.6, -1.6, 1.4): col(u, 17.7, 2.85, .13)
    for i in range(5):
        for u in (3.2, 6.6): col(u, 19.4 + 2.75 * i, 2.85, .17)
    col(6.6, 16.6, 2.85, .17)
    M.prisma('concreto-piso', m.rect(-11.4, -5.7, 14.2, 19.2), -3, .16); M.prisma('concreto-piso', [m(*p) for p in ((-5.7, 14.2), (7.1, 14.2), (7.1, 31), (2.7, 31), (2.7, 18.2), (-5.7, 18.2))], -3, .12)
    return M
