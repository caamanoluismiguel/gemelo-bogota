"""Plaza de toros La Santamaría. Círculo, ruedo y terraza: Catastro. Arquería, portada y graderías: contadas en fotos de Commons.
El anillo se arma por módulos: 46 vanos iguales y la portada mudéjar, que ocupa el resto del círculo."""
import json, math, os
from piezas import Malla, Muro, limpia, revolucion

PROCEDENCIA = ('MEDIDO: radio exterior de 42,5 m, radio del ruedo de 22,1 m y borde de la terraza, Catastro Bogotá. '
               'DEDUCIDO: paso de los vanos (unos 7,2 grados) y ancho de la portada, contados en la foto aérea de Rvsdelfin; alturas y arcos de herradura por proporción con ese paso '
               'en fotos de Sfabarafe, Dvwoud09 y Peter Angritt; graderías, escaleras rojas, galería y reloj, de la foto aérea. '
               'SUPUESTO: que los vanos del costado oriental, tapado por árboles, son iguales a los del occidental; número exacto de gradas; fondo de la portada; altura de la terraza sobre la calle.')
HUELLAS = [564801]
FOTOS = ['File:Plaza Externa.JPG', 'File:La Plaza de Toros de Santa Maria.JPG', 'File:Plaza de Toros - Entrada Principal vista desde abajo.JPG', 'File:Plaza de Toros - Entrada Principal desde el lado sur este.jpg',
         'File:Centro Cultural - Antigua Plaza de Toros Santa María.JPG', 'File:Almenas Plaza Cultural la Santamaría.jpg']
ORIGEN = (-74.06806, 4.61305)
SOMBRA_ANILLO = 32                                   # hueco al centro: la sombra va por gajos, no como un bloque macizo
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.3, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((178, 112, 76), .92, 0), 'fondo': ((128, 72, 48), .95, 0), 'dovela': ((158, 92, 62), .92, 0), 'piedra': ((186, 172, 146), .9, 0), 'cal': ((226, 224, 214), .9, 0),
           'sombra': ((44, 38, 36), .9, 0), 'teja': ((104, 84, 72), .95, 0), 'grada': ((158, 160, 158), .95, 0), 'rojo': ((142, 36, 38), .8, 0), 'arena': ((206, 178, 130), .98, 0)}
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'santamaria-huella.json')))['piezas']['564801']['planta']
OX, OY, R, RR = .1, .25, 42.5, 22.1
SUELO_EN = [(OX, OY)] + [(round(OX + 21 * math.cos(k * math.pi / 6), 1), round(OY + 21 * math.sin(k * math.pi / 6), 1)) for k in range(12)]   # el ruedo va encima del relieve
EJE, MEDIA, N = math.radians(177.5), 9.3, 46                    # eje de la portada, medio ancho y número de vanos
ZG, ZCOR = 10.4, 14.8                                          # piso de la galería y cornisa


def pol(r, t):
    return (OX + r * math.cos(t), OY + r * math.sin(t))


def pt(u, v):                                                  # ejes de la portada: u hacia la calle, v a lo largo de la fachada
    c, s = math.cos(EJE), math.sin(EJE)
    return (OX + u * c - v * s, OY + u * s + v * c)


cam = lambda u, v, z: (*pt(u, v), z)
CAMARAS = [(cam(75, 36, 1.6), cam(40, 5, 8), 30), (cam(125, 70, 80), cam(4, 2, 2), 40), (cam(64, 5, 1.2), cam(46, .5, 9), 24)]
SOL = 235


