"""Hospital de San José. Pabellones en peine hacia la plaza España, con la entrada al centro. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, Marco
from archivo_general import tapa
from palacio_san_francisco import pared
from casa_moneda import techo
from biblioteca_nacional import letrero
from tecnico_central import largo as largo_, baranda

PROCEDENCIA = ('MEDIDO: planta de los pabellones en peine, del cuerpo de entrada de 16,7 m de frente y del ala suroriental, y número de pisos, Catastro Bogotá (655887, 655886, 655884). '
               'DEDUCIDO: alturas, tres ejes de vanos, balcón y portada del cuerpo de entrada por proporción con esos 16,7 m en «Bogotá Hospital de San José.JPG»; costado, galería y techos en «Bogotá - Hospital de San José Los Mártires.JPG» y «Hospital San José.JPG»; ala de tres pisos con 14 ejes en «2019 Bogotá - Fachada oriental del Hospital de San José». '
               'SUPUESTO: ritmo de ventanas de los costados internos, cuerpo posterior y sus cubiertas, sin foto. No se modelan los anexos bajos del suroccidente.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 16.0, 'altura_tipo': 'deducida'}
HUELLAS = [655887, 655886, 655884]
FOTOS = ['File:Bogotá Hospital de San José.JPG', 'File:Bogotá - Hospital de San José Los Mártires.JPG', 'File:Hospital San José.JPG', 'File:2019 Bogotá - Fachada oriental del Hospital de San Joséen el barrio San Bernardo - Carrera 13 con calle 3.jpg', 'File:Hospital de S.José.jpg']
ORIGEN = (-74.08639, 4.60334)
COLORES = {'cal': ((240, 239, 233), .9, 0), 'cal-ocre': ((234, 208, 146), .9, 0), 'piedra': ((158, 153, 146), .95, 0), 'vidrio': ((46, 50, 52), .25, 0), 'madera-verde': ((40, 58, 48), .7, 0),
           'zinc-rojo': ((188, 84, 76), .7, .1), 'zinc-gris': ((150, 152, 150), .7, .2), 'hierro': ((34, 34, 36), .6, .4), 'cal-alero': ((222, 220, 212), .9, 0)}
m = Marco(0, 0, -32.6)                    # u hacia el suroriente, v hacia la plaza España (nororiente)
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(20.5, 117, 1.7), cam(4.5, 88, 6.6), 24), (cam(70, 150, 62), cam(4, 62, 2), 32), (cam(-2, 108, 1.7), cam(4.2, 91, 6.4), 24)]
SOL = 170
ZB = 5.75                                 # faja de entrepiso
FINO = [True]


def largo(W, *a, **k):
    """Faja con relieve de cerca, plana de lejos."""
    largo_(W, *a, **k) if FINO[0] else W.rect(*a[:6])


def ventana(W, c, r, z0, zi, arco, cerca, d=0.0):
    """Ventana de los costados: marco ocre con relieve, hoja oscura y cruceros."""
    if not cerca:
        W.rect('vidrio', c - r, c + r, z0, zi + r * .7 * arco, .04)
        return
    w = .24; seg = W.seg; W.seg = 4
    if arco: W.vano('cal-ocre', c, z0 - .3, zi, r + w, .08); W.vano('vidrio', c, z0, zi, r, .11)
    else: W.rect('cal-ocre', c - r - w, c + r + w, z0 - .3, zi + w, .08); W.rect('vidrio', c - r, c + r, z0, zi, .11)
    W.rect('cal-ocre', c - r - w - .08, c + r + w + .08, z0 - .34, z0 - .12, .13); W.seg = seg
    W.rect('madera-verde', c - .035, c + .035, z0, zi + (r if arco else 0) - .02, .13)


def hacer(cerca=True):
    M = Malla('san-jose'); SEG = 7 if cerca else 2; FINO[0] = cerca
    lado = lambda u0, v0, u1, v1: Muro(M, m(u0, v0), m(u1, v1), SEG)

    def fajas(W, z=13.0, pil=(), e=(0, 0)):
        for z0, z1, d in ((ZB - .12, ZB + .12, .14), (z - .75, z - .6, .1), (z - .3, z, .22)): largo(W, 'cal-ocre', 0, W.L, z0, z1, d)
        W.rect('piedra', 0, W.L, -3, 1.0, .06)
        for s in pil: largo(W, 'cal-ocre', s - .45, s + .45, 1.0, z - .75, .16)

    def costado(W, z=13.0, paso=3.1, borde=.8, pil=True):
        paso *= 1 if cerca else 1.75
        W.rect('cal', 0, W.L, -3, z, 0); n = max(1, round((W.L - 2 * borde) / paso))
        fajas(W, z, (.47, W.L - .47) if pil else ())
        for k in range(n):
            c = borde + (W.L - 2 * borde) * (k + .5) / n; ventana(W, c, .58, 1.6, 4.3, False, cerca); ventana(W, c, .58, 7.3, 9.9, True, cerca)

    def ventanal(W, c, r, z0, zi, z1, arco):
        """Marco ocre alrededor de un vano hundido."""
        if not cerca: return
        w = .32
        for a, b in ((c - r - w, c - r), (c + r, c + r + w)): largo(W, 'cal-ocre', a, b, z0 - .25, zi, .1)
        if arco: W.anillo('cal-ocre', c, zi, r, w, .1)
        else: largo(W, 'cal-ocre', c - r - w, c + r + w, zi, zi + w, .1)
        largo(W, 'cal-ocre', c - r - w - .1, c + r + w + .1, z0 - .42, z0 - .2, .2)

    # ---- cuerpo de entrada
    E = lado(12.3, 91.2, -4.4, 91.2); L = E.L; c = L / 2; cr = 'madera-verde' if cerca else None
    pared(E, 'cal', 0, L, -3, ZB, [(3.24, .95, 1.25, 4.35, 0), (c, 1.02, .02, 3.4, 1), (L - 3.24, .95, 1.25, 4.35, 0)], .4, 'vidrio', cruz=None)
    pared(E, 'cal', 0, L, ZB, 13.4, [(3.24, .92, 7.3, 9.75, 1), (c, 1.22, 6.15, 9.6, 1), (L - 3.24, .92, 7.3, 9.75, 1)], .4, 'vidrio', cruz=cr)
    for a, b in ((0, c - 1.75), (c + 1.75, L)): largo(E, 'piedra', a, b, -3, 2.0 if b - a > 1 else 2, .07)
    for x in (3.24, L - 3.24):
        ventanal(E, x, .95, 1.25, 4.35, 0, False); ventanal(E, x, .92, 7.3, 9.75, 0, True)
        E.rect('madera-verde', x - .05, x + .05, 1.25, 4.35, -.34) if cerca else None
        for z in (2.0, 2.8, 3.6) if cerca else (): E.rect('madera-verde', x - .95, x + .95, z - .03, z + .03, -.33)
    ventanal(E, c, 1.22, 6.5, 9.6, 0, True)
    if cerca:                                                    # portada: paño ocre con arco, reja de abanico y balcón
        for a, b in ((c - 1.75, c - 1.02), (c + 1.02, c + 1.75)): largo(E, 'piedra', a, b, 0, 1.9, .14); largo(E, 'cal-ocre', a, b, 1.9, 3.3, .14); largo(E, 'cal', a - .05, b + .05, 3.2, 3.45, .24)
        n = E.seg; ar = [(c + 1.02 * math.cos(math.pi * i / n), 3.4 + 1.02 * math.sin(math.pi * i / n)) for i in range(n + 1)]
        E.plano('cal-ocre', ar[::-1] + [(c + 1.75, 3.4), (c + 1.75, ZB), (c - 1.75, ZB), (c - 1.75, 3.4)], .14); E.anillo('cal', c, 3.4, 1.02, .22, .24)
        for i in range(1, 7): t = math.pi * i / 7; E.plano('hierro', [(c - .02, 3.4), (c + .02, 3.4), (c + math.cos(t) + .02, 3.4 + math.sin(t)), (c + math.cos(t) - .02, 3.4 + math.sin(t))], -.3)
        E.anillo('hierro', c, 3.4, .5, .05, -.28); E.rect('hierro', c - 1.02, c + 1.02, 3.36, 3.44, -.28)
        for k, (z, x, d) in enumerate(((5.05, .35, .4), (5.35, .6, .62), (5.65, .85, .85))): E.bloque('cal', c - x, c + x, z, z + .3, d)
        E.bloque('cal', c - 1.75, c + 1.75, 5.95, 6.12, 1.0)
        for z in (6.2, 7.05): E.bloque('hierro', c - 1.7, c + 1.7, z, z + .05, .96, .9)
        for k in range(18): s = c - 1.68 + 3.36 * k / 17; E.rect('hierro', s - .025, s + .025, 6.2, 7.05, .93)
        for sg in (-1, 1):
            for k in range(4): x = c + sg * 1.68; g = E.g; q = [g(x, .15 + .25 * k, 6.2), g(x, .2 + .25 * k, 6.2), g(x, .2 + .25 * k, 7.05), g(x, .15 + .25 * k, 7.05)]; M.cara('hierro', q); M.cara('hierro', q[::-1])
    else: E.bloque('cal', c - 1.75, c + 1.75, 5.8, 6.12, .9); E.bloque('hierro', c - 1.7, c + 1.7, 6.2, 7.0, .95, .9)
    fajas(E, 13.4); 
    for s in (.5, L - .5): largo(E, 'cal-ocre', s - .5, s + .5, 2.0, 12.65, .2)
    for s in (c - 2.6, c + 2.6): largo(E, 'cal', s - .22, s + .22, ZB + .15, 12.6, .07)
    if cerca: letrero(M, 'hierro', lado(12.3, 91.28, -4.4, 91.28), c, 11.55, ['HOSPITAL DE S.JOSE'], .52, 5.2)
    for W in (lado(-4.4, 91.2, -4.4, 83.2), lado(12.3, 83.2, 12.3, 91.2)):
        W.rect('cal', 0, W.L, -3, 13.4, 0); fajas(W, 13.4, (.5, W.L - .5))
        for s in (2.7, 5.3): ventana(W, s, .6, 1.6, 4.3, False, cerca); ventana(W, s, .6, 7.3, 9.9, True, cerca)
        largo(W, 'cal-ocre', 1.6, W.L - 1.6, 11.4, 12.2, .05)
        if cerca: letrero(M, 'hierro', Muro(M, W.l.p(0, .04), W.l.p(W.L, .04)), W.L / 2, 11.62, ['HOSPITAL DE S.JOSE'], .42, 4.0)
    techo(M, m, -4.4, 12.3, 83.2, 91.2, 13.4, .3, .85, 1, 1, 'zinc-rojo', 'cal-alero', 'cal')
    M.prisma('cal', m.rect(-4.3, 12.3, 83.1, 91.1), 13.2, 13.42)

    # ---- pabellones: (u0, u1, v0, v1, alto, lados con ventanas)
    def pabellon(u0, u1, v0, v1, z=12.6, atras=False, frente=True, paso=3.1, k1=1):
        W = lado(u1, v1, u0, v1)
        if frente:
            n = 3 if W.L > 11.5 else 2
            vs = [(W.L * (k + .5) / n * .8 + W.L * .1, .62, 0) for k in range(n)]
            pared(W, 'cal', 0, W.L, -3, ZB, [(x, r, 1.6, 4.3, 0) for x, r, _ in vs], .3, 'vidrio'); pared(W, 'cal', 0, W.L, ZB, z, [(x, r, 7.3, 9.8, 1) for x, r, _ in vs], .3, 'vidrio', cruz=cr)
            for x, r, _ in vs: ventanal(W, x, r, 1.6, 4.3, 0, False); ventanal(W, x, r, 7.3, 9.8, 0, True)
            fajas(W, z, (.47, W.L - .47))
        else: W.rect('cal', 0, W.L, -3, z, 0)
        costado(lado(u0, v1, u0, v0), z, paso); costado(lado(u1, v0, u1, v1), z, paso)
        if atras: costado(lado(u0, v0, u1, v0), z, paso)
        techo(M, m, u0, u1, v0, v1, z, .3, .8, 1, k1, 'zinc-rojo', 'cal-alero', 'cal'); 
    for u0, u1 in ((20.2, 31.4), (-23.6, -12.0)): pabellon(u0, u1, 69.0, 86.1, atras=True)
    for u0, u1 in ((41.7, 51.3), (65.2, 74.9), (-42.7, -32.6)): pabellon(u0, u1, 33.0, 86.2)
    pabellon(-66.6, -56.4, 33.6, 86.9, 12.6)
    # cuerpo largo detrás de la entrada y espina transversal
    pabellon(-2.8, 11.1, 29.5, 83.2, 11.2, frente=False, k1=0); pabellon(11.0, 23.5, 33, 69, 10.8, frente=False)
    W = lado(78.2, 33, -65.2, 33); W.rect('cal', 0, W.L, -3, 11.6, 0); W.ventanas('vidrio', 2, 46 if cerca else 23, 1.2, 2.6, 1.6, 5.7); W = lado(78.2, 25.2, 78.2, 33); costado(W, 11.6); W = lado(-65.2, 33, -65.2, 25.2); costado(W, 11.6)
    techo(M, m, -65.2, 78.2, 25.2, 33, 11.6, .3, .6, 1, 1, 'zinc-rojo', 'cal-alero', 'cal')

    # ---- galerías que unen la entrada con sus pabellones
    for u0, u1, v0, v1 in ((11.1, 20.2, 70.5, 77.0), (-12.0, -2.8, 71.8, 77.3)):
        W = lado(u1, v1, u0, v1); n = 3
        M.prisma('cal', m.rect(u0, u1, v0, v1), 5.2, 5.9, base=True); M.prisma('zinc-gris', m.rect(u0, u1, v0 - .3, v1 + .5), 9.6, 9.8, base=True); M.prisma('vidrio', m.rect(u0, u1, v0 + .3, v1 - .5), 5.9, 9.6)
        for k in range(n + 1): s = min(max(W.L * k / n, .3), W.L - .3); W.bloque('cal', s - .25, s + .25, -3, 5.2, -.02, -.5); W.bloque('cal-ocre', s - .2, s + .2, 5.9, 7.0, .02, -.3); W.bloque('hierro', s - .05, s + .05, 7.0, 9.6, -.1, -.2)
        largo(W, 'cal-ocre', 0, W.L, 5.55, 5.9, .12)
        if cerca:
            baranda(W, 'cal', .2, W.L - .2, 5.9, 6.95, -.05, .32, -.22)
            for z in (7.6, 8.4): W.rect('hierro', 0, W.L, z, z + .06, -.45)
            for k in range(1, 12): W.rect('hierro', W.L * k / 12 - .025, W.L * k / 12 + .025, 7.0, 9.6, -.44)
        else: W.bloque('cal', 0, W.L, 5.9, 6.9, -.05, -.2)

    # ---- cuerpo posterior y ala suroriental de tres pisos
    Q = [m(*p) for p in [(-65, 25.2), (-65.7, 14.4), (-47.1, 15.4), (-46.8, -34), (-32.4, -33.9), (-32.5, -18.4), (-23.5, -18.3), (-23.4, -33.8), (-8.9, -33.7), (-8.9, -5.2), (-2.5, -5.1), (-2.6, 19.9), (62.2, 20.0), (62.2, 25.2)]]
    M.prisma('cal', Q, -3, 10.4, 'zinc-gris')
    for a, b in zip(Q, Q[1:]):
        W = Muro(M, a, b, 4)
        if W.L > 8: W.ventanas('vidrio', 3, round(W.L / (4 if cerca else 7)), 1.3, 1.5, 1.6, 3.1)
    u0, u1, v0, v1, z = 61.9, 78.2, -34.9, 25.0, 13.6
    for W, n in ((lado(u1, v0, u1, v1), 14), (lado(u0, v1, u0, v0), 14), (lado(u0, v0, u1, v0), 4)):
        W.rect('cal', 0, W.L, -3, z, 0)
        for a, b, d in ((3.95, 4.3, .14), (9.3, 9.55, .12), (z - .35, z, .2)): largo(W, 'cal-ocre', 0, W.L, a, b, d)
        for s in (.45, W.L - .45): largo(W, 'cal-ocre', s - .42, s + .42, 0, z - .35, .16)
        for k in range(n):
            s = 1.2 + (W.L - 2.4) * (k + .5) / n
            W.rect('vidrio', s - .62, s + .62, 1.3, 3.2, .05); ventana(W, s, .62, 5.1, 7.5, True, cerca); ventana(W, s, .62, 10.4, 12.3, False, cerca)
    techo(M, m, u0, u1, v0, v1, z, .3, .95, 1, 1, 'zinc-rojo', 'cal-alero', 'cal')
    return M
