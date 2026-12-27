"""Mezquita Abou Bakr Al-Siddiq. Planta: Catastro. Fachada, cúpula y minarete: foto de Commons e imagen satelital."""
import math
from piezas import Malla, Marco, Muro, barra, revolucion, cupula, area

PROCEDENCIA = ('MEDIDO: planta del templo, bloque saliente y cubierta liviana del oriente, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas, ventanas ojivales, portada, cornisa, cúpula, minarete y reja por proporción con el ancho de la fachada en «2017 Bogotá mezquita Central Abou Bakr Alsiddiq - calle 80 con carrera 30.jpg»; quiebre de la esquina, centro y radio de la cúpula, lugar del minarete y tres ventanas de la calle 80 en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: alto exacto del minarete, fachadas norte y oriente sin detalle porque no salen en la foto, y recorrido de la reja.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 19.6, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((236, 237, 238), .85, 0), 'cal-junta': ((206, 207, 208), .9, 0), 'piedra': ((206, 172, 112), .9, 0), 'piedra-clara': ((222, 200, 156), .9, 0), 'piedra-moldura': ((150, 138, 116), .9, 0),
           'vidrio': ((52, 104, 160), .12, .2), 'madera': ((58, 40, 32), .7, 0), 'hierro': ((34, 34, 38), .5, .5), 'metal-dorado': ((188, 172, 132), .35, .6), 'concreto': ((122, 128, 132), .95, 0)}
ORIGEN = (-74.06738, 4.67453)
HUELLAS = [489567, 489568, 489564, 489696]
FOTOS = ['File:2017 Bogotá mezquita Central Abou Bakr Alsiddiq - calle 80 con carrera 30.jpg']
PLANTA = [(-14.26, 3.82), (-10.42, -2.44), (-8.49, -1.33), (-3.9, -11.4), (.24, -15.86), (18.72, -5.88), (6.42, 15.68)]
CAMARAS = [((-14.3, -36.3, 1.7), (0.5, -4.0, 7.6), 31), ((-28, -44, 36), (2, 0, 6), 38), ((-13, -17, 1.8), (-4.5, -9, 4.6), 24)]
SOL = -48
A = 9.0                                     # alto de los muros con cornisa


