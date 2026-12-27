"""Centro de Memoria, Paz y Reconciliación. Planta: Catastro. Ventanas contadas y ubicadas una por una en fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco
from biblioteca_nacional import pano, letrero

PROCEDENCIA = ('MEDIDO: planta del prisma (7 por 26 m), del cuerpo hundido y del espejo de piedras, Catastro Bogotá (UAECD, CC BY 4.0). Altura de 12 m de la torre visible: dato publicado en la revista DEARQ. '
               'DEDUCIDO: los 12 m se cuentan desde las piedras, como indica la proporción con los 26 m de largo en la foto casi frontal; lugar de las ventanas del oriente (esa foto) y del occidente (foto de 2018, corregida la perspectiva); puerta alta de madera. '
               'SUPUESTO: nivel de la calle (0,6 m bajo las piedras), vidriera del cuerpo hundido y largo de los muros bajos de acero.')
HUELLAS = [633500, 633501, 633502]
FOTOS = ['File:2018 Bogotá Centro de Memoria Histórica.jpg', 'File:Centro de Memoria, Paz y Reconciliación 02.jpg', 'File:Centro de Memoria, Paz y Reconciliación 13.jpg', 'File:Centro de Memoria, Paz y Reconciliación 06.jpg']
ORIGEN = (-74.07674, 4.6188)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 12, 'altura_tipo': 'citada', 'altura_fuente': 'revista Dearq'}
COLORES = {'concreto-a': ((194, 158, 134), .95, 0), 'concreto-b': ((180, 145, 122), .95, 0), 'junta': ((140, 112, 92), .95, 0), 'vidrio': ((84, 98, 104), .15, .2),
           'madera': ((160, 104, 52), .8, 0), 'negro': ((30, 30, 34), .5, .2), 'piedras': ((74, 76, 82), .95, 0), 'tablado': ((108, 78, 74), .9, 0), 'acero': ((122, 66, 42), .9, .1)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'centro-memoria-huella.json')))
m = Marco(0, 0, H['giro_grados'])                       # v crece hacia la calle 26
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-9, 32, 3.2), c3(24, 1, 5.3), 28), (c3(-28, 52, 38), c3(16, 0, 1), 34), (c3(55, 1.5, 1.8), c3(26.8, 1.5, 5.5), 27)]
SOL = -110
U0, U1, V0, V1, Z0, ZT, R = 19.8, 26.8, -11.5, 14.5, .6, 12.6, 1.2
# Metros desde la izquierda de quien mira, por hilada de 1,2 m (de arriba hacia abajo)
ORIENTE = [(2.2, 4.9, 7.2, 10.6, 15.1, 17.6), (1.6, 3.3, 5.7, 9.1, 12.1, 13.6, 16.6, 20, 24.5), (4.6, 8.1, 11.2, 15.1, 17.2, 23), (3, 5.4, 6.9, 12.1, 19.7, 21.2),
           (1.9, 4.6, 13.3, 18.8, 22.7, 24.2), (2.8, 7.5, 11.5, 15.4, 23.6), (8.4, 19.1, 22.7), (1.6, 4.6, 11.2, 16.1, 20.6, 24.5), (6.7, 12.1, 23)]
OCCIDENTE = [(2.4, 5.4, 7.8, 10.8, 15.3, 17.7), (1.5, 3.9, 6, 9.3, 12.6, 14.4, 16.8, 20.1, 24.5), (4.8, 8.4, 11.1, 15.3, 17.4, 23.1), (3.3, 5.7, 7.2, 12, 19.8, 21.6),
             (2.1, 4.8, 13.5, 18.9, 22.8, 24.5), (2.9, 7.8, 11.7, 15.6, 23.6), (8.7, 19.2, 22.7), (1.4, 4.8, 11.1, 15.9, 20.6, 24.6), (6.8, 12.6, 23.1)]


def hacer(cerca=True):
    M = Malla('centro-memoria')
    caja = lambda mat, u0, u1, v0, v1, z0, z1, t=None: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    prof = .14 if cerca else 0

    def muro(a, b, filas=(), extra=()):
        """Hiladas de concreto de 1,2 m en dos tonos, con junta hundida a la vista y ventanas de una hilada."""
        W = Muro(M, m(*a), m(*b)); arr = [ZT - .8 - R * k for k in range(11)]
        cortes = [ZT] + arr + [Z0 - 4.6]
        for k in range(len(cortes) - 1):
            z1, z0 = cortes[k], cortes[k + 1]
            hs = [(s - .18, s + .18, z0, z1) for s in (filas[k - 2] if 2 <= k < 2 + len(filas) else ())]
            tapa = [(s0, s1) for s0, s1, h0, h1 in extra if h0 < z1 - .01 and h1 > z0 + .01]
            s = 0                                       # tramos libres del vano grande
            for s0, s1 in tapa + [(W.L, W.L)]:
                if s0 > s: pano(M, W, 'concreto-a' if k % 3 else 'concreto-b', z0, z1, [h for h in hs if s <= h[0] < s0], prof=prof, s0=s, s1=s0)
                if cerca and k and s0 > s:
                    x = s
                    for h in [h for h in filas[k - 3] if s < h < s0] if 3 <= k < 3 + len(filas) else []: W.rect('junta', x, h - .18, z1 - .03, z1 + .03, .03); x = h + .18
                    W.rect('junta', x, s0, z1 - .03, z1 + .03, .03)
                s = s1
        return W

    muro((U1, V0), (U1, V1), ORIENTE); muro((U0, V1), (U0, V0), OCCIDENTE)
    # Costado de la calle: ranura alta de madera con la puerta abajo
    W = muro((U1, V1), (U0, V1), (), ((.9, 2.7, 0, ZT - .8),)); g = W.g
    a, b, d, t = .9, 2.7, -.8, ZT - .8
    W.rect('madera', a, b, 2.9, t, d); W.rect('negro', a, b, 0, 2.9, d - .3); W.bloque('madera', a, a + .5, 0, 2.9, d + .3, d - .3)
    M.cara('concreto-b', [g(a, 0, 0), g(b, 0, 0), g(b, d - .3, 0), g(a, d - .3, 0)]); M.cara('madera', [g(a, d, t), g(b, d, t), g(b, 0, t), g(a, 0, t)])
    M.cara('madera', [g(a, 0, 0), g(a, d - .3, 0), g(a, d - .3, t), g(a, 0, t)]); M.cara('madera', [g(b, d - .3, 0), g(b, 0, 0), g(b, 0, t), g(b, d - .3, t)])
    M.cara('madera', [g(a, d - .3, 2.9), g(b, d - .3, 2.9), g(b, d, 2.9), g(a, d, 2.9)])
    M.cara('concreto-b', [g(a, 0, -4), g(b, 0, -4), g(b, 0, 0), g(a, 0, 0)])
    for z in [3.3 + .4 * k for k in range(21)] if cerca else (): W.rect('junta', a, b, z, z + .04, d + .03)
    # Costado sur: ciego, con el acceso de la rampa en el nivel hundido
    W = muro((U0, V0), (U1, V0)); W.rect('negro', .8, 3.1, -4, -1.3, .04)
    M.cara('concreto-b', [c3(*p, ZT) for p in ((U0, V0), (U1, V0), (U1, V1), (U0, V1))])
    if cerca:
        letrero(M, 'junta', Muro(M, m(U1, V0), m(U1, V1)), 21.4, 10.95, ('CENTRO DE MEMORIA',), .6, 6.5)
        letrero(M, 'junta', Muro(M, m(U0, V1), m(U0, V0)), 21.6, 10.95, ('CENTRO DE MEMORIA',), .6, 6.4)
        for v in range(8):                              # puntas de pararrayos que se ven en las fotos
            for u in (U0 + .1, U1 - .1): M.prisma('negro', m.rect(u - .02, u + .02, V0 + .1 + v * 3.68, V0 + .14 + v * 3.68), ZT, ZT + .6)

    # Cuerpo hundido: vidrio negro, cubierta de piedras y patio largo
    L = [(19.8, 14.4), (19.8, 3.9), (-29.2, 4.0), (-29.2, -1.0), (19.8, -1.0), (19.8, -11.5), (-36.7, -11.7), (-36.7, -15.7), (-52.7, -15.7), (-52.7, 14.3)]
    M.prisma('negro', [m(*p) for p in L], -4, .5, 'piedras')
    for p, q in ((L[9], L[0]), (L[1], L[2]), (L[3], L[4]), (L[5], L[6]), (L[8], L[9])):
        W = Muro(M, m(*q), m(*p))
        n = round(W.L / 1.7)
        for k in range(n if cerca else 0): W.rect('vidrio', W.L * k / n + .08, W.L * (k + 1) / n - .08, -3.9, -.8, .04)
    # Espejo de piedras al oriente con la pasarela de tablas
    caja('concreto-b', U1 + .02, 47.3, V0, V1, -3, .3, 'piedras'); caja('tablado', U1 + .02, 47.6, -1.7, 4.5, -3, .45); caja('tablado', 47.5, 53, .3, 3.2, -3, .28)
    caja('concreto-b', U1 + .02, 47.45, V1 - .25, V1 + .02, -3, .42); caja('concreto-b', 47.2, 47.45, V0, V1, -3, .4); caja('concreto-b', U1 + .02, 47.45, V0 - .05, V0 + .2, -3, .42)
    # Acceso de la calle: tablado, reja y muros bajos de acero oxidado
    caja('tablado', 17, 29.5, V1 + .02, 20, -3, .08)
    caja('acero', 34.5, 52, 19.2, 19.45, -3, 1.05); caja('acero', -8, 16.8, 19.2, 19.45, -3, 1.05)
    for u0, u1, v0, v1 in ((29.5, 34.5, 19.2, 19.3), (16.7, 16.8, 14.6, 19.2)):
        if not cerca: caja('negro', u0, u1, v0, v1, -3, 1.05); continue
        caja('negro', u0, u1, v0, v1, 1, 1.07); n = round(max(u1 - u0, v1 - v0) / .22)
        for k in range(n):
            u, v = (u0 + (u1 - u0) * k / n, v0) if u1 - u0 > 1 else (u0, v0 + (v1 - v0) * k / n)
            M.cara('negro', [c3(u, v, 0), c3(u + .06, v + .06, 0), c3(u + .06, v + .06, 1), c3(u, v, 1)]); M.cara('negro', [c3(u + .06, v + .06, 0), c3(u, v, 0), c3(u, v, 1), c3(u + .06, v + .06, 1)])
    return M
