"""Templo de Bogotá (Iglesia de Jesucristo de los Santos de los Últimos Días). Planta: Catastro. Alzados: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta del templo y del pórtico, Catastro Bogotá (UAECD, CC BY 4.0); altura total de 37,8 m hasta la estatua (churchofjesuschristtemples.org). '
               'DEDUCIDO: cuerpos, cornisas, cinco arcos del pórtico, torre y estatua por proporción en «Templo Sud de Bogotá jul 2018 - 1», con el ancho de Catastro como escala (error cercano a 0,5 m); costado norte en «Iglesia SUD en Bogotá». '
               'SUPUESTO: costado sur y fondo iguales al norte y a los extremos visibles; dibujo de los vitrales simplificado. No se modelan la reja ni los edificios vecinos del conjunto.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 37.8, 'altura_tipo': 'medida', 'altura_que': 'la estatua de la torre, cifra publicada'}
HUELLAS = [243161, 243162, 243163]
FOTOS = ['File:Templo Sud de Bogotá jul 2018 - 1.jpg', 'File:Iglesia SUD en Bogotá.jpg', 'File:Templo 2 Bogotá jul 2018.jpeg']
ORIGEN = (-74.05622, 4.7078)
COLORES = {'piedra-granito': ((208, 204, 192), .85, 0), 'piedra-cornisa': ((190, 185, 172), .88, 0), 'piedra-panel': ((184, 178, 166), .9, 0), 'piedra-zocalo': ((168, 162, 150), .9, 0),
           'vidrio-vitral': ((134, 172, 176), .3, 0), 'metal-emplomado': ((206, 214, 208), .5, .2), 'metal-dorado': ((214, 164, 48), .3, .8), 'madera-puerta': ((62, 46, 38), .6, 0), 'piedra-piso': ((176, 170, 158), .95, 0)}
m = Marco(0, 0, -9.9)                                   # u hacia la fachada (oriente), v hacia el norte
EJE = -.85
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(66, -1.5, 1.7), cam(20, EJE, 14.5), 25), (cam(75, 62, 50), cam(4, 0, 8), 34), (cam(58, 26, 1.8), cam(26, 0, 9), 26)]
SOL = 55


def hacer(cerca=True):
    M = Malla('templo-sud'); SEG = 12 if cerca else 6
    pris = lambda mat, u0, u1, v0, v1, z0, z1, t=None, b=False: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, t, b)
    muro = lambda a, b: Muro(M, m(*a), m(*b), SEG)

    def cuerpo(u0, u1, v0, v1, z, vuelo=.55, z0=-3):
        """Bloque de granito con cornisa de tres pasos; z es el borde superior."""
        pris('piedra-granito', u0, u1, v0, v1, z0, z - .85)
        p = ((.3, .85, .55), (.65, .55, .22), (1.0, .22, 0)) if cerca else ((.7, .85, 0),)
        for f, a, b in p: e = vuelo * f; pris('piedra-cornisa', u0 - e, u1 + e, v0 - e, v1 + e, z - a, z - b, 'piedra-piso', True)

    def vitral(W, c, z0, z1, a):
        W.vano('vidrio-vitral', c, z0, z1 - a, a, .05)
        if not cerca: return
        W.anillo('piedra-cornisa', c, z1 - a, a, .16, .14)
        for s in (-1, 1): W.bloque('piedra-cornisa', c + s * (a + .08) - .08, c + s * (a + .08) + .08, z0, z1 - a, .14)
        W.bloque('piedra-cornisa', c - a - .2, c + a + .2, z0 - .22, z0, .2)
        W.anillo('metal-emplomado', c, z1 - a, a * .45, .06, .1, 0, 2 * math.pi)
        for k in (-.42, .42): W.rect('metal-emplomado', c + k * a - .025, c + k * a + .025, z0, z1 - a * 1.5, .09)
        n = max(2, round((z1 - z0) / 2.2))
        for i in range(1, n):
            z = z0 + (z1 - z0 - a) * i / n
            for d in (-.09, .09): W.rect('metal-emplomado', c - a, c + a, z + d - .025, z + d + .025, .1)

    # Cuerpo principal y pabellones salientes
    cuerpo(-25.7, 21.8, -12.0, 10.35, 14.9)
    pris('piedra-zocalo', -25.9, 22.0, -12.2, 10.55, -3, .9)
    for u0, u1 in ((-22.45, -9.95), (6.9, 19.45)):
        for v0, v1, sg in ((9.5, 11.6, 1), (-13.2, -11.2, -1)):
            cuerpo(u0, u1, v0, v1, 15.35 if u0 > 0 else 15.3); c = (u0 + u1) / 2
            cuerpo(c - 2.5, c + 2.5, *((9.0, 12.1) if sg > 0 else (-13.7, -10.7)), 16.7)
            a, b = ((c + 2.5, 12.1), (c - 2.5, 12.1)) if sg > 0 else ((c - 2.5, -13.7), (c + 2.5, -13.7))
            W = muro(a, b); vitral(W, 2.5, 1.6, 14.6, .8); cerca and W.anillo('piedra-panel', 2.5, 13.8, 1.35, .22, .1)
            a, b = ((u1, 11.6), (u0, 11.6)) if sg > 0 else ((u0, -13.2), (u1, -13.2)); W = muro(a, b); W.bloque('piedra-zocalo', -.15, W.L + .15, -3, .9, .75)
            for s in (.65, 3.1, W.L - 3.1, W.L - .65):
                W.bloque('piedra-granito', s - .5, s + .5, .9, 14.5, .28)
            for s in (1.88, W.L - 1.88): W.rect('piedra-panel', s - .45, s + .45, 1.6, 12.6, .04); cerca and W.anillo('piedra-cornisa', s, 13.4, .3, .1, .08, 0, 2 * math.pi)
    for sg in (1, -1):                                  # paño largo entre pabellones: cuatro vitrales
        W = muro((6.4, 10.35), (-9.4, 10.35)) if sg > 0 else muro((-9.4, -12.0), (6.4, -12.0))
        for i in range(4): vitral(W, W.L * (i + .5) / 4, 1.6, 12.8, .42)
        W = muro((21.8, 10.35), (19.45, 10.35)) if sg > 0 else muro((19.45, -12.0), (21.8, -12.0)); W.rect('piedra-panel', .7, 1.7, 1.6, 12.6, .04)
        W = muro((-22.45, 10.35), (-25.7, 10.35)) if sg > 0 else muro((-25.7, -12.0), (-22.45, -12.0)); W.rect('piedra-panel', 1.1, 2.1, 1.6, 12.6, .04)

    # Frente oriental, y el fondo con la misma composición sin la entrada
    for u, s in ((21.8, 1), (-25.7, -1)):
        lo, hi = sorted((u - s * 1.5, u + s * .8)); cuerpo(lo, hi, EJE - 7.1, EJE + 7.1, 15.75)
        W = muro((u + s * .8, EJE - 7.1 * s), (u + s * .8, EJE + 7.1 * s))
        for c in (.6, 2.5, 4.35, W.L - 4.35, W.L - 2.5, W.L - .6):
            if c in (2.5, W.L - 2.5):
                W.rect('piedra-panel', c - .62, c + .62, 1.6, 12.4, .04)
                if cerca:
                    for k in range(5): W.bloque('piedra-granito', c - .5 + k * .22, c - .4 + k * .22, 8.5, 12.4, .1)
                    W.anillo('piedra-cornisa', c, 13.5, .42, .1, .08, 0, 2 * math.pi)
            else: W.bloque('piedra-granito', c - .55, c + .55, -1, 14.9, .28)
        W.bloque('piedra-zocalo', -.1, W.L + .1, -3, .9, .4)
        V = muro((u, -12.0 if s > 0 else 10.35), (u, 10.35 if s > 0 else -12.0))
        for c in (2.0, V.L - 2.0):
            vitral(V, c, 1.6, 12.6, .55)
            for k in range(7) if cerca else ():         # rayos grabados sobre el vitral
                t = math.pi * k / 6; V.plano('piedra-panel', [(c + r * math.cos(t + d), 12.05 + r * math.sin(t + d)) for r, d in ((.95, -.03), (1.6, -.03), (1.6, .03), (.95, .03))], .035)
    cuerpo(20, 24.95, EJE - 3.25, EJE + 3.25, 18.4); cuerpo(-28.2, -24, EJE - 3.25, EJE + 3.25, 18.3)
    for W in (muro((24.95, EJE - 3.25), (24.95, EJE + 3.25)), muro((-28.2, EJE + 3.25), (-28.2, EJE - 3.25))):
        W.vano('piedra-panel', 3.25, 7.2, 15.0, .75, .04); W.anillo('piedra-cornisa', 3.25, 15.0, .75, .22, .16); W.anillo('piedra-panel', 3.25, 15.0, 1.3, .2, .08)
        for s in (-1, 1): W.bloque('piedra-cornisa', 3.25 + s * .86 - .11, 3.25 + s * .86 + .11, 7.2, 15.0, .16); W.bloque('piedra-granito', 3.25 + s * 2.6 - .65, 3.25 + s * 2.6 + .65, 0, 17.5, .16)
        W.bloque('piedra-zocalo', -.1, 6.6, -3, .9, .3)

    # Torre, aguja y estatua
    U = 14.0
    cuerpo(U - 3.5, U + 3.5, EJE - 3.5, EJE + 3.5, 20.3, .35, 14)
    for a in (-1, 1):
        for b in (-1, 1):
            u, v = U + a * 3.2, EJE + b * 3.2; pris('piedra-granito', u - .62, u + .62, v - .62, v + .62, 15, 21.5); pris('piedra-cornisa', u - .75, u + .75, v - .75, v + .75, 21.5, 21.75, None, True)
            u, v = U + a * 1.9, EJE + b * 1.9; pris('piedra-granito', u - .6, u + .6, v - .6, v + .6, 20.2, 25.6); pris('piedra-cornisa', u - .74, u + .74, v - .74, v + .74, 25.6, 25.85, None, True)
    pris('piedra-granito', U - 1.95, U + 1.95, EJE - 1.95, EJE + 1.95, 20.2, 27.2)
    pris('piedra-cornisa', U - 2.1, U + 2.1, EJE - 2.1, EJE + 2.1, 27.2, 27.45, None, True); pris('piedra-cornisa', U - 2.25, U + 2.25, EJE - 2.25, EJE + 2.25, 27.45, 27.7, None, True)
    q = [(U + 1.95, EJE - 1.95), (U + 1.95, EJE + 1.95), (U - 1.95, EJE + 1.95), (U - 1.95, EJE - 1.95)]
    for a, b in zip(q, q[1:] + q[:1]): vitral(muro(a, b), 1.95, 20.7, 26.1, .48)
    x, y = m(U, EJE); g = math.radians(-9.9 + 45); k = math.sqrt(2)
    revolucion(M, 'piedra-granito', x, y, [(2.1 * k, 27.68), (.85 * k, 28.3), (.85 * k, 28.5), (.58 * k, 28.75), (.42 * k, 33.2), (0, 33.25)], 4, g)
    n = 12 if cerca else 6
    revolucion(M, 'metal-dorado', x, y, [(0, 33.1), (.38, 33.25), (.5, 33.65), (.38, 34.05), (.12, 34.2)], n)
    revolucion(M, 'metal-dorado', x, y, [(.2, 34.1), (.42, 34.25), (.36, 35.2), (.3, 35.7), (.38, 36.3), (.3, 36.75), (.12, 36.85), (.12, 36.95), (.21, 37.1), (.2, 37.35), (0, 37.5)] if cerca else [(.35, 34.1), (.35, 36.7), (0, 37.5)], n)
    c = lambda du, dv, z: (*m(U + du, EJE + dv), z)       # brazo y trompeta hacia el oriente
    barra(M, 'metal-dorado', c(.1, .3, 36.6), c(.55, .35, 36.95), .09); barra(M, 'metal-dorado', c(.15, .05, 37.12), c(1.35, .1, 37.72), .045); barra(M, 'metal-dorado', c(-.05, -.32, 36.6), c(.1, -.5, 35.8), .09)

    # Pórtico de cinco arcos con galería hasta la puerta
    def arcada(W, cs, r, zi, z1, e):
        """Muro con arcos abiertos de lado a lado; e = espesor hacia adentro."""
        n = SEG; b = [0] + [(p + q) / 2 for p, q in zip(cs, cs[1:])] + [W.L]
        for i, x in enumerate(cs):
            a = [(x + r, -3)] + [(x + r * math.cos(math.pi * k / n), zi + r * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(x - r, -3)]
            for d, s in ((0, 1), (-e, -1)):
                for f in ([(b[i], -3), (x - r, -3), (x - r, zi), (x - r, z1), (b[i], z1)], [(x + r, -3), (b[i + 1], -3), (b[i + 1], z1), (x + r, z1), (x + r, zi)], *[[p, (p[0], z1), (q[0], z1), q] for p, q in zip(a[1:-2], a[2:-1])]):
                    W.plano('piedra-granito', f[::s], d)
            for p, q in zip(a, a[1:]): M.cara('piedra-granito', [W.g(p[0], 0, p[1]), W.g(p[0], -e, p[1]), W.g(q[0], -e, q[1]), W.g(q[0], 0, q[1])][::-1])
            W.anillo('piedra-cornisa', x, zi, r, .2, .08)
            if cerca: W.bloque('piedra-cornisa', max(0, x - r - .9), x - r + .06, zi - .2, zi + .06, .1); W.bloque('piedra-cornisa', x + r - .06, min(W.L, x + r + .9), zi - .2, zi + .06, .1)
    u0, u1, v0, v1 = 33.35, 37.9, -12.9, 11.6; L = v1 - v0
    cs = [L / 2 + 4.85 * i for i in range(-2, 3)]
    arcada(muro((u1, v0), (u1, v1)), cs, 1.95, 3.0, 5.95, .9); arcada(muro((u0, v1), (u0, v0)), cs, 1.95, 3.0, 5.95, .9)
    arcada(muro((u1 - .9, v1), (u0 + .9, v1)), [(u1 - u0 - 1.8) / 2], 1.2, 3.0, 5.95, .9); arcada(muro((u0 + .9, v0), (u1 - .9, v0)), [(u1 - u0 - 1.8) / 2], 1.2, 3.0, 5.95, .9)
    pris('piedra-piso', u0, u1, v0, v1, -3, .12)
    for z, e in ((5.95, .12), (6.3, .35), (6.62, .6)): pris('piedra-cornisa', u0 - e, u1 + e, v0 - e, v1 + e, z, z + (.35 if z < 6.6 else .3), 'piedra-piso', True)
    for v in (-2.6, 1.0): pris('piedra-granito', 24.9, 33.4, v - .45, v + .45, -3, 5.6)
    pris('piedra-cornisa', 24.9, 33.4, -3.4, 1.8, 5.6, 6.25, 'piedra-piso', True); pris('piedra-piso', 24.9, 33.4, -2.2, .6, -3, .15)
    pris('piedra-granito', 25.0, 29.3, -4.1, 2.45, -3, 5.4, 'piedra-piso'); pris('piedra-cornisa', 24.9, 29.5, -4.3, 2.65, 5.4, 5.9, 'piedra-piso', True)
    W = muro((29.3, -4.1), (29.3, 2.45)); W.vano('piedra-panel', 3.27, .15, 2.8, 1.25, .04); W.rect('madera-puerta', 2.25, 4.3, .15, 2.75, .07); W.anillo('piedra-cornisa', 3.27, 2.8, 1.25, .16, .12)
    if cerca:
        for s in (2.76, 3.79): W.anillo('metal-emplomado', s, 1.7, .22, .05, .1, 0, 2 * math.pi); W.rect('metal-emplomado', s - .3, s - .25, .5, 2.5, .1); W.rect('metal-emplomado', s + .25, s + .3, .5, 2.5, .1)
        W.rect('metal-emplomado', 3.25, 3.3, .15, 2.75, .1)
    return M


SOMBRA_EXTRA = [(*m(14.0, EJE), .9, 37.5)]           # aguja y estatua
