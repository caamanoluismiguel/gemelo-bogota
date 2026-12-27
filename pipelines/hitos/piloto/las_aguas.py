"""Iglesia y convento de Nuestra Señora de las Aguas. Planta: Catastro. Espadaña leída en las fotos de la ficha de inventario del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, dos_aguas, revolucion

PROCEDENCIA = ('MEDIDO: plantas de la iglesia y del convento, Catastro Bogotá (577972, 577983, 577984). '
               'DEDUCIDO: frente de 16,3 m (el ancho del predio en la ficha), espadaña de 14,7 m más la cruz, puertas, nicho y vanos de campanas, por proporción en las fotos de las fichas 003103015001 y 003103015008 del IDPC (sisbic.idpc.gov.co). '
               'SUPUESTO: alto y pendiente de los tejados, cuerpo bajo detrás de la puerta norte, ventanas del convento y su número; la imagen del nicho es un bulto sin detalle.')
HUELLAS = [577972, 577983, 577984]
FOTOS = ['Fichas de inventario IDPC 003103015001 y 003103015008 (referencia, no Commons)']
ORIGEN = (-74.06694, 4.6021)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.7, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((238, 236, 230), .95, 0), 'cal-moldura': ((222, 219, 211), .95, 0), 'cal-sombra': ((176, 174, 168), .95, 0), 'teja': ((146, 84, 60), .95, 0), 'madera': ((124, 82, 50), .7, 0), 'madera-roja': ((176, 74, 48), .7, 0),
           'bronce': ((66, 62, 50), .5, .5), 'piedra': ((160, 146, 122), .95, 0), 'hierro': ((60, 56, 52), .6, .4)}
m = Marco(5.73, 8.89, -9.15)               # u hacia el fondo de la nave, v hacia el norte, desde la esquina sur del frente
S0, L = (5.73, 8.89), 16.3
N0 = (S0[0] + .176 * L, S0[1] + .9844 * L)
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-27, -5, 1.7), cam(0, 5.5, 6.2), 34), (cam(-46, -42, 40), cam(18, -14, 2), 40), (cam(-15, 15, 1.7), cam(0, 6, 7), 38)]
SOL = 235


def horadado(W, mat, cont, H, d, hondo, detras=None):
    """Muro con vanos de verdad: cont y cada vano son contornos (s, z) antihorarios. H = [(contorno, material del fondo o None)]."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    anillos = [cont] + [h for h, _ in H]; P = [q for a in anillos for q in a]
    T = tessellate_polygon([[Vector((*q, 0)) for q in a] for a in anillos])
    for t in T:
        a, b, c = (P[i] for i in t); k = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(k) < 1e-6: continue
        t = [a, b, c] if k > 0 else [a, c, b]
        W.plano(mat, t, d)
        if detras is not None: W.M.cara(mat, [W.g(s, detras, z) for s, z in t[::-1]])
    for h, f in H:
        e = detras if f is None else d - hondo
        for a, b in zip(h, h[1:] + h[:1]): W.M.cara(mat, [W.g(a[0], e, a[1]), W.g(a[0], d, a[1]), W.g(b[0], d, b[1]), W.g(b[0], e, b[1])])
        if f: W.plano(f, h, e)


