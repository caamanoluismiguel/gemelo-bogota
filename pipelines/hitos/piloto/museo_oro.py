"""Museo del Oro. Planta: Catastro. Caja de mármol volada sobre un primer piso de vidrio, y edificio nuevo al oriente, medidos sobre una foto en esquina."""
import json, math, os
from piezas import Malla, Muro, muros, limpia
from palacio_san_francisco import con_huecos
from archivo_general import muro_vanos, adentro, tapa

PROCEDENCIA = ('MEDIDO: planta, voladizo del primer piso, patio cubierto y edificio oriental, Catastro Bogotá (607594, 607593, 607595, 607598). '
               'DEDUCIDO: con los 24,4 m de la cara del parque como escala, en BOG Museo del Oro.JPG: caja de 11,2 m que empieza a 4,2 m del piso y termina a 15,4 m, franja de vidrio con el nombre, '
               'ranura del costado norte y largo de la caja; edificio oriental de unos 32,5 m con fachada curva dentro de un marco, cinco ranuras y vano alto. '
               'El edificio nuevo junto al anterior lo cuenta El Espectador (elespectador.com/?p=2962393); que sea el cuerpo 607598 se deduce de la foto. '
               'SUPUESTO: caras sur y oriental, sin foto, van lisas; cubiertas; piso y divisiones del vestíbulo de vidrio. Catastro da 4 pisos al cuerpo oriental, menos de lo que muestra la foto.')
HUELLAS = [607594, 607593, 607595, 607598]
FOTOS = ['BOG Museo del Oro.JPG']
ORIGEN = (-74.072, 4.60192)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15.4, 'altura_tipo': 'deducida'}
COLORES = {'piedra-marmol': ((216, 212, 202), .8, 0), 'piedra-junta': ((178, 173, 162), .95, 0), 'piedra-oscura': ((112, 102, 88), .95, 0), 'piedra-arena': ((190, 176, 146), .9, 0),
           'concreto-cielo': ((120, 112, 100), .95, 0), 'concreto-cubierta': ((150, 148, 142), .95, 0), 'vidrio': ((44, 54, 60), .15, .2), 'vidrio-patio': ((150, 170, 178), .3, 0),
           'aluminio': ((172, 174, 172), .5, .4), 'letra': ((240, 240, 236), .7, 0)}
P = {p['id']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'museo-oro-huella.json')))['piezas']}
CAMARAS = [((-17.6, 37.8, 1.1), (-4.0, 11.5, 8.2), 26), ((-52, 72, 62), (20, -8, 9), 34), ((-31, 13, 2), (-7.5, 6.2, 5.8), 26)]
SOL = 250
ZB, ZT, Z0, Z1, ZX = 4.2, 15.4, 5.8, 7.25, 32.5       # base y tope de la caja, franja de vidrio, tope del edificio oriental
NO, SO, NE = (-1.47, 16.64), (-13.73, -4.44), (28.99, -1.6)


