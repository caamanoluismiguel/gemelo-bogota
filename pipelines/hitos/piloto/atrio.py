"""Atrio, torre Norte: dos prismas de vidrio encajados, nervios blancos en diagonal y exoesqueleto naranja. Planta: Catastro. Forma: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, limpia, revolucion

PROCEDENCIA = ('MEDIDO: planta de la torre con sus columnas de esquina, plataforma y marquesinas, Catastro Bogotá. '
               'CITADO: 201,6 m de altura y 43 pisos, CTBUH (skyscrapercenter.com/building/atrio-north-tower/18880); otras fuentes dan 44 o 46 pisos (ArchDaily, Catastro: 46). Obra 2015-2019, RSHP y El Equipo Mazzanti. '
               'DEDUCIDO: alto de cada prisma (125 a 151 m el suroccidental, 160 a 185 m el nororiental, más el núcleo), de los nervios (131 m) y del corte triangular de la base (36 m), por proporción en fotos de 2019 de Felipe Restrepo Acosta. '
               'SUPUESTO: nervio suroriental y esquina nororiental, iguales a los que se ven del otro lado; módulo de las diagonales de 28 m; alto de las marquesinas (9 m); interior del vestíbulo; piso a piso uniforme de 4,2 m.')
HUELLAS = [610500, 610501, 610499, 610510, 610519, 611312]
FOTOS = ['File:Atrio Bogotá agst 2019.jpg', 'File:2019 Bogotá - Torre Atrio - Avenida Caracas con calle 26.jpg', 'File:At 2 Bog agt 2019.jpg',
         'File:2019 Bogotá - Edificio Torre Atrio y estación de TransMilenio Calle 26.jpg', 'File:At Bog agt 2019.jpg']
ORIGEN = (-74.07178, 4.61631)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 201.6, 'altura_tipo': 'citada', 'altura_fuente': 'CTBUH, torre norte'}
COLORES = {'vidrio': ((74, 112, 146), .14, .45), 'franja': ((122, 158, 184), .22, .35), 'oscuro': ((38, 50, 62), .2, .4), 'nervio': ((206, 209, 208), .55, .2), 'ranura': ((92, 98, 102), .8, 0),
           'naranja': ((226, 74, 34), .55, 0), 'concreto': ((178, 178, 172), .85, 0), 'acero': ((230, 230, 226), .6, .1), 'piso': ((178, 166, 148), .95, 0), 'cristal': ((150, 176, 186), .25, .2)}
HU = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'atrio-huella.json')))['piezas']
F = Marco(0, 0, 17)
CAMARAS = [((*F(-172, -72), 1.7), (*F(-10, 2), 97), 27), ((*F(-150, -95), 235), (*F(-6, 4), 128), 32), ((*F(-82, -74), 5), (*F(-22, -10), 19), 26)]
SOL = 250
AP, PISO, MOD = 36.0, 4.2, 28.0                                # vértice del corte de la base, piso a piso y módulo de las diagonales
COL = [(-31.6, 9.1, 151), (-21.9, 9.7, 153), (-11.8, 20.2, 191), (-11.5, 30.2, 185), (18.4, 30.4, 160.5), (18.5, .8, 185), (8.9, .1, 191), (-1.3, -10.3, 153), (-1.6, -20.1, 151)]


def hacer(cerca=True):
    M = Malla('atrio')
    q = lambda *p: [F(*x) for x in p]
    muro = lambda a, b: Muro(M, F(*a), F(*b))
    lin = lambda w, a, b: (lambda s: a + (b - a) * s / w.L)

    def tubo(m, a, b, r, n=6): barra(M, m, (*F(*a[:2]), a[2]), (*F(*b[:2]), b[2]), r, n)

    def piel(w, b0, b1, t0, t1, m='vidrio', f='franja', n=19, fondo=False):
        """Fachada de vidrio entre un borde inferior y uno superior inclinados, con franja por piso y parteluces."""
        w.plano(m, [(0, b0), (w.L, b1), (w.L, t1), (0, t0)], 0)
        if fondo: w.plano('oscuro', [(0, b0), (0, AP), (w.L, AP), (w.L, b1)], -.5)
        bajo, alto = lin(w, b0, b1), lin(w, t0, t1)

        def rango(z):                                          # tramo de la fachada que existe a la altura z
            a, b = 0.0, w.L
            if z < max(b0, b1) and b0 != b1:
                s = (z - b0) / (b1 - b0) * w.L
                a, b = (a, min(b, s)) if b1 > b0 else (max(a, s), b)
            if z > min(t0, t1) and t0 != t1:
                s = (z - t0) / (t1 - t0) * w.L
                a, b = (max(a, s), b) if t1 > t0 else (a, min(b, s))
            return a, b
        k = 0
        while (z := .3 + k * PISO) < max(t0, t1):
            k += 1
            (a, b), (c, d) = rango(z), rango(z + 1.15)
            if z < min(b0, b1) or min(b - a, d - c) < .3: continue
            w.plano(f, [(a, z), (b, z), (d, z + 1.15), (c, z + 1.15)], .04)
            if cerca: w.bloque('ranura', max(a, c), min(b, d), z + 1.15, z + 1.27, .1)
        for i in range(n + 1 if cerca else 0):
            s = min(max(i * w.L / n, .05), w.L - .05); w.bloque('ranura', s - .045, s + .045, bajo(s), alto(s), .08)

    # Prismas: cuerpo sobre el corte, y núcleo retirado con losas por debajo
    def prisma(poli, z0, tops, m='oscuro'):
        for i, a in enumerate(poli):
            j = (i + 1) % len(poli); w = muro(a, poli[j]); w.plano(m, [(0, z0), (w.L, z0), (w.L, tops[j]), (0, tops[i])], 0)
        M.cara('oscuro', [(*F(*p), z0) for p in poli[::-1]])
    prisma([(-32.4, 8.4), (-32.4, -19.6), (-31.2, -20.8), (-30.2, -21.2), (-2.5, -21.2), (-2.5, 8.4)], AP, [149, 124, 123, 124, 149, 152])
    prisma([(19.4, 1.6), (19.4, 29.4), (18.2, 30.4), (17.2, 31), (-10.6, 31), (-10.6, 1.6)], AP, [184, 159, 158, 159, 184, 197])
    M.prisma('oscuro', q((-32.2, 8.4), (-28, 4), (-26.5, -15.5), (-7, -17), (-2.5, -21), (-2.5, 8.4)), -3, AP + .1)
    M.prisma('oscuro', q((19.2, 1.6), (15, 6), (13.5, 25.5), (-6, 27), (-10.6, 30.8), (-10.6, 1.6)), -3, AP + .1)
    for z in (9.5, 15, 20.5, 26, 31.5):
        t = z / AP; k = 1.4
        for sg in (0, 1):                                       # el segundo prisma es el primero girado media vuelta
            g = (lambda u, v: (u, v)) if not sg else (lambda u, v: (-13 - u, 9.8 - v))
            a, b, e, c, d = g(-32.6 + k, 8 - t * 27), g(-32.6 + k, -20 + k), g(-31.6 + k, -21 + k), g(-30 + t * 27, -21 + k), g(-24, -13)
            M.prisma('concreto', q(a, b, e, c, d), z - .45, z, base=True)
            for x, y in ((a, b), (e, c)) if cerca else ():
                w = muro(x, y); w.bloque('acero', 0, w.L, z + 1, z + 1.08, .03, -.03)
                for i in range(6): w.bloque('acero', i * w.L / 5 - .03, i * w.L / 5 + .03, z, z + 1, .03, -.03)

    # Cuatro fachadas grandes con el corte triangular; el vidrio baja como una falda
    W, S = muro((-33, 8.9), (-32.8, -19.7)), muro((-30.5, -21.9), (-2, -21.6))
    E, N = muro((20.1, 1.1), (19.8, 29.6)), muro((17.4, 31.8), (-11.1, 31.5))
    for w, a, b, c, d in ((W, 0, AP, 151, 125), (S, AP, 0, 125, 151), (E, 0, AP, 185, 160), (N, AP, 0, 160, 185)):
        piel(w, a, b, c, d, fondo=True)
        sube = b > a
        barra(M, 'naranja', w.g(0, .15, a), w.g(w.L, .15, b), .55, 6)                                  # viga inclinada del borde
        for t in (.34, .66):                                    # columnas redondas que reciben la viga
            s = w.L * (1 - t if sube else t); z = a + (b - a) * s / w.L; x, y = w.g(s, -1.1, 0)[:2]; n = 12 if cerca else 6
            revolucion(M, 'concreto', x, y, [(1.05, -3), (1.05, max(z - 5, .5))], n)
            revolucion(M, 'naranja', x, y, [(1.09, max(z - 5, .5)), (1.09, z - .8), (.5, z + .1)], n)
        if w is W: w.bloque('naranja', w.L - .5, w.L, AP - .5, d, .3, -.6)                             # canto naranja de la esquina
        if w is N: w.bloque('naranja', 0, .5, AP - .5, c, .3, -.6)
        M.cara('acero', [w.g(0, .1, c), w.g(w.L, .1, d), w.g(w.L, -.6, d), w.g(0, -.6, c)])
    for a, b, t in (((-32.6, -19.8), (-30.6, -21.7), 124.6), ((19.6, 29.7), (17.5, 31.6), 159.6)):       # esquina hundida, con paneles claros
        w = muro(a, b)
        for k in range(int((t - AP - 2) / PISO)): w.rect('nervio', .35, w.L - .35, AP + 2 + k * PISO, AP + 4.6 + k * PISO, -.2)

    # Bahías cortas arriostradas: losas a la vista y diagonales naranja entre columnas
    for a, b, h, e in (((-22, 8.6), (-31.6, 8.6), 150, (0, 1)), ((-2.3, -19.8), (-2.3, -10.4), 150, (8, 7)), ((-10.8, 30.1), (-10.8, 20.2), 184, (3, 2)), ((8.9, 1.4), (18.3, 1.4), 184, (6, 5))):
        w = muro(a, b); w.plano('oscuro', [(0, -3), (w.L, -3), (w.L, h - 1), (0, h - 1)], .02)
        for k in range(1, int(h / PISO)):
            if cerca: w.bloque('nervio', 0, w.L, k * PISO - .5, k * PISO + .1, .35)
            else: w.rect('nervio', 0, w.L, k * PISO - .5, k * PISO + .1, .1)
        p, r = COL[e[0]], COL[e[1]]; z = 0; i = 0
        while z < h - 2:
            y = min(z + MOD / 2, h); (c, d) = (p, r) if i % 2 == 0 else (r, p)
            tubo('naranja', (c[0], c[1], z), (d[0], d[1], y), .38, 6 if cerca else 4); z = y; i += 1
    for u, v, h in COL:                                         # columnas de esquina, con nudos naranja
        x, y = F(u, v); n = 12 if cerca else 5; revolucion(M, 'concreto', x, y, [(.62, -3), (.62, h), (0, h)], n)
        for k in range(int(h // MOD) + 1):
            z = min(max(k * MOD, 2), h - 1.4); revolucion(M, 'naranja', x, y, [(.62, z - 1.7), (.74, z - 1.6), (.74, z + 1.6), (.62, z + 1.7)] if cerca else [(.76, z - 1.6), (.76, z + 1.6)], n)

    # Nervios en diagonal: chapa blanca estriada, con banda de vidrio al centro
    for a, b, c, d, h in (((-12.4, 20.4), (-17.8, 25.7), (-27.5, 15.7), (-22, 10.3), 131), ((-.6, -10.6), (6.7, -17.6), (16.4, -7.7), (9, -.2), 131)):
        M.prisma('nervio', q(a, b, c, d, (-6.5, 4.9)), -3, h, 'oscuro')
        for p, r, fr in ((a, b, 0), (b, c, 1), (c, d, 0)):
            w = muro(p, r); tr = ((0, 4.6), (w.L - 4.6, w.L)) if fr else ((0, w.L),)
            if fr:
                w.rect('oscuro', 4.6, w.L - 4.6, 0, h - 1, .05)
                for k in range(1, int(h / PISO)): w.rect('franja', 4.6, w.L - 4.6, k * PISO - .45, k * PISO + .1, .09)
            for s0, s1 in tr:
                n = round((s1 - s0) / .72)
                for i in range(n if cerca else 0): w.bloque('nervio', s0 + (i + .25) * (s1 - s0) / n, s0 + (i + .65) * (s1 - s0) / n, 0, h, .22)
                for k in range(1, int(h / PISO)): w.rect('ranura', s0, s1, k * PISO, k * PISO + .22, .26 if cerca else .06)

    # Azoteas en terrazas que suben hacia el centro
    def terrazas(p, x, y, r, z0, z1, zc):
        """p = esquina baja; x, y = esquinas medias; r = esquina interior."""
        mez = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        n = 6
        for i in range(n):
            t, u = i / n, (i + 1) / n; z = z0 + (z1 - z0) * (i + .35) / n
            a, b, c, d = mez(p, x, t), mez(p, y, t), mez(p, y, u), mez(p, x, u)
            M.prisma('concreto', q(b, c, d, a) if i else q(p, c, d), z0 - 2, z)
            if cerca and i:
                w = muro(b, a); w.bloque('acero', 0, w.L, z + 1.1, z + 1.2, .04, -.04)
                for k in range(3 + 2 * i): w.bloque('acero', k * w.L / (2 + 2 * i) - .04, k * w.L / (2 + 2 * i) + .04, z, z + 1.1, .04, -.04)
        M.cara('concreto', [(*F(*x), z1), (*F(*y), z1), (*F(*r), zc)])
        w = muro(x, y); w.rect('concreto', 0, w.L, z0 - 2, z1, 0)       # contrahuella del último escalón
    terrazas((-32.2, -21), (-32.2, 8.2), (-2.7, -21), (-2.7, 8.2), 124.6, 150, 153)
    terrazas((19.2, 30.8), (19.2, 1.8), (-10.4, 30.8), (-10.4, 1.8), 159.6, 184.5, 197)

    # Coronación: pisos altos con columnas a la vista, cinta naranja inclinada y núcleo a 45 grados
    w, v = muro((-10.8, 31), (-10.8, 1.4)), muro((-10.8, 1.4), (19.4, 1.4))
    piel(w, 150, 150, 185, 197, 'oscuro', 'franja', 8); piel(v, 150, 150, 197, 185, 'oscuro', 'franja', 8)
    for a, b in (((-11.6, 30.2, 185), (-11.9, 1.6, 199.6)), ((18.5, .8, 185), (-10, .4, 199.6))):
        tubo('naranja', a, b, .5)
        for t in (.35, .68):
            u, s, z = (a[i] + (b[i] - a[i]) * t for i in range(3)); x, y = F(u, s); n = 10 if cerca else 5
            revolucion(M, 'concreto', x, y, [(.55, 150), (.55, z)], n); revolucion(M, 'naranja', x, y, [(.72, z - 1.5), (.72, z + .5), (0, z + .6)], n)
            tubo('naranja', (u, s, z), (a[0], a[1], 171), .3)
    K = Marco(*F(-12.6, -.6), 17 + 135)                         # u a lo largo de la cara, v hacia el suroccidente
    c = K.rect(-5.6, 5.6, -13, 0); M.prisma('nervio', c, 149, 199.6, 'oscuro')
    for i in range(4):
        w = Muro(M, c[i], c[(i + 1) % 4]); w.rect('oscuro', 1.3, w.L - 1.3, 150, 198.6, .06); w.bloque('nervio', w.L / 2 - .12, w.L / 2 + .12, 150, 194, .2)
        for k in range(11): w.rect('ranura', 0, w.L, 151 + k * PISO, 151.2 + k * PISO, .12)
        w.rect('ranura', 1.3, w.L - 1.3, 194.5, 199, .16)
    x, y = K(0, -6); revolucion(M, 'acero', x, y, [(1.6, 199.5), (1.6, 200.4), (0, 200.6)], 10); barra(M, 'naranja', (x, y, 199.6), (x, y, 201.6), .3, 6)

    # Plataforma y marquesinas de acero blanco sobre columnas en árbol
    M.prisma('piso', limpia(HU['610501']['planta'], .6), -3, .12)

    def corte(p, i, c):                                         # cruces de la recta coordenada i = c con el polígono
        r = [a[1 - i] + (b[1 - i] - a[1 - i]) * (c - a[i]) / (b[i] - a[i]) for a, b in zip(p, p[1:] + p[:1]) if (a[i] - c) * (b[i] - c) < 0]
        return (min(r), max(r)) if len(r) > 1 else None
    techos = [[F.inv(*p) for p in HU[k]['planta']] for k in ('610499', '610519', '611312')] + [[(48, -16), (29, 2.6), (29.2, -16.8)]]
    for p in techos:
        z = 9.0; ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])); p = p if ar > 0 else p[::-1]
        M.prisma('cristal', q(*p), z, z + .12, base=True)
        for a, b in zip(p, p[1:] + p[:1]):
            if math.dist(a, b) > .3: w = muro(a, b); w.bloque('acero', 0, w.L, z - .25, z + .4, .15, -.2)
        for i in (0, 1):
            lo, hi = min(t[i] for t in p), max(t[i] for t in p); n = max(1, int((hi - lo) / (2.6 if cerca else 7)))
            for k in range(1, n):
                c = lo + (hi - lo) * k / n; r = corte(p, i, c)
                if r is None or r[1] - r[0] < .8: continue
                a, b = ((c, r[0]), (c, r[1])) if i == 0 else ((r[0], c), (r[1], c)); w = muro(a, b)
                w.bloque('acero', 0, w.L, z - .35 + i * .1, z + .3 - i * .1, .08, -.08)
        lo, hi = min(t[0] for t in p), max(t[0] for t in p); n = max(2, round((hi - lo) / 10))
        for k in range(n):                                      # columnas con cuatro brazos
            c = lo + (hi - lo) * (k + .5) / n; r = corte(p, 0, c)
            if r is None: continue
            m = max(1, round((r[1] - r[0]) / 11))
            for j in range(m):
                y = r[0] + (r[1] - r[0]) * (j + .5) / m; revolucion(M, 'acero', *F(c, y), [(.42, 0), (.36, 6.2)], 10 if cerca else 5)
                for du, dv in ((1.6, 1.6), (-1.6, 1.6), (-1.6, -1.6), (1.6, -1.6)) if cerca else (): tubo('acero', (c, y, 5.8), (c + du, y + dv, z - .2), .16, 5)
    return M