def arco(c, z0, zi, r, n):
    return [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


def canto(W, mat, pts, d0, d1):
    """Espesor de un remate a lo largo de una línea (s, z) de derecha a izquierda."""
    for a, b in zip(pts, pts[1:]): W.M.cara(mat, [W.g(a[0], d1, a[1]), W.g(a[0], d0, a[1]), W.g(b[0], d0, b[1]), W.g(b[0], d1, b[1])])


def hacer(cerca=True):
    M = Malla('las-aguas'); W = Muro(M, N0, S0, 10 if cerca else 5); n = 8 if cerca else 3; T = -1.0
    # Cuerpo bajo con las dos puertas
    cont = [(0, -3), (L, -3), (L, 6.0), (0, 6.0)]
    p1, p2 = arco(2.73, 0, 3.1, 1.2, n), arco(9.73, .3, 3.3, 1.25, n)
    horadado(W, 'cal', cont, [(p1, 'madera-roja'), (p2, 'cal')], 0, .45)
    W.bloque('madera', 8.5, 10.96, .3, 3.5, -.32, -.45)
    for c, r in ((2.73, 1.2), (9.73, 1.25)) if cerca else (): W.anillo('cal-moldura', c, 3.1 if c < 5 else 3.3, r, .2, .07); [W.bloque('cal-moldura', *q, 0, 3.1 if c < 5 else 3.3, .07) for q in ((c - r - .2, c - r), (c + r, c + r + .2))]
    if cerca:
        for i in range(1, 6): s = 8.5 + 2.46 * i / 6; W.rect('hierro', s - .015, s + .015, .35, 3.45, -.3); s = 1.53 + 2.4 * i / 6; W.rect('madera', s - .015, s + .015, .05, 3.6, -.42)
        W.bloque('madera-roja', 1.55, 3.91, 3.1, 3.25, -.36, -.45); W.rect('madera', 2.95, 2.99, .05, 1.95, -.41); W.rect('madera', 2.95, 3.9, 1.95, 1.99, -.41)
        W.rect('hierro', 11.35, 11.6, 1.5, 1.95, .04)
    W.bloque('piedra', 7.9, 11.6, -3, .15, .75); W.bloque('piedra', 8.2, 11.3, .15, .3, .4)
    W.bloque('cal-sombra', 15.35, 16.0, 1.5, 2.4, .05); W.rect('madera', 15.42, 15.93, 1.57, 2.33, .08)
    W.cornisa('cal-moldura', 5.95, .3, .28, 0, L, 3 if cerca else 1)
    # Espadaña: contorno con hombros curvos, nicho y vanos de campanas abiertos al cielo
    k = 5 if cerca else 2
    hd = [(16.2 - 1.05 * math.sin(math.pi / 2 * i / k), 8.35 + 1.15 * (1 - math.cos(math.pi / 2 * i / k))) for i in range(k + 1)]
    hi = [(2.95 + .9 * math.sin(math.pi / 2 * i / k), 8.15 + 1.1 * (1 - math.cos(math.pi / 2 * i / k))) for i in range(k + 1)]
    cont = [(.25, 6.25), (16.2, 6.25)] + hd + [(15.15, 11.15), (3.85, 11.15)] + hi[::-1] + [(.25, 7.05)]
    camp = [(c, 8.75, 9.85, .32) for c in (4.97, 6.36, 12.62, 14.0)]
    nicho = arco(9.47, 6.5, 8.45, .76, n)
    horadado(W, 'cal', cont, [(arco(*c, n), None) for c in camp] + [(nicho, 'cal-sombra')], 0, .6, T)
    canto(W, 'cal', cont[1:] + [cont[0]], T, 0)
    # Moldura de base que corre por los hombros
    for a, b in ((3.2, 8.7), (10.24, 16.2)): W.bloque('cal-moldura', a, b, 8.15, 8.33, .13)
    for s0, s1 in ((3.95, 4.4), (5.42, 5.92), (7.45, 8.0), (10.9, 11.45), (13.06, 13.55), (14.62, 15.05)):
        W.bloque('cal', s0, s1, 8.33, 10.6, .1); W.bloque('cal', s0, s1, 6.25, 8.15, .08)
    W.bloque('cal-moldura', 3.9, 15.1, 10.6, 10.72, .14)
    W.anillo('cal-moldura', 9.47, 8.45, .76, .14, .08)
    W.bloque('cal-moldura', 3.6, 15.4, 11.13, 11.3, .3, T - .2); W.bloque('cal-moldura', 3.45, 15.55, 11.3, 11.43, .42, T - .3)
    if cerca:                                          # monograma del centro, apenas insinuado
        W.anillo('cal-moldura', 9.47, 9.98, .2, .07, .06, 0, 2 * math.pi)
    # Tres remates: dos frontones curvos y el cuerpo central con frontis
    for c in (5.63, 13.2):
        z = 11.43; g = [(c - 1.3, z), (c + 1.3, z)] + [(c + 1.3 * math.cos(math.pi * i / (2 * k)), z + 1.18 * math.sin(math.pi * i / (2 * k))) for i in range(1, 2 * k)]
        horadado(W, 'cal', g, [(arco(c, z + .06, z + .2, .4, n), None)], 0, .3, T); canto(W, 'cal', g[1:] + [g[0]], T, 0)
        W.anillo('cal-moldura', c, z, 1.3, .14, .15, k=.92)
        for s in (c - 1.62, c + 1.62): W.bloque('cal', s - .17, s + .17, z, z + .7, -.2, -.6); W.bloque('cal-moldura', s - .26, s + .26, z + .7, z + .8, -.1, -.7); revolucion(M, 'cal', *W.l.p(s, -.4), [(.2, z + .8), (.05, z + 1.25), (0, z + 1.3)], 4, .6)
        W.bloque('cal-moldura', c - .25, c + .25, z + 1.25, z + 1.42, 0, -.5); revolucion(M, 'cal', *W.l.p(c, -.25), [(.18, z + 1.42), (.05, z + 1.85), (0, z + 1.9)], 4, .6)
    z = 11.43; g = [(7.82, z), (10.85, z), (10.85, 13.5), (7.82, 13.5)]
    horadado(W, 'cal', g, [(arco(9.33, z + .06, 12.25, .48, n), None)], 0, .4, T); canto(W, 'cal', g[1:] + [g[0]], T, 0)
    W.anillo('cal-moldura', 9.33, 12.25, .66, .12, .07)
    for s in (7.82, 10.45): W.bloque('cal', s, s + .4, z, 13.4, .08)
    W.bloque('cal-moldura', 7.62, 11.05, 13.4, 13.68, .28, T - .15)
    f = [(7.72, 13.68), (10.95, 13.68), (9.33, 14.7)]; W.plano('cal', f, 0); M.cara('cal', [W.g(s, T, q) for s, q in f[::-1]]); canto(W, 'cal', f[1:] + f[:1], T, .16)
    W.fronton('cal', 'cal-moldura', 9.33, 13.7, 1.5, .82, .16, .16)
    for a, b in (((9.33, 14.65), (9.33, 15.65)), ((9.05, 15.3), (9.61, 15.3))): barra(M, 'hierro', W.g(a[0], -.4, a[1]), W.g(b[0], -.4, b[1]), .035)
    # Campanas e imagen
    for c, zc, r in [(4.97, 9.55, .19), (6.36, 9.55, .19), (12.62, 9.55, .19), (14.0, 9.55, .19), (9.33, 11.75, .32)]:
        revolucion(M, 'bronce', *W.l.p(c, T / 2), [(r, zc), (r * .7, zc + r * .5), (r * .55, zc + r * 1.5), (0, zc + r * 1.9)], 8 if cerca else 4)
        if cerca: barra(M, 'madera', W.g(c - .5, T / 2, zc + r * 2), W.g(c + .5, T / 2, zc + r * 2), .05)
    x, y = W.l.p(9.47, -.3); revolucion(M, 'cal', x, y, [(.3, 6.5), (.3, 6.95), (.27, 6.98), (.3, 7.0), (.24, 7.9), (.28, 8.25), (.1, 8.45), (.15, 8.62), (.1, 8.8), (0, 8.84)] if cerca else [(.3, 6.5), (.26, 8.3), (0, 8.8)], 8 if cerca else 5)

    # Nave, cuerpo norte y convento
    def cuerpo(P, z, mat='cal'):
        for a, b in zip(P, P[1:] + P[:1]):
            if math.dist(a, b) > .3: Muro(M, a, b).rect(mat, 0, math.dist(a, b), -3, z, 0)
    g = lambda u, v: m(u, v)
    cuerpo([g(.95, 0), g(44.5, 0), g(45.5, 12.5), g(32.2, 13.5), g(32, 11.05), g(.95, 11.2)], 6.0)
    dos_aguas(M, 'teja', m, .95, 32, -.5, 11.7, 5.9, 2.6, 'cal'); dos_aguas(M, 'teja', m, 32, 45.9, -.5, 13.6, 5.9, 3.0, 'cal')
    cuerpo([g(.95, 11.2), g(13, 11.1), g(13, 14.6), g(1.4, 16.0)], 4.6)
    M.cara('teja', [(*g(.95, 11.2), 5.85), (*g(13.2, 11.1), 5.85), (*g(13.2, 14.9), 4.55), (*g(1.4, 16.2), 4.55)])
    M.cara('cal', [(*g(13, 11.1), 4.6), (*g(13, 14.6), 4.6), (*g(13, 11.1), 5.8)])
    C = [(0, -.05), (-.1, -8.4), (-.4, -26.4), (18.6, -27.1), (18.5, -29.4), (24.3, -29.8), (22.9, -45.2), (26.3, -45.5), (25.3, -55.6), (64.1, -55.2), (67.1, -23.7), (62.8, -21.6), (43.2, -21.5), (44.5, -.05)]
    ZE = 5.7
    cuerpo([g(*q) for q in C], ZE)
    for P in ([(7.7, -17.4), (8.6, -1.8), (24.2, -1.8), (23.3, -17.4)], [(33, -17.4), (33.7, -5.8), (38.9, -5.8), (38.2, -17.4)], [(30.6, -47.8), (32, -28.3), (58.1, -28.5), (56.7, -47.8)]): cuerpo([g(*q) for q in P], ZE)
    for u0, u1, v0, v1, eje, e in ((-.65, 8.7, -26.9, -.05, 'v', 0), (4, 44.8, -27.6, -17.0, 'u', 0), (23.9, 33.9, -20.5, -.05, 'v', 2.4), (38.1, 44.9, -22, -.05, 'v', 0),
                                (23.4, 31.8, -55.9, -25, 'v', 0), (27.6, 66.6, -28.9, -21.2, 'u', 0), (56.4, 66.2, -55.7, -25, 'v', 0), (27.6, 64.5, -55.9, -47.3, 'u', 0)):
        w = (u1 - u0) if eje == 'v' else (v1 - v0)
        if e: cuerpo([g(u0 + .5, v0 + .5), g(u1 - .5, v0 + .5), g(u1 - .5, v1), g(u0 + .5, v1)], ZE + e)
        dos_aguas(M, 'teja', m, u0, u1, v0, v1, ZE - .1 + e, w * .24, 'cal', eje)
        A = [g(u0, v0), g(u1, v0), g(u1, v1), g(u0, v1)]; M.cara('madera', [(*q, ZE - .12 + e) for q in A[::-1]])
    M.cara('teja', [(*g(18, -30), 5.5), (*g(24.4, -30.3), 5.5), (*g(24.4, -26.5), 6.3), (*g(18, -26.5), 6.3)])   # quiebre entre los dos claustros
    M.cara('cal', [(*g(18.55, -29.4), 5.6), (*g(18.6, -27), 6.2), (*g(18.6, -27), 5.6)][::-1])
    F = Muro(M, S0, g(-.4, -26.4))
    for s in (3.2, 8.2, 13.2, 18.2, 23.2):             # frente del convento a la plazoleta
        for z, h in ((.75, 1.5), (3.35, 1.75)):
            F.bloque('cal-moldura', s - .7, s + .7, z - .12, z + h + .12, .09); F.rect('madera', s - .55, s + .55, z, z + h, .12)
            if cerca: [F.bloque('madera-roja', s + t - .03, s + t + .03, z, z + h, .2, .1) for t in (-.4, -.13, .13, .4)]
    return M