def letras(W, cerca):
    """'museo del oro' con trazos gruesos y finos, en el lugar de cada letra según la foto."""
    N, z0, h, d = 14, Z0 - .06, Z1 - Z0 + .04, .05
    sitio = lambda x: (lambda t: 24.4 * t / (t + (1 - t) * 1.49))((x - 425) / 735)
    def aro(a, b, z, h, g=.36, t0=0, t1=360, n=N):      # elipse gruesa a los lados y fina arriba
        c, k, r, q = (a + b) / 2, z + h / 2, (b - a) / 2, h / 2; f = .055
        for i in range(n):
            x, y = [math.radians(t0 + (t1 - t0) * (i + j) / n) for j in (0, 1)]
            p = lambda t, s: (c + (r - s * g * (b - a)) * math.cos(t), k + (q - s * f) * math.sin(t))
            W.plano('letra', [p(x, 1), p(x, 0), p(y, 0), p(y, 1)], d)
    R = lambda a, b, z, y: W.rect('letra', a, b, z, y, d)
    def e(a, b, z, h): aro(a, b, z, h, .3, 5, 322, 12); R(a + .3 * (b - a), b - .02, z + h * .52, z + h * .58)
    X = [tuple(map(sitio, p)) for p in ((543, 633), (650, 698), (713, 754), (756, 797), (806, 852), (875, 897), (906, 929), (940, 947), (963, 997), (1022, 1040), (1054, 1077))]
    (a, b), g = X[0], .34                                # m
    c = (a + b - g) / 2
    for x in (a + .12, c, b - g - .02): R(x, x + g, z0, z0 + h * .82)
    for x, y in ((a + .12 + g, c + g), (c + g, b - .02)): aro(x - .1, y, z0 + h * .5, h * .5, .3, 0, 150, 6)
    a, b = X[1]; g = .32                                 # u
    R(a, a + g, z0 + h * .3, z0 + h); R(b - g, b, z0, z0 + h); aro(a, b - .1, z0, h * .56, .3, 180, 330, 6)
    a, b = X[2]                                          # s
    aro(a, b - .08, z0 + h * .47, h * .53, .24, 35, 270, 7); aro(a + .05, b, z0, h * .53, .24, -145, 90, 7)
    e(*X[3], z0, h); aro(*X[4], z0, h)
    a, b = X[5]; q = h * .72; aro(a, b - .05, z0, q, .28); R(b - .22, b, z0, z0 + h); e(*X[6], z0, q); R(*X[7], z0, z0 + h)
    aro(*X[8], z0, h); a, b = X[9]; R(a + .05, a + .38, z0, z0 + h); aro(a + .3, b + .15, z0 + h * .55, h * .45, .28, 30, 150, 5); aro(*X[10], z0, h)


