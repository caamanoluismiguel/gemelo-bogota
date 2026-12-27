"""Estadio Metropolitano de Techo. Tribunas cubiertas: Catastro. Cancha, tribunas norte y oriental: imagen satelital y fotos de Commons."""
import math
from piezas import Malla, Marco, Muro, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta de las dos tribunas cubiertas del occidente, Catastro Bogotá (UAECD, CC BY 4.0). Catastro no tiene la cancha ni las tribunas norte y oriental. '
               'DEDUCIDO: cancha, tribunas norte y oriental, borde de las cubiertas y lugar de las cuatro torres de luz, calcados de la imagen satelital World Imagery (Esri) y corridos 3 m para casar con Catastro; silletería, escaleras amarillas, letras IDRD, bancos de suplentes, barandas y cubierta plegada en las fotos de Commons. '
               'SUPUESTO: alto de graderías, cubiertas y torres, número de filas y fachadas de atrás, que no salen en las fotos.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 13.1, 'altura_tipo': 'supuesta', 'altura_que': 'cubierta de occidental; las torres de luz llegan a unos 28 m'}
COLORES = {'cesped': ((74, 122, 50), .95, 0), 'cesped-claro': ((92, 140, 60), .95, 0), 'concreto': ((176, 170, 158), .9, 0), 'concreto-cubierta': ((198, 196, 190), .85, 0), 'metal-amarillo': ((240, 186, 30), .5, .1),
           'plastico-silla': ((214, 184, 120), .7, 0), 'plastico-rojo': ((190, 44, 40), .6, 0), 'cal': ((238, 238, 234), .8, 0), 'metal': ((206, 210, 212), .45, .4), 'vidrio': ((62, 72, 80), .3, 0)}
ORIGEN = (-74.13561, 4.62355)
HUELLAS = [897680, 897678, 897676]
FOTOS = ['File:Bogotá FC vs Atlético FC Primera B 2023.jpg', 'File:Fortaleza CEIF vs Bogotá FC - Estadio de Techo.jpg', 'File:La Equidad vs Santa Fe Primera A Colombia 2023.jpg', 'File:Estadio Metropolitano de Techo.jpg']
T = Marco(41.6, -28.7, 72.6)                # u hacia el norte de la cancha, v hacia el occidente
c3 = lambda u, v, z: (*T(u, v), z)
CAMARAS = [(c3(-20, 38, 7), c3(6, -40, 1.5), 22), (c3(-95, -120, 95), c3(4, 8, 0), 32), (c3(-30, -30, 3), c3(18, 62, 7), 24)]
SOL = 60
SUELO_EN = [T(u, v) for u in (-40, -15, 15, 40) for v in (-20, 0, 20)]
LETRAS = {'I': ['111', '010', '010', '010', '010', '010', '111'], 'D': ['1110', '1001', '1001', '1001', '1001', '1001', '1110'], 'R': ['1110', '1001', '1001', '1110', '1100', '1010', '1001']}


def desfase(P, d):
    """Corre una línea quebrada d metros hacia su derecha."""
    n = []
    for a, b in zip(P, P[1:]): L = math.dist(a, b); n.append(((b[1] - a[1]) / L, -(b[0] - a[0]) / L))
    r = []
    for i, p in enumerate(P):
        a, b = n[max(0, i - 1)], n[min(i, len(n) - 1)]; k = 1 + a[0] * b[0] + a[1] * b[1]; r.append((p[0] + (a[0] + b[0]) / k * d, p[1] + (a[1] + b[1]) / k * d))
    return r


