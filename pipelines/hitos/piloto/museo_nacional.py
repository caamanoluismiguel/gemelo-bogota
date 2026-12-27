"""Museo Nacional, antiguo Panóptico. Planta en cruz: Catastro. Fachada a la carrera 7 y patios: forma tomada de fotos."""
import math
from piezas import Malla, Marco, Muro, revolucion, barra

PROCEDENCIA = ('MEDIDO: planta de la cruz, crujía de la calle, cuerpo de entrada y número de pisos, Catastro Bogotá. '
               'DEDUCIDO: semicolumnas, pilastras, portada y ático de la fachada, de una foto de prensa de El Tiempo (28 jul 2023); vanos, arcos y cornisas de los patios, '
               'contados en fotos de Commons de Ziko van Dijk (39 y 42); alturas por proporción con la luz entre semicolumnas. '
               'SUPUESTO: cubiertas (el remate sobre el centro ochavado no se ve en las fotos y va con teja corrida), testeros de las naves y ventanas de los costados que no salen en las fotos.')
HUELLAS = [564709, 564711, 564740, 564743, 564741, 564742, 564754]
FOTOS = ['File:2025-06-03 Museo nacional de Colombia 39.jpg', 'File:2025-06-03 Museo nacional de Colombia 42.jpg', 'File:2025-06-03 Museo nacional de Colombia 36.jpg']
ORIGEN = (-74.0683, 4.6155)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.5, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((178, 144, 110), .95, 0), 'piedra': ((206, 180, 136), .92, 0), 'moldura': ((176, 152, 116), .92, 0), 'arco': ((178, 122, 88), .95, 0),
           'zocalo': ((150, 138, 118), .95, 0), 'teja': ((150, 92, 66), .95, 0), 'hueco': ((44, 48, 54), .6, 0), 'hierro': ((42, 44, 48), .6, .3)}
F = Marco(5.06, -4.19, -25.4)                 # u hacia el oriente, v hacia el norte, centro de la cruz
cam = lambda u, v, z: (*F(u, v), z)
CAMARAS = [(cam(-54, 27, 1.7), cam(-41, 3, 7.2), 30), (cam(-105, -75, 75), cam(-3, 0, 2), 38), (cam(-17, 45, 1.8), cam(-8.5, 9, 6), 22)]
SOL = 240


