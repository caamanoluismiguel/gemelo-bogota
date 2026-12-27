"""Gimnasio Moderno, edificio principal. Ladrillo, teja, pórtico claro de tres arcos y mirador blanco de techo verde. Planta: Catastro."""
import math
import random
from piezas import Malla, Marco, Muro, revolucion
from palacio_san_francisco import pared
from tecnico_central import baranda

PROCEDENCIA = ('MEDIDO: planta en T con frente de 38,5 m, pórtico de 11,5 por 2,1 m y cuerpo posterior de 32 m, dos pisos, Catastro Bogotá (536271); es la única planta del colegio que calza con ese pórtico al final del eje de entrada. '
               'DEDUCIDO: alturas, ejes de ventanas, arcos, balcón, frontón con reloj, buhardillas y mirador, por proporción con el ancho del pórtico en «Gimnasio moderno, Bogotá.JPG» y «Gimnasio Moderno, Bogotá.JPG». '
               'SUPUESTO: costados, cuerpo posterior y la forma de su cubierta, sin foto; la enredadera se simplifica en manchas y no va el busto del jardín.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.8, 'altura_tipo': 'deducida'}
HUELLAS = [536271]
FOTOS = ['File:Gimnasio moderno, Bogotá.JPG', 'File:Gimnasio Moderno, Bogotá.JPG']
ORIGEN = (-74.0556, 4.6592)
COLORES = {'ladrillo': ((156, 88, 74), .9, 0), 'ladrillo-hondo': ((122, 66, 56), .9, 0), 'cal-ocre': ((226, 180, 146), .85, 0), 'cal': ((240, 239, 234), .8, 0), 'teja': ((158, 122, 100), .9, 0),
           'teja-honda': ((116, 92, 78), .95, 0), 'zinc-verde': ((62, 138, 96), .6, .1), 'hiedra': ((74, 92, 56), .95, 0), 'vidrio': ((44, 52, 58), .2, 0), 'hierro': ((40, 52, 46), .6, .3)}
A, B = (-112.98, -4.97), (-91.53, 27.04); G = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0]))
K = Marco(*A, G); L = math.dist(A, B); C = 19.85      # u por el frente, v hacia atrás
cam = lambda u, d, z: (*K(u, -d), z)
CAMARAS = [(cam(C + 1, 38, 1.7), cam(C, 0, 7.2), 34), (cam(C + 34, 36, 30), cam(C, 6, 4), 34), (cam(C + 9, 14, 1.7), cam(C + 1, 0, 6.2), 24)]
SOL = 100
ZA, ZR, V1 = 9.0, 14.0, 16.3


