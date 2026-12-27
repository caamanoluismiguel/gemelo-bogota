"""Casa de Nariño. Solo la envolvente que se ve desde el espacio público; patios y cubierta sin detalle a propósito."""
import json, math, os
from piezas import Malla, Muro, Marco, limpia, revolucion

PROCEDENCIA = ('MEDIDO: contorno, pórtico de 19,5 por 4 m y alas, Catastro Bogotá. '
               'DEDUCIDO: altura, niveles, vanos, ocho columnas en cuatro pares, frontón con escudo, puerta y balcón de la fachada norte, por proporción con los 19,5 m del pórtico en dos fotos de frente de 2023 y 2024 (Presidencia, Leo Queen y Juan Diego Cano); escalinata de seis gradas, descanso y parapetos con balaustrada, de la foto elevada de Yeremi Ruiz y Emerson Rubio; largo del cuerpo saliente del lado occidental, de las fotos desde la plaza de Armas. '
               'SUPUESTO: vanos de las fachadas oriental, occidental y sur, que repiten el ritmo de la norte, y lugar en planta de los volúmenes altos de la cubierta. Los patios van cubiertos y sin detalle a propósito.')
HUELLAS = [601432, 599422]
FOTOS = ['20230628 Día LGBTIQ+ Casa de Nariño-Leo Queen5211 (53009616335).jpg', '20240627 Conmemoracion mes LGBTIQ-Juan Diego Cano05384 (53820813154).jpg',
         '20230628 Día LGBTIQ+ Casa de Nariño-Yeremi Ruiz-Emerson Rubio (2) (53009397314).jpg', 'Palacio de Nariño Presidencia.jpg',
         'Casa de Nariño y Vigilantes.jpg', 'Marco Avirama Avirama.jpg', 'Obra Vigilantes de Edgar Negret.jpg']
ORIGEN = (-74.0775, 4.59555)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 19.6, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((216, 192, 142), .9, 0), 'piedra-moldura': ((198, 174, 128), .9, 0), 'piedra-gris': ((150, 140, 116), .95, 0), 'vidrio': ((52, 66, 66), .25, 0),
           'madera-blanca': ((236, 234, 224), .7, 0), 'concreto-techo': ((142, 134, 118), .95, 0), 'hierro': ((38, 38, 38), .5, .5)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'casa-narino-huella.json')))['piezas']
m = Marco(0, 0, -30)
c = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c(16, 57, 4.5), c(16.5, 18, 7.5), 28), (c(75, 85, 55), c(8, 0, 4), 34), (c(27, 41, 3), c(15.5, 18, 8.5), 30)]
SOL = 170
PISO, Z1, ZC, ZB = 1.2, 5.3, 13.15, 15.6      # piso noble, imposta, base de la cornisa, remate de la balaustrada


