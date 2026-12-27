"""Tropicario del Jardín Botánico: seis cúpulas de vidrio con zócalo de concreto, esclusas, humedal y pasarela."""
import json, math, os
from piezas import Malla, barra, area

PROCEDENCIA = ('MEDIDO: contorno de las seis cúpulas, calcado sobre la ortoimagen urbana 2025 (SDP, SIGLA S.A.S., IDECA, CC BY 4.0; error cercano a 0,5 m); la huella de Catastro 1090241 no dibuja las cúpulas. '
               'Alturas de diseño, no de lo construido: 20,00 m, 12,35 m y 7,45 m en las secciones de DARP publicadas por Metalocus (metalocus.es, Instrumento para el conocimiento). '
               'DEDUCIDO: quiebres del vidrio, zócalo inclinado, cuellos, esclusas, pasarela, humedal y graderías, de esas secciones y de la planta 0,00, ajustada a los seis contornos; ritmo de perfiles y color, de las fotos del mismo artículo. '
               'SUPUESTO: número exacto de perfiles. La plazoleta y la gradería hundidas, a unos 4 m de profundidad, se muestran a nivel del jardín porque el relieve del visor las taparía; el interior no se modela.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 20.0, 'altura_tipo': 'medida', 'altura_que': 'la cubierta de las dos cúpulas de bosque húmedo, según los planos de diseño'}
HUELLAS = [1090241]
FOTOS = ['Metalocus, Tropicario por DARP, fotos 07, 08, 09, 18, 22 y 24']
ORIGEN = (-74.09999, 4.66767)
COLORES = {'vidrio-fachada': ((112, 128, 126), .18, .1), 'vidrio-oscuro': ((82, 96, 92), .15, .1), 'vidrio-faldon': ((146, 170, 184), .15, .1), 'vidrio-techo': ((184, 196, 202), .25, .1),
           'acero-gris': ((58, 64, 68), .5, .4), 'concreto': ((176, 166, 146), .9, 0), 'acero-corten': ((88, 62, 52), .85, .1),
           'piedra-pizarra': ((84, 78, 76), .95, 0), 'agua': ((70, 80, 52), .12, 0), 'piedra-losa': ((198, 186, 170), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tropicario-huella.json')))
ar, ai, br, bi = H['plano_a_metros']
def T(x, y): return (ar * x + ai * y + br, ai * x - ar * y + bi)          # píxel de la planta de DARP a metros
CAMARAS = [((*T(1010, 235), 2.6), (*T(690, 800), 7.2), 21), ((*T(1150, -350), 62), (*T(810, 780), 2), 34), ((*T(990, 560), 2.9), (*T(790, 850), 7.5), 20)]
SOL = 150
BAJA = dict(z0=0, zc=1.85, zv=4.4, zt=6.95, top=7.45, inc=1.1, dt=1.35, zoc=True)
CUP = {'biodiversario': BAJA, 'utiles': BAJA, 'especializadas': BAJA, 'seco': dict(z0=0, zc=1.95, zv=9.3, zt=11.75, top=12.35, inc=1.25, dt=2.0, zoc=True),
       'humedo-occidental': dict(z0=0, zc=.35, zv=12.35, zt=19.4, top=20.0, inc=0, dt=3.4, zoc=False)}
CUP['humedo-oriental'] = CUP['humedo-occidental']


def anillo(p, n):
    """Curva cerrada suave por los puntos del calco, repartida en n tramos iguales."""
    p = p if area(p) > 0 else p[::-1]; q = []; m = len(p)
    for i in range(m):
        a, b, c, d = (p[(i + k - 1) % m] for k in range(4))
        for j in range(8):
            t = j / 8; q.append(tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    for _ in range(12): q = [tuple((q[i - 1][k] + 2 * q[i][k] + q[(i + 1) % len(q)][k]) / 4 for k in (0, 1)) for i in range(len(q))]
    L = [0]
    for a, b in zip(q, q[1:] + q[:1]): L.append(L[-1] + math.dist(a, b))
    r = []; j = 0
    for i in range(n):
        s = L[-1] * i / n
        while L[j + 1] < s: j += 1
        f = (s - L[j]) / (L[j + 1] - L[j]); a, b = q[j], q[(j + 1) % len(q)]
        r.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return r


def hacer(cerca=True):
    M = Malla('tropicario'); N = 42 if cerca else 24; cen = {}

    def cupula(k, id):
        P = anillo([tuple(q) for q in H['cupulas'][id]], N); n = N
        nor = []
        for i in range(n):
            a, b = P[i - 1], P[(i + 1) % n]; L = math.dist(a, b); nor.append(((b[1] - a[1]) / L, (a[0] - b[0]) / L))
        c = (sum(p[0] for p in P) / n, sum(p[1] for p in P) / n); cen[id] = c
        q = lambda i, d, z: (P[i % n][0] - nor[i % n][0] * d, P[i % n][1] - nor[i % n][1] * d, z)
        # estaciones del perfil: (retiro, z)
        nv, nf = (max(1, round((k['zv'] - k['zc']) / 2.45)), 3 if k['zt'] - k['zv'] > 5 else 1) if cerca else (1, 1)
        est = [(0, k['zc'] + (k['zv'] - k['zc']) * j / nv) for j in range(nv + 1)] + [(k['dt'] * j / nf, k['zv'] + (k['zt'] - k['zv']) * j / nf) for j in range(1, nf + 1)]
        for i in range(n):
            j = (i + 1) % n
            if k['zoc']:
                M.cara('concreto', [q(i, k['inc'], -.5), q(j, k['inc'], -.5), q(j, 0, k['zc']), q(i, 0, k['zc'])])
            else: M.cara('concreto', [q(i, 0, -3), q(j, 0, -3), q(j, 0, k['zc']), q(i, 0, k['zc'])])
            for m, ((d0, z0), (d1, z1)) in enumerate(zip(est, est[1:])):
                mat = 'vidrio-faldon' if m >= nv else ('vidrio-oscuro' if (i * 7 + m * 5 + i * m) % 5 < 2 or m == 0 and nv > 2 else 'vidrio-fachada')
                M.cara(mat, [q(i, d0, z0), q(j, d0, z0), q(j, d1, z1), q(i, d1, z1)])
        # cubierta casi plana, con el óculo que recoge la lluvia
        R = [(1.0, k['zt'])] + [(f, k['zt'] + (k['top'] - k['zt']) * (1 - f) / .92) for f in ((.77, .54, .31, .08) if cerca else (.08,))]
        t = lambda i, m, dz=0: (c[0] + (q(i, k['dt'], 0)[0] - c[0]) * R[m][0], c[1] + (q(i, k['dt'], 0)[1] - c[1]) * R[m][0], R[m][1] + dz)
        for m in range(len(R) - 1):
            for i in range(n): M.cara('vidrio-techo', [t(i, m), t(i + 1, m), t(i + 1, m + 1), t(i, m + 1)])
        M.cara('acero-gris', [t(i, len(R) - 1, .02) for i in range(n)])
        # perfiles de acero por fuera del vidrio
        w, s = (.055, .11) if cerca else (.12, .12)
        for i in range(0, n, 1 if cerca else 2):
            tx, ty = -nor[i][1] * w, nor[i][0] * w; nx, ny = nor[i][0] * s, nor[i][1] * s
            corte = [est[0], est[nv], est[-1]]
            for (d0, z0), (d1, z1) in zip(corte, corte[1:]):
                a, b = q(i, d0, z0), q(i, d1, z1)
                A, B = (a[0] + nx, a[1] + ny, a[2]), (b[0] + nx, b[1] + ny, b[2])
                l = lambda p, f: (p[0] + tx * f, p[1] + ty * f, p[2])
                M.cara('acero-gris', [l(A, -1), l(A, 1), l(B, 1), l(B, -1)])
                if cerca: M.cara('acero-gris', [l(a, -1), l(A, -1), l(B, -1), l(b, -1)]); M.cara('acero-gris', [l(A, 1), l(a, 1), l(b, 1), l(B, 1)])
        for m, (d, z) in enumerate(est):
            g = .16 if m in (nv, len(est) - 1) else .07
            if not cerca: g = .16
            for i in range(n):
                a, b, e, f = q(i, d - .13, z - g), q(i + 1, d - .13, z - g), q(i + 1, d - .13, z + g), q(i, d - .13, z + g)
                M.cara('acero-gris', [a, b, e, f])
                if cerca: M.cara('acero-gris', [f, e, q(i + 1, d + .05, z + g + .01), q(i, d + .05, z + g + .01)])
        esq = sorted(range(n), key=lambda i: -math.dist(P[i], c)); pu = []
        for i in esq:
            if all(min(abs(i - o), n - abs(i - o)) > n / 5 for o in pu): pu.append(i)
        pu = pu[:3]
        def tira(i, m0, m1, w):
            a, b = t(i, m0, .05), t(i, m1, .05); L = math.dist(a[:2], b[:2]); x, y = -(b[1] - a[1]) / L * w, (b[0] - a[0]) / L * w
            M.cara('acero-gris', [(a[0] - x, a[1] - y, a[2]), (b[0] - x, b[1] - y, b[2]), (b[0] + x, b[1] + y, b[2]), (a[0] + x, a[1] + y, a[2])])
        for i in range(n):
            if i in pu: tira(i, 0, len(R) - 1, .11)
            elif cerca and i % 2 == 0: tira(i, 0, 4 if i % 6 == 0 else 2, .045)
        for m in (1, 2, 3) if cerca else ():
            for i in range(n):
                a, b = t(i, m, .06), t(i + 1, m, .06); h = lambda p, f: (c[0] + (p[0] - c[0]) * f, c[1] + (p[1] - c[1]) * f, p[2]); f = .05 / max(1, math.dist(a[:2], c))
                M.cara('acero-gris', [h(a, 1 + f), h(b, 1 + f), h(b, 1 - f), h(a, 1 - f)])
        for i in range(n) if cerca else ():                                    # brocal del óculo
            a, b = t(i, 4), t(i + 1, 4); M.cara('acero-gris', [a, b, (*b[:2], b[2] + .35), (*a[:2], a[2] + .35)]); M.cara('acero-gris', [b, a, (*a[:2], a[2] + .35), (*b[:2], b[2] + .35)])

    def cuello(a, b, ancho, z, vid):
        """Paso angosto entre dos cúpulas que se tocan, con techo claro."""
        (x0, y0), (x1, y1) = cen[a], cen[b]; L = math.dist(cen[a], cen[b]); u = ((x1 - x0) / L, (y1 - y0) / L); f = lambda s, t: (x0 + u[0] * s - u[1] * t, y0 + u[1] * s + u[0] * t)
        s0, s1 = L * .3, L * .7; m = L / 2
        p = [f(s0, -ancho * 1.5), f(m - 1, -ancho), f(m + 1, -ancho), f(s1, -ancho * 1.5), f(s1, ancho * 1.5), f(m + 1, ancho), f(m - 1, ancho), f(s0, ancho * 1.5)]
        M.prisma('concreto', p, -3, vid); M.prisma('vidrio-oscuro', p, vid, z, 'piedra-losa')
        M.prisma('acero-gris', [f(m + (q[0] - 0) , q[1]) for q in ((-1.1, -ancho - .15), (1.1, -ancho - .15), (1.1, ancho + .15), (-1.1, ancho + .15))], z - .3, z + .12, 'piedra-losa')

    for id, k in CUP.items(): cupula(k, id)
    cuello('humedo-occidental', 'humedo-oriental', 4.2, 8.4, .35); cuello('utiles', 'especializadas', 4.0, 4.3, 1.85)

    # Plataforma, humedal y pasarela (planta 0,00 de DARP)
    pol = lambda m, pts, z0, z1, t=None: M.prisma(m, [T(*p) for p in pts], z0, z1, t)
    pol('piedra-pizarra', [(505, 350), (340, 510), (345, 595), (278, 650), (290, 785), (200, 890), (218, 1010), (360, 1143), (615, 1080), (690, 1147), (775, 1145), (915, 1295), (1205, 1200), (1258, 1030), (1378, 960), (1438, 740), (1385, 710), (1385, 490), (1325, 375), (1060, 535), (895, 690), (718, 585), (718, 355)], -3, .12)
    pol('agua', [(690, 365), (712, 365), (712, 588), (895, 697), (1060, 545), (1150, 690), (1115, 740), (1118, 845), (915, 800), (720, 700), (548, 700), (548, 640), (640, 590), (660, 520), (690, 500)], .1, .2)
    pol('agua', [(350, 505), (355, 600), (290, 655), (300, 780), (395, 795), (415, 708), (540, 700), (540, 655), (400, 640), (370, 560)], .1, .2)
    pol('agua', [(290, 792), (210, 892), (228, 1005), (364, 1134), (615, 1070), (690, 1138), (770, 1137), (850, 1010), (600, 950), (350, 850)], .1, .2)
    pol('piedra-losa', [(418, 714), (718, 714), (912, 812), (890, 862), (720, 860), (560, 860), (400, 790)], .1, .26)
    pol('piedra-losa', [(722, 330), (1017, 330), (985, 470), (872, 610), (897, 676), (728, 577)], -3, .1)
    pol('piedra-losa', [(872, 610), (1000, 480), (1180, 375), (1330, 318), (1490, 270), (1500, 282), (1330, 366), (1070, 522), (905, 668)], -3, .16)
    if cerca:
        for i in range(10):                                                     # contrahuellas de la gradería
            y = 356 + i * 12.5; pol('concreto', [(724 + i * 2, y), (1012 - i * 4, y), (1012 - i * 4, y + 3), (724 + i * 2, y + 3)], .05, .2)
        g = lambda a, b: (735 + a * 20 + (b % 2) * 10 + 5 * math.sin(a * 5 + b * 3), 492 + b * 17 + 4.5 * math.sin(a * 7 + b * 11))   # lajas irregulares
        den = lambda p: p[0] < 868 + max(0, 612 - p[1]) * .72 and p[1] < 586 + (p[0] - 728) * .53 and p[0] > 727
        pol('piedra-pizarra', [(728, 487), (962, 487), (872, 606), (890, 672), (728, 577)], .05, .13)
        for b in range(11):
            for a in range(13):                                                  # dos triángulos por celda, unidos en rombos y encogidos
                f = [g(a, b), g(a + 1, b), g(a + 1 + b % 2, b + 1), g(a + b % 2, b + 1)]; c = (sum(p[0] for p in f) / 4, sum(p[1] for p in f) / 4)
                f = [(c[0] + (p[0] - c[0]) * .9, c[1] + (p[1] - c[1]) * .9) for p in f]
                if all(map(den, f)): M.cara('piedra-losa', [(*T(*p), .17) for p in f[::-1]])
    def muro(m, pts, w, z0, z1):
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b); x, y = (b[1] - a[1]) / L * w, -(b[0] - a[0]) / L * w; e = ((b[0] - a[0]) / L * w, (b[1] - a[1]) / L * w)
            pol(m, [(a[0] - x, a[1] - y), (b[0] - x + e[0], b[1] - y + e[1]), (b[0] + x + e[0], b[1] + y + e[1]), (a[0] + x, a[1] + y)], z0, z1)
    muro('piedra-pizarra', [(718, 355), (718, 585), (896, 690), (1060, 535), (1325, 375)], 3.5, -3, .75); muro('piedra-pizarra', [(400, 780), (420, 708), (718, 706), (914, 806), (1118, 850)], 3, -3, .6)
    ruta = [(677, 480), (677, 632), (953, 767), (1115, 640)]
    for a, b in zip(ruta, ruta[1:]):
        L = math.dist(a, b); x, y = (b[1] - a[1]) / L, -(b[0] - a[0]) / L; e = ((b[0] - a[0]) / L * 6, (b[1] - a[1]) / L * 6)
        g = lambda p, s: (p[0] + x * s, p[1] + y * s)
        b2 = (b[0] + e[0], b[1] + e[1])
        M.prisma('piedra-losa', [T(*g(a, -11)), T(*g(b2, -11)), T(*g(b2, 11)), T(*g(a, 11))], .55, .8 + .01 * ruta.index(a), base=True)
        A, B = g(a, -11.5), g(b, -11.5); M.prisma('acero-corten', [T(*A), T(*B), T(*g(b, -13.5)), T(*g(a, -13.5))], .5, 1.75, base=True)   # baranda llena de un lado
        n = max(2, round(L * .077 / 1.8)); q = [T(a[0] + (b[0] - a[0]) * i / n + x * 12, a[1] + (b[1] - a[1]) * i / n + y * 12) for i in range(n + 1)]
        barra(M, 'acero-corten', (*q[0], 1.75), (*q[-1], 1.75), .05, 3)
        if cerca:
            for z in (1.1, 1.42): barra(M, 'acero-corten', (*q[0], z), (*q[-1], z), .02, 3)
            for o in q: barra(M, 'acero-corten', (*o, .5), (*o, 1.75), .035, 3)
    pol('piedra-losa', [(560, 357), (662, 357), (662, 472), (690, 480), (690, 505), (650, 500)], -3, .82)
    # Esclusas de acero corten y materas de concreto
    for x, y, g, z, w in ((585, 443, 45, 3.6, 31), (1127, 628, 45, 3.4, 26), (543, 843, 0, 3.3, 26), (877, 983, 25, 4.3, 30), (1150, 930, 42, 4.0, 29)):
        r = math.radians(g); f = lambda u, v: (x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r))
        pol('acero-corten', [f(-w, -w), f(w, -w), f(w, w), f(-w, w)], -1, z)
        for s in (-1, 1): pol('vidrio-oscuro', [f(-w * .72, s * (w + .4)), f(w * .72, s * (w + .4)), f(w * .72, s * w * .9), f(-w * .72, s * w * .9)], .9, z - .4)
    for i, (x, y) in enumerate(((765, 632), (833, 668), (1020, 612), (960, 670), (1085, 718), (872, 765), (938, 845), (1055, 855))):
        r = i * 1.3; o = T(x, y); b = [(math.cos(r + t), math.sin(r + t)) for t in (0, 1.0, 2.0, 3.3, 4.7)]; Q = lambda s, z, k: [(o[0] + u * s + k * .35, o[1] + v * s * .8, z + u * .28 * (z > .5)) for u, v in b]
        lo, up, inn = Q(.75, 0, 0), Q(1.15, 1.15, 1), Q(.9, 1.13, 1)
        for j in range(5):
            l = (j + 1) % 5; M.cara('concreto', [lo[j], lo[l], up[l], up[j]]); M.cara('concreto', [up[j], up[l], inn[l], inn[j]])
        M.cara('agua', [(a, b_, c_ - .08) for a, b_, c_ in inn])
    return M
