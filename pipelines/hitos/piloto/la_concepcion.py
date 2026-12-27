"""Iglesia de La Concepción, calle 10 con carrera 9. Planta: Catastro. Costado de la calle 10: ficha del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco, barra
from palacio_san_francisco import pared
from casa_moneda import techo, reticula, reja, cobijas, liston

PROCEDENCIA = ('MEDIDO: planta y frente de 41,7 m sobre la calle 10, Catastro Bogotá (601360). '
               'DEDUCIDO: vanos, portadas, zócalo y alturas (alero 9,3 m, cuerpo oriental 9,9 m) por proporción con el frente en la fotografía rectificada de la ficha 003106001026 del IDPC (2016-2017); arco ciego de la carrera 9, cornisas y escalón de la cubierta por "Iglesia de la Concepción (Bogotá) 02.JPG". '
               'SUPUESTO: pendiente de la cubierta y muro norte, contra las casas vecinas.')
HUELLAS = [601360]
FOTOS = ['File:Iglesia de la Concepción (Bogotá) 02.JPG', 'File:Iglesia de la Concepcion.JPG']
ORIGEN = (-74.07803, 4.59847)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 12.2, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((238, 229, 202), .95, 0), 'cal-roja': ((124, 42, 38), .9, 0), 'cal-cornisa': ((222, 212, 184), .95, 0), 'teja': ((142, 86, 62), .95, 0), 'piedra': ((186, 160, 118), .95, 0),
           'piedra-gris': ((168, 146, 112), .95, 0), 'madera': ((74, 44, 32), .75, 0), 'madera-roja': ((112, 30, 32), .7, 0), 'vidrio': ((50, 58, 72), .25, 0), 'hierro': ((36, 36, 40), .5, .4)}
m = Marco(13.6, 28.3, -33.95)
c3 = lambda u, v, z: (*m(u, v), z)
L, A, X = 41.7, 12.5, 26.8
CAMARAS = [(c3(48.5, -13.5, 2.1), c3(35.5, 2.2, 5.9), 22), (c3(56, -40, 34), c3(20, 6, 3), 34), (c3(16.5, -10.5, 1.4), c3(10.6, 0, 4.1), 26)]
SOL = 5


def hacer(cerca=True):
    M = Malla('la-concepcion'); S = 14 if cerca else 7
    F = Muro(M, m(0, 0), m(L, 0), S); b, r = F.bloque, F.rect
    Z1, Z2 = 9.15, 9.75
    # Zócalo rojo y muro blanco, con vanos hundidos
    P1, P2 = (10.5, 1.47, 0, 2.86, 1), (24.2, 1.27, .45, 3.2, .95)
    pared(F, 'cal-roja', 0, X, -3, 2.95, [(P1[0], P1[1], 0, 2.86, 0), (P2[0], P2[1], .45, 2.95, 0)], .6, 'madera-roja'); r('cal-roja', X, L, -3, 3.3, 0)
    V = [(2.9, .5, 5.1, 6.3, 0), (10.38, 1.28, 6.2, 7.8, .24), (17.35, .85, 6.05, 7.8, .3), (24.2, 1.06, 6.4, 7.95, .24)]
    pared(F, 'cal', 0, X, 5.0, Z1, V, .45, 'cal'); pared(F, 'cal', 0, X, 2.95, 5.0, [(P1[0], P1[1], 2.95, 2.96, .98), (P2[0], P2[1], 2.96, 3.2, .95)], .6, 'madera-roja')
    pared(F, 'cal', X, L, 3.3, Z2, [(34.4, .8, 6.3, 8.55, .4)], .5, 'cal')
    for s, w, z0, z1 in ((2.9, .5, 5.1, 6.3), (10.38, .56, 6.45, 7.5), (17.35, .62, 6.15, 7.6), (24.2, .57, 6.62, 7.8), (34.4, .6, 6.35, 8.4)):
        d = -.42 if s < X else -.47; r('vidrio', s - w, s + w, z0, z1, d); cerca and reticula(F, 'madera', s, w, z0, z1, 4, 5 if s > X else 4, d + .02)
        if s > 5: q = 1.35 if s < 12 else .92 if s < 20 else 1.13 if s < 30 else .86; z = z0 - .27 if s < 30 and s != 17.35 else z0 - .1; b('cal-cornisa', s - q, s + q, z - .1, z, .1)
    # Portada principal de piedra
    c, R = P1[0], 1.47
    pared(F, 'piedra', c - 2.25, c + 2.25, -1, 5.25, [P1], .14, 'madera-roja', .14)
    for y in (-2.25, 2.25): p = [F.g(c + y, 0, -1), F.g(c + y, .14, -1), F.g(c + y, .14, 5.25), F.g(c + y, 0, 5.25)]; M.cara('piedra', p if y < 0 else p[::-1])
    return portadas(M, F, S, cerca, P1, P2, Z1, Z2)


def portadas(M, F, S, cerca, P1, P2, Z1, Z2):
    b, r = F.bloque, F.rect
    c, R = P1[0], 1.47
    for i, (z0, z1, d) in enumerate(((5.25, 5.38, .24), (5.38, 5.5, .36), (5.5, 5.66, .5))): b('piedra-gris', c - 2.2 - d * .6, c + 2.2 + d * .6, z0, z1, d)
    for y in (-1, 1): b('piedra-gris', *sorted((c + y * R, c + y * 2.32)), 2.66, 2.88, .22); b('piedra-gris', *sorted((c + y * (R + .02), c + y * 2.3)), -1, .5, .2)
    if cerca:
        for i in range(9):                                   # dovelas
            t0, t1 = math.pi * (i + .04) / 9, math.pi * (i + .96) / 9; F.plano('piedra-gris' if i % 3 == 1 else 'piedra', [(c + q * math.cos(t), 2.88 + q * math.sin(t)) for q, t in ((R + .02, t0), (R + .66, t0), (R + .66, t1), (R + .02, t1))], .175)
        for y in (-1, 1):
            for j in range(4): z = .6 + j * .52; F.rect('piedra-gris' if (j + (y > 0)) % 2 else 'piedra', *sorted((c + y * (R + .08), c + y * 2.2)), z, z + .46, .16)
    # Puertas de tablero
    for s, w, z, t in ((c, R, 0, 2.5), (P2[0], P2[1], .45, 2.9)):
        dd = -.57 if s > 20 else .03
        if cerca:
            for x in (-.98, -.5, -.02, .46, .94): r('madera', s + x * w, s + (x + .04) * w, z, t, dd)
            for k in range(5): y = z + .1 + k * (t - z - .2) / 4; r('madera', s - w, s + w, y, y + .07, dd + .01)
        r('hierro', s - .5, s + .5, z, z + 1.95, dd + .02)
    # Portada segunda: jambas de piedra, dintel de cal y cornisa delgada
    c, R = P2[0], P2[1]
    for y in (-1, 1): b('piedra', *sorted((c + y * R, c + y * 2.2)), -1, 2.75, .12); b('piedra-gris', *sorted((c + y * R, c + y * 2.25)), 2.75, 2.93, .2); b('cal', *sorted((c + y * (R + .06), c + y * 2.2)), 2.93, 5.0, .1)
    F.anillo('cal', c, 3.2, R, .3, .12, k=.95)
    for z0, z1, d in ((5.0, 5.12, .2), (5.12, 5.32, .38)): b('piedra-gris', c - 2.15 - d * .6, c + 2.15 + d * .6, z0, z1, d)
    # Rejas de los atrios
    for s, w, z in ((P1[0], 2.4, 0), (P2[0], 1.75, .45)):
        for y in (-1, 1):
            a = F.g(s + y * w, .16, 0); n = 8 if cerca else 0
            for i in range(n): barra(M, 'hierro', F.g(s + y * w, .2 + i * .13, z - .6), F.g(s + y * w, .2 + i * .13, z + 2.7), .014, 3)
            for h in (.25, 2.45): barra(M, 'hierro', F.g(s + y * w, .16, z + h), F.g(s + y * w, 1.15, z + h), .02)
    # Costado de la carrera 9 con arco ciego, y muros de atrás
    E = Muro(M, m(L, 0), m(L - .6, A), S); E.rect('cal-roja', 0, E.L, -3, 3.3, 0); pared(E, 'cal', 0, E.L, 3.3, Z2, [(7.5, .82, 4.0, 6.3, .85)], .09, 'cal'); cerca and E.anillo('cal', 7.5, 6.3, 1.22, .05, .03, k=.95); cerca and [E.bloque('cal', *sorted((7.5 + y * 1.22, 7.5 + y * 1.27)), 4.0, 6.3, .03) for y in (-1, 1)]
    for a, c_, z in (((L - .6, A), (X, A), Z2), ((X, A), (0, A - .6), Z1), ((0, A - .6), (0, 0), Z1), ((X, A), (X, 0), Z2)): w = Muro(M, m(*a), m(*c_), S); w.rect('cal', 0, w.L, -3 if a[0] != c_[0] or a[0] < 1 else 9, z, 0)
    # Cornisas: a trechos, con el nicho que rompe el alero
    for W, s0, s1, z in ((F, 0, X, Z1), (F, X, L + .3, Z2), (E, 0, E.L, Z2)):
        for z0, z1, d in ((-.45, -.3, .1), (-.3, -.14, .2), (-.14, .02, .32)): W.bloque('cal-cornisa', s0, s1, z + z0, z + z1, d)
    c = 17.35; b('cal-cornisa', c - .8, c + .8, 8.3, 8.42, .3); b('cal-cornisa', c - .85, c - .4, 8.42, 9.2, .36); b('cal-cornisa', c + .4, c + .85, 8.42, 9.2, .36); r('hierro', c - .4, c + .4, 8.42, 8.72, .04)
    p = .42
    techo(M, m, 0, X, 0, A - .1, Z1, p, .5, 0, 0); techo(M, m, X, L - .25, 0, A, Z2, p, .5, 0, 1)
    if cerca: cobijas(F, 'teja', Z1, .5, .1, X - .1, p, .42, 1.1); cobijas(F, 'teja', Z2, .5, X, L, p, .42, 1.1); cobijas(E, 'teja', Z2, .5, .2, E.L, p, .42, 1.1)
    return M
