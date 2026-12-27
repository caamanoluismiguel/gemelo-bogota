"""Auditorio León de Greiff. Planta: Catastro. Volumen alto en abanico, techo rojo que sube hacia atrás y cuerpo bajo trasero: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, limpia

PROCEDENCIA = 'MEDIDO: contorno general, Catastro Bogotá (639860 y 639861). DEDUCIDO: alero a 14,4 m, cuerpo bajo a 9,5 m, 26 m de fondo del volumen alto y piso bajo de 3,1 m, por perspectiva de la foto frontal con el frente de 31 m de Catastro; siete columnas al frente; techo rojo visto desde la torre vecina. SUPUESTO: alto exacto de la cumbrera y fachada oriental, que no sale en las fotos. Los murales y letreros pintados no se dibujan.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.7, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((238, 238, 234), .9, 0), 'teja-asfaltica': ((146, 68, 58), .95, 0), 'concreto-cubierta': ((104, 110, 118), .95, 0),
           'concreto': ((156, 148, 134), .9, 0), 'vidrio': ((44, 47, 52), .25, .1), 'ladrillo-piso': ((150, 86, 68), .95, 0),
           'concreto-sombra': ((92, 88, 82), .95, 0)}
ORIGEN = (-74.08231, 4.63575)
HUELLAS = [639860, 639861]
FOTOS = ['File:Auditorio León de Greiff. Universidad Nacional de Colombia..jpg', 'File:Auditorio León De Greiff.jpg', 'File:Auditorio León de Greiff-frente.JPG',
         'File:Auditorio Leoón de Greiff-Universidad Nacional.JPG', 'File:Universidad Nacional de Colombia. Auditorio León de Greiff.JPG']
A, B = (-31.6, -5.6), (-16.8, -33.0)                                 # frente a la plaza, de norte a sur
E = Marco(-24.2, -19.3, math.degrees(math.atan2(-27.4, 14.8)))       # u a la derecha de quien mira el frente, v hacia adentro
CAMARAS = [((-30, -68, 36), (-6, -14, 9), 24), ((-84, -50, 2.0), (-14, -14, 7.2), 30), ((52, -78, 45), (0, -8, 6), 34)]
SOL = -75
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'leon-greiff-huella.json')))
P0, P1, ZA, ZB, ZC, FONDO, FRANJA = .6, 3.7, 14.4, 9.5, 18.7, 26.0, 4.5


def hacer(cerca=True):
    M = Malla('leon-greiff')
    mez = lambda p, q, L: (p[0] + (q[0] - p[0]) * L / math.dist(p, q), p[1] + (q[1] - p[1]) * L / math.dist(p, q))
    F, G = (-11.8, 26.7), (23.7, -34.4)                               # finales de los costados norte y sur
    D, C = mez(A, F, FONDO), mez(B, G, FONDO)
    bajo = [C, G, (27.9, -20.2), (29.4, -20.6), (35.7, .3), (29.0, 2.3), (31.5, 10.7), F, D]
    dentro = lambda p, r: E(*[a * k for a, k in zip(E.inv(*p), r)])

    # Piso bajo: retirado del frente bajo la caja blanca, y gradas de ladrillo hacia la plaza
    v0 = lambda p, d: E(E.inv(*p)[0] * .965, E.inv(*p)[1] + d)
    planta0 = [v0(A, 4.6), v0(B, 4.6), v0(C, 0), G, (27.9, -20.2), (29.4, -20.6), (35.7, .3), (29.0, 2.3), (31.5, 10.7), F, v0(D, 0)]
    M.prisma('concreto', planta0, -3, P1)
    n = 4 if cerca else 2
    for i in range(n):
        x = 1.0 + .55 * (n - 1 - i) * 4 / n
        M.prisma('ladrillo-piso', E.rect(-17.6 - x, 17.6 + x, -1.2 - x, 5), -3, P0 * (i + 1) / n - (.01 if i == n - 1 else 0))
    for a, b, paso, puertas in ((planta0[0], planta0[1], 1.45, True), (planta0[1], planta0[2], 1.75, False), (C, G, 1.75, False),
                                (F, planta0[10], 2.4, False), ((31.5, 10.7), F, 2.4, False)):
        W = Muro(M, a, b); k = max(2, round((W.L - .8) / paso))
        W.rect('vidrio', .4, W.L - .4, P0 + .25, P1 - .3, .05)
        for i in range(k + 1):
            s = .4 + (W.L - .8) * i / k
            if cerca: W.bloque('concreto', max(0, s - .13), min(W.L, s + .13), P0, P1, .42)
            elif i % 3 == 0: W.rect('concreto', max(0, s - .2), min(W.L, s + .2), P0, P1, .1)
    if cerca:
        W = Muro(M, planta0[0], planta0[1]); W.bloque('concreto', 0, W.L, P1 - .75, P1 - .55, .3)
    for i in range(7):                                                # siete columnas al borde del frente
        u = -15.1 + 30.2 * i / 6
        M.prisma('concreto', E.rect(u - .2, u + .2, .15, .75), 0, P1)

    # Caja blanca alta: muros, antepecho y franja plana detrás del frente
    M.prisma('cal', [A, B, C, D], P1, ZA - .5, 'concreto-cubierta', base=True)
    for a, b, c in ((A, B, 1), (B, C, 1), (D, A, 1)):
        W = Muro(M, a, b)
        W.rect('cal', 0, W.L, ZA - .5, ZA, 0)
        W.bloque('concreto-cubierta', 0, W.L, ZA, ZA + .14, .12, -.35)
        W.M.cara('cal', [W.g(W.L, -.3, ZA - .5), W.g(0, -.3, ZA - .5), W.g(0, -.3, ZA), W.g(W.L, -.3, ZA)])
        if cerca:                                                     # juntas del pañete
            W.rect('concreto', .02, W.L - .02, ZA - 2.5, ZA - 2.45, .02)
            for s in ((W.L * .62,) if a is not A else ()): W.rect('concreto', s, s + .05, P1 + .1, ZA - 2.5, .02)
    # Techo rojo: faldón largo que sube del frente a la cumbrera, dos faldones laterales y muro posterior
    g = lambda u, v, z: (*E(u, v), z)
    vf = FONDO * .863; borde = lambda v: 15.57 + v * .585 - .35
    a, b, c, d = (-borde(FRANJA), FRANJA), (borde(FRANJA), FRANJA), (borde(vf), vf), (-borde(vf), vf)
    r = 9.5; Z0 = ZA + .16
    M.prisma('cal', [E(*q) for q in (a, b, c, d)], ZA - .5, Z0)
    M.cara('teja-asfaltica', [g(*a, Z0 + .02), g(*b, Z0 + .02), g(r, vf, ZC), g(-r, vf, ZC)][::1])
    M.cara('teja-asfaltica', [g(*b, Z0 + .02), g(*c, Z0 + .02), g(r, vf, ZC)])
    M.cara('teja-asfaltica', [g(*d, Z0 + .02), g(*a, Z0 + .02), g(-r, vf, ZC)])
    M.cara('cal', [g(*c, Z0), g(*d, Z0), g(-r, vf, ZC), g(r, vf, ZC)])
    W = Muro(M, C, D); W.rect('cal', 0, W.L, ZA - .5, Z0, 0)
    if cerca:                                                         # limatesas y remate
        from piezas import barra
        for p, q in ((g(*a, Z0), g(-r, vf, ZC)), (g(*b, Z0), g(r, vf, ZC)), (g(-r, vf, ZC), g(r, vf, ZC)), (g(*c, Z0), g(r, vf, ZC)), (g(*d, Z0), g(-r, vf, ZC))):
            barra(M, 'teja-asfaltica', p, q, .14)

    # Cuerpo bajo posterior
    M.prisma('cal', bajo, P1, ZB, 'concreto-cubierta', base=True)
    for i in range(len(bajo) - 2):
        W = Muro(M, bajo[i], bajo[i + 1])
        W.bloque('concreto-cubierta', 0, W.L, ZB, ZB + .3, .1, -.3)
    W = Muro(M, C, G)                                                 # ventana saliente del costado sur
    W.bloque('concreto', .5, 2.3, P1 + 1.2, ZB - .7, .45); W.rect('vidrio', .65, 2.15, P1 + 1.4, ZB - .9, .48)
    W = Muro(M, F, D)                                                 # banda de ventanas del costado norte
    W.rect('vidrio', 1.0, W.L - .6, 5.6, 8.0, .04)
    for z in (5.45, 8.0): W.bloque('concreto', .8, W.L - .4, z, z + .15, .2)
    if cerca:
        for i in range(8): s = 1 + (W.L - 1.6) * i / 7; W.bloque('concreto', s - .06, s + .06, 5.6, 8.0, .15)
    return M
