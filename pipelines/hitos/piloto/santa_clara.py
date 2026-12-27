"""Museo Santa Clara. Planta: Catastro. Fachada de la carrera 8 medida sobre una foto casi de frente, con los 55 m de Catastro como escala."""
import json, math, os, random
from piezas import area, Malla, Muro, Marco, limpia, revolucion, barra
from archivo_general import muro_vanos

PROCEDENCIA = ('MEDIDO: contorno de la nave, 55 por 12,5 m, Catastro Bogotá. '
               'DEDUCIDO: con esos 55 m como escala en Bogota Stadt 28.jpg, tomada casi de frente: presbiterio más alto con alero a 12,9 m, nave con alero a 11,4 m, cumbreras, espadaña a 18,6 m sin la cruz, '
               'cuatro ventanas en nicho, seis ventanas pequeñas altas, puerta lateral y portada; portada en detalle por Portal principal iglesia de Santa Clara.jpg; '
               'costado de la calle 9 (cuatro ventanas pequeñas y dos pares de nichos) y espadaña en esquina por Museo Iglesia de Santa Clara.jpg. '
               'SUPUESTO: costados sur y occidental, sin foto, van lisos; distancias entre ventanas de la calle 9; reparto de las piedras del muro, solo indicativo.')
HUELLAS = [601434]
FOTOS = ['Bogota Stadt 28.jpg', 'Iglesia de Santa Clara - Fachada 1 - Bogotá.jpg', 'Iglesia de Santa Clara - Fachada 3 - Bogotá.jpg', 'Museo Iglesia de Santa Clara.jpg',
         'Portal principal iglesia de Santa Clara.jpg', 'IMG 6125-Vista de Santa clara Completa.JPG']
ORIGEN = (-74.077, 4.5964)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.6, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((176, 154, 116), .95, 0), 'piedra-oscura': ((158, 138, 104), .95, 0), 'piedra-clara': ((190, 170, 132), .95, 0), 'piedra-labrada': ((166, 154, 128), .9, 0), 'ladrillo': ((204, 160, 108), .95, 0), 'ladrillo-rosa': ((196, 148, 106), .95, 0),
           'teja': ((164, 100, 70), .95, 0), 'teja-oscura': ((142, 88, 64), .95, 0), 'madera': ((88, 52, 36), .8, 0), 'vidrio': ((44, 48, 52), .3, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'santa-clara-huella.json')))['piezas']['601434']['planta']
G = math.degrees(math.atan2(H[2][1] - H[3][1], H[2][0] - H[3][0]))
m = Marco(H[3][0], H[3][1], G)                       # u: de sur a norte sobre la carrera; v: hacia el occidente
c = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c(59, -36, 1.7), c(33, 0, 7.4), 21), (c(88, -44, 40), c(30, 6, 5), 38), (c(41, -13, 2.2), c(37.5, 0, 6.2), 24)]
SOL = 60
ZN, ZP, UP, E = 11.4, 12.9, 16.6, .6                 # aleros de nave y presbiterio, quiebre entre ambos, vuelo


