"""Teatro Colón. Planta: Catastro. Fachada de la calle 10: vanos contados y proporciones de fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, area, barra, columna, revolucion
from archivo_general import cuerpo, tapa

PROCEDENCIA = ('MEDIDO: planta de vestíbulo, sala, escenario y cuerpo posterior, y frente de 35,9 m sobre la calle 10, Catastro Bogotá. '
               'DEDUCIDO: 7 ejes (2 + 3 + 2) con separación por perspectiva de Teatro Colon Bogota.jpg; alturas (primera cornisa 5,5 m, cornisa mayor 13,3 m, remate 16,7 m) '
               'suponiendo puertas de 3,6 m de alto en Teatro Cristobal Colón.JPG. '
               'SUPUESTO: alto de las puertas que da la escala, y alturas y cubiertas de sala, escenario y cuerpo posterior, que no se ven desde la calle.')
HUELLAS = [606883, 606882, 606881, 606880, 606891]
FOTOS = ['Teatro Cristobal Colón.JPG', 'Teatro Colon Bogota.jpg', 'Teatro Colón 1.jpg', 'Entrada principal, Teatro Colón.JPG']
ORIGEN = (-74.0744, 4.59667)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 16.7, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((228, 207, 168), .9, 0), 'rustica': ((204, 170, 120), .95, 0), 'moldura': ((206, 182, 142), .9, 0), 'crema': ((230, 224, 208), .7, 0),
           'vidrio': ((58, 70, 80), .2, .2), 'hierro': ((36, 42, 42), .5, .5), 'marquesina': ((190, 214, 212), .25, .1), 'cubierta': ((140, 132, 122), .95, 0),
           'escalon': ((206, 188, 156), .9, 0), 'lampara': ((250, 248, 240), .4, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'teatro-colon-huella.json')))
CAMARAS = [((-29, -23.5, 1.7), (-6.5, -16.5, 7.4), 23), ((-40, -62, 44), (0, 0, 5), 34), ((-22, -22, 1.8), (-9.0, -15.2, 6), 24)]
SOL = -20


def hacer(cerca=True):
    M = Malla('teatro-colon'); A, B, D = [tuple(p) for p in H['fachada']]
    Z = .75; pol = lambda k: [tuple(p) for p in H[k]]
    cuerpo(M, 'crema', pol('posterior'), -3, 20, piso='cubierta', antepecho=.5)
    cuerpo(M, 'crema', pol('escenario'), -3, 18.6, piso='cubierta', antepecho=.5)
    cuerpo(M, 'crema', pol('sala'), -3, 17.4, piso='cubierta', antepecho=.5)
    V = pol('vestibulo'); cuerpo(M, 'piedra', [A, B, *[p for p in V[3:]]], -3, 16.7, piso='cubierta', antepecho=1.0, grueso=.5)
    F = Muro(M, A, B, 16 if cerca else 6); L, C, U = F.L, F.L / 2, 4.25
    P = Muro(M, F.l.p(C - 8.7, .5), F.l.p(C + 8.7, .5), F.seg); c0 = 8.7                      # cuerpo central, medio metro adelante
    F.bloque('piedra', C - 8.7, C + 8.7, -3, 16.7, .5)

    def puerta(W, c, z, r=.95, alto=2.65, piedra=True):
        W.anillo('moldura', c, z + alto, r + .02, .42, .2); W.vano('crema', c, z, z + alto, r, .05)
        for sg in (-1, 1):
            W.bloque('moldura', c + sg * (r + .22) - .21, c + sg * (r + .22) + .21, z, z + alto, .12)
            if cerca:
                for k in (.2, .56):
                    for a, b in ((.35, .47), (.53, .97)): W.rect('vidrio', *sorted((c + sg * r * (k + .02), c + sg * r * (k + .26))), z + alto * (a - .12), z + alto * (b - .04) if b > .6 else z + alto * b, .09)
                q = [(c + sg * .07, z + alto + .08)] + [(c + sg * (.07 + (r - .2) * math.cos(t)), z + alto + .08 + (r - .2) * math.sin(t)) for t in [math.pi / 2 * i / 5 for i in range(6)]]
                W.plano('vidrio', q if sg > 0 else q[::-1], .09)
            else: W.rect('vidrio', *sorted((c + sg * .1, c + sg * (r - .15))), z + .4, z + alto - .1, .09)
        W.bloque('moldura', c - .17, c + .17, z + alto + r - .05, z + alto + r + .62, .32)

    def reja(W, c, w, z0, z1, n, m, d=.1):
        """Barrotes claros de una ventana."""
        for i in range(n + 1): W.rect('crema', c - w + 2 * w * i / n - .035, c - w + 2 * w * i / n + .035, z0, z1, d)
        for i in range(m + 1): W.rect('crema', c - w, c + w, z0 + (z1 - z0) * i / m - .03, z0 + (z1 - z0) * i / m + .03, d + .01)

    # Alas: puerta en arco, ventana con frontón curvo y ventana del ático
    for x in (-14.9, -10.9, 10.9, 14.9):
        c = C + x; bajo = x < -12
        puerta(F, c, Z - (.75 if bajo else 0), alto=2.65 + (.75 if bajo else 0))
        z0, z1 = Z + 6.05, Z + 9.1
        F.rect('vidrio', c - .68, c + .68, z0, z1, .04)
        for q in ((c - 1.0, c - .68, z0 - .1, z1, .14), (c + .68, c + 1.0, z0 - .1, z1, .14), (c - 1.0, c + 1.0, z1, z1 + .35, .16), (c - 1.12, c + 1.12, z1 + .35, z1 + .6, .3), (c - 1.1, c + 1.1, z0 - .32, z0 - .1, .22)):
            F.bloque('moldura', *q)
        ra = 2.1; t = math.asin(1.2 / ra); zc = z1 + .62 - ra * math.cos(t)                # frontón curvo
        F.anillo('moldura', c, zc, ra - .02, .24, .42, math.pi / 2 - t, math.pi / 2 + t)
        if cerca: reja(F, c, .68, z0, z1, 4, 6)
    # Cuerpo central: arcos con columnas
    for k in (-1, 0, 1):
        c = c0 + k * U; puerta(P, c, Z)
        z0, zi, r = Z + 6.05, Z + 8.95, 1.05
        P.vano('vidrio', c, z0, zi, r, .04); P.anillo('moldura', c, zi, r, .5, .28); P.bloque('moldura', c - .18, c + .18, zi + r - .05, zi + r + .75, .42)
        if cerca:
            reja(P, c, r, z0, zi, 6, 6); P.anillo('crema', c, zi, .5, .06, .1)
            for t in (36, 72, 108, 144):
                e = math.radians(t); a, b = (c + .55 * math.cos(e), zi + .55 * math.sin(e)), (c + r * math.cos(e), zi + r * math.sin(e)); n = (-.03 * math.sin(e), .03 * math.cos(e))
                P.plano('crema', [(a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1])], .1)
        for sg in (-1, 1):
            x, y = P.l.p(c + sg * (r + .3), .3); columna(M, 'piedra', x, y, z0, zi - .02, .19, 10) if cerca else P.bloque('piedra', c + sg * (r + .3) - .17, c + sg * (r + .3) + .17, z0, zi, .4)
            P.bloque('moldura', c + sg * (r + .3) - .32, c + sg * (r + .3) + .32, zi - .02, zi + .24, .55)
    for x in (-7.95, -6.65, 6.65, 7.95):                                                     # pilastras pareadas
        c = c0 + x; P.bloque('piedra', c - .42, c + .42, Z + 5.9, Z + 10.9, .22); P.bloque('moldura', c - .55, c + .55, Z + 5.55, Z + 6.1, .36)
        for i in range(3 if cerca else 1): P.bloque('moldura', c - .48 - .07 * i, c + .48 + .07 * i, Z + 10.4 + .17 * i, Z + 10.57 + .17 * i, .28 + .07 * i)
        if cerca:
            for q in ((c - .28, c - .22), (c + .22, c + .28)): P.bloque('moldura', *q, Z + 6.6, Z + 10, .25)
    # Basamento rústico a los lados de la entrada
    for a, b in ((0.05, 3.15), (2 * c0 - 3.15, 2 * c0 - .05)):
        n = 9 if cerca else 2
        for i in range(n): P.bloque('rustica', a, b, Z + .3 + 4.3 * i / n, Z + .3 + 4.3 * (i + 1) / n - .07, .2)
        P.bloque('moldura', a - .03, b + .03, -1, Z + .3, .28)
    if cerca:
        for a, b in ((3.17, U * .9 - .2), (c0 - U + 1.4, c0 - 1.4), (c0 + 1.4, c0 + U - 1.4)):
            for i in range(6):
                if b > a: P.bloque('piedra', a, b, Z + .3 + .4 * i, Z + .64 + .4 * i, .1)
        for x in (-17.4, -9.4, 9.4, 17.4): F.bloque('piedra', C + x - .4, C + x + .4, -1, Z + 11, .13)
    # Cornisas de los dos planos
    for W, a, b in ((F, 0, C - 8.72), (F, C + 8.72, L), (P, -.02, 2 * c0 + .02)):
        dz = .03 if W is P else 0; g = lambda z, alto, vuelo, p: [W.bloque('moldura', a - (vuelo * (i + 1) / p if W is P else 0), b + (vuelo * (i + 1) / p if W is P or b == L else 0), z + dz + alto * i / p, z + dz + alto * (i + 1) / p, vuelo * (i + 1) / p) for i in range(p)]
        p = 3 if cerca else 1
        g(Z + 4.7, .45, .38, p); g(Z + 5.5, .12, .12, 1); g(Z + 11.15, .25, .16, 1); g(Z + 11.85, .75, .95, p); g(Z + 14.45, .5, .55, p); g(Z + 15.75, .2, .15, 1)
        if cerca:
            s = a + .1
            while s < b - .2: W.bloque('moldura', s, s + .16, Z + 11.68, Z + 11.86, .34); s += .42
    for W, xs in ((F, (C - 14.9, C - 10.9, C + 10.9, C + 14.9)), (P, (c0 - U, c0, c0 + U))):
        w = 1.0 if W is P else .72
        for c in xs:                                                                         # ventanas del ático
            W.rect('vidrio', c - w, c + w, Z + 13.05, Z + 13.95, .04)
            for q in ((c - w - .22, c + w + .22, Z + 13.95, Z + 14.17), (c - w - .22, c + w + .22, Z + 12.83, Z + 13.05), (c - w - .22, c - w, Z + 13.05, Z + 13.95), (c + w, c + w + .22, Z + 13.05, Z + 13.95)): W.bloque('moldura', *q, .14)
            if cerca: reja(W, c, w, Z + 13.05, Z + 13.95, 6, 2)
    # Escalinata corrida hasta el extremo oriental
    for i in range(5) if cerca else (0, 2, 4): F.bloque("escalon", C - 12.4 - .36 * i, L + .02 * i, -3, Z - .15 * i, 2.1 + .36 * i, .02)
    # Marquesina de hierro y vidrio
    a, b, zm, s = c0 - 6.2, c0 + 6.2, Z + 4.95, 2.7; G = P.g
    M.cara('marquesina', [G(a, .1, zm + .1), G(b, .1, zm + .1), G(b, s, zm + .25), G(a, s, zm + .25)][::-1]); M.cara('marquesina', [G(a, .1, zm + .06), G(b, .1, zm + .06), G(b, s, zm + .21), G(a, s, zm + .21)])
    for q0, q1, d0, d1 in ((a, b, s, s + .1), (a - .1, a, .05, s + .1), (b, b + .1, .05, s + .1)):
        for h0, h1 in ((zm, zm + .12), (zm + .42, zm + .52)): P.bloque('hierro', q0, q1, h0, h1, d1, d0)
    for k in range(0, 37 if cerca else 7):                                                   # greca y crestería
        x = a + (b - a) * k / (36 if cerca else 6); P.bloque('hierro', x - .07, x + .07, zm + .12, zm + .42, s + .08, s + .02)
        if cerca: barra(M, 'hierro', G(x, s + .05, zm + .5), G(x + .1, s + .05, zm + .78), .025, 3)
    if cerca:
        for x in (a - .05, b + .05):
            for k in range(9): P.bloque('hierro', x - .03, x + .03, zm + .12, zm + .42, .3 + .3 * k + .1, .3 + .3 * k); barra(M, 'hierro', G(x, .3 + .3 * k, zm + .5), G(x, .4 + .3 * k, zm + .78), .025, 3)
        for k in range(13): x = a + (b - a) * k / 12; barra(M, 'hierro', G(x, .1, zm + .04), G(x, s, zm + .18), .035)
    for x in (a, c0 - U + 1.55, c0 - 1.5, c0 + 1.5, c0 + U - 1.55, b):                       # ménsulas de voluta
        barra(M, 'hierro', G(x, .16, zm), G(x, .16, zm - 2.0), .05); barra(M, 'hierro', G(x, .2, zm - .05), G(x, 1.9, zm - .02), .05)
        t = [(.16 + 1.5 * (1 - math.cos(e)), zm - 1.75 + 1.65 * math.sin(e)) for e in [math.pi / 2 * i / (6 if cerca else 2) for i in range(7 if cerca else 3)]]
        for q0, q1 in zip(t, t[1:]): barra(M, 'hierro', G(x, *q0), G(x, *q1), .045)
        if cerca:
            r = [(.55 + .3 * math.cos(e), zm - .48 + .3 * math.sin(e)) for e in [2 * math.pi * i / 8 for i in range(9)]]
            for q0, q1 in zip(r, r[1:]): barra(M, 'hierro', G(x, *q0), G(x, *q1), .035, 3)
    for x in (-6.1, -2.1, 2.1, 6.1) if cerca else (): barra(M, 'hierro', G(c0 + x, .1, Z + 7.9), G(c0 + x, s, zm + .5), .03, 3)
    for x in (-7.3, 7.3) if cerca else ():                                                                    # faroles
        barra(M, 'hierro', G(c0 + x, .1, Z + 8.0), G(c0 + x, 1.0, Z + 8.1), .05); barra(M, 'hierro', G(c0 + x, 1.0, Z + 8.1), G(c0 + x, 1.0, Z + 7.3), .09)
        q = P.l.p(c0 + x, 1.0); revolucion(M, 'lampara', *q, [(0, Z + 6.8), (.2, Z + 6.9), (.25, Z + 7.05), (.15, Z + 7.28)], 8 if cerca else 5)
    # Bloque angosto del costado oriental
    E = [B, D, V[3], tuple((B[i] * .3 + V[4][i] * .7) for i in (0, 1))]; W = Muro(M, B, D, F.seg)
    for p, q in ((B, D), (D, V[3])): Muro(M, p, q).bloque('crema', 0 if p == B else .3, math.dist(p, q), -3, 15.0, 0, -.3)
    tapa(M, 'cubierta', E if area(E) > 0 else E[::-1], 14.98)
    m = W.L / 2
    puerta(W, m, Z, .5, 2.1); W.bloque('moldura', 0.02, W.L, Z + 4.7, Z + 4.95, .12)
    for z in (Z + 6.4, Z + 11.2): W.vano('vidrio', m, z, z + 1.3, .42, .04); W.anillo('moldura', m, z + 1.3, .42, .16, .12); W.bloque('moldura', m - .6, m + .6, z - .18, z, .14)
    return M
