"""Centro Urbano Antonio Nariño (CUAN): nueve bloques de 13 pisos, seis de 4 y los edificios comunes. Planta: Catastro. Alzados: fotos publicadas."""
import math
from piezas import Malla, Marco, Muro

PROCEDENCIA = ('MEDIDO: planta de los bloques, los puntos fijos y los edificios comunes, Catastro Bogotá (UAECD, CC BY 4.0); casetas de ascensor, balcones del costado contrario y largo del bloque C2, que Catastro trae recortado, en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: cubierta de los bloques altos a 36,6 m por ajuste de cámara sobre la foto de El Tiempo «Centro Antonio Nariño cumple 60 años» (error cercano a 2 m; J. S. Rivera y D. P. Ramírez, Universidad La Gran Colombia, repository.ugc.edu.co, dan 39 m aproximados); planta libre y corredores abiertos en los pisos 3, 6, 9 y 12, puntos fijos en piedra con celosía de concreto y composición de los bloques de 4 pisos, según esas fotos y ese trabajo de grado, que también da los tipos A, B y C. '
               'SUPUESTO: reparto exacto de balcones y ventanas del costado contrario a los puntos fijos, que es igual en todos los bloques; alzado posterior de los bloques bajos; alturas de los edificios comunes y ubicación de la fachada del teatro. No se modela la parroquia.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 39.6, 'altura_tipo': 'deducida', 'altura_que': 'caseta de ascensores; la cubierta está a 36,6 m'}
HUELLAS = [641766, 645023, 645025, 641754, 641705, 641583, 641584, 641579, 641540, 641571, 641575, 637734, 645030, 645165, 645166, 645167, 645168, 645169, 641767, 641765, 641764, 641763, 641768, 641762, 645021, 645022, 645024, 645026, 645027, 641753, 641755, 641756, 641748, 641703, 641704, 641706, 641707, 641708, 641709,
           641578, 641580, 641585, 641586, 641574, 641541, 641542, 641566, 641588, 641567, 641569, 641570, 641572, 641573, 641761, 641759, 641758, 641757, 641576, 645170, 641568, 637733]
FOTOS = ['https://www.eltiempo.com/bogota/centro-antonio-narino-cumple-60-anos-274704', 'https://repository.ugc.edu.co/bitstreams/28942a64-bfa8-435d-b554-08b78b20f431/download']
ORIGEN = (-74.08851, 4.62776)
COLORES = {'ladrillo': ((176, 88, 62), .95, 0), 'concreto': ((142, 136, 126), .95, 0), 'piedra-amarilla': ((206, 192, 158), .9, 0), 'antepecho-crema': ((222, 212, 186), .95, 0), 'vidrio': ((66, 76, 84), .25, .1),
           'corredor-sombra': ((52, 46, 44), 1, 0), 'panete-blanco': ((232, 231, 226), .95, 0), 'cubierta-gris': ((158, 158, 156), .95, 0), 'bloque-vidrio': ((166, 178, 176), .35, 0), 'celosia': ((92, 88, 82), .95, 0)}
NB, NC = (9.6, 31.9, 59.0, 81.0), (6.2, 21.2, 41.3, 56.6)  # arranque de los puntos fijos; miden 3,9 m
# (x, y, giro, largo, fondo, lado de los puntos fijos)
ALTOS = [(-222.2, -41.4, 83.3, 94.7, 8.6, 1), (-219.5, -160, 83.8, 94.4, 8.5, 1), (13.6, 95.2, 123, 94.8, 9.0, -1), (52.1, 34.9, 83.8, 94.9, 8.8, -1), (116.4, -60.8, 122.7, 94.9, 9.0, -1),
         (44, 149.1, 123.2, 66.2, 7.4, 1), (135, 11.2, 122.6, 66.2, 7.4, 1), (138.2, -200.27, 83.8, 65.9, 8.4, -1), (145.34, -134.65, 83.8, 65.9, 8.4, -1)]
BAJOS = [(-155.7, -153.6, 83.5), (-118.9, -157.7, 84.1), (-82, -161.9, 82.9), (-45.3, -166, 83.5), (-8.6, -170.1, 83.7), (28.3, -174.1, 83.5)]
Z0, H = 3.0, 2.8                                        # planta libre y piso a piso
CAMARAS = [((119, 2, 34), (88, -22, 13), 17), ((-150, -330, 170), (5, -30, 0), 30), ((-137, -118, 1.7), (-120, -132, 5.5), 22)]
SOL = 60


def hacer(cerca=True):
    M = Malla('cuan')

    def vent(W, s0, s1, z, n):
        """Vanos de un paño y piso: por módulo, una ventana alta y angosta y otra mediana."""
        if not cerca: W.rect('vidrio', s0 + .5, s1 - .5, z + 1.15, z + 2.0, .03); return
        p = (s1 - s0) / n
        for i in range(n):
            a = s0 + p * i
            W.rect('vidrio', a + .5 * p / 4.6, a + 1.9 * p / 4.6, z + 1.5, z + 2.15, .03)
            x0, x1 = a + 2.6 * p / 4.6, a + 4.1 * p / 4.6; W.rect('vidrio', x0, x1, z + .95, z + 2.15, .03)

    def alto(x, y, giro, L, B, lado):
        m = Marco(x, y, giro)
        if lado < 0: m = Marco(*m(L, B), giro + 180)    # los puntos fijos quedan siempre hacia +v
        N = NB if L > 80 else NC; N = N if lado > 0 else tuple(sorted(L - n - 3.9 for n in N)); zt = Z0 + 12 * H
        M.prisma('ladrillo', m.rect(0, L, 0, B), Z0, zt, 'cubierta-gris', base=True)
        M.prisma('corredor-sombra', m.rect(1.2, L - 1.2, 1.4, B - 1.4), -3, Z0)
        # Costado de los puntos fijos: corredores abiertos en los pisos 3, 6, 9 y 12
        W = Muro(M, m(L, B), m(0, B)); s = lambda u: L - u
        P = sorted((s(b), s(a)) for a, b in zip((0,) + tuple(n + 3.9 for n in N), N + (L,)))
        for j, (a, b) in enumerate(P):
            n = max(1, round((b - a) / 4.6)); punta = j in (0, len(P) - 1)
            for k in range(12):
                z = Z0 + k * H
                if (k + 2) % 3 == 0 and not punta:
                    W.rect('corredor-sombra', a, b, z + 1.25, z + H, .03)
                    W.rect('antepecho-crema', a, b, z + .05, z + 1.25, .1)
                else: vent(W, a, b, z, n)
                if cerca and k: W.rect('concreto', a, b, z - .14, z + .06, .13)
            for i in range(n + 1) if cerca else ():
                c = min(max(a + (b - a) * i / n, a + .14), b - .14); W.bloque('concreto', c - .14, c + .14, -3, zt, .24, -.2)
            W.bloque('concreto', a, b, zt - .25, zt + .12, .35, -.3) if cerca else W.rect('concreto', a, b, zt - .3, zt, .05)
        # Puntos fijos: frente en piedra y costados de concreto con celosía
        for u in N:
            q = m.rect(u, u + 3.9, B - .3, B + 4.7); M.prisma('concreto', q, -3, zt + .35, 'cubierta-gris')
            F = Muro(M, m(u + 3.9, B + 4.7), m(u, B + 4.7)); F.bloque('piedra-amarilla', -.06, 3.96, -3, zt + .6, .12) if cerca else F.rect('piedra-amarilla', 0, 3.9, -3, zt + .35, .05)
            for i in range(1, 6 if cerca else 1): F.rect('concreto', -.06, 3.96, zt * i / 6 - .02, zt * i / 6 + .02, .14)
            for a, b in (((u, B + 4.7), (u, B)), ((u + 3.9, B), (u + 3.9, B + 4.7))):
                S = Muro(M, m(*a), m(*b)); r = (1.0, 3.6) if a[1] > b[1] else (1.1, 3.7)
                if cerca:
                    for k in range(13): z = max(0, Z0 + (k - 1) * H); S.rect('celosia', *r, z + .35, z + 2.55, .03); S.rect('concreto', *r, z + 1.4, z + 1.5, .05)
                else: S.rect('celosia', *r, .5, zt - .4, .03)
        # Costado contrario: paños de ladrillo y paños de balcones blancos; ascensor al centro
        W = Muro(M, m(0, 0), m(L, 0)); c = (L - 5.4) / 2; g = 4 if L > 80 else 3; p = (c) / g
        T = [(p * i, p * (i + 1), i % 2) for i in range(g)] + [(c + 5.4 + p * i, c + 5.4 + p * (i + 1), (g - 1 - i) % 2) for i in range(g)]
        for a, b, balcon in T:
            for k in range(12):
                z = Z0 + k * H
                if balcon:
                    if cerca: W.rect('corredor-sombra', a, b, z + 1.0, z + H - .1, .03)
                    elif not k: W.rect('corredor-sombra', a, b, Z0 + 1, zt - .1, .03)
                    if cerca: W.bloque('panete-blanco', a, b, z - .1, z + 1.0, .75); W.rect('vidrio', a + .4, b - .4, z + 1.0, z + 2.2, .05)
                    else: W.rect('panete-blanco', a, b, z - .1, z + 1.0, .1)
                else:
                    vent(W, a, b, z, round((b - a) / 4.4))
                    if cerca and k: W.rect('concreto', a, b, z - .12, z + .04, .04)
            if cerca: W.bloque('concreto', a - .1, a + .15, -3, zt, .3, -.2)
        W.bloque('ladrillo', c, c + 5.4, 0, zt + 2.9, .3, -.3)
        M.prisma('ladrillo', m.rect(c, c + 5.4, .25, 4.6), zt, zt + 3.0, 'cubierta-gris')
        for a, b in (((0, B), (0, 0)), ((L, 0), (L, B))): E = Muro(M, m(*a), m(*b)); E.bloque('piedra-amarilla', 0, B, -3, zt + .15, .12) if cerca else E.rect('piedra-amarilla', 0, B, Z0, zt, .05)
        for i in range(1, 2 if cerca else 0): u = L * (i + .3) / g; M.prisma('concreto', m.rect(u, u + 1, B / 2 + .3, B / 2 + 1.1), zt, zt + .7)

    def bajo(x, y, giro):
        m = Marco(x, y, giro); L, B, h, zt = 60.4, 8.5, 2.8, 11.6
        M.prisma('ladrillo', m.rect(0, L, 0, B), -3, zt, 'cubierta-gris'); W = Muro(M, m(L, B), m(0, B))
        for a, b in ((6.4, 12.4), (18.1, 24.3), (36.1, 42.3), (48.2, 54.4)):  # cuerpos blancos salientes
            W.bloque('panete-blanco', a, b, -3, zt + .1, .8, -.1)
            for k in range(4):
                z = .4 + k * h; W.rect('vidrio', a + .7, b - .7, z + .95, z + 2.2, .83)
                for i in range(1, 4 if cerca else 1): c = a + .7 + (b - a - 1.4) * i / 4; W.rect('concreto', c - .03, c + .03, z + .95, z + 2.2, .85)
        for a, b in ((12.4, 18.1), (42.3, 48.2)):            # escaleras tras bloque de vidrio
            W.rect('bloque-vidrio', a + 1.2, b, .2, zt - .2, .04)
            for k in range(1, 5): W.rect('panete-blanco', a, b, k * h - .05, k * h + .3, .06)
            if cerca:
                for i in range(1, 6): c = a + 1.2 + (b - a - 1.2) * i / 6; W.rect('panete-blanco', c - .02, c + .02, .2, zt - .2, .055)
                for i in range(1, 9): W.rect('panete-blanco', a + 1.2, b, zt * i / 9 - .02, zt * i / 9 + .02, .055)
            W.rect('corredor-sombra', b - 1.5, b - .3, 0, 2.3, .08); W.bloque('concreto', b - 1.8, b, 2.35, 2.5, 1.2)
        R = Muro(M, m(0, 0), m(L, 0))
        for w, (a, b, n) in [(W, t) for t in ((0, 6.4, 2), (24.3, 36.1, 4), (54.4, L, 2))] + [(R, t) for t in ((0, 13, 4), (17, 43, 8), (47, L, 4))]:
            for k in range(4):
                z = .4 + k * h
                if not cerca: w.rect('vidrio', a + .7, b - .7, z + 1.0, z + 2.0, .03)
                for i in range(n if cerca else 0): c = a + (b - a) * (i + .5) / n; w.rect('vidrio', c - .8, c + .8, z + .9, z + 2.2, .03); w is W and w.rect('panete-blanco', c - .03, c + .03, z + .9, z + 2.2, .05)
        for a, b in ((13, 17), (43, 47)): R.rect('panete-blanco', a, b, .3, zt - .3, .04); [R.rect('vidrio', a + .8, b - .8, 1 + k * h, 2.4 + k * h, .06) for k in range(4)]
        for a, b in (((0, B), (0, 0)), ((L, 0), (L, B))): Muro(M, m(*a), m(*b)).rect('piedra-amarilla', 0, B, 0, zt - .3, .04)
        for w in (W, R) if cerca else (): w.bloque('concreto', -.2, L + .2, zt - .1, zt + .12, .3 if w is R else 1.0, -.2)

    def comun(p, z, mat='panete-blanco', vanos=True):
        M.prisma(mat, p, -3, z, 'cubierta-gris')
        for a, b in zip(p, p[1:] + p[:1]):
            W = Muro(M, a, b); n = int(W.L // 4)
            if vanos and n > 1:
                for i in range(n) if cerca else ():
                    c = W.L * (i + .5) / n; W.rect('vidrio', c - 1.5, c + 1.5, 1.0, z - .7, .03)
                if not cerca: W.rect('vidrio', .6, W.L - .6, 1.0, z - .7, .03)
            if cerca and W.L > 9: W.bloque('concreto', 0, W.L, z - .35, z + .08, .3)

    for t in ALTOS: alto(*t)
    for t in BAJOS: bajo(*t)
    comun([(-147.9, -69), (-140.3, -8.3), (-166.7, -4.8), (-167.8, -15.2), (-163, -15.9), (-160.9, -15), (-162.9, -32), (-152, -32.3), (-156.4, -67.9)], 4)
    comun([(-112.3, -54.4), (-108.6, -19.9), (-90.6, -22), (-94.5, -55.4), (-87, -56.5), (-86, -48.1), (-83, -48.5), (-82.4, -43.8), (-85.8, -43.2), (-82.1, -14.4), (-115.2, -10.6), (-119.9, -53.5)], 3.8)
    comun([(14.2, -67), (18.7, -25.2), (14.8, -24.5), (15.3, -21.6), (11.7, -21.1), (7.1, -66.5)], 3.8); comun([(39.5, -69.8), (43.9, -27.9), (36.5, -27.2), (32.2, -69)], 3.8)
    comun([(66.1, -84.5), (65.1, -93.3), (72, -94), (70.3, -109.8), (81.2, -111.5), (77.2, -147), (85.2, -148), (89.5, -111.6), (87.9, -111.5), (89.9, -95.9), (91.2, -96.3), (92.4, -87.5)], 4)
    comun([(109.2, -65.2), (90.9, -37.2), (87, -39.8), (96.1, -53.8), (89.7, -58), (98.8, -72.3)], 3.6); comun([(119.5, -155), (134.5, -156.8), (139.4, -106.3), (132.6, -105.5), (132.2, -109.4), (123.9, -108.6), (124, -115.3)], 4)
    # Teatro: volumen de piedra con frente de vidrio, columnas y marquesina
    p = [(-31.5, -78), (-19.2, -46.6), (-19.8, -43.6), (-24.4, -41.5), (-40.4, -54.3), (-51.9, -49.4), (-56.3, -62.9), (-54, -65.7)]
    M.prisma('piedra-amarilla', p, -3, 7.6, 'cubierta-gris'); W = Muro(M, p[-1], p[0]); W.rect('vidrio', 1.2, W.L - 1.2, .3, 6.9, .04); W.bloque('antepecho-crema', .6, W.L - .6, 6.9, 7.5, 1.5); W.bloque('antepecho-crema', 1.2, W.L * .5, 2.9, 3.1, .7)
    for i in range(6): c = 1.4 + (W.L - 2.8) * i / 5; W.bloque('antepecho-crema', c - .2, c + .2, -1, 6.95, .6)
    return M