def hacer(cerca=True):
    M = Malla('museo-nacional')
    seg = 8 if cerca else 4
    W = lambda a, b: Muro(M, F(*a), F(*b), seg)
    caja = lambda m, u0, u1, v0, v1, z0, z1, t=None: M.prisma(m, F.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)

    def techo(u0, u1, v0, v1, z, h, faldon=(1, 1), vuelo=.6, m='teja'):
        """Cubierta de teja con alero; faldon dice en qué extremos cae en cuatro aguas."""
        largo_v = v1 - v0 > u1 - u0
        a, b, c, d = (v0, v1, u0, u1) if largo_v else (u0, u1, v0, v1)
        a, b, c, d = a - vuelo, b + vuelo, c - vuelo, d + vuelo
        g = (lambda s, t, k: cam(t, s, k)) if largo_v else (lambda s, t, k: cam(s, t, k))
        e, r = (c + d) / 2, (d - c) / 2
        A, B, C, D = (a, c), (b, c), (b, d), (a, d)
        P, Q = (a + r * faldon[0], e), (b - r * faldon[1], e)
        def cara(pts):
            M.cara(m, pts[::-1] if largo_v else pts)
        cara([g(*A, z + .25), g(*B, z + .25), g(*Q, z + h), g(*P, z + h)]); cara([g(*C, z + .25), g(*D, z + .25), g(*P, z + h), g(*Q, z + h)])
        cara([g(*B, z + .25), g(*C, z + .25), g(*Q, z + h)]); cara([g(*D, z + .25), g(*A, z + .25), g(*P, z + h)])
        for s, t in ((A, B), (B, C), (C, D), (D, A)):
            cara([g(*s, z), g(*t, z), g(*t, z + .25), g(*s, z + .25)])
        cara([g(*D, z), g(*C, z), g(*B, z), g(*A, z)])

    def vano(w, c, z0, zi, r, ladr=.34, d=.05):
        w.vano('hueco', c, z0, zi, r, d)
        if cerca:
            w.anillo('arco', c, zi, r, ladr, .13)
            w.bloque('zocalo', c - r - .12, c + r + .12, z0 - .22, z0, .2)

    ALERO = 11.7
    def nave(a, b, chaflan=False):
        """Muro de tres pisos de la cruz: arco grande, media luna y arco pequeño, con dos hiladas de ladrillo."""
        w = W(a, b)
        n = max(1, round(w.L / 3.2))
        w.bloque('zocalo', 0, w.L, -3, .9, .1)
        for z in (4.75, 8.55):
            w.bloque('arco', 0, w.L, z, z + .16, .12)
        for k in range(n):
            c = (k + .5) * w.L / n
            if chaflan:
                w.vano('hueco', c, .1, 2.4, .65, .05); w.vano('hueco', c, 5.6, 6.9, .6, .05); w.vano('hueco', c, 9.1, 10.4, .65, .05)
                if cerca:
                    for z in (2.4, 6.9, 10.4): w.anillo('arco', c, z, .65, .3, .12)
                continue
            vano(w, c, 2.2, 3.1, .82); vano(w, c, 7.0, 7.1, .78); vano(w, c, 9.5, 10.2, .5, .28)
            if cerca and k % 2 == 0 and k:
                barra(M, 'hierro', (*w.l.p(k * w.L / n, .22), -1), (*w.l.p(k * w.L / n, .22), ALERO), .09)

    # La cruz de tres pisos
    caja('ladrillo', -6.5, 7, -52, 53, -3, ALERO); caja('ladrillo', 6.9, 52.8, -5.7, 6.95, -3, ALERO - .05); caja('ladrillo', -20.1, -6.4, -6.6, 7.05, -3, ALERO - .05)
    centro = [(-10, -7.3), (-7.2, -10), (8, -10), (10.5, -6.9), (10.5, 7.9), (8, 10.5), (-7.2, 10.5), (-10, 8)]
    M.prisma('ladrillo', [F(*p) for p in centro], -3, ALERO + .02)
    for a, b in (((7, -52), (7, -9.9)), ((7, 10.4), (7, 53)), ((-6.5, 53), (-6.5, 10.4)), ((-6.5, -9.9), (-6.5, -52)),
                 ((10.5, -5.7), (52.8, -5.7)), ((52.8, 6.95), (10.5, 6.95)), ((-10, 7.05), (-20.1, 7.05)), ((-20.1, -6.6), (-10, -6.6)),
                 ((7, 53), (-6.5, 53)), ((52.8, -5.7), (52.8, 6.95))):
        nave(a, b)
    for a, b in (((8, -10), (10.5, -6.9)), ((10.5, 7.9), (8, 10.5)), ((-7.2, 10.5), (-10, 8)), ((-10, -7.3), (-7.2, -10))):
        nave(a, b, True)
    techo(-6.5, 7, -52, 53, ALERO, 2.8); techo(0, 52.8, -5.7, 6.95, ALERO + .02, 2.72, (0, 1)); techo(-20.1, 0, -6.6, 7.05, ALERO + .02, 2.76, (0, 0))
    M.prisma('teja', [F(*p) for p in [(x * 1.05, y * 1.05) for x, y in centro]], ALERO, ALERO + .3, base=True)

    # Crujía de la calle: dos pisos, arcos al patio y ventanas pequeñas arriba
    A2 = 7.4
    caja('ladrillo', -27.15, -20.1, -64.1, 64.5, -3, A2); techo(-27.15, -20.1, -64.1, 64.5, A2, 1.9)
    caja('ladrillo', -6.4, 6.8, -64.2, -51.9, -3, A2 - .1); techo(-6.4, 6.8, -64.2, -51.9, A2 - .1, 1.7)
    for a, b, arcos in (((-20.1, -64.1), (-20.1, -6.6), 1), ((-20.1, 7.05), (-20.1, 64.5), 1), ((-27.15, 64.5), (-27.15, 29.9), 0), ((-27.15, -29.5), (-27.15, -64.1), 0),
                        ((-20.1, 64.5), (-27.15, 64.5), 0), ((-27.15, -64.1), (-20.1, -64.1), 0)):
        w = W(a, b); n = max(1, round(w.L / 3.9))
        w.bloque('zocalo', 0, w.L, -3, .5, .1)
        for k in range(n):
            c = (k + .5) * w.L / n
            if arcos:
                w.vano('hueco', c, .1, 2.0, 1.25, .13)
                if cerca: w.anillo('moldura', c, 2.0, 1.25, .5, .18)
            w.rect('hueco', c - .42, c + .42, 5.1, 6.5, .05)
            if cerca: w.bloque('zocalo', c - .6, c + .6, 4.92, 5.1, .16); w.bloque('moldura', c - .6, c + .6, 6.5, 6.7, .1)

    # Cuerpo de entrada: muro ciego con cuatro semicolumnas a cada lado y portada entre pilastras dobles
    ZC, ZA, ZT = 8.9, 10.2, 11.4                    # capitel, cornisa, ático
    U0, V0, V1, C0, C1 = -41.2, -29.4, 29.9, -6.6, 7.4
    caja('piedra', U0, -27.1, V0, V1, -3, ZT - 1.3, 'teja')
    caja('piedra', U0, U0 + .9, V0, V1, ZT - 1.35, ZT); caja('piedra', U0 + .9, -27.1, V0, V0 + .7, ZT - 1.35, ZT - .02); caja('piedra', U0 + .9, -27.1, V1 - .7, V1, ZT - 1.35, ZT - .02)
    for a, b in ((V0 + .7, C0), (C1, V1 - .7)):
        techo(U0 + .95, -27.15, a, b, ZT - 1.32, 1.7, vuelo=-.02)
    w = W((U0, V1), (U0, V0)); L = w.L
    s0, s1 = V1 - C1, V1 - C0                         # portada
    def entabla(a, b, d, z=ZC, alto=ZT, cap=True):    # arquitrabe, friso, cornisa y ático de un tramo
        w.bloque('moldura', a, b, z, z + .4, d + .1)
        w.bloque('piedra', a, b, z + .4, ZA - .25, d)
        for i, x in enumerate((.16, .32, .48) if cerca else (.4,)):
            h = .45 / (3 if cerca else 1)
            w.bloque('moldura', a - x * (d > .3), b + x * (d > .3), ZA - .25 + i * h, ZA - .25 + (i + 1) * h, d + x)
        w.bloque('piedra', a, b, ZA + .2, alto - .25, d - .02 if d > .3 else d)
        w.bloque('moldura', a - .14 * (d > .3), b + .14 * (d > .3), alto - .25, alto, d + .16)
    ang = math.atan2(w.l.n[1], w.l.n[0])
    w.bloque('zocalo', 0, L, -3, .9, .22)
    for i, (a, b) in enumerate(((0, s0), (s1, L))):
        entabla(a, b, .12)
        cols = [a + (b - a) * k / 5 for k in range(1, 5)]
        for c in cols:
            x, y = w.l.p(c, .1)
            r = .56
            revolucion(M, 'piedra', x, y, [(r * 1.3, -1), (r * 1.3, 1.25), (r * 1.12, 1.45), (r, 1.6), (r * .86, ZC - .85)], 12 if cerca else 6, ang - math.pi / 2, 0, math.pi)
            revolucion(M, 'moldura', x, y, [(r * .86, ZC - .85), (r * 1.0, ZC - .8), (r * .9, ZC - .7), (r * .9, ZC - .5), (r * 1.25, ZC - .22), (0, ZC - .22)], 12 if cerca else 6, ang - math.pi / 2, 0, math.pi)
            w.bloque('moldura', c - .78, c + .78, ZC - .22, ZC + .02, .92)
            entabla(c - .62, c + .62, .72, alto=ZT + .3)
    def pilastra(c, alto=ZT + .35):                   # pilastra gruesa con cajón hundido y capitel de varias molduras
        w.bloque('piedra', c - .95, c + .95, -2, ZC - .7, .42)
        w.bloque('zocalo', c - 1.1, c + 1.1, -2.5, 1.2, .62)
        for x0, x1, y0, y1 in ((-.95, -.6, 1.5, ZC - 1.2), (.6, .95, 1.5, ZC - 1.2), (-.95, .95, 1.2, 1.7), (-.95, .95, ZC - 1.3, ZC - .7)):
            w.bloque('piedra', c + x0, c + x1, y0, y1, .6)
        for i, x in enumerate((.12, .22, .34)):
            w.bloque('moldura', c - .95 - x * .7, c + .95 + x * .7, ZC - .7 + i * .24, ZC - .7 + (i + 1) * .24, .6 + x)
        entabla(c - .95, c + .95, .7, alto=alto)
    for c in (1.0, L - 1.0): pilastra(c)
    for c in (s0 + .95, s1 - .95): pilastra(c, ZT + .55)
    entabla(s0 + 1.9, s1 - 1.9, .16, z=ZC + .5, alto=ZT + .25)
    m = (s0 + s1) / 2
    w.bloque('piedra', s0 + .4, s1 - .4, ZT, ZT + 1.15, -.1, -1.2)
    w.vano('hueco', m, 0, 3.4, 1.2, .05); w.anillo('moldura', m, 3.4, 1.2, .34, .2)
    for s in (-1, 1):
        w.bloque('moldura', m + s * 1.37 - .17, m + s * 1.37 + .17, 0, 3.4, .2)
        if cerca:                                     # faroles
            f = m + s * 2.5
            w.bloque('hierro', f - .04, f + .04, 3.3, 3.4, .7); w.bloque('hierro', f - .22, f + .22, 3.45, 4.1, .95, .5); w.bloque('hierro', f - .3, f + .3, 4.1, 4.18, 1.02, .43)
    if cerca:                                         # escudo
        w.plano('moldura', [(m + x, 6.2 + y) for x, y in ((-.35, .2), (0, -.5), (.35, .2), (.42, .7), (.2, .75), (0, 1.1), (-.2, .75), (-.42, .7))], .14)
        for k in range(9): w.bloque('hierro', m - 1.1 + k * .275 - .025, m - 1.1 + k * .275 + .025, 0, 3.4, .11)
    for a, b in (((U0, V0), (-27.15, V0)), ((-27.15, V1), (U0, V1))):
        x = W(a, b); x.bloque('moldura', 0, x.L, ZA - .25, ZA + .2, .4); x.bloque('moldura', 0, x.L, ZT - .27, ZT - .03, .16); x.bloque('zocalo', 0, x.L, -3, .9, .2)
    return M
