"""Iglesia de San Diego. Planta: Catastro. Techos, espadaña y portada: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta de iglesia, capillas, claustro y anexos, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: aleros, cumbreras y espadaña por proporción en la foto Iglesia San Diego - sur, con la cámara ubicada sobre la planta de Catastro (error cercano a 1 m); forma de los techos en las aéreas desde el hotel Tequendama; portada en la foto de vista lateral. '
               'SUPUESTO: alturas de los anexos del norte y ventanas de sus patios, simplificadas.')
HUELLAS = [610302, 610303, 610304, 610305, 610306]
FOTOS = ['File:Iglesia San Diego - sur.JPG', 'File:Iglesia de San Diego desde hotel Tequendama.JPG', 'File:Iglesia de San Diego 3.jpg', 'File:Iglesia de San Diego en Bogotá.JPG', 'File:Iglesia de San Diego en Bogotá, vista lateral.jpg']
ORIGEN = (-74.06992, 4.61272)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 16.4, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((238, 236, 228), .95, 0), 'teja': ((136, 92, 74), .95, 0), 'teja-oscura': ((100, 68, 56), .95, 0), 'piedra': ((176, 154, 122), .95, 0),
           'hueco': ((36, 36, 42), .8, 0), 'rojo': ((176, 62, 58), .8, 0), 'bronce': ((70, 66, 54), .5, .6), 'hierro': ((34, 34, 38), .6, .5), 'patio': ((160, 96, 78), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-diego-huella.json')))
m = Marco(0, 0, H['giro_grados'])                       # u a lo largo de la nave (oriente), v hacia el claustro (norte)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-37.1, -42.5, 2.6), c3(-7, -10, 7.6), 36), (c3(-72, 38, 62), c3(-3, 3, 3), 38), (c3(-10.5, -34, 2.4), c3(-10, -8, 7), 30)]
SOL = -40


def hacer(cerca=True):
    M = Malla('san-diego')

    def agua(p, alero=True):
        """Faldón de teja (u, v, z): cara inclinada, borde oscuro y canales en la dirección de la pendiente."""
        a, b, c = p[0], p[1], p[2]
        nx, ny, nz = ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if nz < 0: p = p[::-1]; nx, ny, nz = -nx, -ny, -nz
        M.cara('teja', [c3(*q) for q in p]); cerca and M.cara('teja-oscura', [c3(x, y, z - .16) for x, y, z in p[::-1]])
        for i in range(len(p)):
            q, r = p[i], p[(i + 1) % len(p)]; M.cara('teja-oscura', [c3(q[0], q[1], q[2] - .16), c3(r[0], r[1], r[2] - .16), c3(*r), c3(*q)])
        L = math.hypot(nx, ny)
        if not cerca or L < 1e-6: return
        ex, ey = -ny / L, nx / L; T = [q[0] * ex + q[1] * ey for q in p]; t = min(T) + .35

        def corte(t):
            r = []
            for i in range(len(p)):
                j = (i + 1) % len(p)
                if (T[i] - t) * (T[j] - t) < 0: k = (t - T[i]) / (T[j] - T[i]); r.append(tuple(p[i][n] + (p[j][n] - p[i][n]) * k for n in range(3)))
            return sorted(r, key=lambda q: q[2])
        while t < max(T) - .3:
            A, B = corte(t), corte(t + .2)
            if len(A) == 2 == len(B):
                f = [A[0], B[0], B[1], A[1]]; w = (f[1][0] - f[0][0]) * (f[2][1] - f[0][1]) - (f[1][1] - f[0][1]) * (f[2][0] - f[0][0])
                M.cara('teja-oscura', [c3(x, y, z + .04) for x, y, z in (f if w > 0 else f[::-1])])
            t += .85

    def muros(p):                                       # contorno antihorario con alto propio en cada esquina
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            M.cara('cal', [c3(a[0], a[1], -3), c3(b[0], b[1], -3), c3(b[0], b[1], b[2]), c3(a[0], a[1], a[2])])

    def casa(u0, u1, v0, v1, z, h, k0=1.0, k1=1.0, e=.45):
        """Cuerpo con techo: cumbrera en el lado largo; k = 1 punta con faldón, 0 hastial."""
        largo_u = u1 - u0 >= v1 - v0; g = (lambda s, t, z: (s, t, z)) if largo_u else (lambda s, t, z: (t, s, z))
        a0, a1, b0, b1 = (u0, u1, v0, v1) if largo_u else (v0, v1, u0, u1)
        c = (b0 + b1) / 2; r = (b1 - b0) / 2 + e; ca, cb = a0 - e + r * k0, a1 + e - r * k1; zc = z + h
        muros([(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)])
        A, B, C, D, E, F = g(a0 - e, b0 - e, z), g(a1 + e, b0 - e, z), g(a1 + e, b1 + e, z), g(a0 - e, b1 + e, z), g(ca, c, zc), g(cb, c, zc)
        for f, k in (([A, B, F, E], 1), ([C, D, E, F], 1), ([D, A, E], k0), ([B, C, F], k1)):
            if k: agua(f)
        for k, s in ((k0, a0), (k1, a1)):
            if not k:
                f = [g(s, b0, z), g(s, b1, z), g(s, c, zc - .15)]
                M.cara('cal', [c3(*q) for q in f]); M.cara('cal', [c3(*q) for q in f[::-1]])

    # Nave mayor: culata a tres aguas al occidente, faldón sur que se alarga sobre la capilla
    ZA, ZC, X, G = 11.0, 14.0, .7, -2.5
    muros([(-12, -4, ZA - .25), (17.8, -4, ZA - .25), (17.8, X, ZC - .1), (17.8, 5.4, ZA), (-12, 5.4, ZA)])
    muros([(G, -11.4, 6.05), (17.8, -11.4, 6.05), (17.8, -4, ZA - .25), (G, -4, ZA - .25)])
    o, k = .45, (ZC - ZA) / 4.7; ap = (-7.8, X, ZC)
    agua([(-12 - o, 5.4 + o, ZA - .2), ap, (18.1, X, ZC), (18.1, 5.4 + o, ZA - .2)])
    agua([(-12 - o, -4 - o, ZA - .2), ap, (-12 - o, 5.4 + o, ZA - .2)])
    agua([(-12 - o, -4 - o, ZA - .2), (G, -4 - o, ZA - .2), (G, X, ZC), ap])
    agua([(G - .3, -11.9, ZC - .1 - 12.6 * k), (18.1, -11.9, ZC - .1 - 12.6 * k), (18.1, X, ZC), (G - .3, X, ZC)])
    for a, b in ((ap, (18.1, X, ZC)), (ap, (-12.4, 5.8, ZA - .2)), (ap, (-12.4, -4.4, ZA - .2)), ((18.0, X, ZC), (18.0, 5.8, ZA - .2)), ((18.0, X, ZC), (18.0, -4, ZA))): barra(M, 'cal', c3(*a), c3(*b), .22, 4)
    W = Muro(M, m(G, X), m(G, -11.4)); W.rect('hueco', 7.2, 8.0, 7.6, 8.2, .05)
    # Cuerpo bajo del sur y del occidente, contra el muro de la nave
    ZR, ZS, ZO = 9.2, 5.6, 3.9
    muros([(-25.6, -11.3, ZO), (-21.2, -11.3, ZS), (G - .01, -11.3, ZS), (G - .01, -4, ZR), (-12, -4, ZR), (-12, 5.5, ZR), (-25.6, 5.5, ZO)])
    s, w = (ZR - ZS) / 7.3, (ZR - ZO) / 13.6
    agua([(-12, -4, ZR), (-21.2 - .9 * .6, -11.75, ZS - .45 * s), (G, -11.75, ZS - .45 * s), (G, -4, ZR)])
    agua([(-12, -4, ZR), (-12, 5.9, ZR), (-26.1, 5.9, ZO - .5 * w), (-26.1, -11.75, ZO - .5 * w), (-21.74, -11.75, ZS - .45 * s)])
    casa(-25.6, -20.4, -16.2, -11.0, 3.5, 1.7, 1, 0)
    muros([(-20, 5.4, 7.3), (-1.6, 5.4, 7.3), (-1.6, 9, 7.3), (-20, 9, 7.3)]); agua([(-20.3, 5.4, ZR), (-20.3, 9.5, 7.2), (8, 9.5, 7.2), (8, 5.4, ZR)])
    M.cara('cal', [c3(-20, 9, 7.2), c3(-20, 5.4, 7.2), c3(-20, 5.4, ZR - .15)])
    for a, b in (((-12, 5.4), (-12, -4)), ((-12, -4), (G, -4)), ((8, 5.4), (-12, 5.4))): W = Muro(M, m(*a), m(*b)); W.bloque('rojo', 0, W.L, ZR - .1, ZR + .22, .2)
    # Capillas del costado oriental y sur, claustro y anexos del norte
    casa(12.7, 19.55, -21.5, -11.0, 3.7, 2.0); casa(17.6, 24.5, -10.0, -4.2, 5.0, 2.2, 0, 1)
    muros([(17.7, -13.2, 3.2), (21, -13.2, 3.2), (21, -10, 4.0), (17.7, -10, 4.0)]); agua([(17.3, -13.6, 3.1), (21.4, -13.6, 3.1), (21.4, -10, 4.2), (17.3, -10, 4.2)])
    casa(-1.6, 7.8, 9.2, 22, 6.2, 2.4, 0, 0); casa(-6.5, 7.85, 21.55, 31.5, 6.2, 2.5, 0, 0)
    casa(-16.1, -12, 9.6, 26.3, 2.9, 1.2, 0, 1, .3); casa(11.2, 17.8, 12.2, 32.8, 3.4, 1.5, 0, 1, .3); casa(15.7, 17.85, 32.5, 42.6, 3.0, .7, 0, 0, .25)
    casa(-6.4, 7.8, 32.0, 42.3, 3.2, 2.0, 1, 1, .3); casa(7.95, 17.9, 42.5, 47.9, 4.6, 1.6); casa(-.3, 7.6, 42.7, 48.1, 3.2, 1.4, 1, 0, .25)
    M.prisma('patio', m.rect(-12, -1.6, 9, 21.6), -3, .15)

    # Portada y arcos del sur (posiciones medidas sobre la foto)
    F = Muro(M, m(-20.4, -11.3), m(G, -11.3), 12 if cerca else 4); u = lambda x: x + 20.4
    for x in (-16.5, -11.5):
        F.vano('hueco', u(x), .1, 1.7, 1.25, .04); F.rect('hueco', u(x) - .65, u(x) + .65, 3.6, 5.0, .04)
        F.bloque('piedra', u(x) - .8, u(x) + .8, 3.45, 3.6, .15)
        if cerca:
            F.anillo('cal', u(x), 1.7, 1.25, .18, .12)
            for i in range(-3, 4): F.rect('hierro', u(x) + i * .32 - .03, u(x) + i * .32 + .03, .1, 1.7 + math.sqrt(1.5 - (i * .32) ** 2), .08)
            for i in range(-2, 3): F.rect('cal', u(x) + i * .26 - .02, u(x) + i * .26 + .02, 3.6, 5.0, .07)
    p = u(-4.9)
    for q0, q1 in ((p - 1.75, p - 1.2), (p + 1.2, p + 1.75)): F.bloque('piedra', q0, q1, 0, 4.0, .28); F.bloque('piedra', q0 - .1, q1 + .1, 2.1, 2.35, .4)
    F.vano('hueco', p, 0, 2.3, 1.22, .04); n = F.seg
    for i in range(n):                                  # enjuta de piedra sobre el arco de la puerta
        t0, t1 = math.pi * i / n, math.pi * (i + 1) / n; a, b = (p + 1.22 * math.cos(t0), 2.3 + 1.22 * math.sin(t0)), (p + 1.22 * math.cos(t1), 2.3 + 1.22 * math.sin(t1))
        F.plano('piedra', [a, (a[0], 4.0), (b[0], 4.0), b], .26); M.cara('piedra', [F.g(a[0], 0, a[1]), F.g(a[0], .26, a[1]), F.g(b[0], .26, b[1]), F.g(b[0], 0, b[1])])
    F.bloque('piedra', p - 2.0, p + 2.0, 4.0, 4.35, .5)
    S = Muro(M, m(G, -11.4), m(12.7, -11.4), F.seg); S.anillo('cal', 4.4, 1.7, .95, .22, .16); S.rect('hueco', 4.1, 4.7, 1.2, 2.2, .04); S.rect('hueco', 11.6, 12.4, 1.7, 3.3, .04); S.bloque('cal', 0, S.L, 3.7, 3.9, .16)
    # Ventanas bajas
    O = Muro(M, m(-25.6, 5.5), m(-25.6, -16.2))
    for x, a, b in ((2, 1.2, 2.5), (6, 1.2, 2.3), (9, 1.2, 2.3), (12.3, 0, 2.4), (15.3, 1.2, 2.3), (18.5, 1.2, 2.3)): O.rect('hueco', x - .5, x + .5, a, b, .04)
    for a, b, lst in (((24.5, -10), (24.5, -4.2), (2.9,)), ((19.55, -21.5), (19.55, -13.3), (2.2, 5.6)), ((12.7, -11.4), (12.7, -21.5), (4,))):
        W = Muro(M, m(*a), m(*b))
        for x in lst: W.rect('hueco', x - .6, x + .6, 1.2, 3.0, .04); W.bloque('piedra', x - .75, x + .75, 1.05, 1.2, .14)
    # Claustro: cinco arcos en dos pisos, y galería de siete vanos al occidente
    W = Muro(M, m(-1.6, 21.5), m(-1.6, 9.5), F.seg)
    for i in range(5):
        for z in (.2, 3.4): W.vano('hueco', 1.2 + 2.4 * i, z, z + 1.7, .85, .04)
        if cerca: W.anillo('cal', 1.2 + 2.4 * i, 5.1, .85, .16, .12); W.bloque('hierro', .35 + 2.4 * i, 2.05 + 2.4 * i, 4.1, 4.2, .1)
    W = Muro(M, m(-16.1, 26.3), m(-16.1, 9.6))
    for i in range(7): W.rect('hueco', .5 + 2.3 * i, 2.2 + 2.3 * i, .9, 2.5, .04)
    W = Muro(M, m(-6.5, 31.5), m(-6.5, 21.55)); W.rect('hueco', 4.3, 5.6, 4.2, 5.7, .04)

    # Espadaña: dos campanas abajo, una arriba, remate curvo y cruz
    E = Muro(M, m(-17.3, -5.2), m(-12.6, -5.2), 10 if cerca else 4); L, D = E.L, -1.1

    def nicho(s0, s1, z0, z1, c, zi, r):
        """Tramo de muro con un arco abierto de lado a lado."""
        n = E.seg; q = [(c - r, z0)] + [(c - r * math.cos(math.pi * i / n), zi + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(c + r, z0)]
        for d in (0, D):
            f = [[(s0, z0), (c - r, z0), (c - r, z1), (s0, z1)], [(c + r, z0), (s1, z0), (s1, z1), (c + r, z1)]] + [[a, b, (b[0], z1), (a[0], z1)] for a, b in zip(q[1:], q[2:-1])]
            for x in f: E.plano('cal', x if d == 0 else x[::-1], d)
        for a, b in zip(q, q[1:]): M.cara('cal', [E.g(a[0], 0, a[1]), E.g(a[0], D, a[1]), E.g(b[0], D, b[1]), E.g(b[0], 0, b[1])])
        for s, sg in ((s0, 1), (s1, -1)):
            f = [E.g(s, D, z0), E.g(s, 0, z0), E.g(s, 0, z1), E.g(s, D, z1)]; M.cara('cal', f if sg > 0 else f[::-1])
        x, y, _ = E.g(c, D / 2, 0); z = zi + r * .5
        revolucion(M, 'bronce', x, y, [(r * .72, z - r * 1.5), (r * .5, z - r * 1.1), (r * .4, z - r * .5), (0, z - r * .3)], 8 if cerca else 4); barra(M, 'hierro', E.g(c - r, D / 2, z), E.g(c + r, D / 2, z), .06)
    E.bloque('cal', 0, L, 4, 10.4, 0, D); E.bloque('cal', -.12, L + .12, 10.05, 10.4, .14, D - .14)
    nicho(0, L / 2, 10.4, 13.0, 1.45, 11.7, .52); nicho(L / 2, L, 10.4, 13.0, L - 1.45, 11.7, .52)
    for i, x in enumerate((.12, .24, .4)): E.bloque('cal', -x, L + x, 13.0 + .16 * i, 13.16 + .16 * i, x, D - x)
    for s in (.3, L / 2, L - .3) if cerca else (): E.pilastra('cal', s, 10.4, 13.0, .42, .14, capitel='cal')
    c = L / 2; nicho(c - 1.2, c + 1.2, 13.48, 15.5, c, 14.35, .5)
    if cerca:
        E.anillo('cal', c, 14.35, .5, .16, .1)
        for x in (1.45, L - 1.45): E.anillo('cal', x, 11.7, .52, .16, .1)
    for sg in (-1, 1):                                  # aletones de curva escalonada
        for h0, h1, w in ((13.48, 13.85, 1.0), (13.85, 14.25, .68), (14.25, 14.65, .42), (14.65, 15.0, .2)): E.bloque('cal', *sorted((c + sg * 1.18, c + sg * (1.2 + w))), h0, h1, -.1, D + .1)
    E.bloque('cal', c - 1.45, c + 1.45, 15.5, 15.75, .22, D - .22)
    q = [(c + .95 * math.cos(math.pi * i / 8), 15.75 + .7 * math.sin(math.pi * i / 8)) for i in range(9)]
    E.plano('cal', q, -.05); E.plano('cal', q[::-1], D + .05)
    for a, b in zip(q, q[1:]): M.cara('cal', [E.g(a[0], -.05, a[1]), E.g(a[0], D + .05, a[1]), E.g(b[0], D + .05, b[1]), E.g(b[0], -.05, b[1])])
    barra(M, 'hierro', E.g(c, D / 2, 16.4), E.g(c, D / 2, 17.7), .05); barra(M, 'hierro', E.g(c - .4, D / 2, 17.25), E.g(c + .4, D / 2, 17.25), .05)
    # Muro bajo del antejardín, con pilares
    for a, b in (((-20.2, -16.6), (-4.6, -20.5)), ):
        W = Muro(M, m(*a), m(*b)); W.bloque('piedra', 0, W.L, -3, .7, 0, -.35)
        for i in range(4): W.bloque('cal', W.L * i / 3 - .35, W.L * i / 3 + .35, .1, 2.5, .1, -.5); W.bloque('piedra', W.L * i / 3 - .45, W.L * i / 3 + .45, 2.5, 2.7, .2, -.6)
        if cerca:
            for i in range(60): W.rect('hierro', W.L * i / 60, W.L * i / 60 + .05, .7, 2.1, -.17)
            W.bloque('hierro', 0, W.L, 1.85, 1.92, -.15, -.2)
    return M
