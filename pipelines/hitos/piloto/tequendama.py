"""Hotel Tequendama: dos barras de ladrillo en T, con bandas de ventanas en el ala sur. Planta: Catastro. Forma: fotos de Commons."""
import json, os
from piezas import Malla, Marco, Muro

PROCEDENCIA = ('MEDIDO: planta de las barras, del ala sur y de los cuerpos bajos, Catastro Bogotá. '
               'DEDUCIDO: 14 filas de ventanas contadas en foto (13 y terraza cubierta sobre la carrera Décima); 52 m hasta el antepecho, con pisos de 3,05 m, y 57 m con el tablero del aviso (Wikipedia dice 70 m, sin fuente primaria; no cuadra con los pisos contados); '
               'ejes de ventanas de las fachadas sur y oriental, de las fotos. '
               'SUPUESTO: fachadas norte y occidental, repetidas con el ritmo de la sur, y detalle de los cuerpos bajos.')
HUELLAS = [610568, 610569, 610552, 610573, 610570, 610571, 610560, 610572, 610567]
FOTOS = ['File:Bogotá carrera 10 Hotel Tequendama.JPG', 'File:Edificio del Hotel Tequendama.jpg', 'File:Bogota Hotel Tequendama Crowne Plaza - panoramio.jpg',
         'File:HT Bogotá.JPG', 'File:Hotel Tequendama vista aérea nocturna.jpg']
ORIGEN = (-74.07069, 4.61303)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 57.0, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((184, 100, 68), .9, 0), 'blanco': ((228, 224, 212), .8, 0), 'vidrio': ((58, 70, 80), .2, .3), 'cubierta': ((74, 76, 78), .95, 0),
           'piedra': ((206, 194, 168), .85, 0), 'sombra': ((38, 38, 40), .7, .1), 'letra': ((120, 34, 36), .6, 0), 'naranja': ((214, 84, 36), .6, 0)}
HU = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tequendama-huella.json')))['piezas']
F = Marco(0, 0, -33.7)
CAMARAS = [((*F(62, -62), 1.7), (*F(16, -6), 25), 24), ((*F(75, -95), 110), (*F(-4, 2), 22), 34), ((*F(-28, -92), 1.7), (*F(-6, 0), 27), 26)]
SOL = 190
N, P, Z1, HV = 14, 3.05, 8.9, 1.5          # filas, paso, alféizar de la primera y alto de la ventana
ZL, ZB, ZA = 6.2, 51.3, 52.2               # arranque del ladrillo, antepecho de la barra y del ala sur
LETRAS = {'h': [(0, 0, 0, 1.5), (0, .8, .7, .8), (.7, 0, .7, .8)], 'o': [(0, 0, 0, .8), (0, .8, .7, .8), (.7, 0, .7, .8), (0, 0, .7, 0)], 't': [(.3, 0, .3, 1.3), (0, .8, .7, .8)],
          'e': [(0, 0, 0, .8), (0, .8, .7, .8), (.7, .4, .7, .8), (0, .4, .7, .4), (0, 0, .7, 0)], 'l': [(.2, 0, .2, 1.5)],
          'T': [(.6, 0, .6, 1), (0, 1, 1.2, 1)], 'E': [(0, 0, 0, 1), (0, 0, 1, 0), (0, .5, .9, .5), (0, 1, 1, 1)], 'Q': [(0, 0, 0, 1), (1.2, 0, 1.2, 1), (0, 0, 1.2, 0), (0, 1, 1.2, 1), (.8, -.15, .8, .3)],
          'U': [(0, 0, 0, 1), (1.2, 0, 1.2, 1), (0, 0, 1.2, 0)], 'N': [(0, 0, 0, 1), (1.2, 0, 1.2, 1), (0, 1, 1.2, 1)], 'D': [(0, 0, 0, 1), (1.2, 0, 1.2, 1), (0, 0, 1.2, 0), (0, 1, 1.2, 1)],
          'A': [(0, 0, 0, 1), (1.2, 0, 1.2, 1), (0, .45, 1.2, .45), (0, 1, 1.2, 1)], 'M': [(0, 0, 0, 1), (1.4, 0, 1.4, 1), (.7, 0, .7, 1), (0, 1, 1.4, 1)]}


