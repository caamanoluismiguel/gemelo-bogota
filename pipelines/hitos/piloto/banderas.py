"""Monumento a las Banderas: veinte astas con pedestal de seis figuras, en rueda alrededor de un asta central. Planta: OpenStreetMap."""
import json, math, os
from piezas import Malla, revolucion

PROCEDENCIA = ('MEDIDO: posición de las veinte astas, del centro y de los jardines radiales, de OpenStreetMap (© colaboradores de OpenStreetMap, ODbL); el monumento no está en Catastro. '
               'CITADO: astas de 25 m, 1948, del escultor Alonso Neira Martínez (eltiempo.com/bogota/restauracion-al-monumento-a-las-banderas-369832); 120 figuras en veinte columnas (bogota.gov.co). Se toman los 25 m desde el piso de la plaza. '
               'DEDUCIDO: pedestal de unos 5 m, tres coronas de hojas, gradas, asta central de unos 29 m y orden de las banderas (alfabético, en el sentido del reloj, con Argentina junto al paso peatonal del oriente), por proporción y lectura de las fotos aéreas de bogota.gov.co. '
               'SUPUESTO: tamaño, viento y tono de las telas, que van en franjas lisas, sin escudos ni estrellas; plantas de cada jardín, que cambian con el tiempo. Las figuras femeninas van simplificadas, todas iguales y sin rasgos: no son un retrato de la escultura. No se modelan volutas ni inscripciones.')
HUELLAS = []
FOTOS = []                                                     # las de Commons revisadas no muestran el monumento
ORIGEN = (-74.148, 4.6313)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 25, 'altura_que': 'el asta central', 'altura_tipo': 'citada', 'altura_fuente': 'El Tiempo, alto de las astas'}
COLORES = {'concreto-claro': ((226, 220, 206), .9, 0), 'concreto-rosa': ((190, 146, 122), .95, 0), 'piso-adoquin': ((172, 162, 142), 1, 0), 'follaje': ((112, 122, 62), 1, 0), 'follaje-rojizo': ((112, 78, 70), 1, 0),
           'tela-amarilla': ((244, 200, 40), .8, 0), 'tela-azul': ((32, 62, 140), .8, 0), 'tela-roja': ((200, 36, 44), .8, 0), 'tela-verde': ((24, 128, 70), .8, 0), 'tela-celeste': ((120, 180, 222), .8, 0)}
