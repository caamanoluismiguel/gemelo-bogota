"""San Bernardino de Bosa. Planta: Catastro. Fachada y espadaña: fotos de la Alcaldía de Bogotá y Visit Bogotá (solo referencia de forma)."""
import math
from piezas import Malla, Muro, Marco, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta de nave, capillas, sacristía y casa cural, y ancho de nave de 11,5 m, Catastro Bogotá (UAECD, CC BY 4.0), construcción 1829593; el templo se ubicó con OpenStreetMap (Parroquia de San Bernardino). '
               'DEDUCIDO: espadaña de 4 m y tres cuerpos, alero, puerta, nicho y alturas por proporción con el ancho de la nave en la foto de https://bogota.gov.co/mi-ciudad/localidades/bosa/historia-de-la-iglesia-de-san-bernardino-en-bosa y en la de la plaza de https://visitbogota.co/en/what-to-do-in-bogota/culture/foundational-square-bosa ; forma de los techos en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: grueso de la espadaña, alturas de capillas, sacristía y casa cural, y muros laterales y posterior sin vanos, que no se ven en las fotos.')
HUELLAS = [1829593]
FOTOS = []                                              # las de Commons de la carpeta no muestran el templo
ORIGEN = (-74.1853, 4.6093)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.9, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((238, 237, 234), .95, 0), 'teja': ((166, 98, 72), .95, 0), 'teja-oscura': ((112, 66, 52), .95, 0), 'madera': ((66, 52, 46), .9, 0), 'hueco': ((34, 32, 34), .9, 0),
           'piedra': ((160, 134, 102), .95, 0), 'piedra-parda': ((86, 54, 46), .95, 0), 'hierro': ((36, 38, 38), .6, .4), 'bronce': ((52, 68, 60), .6, .5), 'madera-verde': ((30, 52, 48), .8, 0)}
m = Marco(103.7, 24.8, -58.5)                           # u hacia el fondo de la nave (suroriente), v hacia el nororiente
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-21, 6.5, 1.8), c3(0, 7.6, 6.3), 28), (c3(-36, -32, 40), c3(18, -5, 0), 32), (c3(-13, 9, 5), c3(0, 11.5, 8.6), 34)]
SOL = 215


