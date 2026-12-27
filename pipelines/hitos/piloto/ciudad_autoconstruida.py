"""Museo de la Ciudad Autoconstruida: bandas de ladrillo claro y vidrio corrido, con el domo de colores en la terraza. Planta: OpenStreetMap."""
import json, math, os
from piezas import Malla, Muro

PROCEDENCIA = ('MEDIDO: contorno de 26 m por 13 m en el extremo ancho, de OpenStreetMap (© colaboradores de OpenStreetMap, ODbL); Catastro Bogotá aún muestra las casas que había antes. '
               'DEDUCIDO: bandas, vidrios corridos, voladizo del extremo oriental, jardineras, patio y domo en la foto aérea de cerosetenta.uniandes.edu.co; frente de la plaza alta en la foto de revistaaxxis.com.co. Altura de unos 12 m hasta el antepecho y 15 m con el domo, por proporción con la gente y los pisos en esas fotos: no hay cifra publicada. '
               'SUPUESTO: costado sur, casi oculto por la estación, y sus gradas; fondo del patio; borde de la plaza alta, que en la realidad sigue la ladera; orden de los colores del domo por el lado que la foto no muestra. El suelo z = 0 es la plaza baja del oriente; la entrada de la plaza alta queda unos 7 m más arriba.')
HUELLAS = []
FOTOS = []
ORIGEN = (-74.159, 4.55)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo-claro': ((204, 184, 152), .95, 0), 'vidrio-oscuro': ((52, 62, 68), .2, .2), 'acero': ((34, 36, 40), .6, .3), 'piso-gres': ((138, 126, 120), .95, 0), 'follaje': ((92, 112, 52), 1, 0),
           'lona-azul': ((44, 84, 156), .6, 0), 'lona-roja': ((206, 84, 62), .6, 0), 'lona-turquesa': ((24, 134, 134), .6, 0), 'lona-blanca': ((236, 238, 240), .6, 0), 'lona-amarilla': ((226, 176, 50), .6, 0)}
P = [tuple(p) for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ciudad-autoconstruida-huella.json')))['piezas'][0]['planta']]
P = [P[5], P[0], P[1], P[2], P[3], P[4]]                       # antihorario: 0 oriente, 1 norte (calle), 2 occidente, 3 y 4 plaza alta, 5 sur
ANILLOS = [P]
CAMARAS = [((41, 45, 22), (13, 32, 5), 34), ((26, 72, 26), (7, 33, 5), 38), ((-27, 27, 8.6), (0, 33, 9), 24)]
SOL = 60
DX, DY, DR, ZT = 12.8, 31.3, 3.9, 11.0                         # domo y piso de la terraza


def corre(p, d):
    """Mueve cada lado hacia adentro d[i] metros (negativo, hacia afuera)."""
    n = len(p); r = []
    for i in range(n):
        q = []
        for k in (i - 1, i):
            (x0, y0), (x1, y1) = p[k], p[(k + 1) % n]; L = math.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
            q.append((x0 - uy * d[k], y0 + ux * d[k], ux, uy))
        (a, b, c, e), (f, g, h, j) = q; den = c * j - e * h
        r.append((f, g) if abs(den) < .02 else (a + c * ((f - a) * j - (g - b) * h) / den, b + e * ((f - a) * j - (g - b) * h) / den))
    return r


def corta(p, a, b):
    """Parte de p a la izquierda de la recta a → b."""
    f = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]); r = []
    for q, s in zip(p, p[1:] + p[:1]):
        u, v = f(q), f(s)
        if u >= 0: r.append(q)
        if u * v < 0: t = u / (u - v); r.append((q[0] + (s[0] - q[0]) * t, q[1] + (s[1] - q[1]) * t))
    return r