HU = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'banderas-huella.json')))
CX, CY = HU['centro']; ASTAS = [tuple(p) for p in HU['astas']]; RP = 41.5
polar = lambda r, g, x=CX, y=CY: (x + r * math.cos(math.radians(g)), y + r * math.sin(math.radians(g)))
ANILLOS = [[tuple(round(c, 2) for c in polar(RP, 15 * k)) for k in range(24)]]
SUELO_EN = [(CX, CY)] + [tuple(round(c, 1) for c in polar(r, 45 * k + 9)) for r in (20, 37) for k in range(8)]
SOMBRA_EXTRA = [(x, y, r, h) for x, y in ASTAS for r, h in ((.95, 4.9), (.12, 25))] + [(CX, CY, 1.4, 4.5), (CX, CY, .15, 29)]
CAMARAS = [((*polar(93, 13), 25), (CX, CY, 8.5), 27), ((*polar(80, 200), 62), (CX, CY, 2), 27), ((ASTAS[7][0] + 7.5, ASTAS[7][1] - 3.2, 1.7), (*ASTAS[7], 3.1), 30)]
SOL = 60
A, Z, R, B, V, C = 'tela-amarilla', 'tela-azul', 'tela-roja', 'concreto-claro', 'tela-verde', 'tela-celeste'
franjas = lambda *c: [(0, 1, 1 - (i + 1) / len(c), 1 - i / len(c), m) for i, m in enumerate(c)]
palos = lambda *c: [(i / len(c), (i + 1) / len(c), 0, 1, m) for i, m in enumerate(c)]
# Alfabético en el sentido del reloj desde Argentina (asta 7 de la lista). Cada paño: de u a u, de v a v, color.
PANOS = [franjas(C, B, C), franjas(R, A, V), [(0, 1, 0, 1, V)], [(0, .33, .5, 1, Z), (.33, 1, .5, 1, B), (0, 1, 0, .5, R)],                       # Argentina, Bolivia, Brasil, Chile
         [(0, 1, .84, 1, Z), (0, 1, .67, .84, B), (0, 1, .33, .67, R), (0, 1, .16, .33, B), (0, 1, 0, .16, Z)], franjas(Z, B, Z, B, Z),               # Costa Rica, Cuba
         [(0, 1, .5, 1, A), (0, 1, .25, .5, Z), (0, 1, 0, .25, R)], franjas(Z, B, Z),                                                                  # Ecuador, El Salvador
         [(0, .4, .43, 1, Z)] + [(.4 if i > 2 else 0, 1, i / 7, (i + 1) / 7, B if i % 2 else R) for i in range(7)],                                    # Estados Unidos
         palos(C, B, C), franjas(Z, R), franjas(Z, B, Z), palos(V, B, R), franjas(Z, B, Z),                                                            # Guatemala, Haití, Honduras, México, Nicaragua
         [(0, .5, .5, 1, B), (.5, 1, .5, 1, R), (0, .5, 0, .5, Z), (.5, 1, 0, .5, B)], franjas(R, B, Z), palos(R, B, R),                               # Panamá, Paraguay, Perú
         [(0, .42, .6, 1, Z), (.58, 1, .6, 1, R), (0, .42, 0, .4, R), (.58, 1, 0, .4, Z), (.42, .58, 0, 1, B), (0, .42, .4, .6, B), (.58, 1, .4, .6, B)],   # República Dominicana
         franjas(B, Z, B, Z, B, Z, B), franjas(A, Z, R)]                                                                                              # Uruguay, Venezuela


