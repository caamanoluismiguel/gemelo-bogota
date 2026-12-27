"""Santuario del Carmen. Planta: Catastro. Fachada occidental, torre y pináculos: forma y conteo de fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, revolucion, barra

PROCEDENCIA = ('MEDIDO: contorno del templo, ancho y saliente de la torre, retranqueos del costado sur, Catastro Bogotá. '
               'DEDUCIDO: alturas, franjas, portadas, torre, reloj, pináculos y escalinata por proporción con el frente de torre de 8,2 m y con personas en las fotos de Commons; portada norte por simetría, visible en escorzo; ese frente norte se sale unos 6 m del contorno de Catastro. '
               'SUPUESTO: número y forma de las capillas del costado sur lejos de la esquina, costado norte, ábside y cubiertas, que no se ven en las fotos.')
HUELLAS = [590202, 590213]
FOTOS = ['Exterior of the Iglesia de Nuestra Señora del Carmen, Bogotá, 2017.jpg', 'Iglesia de Carmen - panoramio (1).jpg', 'Iglesia de Carmen - panoramio.jpg']
ORIGEN = (-74.07475, 4.59447)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 43.1, 'altura_tipo': 'deducida'}
COLORES = {'crema': ((230, 219, 194), .9, 0), 'rojo': ((160, 72, 66), .9, 0), 'basa': ((128, 128, 112), .95, 0), 'rosa': ((224, 194, 164), .85, 0),
           'puerta': ((44, 70, 52), .6, 0), 'hueco': ((30, 32, 38), .7, 0), 'techo': ((132, 116, 106), .95, 0), 'oro': ((196, 160, 84), .7, 0),
           'hierro': ((46, 42, 38), .6, .4), 'fresco': ((186, 160, 122), .8, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'santuario-carmen-huella.json')))['piezas']
m = Marco(0, 0, -30)
c = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c(-51, -29, 2.2), c(-18, -6, 19), 23), (c(-55, -60, 52), c(-2, -3, 10), 38), (c(-42, -17, 3.5), c(-22, -6, 11.5), 27)]
SOL = -75
PISO, ZP, ZA, ZT = 2.4, 5.0, 14.6, 17.0          # piso de las puertas, remate del zócalo, cornisa de las naves laterales, cornisa del cuerpo bajo
T0 = -1.0                                        # eje de la torre y la nave
PASO = .62                                       # alto de cada franja


def hacer(cerca=True):
    M = Malla('santuario-carmen'); SG = 10 if cerca else 5
    r = lambda u0, u1, v0, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]

    def lados(P):
        return [Muro(M, m(*P[i]), m(*P[(i + 1) % len(P)]), SG) for i in range(len(P))]

    def franjas(P, z0, z1, tapa='techo', zinc=None):
        """Muro a franjas: cada hilada es su propia cara, sin planos encimados."""
        paso = PASO if cerca else PASO * 2
        for W in lados(P):
            z, k = z0, int(z0 / paso)
            while z < z1 - .02:
                t = min((k + 1) * paso, z1)
                if t - z > .02: M.cara('rojo' if k % 2 else 'crema', [W.g(0, 0, z), W.g(W.L, 0, z), W.g(W.L, 0, t), W.g(0, 0, t)]); z = t
                k += 1
        M.cara(tapa, [(*m(*p), z1) for p in P])

    def liso(mat, P, z0, z1, tapa=None): M.prisma(mat, [m(*p) for p in P], z0, z1, tapa, base=z0 > 1)

    def crece(P, x):
        cu, cv = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        n = len(P); q = []
        for i in range(n):
            a, b, e = P[i - 1], P[i], P[(i + 1) % n]
            n1 = ((b[1] - a[1]), -(b[0] - a[0])); n2 = ((e[1] - b[1]), -(e[0] - b[0]))
            l1, l2 = math.hypot(*n1), math.hypot(*n2); n1 = (n1[0] / l1, n1[1] / l1); n2 = (n2[0] / l2, n2[1] / l2)
            k = x / (1 + n1[0] * n2[0] + n1[1] * n2[1]); q.append((b[0] + (n1[0] + n2[0]) * k, b[1] + (n1[1] + n2[1]) * k))
        return q

    def corona(P, z, alto=.9, vuelo=.5, arcos=True, tapa='crema'):
        """Cornisa escalonada con filete dorado, canecillos y arquillos colgantes."""
        for a, b, x, mt in (((0, .35, .12, 'crema'), (.35, .5, .16, 'oro'), (.5, .72, .3, 'crema'), (.72, 1, 1, 'crema')) if cerca else ((0, 1, .8, 'crema'),)):
            liso(mt, crece(P, vuelo * x), z + alto * a, z + alto * b, tapa)
        if cerca:
            for W in lados(P):
                if W.L < .5 or (W.L > 8 and W.l.n[1] > 0): continue      # el costado norte va liso
                n = max(1, round(W.L / (.62 if W.L < 9 else 1.3))); w = W.L / n
                for i in range(n):
                    s = (i + .5) * w; x0, x1, d, y0, y1 = s - w * .2, s + w * .2, vuelo * .8, z + alto * .48, z + alto * .72
                    W.plano('crema', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], d)
                    for x, o in ((x0, 1), (x1, -1)): q = [W.g(x, 0, y0), W.g(x, d, y0), W.g(x, d, y1), W.g(x, 0, y1)]; M.cara('crema', q[::o])
                    M.cara('crema', [W.g(x0, 0, y0), W.g(x1, 0, y0), W.g(x1, d, y0), W.g(x0, d, y0)])
                    if arcos: W.plano('crema', [(s, z - .75), (s + w * .2, z - .32), (s + w / 2, z), (s - w / 2, z), (s - w * .2, z - .32)], .07)

    def torsa(u, v, z0, z1, ra=.17, lisa=False):
        x, y = m(u, v)
        if not cerca: revolucion(M, 'crema', x, y, [(ra, z0), (ra, z1)], 3); return
        n = 0 if lisa else int((z1 - z0 - 1.1) / .7); p = [(ra * 1.7, z0), (ra * 1.7, z0 + .3), (ra, z0 + .5)]
        for i in range(n):
            z = z0 + .5 + (z1 - z0 - 1.1) * i / n; p += [(ra * 1.15, z + .2), (ra * .76, z + .54)]
        revolucion(M, 'crema', x, y, p + [(ra, z1 - .6), (ra * 1.9, z1 - .12), (ra * 1.9, z1)], 4 if lisa else 5)

    def pinaculo(u, v, z, e=1.0, dado=True):
        """Dado con cornisa, templete de cuatro columnillas con gabletes, aguja y florón."""
        w = .62 * e
        if dado:
            liso('crema', r(u - w, u + w, v - w, v + w), z, z + 1.25 * e)
            if cerca:
                liso('crema', r(u - w * 1.22, u + w * 1.22, v - w * 1.22, v + w * 1.22), z + 1.25 * e, z + 1.45 * e)
                for W in lados(r(u - w, u + w, v - w, v + w)): W.plano('rojo', [(W.L / 2, z + .25 * e), (W.L * .82, z + .62 * e), (W.L / 2, z + 1.0 * e), (W.L * .18, z + .62 * e)], .04)
            z += 1.45 * e
        a, h = .46 * e, 1.35 * e
        for gu in (-1, 1):
            for gv in (-1, 1):
                if cerca: revolucion(M, 'crema', *m(u + gu * a, v + gv * a), [(.1 * e, z), (.08 * e, z + h)], 4)
                else: M.cara('crema', [(*m(u + gu * a - .1, v + gv * a + .1), z), (*m(u + gu * a + .1, v + gv * a - .1), z), (*m(u + gu * a + .1, v + gv * a - .1), z + h), (*m(u + gu * a - .1, v + gv * a + .1), z + h)][::1 if gu < 0 else -1])
        b = .58 * e; Q = r(u - b, u + b, v - b, v + b)
        M.cara('crema', [(*m(*p), z + h) for p in Q[::-1]])
        for W in lados(Q):                       # gablete por cara y faldones que suben a la aguja
            L = W.L
            if not cerca: M.cara('crema', [W.g(0, 0, z + h), W.g(L, 0, z + h), W.g(L / 2, -b, z + h + 2.9 * e)]); continue
            M.cara('crema', [W.g(0, 0, z + h), W.g(L, 0, z + h), W.g(L / 2, 0, z + h + .85 * e)])
            if cerca: W.plano('hueco', [(L / 2 - .24 * e, z + h * .3), (L / 2 + .24 * e, z + h * .3), (L / 2 + .24 * e, z + h), (L / 2, z + h + .42 * e), (L / 2 - .24 * e, z + h)], .02)
            tip = W.g(L / 2, -b, z + h + 2.7 * e)
            M.cara('crema', [W.g(0, 0, z + h), W.g(L / 2, 0, z + h + .85 * e), tip]); M.cara('crema', [W.g(L / 2, 0, z + h + .85 * e), W.g(L, 0, z + h), tip])
        zt = z + h + 2.6 * e
        if cerca: revolucion(M, 'crema', *m(u, v), [(.07 * e, zt - .1), (.2 * e, zt + .12), (.1 * e, zt + .25), (.24 * e, zt + .42), (0, zt + .5)], 4)

    def calado(W, s0, s1, za, zb, h=1.35):
        """Antepecho calado de círculos; za y zb son los pisos en cada extremo (sirve inclinado)."""
        zf = lambda s: za + (zb - za) * (s - s0) / (s1 - s0)
        for a, b, d in ((0, .22, .16), (h - .2, h, .16)):
            M.cara('crema', [W.g(s0, d, za + a), W.g(s1, d, zb + a), W.g(s1, d, zb + b), W.g(s0, d, za + b)])
            M.cara('crema', [W.g(s0, d, za + b), W.g(s1, d, zb + b), W.g(s1, -d, zb + b), W.g(s0, -d, za + b)])
            M.cara('crema', [W.g(s1, -d, zb + a), W.g(s0, -d, za + a), W.g(s0, -d, za + b), W.g(s1, -d, zb + b)])
        n = max(1, round((s1 - s0) / (h * .84)))
        for i in range(n):
            s = s0 + (i + .5) * (s1 - s0) / n; z = zf(s) + h / 2; ro, ri = h * .36, h * .23; q = 6 if cerca and (W.L < 8 or W.l.n[1] < 0) else 0
            for t in range(q):
                a, b = 2 * math.pi * t / q, 2 * math.pi * (t + 1) / q
                P = [(s + ri * math.cos(a), z + ri * math.sin(a)), (s + ro * math.cos(a), z + ro * math.sin(a)), (s + ro * math.cos(b), z + ro * math.sin(b)), (s + ri * math.cos(b), z + ri * math.sin(b))]
                W.plano('crema', P, .08); W.plano('crema', P[::-1], -.08)
        if not q: M.cara('crema', [W.g(s0, 0, za + .2), W.g(s1, 0, zb + .2), W.g(s1, 0, zb + h - .2), W.g(s0, 0, za + h - .2)])

    def aro(W, mat, s, z, ra, w, d, n=12, k=1.0, t0=0.0, t1=2 * math.pi, canto=True):
        """Aro liviano: cara de frente y canto exterior."""
        q = lambda x, i: (s + x * math.cos(t0 + (t1 - t0) * i / n), z + k * x * math.sin(t0 + (t1 - t0) * i / n))
        for i in range(n):
            e, f = q(ra + w, i), q(ra + w, i + 1); W.plano(mat, [q(ra, i), e, f, q(ra, i + 1)], d)
            if canto: M.cara(mat, [W.g(e[0], d - .2, e[1]), W.g(f[0], d - .2, f[1]), W.g(f[0], d, f[1]), W.g(e[0], d, e[1])])

    def lanceta(W, s, z0, zi, w, vid='hueco'):
        W.ojiva(vid, s, z0, zi, w, .03)
        if cerca:
            for g in (-1, 1): W.bloque('crema', s + g * (w + .1) - .1, s + g * (w + .1) + .1, z0 - .1, zi, .14)
            arco(W, 'crema', s, zi, w, .2, .16, 3 if cerca else 1)

    def arco(W, mat, s, zi, w, g, d, n=None):
        """Moldura apuntada con canto."""
        n = n or (5 if cerca else 2)
        pt = lambda R, t, sg: (s + sg * (-w + (2 * w) * math.cos(t) * 1 + (R - 0) * math.cos(t)), zi + (2 * w + R) * math.sin(t))
        for sg in (-1, 1):
            T = [math.pi / 3 * i / n for i in range(n + 1)]
            for a, b in zip(T, T[1:]):
                q = [pt(0, a, sg), pt(g, a, sg), pt(g, b, sg), pt(0, b, sg)]
                q = [(s if (x - s) * sg < 0 else x, z) for x, z in q]
                if sg < 0: q = q[::-1]
                W.plano(mat, q, d)
                e, f = (q[1], q[2])
                M.cara(mat, [W.g(e[0], 0, e[1]), W.g(f[0], 0, f[1]), W.g(f[0], d, f[1]), W.g(e[0], d, e[1])])

    def portada(W, s, d=0.0):
        """Puerta verde, dintel tallado, fresco en ojiva y gablete con estrella."""
        w = 1.25; z0 = PISO; zd = z0 + 3.9; zi = zd + .75
        W.bloque('rosa', s - w - .5, s - w, z0, zd, .42); W.bloque('rosa', s + w, s + w + .5, z0, zd, .42)
        W.rect('puerta', s - w, s + w, z0, zd, .1)
        if cerca:
            for g in (-1, 1):
                for z in (.5, 2.3): aro(W, 'crema', s + g * .62, z0 + z + .55, .3, .05, .13, 8, 1.5, canto=False)
                W.rect('hueco', s + g * .02 - .02, s + g * .02 + .02, z0, zd, .14)
        W.bloque('rosa', s - w - .62, s + w + .62, zd, zd + .4, .5); W.bloque('rosa', s - w - .72, s + w + .72, zd + .4, zi, .62)
        ap = zi + 5.6; R = w + .55
        # tímpano del gablete detrás del arco
        W.plano('rosa', [(s - R - .1, zi), (s + R + .1, zi), (s + R * .72, zi + 1.9), (s, ap - .3), (s - R * .72, zi + 1.9)], .2)
        W.ojiva('fresco', s, zi, zi + .05, w, .26); arco(W, 'rosa', s, zi + .05, w, .34, .42)
        for sg in (-1, 1):                       # aristas del gablete con frondas
            q = [(s + sg * (R + .1), zi + 1.1), (s, ap - .2), (s, ap + .35), (s + sg * (R + .35), zi + 1.1)]
            if sg > 0: q = q[::-1]
            W.plano('rosa', q, .5)
            for i in (0, 2): a, b = q[i], q[i + 1]; M.cara('rosa', [W.g(a[0], .15, a[1]), W.g(b[0], .15, b[1]), W.g(b[0], .5, b[1]), W.g(a[0], .5, a[1])])
            if cerca:
                for i in range(7):
                    t = (i + .6) / 7.4; W.bloque('crema', *sorted((s + sg * (R + .32) * (1 - t), s + sg * ((R + .32) * (1 - t) + .24))), zi + 1.35 + (ap - zi - 1.1) * t, zi + 1.6 + (ap - zi - 1.1) * t, .46, .24)
                W.bloque('rosa', s + sg * (R + .42) - .14, s + sg * (R + .42) + .14, zi, zi + 2.3, .5); x, y = W.l.p(s + sg * (R + .42), .3)
                revolucion(M, 'rosa', x, y, [(.24, zi + 2.3), (.05, zi + 3.1), (.12, zi + 3.2), (0, zi + 3.35)], 4)
        x, y = W.l.p(s, .3)
        if cerca: revolucion(M, 'crema', x, y, [(.1, ap), (.26, ap + .3), (.12, ap + .5), (.3, ap + .75), (0, ap + 1.0)], 6 if cerca else 3)
        aro(W, 'crema', s, zi + 3.15, .48, .14, .32) if cerca else None
        W.plano('hierro', [(s + (.42 if i % 2 == 0 else .17) * math.sin(math.pi * i / 5), zi + 3.15 + (.42 if i % 2 == 0 else .17) * math.cos(math.pi * i / 5)) for i in range(10)][::-1], .27)

    # 1. Naves: lateral sur y norte, central y cabecera. Zócalo gris y remate crema como en la esquina
    base = r(-21.3, 24.5, -13.2, 9.35)
    liso('basa', crece(base, .18), -3, PISO - .1); franjas(base, PISO - .1, ZA)
    corona(base, ZA, .8, .45, True, 'techo')
    nave = r(-20.5, 17, T0 - 5.2, T0 + 5.2); ZN = 19.4
    franjas(nave, ZA, ZN); corona(nave, ZN, .8, .45, False, 'techo')
    u0, u1, a, b = -19.5, 16.6, T0 - 4.6, T0 + 4.6
    for q in ([(u0, a, 0), (u1, a, 0), (u1, T0, 2.2), (u0, T0, 2.2)], [(u1, b, 0), (u0, b, 0), (u0, T0, 2.2), (u1, T0, 2.2)], [(u0, b, 0), (u0, a, 0), (u0, T0, 2.2)], [(u1, a, 0), (u1, b, 0), (u1, T0, 2.2)]):
        M.cara('techo', [(*m(p[0], p[1]), ZN + .82 + p[2]) for p in q])
    for S_ in (0, 2):                            # claristorio con antepecho y pináculos
        W = lados(nave)[S_]; n = 6; L = W.L
        for i in range(n):
            s = 4.5 + (L - 5) * i / n; e = (L - 5) / n
            calado(W, s + .7, s + e - .7, ZN + .8, ZN + .8, 1.15)
            for x in () if S_ == 2 else (-.75, .75) if cerca else (0,): lanceta(W, s + e / 2 + x, ZA + 1.6, ZA + 3.3, .42)
        W = lados(base)[S_]; L = W.L
        for i in range(7):
            s = .8 + (L - 1.6) * i / 7; e = (L - 1.6) / 7; calado(W, s + .7, s + e - .7, ZA + .8, ZA + .8, 1.25)
    for sg in (-1, 1):
        for i in range(6): pinaculo(-15.9 + 5.43 * i, T0 + sg * 5.0, ZN + .8, .95)
        for i in range(1, 8): pinaculo(-20.5 + 6.32 * i, -12.9 if sg < 0 else 9.05, ZA + .8, 1.0)
    # linterna con aguja roja y cruz sobre la cubierta
    x, y = m(4.0, T0); z = ZN + 2.5
    revolucion(M, 'crema', x, y, [(1.3, z), (1.3, z + 1.0), (1.5, z + 1.1), (1.5, z + 1.3)], 8)
    for i in range(8 if cerca else 0): t = math.pi / 4 * i + .39; revolucion(M, 'crema', x + 1.15 * math.cos(t), y + 1.15 * math.sin(t), [(.12, z + 1.3), (.12, z + 3.0)], 3)
    revolucion(M, 'hueco', x, y, [(.75, z + 1.3), (.75, z + 3.0)], 6)
    revolucion(M, 'crema', x, y, [(1.1, z + 3.0), (1.5, z + 3.0), (1.5, z + 3.5), (1.2, z + 3.6)], 8); revolucion(M, 'rojo', x, y, [(1.15, z + 3.6), (.12, z + 6.4), (0, z + 6.5)], 8)
    barra(M, 'crema', (x, y, z + 6.3), (x, y, z + 8), .08); a, b = m(4.0, T0 - .5), m(4.0, T0 + .5); barra(M, 'crema', (*a, z + 7.4), (*b, z + 7.4), .08)

    # 2. Capillas del costado sur, poligonales, con vitral alto
    for i in range(4):
        a = -18.0 + 5.75 * i; P = [(a + 1.1, -16.95), (a + 4.6, -16.95), (a + 5.75, -13.1), (a, -13.1)]
        liso('basa', crece(P, .15), -3, PISO - .3); franjas(P, PISO - .3, 11.4); corona(P, 11.4, .7, .45, False, 'techo')
        for W in lados(P):
            if W.L < 5 and W.l.n[1] * .866 + W.l.n[0] * .5 < .1: lanceta(W, W.L / 2, 5.4, 9.2, .5)
    # cuerpo alto del crucero sur
    P = r(5.2, 14.2, -17.0, -12.5); liso('basa', crece(P, .15), -3, PISO); franjas(P, PISO, ZA); corona(P, ZA, .8, .45, True, 'techo')
    W = lados(P)[0]; calado(W, 1.3, W.L - 1.3, ZA + .8, ZA + .8, 1.25); W.vano('hueco', W.L / 2, 9.6, 9.6, 1.2, .03); W.plano('hueco', [(W.L / 2 + 1.2 * math.cos(-math.pi * i / 8), 9.6 + 1.2 * math.sin(-math.pi * i / 8)) for i in range(8, -1, -1)], .03); W.anillo('crema', W.L / 2, 9.6, 1.2, .35, .2, 0, 2 * math.pi)
    for u in (5.9, 13.5): pinaculo(u, -16.4, ZA + .8, 1.05)
    W = lados(P)[3]; calado(W, .3, W.L - 1.3, ZA + .8, ZA + .8, 1.25)

    # 3. Fachada occidental: s crece hacia el sur
    for sg in (-1, 1):
        e = -13.2 if sg < 0 else 9.35            # borde exterior de cada nave lateral
        pc = e - sg * .75; P = r(-21.95, -20.2, pc - .85, pc + .85)
        liso('basa', crece(P, .2), -3, PISO); liso('crema', crece(P, .16), PISO, ZP); liso('crema', crece(P, .3), ZP, ZP + .25) if cerca else None
        franjas(P, ZP + .25, ZA + .1); corona(P, ZA + .1, .95, .45, True)
        if cerca:
            for W in lados(P)[3:] + (lados(P)[:1] if sg < 0 else []):
                aro(W, 'rosa', W.L / 2, 3.75, .33, .2, .24, 10); W.plano('basa', [(W.L / 2 + .3 * math.cos(math.pi * i / 5), 3.75 + .3 * math.sin(math.pi * i / 5)) for i in range(10)], .2)
        for u, v in ((-22.05, pc - .95), (-22.05, pc + .95), (-20.6, e + sg * .2)): torsa(u, v, ZP + .25, ZA - .1)
        pinaculo(-21.1, pc, ZA + 1.05, 1.25)
        v1, v0 = max(pc - sg * .85, T0 + sg * 6.6), min(pc - sg * .85, T0 + sg * 6.6)
        W = Muro(M, m(-21.33, v1), m(-21.33, v0), SG)
        z1, z0 = ZT, ZA + .75
        za, zb = (z0, z1) if sg > 0 else (z1, z0)
        # hastial inclinado de la nave lateral, cornisa y antepecho calado
        for k in range(4):
            f = lambda s: za + (zb - za) * s / W.L
            t0, t1 = k / 4, (k + 1) / 4
            M.cara('rojo' if k % 2 else 'crema', [W.g(0, .02, ZA + (za - ZA) * t0), W.g(W.L, .02, ZA + (zb - ZA) * t0), W.g(W.L, .02, ZA + (zb - ZA) * t1), W.g(0, .02, ZA + (za - ZA) * t1)])
        for h0, h1, d in ((-.1, .2, .2), (.2, .5, .5)):
            M.cara('crema', [W.g(0, d, za + h0), W.g(W.L, d, zb + h0), W.g(W.L, d, zb + h1), W.g(0, d, za + h1)])
            M.cara('crema', [W.g(0, d, za + h1), W.g(W.L, d, zb + h1), W.g(W.L, -.8, zb + h1), W.g(0, -.8, za + h1)])
            M.cara('crema', [W.g(W.L, d, zb + h0), W.g(0, d, za + h0), W.g(0, 0, za + h0), W.g(W.L, 0, zb + h0)])
        M.cara('crema', [W.g(W.L, -.8, ZA), W.g(0, -.8, ZA), W.g(0, -.8, za + .5), W.g(W.L, -.8, zb + .5)])
        calado(W, 0, W.L, za + .5, zb + .5, 1.5)
        portada(W, W.L / 2 + sg * .05)
    # torrecillas ochavadas con saeteras
    for sg in (-1, 1):
        cu, cv, R = -22.0, T0 + sg * 4.9, 2.55
        P = [(cu + R * math.cos(math.pi / 8 + math.pi / 4 * i), cv + R * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
        liso('basa', crece(P, .2), -3, PISO); liso('crema', crece(P, .16), PISO, ZP); liso('crema', crece(P, .3), ZP, ZP + .25) if cerca else None
        franjas(P, ZP + .25, ZT); corona(P, ZT, .95, .4)
        revolucion(M, 'crema', *m(cu, cv), [(1.7, ZT + .95), (1.5, ZT + 1.6), (.5, ZT + 1.9), (.7, ZT + 2.3), (0, ZT + 2.4)], 8)
        for W in lados(P):
            nu, nv = W.l.n[0] * .866 - W.l.n[1] * .5, W.l.n[0] * .5 + W.l.n[1] * .866
            if nu > -.5 or nv * sg < .5: continue
            for z in ((6.6, 10.4, 14.0) if cerca else (10.4,)): lanceta(W, W.L / 2, z, z + 1.1, .16)
            if cerca:
                for g in (-.45, .45): W.ojiva('rosa', W.L / 2 + g, 3.0, 4.0, .26, .22)
        torsa(cu - .4, cv + sg * 2.65, ZP + .25, ZT)

    # 4. Cuerpo bajo de la torre: Catastro da 8,2 m de frente
    a, b = T0 - 4.1, T0 + 4.1
    P = r(-27.0, -19.5, a + .5, b - .5); liso('basa', crece(P, .1), -3, PISO); franjas(P, PISO, ZT); corona(P, ZT, 1.0, .6)
    for sg in (-1, 1):
        pc = T0 + sg * 3.3; Q = r(-27.6, -25.6, pc - .8, pc + .8)
        liso('basa', crece(Q, .2), -3, PISO); liso('crema', crece(Q, .16), PISO, ZP); liso('crema', crece(Q, .3), ZP, ZP + .25)
        franjas(Q, ZP + .25, ZT - 1.9); liso('crema', crece(Q, .1), ZT - 1.9, ZT - .9); corona(Q, ZT, 1.05, .6, False)
        for W in lados(crece(Q, .1)):            # gabletes con azulejo en el remate del contrafuerte
            M.cara('crema', [W.g(0, .22, ZT - 1.0), W.g(W.L, .22, ZT - 1.0), W.g(W.L / 2, .22, ZT - .1)]); 
            if cerca: W.bloque('crema', -.1, W.L + .1, ZT - 1.15, ZT - 1.0, .24); W.plano('oro', [(W.L / 2, ZT - 1.8), (W.L / 2 + .28, ZT - 1.5), (W.L / 2, ZT - 1.2), (W.L / 2 - .28, ZT - 1.5)], .04)
        for v in (pc - .85, pc + .85): torsa(-27.7, v, ZP + .25, ZT - 1.9)
        # santo en ménsula bajo doselete, solo como bulto
        if not cerca: continue
        x, y = m(-28.0, pc)
        revolucion(M, 'crema', x, y, [(.08, 9.0), (.4, 9.7), (.4, 9.9)], 6); revolucion(M, 'crema', x, y, [(.27, 9.9), (.22, 10.9), (.26, 11.2), (.1, 11.4), (.14, 11.6), (0, 11.8)], 6)
        revolucion(M, 'crema', x, y, [(.42, 12.0), (.42, 12.2), (.05, 13.3), (0, 13.4)], 4, math.pi / 12)
    W = Muro(M, m(-27.0, T0 + 2.5), m(-27.0, T0 - 2.5), SG); s = 2.5; portada(W, s)
    zr = 14.75; n = 16 if cerca else 8                # rosetón
    W.plano('hueco', [(s + .85 * math.cos(2 * math.pi * i / n), zr + .85 * math.sin(2 * math.pi * i / n)) for i in range(n)], .05); aro(W, 'crema', s, zr, .85, .18, .22, n)
    if cerca:
        for i in range(12): aro(W, 'rojo' if i % 2 else 'crema', s, zr, 1.03, .36, .14, 2, 1, math.pi / 6 * i, math.pi / 6 * (i + 1))
        for i in range(4): t = math.pi / 4 * i; W.plano('crema', [(s + x * math.cos(t) - y * math.sin(t), zr + x * math.sin(t) + y * math.cos(t)) for x, y in ((-.85, -.04), (.85, -.04), (.85, .04), (-.85, .04))], .08)

    # 5. Torre: dos pisos de vanos, balcones de esquina, reloj y aguja
    tu, tv, h = -23.4, T0, 3.25; z0 = ZT + 1.0; z1, z2 = 22.2, 28.6
    P = r(tu - h, tu + h, tv - h, tv + h); liso('crema', crece(P, .45), z0, z0 + .5); liso('crema', crece(P, .2), z0 + .5, z0 + 1.1)
    N_ = r(tu - h + .75, tu + h - .75, tv - h + .75, tv + h - .75); franjas(N_, z0, 24, 'crema')
    for gu in (-1, 1):
        for gv in (-1, 1):
            pu, pv = tu + gu * (h - .65), tv + gv * (h - .65); Q = r(pu - .65, pu + .65, pv - .65, pv + .65)
            franjas(Q, z0 + 1.1, 27.0); corona(Q, 27.0, .7, .3, False)
            for x, y in ((.66, .66), (-.62, .66), (.66, -.62)): torsa(pu + gu * x, pv + gv * y, z0 + 1.1, 26.9, .15, x < 0 or y < 0)
    franjas(P, 29.0, 30.4, 'crema')
    for W in lados(P):
        s = W.L / 2; rr = 1.95; zi = 26.2
        # primer piso: tres lancetas y tres rosetas
        W.bloque('crema', 1.3, W.L - 1.3, z0 + .4, z1 - .9, -.25, -.8)
        for x in (-1.12, 0, 1.12):
            W.ojiva('hueco', s + x, z0 + 1.0, z0 + 2.5, .43, -.2); 
            if cerca: aro(W, 'oro', s + x, z0 + 3.75, .2, .12, -.12, 8); arco(W, 'crema', s + x, z0 + 2.5, .43, .13, -.12)
        for x in (-1.68, -.56, .56, 1.68) if cerca else (): xx, yy = W.l.p(s + x, -.12); revolucion(M, 'crema', xx, yy, [(.12, z0 + .9), (.08, z0 + 1.2), (.08, z0 + 2.4), (.15, z0 + 2.6)], 4)
        W.bloque('crema', 1.3, W.L - 1.3, z1 - .9, z1 - .3, -.05, -.8); W.bloque('crema', 1.3, W.L - 1.3, z1 - .3, z1, .16, -.8)
        # segundo piso: gran arco de medio punto, dos lancetas y rosetón
        W.vano('hueco', s, z1, zi, rr, -.72); W.bloque('crema', s - rr, s + rr, z1, z1 + .15, -.2, -.8)
        for x in (-1.9, 0, 1.9) if cerca else (0,): xx, yy = W.l.p(s + x, -.5); revolucion(M, 'crema', xx, yy, [(.2, z1), (.12, z1 + .3), (.12, z1 + 2.7), (.24, z1 + 3.0)], 5 if cerca else 3)
        if cerca:
            for x in (-.95, .95): arco(W, 'crema', s + x, z1 + 3.0, .72, .22, -.42)
            aro(W, 'oro', s, zi + .55, .5, .14, -.4, 14); aro(W, 'crema', s, zi + .55, .64, .28, -.34, 14)
        # enjuta: muro sobre el arco
        k = 12 if cerca else 6
        for i in range(k):
            t0, t1 = math.pi * i / k, math.pi * (i + 1) / k; q = lambda t: (s + rr * math.cos(t), zi + rr * math.sin(t))
            (ax, az), (bx, bz) = q(t0), q(t1); W.plano('crema', [(ax, az), (ax, 29.0), (bx, 29.0), (bx, bz)], 0)
            M.cara('rojo' if i % 2 else 'crema', [W.g(ax, 0, az), W.g(bx, 0, bz), W.g(bx, -.8, bz), W.g(ax, -.8, az)])
        for g in (-1, 1): W.rect('crema', *sorted((s + g * rr, s + g * W.L / 2)), zi, 29.0, 0)
        aro(W, 'crema', s, zi, rr, .38, .32, 12 if cerca else 6, 1, 0, math.pi, cerca); aro(W, 'crema', s, zi, rr + .38, .32, .62, 12 if cerca else 6, 1, 0, math.pi)
        for g in (-1, 1): W.bloque('crema', s + g * (rr + .45) - .5, s + g * (rr + .45) + .5, zi - .45, zi, .66)
    for gu in (-1, 1):                               # balcones circulares sobre las esquinas
        for gv in (-1, 1):
            x, y = m(tu + gu * (h - .35), tv + gv * (h - .35)); n = 10 if cerca else 6
            revolucion(M, 'crema', x, y, [(.2, 27.6), (.7, 28.3), (.8, 28.6), (1.2, 28.9), (1.2, 29.15), (1.1, 29.2), (1.1, 29.9), (1.25, 29.95), (1.25, 30.15), (0, 30.15)] if cerca else [(.2, 27.6), (1.15, 28.8), (1.15, 30.15), (0, 30.15)], n)
            if cerca:
                for i in range(n): t = 2 * math.pi * (i + .5) / n; revolucion(M, 'hueco', x + 1.02 * math.cos(t), y + 1.02 * math.sin(t), [(.13, 29.35), (.13, 29.78)], 4, t + math.pi / 4)
    Ro = 3.0 / math.cos(math.pi / 8); og = -math.pi / 6 + math.pi / 8; zc = 34.2
    O = [(tu + Ro * math.cos(math.pi / 8 + math.pi / 4 * i), tv + Ro * math.sin(math.pi / 8 + math.pi / 4 * i)) for i in range(8)]
    franjas(O, 30.2, zc); corona(O, zc, .9, .3)
    for i, W in enumerate(lados(O)):
        xx, yy = W.l.p(0, .05); revolucion(M, 'crema', xx, yy, [(.15, 30.2), (.13, zc)], 5 if cerca else 3)
        if i % 2 == 1:                               # reloj con gablete en las cuatro caras de la torre
            s = W.L / 2; W.bloque('crema', -.1, .22, 32.0, 33.2, .5); W.bloque('crema', W.L - .22, W.L + .1, 32.0, 33.2, .5)
            for sg in (-1, 1):
                q = [(s + sg * 1.75, 33.0), (s, 35.1), (s, 35.65), (s + sg * 1.95, 33.25)]
                if sg > 0: q = q[::-1]
                W.plano('crema', q, .62)
                for j in (0, 2): e, f = q[j], q[j + 1]; M.cara('crema', [W.g(e[0], -.3, e[1]), W.g(f[0], -.3, f[1]), W.g(f[0], .62, f[1]), W.g(e[0], .62, e[1])])
            M.cara('crema', [W.g(s - 1.4, .2, 33.4), W.g(s + 1.4, .2, 33.4), W.g(s, .2, 35.1)])
            n = 18 if cerca else 8
            W.plano('crema', [(s + 1.0 * math.cos(2 * math.pi * j / n), 32.75 + 1.0 * math.sin(2 * math.pi * j / n)) for j in range(n)], .26); aro(W, 'crema', s, 32.75, .95, .2, .4, n)
            if cerca:
                for t, l in ((1.1, .7), (2.7, .5)): W.plano('hierro', [(s - .05 * math.sin(t), 32.75 + .05 * math.cos(t)), (s + .05 * math.sin(t), 32.75 - .05 * math.cos(t)), (s + l * math.cos(t), 32.75 + l * math.sin(t))], .3)
                for j in range(12): t = math.pi / 6 * j; W.plano('hierro', [(s + a_ * math.cos(t + b_), 32.75 + a_ * math.sin(t + b_)) for a_, b_ in ((.72, -.04), (.88, -.04), (.88, .04), (.72, .04))], .3)
    zb, zt, rb = zc + .9, 41.2, 2.8
    revolucion(M, 'rojo', *m(tu, tv), [(rb, zb), (.35, zt)], 8, og)
    for i in range(8):                               # nervios y frondas
        t = og + math.pi / 4 * i; x, y = m(tu, tv); ct, st = math.cos(t), math.sin(t)
        for g in (-1, 1): M.cara('crema', [(x + (rb + .12) * ct - g * k_ * st, y + (rb + .12) * st + g * k_ * ct, zb) if o == 0 else (x + .46 * ct - g * k_ * st, y + .46 * st + g * k_ * ct, zt) for o, k_ in (((0, 0), (0, .42), (1, .12), (1, 0)) if g > 0 else ((0, .42), (0, 0), (1, 0), (1, .12)))])
        if cerca:
            for j in range(5):
                f = (j + .5) / 5; R = rb + (.4 - rb) * f + .15; revolucion(M, 'crema', x + R * ct, y + R * st, [(.05, zb + (zt - zb) * f - .12), (.19, zb + (zt - zb) * f), (0, zb + (zt - zb) * f + .16)], 4)
    x, y = m(tu, tv); revolucion(M, 'crema', x, y, [(.35, zt - .3), (.62, zt), (.45, zt + .15)], 8); revolucion(M, 'hierro', x, y, [(.5, zt + .15), (.6, zt + .3), (.15, zt + .5), (0, zt + .6)], 8)
    barra(M, 'hierro', (x, y, zt + .4), (x, y, zt + 1.9), .13); p, q = m(tu, tv - .55), m(tu, tv + .55); barra(M, 'hierro', (*p, zt + 1.35), (*q, zt + 1.35), .13)

    # 6. Escalinata hacia la esquina y muro bajo del lado norte
    n = 12 if cerca else 6; hp = PISO / n
    for i in range(n):
        z = PISO - hp * i; k = i * 4.6 / n
        liso('basa', r(-28.2 - k, -26.5, T0 - 2.3 - .5 * k, T0 + 2.3 + .35 * k), -3, z - .03)
        liso('basa', r(-22.2 - k * 1.25, -21, -11.6 - .1 * k, -7.7), -3, z)
        if z < 1.1: liso('basa', r(-28.4 - k, -22, -12.2 - .1 * k, T0 + 4.0), -3, z + .03)
    P = r(-33.0, -27.8, 3.4, 4.0); liso('crema', P, -3, 2.0); W = lados(P)[0]
    calado(W, 0, W.L, 2.0, 3.0, 1.1); liso('crema', r(-33.7, -32.9, 3.2, 4.2), -3, 3.3); liso('crema', r(-33.85, -32.75, 3.05, 4.35), 3.3, 3.5)
    return M