def hacer(cerca=True):
    M = Malla('techo')
    piso = lambda m, u0, u1, v0, v1, z: M.cara(m, [(*p, z) for p in T.rect(u0, u1, v0, v1)])
    # Cancha con franjas de corte y líneas
    piso('concreto', -66, 60, -41, 41, .05); piso('cesped', -57, 57, -39, 46, .09)
    n = 14 if cerca else 7
    for i in range(0, n, 2): piso('cesped-claro', -52.5 + 105 * i / n, -52.5 + 105 * (i + 1) / n, -34, 34, .13)
    w = .12 if cerca else .22
    def linea(a, b, z=.17):
        (x, y), (X, Y) = a, b; L = math.dist(a, b); s, t = -(Y - y) / L * w, (X - x) / L * w
        M.cara('cal', [(*T(x - s, y - t), z), (*T(X - s, Y - t), z), (*T(X + s, Y + t), z), (*T(x + s, y + t), z)])
    def caja_(u0, u1, v0, v1): [linea(a, b) for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0)))]
    caja_(-52.5, 52.5, -34, 34); linea((0, -34), (0, 34))
    for sg in (-1, 1):
        caja_(*sorted((sg * 36, sg * 52.5)), -20.15, 20.15); caja_(*sorted((sg * 47, sg * 52.5)), -9.15, 9.15)
        k = 6 if cerca else 3; q = [(sg * (41.5 - 9.15 * math.cos(t)), 9.15 * math.sin(t)) for t in [-.925 + 1.85 * i / k for i in range(k + 1)]]; [linea(a, b) for a, b in zip(q, q[1:])]
        for v in (-3.66, 3.66): barra(M, 'cal', c3(sg * 52.6, v, 0), c3(sg * 52.6, v, 2.44), .08, 4)
        barra(M, 'cal', c3(sg * 52.6, -3.7, 2.44), c3(sg * 52.6, 3.7, 2.44), .08, 4)
        if cerca:
            for v in (-3.66, 3.66): barra(M, 'metal', c3(sg * 52.6, v, 2.4), c3(sg * 54.6, v, .1), .04, 3)
    k = 32 if cerca else 14; q = [(9.15 * math.cos(2 * math.pi * i / k), 9.15 * math.sin(2 * math.pi * i / k)) for i in range(k)]; [linea(a, b) for a, b in zip(q, q[1:] + q[:1])]

    def grada(P, filas, fondo, z0, z1, color, muro=1.0):
        """Gradería escalonada sobre una línea quebrada; la cancha queda a la izquierda."""
        h = (z1 - z0) / filas; D = [desfase(P, fondo * k / filas) for k in range(filas + 1)]; m = len(P)
        for k in range(filas):
            a, b, z = D[k], D[k + 1], z0 + h * (k + 1)
            for i in range(m - 1):
                M.cara('concreto', [(*a[i + 1], z - h), (*a[i], z - h), (*a[i], z), (*a[i + 1], z)])
                M.cara(color(k), [(*a[i], z), (*b[i], z), (*b[i + 1], z), (*a[i + 1], z)])
            M.cara('concreto', [(*a[0], -3), (*b[0], -3), (*b[0], z), (*a[0], z)]); M.cara('concreto', [(*b[-1], -3), (*a[-1], -3), (*a[-1], z), (*b[-1], z)])
        for i in range(m - 1):
            M.cara('concreto', [(*D[0][i + 1], -3), (*D[0][i], -3), (*D[0][i], z0), (*D[0][i + 1], z0)])
            M.cara('concreto', [(*D[-1][i], -3), (*D[-1][i + 1], -3), (*D[-1][i + 1], z1), (*D[-1][i], z1)])
        return D, h
    def franja(D, h, z0, i, s0, s1, k0, k1, mat, alza=.05):
        """Parche sobre las filas k0..k1 del tramo i, entre s0 y s1 metros."""
        for k in range(k0, k1):
            A, B = D[k], D[k + 1]; L = math.dist(D[0][i], D[0][i + 1]); u = [(D[0][i + 1][j] - D[0][i][j]) / L for j in (0, 1)]; f = math.dist(D[0][0], D[1][0]); nn = (u[1], -u[0]); z = z0 + h * (k + 1) + alza
            p = lambda s, d: (D[0][i][0] + u[0] * s + nn[0] * d, D[0][i][1] + u[1] * s + nn[1] * d)
            M.cara(mat, [(*p(s0, f * k - .05), z), (*p(s0, f * k + f - .05), z), (*p(s1, f * k + f - .05), z), (*p(s1, f * k - .05), z)]); M.cara(mat, [(*p(s1, f * k - .05), z - h), (*p(s0, f * k - .05), z - h), (*p(s0, f * k - .05), z), (*p(s1, f * k - .05), z)])
    # Tribunas oriental y norte, unidas por la esquina ochavada
    P = [T(-58, -42.5), T(47, -42.5), T(59, -31), T(59, 32)]; filas = 12 if cerca else 5; Z0, Z1 = 1.5, 6.6
    D, h = grada(P, filas, 10.5, Z0, Z1, lambda k: 'plastico-silla')
    LO = math.dist(P[0], P[1]); LN = math.dist(P[2], P[3]); bahia = LO / 8
    for j in range(9): s = min(max(1.0, bahia * j), LO - 1.2); franja(D, h, Z0, 0, s - .9, s + .9, 0, filas, 'metal-amarillo')
    for j in range(6): s = min(max(1.0, LN / 5 * j), LN - 1.0); franja(D, h, Z0, 2, s - .9, s + .9, 0, filas, 'metal-amarillo')
    if cerca:                               # IDRD en sillas rojas; se lee desde occidental
        for b, l in zip((5, 4, 3, 2), 'IDRD'):
            B = LETRAS[l]; c = 1.35; s1 = bahia * (b + .5) + len(B[0]) * c / 2
            for f, r in enumerate(B):
                for x, y in enumerate(r):
                    if y == '1': franja(D, h, Z0, 0, s1 - (x + 1) * c, s1 - x * c, 9 - f, 10 - f, 'plastico-rojo', .03)
    def baranda(Q, z, alto, paso, r=.05, m='metal-amarillo'):
        for a, b in zip(Q, Q[1:]):
            for q in ((alto, alto * .5) if cerca else (alto,)): barra(M, m, (*a, z + q), (*b, z + q), r, 3)
            k = max(1, round(math.dist(a, b) / paso))
            for i in range(k + 1): p = [a[j] + (b[j] - a[j]) * i / k for j in (0, 1)]; barra(M, m, (*p, z), (*p, z + alto), r, 3)
    baranda(desfase(P, 10.3), Z1, 1.7, 3.2 if cerca else 14, .06 if cerca else .1); baranda(desfase(P, .1), Z0, 1.0, 3.2 if cerca else 30)

    def cubierta(P, d0, d1, z0, z1, pliegues, extremo=1.0):
        """Cubierta de concreto plegada que vuela hacia la cancha: canales de atrás hacia adelante."""
        W = Muro(M, *P); L = W.L; N = pliegues * 2; g = lambda i, d, z, dz=0: (*W.l.p(-extremo + (L + 2 * extremo) * i / N, d), z + (.75 if i % 2 else 0) + dz)
        for i in range(N):
            M.cara('concreto-cubierta', [g(i, d1, z1), g(i + 1, d1, z1), g(i + 1, d0, z0), g(i, d0, z0)]); M.cara('concreto', [g(i, d0, z0, -.3), g(i + 1, d0, z0, -.3), g(i + 1, d1, z1, -.3), g(i, d1, z1, -.3)])
            M.cara('concreto-cubierta', [g(i + 1, d0, z0, -.3), g(i, d0, z0, -.3), g(i, d0, z0), g(i + 1, d0, z0)]); M.cara('concreto-cubierta', [g(i, d1, z1, -.3), g(i + 1, d1, z1, -.3), g(i + 1, d1, z1), g(i, d1, z1)])
        for i, sg in ((0, 1), (N, -1)): M.cara('concreto-cubierta', [g(i, d1, z1, -.3), g(i, d0, z0, -.3), g(i, d0, z0), g(i, d1, z1)][::-sg])
        return W
    def atras(W, d0, d1, z, techo, pisos):
        """Cuerpo cerrado bajo la parte alta de la gradería."""
        q = [W.l.p(0, d1), W.l.p(W.L, d1), W.l.p(W.L, d0), W.l.p(0, d0)]; M.prisma('concreto', q, -3, z)
        B = Muro(M, q[0], q[1]); n = round(B.L / 4.6)
        for p in range(pisos):
            for i in range(n) if cerca else (): s = B.L * (i + .5) / n; h = z / pisos; B.rect('vidrio', s - 1.7, s + 1.7, h * p + h * .4, h * p + h * .82, .05)
        for i in range(0, n + 1): s = B.L * i / n; s = min(max(s, .3), B.L - .3); B.bloque('concreto', s - .22, s + .22, -3, z, .35)
        return q
    sillas = lambda m: (lambda k: 'plastico-rojo' if k < m * .45 else 'metal-amarillo')
    for P2, fondo, cub, z_c, dz, pl, fin, pisos in (([(-19.43, -15.86), (-29.41, -83.26)], 15.5, 6.5, 12.6, 9.9, 14, 21.7, 2), ([(16.39, 52.05), (-10.54, 2.99)], 19, 9, 13.0, 10.4, 12, 36.6, 3)):
        f = 14 if cerca else 5; G, h2 = grada(P2, f, fondo, 1.7, 8.2, sillas(f)); L = math.dist(*P2)
        for j in range(6): s = 1.0 + (L - 2) * j / 5; franja(G, h2, 1.7, 0, s - .7, s + .7, 0, f, 'concreto')
        W = cubierta(P2, cub, fin + 1.2, z_c, dz, pl); atras(W, fondo, fin, 8.2, dz, pisos)
        for i in range(pl // 2 + 1): s = .5 + (L - 1) * i / (pl // 2); p = W.l.p(s, fondo + .4); z = z_c + (dz - z_c) * (fondo + .4 - cub) / (fin + 1.2 - cub); barra(M, 'concreto', (*p, 8.0), (*p, z), .32, 4)
        W2 = Muro(M, W.l.p(0, fin - .3), W.l.p(W.L, fin - .3)); W2.bloque('concreto', 0, W.L, 8.2, dz + .1, .1, -.1)
        I_ = Muro(M, P2[1], P2[0]); I_.bloque('metal-amarillo', 0, I_.L, 1.0, 2.0, .12, .02); baranda([P2[0], P2[1]], 1.9, .8, 3.5 if cerca else 30)
    # Bancos de suplentes: medias bóvedas claras
    for u, l in ((-34, 5), (-9, 9), (9, 9), (30, 5)):
        k = 5 if cerca else 3; v = 41.5; q = [(v + 1.3 * math.cos(t) - .6, 2.1 * math.sin(t) + .1) for t in [math.pi * .62 * i / k for i in range(k + 1)]]
        for a, b in zip(q, q[1:]): M.cara('metal', [c3(u - l / 2, *a), c3(u + l / 2, *a), c3(u + l / 2, *b), c3(u - l / 2, *b)][::-1]); e = lambda p: (p[0] - .05, p[1] - .05); M.cara('metal', [c3(u - l / 2, *e(a)), c3(u + l / 2, *e(a)), c3(u + l / 2, *e(b)), c3(u - l / 2, *e(b))])
        if cerca: M.prisma('plastico-silla', T.rect(u - l / 2 + .2, u + l / 2 - .2, v - .3, v + .15), .1, .55)
    # Torres de luz: dos mástiles con travesaño y tablero
    for x, y in ((25.5, 54), (109, 18), (-16, -69), (58, -94)):
        d = math.atan2(-28.7 - y, 41.6 - x); F = Marco(x, y, math.degrees(d))
        for v in (-2.6, 2.6): revolucion(M, 'metal', *F(0, v), [(.42, -3), (.24, 27), (0, 27)], 7 if cerca else 4)
        for z in (15, 25.2) if cerca else (15,): M.prisma('metal', F.rect(-.25, .25, -3.2, 3.2), z, z + .35, base=True)
        M.prisma('concreto-cubierta', F.rect(-.2, .3, -4, 4), 25.6, 28, base=True); K = Muro(M, F(.3, -4), F(.3, 4))
        if cerca:
            for i in range(6):
                for j in range(2): K.rect('cal', .35 + 1.25 * i, 1.25 + 1.25 * i, 25.8 + 1.1 * j, 26.7 + 1.1 * j, .06)
    return M


SOMBRA_EXTRA = [(x, y, 2.4, 27.6) for x, y in ((25.5, 54), (109, 18), (-16, -69), (58, -94))]   # torres de luz