def hacer(cerca=True):
    M = Malla('tequendama')
    planta = lambda k: HU[str(k)]['planta']
    muro = lambda a, b: Muro(M, F(*a), F(*b))

    def ventana(w, c, z, a, h=HV):
        if cerca:
            w.rect('blanco', c - a / 2 - .18, c + a / 2 + .18, z - .18, z + h + .18, .06)
            w.rect('vidrio', c - a / 2, c + a / 2, z, z + h, .1)
            if a > 3.4:
                for k in (-1, 1): w.rect('blanco', c + k * a * .24 - .07, c + k * a * .24 + .07, z, z + h, .14)
        else: w.rect('vidrio', c - a / 2, c + a / 2, z, z + h, .06)

    def fachada(w, ejes, filas=N):
        for f in range(filas):
            for c, a in ejes: ventana(w, c, Z1 + f * P, a)

    # Volúmenes: barra larga, barra transversal, ala sur y franja oriental un piso más baja
    q = lambda *p: [F(*x) for x in p]
    M.prisma('ladrillo', q((-49.2, -.7), (8, -.8), (8, .3), (14.2, .3), (14.2, 15.3), (-49.2, 15.5)), ZL, ZB, 'cubierta', True)
    M.prisma('ladrillo', q((14.2, -.9), (28, -.9), (27, 42.8), (12.5, 42.9), (13.3, 14)), ZL, ZB, 'cubierta', True)
    M.prisma('ladrillo', q((14.9, -26.8), (28.6, -26.9), (28, -.9), (14.1, -.9)), ZL, ZA, 'cubierta', True)
    M.prisma('ladrillo', q((28.4, -19.3), (29.9, -19.3), (28.4, 35.7), (26.9, 35.7)), ZL, 48.2, 'cubierta', True)
    # planta baja retirada, con vidrio y pilares
    M.prisma('sombra', q((14.6, -25.6), (27.2, -25.6), (26, 41.5), (13.6, 41.5)), -3, ZL); M.prisma('piedra', q((-48.8, -.4), (14, -.4), (14, 15), (-48.8, 15)), -3, ZL)
    w = muro((14.9, -26.4), (28.2, -26.4)); w.rect('vidrio', 0, w.L, .5, ZL, 0)
    for k in range(8 if cerca else 0): w.bloque('blanco' if k < 6 else 'naranja', k * w.L / 7 - .12, k * w.L / 7 + .12, 0, ZL, .1, -.6)
    if cerca: w.bloque('blanco', 0, w.L, 3.1, 3.25, .06, -.05)
    M.prisma('piedra', q((26.8, -26.4), (28.2, -26.4), (28, -20), (26.6, -20)), -3, ZL)
    for k in range(9 if cerca else 0):
        u, v = 28.9 - .027 * (k * 6.2), -17 + k * 6.2; M.prisma('sombra', q((u - .3, v - .3), (u + .3, v - .3), (u + .3, v + .3), (u - .3, v + .3)), -3, ZL)
    M.prisma('sombra', q((28.6, -2), (35, -2), (34.6, 12.5), (28.2, 12.5)), 5, 6.1, 'cubierta', True)          # marquesina de la entrada

    # Ala sur: bandas de ventanas que doblan las esquinas
    s, e, o = muro((14.9, -26.8), (28.6, -26.9)), muro((28.6, -26.9), (28.45, -19.4)), muro((14.1, -.9), (14.9, -26.8))
    for f in range(N):
        z = Z1 + f * P
        for w, a, b in ((s, 0, s.L), (e, 0, 3), (o, o.L - 3.6, o.L)):
            if cerca:
                w.bloque('blanco', a - (.12 if a == 0 else 0), b + (.12 if b == w.L else 0), z + HV, z + HV + .18, .22)
                w.rect('blanco', a, b, z - .15, z, .06)
            w.rect('vidrio', a, b, z, z + HV, .05)
            for k in range(1, 6 if w is s and cerca else 1): w.rect('blanco', k * s.L / 6 - .09, k * s.L / 6 + .09, z, z + HV, .1)
        for c, a in ((4, 3), (10.5, 3.4), (17, 2.8)): ventana(o, c, z, a)
    # Barra larga
    ejes = [(1.7, 2.8), (7.1, 2.8), (14.7, 4.9), (22.4, 4.9), (30, 4.9), (37.3, 4.9), (44.8, 4.9), (52.1, 4.9)]
    fachada(muro((-49.2, -.7), (8, -.8)), ejes)
    fachada(muro((8, .3), (14.2, .3)), [(3.6, 3.4)], N - 1)
    fachada(muro((13.3, 15.35), (-49.2, 15.5)), [(6 + k * 8.2, 4.4) for k in range(7)] if cerca else [(9 + k * 15, 9) for k in range(4)])
    # Fachada oriental: 13 filas y terraza cubierta
    w = muro((29.9, -19.3), (28.4, 35.7))
    fachada(w, [(1.7, 3.1), (7.6, 4.4), (14.3, 4.4), (24.6, 9.2), (34.4, 4.4), (41.2, 4.4), (47.6, 3.2), (53.2, 3)], N - 1)
    fachada(muro((27.2, 35.75), (27, 42.8)), [(3.6, 5)]); fachada(muro((27, 42.8), (12.5, 42.9)), [(3, 4.4), (10.5, 4.4)])
    w.rect('sombra', 0, w.L, 48.25, 50.7, -1.6)
    w.bloque('blanco', -.1, w.L, 50.7, 51.4, .15, -1.7)
    for k in range(29 if cerca else 13):
        n = 28 if cerca else 12; c = .15 + k * (w.L - .3) / n; w.bloque('blanco', c - .13, c + .13, 48.2, 50.7, .05, -.25)

    # Cubierta: tablero del aviso, cuarto de máquinas y antepechos claros
    M.prisma('blanco', q((-23.6, 1.5), (5.5, 1.5), (5.5, 12.5), (-23.6, 12.5)), ZB - .1, 57, 'cubierta')
    M.prisma('blanco', q((16, 1), (22.5, 1), (22.3, 9), (15.8, 9)), ZB - .1, 55.5, 'cubierta')
    if cerca:
        w = muro((-23.6, 1.5), (5.5, 1.5)); x = .8
        for c in 'hotel TEQUENDAMA':
            if c == ' ': x += .9; continue
            m = c.isupper(); e, h = (1.15, 2.5) if m else (1, 1.15); b = 2.9 if m else 3.5; t = .13
            for x0, y0, x1, y1 in LETRAS[c]:
                w.rect('letra', x + x0 * e - t, x + x1 * e + t, b + ZB - .6 + y0 * h - t, b + ZB - .6 + y1 * h + t, .12)
            x += (max(max(l[0], l[2]) for l in LETRAS[c]) * e) + (.62 if m else .4)

    # Cuerpos bajos: zócalo de piedra con ventana corrida y alero, hacia la calle 26
    M.prisma('piedra', q((-48.4, -14), (8.5, -14.3), (8.2, -.85), (-48.4, -.75)), -3, 6.3, 'cubierta')
    w = muro((-48.4, -14), (8.5, -14.3)); w.bloque('blanco', -1, w.L, 6.3, 6.9, 1.2, -13); w.rect('vidrio', 1, w.L - 1, 3.7, 6, .05); w.rect('vidrio', 1, w.L - 1, .6, 2.2, .05)
    for k in range(15 if cerca else 0): w.bloque('blanco', 1 + k * (w.L - 2) / 14 - .1, 1 + k * (w.L - 2) / 14 + .1, 3.7, 6.3, .2)
    M.prisma('piedra', q((-55.1, -8.7), (-48.7, -6.8), (-49.4, 12.7), (-51.5, 28.9), (-52.6, 37.5), (-69.3, 36.3)), -3, 6, 'cubierta')
    w = muro((-69.3, 36.3), (-55.1, -8.7)); w.rect('vidrio', 1, w.L - 1, 3.4, 5.4, .05); w.bloque('blanco', 0, w.L, 6, 6.4, .5, -.4)
    M.prisma('piedra', q((-2.3, 15.2), (13.4, 15.2), (13.1, 26.8), (-2.4, 26.9)), -3, 9.5, 'cubierta')
    M.prisma('blanco', q((8.5, -14.3), (14.7, -14.3), (14.2, -.9), (8, -.8)), 4.2, 4.7, 'cubierta', True)
    return M