def hacer(cerca=True):
    M = Malla('santamaria')

    def celosia(w, x0, x1, z0, z1, d, paso, ancho, arco=None):
        """Rombos de ladrillo: dos familias de tiras a 45 grados, cortadas por el arco (centro, alto, radio)."""
        for signo, dd in ((1, d), (-1, d + .05)):
            k = math.floor((x0 - signo * z1 if signo > 0 else x0 + z0) / paso) * paso
            fin = x1 - z0 if signo > 0 else x1 + z1
            while k <= fin:                                    # x = k + signo * z
                a, b = sorted(((x0 - k) * signo, (x1 - k) * signo))
                a, b = max(a, z0), min(b, z1)
                k += paso
                if b - a < .15: continue
                q = k - paso; tramos = [(a, b)]
                if arco:
                    c, zc, r = arco                            # corte de la recta con el círculo
                    A, B, C = 2, 2 * (signo * (q - c) - zc), (q - c) ** 2 + zc ** 2 - r * r
                    D = B * B - 4 * A * C
                    if D > 0:
                        t0, t1 = (-B - D ** .5) / 4, (-B + D ** .5) / 4
                        tramos = [(a, min(b, t0)), (max(a, t1), b)]
                for u, v in tramos:
                    if v - u > .12:
                        h = ancho * .7071
                        w.plano('ladrillo', [(q + signo * u + h, u), (q + signo * v + h, v), (q + signo * v - h, v), (q + signo * u - h, u)], dd)

    def herradura(w, c, x0, x1, z0, z1, hw, zi, zc, r, dov, fondo_d, paso, n=10):
        """Paño con hueco de herradura de verdad: jambas, arco, dovelas, impostas y celosía encima."""
        a0 = math.asin((zc - zi) / r)
        arco = [(c + r * math.cos(t), zc + r * math.sin(t)) for t in [-a0 + (math.pi + 2 * a0) * i / n for i in range(n + 1)]]
        izq, der = arco[n // 2:], arco[:n // 2 + 1]
        w.plano('fondo', [(x0, zi), (c - hw, zi)] + izq[::-1] + [(c, z1), (x0, z1)], -.12)
        w.plano('fondo', [(c + hw, zi), (x1, zi), (x1, z1), (c, z1)] + der[::-1], -.12)
        w.rect('ladrillo', x0, c - hw, z0, zi, -.05); w.rect('ladrillo', c + hw, x1, z0, zi, -.05)
        borde = [(c + hw, z0), (c + hw, zi)] + arco + [(c - hw, zi), (c - hw, z0)]
        for p, q in zip(borde, borde[1:]):                     # intradós
            M.cara('cal' if fondo_d < -1 else 'dovela', [w.g(p[0], -.05, p[1]), w.g(q[0], -.05, q[1]), w.g(q[0], fondo_d, q[1]), w.g(p[0], fondo_d, p[1])])
        w.anillo('dovela', c, zc, r, dov, .12, -a0, math.pi + a0)
        for s in (-1, 1):
            b = sorted((c + s * (hw - .12), c + s * (r + dov)))
            w.bloque('piedra', b[0], b[1], zi - .32, zi, .2, -.1)
        celosia(w, x0, x1, zi + .3, z1, -.08, paso, paso * .3, (c, zc, r + dov - .08))

    # Vanos del anillo
    t0 = EJE + math.asin(MEDIA / R); dt = (2 * math.pi - 2 * math.asin(MEDIA / R)) / N
    for k in range(N):
        a, b = t0 + k * dt, t0 + (k + 1) * dt
        w = Muro(M, pol(R, a), pol(R, b), 8); L = w.L; c = L / 2; e = .58
        i0, i1 = (pol(R - 5.6, a), pol(R - 5.6, b))
        if cerca:
            w.rect('ladrillo', 0, c - 1.75, -3, 2.75, 0); w.rect('ladrillo', c + 1.75, L, -3, 2.75, 0); w.bloque('dovela', c - 1.75, c + 1.75, 2.15, 2.75, 0, -.5)
            herradura(w, c, e, L - e, 2.95, 11.6, 1.32, 6.35, 7.35, 1.62, .55, -.8, .78, 8)
            w.bloque('piedra', e, L - e, 2.7, 2.95, .28, -.8)
            w.bloque('ladrillo', 0, L, 11.6, ZCOR - .5, 0, -.4)
            w.seg = 5
            for s in (-.62, .62):                              # ventana doble de la galería
                w.vano('sombra', c + s, 12.6, 13.35, .5, .03); w.anillo('dovela', c + s, 13.35, .5, .2, .1)
            for s in (-1.18, 0, 1.18): w.bloque('piedra', c + s - .09, c + s + .09, 12.6, 13.4, .1)
            w.bloque('piedra', c - 1.35, c + 1.35, 12.45, 12.6, .16)
            w.bloque('dovela', 0, L, ZCOR - .5, ZCOR - .25, .2); w.bloque('dovela', 0, L, ZCOR - .25, ZCOR, .4)
            M.cara('sombra', [(*w.l.p(0, -2.4), -.5), (*w.l.p(L, -2.4), -.5), (*w.l.p(L, -2.4), 2.7), (*w.l.p(0, -2.4), 2.7)])
            M.cara('cal', [(*w.l.p(0, -2.4), 2.72), (*w.l.p(L, -2.4), 2.72), (*w.l.p(L, 0), 2.72), (*w.l.p(0, 0), 2.72)])
        else:
            w.rect('ladrillo', 0, L, -3, ZCOR, 0); w.rect('sombra', c - 1.75, c + 1.75, 0, 2.2, .03); w.rect('fondo', e, L - e, 7.6, 11.6, .03)
            w.plano('sombra', [(c - 1.3, 2.95), (c + 1.3, 2.95), (c + 1.3, 6.4), (c + 1.62, 7.35), (c + 1.1, 8.5), (c, 8.97), (c - 1.1, 8.5), (c - 1.62, 7.35), (c - 1.3, 6.4)], .06)
            w.rect('sombra', c - 1.1, c + 1.1, 12.6, 13.8, .03)
            M.cara('dovela', [w.g(0, 0, ZCOR - .5), w.g(L, 0, ZCOR - .5), w.g(L, .4, ZCOR), w.g(0, .4, ZCOR)])
        M.cara('cal', [(*w.l.p(0, -.9), 11.4), (*w.l.p(L, -.9), 11.4), (*i1, 3.2), (*i0, 3.2)] if cerca else [(*w.l.p(0, -.9), 11.4), (*w.l.p(L, -.9), 11.4), (*i1, 11.3), (*i0, 11.3)])
        # contrafuerte entre vanos: uno grueso con pináculo y uno delgado
        grueso = k % 2 == 1
        g = Muro(M, pol(R / math.cos(.0), a - .55 / R), pol(R, a + .55 / R)); d = .38 if grueso else .07
        if cerca or grueso:
            g.bloque('ladrillo', 0, g.L, -3, ZCOR - .5, d, -.3)
        if cerca:
            g.bloque('piedra', -.05, g.L + .05, -3, .3, d + .08, -.2)
            g.plano('fondo', [(g.L / 2 - .24, 13.1), (g.L / 2, 12.5), (g.L / 2 + .24, 13.1), (g.L / 2, 13.7)], d + .03)
        if grueso:
            g.bloque('ladrillo', g.L / 2 - .28, g.L / 2 + .28, ZCOR - .1, ZCOR + 1.35, .3, -.26)
        # cubierta de la galería, con borde de teja
        ex, tl = [pol(R + .55, x) for x in (a, b)], [pol(R - .5, x) for x in (a, b)]
        inn = [pol(37.4, x) for x in (a, b)]
        M.cara('teja', [(*ex[0], ZCOR + .02), (*ex[1], ZCOR + .02), (*tl[1], ZCOR + .35), (*tl[0], ZCOR + .35)])
        M.cara('grada', [(*tl[0], ZCOR + .35), (*tl[1], ZCOR + .35), (*inn[1], ZCOR - .35), (*inn[0], ZCOR - .35)])
        M.cara('ladrillo', [(*inn[0], ZCOR - .75), (*inn[1], ZCOR - .75), (*inn[1], ZCOR - .35), (*inn[0], ZCOR - .35)])

    # Interior: galería cubierta, dos tendidos con pasillo, contrabarrera, barrera y ruedo
    S = 46 if cerca else 23
    esc = 16 if cerca else 5
    def aro(m, r0, z0, r1, z1, n=S, a=0, b=2 * math.pi):
        revolucion(M, m, OX, OY, [(r0, z0), (r1, z1)], n, 0, a, b)
    aro('rojo', 41.6, ZG, 41.6, ZG + 1.6); aro('cal', 41.6, ZG + 1.6, 41.6, ZCOR); aro('grada', 37.5, ZG, 41.6, ZG)
    aro('rojo', 37.5, ZG, 37.5, ZG + .95)
    perfil = [(RR + .9, 1.9)]
    for i in range(esc):
        r, z = perfil[-1]
        ancho, alto = (37.5 - RR - .9 - 1.0) / esc, (ZG - 1.9) / esc
        perfil += [(r + ancho + (1.0 if i == esc // 2 else 0), z), (r + ancho + (1.0 if i == esc // 2 else 0), z + alto)]
    revolucion(M, 'grada', OX, OY, perfil, S)
    if cerca:
        mitad = 2 * (esc // 2) + 2
        for j in range(10):                                    # escaleras rojas, alternadas entre tendido bajo y alto
            t = EJE + math.pi / 10 + j * math.pi / 5
            for tr, dx in ((perfil[:mitad], 0), (perfil[mitad:], math.pi / 10)):
                h = .55 / tr[0][0]
                pr = [(r - .05, z + .05) for r, z in tr]
                revolucion(M, 'rojo', OX, OY, pr, 1, 0, t + dx - h, t + dx + h)
        for j in range(5):                                     # vomitorios
            t = EJE + math.pi / 5 + j * 2 * math.pi / 5
            v = Muro(M, pol(31.6, t + 1.1 / 31.6), pol(31.6, t - 1.1 / 31.6))
            v.bloque('cal', 0, v.L, 6.2, 8.5, 0, -2.2); v.rect('sombra', .35, v.L - .35, 6.3, 8.2, .03)
        for k in range(N):                                     # postes de la galería
            t = t0 + k * dt; x, y = pol(37.75, t)
            M.prisma('piedra', [(x - .14, y - .14), (x + .14, y - .14), (x + .14, y + .14), (x - .14, y + .14)], ZG, ZCOR - .5)
    aro('rojo', RR + .9, 0, RR + .9, 1.9); aro('cal', RR + .86, 1.55, RR + .86, 1.75) if cerca else None
    aro('arena', 0, .06, RR + .9, .06)
    aro('rojo', RR - 1, 0, RR - 1, 1.4); aro('rojo', RR - .8, 0, RR - .8, 1.4); aro('rojo', RR - 1, 1.4, RR - .8, 1.4)
    t = math.radians(11); x = Muro(M, pol(37.6, t + 1.3 / 37.6), pol(37.6, t - 1.3 / 37.6))      # reloj sobre la galería
    x.bloque('ladrillo', 0, x.L, ZCOR - .8, ZCOR + 2.4, 0, -.5)
    x.plano('cal', [(x.L / 2 + 1.0 * math.cos(q * math.pi / 8), ZCOR + 1.1 + 1.0 * math.sin(q * math.pi / 8)) for q in range(16)], .05)

    # Portada: dos torres y cuerpo central con gran arco de herradura
    UF, UB, C = 47.0, 40.9, 3.8
    q = lambda u0, u1, v0, v1: [pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1)]
    for s in (-1, 1):
        a, b = sorted((s * C, s * MEDIA))
        M.prisma('ladrillo', q(UB, UF - .2, a, b), -3, 17.0)
        for i, (x, m) in enumerate(((.3, 'dovela'), (.55, 'teja'), (-.35, 'ladrillo'), (-.1, 'teja'))):
            M.prisma(m, q(UB - max(x, 0), UF - .2 + x, a - x, b + x), (17.0, 17.2, 17.4, 18.05)[i], (17.2, 17.4, 18.05, 18.3)[i], base=True)
        lado = ((pt(UF - .2, b), pt(UB + .6, b)) if s > 0 else (pt(UB + .6, a), pt(UF - .2, a)))
        for A, B in ((pt(UF - .2, a), pt(UF - .2, b)), lado):
            w = Muro(M, A, B, 6); m = w.L / 2; g = .8
            if cerca:                                          # el paño de rombos queda hundido entre fajas
                w.bloque('ladrillo', 0, m - g, 5, 17, .2); w.bloque('ladrillo', m + g, w.L, 5, 17, .2)
                w.bloque('ladrillo', m - g, m + g, 12.7, 13.6, .2); w.bloque('ladrillo', m - g, m + g, 15.5, 17, .2); w.bloque('ladrillo', m - g, m + g, 6.5, 7.0, .2)
            w.rect('fondo', m - g, m + g, 7.0, 12.7, .03)
            if cerca: celosia(w, m - g, m + g, 7.0, 12.7, .08, .72, .22)
            w.rect('sombra', m - g, m + g, 13.6, 15.5, .04)
            w.bloque('piedra', m - g - .15, m + g + .15, 13.4, 13.6, .32)
            if cerca:
                M.cara('teja', [w.g(m - 1.15, .85, 15.3), w.g(m + 1.15, .85, 15.3), w.g(m + 1.15, .2, 15.75), w.g(m - 1.15, .2, 15.75)])
                for x in (-1.05, 1.05): w.bloque('piedra', m + x - .08, m + x + .08, 14.7, 15.35, .55)
                for x in (-.42, .42): w.vano('sombra', m + x, 5.2, 6.0, .34, .05); w.anillo('dovela', m + x, 6.0, .34, .14, .24)
                w.bloque('piedra', m - .07, m + .07, 5.2, 6.0, .2); w.bloque('piedra', m - .95, m + .95, 5.0, 5.2, .3)
                for x in (.75, w.L - .75):                     # placas con roseta
                    w.bloque('piedra', x - .6, x + .6, 3.4, 4.6, .16); w.anillo('dovela', x, 4.0, .3, .12, .2, 0, 2 * math.pi)
            w.rect('sombra', m - 1.35, m + 1.35, 0, 3.0, .05)
            w.bloque('piedra', 0, m - 1.4, -3, .35, .12); w.bloque('piedra', m + 1.4, w.L, -3, .35, .12)
    w = Muro(M, pt(UF - .55, -C), pt(UF - .55, C), 14); m = C
    if cerca:
        herradura(w, m, 0, 2 * C, -1, 12.5, 2.3, 4.6, 6.2, 2.7, .95, -2.6, .92, 14)
        f = Muro(M, pt(UF - 3.15, -C), pt(UF - 3.15, C), 12)
        f.rect('cal', 0, 2 * C, -1, 12.5, 0)
        f.plano('sombra', [(m - 1.45, 0), (m + 1.45, 0), (m + 1.45, 3.4)] + [(m + 1.75 * math.cos(x), 4.4 + 1.75 * math.sin(x)) for x in [-.6 + (math.pi + 1.2) * i / 12 for i in range(13)]] + [(m - 1.45, 3.4)], .05)
        w.rect('cal', 0, 2 * C, -.02, .0, -.2)
    else:
        w.rect('ladrillo', 0, 2 * C, -3, 12.5, 0); w.rect('fondo', .2, 2 * C - .2, 8, 12.4, .04)
        w.plano('sombra', [(m - 2.3, 0), (m + 2.3, 0), (m + 2.3, 4.6)] + [(m + 2.7 * math.cos(x), 6.2 + 2.7 * math.sin(x)) for x in [-.6 + (math.pi + 1.2) * i / 8 for i in range(9)]] + [(m - 2.3, 4.6)], .07)
    M.prisma('ladrillo', q(UB, UF - .55, -C, C), 12.5, 16.0, 'teja', base=True)
    w.bloque('dovela', 0, 2 * C, 12.4, 12.7, .14); w.bloque('piedra', .4, 2 * C - .4, 13.35, 13.55, .22)
    for i in range(5):                                         # galería de cinco arcos
        x = m + (i - 2) * 1.32
        w.vano('sombra', x, 13.55, 14.35, .54, .04)
        if cerca: w.anillo('dovela', x, 14.35, .54, .2, .12)
    if cerca:
        for i in range(6): w.bloque('piedra', m + (i - 2.5) * 1.32 - .1, m + (i - 2.5) * 1.32 + .1, 13.55, 14.4, .14)
    w.bloque('dovela', 0, 2 * C, 15.7, 16.0, .22)
    for i in range(10):                                        # almenas escalonadas
        x = .38 + i * (2 * C - .76) / 9
        for h, a0, a1 in (((.25, 16, 16.55), (.16, 16.55, 16.95), (.08, 16.95, 17.25)) if cerca else ((.2, 16, 17.2),)):
            w.bloque('ladrillo', x - h, x + h, a0, a1, 0, -.35)

    # Terraza de Catastro con muro a la calle, antepecho y portones
    T = limpia([p for p in P if math.dist(p, (OX, OY)) > R + .9], .3)
    arco = [pol(R - 1.5, math.atan2(T_[1] - OY, T_[0] - OX)) for T_ in T]
    i0 = min(range(len(T)), key=lambda i: math.dist(T[i], (-53.74, 26.22)))
    T = T[i0:] + T[:i0]                                        # de la esquina norte hacia el sur, por la calle
    a0, a1 = math.radians(153), math.radians(264)
    T = T + [pol(R - 1.2, a1 - (a1 - a0) * i / 14) for i in range(15)]
    M.prisma('fondo', T, -6.5, .04)
    n = len(T) - 15
    for i in range(n - 1):
        w = Muro(M, T[i], T[i + 1])
        if w.L < .4: continue
        if T[i][0] < -59 and T[i + 1][0] < -59 and 9 < w.L < 11:   # baranda frente a la portada
            w.bloque('ladrillo', 0, w.L, -6.5, .2, .04, -.35)
            for k in range(26 if cerca else 0): w.bloque('sombra', .2 + k * w.L / 26, .25 + k * w.L / 26, .2, 1.1, -.1, -.15)
            w.bloque('sombra', 0, w.L, 1.1, 1.17, -.08, -.16)
            continue
        w.bloque('ladrillo', 0, w.L, -6.5, 1.0, .04, -.35)
        if cerca: w.bloque('dovela', 0, w.L, 1.0, 1.16, .12, -.42)
        if cerca and w.L > 9:
            for k in range(1, int(w.L / 4)): w.bloque('ladrillo', k * 4 - .35, k * 4 + .35, -6.5, 1.0, .16)
    for y in (3.4, 23.0, -30.0):
        cand = [(T[i], T[i + 1]) for i in range(n - 1) if (T[i][1] - y) * (T[i + 1][1] - y) <= 0 and T[i][0] < -50]
        if cand:
            A, B = min(cand, key=lambda ab: ab[0][0]); w = Muro(M, A, B)
            c = (y - A[1]) / (B[1] - A[1]) * w.L
            w.bloque('rojo', c - 1.9, c + 1.9, -6.5, -2.2, .22); w.bloque('piedra', c - 2.2, c + 2.2, -2.2, -1.75, .3)
    return M
