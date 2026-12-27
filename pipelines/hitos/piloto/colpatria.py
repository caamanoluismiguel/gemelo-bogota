"""Torre Colpatria. Huella: Catastro (fid 153239 y 154534). Alto total 196 m: Wikipedia, que cita
a SkyscraperPage. Fotos de Commons para la forma. Aletas, vidrio y remate: medidas deducidas."""
import math
from piezas import Malla, Lado, area

PROCEDENCIA = 'MEDIDO: planta, Catastro Bogotá. Alto de 196 m, publicado por ArchDaily. DEDUCIDO: aletas y bandas de piso, contadas en fotos de Commons. SUPUESTO: reparto del remate entre 186 y 196 m.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 196, 'altura_tipo': 'citada', 'altura_fuente': 'ArchDaily'}
COLORES = {'aleta': ((232, 230, 224), .75, 0), 'vidrio': ((38, 44, 52), .18, .3), 'antepecho': ((92, 97, 104), .4, 0),
           'azotea': ((140, 142, 144), .9, 0), 'remate': ((205, 204, 198), .8, 0)}
CUERPO, AZOTEA, TOPE, PISO = 186.0, 192.0, 196.0, 4.0
# Las cuatro fachadas largas de la huella; entre ellas quedan las esquinas hundidas de vidrio.
TORRE = [(-7.02, -14.2), (-10.52, -12.19), (-14.56, 6.21), (-11.86, 10.44), (6.31, 14.71),
         (10.62, 12.2), (14.56, -6.21), (11.96, -10.33), (-6.22, -14.71)]
CORONA = [(2.72, 11.18), (8.63, 7.47), (11.05, -2.79), (7.36, -8.74), (-2.83, -11.28), (-8.73, -7.56), (-11.15, 2.71), (-7.47, 8.75)]
N_ALETAS, ANCHO, FONDO = 8, 1.15, 0.75


ORIGEN = (-74.0702368, 4.6109538)
HUELLAS = [153239, 154534]
ANILLOS = [TORRE]
CAMARAS = [((-150, -190, 90), (0, 0, 98), 35), ((-32, -42, 1.7), (0, 0, 92), 18), ((-30, -45, 208), (0, 0, 182), 40)]


def hacer(cerca=True):
    M = Malla('colpatria')
    t = TORRE if area(TORRE) > 0 else TORRE[::-1]
    dentro = []
    for i in range(len(t)):           # vidrio 0,75 m adentro de la huella: la huella toca la cara de las aletas
        l0, l1 = Lado(t[i - 1], t[i]), Lado(t[i], t[(i + 1) % len(t)])
        d = 1 + l0.n[0] * l1.n[0] + l0.n[1] * l1.n[1]
        dentro.append((t[i][0] - (l0.n[0] + l1.n[0]) * FONDO / d, t[i][1] - (l0.n[1] + l1.n[1]) * FONDO / d))
    M.prisma('vidrio', dentro, -6, CUERPO, 'azotea')
    for i in range(len(t)):
        l = Lado(dentro[i], dentro[(i + 1) % len(t)])
        if l.L < 3:
            continue
        largo = l.L > 10
        if cerca:                     # franja oscura entre pisos
            z = 7.0
            while z < CUERPO - 1.2:
                a, b, c, d = l.p(0, .06), l.p(l.L, .06), l.p(l.L, .06), l.p(0, .06)
                M.cara('antepecho', [(*a, z), (*b, z), (*c, z + 1.1), (*d, z + 1.1)])
                z += PISO
        if not largo:
            continue
        for k in range(N_ALETAS):
            borde = k in (0, N_ALETAS - 1)
            w = ANCHO * (1.45 if borde else 1)
            s = w / 2 + k * (l.L - w) / (N_ALETAS - 1)
            p = [l.p(s - w / 2, 0), l.p(s + w / 2, 0), l.p(s + w / 2 - .22, FONDO), l.p(s - w / 2 + .22, FONDO)]
            M.prisma('aleta', p, -6, CUERPO + 1.4)
    M.prisma('remate', CORONA, CUERPO, AZOTEA, 'azotea')
    ang = math.atan2(4.27, 18.17)
    rot = lambda x, y: (x * math.cos(ang) - y * math.sin(ang), x * math.sin(ang) + y * math.cos(ang))
    for r, z0, z1 in ((5, AZOTEA, TOPE - .6), (6.5, TOPE - .6, TOPE)):
        M.prisma('remate' if r == 5 else 'azotea', [rot(-r, -r), rot(r, -r), rot(r, r), rot(-r, r)], z0, z1, 'azotea', base=r > 5)
    return M
