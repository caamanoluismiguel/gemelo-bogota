"""Casa Museo Quinta de Bolívar: la casa de un piso con corredor de madera al jardín. Planta: Catastro. Frente leído en las fotos."""
import math
from piezas import Malla, Muro, Marco, dos_aguas, barra

PROCEDENCIA = ('MEDIDO: plantas de la casa (28 por 16 m, corredor incluido), de su ala trasera y de las dependencias, Catastro Bogotá (576203 a 576207), todas de un piso. '
               'DEDUCIDO: nueve tramos de corredor de 3,1 m, plataforma de 1 m con seis gradas, vanos, baranda, cubierta a cuatro aguas y altura de 7,8 m a la cumbrera, por proporción con ese módulo en la foto antigua de Commons y en las actuales de visitbogota.co, eltiempo.com y pulzo.com. '
               'SUPUESTO: fachadas traseras, dependencias, pendientes de sus tejados y largo del sendero; las dependencias van escalonadas con el relieve del mapa.')
HUELLAS = [576203, 576204, 576205, 576206, 576207]
FOTOS = ['File:Bogota, residence of Bolivar.jpg', 'File:Cañon antiguo en la casa-museo Quinta de Bolívar..JPG', 'File:Camino de ingreso a la quinta de Bolívar con vertebras de animales.JPG']
ORIGEN = (-74.06278, 4.60267)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 7.8, 'altura_tipo': 'deducida'}
COLORES = {'cal-crema': ((226, 204, 150), .95, 0), 'cal-almagre': ((134, 52, 38), .95, 0), 'teja': ((152, 90, 68), .95, 0), 'madera-almagre': ((104, 38, 30), .7, 0), 'madera-crema': ((206, 190, 146), .7, 0),
           'madera-oscura': ((76, 44, 34), .8, 0), 'vidrio': ((62, 72, 76), .15, .2), 'piedra': ((168, 156, 130), .95, 0), 'piedra-rosa': ((166, 134, 116), .95, 0), 'piedra-musgo': ((108, 108, 86), .95, 0)}
m = Marco(-24.41, -1.69, -90.15)           # u por el frente, de izquierda a derecha; v hacia adentro (oriente)
U, V, Q, K = 28.0, 16.0, 1.0, 2.7          # frente, fondo, nivel del corredor y ancho del corredor
ZA, ZR = 4.15, 7.8                         # alero y cumbrera
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(14, -17.5, 1.7), cam(14, 0, 3.1), 24), (cam(-16, -26, 22), cam(17, 12, 1), 36), (cam(5.5, -13, 1.6), cam(15.5, 1, 3.0), 30)]
SOL = 250
SUELO_EN = [(-13.4, -15.7), (-22.4, -15.7), (-10.5, -25.7)]   # el frente de la casa; las dependencias bajan o suben con la ladera (dz, del relieve del mapa)


