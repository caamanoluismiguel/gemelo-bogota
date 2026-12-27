"""Hacienda Santa Bárbara: la casona antigua sobre la carrera séptima. Planta: Catastro y ortoimagen. Alzados: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro as MuroP, barra as barraP, revolucion

PROCEDENCIA = ('MEDIDO: planta de las casas, Catastro Bogotá (UAECD, CC BY 4.0); cumbreras, aleros, patios y cubiertas de vidrio en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: portada de piedra, casa de dos pisos con carpintería roja, arco del patio y galería de madera con fuente por proporción en «Bog. Hacienda Santa Bárbara», «Hacienda Santa Barbara, Bogota», «Contrastes, Hacienda Santa Bárbara» y «Hacienda Santa Bárbara» (error cercano a 0,5 m); la portada se ubicó donde Catastro pasa de dos pisos a uno. '
               'SUPUESTO: número de ejes de ventanas de la calle y alzados de las casas interiores. El patio principal se muestra abierto, como en las fotos; la ortoimagen de 2025 lo muestra con una cubierta liviana. No se modelan los edificios modernos del centro comercial.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 8.8, 'altura_tipo': 'deducida', 'altura_que': 'cumbrera de la casa de dos pisos'}
HUELLAS = [129134, 129136, 129137]
FOTOS = ['File:Bog. Hacienda Santa Bárbara.JPG', 'File:Hacienda Santa Barbara, Bogota.jpg', 'File:Contrastes, Hacienda Santa Bárbara, Bogotá.JPG', 'File:Hacienda Santa Bárbara.jpg', 'File:Lascar Hacienda Santa Barbara (4585251795).jpg']
ORIGEN = (-74.03245, 4.6929)
COLORES = {'cal': ((238, 236, 228), .95, 0), 'teja': ((166, 98, 74), .95, 0), 'teja-oscura': ((122, 70, 54), .95, 0), 'madera-roja': ((172, 34, 38), .7, 0), 'piedra-dorada': ((196, 166, 112), .95, 0),
           'madera-galeria': ((146, 90, 54), .8, 0), 'vidrio': ((74, 78, 80), .25, .1), 'metal-vidriera': ((98, 100, 104), .4, .3), 'piedra-patio': ((152, 146, 134), .95, 0), 'hierro': ((44, 42, 42), .6, .5)}
m = Marco(-72.5, 45.4, 67.9)                            # u hacia el norte por la séptima, v hacia la calle (occidente)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(25.5, 12.5, 1.7), c3(30.5, 0, 3.9), 25), (c3(-26, 34, 40), c3(27, -28, 2), 32), (c3(11.8, -13.6, 1.8), c3(23, -22.5, 3.4), 20)]
SOL = 170


def hacer(cerca=True):
    M = Malla('hacienda-sb')

    class Muro(MuroP):
        def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
            if cerca or d > .5: super().bloque(mat, s0, s1, z0, z1, d, d0)
            else: self.rect(mat, s0, s1, z0, z1, d)
    muro = lambda a, b: Muro(M, m(*a), m(*b), 12 if cerca else 6)
    def barra(M, mat, p, q, r, n=4):
        if cerca: barraP(M, mat, p, q, r, n)

    def agua(p, bajo='madera-roja'):
        """Faldón de teja (u, v, z) con espesor y canales."""
        a, b, c = p[:3]
        nx, ny, nz = ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if nz < 0: p = p[::-1]; nx, ny = -nx, -ny
        M.cara('teja', [c3(*q) for q in p]); M.cara(bajo, [c3(x, y, z - .18) for x, y, z in p[::-1]])
        for q, r in zip(p, p[1:] + p[:1]): M.cara(bajo, [c3(q[0], q[1], q[2] - .18), c3(r[0], r[1], r[2] - .18), c3(*r), c3(*q)])
        L = math.hypot(nx, ny)
        if not cerca or L < 1e-6: return
        ex, ey = -ny / L, nx / L; T = [q[0] * ex + q[1] * ey for q in p]; t = min(T) + .2

        def corte(t):
            r = []
            for i in range(len(p)):
                j = (i + 1) % len(p)
                if (T[i] - t) * (T[j] - t) < 0: k = (t - T[i]) / (T[j] - T[i]); r.append(tuple(p[i][n] + (p[j][n] - p[i][n]) * k for n in range(3)))
            return sorted(r, key=lambda q: q[2])
        while t < max(T) - .2:
            A, B = corte(t), corte(t + .17)
            if len(A) == 2 == len(B):
                f = [A[0], B[0], B[1], A[1]]; w = (f[1][0] - f[0][0]) * (f[2][1] - f[0][1]) - (f[1][1] - f[0][1]) * (f[2][0] - f[0][0])
                M.cara('teja-oscura', [c3(x, y, z + .04) for x, y, z in (f if w > 0 else f[::-1])])
            t += .5

    def casa(u0, u1, v0, v1, z, h, k0=1, k1=1, e=.7, cuerpo=True):
        """Casa con cumbrera en el lado largo; k = 1 faldón en la punta, 0 culata."""
        largo = u1 - u0 >= v1 - v0; g = (lambda s, t, z: (s, t, z)) if largo else (lambda s, t, z: (t, s, z))
        a0, a1, b0, b1 = (u0, u1, v0, v1) if largo else (v0, v1, u0, u1); c = (b0 + b1) / 2; r = (b1 - b0) / 2 + e
        if cuerpo: M.prisma('cal', m.rect(u0, u1, v0, v1), -3, z)
        ex = [e if k else .25 for k in (k0, k1)]; ca, cb = a0 - ex[0] + r * k0, a1 + ex[1] - r * k1; zc = z + h
        A, B, C, D, E, F = g(a0 - ex[0], b0 - e, z), g(a1 + ex[1], b0 - e, z), g(a1 + ex[1], b1 + e, z), g(a0 - ex[0], b1 + e, z), g(ca, c, zc), g(cb, c, zc)
        for f, k in (([A, B, F, E], 1), ([C, D, E, F], 1), ([D, A, E], k0), ([B, C, F], k1)):
            if k: agua([(x, y, w + .12) for x, y, w in f])
        for k, s in ((k0, a0), (k1, a1)):
            if not k: f = [c3(*g(s, b0, z)), c3(*g(s, b1, z)), c3(*g(s, c, zc - .25))]; M.cara('cal', f); M.cara('cal', f[::-1])

    def balcon(W, c, z0, z1, w=.6, reja=True):
        """Puerta ventana roja con marco y baranda de hierro."""
        W.rect('vidrio', c - w, c + w, z0, z1, .03)
        for a, b in ((c - w - .16, c - w), (c + w, c + w + .16)): W.bloque('madera-roja', a, b, z0, z1, .12)
        W.bloque('madera-roja', c - w - .16, c + w + .16, z1, z1 + .16, .12); W.bloque('madera-roja', c - w - .16, c + w + .16, z0 - .12, z0, .16)
        if not cerca: return
        W.rect('madera-roja', c - .06, c + .06, z0, z1, .07); W.rect('madera-roja', c - w, c + w, z0, z0 + .7, .06)
        for i in range(1, 4): z = z0 + .7 + (z1 - z0 - .7) * i / 4; W.rect('madera-roja', c - w, c + w, z - .025, z + .025, .065)
        for s in (-.5, .5): W.rect('madera-roja', c + s * w - .025, c + s * w + .025, z0 + .7, z1, .06)
        if reja:
            W.bloque('hierro', c - w, c + w, z0 + 1.0, z0 + 1.05, .16, .12)
            for i in range(7): s = c - w + .05 + (2 * w - .1) * i / 6; W.rect('hierro', s - .015, s + .015, z0, z0 + 1.0, .14)

    # Casa de dos pisos en torno al patio principal
    ZA, HA = 6.4, 2.3
    casa(0, 30, -11, 0, ZA, HA, 1, 1); casa(22.6, 30, -32, -.4, ZA, HA - .2, 1, 1, .6); casa(19.8, 30, -32, -23.6, ZA, 2.0, 1, 1, .6)
    M.prisma('cal', m.rect(30, 36.4, -32, -.9), -3, 5.0); agua([(30.0, -.9, 6.4), (30.0, -32.3, 6.4), (37.0, -32.3, 5.1), (37.0, -.9, 5.1)])
    W = muro((29.8, 0), (0, 0)); K = [0] + [W.L * (i + .5) / 8 + s for i in range(8) for s in (-.76, .76)] + [W.L]
    for a, b in zip(K[::2], K[1::2]): W.bloque('piedra-dorada', a, b, -3, .95, .08)
    W.bloque('cal', 0, W.L, 3.45, 3.62, .12); W.bloque('cal', 0, W.L, 3.3, 3.45, .06)
    for i in range(8): c = W.L * (i + .5) / 8; balcon(W, c, 3.95, 6.0); balcon(W, c, .35, 2.95, .6)
    for s in (.5, W.L / 2, W.L - .5): W.bloque('madera-roja', s - .06, s + .06, 3.6, 6.3, .14)
    if cerca:                                            # canecillos del alero
        for i in range(38): s = .4 + (W.L - .8) * i / 37; W.bloque('madera-roja', s - .06, s + .06, 6.16, 6.32, .62)
    W = muro((0, 0), (0, -11))
    for i in range(3): c = W.L * (i + .5) / 3; balcon(W, c, 3.95, 6.0); balcon(W, c, .9, 2.8, .55, False)
    W.bloque('piedra-dorada', 0, W.L, -3, .8, .08)

    # Portada de piedra con dintel rojo, dos cartelas y cornisa dentada
    W = muro((36.4, 0), (30, 0)); c = W.L / 2; r = 1.9
    M.prisma('cal', m.rect(30, 36.4, -.9, 0), 4.1, 6.5); W.bloque('madera-roja', c - r - .1, c + r + .1, 3.75, 4.12, .1, -.9)
    for s in (-1, 1):
        a, b = sorted((c + s * r, c + s * (r + 1.2))); W.bloque('piedra-dorada', a, b, -3, 4.1, .32, -.95)
        a, b = sorted((c + s * (r + 1.2), c + s * W.L / 2)); W.bloque('cal', a, b, -3, 4.1, 0, -.9)
        if cerca:                                        # juntas de los sillares
            a, b = sorted((c + s * r, c + s * (r + 1.2)))
            for i in range(1, 7): W.rect('piedra-patio', a, b, i * .6 - .015, i * .6 + .015, .33); k = a + (.45 if i % 2 else .8); W.rect('piedra-patio', k - .015, k + .015, i * .6 - .6, i * .6, .33)
            x = c + s * (r + .55); W.bloque('hierro', x - .05, x + .05, 4.0, 5.0, .45, .33); revolucion(M, 'hierro', *W.l.p(x, .75), [(.05, 3.95), (.16, 4.15), (.24, 4.7), (.3, 4.72), (.05, 5.0), (0, 5.15)], 6)
    W.bloque('piedra-dorada', c - r - .05, c + r + .05, 4.2, 4.68, .1); W.bloque('piedra-dorada', c - 2.75, c + 2.75, 4.82, 5.3, .1)
    W.bloque('cal', 0, W.L, 5.42, 5.52, .2); W.bloque('cal', 0, W.L, 5.7, 5.85, .3); W.bloque('cal', 0, W.L, 5.85, 6.35, .12); W.bloque('cal', -.1, W.L + .1, 6.35, 6.55, .4)
    for i in range(24 if cerca else 0): s = .15 + (W.L - .3) * i / 23; W.bloque('cal', s - .07, s + .07, 5.53, 5.7, .24)
    # Zaguán: portones rojos abiertos, piso y fondo en sombra
    W2 = muro((36.4, -.9), (30, -.9)); W2.rect('hierro', c - r - .1, c + r + .1, .05, 3.75, .04); M.prisma('piedra-patio', m.rect(30.6, 35.8, -.9, .6), -3, .06)
    for s in (-1, 1): x = 33.2 + s * r; p = [c3(x, -.85, .1), c3(x, -.05, .1), c3(x, -.05, 3.7), c3(x, -.85, 3.7)]; q = [(a[0] - s * .06 * math.cos(math.radians(67.9)), a[1] - s * .06 * math.sin(math.radians(67.9)), a[2]) for a in p]; M.cara('madera-roja', q); M.cara('madera-roja', q[::-1])

    # Patio principal: galería de madera en dos pisos, fuente y arco de entrada por el sur
    M.prisma('piedra-patio', m.rect(9.4, 22.6, -23.6, -11), -3, .05)
    for a, b in (((22.6, -23.6), (22.6, -11.0)), ((22.6, -11.0), (9.4, -11.0)), ((9.4, -23.6), (19.8, -23.6))):
        W = muro(b, a); W = W if W.l.n[0] * (m(16, -17)[0] - m(*a)[0]) + W.l.n[1] * (m(16, -17)[1] - m(*a)[1]) > 0 else muro(a, b)
        n = max(3, round(W.L / 2.1)); w = 1.0             # la galería sale un metro del muro
        W.bloque('madera-galeria', 0, W.L, 2.75, 3.75, w, .0); W.bloque('madera-galeria', 0, W.L, 6.05, 6.3, w, w - .2)
        W.rect('vidrio', 0, W.L, 3.75, 6.05, w - .1); W.rect('madera-galeria', 0, W.L, 3.75, 4.2, w - .06)
        for i in range(n + 1):
            s = min(max(W.L * i / n, .1), W.L - .1); W.bloque('madera-galeria', s - .1, s + .1, .05, 6.1, w + .04, w - .18)
            if cerca and 0 < i: W.rect('madera-galeria', s - W.L / n / 2 - .03, s - W.L / n / 2 + .03, 4.2, 6.05, w - .05)
        if cerca:
            for z in (3.0, 3.25, 3.5): W.rect('hierro', 0, W.L, z, z + .02, w + .01)
        for i in range(n): s = W.L * (i + .5) / n; W.rect('vidrio', s - .55, s + .55, .1, 2.4, .04)
        agua([(*m.inv(*W.l.p(0, w + .75)), 6.25), (*m.inv(*W.l.p(W.L, w + .75)), 6.25), (*m.inv(*W.l.p(W.L, -.7)), 6.9), (*m.inv(*W.l.p(0, -.7)), 6.9)], 'madera-galeria')
    x, y = m(15.5, -17.3); k = 16 if cerca else 8
    revolucion(M, 'piedra-dorada', x, y, [(2.2, 0), (2.2, .2), (1.6, .2), (1.6, .75), (1.75, .8), (1.75, .95), (1.45, .95), (1.45, .6), (.3, .6), (.22, 1.4), (.75, 1.65), (.75, 1.75), (.15, 1.75), (.12, 2.2), (.4, 2.35), (0, 2.6)], k)
    W = muro((9.4, -14.4), (9.4, -20.2)); g = W.g; c, r, zi, zt = W.L / 2, 1.55, 3.6, 6.2; n = W.seg
    a = [(c + r, 0)] + [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(c - r, 0)]
    for d, s in ((0, 1), (-.9, -1)):                       # arco real, abierto de lado a lado
        for f in ([(0, 0), (c - r, 0), (c - r, zi), (c - r, zt), (0, zt)], [(c + r, 0), (W.L, 0), (W.L, zt), (c + r, zt), (c + r, zi)], *[[p, (p[0], zt), (q[0], zt), q] for p, q in zip(a[1:-2], a[2:-1])]): W.plano('cal', f[::s], d)
    for p, q in zip(a, a[1:]): M.cara('madera-roja', [g(p[0], 0, p[1]), g(p[0], -.9, p[1]), g(q[0], -.9, q[1]), g(q[0], 0, q[1])][::-1])
    for s, x in ((1, W.L), (-1, 0)): f = [g(x, 0, 0), g(x, -.9, 0), g(x, -.9, zt), g(x, 0, zt)]; M.cara('cal', f if s > 0 else f[::-1])
    for d0, d1 in ((0, .25), (-1.15, -.9)):
        for x0, x1 in ((0, c - r), (c + r, W.L)): W.bloque('piedra-dorada', x0, x1, -1, 1.9, d1, d0)
    W.bloque('cal', -.2, W.L + .2, 6.2, 6.5, .3, -1.2); W.bloque('cal', .2, W.L - .2, 6.5, 7.5, 0, -.9); W.bloque('cal', .1, W.L - .1, 7.5, 7.65, .12, -1.02)
    for i in range(18 if cerca else 0): s = .1 + (W.L - .2) * i / 17; W.bloque('cal', s - .08, s + .08, 6.02, 6.2, .18)
    for v0, v1 in ((-14.4, -11), (-23.6, -20.2)): M.prisma('cal', m.rect(9.4, 10.2, v0, v1), -3, 4.6, 'teja')

    # Casas de un piso al norte
    casa(36.9, 65, -10, 0, 4.2, 2.1, 0, 1); casa(46.8, 56.5, -31.5, -6, 4.2, 2.0, 1, 0, .5); casa(36.9, 56.0, -32, -25.2, 4.2, 1.9, 0, 1, .4); casa(49.5, 60.5, -44, -19.5, 4.4, 2.2, 1, 1); casa(36.7, 48.6, -39.0, -33.0, 4.0, 1.5, 0, 0, .3)
    M.prisma('metal-vidriera', m.rect(37, 46.8, -25.2, -10), 3.5, 4.9)
    if cerca:
        for i in range(1, 6): v = -25.2 + 15.2 * i / 6; M.prisma('hierro', m.rect(37, 46.8, v - .05, v + .05), 4.88, 4.96)
    W = muro((65, 0), (36.9, 0)); W.bloque('piedra-dorada', 0, W.L, -3, .8, .08)
    for i in range(8): balcon(W, W.L * (i + .5) / 8, 1.1, 3.0, .55, False)
    W = muro((65, -10), (65, 0)); W.bloque('piedra-dorada', 0, W.L, -3, .8, .08)
    for i in range(2): balcon(W, W.L * (i + .5) / 2, 1.1, 3.0, .55, False)
    W = muro((60.5, -44), (60.5, -19.5)); W.bloque('piedra-dorada', 0, W.L, -3, .8, .08)
    for i in range(6): balcon(W, W.L * (i + .5) / 6, .3, 2.9, .7, False)

    # Segunda casa, con galerías de lámina roja y pirámide de vidrio sobre su patio
    casa(21.6, 30.6, -71, -45.4, 6.0, 1.9, 0, 0, .3); casa(27.5, 54.5, -79, -70.5, 4.6, 2.0, 0, 0, .4); casa(48, 56.8, -70.5, -46, 4.6, 2.0, 0, 1, .4); casa(34.0, 54, -53, -45.0, 4.6, 1.8, 0, 1, .4)
    for u0, u1, v0, v1 in ((30.6, 35.6, -70.5, -53), (46.8, 48, -70.5, -53), (35.6, 46.8, -55.4, -53), (35.6, 46.8, -70.5, -67.5)): M.prisma('madera-roja', m.rect(u0, u1, v0, v1), 3.4, 4.3, base=True)
    M.prisma('piedra-patio', m.rect(30.6, 48, -70.5, -53), -3, .05); Q = m.rect(35.6, 46.8, -67.5, -55.4)
    M.prisma('metal-vidriera', Q, 4.2, 5.0, base=True)
    for i in range(4): M.cara('metal-vidriera', [(*Q[i], 5.0), (*Q[(i + 1) % 4], 5.0), c3(41.2, -61.45, 7.3)]); barra(M, 'hierro', (*Q[i], 5.03), c3(41.2, -61.45, 7.33), .07)
    for a, b, j, z0, z1 in (((21.6, -45.4), (21.6, -71), 7, 3.6, 5.4), ((21.6, -45.4), (21.6, -71), 7, .9, 2.8), ((27.5, -79), (54.5, -79), 7, 1.2, 3.2), ((56.8, -70.5), (56.8, -46), 6, 1.2, 3.2)):
        W = muro(a, b)
        for i in range(j): balcon(W, W.L * (i + .5) / j, z0, z1, .55, False)
    return M
