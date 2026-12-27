"""Instituto Técnico Central La Salle. Pabellón de la carrera 17 en cal y ladrillo, alas con galerías de madera verde y torre octogonal. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, revolucion
from archivo_general import adentro, tapa
from palacio_san_francisco import pared

PROCEDENCIA = ('MEDIDO: planta del ala occidental con su pabellón saliente de 24,3 m, de las dos alas del patio y de la base de la torre, y número de pisos, Catastro Bogotá (656629, 656627, 656628, 656626, 656641, 656642, 602642, 602643). '
               'DEDUCIDO: tres pares de ventanas por piso, fajas de ladrillo, balaustres, cornisa con canes, mansarda y alturas del pabellón por proporción con ese frente en «Bogotá Instituto Técnico Central.JPG»; galerías y número de niveles en «TCI 2008.JPG» y «ET-ITC.Patio Central.jpg»; torre octogonal por proporción con las galerías y «ITC Torre banderas.jpg». '
               'SUPUESTO: paño entrante, cuerpo central y tramo norte de la carrera 17, tomados del dibujo «Fachada ITC 1915.JPG» y del pabellón, sin foto de hoy; caras hacia los predios vecinos. El claustro oriental no se modela.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 28.9, 'altura_tipo': 'deducida'}
HUELLAS = [656629, 656627, 656628, 656626, 656641, 656642, 602642, 602643]
ORIGEN = (-74.08132, 4.60645)
COLORES = {'cal': ((214, 211, 216), .9, 0), 'cal-junta': ((150, 147, 154), .95, 0), 'cal-crema': ((232, 220, 182), .9, 0), 'ladrillo': ((196, 94, 58), .9, 0), 'ladrillo-viejo': ((142, 96, 76), .95, 0),
           'piedra': ((198, 176, 128), .95, 0), 'vidrio': ((44, 56, 56), .25, 0), 'madera-verde': ((62, 104, 86), .7, 0), 'metal-mansarda': ((122, 44, 42), .7, .1), 'teja': ((150, 92, 74), .95, 0)}
AQUI = os.path.dirname(os.path.abspath(__file__))
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(AQUI, 'tecnico-central-huella.json')))['piezas']}
FOTOS = ['File:' + t for t in ('Bogotá Instituto Técnico Central.JPG', 'ET-ITC.Patio Central.jpg', 'TCI 2008.JPG', 'ITC Torre banderas.jpg', 'Entrada ITC.jpg', 'Fachada ITC 1915.JPG')]
A, B, C, D = (-71.25, 8.42), (-86.05, -11.65), (-80.39, -15.85), (-64.9, 2.6)       # pabellón: frente A-B, medianera B-C
Z1, Z2, Z3, Z4 = 3.6, 9.0, 13.3, 17.2                                              # zócalo, pisos, entablamento
ZT, Z0P, HP = 18.9, 1.5, 4.2                                                       # cornisa, piso del patio, nivel de galería
CAMARAS = [((-104.5, -13.5, 1.7), (-78.5, -4.5, 9.8), 20), ((-128, 30, 62), (-42, -8, 6), 34), ((-34, -28, 3.2), (3, -14, 12.5), 24)]
SOL = -110


def largo(W, m, s0, s1, z0, z1, d, d0=0.0):
    """Faja corrida sin espalda."""
    g = W.g; W.rect(m, s0, s1, z0, z1, d)
    W.M.cara(m, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d, z0), g(s0, d, z0)]); W.M.cara(m, [g(s0, d, z1), g(s1, d, z1), g(s1, d0, z1), g(s0, d0, z1)])
    W.M.cara(m, [g(s0, d0, z0), g(s0, d, z0), g(s0, d, z1), g(s0, d0, z1)]); W.M.cara(m, [g(s1, d, z0), g(s1, d0, z0), g(s1, d0, z1), g(s1, d, z1)])


def baranda(W, m, s0, s1, z0, z1, d, paso, d0=0.0, fondo=None):
    """Balaustrada: base, pasamanos y balaustres abombados."""
    h = z1 - z0; largo(W, m, s0, s1, z0, z0 + h * .14, d, d0); largo(W, m, s0, s1, z1 - h * .16, z1, d, d0)
    if fondo: W.rect(fondo, s0, s1, z0 + h * .14, z1 - h * .16, d0 + .02)
    n = max(1, round((s1 - s0) / paso)); w = (s1 - s0) / n
    for k in range(n):
        c = s0 + w * (k + .5); a, b, e = z0 + h * .14, z0 + h * .4, z1 - h * .16
        W.plano(m, [(c - w * .14, a), (c + w * .14, a), (c + w * .33, b), (c + w * .13, e), (c - w * .13, e), (c - w * .33, b)], d - .02)


def frente(M, W, vent, pilas, cerca, ladrillos=(), s0=0.0, s1=None, seg=7, arcos=False, ext=(0, 0)):
    """Un frente de la carrera 17: zócalo de piedra, tres pisos y cornisa con canes. vent = centros; pilas = [(s0, s1)] almohadilladas."""
    s1 = W.L if s1 is None else s1; W.seg = seg if cerca else 2; r = .68; cr = 'madera-verde' if cerca else None; p = .32
    pared(W, 'piedra', s0, s1, -3, Z1, [(c, .6, 1.35, 2.45, .35) for c in vent], p, 'vidrio', .1, None, cruz=cr)
    if arcos: pared(W, 'cal', s0, s1, Z1, Z2, [(c, .95, 4.3, 6.7, 1) for c in vent], p, 'vidrio', cruz=cr)
    else: pared(W, 'cal', s0, s1, Z1, 7.55, [(c, r, 4.75, 6.95, .38) for c in vent], p, 'vidrio', cruz=cr); pared(W, 'cal', s0, s1, 7.55, Z2, [(c, r, 7.75, 8.6, 0) for c in vent], p, 'vidrio', cruz=cr)
    pared(W, 'cal', s0, s1, Z2, Z3, [(c, r, 10.25, 12.15, .4) for c in vent], p, 'vidrio', cruz=cr)
    pared(W, 'cal', s0, s1, Z3, ZT, [(c, r, 14.25, 15.95, 1) for c in vent], p, 'vidrio', cruz=cr)
    largo(W, 'metal-mansarda', s0, s1, Z1 - .02, Z1 + .2, .24); largo(W, 'cal', s0, s1, Z2, Z2 + .32, .3); largo(W, 'cal', s0, s1, Z4, Z4 + .3, .18)
    for a, b, x in ((18.05, 18.35, .55), (18.35, 18.9, .95)): largo(W, 'cal', s0 - x * ext[0], s1 + x * ext[1], a, b, x)
    if not cerca:
        for a, b in ladrillos:
            for z0, z1 in ((4.4, 8.5), (9.9, 12.9), (13.6, 15.7)): W.rect('ladrillo', a, b, z0, z1, .05)
        return
    s = s0 + .2
    while s < s1 - .1: W.bloque('cal', s, s + .26, 17.72, 18.05, .5); s += .74                  # canes
    W.bloque('piedra', s0, s1, .75, .95, .2)
    for c in vent:
        W.bloque('piedra', c - .78, c + .78, 1.17, 1.35, .24)
        if not arcos: largo(W, 'cal', c - .95, c + .95, 4.5, 4.72, .22); largo(W, 'cal', c - .85, c + .85, 7.45, 7.62, .12)
        for z in (9.52, 13.52): baranda(W, 'cal', c - .72, c + .72, z, z + .72, .2, .24, 0, 'cal-junta')
        W.anillo('cal', c, 15.95, r, .34, .2); W.anillo('cal', c, 12.15, r, .2, .14, k=.4)
        for sg in (-1, 1):
            for a, b in ((10.25, 12.15), (14.25, 15.95)): W.rect('cal', *sorted((c + sg * r, c + sg * (r + .2))), a, b, .14)
            largo(W, 'cal', *sorted((c + sg * (r + .02), c + sg * (r + .42))), 15.72, 15.98, .26)
    for a, b in ladrillos:                                        # fajas de ladrillo con dientes de cal
        for z0, z1 in ((4.15, 8.6), (9.75, 13.0), (13.55, 15.7)):
            W.rect('ladrillo', a, b, z0, z1, .05); n = round((z1 - z0) / .4)
            for k in range(0, n, 2):
                h = (z1 - z0) / n
                for x, y in ((a, a + .15), (b - .15, b)): W.rect('cal', x, y, z0 + k * h, z0 + (k + 1) * h, .08)
            for k in range(1, round((z1 - z0) / .27)): W.rect('piedra', a, b, z0 + .27 * k, z0 + .27 * k + .025, .062)
    for a, b in pilas:
        for z0, z1 in ((3.85, Z2), (Z2 + .32, Z3), (Z3, Z4)):
            W.rect('cal', a, b, z0, z1, .1); g = W.g
            for s, k in ((a, 1), (b, -1)): M.cara('cal', [g(s, 0, z0), g(s, .1, z0), g(s, .1, z1), g(s, 0, z1)][::k])
            for k in range(1, int((z1 - z0) / .45)): W.rect('cal-junta', a, b, z0 + .45 * k, z0 + .45 * k + .045, .115)
        c = (a + b) / 2                                          # cartela bajo la cornisa
        W.bloque('cal', c - .42, c + .42, 16.1, 17.7, .3); W.bloque('cal', c - .6, c + .6, 17.0, 17.45, .38); revolucion(M, 'cal', *W.l.p(c, .3), [(0, 16.3), (.3, 16.6), (.34, 17.0), (.2, 17.4), (0, 17.5)], 6)
    largo(W, 'cal', s0, s1, Z3 + .0, Z3 + .14, .16)


def buhardilla(M, W, c, z, d, cerca):
    """Buhardilla de cal con frontón, delante de la mansarda."""
    W.bloque('cal', c - .85, c + .85, z, z + 1.75, d, d - 1.7); V = Muro(M, W.l.p(0, d), W.l.p(W.L, d), 6 if cerca else 3); V.vano('vidrio', c, z + .35, z + 1.0, .42, .03)
    if cerca: V.anillo('cal', c, z + 1.0, .42, .16, .12); V.bloque('cal', c - .5, c + .5, z + .2, z + .35, .12)
    g = W.g; h = .75; q = lambda x: [(c - 1.08, z + 1.7), (c + 1.08, z + 1.7), (c + 1.08, z + 1.95), (c, z + 1.95 + h), (c - 1.08, z + 1.95)]
    P_ = q(0); M.cara('cal', [g(s, d + .16, t) for s, t in P_])
    for a, b in zip(P_, P_[1:] + P_[:1]): M.cara('cal', [g(a[0], d - 1.9, a[1]), g(b[0], d - 1.9, b[1]), g(b[0], d + .16, b[1]), g(a[0], d + .16, a[1])])
    if cerca: V.plano('cal-junta', [(c - .72, z + 2.0), (c + .72, z + 2.0), (c, z + 2.45)], .18); revolucion(M, 'cal', *W.l.p(c, d), [(.12, z + 2.6), (.16, z + 2.85), (0, z + 3.05)], 5)


def mansarda(M, q, z, h, a0=.75, a1=1.75):
    b, t = adentro(q, a0), adentro(q, a1)
    for i in range(len(q)): j = (i + 1) % len(q); M.cara('metal-mansarda', [(*b[i], z), (*b[j], z), (*t[j], z + h), (*t[i], z + h)])
    l = adentro(q, a1 - .18); M.prisma('metal-mansarda', l, z + h - .02, z + h + .22, base=True)


def poste(W, m, s, r, z0, z1, d, d0):
    q = [W.l.p(s - r, d0), W.l.p(s + r, d0), W.l.p(s + r, d), W.l.p(s - r, d)][::-1]
    for a, b in zip(q, q[1:] + q[:1]): W.M.cara(m, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)])


def galeria(M, a, b, z0, H, niv, f, paso, cerca):
    """Corredores de madera: losa con cenefa verde, columnas, baranda y muro del fondo con puertas."""
    W = Muro(M, a, b, 4); F = Muro(M, W.l.p(0, -f), W.l.p(W.L, -f), 4); n = round(W.L / paso); p = W.L / n; zt = z0 + niv * H
    F.rect('cal-crema', 0, W.L, -3, zt, 0)
    for i in range(niv):
        z = z0 + i * H
        for k in range(n):
            c = p * (k + .5); r = .62; t = 2.85 if i == 0 and k % 3 == 0 else 2.75; b0 = .05 if k % 3 == 0 or i else .9
            if cerca: F.rect('madera-verde', c - r - .1, c + r + .1, z + b0, z + t + .1, .05); F.rect('vidrio', c - r, c + r, z + max(b0, 1.0), z + t, .08); F.rect('madera-verde', c - .05, c + .05, z + 1, z + t, .1); F.rect('madera-verde', c - r, c + r, z + 2.1, z + 2.2, .1)
            else: F.rect('vidrio', c - r, c + r, z + b0, z + t, .05)
        W.bloque('madera-verde', 0, W.L, z + H - .5, z + H - (.02 if i == niv - 1 else 0), 0, -f)
        if i: (baranda(W, 'madera-verde', 0, W.L, z, z + .95, -.06, .42, -.16) if cerca else W.bloque('madera-verde', 0, W.L, z, z + .9, -.06, -.16))
        for k in range(n + 1):
            s = min(max(p * k, .15), W.L - .15)
            if i == 0 and cerca: poste(W, 'madera-verde', s, .17, z0, z0 + 1.05, 0, -.34)
            if cerca: poste(W, 'cal-crema', s, .13, z + (1.05 if i == 0 else 0), z + H - .5, -.03, -.3)
            elif i == 0: poste(W, 'cal-crema', s, .13, z0, zt - .5, .02, -.24)
    W.bloque('piedra', 0, W.L, -3, z0, .25, -f)
    return zt


def tejado(M, q, z, h, e=.6, mat='teja'):
    """Dos aguas sobre un cuadrilátero antihorario; la cumbrera une los lados cortos (1-2 y 3-0)."""
    n = adentro(q, -e); m = lambda a, b: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); r, s = m(n[1], n[2]), m(n[3], n[0]); a, b, c, d = n
    M.cara(mat, [(*a, z), (*b, z), (*r, z + h), (*s, z + h)]); M.cara(mat, [(*c, z), (*d, z), (*s, z + h), (*r, z + h)]); M.cara('cal-crema', [(*b, z), (*c, z), (*r, z + h)]); M.cara('cal-crema', [(*d, z), (*a, z), (*s, z + h)])
    M.cara('madera-verde', [(*p, z - .02) for p in n[::-1]])


def hacer(cerca=True):
    M = Malla('tecnico-central'); lin = lambda a, b: Muro(M, a, b, 7 if cerca else 3)
    # ---- ala occidental: volumen y techos
    X = [B, C, (-71.7, -5.52), (-64.24, -11.07), (-72.93, -21.39), (-70.68, -23.06), (-64.08, -28.56), (-28.8, 13.4), (-27.06, 11.89), (-6.61, 36.21), (-18.62, 44.45), (-32.12, 28.39), (-35.02, 30.85), (-43.38, 20.9), (-39.9, 17.95), (-57.88, -3.0), A]
    n = len(X); frentes = {1: None}
    tapa(M, 'teja', X, ZT - .3)
    for i in range(n):
        a, b = X[i], X[(i + 1) % n]; W = lin(a, b)
        if i in (15, 16, 14, 13, 12, 11, 10): continue                                          # frentes de la calle, aparte
        if i == 0: continue
        W.rect('cal-crema', 0, W.L, -3, ZT, 0)
        if W.L > 6 and i in (1, 3, 9): W.ventanas('vidrio', 3, round(W.L / 3), 1.3, 2.3, 5.2, 4.4)
    # frente del pabellón: tres pares, dos buhardillas en cada par de los extremos
    F = lin(A, B); m = F.L / 3; v = [m * (k + .5) + x for k in range(3) for x in (-1.72, 1.72)]
    lad = [(m * (k + .5) + a, m * (k + .5) + b) for k in range(3) for a, b in ((-3.22, -2.74), (-.74, .74), (2.74, 3.22))]
    frente(M, F, v, [(.02, .82), (m - .82, m + .82), (2 * m - .82, 2 * m + .82), (F.L - .82, F.L - .02)], cerca, lad, ext=(1, .9))
    for k in (0, 1, 4, 5): buhardilla(M, F, v[k], ZT, .35, cerca)
    # medianera de ladrillo viejo con remate de cal gris
    S = lin(B, C); S.rect('ladrillo-viejo', 0, S.L, -3, 13.0, 0); S.rect('piedra', 0, S.L, 13.0, ZT, 0); largo(S, 'piedra', 0, S.L, 17.0, 17.3, .16)
    for a, b, x in ((18.05, 18.35, .45), (18.35, 18.88, .85)): largo(S, 'piedra', .02, S.L, a, b, x)
    for a, b in ((.02, 1.1), (S.L - 1.1, S.L - .02)):
        largo(S, 'piedra', a, b, 13.0, 17.0, .1)
        for k in range(1, 9) if cerca else (): S.rect('cal-junta', a, b, 13 + .45 * k, 13.05 + .45 * k, .115)
    if cerca:
        s = .4
        while s < S.L - .3: S.bloque('piedra', s, s + .24, 17.75, 18.05, .4); s += .74
    # paño entrante, cuerpo central y tramo norte
    L = lin((-57.88, -3.0), A); k = round(L.L / 3.6); frente(M, L, [L.L * (i + .5) / k for i in range(k)], [], cerca, seg=5)
    R = lin((-39.9, 17.95), (-57.88, -3.0)); k = 9; frente(M, R, [R.L * (i + .5) / k for i in range(k)], [], cerca, seg=5, arcos=True)
    K = lin((-35.02, 30.85), (-43.38, 20.9)); c = K.L / 2; frente(M, K, [1.9, c - 1.5, c + 1.5, K.L - 1.9], [(.02, .7), (K.L - .7, K.L - .02)], cerca, seg=5, arcos=True, ext=(1, 1))
    for a, b in (((-43.38, 20.9), (-39.9, 17.95)), ((-32.12, 28.39), (-35.02, 30.85))): W = lin(a, b); W.rect('cal', 0, W.L, -3, ZT, 0); largo(W, 'cal', 0, W.L, 18.35, 18.88, .6)
    T = lin((-18.62, 44.45), (-32.12, 28.39)); k = 7; frente(M, T, [T.L * (i + .5) / k for i in range(k)], [], cerca, seg=5, arcos=True)
    W = lin((-6.61, 36.21), (-18.62, 44.45)); W.rect('cal', 0, W.L, -3, ZT, 0)
    mansarda(M, [B, C, D, A], ZT - .02, 2.6); mansarda(M, [(-43.38, 20.9), (-37.5, 15.9), (-29.1, 25.8), (-35.02, 30.85)], ZT, 2.9)
    mansarda(M, [(-72.6, -21.6), (-64.1, -28.5), (-6.7, 36.2), (-18.6, 44.4)], ZT - .1, 1.7, .6, 2.2)
    M.prisma('teja', [(-70.9, -4.6), (-64, -10.4), (-59, -5), (-66, 1.2)], ZT - .4, ZT + .5)
    fr = [(c - 3.4, ZT), (c + 3.4, ZT), (c, ZT + 1.5)]; K.plano('cal', fr, .5); g = K.g; M.cara('cal', [g(c - 3.4, .5, ZT), g(c, .5, ZT + 1.5), g(c, -1.6, ZT + 1.5), g(c - 3.4, -1.6, ZT)]); M.cara('cal', [g(c, .5, ZT + 1.5), g(c + 3.4, .5, ZT), g(c + 3.4, -1.6, ZT), g(c, -1.6, ZT + 1.5)])

    # ---- alas del patio con galerías
    paso = 2.95; galeria(M, (-62.31, -30.04), (-29.4, 9.1), Z0P, HP, 4, 2.3, paso, cerca)
    q = [(-62.31, -30.04), (-29.4, 9.1), (-31.1, 10.6), (-64.08, -28.56)]; M.prisma('teja', q, ZT - .6, ZT - .38, base=True)
    E1, E2, E3, E4 = (-27.06, 11.89), (6.22, -16.87), (15.04, -6.65), (-18.37, 22.22)
    z = galeria(M, E1, E2, Z0P, HP, 4, 2.5, paso, cerca)
    n_ = lambda a, b, d: Muro(M, a, b).l.p(0, d); a, b = Muro(M, E1, E2).l.p(0, -2.55), Muro(M, E1, E2).l.p(Muro(M, E1, E2).L, -2.55)
    M.prisma('cal-crema', [a, b, E3, E4], -3, z - .02); tejado(M, [E1, E2, E3, E4], z, 2.6)
    W = lin(E3, E4); W.ventanas('vidrio', 4, 13, 1.3, 2.2, Z0P + 1, HP, 'cal' if cerca else None)
    G1, G2, G3, G4 = (6.22, -16.87), (-29.25, -57.94), (-23.34, -64.04), (12.81, -22.18)
    z = galeria(M, G1, G2, Z0P, HP, 3, 2.3, paso, cerca); V = Muro(M, G1, G2); M.prisma('cal-crema', [V.l.p(0, -2.35), V.l.p(V.L, -2.35), G3, G4], -3, z - .02); tejado(M, [G1, G2, G3, G4], z, 1.9)
    W = lin(G3, G4); W.ventanas('vidrio', 3, 18, 1.3, 2.2, Z0P + 1, HP)

    # ---- torre octogonal
    ux, uy = .757, -.654; ox, oy = 11.6, -16.6; t = lambda u, v: (ox + ux * u - uy * v, oy + uy * u + ux * v); e = 4.1; ZB, ZO = 20.9, 27.75
    b = [t(-e, -e), t(e, -e), t(e, e), t(-e, e)]; M.prisma('cal-crema', b, -3, ZB); M.prisma('piedra', adentro(b, -.15), ZB, ZB + .2, 'cal-crema', base=True)
    for i in range(4):
        W = lin(b[i], b[(i + 1) % 4])
        for c in (1.6, 4.1, 6.6):
            W.vano('vidrio', c, 18.6, 19.7, .42, .03)
            if cerca: W.anillo('cal', c, 19.7, .42, .14, .08); W.rect('madera-verde', c - .03, c + .03, 18.6, 20.1, .06)
        for z in range(7) if cerca else (): W.rect('cal-junta', 0, W.L, 16.6 + z * .55, 16.63 + z * .55, .02)
        if cerca: baranda(W, 'cal', .45, W.L - .45, ZB + .2, ZB + 1.15, -.05, .3, -.2)
        else: W.bloque('cal', 0, W.L, ZB + .2, ZB + 1.1, -.05, -.2)
        W.bloque('piedra', 0, .5, ZB + .2, ZB + 1.3, .02, -.48); W.bloque('piedra', W.L * .5 - .2, W.L * .5 + .2, ZB + .2, ZB + 1.25, .0, -.28)
    ap = 3.35; ro = ap / math.cos(math.pi / 8); oc = lambda r: [t(r / math.cos(math.pi / 8) * math.cos(math.pi / 8 + k * math.pi / 4), r / math.cos(math.pi / 8) * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    O = oc(ap); M.prisma('cal-crema', O, ZB, ZO)
    for r, z0, z1 in ((ap + .12, ZO - 1.0, ZO - .8), (ap + .22, ZO - .35, ZO - .15), (ap + .5, ZO - .15, ZO + .2)): M.prisma('piedra' if z1 > ZO else 'cal-crema', oc(r), z0, z1, base=True)
    for i in range(8):
        W = lin(O[i], O[(i + 1) % 8]); c = W.L / 2; W.seg = 7 if cerca else 4
        W.vano('vidrio', c, ZB + 1.2, ZB + 3.0, .5, .03); W.plano('vidrio', [(c + .36 * math.cos(k * math.pi / 5), ZB + 4.7 + .36 * math.sin(k * math.pi / 5)) for k in range(10)], .03)
        if cerca:
            W.anillo('piedra', c, ZB + 3.0, .5, .2, .12); W.anillo('piedra', c, ZB + 4.7, .36, .16, .12, 0, 2 * math.pi); W.anillo('cal', c, ZB + 3.0, .95, .1, .07)
            for s in (c - .7, c + .5): W.bloque('piedra', s, s + .2, ZB + 1.2, ZB + 3.0, .12)
            for x in (-.02,): W.rect('madera-verde', c - .03, c + .03, ZB + 1.2, ZB + 3.45, .06); W.rect('madera-verde', c - .5, c + .5, ZB + 2.1, ZB + 2.2, .06)
            for s in (.0, W.L - .28): W.bloque('cal-crema', s, s + .28, ZB, ZO - 1.0, .1)
            for k in range(6): W.bloque('piedra', W.L * (k + .5) / 6 - .09, W.L * (k + .5) / 6 + .09, ZO - .6, ZO - .35, .2)
        W2 = lin(oc(ap + .15)[i], oc(ap + .15)[(i + 1) % 8])
        if cerca: baranda(W2, 'cal', .2, W2.L - .2, ZO + .2, ZO + 1.05, 0, .3, -.15)
        else: W2.bloque('cal', 0, W2.L, ZO + .2, ZO + 1.0, 0, -.15)
        x, y = W2.l.p(0, -.1); M.prisma('piedra', [(x + .2 * math.cos(k * math.pi / 2 + .7), y + .2 * math.sin(k * math.pi / 2 + .7)) for k in range(4)], ZO + .2, ZO + 1.15)
    # muro curvo que baja de la torre al ala del oriente
    a, b = t(e, .6), t(e + 7, .6); W = lin(a, b); c = [(0, 20.7), (1, 20.4), (2.2, 19.2), (3.6, 18.4), (5.2, 18.1), (7, 17.0)]
    for d, k in ((0, 1), (-.35, -1)): M.cara('cal-crema', [W.g(s, d, z) for s, z in ([(0, 12), (7, 12)] + c[::-1])[::k]])
    for p, q in zip(c, c[1:]): M.cara('piedra', [W.g(p[0], .05, p[1]), W.g(q[0], .05, q[1]), W.g(q[0], -.4, q[1]), W.g(p[0], -.4, p[1])])
    return M
