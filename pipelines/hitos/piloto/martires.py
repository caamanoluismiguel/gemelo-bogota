"""Obelisco a Los Mártires. Gradas, dado de piedra con cuatro águilas, pedestal con lápidas y obelisco de sillares."""
import math
from piezas import Malla, Muro, Marco, revolucion

PROCEDENCIA = ('MEDIDO: nada del monumento; Catastro no lo dibuja. '
               'DEDUCIDO: todas las proporciones por la altura citada de 17 m (es.wikipedia.org, fuente secundaria) en «2018 Bogotá - Obelisco de la Plaza de Los Mártires.jpg»: dado de 4,5 m, cuatro gradas, pedestal y aguja; ménsulas de esquina, águilas, urnas y lápidas en «BOG Mártires zócalo óbelisco.JPG» y «Los Mártires Obelisco.JPG». '
               'SUPUESTO: giro de la base, igual al de las manzanas vecinas de Catastro. Las águilas son un volumen simple y las lápidas van sin texto.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 17.0, 'altura_tipo': 'citada', 'altura_fuente': 'es.wikipedia.org, Monumento a los Mártires (Bogotá)'}
HUELLAS = []
FOTOS = ['File:BOG Mártires zócalo óbelisco.JPG', 'File:2018 Bogotá - Obelisco de la Plaza de Los Mártires.jpg', 'File:Los Mártires Obelisco.JPG', 'File:Bogotá, obelisco de Los Mártires.JPG']
ORIGEN = (-74.08173, 4.60184)
COLORES = {'piedra': ((196, 182, 152), .95, 0), 'piedra-ocre': ((208, 182, 134), .95, 0), 'piedra-gris': ((176, 164, 140), .95, 0), 'piedra-junta': ((146, 134, 110), 1, 0), 'marmol': ((234, 232, 226), .6, 0), 'hierro': ((58, 48, 40), .7, .3)}
m = Marco(0, 0, -33)
ANILLOS = [[tuple(round(c, 2) for c in p) for p in m.rect(-4.65, 4.65, -4.65, 4.65)]]   # la grada de abajo; Catastro no dibuja el monumento
SOMBRA_EXTRA = [(0, 0, 2.2, 2.9), (0, 0, .7, 16.5)]
CAMARAS = [((-4.2, -19, 1.7), (.3, 0, 7.4), 24), ((13, -22, 15), (0, 0, 6.5), 32), ((-5.5, -7.5, 1.9), (0, 0, 3.0), 24)]
SOL = 200
Z0, Z1, Z2 = .64, 2.95, 5.55                      # tope de gradas, del dado y del pedestal


def hacer(cerca=True):
    M = Malla('martires')

    def tronco(mat, x, y, a0, a1, z0, z1, tapa=False, base=False):
        """Tronco de pirámide de base cuadrada; a = medio lado."""
        p, q = [[(*m(x + u * a, y + v * a), z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, z in ((a0, z0), (a1, z1))]
        for i in range(4): j = (i + 1) % 4; M.cara(mat, [p[i], p[j], q[j], q[i]] if a1 > .01 else [p[i], p[j], q[i]])
        if tapa: M.cara(mat, q)
        if base: M.cara(mat, p[::-1])

    def perfil(mat, x, y, ps):
        for (a, z), (b, w) in zip(ps, ps[1:]):
            if w > z: tronco(mat, x, y, a, b, z, w)
            else:                                  # vuelo o retallo a nivel
                P, Q = [[(*m(x + u * k, y + v * k), z) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (a, b)]
                for i in range(4): j = (i + 1) % 4; M.cara(mat, [P[i], P[j], Q[j], Q[i]])

    for i in range(4): a = 4.65 - .52 * i; M.prisma('piedra-gris' if i % 2 else 'piedra', m.rect(-a, a, -a, a), -3 if not i else .16 * i - .02, .16 * (i + 1))
    A = 2.25; M.prisma('piedra', m.rect(-A, A, -A, A), Z0 - .02, Z1, 'piedra-gris')
    lados = [Muro(M, m(-A, -A), m(A, -A), 8), Muro(M, m(A, -A), m(A, A), 8), Muro(M, m(A, A), m(-A, A), 8), Muro(M, m(-A, A), m(-A, -A), 8)]

    def lapida(W, c, z, w, h, d=.05):
        """Lápida de cantos recortados."""
        k = h * .28 if cerca else 0
        W.plano('marmol', [(c - w + k, z), (c + w - k, z), (c + w - k, z + k * .6), (c + w, z + k * .6), (c + w, z + h - k * .6), (c + w - k, z + h - k * .6), (c + w - k, z + h), (c - w + k, z + h), (c - w + k, z + h - k * .6), (c - w, z + h - k * .6), (c - w, z + k * .6), (c - w + k, z + k * .6)] if cerca else [(c - w, z), (c + w, z), (c + w, z + h), (c - w, z + h)], d)

    for n, W in enumerate(lados):
        if cerca:                                   # hiladas de sillares con tonos alternos
            zs = [Z0, 1.12, 1.6, 2.08, 2.52, Z1]
            for i, (a, b) in enumerate(zip(zs, zs[1:])):
                if i: W.rect('piedra-junta', 0, W.L, a - .012, a + .012, .012)
                xs = [.0] + [W.L * (k + (.5 if i % 2 else 0)) / 5 for k in range(1, 5)] + [W.L]
                for k, (s, t) in enumerate(zip(xs, xs[1:])):
                    if k: W.rect('piedra-junta', s - .01, s + .01, a, b, .012)
                    if (k * 3 + i * 5 + n) % 7 in (0, 3): W.rect('piedra-ocre' if (k + i + n) % 2 else 'piedra-gris', s + .012, t - .012, a + .012, b - .012, .006)
            W.bloque('piedra-gris', W.L / 2 - .15, W.L / 2 + .15, 1.95, 2.28, .12); W.bloque('hierro', W.L / 2 - .06, W.L / 2 + .06, 1.98, 2.1, .2, .1)
        lapida(W, W.L / 2, 2.44, .98, .36)
        # urna de remate alargado sobre cada lado del dado
        x, y = [(0, -1.45), (1.45, 0), (0, 1.45), (-1.45, 0)][n]; r = (lambda a, b: m.rect(x - a, x + a, y - b, y + b)) if n % 2 == 0 else (lambda a, b: m.rect(x - b, x + b, y - a, y + a))
        for a, b, z, w, c in ((.95, .42, Z1 - .02, 3.08, 'piedra'), (.72, .3, 3.08, 3.42, 'piedra'), (.88, .4, 3.42, 3.52, 'piedra-gris')): M.prisma(c, r(a, b), z, w, base=cerca)
        p, q = [(*k, 3.52) for k in r(.88, .4)], [(*k, 3.66) for k in r(.6, .16)]
        for i in range(4): j = (i + 1) % 4; M.cara('piedra', [p[i], p[j], q[j], q[i]])
        M.cara('piedra', q)
    # esquinas: ménsula estriada, capitel, tambor con guirnalda y águila
    n = 10 if cerca else 6
    for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = m(u * (A - .08), v * (A - .08))
        revolucion(M, 'piedra-gris', x, y, [(.1, 1.42), (.2, 1.5), (.33, 2.4), (.33, 2.52), (.44, 2.56), (.44, 2.66), (.58, 2.78), (.58, 2.95), (.36, 3.0), (.34, 3.42), (.4, 3.46), (.4, 3.54), (0, 3.56)] if cerca else [(.12, 1.42), (.33, 2.45), (.58, 2.8), (.58, 2.95), (.36, 2.97), (.36, 3.54), (0, 3.55)], n)
        if cerca:
            for k in range(8): t = 2 * math.pi * k / 8; c, s = math.cos(t), math.sin(t); w = .03; M.cara('piedra-junta', [(x + .22 * c + w * s, y + .22 * s - w * c, 1.6), (x + .22 * c - w * s, y + .22 * s + w * c, 1.6), (x + .335 * c - w * s, y + .335 * s + w * c, 2.38), (x + .335 * c + w * s, y + .335 * s - w * c, 2.38)])
        revolucion(M, 'piedra', x, y, [(.14, 3.54), (.24, 3.75), (.2, 3.98), (.1, 4.1), (.12, 4.2), (0, 4.3)] if cerca else [(.22, 3.54), (.2, 4.0), (0, 4.3)], 8 if cerca else 4)
        d = math.atan2(*(m(u, v)[::-1])); f = (math.cos(d), math.sin(d)); t = (-f[1], f[0]); P = lambda a, b, z: (x + f[0] * a + t[0] * b, y + f[1] * a + t[1] * b, z)
        for s in (-1, 1):                          # alas plegadas, con el hombro alto
            q = [P(-.12, s * .12, 3.6), P(.1, s * .2, 3.7), P(.12, s * .3, 4.0), P(.02, s * .27, 4.2), P(-.14, s * .16, 4.0)]
            M.cara('piedra', q); M.cara('piedra', q[::-1])
        if cerca: a, b, c, e = P(.1, -.05, 4.23), P(.1, .05, 4.23), P(.26, 0, 4.14), P(.1, 0, 4.12); M.cara('piedra-gris', [a, c, b][::-1]); M.cara('piedra-gris', [a, e, c][::-1]); M.cara('piedra-gris', [b, c, e][::-1])
    # pedestal con lápidas enmarcadas
    perfil('piedra', 0, 0, [(1.05, Z1 - .02), (1.05, 3.2), (.92, 3.28), (.86, 3.5), (.8, 3.56), (.8, 5.1), (.86, 5.16), (.88, 5.26), (.98, 5.32), (.98, 5.4), (.8, 5.47), (.72, Z2)] if cerca else [(1.05, Z1), (.86, 3.5), (.8, 3.56), (.8, 5.1), (.98, 5.32), (.98, 5.4), (.72, Z2)])
    a = .8
    for p, q in (((-a, -a), (a, -a)), ((a, -a), (a, a)), ((a, a), (-a, a)), ((-a, a), (-a, -a))):
        W = Muro(M, m(*p), m(*q), 6)
        if cerca:
            W.rect('piedra-gris', .14, W.L - .14, 3.68, 5.04, .012); W.rect('piedra-junta', .2, W.L - .2, 3.74, 4.98, .02)
        W.rect('marmol', .25, W.L - .25, 3.8, 4.92, .03)
    # aguja de sillares con hiladas alternas
    N = 20 if cerca else 10; R = lambda z: .6 - (.6 - .235) * (z - Z2) / (16.55 - Z2); tono = 'piedra piedra-ocre piedra piedra piedra-ocre piedra piedra-ocre'.split()
    for i in range(N):
        z0, z1 = Z2 + (16.55 - Z2) * i / N, Z2 + (16.55 - Z2) * (i + 1) / N; tronco(tono[i % 7], 0, 0, R(z0), R(z1), z0, z1)
        if cerca:
            tronco('piedra-junta', 0, 0, R(z1) + .006, R(z1) + .006, z1 - .012, z1 + .012)
            for k in range(4):                     # un sillar de otro tono en cada cara
                if (i + k) % 3 == 0:
                    c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; (u, v), (s, t) = c[k], c[(k + 1) % 4]; r0, r1 = R(z0) + .005, R(z1) + .005; e = lambda r, f, z: (*m(r * (u + (s - u) * f), r * (v + (t - v) * f)), z)
                    f0, f1 = (0, .45) if i % 2 else (.5, 1); M.cara('piedra-gris' if i % 4 == 1 else 'piedra-ocre', [e(r0, f0, z0 + .02), e(r0, f1, z0 + .02), e(r1, f1, z1 - .02), e(r1, f0, z1 - .02)])
    tronco('piedra', 0, 0, .235, 0, 16.55, 17.0)
    return M
