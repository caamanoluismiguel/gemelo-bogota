"""Museo de Arte Moderno de Bogotá. Planta: Catastro. Muros ciegos de ladrillo, torreón, gradas y lucernario: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, area
from biblioteca_nacional import pano

PROCEDENCIA = ('MEDIDO: planta con sus quiebres, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alto de 13,5 m del muro occidental por proporción con sus 32 m en la foto Mercado de Pulgas San Alejo; torreón y gradas de la misma foto; fachada norte, terraza y lucernario de la aérea del Parque Bicentenario de ProtoplasmaKid. '
               'SUPUESTO: altura del cuerpo oriental y del lucernario, largo del lucernario hacia el sur; costados sur y oriente van lisos porque no hay foto.')
HUELLAS = [610287, 610284, 610285, 610286, 610288, 610289, 610290]
FOTOS = ['File:Mercado de Pulgas San Alejo.jpg', 'File:Vista aérea Bogotá - 24 - Parque Bicentenario.jpg', 'File:Bogota torre Colpatria - panoramio (1).jpg']
ORIGEN = (-74.06933, 4.61022)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 16.6, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((176, 126, 104), .95, 0), 'junta': ((158, 110, 90), .95, 0), 'ladrillo-claro': ((194, 142, 118), .95, 0), 'albardilla': ((146, 96, 78), .95, 0), 'hueco': ((44, 38, 40), .6, 0),
           'vidrio': ((74, 84, 94), .2, .2), 'cubierta': ((112, 62, 60), .7, .1), 'terraza': ((92, 52, 52), .95, 0), 'domo': ((206, 212, 216), .35, .1)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mambo-huella.json')))
m = Marco(0, 0, H['giro_grados'])                       # u: a lo largo del muro occidental, v: hacia la carrera Séptima
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-6, 78, 2.5), c3(4, 0, 7), 38), (c3(62, 42, 48), c3(6, -2, 6), 38), (c3(-38, 30, 6), c3(-4, 2, 8.5), 32)]
SOL = -80


def hacer(cerca=True):
    M = Malla('mambo')
    prof = .5 if cerca else 0

    def cuerpo(p, z1, hondo=1.3, e=.42, huecos={}, z0=-3, mat='ladrillo', suelo='terraza'):
        """Muros con antepecho y terraza hundida. p en ejes del edificio; huecos = {lado: [(s0, s1, z0, z1)]}."""
        p = p if area(p) > 0 else p[::-1]; n = len(p); q = []
        for i in range(n):                              # borde interior del antepecho
            a, b, c = p[i - 1], p[i], p[(i + 1) % n]
            u = [(y[0] - x[0], y[1] - x[1]) for x, y in ((a, b), (b, c))]; u = [(x / math.hypot(x, y), y / math.hypot(x, y)) for x, y in u]
            k = e / (1 + u[0][0] * u[1][0] + u[0][1] * u[1][1])
            q.append((b[0] - (u[0][1] + u[1][1]) * k, b[1] + (u[0][0] + u[1][0]) * k))
        for i in range(n):
            j = (i + 1) % n; W = Muro(M, m(*p[i]), m(*p[j]))
            pano(M, W, mat, z0, z1, huecos.get(i, ()), vidrio='hueco', prof=prof)
            for z in [.9 + 1.15 * k for k in range(int(z1 / 1.15))] if cerca else ():   # hiladas: líneas de junta que saltan los huecos
                s = 0
                for h in sorted(h for h in huecos.get(i, ()) if h[2] < z + .1 and h[3] > z - .05): W.rect('junta', s, h[0], z, z + .05, .03); s = h[1]
                W.rect('junta', s, W.L, z, z + .05, .03)
            M.cara('albardilla', [c3(*p[i], z1), c3(*p[j], z1), c3(*q[j], z1), c3(*q[i], z1)])
            M.cara(mat, [c3(*q[i], z1), c3(*q[j], z1), c3(*q[j], z1 - hondo), c3(*q[i], z1 - hondo)])
        M.cara(suelo, [c3(*x, z1 - hondo) for x in q])

    # Sala principal: muro occidental ciego de 32 m y fachada norte con ranura larga
    N, O = Muro(M, m(24.15, -6.2), m(26.25, 10.65)), Muro(M, m(26.25, 10.65), m(-4.9, 10.5))
    sN = lambda v: (v + 6.2) * N.L / 16.85
    T = [(24.15, -6.2), (26.25, 10.65), (-4.9, 10.5), (-5.2, 5.75), (-8.6, 5.7), (-9.75, -3.5), (-2.4, -4.0), (-2.4, -6.3)]
    cuerpo(T, 13.5, 1.6, huecos={
        0: [(sN(-2.6), sN(7.5), 6.2, 6.95)] + [(sN(v), sN(v) + 1.1, 2.4, 3.5) for v in (-2.4, .6, 4.2, 6.5)],
        1: [(27.0, 27.8, 7.6, 11.4), (25.8, 28.6, .6, 1.8)]})
    # Gradas de ladrillo que bajan hacia el suroriente, siguiendo los quiebres de Catastro
    cuerpo([(-9.76, -3.52), (-10.4, -9.6), (-2.42, -9.6), (-2.42, -4.02)], 11.3, 1, mat='ladrillo-claro')
    cuerpo([(-8.2, -9.62), (-8.4, -11.2), (-2.42, -11.2), (-2.42, -9.62)], 9.6, .8, mat='ladrillo-claro')
    cuerpo([(-6.5, -11.22), (-6.9, -14.1), (-2.42, -14.1), (-2.42, -11.22)], 8.0, .8, mat='ladrillo-claro')
    cuerpo([(24.1, -6.23), (-2.38, -6.32), (-2.5, -16.4), (15.1, -14.8), (15.1, -8.6), (23.8, -8.6)], 10.2, 1.2)
    cuerpo([(23.78, -8.62), (15.12, -8.62), (15.12, -14.8), (19.2, -14.4), (20.1, -14.2), (20.3, -12.2), (21.5, -12.3), (21.7, -10.9), (23.5, -11.2)], 7.4, 1.0,
           huecos={8: [(1.0, 2.0, .3, 2.8)]})
    cuerpo([(15.1, -14.83), (-2.5, -16.43), (-2.6, -17.5), (15.1, -15.8)], 5.6, .5, .25)

    # Torreón del extremo suroccidental: pantallas escalonadas, ranura alta y dos ventanas
    cuerpo([(-4.95, 10.2), (-7.6, 10.2), (-7.6, 5.0), (-4.95, 5.0)], 16.2, .5, .3, z0=0, huecos={0: [(.7, 2.2, 14.9, 15.4)]})
    cuerpo([(-5.02, 9.7), (-7.95, 9.7), (-8.4, 5.72), (-5.25, 5.78)], 12.6, .3, .2, huecos={0: [(.75, 1.6, 10.3, 11.3), (.75, 1.6, 7.4, 8.4)]})
    W = Muro(M, m(-4.9, 10.5), m(-8.05, 10.5)); W.bloque('ladrillo', 0, W.L, -3, 6.6, 0, -.85)
    W = Muro(M, m(-2.7, 10.5), m(-5.6, 10.5))           # cajón vertical que sobresale del muro
    for s, z in ((0, 13.8), (2.4, 12.7)): W.bloque('ladrillo-claro', s, s + .35, 6.6, z, .5, -.8 if s else -.3)
    W.bloque('albardilla', 0, 2.75, 6.35, 6.6, .5, -.2)
    for v, z, u in ((5.6, 16.9, -8.15), (4.2, 15.4, -8.5), (2.2, 14.4, -8.9)):    # planos altos hacia el sur
        M.prisma('ladrillo-claro', m.rect(u, -5.6, v - .45, v), 11.9 if v < 5 else 0, z, 'albardilla')
    M.prisma('ladrillo-claro', m.rect(-8.75, -8.3, 2.2, 5.6), 5, 14.4, 'albardilla', True)
    M.prisma('cubierta', m.rect(-8.0, -4.7, 4.9, 10.6), 16.2, 16.6, base=True)

    # Lucernario: volumen alto con frente de vidrio inclinado y alero
    a0, a1, b0, b1, z0, z1 = -1.6, 20.6, -4.2, 8.9, 11.85, 14.5
    g = lambda u, v, z: c3(u + v * .1, v, z)            # se abre unos 6 grados, como el frente norte
    M.cara('vidrio', [g(a1, b0, z0), g(a1, b1, z0), g(a1 - .9, b1, z1), g(a1 - .9, b0, z1)])
    M.cara('ladrillo', [g(a0, b1, z0), g(a0, b1, z1 - .8), g(a1 - .9, b1, z1), g(a1, b1, z0)])
    M.cara('ladrillo', [g(a0, b0, z0), g(a1, b0, z0), g(a1 - .9, b0, z1), g(a0, b0, z1 - .8)])
    M.cara('ladrillo', [g(a0, b0, z0), g(a0, b0, z1 - .8), g(a0, b1, z1 - .8), g(a0, b1, z0)])
    ab, ar = [], []
    for u, v, z in ((a0 - .3, b0 - .3, z1 - .8), (a1 - .3, b0 - .3, z1 + .02), (a1 - .3, b1 + .3, z1 + .02), (a0 - .3, b1 + .3, z1 - .8)): ab.append(g(u, v, z)); ar.append(g(u, v, z + .3))
    M.cara('cubierta', ar); M.cara('cubierta', ab[::-1])
    for i in range(4): M.cara('cubierta', [ab[i], ab[(i + 1) % 4], ar[(i + 1) % 4], ar[i]])
    for i in range(13 if cerca else 0):                 # juntas alzadas de la cubierta y parteluces del vidrio
        v = b0 + (b1 - b0) * i / 12
        M.cara('albardilla', [g(a0, v - .06, z1 - .8 + .36), g(a1 - .4, v - .06, z1 + .36), g(a1 - .4, v + .06, z1 + .36), g(a0, v + .06, z1 - .8 + .36)])
        if i % 3 == 0: M.cara('albardilla', [g(a1 + .05, v - .12, z0), g(a1 + .05, v + .12, z0), g(a1 - .85, v + .12, z1), g(a1 - .85, v - .12, z1)])
    # Cuatro tragaluces pequeños sobre el antepecho norte
    for v in (-2.2, -.3, 1.3, 3.6):
        s = sN(v); f = lambda d, z: [N.g(s, d, z), N.g(s + 1.2, d, z)]
        A, B, C, D = f(-.1, 13.55), f(-1.0, 13.9), f(-1.0, 12), f(-.1, 13.0)
        M.cara('domo', [A[0], A[1], B[1], B[0]]); M.cara('domo', [B[0], B[1], C[1], C[0]])
        M.cara('domo', [A[0], B[0], C[0], D[0]]); M.cara('domo', [A[1], D[1], C[1], B[1]])
    return M