def hacer(cerca=True):
    M = Malla('casa-narino')
    P = [m.inv(*p) for p in H['601432']['planta']]
    x0, x1 = 6.8, 26.3                               # el pórtico va aparte
    P = [p for p in P if not (x0 - .3 < p[0] < x1 + .3 and p[1] > 18.5)]
    v0 = 17.7
    # cuerpo saliente occidental: Catastro marca el quiebre a 8 m del pórtico; las fotos lo muestran tras seis vanos
    P = [p for p in P if not (-1.6 < p[0] < 0 and p[1] > 17)]
    P = limpia([m(*p) for p in P], .3)
    M.prisma('piedra', P, -3, ZC, 'concreto-techo')
    N = m.rect(-19.2, x0 + .4, v0 - .5, v0 + 1.2)
    M.prisma('piedra', N, -3, ZC, 'concreto-techo')
    M.prisma('concreto-techo', m.rect(-37, 50, -26, 17), ZC, ZC + .35)

    def ventana(W, s, z, w, h, alta, d=.0):
        b = .22
        if alta: W.rect('vidrio', s - w / 2, s + w / 2, z, z + h, d + .03)
        else: W.plano('vidrio', [(s - w / 2, z), (s + w / 2, z), (s + w / 2, z + h - .15), (s + w / 4, z + h - .03), (s, z + h), (s - w / 4, z + h - .03), (s - w / 2, z + h - .15)], d + .03)
        if not cerca:
            if alta: W.bloque('piedra-moldura', s - w / 2 - .4, s + w / 2 + .4, z + h + .45, z + h + .75, d + .3, d)
            return
        for x in ((-w / 2 + .04, 0, w / 2 - .04)): W.rect('madera-blanca', s + x - .05, s + x + .05, z, z + h - .12, d + .06)
        for y in (.02, h * .34, h * .66): W.rect('madera-blanca', s - w / 2, s + w / 2, z + y, z + y + .08, d + .065)
        for g in (-1, 1): W.bloque('piedra-moldura', s + g * (w / 2 + b / 2) - b / 2, s + g * (w / 2 + b / 2) + b / 2, z, z + h, d + .13, d)
        W.bloque('piedra-moldura', s - w / 2 - b, s + w / 2 + b, z + h, z + h + b, d + .13, d)
        W.bloque('piedra-moldura', s - w / 2 - .35, s + w / 2 + .35, z - .2, z, d + .24, d)
        if not alta: W.bloque('piedra-moldura', s - .14, s + .14, z + h, z + h + .4, d + .2, d)
        if alta: W.bloque('piedra-moldura', s - w / 2 - .45, s + w / 2 + .45, z + h + .5, z + h + .74, d + .36, d)

    def balaustrada(W, s0, s1, z, alto, d0, d1, paso, fina):
        W.bloque('piedra-gris', s0, s1, z, z + .3, d1, d0); W.bloque('piedra-gris', s0, s1, z + alto - .22, z + alto, d1, d0)
        n = max(1, round((s1 - s0) / paso))
        for i in range(n + 1):
            s = min(max(s0 + (s1 - s0) * i / n, s0 + .32), s1 - .32)
            W.bloque('piedra-moldura', s - .3, s + .3, z, z + alto + .08, d1 + .06, d0 - .06)
            if cerca: revolucion(M, 'piedra-gris', *W.l.p(s, (d0 + d1) / 2), [(.12, z + alto + .08), (.24, z + alto + .3), (.16, z + alto + .48), (0, z + alto + .55)], 6)
        if fina and cerca:
            for i in range(n):
                a, L = s0 + (s1 - s0) * i / n + .34, (s1 - s0) / n - .68; q = max(2, round(L / .42))
                for j in range(q):
                    s = a + L * (j + .5) / q
                    revolucion(M, 'piedra-moldura', *W.l.p(s, (d0 + d1) / 2), [(.06, z + .3), (.13, z + .3 + (alto - .52) * .35), (.05, z + alto - .22)], 4)
        else: W.bloque('piedra-moldura', s0, s1, z + .3, z + alto - .22, (d0 + d1) / 2 + .07, (d0 + d1) / 2 - .07)

    def fachada(W, s0, s1, vanos, norte=False, d=0.0, corn=(None, None)):
        """Zócalo, imposta, vanos, friso, cornisa y balaustrada de un tramo."""
        a, b = corn[0] if corn[0] is not None else s0, corn[1] if corn[1] is not None else s1
        W.bloque('piedra-moldura', s0, s1 + .1, Z1 + .1, Z1 + .4, d + .16, d)
        W.bloque('piedra-gris', s0, s1 + .12, -3, PISO - .1, d + .14, d)
        W.bloque('piedra-moldura', s0, s1 + .1, ZC - 1.4, ZC - 1.2, d + .1, d)
        for i, (h0, h1, x) in enumerate(((0, .3, .2), (.3, .55, .42), (.55, .9, .8)) if cerca else ((.0, .9, .65),)):
            W.bloque('piedra-moldura' if i < 2 else 'piedra-gris', a, b + x, ZC + h0, ZC + h1, d + x, d - .3)
        balaustrada(W, a, b, ZC + .9, ZB - ZC - .9, d - .25, d + .15, 4.2, norte)
        for s in vanos:
            ventana(W, s, PISO + .9, 1.35, 2.35, False, d); ventana(W, s, Z1 + 1.15, 1.35, 2.75, True, d)
        if cerca and norte:
            for s in (s0 + .5, s1 - .5):
                for j in range(9): W.bloque('piedra', s - .45, s + .45, PISO + .3 + j * 1.2, PISO + 1.2 + j * 1.2, d + .07, d)

    for i in range(len(P)):
        W = Muro(M, P[i], P[(i + 1) % len(P)], 8)
        a, b = m.inv(*P[i]), m.inv(*P[(i + 1) % len(P)])
        if a[1] > 17 and b[1] > 17 and W.L > 40:     # fachada norte: s crece hacia el occidente
            S = lambda u: a[0] - u
            fachada(W, 0, S(x1), [S(x1 + 1.9 + 4.1 * j) for j in range(6)], True, corn=(0, S(x1 + .1)))
            fachada(W, S(-19.2), W.L, [S(-19.2 - 2.6 - 4.1 * j) for j in range(4)], True)
        else:
            n = int((W.L - 1.2) / 4.2)
            fachada(W, 0, W.L, [W.L / 2 + (j - (n - 1) / 2) * 4.2 for j in range(n)])
    F = Muro(M, m(x0 + .4, v0 + 1.2), m(-19.2, v0 + 1.2), 8)
    fachada(F, .4, F.L, [.4 + 1.9 + 4.1 * j for j in range(6)], True, corn=(.4, F.L))

    # Pórtico: s = 0 en el extremo oriental, eje en 9,75 m
    Q = Muro(M, m(x1, v0), m(x0, v0), 10); E, D = 9.75, 4.0
    G = D + 3.2                                      # descanso frente a las columnas y seis gradas
    Q.bloque('piedra-moldura', 0, 19.5, -3, PISO, G)
    for i in range(5):
        Q.bloque('piedra-moldura', 0, 19.5, -3, PISO - .2 * (i + 1), G + .4 * (i + 1), G - .2)
        if cerca: Q.bloque('piedra-gris', 0, 19.5, PISO - .2 * i - .2, PISO - .2 * i - .15, G + .4 * i + .015, G - .1)
    for x in (-8.2, -3.05, 3.05, 8.2):
        for g in (-.85, .85):
            s = E + x + g; X, Y = Q.l.p(s, D - .75); n = 16 if cerca else 8; z = PISO; T = 11.25
            Q.bloque('piedra-moldura', s - .72, s + .72, z, z + .25, D - .03, D - 1.47)
            perf = [(.66, z + .25), (.7, z + .4), (.58, z + .55), (.57, z + 3.5), (.49, T - .75), (.55, T - .65), (.5, T - .55)] if cerca else [(.6, z + .25), (.5, T - .5)]
            revolucion(M, 'piedra', X, Y, perf, n)
            Q.bloque('piedra-moldura', s - .7, s + .7, T - .22, T, D - .05, D - 1.45)
            Q.bloque('piedra-moldura', s - .6, s + .6, T - .55, T - .22, D - .15, D - 1.35)
            if cerca:                                # volutas jónicas
                for h in (-1, 1):
                    q = [(s + h * .55 + .27 * math.cos(t * math.pi / 5), T - .48 + .27 * math.sin(t * math.pi / 5)) for t in range(10)]
                    Q.plano('piedra-moldura', q, D - .03)
                    for t in range(10):
                        (a0, b0), (a1, b1) = q[t], q[(t + 1) % 10]
                        M.cara('piedra-moldura', [Q.g(a0, D - 1.47, b0), Q.g(a1, D - 1.47, b1), Q.g(a1, D - .03, b1), Q.g(a0, D - .03, b0)])
                    Q.plano('piedra-gris', [(s + h * .55 + .1 * math.cos(t * math.pi / 3), T - .48 + .1 * math.sin(t * math.pi / 3)) for t in range(6)], D)
    for x in (.7, 5.45, 14.05, 18.8): Q.pilastra('piedra', x, PISO, 11.25, .9, .22, None, 'piedra-moldura')
    Q.bloque('piedra', 0, 19.5, 11.25, 13.15, D - .1, 0)
    Q.bloque('piedra-moldura', -.06, 19.56, 11.9, 12.05, D - .02, 0)
    Zf, Hf = 14.05, 3.35
    for i, (h0, h1, x) in enumerate(((0, .3, .1), (.3, .55, .35), (.55, .9, .7))): Q.bloque('piedra-moldura', -x, 19.5 + x, 13.15 + h0, 13.15 + h1, D + x, 0)
    if cerca:
        for i in range(48): Q.bloque('piedra-moldura', .05 + i * .407, .27 + i * .407, 13.21, 13.42, D + .3, D)
    # frontón macizo con techo a dos aguas hacia la fachada
    R = 10.45
    Q.plano('piedra', [(E - R + 1.0, Zf), (E + R - 1.0, Zf), (E, Zf + Hf - .35)], D - .1)
    for g in (-1, 1):
        for w0, w1, d0, d1 in ((-.38, -.12, 0, D + .3), (-.12, .22, 0, D + .72)):
            q = [(E + g * R, Zf + w0 + .2), (E, Zf + Hf + w0 + .2), (E, Zf + Hf + w1 + .2), (E + g * R, Zf + w1 + .2)]
            if g > 0: q = q[::-1]
            Q.plano('piedra-moldura', q, d1)
            for j in (0, 2):
                e, f = q[j], q[j + 1]
                M.cara('piedra-gris', [Q.g(e[0], -4, e[1]), Q.g(f[0], -4, f[1]), Q.g(f[0], d1, f[1]), Q.g(e[0], d1, e[1])])
        if cerca:
            for j in range(26):
                t = (j + .7) / 27; s = E + g * R * (1 - t); z = Zf + Hf * t - .42
                Q.plano('piedra-moldura', [(s - .1, z), (s + .1, z), (s + .1, z + .24), (s - .1, z + .24)], D + .16)
    for g in (-1, 1):                                # costados y espalda del techo del frontón
        a, b = sorted((E + g * R, E + g * (R - .1)))
        Q.bloque('piedra-moldura', a, b, Zf - .02, Zf + .41, D + .7, 0); Q.bloque('piedra-moldura', a, b, ZC + .3, Zf + .41, 0, -4)
    M.cara('piedra', [Q.g(x, -3.98, z) for x, z in ((E + R, ZC + .3), (E - R, ZC + .3), (E - R, Zf + .41), (E, Zf + Hf + .41), (E + R, Zf + .41))])
    # escudo: solo el relieve general (cóndor, banderas y campo)
    ala = [(-1.02, .95), (-.55, .62), (.55, .62), (1.02, .95), (.75, 1.2), (.3, 1.05), (.12, 1.28), (-.12, 1.28), (-.3, 1.05), (-.75, 1.2)]
    pano = [(0, -1.0), (.55, -.85), (1.0, -.35), (.85, .2), (.95, .75), (-.95, .75), (-.85, .2), (-1.0, -.35), (-.55, -.85)]
    campo = [(0, -.75), (.42, -.5), (.62, -.05), (.62, .6), (-.62, .6), (-.62, -.05), (-.42, -.5)]
    for x, q, d in (('piedra-gris', pano, .05), ('piedra-moldura', campo, .13), ('piedra-moldura', ala, .16)):
        q = [(E + a, Zf + 1.38 + b) for a, b in q]; Q.plano(x, q, D + d)
        for (a0, b0), (a1, b1) in zip(q, q[1:] + q[:1]): M.cara(x, [Q.g(a1, D + d, b1), Q.g(a0, D + d, b0), Q.g(a0, D - .1, b0), Q.g(a1, D - .1, b1)])
    if cerca:
        for z in (-.12, .24): Q.rect('piedra-gris', E - .56, E + .56, Zf + 1.38 + z - .02, Zf + 1.38 + z + .02, D + .145)
    # fondo del pórtico
    for x in (-5.6, 5.6):
        ventana(Q, E + x, PISO + .9, 1.4, 2.35, True); ventana(Q, E + x, Z1 + 1.15, 1.4, 2.75, True)
    ventana(Q, E, Z1 + .75, 1.5, 3.15, True)
    Q.rect('madera-blanca', E - 1.05, E + 1.05, PISO, PISO + 3.3, .06)
    for a, b, z, w in ((-1.35, -1.05, 0, 3.3), (1.05, 1.35, 0, 3.3), (-1.5, 1.5, 3.3, 3.75)): Q.bloque('piedra-moldura', E + a, E + b, PISO + z, PISO + w, .2)
    if cerca:
        Q.rect('piedra-gris', E - .03, E + .03, PISO, PISO + 3.3, .09)
        for g in (-1, 1):
            for z in (.35, 1.9): Q.bloque('madera-blanca', E + g * .53 - .32, E + g * .53 + .32, PISO + z, PISO + z + 1.1, .12, .06)
        for j in range(17): Q.bloque('hierro', E - 1.6 + j * .2 - .02, E - 1.6 + j * .2 + .02, Z1 + .62, Z1 + 1.5, .92, .88)
    Q.bloque('piedra-moldura', E - 1.7, E + 1.7, Z1 + .42, Z1 + .62, .95); Q.bloque('hierro', E - 1.65, E + 1.65, Z1 + 1.5, Z1 + 1.56, .94, .86)
    # Terraza con balaustrada a lado y lado de la escalinata
    for g in (-1, 1):
        p = lambda a, b: (E - b, E - a) if g < 0 else (E + a, E + b)
        for a, b, d, e in ((9.8, 25.2, D + 1.4, -.5), (9.8, 13.6, D + 4.6, D + 1.3)):
            s0, s1 = p(a, b); Q.bloque('piedra-gris', s0, s1, -3, PISO - .25 + (.02 if d > D + 2 else 0), d, e)
        s0, s1 = p(13.6, 25.2); balaustrada(Q, s0, s1, PISO - .23, 1.15, D + 1.05, D + 1.4, 3.6, True)
        s0, s1 = p(9.8, 13.6); balaustrada(Q, s0, s1, PISO - .23, 1.15, D + 4.25, D + 4.6, 3.8, True)
        for x in (9.98, 13.42):                      # tramos que devuelven el parapeto hacia el palacio
            A, B = Q.l.p(E + g * x, D + 4.2), Q.l.p(E + g * x, D + 1.45); balaustrada(Muro(M, A, B), 0, math.dist(A, B), PISO - .23, 1.15, -.15, .15, 2.75, True)
    # Volúmenes altos retirados
    for u0, u1, w0, w1, z in ((-14.5, -.5, 5, 14.5, 19.6), (-.5, 8.5, 5.5, 13.5, 17.9), (8.5, 19.5, 5, 13.5, 18.5), (-19, 27, 3, 5.4, 16.2)):
        M.prisma('piedra', m.rect(u0, u1, w0, w1), ZC, z, 'concreto-techo')
        for A, B in (((u1, w1), (u0, w1)), ((u0, w1), (u0, w0)), ((u1, w0), (u1, w1))): Muro(M, m(*A), m(*B)).bloque('piedra-moldura', 0, math.dist(A, B), z - .3, z + .06, .15)
    T = limpia(H['599422']['planta']); M.prisma('piedra', T, ZC, 19.0, 'concreto-techo')
    for u, v in ((-19.2 + .5, v0 + .9), (49.4, 17.2)):     # jarrones de las esquinas
        revolucion(M, 'piedra-gris', *m(u, v), [(.3, ZB), (.12, ZB + .35), (.42, ZB + .8), (.45, ZB + 1.1), (.28, ZB + 1.2), (.4, ZB + 1.4), (0, ZB + 1.4)], 10 if cerca else 6)
    return M