def hacer(cerca=True):
    M = Malla('bosa'); seg = 10 if cerca else 5

    def agua(p, fondo='madera'):
        """Faldón de teja en (u, v, z) con los dos primeros puntos en el alero: cara, canto, cielo raso y canales."""
        a, b, c = p[:3]
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0: p = [p[1], p[0]] + p[2:][::-1]
        M.cara('teja', [c3(*q) for q in p]); M.cara(fondo, [c3(x, y, z - .2) for x, y, z in p[::-1]])
        for q, r in zip(p, p[1:] + p[:1]): M.cara('teja-oscura', [c3(q[0], q[1], q[2] - .2), c3(r[0], r[1], r[2] - .2), c3(*r), c3(*q)])
        if cerca and len(p) == 4:
            a, b, c, d = p; n = int(math.dist(a, b) / .8); L = lambda s, t, k, h: tuple(s[i] + (t[i] - s[i]) * k + (h if i == 2 else 0) for i in range(3))
            for i in range(1, n): k0, k1 = i / n - .11 / n, i / n + .11 / n; M.cara('teja-oscura', [c3(*L(a, b, k0, .04)), c3(*L(a, b, k1, .04)), c3(*L(d, c, k1, .04)), c3(*L(d, c, k0, .04))])

    def casa(u0, u1, v0, v1, z, h, eje='u', e=.45):
        """Cuerpo de cal con techo a dos aguas y hastiales."""
        k = h / (((v1 - v0) if eje == 'u' else (u1 - u0)) / 2); lo = z - e * k
        if eje == 'u':
            c = (v0 + v1) / 2; G = [((u1, v0), (u1, v1), (u1, c)), ((u0, v1), (u0, v0), (u0, c))]
            A = [[(u0 - .3, v0 - e, lo), (u1 + .3, v0 - e, lo), (u1 + .3, c, z + h), (u0 - .3, c, z + h)], [(u1 + .3, v1 + e, lo), (u0 - .3, v1 + e, lo), (u0 - .3, c, z + h), (u1 + .3, c, z + h)]]
        else:
            c = (u0 + u1) / 2; G = [((u0, v0), (u1, v0), (c, v0)), ((u1, v1), (u0, v1), (c, v1))]
            A = [[(u0 - e, v1 + .3, lo), (u0 - e, v0 - .3, lo), (c, v0 - .3, z + h), (c, v1 + .3, z + h)], [(u1 + e, v0 - .3, lo), (u1 + e, v1 + .3, lo), (c, v1 + .3, z + h), (c, v0 - .3, z + h)]]
        M.prisma('cal', m.rect(u0, u1, v0, v1), -3, z - .22)
        for a, b, p in G: M.cara('cal', [c3(*a, z - .22), c3(*b, z - .22), c3(*p, z + h - .22)])
        for f in A: agua(f)
    # Nave con alero hondo sobre el atrio, presbiterio más alto, capillas y sacristía
    V, C, ZA, ZC, F = 11.5, 5.75, 5.2, 9.4, 1.7; k = (ZC - ZA) / C; e = .55
    M.prisma('cal', m.rect(F, 34, 0, V), -3, ZA - .2)
    M.cara('cal', [c3(F, V, ZA - .2), c3(F, 0, ZA - .2), c3(F, C, ZC - .2)])
    for v0, v1 in ((0, .8), (V - .5, V)): M.prisma('cal', m.rect(0, F, v0, v1), -3, ZA - (.2 if v0 else .2)); M.prisma('piedra-parda', m.rect(-.04, F, v0 - .04, v1 + (.04 if v0 < 1 else 0)), -3, .45)
    agua([(-.1, -e, ZA - e * k), (34, -e, ZA - e * k), (34, C, ZC), (-.1, C, ZC)]); agua([(34, V + e, ZA - e * k), (1.45, V + e, ZA - e * k), (1.45, C, ZC), (34, C, ZC)])
    agua([(1.45, V, ZA), (-.1, V, ZA), (-.1, C, ZC), (1.45, C, ZC)])
    barra(M, 'teja', c3(-.1, C, ZC + .02), c3(34, C, ZC + .02), .17)
    casa(33.7, 50.2, .2, V, 5.7, 4.3)
    casa(16.2, 22.8, V - .2, 18.2, 4.0, 2.2, 'v'); casa(17.2, 23.7, -7.4, .2, 3.6, 1.6, 'v', .3)
    M.prisma('cal', m.rect(23.7, 46.5, -4.3, .1), -3, 3.3); agua([(23.7, -4.7, 3.2), (46.7, -4.7, 3.2), (46.7, 0, 4.75), (23.7, 0, 4.75)])
    for u, s in ((46.5, 1), (23.72, -1)): f = [c3(u, -4.3, 3.3), c3(u, 0, 3.3), c3(u, 0, 4.55)]; M.cara('cal', f if s > 0 else f[::-1])
    # Casa cural sobre la plaza
    casa(.1, 7.1, -30, -4, 3.0, 1.9, 'v'); casa(.4, 11.4, -49.1, -30, 3.0, 2.4, 'v')
    M.prisma('cal', m.rect(1.1, 4.1, -4, 0), -3, 3.2); agua([(.8, 0, 3.15), (.8, -4, 3.15), (4.2, -4, 3.8), (4.2, 0, 3.8)])
    W = Muro(M, m(1.1, 0), m(1.1, -4)); W.rect('madera-verde', .9, 3.0, 0, 2.3, .05)
    W = Muro(M, m(.1, -4), m(.1, -30)); W.rect('madera-verde', 1.5, 4.2, 0, 2.3, .05); W.rect('piedra-parda', 0, W.L, -3, .45, .02)

    # Fachada bajo el alero
    W = Muro(M, m(F, V), m(F, 0), seg); c = 5.75
    W.rect('piedra', .5, V - .8, .35, .95, .04); W.rect('piedra-parda', .5, V - .8, -3, .35, .05)
    for x in (c - 1.62, c + 1.0): W.bloque('cal', x, x + .62, 0, 2.55, .16); W.bloque('cal', x - .12, x + .74, 2.5, 2.75, .26)
    W.vano('hueco', c, 0, 2.7, 1.0, .06); W.anillo('cal', c, 2.7, 1.0, .42, .16)
    W.bloque('cal', c - 2.0, c + 2.0, 4.75, 4.9, .22); W.bloque('cal', c - 2.15, c + 2.15, 4.9, 5.05, .34)
    for x in (c - .75, c + .43): W.bloque('cal', x, x + .32, 5.05, 6.85, .14)
    W.anillo('cal', c, 6.1, .3, .13, .14); [W.bloque('cal', x, x + .13, 5.3, 6.1, .14) for x in (c - .43, c + .3)]; W.bloque('cal', c - .85, c + .85, 6.85, 7.0, .24); W.fronton('cal', 'cal', c, 7.0, .85, .6, .24, .13)
    if cerca:
        for i in range(-3, 4): W.rect('hierro', c + i * .28 - .025, c + i * .28 + .025, 0, 2.7 + math.sqrt(1 - (i * .28) ** 2), .1)
        for i in range(12):
            v = .7 + i * .93; z = ZC - .3 - abs(v - C) * k; barra(M, 'madera', c3(0, v, z), c3(F, v, z), .07)
        R = Muro(M, m(.25, V - .5), m(.25, .8)); n = int(R.L / .2)   # reja del atrio
        for i in range(n + 1):
            x = R.L * i / n
            for f in ([(x, 0), (x + .04, 0), (x + .04, 2.85), (x, 2.85)],): R.plano('hierro', f, 0); R.plano('hierro', f[::-1], -.02)
        for z in (.15, 1.75, 2.65): R.bloque('hierro', 0, R.L, z, z + .05, .02, -.03)
    # Muro del solar con dos portones y albardilla de teja
    a = 15.45; W = Muro(M, m(.1, a + 8.6), m(.1, a)); W.bloque('cal', 0, W.L, -3, 2.95, 0, -.4); W.rect('piedra-parda', 0, W.L, -3, .4, .02)
    for x0, x1 in ((.2, 3.9), (4.7, 8.1)): W.rect('madera-verde', x0, x1, .1, 2.45, .05)
    agua([(-.35, a + 8.7, 2.9), (-.35, a, 2.9), (.3, a, 3.3), (.3, a + 8.7, 3.3)]); agua([(.95, a, 2.9), (.95, a + 8.7, 2.9), (.3, a + 8.7, 3.3), (.3, a, 3.3)])

    # Espadaña de tres cuerpos, al costado nororiental
    E = Muro(M, m(0, V + 3.98), m(0, V), seg); L, D = E.L, -1.4

    def tramo(s0, s1, z0, z1, c, zi, r, D0=0, D1=D):
        """Muro con un arco abierto de lado a lado."""
        n = seg; q = [(c - r, z0)] + [(c - r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(c + r, z0)]
        f = [[(s0, z0), (c - r, z0), (c - r, z1), (s0, z1)], [(c + r, z0), (s1, z0), (s1, z1), (c + r, z1)]] + [[a, b, (b[0], z1), (a[0], z1)] for a, b in zip(q[1:], q[2:-1])]
        for x in f: E.plano('cal', x, D0); E.plano('cal', x[::-1], D1)
        for a, b in zip(q, q[1:]): M.cara('cal', [E.g(a[0], D0, a[1]), E.g(a[0], D1, a[1]), E.g(b[0], D1, b[1]), E.g(b[0], D0, b[1])])
        for s, sg in ((s0, 1), (s1, -1)):
            x = [E.g(s, D1, z0), E.g(s, D0, z0), E.g(s, D0, z1), E.g(s, D1, z1)]; M.cara('cal', x if sg > 0 else x[::-1])
        x, y, _ = E.g(c, (D0 + D1) / 2, 0); z = zi + r * .35                            # campana
        revolucion(M, 'bronce', x, y, [(r * .74, z - r * 1.9), (r * .5, z - r * 1.4), (r * .42, z - r * .6), (0, z - r * .35)], 10 if cerca else 5)
        barra(M, 'madera', E.g(c - r, (D0 + D1) / 2, z), E.g(c + r, (D0 + D1) / 2, z), .06)
    faja = lambda s0, s1, z, h, x: E.bloque('cal', s0 - x, s1 + x, z, z + h, x, D - x)
    E.bloque('cal', 0, L, -3, 6.55, 0, D); E.bloque('piedra-parda', -.02, L + .02, -3, .45, .03, D)
    faja(0, L, 6.4, .2, .14)
    A = .1; mid = L / 2
    tramo(A, mid, 6.6, 9.0, mid - .77, 8.05, .37); tramo(mid, L - A, 6.6, 9.0, mid + .77, 8.05, .37)
    for s0, s1 in ((A, mid - 1.14), (mid - .4, mid + .4), (mid + 1.14, L - A)): E.bloque('cal', s0 - .06, s1 + .06, 7.93, 8.07, .09, D - .09)
    faja(A, L - A, 9.0, .22, .14)
    B = .55; tramo(B, L - B, 9.22, 11.3, mid, 10.3, .5)
    for s0, s1 in ((B, mid - .5), (mid + .5, L - B)): E.bloque('cal', s0 - .06, s1 + .06, 10.17, 10.31, .09, D - .09)
    faja(B, L - B, 11.3, .2, .12)
    w = .93; E.bloque('cal', mid - w, mid + w, 11.5, 12.15, -.1, D + .1)
    for sg in (-1, 1):                                  # corona de lados altos y centro hundido
        q = [(mid + sg * .3, 12.15), (mid + sg * w, 12.15), (mid + sg * w, 12.55), (mid + sg * .55, 12.55)]; q = q if sg > 0 else q[::-1]
        E.plano('cal', q, -.1); E.plano('cal', q[::-1], D + .1)
        for a, b in zip(q, q[1:] + q[:1]):
            if a[1] + b[1] > 24.4: M.cara('cal', [E.g(a[0], D + .1, a[1]), E.g(b[0], D + .1, b[1]), E.g(b[0], -.1, b[1]), E.g(a[0], -.1, a[1])])
    E.anillo('cal', mid, 11.85, .24, .1, .02); E.bloque('cal', mid - .4, mid + .4, 11.5, 11.6, .02)
    for s, z, r in ((A + .22, 9.22, .24), (L - A - .22, 9.22, .24), (B + .22, 11.5, .18), (L - B - .22, 11.5, .18)):
        x, y, _ = E.g(s, D / 2, 0); revolucion(M, 'piedra-parda', x, y, [(r, z), (r * 1.1, z + r * 1.4), (r * .6, z + r * 2.3), (0, z + r * 2.6)], 7 if cerca else 4)
    x, y, _ = E.g(mid, D / 2, 0); revolucion(M, 'piedra-parda', x, y, [(.2, 12.15), (.26, 12.45), (.14, 12.75), (0, 12.8)], 7 if cerca else 4)
    P = lambda s, z: E.g(mid + s, D / 2, z); barra(M, 'hierro', P(0, 12.7), P(0, 14.5), .035)
    for a, b in (((-.4, 13.6), (.4, 13.6)), ((-.16, 14.1), (.16, 14.1))): barra(M, 'hierro', P(*a), P(*b), .03)
    for q in ([(0, 14.35), (.55, 14.8), (.42, 14.9), (.05, 14.65)], [(0, 14.35), (-.05, 14.65), (-.42, 14.9), (-.55, 14.8)]): q = [(mid + x, z) for x, z in q]; E.plano('piedra-parda', q, D / 2 + .02); E.plano('piedra-parda', q[::-1], D / 2 - .02)
    return M