def hacer(cerca=True):
    M = Malla('museo-oro'); J = 'piedra-junta'
    base = limpia(P[607594]['planta'], .3); patio = P[607594]['huecos'][0]
    # Primer piso retrocedido: vidrio hacia el parque, piedra oscura en los demás lados
    for W in muros(M, base):
        frente = W.l.n[0] < -.7 and W.L > 10
        W.rect('vidrio' if frente else 'piedra-oscura', 0, W.L, .25 if frente else -3, ZB, 0)
        if frente:
            W.bloque('piedra-arena', 0, W.L, -3, .25, .3, -.1); W.bloque('aluminio', 0, W.L, 3.0, 3.08, .05)
            for k in range(8): W.bloque('aluminio', W.L * k / 7 - .04, W.L * k / 7 + .04, .25, ZB, .08)
    # Caja de mármol: contorno exterior de Catastro, con el voladizo incluido
    caja = [NO, SO, (-8.22, -7.89), (-1.27, -12.23), (17.39, -23.9), (23.41, -27.66), (33.83, -9.3), (27.55, -5.77), NE]; n = len(caja)
    tapa(M, 'concreto-cubierta', caja, ZT - .5, [patio]); M.cara('concreto-cielo', [(*q, ZB) for q in caja[::-1]])
    for a, b in zip(patio, patio[1:] + patio[:1]): M.cara('piedra-marmol', [(*a, 9), (*b, 9), (*b, ZT - .5), (*a, ZT - .5)][::1 if (b[0] - a[0]) * (patio[2][1] - a[1]) - (b[1] - a[1]) * (patio[2][0] - a[0]) < 0 else -1])
    M.prisma('vidrio-patio', patio, 8.6, 9.0)
    den = adentro(caja, .4)
    for i in range(n):
        a, b, c, d = caja[i], caja[(i + 1) % n], den[(i + 1) % n], den[i]; L = math.dist(a, b)
        V = [(.35, 1.1, Z0, Z1, .3, 'piedra-marmol'), (1.1, 22.0, Z0, Z1, .3, 'vidrio')] if i == 0 else [(.35, 8.6, Z0, Z1, .7, 'vidrio')] if i == n - 1 else []
        W = muro_vanos(M, 'piedra-marmol', a, b, ZB, ZT, V)
        M.cara('piedra-marmol', [(*a, ZT), (*b, ZT), (*c, ZT), (*d, ZT)]); M.cara('piedra-marmol', [(*c, ZT - .5), (*d, ZT - .5), (*d, ZT), (*c, ZT)])
        if i in (0, n - 1):                              # placas: juntas horizontales y verticales trabadas
            zs = [ZB, Z0, Z1, 9.3, 11.35, 13.4, ZT]
            for z in zs[3:-1]: W.rect(J, 0, L, z - .025, z + .025, .012)
            if cerca:
                for k, (u, v) in enumerate(zip(zs, zs[1:])):
                    if k == 1: continue
                    s = 1.3 if k % 2 else 2.35
                    while s < L - .5: W.rect(J, s - .015, s + .015, u, v, .012); s += 2.1
        if i == 0:
            if cerca:
                for k in range(1, 14): W.bloque('aluminio', 1.1 + 20.9 * k / 14 - .025, 1.1 + 20.9 * k / 14 + .025, Z0, Z1, -.22, -.3)
                letras(W, cerca)
            W.bloque('piedra-arena', L + .03, L + .75, -3, ZT - .3, .45, -1.2)       # machón del extremo sur
    # Enlace retrocedido entre la caja y el edificio nuevo
    M.prisma('piedra-oscura', [(27.7, -5.6), (33.83, -9.3), (35.0, -7.2), (28.95, -3.4)], -3, 14.0, 'concreto-cubierta')

    # Edificio oriental: marco de piedra y dentro una fachada curva con ranuras
    X = limpia(P[607598]['planta'], .3); k = min(range(len(X)), key=lambda i: math.dist(X[i], (57.1, -18.44)))
    A = X[k]; B = min(X, key=lambda q: math.dist(q, (35.79, -5.68))); W = Muro(M, A, B); L = W.L; F = 2.3; p = 1.5
    for a, b in zip(X, X[1:] + X[:1]):
        if (a, b) != (A, B): Muro(M, a, b).rect('piedra-marmol', 0, math.dist(a, b), -3, ZX, 0)
    den = adentro(X, .4); tapa(M, 'concreto-cubierta', X, ZX - .8)
    for a, b, c, d in zip(X, X[1:] + X[:1], den[1:] + den[:1], den): M.cara('piedra-marmol', [(*a, ZX), (*b, ZX), (*c, ZX), (*d, ZX)]); M.cara('piedra-marmol', [(*c, ZX - .8), (*d, ZX - .8), (*d, ZX), (*c, ZX)])
    muro_vanos(M, 'piedra-marmol', A, B, -3, ZX, [(p, L - p, -2.9, ZX - 1.4, F, 'vidrio')])
    m = 16 if cerca else 7; r = lambda i, d=0: W.l.p(p + .02 + (L - 2 * p - .04) * i / m, -F + .15 + (F - .25) * math.sin(math.pi * i / m) ** .8 - d)
    tops = [14.2, 17.1, 20.0, 22.9, 25.8]; zs = [-3] + [z for t in tops for z in (t - 1.15, t)] + [27.6]
    for j, (z0, z1) in enumerate(zip(zs, zs[1:])):
        for i in range(m):
            e = .35 if j % 2 else 0; q0, q1 = r(i, e), r(i + 1, e)
            M.cara('vidrio' if j % 2 else 'piedra-marmol', [(*q0, z0), (*q1, z0), (*q1, z1), (*q0, z1)])
            if j % 2:                                    # antepecho y dintel de cada ranura
                o0, o1 = r(i), r(i + 1)
                M.cara('piedra-marmol', [(*o0, z0), (*o1, z0), (*q1, z0), (*q0, z0)]); M.cara('piedra-oscura', [(*q0, z1), (*q1, z1), (*o1, z1), (*o0, z1)])
    for i in range(m): M.cara('piedra-marmol', [(*r(i), 27.6), (*r(i + 1), 27.6), (*W.l.p(p + (L - 2 * p) * (i + 1) / m, -F), 27.6), (*W.l.p(p + (L - 2 * p) * i / m, -F), 27.6)])
    if cerca:
        for z in range(2, 13, 2):
            for i in range(m): q0, q1 = r(i, -.012), r(i + 1, -.012); M.cara(J, [(*q0, z), (*q1, z), (*q1, z + .05), (*q0, z + .05)])
        for z in range(2, 31, 2):
            for s in (0, L - p): W.rect(J, s, s + p, z, z + .05, .012)
    return M
