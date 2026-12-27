"""Iglesia de La Candelaria, calle 11 con carrera 4. Planta: Catastro. Fachada leída en fotos públicas."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, cupula
from palacio_san_francisco import pared
from casa_moneda import techo, reticula, cobijas

PROCEDENCIA = ('MEDIDO: planta y frente de 22 m sobre la calle 11, Catastro Bogotá (607211, 607210, 607206). '
               'DEDUCIDO: dos torres de tres cuerpos con remate de ocho lados, arco ciego, portadas y frontón, contados en fotos de es-academic.com (Iglesia de La Candelaria) y dragontravelmag.blogspot.com (febrero de 2025); la forma se cotejó después con la foto de Commons, que tiene el color anterior; alturas (cornisa 11,3 m, torre 14,4 m, frontón 14,9 m) por ajuste de cámara a la foto de es-academic con el frente de Catastro. '
               'SUPUESTO: torre oriental igual a la occidental, presbiterio, cubiertas y costado oriental; el escudo del frontón va simplificado.')
HUELLAS = [607211, 607210, 607206]
FOTOS = ['File:Iglesia de la Candelaria-Bogota.JPG']
ORIGEN = (-74.07248, 4.59658)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.4, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((243, 226, 178), .95, 0), 'cal-ocre': ((226, 182, 92), .95, 0), 'cal-blanca': ((240, 238, 230), .9, 0), 'teja': ((150, 88, 62), .95, 0), 'madera': ((84, 50, 32), .75, 0),
           'plomo': ((66, 70, 76), .5, .3), 'sombra': ((44, 34, 28), .9, 0), 'piedra': ((176, 158, 126), .95, 0)}
m = Marco(-17.3, 8.5, -32.7)
c3 = lambda u, v, z: (*m(u, v), z)
C, T, TV = 11.0, 4.67, 4.64
CAMARAS = [(c3(-6.5, -17, 1.8), c3(8.6, 0, 9.6), 24), (c3(-30, -36, 34), c3(12, 14, 6), 32), (c3(8.2, -14, 1.7), c3(11, 0, 5.6), 28)]
SOL = -70


def campanario(M, u0, S, cerca, vista):
    """Torre: dos cuerpos cuadrados con pilastras pareadas, remate de ocho lados, cúpula y linterna."""
    u1 = u0 + T; lados = [((u0, 0), (u1, 0)), ((u1, 0), (u1, TV)), ((u1, TV), (u0, TV)), ((u0, TV), (u0, 0))]
    for i, (a, b) in enumerate(lados):
        W = Muro(M, m(*a), m(*b), S); L, c = W.L, W.L / 2
        for z0, z1, zb, zi in ((8.4, 10.8, 8.75, 9.75), (11.4, 14.0, 11.95, 12.95)):
            rico = i == 0 or (i == 3 and u0 < 1) or z0 > 11
            if not rico: W.rect('cal', 0, L, z0, z1, 0); continue
            pared(W, 'cal', 0, L, z0, z1, [(c, .5, zb, zi, 1)], .4, 'sombra')
            if cerca:
                for k in range(9): z = zb + .08 + k * (zi + .35 - zb) / 9; r = .5 if z < zi else math.sqrt(max(0, .25 - (z - zi) ** 2)); W.M.cara('madera', [W.g(c - r, -.18, z), W.g(c + r, -.18, z), W.g(c + r, -.36, z + .13), W.g(c - r, -.36, z + .13)])
                W.anillo('cal-ocre', c, zi, .5, .22, .09)
                for x in (-1, 1): W.bloque('cal-ocre', *sorted((c + x * .5, c + x * .82)), zi - .16, zi, .13)
                for x in (.3, 1.18, L - 1.18, L - .3): W.bloque('cal', x - .17, x + .17, z0, z1 - .12, .1); W.bloque('cal-ocre', x - .24, x + .24, z1 - .34, z1 - .12, .17)
        for z, h, v in ((8.1, .3, .22), (10.8, .6, .42), (14.0, .5, .5)):
            n = 3 if cerca else 1
            for k in range(n): e = v * (k + 1) / n; W.bloque('cal-ocre', 0, L + e, z + h * k / n, z + h * (k + 1) / n, e)
            if cerca and h == .6 and (i in (0, 3)):
                for k in range(int(L / .3)): W.bloque('cal-ocre', .06 + k * .3, .2 + k * .3, z + .2, z + .38, .3, .28)
    cu, cv = (u0 + u1) / 2, TV / 2; x, y = m(cu, cv); a = 1.98
    M.cara('piedra', [c3(u0 - .4, -.4, 14.51), c3(u1 + .4, -.4, 14.51), c3(u1 + .4, TV + .4, 14.51), c3(u0 - .4, TV + .4, 14.51)])
    P = [(cu + a / math.cos(math.pi / 8) * math.cos(math.pi / 8 + k * math.pi / 4), cv + a / math.cos(math.pi / 8) * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    for k in range(8):
        W = Muro(M, m(*P[k]), m(*P[(k + 1) % 8]), S); L, c = W.L, W.L / 2
        if k % 2 and not cerca: W.rect('cal', 0, L, 14.5, 17.1, 0); W.vano('sombra', c, 14.95, 16.0, .45)
        elif k % 2: pared(W, 'cal', 0, L, 14.5, 17.1, [(c, .45, 14.95, 16.0, 1)], .35, 'sombra')
        else: W.rect('cal', 0, L, 14.5, 17.1, 0)
        if cerca and k % 2:
            W.anillo('cal-ocre', c, 16.0, .45, .18, .09)
            for x_ in (-1, 1): W.bloque('cal-ocre', *sorted((c + x_ * .45, c + x_ * .72)), 15.86, 16.0, .12)
            for j in range(8): z = 15.0 + j * .16; W.M.cara('madera', [W.g(c - .45, -.15, z), W.g(c + .45, -.15, z), W.g(c + .45, -.32, z + .11), W.g(c - .45, -.32, z + .11)])
        elif cerca: W.bloque('cal', c - .2, c + .2, 14.5, 16.8, .08); W.bloque('cal-ocre', c - .28, c + .28, 16.6, 16.82, .15)
    g = math.radians(-32.7) + math.pi / 8; R = a / math.cos(math.pi / 8)
    revolucion(M, 'cal-ocre', x, y, [(R, 17.05), (R + .12, 17.1), (R + .12, 17.25), (R + .3, 17.32), (R + .3, 17.5), (R - .1, 17.52)], 8, g)
    revolucion(M, 'plomo', x, y, [(R + .02, 17.5)] + [(p, z) for p, z in cupula(R + .02, 1.5, 17.55, 5 if cerca else 3, .82)][1:] + [(.62, 19.1), (.62, 19.25), (.5, 19.3), (.42, 20.05), (.58, 20.15), (.7, 20.35), (.3, 20.5), (.09, 20.75), (.05, 20.85), (.16, 21.0), (.05, 21.15)], 8, g)
    if cerca:
        for k in range(8): t = g + math.pi / 8 + k * math.pi / 4; barra(M, 'plomo', (x + .56 * math.cos(t), y + .56 * math.sin(t), 19.25), (x + .56 * math.cos(t), y + .56 * math.sin(t), 20.2), .05)
    barra(M, 'plomo', (x, y, 21.1), (x, y, 22.4), .035); barra(M, 'plomo', c3(cu - .34, cv, 21.95), c3(cu + .34, cv, 21.95), .035)


def hacer(cerca=True):
    M = Malla('la-candelaria'); S = 12 if cerca else 5
    F = Muro(M, m(0, 0), m(22, 0), S); b, r = F.bloque, F.rect
    def moldura(s0, s1, z0, alto, d, vuelo, mat='cal-ocre', n=3):
        n = n if cerca else 1
        for i in range(n): e = vuelo * (i + 1) / n; b(mat, s0 - e, s1 + e, z0 + alto * i / n, z0 + alto * (i + 1) / n, d + e)
    # Bases de las torres con puerta lateral y ventana
    for x in (1, -1):
        q = lambda a, c: sorted((C + x * a, C + x * c)); s = C - x * 8.44
        pared(F, 'cal', *sorted((C - x * 11, C - x * 6.33)), -3, 8.1, [(s, .95, 0, 2.7, 1)], .55, 'madera')
        o = [(s, .95, 0, 2.7, 1)]; pared(F, 'cal', s - 1.65, s + 1.65, 0, 4.55, o, .2, 'madera', .2)
        for y in (-1.65, 1.65): F.M.cara('cal', [F.g(s + y, *p) for p in (((0, 0), (.2, 0), (.2, 4.55), (0, 4.55)) if y < 0 else ((.2, 0), (0, 0), (0, 4.55), (.2, 4.55)))])
        moldura(s - 1.65, s + 1.65, 4.55, .5, .2, .3); b('cal-ocre', s - 1.65, s + 1.65, 4.2, 4.3, .26)
        if cerca:
            F.anillo('cal-ocre', s, 2.7, 1.2, .14, .27)
            for z in (.5, 1.1, 1.7, 2.3, 2.9): r('sombra', s - .9, s + .9, z, z + .05, -.16)
            r('sombra', s - .02, s + .02, 0, 3.6, -.155)
        for y in (-1, 1): b('cal-ocre', *sorted((s + y * .95, s + y * 1.68)), 2.45, 2.7, .3); b('cal-ocre', *sorted((s + y * .95, s + y * 1.75)), -1, .32, .32)
        b('cal', s - .95, s + .95, 5.05, 5.9, .22); moldura(s - .95, s + .95, 5.9, .3, .22, .16); r('madera', s - .4, s + .4, 6.3, 7.6, .02)
        for y in (-1, 1): b('cal', *sorted((s + y * .4, s + y * .75)), 6.2, 7.85, .22)
        b('cal', s - .4, s + .4, 7.6, 7.85, .22); b('cal-ocre', s - .82, s + .82, 7.85, 8.0, .3)
        a0, a1 = sorted((C - x * 11, C - x * 10.2)); b('cal', a0, a1, -2, 6.35, .3); moldura(a0 + .03, a1, 6.35, .45, .3, .28); b('cal-ocre', a0, a1, 5.95, 6.05, .35)
        # Machones con nichos altos
        a0, a1 = q(4.4, 6.33); c = (a0 + a1) / 2; w = .3
        for z0, z1, d, N in ((-1, 6.35, .55, [(c, w, 1.0, 2.7, 0), (c, w, 3.0, 5.35, 1)]), (6.8, 10.8, .35, [(c, w, 7.0, 8.9, 0), (c, w, 9.05, 9.95, 1)])):
            y = z0
            for n_, v in enumerate(N if cerca else N[1:]): t = N[n_ + 1][2] - .1 if cerca and n_ + 1 < len(N) else z1; pared(F, 'cal', a0, a1, y, t, [v], .22, 'cal', d); y = t
            for e, (p, k) in ((a0, (0, d)), (a1, (d, 0))): F.M.cara('cal', [F.g(e, p, z0), F.g(e, k, z0), F.g(e, k, z1), F.g(e, p, z1)])
        moldura(a0, a1, 6.35, .45, .55, .28); b('cal-ocre', a0, a1, 5.95, 6.05, .6); F.M.cara('cal-ocre', [F.g(a0 - .2, .84, 6.81), F.g(a1 + .2, .84, 6.81), F.g(a1 + .2, .3, 6.83), F.g(a0 - .2, .3, 6.83)])
        for e in (a0,): b('cal', a0 - .12, a1 + .12, -2, .75, .7); b('cal-ocre', a0 - .16, a1 + .16, .75, .9, .74)
        b('cal-ocre', a0, a1, 10.3, 10.42, .42)
    # Paño central: arco ciego que contiene portada, nichos y ventana
    pared(F, 'cal', C - 4.4, C + 4.4, -1, 10.8, [(C, 3.75, -.9, 6.75, 1)], .56 if cerca else .35, 'cal', .2)
    if cerca: F.anillo('cal', C, 6.75, 3.75, .32, .27)
    d0 = -.15
    if cerca:
        for z0, z1, zb, zi, a in ((-.9, 6.6, 2.3, 3.75, 3.05), (6.6, 10.6, 7.3, 8.75, 2.25)): pared(F, 'cal', C - 3.76, C + 3.76, z0, z1, [(C + x * a, .3, zb, zi, 1) for x in (-1, 1)], .2, 'cal', d0)
    pared(F, 'cal', C - 2.3, C + 2.3, -.5, 5.5, [(C, 1.35, 0, 3.15, 1)], .46, 'madera', .35)
    for y, o in ((-2.3, 0), (2.3, 1)): p = [F.g(C + y, d0, -.5), F.g(C + y, .35, -.5), F.g(C + y, .35, 5.5), F.g(C + y, d0, 5.5)]; M.cara('cal', p[::-1] if o else p)
    r('sombra', C - .62, C + .62, 0, 2.55, -.07); F.anillo('cal-ocre', C, 3.15, 1.35, .1, .4); cerca and F.anillo('cal-ocre', C, 3.15, 1.78, .14, .43)
    for y in (-1, 1): b('cal-ocre', *sorted((C + y * 1.35, C + y * 2.36)), 2.85, 3.15, .5); b('cal-ocre', *sorted((C + y * 1.35, C + y * 2.4)), -1, .35, .5)
    if cerca:
        for z in (2.8, 3.3, 3.8): w = 1.3 if z < 3.2 else math.sqrt(1.35 ** 2 - (z - 3.1) ** 2); r('sombra', C - w, C + w, z, z + .06, -.075)
        for i in range(9): b('cal', C - 2.05 + i * .46, C - 1.83 + i * .46, 5.62, 5.85, .47)
        for i in range(22): b('cal-ocre', C - 2.4 + i * .22, C - 2.28 + i * .22, 6.02, 6.14, .72)
    b('cal', C - 2.3, C + 2.3, 5.5, 5.98, .4); b('cal-ocre', C - 2.36, C + 2.36, 5.46, 5.56, .5); moldura(C - 2.3, C + 2.3, 5.98, .62, .35, .45)
    b('cal', C - 1.15, C + 1.15, 6.6, 7.55, .1, d0); moldura(C - 1.15, C + 1.15, 7.55, .32, .1, .18); r('madera', C - .5, C + .5, 8.0, 9.35, d0 + .03); cerca and reticula(F, 'sombra', C, .5, 8.0, 9.35, 2, 4, d0 + .05)
    for y in (-1, 1): b('cal', *sorted((C + y * .5, C + y * 1.0)), 7.87, 9.6, .12, d0); b('cal-ocre', *sorted((C + y * .5, C + y * 1.05)), 9.15, 9.3, .17, d0)
    b('cal', C - .5, C + .5, 9.35, 9.6, .12, d0); moldura(C - 1.0, C + 1.0, 9.6, .3, .12, .16)
    # Entablamento, frontón y cruz de piedra
    W0, W1 = C - 6.33, C + 6.33
    for i, (z0, z1, d) in enumerate(((10.8, 10.98, .5), (10.98, 11.2, .62), (11.2, 11.4, .85))): b('cal-ocre', W0, W1, z0, z1, d)
    if cerca:
        for i in range(42): b('cal-ocre', W0 + .1 + i * .3, W0 + .24 + i * .3, 11.02, 11.18, .74, .62)
    zf, za = 11.85, 14.75
    M.prisma('cal', [m(W0, -.25), m(W1, -.25), m(W1, .3), m(W0, .3)], 11.4, zf)
    for k, d in ((1, .25), (-1, -.3)): p = [F.g(W0, d, zf), F.g(W1, d, zf), F.g(C, d, za)]; M.cara('cal', p if k > 0 else p[::-1])
    for x in (-1, 1):
        for d, t0, t1 in ((.45, -.05, .16), (.72, .16, .36)):
            A, B = (C + x * 6.45, zf), (C, za); P = [[F.g(s, e, z + t) for s, z in (A, B)] for e, t in ((d, t0), (d, t1), (-.35, t1), (-.35, t0))]
            for i in range(4): p = [P[i][0], P[i][1], P[(i + 1) % 4][1], P[(i + 1) % 4][0]]; M.cara('cal-ocre', p[::-1] if x > 0 else p)
            p = [P[i][0] for i in range(4)]; M.cara('cal-ocre', p[::-1] if x > 0 else p)
    if cerca:
        F.plano('cal-blanca', [(C - .55, 12.55), (C - .4, 12.35), (C + .4, 12.35), (C + .55, 12.55), (C + .5, 13.35), (C + .2, 13.6), (C - .2, 13.6), (C - .5, 13.35)], .3)
        F.anillo('cal-blanca', C, 12.95, .3, .12, .4, 0, 6.2832); b('cal-blanca', C - .62, C + .62, 13.3, 13.5, .37); b('cal-blanca', C - .14, C + .14, 12.7, 13.2, .42); b('cal-ocre', C - .66, C + .66, 12.2, 12.32, .36)
    for w, z0, z1 in ((.95, 14.7, 15.15), (.62, 15.15, 15.7), (.75, 15.7, 15.85)): b('cal-ocre' if w == .75 else 'cal', C - w, C + w, z0, z1, .5 if w < .9 else .4, -.3)
    b('cal-ocre', C - .09, C + .09, 15.85, 17.5, .19, .01); b('cal-ocre', C - .52, C + .52, 16.75, 16.93, .185, .015)
    for s, z in ((C - .52, 16.84), (C + .52, 16.84), (C, 17.5)): b('cal-ocre', s - .13, s + .13, z - .12, z + .12, .21, -.01)
    # Cuerpos de Catastro
    V, V2 = 28.2, 44.2
    O = Muro(M, m(0, V2), m(0, 0), S); o0 = V2 - TV; ej = [V2 - v for v in (25, 19.5, 14, 8.5)]
    pared(O, 'cal', V2 - V, o0, -3, 9.05, [(s, .75, 5.6, 7.1, .35) for s in ej], .5, 'madera'); pared(O, 'cal', o0, V2, -3, 8.1, [(V2 - 2.6, .62, 4.0, 5.35, .35)], .5, 'madera')
    O.rect('cal', 0, V2 - V, -3, 10.6, 0); O.bloque('cal-ocre', o0, V2 - .02, 6.35, 6.45, .05); O.bloque('piedra', 0, V2 - .03, -3, .1, .05); b('piedra', .02, 4.6, -3, -.02, .5)
    for z, x in ((8.55, .12), (8.72, .24)): O.bloque('cal-ocre', V2 - V, o0, z, z + .18, x)
    E = Muro(M, m(22, 0), m(22, V), S); E.rect('cal', 0, V, -3, 9.05, 0); N = Muro(M, m(22, V), m(0, V), S); N.rect('cal', 0, 22, -3, 9.05, 0)
    N = Muro(M, m(17, V2), m(0, V2), S); N.rect('cal', 0, 17, -3, 10.6, 0); E = Muro(M, m(17, V), m(17, V2), S); E.rect('cal', 0, V2 - V, -3, 10.6, 0); K = Muro(M, m(0, V), m(17, V), S); K.rect('cal', 0, 17, 9, 10.6, 0)
    techo(M, m, 0, 22, .3, V, 9.0, .42, .5, 1, 1) if False else None
    z, p = 9.02, .42                                       # nave a dos aguas entre el frontón y el presbiterio
    for s in (0, 1):
        u, e = (0, -.5) if s == 0 else (22, 22.5); q = [c3(e, TV, z - .5 * p), c3(e, V, z - .5 * p), c3(C, V, z + 11 * p), c3(C, TV, z + 11 * p)]
        M.cara('teja', q[::-1] if s == 0 else q); k = [c3(e, TV, z - .5 * p - .14), c3(e, V, z - .5 * p - .14), c3(u, V, z - .14), c3(u, TV, z - .14)]; M.cara('madera', k if s == 0 else k[::-1])
        l = [k[0], k[1], q[1], q[0]]; M.cara('teja', l[::-1] if s == 0 else l); a = T if s == 0 else 22 - T
        q = [c3(a, .3, z + T * p), c3(a, TV, z + T * p), c3(C, TV, z + 11 * p), c3(C, .3, z + 11 * p)]; M.cara('teja', q[::-1] if s == 0 else q)
    w = Muro(M, m(22, V), m(0, V), S); w.plano('cal', [(0, 9), (22, 9), (11, z + 11 * p)], .02)
    techo(M, m, 0, 17, V, V2, 10.55, .42, .5, 1, 1)
    if cerca: cobijas(O, 'teja', z, .5, V2 - V, o0, p, .44, 1.0)
    for u0 in (0, 22 - T): campanario(M, u0, S, cerca, u0)
    return M
