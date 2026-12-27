"""Capilla de La Bordadita y claustro del Rosario, carrera 6 con calle 14. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, cupula
from palacio_san_francisco import pared
from casa_moneda import faldon, arqueria, cobijas, liston

PROCEDENCIA = ('MEDIDO: planta de la capilla, claustro y patio de 24 m, Catastro Bogotá (607444, 607443). '
               'DEDUCIDO: fachada de la capilla (portada de columnas pareadas, tímpano, óculo, tres ventanas, dos hornacinas) contada en las fotos 00 y 01 de Commons y sus alturas (piñón 14,9 m, alero de la torre 17 m) por ajuste de cámara a la 01 con el ancho de Catastro; ocho arcos por lado del patio y pisos del claustro por la foto 07 y por la foto de urosario.edu.co (El Claustro). '
               'SUPUESTO: linterna de la torre, fachadas del claustro hacia la calle 14 y el poniente, muro sur; las esculturas van como bultos sencillos, sin retrato.')
HUELLAS = [607444, 607443]
FOTOS = []                                   # los insumos llegaron sin título de Commons (fotos.json dice «ver fotos»)
ORIGEN = (-74.0735, 4.60012)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.2, 'altura_tipo': 'deducida'}
COLORES = {'sillar': ((222, 200, 156), .9, 0), 'sillar-ocre': ((213, 182, 130), .9, 0), 'sillar-claro': ((230, 214, 182), .9, 0), 'piedra-gris': ((138, 130, 116), .95, 0), 'mamposteria': ((158, 136, 106), .95, 0),
           'cal': ((240, 238, 230), .95, 0), 'teja': ((166, 102, 74), .95, 0), 'madera': ((72, 42, 30), .75, 0), 'hueco': ((38, 32, 30), .9, 0), 'ladrillo-piso': ((160, 92, 70), .95, 0)}
m = Marco(0, 0, -32)
c3 = lambda u, v, z: (*m(u, v), z)
UF, V0, C, T = 44.0, -4.7, 9.5, 3.9
CAMARAS = [(c3(58, 14.8, 1.7), c3(44, 3.2, 7.9), 25), (c3(84, 74, 52), c3(24, 24, 3), 36), (c3(55.5, 1.6, 1.7), c3(44, 4.9, 5.2), 27)]
SOL = 62


def moteado(W, mats, s0, s1, z0, z1, V, n, k=7, d=.015, alto=.52):
    """Sillares de otro tono, sin tocar vanos ni molduras. V = [(s0, s1, z0, z1)] zonas vedadas."""
    V = list(V)
    def al():
        nonlocal k; k = (k * 1103515245 + 12345) % 2 ** 31; return (k >> 8) % 1000 / 1000
    for _ in range(n):
        x, f, w, q = s0 + al() * (s1 - s0), int(al() * (z1 - z0) / alto), .6 + al() * .7, al(); z = z0 + f * alto + .01; h = z + alto - .02
        if x + w > s1 or h > z1 or any(a < x + w and x < b and e < h and z < g for a, b, e, g in V): continue
        W.rect(mats[int(q * len(mats))], x, x + w, z, h, d); V.append((x, x + w, z, h))


def figura(M, x, y, z, h, n=7, mat='sillar-claro'):
    revolucion(M, mat, x, y, [(p * h, z + q * h) for p, q in ((.15, 0), (.17, .05), (.12, .45), (.15, .74), (.05, .84), (.07, .9), (.06, .97), (0, 1))], n)


def hacer(cerca=True):
    M = Malla('bordadita'); S = 14 if cerca else 5
    F = Muro(M, m(UF, V0), m(UF, V0 + 15.1), S); b, r, L = F.bloque, F.rect, 15.1
    # Muro de la capilla: tres franjas con vanos; el piñón cierra arriba
    pared(F, 'sillar', T, L, -3, 9.25, [(C, 1.5, 0, 2.85, 1)], .75, 'madera')
    zl, zp = 12.45, 14.85; k = (zp - zl) / 5.6; zz = zp - 1.6 * k
    pared(F, 'sillar', C - 1.6, C + 1.6, 11.45, 13.75, [(C - 1.2, .3, 11.5, 12.1, 1), (C, .43, 11.5, 13.1, 1), (C + 1.2, .3, 11.5, 12.1, 1)], .35, 'hueco')
    for q in ([(T, 11.45), (C - 1.6, 11.45), (C - 1.6, zz), (T, zl)], [(C + 1.6, 11.45), (L, 11.45), (L, zl), (C + 1.6, zz)], [(C - 1.6, 13.75), (C + 1.6, 13.75), (C + 1.6, zz), (C, zp), (C - 1.6, zz)]): F.plano('sillar', q, 0)
    for x in (-1, 1):                                        # hornacinas de dos franjas y óculo abocinado
        s = C + x * 3.7; a, e = sorted((C + x * 1.0, C + x * 5.6)); pared(F, 'sillar', a, e, 9.25, 11.45, [(s, .42, 9.75, 11.0, 1)], .42, 'piedra-gris')
        o = [(C + x * .98 * math.cos(t), 10.35 + .98 * math.sin(t)) for t in (math.pi * (i / S - .5) for i in range(S + 1))]; p = [(C, 9.25), (C + x * 1.0, 9.25), (C + x * 1.0, 11.45), (C, 11.45)] + o[::-1]; F.plano('sillar', p if x > 0 else p[::-1], 0)
    n = S * 2; q = lambda R, d, i: F.g(C + R * math.cos(math.pi * i / S), d, 10.35 + R * math.sin(math.pi * i / S))
    for i in range(n): M.cara('cal', [q(.98, 0, i), q(.98, 0, i + 1), q(.7, -.7, i + 1), q(.7, -.7, i)])
    M.cara('hueco', [q(.7, -.7, i) for i in range(n)]); F.anillo('sillar-claro', C, 10.35, .98, .2, .07, 0, 2 * math.pi)
    if cerca:                                              # celosías
        for s, w, a, z1 in ((C - 1.2, .3, 11.5, 12.35), (C, .43, 11.5, 13.5), (C + 1.2, .3, 11.5, 12.35)):
            k = int((z1 - a) / .19)
            for i in range(k):
                for j in range(3): x = s - w + (j + .5 + .5 * (i % 2)) * w * 2 / 3.5; F.plano('sillar-claro', [(x, a + i * .19), (x + .11, a + (i + .5) * .19 + .02), (x, a + (i + 1) * .19 + .03), (x - .11, a + (i + .5) * .19 + .02)], -.3)
    for x in (-1, 1):                                        # albardilla del piñón
        P = [[F.g(s, d, z + t) for s, z in ((C + x * 5.75, zl - .1), (C, zp))] for d, t in ((.22, -.05), (.22, .22), (-.6, .22), (-.6, -.05))]
        for i in range(4): p = [P[i][0], P[i][1], P[(i + 1) % 4][1], P[(i + 1) % 4][0]]; M.cara('piedra-gris', p[::-1] if x > 0 else p)
        p = [P[i][0] for i in range(4)]; M.cara('piedra-gris', p[::-1] if x > 0 else p)
    b('piedra-gris', C - .3, C + .3, 15.0, 15.25, .15, -.5); u, v = F.l.p(C, -.15); revolucion(M, 'piedra-gris', u, v, [(.12, 15.25), (.18, 15.4), (.05, 15.6), (.14, 15.75), (0, 15.95)], 6)
    B = Muro(M, F.l.p(L, -.62), F.l.p(T, -.62), S); B.plano('sillar', [(0, 11.5), (L - T, 11.5), (L - T, zl), ((L - T) / 2, zp), (0, zl)], 0)
    for s, x in ((L, 1),): M.cara('sillar', [F.g(s, 0, 7), F.g(s, -.62, 7), F.g(s, -.62, zl), F.g(s, 0, zl)])
    if cerca: moteado(F, ('sillar-ocre', 'sillar-claro', 'sillar-ocre'), T + .1, L, .8, 12.4, [(C - 3.6, C + 3.6, 0, 9.4), (C - 1.7, C + 1.7, 9, 13.8), (C - 4.3, C - 3.1, 8.6, 11.6), (C + 3.1, C + 4.3, 8.6, 11.6)], 150)
    b('sillar-claro', T, C - 3.3, -3, .75, .08); b('sillar-claro', C + 3.3, L, -3, .75, .08)
    for x in (-1, 1):                                        # santos en las hornacinas, sobre ménsula
        s = C + x * 3.7; u, v = F.l.p(s, .02); revolucion(M, 'piedra-gris', u, v, [(.05, 8.75), (.2, 9.0), (.24, 9.2), (.42, 9.35), (.45, 9.6), (.5, 9.62), (.5, 9.78), (0, 9.78)], 9 if cerca else 4); u, v = F.l.p(s, -.05); figura(M, u, v, 9.78, 1.35, 8 if cerca else 3)
        if cerca: F.anillo('sillar-claro', s, 11.0, .42, .1, .05); [b('sillar-claro', *sorted((s + y * .42, s + y * .52)), 9.75, 11.0, .05) for y in (-1, 1)]
    portada(M, F, S, cerca)
    torre(M, S, cerca)
    # Nave: muros blancos con modillones, cubierta a dos aguas y testero de mampostería
    ue, z = 9.4, 11.9
    for a, c, k in (((UF - .62, 10.35), (ue, 10.35), 'cal'), ((ue, 10.35), (ue, -.7), 'mamposteria'), ((ue, -.7), (UF, -.7), 'cal')): W = Muro(M, m(*a), m(*c), S); W.rect(k, 0, W.L, -3, z, 0); k == 'mamposteria' and W.plano(k, [(0, z), (W.L, z), (W.L / 2, z + 5.55 * .42)], 0)
    for a, c in (((UF - .62, 10.35), (ue, 10.35)), ((ue, -.7), (UF - 4, -.7))):
        W = Muro(M, m(*a), m(*c), S); W.bloque('cal', 0, W.L, 11.55, 11.85, .3)
        for i in range(int(W.L / .75) if cerca else 0): W.bloque('cal', .2 + i * .75, .45 + i * .75, 11.25, 11.55, .24)
    cv = 4.825
    for y, e in ((-.7 - .5, -1), (10.35 + .5, 1)): faldon(M, m, [(ue - .4, y, z - .1), (UF - .6, y, z - .1), (UF - .6, cv, z + 2.45), (ue - .4, cv, z + 2.45)])
    claustro(M, S, cerca)
    return M


def portada(M, F, S, cerca):
    b, r = F.bloque, F.rect; G = 'piedra-gris'
    if cerca:                                              # puerta de tablas con clavos
        for i in range(1, 8): x = C - 1.5 + i * .375; h = 2.85 + math.sqrt(max(0, 2.25 - (x - C) ** 2)); r('hueco', x - .012, x + .012, 0, h, -.73)
        for i in range(8):
            for j in range(9):
                x, z = C - 1.31 + i * .375, .35 + j * .46
                if math.hypot(x - C, max(0, z - 2.85)) < 1.38: F.plano('hueco', [(x, z - .06), (x + .06, z), (x, z + .06), (x - .06, z)], -.7)
    for i in range(9 if cerca else 0):                      # dovelas
        t0, t1 = math.pi * i / 9 + .012, math.pi * (i + 1) / 9 - .012; k = ('sillar-claro', 'sillar-ocre', 'sillar')[i % 3]
        F.plano(k, [(C + R * math.cos(t), 2.85 + R * math.sin(t)) for R, t in ((1.52, t0), (2.12, t0), (2.12, t1), (1.52, t1))], .04)
    for x in (-1, 1):
        q = lambda a, c: sorted((C + x * a, C + x * c)); b(G, *q(1.5, 2.06), 2.62, 2.85, .16); b('sillar-claro', *q(1.52, 2.05), 0, 2.62, .05)
        b(G, *q(2.08, 3.42), -2, 1.05, .78); b(G, *q(2.02, 3.48), 1.05, 1.2, .84); b(G, *q(2.04, 3.46), -1, .22, .84); b('sillar', *q(2.1, 3.4), 1.2, 4.95, .12)
        for a in (2.4, 3.1):                                 # columnas pareadas con capitel corintio
            u, v = F.l.p(C + x * a, .46); n = 12 if cerca else 4
            revolucion(M, G, u, v, [(.3, 1.2), (.3, 1.3), (.24, 1.36), (.25, 2.35), (.27, 2.4)], n); revolucion(M, 'sillar', u, v, [(.24, 2.4), (.225, 4.35), (.26, 4.4)] if cerca else [(.24, 2.4), (.22, 4.35)], n); revolucion(M, G, u, v, [(.22, 4.4), (.24, 4.55), (.3, 4.72), (.36, 4.88)] if cerca else [(.22, 4.35), (.36, 4.88)], n)
            if cerca:
                for i in range(8): t = math.pi * i / 4; barra(M, G, (u + .24 * math.cos(t), v + .24 * math.sin(t), 4.45), (u + .35 * math.cos(t), v + .35 * math.sin(t), 4.78), .05)
                for i in range(8): t = math.pi * i / 4; barra(M, 'sillar-claro', (u + .245 * math.cos(t), v + .245 * math.sin(t), 2.45), (u + .23 * math.cos(t), v + .23 * math.sin(t), 4.3), .017, 3)
        b(G, *q(2.02, 3.48), 4.88, 5.02, .84); b(G, *q(2.08, 3.42), 5.02, 5.5, .76)
        for i, d in enumerate((.84, .95, 1.06)) if cerca else ((1, 1.06),): b(G, *q(2.08 - (d - .76), 3.42 + (d - .76)), 5.5 + i * .13, 5.63 + i * .13, d)
    b(G, C - 2.08, C + 2.08, 4.95, 5.08, .3); b(G, C - 2.08, C + 2.08, 5.08, 5.5, .2)
    for i, d in enumerate((.3, .4, .5)) if cerca else ((1, .5),): b(G, C - 2.0, C + 2.0, 5.5 + i * .13, 5.63 + i * .13, d)
    if cerca:
        for a in (-1.1, 0, 1.1): F.anillo('sillar-claro', C + a, 5.29, .1, .06, .24, 0, 2 * math.pi)
    F.plano(G, [(C - .26, 4.86), (C - .26, 4.5), (C, 4.24), (C + .26, 4.5), (C + .26, 4.86)], .1); cerca and F.anillo('sillar', C, 4.64, .1, .06, .13, 0, 2 * math.pi)
    # Tímpano y arquivolta
    F.plano('sillar-claro', [(C + 3.0 * math.cos(math.pi * i / S), 5.89 + 3.0 * math.sin(math.pi * i / S)) for i in range(S + 1)], .06)
    for R, w, d, k in ((2.62, .2, .34, G), (2.82, .22, .5, 'sillar'), (3.04, .28, .72, G)) if cerca else ((2.62, .7, .6, G),): F.anillo(k, C, 5.89, R, w, d)
    for a, z, h, nube in ((-1.95, 5.89, 1.05, 0), (-1.05, 6.45, 1.15, 1), (0, 6.85, 1.3, 1), (1.05, 6.45, 1.15, 1), (1.95, 5.89, 1.05, 0)) if cerca else ((-1.05, 6.45, 1.15, 0), (0, 6.85, 1.3, 0), (1.05, 6.45, 1.15, 0)):
        u, v = F.l.p(C + a, .26); figura(M, u, v, z, h, 9 if cerca else 4)
        if nube:
            for dx, dz, R in ((-.2, -.16, .21), (.2, -.16, .21), (0, -.27, .22), (0, -.05, .24)): u, v = F.l.p(C + a + dx, .24); revolucion(M, 'sillar-claro', u, v, [(0, z + dz - R), (R * .8, z + dz - R * .6), (R, z + dz), (R * .8, z + dz + R * .6), (0, z + dz + R)], 7)


def torre(M, S, cerca):
    u0, v1 = UF - T, V0 + T; A = [((UF, V0), (UF, v1)), ((UF, v1), (u0, v1)), ((u0, v1), (u0, V0)), ((u0, V0), (UF, V0))]
    for i, (a, c) in enumerate(A):
        W = Muro(M, m(*a), m(*c), 6 if cerca else 2); b = W.bloque; W.rect('sillar', 0, W.L, -3 if i in (0, 3) else 11, 12.3, 0)
        pared(W, 'sillar', 0, W.L, 12.3, 16.0, [(W.L / 2 - .1, .52, 12.65, 14.4, 1)], .4, 'madera')
        if cerca:
            for k in range(11): z = 13.6 + k * .11; R = .5 if z < 14.4 else math.sqrt(max(0, .27 - (z - 14.4) ** 2)); W.rect('hueco', W.L / 2 - .1 - R, W.L / 2 - .1 + R, z, z + .05, -.36)
            for k in range(7): x = W.L / 2 - .52 + k * .14; liston(W, 'hueco', x - .012, x + .012, 12.65, 13.5, -.02, -.05)
            for z in (12.7, 13.5): liston(W, 'hueco', W.L / 2 - .62, W.L / 2 + .42, z, z + .04, -.01, -.05)
            for k in range(6 if i != 2 else 0): W.seg = 5; c_ = .33 + k * (W.L - .3) / 6 + .1; W.anillo('sillar', c_, 16.05, .2, .12, .2); b('sillar', c_ + .2, c_ + .43, 15.75, 16.05, .2)
        b('sillar', 0, W.L + .2, 16.3, 16.55, .2); b('sillar-claro', 0, W.L + .3, 16.55, 16.75, .3); b('sillar', 0, W.L + .42, 16.75, 16.95, .42)
        if cerca and i in (0, 3): moteado(W, ('sillar-ocre', 'sillar-claro'), .1, W.L - .1, .3, 12.2, [(.6, 2.6, 4.6, 8), (.8, 2.6, 0, 3)] if i == 0 else [], 45, 11 + i)
        if i == 0:
            b('piedra-gris', 0, W.L, 9.0, 9.1, .06); W.vano('hueco', 1.7, .1, 1.7, .42, .02); W.anillo('sillar-claro', 1.7, 1.7, .42, .14, .06); W.rect('hueco', 1.1, 2.1, 5.1, 7.5, .02)
            for z in (5.0, 6.25, 7.5): b('hueco', 1.0, 2.2, z, z + .07, .36)
            for k in range(8 if cerca else 0): barra(M, 'hueco', W.g(1.03 + k * .163, .33, 5.05), W.g(1.03 + k * .163, .33, 7.52), .016, 3)
    cu, cv = UF - T / 2, V0 + T / 2; e = T / 2 + .75; x, y = m(cu, cv)
    for i in range(4):                                      # faldones de la torre hasta la linterna
        t = lambda k, R, z: (cu + R * (1, 1, -1, -1)[k % 4], cv + R * (-1, 1, 1, -1)[k % 4], z); faldon(M, m, [t(i, e, 16.85), t(i + 1, e, 16.85), t(i + 1, .6, 17.95), t(i, .6, 17.95)], g=.12)
    g = math.radians(-32) + math.pi / 8; n = 8
    revolucion(M, 'sillar', x, y, [(.85, 17.7), (.85, 18.05), (.68, 18.1), (.68, 19.3), (.88, 19.4), (.88, 19.55), (.7, 19.6)], n, g); revolucion(M, 'piedra-gris', x, y, [(.72, 19.58), (.6, 20.0), (.12, 20.4), (.16, 20.8), (0, 21.0)], n, g)
    for k in range(8): W = Muro(M, *[(x + .68 * math.cos(g + math.pi / 4 * j), y + .68 * math.sin(g + math.pi / 4 * j)) for j in (k, k + 1)], 5 if cerca else 2); W.vano('hueco', W.L / 2, 18.3, 18.85, .15, .02)
    barra(M, 'piedra-gris', (x, y, 20.9), (x, y, 22.2), .025); barra(M, 'piedra-gris', c3(cu, cv - .55, 21.6), c3(cu, cv + .55, 21.6), .025); M.cara('piedra-gris', [c3(cu, cv + .3, 21.45), c3(cu, cv + .6, 21.4), c3(cu, cv + .6, 21.8), c3(cu, cv + .3, 21.72)])


def claustro(M, S, cerca):
    """Dos pisos alrededor del patio: arcos abajo, pies derechos y antepecho arriba."""
    R0, P = (-5.5, 45.4, 10.35, 52.6), (7.75, 31.7, 14.7, 38.7); Z, ZP = 8.1, 4.55
    for a, c, vanos in (((45.4, 10.35), (45.4, 52.6), 9), ((45.4, 52.6), (-5.5, 52.6), 11), ((-5.5, 52.6), (-5.5, 10.35), 0), ((-5.5, 10.35), (9.4, 10.35), 0), ((43.4, 10.35), (45.4, 10.35), 0)):
        W = Muro(M, m(*a), m(*c), S); W.rect('cal', 0, W.L, -3, Z, 0); W.bloque('sillar', 0, W.L - .02, -3, .7, .06)
        if vanos:
            W.bloque('cal', 0, W.L, Z - .35, Z - .05, .25); W.bloque('cal', 0, W.L, 4.3, 4.45, .08)
            for i in range(vanos):
                s = (i + .5) * W.L / vanos
                for z, h in ((1.4, 1.9), (5.1, 1.9)): W.rect('madera', s - .5, s + .5, z, z + h, .02); cerca and [W.bloque('cal', s - .62, s + .62, z + h, z + h + .14, .08), W.bloque('cal', s - .62, s + .62, z - .12, z, .1), W.rect('hueco', s - .4, s + .4, z + .1, z + h - .1, .035)]
    M.cara('ladrillo-piso', [c3(P[0], P[2], .03), c3(P[1], P[2], .03), c3(P[1], P[3], .03), c3(P[0], P[3], .03)])
    q = [(P[0], P[2]), (P[0], P[3]), (P[1], P[3]), (P[1], P[2])]; g = 3.4; G = [(P[0] - g, P[2] - 4.2), (P[0] - g, P[3] + g), (P[1] + g, P[3] + g), (P[1] + g, P[2] - 4.2)]
    for i in range(4):
        a, c = q[i], q[(i + 1) % 4]; W = Muro(M, m(*a), m(*c), (4 if cerca else 3)); n = 8 if cerca else 4
        if cerca: arqueria(W, 'cal', n, 0, 2.55, ZP - .3, 'sillar-claro', borde=.12, nc=5, col=.16)
        else:
            t = W.L / n; W.rect('cal', 0, W.L, 3.4, ZP - .3, 0)
            for k in range(n + 1): s = min(max(k * t, .2), W.L - .2); W.bloque('cal', s - .2, s + .2, 0, 3.4, 0, -.3)
        W.bloque('cal', 0, W.L, ZP - .3, ZP, .06, -.35); W.bloque('cal', 0, W.L, ZP + .95, ZP + 1.05, .02, -.12)
        t = W.L / n
        for k in range(n + 1):
            s = min(max(k * t, .12), W.L - .12); u, v = W.l.p(s, -.14); (W.bloque if cerca else (lambda *a: liston(W, *a)))('cal', s - .13, s + .13, ZP, ZP + 1.05, .03, -.25)
            if cerca: revolucion(M, 'cal', u, v, [(.11, ZP + 1.05), (.09, 7.3), (.14, 7.35)], 5); W.bloque('cal', max(0, s - .42), min(W.L, s + .42), 7.35, 7.6, -.04, -.24)
            else: liston(W, 'cal', s - .09, s + .09, ZP + 1.05, 7.6, -.05, -.23)
        if cerca:
            for k in range(n):
                for j in range(4): x0 = k * t + .15 + j * (t - .3) / 4; x1 = x0 + (t - .3) / 4; W.plano('cal', [(x0, ZP), (x0 + .07, ZP), (x1, ZP + .95), (x1 - .07, ZP + .95)], -.05); W.plano('cal', [(x1 - .07, ZP), (x1, ZP), (x0 + .07, ZP + .95), (x0, ZP + .95)], -.07)
        (W.bloque if cerca else W.rect)('cal', 0, W.L, 7.6, 7.95, *((.0, -.3) if cerca else (0,)))
        w = Muro(M, m(*G[i]), m(*G[(i + 1) % 4]), S); w.rect('cal', 0, w.L, 0, Z, 0); [w.rect('madera', s - .5, s + .5, z, z + 2.2, .03) for z in (.05, ZP + .05) for s in ((k + .5) * w.L / 5 for k in range(5 if cerca else 0))]
        A, B, C_, D = a, c, G[(i + 1) % 4], G[i]
        for z, k in ((ZP - .02, 'cal'), (ZP + .02, 'ladrillo-piso'), (Z - .3, 'cal'), (.02, 'ladrillo-piso')): p = [c3(*A, z), c3(*B, z), c3(*C_, z), c3(*D, z)]; s = sum(p[j][0] * p[j - 3][1] - p[j - 3][0] * p[j][1] for j in range(4)) > 0; M.cara(k, p if s == (k == 'ladrillo-piso') else p[::-1])
    # Cubiertas con limas en las esquinas
    e, k = .6, .4; h = lambda d: Z + d * k; a0, a1, b0, b1 = P[0] + e, P[1] - e, P[2] + e, P[3] - e; o0, o1, o3 = R0[0] - e, R0[1] + e, R0[3] + e
    cu, ce, cn = (R0[0] + P[0]) / 2, (R0[1] + P[1]) / 2, (R0[3] + P[3]) / 2; ze = Z - e * k; W_, E_, N_ = h(P[0] - cu), h(ce - P[1]), h(cn - P[3]); y = 10.4; zs = h(P[2] - y); d = P[2] - y
    faldon(M, m, [(a0, b0, ze), (a1, b0, ze), (P[1] + d, y, zs), (P[0] - d, y, zs)])
    faldon(M, m, [(a1, b0, ze), (a1, b1, ze), (ce, cn, E_), (ce, y, E_), (P[1] + d, y, zs)]); faldon(M, m, [(a0, b0, ze), (a0, b1, ze), (cu, cn, W_), (cu, y, W_), (P[0] - d, y, zs)])
    faldon(M, m, [(a0, b1, ze), (a1, b1, ze), (ce, cn, N_), (cu, cn, N_)]); faldon(M, m, [(o0, o3, ze), (o1, o3, ze), (ce, cn, N_), (cu, cn, N_)])
    faldon(M, m, [(o1, y, ze), (o1, o3, ze), (ce, cn, E_), (ce, y, E_)]); faldon(M, m, [(o0, y, ze), (o0, o3, ze), (cu, cn, W_), (cu, y, W_)])
    # Pedestal y bulto de la estatua del patio
    u, v = m(19.7, 26.7); B = lambda k, w, z0, z1: M.prisma(k, m.rect(19.7 - w, 19.7 + w, 26.7 - w, 26.7 + w), z0, z1)
    B('piedra-gris', 1.5, 0, .5); B('sillar', 1.05, .5, 1.0); B('sillar', .75, 1.0, 2.9); B('piedra-gris', .9, 2.9, 3.1); figura(M, u, v, 3.1, 2.6, 9 if cerca else 4, 'hueco')
