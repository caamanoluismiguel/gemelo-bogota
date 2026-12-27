"""Teatro Faenza. Planta: Catastro. Fachada modernista: medida en fotos de Commons con el ancho de 18,65 m de Catastro
(proporción corregida por perspectiva en la foto oblicua y tomada directo en la frontal)."""
import json, math, os
from piezas import Malla, Muro, Marco, dos_aguas, limpia, muros
from palacio_san_francisco import pared

PROCEDENCIA = ('MEDIDO: planta del cuerpo de fachada y de la sala, Catastro Bogotá (610168, 610218, 610217). '
               'DEDUCIDO: arco, vanos, ático y remates, por proporción con los 18,65 m de frente en "Teatro Faenza 1", "Fachada del Teatro Faenza en Bogotá" y "El teatro Faenza en restructuracción" (Commons). '
               'SUPUESTO: tejados, costados y fondo de la sala, y el remate de la esquina occidental, tomado igual al oriental.')
HUELLAS = [610168, 610218, 610217]
FOTOS = ['Teatro Faenza 1.jpg', 'Fachada del Teatro Faenza en Bogotá.jpg', 'El teatro Faenza en restructuracción - panoramio.jpg', 'Teatro Faenza bajo el cielo gris.JPG', 'Art Nouveau.JPG']
ORIGEN = (-74.06948, 4.60749)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 12.6, 'altura_tipo': 'deducida'}
COLORES = {'cemento': ((204, 198, 180), .9, 0), 'gris': ((128, 126, 114), .9, 0), 'ladrillo': ((150, 86, 72), .95, 0), 'crema': ((226, 214, 172), .85, 0), 'madera': ((116, 62, 40), .6, 0),
           'vidrio': ((44, 50, 56), .2, .1), 'letra': ((240, 240, 236), .7, 0), 'teja': ((140, 104, 88), .95, 0), 'muro': ((206, 202, 190), .95, 0)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'faenza-huella.json')))['piezas']}
A, B = (-28.84, 5.73), (-12.75, -3.7)
_g = math.atan2(B[1] - A[1], B[0] - A[0]); m = Marco((A[0] + B[0]) / 2, (A[1] + B[1]) / 2, math.degrees(_g))      # u = 0 en el eje de la fachada, v hacia adentro
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(15.5, -14.5, 1.6), cam(.2, 0, 5.6), 24), (cam(20, -34, 32), cam(0, 14, 3), 32), (cam(0, -14.5, 1.7), cam(0, 0, 5.7), 27)]
SOL = 5
ZC, R, RI = 3.75, 4.28, 3.45                 # centro y radios del gran arco de herradura


