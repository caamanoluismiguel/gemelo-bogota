"""Centro Cultural Gabriel García Márquez. Plaza circular, anillo, biblioteca y alas curvas: Catastro.
Niveles, galerías y vanos: foto de la plaza y foto aérea de Commons."""
import json, math, os
from piezas import Malla, Muro, area, barra
from archivo_general import muro_vanos, cuerpo, tapa, anillo_piso, friso

PROCEDENCIA = ('MEDIDO: plaza circular de 12 m de radio, anillo de 16,3 m, patio de la biblioteca de 6,25 m y contorno de las alas, Catastro Bogotá. '
               'DEDUCIDO: niveles (galería 3,4 m, bandas a 6,2 y 7,1 m, remate a 9,6 y 10,4 m, torre de ladrillo a 12,3 m) por la puerta y las columnas en la foto de la plaza; '
               'paso alto, losa anular exterior, rampa y terrazas por foto aérea nocturna. '
               'SUPUESTO: altura de la losa anular y sus columnas, pendiente de la rampa, vidriera a la calle 11 y fachadas hacia la carrera 6 y los vecinos, sin foto: muro sobrio.')
HUELLAS = [606976, 606980, 606979, 606975, 606969, 606968, 606972, 606973, 606970, 606971, 606974, 606977]
FOTOS = ['Centro Cultural García Márquez - panoramio.jpg', 'Vista aérea Bogotá desde Plaza Bolívar - 3 - Centro Cultural Gabriel García Márquez.jpg',
         'Vista aérea Bogotá desde Plaza Bolívar - 2.jpg', 'Renault Master II Ambulance PONALSAR.jpg']
