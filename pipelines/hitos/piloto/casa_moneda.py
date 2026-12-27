"""Casa de Moneda y Museo Botero, calle 11. Planta: Catastro. Fachadas contadas en fotos de Commons y Radio Nacional.
Las piezas coloniales (techo, reticula, reja, balcon, arqueria) las usan también otros hitos del centro."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, columna
from palacio_san_francisco import pared

PROCEDENCIA = ('MEDIDO: planta y patios de las dos casas, Catastro Bogotá (606932 Casa de Moneda, 607137 Museo Botero). '
               'DEDUCIDO: Museo Botero, cinco ventanas a cada lado de una portada de piedra de 9,3 m, alturas con la puerta como regla en "2019 Bogotá - Entrada del Museo Botero" y "Fachada del Museo Botero, cl 11 con kr 4"; patio de cinco arcos por lado en "Museo Botero, Bogota (50077504732)"; '
               'Casa de Moneda, vanos, portada y balcón por perspectiva de la foto de la esquina en radionacional.co/cultura/20-datos-del-museo-casa-de-moneda; pendiente de la calle, cerca de 5 %, en las mismas fotos. '
               'SUPUESTO: tramo oriental de la Casa de Moneda (segundo balcón y ventanas), su patio, cubiertas que no se ven, cuerpos del fondo y jardín simplificado.')
HUELLAS = [606932, 607137]
FOTOS = ['File:2019 Bogotá - Entrada del Museo Botero.jpg', 'File:Fachada del Museo Botero, cl 11 con kr 4 Bogota.JPG', 'File:Museo Botero, Bogota (50077504732).jpg', 'File:Patio Museo Botero Bogota.JPG', 'File:Museobotero.JPG']
ORIGEN = (-74.07337, 4.59683)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 13.6, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((240, 238, 232), .95, 0), 'piedra': ((216, 188, 134), .9, 0), 'piedra-clara': ((226, 208, 170), .9, 0), 'teja': ((172, 98, 66), .95, 0), 'madera': ((46, 38, 38), .8, 0),
           'vidrio': ((40, 44, 50), .25, 0), 'hierro': ((26, 26, 28), .5, .5), 'cubierta': ((168, 160, 150), .95, 0), 'seto': ((86, 112, 48), .95, 0), 'flor': ((122, 40, 52), .95, 0)}
m = Marco(0, 0, -32)                                    # u hacia el oriente por la calle 11, v hacia la calle
c3 = lambda u, v, z: (*m(u, v), z)
DZ = 2.6                                                # la entrada del Botero queda más arriba en la calle
CAMARAS = [(c3(-47, 27.5, 1.2), c3(-26, 10, 4.6), 30), (c3(-34, 66, 48), c3(4, -6, 2), 34), (c3(51.5, 23.5, 4.6), c3(28, 12, 6.0), 26)]
SOL = 165


# ---- piezas coloniales, con (u, v) de un Marco ----
def faldon(M, k, p, mat='teja', bajo='cal', g=.16):
    """Agua de teja: cara de arriba, cara de abajo y borde. p = [(u, v, z)] en cualquier orden."""
    q = [(*k(u, v), z) for u, v, z in p]
    if sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q))) < 0: q = q[::-1]
    b = [(x, y, z - g) for x, y, z in q]
    M.cara(mat, q); M.cara(bajo, b[::-1])
    for i in range(len(q)): j = (i + 1) % len(q); M.cara(mat, [b[i], b[j], q[j], q[i]])


def techo(M, k, u0, u1, v0, v1, z, pend=.4, e=.7, k0=1, k1=1, mat='teja', bajo='cal', hastial='cal'):
    """Cubierta de un cuerpo rectangular; z = alto del muro. k0, k1: 1 faldón en la punta, 0 hastial. Devuelve el alto de la cumbrera."""
    lu = u1 - u0 >= v1 - v0; f = (lambda s, t, h: (s, t, h)) if lu else (lambda s, t, h: (t, s, h))
    a0, a1, b0, b1 = (u0, u1, v0, v1) if lu else (v0, v1, u0, u1)
    c = (b0 + b1) / 2; r = (b1 - b0) / 2; zc = z + r * pend; zb = z - e * pend; ca = a0 + r if k0 else a0 - e * .4; cb = a1 - r if k1 else a1 + e * .4
    x0 = a0 - e if k0 else ca; x1 = a1 + e if k1 else cb
    A, B, C, D, E, F = f(x0, b0 - e, zb), f(x1, b0 - e, zb), f(x1, b1 + e, zb), f(x0, b1 + e, zb), f(ca, c, zc), f(cb, c, zc)
    faldon(M, k, [A, B, F, E], mat, bajo); faldon(M, k, [C, D, E, F], mat, bajo)
    for q, p, s in ((k0, [D, A, E], a0), (k1, [B, C, F], a1)):
        if q: faldon(M, k, p, mat, bajo)
        else:
            t = [(*k(*f(s, y, h)[:2]), h) for y, h in ((b0, z - .1), (b1, z - .1), (c, zc - .1))]; M.cara(hastial, t); M.cara(hastial, t[::-1])
    return zc


def canes(W, mat, z, vuelo, paso=.62, s0=0.0, s1=None, pend=.4, alto=.17):
    """Cabezas de viga bajo el alero."""
    s1 = W.L if s1 is None else s1; n = max(1, round((s1 - s0) / paso))
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n; a, b = z - .17, z - vuelo * pend - .17; g = W.g
        for d in (-.05, .05):
            q = [g(s + d, 0, a - alto), g(s + d, vuelo, b - alto * .55), g(s + d, vuelo, b), g(s + d, 0, a)]; W.M.cara(mat, q if d < 0 else q[::-1])
        W.M.cara(mat, [g(s - .05, vuelo, b - alto * .55), g(s + .05, vuelo, b - alto * .55), g(s + .05, vuelo, b), g(s - .05, vuelo, b)])
        W.M.cara(mat, [g(s - .05, 0, a - alto), g(s + .05, 0, a - alto), g(s + .05, vuelo, b - alto * .55), g(s - .05, vuelo, b - alto * .55)])


def cobijas(W, mat, z, vuelo, s0=0.0, s1=None, pend=.4, paso=.44, largo=1.1):
    """Primeras tejas del alero: lomos que dan el borde ondulado."""
    s1 = W.L if s1 is None else s1; n = round((s1 - s0) / paso); g = W.g; d0, d1 = vuelo + .06, vuelo - largo; z0, z1 = z - vuelo * pend - .02, z - (vuelo - largo) * pend - .02
    for i in range(n):
        s = s0 + (i + .5) * (s1 - s0) / n; w = paso * .32
        for a, b, h0, h1 in ((-w, 0, 0, .12), (0, w, .12, 0)): W.M.cara(mat, [g(s + a, d0, z0 + h0), g(s + b, d0, z0 + h1), g(s + b, d1, z1 + h1), g(s + a, d1, z1 + h0)])
        W.M.cara(mat, [g(s - w, d0, z0), g(s + w, d0, z0), g(s, d0, z0 + .12)])


def liston(W, mat, s0, s1, z0, z1, d, d0=0.0):
    """Barra liviana: frente y los dos lados largos, sin puntas ni espalda."""
    g = W.g; W.rect(mat, s0, s1, z0, z1, d)
    if z1 - z0 > s1 - s0: W.M.cara(mat, [g(s0, d0, z0), g(s0, d, z0), g(s0, d, z1), g(s0, d0, z1)]); W.M.cara(mat, [g(s1, d, z0), g(s1, d0, z0), g(s1, d0, z1), g(s1, d, z1)])
    else: W.M.cara(mat, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d, z0), g(s0, d, z0)]); W.M.cara(mat, [g(s0, d, z1), g(s1, d, z1), g(s1, d0, z1), g(s0, d0, z1)])


def reticula(W, mat, c, r, z0, z1, nx, nz, d, w=.045, marco=.09):
    """Bastidor y barrotes de una ventana, sobre el vidrio."""
    for a, b, e, f in ((c - r, c - r + marco, z0, z1), (c + r - marco, c + r, z0, z1), (c - r + marco, c + r - marco, z0, z0 + marco), (c - r + marco, c + r - marco, z1 - marco, z1)): W.rect(mat, a, b, e, f, d + .04)
    for i in range(1, nx): s = c - r + 2 * r * i / nx; x = marco * .8 if nx % 2 == 0 and i == nx // 2 else w / 2; W.rect(mat, s - x, s + x, z0 + marco, z1 - marco, d + .03)
    for i in range(1, nz): z = z0 + (z1 - z0) * i / nz; W.rect(mat, c - r + marco, c + r - marco, z - w / 2, z + w / 2, d + .02)


def reja(W, mat, c, r, z0, z1, nx=6, nz=9, d=.2, w=.025):
    """Reja volada de barrotes, con patas al muro."""
    for i in range(nx + 1): s = c - r + 2 * r * i / nx; liston(W, mat, s - w, s + w, z0, z1, d, d - .04)
    for i in range(nz + 1): z = z0 + (z1 - z0) * i / nz; liston(W, mat, c - r - .06, c + r + .06, z - w * .8, z + w * .8, d + .02, 0 if i in (0, nz) else d - .02)


def balcon(W, mat, s0, s1, z, vuelo=1.1, hr=1.0, zt=None, paso=.17, postes=0, balaustre=.035):
    """Balcón de madera corrido: piso con canes, baranda torneada y, si hay zt, pies derechos hasta el alero."""
    W.bloque(mat, s0, s1, z - .2, z, vuelo); n = max(2, round((s1 - s0) / .75))
    for i in range(n + 1 if paso < 1 else 0): s = s0 + .06 + (s1 - s0 - .12) * i / n; liston(W, mat, s - .06, s + .06, z - .42, z - .2, vuelo - .12)
    W.bloque(mat, s0, s1, z + .05, z + .13, vuelo - .02, vuelo - .1); W.bloque(mat, s0, s1, z + hr - .08, z + hr, vuelo, vuelo - .12)
    k = round((s1 - s0) / paso)
    for i in range(k): s = s0 + (i + .5) * (s1 - s0) / k; liston(W, mat, s - balaustre, s + balaustre, z + .13, z + hr - .08, vuelo - .03, vuelo - .09)
    for a in (s0, s1 - .08):
        for q0, q1 in ((.05, .13), (hr - .08, hr)): W.bloque(mat, a, a + .08, z + q0, z + q1, vuelo - .12, 0)
        for i in range(round(vuelo / paso)): x = (i + .3) * paso; W.bloque(mat, a + .01, a + .07, z + .13, z + hr - .08, x + .06, x)
    for i in range(postes + 1 if postes else 0):
        s = s0 + .07 + (s1 - s0 - .14) * i / postes; W.bloque(mat, s - .07, s + .07, z, zt, vuelo + .01, vuelo - .13)
    if postes: W.bloque(mat, s0, s1, zt, zt + .16, vuelo, vuelo - .14)


def arqueria(W, mat, n, z0, zi, z1, piedra, r=None, fondo=None, prof=.35, col=.17, borde=0.0, nc=10):
    """Arcos sobre columnas: n tramos, arranque zi. Con fondo, el arco va cerrado por un plano (vidriera). Sin fondo queda abierto."""
    t = W.L / n; r = r or t / 2 - col - .04; g = W.g; S = W.seg
    for i in range(n):
        c = (i + .5) * t; q = [(c + r * math.cos(math.pi * j / S), zi + r * math.sin(math.pi * j / S)) for j in range(S + 1)]
        for a, b in zip(q, q[1:]): W.plano(mat, [b, a, (a[0], z1), (b[0], z1)], 0); W.M.cara(mat, [g(a[0], 0, a[1]), g(b[0], 0, b[1]), g(b[0], -prof, b[1]), g(a[0], -prof, a[1])])
        for a, b in ((i * t, c - r), (c + r, i * t + t)): W.rect(mat, a, b, zi, z1, 0)
        if borde:
            for j in range(S):
                a, b = (math.pi * x / S for x in (j, j + 1)); W.plano(mat, [(c + x * math.cos(y), zi + x * math.sin(y)) for x, y in ((r, a), (r + borde, a), (r + borde, b), (r, b))], .06)
        if fondo: W.plano(fondo, [(c - r, z0), (c + r, z0), *q], -prof + .05)
    for i in range(n + 1):
        s = min(max(i * t, col), W.L - col); x, y = W.l.p(s, -prof / 2); s0, s1 = max(0, i * t - (t / 2 - r)), min(W.L, i * t + (t / 2 - r))
        if fondo: W.bloque(mat, s0, s1, z0, zi, -.02, -prof); W.pilastra(piedra, min(max(i * t, .14), W.L - .14), z0, zi, .24, .06, capitel=piedra)
        elif 0 < i: revolucion(W.M, piedra, x, y, [(col * 1.35, z0), (col, z0 + .22), (col * .88, zi - .3), (col * 1.35, zi - .14)] if nc > 5 else [(col, z0), (col, zi - .14)], nc); W.bloque(piedra, s0, s1, zi - .14, zi, .02, -prof - .02)


def hacer(cerca=True):
    M = Malla('casa-moneda'); S = 12 if cerca else 5; N = lambda a, b: Muro(M, m(*a), m(*b), S)
    pr = lambda mat, u0, u1, v0, v1, z0, z1, t=None: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)

    # ===== Casa de Moneda: esquina de la calle 11 con carrera 5 =====
    ZA, ZB = 8.4, 8.25; U0, V0 = -36.0, 14.0; X1 = -21.8
    F = N((8.35, V0), (U0, V0)); s_ = lambda t: F.L - t      # t = metros desde la esquina
    def vent(W, s, z0, z1, r, rejas=True, hoja=(4, 5), p=.28):
        V.append((s, r, z0, z1, 0)); K.append((W, s, r, z0, z1, rejas, hoja, p))
    def cierre():
        for W, s, r, z0, z1, rj, h, p in K:
            if cerca: reticula(W, 'madera', s, r, z0, z1, *h, -p)
            if cerca and rj: reja(W, 'hierro', s, r + .12, z0 - .1, z1 + .12, 6, max(5, round((z1 - z0) / .31)), .16)
    P0 = 10.6; K, V = [], []                               # cuerpo alto de la esquina: 14,2 m
    for t, a, b, r in ((4.8, 2.3, 4.7, .67), (8.0, 2.3, 4.7, .62)): vent(F, s_(t), a, b, r)
    V.append((s_(P0), .85, -.3, 3.2, 0))
    pared(F, 'cal', s_(14.2), F.L, -3, 5.35, V, .45, 'madera'); W0 = K; K, V = [], []
    for t, a, b, r in ((2.55, 6.15, 7.5, .54), (4.95, 5.55, 7.45, .67), (10.35, 5.55, 7.45, .62)): vent(F, s_(t), a, b, r, False)
    pared(F, 'cal', s_(14.2), F.L, 5.35, ZA, V, .28, 'vidrio'); cierre(); K = W0
    for q in K: q[0].rect('vidrio', q[1] - q[2], q[1] + q[2], q[3], q[4], -.42)
    K = [(*q[:7], .40) for q in K]; cierre()
    F.bloque('cal', s_(14.2), F.L + .1, 5.35, 5.5, .1); F.bloque('cal', s_(14.2), F.L + .04, 5.25, 5.35, .05)
    F.bloque('piedra', s_(14.2), s_(P0 + 1.65), -3, .0, .05); F.bloque('piedra', s_(P0 - 1.65), F.L + .05, -3, -.1, .05)
    c = s_(P0)                                             # portada de piedra
    for g in (-1, 1):
        F.bloque('piedra', *sorted((c + g * .85, c + g * 1.5)), -1, 3.2, .22); F.bloque('piedra', *sorted((c + g * .8, c + g * 1.6)), 3.05, 3.3, .32)
        F.bloque('piedra', *sorted((c + g * .85, c + g * 1.62)), -1, .45, .32)
        if cerca: F.bloque('piedra-clara', *sorted((c + g * 1.0, c + g * 1.35)), .7, 2.9, .26)
    F.bloque('piedra', c - 1.5, c + 1.5, 3.3, 4.15, .2); F.bloque('piedra-clara', c - 1.25, c + 1.25, 3.45, 3.95, .25)
    for i, (x, z) in enumerate(((.1, 4.15), (.22, 4.3), (.38, 4.45))): F.bloque('piedra', c - 1.5 - x, c + 1.5 + x, z, z + .15 + .06 * (i == 2), .2 + x)
    if cerca:                                              # puerta de tableros con clavos
        F.rect('hierro', c - .02, c + .02, 0, 3.2, -.40)
        for i in range(6):
            for g in (-1, 1): F.bloque('madera', *sorted((c + g * .1, c + g * .76)), .1 + i * .52, .5 + i * .52, -.38, -.45)
    # cuerpo con balcones, un poco más bajo
    K, V = [], []
    for t in (17.1, 21.9, 24.9, 28.6, 32.4, 36.8, 41.2): z = .046 * (t - P0); vent(F, s_(t), 1.75 + z, 3.75 + z, .52)
    pared(F, 'cal', 0, s_(14.2), -3, 5.0, V, .3, 'vidrio'); cierre(); K, V = [], []
    for t in (15.9, 19.2, 21.9, 24.0, 27.0, 30.2, 33.6): V.append((s_(t), .5, 5.3, 7.55, 0)); K.append((F, s_(t), .5, 5.3, 7.55, False, (2, 4), .3))
    for t in (37.6, 41.4): vent(F, s_(t), 5.7, 7.4, .5, False)
    pared(F, 'cal', 0, s_(14.2), 5.0, ZB, V, .3, 'madera'); cierre()
    F.bloque('piedra', 0, s_(14.2), -3, 1.0, .05)
    for a, b in ((14.75, 24.75), (25.6, 35.2)):
        balcon(F, 'madera', s_(b), s_(a), 5.25, 1.05, 1.0, 7.52, .2 if cerca else 4, 3)
    # muros de los otros lados
    O = N((U0, V0), (U0, -20.9)); K, V = [], []
    for s, a, b, r in ((3.0, 2.3, 4.6, .6), (8.2, 2.0, 4.3, .55), (14, 1.6, 3.6, .5), (20, 1.4, 3.4, .5), (26, 1.2, 3.2, .5), (31.5, 1.0, 3.0, .5)): vent(O, s, a, b, r)
    for s, a, b, r in ((8.2, 5.7, 7.3, .5), (14, 5.6, 7.3, .5), (20, 5.6, 7.3, .5), (26, 5.6, 7.3, .5), (31.5, 5.6, 7.3, .5)): K.append((O, s, r, a, b, False, (4, 5), .28))
    pared(O, 'cal', 0, O.L, -3, 5.1, V, .28, 'vidrio'); pared(O, 'cal', 0, O.L, 5.1, ZA, [(q[1], q[2], q[3], q[4], 0) for q in K if not q[5]], .28, 'vidrio'); cierre()
    O.bloque('piedra', 0, O.L, -3, -.35, .05); O.bloque('cal', 0, 5.6, 5.35, 5.5, .1)
    x, y = m(U0 - .95, V0 - .1)                            # reloj de farol en la esquina
    cx, cy = U0 - .75, V0 - .35
    pr('hierro', cx - .42, cx + .42, cy - .42, cy + .42, 5.35, 6.35); revolucion(M, 'hierro', *m(cx, cy), [(.78, 6.35), (.2, 6.75), (0, 6.95)], 4, math.radians(-32) + math.pi / 4); revolucion(M, 'hierro', *m(cx, cy), [(0, 5.05), (.42, 5.35)], 4, math.radians(-32) + math.pi / 4)
    barra(M, 'hierro', c3(cx, cy, 6.9), c3(U0, V0 - .35, 7.25), .04)
    for a, b in (((cx - .43, cy + .42), (cx - .43, cy - .42)), ((cx + .42, cy + .43), (cx - .42, cy + .43))):
        w = N(a, b); w.plano('cal', [(.42 + .3 * math.cos(math.pi * i / 8), 5.85 + .3 * math.sin(math.pi * i / 8)) for i in range(16)], .02)
        if cerca: w.rect('hierro', .4, .44, 5.85, 6.08, .04); w.rect('hierro', .42, .58, 5.83, 5.87, .04)
    for a, b in (((U0, -20.9), (-6.5, -20.9)), ((-6.5, -20.9), (-6.9, -30.7)), ((-6.9, -30.7), (2.9, -30.7)), ((2.9, -30.7), (3.9, -10.1)), ((3.9, -10.1), (4.3, -1.3)), ((4.3, -1.3), (7.9, -1.3)), ((7.9, -1.3), (8.35, 14))): w = N(a, b); w.rect('cal', 0, w.L, -3, ZB, 0)
    pt = [(-23.1, 1.35), (-8.6, 1.35), (-8.6, -10.15), (-23.1, -10.15)]
    for a, b in zip(pt, pt[1:] + pt[:1]):                  # patio, sobrio
        w = N(a, b); n = round(w.L / 2.9); cs = [(w.L * (i + .5) / n) for i in range(n)]
        w.rect('cal', 0, w.L, -1, ZB, 0)
        for c in cs if cerca else cs[::2]: w.rect('madera', c - .7, c + .7, .4, 2.8); w.rect('madera', c - .55, c + .55, 5.2, 7.2); cerca and w.bloque('cal', c - .7, c + .7, 5.0, 5.2, .12)
    M.cara('piedra', [c3(*q, .35) for q in pt[::-1]])
    p, e = .4, 1.1
    techo(M, m, U0, X1, 1.35, V0, ZA, p, e, 1, 0)          # cuerpo de la esquina
    techo(M, m, X1, 8.3, 1.35, V0, ZB, p, .55, 0, 0)
    faldon(M, m, [(X1 + .1, V0 + .56, ZB - .22), (8.4, V0 + .56, ZB - .22), (8.4, V0 + 1.55, ZB - .62), (X1 + .1, V0 + 1.55, ZB - .62)], bajo='madera')
    techo(M, m, U0, -23.1, -20.9, 8, ZA, p, e, 1, 0); techo(M, m, U0, 3.6, -20.9, -10.15, ZB, p, .7, 1, 1)
    techo(M, m, -8.6, 4.1, -14, 8, ZB, p, .6, 0, 0); techo(M, m, -6.7, 3.3, -30.6, -14, ZB, p, .6, 1, 0)
    if cerca:
        canes(F, 'madera', ZA, 1.02, .6, s_(14.2), F.L, p); canes(O, 'madera', ZA, 1.02, .75, 0, O.L, p)
        cobijas(F, 'teja', ZA, 1.1, s_(14.2), F.L + .3, p); cobijas(O, 'teja', ZA, 1.1, -.3, O.L, p); cobijas(F, 'teja', ZB, 1.55, 0, s_(14.4), p)
        canes(F, 'madera', ZB - .02, 1.5, .55, 0, s_(14.4), p)

    # ===== Museo Botero =====
    z = DZ; B = N((45.1, 13.6), (8.4, 13.75)); L = B.L; C = L / 2; ZT = z + 8.1; H = 4.65; K, V, K2, V2 = [], [], [], []
    for g in (-1, 1):
        for i in range(5):
            s = C + g * (H + 1.65 + 2.62 * i); V2.append((s, .74, z + 5.65, z + 7.5, 0)); K2.append((B, s, .74, z + 5.65, z + 7.5, False, (4, 4), .22))
            V.append((s, .72, z + 1.55, z + 3.6, 0)); K.append((B, s, .72, z + 1.55, z + 3.6, True, (2, 3), .35))
            if i < 4: q = s + g * 1.31; B.pilastra('cal', q, z + 5.6, z + 7.55, .74, .1); B.bloque('cal', q - .5, q + .5, z + 7.45, z + 7.6, .2)
    for a, b in ((0, C - H), (C + H, L)):
        pared(B, 'cal', a, b, -3, z + 5.4, [v for v in V if a < v[0] < b], .35, 'madera'); pared(B, 'cal', a, b, z + 5.4, ZT, [v for v in V2 if a < v[0] < b], .22, 'vidrio')
        B.bloque('piedra', a, b, z + 5.4, z + 5.6, .14); B.bloque('piedra', a, b, ZT - .5, ZT - .3, .1); h = z + (1.05 if a == 0 else .35); B.bloque('piedra', a, b, -3, h, .06)
    cierre(); K = K2; cierre()
    pared(B, 'piedra', C - H, C + H, -3, z + 4.5, [(C, 1.05, z, z + 3.45, 0)], .5, 'madera', .12)
    pared(B, 'piedra', C - H, C + H, z + 4.5, ZT, [(C, .78, z + 5.65, z + 7.5, 0)], .3, 'vidrio', .12); cerca and reticula(B, 'madera', C, .78, z + 5.65, z + 7.5, 4, 4, -.18)
    for g in (-1, 1): M.cara('piedra', [B.g(C + g * H, *q) for q in ((0, -3), (.12, -3), (.12, ZT), (0, ZT))][::-g])
    B.bloque('piedra', C - H, C + H, z + 5.4, z + 5.62, .26); B.bloque('piedra', C - H, C + H, z + 4.3, z + 4.42, .2); B.bloque('piedra', C - H, C + H, ZT - .5, ZT - .3, .22); B.bloque('piedra', C - H, C - 2.0, -3, z + .5, .2); B.bloque('piedra', C + 2.0, C + H, -3, z + .5, .2)
    for g in (-1, 1):                                      # pilastras de la portada y orden mayor
        for q0, q1, a, b, d in ((H - .65, H, z + .5, z + 4.3, .19), (H - .65, H, z + 5.62, ZT - .5, .19), (1.55, 2.0, z + 5.62, ZT - .5, .19), (1.05, 1.27, z, z + 3.62, .3), (1.32, 2.02, z + .35, z + 3.5, .42), (1.25, 2.12, z - 2, z + .35, .52), (1.26, 2.1, z + 3.5, z + 3.75, .52), (.78, 1.0, z + 5.62, z + 7.7, .22)):
            B.bloque('piedra-clara' if d > .2 else 'piedra', *sorted((C + g * q0, C + g * q1)), a, b, d)
    B.bloque('piedra-clara', C - 1.05, C + 1.05, z + 3.45, z + 3.62, .3); B.bloque('piedra', C - 2.05, C + 2.05, z + 3.75, z + 4.4, .36); B.bloque('piedra-clara', C - .78, C + .78, z + 7.5, z + 7.7, .22); B.bloque('piedra-clara', C - .13, C + .13, z + 7.7, z + 8.0, .28)
    for i, x in enumerate((.1, .2, .34)): B.bloque('piedra-clara', C - 2.05 - x, C + 2.05 + x, z + 4.4 + .12 * i, z + 4.52 + .12 * i, .36 + x)
    if cerca:
        for i in range(-3, 4): B.plano('madera', [(C + i * .42 - .012, z + 3.78), (C + i * .42 + .012, z + 3.78), (C + i * .58 + .012, z + 4.38), (C + i * .58 - .012, z + 4.38)], .38)
        for i in range(8): B.rect('hierro', C - 1.0, C + 1.0, z + .3 + i * .42, z + .34 + i * .42, -.46)
        B.rect('hierro', C - .02, C + .02, z, z + 3.4, -.45)
    B.bloque('piedra', C - 2.2, C + 2.2, -2, z, .55)
    B.bloque('cal', 0, L, ZT - .3, ZT - .06, 1.0, .0); cerca and canes(B, 'madera', ZT - .15, .92, .72, 0, L, 0, .24); cerca and cobijas(B, 'teja', ZT + .02, 1.0, 0, L, p)
    for a, b in (((8.4, 13.75), (7.1, -26.8)), ((45.1, 3.5), (45.1, 13.6)), ((41.6, 3.55), (45.1, 3.5)), ((41.5, -26.8), (41.6, 3.55)), ((7.1, -26.8), (41.5, -26.8))): w = N(a, b); w.rect('cal', 0, w.L, -3, ZT, 0)
    # patio de cinco arcos por lado, el del fondo con vidrieras
    pt = [(22.35, -4.1), (33.35, -4.1), (33.35, -17.3), (22.35, -17.3)]; zf = z + .15
    for i, (a, b) in enumerate(zip(pt, pt[1:] + pt[:1])):
        w = N(a, b); w.seg = 5; fo = 'vidrio' if i == 2 else None
        if not cerca:
            w.rect('cal', 0, w.L, zf, ZT, 0)
            for j in range(10): s = w.L * (j % 5 + .5) / 5; h = zf + 4.4 * (j // 5); w.vano('vidrio', s, h, h + 1.9, .85)
            continue
        arqueria(w, 'cal', 5, zf, zf + 2.45, zf + 4.15, 'piedra-clara', fondo=fo, borde=.16, nc=5)
        arqueria(w, 'cal', 5, zf + 4.15, zf + 6.0, ZT, 'piedra-clara', fondo=fo, borde=.16, nc=5)
        w.bloque('cal', 0, w.L, zf + 3.75, zf + 3.95, .09)
        if not fo:
            q = Muro(M, w.l.p(-2.6, -2.6), w.l.p(w.L + 2.6, -2.6)); pared(q, 'cal', 0, q.L, zf, zf + 3.75, [(q.L * (j + .5) / 5, .7, zf, zf + 2.5, 0) for j in range(5)], .2, 'madera'); pared(q, 'cal', 0, q.L, zf + 4.15, ZT, [(q.L * (j + .5) / 5, .7, zf + 4.15, zf + 6.5, 0) for j in range(5)], .2, 'madera')
            M.cara('cal', [w.g(-2.6, -2.6, zf + 3.75), w.g(w.L + 2.6, -2.6, zf + 3.75), w.g(w.L, 0, zf + 3.75), w.g(0, 0, zf + 3.75)]); M.cara('piedra', [w.g(0, 0, zf + 4.15), w.g(w.L, 0, zf + 4.15), w.g(w.L + 2.6, -2.6, zf + 4.15), w.g(-2.6, -2.6, zf + 4.15)])
            t = w.L / 5
            for j in range(5):
                w.bloque('hierro', j * t + .15, (j + 1) * t - .15, zf + 5.0, zf + 5.08, -.12, -.2)
                for x in range(9 if cerca else 0): s = j * t + .3 + x * (t - .6) / 8; w.rect('hierro', s - .025, s + .025, zf + 4.15, zf + 5.0, -.16)
    M.cara('piedra', [c3(u, v, zf) for u, v in ((19.7, -20), (36, -20), (36, -1.4), (19.7, -1.4))])
    pc = (27.85, -10.7)
    for gu in (-1, 1):                                     # cuatro cuadros de jardín y fuente
        for gv in (-1, 1):
            q = [m(pc[0] + gu * a, pc[1] + gv * b) for a, b in ((.8, 2.3), (2.3, .8), (4.6, .8), (4.6, 5.6), (.8, 5.6))]; M.prisma('seto', q, zf, zf + .5)
            q = [m(pc[0] + gu * a, pc[1] + gv * b) for a, b in ((1.2, 2.5), (2.5, 1.2), (4.2, 1.2), (4.2, 5.2), (1.2, 5.2))]; cerca and M.prisma('flor', q, zf + .5, zf + .62)
    cerca and revolucion(M, 'piedra', *m(*pc), [(1.5, zf), (1.5, zf + .15), (1.05, zf + .15), (1.05, zf + .6), (.85, zf + .6), (.85, zf + .45), (.25, zf + .45), (.2, zf + 1.1), (.6, zf + 1.35), (.15, zf + 1.4), (.1, zf + 1.8), (0, zf + 1.85)], 12 if cerca else 6)
    q = .36; techo(M, m, 8.5, 45.0, -4.1, 13.65, ZT, q, .9, 0, 1); techo(M, m, 7.4, 22.35, -22, 6, ZT, q, .7, 1, 0); techo(M, m, 33.35, 41.55, -22, 6, ZT, q, .7, 1, 0); techo(M, m, 7.2, 41.5, -26.8, -17.3, ZT, q, .7, 1, 1)
    for u0, u1, v0, v1 in ((6.3, 11.9, -41.1, -26.85), (41.75, 44.8, -41.0, -26.85), (11.9, 41.75, -41.1, -38.45)): pr('cal', u0, u1, v0, v1, -3, z + 6.5, 'cubierta')
    M.cara('piedra', [c3(u, v, z) for u, v in ((11.9, -38.4), (41.75, -38.4), (41.75, -26.8), (11.9, -26.8))])
    return M
