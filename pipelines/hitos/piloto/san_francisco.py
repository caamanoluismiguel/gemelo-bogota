"""Iglesia de San Francisco. Planta y torre: Catastro. Portada, espadaña de lóbulos y campanario: fotos de Commons.
Las alturas salen de comparar con el ancho de 6,4 m que Catastro da a la torre."""
import json, math, os
from piezas import Malla, Muro, Marco, revolucion, barra, columna, dos_aguas, muros
from palacio_san_francisco import pared, moldura

PROCEDENCIA = ('MEDIDO: planta de la iglesia y de la torre, Catastro Bogotá (607489, 607486). '
               'DEDUCIDO: alturas de portada, torre y chapitel, y tamaño de vanos, por proporción con los 6,4 m de ancho de la torre en "San francisco bogota" y "Iglesia de San Francisco. Bogotá" (Commons); alero del costado oriental, en la segunda. '
               'SUPUESTO: forma exacta de los tejados, costados norte y occidental, y lugar de puertas y ventanas del costado oriental lejos de la torre.')
HUELLAS = [607489, 607486]
FOTOS = ['San francisco bogota.JPG', 'Iglesia de San Francisco. Bogotá.jpg', 'Iglesia de San Francisco, Bogotá.JPG', 'Iglesa San Francisco - Exterior.jpg', 'Iglesia de San Francisco 1.JPG']
ORIGEN = (-74.07316, 4.60202)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 32.0, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((172, 142, 102), .95, 0), 'moldura': ((132, 110, 82), .95, 0), 'junta': ((146, 119, 85), 1, 0), 'cal': ((232, 230, 222), .9, 0), 'muro': ((140, 112, 86), 1, 0),
           'teja': ((150, 88, 66), .95, 0), 'hueco': ((34, 32, 34), .9, 0), 'puerta': ((36, 58, 44), .7, 0), 'reja': ((104, 34, 32), .7, 0), 'hierro': ((58, 46, 40), .6, .4)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-francisco-huella.json')))['piezas']}
A, B, C, D = (-15.26, -30.8), (-9.56, -33.64), (-7.0, -28.83), (-12.54, -25.85)      # torre
O = (-25.83, -25.52)
m = Marco(-7.0, -28.83, math.degrees(math.atan2(27.32 + 28.83, 22.91 + 7.0)))         # u hacia el norte por la carrera 7, v hacia occidente
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-34, -9, 1.7), cam(-2, 3, 13.2), 24), (cam(-38, -40, 40), cam(16, 7, 6), 32), (cam(-19, 11, 1.7), cam(-5, 11.5, 8.2), 24)]
SOL = 20
EJE, ZB, Z1, Z2, ZG = 6.1, 11.0, 17.0, 22.9, 11.5                                     # eje de la portada, balcón, cornisas, cornisa de la portada


