"""Santuario de Nuestra Señora de la Peña, con el frente del antiguo seminario. Planta: Catastro. Fachada y cúpula leídas en las fotos."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, cupula, dos_aguas, revolucion

PROCEDENCIA = ('MEDIDO: plantas del templo, la casa cural y el seminario, Catastro Bogotá (579917 a 579920); frente del templo de 11,1 m. '
               'DEDUCIDO: torre de 15,2 m sobre la calle, molduras, puerta, ventanas, balcón cerrado, contrafuertes y cúpula, por proporción con ese frente en la foto de Commons y en las dos de la ficha 201404016001 del IDPC (sisbic.idpc.gov.co). '
               'SUPUESTO: cubiertas del seminario y de la casa cural, fachadas de atrás y escalinata de siete gradas.')
HUELLAS = [579917, 579918, 579919, 579920]
FOTOS = ['File:Iglesia de La Peña 1.jpg']
ORIGEN = (-74.06501, 4.58598)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15.2, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((240, 239, 234), .95, 0), 'cal-moldura': ((224, 222, 215), .95, 0), 'teja': ((140, 78, 56), .95, 0), 'madera': ((150, 76, 40), .6, 0), 'madera-oscura': ((104, 50, 32), .65, 0),
           'vidrio': ((44, 50, 56), .15, .2), 'vidrio-ambar': ((176, 124, 48), .3, .1), 'ladrillo': ((132, 62, 48), .9, 0), 'piedra': ((196, 180, 142), .95, 0), 'hierro': ((38, 38, 40), .5, .5)}
m = Marco(-17.23, -29.63, -31.3)           # u de izquierda a derecha por la fachada, v hacia el fondo del templo
SUELO_EN = [(-10.4, -28), (-12.8, -30), (-15.3, -28.4)]   # el atrio, al frente; los muros bajan por la ladera hacia el occidente
Q = 1.05                                   # nivel del atrio sobre la calle
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(1.5, -23, 1.7), cam(2.6, 0, 7), 34), (cam(38, -30, 26), cam(4, 11, 4), 38), (cam(17, -13, 1.7), cam(4.6, 0, 6.6), 38)]
SOL = 205


def horadado(W, mat, cont, H, d, hondo, detras=None):
    """Muro con vanos de verdad: cont y cada vano son contornos (s, z) antihorarios. H = [(contorno, material del fondo o None)]."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    anillos = [cont] + [h for h, _ in H]; P = [q for a in anillos for q in a]
    T = tessellate_polygon([[Vector((*q, 0)) for q in a] for a in anillos])
    for t in T:
        a, b, c = (P[i] for i in t); k = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(k) < 1e-6: continue
        t = [a, b, c] if k > 0 else [a, c, b]
        W.plano(mat, t, d)
        if detras is not None: W.M.cara(mat, [W.g(s, detras, z) for s, z in t[::-1]])
    for h, f in H:
        e = detras if f is None else d - hondo
        for a, b in zip(h, h[1:] + h[:1]): W.M.cara(mat, [W.g(a[0], e, a[1]), W.g(a[0], d, a[1]), W.g(b[0], d, b[1]), W.g(b[0], e, b[1])])
        if f: W.plano(f, h, e)