def hacer(cerca=True):
    M = Malla('ciudad-autoconstruida')
    plano = lambda m, p, z: M.cara(m, [(*q, z) for q in p])
    lados = lambda p: list(zip(p, p[1:] + p[:1]))

    def aro(m, a, b, z0, z1, tapa=None, base=False):
        """Muro corrido entre el contorno a (afuera) y b (adentro)."""
        for (p, q), (r, s) in zip(lados(a), lados(b)):
            M.cara(m, [(*p, z0), (*q, z0), (*q, z1), (*p, z1)]); M.cara(m, [(*s, z0), (*r, z0), (*r, z1), (*s, z1)])
            M.cara(tapa or m, [(*p, z1), (*q, z1), (*s, z1), (*r, z1)])
            if base: M.cara(m, [(*r, z0), (*s, z0), (*q, z0), (*p, z0)])

    def vidrio(a, b, z0, z1, paso, m='acero'):
        """Vidrio corrido con parteluces y marco."""
        w = Muro(M, a, b); n = max(1, round(w.L / (paso if cerca else paso * 2)))
        w.plano('vidrio-oscuro', [(0, z0), (w.L, z0), (w.L, z1), (0, z1)], 0)
        for i in range(n + 1): s = min(max(w.L * i / n, .07), w.L - .07); w.rect(m, s - .06, s + .06, z0, z1, .05)
        for z in (z0 + .06, z1 - .06): w.rect(m, 0, w.L, z - .06, z + .06, .07)
        return w

    # Volumen bajo: corrido 0,9 m hacia la calle y metido 2,6 m por el sur
    B = corre(P, [-.25, -.9, 0, 0, 0, 2.6]); B2 = corre(B, [1.1, 1.1, .3, .3, .3, .3]); B3 = corre(B, [1.9, 1.9, .4, .4, .4, .4])
    M.prisma('ladrillo-claro', B, -3, 2.55, 'piso-gres')
    aro('ladrillo-claro', B, corre(B, [.16] * 6), 2.55, 3.15); aro('follaje', corre(B, [.19] * 6), B2, 2.6, 3.4)
    for a, b in lados(B3): vidrio(a, b, 2.55, 5.0, 2.2)
    w = Muro(M, *lados(B)[0]); w.rect('vidrio-oscuro', 1.4, w.L - 2.3, .75, 1.15, .04)
    w = Muro(M, *lados(B)[1]); w.rect('vidrio-oscuro', 1.4, w.L - 1.2, .25, 1.75, .04)
    for i in range(1, 12 if cerca else 5): s = 1.4 + (w.L - 2.6) * i / (12 if cerca else 5); w.rect('acero', s - .05, s + .05, .25, 1.75, .07)

    # Banda intermedia en voladizo, vidrio corrido y antepecho de la terraza
    plano('ladrillo-claro', P[::-1], 4.9)
    for a, b in lados(P): Muro(M, a, b).plano('ladrillo-claro', [(0, 4.9), (math.dist(a, b), 4.9), (math.dist(a, b), 7.3), (0, 7.3)], 0)
    V = corre(P, [.3, .3, 2.2, 2.2, 2.2, .5]); plano('piso-gres', P, 7.3)
    for i, (a, b) in enumerate(lados(V)): vidrio(a, b, 7.3, 9.9, 1.45 if i < 2 or i == 5 else 2.2)
    for i in (2, 3, 4):                                        # pórtico de la plaza alta: machones de ladrillo
        a, b = P[i], P[(i + 1) % 6]; w = Muro(M, a, b); n = max(1, round(w.L / 4.4))
        for k in range(n + (i == 4)): s = max(.5, min(w.L - .5, w.L * k / n)); M.prisma('ladrillo-claro', [w.l.p(s - .42, -.05), w.l.p(s - .42, -.75), w.l.p(s + .42, -.75), w.l.p(s + .42, -.05)], 7.3, 9.9)
    w = Muro(M, P[2], P[3]); M.prisma('ladrillo-claro', [w.l.p(.95, -.05), w.l.p(.95, -.3), w.l.p(4.0, -.3), w.l.p(4.0, -.05)], 7.3, 8.15)
    plano('ladrillo-claro', P[::-1], 9.9)
    J, K = corre(P, [.18] * 6), corre(P, [1.05, 1.05, .35, .35, .35, 1.05]); Q = corre(P, [1.2, 1.2, .5, .5, .5, 1.2])
    for a, b in lados(P): Muro(M, a, b).plano('ladrillo-claro', [(0, 9.9), (math.dist(a, b), 9.9), (math.dist(a, b), 12.0), (0, 12.0)], 0)
    for (p, q), (r, s) in zip(lados(P), lados(J)): M.cara('ladrillo-claro', [(*p, 12), (*q, 12), (*s, 12), (*r, 12)])
    for i, ((p, q), (r, s), (t, u)) in enumerate(zip(lados(J), lados(K), lados(Q))):
        v = i in (0, 1, 5); M.cara('follaje' if v else 'ladrillo-claro', [(*p, 12), (*q, 12), (*s, 12.22 if v else 12), (*r, 12.22 if v else 12)])
        M.cara('ladrillo-claro', [(*r, 12.22 if v else 12), (*s, 12.22 if v else 12), (*u, 12), (*t, 12)]); M.cara('ladrillo-claro', [(*u, ZT), (*t, ZT), (*t, 12), (*u, 12)])
    if cerca:                                                  # matas de la jardinera, de alto desigual
        for i in (0, 1, 5):
            w = Muro(M, *lados(P)[i]); n = int(w.L / .75)
            for k in range(1, n):
                s = w.L * k / n; h = .1 + .2 * ((k * 7 + i * 3) % 5) / 4; c = (*w.l.p(s, -.55), 12.2 + h); b = [(*w.l.p(s + x, y), 12.02) for x, y in ((-.42, -.1), (.42, -.14), (.36, -1.0), (-.36, -.96))]
                for p, q in zip(b, b[1:] + b[:1]): M.cara('follaje', [p, q, c])

    # Terraza con el patio de la escalera, huerta y domo
    n = Muro(M, P[2], P[3]); h = [n.l.p(s, -d) for s, d in ((3.0, 11.6), (3.0, 6.2), (7.4, 6.2), (7.4, 11.6))]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in lados(h)) < 0: h = h[::-1]
    resto = Q
    for a, b in lados(h): plano('piso-gres', corta(resto, b, a), ZT); resto = corta(resto, a, b)
    for a, b in lados(h): M.cara('ladrillo-claro', [(*b, 7.4), (*a, 7.4), (*a, ZT), (*b, ZT)])
    plano('piso-gres', h, 7.4); H2 = corre(h, [-.2] * 4); H3 = corre(h, [-.95] * 4)
    aro('ladrillo-claro', H3, h, ZT, ZT + .85, 'follaje')
    a, b = n.l.p(4.0, -10.9), n.l.p(4.0, -7.2); c, d = n.l.p(5.4, -10.9), n.l.p(5.4, -7.2)
    M.cara('lona-amarilla', [(*a, 7.5), (*c, 7.5), (*d, ZT), (*b, ZT)])
    for s, x in ((1.6, 1.5), (4.3, 1.5), (7.0, 1.5), (9.8, 1.5)): M.prisma('acero', [n.l.p(s, -x), n.l.p(s, -x - 1.2), n.l.p(s + 1.9, -x - 1.2), n.l.p(s + 1.9, -x)], ZT, ZT + .75, 'follaje')

    g = ['azul', 'roja', 'turquesa', 'blanca', 'roja', 'turquesa', 'amarilla', 'blanca', 'roja', 'turquesa', 'amarilla', 'blanca']; N = len(g); m = 7 if cerca else 4; sub = 2 if cerca else 1
    perfil = [(DR * math.cos(t) ** .8 if t else DR, ZT + 4.1 * math.sin(t)) for t in (1.31 * k / m for k in range(m + 1))]
    pt = lambda r, z, t: (DX + r * math.cos(t), DY + r * math.sin(t), z)
    for i in range(N * sub):
        t0, t1 = (2 * math.pi * x / N / sub - 1.05 for x in (i, i + 1)); c = 'lona-' + g[i // sub]
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]): M.cara(c, [pt(r0, z0, t0), pt(r0, z0, t1), pt(r1, z1, t1), pt(r1, z1, t0)])
        r, z = perfil[-1]; M.cara('lona-roja', [pt(r + .12, z - .05, t0), pt(r + .12, z - .05, t1), pt(r - .1, z + .28, t1), pt(r - .1, z + .28, t0)])
        M.cara('lona-roja', [pt(r - .1, z + .28, t0), pt(r - .1, z + .28, t1), pt(r - .45, z + .24, t1), pt(r - .45, z + .24, t0)])
    r, z = perfil[-1]; M.cara('acero', [pt(r - .3, z + .1, 2 * math.pi * k / N) for k in range(N)])
    q = 3.5; a, b, c = pt(DR + .5, ZT, q - .3), pt(DR + .5, ZT, q + .3), pt(DR - .1, ZT + 2.9, q); o = pt(1.8, ZT + 3.5, q)   # visera de la entrada del domo
    M.cara('lona-blanca', [a, o, c]); M.cara('lona-blanca', [b, c, o])

    # Gradas del costado sur, de la plaza baja a la alta, y borde de la plaza alta frente a la entrada
    w = Muro(M, P[5], P[0]); k = 40 if cerca else 10; R = lambda w, m, s0, s1, d0, d1, z, t=None: M.prisma(m, [w.l.p(s0, d0), w.l.p(s0, d1), w.l.p(s1, d1), w.l.p(s1, d0)], -3, z, t)
    for i in range(k): R(w, 'piso-gres', w.L * (1 - (i + 1) / k), w.L * (1 - i / k), .02, 1.9, 6.95 * (i + 1) / k)
    M.prisma('ladrillo-claro', [w.l.p(0, 1.9), w.l.p(0, 2.15), w.l.p(w.L, 2.15), w.l.p(w.L, 1.9)], -3, 1.0)
    A, D = corre(P, [0, 0, -.04, -.04, -.04, 0]), corre(P, [0, 0, -2.15, -2.15, -2.15, 0]); u, w = Muro(M, P[2], P[3]), Muro(M, P[3], P[5])
    M.prisma('ladrillo-claro', [u.l.p(3.2, .04), u.l.p(3.2, 2.15), D[3], w.l.p(w.L, 2.15), w.l.p(w.L, .04), A[3]], -3, 6.95, 'piso-gres')
    return M
