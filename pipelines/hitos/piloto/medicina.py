"""Antigua Escuela de Medicina, parque de Los Mártires. Dos pisos republicanos con pabellones de esquina, frontones y pórtico corintio. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, revolucion
from archivo_general import tapa
from palacio_san_francisco import pared
from tecnico_central import largo, baranda

PROCEDENCIA = ('MEDIDO: planta con patios, resaltos de las esquinas y largo de las fachadas, y 2 pisos, Catastro Bogotá (657383, 657384); 2 pisos también en la valoración patrimonial de la SDP (sdp.gov.co). '
               'DEDUCIDO: 8 ejes entre pabellones en la fachada nororiental y 9 en la suroccidental, contados en «Antigua Facultad de Medicina Bogotá Parque Los Mártires.JPG» y «Antigua facultad de Medicina - Bogotá.JPG»; balcones, frontones, pórtico de cuatro pares de columnas con escalinata y alturas por proporción con esos ejes en las mismas fotos, «Bogotá, antigua Facultad de Medicina.JPG» y «Arquitectura 2.jpg». '
               'SUPUESTO: que el pórtico quede al centro de la fachada noroccidental y los 7 ejes a cada lado; cubiertas, patios y fachada posterior, sin foto.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.9, 'altura_tipo': 'deducida'}
HUELLAS = [657383, 657384]
FOTOS = ['File:Bogotá, antigua Facultad de Medicina.JPG', 'File:Antigua Facultad de Medicina Bogotá Parque Los Mártires.JPG', 'File:Arquitectura 2.jpg', 'File:Antigua facultad de Medicina - Bogotá.JPG', 'File:Postal Facultad de Medicina - Bogota.jpg']
ORIGEN = (-74.0822, 4.6012)
COLORES = {'cal': ((230, 214, 180), .9, 0), 'cal-junta': ((176, 162, 132), .95, 0), 'cal-verde': ((160, 158, 126), .95, 0), 'cal-sombra': ((204, 194, 170), .95, 0), 'piedra-columna': ((214, 188, 154), .9, 0),
           'vidrio': ((44, 50, 56), .25, 0), 'hierro': ((40, 34, 32), .6, .4), 'zinc': ((150, 152, 148), .7, .2)}
P = {p['id']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'medicina-huella.json')))['piezas']}
N, E, W0 = (-23.0, 34.59), (18.53, 8.3), (-86.88, -68.94)
ZP, ZE, ZC, ZT = 1.0, 10.3, 12.1, 13.3            # zócalo, entablamento, cornisa, antepecho
CAMARAS = [((-33.5, 58, 1.7), (-24, 26, 7.4), 24), ((-128, 34, 62), (-40, -22, 2), 34), ((-84, 5, 1.7), (-56, -20, 7.2), 22)]
SOL = 150


def hacer(cerca=True):
    M = Malla('medicina'); SEG = 6 if cerca else 3
    lin = lambda a, b: Muro(M, a, b, SEG)

    def faja(W, m, s0, s1, z0, z1, d, d0=0.0, puntas=False):
        """Faja con canto de arriba y de abajo; de lejos, plana."""
        if cerca and puntas: return largo(W, m, s0, s1, z0, z1, d, d0)
        W.rect(m, s0, s1, z0, z1, d); g = W.g
        if cerca:
            M.cara(m, [g(s0, d, z1), g(s1, d, z1), g(s1, d0, z1), g(s0, d0, z1)])
            if z0 > 2: M.cara(m, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d, z0), g(s0, d, z0)])

    def juntas(W, a, b, z0, z1, d, paso=1.06):
        if cerca:
            for k in range(1, int((z1 - z0) / paso) + 1): W.rect('cal-junta', a, b, z0 + paso * k, z0 + paso * k + .05, d + .015)

    def coronas(W, s0, s1, antepecho=True, n=0, e0=0, e1=0, dz=.3, cor=1):
        """Zócalo, entablamento, cornisa con canes y antepecho de balaustres."""
        W.rect('cal-verde', s0 - dz * e0, s1 + dz * e1, -3, ZP - .2, dz); faja(W, 'cal-verde', s0 - dz * e0, s1 + dz * e1, ZP - .2, ZP, dz + .12)
        faja(W, 'cal', s0, s1, ZE, ZE + .3, .3) if cerca else None; faja(W, 'cal-verde', s0 - .3 * e0, s1 + .3 * e1, ZE + .3, ZE + .42, .42)
        largo(W, 'cal', s0 - 1.0 * e0 * cor, s1 + 1.0 * e1, 11.55, 11.85, 1.0); largo(W, 'cal-verde', s0 - 1.2 * e0 * cor, s1 + 1.2 * e1, 11.85, ZC, 1.2)
        if cerca:
            k = round((s1 - s0) / 1.75); W.rect('cal-junta', s0, s1, 11.05, 11.12, .3)
            for i in range(k): s = s0 + (s1 - s0) * (i + .5) / k; g = W.g; W.rect('cal', s - .16, s + .16, 11.3, 11.55, .85); M.cara('cal', [g(s - .16, 0, 11.3), g(s + .16, 0, 11.3), g(s + .16, .85, 11.3), g(s - .16, .85, 11.3)])
        if antepecho:
            W.bloque('cal', s0, s1, ZC - .1, 12.35, .1, -.35); W.bloque('cal', s0, s1, 13.08, ZT, .16, -.4)
            for i in range(n + 1) if cerca else (): s = s0 + (s1 - s0) * i / n; a, b = max(s0, s - .8), min(s1, s + .8); W.rect('cal', a, b, 12.35, 13.08, .1)
            if not cerca: W.rect('cal-junta', s0, s1, 12.35, 13.08, -.1)
            for i in range(n) if n else ():
                a, b = s0 + (s1 - s0) * i / n + .8, s0 + (s1 - s0) * (i + 1) / n - .8
                if cerca:
                    for j in range(4): c = a + (b - a) * (j + .5) / 4; W.rect('cal', c - .07, c + .07, 12.35, 13.08, -.05)

    def eje(W, c, fino):
        """Un eje de fachada: ventana baja con dintel de ménsulas y ventana alta en arco."""
        if not fino:
            W.rect('vidrio', c - .75, c + .75, 1.7, 4.7, .04); W.vano('vidrio', c, 6.8, 8.5, .82, .04); W.rect('cal-verde', c - 1.1, c + 1.1, 5.1, 5.4, .05); return
        for a, b in ((c - .95, c - .75), (c + .75, c + .95)): W.rect('cal-verde', a, b, 1.6, 4.9, .05)
        W.rect('cal-verde', c - .95, c + .95, 4.7, 4.9, .05); largo(W, 'cal-verde', c - 1.15, c + 1.15, 5.12, 5.42, .32)
        for sg in (-1, 1): W.rect('cal-verde', c + sg * 1.05 - .1, c + sg * 1.05 + .1, 4.5, 5.12, .12)
        faja(W, 'cal', c - 1.0, c + 1.0, 1.45, 1.68, .15); faja(W, 'cal', c - 1.0, c + 1.0, 6.5, 6.75, .16)
        W.anillo('cal', c, 8.5, .84, .34, .16); W.rect('cal', c - .16, c + .16, 9.25, 9.95, .22); W.rect('hierro', c - .04, c + .04, 6.8, 9.28, -.25); W.rect('hierro', c - .82, c + .82, 8.2, 8.3, -.25)
        for x in (0,): W.rect('hierro', c + x - .03, c + x + .03, 1.7, 4.7, -.25)
        for sg in (-1, 1): a = c + sg * 1.02; W.rect('cal', a - .19, a + .19, 6.75, 8.3, .1); W.rect('cal-verde', a - .27, a + .27, 8.28, 8.52, .2)

    def tramo(W, s0, s1, n, e0=0, e1=0, r0=1, r1=1, fino=True):
        """Tramo de n ejes entre pilastras almohadilladas."""
        fino = fino and cerca; seg = W.seg; W.seg = 4 if cerca else 2
        p = (s1 - s0) / n; cs = [s0 + p * (i + .5) for i in range(n)]
        if fino: pared(W, 'cal', s0, s1, -3, 6.0, [(c, .75, 1.7, 4.7, 0) for c in cs], .3, 'vidrio'); pared(W, 'cal', s0, s1, 6.0, ZC, [(c, .82, 6.8, 8.5, 1) for c in cs], .3, 'vidrio')
        else: W.rect('cal', s0, s1, -3, ZC, 0)
        for c in cs: eje(W, c, fino)
        faja(W, 'cal-verde', s0, s1, 5.85, 6.0, .14)
        for i in range(1 - r0, n + r1):
            a, b = max(s0, s0 + p * i - .62), min(s1, s0 + p * i + .62)
            if not cerca: W.rect('cal-junta', a, b, 9.85, 10.1, .06); continue
            W.rect('cal', a, b, ZP, 9.85, .22); [M.cara('cal', q) for q in ([W.g(a, 0, ZP), W.g(a, .22, ZP), W.g(a, .22, 9.85), W.g(a, 0, 9.85)], [W.g(b, .22, ZP), W.g(b, 0, ZP), W.g(b, 0, 9.85), W.g(b, .22, 9.85)])]
            faja(W, 'cal-verde', a - (.08 if i else 0), b + (.08 if i < n else 0), 9.85, 10.1, .34); juntas(W, a, b, ZP, 9.6, .22)
        coronas(W, s0, s1, True, n, e0, e1); W.seg = seg

    def fronton(W, c, a, h=1.9, d=.95):
        """Frontón con tímpano hundido, y ático detrás."""
        g = W.g; z = ZC; W.plano('cal', [(c - a, z), (c + a, z), (c, z + h)], .35)
        for sg in (-1, 1):
            q = [(c + sg * (a + .35), z), (c, z + h + .05), (c, z + h + .45), (c + sg * (a + .35), z + .38)]; q = q if sg < 0 else q[::-1]
            W.plano('cal-verde', q, d + .2)
            for i in (0, 2): u, v = q[i], q[i + 1]; M.cara('cal-verde', [g(u[0], -.4, u[1]), g(v[0], -.4, v[1]), g(v[0], d + .2, v[1]), g(u[0], d + .2, u[1])])
        if cerca:
            for sg in (-1, 1):
                for i in range(1, 6): t = i / 6; x = c + sg * a * (1 - t); W.bloque('cal', x - .1, x + .1, z + h * t - .3, z + h * t - .08, d, .35)
            W.anillo('cal', c, z + .75, .3, .12, .45, 0, 2 * math.pi)

    def pabellon(W, s0, s1, r=2.1, e0=0, e1=0, cor=1):
        """Pabellón: pórtico bajo con dos columnas, balcón hundido y frontón."""
        c = (s0 + s1) / 2; pr = 1.5 if cerca else .9
        pared(W, 'cal', s0, s1, -3, 5.75, [(c, r, ZP + .02, 5.3, 0)], pr, 'cal-sombra', .35); pared(W, 'cal', s0, s1, 5.75, ZC, [(c, r, 5.9, 8.75, .42)], pr, 'cal-sombra', .35)
        W.rect('vidrio', c - .8, c + .8, ZP + .1, 4.6, .4 - pr); W.rect('vidrio', c - .85, c + .85, 6.0, 9.1, .4 - pr)
        for a, b in ((s0, c - r), (c + r, s1)): juntas(W, a, b, ZP, 9.9, .35)
        for x, k in ((s0 - .35 * e0, 1), (s1 + .35 * e1, -1)): M.cara('cal', [W.g(x, 0 if not (e0 if k > 0 else e1) else .35, -3), W.g(x, .35, -3), W.g(x, .35, ZC), W.g(x, 0 if not (e0 if k > 0 else e1) else .35, ZC)][::k]) if not (e0 if k > 0 else e1) else W.rect('cal', *sorted((x, s0 if k > 0 else s1)), -3, ZC, .35)
        coronas(W, s0, s1, False, 0, e0, e1, .5, cor); fronton(W, c, min(3.6, (s1 - s0) / 2 - .6))
        W.bloque('cal', s0 + .3, s1 - .3, ZC - .05, 14.0, -.5, -3.2); W.bloque('cal', s0 + .15, s1 - .15, 14.0, 14.3, -.35, -3.35)
        for sg in (-1, 1): x, y = W.l.p(c + sg * (r - .55), -.1); revolucion(M, 'piedra-columna', x, y, [(.42, ZP), (.42, ZP + .25), (.33, ZP + .32), (.29, 4.95), (.42, 5.15), (.42, 5.3)] if cerca else [(.33, ZP), (.3, 5.3)], 7 if cerca else 4)
        faja(W, 'cal-verde', c - r - .2, c + r + .2, 5.4, 5.62, .5)
        if cerca:
            baranda(W, 'cal', c - r, c + r, 5.78, 6.65, .3, .3, .1)
            for x in (-.4, 0, .4): W.rect('hierro', c + x - .03, c + x + .03, ZP + .1, 4.6, .43 - pr); W.rect('hierro', c + x - .03, c + x + .03, 6, 9.1, .43 - pr)
            for z in (1.9, 2.8, 3.7, 6.9, 7.8): W.rect('hierro', c - .8, c + .8, z, z + .06, .43 - pr)
            for sg in (-1, 1): W.rect('cal', *sorted((c + sg * 1.0, c + sg * 1.25)), 5.9, 8.8, .48 - pr)
            W.anillo('cal-junta', c, 8.75, r, .05, .37, k=.42)
            for k in range(1, 6): t = math.pi * k / 6; a, b = (c + r * math.cos(t), 8.75 + .42 * r * math.sin(t)), (c + (r + .9) * math.cos(t), min(10.2, 8.75 + (.42 * r + 1.0) * math.sin(t))); W.plano('cal-junta', [(a[0] - .02, a[1]), (a[0] + .02, a[1]), (b[0] + .02, b[1]), (b[0] - .02, b[1])], .365)

    def corintia(x, y, z0, z1, r=.46):
        h = z1 - z0; n = 8 if cerca else 5
        revolucion(M, 'piedra-columna', x, y, [(r * 1.35, z0), (r * 1.35, z0 + .22), (r * 1.1, z0 + .4), (r, z0 + .5), (r * .86, z1 - 1.1)] if cerca else [(r, z0), (r * .86, z1 - 1.0)], n)
        revolucion(M, 'cal', x, y, [(r * .95, z1 - 1.1), (r * 1.3, z1 - .72), (r * 1.05, z1 - .68), (r * 1.7, z1 - .1), (r * 1.7, z1)] if cerca else [(r * .9, z1 - 1.0), (r * 1.6, z1), (0, z1)], 6 if cerca else 4)
        if cerca:                                       # estrías
            for k in range(8): t = math.pi * (k + .5) / 4; a, b = [(x + r * f * math.cos(t), y + r * f * math.sin(t)) for f in (1.0, .87)]; w = (-math.sin(t) * .035, math.cos(t) * .035); M.cara('cal-junta', [(a[0] - w[0], a[1] - w[1], z0 + .6), (a[0] + w[0], a[1] + w[1], z0 + .6), (b[0] + w[0], b[1] + w[1], z1 - 1.15), (b[0] - w[0], b[1] - w[1], z1 - 1.15)])

    def gradas(W, c, a, n, z=ZP, d0=.4, paso=.36):
        for i in range(n if cerca else 2): k = i * paso if cerca else i * paso * n / 2; h = z * (n - i) / n if cerca else z * (1 - i / 2); W.bloque('cal-verde', c - a - k, c + a + k, -3, h - .02, d0 + .9 + k, d0 - .5)

    # ---- fachada nororiental: pabellón, ocho ejes, pabellón
    F = lin(E, N); L = F.L; pabellon(F, 0, 9.3, e0=1); tramo(F, 9.3, L - 9.3, 8); pabellon(F, L - 9.3, L, e1=1); gradas(F, 4.65, 3.2, 2, .5)
    # ---- fachada noroccidental: pabellones de esquina, alas, y pórtico central con cuatro pares de columnas
    G = lin(N, W0); L = G.L; c = L / 2; a = 14.4; pb = 8.2
    pabellon(G, 0, 9.3, e0=1, cor=0); tramo(G, 9.3, c - a - pb, 7); pabellon(G, c - a - pb, c - a); pabellon(G, c + a, c + a + pb); tramo(G, c + a + pb, L - 9.3, 7); pabellon(G, L - 9.3, L, e1=1)
    for s in (c - a - pb / 2, c + a + pb / 2): gradas(G, s, 2.6, 4)
    b = 10.4; tramo(G, c - a, c - b, 1, r0=0, r1=0); tramo(G, c + b, c + a, 1, r0=0, r1=0); coronas(G, c - b, c + b, True, 5)
    f = 2.6; H = lin(G.l.p(c - b, -f), G.l.p(c + b, -f)); p = H.L / 5; cs = [p * (i + .5) for i in range(5)]
    H.rect('cal-sombra', 0, H.L, -3, ZE + .3, 0)
    for i, x in enumerate(cs):
        if i == 2:
            H.bloque('piedra-columna', x - 1.5, x + 1.5, ZP, 6.2, .15); H.vano('cal', x, ZP, 4.0, .95, .18, .5); H.rect('hierro', x - .6, x + .6, ZP, 3.7, .22)
            if cerca: H.anillo('cal', x, 4.0, .95, .25, .3, k=.5)
        else:
            H.rect('hierro', x - .95, x + .95, ZP, 3.6, .05)
            if cerca: H.rect('cal', x - 1.2, x + 1.2, 3.9, 4.95, .06); [H.rect('cal-sombra', x - .95 + j * .4, x - .75 + j * .4, 4.05, 4.85, .09) for j in range(5)]; largo(H, 'cal-verde', x - 1.3, x + 1.3, 5.2, 5.45, .3)
        H.vano('vidrio', x, 6.8, 8.5, 1.0, .05)
        if cerca:
            H.anillo('cal', x, 8.5, 1.0, .34, .2); largo(H, 'cal', x - 1.2, x + 1.2, 6.5, 6.8, .16); H.bloque('cal', x - .16, x + .16, 9.4, 10.1, .3)
            for j in (-.5, 0, .5): H.rect('hierro', x + j - .03, x + j + .03, 6.8, 9.3, .08)
            for z in (7.4, 8.1, 8.6): H.rect('hierro', x - 1, x + 1, z, z + .06, .08)
    M.cara('cal-sombra', [G.g(c - b, -f, ZE), G.g(c + b, -f, ZE), G.g(c + b, 0, ZE), G.g(c - b, 0, ZE)][::-1] if False else [G.g(c - b, -f, ZE), G.g(c + b, -f, ZE), G.g(c + b, 0, ZE), G.g(c - b, 0, ZE)])
    G.rect('cal', c - b, c + b, ZE, ZC, 0); M.prisma('cal-verde', G.l.caja(c - b, c + b, -f, .4), -3, ZP)
    for s, k in ((c - b, -1), (c + b, 1)): M.cara('cal', [G.g(s, -f, ZP), G.g(s, 0, ZP), G.g(s, 0, ZE), G.g(s, -f, ZE)][::k])
    for i in range(1, 5):
        for x in (-.62, .62): corintia(*G.l.p(c - b + 2 * b * i / 5 + x, -.45), ZP, ZE)
    gradas(G, c, 6.6, 6)
    # ---- fachada suroccidental: pabellón, nueve ejes y pórtico de dos columnas en la esquina del parque
    a1 = (-74.94, -76.23); S1 = lin(W0, a1); tramo(S1, 0, S1.L, 3, fino=False)
    S2 = lin((-73.9, -74.53), (-44.33, -92.88)); tramo(S2, 0, S2.L, 9)
    A, B, C, D = (-44.92, -93.8), (-42.05, -95.63), (-34.32, -101.0), (-31.78, -102.6); O = lin((-42.78, -96.81), (-34.85, -101.84)); ln = O.L
    W = lin((-44.33, -92.88), (-42.05, -95.63)); W.rect('cal', 0, W.L, -3, ZC, 0); W = lin(B, (-42.78, -96.81)); W.rect('cal', 0, W.L, -3, ZC, 0)
    pared(O, 'cal', 0, ln, -3, 10.2, [(ln / 2, 3.3, ZP, 10.19, 0)], 2.4, 'cal-sombra', 0); O.rect('cal', 0, ln, 10.2, ZC, 0); coronas(O, 0, ln, False, 0, 1, 1); fronton(O, ln / 2, ln / 2 - .3, 2.1)
    O.bloque('cal', .3, ln - .3, ZC - .05, 14.6, -.6, -4)
    O.rect('hierro', ln / 2 - .9, ln / 2 + .9, ZP, 4.4, -2.35); O.rect('vidrio', ln / 2 - .9, ln / 2 + .9, 6.2, 9.2, -2.35); O.bloque('cal', ln / 2 - 3.3, ln / 2 + 3.3, 5.3, 5.8, -1.0, -2.4)
    if cerca: baranda(O, 'cal', ln / 2 - 3.2, ln / 2 + 3.2, 5.8, 6.7, -1.0, .32, -1.2)
    for s in (ln / 2 - 2.7, ln / 2 + 2.7): corintia(*O.l.p(s, -.5), ZP, 10.2, .52)
    gradas(O, ln / 2, 3.0, 5)
    W = lin(C, D); W.rect('cal', 0, W.L, -3, ZC, 0); W = lin((-34.85, -101.84), C); W.rect('cal', 0, W.L, -3, ZC, 0)
    S3 = lin(D, (-23.64, -90.98)); tramo(S3, 0, S3.L, 3, fino=False)
    # ---- costado oriental y fachada posterior, sobrios
    X = [(-23.64, -90.98), (-41.76, -79.24), (1.6, -7.17), (6.19, -9.65), (8.64, -4.96), (10.24, -5.78)]
    for a, b in zip(X, X[1:]):
        W = lin(a, b); W.rect('cal', 0, W.L, -3, ZT, 0); W.rect('cal-verde', 0, W.L, -3, ZP, .1)
        if W.L > 8: W.ventanas('vidrio', 2, round(W.L / 4), 1.3, 2.4, 1.9, 4.9); largo(W, 'cal', 0, W.L, 11.8, 12.1, .4)
    Q = lin(X[-1], E); tramo(Q, 0, Q.L, 3, fino=False)
    hs = [h for h in P[657383]['huecos']]
    p = [tuple(q) for q in P[657383]['planta']][::-1]; tapa(M, 'zinc', p, ZC - .02, [[tuple(q) for q in h] for h in hs if abs(h[0][0] + 66.04) > .1])
    for h in hs:
        h = [tuple(q) for q in h]
        if abs(h[0][0] + 66.04) < .1: M.prisma('zinc', h, ZC - .1, 12.9); continue
        a = sum(h[i][0] * h[(i + 1) % 4][1] - h[(i + 1) % 4][0] * h[i][1] for i in range(4)); h = h if a < 0 else h[::-1]
        for i in range(4): W = lin(h[i], h[(i + 1) % 4]); W.rect('cal', 0, W.L, 0, ZC, 0); W.ventanas('vidrio', 2, round(W.L / 5), 1.3, 2.4, 1.6, 4.9)
        M.cara('cal-verde', [(*q, .05) for q in h[::-1]])
    return M