def hacer(cerca=True):
    M = Malla('banderas')
    rev = lambda m, x, y, p, n, g=0.0: revolucion(M, m, x, y, p, n, g)

    # Plaza, jardines radiales y centro
    M.prisma('piso-adoquin', [polar(RP, 360 * k / 40) for k in range(40)], -3, .05)
    for k in range(20):
        g = 99 + 18 * k; n = 2 if cerca else 1; p = [polar(9.6, g - 4.8), *(polar(29.6, g - 5.2 + 10.4 * i / n) for i in range(n + 1)), polar(9.6, g + 4.8)]
        M.prisma('follaje-rojizo' if k % 2 else 'follaje', p, 0, .55 if k % 2 else .8)
    n = 32 if cerca else 14
    rev('concreto-claro', CX, CY, [(8.9, 0), (8.9, .3), (3.7, .3), (3.7, .7), (3.0, .7), (3.0, 1.1), (1.55, 1.1), (1.5, 2.5), (1.12, 2.5), (1.08, 3.6), (.7, 3.6), (.66, 4.5), (.16, 4.5), (.08, 29), (0, 29.1)], n)

    def corona(x, y, r0, r1, z0, z1, n):
        """Corona de hojas: el borde sale y baja en cada punta."""
        for i in range(n):
            g = [360 * (i + t) / n for t in (0, .5, 1)]; a, b, c = (polar(r0, t, x, y) for t in g); d, f = (polar(r1 * .84, t, x, y) for t in (g[0], g[2])); e = polar(r1, g[1], x, y)
            M.cara('concreto-rosa', [(*a, z0), (*c, z0), (*e, z1 - .1)]); M.cara('concreto-rosa', [(*a, z0), (*e, z1 - .1), (*d, z1)]); M.cara('concreto-rosa', [(*c, z0), (*f, z1), (*e, z1 - .1)])
            M.cara('concreto-rosa', [(*d, z1), (*e, z1 - .1), (*f, z1), (x, y, z1 + .02)])

    def figura(x, y, g):
        """Figura de pie, simplificada y sin rasgos; la espalda queda contra la columna."""
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); q = lambda w, d, z: (x + d * c - w * s, y + d * s + w * c, z)
        S = [(.13, .15, 1.3), (.15, .16, 1.75), (.235, .21, 2.18), (.18, .16, 2.5), (.285, .19, 2.86), (.07, .1, 3.0), (.12, .19, 3.14), (.06, .1, 3.32)] if cerca else [(.2, .18, 1.3), (.17, .16, 3.3)]
        for (w0, d0, z0), (w1, d1, z1) in zip(S, S[1:]):
            p = [[(-w, -.1), (-w * .55, d), (w * .55, d), (w, -.1)] if cerca else [(-w, -.1), (0, d + .06), (w, -.1)] for w, d in ((w0, d0), (w1, d1))]
            for a, b, e, f in zip(p[0], p[0][1:], p[1][1:], p[1]): M.cara(B, [q(*a, z0), q(*b, z0), q(*e, z1), q(*f, z1)])

    for k, (x, y) in enumerate(ASTAS):
        rumbo = math.degrees(math.atan2(y - CY, x - CX)); n = 14 if cerca else 6
        rev(B, x, y, [(2.65, 0), (2.65, .28), (2.1, .28), (2.1, .52), (1.05, 1.12)] if cerca else [(2.65, 0), (2.5, .35), (1.05, 1.12)], n)
        if cerca:
            rev('concreto-rosa', x, y, [(1.05, 1.12), (1.05, 1.3), (.62, 1.3), (.56, 3.3)], 9)
            corona(x, y, .56, .98, 3.25, 3.62, 9); rev('concreto-rosa', x, y, [(.54, 3.6), (.5, 4.1)], 9); corona(x, y, .5, .76, 4.05, 4.36, 8); rev('concreto-rosa', x, y, [(.41, 4.34), (.38, 4.65)], 8); corona(x, y, .38, .6, 4.62, 4.9, 7)
        else: rev('concreto-rosa', x, y, [(1.05, 1.12), (.58, 1.3), (.56, 3.3), (.86, 3.6), (.5, 4.9), (0, 4.9)], 5)
        for i in range(6): g = rumbo + 60 * i; figura(*polar(.74, g, x, y), g)
        rev(B, x, y, [(.17, 4.85), (.08, 25), (0, 25.1)], 6 if cerca else 3)
        # Paño al viento del sur, como en las dos fotos aéreas
        L, H, z0, f = 4.8, 3.1, 21.5, k * 1.7; m = 5 if cerca else 1.4
        pt = lambda u, v, o=0.0: (x + o + .5 * u * math.sin(4.6 * u + f) + .35 * u, y + .1 + L * u * .95, z0 + H * v - .7 * u * u - .12 * math.sin(5 * u + f) * u)
        P = PANOS[(k - 7) % 20]
        for u0, u1, v0, v1, c in P:
            j = max(1, round(m * (u1 - u0)))
            for i in range(j): a, b = u0 + (u1 - u0) * i / j, u0 + (u1 - u0) * (i + 1) / j; M.cara(c, [pt(a, v0), pt(b, v0), pt(b, v1), pt(a, v1)])
        for o in (-.09, .09):
            if (k - 7) % 20 == 2:                               # Brasil: rombo y disco
                M.cara(A, [pt(.1, .5, o), pt(.5, .1, o), pt(.9, .5, o), pt(.5, .9, o)][::1 if o > 0 else -1])
                M.cara(Z, [pt(.5 + .15 * math.cos(math.pi * t / 4), .5 + .24 * math.sin(math.pi * t / 4), 2 * o) for t in range(8)][::1 if o > 0 else -1])
            if (k - 7) % 20 == 5: M.cara(R, [pt(0, 0, o), pt(.42, .5, o), pt(0, 1, o)][::1 if o > 0 else -1])   # Cuba: triángulo
    return M
