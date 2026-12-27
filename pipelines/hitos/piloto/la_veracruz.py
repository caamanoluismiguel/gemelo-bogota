"""Iglesia de La Veracruz, carrera 7 con calle 16. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion
from palacio_san_francisco import pared
from casa_moneda import techo, canes, cobijas, faldon, liston
from bordadita import figura

PROCEDENCIA = ('MEDIDO: planta de la nave, 36,7 m sobre la carrera 7, y recinto de la torre, Catastro Bogotá (607524, 607526). '
               'DEDUCIDO: fachada de la calle 16 (portada, hornacina, ventana, escudo), torre y todas las alturas (alero 11 m, caballete 15 m, chapitel 24,3 m) por ajuste de cámara a "BOG Iglesia de la Veracruz" con el largo de Catastro; frente de 14,2 m estimado en esa foto y en "IglesiaVeracruz"; ventanas y portada lateral en "Iglesi de veracruz" (Commons). '
               'SUPUESTO: dos ventanas laterales que tapa el árbol, costado occidental y cuerpos bajos de atrás. No se modelan placas, reja del jardín ni árboles.')
HUELLAS = [607524, 607526]
FOTOS = ['BOG Iglesia de la Veracruz.JPG', 'IglesiaVeracruz.jpg', 'Iglesia de la Veracruz..jpg', 'Iglesi de veracruz.JPG', 'Bogotá Escultura iglesia La Veracru Bogotá.JPG']
ORIGEN = (-74.07292, 4.60236)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 26.0, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((244, 243, 238), .95, 0), 'cal-sombra': ((222, 220, 212), .95, 0), 'sillar': ((208, 172, 116), .9, 0), 'sillar-claro': ((222, 196, 150), .9, 0), 'piedra': ((196, 184, 162), .9, 0), 'piedra-gris': ((150, 146, 136), .95, 0),
           'teja': ((146, 84, 62), .95, 0), 'madera': ((40, 34, 32), .8, 0), 'vidrio': ((50, 54, 60), .3, 0), 'hierro': ((26, 26, 28), .6, .4)}
m = Marco(0, 0, -30); X = Malla('x'); F0 = Muro(X, m(-6.3, 24.15), m(-20.5, 24.15)); L = F0.L; D = 36.7; A, C = 6.9, 6.05; H, HP = 11.0, 15.0
c3 = lambda s, d, z: (*F0.l.p(s, d), z)
CAMARAS = [(c3(-17.5, 22, 1.5), c3(2.6, 0, 9.6), 32), (c3(-34, 38, 38), c3(4, -14, 6), 40), (c3(-1.2, 10.5, 1.6), c3(5.6, 0, 6.0), 30)]
SOL = 118
Y = 'sillar'


def portada(M, F, cerca, c=C, e=1.0):
    b = F.bloque
    for x in (-1, 1):
        q = lambda a, f: sorted((c + x * a, c + x * f)); b(Y, *q(2.05, 3.0), 0, 5.8, .28); b(Y, *q(1.57, 2.05), 0, 3.4, .12); b('sillar-claro', *q(1.5, 2.1), 3.4, 3.55, .24); cerca and [b(Y, *q(2.0, 3.06), -.6, .95, .34), b('sillar-claro', *q(1.5, 2.1), 3.55, 3.64, .3)]
    F.anillo('sillar-claro', c, 3.5, 1.56, .3, .16); F.plano(Y, [(c + 1.56 * math.cos(math.pi * i / F.seg), 3.5 + 1.56 * math.sin(math.pi * i / F.seg)) for i in range(F.seg, -1, -1)] + [(c + 2.05, 3.5), (c + 2.05, 5.8), (c - 2.05, 5.8), (c - 2.05, 3.5)], .12)
    b('piedra-gris', c - 3.12, c + 3.12, 5.8, 5.98, .42); b(Y, c - 2.98, c + 2.98, 5.98, 6.82, .27)
    for i, d in enumerate((.36, .46, .6, .74)) if cerca else ((1, .7),): b(Y if i < 3 else 'piedra-gris', c - 2.98 - (d - .27), c + 2.98 + (d - .27), 6.82 + i * .12, 6.94 + i * .12, d)
    for x in (-1, 1):                                        # pirámides con bola
        s = c + x * 2.85; u, v = F.l.p(s, .4); g = math.radians(-30) + math.pi / 4; revolucion(M, 'sillar-claro', u, v, [(.44, 7.28), (.44, 7.4), (.4, 7.45), (.1, 8.4)], 4, g); revolucion(M, 'sillar-claro', u, v, [(.05, 8.38), (.14, 8.48), (.14, 8.6), (0, 8.7)], 6 if cerca else 3) if cerca else None
    # Hornacina con la imagen
    r = .87
    for x in (-1, 1): b(Y, *sorted((c + x * r, c + x * (r + .4))), 7.9, 10.0, .16); cerca and F.plano(Y, [(c + x * r, 7.3), (c + x * 1.62, 7.3), (c + x * 1.58, 7.7), (c + x * 1.32, 8.1), (c + x * r, 8.1)][::x], .18)
    b('sillar-claro', c - 1.7, c + 1.7, 7.28, 7.62, .3); b('sillar-claro', c - 1.4, c + 1.4, 7.62, 7.9, .24); F.anillo(Y, c, 10.0, r, .4, .16, k=.72); u, v = F.l.p(c, -.2); figura(M, u, v, 7.9, 2.05, 10 if cerca else 4, 'piedra')
    if cerca:
        a, z = F.g(c - .32, .12, 8.3), F.g(c - .12, .02, 9.75); barra(M, 'piedra', a, z, .05, 4); barra(M, 'piedra', F.g(c - .5, .06, 9.2), F.g(c + .16, .06, 9.32), .05, 4); revolucion(M, 'piedra', u, v, [(.13, 9.86), (.17, 10.02), (.12, 10.0)], 8)
        F.rect('hierro', c - .015, c + .015, 0, 5.0, -.58)
        for z in (.5, 1.3, 2.1, 2.9, 3.7, 4.4):
            w = 1.5 if z < 3.5 else math.sqrt(1.5 ** 2 - (z - 3.5) ** 2); F.rect('hierro', c - w, c + w, z, z + .05, -.57); [F.plano('hierro', [(s, z - .03), (s + .05, z + .025), (s, z + .08), (s - .05, z + .025)], -.54) for s in (c - w + .15 + i * (2 * w - .3) / 7 for i in range(8))]


def torre(M, S, cerca):
    s0, d0, w = 1.0, -1.4, 4.2; P = [(s0, d0), (s0 + w, d0), (s0 + w, d0 - w), (s0, d0 - w)]; sc, dc = s0 + w / 2, d0 - w / 2; k = 'cal'
    for i in range(4):
        W = Muro(M, F0.l.p(*P[i]), F0.l.p(*P[(i + 1) % 4]), S); b = W.bloque; c = w / 2; W.rect(k, 0, w, 10.5, 15.6, 0)
        pared(W, k, 0, w, 15.6, 19.0, [(c, .66, 15.8, 17.2, 1)], .55, 'madera')
        b('cal-sombra', 0, w + .16, 15.42, 15.62, .16); b('cal-sombra', 0, w + .14, 18.3, 18.45, .14)
        for x in (-1, 1) if cerca else (): b(k, *sorted((c + x * .62, c + x * 1.02)), 17.06, 17.2, .2); cerca and b(k, *sorted((c + x * .68, c + x * .95)), 15.62, 17.06, .07)
        W.anillo(k, c, 17.2, .7, .26, .1); cerca and W.anillo('cal-sombra', c, 17.2, .94, .1, .17)
        for z, h, d in ((19.0, .12, .12), (19.12, .16, .2), (19.28, .14, .34), (19.42, .12, .48)) if cerca else ((19.0, .54, .4),): b(k if d < .3 else 'cal-sombra', 0, w + d, z, z + h, d)
        if cerca: [W.plano('cal-sombra', [(s, 18.88), (s + .16, 18.88), (s + .08, 19.0)], .04) for s in (.05 + .19 * i for i in range(22))]
    M.cara('cal-sombra', [c3(s0 - .4, d0 + .4, 19.55), c3(s0 - .4, d0 - w - .4, 19.55), c3(s0 + w + .4, d0 - w - .4, 19.55), c3(s0 + w + .4, d0 + .4, 19.55)])
    g = math.radians(-30)
    for x in (-1, 1):
        for y in (-1, 1):
            cs, cd = sc + x * (w / 2 - .1), dc + y * (w / 2 - .1); q = lambda h: [F0.l.p(cs - h, cd + h), F0.l.p(cs + h, cd + h), F0.l.p(cs + h, cd - h), F0.l.p(cs - h, cd - h)]; u, v = F0.l.p(cs, cd); M.prisma(k, q(.38), 19.5, 20.1)
            revolucion(M, 'cal-sombra', u, v, [(.64, 20.08), (.64, 20.2), (.4, 20.24), (.36, 20.4), (.5, 20.5), (.09, 21.3)] if cerca else [(.6, 20.1), (.08, 21.3)], 4, g + math.pi / 4); cerca and revolucion(M, 'cal-sombra', u, v, [(.05, 21.28), (.12, 21.36), (.12, 21.46), (0, 21.54)], 6)
    u, v = F0.l.p(sc, dc); a = g + math.pi / 8; revolucion(M, k, u, v, [(1.75, 19.5), (1.75, 20.05)], 8, a); T = [(2.02, 19.98), (1.5, 20.75), (.95, 22.0), (.42, 23.6), (.2, 24.2)]
    revolucion(M, 'madera', u, v, [(1.7, 20.0), (2.0, 19.93)], 8, a); revolucion(M, 'teja', u, v, [(2.0, 19.9)] + T + [(0, 24.25)], 8, a)
    if cerca:                                                # canales de teja del chapitel
        for i in range(32): t = a + math.pi / 16 * i; f = math.cos(math.pi / 8) / math.cos((t - a) % (math.pi / 4) - math.pi / 8); [barra(M, 'teja', (u + r * f * math.cos(t), v + r * f * math.sin(t), z), (u + r1 * f * math.cos(t), v + r1 * f * math.sin(t), z1), .055, 3) for (r, z), (r1, z1) in (zip(T, T[1:]) if i % 2 == 0 else zip(T[:2], T[1:3]))]
    revolucion(M, 'piedra-gris', u, v, [(.24, 24.15), (.26, 24.3), (.12, 24.42), (0, 24.45)], 6 if cerca else 3)
    barra(M, 'hierro', (u, v, 24.4), (u, v, 26.0), .05, 4); barra(M, 'hierro', c3(sc - .5, dc, 25.45), c3(sc + .5, dc, 25.45), .05, 4)
    if cerca:
        for p, r in ((c3(sc - .5, dc, 25.45), .1), (c3(sc + .5, dc, 25.45), .1), ((u, v, 25.95), .1), ((u, v, 25.45), .16)): revolucion(M, 'hierro', p[0], p[1], [(0, p[2] - r), (r, p[2]), (0, p[2] + r)], 6)
        for i in (0, 3): x = F0.l.p(sc, d0 - .5) if i == 0 else F0.l.p(s0 + .5, dc); revolucion(M, 'piedra-gris', *x, [(.42, 16.0), (.34, 16.12), (.24, 16.6), (0, 16.8)], 8)


def hacer(cerca=True):
    M = Malla('la-veracruz'); S = 10 if cerca else 4; F = Muro(M, F0.l.p(0, 0), F0.l.p(L, 0), S); b = F.bloque; k = 'cal'
    pared(F, k, 0, 9.2, -3, 7.0, [(C, 1.56, 0, 3.5, 1)], .6, 'madera'); pared(F, k, 0, 9.2, 7.0, H, [(C, .87, 7.9, 10.0, .72)], .75, 'sillar-claro')
    pared(F, k, 9.2, L, -3, H, [(12.0, .5, 6.95, 8.35, .3)], .32, 'vidrio'); F.plano(k, [(0, H), (L, H), (A, HP)], 0)
    for a, e in ((0, C - 3.06), (C + 3.06, L)): b(Y, a, e, -3, 1.15, .06)
    b(k, 11.35, 12.65, 6.78, 6.95, .16); b('sillar-claro', 11.2, 12.0, 2.9, 4.5, .08)
    portada(M, F, cerca)
    if cerca:
        [F.rect('hierro', 11.5 + i * .25, 11.53 + i * .25, 6.95, 8.45, -.26) for i in range(1, 4)]; [F.rect('hierro', 11.5, 12.5, 7.2 + i * .35, 7.23 + i * .35, -.25) for i in range(4)]
        F.plano('piedra-gris', [(11.35, 3.4), (11.6, 3.1), (11.85, 3.4), (11.9, 4.0), (11.6, 4.3), (11.3, 4.0)], .14)
        z = 5.85; barra(M, 'hierro', F.g(9.9, .02, z), F.g(9.9, .75, z), .025, 3); u, v = F.l.p(9.9, .72); revolucion(M, 'hierro', u, v, [(.03, z), (.17, z - .3), (.18, z - .34)], 6); revolucion(M, 'vidrio', u, v, [(.09, z - .8), (.15, z - .34)], 6); revolucion(M, 'hierro', u, v, [(0, z - .95), (.05, z - .88), (.1, z - .8)], 6)
    # Costado de la carrera 7: ventanas abocinadas, ventana baja y portada lateral
    E = Muro(M, F.l.p(0, -D), F.l.p(0, 0), S); s_ = lambda d: D - d; alt = [s_(x) for x in (6.3, 14.0, 21.0, 28.6, 34.0)]; PL = s_(23.6)
    pared(E, k, 0, D, 5.8 + .6, H, [(s, 1.05, 6.9, 9.2, .45) for s in alt], .5, 'vidrio'); E.rect(k, 0, D, -3, 6.4, 0); E.bloque(Y, 0, PL - 2.2, -3, 1.15, .06); E.bloque(Y, PL + 2.2, D + .06, -3, 1.15, .06)
    E.rect('madera', s_(2.9), s_(1.9), 4.2, 5.6, .03); E.bloque(k, s_(3.05), s_(1.75), 4.03, 4.2, .15)
    for s in alt: E.bloque(k, s - 1.25, s + 1.25, 6.72, 6.9, .15); cerca and [E.rect('hierro', s - .02 + x, s + .02 + x, 6.9, 9.5, -.44) for x in (-.55, 0, .55)]; cerca and [E.rect('hierro', s - 1.05, s + 1.05, z, z + .04, -.43) for z in (7.8, 8.4, 9.0)]
    E.rect('madera', PL - 1.1, PL + 1.1, 0, 3.7, .04)
    for x in (-1, 1): E.bloque(Y, *sorted((PL + x * 1.1, PL + x * 1.95)), 0, 3.7, .25)
    E.bloque(Y, PL - 1.95, PL + 1.95, 3.7, 5.4, .24); E.bloque('piedra-gris', PL - 2.05, PL + 2.05, 4.3, 4.42, .34); E.bloque('piedra-gris', PL - 2.2, PL + 2.2, 5.4, 5.6, .5)
    if cerca: [liston(E, 'hierro', s_(2.9) + i * .2, s_(2.9) + i * .2 + .03, 4.2, 5.6, .08, .03) for i in range(6)]
    for p, q in (((L, 0), (L, -D)), ((L, -D), (0, -D))): W = Muro(M, F.l.p(*p), F.l.p(*q), S); W.rect(k, 0, W.L, -3, H, 0); p[1] < -1 and W.plano(k, [(0, H), (W.L, H), (W.L - A, HP)], 0)
    # Cubierta a dos aguas, canes oscuros bajo el alero y en el piñón
    K = lambda s, d: F.l.p(s, d); pe = (HP - H) / A; pw = (HP - H) / (L - A); z = .3; e = .85; f = .75
    faldon(M, K, [(-e, f, H - e * pe + z), (-e, -D - .3, H - e * pe + z), (A, -D - .3, HP + z), (A, f, HP + z)], 'teja', 'madera'); faldon(M, K, [(L + e, f, H - e * pw + z), (L + e, -D - .3, H - e * pw + z), (A, -D - .3, HP + z), (A, f, HP + z)], 'teja', 'madera')
    if cerca:
        canes(E, 'madera', H + z, e - .05, .8, 0, D, pe, .24); cobijas(E, 'teja', H + z, e, 0, D, pe, .5, 1.0); E.bloque(k, 0, D, H - .55, H - .4, .1); E.bloque(k, 0, D, H - .4, H - .25, .2)
        for a, q0, q1, n in ((-1, 0, A, 9), (1, A, L, 9)):
            for i in range(n):
                s = q0 + (i + .5) * (q1 - q0) / n; h = H + (s * pe if a < 0 else (L - s) * pw) + .1; F.bloque('madera', s - .1, s + .1, h - .3, h, .62)
            for i in range(16): s = q0 + (i + .5) * (q1 - q0) / 16; h = H + (s * pe if a < 0 else (L - s) * pw) + z; revolucion(M, 'teja', *F.l.p(s, f - .02), [(.12, h - .1), (.1, h + .07), (0, h + .1)], 5)
        barra(M, 'madera', F.g(-.7, .15, H - .35), F.g(1.0, 1.0, H - .35), .13, 4); barra(M, 'madera', F.g(-.5, 1.2, H - .2), F.g(1.2, .2, H - .2), .13, 4)
        for a, w in ((-1, 0), (1, L)): [F.plano('cal-sombra', p, .12) for p in ([(0, H - .5), (A, HP - .5), (A, HP - .25), (0, H - .25)] if a < 0 else [(A, HP - .5), (L, H - .5), (L, H - .25), (A, HP - .25)],)]
    barra(M, 'teja', F.g(A, f, HP + z), F.g(A, -D - .3, HP + z), .16, 5 if cerca else 3)
    # Cuerpos bajos del occidente
    J = lambda u, v: m(u, v)
    for u0, u1, v0, v1, h in ((-23.2, -20.4, 7.5, 24.0, 7.0), (-32.6, -20.4, -7.0, 6.8, 6.4)): M.prisma(k, m.rect(u0, u1, v0, v1), -3, h); techo(M, J, u0, u1 - .1, v0, v1, h + .1, .4, .5, 1, 1)
    torre(M, S, cerca)
    return M
