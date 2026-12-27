"""Observatorio Astronómico Nacional. Torre ochavada y torre de la escalera, según Catastro y fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, cupula

PROCEDENCIA = ('MEDIDO: planta del octágono y de la torre de la escalera, Catastro Bogotá. '
               'DEDUCIDO: alturas, cuerpos, vanos, recuadros, jarrones y cúpula por proporción con los 11 m del octágono en fotos de Commons (2012 y 2022); vanos de la torre según la foto de 1886. '
               'SUPUESTO: caras del octágono que tapan los árboles, iguales a las visibles.')
HUELLAS = [601433]
FOTOS = ['Observatorio astronómico de Bogotá 1.jpg', 'Observatorio Astronómico Nacional 2.jpg', 'Observatorio Astronómico Nacional - Bogota.jpg', 'Observatorio astronómico de Bogotá 4.jpg']
ORIGEN = (-74.0775, 4.59618)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 26.5, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((240, 239, 233), .9, 0), 'sombra': ((212, 211, 204), .9, 0), 'cornisa': ((190, 187, 177), .95, 0), 'verde': ((30, 48, 46), .6, 0),
           'jarron': ((44, 62, 76), .6, 0), 'zinc': ((176, 180, 184), .4, .6), 'techo': ((158, 146, 134), .95, 0), 'ladrillo': ((184, 104, 80), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'observatorio-huella.json')))['piezas']['601433']['planta']
CX, CY, RO, GIRO = -.05, 4.65, 5.62, 2.5             # octágono ajustado a los vértices de Catastro
ALZA = 1.1                                           # los alzados se dibujan a 1/1,1: corrección por el picado de la cámara en la foto de 2022
CAMARAS = [((20.5, 28, 1.7), (-.8, 3.5, 12), 26), ((-38, -14, 34), (-1, 3, 11), 40), ((-25, -10.5, 6), (-4, 2.5, 18), 32)]
SOL = 150


def hacer(cerca=True):
    M = Malla('observatorio'); SG = 8 if cerca else 4
    oc = lambda x: [(CX + (RO + x) * math.cos(math.radians(GIRO + 45 * i)), CY + (RO + x) * math.sin(math.radians(GIRO + 45 * i))) for i in range(8)]
    def anillo8(mat, x, z0, z1): M.prisma(mat, oc(x), z0, z1, base=True)
    if cerca: M.prisma('ladrillo', oc(1.9), -3, .06)
    M.prisma('cal', oc(0), -3, 12.3, 'cal'); M.prisma('cal', oc(-.35), 12.3, 16, 'techo')
    anillo8('cal', .25, -3, .8)
    for x, a, b, mt in ([(.1, 4.2, 4.45, 'cal'), (.22, 4.45, 4.7, 'cal'), (.08, 5.15, 5.35, 'cal'), (.12, 11.5, 11.75, 'cal'), (.3, 11.75, 12.05, 'cal'), (.62, 12.05, 12.35, 'cornisa'), (-.2, 12.35, 13.0, 'cal'), (-.2, 15.2, 15.35, 'cal'), (-.05, 15.55, 15.8, 'cal'), (.2, 15.8, 16.05, 'cornisa')]
                        if cerca else [(.2, 4.2, 4.7, 'cal'), (.6, 11.9, 12.35, 'cornisa'), (.15, 15.7, 16.05, 'cornisa')]): anillo8(mt, x, a, b)
    P, Q = oc(0), oc(-.35)
    for i in range(8):
        W, V = Muro(M, P[i], P[(i + 1) % 8], SG), Muro(M, Q[i], Q[(i + 1) % 8], SG); s, t = W.L / 2, V.L / 2
        if i in (3, 4): continue                     # contra la torre de la escalera
        W.vano('verde', s, 5.75, 8.7, .55, .04)
        W.plano('verde', [(s - .55, .95), (s + .55, .95), (s + .55, 2.45), (s - .55, 2.45)], .04)
        W.plano('verde', [(s + .3 * math.cos(math.pi * j / 4), 3.35 + .3 * math.sin(math.pi * j / 4)) for j in range(8)], .04)
        W.bloque('cal', s - 1.12, s + 1.12, 9.75, 9.95, .24)
        V.plano('sombra', [(t - 1.0, 13.3), (t + 1.0, 13.3), (t + 1.0, 14.95), (t - 1.0, 14.95)], .03)
        if not cerca: continue
        W.anillo('cal', s, 8.7, .55, .14, .12); W.anillo('cal', s, 3.35, .3, .12, .1, 0, 2 * math.pi)
        for g in (-1, 1):
            W.bloque('cal', s + g * .62 - .07, s + g * .62 + .07, 5.75, 8.7, .12)
            W.bloque('cal', s + g * .98 - .08, s + g * .98 + .08, 5.35, 9.75, .1)
            W.bloque('cal', s + g * .64 - .08, s + g * .64 + .08, .85, 2.55, .08)
            V.bloque('cal', t + g * 1.08 - .08, t + g * 1.08 + .08, 13.2, 15.05, .1)
            c = s + g * (s - .33)                    # pilastras de esquina con doble capitel
            W.bloque('cal', c - .33, c + .33, 5.35, 11.5, .12); W.bloque('cal', c - .4, c + .4, 10.35, 10.5, .2); W.bloque('cal', c - .46, c + .46, 10.5, 10.7, .3)
            c = t + g * (t - .28); V.bloque('cal', c - .26, c + .26, 13.0, 15.2, .1)
        W.bloque('cal', s - .8, s + .8, 2.55, 2.7, .1)
        W.plano('sombra', [(s - .6, 10.2), (s + .6, 10.2), (s + .6, 10.75), (s - .6, 10.75)], .04)
        for z in (13.2, 14.95): V.bloque('cal', t - 1.0, t + 1.0, z, z + .1, .1)
        W.plano('cal', [(s - .02, 5.75), (s + .02, 5.75), (s + .02, 9.2), (s - .02, 9.2)], .07)
    n = 7 if cerca else 4
    for i, (x, y) in enumerate(oc(-.35)):            # parejas de jarrones sobre las esquinas libres
        if i == 4: continue
        a = math.radians(GIRO + 45 * i + 90)
        for g in (-.3, .3): revolucion(M, 'jarron', x + g * math.cos(a), y + g * math.sin(a), [(.2, 16.05), (.1, 16.25), (.23, 16.55), (.1, 16.8), (.2, 17.0), (.08, 17.1), (0, 17.25)] if cerca else [(.17, 16.05), (.2, 17.0), (0, 17.2)], n if cerca else 3)
        if cerca:                                    # gárgolas de tubo sobre la cornisa
            b = math.radians(GIRO + 45 * i); p = [(CX + r * math.cos(b), CY + r * math.sin(b), 12.5) for r in (RO - .3, RO + 1.0)]
            barra(M, 'jarron', p[0], p[1], .13, 5)

    # Torre de la escalera: lado exterior de 5,4 m en Catastro
    m = Marco(-7.02, -.495, 30); r = lambda u1, x: m.rect(-x, u1 + x, -2.7 - x, 2.7 + x)
    M.prisma('cal', r(4.7, .06), -3, 13.2); M.prisma('cal', r(4.7, 0), 13.2, 21.5, 'cornisa')
    caja = lambda mt, x, a, b: M.prisma(mt, r(4.7, x), a, b, base=True)
    for x, a, b, mt in ([(.15, -3, .8, 'cal'), (.14, 13.05, 13.25, 'cal'), (.12, 17.3, 17.45, 'cal'), (.25, 17.45, 17.65, 'cornisa'), (.12, 19.3, 19.6, 'cal'), (.35, 19.75, 19.95, 'cal'), (.62, 19.95, 20.2, 'cornisa'), (.12, 21.15, 21.35, 'cal'), (.28, 21.35, 21.6, 'cornisa')]
                        if cerca else [(.2, 17.4, 17.65, 'cornisa'), (.6, 19.9, 20.2, 'cornisa'), (.25, 21.35, 21.6, 'cornisa')]): caja(mt, x, a, b)
    q = m.rect(0, 4.7, -2.7, 2.7)
    for i in (0, 2, 3):
        W = Muro(M, q[i], q[(i + 1) % 4], SG); s = W.L / 2
        if cerca:
            for j in range(int(W.L / .3)): W.plano('cornisa', [(.08 + j * .3, 19.36), (.23 + j * .3, 19.36), (.23 + j * .3, 19.6), (.08 + j * .3, 19.6)], .16)
        if i == 3:                                   # cara exterior: reloj
            k = 14 if cerca else 8
            W.plano('zinc', [(s + .42 * math.cos(2 * math.pi * j / k), 15.9 + .42 * math.sin(2 * math.pi * j / k)) for j in range(k)], .06); W.anillo('cal', s, 15.9, .42, .13, .16, 0, 2 * math.pi)
            if cerca: W.plano('verde', [(s - .03, 15.86), (s + .02, 15.84), (s + .2, 16.12)], .09); W.plano('verde', [(s, 15.86), (s, 15.94), (s - .34, 15.8)], .09)
        else:
            for z, h in ((2.6, 1.6), (7.0, 1.6), (11.0, .9), (14.2, .8)) if cerca else ((7, 1.6), (14.2, .8)): W.vano('verde', s + .5, z, z + h, .27, .09); (W.bloque('cal', s + .1, s + .9, z - .15, z, .18) if cerca else None)
    cx, cy = m(2.35, 0); n = 16 if cerca else 10
    revolucion(M, 'zinc', cx, cy, [(2.35, 21.6), (2.35, 21.85)] + cupula(2.3, 2.2, 21.85, 6 if cerca else 3), n)
    if cerca:
        pf = cupula(2.36, 2.24, 21.85, 5)
        for i in range(12):
            t = 2 * math.pi * i / 12; c, d = math.cos(t), math.sin(t)
            for (a, z0), (b, z1) in zip(pf, pf[1:]): M.cara('cornisa', [(cx + a * c + .03 * d, cy + a * d - .03 * c, z0), (cx + a * c - .03 * d, cy + a * d + .03 * c, z0), (cx + b * c - .03 * d, cy + b * d + .03 * c, z1), (cx + b * c + .03 * d, cy + b * d - .03 * c, z1)][::1])
    for v in M.v.values(): v[:] = [(x, y, z * ALZA if z > 0 else z) for x, y, z in v]
    return M