def arco(c, z0, zi, r, n):
    return [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def hacer(cerca=True):
    M = Malla('la-pena'); g = lambda *q: m(*q); L = 11.14; n = 8 if cerca else 3
    W = Muro(M, g(0, 0), g(L, 0), 10 if cerca else 5); z = lambda h: Q + h; PU = 6.65
    # Frente: puerta en arco y ventana alta dentro del frontón
    v1 = arco(1.42, z(2.35), z(3.75), .36, n); v2 = arco(PU, Q, z(2.95), .98, n); v3 = arco(6.75, z(5.35), z(7.0), .66, n)
    ap = [(L, z(7.2)), (6.55, z(8.95)), (3.3, z(7.68)), (3.3, z(7.2)), (0, z(7.2))]
    horadado(W, 'cal', [(0, -7), (L, -7)] + ap, [(v1, 'vidrio'), (v2, 'madera'), (v3, 'vidrio-ambar')], 0, .35)
    for a, b in ((0, PU - 1.2), (PU + 1.2, L)): W.bloque('hierro', a, b, Q, z(.3), .05)
    W.anillo('cal-moldura', PU, z(2.95), .98, .2, .1); [W.bloque('cal-moldura', *q, Q, z(2.95), .1) for q in ((PU - 1.18, PU - .98), (PU + .98, PU + 1.18))]
    W.bloque('piedra', PU - .14, PU + .14, z(4.35), z(4.55), .06)
    W.bloque('cal-moldura', 1.0, 1.85, z(2.2), z(2.35), .16); W.bloque('piedra', 1.12, 1.72, z(1.65), z(2.0), .05)
    for q in ((3.1, 4.25, 2.0, 2.7), (8.85, 9.95, 1.3, 2.5)): W.bloque('piedra', q[0], q[1], z(q[2]), z(q[3]), .06)
    if cerca:                              # tableros de la puerta y reja de las ventanas
        W.bloque('madera-oscura', PU - .98, PU + .98, z(2.75), z(2.87), -.27, -.35); W.bloque('madera-oscura', PU - .03, PU + .03, Q, z(2.75), -.27, -.35)
        for s in (-.74, .26):
            for a, b in ((.15, .75), (.9, 1.75), (1.9, 2.6)): W.bloque('madera-oscura', PU + s, PU + s + .48, z(a), z(b), -.31, -.35); W.bloque('madera', PU + s + .1, PU + s + .38, z(a + .12), z(b - .12), -.27, -.35)
        for i in range(4): s = 1.12 + .2 * i; W.rect('hierro', s - .012, s + .012, z(2.4), z(3.95), -.3)
        for i in range(6): W.rect('hierro', 1.07, 1.77, z(2.55 + .25 * i), z(2.57 + .25 * i), -.29)
        for i in range(1, 5): s = 6.09 + 1.32 * i / 5; W.rect('madera-oscura', s - .02, s + .02, z(5.4), z(7.3), -.31)
        for h in (5.95, 6.4, 6.85): W.rect('madera-oscura', 6.1, 7.4, z(h), z(h + .05), -.3)
        [W.plano('madera-oscura', [(6.75 + q * math.cos(t), z(6.95) + q * math.sin(t)) for q, t in ((.36, a), (.43, a), (.43, a + math.pi / 6), (.36, a + math.pi / 6))], -.26) for a in [math.pi * i / 6 for i in range(12)]]; W.plano('cal-moldura', [(6.6, z(6.65)), (6.9, z(6.65)), (6.85, z(7.1)), (6.75, z(7.22)), (6.65, z(7.1))], -.28)
    W.cornisa('cal-moldura', z(4.85), .34, .28, 0, L, 3 if cerca else 1)
    W.bloque('cal-moldura', 0, 5.85, z(5.3), z(5.38), .06) if cerca else None
    for c in (1.05, 2.2, 2.9, 3.75, 5.05, 5.6, 7.95, 8.5, 9.7, 10.75):
        W.bloque('cal-moldura', c - .1, c + .1, z(5.19), z(6.75), .09) if cerca else W.rect('cal-moldura', c - .1, c + .1, z(5.19), z(6.75), .06)
        if cerca: W.bloque('cal-moldura', c - .16, c + .16, z(6.6), z(6.75), .15)
    for c in (1.62, 3.32, 10.22) if cerca else (): W.anillo('cal-moldura', c, z(6.15), .3, .09, .05); [W.bloque('cal-moldura', *q, z(5.35), z(6.15), .05) for q in ((c - .39, c - .3), (c + .3, c + .39))]
    for a, b in ((0, 5.75), (7.75, L)): W.bloque('cal-moldura', a, b, z(6.95), z(7.2), .16)
    W.anillo('cal-moldura', 6.75, z(6.95), 1.05, .14, .1)
    for a, b in (((3.3, 7.68), (6.55, 8.95)), ((6.55, 8.95), (L, 7.2))):    # cornisa inclinada
        q = [(a[0], z(a[1])), (b[0], z(b[1])), (b[0], z(b[1] + .22)), (a[0], z(a[1] + .22))]; W.plano('cal-moldura', q, .28)
        for i, j in ((0, 1), (2, 3)): M.cara('cal-moldura', [W.g(q[i][0], -.5, q[i][1]), W.g(q[j][0], -.5, q[j][1]), W.g(q[j][0], .28, q[j][1]), W.g(q[i][0], .28, q[i][1])])
    W.bloque('cal', 6.1, 7.0, z(8.8), z(9.45), .15, -.7); W.bloque('cal-moldura', 5.98, 7.12, z(9.45), z(9.58), .27, -.82); W.bloque('cal', 6.3, 6.8, z(9.58), z(9.85), -.05, -.5)
    for a, b in (((6.55, 9.85), (6.55, 10.75)), ((6.27, 10.45), (6.83, 10.45))): barra(M, 'hierro', W.g(a[0], -.27, z(a[1])), W.g(b[0], -.27, z(b[1])), .035)

    # Torre con vanos de campanas abiertos
    T = 3.3; za, zb = z(7.2), z(10.75); E = [(0, 0), (T, 0), (T, T), (0, T)]
    for i in range(4):
        t = Muro(M, g(*E[i]), g(*E[(i + 1) % 4]), 8 if cerca else 4)
        horadado(t, 'cal', [(0, za - (0 if i in (0, 3) else 1)), (T, za - (0 if i in (0, 3) else 1)), (T, zb), (0, zb)], [(arco(T / 2, z(8.35), z(9.55), .42, n), None)], 0, .4, -.45)
        t.bloque('cal-moldura', 0, T, za, za + .18, .1); t.anillo('cal-moldura', T / 2, z(9.55), .42, .13, .06)
        for s in (0, T - .34): t.bloque('cal', s, s + .34, za + .18, z(10.3), .07)
        if cerca: [t.bloque('cal-moldura', s, s + .5, z(9.5), z(9.62), .12) for s in (0, T - .5)]
        if i == 3: t.rect('cal', 0, T, -7, za, .0)
    for h, h1, v in ((10.3, 10.45, .1), (10.45, 10.6, .22), (10.6, 10.75, .36)) if cerca else ((10.3, 10.75, .3),): M.prisma('cal-moldura', [g(*q) for q in ((-v, -v), (T + v, -v), (T + v, T + v), (-v, T + v))], z(h), z(h1), base=True)
    x, y = g(T / 2, T / 2); revolucion(M, 'cal', x, y, [(1.62, zb), (1.36, zb + .35), (.06, z(14.0)), (0, z(14.02))], 8, math.radians(-31.3 + 22.5))
    for u in (.12, T - .12):
        for v in (.12, T - .12): p = g(u, v); revolucion(M, 'cal', *p, [(.24, zb), (.24, zb + .45), (.3, zb + .5), (.12, zb + .6), (.16, zb + .75), (0, zb + .95)] if cerca else [(.24, zb), (0, zb + .95)], 4, math.radians(-31.3 + 45))
    barra(M, 'hierro', (x, y, z(14.0)), (x, y, z(14.9)), .03); a, b = g(T / 2 - .22, T / 2), g(T / 2 + .22, T / 2); barra(M, 'hierro', (*a, z(14.6)), (*b, z(14.6)), .03)
    revolucion(M, 'hierro', x, y, [(.36, z(8.85)), (.25, z(9.05)), (.2, z(9.5)), (0, z(9.62))], 8 if cerca else 5)

    # Nave, contrafuertes, cúpula y casa cural
    F = 29.2; D = Muro(M, g(L, 0), g(L, F)); I = Muro(M, g(0, F), g(0, T)); H = Muro(M, g(L, F), g(0, F)); ze = z(6.4)
    D.rect('cal', 0, F, -7, ze, 0); I.rect('cal', 0, I.L, -7, ze, 0); H.rect('cal', 0, L, -7, ze, 0)
    dos_aguas(M, 'teja', m, -.45, L + .45, .5, F + .4, ze - .1, 2.05, 'cal', 'v'); M.cara('madera-oscura', [(*g(*q), ze - .12) for q in ((-.45, .5), (-.45, F + .4), (L + .45, F + .4), (L + .45, .5))])
    for v in (8.6, 14.8): p = [(v, 0), (v + 1.3, 0)]; M.cara('cal', [D.g(v, 1.7, -7), D.g(v + 1.3, 1.7, -7), D.g(v + 1.3, .35, z(5.6)), D.g(v, .35, z(5.6))]); M.cara('cal', [D.g(v, 0, z(5.9)), D.g(v, .35, z(5.6)), D.g(v + 1.3, .35, z(5.6)), D.g(v + 1.3, 0, z(5.9))]); [M.cara('cal', q if k else q[::-1]) for k, s in ((0, v), (1, v + 1.3)) for q in [[D.g(s, 1.7, -7), D.g(s, 0, -7), D.g(s, 0, z(5.9)), D.g(s, .35, z(5.6))]]]
    for v, h in ((6.6, 3.6), (18.6, 3.0), (24, 3.0)): D.bloque('cal-moldura', v - .1, v + 1.2, z(h - .12), z(h + 1.6), .07); D.rect('vidrio', v, v + 1.1, z(h), z(h + 1.5), .1)
    x, y = g(L / 2, 17.6); N = 20 if cerca else 8
    revolucion(M, 'cal', x, y, [(3.35, z(6.8)), (3.35, z(8.35)), (3.5, z(8.4)), (3.5, z(8.52)), (3.2, z(8.55))], N); revolucion(M, 'teja', x, y, cupula(3.2, 2.7, z(8.55), 6 if cerca else 3, .86), N)
    revolucion(M, 'cal', x, y, [(.78, z(11.1)), (.78, z(12.1)), (.98, z(12.16))], 8); revolucion(M, 'teja', x, y, [(.98, z(12.16)), (.7, z(12.62)), (0, z(12.85))], 8); barra(M, 'hierro', (x, y, z(12.8)), (x, y, z(13.7)), .05)
    if cerca:
        for i in range(8): a = math.radians(-31.3 + 22.5 + 45 * i); p, q = [(x + .74 * math.cos(a + e), y + .74 * math.sin(a + e)) for e in (-.24, .24)]; Muro(M, p, q).rect('vidrio', 0, .35, z(11.35), z(11.95), .07)
    def cuerpo(P, h, tapa=None):
        for a, b in zip(P, P[1:] + P[:1]): Muro(M, a, b).rect('cal', 0, math.dist(a, b), -7, h, 0)
        if tapa: M.cara(tapa, [(*p, h) for p in P])
    cuerpo([g(11.6, 29.25), g(16.2, 29.3), g(16.2, 41.6), g(5.6, 41.6), g(5.6, 29.3)], z(5.2)); dos_aguas(M, 'teja', m, 5.2, 16.6, 28.9, 42, z(5.1), 2.3, 'cal', 'v')

    # Frente del seminario a la calle
    f0, f1, f2, f3, f4 = (-16.9, -28.9), (-26.06, -21.72), (-26.75, -22.61), (-36.89, -14.3), (-53.99, -.29)
    cuerpo([f0, (-4.2, -1.4), (-11.32, 4.07), (-14.46, -.66), (-48.51, 19.88), (-65.88, 14.87), (-51.3, 2.99), f4, f3, f2, f1], z(4.6), 'teja')
    for a, b, v in ((f1, f0, 7.5), (f3, f2, 8.4), (f4, f3, 8.4)):
        k = Muro(M, a, b); k.rect('cal', 0, k.L, z(4.6), z(5.3), 0); r = Marco(*a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))); e = .0 if b == f0 else .5
        dos_aguas(M, 'teja', r, -.5, k.L + e, -1.25, v, z(5.62), 1.35, 'cal'); M.cara('madera-oscura', [(*r(*q), z(5.3)) for q in ((-.5, -1.2), (-.5, v), (k.L + e, v), (k.L + e, -1.2))]); k.bloque('cal', -.5, k.L + e, z(5.28), z(5.6), 1.25, 1.1)
    k = Muro(M, f1, f0); l = k.L
    k.bloque('madera-oscura', l - 5.0, l - 1.5, z(2.35), z(4.95), .85); k.bloque('madera', l - 5.1, l - 1.4, z(2.2), z(2.38), .95); k.bloque('madera', l - 5.1, l - 1.4, z(4.9), z(5.05), .95)
    for i in range(3):
        s = l - 4.88 + 1.14 * i; k.rect('vidrio', s, s + .98, z(3.7), z(4.75), .88)
        if cerca: [k.bloque('madera', s + t - .025, s + t + .025, z(3.65), z(4.8), .92, .85) for t in (.02, .34, .66, .96)]; [k.rect('madera', s, s + .98, z(h), z(h + .04), .91) for h in (4.05, 4.4)]; [k.bloque('madera', s + t, s + t + .38, z(2.6), z(3.45), .9, .85) for t in (.05, .55)]
    for a, b, c, d in ((l - 1.15, l - .3, 3.45, 4.15), (l - 1.3, l - .25, .75, 2.0), (l - 4.4, l - 3.3, .1, 2.0)): k.bloque('madera', a - .08, b + .08, z(c - .08), z(d + .08), .06); k.rect('vidrio' if c > .5 else 'madera-oscura', a, b, z(c), z(d), .09)
    def ventana(w, a, b, c, d):
        w.bloque('madera', a - .07, b + .07, z(c - .07), z(d + .07), .05) if cerca else None; w.rect('vidrio', a, b, z(c), z(d), .08)
        if cerca: [w.rect('madera', a + (b - a) * t - .025, a + (b - a) * t + .025, z(c), z(d), .11) for t in (.33, .67)]; w.rect('madera', a, b, z((c + d) / 2 - .02), z((c + d) / 2 + .02), .11)
    for s in (.4, 1.9, 3.4): ventana(k, s, s + 1.2, 3.4, 4.45)
    ventana(k, .5, 3.6, .7, 2.3); j = Muro(M, f3, f2); ventana(j, j.L - 1.7, j.L - .5, 3.4, 4.45)
    j.bloque('piedra', j.L - 3.9, j.L - .4, Q, z(2.8), .25); j.bloque('hierro', j.L - 3.4, j.L - .9, Q, z(2.3), .3); ventana(j, j.L - 6.4, j.L - 5.4, .8, 4.2); ventana(j, 2.0, 4.6, 2.9, 4.5)

    # Atrio y escalinata de ladrillo
    N = 7 if cerca else 3; W0 = Marco(*g(0, 0), -31.3)
    for i in range(N): d = 1.3 + 2.6 * (N - 1 - i) / N; h = Q * (i + 1) / N; W.bloque('ladrillo', -.2, L + .4, -.5 if i else -7, h, d, 0)
    for a, b in ((f1, f0), (f3, f2)): t = Muro(M, a, b); t.bloque('ladrillo', 0, t.L - (.4 if b == f0 else -.6), -7, Q, 3.2)
    t = Muro(M, f1, f0); a, b = .2, t.L - .7            # reja del antejardín
    for h in (.15, 1.75): t.bloque('hierro', a, b, z(h), z(h + .05), 3.0, 2.95)
    c = int((b - a) / (.22 if cerca else 1.6))
    for i in range(c + 1): s = a + (b - a) * i / c; t.bloque('hierro', s - .015, s + .015, Q, z(1.95), 2.99, 2.96) if cerca else t.rect('hierro', s - .06, s + .06, Q, z(1.95), 2.97)
    return M
