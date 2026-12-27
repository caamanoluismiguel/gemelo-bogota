"""Palacio de San Francisco (Gobernación de Cundinamarca). Planta: Catastro. Fachada sur: contada en fotos de Commons.
Las alturas salen de comparar la fachada con el ancho de 6,8 m que Catastro da al cuerpo con frontón."""
import json, math, os
from piezas import Malla, Muro, Lado, area, revolucion, barra

PROCEDENCIA = ('MEDIDO: planta, resaltos de la fachada y patios, Catastro Bogotá (606598, 607487, 607488, 607497). '
               'DEDUCIDO: alturas y tamaño de vanos y columnas, por proporción con el cuerpo de 6,8 m de ancho, en "Edificio de la Gobernación de Cundinamarca 1" y "2" (Commons); costado oriental y volumen alto de atrás, en "Iglesia de San Francisco. Bogotá" (Commons). '
               'SUPUESTO: cubiertas, patios, costado occidental y piso alto junto a la iglesia más allá de lo que se ve; las figuras del frontón son esquemáticas.')
HUELLAS = [606598, 607487, 607488, 607497]
FOTOS = ['Edificio de la Gobernación de Cundinamarca 1.jpg', 'Edificio de la Gobernación de Cundinamarca 2.jpg', 'Iglesia de San Francisco. Bogotá.jpg', 'Iglesia de San Francisco, Bogotá.JPG']
ORIGEN = (-74.07363, 4.60215)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 19.1, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((212, 186, 140), .85, 0), 'junta': ((146, 122, 86), .95, 0), 'zocalo': ((180, 162, 130), .9, 0), 'gris': ((156, 148, 132), .95, 0),
           'vidrio': ((46, 52, 58), .25, 0), 'marco': ((228, 226, 218), .6, 0), 'hierro': ((38, 38, 40), .5, .5), 'cubierta': ((134, 112, 98), .95, 0), 'patio': ((196, 182, 154), .9, 0)}
P = {p['id']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'palacio-san-francisco-huella.json')))['piezas']}
# Fachada de occidente a oriente: costado, cuerpo, ala de 5 ventanas, frontón, 3 arcos, frontón, ala de 5, cuerpo, costado
F = [(-40.46, .39), (-42.49, -3.45), (-37.72, -6.35), (-37.24, -5.44), (-22.78, -14.46), (-23.84, -16.18), (-18.17, -19.77), (-17.87, -19.26),
     (-3.75, -28.38), (-4.09, -28.89), (1.68, -32.47), (2.87, -30.5), (17.45, -39.62), (16.93, -40.47), (23.71, -44.74), (26.32, -39.89)]
TIPO = ['costado', 'cuerpo', '', 'ala', '', 'fronton', '', 'arcos', '', 'fronton', '', 'ala', '', 'cuerpo', 'costado']
E = Lado(F[1], F[14])
cam = lambda s, d, z: (*E.p(s, d), z)
CAMARAS = [(cam(21, 24, 1.7), cam(37, 0, 9.3), 22), (cam(20, 62, 48), cam(40, -14, 4), 30), (cam(47.5, 15, 3), cam(47.5, 0, 11), 22)]
SOL = 0