ORIGEN = (-74.07399, 4.59765)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 12.3, 'altura_tipo': 'deducida'}
COLORES = {'concreto': ((206, 197, 180), .9, 0), 'ladrillo': ((212, 178, 134), .92, 0), 'marco': ((128, 104, 84), .8, 0), 'vidrio': ((96, 104, 110), .15, .25),
           'piso': ((196, 142, 108), .95, 0), 'junta': ((122, 82, 66), .95, 0), 'rojo': ((170, 74, 52), .8, 0), 'verde': ((86, 104, 58), .95, 0),
           'cubierta': ((128, 122, 114), .95, 0), 'hueco': ((66, 56, 50), .9, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cc-garcia-marquez-huella.json')))
CX, CY, RP = H['plaza']
CAMARAS = [((-9.5, -9.2, 1.7), (-1.2, 13, 4.6), 25), ((6, -62, 58), (6, 0, 0), 32), ((9, -34, 26), (18, -4, 3), 26)]
SOL = 0
G = math.radians


def sector(M, m, r0, r1, z0, z1, t0, t1, n, x=CX, y=CY, techo=None, base=True, dentro=True):
    """Prisma en arco; ángulos en grados, antihorario."""
    p = lambda r, i: (x + r * math.cos(G(t0 + (t1 - t0) * i / n)), y + r * math.sin(G(t0 + (t1 - t0) * i / n)))
    for i in range(n):
        a, b, c, d = p(r0, i), p(r0, i + 1), p(r1, i + 1), p(r1, i)
        M.cara(m, [(*d, z0), (*c, z0), (*c, z1), (*d, z1)])
        if dentro: M.cara(m, [(*b, z0), (*a, z0), (*a, z1), (*b, z1)])
        M.cara(techo or m, [(*d, z1), (*c, z1), (*b, z1), (*a, z1)])
        if base: M.cara(m, [(*a, z0), (*b, z0), (*c, z0), (*d, z0)])
    if abs(t1 - t0) < 359.9:
        for i, s in ((0, 1), (n, -1)):
            q = [(*p(r0, i), z0), (*p(r1, i), z0), (*p(r1, i), z1), (*p(r0, i), z1)]; M.cara(m, q[::s])


def recorte(P, n, o):
    """Parte de la planta con p·n >= o."""
    f = lambda p: p[0] * n[0] + p[1] * n[1] - o; q = []
    for a, b in zip(P, P[1:] + P[:1]):
        x, y = f(a), f(b)
        if x >= 0: q.append(a)
        if x * y < 0: k = x / (x - y); q.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
    return q


def hacer(cerca=True):
    M = Malla('cc-garcia-marquez'); K = 1 if cerca else 2
    s = lambda m, r0, r1, z0, z1, t0=0, t1=360, paso=6, **k: sector(M, m, r0, r1, z0, z1, t0, t1, max(1, round((t1 - t0) / paso / K)), **k)

    def tubo(r, t, z0, z1, w=.3, n=10, m='concreto', x=CX, y=CY):
        cx, cy = x + r * math.cos(G(t)), y + r * math.sin(G(t)); n = n if cerca else 6
        M.prisma(m, [(cx + w * math.cos(2 * math.pi * i / n), cy + w * math.sin(2 * math.pi * i / n)) for i in range(n)], z0, z1)

    def vidriera(r, t0, t1, z0, z1, n, trav=(), x=CX, y=CY, m='vidrio'):
        """Vidrio curvo que mira al centro, con parales y travesaños en relieve."""
        k = max(2, n // K); p = lambda t, e=0: (x + (r - e) * math.cos(G(t)), y + (r - e) * math.sin(G(t)))
        for i in range(k):
            a, b = p(t0 + (t1 - t0) * i / k), p(t0 + (t1 - t0) * (i + 1) / k)
            M.cara(m, [(*b, z0), (*a, z0), (*a, z1), (*b, z1)])
        w = math.degrees(.05 / r)
        for i in range(k + 1):
            t = t0 + (t1 - t0) * i / k; M.prisma('marco', [p(t - w), p(t + w), p(t + w, .1), p(t - w, .1)], z0, z1)
        for z in trav if cerca else ():
            sector(M, 'marco', r - .08, r - .01, z, z + .07, t0, t1, k, x, y)

    # Plaza: piso de ladrillo con círculos entrelazados
    n = 60 // K; M.prisma('piso', [(CX + 16.2 * math.cos(2 * math.pi * i / n), CY + 16.2 * math.sin(2 * math.pi * i / n)) for i in range(n)], -3, .02)
    if cerca:
        for i in range(8):
            t = math.pi / 4 * i; anillo_piso(M, 'junta', CX + 7 * math.cos(t), CY + 7 * math.sin(t), .05 + .03 * (i % 2), 3.9, 4.05, 28)
        for r in (2.4, 11.2): anillo_piso(M, 'junta', CX, CY, .05, r, r + .15, 48)
        for t in (35, 95, 205, 275): sector(M, 'concreto', .55, .95, 0, .4, 0, 360, 14, CX + 11.6 * math.cos(G(t)), CY + 11.6 * math.sin(G(t)))
    # Paso alto sobre columnas
    s('concreto', 12.0, 12.35, 3.15, 4.3)
    s('concreto', 12.35, 16.0, 3.35, 3.8, techo='piso', dentro=False)
    for i in range(12): tubo(12.4, 15 + 30 * i, 0, 3.3, .3, 12)
    if cerca:
        s('marco', 12.13, 12.19, 4.78, 4.85)
        for i in range(48): tubo(12.16, 7.5 * i, 4.3, 4.78, .03, 4, 'marco')
    # Lado norte: tres pisos de vidriera curva entre bandas de concreto
    T0, T1, TC = 33, 156, 88
    s('concreto', 15.45, 15.9, 0, .95, T0, T1); vidriera(15.6, T0, T1, .95, 3.36, 26, (2.25,))
    s('concreto', 15.4, 15.7, 3.8, 4.1, T0, 118); vidriera(15.6, T0, 118, 4.1, 6.25, 20)
    s('hueco', 16.15, 16.25, 3.8, 6.25, 118, T1)                               # logia abierta del segundo piso
    for t in (118.5, 128, 137, 146, 155): tubo(15.5, t, 3.8, 6.25, .09, 6, 'marco')
    s('concreto', 15.2, 16.4, 6.2, 7.1, T0, T1)
    vidriera(15.6, T0, TC, 7.1, 9.45, 12, (8.75,)); vidriera(15.6, TC, T1, 7.1, 8.7, 15)
    s('concreto', 15.2, 17, 9.45, 10.4, T0, TC); s('concreto', 15.2, 17, 8.7, 9.6, TC, T1)
    s('concreto', 15.5, 17, 8.6, 10.3, TC - .5, TC + .4)
    if cerca: s('rojo', 15.5, 15.58, 7.1, 7.22, T0, T1); s('rojo', 15.45, 15.58, 4.1, 4.22, T0, 118)
    # Losa anular exterior sobre columnas altas, y vidriera baja hacia la calle
    s('concreto', 15.6, 17.4, 8.7, 9.6, T1, 368, techo='cubierta')
    for i in range(8): tubo(16.6, T1 + 11 + 27.5 * i, -1, 8.7, .38, 12)
    s('concreto', 15.7, 16.0, 3.0, 4.75, T1, 368)
    s('concreto', 15.5, 15.9, -1, .6, 232, 318)
    vidriera(15.6, 232, 318, .6, 3.36, 18, (2.25,))
    sector(M, 'vidrio', 15.75, 15.85, .6, 3.0, 232, 318, 18 // K)
    # Alas del norte y del occidente
    for k, z in (('occidente', 9.2), ('norte', 9.9)):
        q = []
        for x, y in H['piezas'][k]['planta']:                                    # el arco interior queda detrás de la vidriera
            d = math.dist((x, y), (CX, CY)); e = max(1, 16.6 / d); q.append((CX + (x - CX) * e, CY + (y - CY) * e))
        q = q if area(q) > 0 else q[::-1]
        for F in cuerpo(M, 'ladrillo', q, -3, z, piso='cubierta', antepecho=.6, grueso=.3).values():
            if F.L > 6 and cerca:
                for h in (3.5, 6.5): F.bloque('concreto', 0, F.L, h, h + .35, .05)
    sector(M, 'ladrillo', .01, 2.0, -3, 10.6, 0, 360, 20 // K, -25.5, 10.45, 'cubierta', False, False)   # escalera redonda
    # Torre de ladrillo al oriente de la plaza, con dos ventanas grandes
    a, b, c, d = (7.7, 4.4), (12.6, 6.5), (10.6, 12.4), (5.5, 10.3)
    L = math.dist(a, d); v = [(.7, 2.9, 4.6, 6.7), (.7, 2.9, 8.0, 10.6)]
    W = muro_vanos(M, 'ladrillo', d, a, -3, 11.4, [(L - x1, L - x0, z0, z1, .5, 'vidrio') for x0, x1, z0, z1 in v] + [(L - 4.6, L - 3.5, .02, 2.4, .4, 'hueco')], 'marco')
    for p, q in ((a, b), (b, c), (c, d)): Muro(M, p, q).bloque('ladrillo', 0, math.dist(p, q), -3, 11.4, 0, -.3)
    tapa(M, 'cubierta', [a, b, c, d], 11.3)
    e = lambda p, q, k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    M.prisma('ladrillo', [a, b, e(b, c, .62), e(a, d, .62)], 11.35, 12.4)
    if cerca:
        friso(W, 'hueco', 3.0, .3, W.L - .3); friso(W, 'hueco', 4.1, .3, W.L - .3); friso(W, 'hueco', .9, 0, L - 4.7)
        for x0, x1, z0, z1 in v:
            for q0, q1, h0, h1 in ((x0 - .16, x1 + .16, z1, z1 + .16), (x0 - .16, x1 + .16, z0 - .16, z0), (x0 - .16, x0, z0, z1), (x1, x1 + .16, z0, z1)):
                W.bloque('marco', L - q1, L - q0, h0, h1, .07)
    # Biblioteca: terraza a la calle, cuerpo alto alargado, rampa y terraza redonda sobre el patio hundido
    B = [tuple(p) for p in H['piezas']['biblioteca']['planta']]; B = B if area(B) > 0 else B[::-1]
    u, w = (.812, -.584), (.584, .812); m_ = (-w[0], -w[1])
    franja = lambda o0, o1: recorte(recorte(B, w, o0), m_, -o1)
    PX, PY, PR = H['patio_biblioteca']
    for F in cuerpo(M, 'concreto', recorte(B, m_, 6.45), -3, 1.7, piso='piso', antepecho=.45, grueso=.6).values():
        if cerca and F.L > 20: F.bloque('concreto', 0, F.L, 1.45, 1.7, .08)
    if cerca:
        for sx in (8.6, 16.2, 23.4, 30.6):                                      # medias lunas de la terraza
            x, y = u[0] * sx - w[0] * 14.2, u[1] * sx - w[1] * 14.2; sector(M, 'concreto', 1.7, 2.0, 1.25, 2.0, 144, 324, 12, x, y)
    f = franja(-6.4, -2.45); lados = {}
    for i, (p, q) in enumerate(zip(f, f[1:] + f[:1])):
        l = math.dist(p, q)
        if l > 15:
            k = round(l / 3); lados[i] = [(l * j / k + .15, l * (j + 1) / k - .15, 1.7, 4.3, .5, 'vidrio') for j in range(k)]
    cuerpo(M, 'concreto', f, -3, 5.5, lados, piso='cubierta', antepecho=.35, grueso=.3, jamba='marco')
    prin = recorte(B, w, -.8); n = 40 // K
    aro = [(PX + PR * math.cos(2 * math.pi * i / n), PY + PR * math.sin(2 * math.pi * i / n)) for i in range(n)][::-1]
    cj = 2 * PR * math.sin(math.pi / n)
    cuerpo(M, 'concreto', prin, -3, 4.2, {len(prin) + i: [(.08, cj - .08, .5, 3.3, .25, 'vidrio')] for i in range(n)}, [aro], antepecho=0, piso='piso', jamba='marco')
    anillo_piso(M, 'verde', PX, PY, .06, 0, PR + .1, n)
    for r0, r1 in ((PR + .02, PR + .3), (8.5, 8.8)): sector(M, 'concreto', r0, r1, 4.15, 4.95, 0, 360, n, PX, PY)
    sector(M, 'verde', PR + .3, 8.5, 4.2, 5.15, 0, 360, n, PX, PY)                # jardinera redonda
    if cerca:
        for i in range(16): barra(M, 'junta', *[(PX + r * math.cos(math.pi * i / 8), PY + r * math.sin(math.pi * i / 8), 4.21) for r in (8.8, 11.6)], .05)
    for p, q in zip(prin, prin[1:] + prin[:1]):                                   # antepecho de la terraza
        if math.dist(p, q) > .4: Muro(M, p, q).bloque('concreto', 0, math.dist(p, q), 4.1, 5.1, -.02, -.3)
    r = franja(-2.4, -.85); lo, hi = [k(p[0] * u[0] + p[1] * u[1] for p in r) for k in (min, max)]
    zr = lambda p: 4.2 - 2.75 * (p[0] * u[0] + p[1] * u[1] - lo) / (hi - lo)       # rampa
    M.cara('piso', [(*p, zr(p)) for p in r])
    for p, q in zip(r, r[1:] + r[:1]): M.cara('concreto', [(*p, -3), (*q, -3), (*q, zr(q)), (*p, zr(p))])
    # Ala oriental de muros curvos
    O = [tuple(p) for p in H['piezas']['oriente']['planta']]; O = O if area(O) > 0 else O[::-1]
    for F in cuerpo(M, 'ladrillo', O, -3, 7.8, piso='cubierta', antepecho=.7, grueso=.35).values():
        F.bloque('concreto', 0, F.L, 7.45, 7.8, .08)
        if cerca: F.bloque('concreto', 0, F.L, 4.2, 4.45, .05); friso(F, 'hueco', 6.9, filas=1)
    return M
