"""Palacio de San Carlos, calle 10. Planta: Catastro. Fachada de once ejes contada en fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion
from palacio_san_francisco import pared
from casa_moneda import techo, reticula, liston, cobijas

PROCEDENCIA = ('MEDIDO: planta, patio, cuerpo de cuatro pisos y frente de 36,9 m sobre la calle 10, Catastro Bogotá (606866, 606867). '
               'DEDUCIDO: once ejes (cinco, portada, cinco) y tres filas de ventanas, contados en "El palacio de San Carlos.jpg"; alturas (sardinel de piedra 5,2 m, cornisa 10,4 m, alero 13,1 m) por ajuste de cámara de "PalacioSanCarlos3.JPG" con los ejes a 3,2 m. '
               'SUPUESTO: alturas y cubiertas de los cuerpos de atrás, muros del patio y costados, que no se ven desde la calle; el lugar exacto de cada sillar de otro color.')
HUELLAS = [606866, 606867]
FOTOS = ['File:El palacio de San Carlos.jpg', 'File:PalacioSanCarlos3.JPG']
ORIGEN = (-74.07464, 4.59639)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15.6, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((222, 192, 142), .9, 0), 'piedra-clara': ((232, 209, 168), .9, 0), 'piedra-ocre': ((210, 172, 114), .9, 0), 'cal': ((238, 234, 224), .95, 0), 'teja': ((164, 92, 64), .95, 0),
           'vidrio': ((52, 58, 62), .25, 0), 'madera': ((30, 48, 44), .7, 0), 'amarillo': ((246, 206, 50), .7, 0), 'azul': ((44, 78, 160), .7, 0), 'rojo': ((204, 44, 44), .7, 0)}
m = Marco(0, 0, -31)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(14.5, 21.8, 1.7), c3(.6, 8, 7.0), 27), (c3(-32, 52, 40), c3(0, -6, 5), 34), (c3(8.6, 16.5, 1.7), c3(2.6, 8, 5.4), 26)]
SOL = 170


def hacer(cerca=True):
    M = Malla('san-carlos'); S = 12 if cerca else 5; N = lambda a, b: Muro(M, m(*a), m(*b), S)
    F = N((21.8, 8.1), (-15.1, 7.6)); L, C, P = F.L, F.L / 2, 3.2; T = 13.1
    ejes = [C + i * P for i in range(-5, 6) if i]
    # Tres franjas de muro con vanos hundidos
    B1 = [(s, .6, 2.1, 4.05, 0) for s in ejes] + [(C, .92, .1, 4.05, 0)]; B2 = [(s, .56, 5.32, 8.15, 0) for s in ejes] + [(C, .56, 6.55, 8.35, 0)]; B3 = [(C + i * P, .46, 11.2, 12.15, 0) for i in range(-5, 6)]
    for z0, z1, b, p in ((-3, 5.0, B1, .45), (5.0, 10.3, B2, .32), (10.3, T, B3, .3)): pared(F, 'piedra', 0, L, z0, z1, b, p, 'vidrio')
    g, q = F.g, F.bloque
    for s, r, a, b, _ in B1[:-1]:
        cerca and reticula(F, 'madera', s, r, a, b, 4, 5, -.45); q('piedra', s - r - .12, s + r + .12, a - .16, a, .12)
    for s, r, a, b, _ in B2[:-1]:
        if cerca: reticula(F, 'madera', s, r, a, b, 4, 6, -.32)
        for x in (-1, 1): q('piedra-clara', *sorted((s + x * r, s + x * (r + .22))), a - .12, b + .22, .1)
        q('piedra-clara', s - r, s + r, b, b + .22, .1); q('piedra-clara', s - r - .3, s + r + .3, b + .22, b + .34, .18)
        q('teja', s - .6, s + .6, 5.32, 5.6, .36, .1)
        if cerca:                                          # barandilla baja y geranios
            liston(F, 'madera', s - r, s + r, 6.14, 6.19, -.02, -.06)
            for i in range(9): x = s - r + (i + .5) * r / 4.5; F.rect('madera', x - .012, x + .012, 5.6, 6.14, -.03)
            for i in range(5): x, y = F.l.p(s - .46 + i * .23, .23); z = 5.6 + .05 * (i % 2); revolucion(M, 'rojo', x, y, [(.13, z), (.1, z + .16), (0, z + .2)], 5)
    for s, r, a, b, _ in B3:
        if cerca: reticula(F, 'madera', s, r, a, b, 4, 3, -.3)
        for x in (-1, 1): q('piedra-clara', *sorted((s + x * r, s + x * (r + .2))), a - .2, b + .2, .08)
        for z in (a - .2, b): q('piedra-clara', s - r, s + r, z, z + .2, .08)
    # Sardinel, cornisas y zócalo
    for a, b in ((0, C - 1.95), (C + 1.95, L)): q('piedra', a, b, 5.0, 5.12, .1); q('piedra', a, b, 5.12, 5.3, .2); q('piedra-ocre', a, b, -3, .55, .06)
    for z0, z1, d in ((10.2, 10.36, .12), (10.36, 10.5, .24), (10.5, 10.68, .4), (T - .42, T - .28, .12), (T - .28, T - .08, .3)): q('piedra', 0, L, z0, z1, d)
    M.cara('piedra-ocre', [g(0, .4, 10.69), g(L, .4, 10.69), g(L, .02, 10.78), g(0, .02, 10.78)])
    if cerca:                                              # sillares de tonos distintos, como en la foto
        k = 7; V = [(s, r + .3, a - .3, b + .4) for b_ in (B1, B2, B3) for s, r, a, b, _ in b_] + [(C, 2.3, 0, 9.6)]
        for i in range(330):
            k = (k * 1103515245 + 12345) % 2 ** 31; x = (k >> 8) % 1000 / 1000 * (L - 2) + .2; k = (k * 1103515245 + 12345) % 2 ** 31; f = (k >> 8) % 28; w = .7 + (k >> 16) % 10 / 12
            z = .62 + f * .44; h = z + .42
            if any(s - r < x + w and x < s + r and a < h and z < b for s, r, a, b in V) or any(z < e and h > a for a, e in ((4.95, 5.35), (10.15, 10.8), (T - .45, T))): continue
            F.rect('piedra-ocre' if (k >> 12) % 5 < 2 else 'piedra-clara', x, x + w, z, h, .015); V.append((x + w / 2, w / 2, z, h))
    # Portada: columnas adosadas, entablamento con escudo, pináculos y ventana con frontis
    cerca and reticula(F, 'madera', C, .56, 6.55, 8.35, 4, 5, -.32); F.rect('madera', C - .92, C + .92, .1, 4.05, -.38)
    if cerca:
        for i in range(-3, 4): liston(F, 'vidrio', C + i * .26 - .02, C + i * .26 + .02, .5, 3.9, -.33, -.38)
        for z in (.5, 1.5, 2.6, 3.4): F.rect('vidrio', C - .85, C + .85, z, z + .06, -.32)
    q('piedra', C - 1.35, C + 1.35, -2, .1, .6)
    for x in (-1, 1):
        q('piedra', *sorted((C + x * .92, C + x * 1.22)), .1, 4.05, .16); a = C + x * 1.72
        q('piedra', *sorted((C + x * 1.22, C + x * 2.1)), -2, 5.0, .1)
        q('piedra', a - .36, a + .36, -2, 1.35, .62); q('piedra-clara', a - .44, a + .44, 1.35, 1.5, .7); q('piedra-ocre', a - .42, a + .42, -2, .35, .68)
        u, v = F.l.p(a, .34); n = 10 if cerca else 5
        revolucion(M, 'piedra-clara', u, v, [(.31, 1.5), (.31, 1.62), (.24, 1.72), (.2, 4.25), (.25, 4.3), (.21, 4.36), (.3, 4.72)], n); q('piedra-clara', a - .32, a + .32, 4.72, 4.88, .66)
        q('piedra', a - .34, a + .34, 5.05, 6.2, .62)
        q('piedra', a - .3, a + .3, 6.55, 6.95, .6, .08)      # pináculo escalonado con bola
        for i, (w, z0, z1) in enumerate(((.38, 6.95, 7.03), (.24, 7.03, 7.4), (.3, 7.4, 7.47), (.14, 7.47, 7.85))): q('piedra-clara', a - w, a + w, z0, z1, .34 + w * .8, .34 - w * .8)
        revolucion(M, 'piedra-clara', u, v, [(.03, 7.85), (.15, 7.97), (.15, 8.08), (0, 8.2)], 8 if cerca else 4)
        q('piedra', *sorted((C + x * .56, C + x * .8)), 6.55, 8.35, .14); q('piedra-clara', *sorted((C + x * .86, C + x * 1.16)), 6.55, 8.75, .3); q('piedra', *sorted((C + x * .8, C + x * 1.22)), 8.6, 8.78, .38); q('piedra', *sorted((C + x * .8, C + x * 1.22)), 6.5, 6.75, .36)
    q('piedra', C - 1.22, C + 1.22, 4.05, 4.4, .16); q('piedra-clara', C - 1.3, C + 1.3, 4.4, 4.52, .26); cerca and q('piedra-clara', C - .16, C + .16, 4.12, 4.32, .2)
    q('piedra', C - 2.12, C + 2.12, 4.88, 5.05, .7); q('piedra', C - 1.95, C + 1.95, 5.05, 6.2, .42)
    for i, w in enumerate((.1, .22, .36)): q('piedra-clara' if i == 1 else 'piedra', C - 2.06 - w, C + 2.06 + w, 6.2 + .115 * i, 6.315 + .115 * i, .62 + w)
    F.plano('piedra-clara', [(C - .34, 5.95), (C - .3, 5.45), (C, 5.18), (C + .3, 5.45), (C + .34, 5.95), (C, 6.05)], .52)
    if cerca: F.anillo('piedra', C, 5.62, .16, .07, .56, 0, 2 * math.pi)
    q('piedra', C - .8, C + .8, 8.35, 8.6, .16); q('piedra', C - 1.2, C + 1.2, 8.78, 9.15, .3)
    for i, w in enumerate((.08, .2, .34)): q('piedra-clara' if i == 1 else 'piedra', C - 1.2 - w, C + 1.2 + w, 9.15 + .1 * i, 9.25 + .1 * i, .3 + w)
    for x in (-1, 1) if cerca else ():                     # faroles
        a = C + x * 1.42; u, v = F.l.p(a - x * .12, .95); barra(M, 'madera', g(a, .1, 2.5), (u, v, 2.6), .03)
        revolucion(M, 'madera', u, v, [(.04, 2.55), (.13, 2.75), (.19, 3.15), (.24, 3.18), (.05, 3.42), (0, 3.55)], 6 if cerca else 4)
    # Asta y bandera
    b0, b1 = g(C + .25, .5, 9.5), g(C + .25, 1.0, 15.4); barra(M, 'piedra-clara', b0, b1, .045)
    for i, (k, za, zb) in enumerate((('amarillo', 15.2, 14.2), ('azul', 14.2, 13.7), ('rojo', 13.7, 13.2))):
        for a, b, x0, x1, y0, y1 in ((0, 1, .3, .75, .0, .22), (1, 2, .75, 1.2, .22, .02), (2, 3, 1.2, 1.6, .02, .18)):
            p = [g(C + x0, .95 + y0, zb - .55 * a), g(C + x1, .95 + y1, zb - .55 * b), g(C + x1, .95 + y1, za - .55 * b), g(C + x0, .95 + y0, za - .55 * a)]; M.cara(k, p); M.cara(k, p[::-1])
    # Cuerpos de atrás
    PL = [(-15.1, 7.6), (-15.2, -17.6), (-51.6, -17.5), (-51.5, -34.4), (-15.2, -33.8), (-15.2, -37.8), (1.2, -38.1), (1.3, -40.6), (20, -39.7), (19.6, -19.2), (22.6, -19.2), (21.8, 8.1)]
    for a, b in zip(PL, PL[1:]):
        w = N(a, b); w.rect('piedra' if a[1] > 5 and w.L < 26 and cerca is None else 'cal', 0, w.L, -3, T, 0); n = int(w.L // 4)
        if w.L > 9 and cerca: w.ventanas('vidrio', 2, n, 1.1, 1.7, 2.0, 4.2, d=.04)
    PT = [(-4.8, -11.8), (11.2, -11.8), (11.4, -24.6), (-4.7, -24.7)]
    for a, b in zip(PT, PT[1:] + PT[:1]):
        w = N(a, b); w.rect('cal', 0, w.L, -1, 14.4, 0); n = int(w.L // 3)
        for f in range(3 if cerca else 1): w.ventanas('vidrio', 1, n, 1.2, 2.0, 1.4 + 4.1 * f, 4, d=.04)
    M.cara('piedra', [c3(*p, .2) for p in PT[::-1]])
    p = .36; Z = T - .02
    techo(M, m, -15.1, 21.8, -2, 8.05, Z, p, .42, 1, 1); techo(M, m, 11.2, 22.5, -39.7, 3, Z - .5, p, .5, 1, 0); techo(M, m, 1.2, 20, -40.3, -24.7, Z - .5, p, .5, 1, 1)
    techo(M, m, -15.2, -4.8, -37.8, 3, Z - .5, p, .5, 1, 0); techo(M, m, -51.5, -8, -34.2, -17.6, Z - 1.4, p, .5, 1, 0)
    for a, b in (((-15.3, -11.9), (11.1, -11.8)), ((11.1, -11.8), (11.1, -2)), ((11.1, -2), (-15.3, -2.2)), ((-15.3, -2.2), (-15.3, -11.9))): w = N(a, b); w.rect('cal', 0, w.L, T - 2, 14.2, .04)
    techo(M, m, -15.3, 11.1, -11.9, -2, 14.2, p, .5, 1, 1)
    if cerca: cobijas(F, 'teja', Z, .42, .2, L - .2, p, .42, 1.0)
    return M