def pared(W, mat, s0, s1, z0, z1, vanos=(), prof=.35, fondo='vidrio', d=0.0, junta=None, paso=.6, cruz=None, sillar=0):
    """Muro con huecos de verdad. vanos = [(centro, medio ancho, base, arranque del arco, peralte)]; peralte 0 es dintel recto."""
    x, n, pilas = s0, W.seg, []
    for c, r, zb, zi, k in sorted(vanos):
        pilas.append((x, c - r)); W.rect(mat, x, c - r, z0, z1, d)
        if zb > z0: W.rect(mat, c - r, c + r, z0, zb, d)
        arco = [(c + r * math.cos(math.pi * i / n), zi + k * r * math.sin(math.pi * i / n)) for i in range(n + 1)] if k else [(c + r, zi), (c - r, zi)]
        W.plano(mat, arco[::-1] + [(c + r, z1), (c - r, z1)], d)
        borde = [(c - r, zb), (c + r, zb)] + arco[(1 if abs(zi - zb) < .01 else 0):]
        W.plano(fondo, borde, d - prof)
        for a, b in zip(borde, borde[1:] + borde[:1]):
            if math.dist(a, b) > .001: W.M.cara(mat, [W.g(a[0], d, a[1]), W.g(b[0], d, b[1]), W.g(b[0], d - prof, b[1]), W.g(a[0], d - prof, a[1])])
        if cruz:                        # parteluz y travesaños
            W.rect(cruz, c - .06, c + .06, zb, zi + k * r - .02, d - prof + .05)
            for t in (.02, .36, .7): W.rect(cruz, c - r, c + r, zb + (zi - zb) * t, zb + (zi - zb) * t + .09, d - prof + .08)
        x = c + r
    pilas.append((x, s1)); W.rect(mat, x, s1, z0, z1, d)
    if junta:
        z = z0 + paso
        while z < z1 - .1:
            for a, b in pilas: W.rect(junta, a, b, z, z + .06, d + .03)
            s = s0 + sillar * (.35 + .5 * (round((z - z0) / paso) % 2))
            while sillar and s < s1:            # juntas verticales trabadas
                if any(a + .1 < s < b - .1 for a, b in pilas): W.rect(junta, s, s + .05, z + .06, min(z + paso, z1), d + .03)
                s += sillar
            z += paso


def corrida(linea, ds):
    """Corre cada tramo de una línea quebrada ds[i] metros hacia afuera."""
    L = [Lado(a, b) for a, b in zip(linea, linea[1:])]
    r = [L[0].p(0, ds[0])]
    for i in range(1, len(L)):
        a, b, p, q = L[i - 1], L[i], L[i - 1].p(0, ds[i - 1]), L[i].p(0, ds[i])
        t = ((q[0] - p[0]) * b.u[1] - (q[1] - p[1]) * b.u[0]) / (a.u[0] * b.u[1] - a.u[1] * b.u[0])
        r.append((p[0] + a.u[0] * t, p[1] + a.u[1] * t))
    return r + [L[-1].p(L[-1].L, ds[-1])]


def moldura(M, mat, linea, perfil):
    """Pasa un perfil [(vuelo, z)...] de abajo hacia arriba por una línea quebrada, con ingletes en las esquinas."""
    n = len(linea) - 1
    C = [corrida(linea, [d] * n) for d, z in perfil]
    for (c0, (_, z0)), (c1, (_, z1)) in zip(zip(C, perfil), zip(C[1:], perfil[1:])):
        for i in range(n): M.cara(mat, [(*c0[i], z0), (*c0[i + 1], z0), (*c1[i + 1], z1), (*c1[i], z1)])
    for k in (0, n):
        t = [(*c[k], z) for c, (_, z) in zip(C, perfil)]; M.cara(mat, t if k else t[::-1])


def con_huecos(planta, huecos):
    """Une patios al borde con un corte para poder taparla como una sola cara."""
    p = list(map(tuple, planta if area(planta) > 0 else planta[::-1]))
    for h in huecos:
        h = list(map(tuple, h if area(h) < 0 else h[::-1]))
        i, j = min(((i, j) for i in range(len(p)) for j in range(len(h))), key=lambda t: math.dist(p[t[0]], h[t[1]]))
        p = p[:i + 1] + h[j:] + h[:j + 1] + p[i:]
    return p