def hacer(cerca=True):
    M = Malla('mezquita'); seg = 12 if cerca else 6
    M.prisma('cal', PLANTA, -3, A - .75, 'concreto')
    n = len(PLANTA); W = [Muro(M, PLANTA[i], PLANTA[(i + 1) % n], seg) for i in range(n)]

    def corre(m, z0, z1, d, d0=-.35):
        """Faja continua que dobla las esquinas sin encimarse."""
        def fuera(e):
            r = []
            for i in range(n):
                p, q, s = PLANTA[i - 1], PLANTA[i], PLANTA[(i + 1) % n]
                a, b = Muro(M, p, q).l.n, Muro(M, q, s).l.n; k = 1 + a[0] * b[0] + a[1] * b[1]
                r.append((q[0] + (a[0] + b[0]) / k * e, q[1] + (a[1] + b[1]) / k * e))
            return r
        o, i_ = fuera(d), fuera(d0)
        for i in range(n):
            j = (i + 1) % n
            M.cara(m, [(*o[i], z0), (*o[j], z0), (*o[j], z1), (*o[i], z1)]); M.cara(m, [(*o[i], z1), (*o[j], z1), (*i_[j], z1), (*i_[i], z1)]); M.cara(m, [(*i_[j], z0), (*i_[i], z0), (*i_[i], z1), (*i_[j], z1)])
            if z0 > 0: M.cara(m, [(*o[j], z0), (*o[i], z0), (*i_[i], z0), (*i_[j], z0)])
    corre('piedra', A - .85, A - .15, .16); corre('piedra-moldura', A - .15, A, .3); corre('piedra', -3, .85, .07, 0)
    if cerca:
        for z in (3.4, 6.0): corre('cal-junta', z, z + .05, .012, 0)

    def ojival(S, c, base=2.75, entera=True):
        """Ventana ojival en su paño de piedra: óculo arriba, tabletas blancas y moldura."""
        S.bloque('piedra', c - 1.32, c + 1.32, -.5, 7.85, .1)
        S.bloque('piedra-moldura', c - 1.62, c + 1.62, 7.85, 8.02, .34); S.bloque('piedra-moldura', c - 1.45, c + 1.45, 7.68, 7.85, .22)
        S.ojiva('vidrio', c, base, 4.75, .9, .13)
        S.plano('vidrio', [(c + .42 * math.cos(2 * math.pi * i / (seg * 2)), 7.0 + .42 * math.sin(2 * math.pi * i / (seg * 2))) for i in range(seg * 2)], .13)
        for x in (-1, 1):
            q = [(c + x * .72, 7.4), (c + x * .72, 6.35), (c + x * 1.2, 5.35), (c + x * 1.2, 7.4)]; q = q if x > 0 else q[::-1]
            S.plano('cal', q, .24)
            for a, b in zip(q, q[1:] + q[:1]): M.cara('cal', [S.g(a[0], .1, a[1]), S.g(b[0], .1, b[1]), S.g(b[0], .24, b[1]), S.g(a[0], .24, a[1])])
        if not cerca: return
        S.anillo('piedra-clara', c, 7.0, .42, .13, .2, 0, 2 * math.pi)
        pts = [(c + s * (2 * .9 * math.cos(math.pi / 3 * i / 6) - .9), 4.75 + 1.8 * math.sin(math.pi / 3 * i / 6)) for s, r in ((1, range(7)), (-1, range(5, -1, -1))) for i in r]
        for a, b in zip([(c + .9, base)] + pts, pts + [(c - .9, base)]): barra(M, 'piedra-clara', S.g(a[0], .16, a[1]), S.g(b[0], .16, b[1]), .07, 4)
        S.bloque('piedra-moldura', c - 1.05, c + 1.05, base - .16, base, .26)
        z = base + .95
        while z < 5.6:
            r = .88 if z < 4.75 else .9 * (2 * math.cos(math.asin((z - 4.75) / 1.8)) - 1); S.rect('cal', c - r, c + r, z - .035, z + .035, .16); z += .95 if z < 4.7 else .8

    ojival(W[0], W[0].L / 2); ojival(W[3], W[3].L * .4)
    for f in (.2, .5, .8): ojival(W[4], W[4].L * f)
    # Ventana angosta en el recodo del bloque saliente
    S = W[2]; S.bloque('piedra', .35, 1.25, 3.7, 7.5, .1); S.rect('vidrio', .58, 1.02, 4.1, 6.9, .13); S.bloque('piedra-moldura', .25, 1.35, 7.5, 7.65, .25)
    # Portada: paño de piedra, ojiva, marquesina con media cúpula y dos columnas
    c = 7.3
    S.bloque('piedra', c - 1.3, c + 1.3, -.5, 7.85, .1); S.bloque('piedra-moldura', c - 1.62, c + 1.62, 7.85, 8.02, .34); S.bloque('piedra-moldura', c - 1.45, c + 1.45, 7.68, 7.85, .22)
    S.ojiva('vidrio', c, 4.9, 5.05, .85, .13); S.plano('vidrio', [(c + .42 * math.cos(math.pi * i / seg), 7.05 + .42 * math.sin(math.pi * i / seg)) for i in range(seg * 2)], .13)
    if cerca: S.anillo('piedra-clara', c, 7.05, .42, .13, .2, 0, 2 * math.pi)
    for x in (-1, 1): S.bloque('cal', *sorted((c + x * .74, c + x * 1.2)), 5.7, 7.4, .24, .1)
    S.rect('madera', c - .75, c + .75, 0, 4.35, .14); S.bloque('piedra-clara', c - 1.75, c + 1.75, 4.55, 5.0, 1.75)
    x, y = S.l.p(c, .95); revolucion(M, 'piedra-clara', x, y, cupula(.72, .62, 5.0, 4), 14 if cerca else 8)
    for k in (-1, 1):
        x, y = S.l.p(c + k * 1.15, 1.25); revolucion(M, 'piedra', x, y, [(.3, -.5), (.3, .25), (.21, .35), (.2, 3.7), (.36, 4.3), (.36, 4.55)], 12 if cerca else 6)
        if cerca: S.bloque('madera', *sorted((c + k * .75, c + k * .86)), 0, 4.45, .2)
    if cerca:
        S.rect('hierro', c - .02, c + .02, 0, 4.35, .17); S.bloque('piedra-moldura', c - 1.9, c + 1.9, 5.0, 5.08, 1.85)
        for z in (1.4, 2.9): S.rect('hierro', c - .7, c + .7, z, z + .05, .17)
    # Entrada lateral junto al bloque
    S.bloque('piedra', .1, 2.6, 2.6, 3.0, 2.2); S.bloque('piedra', .3, .6, -.5, 2.6, 2.0); S.bloque('piedra', 2.2, 2.5, -.5, 2.6, 2.0); S.rect('cal-junta', .7, 2.1, 0, 2.5, .05)
    # Fachadas de atrás: solo vanos rectangulares sobrios, supuestos
    for S in (W[5], W[6]):
        for f in (.2, .4, .6, .8) if cerca else (): S.bloque('piedra', S.L * f - .75, S.L * f + .75, 4.2, 6.6, .06); S.rect('vidrio', S.L * f - .6, S.L * f + .6, 4.35, 6.45, .1)

    def media_luna(x, y, z, r, alto):
        barra(M, 'metal-dorado', (x, y, z), (x, y, z + alto), .06, 5 if cerca else 3)
        for i in range(4 if cerca else 0): h = z + alto * (.12 + .2 * i); k = .24 - .035 * i; revolucion(M, 'metal-dorado', x, y, [(0, h - k), (k * .8, h - k * .5), (k, h), (k * .8, h + k * .5), (0, h + k)], 8)
        u = W[4].l.u; q = [(x + u[0] * r * math.cos(t), y + u[1] * r * math.cos(t), z + alto + r + r * math.sin(t)) for t in [math.radians(115 + 310 * i / (10 if cerca else 5)) for i in range(11 if cerca else 6)]]
        for a, b in zip(q, q[1:]): barra(M, 'metal-dorado', a, b, .055, 4 if cerca else 3)
    # Cúpula sobre tambor bajo
    x, y, z = 3.3, -1.2, A - .75; m = 28 if cerca else 14
    revolucion(M, 'piedra', x, y, [(4.9, z), (4.9, z + .7), (4.65, z + .7)], m); revolucion(M, 'piedra-clara', x, y, cupula(4.65, 4.3, z + .7, 8 if cerca else 4), m)
    if cerca:
        for k in range(1, 7): t = math.pi / 2 * k / 7.5; revolucion(M, 'piedra', x, y, [(4.66 * math.cos(t) + .02, z + .7 + 4.31 * math.sin(t)), (4.66 * math.cos(t + .012) + .03, z + .7 + 4.31 * math.sin(t + .012))], m)
    media_luna(x, y, z + 4.95, .33, 2.1)
    # Minarete: fuste de planta cuadrada con dos balcones ochavados
    T = Marco(14.6, -6.75, math.degrees(math.atan2(*W[4].l.u[::-1]))); sq = lambda r: T.rect(-r, r, -r, r)
    oct_ = lambda r: [T(r * math.cos(math.pi / 8 + math.pi / 4 * i), r * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
    def balcon(z):
        x, y = T(0, 0); g = math.radians(math.degrees(T.g) + 22.5)
        revolucion(M, 'piedra', x, y, [(1.3, z - .75), (1.95, z - .1), (1.95, z + .85), (1.78, z + .85), (1.78, z)], 8, g); M.cara('piedra-moldura', [(*p, z + .02) for p in oct_(1.8)])
        if cerca:
            revolucion(M, 'piedra-moldura', x, y, [(1.95, z + .72), (2.05, z + .76), (2.05, z + .88), (1.95, z + .92), (1.76, z + .92)], 8, g)
            for a, b in zip(oct_(1.95), oct_(1.95)[1:] + oct_(1.95)[:1]): Q = Muro(M, a, b); Q.rect('piedra-clara', .2, Q.L - .2, z + .1, z + .62, .04)
    M.prisma('piedra', sq(1.18), A - .75, 13.4); M.prisma('piedra', sq(1.08), 13.4, 17.3)
    balcon(10.2); balcon(14.5)
    M.prisma('piedra-moldura', sq(1.3), 17.3, 17.5, base=True); M.prisma('piedra-moldura', sq(1.16), 17.1, 17.3, base=True)
    for r, z0 in ((1.18, 11.0), (1.08, 15.1)):
        q = sq(r)
        for a, b in zip(q, q[1:] + q[:1]):
            Q = Muro(M, a, b, 6); Q.ojiva('madera', Q.L / 2, z0, z0 + 1.0, .36, .04)
            if cerca: Q.bloque('piedra-clara', Q.L / 2 - .5, Q.L / 2 + .5, z0 - .12, z0, .1)
    x, y = T(0, 0); revolucion(M, 'piedra-clara', x, y, cupula(.92, .95, 17.5, 5), 14 if cerca else 8); media_luna(x, y, 18.4, .26, .7)
    # Muro bajo de piedra con reja, y cubierta liviana del oriente
    R = [(-20.5, 1.5), (-9.2, -18.2), (-.5, -21.0), (20.5, -9.6)]
    for a, b in zip(R, R[1:]):
        Q = Muro(M, a, b); Q.bloque('piedra', 0, Q.L, -3, .55, .15, -.15)
        for z in (.75, 2.0): Q.bloque('hierro', 0, Q.L, z, z + .05, .03, -.03)
        k = int(Q.L / (.42 if cerca else 2.4))
        for i in range(k): s = Q.L * (i + .5) / k; barra(M, 'hierro', Q.g(s, 0, .5), Q.g(s, 0, 2.35), .028 if cerca else .05, 3)
    M.prisma('cal', [(18.22, -6.26), (23.53, -15.55), (33.83, -2.2), (30.71, 3.29)], 3.0, 3.2, base=True)
    for p in ((23.6, -14.9), (33.3, -2.3), (28.5, -8.6), (30.5, 2.6), (24.5, -2.0)): barra(M, 'hierro', (*p, -1), (*p, 3.0), .1, 4)
    return M
