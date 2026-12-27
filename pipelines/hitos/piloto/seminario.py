"""Seminario Mayor de San José. Neorrománico de ladrillo y teja: pabellón con hastial y roseta, alas largas, capilla y torre. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, area
from palacio_san_francisco import pared

PROCEDENCIA = ('MEDIDO: planta con frente de 57 m entre dos alas, pabellón de 8,4 m, ala occidental de 83 m y capilla de tres lóbulos, Catastro Bogotá (118860 a 118863, 118869 a 118872, 118946, 118947). '
               'DEDUCIDO: alturas, siete ejes de ventanas a cada lado del pabellón, hastial, roseta, arquillos, cornisas y las cuatro filas del ala occidental, por proporción con el ancho del pabellón en «2018 Bogotá El Chicó - Carrera 7 con calle 94 - Seminario Mayor.jpg» y «Seminario Mayor de San José (Seminario Mayor de Bogotá).jpg»; torre y cimborrio, por esas fotos y su sitio en la planta. '
               'SUPUESTO: puertas del primer piso del pabellón, tapadas por árboles; ala nororiental, muros de la capilla y todas las fachadas posteriores, sin foto; terreno plano.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 25.6, 'altura_tipo': 'deducida'}
HUELLAS = [118862, 118870, 118871, 118872, 118869, 118861, 118860, 118947, 118946, 118863]
FOTOS = ['File:2018 Bogotá El Chicó - Carrera 7 con calle 94 - Seminario Mayor.jpg', 'File:Seminario Mayor de San José (Seminario Mayor de Bogotá).jpg']
ORIGEN = (-74.0418, 4.6732)
COLORES = {'ladrillo': ((172, 108, 88), .9, 0), 'ladrillo-hondo': ((124, 68, 56), .9, 0), 'ladrillo-claro': ((198, 122, 88), .9, 0), 'cal': ((232, 218, 184), .85, 0), 'cal-blanca': ((228, 230, 230), .7, 0),
           'teja': ((184, 112, 82), .9, 0), 'teja-honda': ((140, 80, 60), .95, 0), 'vidrio': ((52, 62, 72), .2, 0), 'madera': ((92, 58, 40), .7, 0)}
P1, P2 = (0.6, 21.8), (-5.8, 16.3); PB = Muro(Malla('x'), P1, P2); PL = PB.L
cam = lambda s, d, z: (*PB.l.p(s, d), z)
CAMARAS = [(cam(PL / 2 + 42, 82, 3), cam(PL / 2 + 5, 0, 11), 66), (cam(PL / 2 + 36, 70, 52), cam(PL / 2 + 2, -14, 4), 30), (cam(PL / 2 + 9, 19, 1.7), cam(PL / 2 + 1.6, 0, 9.2), 24)]
SOL = -75
ZE, ZR = 12.6, 15.4                                    # alero y caballete


def hacer(cerca=True):
    M = Malla('seminario'); n = 8 if cerca else 5; lin = lambda a, b: Muro(M, a, b, n)

    def faldon(q, paso=.65):
        """Vertiente de teja: q[0] y q[1] son el alero, de izquierda a derecha de quien la mira; canales en la pendiente."""
        W = Muro(M, q[0][:2], q[1][:2]); u, v = W.l.u, W.l.n; loc = [((x - q[0][0]) * u[0] + (y - q[0][1]) * u[1], -(x - q[0][0]) * v[0] - (y - q[0][1]) * v[1], z) for x, y, z in q]; m = round((max(p[0] for p in loc) - min(p[0] for p in loc)) / paso); a = min(p[0] for p in loc)
        for t in range(2, len(q)):
            M.cara('teja', [q[0], q[t - 1], q[t]]); tr = (loc[0], loc[t - 1], loc[t])
            for i in range(1, m if cerca else 0):
                s = a + paso * i; ts = sorted((p[1] + (r[1] - p[1]) * f, p[2] + (r[2] - p[2]) * f) for p, r in zip(tr, tr[1:] + tr[:1]) if (p[0] - s) * (r[0] - s) < 0 for f in [(s - p[0]) / (r[0] - p[0])])
                if len(ts) > 1 and ts[-1][0] - ts[0][0] > .5: (t0, z0), (t1, z1) = ts[0], ts[-1]; M.cara('teja-honda', [W.g(s - .1, -t0, z0 + .04), W.g(s + .1, -t0, z0 + .04), W.g(s + .1, -t1, z1 + .04), W.g(s - .1, -t1, z1 + .04)])

    def arquillos(W, s0, s1, z, d, h=.42, w=.44, d0=0.0):
        """Friso lombardo: arquitos colgados; z puede ser función de s."""
        f = z if callable(z) else lambda s: z
        if not cerca:
            W.plano('ladrillo-hondo', [(s0, f(s0) - .1), (s1, f(s1) - .1), (s1, f(s1) + h), (s0, f(s0) + h)], d - .02); return
        k = max(1, round((s1 - s0) / w)); w = (s1 - s0) / k; r = w * .33
        for i in range(k):
            a, b = s0 + w * i, s0 + w * (i + 1); c = (a + b) / 2; zc = f(c); e = [(c - r, zc - .12), (c - r, zc + .06), (c - r * .5, zc + .06 + r * .8), (c + r * .5, zc + .06 + r * .8), (c + r, zc + .06), (c + r, zc - .12)]
            W.plano('ladrillo', [(a, zc - .12)] + e[:3] + [(c, f(c) + h), (a, f(a) + h)], d); W.plano('ladrillo', e[3:] + [(b, zc - .12), (b, f(b) + h), (c, f(c) + h), e[2]], d)
            for p, q in zip(e, e[1:]): M.cara('ladrillo-hondo', [W.g(p[0], d0, p[1]), W.g(q[0], d0, q[1]), W.g(q[0], d, q[1]), W.g(p[0], d, p[1])])
            for p, q in ((a, c - r), (c + r, b)): M.cara('ladrillo-hondo', [W.g(p, d0, zc - .12), W.g(q, d0, zc - .12), W.g(q, d, zc - .12), W.g(p, d, zc - .12)])

    def largo(W, m, s0, s1, z0, z1, d, d0=0.0):
        W.rect(m, s0, s1, z0, z1, d); M.cara(m, [W.g(s0, d0, z0), W.g(s1, d0, z0), W.g(s1, d, z0), W.g(s0, d, z0)]); M.cara(m, [W.g(s0, d, z1), W.g(s1, d, z1), W.g(s1, d0, z1), W.g(s0, d0, z1)])
        for s, k in ((s0, 1), (s1, -1)): M.cara(m, [W.g(s, d0, z0), W.g(s, d, z0), W.g(s, d, z1), W.g(s, d0, z1)][::k])

    def cornisa(W, s0, s1, ze, d=0.0, canal=True):
        """Dentículos, hiladas voladas y canal blanca."""
        largo(W, 'ladrillo-claro', s0, s1, ze - .42, ze - .3, d + .2, d) if cerca else W.rect('ladrillo-claro', s0, s1, ze - .42, ze - .3, d + .06); largo(W, 'ladrillo', s0 - .1, s1 + .1, ze - .12, ze, d + .4, d)
        if cerca:
            k = round((s1 - s0) / .4)
            for i in range(k): s = s0 + (s1 - s0) * (i + .5) / k; W.rect('ladrillo-claro', s - .1, s + .1, ze - .3, ze - .12, d + .3); M.cara('ladrillo-hondo', [W.g(s - .1, d, ze - .3), W.g(s + .1, d, ze - .3), W.g(s + .1, d + .3, ze - .3), W.g(s - .1, d + .3, ze - .3)])
        W.rect('ladrillo-hondo', s0, s1, ze - .3, ze - .12, d + .04)
        if canal: largo(W, 'cal-blanca', s0 - .4, s1 + .4, ze, ze + .13, d + .72, d)

    def reja(W, c, r, z0, zi, d, arco=1):
        """Ventana metálica clara de vidrios pequeños."""
        top = [(c + r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)] if arco else [(c + r, zi), (c - r, zi)]
        W.plano('vidrio', [(c - r, z0), (c + r, z0)] + top, d)
        if not cerca: return
        for x in (-.5, 0, .5): W.rect('cal-blanca', c + x * r - .022, c + x * r + .022, z0, zi, d + .04)
        for x in (-r, r - .06): W.rect('cal-blanca', c + x, c + x + .06, z0, zi, d + .05)
        for z in (z0, (z0 + zi) / 2, zi - .03): W.rect('cal-blanca', c - r, c + r, z, z + .06, d + .05)
        if arco:
            for t in (45, 90, 135): t = math.radians(t); a, b = math.cos(t), math.sin(t); W.plano('cal-blanca', [(c + .02 * b, zi - .02 * a), (c + r * a + .02 * b, zi + r * b - .02 * a), (c + r * a - .02 * b, zi + r * b + .02 * a), (c - .02 * b, zi + .02 * a)], d + .04)
            W.anillo('cal-blanca', c, zi, r * .5, .04, d + .05)

    def arquivolta(W, c, zi, r, d):
        if cerca: W.anillo('ladrillo-claro', c, zi, r + .02, .16, d + .07); W.anillo('ladrillo-hondo', c, zi, r + .2, .13, d + .12)
        else: W.anillo('ladrillo-hondo', c, zi, r + .02, .3, d + .05)

    def franja(W, s0, s1, tipo, d, filas):
        """Un eje del cuerpo principal: franja hundida con ventana de arco, paño de ladrillo claro y ventana media."""
        c = (s0 + s1) / 2; zb, zm0, zm1, zt0, zi = filas; r = .98 if tipo == 'B' else .74; p = .28; f = d - p + .03
        pared(W, 'ladrillo', s0, s1, 4.3 if zb > 4 else 2.9, ZE, [(c, r, zb, zi - (.22 if tipo == 'B' else 0), 1)], p, 'ladrillo-claro', d); arquivolta(W, c, zi - (.22 if tipo == 'B' else 0), r, d)
        if tipo == 'B':
            for x in (-.42, .42): reja(W, c + x, .28, zt0, zi - .35, f); reja(W, c + x, .28, zm0, zm1 - .28, f)
        else: reja(W, c, r - .05, zt0, zi, f); reja(W, c, r - .05, zm0, zm1, f, 0)
        for z in (zt0, zm0) if cerca else (): largo(W, 'ladrillo-hondo', c - r, c + r, z - .12, z, d + .06, d - p)

    MAIN = (5.3, 5.5, 7.3, 9.15, 10.35)

    def frente(W, s0, s1, tipos, d=0.0):
        w = (s1 - s0) / len(tipos)
        for i, t in enumerate(tipos):
            a, b = s0 + w * i, s0 + w * (i + 1); franja(W, a, b, t, d, MAIN); c = (a + b) / 2; arquillos(W, a + .28, b - .28, 11.55, d + .13, d0=d)
            pared(W, 'ladrillo', a, b, -3, 4.3, [(c - .68, .56, 1.3, 3.5, 0), (c + .68, .56, 1.3, 3.5, 0)] if cerca else [(c, 1.2, 1.3, 3.5, 0)], .22, 'vidrio', d)
            if cerca:
                for x in (-.68, .68): [W.rect('cal-blanca', c + x + y - .02, c + x + y + .02, 1.3, 3.5, d - .18) for y in (-.53, 0, .53)]; [W.rect('cal-blanca', c + x - .56, c + x + .56, z, z + .05, d - .17) for z in (1.3, 2.0, 2.75, 3.45)]
            for x in ([a, b] if i == len(tipos) - 1 else [a]): largo(W, 'ladrillo', max(s0, x - .28), min(s1, x + .28), 4.55, 11.97, d + .13, d)
        largo(W, 'ladrillo-claro', s0, s1, 4.3, 4.5, d + .16, d); W.rect('ladrillo-hondo', s0, s1, 11.97, ZE - .42, d + .02); W.rect('cal', s0, s1, -3, .35, d + .05); cornisa(W, s0, s1, ZE, d)

    # ---- cuerpo principal: tres ejes algo salientes junto al pabellón y cuatro más a cada lado
    TI = ['S', 'S', 'S', 'S', 'S', 'B', 'S']
    for W, ts, sa in ((lin((21.8, 35.4), (2.9, 19.2)), TI, 1), (lin((-3.5, 13.6), (-21.3, -1.7)), TI[::-1], 0)):
        k = W.L * 4 / 7 if sa else W.L * 3 / 7
        for a, b, t, d in ((0, k, ts[:4], 0), (k, W.L, ts[4:], .25)) if sa else ((0, k, ts[:3], .25), (k, W.L, ts[3:], 0)): frente(W, a, b, t, d)
        M.cara('ladrillo', [W.g(k, 0, -3), W.g(k, .25, -3), W.g(k, .25, ZE), W.g(k, 0, ZE)][::1 if sa else -1])

    # ---- pabellón
    F = lin(P1, P2); c = PL / 2; zp, za = 13.6, 16.1; rk = lambda s: zp + (za - zp) * (1 - abs(s - c) / c)
    vs = [(c + x, .72, 4.75, 10.4, 1) for x in (-2.3, 0, 2.3)]; pared(F, 'ladrillo', 0, PL, 4.5, 11.6, vs, .3, 'cal', 0); F.plano('ladrillo', [(0, 11.6), (PL, 11.6), (PL, zp), (c, za), (0, zp)], 0)
    for x in (-2.3, 0, 2.3):
        reja(F, c + x, .68, 9.1, 10.4, -.27); reja(F, c + x, .68, 5.4, 7.3, -.27, 0); arquivolta(F, c + x, 10.4, .72, 0); largo(F, 'cal-blanca', c + x - .72, c + x + .72, 8.98, 9.08, .04, -.3)
        if cerca: [W_.plano('ladrillo-hondo', [(s, 4.75), (s + .07, 4.75), (s + .07, 10.4), (s, 10.4)], .05) for W_ in (F,) for s in (c + x - .98, c + x + .91)]
    arquillos(F, .75, c, lambda s: rk(s) - 1.5, .16, .42, .5); arquillos(F, c, PL - .75, lambda s: rk(s) - 1.5, .16, .42, .5)
    for s0, s1 in ((0, .75), (PL - .75, PL)): largo(F, 'ladrillo', s0, s1, 4.7, zp - .6, .13)
    for sg in (-1, 1):                                 # cornisa inclinada con dentículos
        for e0, e1, m, d in ((.86, .6, 'ladrillo', .16), (.6, .48, 'ladrillo-claro', .24), (.2, 0, 'ladrillo', .42)):
            a, b = c + sg * (c + (.4 if d > .3 else 0)), c; q = [(a, rk(a) - e0), (b, za - e0), (b, za - e1), (a, rk(a) - e1)]; F.plano(m, q if sg < 0 else q[::-1], d); g = [F.g(a, 0, rk(a) - e0), F.g(b, 0, za - e0), F.g(b, d, za - e0), F.g(a, d, rk(a) - e0)]; M.cara(m, g if sg < 0 else g[::-1])
        F.plano('ladrillo-hondo', (lambda q: q if sg < 0 else q[::-1])([(c + sg * c, zp - .48), (c, za - .48), (c, za - .2), (c + sg * c, zp - .2)]), .05)
        for i in range(12 if cerca else 0): s = c + sg * (c * (i + .5) / 12); F.plano('ladrillo-claro', [(s - .1, rk(s) - .46), (s + .1, rk(s) - .46), (s + .1, rk(s) - .2), (s - .1, rk(s) - .2)], .34); M.cara('ladrillo-hondo', [F.g(s - .1, .05, rk(s) - .46), F.g(s + .1, .05, rk(s) - .46), F.g(s + .1, .34, rk(s) - .46), F.g(s - .1, .34, rk(s) - .46)])
    zo = 12.75; k = 20 if cerca else 10; cir = lambda x, z, r, k: [(x + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)]
    F.plano('cal', cir(c, zo, .66, k), .08); cerca and F.anillo('cal', c, zo, .56, .16, .16, 0, 2 * math.pi, 1)
    for i in range(8 if cerca else 0): t = math.pi * i / 4; u, v = math.cos(t), math.sin(t); F.plano('ladrillo-hondo', [(c + .16 * u, zo + .16 * v), (c + .34 * u + .1 * v, zo + .34 * v - .1 * u), (c + .5 * u, zo + .5 * v), (c + .34 * u - .1 * v, zo + .34 * v + .1 * u)], .11)
    F.plano('ladrillo-hondo', cir(c, zo, .08 if cerca else .3, 6), .11)
    pared(F, 'cal', -.06, PL + .06, -3, 4.3, [(c + x, .85, .15, 2.6, 1) for x in (-2.4, 0, 2.4)], .5, 'madera', .06); largo(F, 'cal', -.15, PL + .15, 4.3, 4.55, .3)
    if cerca: [F.rect('cal', c + x - .03, c + x + .03, .15, 3.4, -.41) for x in (-2.4, 0, 2.4)]
    PR = lambda s, d, z: F.g(s, d, z)
    for a, b, z, o in ((F.l.p(0, -9), P1, zp, 0), (P2, F.l.p(PL, -9), zp, 1)):
        W = lin(a, b); W.rect('ladrillo', 0, W.L, -3, z, 0); s0, s1 = (W.L - 3.6, W.L) if not o else (0, 3.6); arquillos(W, s0 + .2, s1 - .2, zp - 1.1, .13); cornisa(W, s0 if not o else 0, W.L if not o else W.L - 3.2, zp, 0, False); W.rect('cal', 0 if o else W.L - 4, 4 if o else W.L, -3, 4.3, .06)
    dv = 11.0; o = .45; ze = zp - .58 * o * (za - zp) / c / .58 + .1
    faldon([PR(PL + o, .55, ze)[:3], PR(PL + o, -dv + 1, ze), PR(c, -dv + 1, za + .1), PR(c, .55, za + .1)]); faldon([PR(-o, -dv + 1, ze), PR(-o, .55, ze), PR(c, .55, za + .1), PR(c, -dv + 1, za + .1)])
    for sg in (-1, 1): q = [(c + sg * (c + o), ze - .14), (c, za - .04), (c, za + .1), (c + sg * (c + o), ze)]; F.plano('teja-honda', q if sg < 0 else q[::-1], .55); g = [PR(c + sg * (c + o), 0, ze - .14), PR(c, 0, za - .04), PR(c, .55, za - .04), PR(c + sg * (c + o), .55, ze - .14)]; M.cara('ladrillo-hondo', g if sg < 0 else g[::-1])
    M.cara('ladrillo', [PR(PL, -dv + 1, zp - .2), PR(0, -dv + 1, zp - .2), PR(c, -dv + 1, za)])

    # ---- ala occidental de cuatro filas
    ALA = (3.4, 3.6, 5.3, 6.6, 7.75)

    def ala(W, m, s0=0, s1=None):
        """Fachada del ala: zócalo encalado, franjas con arco, imposta de arquillos y fila alta de ventanas."""
        s1 = s1 or W.L; w = (s1 - s0) / m; pared(W, 'cal', s0, s1, -3, 2.9, [(s0 + w * (i + .5), .62, .5, 1.75, .8) for i in range(m)], .2, 'vidrio', .04)
        for i in range(m):
            a, b = s0 + w * i, s0 + w * (i + 1); c = (a + b) / 2; zb, zm0, zm1, zt0, zi = ALA; r = .66
            pared(W, 'ladrillo', a, b, 2.9, 9.2, [(c, r, zb, zi, 1)], .25, 'ladrillo-claro', 0); arquivolta(W, c, zi, r, 0); reja(W, c, r - .04, zt0, zi, -.22); reja(W, c, r - .04, zm0, zm1, -.22, 0)
            pared(W, 'ladrillo', a, b, 9.2, ZE, [(c, .6, 9.45, 10.7, 1)], .2, 'ladrillo-claro', 0); reja(W, c, .57, 9.47, 10.7, -.17); arquillos(W, a + .22, b - .22, 8.68, .13, .36); arquillos(W, a + .22, b - .22, 11.65, .13)
            for x in ([a, b] if i == m - 1 else [a]): largo(W, 'ladrillo', max(s0, x - .22), min(s1, x + .22), 2.95, 12.0, .13)
        largo(W, 'ladrillo-hondo', s0, s1, 9.1, 9.28, .24); largo(W, 'cal', s0, s1, 2.8, 2.98, .16); W.rect('ladrillo-hondo', s0, s1, 12.05, ZE - .42, .02); cornisa(W, s0, s1, ZE)

    def sobria(a, b, ze=ZE, filas=3, z0=1.2, dz=3.9):
        """Fachada sin foto: muro, cornisa y ventanas lisas."""
        W = lin(a, b); W.rect('ladrillo', 0, W.L, -3, ze, 0); W.L > 4 and W.ventanas('vidrio', filas, max(1, round(W.L / 3.3)), 1.2, 1.9, z0, dz)
        if cerca: largo(W, 'ladrillo-claro', 0, W.L, ze - .4, ze - .15, .2)
        W.rect('ladrillo-hondo', 0, W.L, ze - .75, ze - .5, .04); return W
    ala(lin((-21.3, -1.7), (-34.2, 12.8)), 6)
    E = lin((-34.2, 12.8), (-43.3, 5.4)); ala(E, 1, 0, 2.35); ala(E, 1, E.L - 2.35, E.L); a, b = 2.35, E.L - 2.35; c = E.L / 2; ha = (b - a) / 2; ap = 11.35; rh = lambda s: 9.2 + (ap - 9.2) * (1 - abs(s - c) / ha)
    pared(E, 'cal', a, b, -3, 2.9, [(c + x, .62, .5, 1.75, .8) for x in (-2, 0, 2)], .2, 'vidrio', .04); pared(E, 'ladrillo', a, b, 2.9, 9.2, [(c + x, .62, 3.4, 7.75, 1) for x in (-2, 0, 2)], .25, 'cal', .13); E.rect('ladrillo', a, b, 9.2, ZE, 0); E.plano('ladrillo', [(a, 9.2), (b, 9.2), (c, ap)], .13)
    for x in (-2, 0, 2): reja(E, c + x, .58, 6.6, 7.75, -.09); reja(E, c + x, .58, 3.6, 5.3, -.09, 0); arquivolta(E, c + x, 7.75, .62, .13)
    for sg in (-1, 1):
        q = [(c + sg * (ha + .15), 9.1), (c, ap - .05), (c, ap + .18), (c + sg * (ha + .15), 9.32)]; E.plano('ladrillo-hondo', q if sg < 0 else q[::-1], .36); t = [E.g(c + sg * (ha + .15), 0, 9.32), E.g(c, 0, ap + .18), E.g(c, .36, ap + .18), E.g(c + sg * (ha + .15), .36, 9.32)]; M.cara('ladrillo-hondo', t[::-1] if sg < 0 else t); t = [E.g(c + sg * (ha + .15), 0, 9.1), E.g(c, 0, ap - .05), E.g(c, .36, ap - .05), E.g(c + sg * (ha + .15), .36, 9.1)]; M.cara('ladrillo-hondo', t if sg < 0 else t[::-1])
    arquillos(E, a + .3, c, lambda s: rh(s) - .95, .26, .4, .44, .13); arquillos(E, c, b - .3, lambda s: rh(s) - .95, .26, .4, .44, .13); E.plano('cal', cir(c, 9.75, .44, k), .19); E.plano('vidrio', cir(c, 9.75, .3, k), .22); arquillos(E, a + .2, b - .2, 11.65, .13); cornisa(E, a, b, ZE)
    for u, v in (((-43.3, 5.4), (-32.3, -7.1)), ((-32.3, -7.1), (-15.7, -26.0)), ((-15.7, -26.0), (-6.1, -37.0)), ((-6.1, -37.0), (-7.4, -38.1)), ((-7.4, -38.1), (9.7, -58.6)), ((9.7, -58.6), (19.7, -48.3)), ((19.7, -48.3), (12.0, -39.2)), ((12.0, -39.2), (-13.0, -11.1)), ((-13.0, -11.1), (10.5, 9.6)), ((18.6, 16.8), (30.1, 25.3)), ((30.1, 25.3), (39.1, 33.1)), ((39.1, 33.1), (26.0, 49.0)), ((26.0, 49.0), (18.3, 58.2)), ((18.3, 58.2), (9.1, 50.8)), ((9.1, 50.8), (16.7, 41.5)), ((16.7, 41.5), (21.8, 35.4))): sobria(u, v)
    M.prisma('ladrillo', [(-15.7, -26.0), (-16.8, -27.1), (-26.9, -15.5), (-25.8, -14.5)], -3, 3.6, 'teja')

    # ---- cubiertas de los tres brazos
    e = .75; zz = ZE + .1
    def fuera(a, b, s, d): return (*Muro(M, a, b).l.p(s, d), zz)
    N0, N1, S0, S1, J0, J1 = (-34.2, 12.8), (-43.3, 5.4), (19.7, -48.3), (9.7, -58.6), (-6.1, -37.0), (-7.4, -38.1); md = lambda p, q, z=ZR: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z)
    un = ((S0[0] - N0[0]) / math.dist(N0, S0), (S0[1] - N0[1]) / math.dist(N0, S0)); nn = (-un[1], un[0]); ex = lambda p, a, b, z=zz: (p[0] + un[0] * a + nn[0] * b, p[1] + un[1] * a + nn[1] * b, z)
    n0, n1, s0, s1 = ex(N0, -e, e), ex(N1, -e, -e), ex(S0, e, e), ex(S1, e, -e); m0, m1 = md(N0, N1), md(S0, S1); r0, r1 = ex(m0, 6, 0, ZR), ex(m1, -6.5, 0, ZR); j = 1 - .33; rj = tuple(r0[i] + (r1[i] - r0[i]) * .56 for i in range(3)); nj = tuple(n0[i] + (s0[i] - n0[i]) * .62 for i in range(3))
    faldon([s0, n0, r0, r1]); faldon([n0, n1, r0]); faldon([n1, ex(J0, 0, -e), rj, r0]); faldon([ex(J1, 0, -e), s1, r1, rj]); faldon([s1, s0, r1]); M.cara('teja', [ex(J0, 0, -e), ex(J1, 0, -e), rj])
    A0, A1, B0, B1 = (18.3, 58.2), (9.1, 50.8), (39.1, 33.1), (30.1, 25.3); vn = ((B0[0] - A0[0]) / math.dist(A0, B0), (B0[1] - A0[1]) / math.dist(A0, B0)); vm = (-vn[1], vn[0]); ey = lambda p, a, b, z=zz: (p[0] + vn[0] * a + vm[0] * b, p[1] + vn[1] * a + vm[1] * b, z)
    a0, a1, b0, b1 = ey(A0, -e, e), ey(A1, -e, -e), ey(B0, e, e), ey(B1, e, -e); q0, q1 = ey(md(A0, A1), 5.8, 0, ZR), ey(md(B0, B1), -5.8, 0, ZR)
    faldon([b0, a0, q0, q1]); faldon([a0, a1, q0]); faldon([a1, b1, q1, q0]); faldon([b1, b0, q1])
    fa, fb, ga, gb = (21.8, 35.4), (-21.3, -1.7), (30.1, 25.3), (-13.0, -11.1); X = Muro(M, fa, fb); Y = Muro(M, gb, ga); ca, cb = md(fa, ga), md(fb, gb); Z = Muro(M, ca[:2], cb[:2])
    faldon([(*X.l.p(0, e), zz), (*X.l.p(X.L, e), zz), (*Z.l.p(Z.L + 6, 0), ZR), (*Z.l.p(-5, 0), ZR)]); faldon([(*Y.l.p(0, e), zz), (*Y.l.p(Y.L, e), zz), (*Z.l.p(-5, 0), ZR), (*Z.l.p(Z.L + 6, 0), ZR)])
    for s in (6.0, 38.5, 50.0): p = Z.l.caja(s, s + 1.5, 1.5, 2.6); M.prisma('ladrillo', p, 13.5, 16.0); M.prisma('ladrillo-hondo', Z.l.caja(s - .1, s + 1.6, 1.4, 2.7), 15.8, 16.1, base=True)

    # ---- cuerpo oriental y su paso bajo
    for q, ze, zr in (([(49.3, 17.8), (72.8, 38.5), (79.7, 30.4), (57.3, 10.6), (59.8, 7.6), (51.1, 0.4), (41.9, 11.3)], 10.2, 12.8),):
        q = q if area(q) > 0 else q[::-1]; [sobria(q[i], q[(i + 1) % len(q)], ze, 3, .9, 3.1) for i in range(len(q))]; M.cara('ladrillo-hondo', [(*p, ze) for p in q])
        W = Muro(M, (72.8, 38.5), (45.6, 14.55)); g = lambda s, d: (*W.l.p(s, d), ze + .05); R = lambda s: (*W.l.p(s, -5.3), zr); l = W.L
        faldon([g(-.5, .5), g(l - .3, .5), R(l - 5.5), R(5)]); faldon([g(l - .3, -11.1), g(-.5, -11.1), R(5), R(l - 5.5)]); faldon([g(-.5, -11.1), g(-.5, .5), R(5)]); faldon([g(l - .3, .5), g(l - .3, -11.1), R(l - 5.5)])
        V = lin((45.0, 8.4), (52.2, 14.4)); M.cara('teja', [(41.5, 11.2, ze + .06), (51.0, -.2, ze + .06), (60.4, 7.6, ze + .06), (57.6, 11.0, ze + .06), (50.5, 18.2, ze + .06)])
    M.prisma('ladrillo', [(37.5, 31.7), (49.3, 17.8), (41.9, 11.3), (30.1, 25.3)], -3, 4.0, 'teja')

    # ---- capilla: nave, crucero con cimborrio, dos lóbulos y torre
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seminario-huella.json'))); D = D.get('piezas', D) if isinstance(D, dict) else D
    q = [tuple(p) for p in next(p for p in D if p['id'] == 118863)['planta']]; q = q if area(q) > 0 else q[::-1]; zn = 11.4
    for u, v in zip(q, q[1:] + q[:1]):
        if math.dist(u, v) < .05: continue
        W = lin(u, v); W.rect('ladrillo', 0, W.L, -3, zn, 0); cerca and largo(W, 'ladrillo-claro', 0, W.L, zn - .35, zn - .1, .2); W.rect('ladrillo-hondo', 0, W.L, zn - .75, zn - .45, .04)
        if W.L > 6: [W.vano('vidrio', W.L * (i + .5) / round(W.L / 3.4), 5.0, 8.2, .6, .04) for i in range(round(W.L / 3.4))]
    M.cara('teja', [(*p, zn) for p in q]); cc = (30.9, -5.6); ax = (.663, -.749); pe = (.749, .663); T = lambda t, w, z: (cc[0] + ax[0] * t + pe[0] * w, cc[1] + ax[1] * t + pe[1] * w, z)
    faldon([T(-4, 6.0, zn + .1), T(-25.5, 6.0, zn + .1), T(-25.5, 0, 14.6), T(-4, 0, 14.6)]); faldon([T(-25.5, -6.0, zn + .1), T(-4, -6.0, zn + .1), T(-4, 0, 14.6), T(-25.5, 0, 14.6)])
    for (x, y) in ((37.2, 0.0), (36.4, -12.3)):         # medios conos de los lóbulos
        ang = math.atan2(y - cc[1], x - cc[0]); m = 10 if cerca else 6; R = 6.0; L_ = [(x + R * math.cos(ang + math.pi * (i / m - .5)), y + R * math.sin(ang + math.pi * (i / m - .5)), zn + .1) for i in range(m + 1)]; v = (x - 2.5 * math.cos(ang), y - 2.5 * math.sin(ang), 15.0)
        for i in range(m): M.cara('teja', [L_[i], L_[i + 1], v])
        for p, w in ((L_[0], 1), (L_[-1], -1)): b_ = (p[0] - 5 * math.cos(ang), p[1] - 5 * math.sin(ang), p[2]); M.cara('teja', [b_, p, v][::w])
    R = 5.9; o = math.atan2(ax[1], ax[0]) + math.pi / 8; oc = lambda r, i: (cc[0] + r * math.cos(o + math.pi * i / 4), cc[1] + r * math.sin(o + math.pi * i / 4))
    for i in range(8):
        W = lin(oc(R, i), oc(R, i + 1)); W.rect('ladrillo', 0, W.L, 10, 17.0, 0); W.vano('vidrio', W.L / 2, 14.4, 15.4, .5, .04); arquillos(W, .2, W.L - .2, 16.1, .13); cornisa(W, 0, W.L, 17.0, 0, False)
        faldon([(*oc(R + .7, i), 17.0), (*oc(R + .7, i + 1), 17.0), (*cc, 21.0)], .7)
        if cerca: u = oc(R + .7, i); W = Muro(M, u, cc); M.cara('teja', [W.g(0, .14, 17.08), W.g(W.L, .02, 21.1), W.g(W.L, -.02, 21.1), W.g(0, -.14, 17.08)][::1])
    # torre
    tq = [(18.9, -7.3), (22.0, -4.5)]; W0 = Muro(M, (24.6, -7.0), (21.9, -3.9)); tw = 4.3; t0 = (18.75, -7.35); tu = (.749, .663); tv = (.663, -.749)
    tp = [t0, (t0[0] + tv[0] * tw, t0[1] + tv[1] * tw), (t0[0] + tv[0] * tw + tu[0] * tw, t0[1] + tv[1] * tw + tu[1] * tw), (t0[0] + tu[0] * tw, t0[1] + tu[1] * tw)]; zt = 24.2
    for i in range(4):
        W = lin(tp[i], tp[(i + 1) % 4]); c = tw / 2; W.rect('ladrillo', 0, tw, -3, 19.6, 0); pared(W, 'ladrillo', 0, tw, 19.6, zt, [(c + x, .37, 20.0, 22.0, 1) for x in (-1.0, 0, 1.0)], .45, 'vidrio', 0)
        largo(W, 'ladrillo-claro', .5, tw - .5, 19.65, 19.85, .16); arquillos(W, .55, tw - .55, 22.75, .12, .4, .4); W.rect('ladrillo-hondo', .5, tw - .5, 18.6, 18.8, .04); cornisa(W, 0, tw, zt, 0, False)
        for s in (0, tw - .5): largo(W, 'ladrillo', s, s + .5, 12, 23.2, .12)
        cx, cy = (tp[0][0] + tp[2][0]) / 2, (tp[0][1] + tp[2][1]) / 2; f = lambda p: (cx + (p[0] - cx) * 1.3, cy + (p[1] - cy) * 1.3, zt); faldon([f(tp[i]), f(tp[(i + 1) % 4]), (cx, cy, 25.6)], .5); M.cara('ladrillo-hondo', [f(tp[(i + 1) % 4]), f(tp[i]), (cx, cy, zt)])
    return M
