"""Torres del Parque. Planta y pisos de cada escalón: Catastro. Alto por piso, ventanas corridas,
antepechos y balcones: deducidos de fotos de Commons."""
import json, math, os
from piezas import Malla, Lado, area

PROCEDENCIA = 'MEDIDO: planta y pisos de cada escalón, Catastro Bogotá. DEDUCIDO: 2,7 m por piso; un escalón pasa de 28 a 18 pisos según foto aérea; ventanas y balcones de fotos de Commons. SUPUESTO: reparto exacto de los balcones y remates de ascensores.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((176, 98, 62), .9, 0), 'ladrillo-claro': ((190, 112, 74), .9, 0), 'vidrio': ((92, 104, 112), .2, .2),
           'azotea': ((150, 96, 70), .95, 0)}
PISO, ANTEPECHO, SALE = 2.7, 1.25, 0.28
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'torres-parque-huella.json')))
ORIGEN = (-74.0676229, 4.6128560)
CAMARAS = [((-190, -40, 25), (5, 0, 42), 30), ((70, -165, 120), (0, 0, 35), 30), ((-75, 28, 2), (12, 45, 40), 22)]
SOL = -60


def dentro(p, pol):
    r = False
    for i in range(len(pol)):
        (x1, y1), (x2, y2) = pol[i - 1], pol[i]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            r = not r
    return r


def centro(p):
    return tuple(sum(x[i] for x in p) / len(p) for i in (0, 1))


def hacer(cerca=True):
    M = Malla('torres-parque')
    P = [(max(1, p['pisos']), p['planta'] if area(p['planta']) > 0 else p['planta'][::-1]) for p in H['piezas']]
    for i, (pisos, planta) in enumerate(P):
        z1 = pisos * PISO
        sobre = [q for q in P if q is not P[i] and q[0] < pisos and dentro(centro(planta), q[1])]
        z0 = max([q[0] * PISO for q in sobre], default=-6)
        M.prisma('ladrillo', planta, z0, z1 + 1.0, 'azotea')
        if pisos == 1:
            continue
        for j in range(len(planta)):
            l = Lado(planta[j], planta[(j + 1) % len(planta)])
            if l.L < 2.2:
                continue
            # Pared medianera: ciega, como los costados de cada escalón en las fotos.
            m = l.p(l.L / 2, .5)
            if any(q is not P[i] and dentro(m, q[1]) and q[0] > 1 and q not in sobre for q in P):
                continue
            for k in range(max(0, round(z0 / PISO)), pisos):
                a, b = k * PISO + ANTEPECHO, (k + 1) * PISO - .12
                g = lambda s, d, z: (*l.p(s, d), z)
                e = .25
                M.cara('vidrio', [g(e, .03, a), g(l.L - e, .03, a), g(l.L - e, .03, b), g(e, .03, b)])
                if cerca and k % 2 == j % 2 and l.L > 3:     # antepecho que sale: balcón alternado
                    x0, x1, d, h0, h1 = e, l.L * .6, 1.15, k * PISO - .1, a      # planta en punta
                    xp = x0 + (x1 - x0) * .3
                    M.cara('ladrillo-claro', [g(x0, 0, h0), g(xp, d, h0), g(xp, d, h1), g(x0, 0, h1)])
                    M.cara('ladrillo-claro', [g(xp, d, h0), g(x1, 0, h0), g(x1, 0, h1), g(xp, d, h1)])
                    M.cara('ladrillo-claro', [g(x0, 0, h1), g(xp, d, h1), g(x1, 0, h1)])
                    M.cara('ladrillo-claro', [g(x0, 0, h0), g(x1, 0, h0), g(xp, d, h0)])
    # Remate de ascensores en la pieza más alta de cada torre (visible en las fotos).
    for pisos, planta in P:
        if pisos in (34, 30, 18):
            c = [sum(p[i] for p in planta) / len(planta) for i in (0, 1)]
            M.prisma('ladrillo', [(c[0] - 2.2, c[1] - 1.8), (c[0] + 2.2, c[1] - 1.8), (c[0] + 2.2, c[1] + 1.8), (c[0] - 2.2, c[1] + 1.8)], pisos * PISO, pisos * PISO + 6)
    return M