def hacer(cerca=True):
    M = Malla('quinta-bolivar'); g = lambda *q: m(*q); P = U / 9

    def tejado(e, c0, c1, z0, z1):          # cuatro aguas: e = (u0, u1, v0, v1) del alero, cumbrera de c0 a c1
        a, b, c, d = [(e[0], e[2]), (e[1], e[2]), (e[1], e[3]), (e[0], e[3])]
        for mat, k in (('teja', 0), ('madera-oscura', -.14)):
            f = lambda q, z: (*g(*q), z + k)
            for w in ([f(a, z0), f(b, z0), f(c1, z1), f(c0, z1)], [f(b, z0), f(c, z0), f(c1, z1)], [f(c, z0), f(d, z0), f(c0, z1), f(c1, z1)], [f(d, z0), f(a, z0), f(c0, z1)]): M.cara(mat, w[::1 if not k else -1])
        for p, q in ((a, b), (b, c), (c, d), (d, a)): W = Muro(M, g(*p), g(*q)); W.rect('teja', 0, W.L, z0 - .14, z0, 0)
        for p, q in () if not cerca else ((c0, c1), (c0, a), (c0, d), (c1, b), (c1, c)): barra(M, 'teja', (*g(*p), z1 + .02), (*g(*q), (z1 if q == c1 else z0) + .02), .11, 6)

    e = (-.75, U + .75, -.75, V + .4); tejado(e, (7.4, 7.9), (U - 7.4, 7.9), ZA, ZR)
    # Plataforma y corredor
    M.prisma('cal-crema', [g(*q) for q in ((0, 0), (U, 0), (U, V), (0, V))], -4, Q - .12); M.prisma('piedra', [g(*q) for q in ((-.06, -.06), (U + .06, -.06), (U + .06, V), (-.06, V))], Q - .1, Q)
    n = 6 if cerca else 3
    for i in range(n): h = Q * (n - i) / (n + .0) - .03; x = 2.3 + 2.5 * (i / 6) * (6 / n); y = .42 * (i + 1) * (6 / n); M.prisma('piedra', [g(*q) for q in ((14 - x, -y), (14 + x, -y), (14 + x, 0), (14 - x, 0))], -3 if i == n - 1 else 0, h)

    def corredor(W, tramos, abierto=None):  # W corre por el borde: pies derechos con zapata, viga, canes y baranda
        L = W.L; p = L / tramos
        W.bloque('madera-almagre', 0, L, 3.72, 3.95, 0, -.2); W.M.cara('madera-almagre', [W.g(0, -.2, 3.72), W.g(L, -.2, 3.72), W.g(L, 0, 3.72), W.g(0, 0, 3.72)])
        for i in range(tramos + 1):
            s = min(max(i * p, .1), L - .1)
            if not cerca: W.rect('madera-almagre', s - .1, s + .1, Q, 3.72, 0); W.M.cara('madera-almagre', [W.g(s, -.2, Q), W.g(s, 0, Q), W.g(s, 0, 3.72), W.g(s, -.2, 3.72)]); continue
            W.bloque('madera-almagre', s - .1, s + .1, Q, 3.72, 0, -.2); W.M.cara('madera-almagre', [W.g(s + .1, -.2, Q), W.g(s - .1, -.2, Q), W.g(s - .1, -.2, 3.72), W.g(s + .1, -.2, 3.72)])
            W.bloque('piedra', s - .14, s + .14, Q, Q + .22, .03, -.23); W.plano('madera-almagre', [(s - .5, 3.72), (s - .38, 3.56), (s + .38, 3.56), (s + .5, 3.72)], .025); W.M.cara('madera-almagre', [W.g(s - .38, -.2, 3.56), W.g(s + .38, -.2, 3.56), W.g(s + .38, .025, 3.56), W.g(s - .38, .025, 3.56)])
        for i in range(tramos):
            if i == abierto: continue
            a, b = i * p + .1, (i + 1) * p - .1; W.bloque('madera-almagre', a, b, Q + .9, Q + .98, -.05, -.15); W.bloque('madera-almagre', a, b, Q + .1, Q + .16, -.06, -.14) if cerca else None
            c = int((b - a) / (.17 if cerca else 1.4))
            for j in range(1, c): s = a + (b - a) * j / c; W.rect('madera-almagre', s - .022, s + .022, Q + .16, Q + .9, -.08) if cerca else W.rect('madera-almagre', s - .05, s + .05, Q + .16, Q + .9, -.08)
        if cerca:                           # canes del alero
            t = (ZR - ZA) / 8.6
            for i in range(int(L / .62) + 1): s = .1 + .62 * i; y = min(K, s + .35, L - s + .35); q = [(.7, ZA - .16), (-y, ZA - .16 + t * (y + .7))]; W.M.cara('madera-almagre', [W.g(s, q[1][0], q[1][1] - .12), W.g(s + .09, q[1][0], q[1][1] - .12), W.g(s + .09, q[0][0], q[0][1] - .12), W.g(s, q[0][0], q[0][1] - .12)]); [W.M.cara('madera-almagre', r) for r in ([W.g(s, *q[1]), W.g(s, q[1][0], q[1][1] - .12), W.g(s, q[0][0], q[0][1] - .12), W.g(s, *q[0])], [W.g(s + .09, *q[0]), W.g(s + .09, q[0][0], q[0][1] - .12), W.g(s + .09, q[1][0], q[1][1] - .12), W.g(s + .09, *q[1])], [W.g(s, q[0][0], q[0][1] - .12), W.g(s + .09, q[0][0], q[0][1] - .12), W.g(s + .09, *q[0]), W.g(s, *q[0])])]
    F = Muro(M, g(0, 0), g(U, 0)); corredor(F, 9, 4); corredor(Muro(M, g(0, V), g(0, 0)), 5); corredor(Muro(M, g(U, 0), g(U, V)), 5)
    for s in (3 * P, 6 * P):                # los dos puntales que bajan hasta el jardín
        F.bloque('madera-almagre', s - .08, s + .08, 0, 3.6, .55, .4)
        a, b = F.g(s, .47, 3.55), F.g(s, .05, 3.8); barra(M, 'madera-almagre', a, b, .07, 4)

    # Casa: muros encalados, zócalo almagre y puertas vidrieras
    def muro(W, vanos, z1=4.9):
        x = 0; zc = Q + .85
        for a, b, h in vanos + [(W.L, W.L, 0)]:
            W.rect('cal-crema', x, a, zc, z1, 0); W.rect('cal-almagre', x, a, Q - .1, zc, .0); x = b
            if h: W.rect('cal-crema', a, b, Q + h, z1, 0)
    def puerta(W, a, b, h):                 # hoja doble de vidrios pequeños, hundida
        r = -.28; W.rect('vidrio', a, b, Q, Q + h, r); W.rect('madera-crema', a, b, Q, Q + .75, r + .04)
        for p, q in (((a, Q), (a, Q + h)), ((b, Q + h), (b, Q)), ((a, Q + h), (b, Q + h))): M.cara('cal-crema', [W.g(p[0], 0, p[1]), W.g(p[0], r, p[1]), W.g(q[0], r, q[1]), W.g(q[0], 0, q[1])][::-1])
        for s0, s1, z0, z1 in ((a - .14, a, Q, Q + h + .14), (b, b + .14, Q, Q + h + .14), (a, b, Q + h, Q + h + .14)): W.bloque('madera-crema', s0, s1, z0, z1, .05)
        if cerca:
            for t in (0, .235, .47, .53, .765, .96): W.rect('madera-crema', a + (b - a) * t, a + (b - a) * t + .045, Q, Q + h, r + .06)
            for k in range(5): z = Q + .75 + (h - .8) * k / 4; W.rect('madera-crema', a, b, z, z + .045, r + .06)
    A = Muro(M, g(K, K), g(U - K, K)); c = A.L / 2; vs = [(c + s - .55, c + s + .55, 2.45) for s in (-8.7, -5.75)] + [(c - 2.9, c + 2.9, 2.75)] + [(c + s - .55, c + s + .55, 2.45) for s in (5.75, 8.7)]
    muro(A, vs); [puerta(A, *v) for v in vs if v[1] - v[0] < 2]
    a, b, z = c - 2.9, c + 2.9, Q + 2.75    # gran vidriera de la entrada
    for p, q in (((a, Q), (a, z)), ((b, z), (b, Q)), ((a, z), (b, z))): M.cara('cal-crema', [A.g(p[0], 0, p[1]), A.g(p[0], -.25, p[1]), A.g(q[0], -.25, q[1]), A.g(q[0], 0, q[1])][::-1])
    for s0, s1 in ((a, c - 1.45), (c + 1.45, b)): A.rect('vidrio', s0, s1, Q + .75, Q + 2.25, -.24); A.rect('madera-crema', s0, s1, Q, Q + .75, -.2)
    A.rect('vidrio', a, b, Q + 2.25, z, -.24); A.bloque('madera-crema', a, b, Q + 2.15, Q + 2.28, -.1, -.24); A.rect('madera-oscura', c - 1.45, c + 1.45, Q, Q + 2.2, -1.9); A.rect('vidrio', c - .5, c + .5, Q, Q + 1.9, -1.86)
    for s, o in ((c - 1.45, 1), (c + 1.45, 0)): q = [A.g(s, -.24, Q), A.g(s, -1.9, Q), A.g(s, -1.9, Q + 2.2), A.g(s, -.24, Q + 2.2)]; M.cara('madera-crema', q if not o else q[::-1])
    M.cara('madera-oscura', [A.g(c - 1.45, -1.9, Q + 2.2), A.g(c + 1.45, -1.9, Q + 2.2), A.g(c + 1.45, -.24, Q + 2.2), A.g(c - 1.45, -.24, Q + 2.2)])
    for s0, s1, z0, z1 in ((a - .14, a, Q, z + .14), (b, b + .14, Q, z + .14), (a, b, z, z + .14)): A.bloque('madera-crema', s0, s1, z0, z1, .05)
    for s in (a, c - 1.45, c + 1.38, b - .07): A.bloque('madera-crema', s, s + .07, Q, Q + 2.2, -.1, -.24)
    if cerca:
        for s0 in (a, c + 1.45):
            for i in range(1, 4): s = s0 + 1.45 * i / 4; A.rect('madera-crema', s - .02, s + .02, Q + .75, Q + 2.2, -.18)
            for i in range(4): h = Q + .75 + .36 * i; A.rect('madera-crema', s0, s0 + 1.45, h, h + .04, -.18)
        for i in range(6):                  # montante con aspas
            s = a + 5.8 * i / 6; A.rect('madera-crema', s - .05, s + .05, Q + 2.25, z, -.17)
            for h0, h1 in ((2.3, 2.72), (2.72, 2.3)): A.plano('madera-crema', [(s + .06, Q + h0 - .02), (s + .9, Q + h1 - .02), (s + .9, Q + h1 + .02), (s + .06, Q + h0 + .02)], -.17)
        for s0, s1 in ((c - 7.9, c - 6.6), (c - 5.0, c - 3.2), (c + 3.2, c + 5.0), (c + 6.6, c + 7.9)): A.bloque('madera-almagre', s0, s1, Q + .4, Q + .48, .5, .06); A.bloque('madera-almagre', s0, s1, Q, Q + .4, .42, .1)
    for W in (Muro(M, g(K, V), g(K, K)), Muro(M, g(U - K, K), g(U - K, V))): v = [(s - .5, s + .5, 2.4) for s in (3.4, 7.2, 11)]; muro(W, v); [puerta(W, *q) for q in v]
    muro(Muro(M, g(U, V), g(0, V)), [], ZA)
    # Pedestal con remate sobre la cubierta
    x, y = 9.0, 6.6
    for r, z0, z1 in ((.42, 6.4, 8.05), (.52, 8.05, 8.2), (.2, 8.2, 8.5), (.11, 8.5, 9.5)): M.prisma('cal-crema', [g(*q) for q in ((x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r))], z0, z1)

    # Ala trasera y dependencias
    def nave(P0, z, eje, alto, me=m, dz=0):
        u0, u1, v0, v1 = P0; q = [me(u0, v0), me(u1, v0), me(u1, v1), me(u0, v1)]
        for a, b in zip(q, q[1:] + q[:1]):
            W = Muro(M, a, b); W.rect('cal-crema', 0, W.L, .8 + dz, z + dz, 0); W.rect('cal-almagre', 0, W.L, -4 + dz, .8 + dz, 0); k = int(W.L / 4)
            for i in range(k if cerca else 0): s = W.L * (i + .5) / k; W.rect('vidrio', s - .5, s + .5, 1.1 + dz, 2.5 + dz, .05); W.bloque('madera-almagre', s - .62, s + .62, 2.5 + dz, 2.62 + dz, .08) if cerca else None
        dos_aguas(M, 'teja', me, u0 - .5, u1 + .5, v0 - .5, v1 + .5, z + dz, alto, 'cal-crema', eje)
    nave((9.6, 16.9, V + .03, 27.9), 4.0, 'v', 1.8, dz=1.0); nave((3.1, 22, 27.95, 36.0), 3.9, 'u', 2.1, dz=1.6)
    r = Marco(-57.76, -38.38, 1.25); [nave((14.1 * i, 14.1 * (i + 1), -3.7, 0), 3.0, 'u', 1.1, r, d) for i, d in enumerate((-2.6, -1.2, .1, 1.5))]
    nave((0, 11, -14, -3.75), 3.2, 'v', 2.0, r, -2.2); nave((42.5, 53.9, -5.5, -3.75), 2.8, 'u', .7, r, 1.5); nave((1.9, 6.1, 10.2, 19.4), 3.0, 'v', 1.2, r, -3.7); nave((71.9, 86.7, 7.3, 10.6), 3.0, 'u', 1.1, r, 2.2)

    # Sendero de losas en damero
    y0, y1 = -2.5, -9; M.prisma('piedra-musgo', [g(*q) for q in ((10.9, y1), (17.1, y1), (17.1, y0), (10.9, y0))], -3, .04)
    for a, b in ((10.75, 10.95), (17.05, 17.25)): M.prisma('piedra', [g(*q) for q in ((a, y1), (b, y1), (b, y0), (a, y0))], -3, .12)
    for a in (13.1, 13.72, 14.34): M.cara('piedra-rosa', [(*g(*q), .075) for q in ((a, y1), (a + .56, y1), (a + .56, y0), (a, y0))])
    for i in range(8 if cerca else 0):
        for c in (11.42, 12.22, 13.0 + 2.4 - .02, 13.0 + 3.2): v = y0 - .4 - .8 * i; M.cara('piedra-rosa', [(*g(*q), .075) for q in ((c + .15, v - .38), (c + .53, v), (c + .15, v + .38), (c - .23, v))])
    return M
