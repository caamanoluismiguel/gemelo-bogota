"""Ágora Bogotá: caja de vidrio en franjas corridas, con la terraza que la parte a media altura y cuatro núcleos rojos. Planta: Catastro."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, limpia, revolucion

AD = 'archdaily.com/887556'
PROCEDENCIA = ('MEDIDO: cuadrado de 82,4 m de lado, cuatro núcleos, plataforma y puente peatonal, Catastro Bogotá. '
               f'DEDUCIDO: altura de unos 47 m sobre la plataforma y alto de cada franja, por proporción con los 82,4 m del frente en las fotos y cortes publicados en {AD}: frente nororiental (Enrique Guzmán), costado suroriental (Corferias), espalda suroccidental y costado noroccidental (Javier Callejas); el corte da unos 48 m. '
               'SUPUESTO: parte baja de la espalda, que tapa el parqueadero; detalle del costado noroccidental, visto solo de noche; fondo de la terraza (12 m); alto del puente; equipos de la cubierta. El tablero de la esquina va sin texto.')
HUELLAS = [644358, 644361, 644360, 644356, 644354]
FOTOS = []                                                     # las de Commons revisadas son interiores y retratos; las usadas están citadas arriba
ORIGEN = (-74.09308, 4.62958)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 47, 'altura_tipo': 'deducida'}
COLORES = {'vidrio-panel': ((196, 203, 208), .35, .1), 'vidrio-gris': ((118, 129, 138), .25, .15), 'vidrio-persiana': ((150, 143, 130), .5, 0), 'vidrio-oscuro': ((40, 48, 56), .15, .3), 'junta': ((88, 96, 102), .6, .2),
           'acero': ((50, 55, 60), .6, .3), 'lamina-roja': ((158, 32, 34), .7, 0), 'madera-cielo': ((134, 98, 56), .8, 0), 'concreto': ((176, 176, 172), .9, 0), 'piedra-piso': ((142, 146, 148), .95, 0)}
HU = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'agora-huella.json')))['piezas']}
L = 82.4
F = Marco(63.79, -18.14, math.degrees(math.atan2(68.12, -46.29)))   # u a lo largo del frente, de la esquina oriental a la norte; v hacia adentro
Q = lambda *p: [F(*x) for x in p]
SUELO_EN = [(0, 0), (20, 20), (-20, 10), (0, -30)]
c3 = lambda u, v, z: (*F(u, v), z)
CAMARAS = [(c3(46, -112, 14), c3(46, 0, 17), 27), (c3(-105, -115, 95), c3(36, 36, 14), 34), (c3(-22, -34, 3), c3(18, 6, 20), 22)]
SOL = 95
Z0, Z1, Z2, Z3 = 5.3, 22.2, 28.3, 47.0                          # cielo de la planta baja, piso de la terraza, cielo de la terraza y remate


def hacer(cerca=True):
    M = Malla('agora')
    muro = lambda a, b: Muro(M, F(*a), F(*b))

    def bloque(w, m, s0, s1, z0, z1, d, d0=0.0, tapas=True):
        g = w.g
        M.cara(m, [g(s0, d, z0), g(s1, d, z0), g(s1, d, z1), g(s0, d, z1)])
        M.cara(m, [g(s0, d0, z0), g(s0, d, z0), g(s0, d, z1), g(s0, d0, z1)]); M.cara(m, [g(s1, d, z0), g(s1, d0, z0), g(s1, d0, z1), g(s1, d, z1)])
        if tapas:
            M.cara(m, [g(s0, d, z1), g(s1, d, z1), g(s1, d0, z1), g(s0, d0, z1)])
        if tapas is True: M.cara(m, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d, z0), g(s0, d, z0)])

    def cuerpo(p, z0, z1, m, techo='concreto', cielo='madera-cielo'):
        for a, b in zip(p, p[1:] + p[:1]):
            w = muro(a, b); w.plano(m, [(0, z0), (w.L, z0), (w.L, z1), (0, z1)], 0)
        M.cara(techo, [c3(*a, z1) for a in p]); M.cara(cielo, [c3(*a, z0) for a in p[::-1]])

    def aletas(w, s0, s1, z0, z1, claro=0.0):
        """Ventana honda con costillas oscuras; claro = parte tapada con panel blanco."""
        w.rect('vidrio-oscuro', s0, s1, z0, z1, .05); n = max(2, round((s1 - s0) / 2.7))
        for i in range(n):
            a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
            if claro and i >= n * (1 - claro): w.rect('vidrio-panel', a + .2, b, z0 + .1, z1 - .1, .09)
            if cerca: bloque(w, 'acero', a, a + .22, z0, z1, .4, .05, False)
            else: w.rect('acero', a, a + .3, z0, z1, .12)

    def lineas(w, s0, s1, z0, z1, paso=1.35):
        n = round((s1 - s0) / (paso if cerca else paso * 4))
        for i in range(1, n):
            s = s0 + (s1 - s0) * i / n; w.rect('junta', s - .045, s + .045, z0, z1, .1)

    def renglon(w, s0, s1, *zs):
        for z in zs: w.rect('junta', s0, s1, z - .05, z + .05, .11)

    # Plataforma, planta baja retirada, núcleos y columnas inclinadas
    M.prisma('concreto', limpia(HU[644358], .4), -3, .05, 'piedra-piso')
    cuerpo([(12, 12), (L - 12, 12), (L - 12, L - 12), (12, L - 12)], 0, Z0, 'vidrio-oscuro')
    for w in (muro((12 + 58.4, 12), (12, 12)), muro((12, 12), (12, L - 12)), muro((12, L - 12), (L - 12, L - 12)), muro((L - 12, L - 12), (L - 12, 12))):
        w = Muro(M, w.l.p(w.L, 0), w.l.a) if w.l.n[0] * (w.l.a[0] - F(41, 41)[0]) + w.l.n[1] * (w.l.a[1] - F(41, 41)[1]) < 0 else w
        for i in range(1, 22 if cerca else 8): s = w.L * i / (22 if cerca else 8); w.rect('junta', s - .06, s + .06, 0, Z0, .06)
    for u, v in ((7.4, 7.4), (L - 16.4, 7.4), (7.4, L - 20.3), (L - 16.4, L - 20.3)):
        M.prisma('lamina-roja', F.rect(u, u + 9, v, v + 12.9), 0, 13 if u > 40 and v < 40 else Z0)
    for u, t in ((32.5, 2), (50, -2)):
        for v in (6, L - 6): barra(M, 'concreto', c3(u, v, 0), c3(u + t, v + (1 if v < 40 else -1), Z0), .75, 10 if cerca else 6)

    # Tres cuerpos: abajo con el rincón norte abierto, terraza en la esquina oriental, y arriba completo
    NO, HO = 68, 12.4
    cuerpo([(0, 0), (NO, 0), (NO, 13), (L, 13), (L, L), (0, L)], Z0, HO, 'vidrio-panel')
    cuerpo([(0, 0), (L, 0), (L, L), (0, L)], HO, Z1, 'vidrio-panel', 'piedra-piso')
    cuerpo([(0, 41.8), (12, 41.8), (12, 12), (65.3, 12), (65.3, 0), (L, 0), (L, L), (0, L)], Z1, Z2, 'vidrio-panel')
    cuerpo([(0, 0), (L, 0), (L, L), (0, L)], Z2, Z3, 'vidrio-panel')
    M.prisma('lamina-roja', F.rect(7.4, 17, 7.4, 20.3), Z1, Z2)
    M.prisma('lamina-roja', F.rect(62.5, 65.2, 6, 12.1), Z1, Z2)
    for w, a in ((muro((17, 12), (65.3, 12)), 17), (muro((12, 41.8), (12, 20.3)), 0)):
        w = Muro(M, w.l.p(0, 0), w.l.p(w.L, 0))
        w.rect('vidrio-oscuro', 0, w.L, Z1, Z2, .04); n = round(w.L / (2.7 if cerca else 8))
        for i in range(1, n): w.rect('junta', w.L * i / n - .08, w.L * i / n + .08, Z1, Z2, .08)
    for u in (29, 47): revolucion(M, 'concreto', *F(u, 7), [(.45, Z1), (.45, Z2)], 8)
    for a, b in (((.1, .1), (65.2, .1)), ((.1, 41.7), (.1, .1))):           # baranda de vidrio de la terraza
        w = muro(a, b); g = [w.g(0, 0, Z1), w.g(w.L, 0, Z1), w.g(w.L, 0, Z1 + 1.1), w.g(0, 0, Z1 + 1.1)]; M.cara('vidrio-gris', g); M.cara('vidrio-gris', [w.g(0, -.06, z) if i in (0, 3) else w.g(w.L, -.06, z) for i, z in ((1, Z1), (0, Z1), (3, Z1 + 1.1), (2, Z1 + 1.1))])

    N, O, S, E = muro((0, 0), (L, 0)), muro((L, 0), (L, L)), muro((L, L), (0, L)), muro((0, L), (0, 0))
    T = [(0, L, Z2, 32.2), (0, L, 32.2, 37.1), (0, L, 37.1, 42), (0, L, 42, Z3)]              # franjas del cuerpo alto
    B = [(0, L, 7.3, 12.8), (0, L, 12.8, 14.8), (0, L, 14.8, 20.2), (0, L, 20.2, Z1)]          # y del bajo

    # Frente nororiental
    w = N
    w.rect('vidrio-oscuro', 0, 16.6, 39.2, 41.6, .13); w.rect('vidrio-persiana', 21, 61.4, 32.2, 37.1); w.rect('vidrio-gris', 65.3, L, 27, 32.2)
    aletas(w, 65.3, L, Z1, 27, .5); aletas(w, .5, 22.4, 14.8, 20.2, .62)
    w.rect('vidrio-gris', 22.4, 65, 17.2, 20.2); w.rect('vidrio-oscuro', 2, 13, 7.3, 12.8); w.rect('vidrio-gris', 21, NO, Z0, 12.8)
    w.rect('acero', 1.6, 6.2, 31, 38.4, .3)
    # Costado suroriental
    w = E
    w.rect('vidrio-oscuro', 58.4, L, 39.2, 41.6, .13); w.rect('vidrio-persiana', 38.6, 59.6, 32.2, 37.1); aletas(w, 16.6, 23, 32.2, 37.1)
    aletas(w, 12, 22, Z1, 26); aletas(w, 0, 4.6, Z1, 26); aletas(w, 70.5, L, 14.8, 20.2); aletas(w, 12, 19, 7.3, 12.8); w.rect('vidrio-gris', 19, 56, 12.8, 17.2)
    # Espalda suroccidental
    w = S
    aletas(w, .3, 10, 32, 35.6); w.rect('vidrio-gris', 0, 16.8, 35.7, 43.4); w.rect('vidrio-persiana', 21, 61.6, 32.2, 37.1); w.rect('vidrio-oscuro', 64, 65.3, 37.1, 42)
    w.rect('vidrio-gris', 66, L, 35.7, 39.4); aletas(w, 18.4, 31.7, 24.5, 28); w.rect('vidrio-gris', 31.7, 65, 24.5, 28); aletas(w, 1.2, 3.4, Z1, 25.6); aletas(w, 73, 81.5, Z1, 25.6)
    aletas(w, 2, 15.5, 14.6, 18); aletas(w, 22.5, 60, 14.6, 19.2); w.rect('vidrio-gris', 66, L, 9, 22)
    # Costado noroccidental
    w = O
    w.rect('vidrio-gris', 31.7, 64.8, 35.5, 44); w.rect('vidrio-oscuro', 65, 70, 33, 37.1); w.rect('vidrio-oscuro', 75, L, 33, 36.5)
    aletas(w, 0, 30, Z1, 27, .3); w.rect('vidrio-gris', 34, 70, 14.8, 20.2); aletas(w, 14, 44, 7.3, 12.8); aletas(w, 70, L, 14.8, 20.2)

    for w in (N, O, S, E):                                      # retícula de paneles, corrida de una franja a la otra
        hueco = {id(N): (0, 65.3), id(E): (40.6, L)}.get(id(w))
        lineas(w, 0, L, Z2, Z3); lineas(w, 0, L, 12.8, Z1)
        lineas(w, *((0, NO) if w is N else (13, L) if w is O else (0, L)), Z0, 12.8)
        if hueco is None: lineas(w, 0, L, Z1, Z2)
        elif w is N: lineas(w, 65.3, L, Z1, Z2)
        else: lineas(w, 0, 40.6, Z1, Z2)
        renglon(w, 0, L, 14.8, 20.2, 30.3, 32.2, 37.1, 42); renglon(w, *((0, NO) if w is N else (13, L) if w is O else (0, L)), 7.3)
        renglon(w, 0, L, 12.8, 17.2)
        for z in (Z1, Z2, Z3 - .15): w.rect('acero', *((0, L) if z != Z1 or hueco is None else hueco), z - .12, z + .12, .14)
        for s in (0, L - .25): w.rect('acero', s, s + .25, HO, Z1, .15); w.rect('acero', s, s + .25, Z2, Z3, .15)

    # Cubierta: antepecho, tres lucernarios corridos y equipos
    for a, b in (((0, 0), (L, 0)), ((L, 0), (L, L)), ((L, L), (0, L)), ((0, L), (0, 0))): bloque(muro(a, b), 'junta', .3, L - .3, Z3, Z3 + .7, -.1, -.4, 'arriba')
    for u in (17, 41.2, 65): M.prisma('vidrio-panel', F.rect(u - 2.5, u + 2.5, 14, L - 14), Z3, Z3 + 1.9, 'vidrio-gris')

    # Puente peatonal: dos vigas en celosía, vidrio oscuro y apoyo en V hacia la calle
    a, b, zp, zt = -66, 0, 5.4, 9.4
    for u, sg in ((61.4, 1), (65.3, -1)):
        w = muro((61.4, b), (61.4, a)) if sg > 0 else muro((65.3, a), (65.3, b)); n = 12
        w.rect('vidrio-oscuro', 0, w.L, zp + .9, zt - .7, 0)
        bloque(w, 'vidrio-panel', 0, w.L, zp, zp + .9, .25, -.1); bloque(w, 'vidrio-panel', 0, w.L, zt - .7, zt, .25, -.1)
        for i in range(n if cerca else 0):
            s0, s1 = w.L * i / n, w.L * (i + 1) / n; p, q = (s0, s1) if i % 2 else (s1, s0)
            barra(M, 'concreto', w.g(p, .08, zp + .8), w.g(q, .08, zt - .6), .11)
    M.cara('concreto', [c3(61.4, b, zt - .02), c3(61.4, a, zt - .02), c3(65.3, a, zt - .02), c3(65.3, b, zt - .02)]); M.cara('concreto', [c3(61.4, a, zp), c3(61.4, b, zp), c3(65.3, b, zp), c3(65.3, a, zp)])
    M.cara('vidrio-oscuro', [c3(61.4, a, zp), c3(65.3, a, zp), c3(65.3, a, zt), c3(61.4, a, zt)])
    for t in (-3.4, 3.4): barra(M, 'acero', c3(63.35, -48, -3), c3(63.35, -48 + t, zp), .35, 6)
    return M
