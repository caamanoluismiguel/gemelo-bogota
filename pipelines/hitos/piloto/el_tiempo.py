"""Edificio El Tiempo (Bruno Violi, 1961). Planta: Catastro. Fachada: alzados y corte de la ficha de inventario del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco, revolucion, barra

PROCEDENCIA = ('MEDIDO: planta en L y 7 pisos, Catastro Bogotá (607457, 607449). '
               'DEDUCIDO: alto de 21,7 m, cuatro filas de diez ventanas, piso retirado, terraza volada y columnas redondas, por proporción con el frente de 28,8 m en los alzados y el corte de la ficha 003110014005 del IDPC (sisbic.idpc.gov.co). '
               'SUPUESTO: frente recto (Catastro marca un quiebre de menos de medio metro), muros del patio, y que el letrero y el tablero del reloj siguen como en esas fotos de 2016 y 2017.')
HUELLAS = [607457, 607449]
FOTOS = ['Ficha de inventario IDPC 003110014005 (referencia, no Commons)']
ORIGEN = (-74.0733, 4.60108)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 21.7, 'altura_tipo': 'deducida'}
COLORES = {'piedra-clara': ((222, 206, 164), .9, 0), 'piedra-ocre': ((146, 120, 78), .9, 0), 'piedra-junta': ((160, 142, 102), .95, 0), 'concreto': ((142, 136, 122), .95, 0), 'concreto-claro': ((170, 164, 148), .95, 0),
           'vidrio': ((58, 66, 72), .15, .25), 'hierro': ((46, 44, 42), .5, .5), 'madera': ((112, 78, 44), .6, 0), 'letra': ((74, 84, 94), .45, .4), 'cal': ((214, 208, 194), .95, 0)}
A, B, C = (15.12, 4.69), (-10.42, 17.93), (-13.97, 12.48)
m = Marco(*A, math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])))      # u de oriente a occidente por la avenida Jiménez, v hacia el sur
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(49, -24, 1.7), cam(18, 0, 10), 28), (cam(52, -40, 42), cam(16, 8, 8), 34), (cam(36, -13, 1.7), cam(22, 0, 8.5), 22)]
SOL = 195
ZT, Z0, PISO, ZA, ALTO = 5.9, 8.0, 2.95, 19.8, 21.7
K = 1 / 48.72; X = lambda x: (x - 72) * K          # metros desde la esquina oriental, medidos en el alzado
VENT = [(107, 175), (247, 322), (392, 462), (533, 604), (676, 747), (817, 889), (960, 1030), (1100, 1170), (1245, 1308), (1370, 1437)]


def hacer(cerca=True):
    M = Malla('el-tiempo'); N, O = Muro(M, A, B), Muro(M, B, C); L = N.L; SEG = 16 if cerca else 7

    def rejilla(W, vs, s0, s1):
        """Retícula de piedra: ventana honda, panel claro y marcos salientes."""
        for f in range(4):
            z = Z0 + f * PISO; zt = z + PISO - .38; x = s0
            W.bloque('piedra-ocre', s0, s1, z - .17, z + .03, .42); W.bloque('piedra-ocre', s0, s1, zt + .1, z + PISO - .17, .22)
            for a, b in vs + [(s1, s1)]:
                if a - x > .12:                      # panel de piedra clara con sus juntas
                    W.bloque('piedra-clara', x, a, z + .03, zt + .1, .06)
                    for k in (1, 2) if cerca and a - x > .5 else (): zz = z + (zt - z) * k / 3; W.rect('piedra-junta', x, a, zz - .02, zz + .02, .075)
                x = b
            for a, b in vs:
                W.rect('vidrio', a, b, z, zt + .1, -.62)
                for q in ([(a, -.62, z), (a, -.62, zt), (a, .06, zt), (a, .06, z)], [(b, .06, z), (b, .06, zt), (b, -.62, zt), (b, -.62, z)], [(a, -.62, z + .03), (a, .06, z + .03), (b, .06, z + .03), (b, -.62, z + .03)], [(b, -.62, zt + .1), (b, .06, zt + .1), (a, .06, zt + .1), (a, -.62, zt + .1)]):
                    M.cara('piedra-ocre', [W.g(*p) for p in q])
                for s in (a - .13, b) if cerca else (): W.bloque('piedra-ocre', s, s + .13, z + .03, zt + .1, .34)
                if not cerca: W.rect('hierro', a, b, z + .1, z + .75, -.2); continue
                W.rect('hierro', a, a + .07, z, zt + .1, -.6); W.rect('hierro', b - .07, b, z, zt + .1, -.6); W.rect('hierro', a, b, z + 1.55, z + 1.62, -.6); W.rect('hierro', a, b, zt, zt + .1, -.6)
                n = 11
                for i in range(n + 1): s = a + .02 + (b - a - .06) * i / n; W.rect('hierro', s, s + .025, z + .1, z + .78, -.1)
                for h in (.1, .62, .78): W.bloque('hierro', a, b, z + h, z + h + .045, -.07, -.12)

    rejilla(N, [(X(a), X(b)) for a, b in VENT], X(95), X(1444))
    d = O.L; rejilla(O, [(.95, 2.25), (3.55, 4.85)], .75, d - .55)
    # Esquina de concreto a la vista, costado y remate
    for W, a, b in ((N, X(1444), L), (O, 0, .75), (N, 0, X(95)), (O, d - .55, d)): W.rect('concreto', a, b, ZT, ALTO - .3, 0)
    M.cara('concreto', [(*p, Z0 - .17) for p in (N.l.p(L, 0), N.l.p(0, 0), N.l.p(0, -1.7), N.l.p(L - 1.6, -1.7), O.l.p(d, -1.6), O.l.p(d, 0))])
    for W, a in ((N, L), (O, d)):                  # vidrio retirado del piso de la terraza y del último piso
        for z0, z1, r in ((ZT, Z0 - .15, 1.6), (ZA + .1, ALTO - .3, 2.0)):
            W.rect('vidrio', 0, a - (r if W is N else 0), z0, z1, -r)
            for i in range(int(a / 1.45) + 1): s = min(i * 1.45, a - r); W.bloque('hierro', s, s + .07, z0, z1, -r + .06, -r) if cerca else None
    P = [A, B, C, (1.79, 2.82), (-4.86, -8.0), (-9.37, -5.23), (-14.35, -8.92), (-.31, -18.32)]
    for i in range(2, len(P)):
        W = Muro(M, P[i], P[(i + 1) % len(P)]); W.rect('cal', 0, W.L, -3, ALTO - .3, 0)
        for f in range(1, 6) if W.L > 9 and i != 7 else ():      # patio
            for k in range(int(W.L // 3)): s = 1.5 + 3 * k; W.rect('vidrio', s - .7, s + .7, 3.4 * f, 3.4 * f + 1.5, .04)
    M.cara('concreto', [(*p, ZA + .08) for p in P])
    alero = [N.l.p(-.1, .55), N.l.p(L + .5, .55), O.l.p(d, .55)] + P[2:]
    M.prisma('concreto-claro', alero, ALTO - .3, ALTO, 'concreto', base=True)
    for x in (230, 513, 648, 913, 965, 1090): revolucion(M, 'concreto-claro', *N.l.p(X(x), -.75), [(.27, ZA + .1), (.27, ALTO - .28)], SEG)
    N.bloque('concreto', L - .7, L, ZA - .1, ALTO - .28, -.02, -.7)
    N.bloque('hierro', X(1200), X(1440), ZA + .15, ALTO - .35, .32, .1)       # tablero del reloj
    if cerca:
        for i in range(4):
            c = X(1225) + i * 1.27
            for j in range(5): N.rect('concreto-claro', c, c + .82, ZA + .35 + j * .27, ZA + .43 + j * .27, .34)
    letras(M, N, 'EL TIEMPO', X(973), X(1475), ALTO + .02, 1.95, cerca)

    # Terraza volada sobre columnas redondas
    V = 2.4; p = [N.l.p(-.3, V), N.l.p(L + V, V), O.l.p(d, V), O.l.p(d, -3), N.l.p(-.3, -4)]
    M.prisma('concreto-claro', p, ZT - .3, ZT, 'concreto', base=True)
    col = [X(x) for x in (100, 240, 510, 650, 935, 1080, 1350)] + [L - .4]
    for u in col:
        x, y = N.l.p(u, .0); revolucion(M, 'concreto-claro', x, y, [(.38, -3), (.38, ZT - .9)], SEG)
        w = Muro(M, N.l.p(u - .2, V - .1), N.l.p(u + .2, V - .1))               # viga que se adelgaza hacia el borde
        a, b, z0, z1, z2 = -2.2, V - .1, ZT - 1.0, ZT - .42, ZT - .29
        f = [(a, z0), (.45, z0), (b, z1), (b, z2), (a, z2)]
        for s, r in ((u - .2, 1), (u + .2, -1)): q = [N.g(s, *e) for e in f]; M.cara('concreto-claro', q if r > 0 else q[::-1])
        for e, h in zip(f, f[1:3]): M.cara('concreto-claro', [N.g(u - .2, *h), N.g(u - .2, *e), N.g(u + .2, *e), N.g(u + .2, *h)])
        N.rect('concreto-claro', u - .2, u + .2, z1, z2, b)
    for v in (.45, d - .5): x, y = O.l.p(v, -.05); revolucion(M, 'concreto-claro', x, y, [(.36, -3), (.36, ZT - .28)], SEG) if v > 1 else None
    x = [cam(-.25, -V + .12, ZT), cam(L + V - .12, -V + .12, ZT), (*O.l.p(d, V - .12), ZT)]
    for a, b in zip(x, x[1:]):
        for h in (.95, .5) if cerca else (.95,): barra(M, 'hierro', (*a[:2], ZT + h), (*b[:2], ZT + h), .05)
        n = round(math.dist(a, b) / 1.5)
        for i in range(n + 1): k = i / n; q = [a[j] + (b[j] - a[j]) * k for j in range(2)]; barra(M, 'hierro', (*q, ZT), (*q, ZT + .95), .035) if cerca or i % 3 == 0 else None

    # Primer piso: pórticos de piedra con puertas y ventanas altas
    for W, vs in ((N, [(col[i] + .5, col[i + 1] - .5) for i in range(6)] + [(col[6] + .5, L - 1.05)]), (O, [(1.1, 3.3), (3.7, d - .3)])):
        r = -.95; e0, e1 = (0, L - .95) if W is N else (.95, d); W.rect('vidrio', e0, e1, -3, ZT - .28, r - .1)
        W.bloque('piedra-ocre', e0, e1, -3, .25, r + .1, r - .1)
        for a, b in vs:
            for s in (a - .02, b - .2): W.bloque('piedra-ocre', s, s + .22, .25, 4.55, r + .3, r - .1)
            W.bloque('piedra-ocre', a, b, 4.4, 4.62, r + .32, r - .1); W.bloque('piedra-ocre', a, b, 2.75, 2.95, r + .24, r - .1)
            if not cerca: W.rect('madera', a, b, .25, 2.75, r); continue
            n = max(2, round((b - a) / .85))
            for i in range(n):
                s = a + .2 + (b - a - .4) * (i + .5) / n; w = (b - a - .4) / n * .46
                W.bloque('madera', s - w, s + w, .25, .9, r + .05, r - .1); W.rect('madera', s - w, s - w + .08, .9, 2.75, r + .02); W.rect('madera', s + w - .08, s + w, .9, 2.75, r + .02); W.rect('madera', s - w, s + w, 2.65, 2.75, r + .03)
                for j in range(4): t = s - w + 2 * w * j / 3; W.rect('hierro', t - .02, t + .02, 2.95, 4.4, r + .02)
        W.bloque('concreto', e0, e1, 4.62, ZT - .28, r + .15, r - .1)
    return M


def letras(M, W, texto, s0, s1, z, alto, cerca, d=.1, fondo=.35):
    """Letrero de la cubierta, con la letra que trae Blender."""
    import bpy
    c = bpy.data.curves.new('letras', 'FONT'); c.body = texto; c.size = 1; c.resolution_u = 2 if cerca else 1; c.offset = .035
    o = bpy.data.objects.new('letras', c); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = [v.co.copy() for v in me.vertices]; C = [list(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    x0, x1, y0, y1 = min(v.x for v in V), max(v.x for v in V), min(v.y for v in V), max(v.y for v in V); n = {}
    q = lambda v, e: W.g(s0 + (v.x - x0) / (x1 - x0) * (s1 - s0), e, z + (v.y - y0) / (y1 - y0) * alto)
    for f in C:
        k = sum(V[a].x * V[b].y - V[b].x * V[a].y for a, b in zip(f, f[1:] + f[:1])); f = f if k > 0 else f[::-1]
        M.cara('letra', [q(V[i], d) for i in f]); M.cara('letra', [q(V[i], d - fondo) for i in f[::-1]])
        for e in zip(f, f[1:] + f[:1]): n[e] = 1
    for a, b in n:
        if (b, a) not in n: M.cara('letra', [q(V[a], d), q(V[a], d - fondo), q(V[b], d - fondo), q(V[b], d)])