def hacer(cerca=True):
    M = Malla('santa-clara'); SEG = 12 if cerca else 4
    uv = [m.inv(*p) for p in limpia(H, .3)]
    L, A = max(p[0] for p in uv), max(p[1] for p in uv); R = m.rect(0, L, 0, A)

    def pared(a, b, z0, z1, nichos=(), chicas=()):
        """nichos = (centro, base, tope, medio ancho, medio vidrio, con arco); chicas = (centro, base, tope)."""
        V = [(s - r, s + r, zb, zt, .55, 'piedra-clara') for s, zb, zt, r, *_ in nichos] + [(s - .42, s + .42, zb, zt, .25, 'vidrio') for s, zb, zt in chicas]
        W = muro_vanos(M, 'piedra', a, b, z0, z1, V, 'piedra-clara', SEG)
        for s, zb, zt, r, q, arco in nichos:
            f = .45                                  # arco rebajado del nicho y marco de ladrillo
            for g in (-1, 1):
                t = [(s + g * r, zt - f)] + [(s + g * r * (1 - k / 3), zt - f * (1 - k / 3) ** 2) for k in range(1, 4)] + [(s + g * r, zt)]
                W.plano('ladrillo', t if area(t) > 0 else t[::-1], .02)
                x = sorted((s + g * r, s + g * (r + .42))); W.rect('ladrillo', x[0], x[1], zb - .1, zt + .35, .03)
            W.rect('ladrillo', s - r, s + r, zt, zt + .35, .03)
            y = zt - f - .15
            if arco: W.vano('madera', s, zb + .05, y - .45, q, -.5, .75); W.vano('vidrio', s, zb + .15, y - .45, q - .1, -.47, .75); y -= .02
            else: W.rect('madera', s - q, s + q, zb + .05, y, -.5); W.rect('vidrio', s - q + .1, s + q - .1, zb + .15, y - .1, -.47)
            if cerca:
                W.rect('madera', s - .05, s + .05, zb + .15, y - .1, -.43)
                for k in (.35, .68): W.rect('madera', s - q + .1, s + q - .1, zb + (y - zb) * k, zb + (y - zb) * k + .07, -.44)
        for s, zb, zt in chicas:
            if cerca:
                W.bloque('madera', s - .7, s + .7, zt, zt + .13, .08); W.bloque('ladrillo-rosa', s - .55, s + .55, zb - .1, zb, .07)
                for x in (-.14, .14): W.rect('madera', s + x - .025, s + x + .025, zb, zt, -.2)
        return W

    chicas = [41.9, 44.0, 46.0, 48.1, 50.1, 52.1]; NI = [(21.8, 7.2, 10.1, 1.2, .75, False), (30.2, 7.2, 10.1, 1.2, .75, False), (43.8, 6.6, 8.0, .82, .62, False)]
    PR = [(6.15, 8.7, 11.8, 1.1, .78, True), (13.25, 8.7, 11.8, 1.1, .78, True)]
    q = m(UP, 0)                                     # fachada en dos tramos: presbiterio y nave
    F1 = pared(R[0], q, -3, ZP, PR); K = lambda s: s - UP
    F = pared(q, R[1], -3, ZN, [(K(n[0]), *n[1:]) for n in NI], [(K(s), 9.25, 10.2) for s in chicas])
    N = pared(R[1], R[2], -3, ZN, [(s, b, t, .95, .7, False) for s in (3.0, 9.3) for b, t in ((1.7, 4.3), (6.0, 8.6))], [(s, 9.25, 10.2) for s in (3.0, 5.1, 7.2, 9.3)])
    pared(R[2], m(UP, A), -3, ZN); pared(m(UP, A), R[3], -3, ZP); pared(R[3], R[0], -3, ZP)
    # ladrillo en la franja alta del coro, la esquina y las hiladas largas
    F.rect('ladrillo', K(40.9), F.L, 10.33, ZN, .012); N.rect('ladrillo', 0, N.L, 10.33, ZN, .012)
    for x0, x1 in zip([40.9] + [s + .42 for s in chicas], [s - .42 for s in chicas] + [L]): F.rect('ladrillo', K(x0), K(x1), 8.75, 10.33, .012)
    n4 = (3.0, 5.1, 7.2, 9.3)
    for x0, x1 in zip([0] + [s + .42 for s in n4], [s - .42 for s in n4] + [N.L]): N.rect('ladrillo', x0, x1, 9.0, 10.33, .012)
    F.rect('ladrillo', F.L - 1.6, F.L, 4.6, 8.75, .012); N.rect('ladrillo', 0, 1.6, 4.6, 9.0, .012)
    F.rect('piedra-labrada', F.L - 1.5, F.L, -3, 4.6, .012); N.rect('piedra-labrada', 0, 1.6, -3, 4.6, .012)
    F1.rect('ladrillo', .3, F1.L - .2, 3.05, 4.0, .012)
    if cerca:                                        # mampostería: hiladas de piedras irregulares, solo indicativas
        z = random.Random(8); azar = z.uniform
        oF = [(K(n[0]) - n[3] - .4, K(n[0]) + n[3] + .4, n[1], n[2] + .4) for n in NI] + [(K(33.9), K(38.7), -3, 11), (K(19.8), K(24), -3, 4.6), (K(40.9), 60, 8.75, 12), (F.L - 1.6, 60, -3, 12)]
        oP = [(n[0] - 1.5, n[0] + 1.5, n[1], n[2] + .4) for n in PR] + [(0, 20, 3.05, 4.0)]
        oN = [(s - 1.35, s + 1.35, b, t + .35) for s in (3.0, 9.3) for b, t in ((1.7, 4.3), (6.0, 8.6))] + [(0, 1.6, -3, 12), (0, 20, 9, 12)]
        for W, o, tope in ((F, oF, ZN - .6), (F1, oP, ZP - .6), (N, oN, ZN - .6)):
            for f in range(int((tope + 1) / .62)):
                h, s = -1 + .62 * (f + .5), azar(.4, 1.1)
                while s < W.L - .4:
                    a, b = azar(.2, .36), azar(.17, .26)
                    if z.random() < .62 and not any(x0 < s + a and s - a < x1 and z0 < h + b and h - b < z1 for x0, x1, z0, z1 in o):
                        W.plano(z.choice(('piedra-oscura', 'piedra-oscura', 'piedra-clara')), [(s - a, h - b * .7), (s + a * .7, h - b), (s + a, h + b * .6), (s - a * .6, h + b)], .016)
                    s += a + azar(.4, .75)

    # Techos de teja con faldón en cada extremo y aleros de ladrillo
    def techo(u0, u1, z, alto, faldon, punta):
        v0, v1, vm = -E, A + E, A / 2; g = lambda u, v, h: c(u, v, z + h); D = 7.0
        k0, k1 = (u0 + D, u1) if faldon == 0 else (u0, u1 - D)
        M.cara('teja', [g(u0, v0, 0), g(u1, v0, 0), g(k1, vm, alto), g(k0, vm, alto)]); M.cara('teja', [g(u1, v1, 0), g(u0, v1, 0), g(k0, vm, alto), g(k1, vm, alto)])
        M.cara('teja', [g(u0, v1, 0), g(u0, v0, 0), g(k0, vm, alto)] if faldon == 0 else [g(u1, v0, 0), g(u1, v1, 0), g(k1, vm, alto)])
        M.cara('piedra-clara', [g(u1, v0, 0), g(u1, v1, 0), g(k1, vm, alto)] if faldon == 0 else [g(u0, v1, 0), g(u0, v0, 0), g(k0, vm, alto)])
        M.cara('ladrillo', [g(u0, v0, -.02), g(u0, v1, -.02), g(u1, v1, -.02), g(u1, v0, -.02)])
        barra(M, 'teja-oscura', g(k0, vm, alto), g(k1, vm, alto), .16, 4)
        for v in (v0, v1): barra(M, 'teja-oscura', g(u0 if faldon == 0 else u1, v, .05), g(k0 if faldon == 0 else k1, vm, alto), .13, 4)
        if cerca:
            n = round((u1 - u0) / .72)
            for sg in (-1, 1):
                for i in range(n):
                    u = u0 + (u1 - u0) * (i + .5) / n; t = min(1, (u - u0 if faldon == 0 else u1 - u) / D)
                    if t < .06 or punta and u > punta and sg < 0: continue
                    v2 = v0 + (vm - v0) * t if sg < 0 else v1 - (v1 - vm) * t; w = v0 if sg < 0 else v1
                    q = [(g(u + d, w, .03 + x), g(u + d, v2, alto * t + .03 + x)) for d, x in ((-.15, 0), (0, .12), (.15, 0))]
                    for (a, b), (d, e) in zip(q, q[1:]): f = [a, d, e, b]; M.cara('teja-oscura', f if sg < 0 else f[::-1])
    techo(-E, UP + .25, ZP, 4.7, 0, 0); techo(UP + .26, L + E, ZN, 4.7, 1, 50.6)
    def alero(p, q, z):
        W = Muro(M, p, q)
        for a, b, x in (((-.55, -.38, .12), (-.38, -.2, .28), (-.2, -.03, .5)) if cerca else ((-.4, -.03, .45),)): W.bloque('ladrillo', 0, W.L + x, z + a, z + b, x)
    alero(R[3], R[0], ZP); alero(R[0], q, ZP); alero(q, R[1], ZN); alero(R[1], R[2], ZN)

    # Portada de ladrillo y piedra
    X = K(36.3); B = lambda t, a, b, z0, z1, d, d0=0: F.bloque(t, X + a, X + b, z0, z1, d, d0)
    F.rect('ladrillo', X - 2.4, X + 2.4, -.5, 10.6, .02)
    F.vano('madera', X, -.3, 3.1, 1.25, .05); F.anillo('ladrillo-rosa', X, 3.1, 1.25, .42, .2)
    F.rect('vidrio', X + .1, X + .95, -.3, 1.75, .08)
    for g in (-1, 1):
        a = lambda x, y: sorted((g * x, g * y))
        B('piedra-labrada', *a(1.25, 2.0), -3, 2.95, .32); B('piedra-labrada', *a(1.15, 2.15), 2.9, 3.18, .46); B('piedra-labrada', *a(1.15, 2.15), -3, .2, .45)
        B('ladrillo-rosa', *a(1.7, 2.1), 3.18, 4.75, .22)
        t = [(X + g * 2.6, 5.62), (X + g * 1.05, 6.45), (X + g * 1.05, 6.7), (X + g * 2.6, 5.85)]; t = t[::-1] if g > 0 else t      # frontón partido
        F.plano('ladrillo-rosa', t, .6)
        for i in range(4): p, r = t[i], t[(i + 1) % 4]; M.cara('piedra-oscura', [F.g(p[0], 0, p[1]), F.g(r[0], 0, r[1]), F.g(r[0], .6, r[1]), F.g(p[0], .6, p[1])])
        x = X + g * 1.75; B('piedra-labrada', *a(1.45, 2.05), 6.2, 6.75, .5)
        revolucion(M, 'piedra-labrada', *F.l.p(x, .28), [(.24, 6.75), (.09, 7.45), (.2, 7.55), (.2, 7.75), (0, 7.86)], 8 if cerca else 4)
        B('ladrillo-rosa', *a(.42, 1.0), 6.15, 8.75, .2)
        x = X + g * .62; B('piedra-labrada', *a(.38, .86), 9.35, 9.95, .32); revolucion(M, 'piedra-labrada', *F.l.p(x, .16), [(.08, 9.95), (.2, 10.1), (.2, 10.25), (0, 10.4)], 8 if cerca else 4)
    B('ladrillo-rosa', -2.2, 2.2, 4.75, 5.0, .34); B('ladrillo', -2.1, 2.1, 5.0, 5.35, .24); B('ladrillo-rosa', -2.6, 2.6, 5.35, 5.6, .6)
    B('ladrillo-rosa', -1.1, 1.1, 5.6, 6.15, .3)
    F.vano('piedra-clara', X, 6.2, 7.75, .42, .04); F.anillo('ladrillo-rosa', X, 7.75, .42, .2, .26)
    B('ladrillo-rosa', -1.15, 1.15, 8.6, 8.95, .4); F.fronton('ladrillo', 'ladrillo-rosa', X, 8.95, 1.3, .55, .45, .2)
    # Puerta lateral
    X = K(21.9); F.rect('ladrillo', X - 2.1, X + 2.1, -3, 4.1, .02); F.vano('madera', X, -3, 1.85, 1.12, .05); F.anillo('ladrillo-rosa', X, 1.85, 1.12, .4, .14)
    for g in (-1, 1): a = lambda x, y: sorted((g * x, g * y)); B('piedra-labrada', *a(1.12, 1.85), -3, 1.6, .2); B('piedra-labrada', *a(1.05, 1.95), 1.6, 1.85, .32)
    B('ladrillo-rosa', -2.1, 2.1, 4.1, 4.35, .3); B('piedra-oscura', -2.25, 2.25, 4.35, 4.55, .5)

    # Espadaña en esquina: dos alas con arco y chaflán, y un arco pequeño arriba
    a, b, k, e = 51.2, L - .25, 1.35, 1.0; y0 = .25; y1 = y0 + 3.4; ZE = 16.3   # ala oriental, ala norte
    pl = [(a, y0), (b - k, y0), (b, y0 + k), (b, y1), (b - e, y1), (b - e, y0 + k + .35), (b - k - .35, y0 + e), (a, y0 + e)]
    p = [m(*x) for x in pl]; za, zc = 13.6, 15.2
    M.prisma('ladrillo', p, ZN, za)
    for i, d in ((0, 'arco'), (2, 'arco'), (1, ''), (3, ''), (4, 'dentro'), (5, ''), (6, 'dentro'), (7, '')):
        W = Muro(M, p[i], p[(i + 1) % 8], SEG); s = W.L / 2 if d != 'dentro' else W.L / 2
        W.rect('ladrillo', 0, W.L, za - .9, ZE, 0) if not d else None
        if d:                                        # hueco del campanario, visto por ambas caras
            W.rect('ladrillo', 0, W.L, za - .9, ZE, 0); W.vano('vidrio', s, 13.0, 14.75, .48, .02); W.anillo('ladrillo-rosa', s, 14.75, .48, .2, .1)
            if d == 'arco' and cerca: revolucion(M, 'piedra-labrada', *W.l.p(s, .02), [(.32, 13.75), (.24, 14.0), (.16, 14.5), (0, 14.6)], 8 if cerca else 5, 0)
        if d != 'dentro' and i != 5:
            for z0, x in ((12.9, .1), (14.7, .1), (ZE - .3, .22))[0 if cerca else 2:]:
                for s0, s1 in (((0, s - .7), (s + .7, W.L)) if d and z0 > 13 and z0 < 15 else ((0, W.L),)): W.bloque('ladrillo-rosa', s0, s1, z0, z0 + .18, x)
    M.cara('ladrillo-rosa', [(*x, ZE) for x in p])
    ch = [m(*x) for x in ((b - k, y0), (b, y0 + k), (b - .55, y0 + k + .55), (b - k - .55, y0 + .55))]; M.prisma('ladrillo', ch, ZE, 18.25)
    W = Muro(M, ch[0], ch[1], SEG); s = W.L / 2; W.vano('vidrio', s, 16.75, 17.4, .3, .03); W.anillo('ladrillo-rosa', s, 17.4, .3, .15, .1)
    W.bloque('ladrillo-rosa', -.12, W.L + .12, 18.05, 18.3, .15, -.9); W.bloque('teja-oscura', .1, W.L - .1, 18.3, 18.6, .05, -.75)
    for f0, f1, pto in (((a, y0), (a, y0 + e), (b - k, y0)), ((b - e, y1), (b, y1), (b, y0 + k))):       # hombros inclinados
        d0 = (pto[0], y0 + e) if pto[1] == y0 else (b - e, y0 + k); P0 = [f0, f1, d0, pto] if pto[1] == y0 else [f1, f0, d0, pto]
        A0, B0, C0, D0 = [m(*x) for x in P0]; z0, z1 = ZE + .02, 17.75; ori = pto[1] == y0
        for cara in ([(*A0, z0), (*D0, z0), (*D0, z1)], [(*C0, z0), (*B0, z0), (*C0, z1)], [(*A0, z0), (*D0, z1), (*C0, z1), (*B0, z0)]): M.cara('ladrillo', cara if ori else cara[::-1])
    x, y = m(b - k / 2 - .25, y0 + k / 2 + .25); barra(M, 'vidrio', (x, y, 18.6), (x, y, 20.4), .05); r = m(b - k / 2 - .75, y0 + k / 2 - .25); t = m(b - k / 2 + .25, y0 + k / 2 + .75); barra(M, 'vidrio', (*r, 19.8), (*t, 19.8), .04)
    return M
