"""Biblioteca Virgilio Barco. Anillos: círculos ajustados a la planta de Catastro. Sala de lectura escalonada, patios, espejos de agua y volúmenes de ladrillo: fotos de Commons."""
import math
from piezas import Malla, Muro, Marco, barra, revolucion, area

PROCEDENCIA = 'MEDIDO: planta de los seis cuerpos y sus círculos (centro común; radios 12, 40,7 y 60,3 m; cilindro oriental de 16,9 m), Catastro Bogotá. DEDUCIDO: alturas, radios de las dos linternas altas, módulos de 10 grados con nicho, pórtico cada dos módulos, cascada oriental de tres tramos y losas de concreto, por perspectiva de fotos de Commons de 2012, 2013 y 2023. SUPUESTO: ancho de la terraza y del espejo norte, taludes, forma del patio bajo, sentido de la fuente occidental, cubiertas del centro, claraboyas del techo y fachadas sur y occidental, que casi no salen en las fotos.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 19.0, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((200, 154, 122), .9, 0), 'ladrillo-oscuro': ((164, 118, 92), .95, 0), 'ladrillo-piso': ((186, 138, 120), .95, 0),
           'concreto': ((206, 200, 186), .9, 0), 'concreto-cubierta': ((160, 154, 144), .95, 0), 'vidrio': ((62, 76, 80), .15, .2),
           'metal-perfil': ((178, 180, 176), .5, .3), 'agua': ((96, 122, 112), .08, .1), 'cesped': ((92, 128, 62), .95, 0)}
ORIGEN = (-74.08848, 4.65695)
HUELLAS = [415771, 415770, 415773, 415772, 415769, 415774]
FOTOS = ['File:Biblioteca Pública Virgilio Barco sep2023.jpg', 'File:Virgilio Barco luz del conocimiento.JPG', 'File:Biblioteca Virgilio Barco Bogotá Colombia.jpg',
         'File:Parque y Biblioteca Pública Virgilio Barco 1.jpg', 'File:Biblioteca Pública Virgilio Barco - Fuentes.JPG', 'File:Virgilio Barco - panoramio.jpg']
CX, CY = 2.1, 11.0                                    # centro común de los anillos
G = math.radians
T0, T1 = G(-4), G(156)                                # abanico de la sala de lectura
T = 3.0                                               # terraza y espejo norte sobre el patio bajo (z = 0)
CAMARAS = [((88, 3, 7.5), (27, 8, 8.6), 26), ((92, 92, 78), (0, 4, 2), 32), ((-31, 62, 5.2), (-24, 32, 8.4), 20)]
SOL = 60
SUELO_EN = [(46 + r * math.cos(G(a)), -24 + r * math.sin(G(a))) for r, a in ((0, 0), (10, 0), (10, 90), (10, 180), (10, 270), (18, 45), (18, 315), (18, 270))] + [(-30, -30), (-36, -28)]


def pol(r, t, c=(CX, CY)):
    return (c[0] + r * math.cos(t), c[1] + r * math.sin(t))


def arco(r, t0, t1, n, c=(CX, CY)):
    return [pol(r, t0 + (t1 - t0) * i / n, c) for i in range(n + 1)]


