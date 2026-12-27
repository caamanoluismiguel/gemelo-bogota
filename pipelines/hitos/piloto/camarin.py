"""Camarín del Carmen, carrera 5 con calle 9. Planta: Catastro. Frente: ficha del IDPC; costado: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion
from palacio_san_francisco import pared
from casa_moneda import techo, reja

PROCEDENCIA = ('MEDIDO: planta, frente de 14,3 m y costado de 38,4 m, Catastro Bogotá (590200). '
               'DEDUCIDO: vanos, portada, hornacina, espadaña y alturas (alero 9,9 m, espadaña 14,6 m) por proporción con el frente en la fotografía rectificada de la ficha 003106032001 del IDPC (2016-2017); balcón curvo, puerta, ventanas y bajantes de la calle 9 por perspectiva en la foto 05 de Commons. '
               'SUPUESTO: últimas dos ventanas de la calle 9, cubierta, muros sur y oriente, y la profundidad de la espadaña.')
HUELLAS = [590200]
FOTOS = []                                   # los insumos llegaron sin título de Commons (fotos.json dice «ver fotos»)
ORIGEN = (-74.0745, 4.59522)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.6, 'altura_tipo': 'deducida'}
COLORES = {'mamposteria': ((186, 160, 124), .95, 0), 'ladrillo': ((156, 90, 64), .95, 0), 'sillar': ((208, 192, 158), .9, 0), 'sillar-ocre': ((206, 172, 116), .9, 0), 'sillar-gris': ((150, 140, 122), .95, 0),
           'teja': ((168, 100, 74), .95, 0), 'madera-verde': ((20, 58, 42), .5, 0), 'vidrio': ((58, 62, 64), .25, 0), 'hierro': ((26, 34, 32), .5, .4)}
m = Marco(-8.8, 12.4, -32.6)
c3 = lambda u, v, z: (*m(u, v), z)
A, B, Z = 14.3, 38.4, 9.75
CAMARAS = [(c3(-13, 10.5, 1.7), c3(1.4, -2.6, 6.2), 27), (c3(-28, 32, 30), c3(12, -6, 4), 32), (c3(-13.5, -4.2, 1.7), c3(0, -7.2, 4.7), 27)]
SOL = 170


def hacer(cerca=True):
    M = Malla('camarin'); S = 10 if cerca else 4
    F = Muro(M, m(0, 0), m(0, -A), S); N = Muro(M, m(B, 0), m(0, 0), S if cerca else 2); b, r = F.bloque, F.rect; J = 'ladrillo' if cerca else None
    # Frente: puerta, dos ventanas con marco de ladrillo
    C = 7.72; VF = [(4.96, .78, 5.1, 7.72, .36), (10.4, .78, 5.1, 7.72, .36)]
    pared(F, 'mamposteria', 0, A, -3, 3.2, [(C, 1.4, 0, 3.1, 0)], .55, 'madera-verde', 0, J, .55); pared(F, 'mamposteria', 0, A, 3.2, 9.05, VF, .6, 'vidrio', 0, J, .55)
    for s, w, z, zi, k in VF:
        for x in (-1, 1):
            for j in range(7 if cerca else 1): q = .5 if j % 2 else .34; h = 3.0 / (7 if cerca else 1); b('ladrillo', *sorted((s + x * w, s + x * (w + q))), 5.0 + j * h, 5.0 + (j + 1) * h, .05)
        F.plano('ladrillo', [(s + w * math.cos(t), zi + w * k * math.sin(t) + .0) for t in [math.pi * i / S for i in range(S, -1, -1)]][::-1] + [(s + (w + .1) * math.cos(t), zi + .34 + w * k * math.sin(t)) for t in [math.pi * i / S for i in range(S, -1, -1)]], .06)
        b('sillar-gris', s - w - .1, s + w + .1, z - .12, z, .1)
        if cerca:
            for i in range(7): barra(M, 'hierro', F.g(s - .66 + i * .22, -.22, z), F.g(s - .66 + i * .22, -.22, zi + .2), .013, 3)
            for i in range(6): barra(M, 'hierro', F.g(s - w, -.22, z + .3 + i * .5), F.g(s + w, -.22, z + .3 + i * .5), .013, 3)
    # Portada: jambas como columnas, dintel, urnas y hornacina
    for x in (-1, 1):
        a, d = sorted((C + x * 1.4, C + x * 1.72)); b('ladrillo', a, d, -1, 3.5, .06); s = C + x * 1.86; u, v = F.l.p(s, .2)
        b('sillar', s - .27, s + .27, -1, .28, .48); b('sillar', s - .22, s + .22, .28, .5, .42); revolucion(M, 'sillar', u, v, [(.2, .5), (.17, .62), (.15, 3.1), (.2, 3.2)], 10 if cerca else 5); b('sillar', s - .25, s + .25, 3.2, 3.42, .45)
        for w, z0, z1 in ((.2, 3.98, 4.12), (.13, 4.12, 4.3), (.24, 4.3, 4.42), (.17, 4.42, 4.62)): b('sillar-gris', s - w, s + w, z0, z1, .2 + w, .2 - w)
        q = C + x * .5; b('sillar', q - .12, q + .12, 4.85, 5.0, .26); b('sillar', q - .09, q + .09, 5.0, 5.85, .2); b('sillar', q - .13, q + .13, 5.85, 5.97, .27)
    b('ladrillo', C - 1.4, C + 1.4, 3.1, 3.46, .05); b('sillar', C - 2.16, C + 2.16, 3.42, 3.7, .4); b('sillar', C - 2.26, C + 2.26, 3.7, 3.84, .52); b('sillar-gris', C - 2.34, C + 2.34, 3.84, 3.98, .6); b('madera-verde', C - 1.4, C + 1.4, 0, .02, -.3, -.5)
    if cerca:
        for i in range(12): r('hierro', C - 1.38 + i * .25, C - 1.365 + i * .25, .04, 3.08, -.54)
    F.vano('sillar-gris', C, 4.9, 5.55, .34, .03); F.vano('ladrillo', C, 5.0, 5.55, .24, .05); b('sillar', C - .72, C + .72, 4.7, 4.85, .3); b('sillar-gris', C - .3, C + .3, 4.4, 4.7, .2)
    b('sillar', C - .72, C + .72, 5.97, 6.12, .3); b('sillar-gris', C - .84, C + .84, 6.12, 6.22, .4); F.fronton('sillar', 'sillar-gris', C, 6.22, .84, .5, .38, .1)
    # Cadena de sillares de la esquina y ladrillo al otro extremo
    n = 22 if cerca else 4; h = 12.0 / n
    for i in range(n):
        z = -3 + i * h; l = 1.75 if i % 2 else 1.3; k = 'sillar-ocre' if i in (8, 11, 17) else 'sillar'
        r(k, 0, l, z, z + h - .025, .05); N.rect('sillar' if i == 11 else k, B - (3.0 - l), B, z, z + h - .025, .05); q = 1.45 if i % 2 else 1.1; r('ladrillo', A - q, A, z, z + h, .04)
    # Calle 9: pares de vanos, puerta, balcón curvo y bajantes. w = metros desde la esquina
    VN = [(B - w, x, 4.3, 7.2, .55) for w, x in ((14.1, .72), (18.2, .95), (22.9, .95), (27.3, .95), (32.2, .95))]
    pared(N, 'mamposteria', 0, B, -3, 3.6, [(B - 14.5, .62, .5, 3.1, 0)], .5, 'madera-verde', 0, J, .55); pared(N, 'mamposteria', 0, B, 3.6, 9.05, VN, .6, 'vidrio', 0, J, .55)
    for s, w, z, zi, k in VN:
        N.plano('ladrillo', [(s + w * math.cos(math.pi * i / S), zi + k * w * math.sin(math.pi * i / S)) for i in range(S + 1)][::-1][::-1] + [(s + (w + .28) * math.cos(math.pi * i / S), zi + (k * w + .28) * math.sin(math.pi * i / S)) for i in range(S, -1, -1)][::1], .05) if False else N.anillo('ladrillo', s, zi, w, .28, .05, k=k)
        N.bloque('sillar-gris', s - w - .15, s + w + .15, z - .12, z, .1)
        if cerca:
            for i in range(6): x = s - w + (i + .5) * w / 3; barra(M, 'hierro', N.g(x, -.35, z), N.g(x, -.35, zi + .2), .014, 3)
            for i in range(5): barra(M, 'hierro', N.g(s - w, -.35, z + .3 + i * .6), N.g(s + w, -.35, z + .3 + i * .6), .014, 3)
    N.bloque('sillar', B - 15.2, B - 13.8, 3.35, 3.6, .08); N.bloque('ladrillo', B - 15.25, B - 13.75, 3.1, 3.33, .06)
    for w in (2.8, 11.6, 21.2, 30.4)[:4 if cerca else 1]: barra(M, 'madera-verde', N.g(B - w, .12, 2.4), N.g(B - w, .12, 9.1), .055, 5 if cerca else 3); barra(M, 'sillar-gris', N.g(B - w, .14, -1), N.g(B - w, .14, 2.4), .09, 5 if cerca else 3)
    x, y = N.l.p(B - 6.1, 0); n = 18 if cerca else 5; t0 = math.radians(-32.6)
    med = lambda k, p, q=n: revolucion(M, k, x, y, p, q, 0, t0, t0 + math.pi)
    med('madera-verde', [(.95, 3.5), (1.15, 3.75), (1.2, 3.75), (1.4, 3.95), (1.45, 3.95), (1.72, 4.15), (1.75, 4.3), (1.6, 4.32), (1.6, 7.3), (1.74, 7.35), (1.74, 7.5)])
    med('teja', [(2.15, 7.28), (2.15, 7.36), (1.2, 7.95), (0, 8.55)]); med('madera-verde', [(1.6, 7.42), (2.15, 7.28)])
    if cerca:
        for i in range(29): t = t0 + math.pi * (i + .5) / 29; barra(M, 'madera-verde', (x + 1.61 * math.cos(t), y + 1.61 * math.sin(t), 4.32), (x + 1.61 * math.cos(t), y + 1.61 * math.sin(t), 7.3), .02, 3)
        for z, R in ((5.45, 1.64), (4.75, 1.64)): med('madera-verde', [(1.6, z - .04), (R + .02, z - .03), (R + .02, z + .03), (1.6, z + .04)])
        for i in range(25):
            t = t0 + math.pi * (i + .5) / 25; e = lambda R, z: (x + R * math.cos(t), y + R * math.sin(t), z); barra(M, 'teja', e(2.2, 7.32), e(.75, 8.24), .07, 4)
        for i in range(9): t = t0 + math.pi * (i + .5) / 9; barra(M, 'madera-verde', (x + .5 * math.cos(t), y + .5 * math.sin(t), 3.45), (x + 1.55 * math.cos(t), y + 1.55 * math.sin(t), 4.05), .07)
    for a, b_ in ((.62, 1.05), (1.45, 1.75)):                 # vidrieras del balcón
        p = [(x + 1.63 * math.cos(t0 + t), y + 1.63 * math.sin(t0 + t)) for t in (a, (a + b_) / 2, b_)]
        for q, k in zip(p, p[1:]): M.cara('vidrio', [(*q, 5.5), (*k, 5.5), (*k, 7.0), (*q, 7.0)])
    # Cornisa de hiladas, canal verde y cubierta
    for W, L, s0 in ((F, A, 0), (N, B, 0)):
        for i, d in enumerate((.06, .14, .24, .34) if cerca else (.12, .3)):
            h = .7 / (4 if cerca else 2); e = d if W is N else 0; W.bloque('sillar' if i == 2 else 'ladrillo', s0, L + e, 9.05 + i * h, 9.05 + (i + 1) * h, d)
        barra(M, 'madera-verde', W.g(-.5 if W is F else 0, .5, Z + .03), W.g(L + (.5 if W is N else 0), .5, Z + .03), .11, 6)
    T = Muro(M, m(0, -A), m(B, -A), S); T.rect('mamposteria', 0, B, -3, Z, 0); T = Muro(M, m(B, -A), m(B, 0), S); T.rect('mamposteria', 0, A, -3, Z, 0)
    techo(M, m, 0, B, -A, 0, Z, .4, .45, 1, 0, bajo='madera-verde', hastial='mamposteria')
    espadana(M, F, S if cerca else 3, cerca)
    return M


def espadana(M, F, S, cerca):
    """Campanario de muro calado, sobre la esquina: dos vanos abajo y uno en el remate."""
    e, w = -.2, 1.0; c, z0 = 2.5, 9.7; G = Muro(M, F.l.p(4.6, e - w), F.l.p(.4, e - w), S); H = Muro(M, F.l.p(.4, e), F.l.p(4.6, e), S)
    perfil = [(-1.75, 12.75), (-1.35, 12.95), (-1.1, 13.35), (-1.12, 13.6), (-.85, 13.62), (-.72, 14.05)] + [(-.5 * math.cos(math.pi * i / S), 14.12 + .48 * math.sin(math.pi * i / S)) for i in range(S + 1)] + [(.72, 14.05), (.85, 13.62), (1.12, 13.6), (1.1, 13.35), (1.35, 12.95), (1.75, 12.75)]
    for W in (H, G):
        q = W.bloque; V = [(1.2, .42, 10.3, 10.95, 1), (3.0, .42, 10.3, 10.95, 1)]
        pared(W, 'sillar', 0, 4.2, z0, 12.4, V, w / 2, '_'); M.v.pop('_'), M.c.pop('_')      # calado de verdad
        # remate mixtilíneo calado: dos mitades alrededor del óculo
        o = [(.34 * math.cos(math.pi * i / S), 13.25 + .34 * math.sin(math.pi * i / S)) for i in range(S + 1)]; k = len(perfil) // 2
        iz, de = perfil[:k], perfil[k:]
        W.plano('sillar', [(2.1 + x, z) for x, z in (iz + [(0, 14.6)] + [(0, 13.59)] + o[S // 2 + 1:] + [(-.34, 12.9), (-.34, 12.75)])][::-1], 0)
        W.plano('sillar', [(2.1 + x, z) for x, z in ([(.34, 12.75), (.34, 12.9)] + o[:S // 2 + 1] + [(0, 14.6)] + de[(0 if de[0][0] > .001 else 1):])][::-1], 0)
        if cerca: W.anillo('sillar-gris', 2.1, 13.25, .34, .16, .1); [q('sillar-gris', *sorted((2.1 + y * .34, 2.1 + y * .62)), 13.1, 13.25, .16) for y in (-1, 1)]
        for s in (.3, 2.1, 3.9) if cerca else ():
            q('sillar-ocre', s - .17, s + .17, 10.35, 11.75, .16)
            for a, d, t in ((9.95, 10.35, .24), (11.4, 11.5, .26), (11.75, 11.95, .3), (11.95, 12.4, .2)): q('sillar', s - .06 - t / 2 - .05, s + .06 + t / 2 + .05, a, d, t)
        for s in (1.2, 3.0) if cerca else ():
            W.anillo('sillar', s, 10.95, .42, .16, .09); [q('sillar-gris', *sorted((s + y * .42, s + y * .66)), 10.82, 10.95, .13) for y in (-1, 1) if cerca]
    for s0, s1, za, zb, d in ((-.1, 4.3, 9.7, 9.95, .3), (-.12, 4.32, 12.4, 12.55, .3), (-.25, 4.45, 12.55, 12.75, .45)): H.bloque('sillar-gris', s0 - .12, s1 + .12, za, zb, d, -w - d)
    for s, t in ((0, 1), (4.2, 0)): p = [H.g(s, 0, z0), H.g(s, -w, z0), H.g(s, -w, 12.4), H.g(s, 0, 12.4)]; M.cara('sillar', p[::-1] if t else p)
    for (x0, a), (x1, d) in zip(perfil, perfil[1:]): M.cara('sillar-gris', [H.g(2.1 + x0, 0, a), H.g(2.1 + x1, 0, d), H.g(2.1 + x1, -w, d), H.g(2.1 + x0, -w, a)])
    for s, z in ((.05, 12.75), (4.15, 12.75), (1.3, 14.08), (2.9, 14.08))[:4 if cerca else 2]: u, v = H.l.p(s, -.2 if z > 13 else .05); revolucion(M, 'sillar-gris', u, v, [(.1, z), (.05, z + .1), (.15, z + .22), (.15, z + .32), (0, z + .44)], 8 if cerca else 4)