def hacer(cerca=True):
    M = Malla('san-francisco')
    SEG = 12 if cerca else 4
    J = 'junta' if cerca else None
    cerrada = lambda p: [((p[-1][0] + p[0][0]) / 2, (p[-1][1] + p[0][1]) / 2), *p, ((p[-1][0] + p[0][0]) / 2, (p[-1][1] + p[0][1]) / 2)]

    def remate(x, y, z, h, r, mat='moldura'):                                        # pináculo con bola
        n = 6 if cerca else 4
        revolucion(M, mat, x, y, [(r, z), (r, z + h * .22), (r * 1.35, z + h * .24), (r * 1.35, z + h * .3), (r * .8, z + h * .34), (r * .22, z + h * .82), (r * .5, z + h * .88), (r * .5, z + h * .95), (0, z + h)] if cerca
                   else [(r, z), (r, z + h * .3), (0, z + h)], n, math.pi / n)

    # Portada
    F = Muro(M, O, A, SEG); L = F.L
    pared(F, 'piedra', 0, L, -3, 7.0, [(EJE, 1.35, -3, 3.45, 1)], .8, 'puerta', junta=J, paso=.62, sillar=1.5)
    pared(F, 'piedra', 0, L, 7.0, ZG, [(EJE, 1.15, 8.2, 10.5, .35)], .5, 'reja', junta=J, paso=.62, sillar=1.5)
    F.anillo('moldura', EJE, 3.45, 1.35, .32, .16)
    for g in (-1, 1):
        for s in (1.95, 2.55):                                                       # columnas pareadas de la portada
            x, y = F.l.p(EJE + g * s, .42); F.bloque('moldura', EJE + g * s - .3, EJE + g * s + .3, -3, 1.0, .75)
            columna(M, 'moldura', x, y, 1.0, 5.3, .2, 10) if cerca else revolucion(M, 'moldura', x, y, [(.22, 1.0), (.2, 5.3)], 5)
        if cerca: F.bloque('moldura', EJE + g * 1.45 - .1, EJE + g * 1.45 + .1, .0, 3.45, .2); F.bloque('moldura', EJE + g * 2.25 - .3, EJE + g * 2.25 + .3, 9.5, 10.5, .15)
        F.bloque('moldura', EJE + g * 1.38 - .17, EJE + g * 1.38 + .17, 8.0, 10.6, .22); F.bloque('moldura', EJE + g * 1.38 - .27, EJE + g * 1.38 + .27, 10.4, 10.7, .34)
        F.vano('hueco', EJE + g * 2.25, 7.3, 8.7, .42, .04); F.anillo('moldura', EJE + g * 2.25, 8.7, .42, .2, .22)
        for s in (.52, -.52) if cerca else (): F.bloque('moldura', EJE + g * 2.25 + s - .1, EJE + g * 2.25 + s + .1, 7.1, 8.7, .22)
        if cerca: x, y = F.l.p(EJE + g * 2.25, .3); revolucion(M, 'moldura', x, y, [(.3, 7.1), (.22, 8.1), (.25, 8.35), (.1, 8.5), (.15, 8.65), (0, 8.85)], 7)
    F.bloque('moldura', EJE - 2.95, EJE + 2.95, 5.3, 5.65, .75); F.bloque('moldura', EJE - 2.85, EJE + 2.85, 5.65, 6.4, .5); F.bloque('moldura', EJE - 3.1, EJE + 3.1, 6.4, 6.75, .95); F.bloque('moldura', EJE - 2.9, EJE + 2.9, 6.75, 7.1, .7)
    F.plano('moldura', [(EJE - .5, 6.3), (EJE, 5.2), (EJE + .5, 6.3), (EJE + .45, 7.2), (EJE - .45, 7.2)], 1.0) if cerca else None
    F.bloque('moldura', EJE - 1.6, EJE + 1.6, 7.75, 8.1, .3)
    F.anillo('moldura', EJE, 10.5, 1.2, .3, .24, k=.36)
    for i, (z, d) in enumerate(((ZG, .2), (ZG + .22, .4))): F.bloque('moldura', .0, L, z, z + .22, d, -.8)
    q = lambda cx, cz, rx, rz: [(cx + rx * math.sin(math.pi / 2 * i / (SEG // 2)), cz + rz * math.cos(math.pi / 2 * i / (SEG // 2))) for i in range(SEG // 2 + 1)]
    z0 = ZG + .44
    media = q(0, 14.4, 1.55, 1.55) + q(1.55, 13.2, 1.5, 1.45) + q(3.05, z0, 1.75, 1.7)
    perfil = [(EJE - x, z) for x, z in media[::-1]] + [(EJE + x, z) for x, z in media[1:]]
    F.plano('piedra', [perfil[0], perfil[-1], *perfil[-2:0:-1]], 0)
    F.M.cara('piedra', [F.g(s, -.8, z) for s, z in [*perfil[1:-1], perfil[-1], perfil[0]]])
    for a, b in zip(perfil, perfil[1:]):                                             # albardilla que sigue los lóbulos
        f = lambda p, w: (EJE + (p[0] - EJE) * (1 - w * .06), z0 + (p[1] - z0) * (1 - w * .06))
        a1, b1 = f(a, 1), f(b, 1)
        F.plano('moldura', [a1, b1, b, a], .3)
        for (u, v), d in (((a, b), (-.95, .3)),): M.cara('moldura', [F.g(u[0], d[0], u[1]), F.g(u[0], d[1], u[1]), F.g(v[0], d[1], v[1]), F.g(v[0], d[0], v[1])])
        M.cara('moldura', [F.g(a1[0], .3, a1[1]), F.g(a1[0], 0, a1[1]), F.g(b1[0], 0, b1[1]), F.g(b1[0], .3, b1[1])])
    F.bloque('moldura', EJE - 3.1, EJE + 3.1, 13.05, 13.25, .12)
    F.vano('hueco', EJE, 13.3, 14.4, .38, .05); F.anillo('moldura', EJE, 14.4, .4, .2, .2)
    if cerca: x, y = F.l.p(EJE, .22); revolucion(M, 'moldura', x, y, [(.26, 13.3), (.2, 14.1), (.1, 14.25), (.14, 14.4), (0, 14.55)], 7)
    for s, z, h in ((0, 15.85, 2.1), (-1.95, 14.45, 1.7), (1.95, 14.45, 1.7), (-3.5, 13.35, 1.6), (3.5, 13.35, 1.6)):
        x, y = F.l.p(EJE + s, -.35); remate(x, y, z, h, .3)

    # Torre: base de piedra
    for i, (a, b) in enumerate(((A, B), (B, C), (C, D), (D, A))):
        W = Muro(M, a, b, SEG); c = W.L / 2 + (.2 if i == 0 else 0)
        v = [(c, .68, 6.6, 8.35, .3)] if i == 0 else [(c, .35, 1.6, 3.4, 0), (c, .35, 7.0, 8.6, 0)] if i == 1 else []
        if i == 1: pared(W, 'piedra', 0, W.L, -3, 5, v[:1], .4, 'hueco', junta=J, paso=.62, sillar=1.5); pared(W, 'piedra', 0, W.L, 5, ZB, v[1:], .4, 'hueco', junta=J, paso=.62, sillar=1.5)
        else: pared(W, 'piedra', 0, W.L, -3 if i < 2 else 5, ZB, v, .4, 'reja', junta=J if i < 2 else None, paso=.62, sillar=1.5)
        if i == 0:
            W.anillo('moldura', c, 8.35, .7, .22, .14, k=.4); W.bloque('moldura', c - .9, c + .9, 6.35, 6.6, .2)
            if cerca: W.plano('moldura', [(c, 9.1), (c + .4, 9.6), (c + .42, 10.3), (c - .42, 10.3), (c - .4, 9.6)], .16)
    T = [A, B, C, D]; cx, cy = sum(p[0] for p in T) / 4, sum(p[1] for p in T) / 4
    T = [(cx + (x - cx) * .91, cy + (y - cy) * .91) for x, y in T]                   # cuerpo blanco, un poco más angosto
    moldura(M, 'moldura', cerrada([A, B, C, D]), [(0, ZB - .3), (.2, ZB - .25), (.45, ZB - .05), (.45, ZB + .06), (-.6, ZB + .08)])
    for W in muros(M, [A, B, C, D]):                                                 # baranda de hierro del balcón
        for z in (ZB + .5, ZB + 1.05): W.bloque('hierro', -.35, W.L + .35, z, z + .05, .4, .34)
        n = 18 if cerca else 0
        for k in range(n): s = -.35 + (W.L + .7) * (k + .5) / n; W.bloque('hierro', s - .02, s + .02, ZB + .06, ZB + 1.05, .39, .35)
    # Campanario encalado: dos cuerpos iguales
    for z0, z1, top in ((ZB, Z1, 1), (Z1, Z2, 0)):
        h = z1 - z0; za = z0 + h * .5
        for W in muros(M, T, SEG):
            c = W.L / 2; r = .66
            pared(W, 'cal', 0, W.L, z0, z1, [(c, r, z0 + .55, za, 1)], .55, 'hueco')
            if cerca: W.anillo('cal', c, za, r, .16, .14)
            W.anillo('cal', c, za + .05, 1.1, .16, .1)
            for g in (-1, 1):
                if cerca: W.bloque('cal', c + g * .82 - .14, c + g * .82 + .14, z0 + .5, za, .14); W.bloque('cal', c + g * .82 - .2, c + g * .82 + .2, za - .15, za + .05, .22)
                for s in (.36, 1.28):                                                # pilastras pareadas con capitel
                    s = c + g * (c - s); W.bloque('cal', s - .27, s + .27, z0, z1 - 1.0, .16)
                    if cerca: W.bloque('cal', s - .33, s + .33, z1 - 1.75, z1 - 1.55, .26); W.bloque('cal', s - .33, s + .33, z1 - 1.15, z1 - 1.0, .26); W.bloque('cal', s - .33, s + .33, z0, z0 + .4, .24)
            for z in (z0 + .75, z0 + 1.25) if cerca else (): W.bloque('hierro', c - r, c + r, z, z + .05, .06, 0)
            if cerca:
                for k in range(6): s = c - r + (k + .5) * r / 3; W.bloque('hierro', s - .02, s + .02, z0 + .55, z0 + 1.25, .05, .01)
                x, y = W.l.p(c, -.3); revolucion(M, 'hierro', x, y, [(.42, za - .55), (.34, za - .4), (.26, za + .1), (.1, za + .25), (.05, za + .62)], 8)
        moldura(M, 'cal', cerrada(T), [(0, z1 - 1.0), (.2, z1 - .95), (.2, z1 - .7), (.1, z1 - .65), (.1, z1 - .4), (.3, z1 - .28), (.3, z1 - .18), (.55, z1 - .08), (.55, z1 + .05), (-.3, z1 + .12)] if cerca
                else [(0, z1 - .9), (.12, z1 - .4), (.55, z1 - .08), (.55, z1 + .05), (-.3, z1 + .1)])
    M.cara('cal', [(*p, Z2 + .1) for p in T])
    for x, y in T:
        x, y = cx + (x - cx) * .86, cy + (y - cy) * .86
        a = math.radians(m.g * 57.29578) + math.pi / 4
        revolucion(M, 'cal', x, y, [(.52, Z2 + .1), (.52, Z2 + 1.15), (.62, Z2 + 1.2), (.62, Z2 + 1.35), (0, Z2 + 1.4)], 4, a); remate(x, y, Z2 + 1.35, 1.0, .22, 'cal')
    W = Muro(M, T[0], T[1], SEG); c = W.L / 2                                         # reloj de la cara sur
    n = 20 if cerca else 8; ci = lambda r, n: [(c + r * math.cos(2 * math.pi * k / n), Z2 + .55 + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    W.plano('cal', ci(1.12, n), .62); W.plano('hierro', ci(1.12, n)[::-1], -.02); cerca and W.anillo('hierro', c, Z2 + .55, 1.05, .1, .66, 0, 2 * math.pi)
    e = ci(1.12, n); [M.cara('hierro', [W.g(a[0], .62, a[1]), W.g(b[0], .62, b[1]), W.g(b[0], -.02, b[1]), W.g(a[0], -.02, a[1])][::-1]) for a, b in zip(e, e[1:] + e[:1])]
    if cerca:
        for k in range(12):
            t = math.pi * k / 6; f = lambda r, w: (c + r * math.cos(t) - w * math.sin(t), Z2 + .55 + r * math.sin(t) + w * math.cos(t))
            W.plano('hierro', [f(.68, -.04), f(.95, -.04), f(.95, .04), f(.68, .04)], .65)
        W.rect('hierro', c - .05, c + .05, Z2 + .5, Z2 + 1.35, .68); W.rect('hierro', c - .05, c + .05, Z2 - .1, Z2 + .5, .68)
    for W in muros(M, [(cx + (x - cx) * .92, cy + (y - cy) * .92) for x, y in T]) if cerca else ():
        W.bloque('reja', .5, W.L - .5, Z2 + 1.0, Z2 + 1.06, .03, -.03)
        for k in range(14): s = .6 + (W.L - 1.2) * (k + .5) / 14; W.bloque('reja', s - .02, s + .02, Z2 + .1, Z2 + 1.0, .02, -.02)
    revolucion(M, 'cal', cx, cy, [(2.42, Z2 + .1), (2.42, Z2 + .45), (2.28, Z2 + .6), (.24, 29.0), (.3, 29.1), (.3, 29.35), (0, 29.5)], 16 if cerca else 8)
    barra(M, 'hierro', (cx, cy, 29.4), (cx, cy, 32.0), .05); u = W.l.u
    for w, z in ((.5, 31.4), (.28, 31.75), (.28, 31.05), (.5, 29.9)): barra(M, 'hierro', (cx - u[0] * w, cy - u[1] * w, z), (cx + u[0] * w, cy + u[1] * w, z), .035)
    M.cara('hierro', [(cx, cy, 30.25), (cx - u[0] * .8, cy - u[1] * .8, 30.4), (cx - u[0] * .5, cy - u[1] * .5, 30.6), (cx - u[0] * .8, cy - u[1] * .8, 30.85), (cx, cy, 30.75)])
    M.cara('hierro', [(cx, cy, 30.75), (cx - u[0] * .8, cy - u[1] * .8, 30.85), (cx - u[0] * .5, cy - u[1] * .5, 30.6), (cx - u[0] * .8, cy - u[1] * .8, 30.4), (cx, cy, 30.25)])

    # Cuerpo de la iglesia: muro largo de la carrera 7, naves y tejados
    N = P[607489]
    for W in muros(M, N):
        a = m.inv(*W.l.a); b = m.inv(*W.l.p(W.L, 0))
        if math.dist(W.l.a, O) < .1 or math.dist(W.l.p(W.L, 0), O) < .1 and W.L < 12: continue
        if abs(a[1]) < .5 and abs(b[1]) < .5 and W.L > 40:                           # costado oriental
            vs = [(16.5, 1.3, -3, 2.6, 1), (44, 1.3, -3, 2.6, 1)] + [(s, .5, 3.6, 4.9, .6) for s in ((4, 9.5, 23.5, 29, 34.5, 39, 50, 55, 60) if cerca else (4, 9.5, 26, 34.5, 55))]
            pared(W, 'muro', 0, W.L, -3, 6.8, [v for v in vs], .5, 'hueco', junta=J, paso=.9)
            for s in (16.5, 44):
                W.anillo('piedra', s, 2.6, 1.35, .4, .2)
                for g in (-1, 1): W.bloque('piedra', s + g * 1.9 - .3, s + g * 1.9 + .3, -3, 5.0, .45)
                W.bloque('piedra', s - 2.4, s + 2.4, 5.0, 5.4, .7); W.fronton('piedra', 'teja', s, 5.4, 2.5, 1.7, .9, .25)
                M.cara('teja', [W.g(s - 2.5, .9, 5.65), W.g(s, .9, 7.35), W.g(s, -2, 7.35), W.g(s - 2.5, -2, 5.65)]); M.cara('teja', [W.g(s, .9, 7.35), W.g(s + 2.5, .9, 5.65), W.g(s + 2.5, -2, 5.65), W.g(s, -2, 7.35)])
            for s in (1.0, 6.7, 12.5, 20.5, 26.2, 31.7, 36.8, 47.5, 52.5, 57.5, 62.6) if cerca else (): W.bloque('muro', s - .45, s + .45, -3, 5.4, .5)
            W.bloque('moldura', 0, W.L, 6.6, 6.9, .4)
        else: W.rect('muro', 0, W.L, -3, 6.8, 0)
    M.cara('teja', [(*p, 6.8) for p in N])
    faldon = [(*m(.0, -.6), 6.75), (*m(63.4, -.6), 6.75), (*m(63.4, 6.5), 9.6), (*m(.0, 6.5), 9.6)]
    M.cara('teja', faldon); M.cara('muro', [(*m(63.4, -.2), 6.78), (*m(63.4, 6.5), 6.78), (*m(63.4, 6.5), 9.55)]); M.cara('muro', [(*m(0, 6.5), 6.78), (*m(0, -.2), 6.78), (*m(0, 6.5), 9.55)])
    M.prisma('muro', m.rect(-4.9, 61.5, 6.45, 17.7), 6, 9.8, 'teja')
    dos_aguas(M, 'teja', m, -4.9, 61.5, 6.0, 18.1, 9.75, 2.1, 'muro')
    M.prisma('muro', m.rect(35, 49, .6, 19.4), 6, 10.4, 'teja')                      # crucero, tejado a cuatro aguas
    e = [(*m(*p), 10.35) for p in ((34.6, .2), (49.4, .2), (49.4, 19.8), (34.6, 19.8))]; r0, r1 = (*m(42, 7.6), 13.9), (*m(42, 12.4), 13.9)
    for c in ((e[0], e[1], r0), (e[1], e[2], r1, r0), (e[2], e[3], r1), (e[3], e[0], r0, r1)): M.cara('teja', list(c))
    if cerca:                                                                        # canales de la teja sobre el faldón visible
        for k in range(62): barra(M, 'teja', (*m(.8 + k * 1.0, -.6), 6.85), (*m(.8 + k * 1.0, 6.4), 9.62), .09, 3)
    return M