def hacer(cerca=True):
    M = Malla('virgilio-barco')
    N = 32 if cerca else 16

    def sector(mat, r0, r1, z0, z1, t0=T0, t1=T1, n=N, c=(CX, CY), tapa=None, base=False):
        M.prisma(mat, arco(r1, t0, t1, n, c) + arco(r0, t0, t1, n, c)[::-1], z0, z1, tapa, base)

    def giro(mat, perfil, t0=T0, t1=T1, n=N, c=(CX, CY)):
        revolucion(M, mat, *c, perfil, n, t0, 0, t1 - t0)

    def parteluces(r0, z0, r1, z1, n, t0=T0, t1=T1, c=(CX, CY), g=.07):
        for i in range(n + 1):
            t = t0 + (t1 - t0) * i / n; barra(M, 'metal-perfil', (*pol(r0, t, c), z0), (*pol(r1, t, c), z1), g)

    # ---- Terraza, espejo de agua en arco y taludes de césped
    sector('ladrillo-piso', 40.0, 50.5, -3, T)
    sector('concreto', 50.5, 51.2, -3, T + .18)
    sector('agua', 51.2, 59.6, -3, T - .3)
    sector('concreto', 59.6, 60.4, -3, T + .22)
    giro('cesped', [(74, -1.5), (66, 1.8), (60.4, T + .1), (60.4, -1.5)], G(-2), T1)
    for t, sg in ((G(-2), 1), (T1, -1)): M.cara('cesped', [(*pol(r, t), z) for r, z in ((60.4, -1.5), (74, -1.5), (66, 1.8), (60.4, T + .1))[::sg]])
    M.prisma('ladrillo-piso', [(-35.1, 27.7), (-53, 35.4), (-55.7, 36.6), (-57.2, 33.4), (-54.2, 32.1), (-56.9, 26.1), (-51.4, 23.6), (-65.7, -8.6), (-44.8, -18.6), (-36, 0)], -3, T - .02)
    # Cascada oriental: tres estanques que bajan de la terraza al patio
    niveles = [(2.0, 5.5), (-3.8, 1.9), (-9.6, -3.9)]
    for i, (y0, y1) in enumerate(niveles):
        z = T - .3 - .8 * (i + 1); x0, x1 = 46.5 - i * 1.0, 61.5 - i * 1.4
        M.prisma('concreto', [(x0, y0), (x1, y0 - 1.4), (x1, y1 - .9), (x0, y1 + .6)], -3, z + .38)
        M.prisma('agua', [(x0 + .5, y0 + .5), (x1 - .5, y0 - .8), (x1 - .5, y1 - 1.4), (x0 + .5, y1 - .1)], z, z + .42)
        M.prisma('concreto', [(x0 - .7, y0 - .2), (x0, y0 - .2), (x0, y1 + 1.2), (x0 - .7, y1 + 1.2)], -3, z + 1.0)
        for j in range(4 if cerca else 0):                # gradas al costado
            M.prisma('ladrillo-piso', [(x1 + .02, y0 - 1.4 + j * 1.4), (x1 + 2.2, y0 - 1.5 + j * 1.4), (x1 + 2.2, y0 - .1 + j * 1.4), (x1 + .02, y0 + j * 1.4)], -3, z - .35 + .2 * j)
    # Patio bajo con espejo circular
    c = (46, -24)
    M.prisma('ladrillo-piso', arco(21.5, G(-125), G(125), N // 2, c) + [(30.4, -10)], -3, .1)
    revolucion(M, 'concreto', *c, [(14, -1), (14, .42), (13.3, .42), (13.3, .1)], N)
    revolucion(M, 'agua', *c, [(13.35, .28), (0, .28)], N)

    # ---- Tambor de la sala de lectura: 16 módulos con nicho profundo
    K = 16; dt = (T1 - T0) / K; R = 40.7
    P1, P2 = T + 5.1, T + 7.7                             # antepecho y remate del pórtico
    for i in range(K):
        W = Muro(M, pol(R, T0 + i * dt), pol(R, T0 + (i + 1) * dt)); L = W.L; m = L / 2; a, b, z0, z1, f = m - 1.75, m + 1.75, T + .25, T + 3.65, -1.5
        W.rect('ladrillo', 0, a, -3, P1, 0); W.rect('ladrillo', b, L, -3, P1, 0); W.rect('ladrillo', a, b, z1, P1, 0); W.rect('ladrillo', a, b, -3, z0, 0)
        g = W.g
        M.cara('ladrillo-oscuro', [g(a, 0, z0), g(a, f, z0), g(a, f, z1), g(a, 0, z1)]); M.cara('ladrillo-oscuro', [g(b, f, z0), g(b, 0, z0), g(b, 0, z1), g(b, f, z1)])
        M.cara('ladrillo-piso', [g(a, 0, z0), g(b, 0, z0), g(b, f, z0), g(a, f, z0)]); M.cara('ladrillo-oscuro', [g(a, f, z1), g(b, f, z1), g(b, 0, z1), g(a, 0, z1)])
        W.rect('ladrillo', a, b, z0, z1, f); W.rect('vidrio', m - 1.0, m + 1.0, z0 + .3, z1 - .7, f + .05)
        if cerca:
            for s0, s1, u0, u1 in ((m - 1.1, m - 1.0, z0 + .2, z1 - .6), (m + 1.0, m + 1.1, z0 + .2, z1 - .6), (m - 1.0, m + 1.0, z1 - .7, z1 - .6), (m - 1.0, m + 1.0, z0 + .2, z0 + .3)): W.bloque('metal-perfil', s0, s1, u0, u1, f + .14, f)
            W.bloque('ladrillo-oscuro', a - .1, b + .1, z1, z1 + .16, .07)                         # dintel
            W.bloque('ladrillo-oscuro', 0, L, P1 - .42, P1 - .24, .06); W.bloque('ladrillo', 0, L, P1 - .24, P1, .12)
            for s0, s1 in ((0, a - .1), (b + .1, L)): W.bloque('ladrillo-oscuro', s0, s1, T + .95, T + 1.1, .05)
            W.rect('ladrillo-oscuro', .02, .2, T + 1.1, P1 - .42, .035)                           # trabas de ladrillo
    sector('ladrillo-piso', 36.5, 40.65, P1 - .5, P1 - .25)
    sector('ladrillo', 40.2, 40.68, P1 - .5, P1 - .02)
    # Pórtico de ladrillo cada dos módulos, con tirantes claros hacia la sala
    for i in range(K // 2 + 1):
        t = T0 + 2 * i * dt; t += .012 if i == 0 else -.012 if i == K // 2 else 0
        E = Marco(*pol(0, 0), math.degrees(t))
        M.prisma('ladrillo', E.rect(39.0, 40.72, -.5, .5), P1 - .3, P2 - .7)
        if cerca: M.prisma('concreto', E.rect(37.2, 39.05, -.3, .3), P2 - 1.25, P2 - .75, base=True)
    sector('ladrillo', 39.4, 40.9, P2 - .75, P2, base=True)
    # Segundo piso retirado: vidrio, viga de ladrillo, y sobre él la banda blanca inclinada
    giro('vidrio', [(37.2, P1 - .3), (37.2, P2 - 1.0)]); giro('ladrillo', [(37.4, P2 - 1.0), (37.4, P2 - .25), (33.4, P2 - .1)])
    giro('vidrio', [(33.6, P2 - .1), (34.3, T + 9.75)])
    sector('concreto', 33.6, 35.2, T + 9.7, T + 12.0, base=True)
    giro('concreto-cubierta', [(33.7, T + 11.7), (25.2, T + 13.15)])
    giro('vidrio', [(25.0, T + 13.1), (24.2, T + 15.4)])
    sector('concreto', 23.4, 24.9, T + 15.35, T + 16.0, base=True)
    giro('concreto-cubierta', [(23.5, T + 15.9), (12, T + 15.9)])
    if cerca:
        parteluces(37.26, P1 - .3, 37.26, P2 - 1.0, 64); parteluces(33.66, P2 - .1, 34.36, T + 9.75, 64); parteluces(25.06, T + 13.1, 24.26, T + 15.4, 40)
        for i in range(0, 41, 2):                         # nervios de la cubierta en abanico
            t = T0 + (T1 - T0) * i / 40; barra(M, 'concreto', (*pol(33.6, t), T + 11.75), (*pol(25.1, t), T + 13.2), .12)
        giro('ladrillo-oscuro', [(R + .02, -.5), (R + .02, T - .2)])
    perfil = [(12, -3), (40.6, -3), (40.6, P1 - .25), (37.2, P1 - .25), (37.2, P2 - .25), (33.5, P2 - .1), (34.2, T + 9.8), (33.7, T + 11.7), (25.1, T + 13.1), (24.2, T + 15.5), (23.5, T + 15.9), (12, T + 15.9)]
    for t, sg in ((T0, 1), (T1, -1)):                     # testeros radiales
        M.cara('ladrillo', [(*pol(r, t), z) for r, z in perfil[::sg]])
    giro('ladrillo', [(12, T + 15.9), (12, 5)])             # muro interior hacia el círculo central
    # Círculo central de ladrillo
    n = 24 if cerca else 14
    M.prisma('ladrillo', arco(12, T1, T0 + 2 * math.pi, n), 5, T + 12.6, 'ladrillo-piso')
    revolucion(M, 'concreto', CX, CY, [(12.15, T + 12.3), (12.15, T + 12.75), (11.4, T + 12.75), (11.4, T + 12.6)], n, T1, 0, T0 + 2 * math.pi - T1)
    M.prisma('ladrillo', arco(11.98, 0, 2 * math.pi, n)[:-1], 5, T + 12.55, 'ladrillo-piso')
    # Rampa curva que sube alrededor de la sala hacia la terraza alta
    A0, A1 = G(-100), G(-43); k = 14 if cerca else 7
    for i in range(k):
        t, u = A0 + (A1 - A0) * i / k, A0 + (A1 - A0) * (i + 1) / k; z, w = 7.3 + 3.2 * i / k, 7.3 + 3.2 * (i + 1) / k
        q = lambda r, x, h: (*pol(r, x), h)
        M.cara('ladrillo-piso', [q(12.1, t, z), q(17.6, t, z), q(17.6, u, w), q(12.1, u, w)])
        M.cara('ladrillo', [q(18, t, -3), q(18, u, -3), q(18, u, w + .9), q(18, t, z + .9)]); M.cara('ladrillo', [q(17.6, u, w), q(17.6, t, z), q(17.6, t, z + .9), q(17.6, u, w + .9)])
        M.cara('ladrillo', [q(18, t, z + .9), q(18, u, w + .9), q(17.6, u, w + .9), q(17.6, t, z + .9)])
    for x, z, sg in ((A0, 7.3, 1), (A1, 10.5, -1)): M.cara('ladrillo', [(*pol(r, x), h) for r, h in ((12, -3), (18, -3), (18, z + .9), (17.6, z + .9), (17.6, z), (12, z))][::sg])

    # ---- Cuerpo bajo occidental y sur, con cubierta transitable
    Z = 7.4
    cuerpo = [(-29.8, 25.3), (-34, 16.1), (-36.7, 17.3), (-40.9, 8.1)] + arco(5, G(70), G(243), 10 if cerca else 6, (-42.6, 3.4))[1:] + [(-49.1, -10.4), (-46.3, -11.6), (-48, -15.3), (-44.1, -17.1), (-44.8, -18.6),
              (-33.2, -23.8), (-20, 5.6), (-10, 1.1), (-23.1, -28.3), (-16.9, -31.1), (-14.0, -29.5), (-6.8, -15.4), (9.4, -16.1), (12.4, -21.8), (13.7, -14), (14.9, -7.4), (15.2, -1.3), (14.1, 11)] + arco(12, G(4), T1, 8) + [(-9.1, 16.1)]
    cuerpo = [p for i, p in enumerate(cuerpo) if math.dist(p, cuerpo[i - 1]) > .4]
    M.prisma('ladrillo', cuerpo, -3, Z, 'ladrillo-piso')
    for a, b in zip(cuerpo, cuerpo[1:]):
        if math.dist(a, b) < 1.2 or math.hypot(a[0] - CX, a[1] - CY) < 13.5: continue
        W = Muro(M, a, b)
        W.bloque('ladrillo', 0, W.L, Z - .05, Z + .75, .06, -.35)
        if W.L > 6:                                       # ventana corrida entre dos antepechos (foto del costado occidental)
            W.rect('vidrio', .9, W.L - .9, 4.7, 6.3, .03); W.bloque('concreto', .7, W.L - .7, 4.5, 4.7, .16); W.bloque('concreto', .7, W.L - .7, 6.3, 6.45, .16)
            if cerca:
                j = round((W.L - 1.8) / 1.9)
                for i in range(j + 1): s = .9 + (W.L - 1.8) * i / j; W.bloque('metal-perfil', s - .05, s + .05, 4.7, 6.3, .1)
    # Escalera de la terraza norte al costado occidental (doce gradas en la foto)
    E = Marco(*pol(0, 0), 156); k = 12 if cerca else 4
    for i in range(k): M.prisma('ladrillo-piso', E.rect(41.2 , 45.6, .5 + 4.4 * i / k, .5 + 4.4 * (i + 1) / k), T - .5, T + 2.0 * (i + 1) / k)
    M.prisma('ladrillo', E.rect(40.6, 41.15, .1, 5.2), T - .5, T + 2.4); M.prisma('ladrillo', E.rect(45.65, 46.2, .1, 5.2), T - .5, T + 2.4)
    M.prisma('ladrillo', E.rect(30.5, 46.2, 4.95, 9.5), T - .5, T + 1.98, 'cesped')
    # Fuente escalonada de la entrada, entre dos muros
    F = Marco(-20, 5.6, -114); an = 13.2                    # u baja hacia la calle, v al oriente
    for i in range(6):
        z = 3.2 - .55 * i; M.prisma('concreto', F.rect(1.5 + i * 5, 6.5 + i * 5, 2.8, an - 2.8), -3, z); M.prisma('agua', F.rect(1.9 + i * 5, 6.5 + i * 5 - .45, 3.2, an - 3.2), z - .1, z + .03)
        for v0, v1 in ((.02, 2.8), (an - 2.8, an - .02)): M.prisma('ladrillo-piso', F.rect(1.5 + i * 5, 6.5 + i * 5, v0, v1), -3, z + .1)

    # ---- Cilindro oriental de ladrillo sobre pilotes, con linterna de vidrio
    c = (28.3, 8.9); n = 22 if cerca else 12
    M.prisma('ladrillo', arco(16.9, G(-141), G(4), n, c) + [(28.3, 8.9)], 4.2, 10.8, 'ladrillo-piso', base=True)
    revolucion(M, 'ladrillo-oscuro', *c, [(16.95, 10.3), (17.05, 10.35), (17.05, 10.8), (16.5, 10.8), (16.5, 10.75)], n, G(-141), 0, G(144))
    M.prisma('vidrio', arco(13, G(-138), G(-4), n // 2, c) + [(28.3, 9.0)], -3, 4.25)
    for a in (-128, -104, -80, -56, -32, -10): revolucion(M, 'concreto', *pol(15.8, G(a), c), [(.42, -3), (.42, 4.25)], 10 if cerca else 5)
    if cerca: parteluces(13.05, .1, 13.05, 4.2, 22, G(-138), G(-4), c)
    W = Muro(M, pol(16.9, G(-10), c), pol(16.9, G(-3), c)); W.rect('vidrio', .2, W.L - .15, 7.2, 9.7, .1); W.bloque('concreto', .05, .2, 7.1, 9.8, .2); W.bloque('concreto', .05, W.L, 9.7, 9.85, .2)
    l, a, b = (28.5, 3.6), G(-196), G(16)
    revolucion(M, 'vidrio', *l, [(9.6, 10.75), (8.7, 12.75)], n, a, 0, b - a)
    M.prisma('concreto', arco(9.3, a, b, n, l), 12.7, 13.5, 'concreto-cubierta', base=True)
    M.cara('concreto', [(*pol(9.6, b, l), 10.7), (*pol(9.6, a, l), 10.7), (*pol(8.7, a, l), 12.75), (*pol(8.7, b, l), 12.75)])
    if cerca: parteluces(9.66, 10.8, 8.76, 12.75, 26, a, b, l)
    # Losas de concreto que cruzan el patio hasta el auditorio (foto de 2023)
    pas = [(29.2, -7.4), (31.4, -48.2), (34.6, -47.6), (32.6, -6.8)]
    M.prisma('concreto', pas, 2.9, 3.9, 'ladrillo-piso', base=True); M.prisma('concreto', pas, 6.1, 6.5, 'concreto-cubierta', base=True)
    M.prisma('concreto', [(34.2, -47.6), (34.6, -47.6), (32.6, -6.8), (32.2, -6.8)], 3.85, 4.5)
    for i in range(5):
        x, y = 31.9 + .45 * i * .5, -11 - i * 4.1
        revolucion(M, 'concreto', x, y, [(.32, -3), (.32, 2.95)], 8 if cerca else 4); revolucion(M, 'concreto', x, y, [(.25, 3.9), (.25, 6.15)], 8 if cerca else 4)

    # ---- Auditorio: cuerpo en cuarto de círculo con claraboyas y cuerpo alto de techo inclinado
    cu = arco(21.7, G(-134), G(-84), 10 if cerca else 5, (30.1, -28.1)) + [(30.6, -28.1), (11.4, -21.7), (10.4, -26.7), (9.4, -29.2), (9.6, -35.3), (11.8, -42)]
    M.prisma('ladrillo', cu, -3, 7.4, 'concreto-cubierta')
    for i in range(len(cu) - 4):
        W = Muro(M, cu[i], cu[i + 1])
        W.bloque('ladrillo', 0, W.L, 7.35, 7.9, .05, -.35); W.bloque('concreto', 0, W.L, 2.9, 3.9, .5); W.bloque('concreto', 0, W.L, 5.9, 6.1, .14)
    W = Muro(M, cu[10 if cerca else 5], (30.6, -28.1))
    for s in (1.2, 5.5): W.rect('vidrio', s, s + 1.0, .3, 2.5, .04)
    D = Marco(12.5, -42, 71)
    for i in range(6):                                    # dientes de sierra
        u = 1.0 + i * 3.0; v0, v1 = -14.5, -3.5; q = lambda a, b, h: (*D(a, b), h)
        M.cara('vidrio', [q(u, v1, 7.45), q(u, v0, 7.45), q(u, v0, 8.9), q(u, v1, 8.9)]); M.cara('concreto-cubierta', [q(u, v0, 8.9), q(u + 2.7, v0, 7.45), q(u + 2.7, v1, 7.45), q(u, v1, 8.9)])
        M.cara('concreto', [q(u, v0, 7.45), q(u + 2.7, v0, 7.45), q(u, v0, 8.9)]); M.cara('concreto', [q(u + 2.7, v1, 7.45), q(u, v1, 7.45), q(u, v1, 8.9)])
    B = Marco(-14.9, -33.6, -24); q = lambda a, b, h: (*B(a, b), h); L_, V_, zs, zn = 17.0, 21.5, 12.0, 8.6
    M.cara('concreto-cubierta', [q(0, 0, zs), q(L_, 0, zs), q(L_, V_, zn), q(0, V_, zn)])
    M.cara('ladrillo', [q(0, 0, -3), q(L_, 0, -3), q(L_, 0, zs), q(0, 0, zs)]); M.cara('ladrillo', [q(L_, V_, -3), q(0, V_, -3), q(0, V_, zn), q(L_, V_, zn)])
    M.cara('ladrillo', [q(L_, 0, -3), q(L_, V_, -3), q(L_, V_, zn), q(L_, 0, zs)]); M.cara('ladrillo', [q(0, V_, -3), q(0, 0, -3), q(0, 0, zs), q(0, V_, zn)])
    for u0, u1 in ((-.06, .4), (L_ - .4, L_ + .06)):
        for x, sg in ((u0, -1), (u1, 1)): f = [q(x, 0, zs - .3), q(x, V_, zn - .3), q(x, V_, zn + .55), q(x, 0, zs + .55)]; M.cara('concreto', f[::sg])
        M.cara('concreto', [q(u0, 0, zs + .55), q(u1, 0, zs + .55), q(u1, V_, zn + .55), q(u0, V_, zn + .55)])
        M.cara('concreto', [q(u0, 0, zs - .3), q(u1, 0, zs - .3), q(u1, 0, zs + .55), q(u0, 0, zs + .55)]); M.cara('concreto', [q(u1, V_, zn - .3), q(u0, V_, zn - .3), q(u0, V_, zn + .55), q(u1, V_, zn + .55)])
    W = Muro(M, B(0, 0), B(L_, 0)); W.bloque('concreto', 0, W.L, 5.9, 6.2, .14); W.bloque('concreto', 0, W.L, 2.9, 3.9, .5); W.rect('vidrio', 2, L_ - 2, 4.2, 5.5, .04)

    # Volúmenes inclinados de ladrillo que traen luz por el techo
    for x, y, g_ in ((-22, 12, 66), (-31, -4, 66), (-7, -6, 66), (8, -10, 156)):
        E = Marco(x, y, g_); q = lambda a, b, h: (*E(a, b), h); a, b, z, h = 5.2, 3.0, Z, Z + 2.6
        M.cara('ladrillo', [q(0, 0, z), q(a, 0, z), q(a, 0, h)]); M.cara('ladrillo', [q(a, b, z), q(0, b, z), q(a, b, h)])
        M.cara('ladrillo-oscuro', [q(0, 0, z), q(a, 0, h), q(a, b, h), q(0, b, z)]); M.cara('vidrio', [q(a, 0, z), q(a, b, z), q(a, b, h), q(a, 0, h)])
    return M