def hacer(cerca=True):
    M = Malla('gimnasio'); n = 10 if cerca else 5; lin = lambda a, b: Muro(M, a, b, n); F = lin(K(0, 0), K(L, 0)); P = lambda u, v, z: (*K(u, v), z)

    def ventana(W, c, r, z0, z1, d=0.0, arco=0):
        """Ventana blanca de vidrios pequeños."""
        W.bloque('cal', c - r - .09, c + r + .09, z0 - .1, z0, d + .12, d) if cerca else None
        q = lambda e: [(c - r - e, z0), (c + r + e, z0)] + ([(c + (r + e) * math.cos(math.pi * i / 8), z1 + (r + e) * math.sin(math.pi * i / 8)) for i in range(9)] if arco else [(c + r + e, z1 + e), (c - r - e, z1 + e)])
        W.plano('cal', q(.09), d + .04); W.plano('vidrio', q(0), d + .07)
        if cerca:
            W.rect('cal', c - .05, c + .05, z0, z1, d + .13); zt = z0 + (z1 - z0) * .74; W.rect('cal', c - r, c + r, zt, zt + .09, d + .13)
            for sg in (-1, 1): W.rect('cal', c + sg * r / 2 - .018, c + sg * r / 2 + .018, z0, z1, d + .1)
            for i in range(1, 6): z = z0 + (z1 - z0) * i / 6; W.rect('cal', c - r, c + r, z - .018, z + .018, d + .1)

    def liso(W, ejes, zs=((1.3, 3.5), (5.9, 8.1)), s0=0, s1=None):
        s1 = s1 or W.L; W.rect('ladrillo', s0, s1, -3, ZA, 0); W.rect('ladrillo-hondo', s0, s1, 8.45, 8.6, .04); W.rect('ladrillo-hondo', s0, s1, -3, .45, .04)
        for x in ejes: [ventana(W, x, .47, a, b) for a, b in zs]

    # ---- fachada principal
    ej = [7.1, 10.2, 13.3, 16.4]; al = [C + sg * e for e in ej for sg in (-1, 1)]; liso(F, al)
    for x in (-4.1, -1.8, 1.8, 4.1): ventana(F, C + x, .47, 5.9, 8.1)
    F.rect('cal', C - .66, C + .66, 4.75, 8.17, .04); [F.rect('vidrio', *sorted((C + sg * .06, C + sg * .56)), 5.6, 8.05, .07) for sg in (-1, 1)]
    if cerca:
        for i in range(1, 6): F.rect('cal', C - .56, C + .56, 5.6 + i * .41, 5.63 + i * .41, .1)
        for sg in (-1, 1): F.rect('cal', C + sg * .31 - .018, C + sg * .31 + .018, 5.6, 8.05, .1); F.bloque('hierro', C + sg * 2.95 - .1, C + sg * 2.95 + .1, 7.5, 7.95, .3, .1)
    a = 3.45; F.plano('ladrillo', [(C - a, ZA - .1), (C + a, ZA - .1), (C, 10.95)], .12); F.plano('ladrillo-hondo', [(C - a + .75, ZA + .12), (C + a - .75, ZA + .12), (C, 10.6)], .15); F.plano('ladrillo', [(C - a + 1.05, ZA + .2), (C + a - 1.05, ZA + .2), (C, 10.42)], .18)
    k = 18 if cerca else 8; disco = lambda W, m, c, z, r, d, k=k: W.plano(m, [(c + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)], d)
    disco(F, 'hierro', C, 9.72, .47, .22); disco(F, 'cal', C, 9.72, .4, .25)
    if cerca:
        F.rect('hierro', C - .02, C + .02, 9.72, 10.06, .28); F.plano('hierro', [(C - .02, 9.72), (C + .02, 9.72), (C + .1, 9.95), (C + .05, 9.96)], .29)
        for i in range(12): t = math.pi * i / 6; disco(F, 'hierro', C + .34 * math.cos(t), 9.72 + .34 * math.sin(t), .03, .28, 4)
    # vertientes del frontón, metidas en el faldón
    pz = (ZR - ZA) / (V1 / 2 + .6); vv = lambda z: (z - ZA) / pz - .6
    for sg in (-1, 1):
        q = [P(C + sg * (a + .35), -.62, ZA + .06), P(C, -.62, 11.2), P(C, vv(11.2) + .1, 11.2)]; M.cara('teja', q if sg > 0 else q[::-1])
        W = lin(K(0, -.62), K(L, -.62)); q = [(C + sg * (a + .35), ZA + .06), (C, 11.2), (C, 10.95), (C + sg * (a + .35), ZA - .2)]; W.plano('hierro', q if sg > 0 else q[::-1], 0); b = [P(C + sg * (a + .35), -.62, ZA - .2), P(C, -.62, 10.95), P(C, 0, 10.95), P(C + sg * (a + .35), 0, ZA - .2)]; M.cara('ladrillo-hondo', b[::-1] if sg > 0 else b)
    # ---- enredadera sobre las alas
    az = random.Random(7)
    for sg in (-1, 1):
        for i, e in enumerate(ej):
            x0, x1 = e + .72, (ej[i + 1] - .72 if i < 3 else 18.7); hz = 7.2 + .9 * az.random(); m = 9 if cerca else 3; z_ = lambda j: hz * j / m
            q = [(x0 + az.uniform(-.12, .3) * (j > 0), z_(j)) for j in range(m + 1)]; r = [(x1 - az.uniform(-.12, .3) * (j > 0), z_(j)) for j in range(m + 1)]
            F.plano('hiedra', [(C + sg * s, z) for s, z in q[:1] + r + [((x0 + x1) / 2 + az.uniform(-.3, .3), hz + .5)] + q[:0:-1]][::sg], .1)
        m = 24 if cerca else 6; q = [(6.0 + 12.7 * j / m, 5.1 + az.uniform(0, .6)) for j in range(m + 1)]; r = [(6.0 + 12.7 * j / m, 4.35 - az.uniform(0, .5)) for j in range(m + 1)]; F.plano('hiedra', [(C + sg * s, z) for s, z in r + q[::-1]][::sg], .13)
        for _ in range(420 if cerca else 0):              # matas sueltas que le dan bulto
            i = az.randrange(5); x, z = (az.uniform(6.1, 18.7), az.uniform(4.0, 5.6)) if i == 4 else (az.uniform(ej[i] + .75, ej[i + 1] - .75 if i < 3 else 18.7), az.uniform(.1, 7.9)); w = az.uniform(.16, .34); t = az.uniform(0, 1.5); d = az.uniform(.17, .24)
            if i == 4 and any(abs(x - e) < .1 for e in ej): continue
            M.cara('hiedra', [F.g(C + sg * x + w * math.cos(t + k * math.pi / 2), d + (.16 if k in (2, 3) else 0) * az.random(), z + w * math.sin(t + k * math.pi / 2)) for k in range(4)])
    # ---- pórtico
    D = 2.1; H = 5.75; W = lin(K(C - H, -D), K(C + H, -D)); zi, zt = 2.85, 4.72

    def arcada(W, vs, d, ff=1):
        """Muro sobre columnas con arcos; ff -1 es la cara interior."""
        s = 0; f = lambda q, d: W.plano('cal-ocre', q[::ff], d)
        for c, r in vs:
            k = n if r > .5 else max(4, n // 2); ar = [(c + r * math.cos(math.pi * i / k), zi + r * math.sin(math.pi * i / k)) for i in range(k + 1)]
            f([(s, zi - .02), (c - r, zi - .02), (c - r, zt), (s, zt)], d); f(ar[::-1] + [(c + r, zt), (c - r, zt)], d); s = c + r
            if ff > 0:
                for p, q in zip(ar, ar[1:]): M.cara('cal-ocre', [W.g(p[0], d, p[1]), W.g(q[0], d, q[1]), W.g(q[0], d - .36, q[1]), W.g(p[0], d - .36, p[1])])
        f([(s, zi - .02), (W.L, zi - .02), (W.L, zt), (s, zt)], d)
    vs = [(H - 4, 1.25), (H - 2, .25), (H, 1.25), (H + 2, .25), (H + 4, 1.25)]; arcada(W, vs, 0)
    if cerca: arcada(W, vs, -.36, -1)
    for a_, b_ in ((K(C + H, -D), K(C + H, 0)), (K(C - H, 0), K(C - H, -D))): V = lin(a_, b_); arcada(V, [(D / 2, .72)], 0); cerca and arcada(V, [(D / 2, .72)], -.36, -1)
    for x in (-5.5, -2.5, -1.5, 1.5, 2.5, 5.5):
        u, v = K(C + x, -D + .2); revolucion(M, 'cal-ocre', u, v, [(.27, .1), (.27, .2), (.2, .27), (.18, 2.45), (.2, 2.5), (.2, 2.62), (.27, 2.7)] if cerca else [(.21, .1), (.2, 2.7)], 10 if cerca else 6); M.prisma('cal-ocre', K.rect(C + x - .28, C + x + .28, -D - .06, -D + .46), 2.7, 2.85, base=True)
    for x in (-5.5, 5.5): M.prisma('cal-ocre', K.rect(C + x - .2, C + x + .2, -.25, .1), 0, 2.85)
    M.prisma('cal-ocre', K.rect(C - H - .22, C + H + .22, -D - .22, .05), zt - .02, zt + .14, base=True); M.prisma('cal-ocre', K.rect(C - H - .05, C + H + .05, -D - .05, .05), zt + .1, zt + .3)
    M.prisma('cal-ocre', K.rect(C - H - .3, C + H + .3, -D - .45, .05), -3, .1)
    F.rect('cal-ocre', C - H, C + H, 0, zt, .05); [ventana(F, C + x, .5, 1.15, 3.5, .06) for x in (-4.05, 4.05)]; [ventana(F, C + x, .3, 1.15, 2.9, .06, 1) for x in (-1.95, 1.95)]
    F.rect('cal', C - .78, C + .78, .1, 3.5, .1); F.rect('vidrio', C - .7, C + .7, 2.9, 3.4, .13)
    if cerca:
        [F.rect('cal', C - .7 + i * .14 - .025, C - .7 + i * .14 + .025, 2.9, 3.4, .16) for i in range(1, 10)]; F.rect('vidrio', C - .012, C + .012, .15, 2.8, .13)
        for sg in (-1, 1): disco(W, 'cal-ocre', H + sg * 2, 3.75, .3, .03); disco(W, 'hierro', H + sg * 2, 3.75, .17, .06)
    ZB = zt + .3
    for V, cs in ((W, [.28, 3.1, 4.05, 7.45, 8.4, 11.22]), (lin(K(C + H, -D), K(C + H, 0)), [.28, D]), (lin(K(C - H, 0), K(C - H, -D)), [0, D - .28])):
        V.bloque('cal-ocre', 0, V.L, 5.45, 5.58, .04, -.3)
        for x in cs: V.bloque('cal-ocre', max(0, x - .24), min(V.L, x + .24), ZB - .02, 5.5, 0, -.26)
        for x, y in zip(cs, cs[1:]):
            if cerca:
                m = max(2, round((y - x - .48) / .26))
                for i in range(m): u, v = V.l.p(x + .24 + (y - x - .48) * (i + .5) / m, -.13); revolucion(M, 'cal-ocre', u, v, [(.05, ZB), (.085, ZB + .14), (.04, ZB + .32), (.06, 5.46)], 5)
            else: V.rect('cal-ocre', x, y, ZB, 5.46, -.13)
    # ---- costados, cuerpo posterior
    U0, U1, V2 = 9.0, 29.2, 48.0
    X = [K(L, 0), (-104.13, 36.66), (-109.3, 28.59), (-128.21, 41.05), (-128.77, 40.27), (-136.77, 45.86), (-147.8, 30.68), (-121.86, 11.8), (-126.9, 4.43), K(0, 0)]
    for a_, b_ in zip(X, X[1:]):
        V = lin(a_, b_); m = round(V.L / 3.2) if V.L > 5 else 0; liso(V, [V.L * (i + .5) / m for i in range(m)] if cerca else [])
        if not cerca and m: V.ventanas('vidrio', 2, m, 1.0, 2.2, 1.3, 4.6)

    # ---- cubiertas
    e = .6; v0, v1, vm = -e, V1 + e, V1 / 2; hip = 8.8; u0, u1 = -e, L + e; r0, r1 = u0 + hip, u1 - hip
    M.cara('teja', [P(u0, v0, ZA), P(u1, v0, ZA), P(r1, vm, ZR), P(r0, vm, ZR)]); M.cara('teja', [P(u1, v1, ZA), P(u0, v1, ZA), P(r0, vm, ZR), P(r1, vm, ZR)])
    M.cara('teja', [P(u1, v0, ZA), P(u1, v1, ZA), P(r1, vm, ZR)]); M.cara('teja', [P(u0, v1, ZA), P(u0, v0, ZA), P(r0, vm, ZR)])
    um = (U0 + U1) / 2; w0, w1 = U0 - e, U1 + e; zr = 13.2; vf = V2 + e - .2
    M.cara('teja', [P(w1, V1 - 1, ZA), P(w1, vf, ZA), P(um, vf - 9, zr), P(um, vm, zr)]); M.cara('teja', [P(w0, vf, ZA), P(w0, V1 - 1, ZA), P(um, vm, zr), P(um, vf - 9, zr)]); M.cara('teja', [P(w1, vf, ZA), P(w0, vf, ZA), P(um, vf - 9, zr)])
    for V in (lin(K(u0, v0), K(u1, v0)), lin(K(u1, v0), K(u1, v1)), lin(K(u0, v1), K(u0, v0)), lin(K(w1, V1), K(w1, vf)), lin(K(w1, vf), K(w0, vf)), lin(K(w0, vf), K(w0, V1))): V.rect('hierro', 0, V.L, ZA - .18, ZA, 0)
    M.cara('ladrillo-hondo', [P(u0, v0, ZA - .18), P(u0, v1, ZA - .18), P(u1, v1, ZA - .18), P(u1, v0, ZA - .18)]); M.cara('ladrillo-hondo', [P(w0, V1, ZA - .16), P(w0, vf, ZA - .16), P(w1, vf, ZA - .16), P(w1, V1, ZA - .16)])
    if cerca:                                            # canales de teja y caballetes
        def canal(p, q, w=.1, h=.035):
            t = Muro(M, p[:2], q[:2]); g = lambda z, o: t.g(z * t.L, o, p[2] + (q[2] - p[2]) * z + h); M.cara('teja-honda', [g(0, w), g(1, w), g(1, -w), g(0, -w)])
        m = round((u1 - u0) / .5)
        for i in range(1, m):
            u = u0 + (u1 - u0) * i / m; t = min(1, (u - u0) / hip, (u1 - u) / hip); z = ZA + (ZR - ZA) * t
            z0 = ZA if abs(u - C) > a + .35 else ZA + (11.2 - ZA) * (1 - abs(u - C) / (a + .35)); s = (z0 - ZA) / (ZR - ZA)
            canal(P(u, v0 + (vm - v0) * s, z0), P(u, v0 + (vm - v0) * t, z), .09)
            if i % 2 and not w0 < u < w1: canal(P(u, v1, ZA), P(u, v1 - (v1 - vm) * t, z), .12)
        for i in range(1, 17): v = v0 + (v1 - v0) * i / 17; t = min((v - v0) / (vm - v0), (v1 - v) / (v1 - vm)); z = ZA + (ZR - ZA) * t; canal(P(u1, v, ZA), P(u1 - hip * t, v, z), .12); canal(P(u0, v, ZA), P(u0 + hip * t, v, z), .12)
        for i in range(1, 32): v = V1 + 1 + (vf - V1 - 1) * i / 32; t = min(1, (vf - v) / 9); z = ZA + (zr - ZA) * t; canal(P(w1, v, ZA), P(w1 + (um - w1) * t, v, z), .12); canal(P(w0, v, ZA), P(w0 + (um - w0) * t, v, z), .12)
        for p, q in (((r0, vm), (r1, vm)),): M.prisma('teja', K.rect(p[0], q[0], vm - .14, vm + .14), ZR - .1, ZR + .1)
    # ---- buhardillas
    for sg in (-1, 1):
        c = C + sg * 4.45; zb = 11.0; v = vv(zb); W = lin(K(c - .95, v), K(c + .95, v)); zt_ = 12.3; vb = vv(zt_ + .1)
        W.rect('ladrillo-hondo', 0, 1.9, zb - .1, zt_, .02); W.rect('cal', .22, 1.68, zb + .18, zt_ - .08, .05); W.rect('vidrio', .33, .92, zb + .25, zt_ - .15, .08); W.rect('vidrio', 1.0, 1.57, zb + .25, zt_ - .15, .08)
        if cerca: W.rect('cal', 1.27, 1.3, zb + .25, zt_ - .15, .11); [W.rect('cal', 1.0, 1.57, z, z + .03, .11) for z in (zb + .5, zb + .8)]
        for x, s in ((0, -1), (1.9, 1)): q = [W.g(x, 0, zb - .1), W.g(x, 0, zt_), P(c - .95 + x, vb, zt_)]; M.cara('ladrillo-hondo', q if s < 0 else q[::-1])
        t = [P(c - 1.25, v - .4, zt_ - .05), P(c + 1.25, v - .4, zt_ - .05), P(c + .55, v + .25, zt_ + .55), P(c - .55, v + .25, zt_ + .55)]; vt = vv(zt_ + .55) + .1
        M.cara('teja', t); M.cara('teja', [t[1], P(c + 1.25, vb, zt_ - .05), P(c + .55, vt, zt_ + .55), t[2]]); M.cara('teja', [P(c - 1.25, vb, zt_ - .05), t[0], t[3], P(c - .55, vt, zt_ + .55)]); M.cara('teja', [t[3], t[2], P(c + .55, vt, zt_ + .55), P(c - .55, vt, zt_ + .55)])
        M.cara('cal', [P(c - 1.25, v - .4, zt_ - .06), P(c - 1.25, vb, zt_ - .06), P(c + 1.25, vb, zt_ - .06), P(c + 1.25, v - .4, zt_ - .06)])
    # ---- mirador ochavado
    R = 1.95; x, y = K(C, vm); o = math.radians(G) + math.pi / 8; pt = lambda r, i: (x + r * math.cos(o + math.pi * i / 4), y + r * math.sin(o + math.pi * i / 4)); zw, zv = 12.9, 16.75
    M.prisma('ladrillo-hondo', [pt(R + .28, i) for i in range(8)], 12.2, 13.25)
    for i in range(8):
        V = lin(pt(R, i), pt(R, i + 1)); l = V.L; V.rect('cal', 0, l, zw, zv, 0); V.rect('vidrio', .12, l - .12, 13.3, 13.6, .03)
        if i % 2: V.vano('vidrio', l / 2, 15.0, 16.0, l / 2 - .22, .04, .7)
        else: V.rect('vidrio', .2, l - .2, 15.0, 16.45, .04)
        if cerca:
            V.rect('hierro', .16, l - .16, 14.84, 14.88, .04); V.rect('hierro', .16, l - .16, 13.74, 13.78, .04); [V.rect('hierro', x_, x_ + .025, 13.78, 14.84, .04) for x_ in (.16, l - .185)]
            [V.rect('cal', l * j / 5 - .012, l * j / 5 + .012, 15.0, 16.35, .07) for j in range(1, 5)]; [V.rect('cal', .2, l - .2, z, z + .025, .07) for z in (15.35, 15.7, 16.05)]; V.bloque('cal', -.06, .08, 13.25, zv, .08)
    M.prisma('cal', [pt(R + .4, i) for i in range(8)], zv - .06, zv + .05, base=True)
    revolucion(M, 'zinc-verde', x, y, [(R + .46, zv + .02), (R + .44, zv + .1), (1.45, 17.35), (.75, 18.05), (.1, 18.6), (.05, 18.8), (0, 18.82)], 8, o)
    return M
