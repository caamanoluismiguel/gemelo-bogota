"""Iglesia de La Tercera, carrera 7 con calle 16. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, cupula
from palacio_san_francisco import pared
from casa_moneda import techo, cobijas, liston, reticula
from bordadita import moteado

PROCEDENCIA = ('MEDIDO: planta de la nave y frente de 11,3 m, Catastro Bogotá (607522) y ficha IDPC 003109014001. '
               'DEDUCIDO: fachada (portada de arco, ventana, lápida), torre de 4,4 m y todas las alturas (muro 11,2 m, cúpula 20,7 m) por ajuste de cámara a "BOG Iglesia de la Tercera" e "IglesiaTercera" (Commons) con ese frente; la torre va al norte de la fachada, como en las fotos, y no delante de ella como dibuja Catastro la pieza 607525; saeteras de la torre en la foto de la ficha IDPC. '
               'SUPUESTO: costado de la calle 16 más allá de la primera ventana, cuerpos de atrás y cumbrera.')
HUELLAS = [607522, 607525]
FOTOS = ['BOG Iglesia de la Tercera.JPG', 'IglesiaTercera.jpg', 'Iglesia de la Orden Tercera..jpg']
ORIGEN = (-74.0727, 4.60262)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.5, 'altura_tipo': 'deducida'}
COLORES = {'sillar': ((156, 134, 100), .9, 0), 'sillar-ocre': ((158, 124, 82), .9, 0), 'sillar-gris': ((134, 122, 100), .92, 0), 'mamposteria': ((130, 108, 82), .95, 0), 'cal': ((242, 242, 240), .9, 0), 'cal-amarilla': ((206, 152, 62), .85, 0),
           'teja': ((168, 98, 68), .95, 0), 'madera': ((44, 32, 28), .7, 0), 'vidrio': ((46, 46, 52), .3, 0), 'hierro': ((28, 28, 30), .6, .4)}
m = Marco(0, 0, -31); X = Malla('x'); F0 = Muro(X, m(-21.35, -6.8), m(-21.3, 4.5)); L = F0.L; C, TW, DT = 6.33, 4.4, 4.7
c3 = lambda s, d, z: (*F0.l.p(s, d), z)
CAMARAS = [(c3(-3, 27, 1.7), c3(7.9, 0, 9.3), 31), (c3(34, 38, 36), c3(6, -16, 6), 40), (c3(1.2, 10.5, 1.6), c3(7.6, 0, 6.2), 30)]
SOL = 82


def torre(M, S, cerca):
    s0, s1, k = L, L + TW, 'cal'; P = [(s0, DT), (s1, DT), (s1, 0), (s0, 0)]; sc, dc = (s0 + s1) / 2, DT / 2
    for i in range(4):
        W = Muro(M, F0.l.p(*P[i]), F0.l.p(*P[(i + 1) % 4]), S); b = W.bloque; W.rect('mamposteria', 0, W.L, -3, 10.8, 0)
        if i == 3:                                           # cara sur: puerta y saeteras hacia el atrio
            for c, z0, zi, r in ((2.35, 0, 1.9, .42), (2.35, 5.4, 6.1, .3), (2.35, 7.9, 8.6, .3)): W.vano('madera', c, z0, zi, r, .03, .5); cerca and W.anillo('sillar-gris', c, zi, r + .02, .2, .07, k=.5)
        if cerca and i in (0, 3):
            for z in range(12): [b('sillar', a, e, z * .9, z * .9 + .82, .05) for a, e in ((0, .75 if z % 2 else .45), (W.L - (.45 if z % 2 else .75), W.L)) if not (i == 3 and a > 1)]
            moteado(W, ('sillar-gris', 'sillar', 'sillar-ocre'), .8, W.L - .8, .3, 10.6, [(1.5, 3.2, 0, 9.4)] if i == 3 else [], 45, 3 + i, .02, .36)
        for z, h, d in ((10.8, .35, .12), (11.15, .4, .3), (11.55, .2, .42)) if cerca else ((10.8, .95, .35),): b(k, 0, W.L + d, z, z + h, d)
    # Campanario blanco
    q = lambda h: [(sc - h, dc + h), (sc + h, dc + h), (sc + h, dc - h), (sc - h, dc - h)]; H = 1.95
    M.cara(k, [c3(*p, 11.74) for p in [(s0 - .4, DT + .4), (s0 - .4, -.4), (s1 + .4, -.4), (s1 + .4, DT + .4)]])
    M.prisma(k, [F0.l.p(*p) for p in q(2.08)], 11.7, 12.55); M.prisma(k, [F0.l.p(*p) for p in q(1.62)], 15.5, 16.0)
    for i in range(4):
        p = q(H - .25); W = Muro(M, F0.l.p(*p[i]), F0.l.p(*p[(i + 1) % 4]), S); b = W.bloque; c = W.L / 2
        pared(W, k, 0, W.L, 12.5, 15.8, [(c, .55, 12.95, 14.35, 1)], .45, 'madera'); 
        pared(W, k, c - 1.05, c + 1.05, 12.5, 15.5, [(c, .55, 12.95, 14.35, 1)], .3, '_', d=.22) if cerca else None
        for e in (-1, 1):
            y = lambda a, f: sorted((c + e * a, c + e * f)); cerca and [b(k, *y(.6, 1.02), 12.55, 14.2, .32), W.M.cara(k, [W.g(c + e * 1.05, 0, 12.5), W.g(c + e * 1.05, .22, 12.5), W.g(c + e * 1.05, .22, 15.5), W.g(c + e * 1.05, 0, 15.5)][::-e])]
            b(k, *y(.56, 1.08), 14.2, 14.42, .4)
            if cerca: W.vano(k, c + e * 1.28, 14.75, 15.0, .14, .02); b(k, *y(1.05, 1.4), 15.95, 16.15, .25); b(k, *y(1.05, 1.4), 16.5, 16.6, .2); [b(k, c + e * a - .04, c + e * a + .04, 16.15, 16.5, .16, .08) for a in (1.15, 1.32)]
        for d, z in ((.3, 15.45), (.42, 15.62), (.52, 15.78)) if cerca else ((.45, 15.5),): b(k, c - .95 - d * .4, c + .95 + d * .4, z, z + .17, d)
        # segundo cuerpo con arco y frontoncillo
        p = q(1.32); W = Muro(M, F0.l.p(*p[i]), F0.l.p(*p[(i + 1) % 4]), S); b = W.bloque; c = W.L / 2
        pared(W, k, 0, W.L, 15.8, 17.9, [(c, .3, 16.05, 17.1, 1)], .4, 'madera'); W.plano(k, [(c - .85, 17.9), (c + .85, 17.9), (c, 18.35)], .16)
        for x in (-1, 1): a, t, u, v = W.g(c + x * .95, .22, 17.85), W.g(c, .22, 18.38), W.g(c, -.5, 18.38), W.g(c + x * .95, -.5, 17.85); M.cara(k, [a, t, u, v][::x])
        b(k, 0, W.L + .14, 17.72, 17.9, .14)
        if cerca:
            for x in (-1, 1): b(k, *sorted((c + x * .36, c + x * .82)), 15.95, 17.15, .14); b(k, *sorted((c + x * .32, c + x * .88)), 17.15, 17.28, .2)
            barra(M, k, W.g(c, .1, 18.3), W.g(c, .1, 18.95), .05, 4); barra(M, k, W.g(c - .2, .1, 18.72), W.g(c + .2, .1, 18.72), .045, 4)
    for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1)):        # machones de las esquinas
        cs, cd = sc + x * 1.6, dc + y * 1.6; R = lambda h: [F0.l.p(cs - h, cd + h), F0.l.p(cs + h, cd + h), F0.l.p(cs + h, cd - h), F0.l.p(cs - h, cd - h)]
        M.prisma(k, R(.46), 12.5, 14.2); M.prisma(k, R(.38), 14.2, 17.05); cerca and M.prisma(k, R(.52), 14.2, 14.42, base=True); r = R(.42); t = (*F0.l.p(cs, cd), 17.6)
        for i in range(4):
            a, e = r[i], r[(i + 1) % 4]; md = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, 17.5); M.cara(k, [(*a, 17.0), (*e, 17.0), md]); M.cara(k, [(*e, 17.0), t, md]); M.cara(k, [(*a, 17.0), md, t])
            if cerca: W = Muro(M, R(.38)[i], R(.38)[(i + 1) % 4], 4); W.vano('cal', .38, 14.75, 16.5, .15, .035)
    u, v = F0.l.p(sc, dc); g = math.radians(-31) + math.pi / 8; n = 8 if not cerca else 16
    revolucion(M, k, u, v, [(1.55, 17.9), (1.55, 18.15), (1.42, 18.2)] + [(1.42 * math.cos(t) ** .9 if t < 1.5 else .12, 18.2 + 2.45 * math.sin(t)) for t in (math.pi / 2 * i / (7 if cerca else 3) for i in range(8 if cerca else 4))] + [(.12, 20.75), (.24, 20.8), (.24, 20.95), (0, 21.0)], n, g)
    barra(M, 'hierro', (u, v, 20.9), (u, v, 22.5), .03, 4); barra(M, 'hierro', c3(sc - .4, dc + .1, 21.5), c3(sc + .4, dc - .1, 21.2), .025, 3)
    if cerca: barra(M, 'hierro', c3(sc - .22, dc, 22.15), c3(sc + .22, dc, 22.15), .025, 3); M.cara('hierro', [c3(sc + .02, dc, 21.5), c3(sc + .16, dc, 21.55), c3(sc + .05, dc, 21.95)]); revolucion(M, 'madera', *F0.l.p(sc, dc + 1.62), [(.42, 13.2), (.36, 13.3), (.24, 13.8), (0, 14.0)], 10)


def hacer(cerca=True):
    M = Malla('la-tercera'); S = 10 if cerca else 4; F = Muro(M, F0.l.p(0, 0), F0.l.p(L, 0), S); b = F.bloque; Y = 'sillar'; G = 'sillar-gris'
    pared(F, Y, 0, L, -3, 6.6, [(C, 1.5, 0, 3.25, 1)], .7, 'madera'); pared(F, Y, 0, L, 6.6, 11.3, [(C, 1.0, 7.25, 9.95, .5)], .55, 'vidrio')
    # Portada
    b(Y, C - 2.35, C - 1.55, 0, 3.05, .12); b(Y, C + 1.55, C + 2.35, 0, 3.05, .12)
    for x in (-1, 1): q = sorted((C + x * 1.5, C + x * 2.42)); b(G, *q, 3.05, 3.17, .2); b(G, *q, 3.17, 3.3, .28)
    if cerca:
        n = 11
        for i in range(n): t0, t1 = math.pi * i / n + .012, math.pi * (i + 1) / n - .012; F.plano((Y, 'sillar-ocre', G)[i * 2 % 3], [(C + R * math.cos(t), 3.25 + R * math.sin(t)) for R, t in ((1.52, t0), (2.15, t0), (2.15, t1), (1.52, t1))], .1)
        F.plano(G, [(C - .24, 4.72), (C + .24, 4.72), (C + .3, 5.15), (C + .2, 5.42), (C - .2, 5.42), (C - .3, 5.15)], .24); F.anillo('sillar', C, 5.1, .12, .06, .28, 0, 2 * math.pi)
    else: F.anillo(G, C, 3.25, 1.5, .6, .1)
    for z, h, d, w in ((5.42, .12, .16, 2.4), (5.54, .2, .22, 2.4), (5.74, .13, .36, 2.55), (5.87, .12, .5, 2.68)) if cerca else ((5.5, .45, .45, 2.6),): b(G if d > .3 else Y, C - w, C + w, z, z + h, d)
    if cerca:                                                # hojas de tableros labrados
        F.rect('hierro', C - .02, C + .02, 0, 4.7, -.68)
        for x in range(-3, 3):
            for z in range(7):
                a = C + (x + .5) * .47; h = 2.0 + z * .42
                if math.hypot(a - C, max(0, h + .2 - 3.25)) < 1.32: F.plano('madera', [(a - .19, h), (a, h - .19), (a + .19, h), (a, h + .19)], -.62);
        for z in (1.72, 3.25): b('madera', C - 1.48, C + 1.48, z, z + .1, -.55, -.7)
    # Ventana alta con faja, alféizar y reja
    for x in (-1, 1): b(Y, *sorted((C + x * 1.02, C + x * 1.42)), 6.0, 10.35, .08); cerca and b(G, *sorted((C + x * 1.0, C + x * 1.5)), 9.85, 10.0, .14)
    F.anillo(Y, C, 9.95, 1.02, .4, .1, k=.55); b(G, C - 1.15, C + 1.15, 7.08, 7.25, .22); b(Y, C - 1.5, C + 1.5, 10.95, 11.2, .12)
    if cerca:
        for i in range(1, 6): s = C - 1 + i / 3; F.rect('madera', s - .035, s + .035, 7.25, 9.95 + .5 * math.sqrt(1 - (s - C) ** 2), -.5)
        for i in range(1, 7): F.rect('madera', C - 1, C + 1, 7.25 + i * .43, 7.3 + i * .43, -.49)
        for i in range(6): s = C - .9 + i * .36; barra(M, 'hierro', F.g(s, -.12, 7.25), F.g(s, -.12, 9.95 + .5 * math.sqrt(max(0, 1 - (s - C) ** 2))), .014, 3)
        for i in range(5): barra(M, 'hierro', F.g(C - 1, -.12, 7.6 + i * .6), F.g(C + 1, -.12, 7.6 + i * .6), .014, 3)
    # Lápida
    F.plano(G, [(9.2, 1.8), (10.7, 1.8), (10.7, 4.2), (10.55, 4.36), (9.35, 4.36), (9.2, 4.2)], .07); F.plano('sillar-ocre', [(9.3, 1.9), (10.6, 1.9), (10.6, 4.12), (10.48, 4.26), (9.42, 4.26), (9.3, 4.12)], .1) if cerca else None
    if cerca:
        moteado(F, ('sillar-ocre', 'sillar-gris', 'sillar', 'sillar-ocre', 'sillar-gris'), 0, L, .04, 11.2, [(C - 2.7, C + 2.7, 0, 6.05), (C - 1.55, C + 1.55, 5.9, 11.3), (9.05, 10.85, 1.6, 4.5)], 250, 5, .02, .46)
        for i in range(12): s = 9.0 + i * .2; barra(M, 'hierro', F.g(s, 2.2, .15), F.g(s, 2.2, 1.25), .014, 3)      # reja del atrio
        for z in (.2, 1.1): barra(M, 'hierro', F.g(8.9, 2.2, z), F.g(L, 2.2, z), .02, 3); barra(M, 'hierro', F.g(8.9, 0, z), F.g(8.9, 2.2, z), .02, 3)
        b('cal', 8.8, L, -.3, .15, 2.3, 2.1)
    # Costado de la calle 16, espalda y norte
    D = 45.2; esq = [F.l.p(0, -D), F.l.p(0, 0)]; W = Muro(M, *esq, S); W.rect('mamposteria', 0, D, -3, 11.3, 0)
    for i in range(6):
        c = D - 4.6 - i * 7.1; W.vano('vidrio', c, 7.0, 9.0, .95, .03); W.anillo('sillar-ocre', c, 9.0, .97, .3, .07)
        if cerca: [liston(W, 'madera', c + x - .03, c + x + .03, 7.0, 9.7 if abs(x) < .5 else 9.4, .06, .03) for x in (-.6, -.2, .2, .6)]; [liston(W, 'madera', c - .93, c + .93, z, z + .05, .07, .03) for z in (7.4, 8.1, 8.8)]
    if cerca: moteado(W, ('sillar', 'sillar-gris', 'sillar-ocre'), D - 14, D - .8, .3, 11, [(D - 6, D - 3.2, 6.8, 10.5), (D - 13, D - 10.4, 6.8, 10.5)], 70, 9, .02, .4); [W.bloque(Y, D - (.9 if z % 2 else .55), D, z * .8, z * .8 + .76, .04) for z in range(14)]
    for p, q in (((L, -D), (0, -D)), ((L, 0), (L, -D))): Muro(M, F.l.p(*p), F.l.p(*q), S).rect('mamposteria', 0, math.dist(p, q), -3, 11.3, 0)
    # Cornisa amarilla y cubierta a cuatro aguas
    for V in (F, W):
        e = 0 if V is F else .4; fin = V.L - .02 if V is F else V.L + .4
        for z, h, d in ((11.2, .14, .12), (11.34, .22, .22), (11.56, .2, .4)) if cerca else ((11.2, .55, .3),): V.bloque('cal-amarilla', 0, V.L + (d if V is W else 0), z, z + h, d)
        if cerca: [liston(V, 'cal-amarilla', s - .07, s + .07, 11.38, 11.52, .32, .22) for s in (.15 + .33 * i for i in range(int((V.L if V is F else 0) / .33)))]
    alto = techo(M, lambda a, c: F.l.p(a, c), 0, L, -D, 0, 12.1, .56, .72, 1, 1, 'teja', 'cal-amarilla', 'cal')
    if cerca: cobijas(F, 'teja', 12.1, .72, 0, L - .1, .56, .36, .9); cobijas(W, 'teja', 12.1, .72, D - 16, D, .56, .5, .9)
    K = lambda a, c: F.l.p(a, c)                              # cuerpo ancho del fondo
    M.prisma('mamposteria', [K(L - .2, -30.3), K(L - .2, -40.4), K(L + 12.4, -40.6), K(L + 12.3, -30.4)], -3, 6); techo(M, K, L - .1, L + 12.3, -40.4, -30.5, 6.1, .4, .5, 0, 1, 'teja', 'cal', 'mamposteria')
    torre(M, S, cerca)
    if cerca: M.v.pop('_', 0), M.c.pop('_', 0)
    return M


SOMBRA_EXTRA = [(*F0.l.p(L + TW / 2, DT / 2), 1.9, 20.5)]   # campanario