def hacer(cerca=True):
    M = Malla('palacio-san-francisco')
    SEG, NC = (12, 14) if cerca else (4, 5)
    ZL, Z2, ZA, ZC = 5.3, 6.15, 13.5, 15.25       # imposta, piso noble, arquitrabe, tope de la cornisa
    J = 'junta' if cerca else None; X = 'marco' if cerca else None

    def col(W, s, d=.3):
        x, y = W.l.p(s, d); r = .31
        W.bloque('piedra', s - .46, s + .46, Z2, 7.45, d + .44)
        if cerca: per = [(.42, 7.45), (.42, 7.6), (.36, 7.72), (r, 7.8), (r, 9.3), (r * .96, 9.32), (r * .86, 12.5), (r * .98, 12.52), (r * .9, 12.62), (r * 1.1, 12.95), (r * 1.05, 13.0), (r * 1.5, 13.38)]
        else: per = [(r, 7.45), (r * .88, 12.6), (r * 1.4, ZA)]
        revolucion(M, 'piedra', x, y, per, NC); 
        if cerca:                       # ábaco y volutas del capitel
            W.bloque('piedra', s - .44, s + .44, 13.36, ZA, d + .42)
            for a in (-.36, .36): W.bloque('piedra', s + a - .1, s + a + .1, 13.12, 13.36, d + .46, d + .2)

    def pila(W, s, w=.7):
        if not cerca: W.bloque('piedra', s - w / 2, s + w / 2, Z2, ZA, .2); return
        W.bloque('piedra', s - w / 2 - .08, s + w / 2 + .08, Z2, 7.3, .28); W.bloque('piedra', s - w / 2, s + w / 2, 7.3, 12.6, .2)
        W.bloque('piedra', s - w * .56, s + w * .56, 12.6, 13.1, .28); W.bloque('piedra', s - w * .68, s + w * .68, 13.1, ZA, .38)

    def rustica(W, s0, s1, d=.14):      # franjas almohadilladas junto a las esquinas
        if not cerca: W.bloque('piedra', s0, s1, Z2, ZA, d); return
        n = 12; h = (ZA - Z2) / n
        for i in range(n): W.bloque('piedra', s0, s1, Z2 + i * h, Z2 + (i + 1) * h - .08, d)

    def baranda(W, c, m, z=Z2, d=.3):
        W.bloque('piedra', c - m, c + m, z, z + .14, d); W.bloque('piedra', c - m, c + m, z + .62, z + .78, d)
        if cerca:
            n = max(4, round(m * 2 / .28))
            for i in range(n): s = c - m + (i + .5) * 2 * m / n; W.bloque('marco', s - .06, s + .06, z + .14, z + .62, d - .06, d - .18)
        else: W.rect('marco', c - m, c + m, z + .14, z + .62, d - .1)

    def dos_pisos(W, c, r=.62):         # ventana baja con dosel y ventana alta con balcón de hierro
        W.bloque('piedra', c - r - .5, c + r + .5, 10.25, 10.6, .55); W.bloque('piedra', c - r - .3, c + r + .3, 9.62, 10.25, .24)
        if cerca:
            for g in (-1, 1): W.bloque('piedra', c + g * (r + .2) - .16, c + g * (r + .2) + .16, 9.3, 10.25, .42)
            for g in (-1, 1): W.bloque('piedra', c + g * (r + .2) - .13, c + g * (r + .2) + .13, Z2 + .8, 9.3, .1); W.bloque('piedra', c + g * (r + .14) - .11, c + g * (r + .14) + .11, 10.6, 13.0, .12)
            W.anillo('piedra', c, 10.05, .22, .1, .34, math.pi, 2 * math.pi)
            for z in (10.68, 11.2): W.bloque('hierro', c - r, c + r, z, z + .05, .1, .04)
            for i in range(8): s = c - r + (i + .5) * r / 4; W.bloque('hierro', s - .015, s + .015, 10.7, 11.2, .09, .05)
        return [(c, r, 10.62, 12.95, 0)], [(c, r, Z2 + .1, 9.45, 0)]

    def figura(W, c, g):                # escultura recostada, esquemática
        q = lambda s, d, z: W.g(c + g * (.1 + s * 1.12), d + .55, 16.4 + (z - 16.05) * .98)
        for a, b, r in (((.95, .35, 16.75), (1.2, .4, 17.75), .33), ((1.0, .55, 16.7), (1.95, .65, 16.75), .24), ((1.95, .65, 16.75), (2.9, .5, 16.05), .17),
                        ((1.0, .3, 16.55), (2.3, .4, 16.35), .26), ((1.2, .5, 17.65), (1.9, .7, 17.2), .11), ((1.05, .3, 17.65), (.75, .5, 17.0), .11)):
            barra(M, 'gris', q(*a), q(*b), r * 1.3, 7 if cerca else 4)
        x, y, z = q(1.22, .42, 18.12); revolucion(M, 'gris', x, y, [(.0, z - .35), (.2, z - .22), (.27, z), (.2, z + .22), (0, z + .32)], 8 if cerca else 4)

    def ventanas_bajas(W, cs, r=.95, puerta=False):
        prof = .7 if puerta else .4
        pared(W, 'piedra', 0, W.L, -3, ZL, [(c, r, .6 if puerta else 1.85, 3.9, .75) for c in cs], prof, 'marco' if puerta else 'vidrio', 0, J, .52, None if puerta else X)
        x = 0
        for c in [*cs, None]:           # zócalo saliente; las puertas lo cortan
            fin = W.L if c is None or not puerta else c - r
            if c is None or puerta:
                if fin - x > .1: W.bloque('zocalo', x, fin, -3, 1.45, .16); W.bloque('piedra', x, fin, 1.45, 1.7, .24)
            if c is not None and puerta: x = c + r
        for c in cs:
            if puerta:
                for i in range(0, 4, 1 if cerca else 2): W.bloque('zocalo', c - r - .3, c + r + .3, -3, .6 - i * .16, .3 * (i + 1))
                for g in (-1, 1): W.rect('vidrio', c + g * .46 - .27, c + g * .46 + .27, 2.0, 3.5, -prof + .04)
                W.bloque('piedra', c - r, c + r, 3.75, 3.95, -prof + .2, -prof); W.plano('vidrio', [(c + (r - .12) * math.cos(math.pi * i / SEG), 4.0 + .6 * math.sin(math.pi * i / SEG)) for i in range(SEG + 1)], -prof + .04)
            elif cerca:                 # reja
                for i in range(7): s = c - r + (i + .5) * 2 * r / 7; W.bloque('hierro', s - .02, s + .02, 1.85, 4.2, -.1, -.14)
                for z in (2.0, 3.0, 3.9): W.bloque('hierro', c - r, c + r, z, z + .05, -.08, -.14)
            if cerca:                   # dovelas
                for i in range(-2, 3): W.plano('junta', [(c + i * .36 - .02, 4.75 - abs(i) * .12), (c + i * .36 + .02, 4.75 - abs(i) * .12), (c + i * .52 + .02, ZL - .05), (c + i * .52 - .02, ZL - .05)], .035)

    # Muros de la fachada, con huecos
    W = [Muro(M, a, b, SEG) for a, b in zip(F, F[1:])]
    for w, t in zip(W, TIPO):
        L, m = w.L, w.L / 2
        if not t: w.rect('piedra', 0, L, -3, ZC, 0); continue
        if t == 'arcos':
            cs = [L * (k + .5) / 3 for k in range(3)]; ventanas_bajas(w, cs, 1.0, True)
            pared(w, 'piedra', 0, L, ZL, ZC, [(c, .95, Z2 + .1, 9.55, .55) for c in cs], .45, cruz=X)
            for c in cs:
                baranda(w, c, 1.35)
                for g in (-1, 1): w.bloque('piedra', c + g * 1.13 - .16, c + g * 1.13 + .16, Z2 + .8, 9.6, .14)
                w.anillo('piedra', c, 9.55, .97, .32, .16, k=.62); w.anillo('piedra', c, 9.8, 1.35, .2, .4, .25, math.pi - .25, k=.6); w.bloque('piedra', c - .2, c + .2, 10.0, 11.05, .42)
                w.anillo('piedra', c, 11.95, .72, .2, .2, 0, 2 * math.pi, .72); w.bloque('piedra', c - .2, c + .2, 12.5, ZA, .3)
                if cerca:
                    for g in (-1, 1): w.bloque('piedra', c + g * 1.05 - .22, c + g * 1.05 + .22, 11.8, 12.1, .2)
            for s in (.42, L / 3 - .42, L / 3 + .42, 2 * L / 3 - .42, 2 * L / 3 + .42, L - .42): col(w, s)
        elif t == 'fronton':
            ventanas_bajas(w, [m], 1.1); a, b = dos_pisos(w, m, .64); baranda(w, m, 1.1)
            pared(w, 'piedra', 0, L, ZL, 10.0, b, cruz=X); pared(w, 'piedra', 0, L, 10.0, ZC, a, cruz=X)
            for g in (-1, 1): col(w, m + g * 1.6); col(w, m + g * 2.5)
            for s0, s1 in ((.0, .3), (L - .3, L)): rustica(w, s0, s1)
        elif t == 'ala':
            cs = [L * (k + .5) / 5 for k in range(5)]; ventanas_bajas(w, cs, .82); a, b = [], []
            for c in cs: x, y = dos_pisos(w, c, .56); a += x; b += y; baranda(w, c, 1.0, d=.24)
            pared(w, 'piedra', 0, L, ZL, 10.0, b, cruz=X); pared(w, 'piedra', 0, L, 10.0, ZC, a, cruz=X)
            for k in range(6): pila(w, min(max(L * k / 5, .4), L - .4))
        else:
            r = .6; ventanas_bajas(w, [m], .9 if t == 'cuerpo' else .75); a, b = dos_pisos(w, m, r); baranda(w, m, 1.0)
            pared(w, 'piedra', 0, L, ZL, 10.0, b, cruz=X); pared(w, 'piedra', 0, L, 10.0, ZC, a, cruz=X)
            q = 1.65 if t == 'cuerpo' else 1.25
            if t == 'cuerpo':
                for g in (-1, 1): col(w, m + g * q)
            for s0, s1 in ((0, m - q - .55), (m + q + .55, L)): s1 - s0 > .2 and rustica(w, s0, s1)

    # Imposta, entablamento y ático corren por toda la fachada y quiebran con los cuerpos
    sal = [{'arcos': .55, 'fronton': .55, 'cuerpo': .55, 'ala': .18, 'costado': .12, '': .12}[t] for t in TIPO]
    G = corrida(F, sal)
    moldura(M, 'piedra', F, [(0, ZL), (.12, ZL), (.12, ZL + .3), (.3, ZL + .4), (.55, ZL + .55), (.55, ZL + .72), (.72, Z2 - .06), (.72, Z2), (0, Z2)] if cerca else [(0, ZL), (.6, ZL + .5), (.7, Z2), (0, Z2)])
    moldura(M, 'piedra', G, [(-.5, ZA), (.02, ZA), (.02, ZA + .32), (.12, ZA + .4), (.05, ZA + .45), (.05, ZA + .95), (.3, ZA + 1.1), (.3, ZA + 1.2)] if cerca else [(-.5, ZA), (.05, ZA), (.05, ZA + .95), (.3, ZA + 1.2)])
    moldura(M, 'gris', G, [(.3, ZA + 1.2), (.75, ZA + 1.3), (.75, ZA + 1.5), (.95, ZC - .08), (.95, ZC), (-.35, ZC + .06)] if cerca else [(.3, ZA + 1.2), (.95, ZA + 1.4), (.95, ZC), (-.35, ZC + .05)])
    if cerca:                           # dentículos
        for i in range(len(G) - 1):
            w = Muro(M, G[i], G[i + 1]); n = int(w.L / .42)
            for k in range(n): w.bloque('piedra', .1 + k * .42, .3 + k * .42, ZA + 1.02, ZA + 1.18, .5, .1)
    for i, (w, t) in enumerate(zip(W, TIPO)):
        L, m = w.L, w.L / 2
        w.bloque('gris', 0, L, ZC, ZC + .95, sal[i] - .2, -.45)
        if t: w.bloque('gris', .0, L, ZC + .95, ZC + 1.1, sal[i] - .1, -.55)
        if t == 'ala':
            for k in range(6): s = min(max(L * k / 5, .45), L - .45); w.bloque('gris', s - .42, s + .42, ZC, ZC + 1.2, .12)
            if cerca:
                for k in range(5): w.rect('junta', L * (k + .5) / 5 - .95, L * (k + .5) / 5 + .95, ZC + .35, ZC + .8, .02)
        if t == 'arcos':
            for k in range(4):          # pedestales con remate de pirámide
                s = min(max(L * k / 3, .55), L - .55); x, y = w.l.p(s, .15); a = math.atan2(w.l.u[1], w.l.u[0]) + math.pi / 4
                w.bloque('gris', s - .55, s + .55, ZC, ZC + 1.65, .62, -.4)
                revolucion(M, 'gris', x, y, [(.6, ZC + 1.65), (.6, ZC + 2.0), (.9, ZC + 2.15), (.9, ZC + 2.3), (.25, ZC + 2.8), (0, ZC + 2.82)], 4, a)
        if t == 'fronton':              # frontón rebajado con escudo y dos figuras
            for g in (-1, 1):
                q = [(m + g * (m + .75), ZC), (m + g * .7, ZC + 1.05), (m + g * .7, ZC + 1.4), (m + g * (m + .75), ZC + .35)]
                q = q if g < 0 else q[::-1]; w.plano('gris', q, 1.35)
                for j in (0, 2): a, b = q[j], q[j + 1]; M.cara('gris', [w.g(a[0], -.3, a[1]), w.g(b[0], -.3, b[1]), w.g(b[0], 1.35, b[1]), w.g(a[0], 1.35, a[1])])
                w.plano('piedra', [(m - g * 0, ZC + .1), (m + g * (m + .3), ZC + .1), (m + g * .7, ZC + 1.0), (m, ZC + 1.0)][::g], 1.0)
                figura(w, m, g); w.anillo('gris', m + g * .62, ZC + 2.0, .12, .18, 1.25, 0, 2 * math.pi)
            w.bloque('gris', m - .7, m + .7, ZC + .4, ZC + 2.4, .95, -.2)
            for r, d in ((.9, 1.2), (.58, 1.45)):
                e = [(m + r * math.cos(2 * math.pi * k / (2 * SEG)), ZC + 1.45 + 1.25 * r * math.sin(2 * math.pi * k / (2 * SEG))) for k in range(2 * SEG)]
                w.plano('gris', e, d)
                for a, b in zip(e, e[1:] + e[:1]): M.cara('gris', [w.g(a[0], .9, a[1]), w.g(b[0], .9, b[1]), w.g(b[0], d, b[1]), w.g(a[0], d, a[1])][::-1])
            w.bloque('gris', m - .55, m + .55, ZC + 2.4, ZC + 2.7, .85, .1); w.bloque('gris', m - .32, m + .32, ZC + 2.7, ZC + 3.15, .75, .2)
            x, y = w.l.p(m, .48); revolucion(M, 'gris', x, y, [(.15, ZC + 3.15), (.38, ZC + 3.35), (.38, ZC + 3.6), (.2, ZC + 3.85), (0, ZC + 3.9)], 10 if cerca else 5)
        if t == 'cuerpo':               # remate curvo de los cuerpos extremos
            w.plano('gris', [(m - 1.5, ZC + 1.1), (m + 1.5, ZC + 1.1)] + [(m + 1.5 * math.cos(math.pi * k / SEG), ZC + 1.1 + .95 * math.sin(math.pi * k / SEG)) for k in range(1, SEG)], .4)
            w.anillo('gris', m, ZC + 1.1, 1.35, .28, .6, k=.65); w.anillo('gris', m, ZC + 1.45, .28, .16, .6, 0, 2 * math.pi, 1.2)

    # Volumen de atrás: muros lisos, patios y cubierta
    pl = con_huecos(P[606598]['planta'], P[606598]['huecos']); fachada = {(a, b) for a, b in zip(F, F[1:])}
    for a, b in zip(pl, pl[1:] + pl[:1]):
        if (a, b) not in fachada and (b, a) not in list(zip(pl, pl[1:] + pl[:1])) and math.dist(a, b) > .01:
            w = Muro(M, a, b); w.rect('patio', 0, w.L, -3, ZC, 0)
            if w.L > 6:
                n = int(w.L // 3.4)
                if w.L > 9 and cerca: w.ventanas('vidrio', 3, n, 1.1, 2.0, 1.6, 4.4, d=.04)
    M.cara('cubierta', [(*p, ZC) for p in pl])
    for i, z in ((607487, 11.4), (607488, 5.0), (607497, 5.0)): M.prisma('patio', P[i]['planta'], -3, z, 'cubierta')
    alto = [(29.6, -33.7), (44.42, -5.35), (40.2, -3.0), (25.5, -30.9)]
    M.prisma('piedra', alto, ZC + .02, 18.6, 'cubierta')
    return M
