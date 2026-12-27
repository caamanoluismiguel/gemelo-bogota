"""Parroquia de Santa María de los Ángeles, La Porciúncula. Neogótica blanca con dos agujas verdes. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, revolucion
from chiquinquira import arco

PROCEDENCIA = ('MEDIDO: planta con frente de 19,1 m, dos torres de 5 por 7 m, nave de 32 m y ábside redondo, Catastro Bogotá (535254, 535259, 535260, 535261). '
               'DEDUCIDO: alturas, portadas, rosetón, frisos, contrafuertes, campanarios, agujas y los cinco tramos del costado, por proporción con ese frente y con las personas en «La Porciuncula Bogota.JPG», la única foto. '
               'SUPUESTO: el costado noroccidental repite al suroriental y el ábside sigue sus mismas alturas y ventanas; retiro de la nave alta sobre las laterales. El escudo del frontón va como un relieve liso.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 28.0, 'altura_tipo': 'deducida'}
HUELLAS = [535254, 535260, 535259, 535261]
FOTOS = ['File:La Porciuncula Bogota.JPG']
ORIGEN = (-74.05826, 4.65731)
COLORES = {'cal': ((236, 238, 241), .85, 0), 'cal-sombra': ((204, 208, 214), .9, 0), 'concreto': ((168, 168, 164), .95, 0), 'zinc-verde': ((124, 162, 126), .75, .1), 'zinc-verde-hondo': ((92, 128, 98), .8, .1),
           'vidrio': ((40, 52, 50), .25, 0), 'madera': ((134, 78, 44), .7, 0), 'hierro': ((44, 44, 46), .6, .4)}
A0, B0 = (-17.21, -10.11), (-1.57, -21.01)
FR = Muro(Malla('x'), A0, B0); L = FR.L; C = L / 2; TW = 5.0
cam = lambda s, d, z: (*FR.l.p(s, d), z)
CAMARAS = [(cam(L + 22, 27, 1.7), cam(C + 4.2, -5, 12.2), 27), (cam(L + 34, 34, 40), cam(C + 2, -14, 8), 34), (cam(C + 4, 17, 1.7), cam(C + .5, 0, 7.6), 22)]
SOL = -80


def hacer(cerca=True):
    M = Malla('porciuncula'); n = 5 if cerca else 3; lin = lambda a, b: Muro(M, a, b, n); F = lin(A0, B0); g = F.g

    def barra(W, m, p, q, w, d0, d1, canto=True):
        a = math.atan2(q[1] - p[1], q[0] - p[0]); u, v = -math.sin(a) * w / 2, math.cos(a) * w / 2; c = [(p[0] - u, p[1] - v), (q[0] - u, q[1] - v), (q[0] + u, q[1] + v), (p[0] + u, p[1] + v)]
        W.plano(m, c, d1)
        if canto: [M.cara(m, [W.g(x[0], d0, x[1]), W.g(y[0], d0, y[1]), W.g(y[0], d1, y[1]), W.g(x[0], d1, x[1])]) for x, y in ((c[0], c[1]), (c[2], c[3]))]

    def muro_arco(W, m, s0, s1, z0, z1, c, r, zb, zi, d, k=.55):
        a = arco(c, zi, r, n, k); h = len(a) // 2; W.rect(m, s0, c - r, z0, z1, d); W.rect(m, c + r, s1, z0, z1, d)
        if zb > z0: W.rect(m, c - r, c + r, z0, zb, d)
        W.plano(m, [(c + r, z1), (c, z1)] + a[h::-1], d); W.plano(m, [(c, z1), (c - r, z1)] + a[:h - 1:-1], d)

    def fondo(W, m, c, r, zb, zi, d, k=.55): W.plano(m, [(c - r, zb), (c + r, zb)] + arco(c, zi, r, n, k), d)

    def abocinado(W, c, r, zb, zi, q, w, p, d, k=.55, m='cal'):
        """Arcos concéntricos hundidos; devuelve radio y plano del fondo."""
        for i in range(q):
            r1 = r - w; a, b = arco(c, zi, r, n, k), arco(c, zi, r1, n, k)
            for j in range(len(a) - 1): W.plano(m, [b[j], a[j], a[j + 1], b[j + 1]], d); M.cara(m, [W.g(b[j][0], d, b[j][1]), W.g(b[j + 1][0], d, b[j + 1][1]), W.g(b[j + 1][0], d - p, b[j + 1][1]), W.g(b[j][0], d - p, b[j][1])])
            for x, y, e in ((c - r, c - r1, 1), (c + r1, c + r, -1)): W.rect(m, x, y, zb, zi, d); t = y if e > 0 else x; M.cara(m, [W.g(t, d, zb), W.g(t, d - p, zb), W.g(t, d - p, zi), W.g(t, d, zi)][::e])
            r, d = r1, d - p
        M.cara('concreto', [W.g(c - r - q * w, d, zb + .04), W.g(c - r - q * w, d + q * p, zb + .04), W.g(c + r + q * w, d + q * p, zb + .04), W.g(c + r + q * w, d, zb + .04)])
        return r, d

    def guardapolvo(W, c, r, zi, w, d0, d1, k=.55, zb=None):
        """Moldura sobre un arco."""
        a, b = arco(c, zi, r, n, k), arco(c, zi, r + w, n, k)
        if zb is not None: a, b = [(c + r, zb)] + a + [(c - r, zb)], [(c + r + w, zb)] + b + [(c - r - w, zb)]
        for j in range(len(a) - 1): W.plano('cal', [a[j], b[j], b[j + 1], a[j + 1]], d1); M.cara('cal', [W.g(b[j][0], d1, b[j][1]), W.g(b[j][0], d0, b[j][1]), W.g(b[j + 1][0], d0, b[j + 1][1]), W.g(b[j + 1][0], d1, b[j + 1][1])]); cerca and M.cara('cal', [W.g(a[j][0], d1, a[j][1]), W.g(a[j + 1][0], d1, a[j + 1][1]), W.g(a[j + 1][0], d0, a[j + 1][1]), W.g(a[j][0], d0, a[j][1])])

    def portada(W, c, r, zi, q, d):
        """Puerta con columnillas, capitel corrido y hoja de madera."""
        w = r * .32 / q; r1, d1 = abocinado(W, c, r, 0, zi, q, w, .9 / q, d); fondo(W, 'madera', c, r1, 0, zi, d1)
        for sg in (-1, 1):
            for i in range(q):
                x, y = c + sg * (r - w * (i + .5)), d - .9 / q * i
                if cerca:
                    W.bloque('cal', x - w * .55, x + w * .55, zi - .26, zi - .1, y + .12, y); W.bloque('cal', x - w * .5, x + w * .5, zi - .1, zi + .04, y + .18, y); W.bloque('cal', x - w * .5, x + w * .5, 0, .5, y + .1, y); u, v = W.l.p(x, y + .03); revolucion(M, 'cal', u, v, [(w * .3, .5), (w * .3, zi - .26)], 6)
        if cerca:
            W.rect('hierro', c - .02, c + .02, 0, zi, d1 + .03); W.bloque('madera', c - r1, c + r1, zi - .1, zi + .06, d1 + .1, d1)
            for sg in (-1, 1):
                for z0, z1 in ((.25, .95), (1.1, 1.85), (2.0, zi - .3)): a, b = sorted((c + sg * .1, c + sg * (r1 - .1))); W.rect('hierro', a, b, z0, z1, d1 + .03); W.rect('madera', a + .05, b - .05, z0 + .05, z1 - .05, d1 + .06)
            aro(W, 'madera', c, zi + r1 * .62, r1 * .3, .08, d1 + .1, 10)

    def aro(W, m, c, z, r, w, d, k=None, p=.08):
        k = k or (20 if cerca else 10); e = lambda x, i: (c + x * math.cos(2 * math.pi * i / k), z + x * math.sin(2 * math.pi * i / k))
        for i in range(k):
            a, b, u, v = e(r, i), e(r + w, i), e(r + w, i + 1), e(r, i + 1); W.plano(m, [a, b, u, v], d); M.cara(m, [W.g(a[0], d, a[1]), W.g(v[0], d, v[1]), W.g(v[0], d - p, v[1]), W.g(a[0], d - p, a[1])])
            if cerca: M.cara(m, [W.g(b[0], d, b[1]), W.g(b[0], d - p, b[1]), W.g(u[0], d - p, u[1]), W.g(u[0], d, u[1])])

    def friso(W, a, b, z0, z1, d):
        """Banda hundida con hojas en zigzag entre dos molduras."""
        W.bloque('cal', a, b, z1 - .14, z1, d + .22); W.bloque('cal', a, b, z0, z0 + .14, d + .18); W.rect('cal-sombra', a, b, z0 + .14, z1 - .14, d + .02)
        k = max(2, round((b - a) / .5)) if cerca else 0; p = (b - a) / max(k, 1)
        for i in range(k):
            x = a + p * (i + .5); u, v = z0 + .16, z1 - .16
            for sg in (-1, 1): W.plano('cal', [(x, u), (x + sg * p * .46, v), (x + sg * p * .12, (u + v) / 2 + .12)][::sg], d + .08)
            W.plano('cal', [(x - .05, u + .05), (x + .05, u + .05), (x + .09, v - .12), (x, v), (x - .09, v - .12)], d + .11)

    def ventanal(W, c, r, zb, zi, d, luces=2):
        """Ventana apuntada con parteluz y guardapolvo."""
        r1, d1 = abocinado(W, c, r, zb, zi, 2 if cerca else 1, .13 if cerca else .26, .16, d); fondo(W, 'vidrio', c, r1, zb, zi, d1); guardapolvo(W, c, r + .14, zi - .3, .14, d, d + .14, zb=None)
        if cerca:
            W.bloque('cal', c - .05, c + .05, zb, zi + r1 * .35, d1 + .1, d1); W.bloque('cal', c - r - .1, c + r + .1, zb - .16, zb, d + .14)
            for sg in (-1, 1):
                a, b = arco(c + sg * r1 / 2, zi - .1, r1 / 2 - .03, 3), arco(c + sg * r1 / 2, zi - .1, r1 / 2 + .05, 3)
                for j in range(6): W.plano('cal', [a[j], b[j], b[j + 1], a[j + 1]], d1 + .08)
            for z in (zb + (zi - zb) * .36, zb + (zi - zb) * .72): W.rect('hierro', c - r1, c + r1, z, z + .04, d1 + .03)

    def estribo(W, s0, s1, pisos, d=0.0):
        """Contrafuerte escalonado con vierteaguas: pisos = [(z0, z1, saliente)]."""
        for i, (z0, z1, e) in enumerate(pisos):
            W.bloque('cal', s0, s1, z0, z1, d + e, d)
            if i < len(pisos) - 1:
                f = pisos[i + 1][2]; W.bloque('cal', s0 - .1, s1 + .1, z1 - .3, z1, d + e + .12, d); M.cara('cal', [W.g(s0 - .1, d + e + .12, z1), W.g(s1 + .1, d + e + .12, z1), W.g(s1 + .1, d + f, z1 + .28), W.g(s0 - .1, d + f, z1 + .28)])
        W.bloque('concreto', s0 - .05, s1 + .05, -3, .75, d + pisos[0][2] + .06, d)

    PI = [(-3, 4.2, .6), (4.2, 9.9, .42), (9.9, 12.7, .26)]
    ZK, ZP = 12.7, 14.2                                # cornisa y antepecho de las torres
    # ---- torres
    def torre(s0):
        q = [F.l.p(s0, 0), F.l.p(s0 + TW, 0), F.l.p(s0 + TW, -7), F.l.p(s0, -7)]; fr, der, atr, izq = [lin(q[i], q[(i + 1) % 4]) for i in range(4)]; c = TW / 2; fuera = der if s0 > C else izq; dentro = izq if s0 > C else der
        muro_arco(fr, 'cal', 0, TW, -3, 5.9, c, 1.25, 0, 2.95, 0); portada(fr, c, 1.25, 2.95, 4 if cerca else 2, 0); guardapolvo(fr, c, 1.27, 2.95, .16, 0, .14)
        muro_arco(fr, 'cal', 0, TW, 5.9, ZK, c, 1.0, 7.6, 9.6, 0); ventanal(fr, c, 1.0, 7.6, 9.6, 0); friso(fr, .95, TW - .95, 5.9, 7.0, 0)
        muro_arco(fuera, 'cal', 0, 7, -3, ZK, 3.5, 1.15, 7.6, 9.5, 0); ventanal(fuera, 3.5, 1.15, 7.6, 9.5, 0); friso(fuera, 1.3, 5.7, 5.9, 7.0, 0); fuera.bloque('cal', 1.2, 5.8, 3.9, 4.2, .16); fuera.bloque('concreto', 0, 7, -3, .4, .06)
        dentro.rect('cal', 0, 7, 9, ZK, 0); atr.rect('cal', 0, TW, 6, ZK, 0)
        for a, b in ((0, .95), (TW - .95, TW)): estribo(fr, a, b, PI)
        for a, b in ((0, .95), (6.05, 7)): estribo(fuera, a, b, PI)
        for W, e in ((fr, .3), (fuera, .3), (dentro, .1), (atr, .1)): W.bloque('cal', -.3, W.L + .3, ZK - .28, ZK, e + .06); W.bloque('cal', -.36, W.L + .36, ZK, ZK + .16, e + .2)
        M.prisma('concreto', F.l.caja(s0, s0 + TW, -7, 0), ZK - .1, ZK + .18)
        for W in (fr, der, atr, izq):                  # antepecho calado con zigzag
            W.bloque('cal', .4, W.L - .4, ZK + .16, ZK + .36, .1, -.15); W.bloque('cal', .4, W.L - .4, ZP - .2, ZP, .14, -.18); W.rect('cal-sombra', .4, W.L - .4, ZK + .3, ZP - .2, -.02); M.cara('cal', [W.g(W.L - .4, -.12, ZK + .2), W.g(.4, -.12, ZK + .2), W.g(.4, -.12, ZP - .2), W.g(W.L - .4, -.12, ZP - .2)])
            k = round((W.L - 1.6) / .8) if cerca else 0
            for i in range(k):
                p = (W.L - 1.6) / k; x = .8 + p * i; z0, z1 = ZK + .36, ZP - .2
                barra(W, 'cal', (x, z1), (x + p / 2, z0), .13, -.02, .08, False); barra(W, 'cal', (x + p / 2, z0), (x + p, z1), .13, -.02, .08, False); W.plano('cal', [(x + p / 2, z0 + .3), (x + p * .68, z1 - .16), (x + p / 2, z1 - .02), (x + p * .32, z1 - .16)], .05)
        for u, v in ((.3, -.3), (TW - .3, -.3), (TW - .3, -6.7), (.3, -6.7)):   # pilarotes de esquina con gabletes
            r = F.l.caja(s0 + u - .5, s0 + u + .5, v - .5, v + .5); M.prisma('cal', r, ZK + .1, ZP + .35)
            for i in range(4): W = lin(r[i], r[(i + 1) % 4]); W.plano('cal', [(-.06, ZP + .3), (1.06, ZP + .3), (.5, ZP + 1.0)], .06); cerca and W.plano('cal-sombra', [(.28, ZK + .5), (.72, ZK + .5), (.72, ZP - .1), (.5, ZP + .3), (.28, ZP - .1)], .03)
            x, y = F.l.p(s0 + u, v); revolucion(M, 'zinc-verde', x, y, [(.72, ZP + .34), (0, ZP + 1.1)], 4, FR_G + math.pi / 4)
        # campanario ochavado con ocho gabletes y aguja
        x, y = F.l.p(s0 + c, -3.5); k = 8; R = 2.02; o = FR_G + math.pi / 8; z0, z1 = ZK + .1, 17.0
        q = [(x + R * math.cos(o + 2 * math.pi * i / k), y + R * math.sin(o + 2 * math.pi * i / k)) for i in range(k)]
        for i in range(k):
            W = lin(q[i], q[(i + 1) % k]); w = W.L; h = w / 2; zi = 16.1
            muro_arco(W, 'cal', 0, w, z0, zi + .82, h, .4, 14.0, zi, 0); fondo(W, 'vidrio', h, .4, 14.0, zi, -.22)
            W.plano('cal', [(0, zi + .82), (w, zi + .82), (h, zi + 2.0)], 0)
            a = arco(h, zi, .4, n)
            if cerca:
                for sg in (-1, 1): M.cara('cal', [W.g(h + sg * .4, 0, 14), W.g(h + sg * .4, -.22, 14), W.g(h + sg * .4, -.22, zi), W.g(h + sg * .4, 0, zi)][::-sg]); barra(W, 'cal', *(((0, zi + .85), (h, zi + 2.05)) if sg < 0 else ((h, zi + 2.05), (w, zi + .85))), .18, 0, .14)
                for j in range(6): z = 14.15 + j * .36; M.cara('zinc-verde', [W.g(h - .4, -.05, z), W.g(h + .4, -.05, z), W.g(h + .4, -.2, z + .22), W.g(h - .4, -.2, z + .22)])
                guardapolvo(W, h, .41, zi, .1, 0, .07); u, v = q[i]; revolucion(M, 'cal', u, v, [(.12, z0 + 1.2), (.12, zi + .7), (.2, zi + .85), (0, zi + 1.0)], 5)
            u = W.g(h, 0, zi + 2.0); t0, t1 = W.g(0, 0, zi + .82), W.g(w, 0, zi + .82); e = (x + (u[0] - x) * .72, y + (u[1] - y) * .72, zi + 2.0)
            M.cara('zinc-verde', [t0, e, u][::1]); M.cara('zinc-verde', [u, e, t1])
        zs = [16.95, 18.4, 19.9, 21.4, 22.9, 24.4, 25.8, 26.7]; rs = [1.95 * (26.75 - z) / 9.8 + .06 for z in zs]
        revolucion(M, 'zinc-verde', x, y, list(zip(rs, zs)) if cerca else [(rs[0], zs[0]), (rs[-1], zs[-1])], 8, o)
        if cerca:
            for i in range(8):                         # nervios y juntas de lámina
                t = o + 2 * math.pi * i / 8; nx, ny = -math.sin(t) * .045, math.cos(t) * .045; P = lambda r, z, sg: (x + (r + .05) * math.cos(t) + sg * nx, y + (r + .05) * math.sin(t) + sg * ny, z)
                M.cara('zinc-verde-hondo', [P(rs[0], zs[0], -1), P(rs[0], zs[0], 1), P(rs[-1], zs[-1], 1), P(rs[-1], zs[-1], -1)])
            for r, z in zip(rs[1:-1], zs[1:-1]): revolucion(M, 'zinc-verde-hondo', x, y, [(r + .035, z), (r + .02, z + .07)], 8, o)
        revolucion(M, 'hierro', x, y, [(.05, 26.65), (.17, 26.8), (.05, 26.95), (.035, 28.0)], 5)
        for a, b, z, w in ((-.36, .36, 27.45, .07),): W = lin((x - FR_U[0] * .36, y - FR_U[1] * .36), (x + FR_U[0] * .36, y + FR_U[1] * .36)); W.rect('hierro', 0, .72, z, z + w, .02); V = lin((x + FR_U[0] * .36, y + FR_U[1] * .36), (x - FR_U[0] * .36, y - FR_U[1] * .36)); V.rect('hierro', 0, .72, z, z + w, .02)
    FR_U = ((B0[0] - A0[0]) / L, (B0[1] - A0[1]) / L); FR_G = math.atan2(FR_U[1], FR_U[0])
    torre(0); torre(L - TW)

    # ---- paño central con portada, rosetón dentro de un gran arco y hastial
    a0, a1 = TW, L - TW; d = .1; zg0, zg1 = 12.6, 17.2; ra, zi = 2.95, 9.3
    muro_arco(F, 'cal', a0, a1, -3, 7.2, C, 1.75, 0, 2.95, d); portada(F, C, 1.75, 2.95, 5 if cerca else 2, d); friso(F, a0 + .5, a1 - .5, 6.05, 7.25, d); guardapolvo(F, C, 1.78, 2.95, .14, d, d + .12)
    for sg in (-1, 1): p, q = (C + sg * 2.75, 4.0), (C, 7.35); barra(F, 'cal', *((p, q) if sg < 0 else (q, p)), .34, d, d + .42); barra(F, 'cal', (min(p[0], p[0] + sg * .55), 4.05), (max(p[0], p[0] + sg * .55), 4.05), .3, d, d + .42)
    aa = arco(C, zi, ra, n); h = len(aa) // 2                    # el arco sube dentro del hastial
    F.rect('cal', a0, C - ra, 7.2, zi, d); F.rect('cal', C + ra, a1, 7.2, zi, d)
    F.plano('cal', [(C, zg1), (a0, zg0), (a0, zi)] + aa[:h - 1:-1], d); F.plano('cal', [(a1, zi), (a1, zg0), (C, zg1)] + aa[h::-1], d)
    r1, d1 = abocinado(F, C, ra, 7.25, zi, 2 if cerca else 1, .2 if cerca else .4, .3 if cerca else .6, d); fondo(F, 'cal', C, r1, 7.25, zi, d1); guardapolvo(F, C, ra + .05, zi, .16, d, d + .16)
    zr, rr = 9.55, 2.1; k = 20 if cerca else 12; F.plano('vidrio', [(C + rr * math.cos(2 * math.pi * i / k), zr + rr * math.sin(2 * math.pi * i / k)) for i in range(k)], d1 + .03); aro(F, 'cal', C, zr, rr, .22, d1 + .22, p=.2)
    if cerca:
        for i in range(16): t = 2 * math.pi * (i + .5) / 16; barra(F, 'cal', (C + .98 * math.cos(t), zr + .98 * math.sin(t)), (C + 2.1 * math.cos(t), zr + 2.1 * math.sin(t)), .11, d1 + .03, d1 + .14)
        for i in range(8): t = 2 * math.pi * i / 8; aro(F, 'cal', C + .76 * math.cos(t), zr + .76 * math.sin(t), .19, .09, d1 + .16, 8)
        aro(F, 'cal', C, zr, .34, .1, d1 + .14, 10); F.plano('cal', [(C - .45, 14.35), (C + .45, 14.35), (C + .45, 14.55), (C - .45, 14.55)], d + .1); F.plano('cal-sombra', [(C - .4, 14.6), (C + .4, 14.6), (C + .55, 15.3), (C, 15.0), (C - .55, 15.3)], d + .1); F.rect('cal-sombra', C - .06, C + .06, 14.9, 15.7, d + .13); F.rect('cal-sombra', C - .24, C + .24, 15.35, 15.46, d + .13)
    else:
        for i in range(6): t = math.pi * i / 6; barra(F, 'cal', (C - 2.1 * math.cos(t), zr - 2.1 * math.sin(t)), (C + 2.1 * math.cos(t), zr + 2.1 * math.sin(t)), .14, 0, d1 + .08, False)
    for sg in (-1, 1):
        p, q = (C + sg * (C - TW), zg0), (C, zg1); barra(F, 'cal', *((p, q) if sg < 0 else (q, p)), .34, -.4, d + .3)

    # ---- nave alta, laterales y ábside
    D0, D1, R = -7, -39.0, L / 2; re = 3.2; ZL, ZA, ZE, ZR = 6.3, 7.2, 12.4, 16.4; na = 12 if cerca else 8
    cx = lambda r, i: (C + r * math.cos(math.pi * i / na), D1 - r * math.sin(math.pi * i / na)); P = lambda s, dd, z: (*F.l.p(s, dd), z)
    for sg in (-1, 1):
        s = L if sg > 0 else 0; W = lin(F.l.p(s, D0), F.l.p(s, D1)) if sg > 0 else lin(F.l.p(s, D1), F.l.p(s, D0)); W.rect('cal', 0, W.L, -3, ZL, 0); W.bloque('cal', 0, W.L, ZL - .34, ZL - .16, .16); W.bloque('cal', 0, W.L, ZL - .16, ZL, .3); W.rect('concreto', 0, W.L, -3, .35, .05); p = W.L / 5
        for i in range(5):
            x = p * (i + .5); aro(W, 'cal', x, 4.35, .42, .14, .12, 12 if cerca else 6, .12); kk = 12 if cerca else 6; W.plano('vidrio', [(x + .42 * math.cos(2 * math.pi * j / kk), 4.35 + .42 * math.sin(2 * math.pi * j / kk)) for j in range(kk)], .03)
            if cerca: [barra(W, 'cal', (x - .42 * math.cos(math.pi * j / 4), 4.35 - .42 * math.sin(math.pi * j / 4)), (x + .42 * math.cos(math.pi * j / 4), 4.35 + .42 * math.sin(math.pi * j / 4)), .04, 0, .06, False) for j in range(4)]
            if i: W.bloque('cal', p * i - .28, p * i + .28, -3, ZL - .34, .14)
        x = p * 1.5 if sg > 0 else W.L - p * 1.5
        if sg > 0: fondo(W, 'madera', x, .62, 0, 2.1, .03, .1); guardapolvo(W, x, .62, 2.1, .2, 0, .14, .1, 0)
        s2 = L - re if sg > 0 else re; V = lin(F.l.p(s2, D0), F.l.p(s2, D1)) if sg > 0 else lin(F.l.p(s2, D1), F.l.p(s2, D0))
        for i in range(5):
            x = p * (i + .5); a, b = p * i, p * (i + 1)
            if cerca: muro_arco(V, 'cal', a, b, ZL, ZE, x, .62, 7.55, 10.0, 0); r2, d2 = abocinado(V, x, .62, 7.55, 10.0, 1, .1, .3, 0); fondo(V, 'vidrio', x, r2, 7.55, 10.0, d2); [V.rect('hierro', x - r2, x + r2, z, z + .03, d2 + .03) for z in (8.1, 8.7, 9.3, 9.9)]
            else: V.rect('cal', a, b, ZL, ZE, 0); fondo(V, 'vidrio', x, .55, 7.55, 10.0, .04)
            if i: V.bloque('cal', a - .24, a + .24, ZL, ZE - .5, .2)
        q = [P(s + sg * .4, D0, ZL), P(s + sg * .4, D1, ZL), P(s2, D1, ZA), P(s2, D0, ZA)]; M.cara('zinc-verde', q[::-1] if sg > 0 else q)
        e = sg * (R - re + .45); q = [P(C + e, D0, ZE), P(C + e, D1, ZE), P(C, D1, ZR), P(C, D0, ZR)]; M.cara('zinc-verde', q[::-1] if sg > 0 else q); b_ = [P(C + e, D0, ZE), P(C + e, D1, ZE), P(C + e - sg * .5, D1, ZE - .05), P(C + e - sg * .5, D0, ZE - .05)]; M.cara('cal', b_ if sg > 0 else b_[::-1])
        q = [P(C + sg * (C - TW), -.35, zg0), P(C + sg * (C - TW), D0, zg0), P(C, D0, zg1 - .05), P(C, -.35, zg1 - .05)]; M.cara('zinc-verde', q[::-1] if sg > 0 else q)
        if cerca:                                      # hiladas de la lámina
            for j in range(1, 7): t = j / 7; f = lambda t, dd, h: P(C + e * (1 - t), dd, ZE + (ZR - ZE) * t + h); q = [f(t, D0, .03), f(t, D1, .03), f(t + .012, D1, .05), f(t + .012, D0, .05)]; M.cara('zinc-verde-hondo', q[::-1] if sg > 0 else q)
    M.cara('cal', [P(L - TW, D0, 12), P(TW, D0, 12), P(TW, D0, zg0), P(C, D0, zg1 - .05), P(L - TW, D0, zg0)])
    for s0, s1 in ((re - .5, TW), (L - TW, L - re + .5)): M.cara('cal', [P(s0, D0, ZL), P(s1, D0, ZL), P(s1, D0, 13.6), P(s0, D0, 12.4)])
    for i in range(na):
        (a, b), (c, e) = cx(R, i), cx(R, i + 1); W = lin(F.l.p(a, b), F.l.p(c, e)); W.rect('cal', 0, W.L, -3, ZL, 0); W.rect('cal', 0, W.L, ZL - .3, ZL, .2)
        (u, v), (w, x) = cx(R - re, i), cx(R - re, i + 1); V = lin(F.l.p(u, v), F.l.p(w, x)); V.rect('cal', 0, V.L, ZL, ZE, 0); (i % 2 == 0 or not cerca) and fondo(V, 'vidrio', V.L / 2, min(.5, V.L * .32), 7.6, 10.0, .04)
        M.cara('zinc-verde', [P(*cx(R + .3, i), ZL), P(*cx(R + .3, i + 1), ZL), P(w, x, ZA), P(u, v, ZA)]); M.cara('zinc-verde', [P(*cx(R - re + .45, i), ZE), P(*cx(R - re + .45, i + 1), ZE), P(C, D1, ZR)])
    return M