def hacer(cerca=True):
    M = Malla('faenza')
    n = 24 if cerca else 8; F = Muro(M, A, B, 10 if cerca else 3); X = F.L / 2
    pt = lambda x, z: (X + x, z)

    def lam(mat, pts, d1, d0):               # lámina con canto; pts en sentido antihorario
        F.plano(mat, pts, d1)
        for a, b in zip(pts, pts[1:] + pts[:1]): M.cara(mat, [F.g(a[0], d1, a[1]), F.g(a[0], d0, a[1]), F.g(b[0], d0, b[1]), F.g(b[0], d1, b[1])])

    def franja(mat, E, I, d):                # moldura entre dos líneas (exterior, interior) de derecha a izquierda
        for a, b, c, e in zip(E, E[1:], I[1:], I):
            F.plano(mat, [e, a, b, c], d)
            M.cara(mat, [F.g(a[0], d, a[1]), F.g(a[0], 0, a[1]), F.g(b[0], 0, b[1]), F.g(b[0], d, b[1])])
            M.cara(mat, [F.g(c[0], d, c[1]), F.g(c[0], -.35, c[1]), F.g(e[0], -.35, e[1]), F.g(e[0], d, e[1])])

    arco = lambda r: [pt(r * math.cos(math.pi * i / n), ZC + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    espejo = lambda q: [(2 * X - x, z) for x, z in q[::-1]]

    def linea(w):                            # w = 0 borde exterior (abre al pie), w = 1 borde interior (sigue el círculo)
        r = R + (RI - R) * w; t0 = math.asin((1.0 - ZC) / RI); pie = []
        for (x, z), k in zip(((4.3, 1.0), (4.04, 1.4), (3.97, 1.9), (4.1, 2.75)), (1, .8, .6, .3)):
            c = (RI * math.cos(t0 * k), ZC + RI * math.sin(t0 * k)); pie.append(pt(x + (c[0] - x) * w, z + (c[1] - z) * w))
        return pie + arco(r) + espejo(pie)
    # Paño de ladrillo con la gran herradura abierta, y muro de cemento alrededor
    L_ = [linea(w) for w in (0, .24, .74, 1)]
    ne = 14 if cerca else 7
    ceja = [pt(6.65 * math.cos(math.pi * i / ne), 6.4 + 2.3 * abs(math.sin(math.pi * i / ne)) ** .85) for i in range(ne + 1)]
    medio = [(a[0] * .5 + b[0] * .5, a[1] * .5 + b[1] * .5) for a, b in zip(L_[1], L_[2])]
    lad = lambda s0, s1: [(s0, 1.0), (s1, 1.0)]
    F.plano('ladrillo', [pt(-6.65, 1.0), *medio[::-1], pt(6.65, 1.0), *ceja], 0)
    sil = [pt(9.325, 8.7), pt(7.7, 8.65), pt(6.5, 8.35), pt(5.2, 8.7), pt(2.55, 9.75), pt(2.55, 11.1), pt(2.05, 11.1), pt(1.9, 10.85), pt(0, 11.4)]
    sil = sil + espejo(sil[:-1])
    F.plano('cemento', [*ceja[::-1], pt(9.325, 6.4), *sil, pt(-9.325, 6.4)], 0)
    for s in (0, F.L): c = [F.g(s, d, z) for d, z in ((0, 6.4), (0, 8.7), (-.5, 8.7), (-.5, 6.4))]; M.cara('cemento', c if s == 0 else c[::-1])
    F.M.cara('muro', [F.g(s, -.5, z) for s, z in [pt(-9.325, 7.5), *sil[::-1], pt(9.325, 7.5)]])
    for a, b in zip(sil, sil[1:]):           # albardilla gris
        h = .32
        F.plano('gris', [(b[0], b[1] - h), (a[0], a[1] - h), a, b], .3)
        M.cara('gris', [F.g(a[0], .3, a[1]), F.g(a[0], -.55, a[1]), F.g(b[0], -.55, b[1]), F.g(b[0], .3, b[1])])
        M.cara('gris', [F.g(b[0], .3, b[1] - h), F.g(b[0], 0, b[1] - h), F.g(a[0], 0, a[1] - h), F.g(a[0], .3, a[1] - h)])
    if cerca:                                # filete del borde del ladrillo
        q = [(X + (x - X) * 1.025, 6.4 + (z - 6.4) * 1.07) for x, z in ceja]
        for a, b, c, e in zip(q, q[1:], ceja[1:], ceja): F.plano('gris', [e, a, b, c], .05)
    franja('gris', L_[0], L_[1], .26); franja('crema', L_[1], L_[2], .12); franja('gris', L_[2], L_[3], .3)
    disco = lambda mat, x, z, r, d, k: F.plano(mat, [pt(x + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)], d)
    for g in (-1, 1):                        # rosetones del pie
        if cerca:
            F.anillo('gris', X + g * 3.42, 1.55, .27, .12, .2, 0, 2 * math.pi); disco('crema', g * 3.42, 1.55, .16, .2, 10)
            F.anillo('gris', X + g * 3.5, 2.2, .12, .06, .17, 0, 2 * math.pi)
    for i in range(33) if cerca else ():     # cuentas de la franja
        t = -.28 + (math.pi + .56) * i / 32; r = (R + RI) / 2 + .02; disco('gris', r * math.cos(t), ZC + r * math.sin(t), .13, .15, 8)
    # Dentro del arco: vidrio al fondo, pilares, dinteles y puerta
    F.plano('vidrio', [q for q in L_[3][::-1]], -.35)
    for g in (-1, 1):
        s = X + g * 1.74; F.bloque('cemento', s - .3, s + .3, -.2, 6.1, .12, -.35)
        F.bloque('gris', s - .36, s + .36, 6.1, 6.4, .3, -.35)
        for e in (-1, 1) if cerca else (): F.bloque('gris', s + e * .27 - .06, s + e * .27 + .06, 1.0, 6.1, .18)
        if cerca: lam('gris', [(s, 4.7), (s + .16, 5.4), (s + .2, 6.1), (s - .2, 6.1), (s - .16, 5.4)], .3, .1)
        for a, b, z0, z1, d in ((1.4, 3.42, 3.75, 4.35, .0), (1.4, 3.44, 3.5, 3.75, .14)):      # dintel lateral
            F.bloque('cemento' if d == 0 else 'gris', X + min(g * a, g * b), X + max(g * a, g * b), z0, z1, d, -.35)
        F.bloque('cemento', X + g * .72 - .1, X + g * .72 + .1, 4.35, 6.85, -.1, -.35)
    F.bloque('cemento', X - 1.44, X + 1.44, 3.75, 4.35, .0, -.35); F.bloque('gris', X - 1.43, X + 1.43, 3.45, 3.75, .1, -.35)
    F.bloque('cemento', X - 1.44, X + 1.44, 5.95, 6.12, -.12, -.35)
    k = 10 if cerca else 5; t1 = math.acos(2.04 / RI)
    vano = [pt(1.44 * math.cos(math.pi * i / k), 6.35 + .55 * math.sin(math.pi * i / k)) for i in range(k + 1)]
    alto = [pt(RI * math.cos(t1 + (math.pi - 2 * t1) * i / k), ZC + RI * math.sin(t1 + (math.pi - 2 * t1) * i / k)) for i in range(k + 1)]
    F.plano('cemento', [*vano[::-1], pt(1.44, 6.35), pt(2.04, 6.35), *alto, pt(-2.04, 6.35)][1:], -.02)
    for a, b, c, e in zip([(X + (x - X) * 1.36, 6.35 + (z - 6.35) * 1.62) for x, z in vano], [(X + (x - X) * 1.36, 6.35 + (z - 6.35) * 1.62) for x, z in vano][1:], vano[1:], vano):
        F.plano('crema', [e, a, b, c], .1); M.cara('gris', [F.g(c[0], .1, c[1]), F.g(c[0], -.35, c[1]), F.g(e[0], -.35, e[1]), F.g(e[0], .1, e[1])]); M.cara('gris', [F.g(a[0], .1, a[1]), F.g(a[0], -.03, a[1]), F.g(b[0], -.03, b[1]), F.g(b[0], .1, b[1])])
    F.plano('madera', [pt(-1.42, -.2), pt(1.42, -.2), pt(1.42, 3.0), pt(1.0, 3.45), pt(-1.0, 3.45), pt(-1.42, 3.0)], -.28)
    for i in range(6): s = X - 1.17 + i * .468; F.rect('vidrio', s - .13, s + .13, .95, 2.45, -.24); cerca and F.rect('vidrio', s - .15, s + .15, 2.72, 3.1, -.24)
    if cerca:                                # carpintería
        for s in (-3.0, -2.55, -1.08, -.36, 0, .36, 1.08, 2.55, 3.0): h = min(ZC + math.sqrt(RI ** 2 - s ** 2) - .05, 6.8 if abs(s) < 1.4 else 9); F.rect('madera', X + s - .025, X + s + .025, 4.35, h, -.3)
        for z in (4.7, 5.5): F.rect('madera', X - 3.0, X + 3.0, z, z + .05, -.29)
        for g in (-1, 1):
            v = lambda r, a: (g * (2.06 + r * math.cos(a)), 1.02 + r * math.sin(a)); ok = lambda *q: all(math.hypot(x, z - ZC) < RI - .06 and z < 3.5 for x, z in q)
            for r in (1.0, 1.25):            # reja en abanico
                for i in range(12):
                    q = [v(r, .13 * i), v(r + .05, .13 * i), v(r + .05, .13 * (i + 1)), v(r, .13 * (i + 1))]; ok(*q) and F.plano('gris', [pt(*p) for p in q][::g], -.31)
            for i in range(12):
                a = .1 + .125 * i; r = max([k * .05 for k in range(60) if ok(v(k * .05, a))] or [0])
                if r > .2: F.plano('gris', [pt(*p) for p in (v(.1, a), v(r, a - .012), v(r, a + .012))][::g], -.32)
    lam('gris', [pt(-.24, 7.1), pt(.24, 7.1), pt(.36, 7.85), pt(-.36, 7.85)], .55, .1); cerca and F.bloque('gris', X - .38, X + .38, 7.95, 8.55, .3)
    if cerca:
        for g in (-1, 1): F.anillo('gris', X + g * .62, 8.05, .1, .12, .2, 0, 2 * math.pi)
    # Tablero con el nombre
    lam('gris', [pt(-1.75, 8.95), pt(1.75, 8.95), pt(1.75, 10.15), pt(1.3, 10.3), pt(0, 10.65), pt(-1.3, 10.3), pt(-1.75, 10.15)], .14, 0)
    F.plano('crema', [pt(-1.6, 9.07), pt(1.6, 9.07), pt(1.6, 10.03), pt(0, 10.5), pt(-1.6, 10.03)], .17)
    T = {'F': ((0, 0, 0, 1), (0, 1, .8, 1), (0, .55, .6, .55)), 'A': ((0, 0, .45, 1), (.45, 1, .9, 0), (.2, .32, .7, .32)), 'E': ((0, 0, 0, 1), (0, 1, .8, 1), (0, .52, .65, .52), (0, 0, .8, 0)),
         'N': ((0, 0, 0, 1), (0, 1, .8, 0), (.8, 0, .8, 1)), 'Z': ((0, 1, .8, 1), (.8, 1, 0, 0), (0, 0, .8, 0))}
    for i, l in enumerate('FAENZA') if cerca else ():
        h = .72 - abs(i - 2.5) * .05; x0 = X - 1.32 + i * .455
        for a, b, c, e in T[l]:
            p, q = (x0 + a * .4, 9.3 + b * h), (x0 + c * .4, 9.3 + e * h); D = math.dist(p, q); nx, nz = -(q[1] - p[1]) / D * .045, (q[0] - p[0]) / D * .045
            F.plano('letra', [(p[0] - nx, p[1] - nz), (q[0] - nx, q[1] - nz), (q[0] + nx, q[1] + nz), (p[0] + nx, p[1] + nz)], .22)

    def palmeta(x, z, h):                    # remate en abanico
        F.bloque('gris', X + x - h * .42, X + x + h * .42, z - .1, z + h * .22, .25, -.45)
        for a, r in ((-1.0, .62), (-.5, .82), (.5, .82), (1.0, .62), (0, 1.0)) if cerca else ((-.75, .75), (.75, .75), (0, 1.0)):
            c, s = math.cos(a), math.sin(a); q = lambda u, v: (X + x + (v * s + u * c) * h, z + h * .12 + (v * c - u * s) * h * .9)
            lam('gris', [q(-.05, 0), q(.05, 0), q(.13, r * .8), q(0, r), q(-.13, r * .8)], .2 if a else .3, -.25)
    palmeta(0, 11.4, 1.15); palmeta(8.3, 8.7, 1.55); palmeta(-8.3, 8.7, 1.55)
    # Ventanas altas y bajas en el ladrillo; pabellones con puerta en arco y óculo
    for g in (-1, 1):
        c = X + g * 5.45
        for z0, z1 in ((.95, 3.25), (4.0, 5.95)): F.rect('vidrio', c - .45, c + .45, z0, z1, .04)
        for e in (-1, 1):
            F.bloque('gris', c + e * .58 - .13, c + e * .58 + .13, .95, 5.95, .2); cerca and lam('gris', [(c + e * .72, 5.95), (c + e * .45, 6.4), (c + e * .2, 6.4), (c + e * .45, 5.95)][::e], .2, 0)
        F.bloque('gris', c - .5, c + .5, 6.15, 6.42, .2); F.bloque('cemento', c - .45, c + .45, 3.25, 4.0, .12)
        F.rect('madera', c - .45, c + .45, .95, 1.45, .08)
        if cerca:
            for s in (-.42, -.15, .15, .42): F.rect('madera', c + s - .035, c + s + .035, .95, 3.25, .07); F.rect('madera', c + s - .025, c + s + .025, 4.0, 6.1, .07)
            F.rect('madera', c - .45, c + .45, 2.6, 2.75, .08); F.rect('madera', c - .45, c + .45, 4.4, 4.46, .08)
        c = X + g * 7.98; s0, s1 = (0, X - 6.65) if g < 0 else (X + 6.65, F.L)
        pared(F, 'cemento', s0, s1, -3, 6.4, [(c, .55, -.2, 2.65, 1)], .3, 'madera'); F.anillo('gris', c, 2.65, .55, .22, .2)
        for e in (-1, 1): F.bloque('gris', c + e * .66 - .11, c + e * .66 + .11, 1.0, 2.65, .2); F.rect('vidrio', c + e * .24 - .15, c + e * .24 + .15, .8, 2.35, -.25)
        F.plano('vidrio', [(c + .46 * math.cos(math.pi * i / 8), 2.65 + .46 * math.sin(math.pi * i / 8)) for i in range(9)], -.25)
        disco('madera', g * 7.98, 5.0, .55, .05, 16 if cerca else 6); F.anillo('gris', c, 5.0, .52, .28, .26, 0, 2 * math.pi)
        if cerca:
            for i in range(-1, 2): F.rect('vidrio', c + i * .3 - .1, c + i * .3 + .1, 4.68, 5.32, .08)
            F.bloque('gris', c - .16, c + .16, 5.6, 6.1, .32)
            for e in (-1, 1): F.bloque('gris', c + e * .85 - .16, c + e * .85 + .16, 4.8, 5.15, .3)
            F.bloque('gris', c - .05, c + .05, 3.6, 4.0, .35); lam('letra', [(c + .16 * math.cos(math.pi * i / 4), 4.15 + .16 * math.sin(math.pi * i / 4)) for i in range(8)], .45, .2)
        F.bloque('gris', s0 - (0 if g < 0 else .12), s1 + (.12 if g < 0 else .3), 6.3, 6.62, .4); cerca and F.bloque('gris', s0, s1, 6.1, 6.3, .2)
        for a, b in ((s0, c - .8), (c + .8, s1)): F.bloque('cemento', a, b, -3, .85, .16); F.bloque('gris', a, b, .85, 1.02, .26)      # zócalo
        a, b = sorted((X + g * 1.44, X + g * 6.65)); F.bloque('cemento', a, b, -3, .8, .2); F.bloque('gris', a, b, .8, 1.02, .34)
    F.bloque('gris', X - 1.44, X + 1.44, -3, .12, .3, -.35)
    # Volumen del cuerpo de fachada y de la sala
    pl = limpia(P[610168])
    for W in muros(M, pl):
        if W.L > 18 and abs(m.inv(*W.l.a)[1]) < .5: continue
        W.rect('muro' if W.L > 10 else 'cemento', 0, W.L, -3, 8.35, 0)
        if W.L < 10: W.bloque('gris', 0, W.L, 6.3, 6.6, .3); W.bloque('gris', 0, W.L, 8.1, 8.45, .3); [W.rect('vidrio', W.L * .55, W.L * .55 + .6, a, b, .04) for a, b in ((1.4, 3.6), (4.0, 5.8))]
    M.cara('teja', [(*p, 8.0) for p in pl])
    M.prisma('muro', limpia(P[610218]), -3, 7.5, 'teja'); M.prisma('muro', limpia(P[610217]), -3, 7.0, 'teja')
    q = [m.inv(*p) for p in P[610218]]; u0, u1, v0, v1 = min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)
    dos_aguas(M, 'teja', m, u0 + .1, u1 - .1, v0 + .1, v1 - .1, 7.5, 2.4, 'muro', 'v')
    return M
