"""Basílica de Nuestra Señora de Chiquinquirá, Chapinero. Fachada neogótica de piedra y ladrillo, sin torres, sobre una terraza con locales. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, revolucion

PROCEDENCIA = ('MEDIDO: planta del templo de 29,1 m de frente, de la terraza de 7 m de fondo y del cuerpo posterior, Catastro Bogotá (560892, 560894, 560856). '
               'DEDUCIDO: todo el frente por proporción en «Iglesia de Nra Sra de Chiquinquira-Bogota.jpg», la única foto exterior: terraza con locales, tres portadas, nicho con tres imágenes, rosetón, gabletes, contrafuertes, pináculos y calados; alto del frente comprobado con los 25 m de nave que da es.wikipedia.org; que el frente alto mida 21,4 m y el resto sean capillas bajas sale de comparar esa foto, escalada con las personas, con la planta. '
               'SUPUESTO: costados, naves, cubiertas y cuerpo posterior, que ninguna foto muestra; el extremo sur del frente se repite por simetría. Las imágenes son volúmenes simples. Sin avisos comerciales.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 31.0, 'altura_tipo': 'deducida'}
HUELLAS = [560892, 560894, 560856]
FOTOS = ['File:Iglesia de Nra Sra de Chiquinquira-Bogota.jpg']
ORIGEN = (-74.0653, 4.63841)
COLORES = {'piedra': ((222, 194, 148), .9, 0), 'piedra-ocre': ((206, 168, 114), .92, 0), 'piedra-rosa': ((178, 124, 122), .8, 0), 'piedra-gris': ((168, 160, 144), .95, 0), 'ladrillo': ((116, 54, 46), .95, 0), 'vidrio': ((38, 42, 50), .25, 0),
           'cal-blanca': ((240, 238, 232), .8, 0), 'metal-verde': ((92, 164, 160), .6, .2), 'hierro': ((46, 44, 50), .6, .4), 'teja': ((134, 92, 74), .95, 0)}
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'chiquinquira-huella.json')))['piezas']}
ZT = 3.9                                          # piso de la terraza sobre el andén
FR = Muro(Malla('x'), (13.37, 20.14), (8.18, -8.53)); LF = FR.L; C = LF / 2
cam = lambda s, d, z: (*FR.l.p(s, d), z)
CAMARAS = [(cam(C + 7, 31, 1.7), cam(C - .3, 0, 15.2), 24), (cam(C + 34, 40, 44), cam(C, -10, 12), 34), (cam(C + 3, 14, 5.6), cam(C - .5, 0, 13.4), 20)]
SOL = 200


class Alto(Malla):
    """Malla con las alturas contadas desde dz."""
    dz = 0
    def cara(self, m, pts): super().cara(m, [(x, y, z + self.dz) for x, y, z in pts])


def arco(c, zi, r, n, k=.55):
    """Arco apuntado de derecha a izquierda; los centros pasan k·r del eje, así los anillos quedan paralelos."""
    e = k * r; t = math.acos(e / (r + e)); d = [(-e + (r + e) * math.cos(t * i / n), (r + e) * math.sin(t * i / n)) for i in range(n + 1)]
    return [(c + a, zi + b) for a, b in d] + [(c - a, zi + b) for a, b in d[-2::-1]]


def hacer(cerca=True):
    M = Alto('chiquinquira'); n = 5 if cerca else 3
    lin = lambda a, b: Muro(M, a, b, n); F = lin((13.37, 20.14), (8.18, -8.53)); g = F.g

    def barra(W, m, p, q, w, d0, d1, canto=True):
        """Listón entre dos puntos (s, z) del muro."""
        a = math.atan2(q[1] - p[1], q[0] - p[0]); u, v = -math.sin(a) * w / 2, math.cos(a) * w / 2; c = [(p[0] - u, p[1] - v), (q[0] - u, q[1] - v), (q[0] + u, q[1] + v), (p[0] + u, p[1] + v)]
        W.plano(m, c, d1)
        if canto: [M.cara(m, [W.g(x[0], d0, x[1]), W.g(y[0], d0, y[1]), W.g(y[0], d1, y[1]), W.g(x[0], d1, x[1])]) for x, y in ((c[0], c[1]), (c[2], c[3]))]

    def lanceta(W, m, c, z0, z1, r, d=.02, marco=None):
        d += .035; h = r * 1.45; p = [(c - r, z0), (c + r, z0)] + (arco(c, z1 - h, r, 2 if cerca else 1))
        if marco and cerca: k = r + .09; W.plano(marco, [(c - k, z0 - .06), (c + k, z0 - .06)] + arco(c, z1 - h, k, 2), d); d += .02
        W.plano(m, p, d)

    def muro_arco(W, m, s0, s1, z0, z1, c, r, zb, zi, d):
        """Paño con hueco apuntado."""
        a = arco(c, zi, r, n); W.rect(m, s0, c - r, z0, z1, d); W.rect(m, c + r, s1, z0, z1, d); sillares(W, s0, c - r, max(z0, 0), z1, d); sillares(W, c + r, s1, max(z0, 0), z1, d)
        if zb > z0: W.rect(m, c - r, c + r, z0, zb, d)
        k = len(a) // 2; W.plano(m, [(c + r, z1), (c, z1)] + a[k::-1], d); W.plano(m, [(c, z1), (c - r, z1)] + a[:k - 1:-1], d)

    def arquivoltas(W, c, r, zb, zi, q, w, p, d, tonos, zc=None):
        """q arcos concéntricos que se hunden p cada uno. Devuelve el radio y el plano del fondo."""
        for i in range(q):
            r1 = r - w; a, b = arco(c, zi, r, n), arco(c, zi, r1, n); m = tonos[i % len(tonos)]
            for j in range(len(a) - 1): W.plano(m, [b[j], a[j], a[j + 1], b[j + 1]], d); M.cara(m, [W.g(b[j][0], d, b[j][1]), W.g(b[j + 1][0], d, b[j + 1][1]), W.g(b[j + 1][0], d - p, b[j + 1][1]), W.g(b[j][0], d - p, b[j][1])])
            for x, y, k in ((c - r, c - r1, 1), (c + r1, c + r, -1)):
                mm = 'ladrillo' if zc and i % 2 else m; W.rect(m, x, y, zb, zi, d); t = y if k > 0 else x
                M.cara(m, [W.g(t, d, zb), W.g(t, d - p, zb), W.g(t, d - p, zi), W.g(t, d, zi)][::k])
            r, d = r1, d - p
        return r, d

    def aro(W, m, c, z, r, w, d, k=None, p=.07):
        """Anillo suelto con un canto corto hacia adentro."""
        k = k or (16 if cerca else 8); e = lambda x, i: (c + x * math.cos(2 * math.pi * i / k), z + x * math.sin(2 * math.pi * i / k))
        for i in range(k):
            a, b, u, v = e(r, i), e(r + w, i), e(r + w, i + 1), e(r, i + 1); W.plano(m, [a, b, u, v], d)
            M.cara(m, [W.g(a[0], d, a[1]), W.g(v[0], d, v[1]), W.g(v[0], d - p, v[1]), W.g(a[0], d - p, a[1])])

    def sillares(W, a, b, z0, z1, d, h=.62):
        """Sillares sueltos de tono más ocre o más gris, como el veteado de la foto."""
        if not cerca or b - a < .3: return
        q = max(1, round((b - a) / 1.0)); p = (b - a) / q
        for j in range(int((z1 - z0) / h)):
            for i in range(q):
                t = int(abs(math.sin((a + i * 7.3 + j * 3.7 + z0) * 12.9898) * 43758.5)) % 9
                if t < 2: W.rect('piedra-ocre', a + p * i + .02, a + p * (i + 1) - .02, z0 + h * j + .02, z0 + h * (j + 1) - .02, d + .03)

    def fondo(W, m, c, r, zb, zi, d): W.plano(m, [(c - r, zb), (c + r, zb)] + arco(c, zi, r, n), d)

    def remate(x, y, z, h, r=.16):
        """Florón de cuentas."""
        revolucion(M, 'piedra-gris', x, y, [(r * .5, z), (r * 1.5, z + h * .12), (r * .5, z + h * .22), (r * .45, z + h * .36), (r * 1.3, z + h * .46), (r * .4, z + h * .56), (r * .9, z + h * .68), (r * .3, z + h * .78), (0, z + h)] if cerca else [(r, z), (0, z + h)], 6 if cerca else 3)

    def gablete(W, c, a, z0, z1, d, w=.42, cr=0, fl=1.5, fondo_=True):
        """Gablete: tímpano, dos listones, frondas y florón."""
        if fondo_: W.plano('piedra', [(c - a, z0), (c + a, z0), (c, z1)], d - .22)
        for sg in (-1, 1):
            p, q = (c + sg * a, z0), (c, z1); barra(W, 'piedra', *((p, q) if sg < 0 else (q, p)), w, d - .5, d); L = math.dist(p, q)
            if cerca: barra(W, 'piedra-ocre', *((p, q) if sg < 0 else (q, p)), w * .3, d, d + .07)
            for i in range(cr if cerca else 0):
                t = (i + .7) / cr; x, z = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t; nx, nz = sg * (z1 - z0) / L, a / L; o = w / 2
                f = [(x + nx * o - nz * .1 * sg * -1, z + nz * o + .1 * nx * sg * -1), (x + nx * (o + .26), z + nz * (o + .26) + .12), (x + nx * o + nz * .1 * sg * -1, z + nz * o + .24)]
                M.cara('piedra-gris', [W.g(u, d - .2, v) for u, v in f]); M.cara('piedra-gris', [W.g(u, d - .2, v) for u, v in f[::-1]])
        x, y = W.l.p(c, d - .25); remate(x, y, z1 + w * .3, fl, .2)

    def cuadrilobulo(W, c, z, r, d, fnd='ladrillo'):
        """Medallón calado de cuatro lóbulos."""
        k = 8 if cerca else 5; W.plano(fnd, [(c + r * math.cos(2 * math.pi * i / k), z + r * math.sin(2 * math.pi * i / k)) for i in range(k)], d)
        if cerca:
            aro(W, 'piedra', c, z, r * .92, .16, d + .1, 12, .1)
            for i in range(4): t = math.pi / 2 * i; W.plano('piedra-ocre', [(c + r * .45 * math.cos(t) + r * .38 * math.cos(2 * math.pi * j / 6), z + r * .45 * math.sin(t) + r * .38 * math.sin(2 * math.pi * j / 6)) for j in range(6)], d + .02 + .01 * i)

    def pinaculo(x, y, z, r, h, hs, giro=math.pi / 8):
        """Torrecilla ochavada con nichos de ladrillo, corona de gabletes y aguja con cuentas."""
        k = 8 if cerca else 4; R = r / math.cos(math.pi / k)
        revolucion(M, 'piedra', x, y, [(R * 1.35, z - .55), (R * 1.35, z - .3), (R, z), (R, z + h), (R * 1.22, z + h + .12), (R * 1.22, z + h + .3), (R * .72, z + h + .5), (R * .16, z + h + hs * .62)] if cerca else [(R * 1.2, z - .5), (R, z), (R, z + h), (0, z + h + hs)], k, giro)
        if not cerca: return
        q = [(x + R * math.cos(giro + 2 * math.pi * i / k), y + R * math.sin(giro + 2 * math.pi * i / k)) for i in range(k)]
        for i in range(k):
            W = Muro(M, q[i], q[(i + 1) % k], 3); lanceta(W, 'ladrillo', W.L / 2, z + .2, z + h - .1, W.L * .27)
            W.plano('piedra', [(0, z + h + .1), (W.L, z + h + .1), (W.L / 2, z + h + .1 + W.L * 1.35)], R * .24)
        remate(x, y, z + h + hs * .6, hs * .42, .15)

    # ---- terraza con locales sobre el andén
    T = lin((6.08, 21.9), (1.28, -7.39)); LT = T.L; q = [T.l.p(0, 0), T.l.p(LT, 0), (8.18, -8.53), (13.37, 20.14)]
    M.prisma('piedra', q if sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4)) > 0 else q[::-1], -3, ZT, 'piedra-gris')
    T.rect('piedra-gris', 0, LT, -3, .45, .06); nb = 8; p = LT / nb
    for i in range(nb + 1): s = min(max(p * i, .32), LT - .32); T.bloque('piedra-gris', s - .32, s + .32, -3, 3.45, .16)
    for i in range(nb):
        a, b = p * i + .38, p * (i + 1) - .38
        if i in (1, 2, 3):                        # puertas de madera
            T.rect('piedra', a + .3, b - .3, 0, 3.2, .06); T.rect('vidrio', a + .7, b - .7, 0, 2.7, .09); T.rect('teja', a + .7, a + 1.35, 0, 2.7, .12); T.rect('ladrillo', a, a + .28, .45, 3.3, .04); T.rect('ladrillo', b - .28, b, .45, 3.3, .04)
        elif i in (4, 6):                         # vitrinas
            T.rect('piedra', a, b, .5, 3.4, .08); T.rect('piedra-ocre', a + .2, b - .2, 2.65, 3.2, .12); T.rect('vidrio', a + .3, b - .3, .85, 2.5, .11); T.rect('hierro', (a + b) / 2 - .03, (a + b) / 2 + .03, .85, 2.5, .13)
        else: T.rect('ladrillo', a, b, .5, 3.3, .05); T.rect('piedra', (a + b) / 2 - .4, (a + b) / 2 + .4, 2.3, 3.0, .08)
    T.bloque('piedra', 0, LT, 3.45, 3.72, .28); T.bloque('hierro', 0, LT, 3.72, 3.92, .36)
    # baranda de hierro entre postes de piedra
    M.dz = ZT; post = [.25] + [LT * k / 11 for k in range(1, 11)] + [LT - .25]
    for s in post: T.bloque('piedra-gris', s - .24, s + .24, 0, 1.2, .1, -.38); T.bloque('piedra-gris', s - .3, s + .3, 1.2, 1.36, .16, -.44)
    for a, b in zip(post, post[1:]):
        for z in (.12, 1.05): T.bloque('hierro', a + .24, b - .24, z, z + .06, -.1, -.16)
        k = round((b - a - .5) / .24) if cerca else 0
        for j in range(k):
            s = a + .24 + (b - a - .48) * (j + .5) / k; T.rect('hierro', s - .018, s + .018, .18, 1.05, -.12)
            if j % 2 == 0: M.cara('hierro', [T.g(s + .018, -.13, .18), T.g(s - .018, -.13, .18), T.g(s - .018, -.13, 1.05), T.g(s + .018, -.13, 1.05)])

    # ---- frente alto: medias medidas desde el eje C
    H1, HP = 7.8, 21.6; A = 10.7
    M.prisma('piedra-ocre', F.l.caja(C - A, C + A, -4.2, -1.75), -.1, 20.6, 'teja')                      # macizo detrás del frente
    for sg in (-1, 1):                                                                                  # cantos laterales
        W = lin(F.l.p(C + A, 0), F.l.p(C + A, -1.8)) if sg > 0 else lin(F.l.p(C - A, -1.8), F.l.p(C - A, 0)); W.rect('piedra', 0, W.L, 0, HP, 0)

    def portada(c, r, ap, tq):
        """Puerta abocinada con arquivoltas, capiteles blancos y columnillas rosadas."""
        zi = 2.45; N = tq if cerca else 2; w = (r - 1.35) / N; r1, d1 = arquivoltas(F, c, r, 0, zi, N, w, 1.2 / N, .22, ('piedra', 'piedra-ocre'))
        fondo(F, 'vidrio', c, r1, 0, zi, d1); d = d1 + .03
        for sg in (-1, 1):
            for i in range(N):
                x = c + sg * (r - w * (i + .5)); y = .22 - 1.2 / N * i
                if cerca: F.bloque('piedra-rosa', x - .1, x + .1, .35, 1.95, y + .06, y); F.bloque('cal-blanca', x - w * .5, x + w * .5, 1.95, 2.42, y + .1, y); F.bloque('piedra-gris', x - w * .5, x + w * .5, 0, .35, y + .1, y)
                else: F.rect('cal-blanca', x - w * .5, x + w * .5, 1.95, 2.42, y + .03)
        if cerca:                                 # hojas y tímpano calados en verde
            a, b = arco(c, zi, r1 - .06, n), arco(c, zi, r1 - .26, n)
            for j in range(len(a) - 1): F.plano('metal-verde', [b[j], a[j], a[j + 1], b[j + 1]], d + .03)
            a, b = arco(c, zi + .15, r1 * .62, n), arco(c, zi + .15, r1 * .62 - .07, n)
            for j in range(len(a) - 1): F.plano('metal-verde', [b[j], a[j], a[j + 1], b[j + 1]], d + .02)
            for z0, z1 in ((zi - .28, zi), (zi - .75, zi - .68), (.05, .12)): F.rect('metal-verde', c - r1, c + r1, z0, z1, d + .03)
            for x in (-r1 + .04, -.04, r1 - .1): F.rect('metal-verde', c + x, c + x + .06, 0, zi, d + .035)
            F.rect('piedra-ocre', c - .05, c + .05, zi + .3, zi + 1.3, d + .05); F.rect('piedra-ocre', c - .2, c + .2, zi + .85, zi + .97, d + .05)
        else: F.rect('metal-verde', c - r1, c + r1, zi - .3, zi, d)

    # centro, abajo: portada bajo una galería ciega de ladrillo
    B = 3.7; muro_arco(F, 'piedra', C - B, C + B, 0, H1, C, 2.6, 0, 2.45, .2); portada(C, 2.6, 0, 5)
    R = arco(C, 2.45, 2.75, 12)
    for i in range(11 if cerca else 7):
        x = C - 3.2 + 6.4 * (i + .5) / (11 if cerca else 7); lo = max([5.0 if abs(x - C) > 2.6 else 0] + [z for s, z in R if abs(s - x) < .5]) + .25
        if lo < H1 - .7: lanceta(F, 'ladrillo', x, lo, H1 - .32, .17, .22)
    F.bloque('piedra', C - B, C + B, H1 - .18, H1 + .12, .55)
    # centro, arriba: nicho profundo con rosetón e imágenes
    zi = 12.6; muro_arco(F, 'piedra', C - B, C + B, H1, 18.4, C, 2.95, H1 + .1, zi, 0); N = 5 if cerca else 2; r1, d1 = arquivoltas(F, C, 2.95, H1 + .1, zi, N, .19 * 5 / N, 1.6 / N, 0, ('piedra', 'piedra-ocre'))
    M.cara('piedra-gris', [F.g(C - 2.95, .5, H1 + .12), F.g(C + 2.95, .5, H1 + .12), F.g(C + 2.95, d1, H1 + .12), F.g(C - 2.95, d1, H1 + .12)])
    fondo(F, 'piedra', C, r1, H1, zi, d1); zr = 13.2; k = 16 if cerca else 8; rr = r1 * .8
    F.plano('vidrio', [(C + rr * math.cos(2 * math.pi * i / k), zr + rr * math.sin(2 * math.pi * i / k)) for i in range(k)], d1 + .03)
    for x in (-1.15, 0, 1.15): lanceta(F, 'vidrio', C + x, H1 + .3, 11.5 if x else 11.2, .42, d1 + .03, 'piedra-ocre')
    if cerca:
        sg_ = F.seg; F.seg = 8
        for r, w in ((rr * .93, .2), (rr * .26, .09)): aro(F, 'piedra', C, zr, r, w, d1 + .16, 20)
        cuadrilobulo(F, C, zr, rr * .24, d1 + .06, 'vidrio')
        for i in range(12):
            t = 2 * math.pi * i / 12; e, f = rr * .3, rr * .78; barra(F, 'piedra', (C + e * math.cos(t), zr + e * math.sin(t)), (C + f * math.cos(t), zr + f * math.sin(t)), .07, d1 + .03, d1 + .12, False)
        F.seg = 4
        for i in range(12): t = 2 * math.pi * (i + .5) / 12; aro(F, 'piedra', C + rr * .78 * math.cos(t), zr + rr * .78 * math.sin(t), rr * .13, .06, d1 + .11, 8)
        F.seg = sg_; cuadrilobulo(F, C, 15.35, .42, d1 + .03, 'vidrio')

    def imagen(s, z, h, cruz=False):
        x, y = F.l.p(s, .1); k = 8 if cerca else 4
        revolucion(M, 'cal-blanca', x, y, [(.36, z), (.34, z + h * .1), (.29, z + h * .45), (.36, z + h * .62), (.34, z + h * .74), (.13, z + h * .83), (.12, z + h * .85), (.17, z + h * .9), (.14, z + h * .97), (0, z + h)] if cerca else [(.36, z), (.32, z + h * .7), (.14, z + h * .85), (0, z + h)], k)
        if cerca:
            for e in (-1, 1): barra(F, 'cal-blanca', (s + e * .36, z + h * .66), (s + e * .1, z + h * .5), .16, .3, .5) if e < 0 else barra(F, 'cal-blanca', (s + .1, z + h * .5), (s + .36, z + h * .66), .16, .3, .5)
            if cruz: barra(F, 'cal-blanca', (s - .1, z + .05), (s + .95, z + h * .72), .16, .28, .42); barra(F, 'cal-blanca', (s - .05, z + h * .72), (s + .95, z + .05), .16, .26, .4)
    for x, z in ((-1.5, .45), (0, 1.05), (1.5, .55)): F.bloque('piedra-ocre', C + x - .48, C + x + .48, H1 + .1, H1 + z, .55, -.45); F.bloque('piedra', C + x - .54, C + x + .54, H1 + z - .14, H1 + z, .61, -.5)
    imagen(C - 1.5, H1 + .45, 2.75); imagen(C, H1 + 1.05, 3.0); imagen(C + 1.5, H1 + .55, 2.8, True)
    # gablete mayor con el reloj en su flor
    gz0, gz1, ga = 14.6, 25.2, 3.75
    aa = arco(C, zi, 3.05, n); aa = [p for p in aa if p[1] > gz0 + .3]
    F.plano('piedra', [(C, gz1)] + [(C - ga * .985, gz0 + .16)] + aa[:len(aa) // 2 - 1:-1], .06); F.plano('piedra', aa[:len(aa) // 2 + 1][::-1] + [(C + ga * .985, gz0 + .16), (C, gz1)], .06)
    M.cara('piedra-ocre', [F.g(C + .4, -1.8, 24), F.g(C - .4, -1.8, 24), F.g(C - 1.3, -1.8, 20.6), F.g(C + 1.3, -1.8, 20.6)][::-1])
    gablete(F, C, ga, gz0, gz1, .55, .62, 12, 1.9, False)
    zc = 20.3; k = 16 if cerca else 8; F.plano('ladrillo', [(C + 1.22 * math.cos(2 * math.pi * i / k), zc + 1.22 * math.sin(2 * math.pi * i / k)) for i in range(k)], .1)
    if cerca:
        F.anillo('piedra', C, zc, 1.22, .14, .24, 0, 2 * math.pi)
        for i in range(8): t = 2 * math.pi * i / 8; e = lambda r, f: (C + r * math.cos(t + f), zc + r * math.sin(t + f)); F.plano('piedra', [e(.4, -.4), e(.85, -.33), e(1.2, 0), e(.85, .33), e(.4, .4)], .16)
    F.anillo('piedra-ocre', C, zc, .5, .1, .3, 0, 2 * math.pi); F.plano('cal-blanca', [(C + .5 * math.cos(2 * math.pi * i / 10), zc + .5 * math.sin(2 * math.pi * i / 10)) for i in range(10)], .2)
    if cerca:
        for i in range(12): t = math.pi * i / 6; barra(F, 'ladrillo', (C + .34 * math.cos(t), zc + .34 * math.sin(t)), (C + .46 * math.cos(t), zc + .46 * math.sin(t)), .07, .2, .22, False)
        barra(F, 'hierro', (C, zc), (C + .02, zc + .38), .05, .2, .24, False); barra(F, 'hierro', (C, zc), (C + .24, zc - .1), .05, .2, .24, False)

    def cresta(a, b, z, d, paso=.62):
        for i in range(int((b - a) / paso) if cerca else 0):
            s = a + (b - a) * (i + .5) / int((b - a) / paso)
            for f in ([(s - .05, z), (s + .05, z), (s + .05, z + .2), (s - .05, z + .2)], [(s - .15, z + .28), (s, z + .16), (s + .15, z + .28), (s, z + .5)]): M.cara('piedra-gris', [F.g(u, d, v) for u, v in f]); M.cara('piedra-gris', [F.g(u, d, v) for u, v in f[::-1]])

    for sg in (-1, 1):
        # antepecho alto detrás del gablete, con lancetas de ladrillo
        a, b = sorted((C + sg * .4, C + sg * 4.3)); F.rect('piedra', a, b, 18.4, 23.0, -.3); M.cara('piedra-ocre', [F.g(b, -1.8, 18), F.g(a, -1.8, 18), F.g(a, -1.8, 23), F.g(b, -1.8, 23)]); F.bloque('piedra', a, b, 23.0, 23.3, -.1, -1.9)
        for i in range(5): lanceta(F, 'ladrillo', C + sg * (3.95 - .48 * i), 18.7, 22.7, .15, -.27)
        M.cara('piedra', [F.g(C + sg * 4.3, -.3, 18), F.g(C + sg * 4.3, -1.8, 18), F.g(C + sg * 4.3, -1.8, 23.2), F.g(C + sg * 4.3, -.3, 23.2)][::sg]); cresta(a + .8, b, 23.3, -.6)
        # nave lateral: portada con gablete, ventanal de tres luces y gablete alto
        c = C + sg * 7.1; s0, s1 = c - 2.15, c + 2.15; muro_arco(F, 'piedra', s0, s1, 0, H1, c, 2.0, 0, 2.45, .1); portada(c, 2.0, 0, 4)
        gablete(F, c, 1.95, 5.0, 9.9, .5, .34, 6, 1.7); cuadrilobulo(F, c, 7.0, .62, .32)
        for x in (-1.85, -1.5, 1.5, 1.85): lanceta(F, 'ladrillo', c + x, 5.9 + (1.85 - abs(x)) * 2.4, H1 - .35, .13, .13)
        F.bloque('piedra', s0, s1, H1 - .12, H1 + .14, .3)
        z2 = 14.3; muro_arco(F, 'piedra', s0, s1, H1, HP - 1.6, c, 1.5, H1 + .6, z2, -.05); r2, d2 = arquivoltas(F, c, 1.5, H1 + .6, z2, 3 if cerca else 1, .13 if cerca else .35, .22, -.05, ('piedra', 'piedra-ocre')); fondo(F, 'vidrio', c, r2, H1 + .6, z2, d2)
        for x in (-1.83, 1.83): F.rect('ladrillo', c + x - .26, c + x + .26, H1 + .4, 15.6, -.02)
        if cerca:
            for x in (-r2 / 3, r2 / 3): F.bloque('piedra', c + x - .06, c + x + .06, H1 + .6, z2 + .1, d2 + .14, d2)
            F.seg, sg_ = 4, F.seg
            for x in (-r2 * 2 / 3, 0, r2 * 2 / 3):
                u, v = arco(c + x, z2 - .1, r2 / 3 - .02, 3), arco(c + x, z2 - .1, r2 / 3 + .06, 3)
                for j in range(6): F.plano('piedra', [u[j], v[j], v[j + 1], u[j + 1]], d2 + .1)
                for i in range(9): z = H1 + 1.1 + i * .6; barra(F, 'hierro', (c + x - r2 / 3 + .06, z), (c + x + r2 / 3 - .06, z + .28 * (-1) ** i), .025, 0, d2 + .04, False)
            aro(F, 'piedra', c, z2 + r2 * 1.02, r2 * .3, .09, d2 + .12, 10); F.seg = sg_
        # gablete alto y antepecho calado
        gablete(F, c, 2.0, 15.0, 20.6, .4, .34, 7, 1.3, False); cuadrilobulo(F, c, 18.4, .42, .02, 'piedra-ocre')
        F.bloque('piedra', s0, s1, HP - 1.85, HP - 1.6, .12, -1.8); F.rect('piedra-ocre', s0, s1, HP - 1.6, HP, -.25); F.bloque('piedra', s0, s1, HP, HP + .22, -.1, -.6); M.cara('piedra-ocre', [F.g(s1, -.6, HP - 1.8), F.g(s0, -.6, HP - 1.8), F.g(s0, -.6, HP), F.g(s1, -.6, HP)]); cresta(s0, s1, HP + .22, -.35)
        if cerca:                                 # celosía de cuadrifolios
            for i in range(9):
                for j in range(3):
                    x, z = s0 + .24 + i * .478, HP - 1.32 + j * .5; F.plano('ladrillo', [(x - .16, z), (x, z - .16), (x + .16, z), (x, z + .16)], -.23); F.rect('piedra', x - .035, x + .035, z - .035, z + .035, -.21)

    # ---- contrafuertes: dos tramos, vierteaguas, templete y pináculo
    def contrafuerte(c, a, d1, d2, z1, z2, zp, fino=True):
        F.bloque('piedra-gris', c - a - .06, c + a + .06, -.1, 2.4, d1 + .08); F.bloque('piedra', c - a, c + a, 2.4, z1, d1); sillares(F, c - a, c + a, 2.4, z1 - .4, d1); sillares(F, c - a, c + a, z1 + 1.2, z2, d2)
        F.bloque('piedra', c - a - .08, c + a + .08, z1 - .3, z1 - .08, d1 + .1)
        M.cara('piedra-ocre', [F.g(c - a, d1, z1), F.g(c + a, d1, z1), F.g(c + a, d2, z1 + 1.2), F.g(c - a, d2, z1 + 1.2)])
        for x, k in ((c - a, 1), (c + a, -1)): M.cara('piedra', [F.g(x, 0, z1), F.g(x, d1, z1), F.g(x, d2, z1 + 1.2), F.g(x, 0, z1 + 1.2)][::k])
        F.bloque('piedra', c - a, c + a, z1 + 1.2, z2, d2); F.bloque('piedra', c - a - .1, c + a + .1, z2, z2 + .3, d2 + .12); F.bloque('piedra', c - a + .1, c + a - .1, z2 + .3, zp - .5, d2 - .3, -.4)
        for x in (-.36, .36): lanceta(F, 'ladrillo', c + x * a / .7, 2.75, z1 - .5, .16, d1 + .02); lanceta(F, 'ladrillo', c + x * a / .7, z1 + 1.5, z2 - .35, .16, d2 + .02)
        lanceta(F, 'ladrillo', c, .5, 1.75, .2, d1 + .1)
        for W, dd in ((lin(F.l.p(c + a, 0), F.l.p(c + a, 9)), 0), (lin(F.l.p(c - a, 9), F.l.p(c - a, 0)), 1)):
            if not cerca: break
            f = lambda d: 9 - d if dd == 1 else d
            # el muro lateral mira hacia afuera del contrafuerte
            lanceta(W, 'ladrillo', f(d1 * .55), 2.75, z1 - .5, .2); lanceta(W, 'ladrillo', f(d2 * .5), z1 + 1.5, z2 - .35, .17)
        if cerca:                                 # templete de dos frentes
            for x in (-a / 2, a / 2):
                F.rect('piedra', c + x - a * .42, c + x + a * .42, z2 + .3, z2 + 1.25, d2 - .1); lanceta(F, 'ladrillo', c + x, z2 + .4, z2 + 1.2, a * .2, d2 - .08); F.plano('piedra', [(c + x - a * .5, z2 + 1.2), (c + x + a * .5, z2 + 1.2), (c + x, z2 + 2.15)], d2 - .04)
                y = F.l.p(c + x, d2 - .25); revolucion(M, 'cal-blanca', *y, [(.13, z2 + 1.9), (.05, z2 + 2.5), (0, z2 + 2.75)], 5)
            F.bloque('piedra', c - a, c + a, z2 + .3, z2 + 1.2, d2 - .11, 0)
        x, y = F.l.p(c, -.35); pinaculo(x, y, zp, .62, 2.3, 4.6)
    for sg in (-1, 1): contrafuerte(C + sg * 4.35, .65, 1.45, .85, 6.4, 15.0, 19.4); contrafuerte(C + sg * 9.95, .72, 1.45, .85, 6.4, 15.0, 19.7)
    for sg in (-1, 1):
        x, y = F.l.p(C + sg * 3.75, -.9); remate(x, y, 23.4, 1.9, .24)
        x, y = F.l.p(C + sg * 10.2, -3.4); pinaculo(x, y, 18.6, .5, 1.9, 3.9)
        W = lin(F.l.p(C + A, -.0), F.l.p(C + A, -4.2)) if sg > 0 else lin(F.l.p(C - A, -4.2), F.l.p(C - A, 0))
        for z0, z1 in ((9.2, 14.6),): [lanceta(W, 'ladrillo', W.L * t, z0, z1, .2, .03) for t in (.25, .5, .75)]
        W.bloque('piedra', 0, W.L, 15.0, 15.3, .12)

    # ---- capillas bajas, naves y cuerpo posterior, sobrios
    k = lambda s, d, z: F.g(s, d, z); D = 33.5; hc = 8.6
    for sg in (-1, 1):
        a, b = (0, C - A) if sg < 0 else (C + A, LF); muro_arco(F, 'piedra', a, b, -.1, hc, (a + b) / 2, .8, 2.6, 5.0, -.5); fondo(F, 'vidrio', (a + b) / 2, .8, 2.6, 5.0, -.8); F.bloque('piedra', a, b, hc - .3, hc, -.35, -.6)
        e = .5 if sg < 0 else LF - .5; F.bloque('piedra', e - .5, e + .5, -.1, hc + .3, .15, -.7); x, y = F.l.p(e, -.25); pinaculo(x, y, hc + .9, .38, 1.2, 2.6)
        W = lin(F.l.p(LF, -.5), F.l.p(LF, -D)) if sg > 0 else lin(F.l.p(0, -D), F.l.p(0, -.5)); W.rect('piedra', 0, W.L, -3 - ZT, hc, 0)
        for i in range(6): s = W.L * (i + .5) / 6; lanceta(W, 'vidrio', s, 2.4, 6.6, .7, .03, 'piedra-ocre'); W.bloque('piedra-ocre', W.L * i / 6 - (.0 if i else -.0), W.L * i / 6 + .6, -.1, 7.4, .45)
        i0, i1 = (0, C - 6.0) if sg < 0 else (C + 6.0, LF); lo, hi = hc, 12.2
        q = [k(i0, -.5, lo), k(i1, -.5, hi), k(i1, -D, hi), k(i0, -D, lo)] if sg < 0 else [k(i0, -.5, hi), k(i1, -.5, lo), k(i1, -D, lo), k(i0, -D, hi)]; M.cara('teja', q)
        x0 = C + sg * 6.0; W = lin(F.l.p(x0, -4.2), F.l.p(x0, -D)) if sg > 0 else lin(F.l.p(x0, -D), F.l.p(x0, -4.2)); W.rect('piedra', 0, W.L, hi - .2, 18.2, 0)
        for i in range(6): lanceta(W, 'vidrio', W.L * (i + .5) / 6, 13.2, 17.2, .75, .03, 'piedra-ocre')
    for sg in (-1, 1): q = [k(C + sg * 6.3, -4.2, 18.1), k(C + sg * 6.3, -D, 18.1), k(C, -D, 22.0), k(C, -4.2, 22.0)]; M.cara('teja', q[::-1] if sg < 0 else q)
    Z = lin(F.l.p(LF, -D), F.l.p(0, -D)); Z.plano('piedra', [(0, -3 - ZT), (LF, -3 - ZT), (LF, hc), (C + 6, 12.2), (C + 6, 18.2), (C, 22), (C - 6, 18.2), (C - 6, 12.2), (0, hc)], 0)
    M.cara('piedra-ocre', [k(C - 6, -4.21, 18), k(C + 6, -4.21, 18), k(C, -4.21, 22)][::-1]); M.cara('piedra-ocre', [k(C - 6, -4.2, 18), k(C + 6, -4.2, 18), k(C, -4.2, 22)])
    M.dz = 0; q = P[560856]; M.prisma('piedra-ocre', q if sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q))) > 0 else q[::-1], -3, 6.0, 'teja')
    return M
