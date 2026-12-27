"""Casa del Marqués de San Jorge (Museo Arqueológico), carrera 6 con calle 8. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion
from palacio_san_francisco import pared
from casa_moneda import techo, canes, cobijas, liston, reticula, reja, balcon

PROCEDENCIA = ('MEDIDO: planta y patio, Catastro Bogotá (600524), con 31,7 m sobre la carrera 6. '
               'DEDUCIDO: reparto de la fachada (portada, tres balcones de hierro, balcón de madera de la esquina, faroles) por perspectiva y alturas (imposta 3,55 m, alero 7,1 m) por proporción, en "Casa MSJ fachada" y "Museo Arqueologico Bogota" (Commons); corredor del patio en "Casa MSJ patio" (Commons). '
               'SUPUESTO: fachada de la calle 8, vuelta del balcón de esquina, cumbreras, cuerpos del fondo; no se modelan placas ni matas.')
HUELLAS = [600524]
FOTOS = ['Casa MSJ fachada.JPG', 'Museo Arqueologico Bogota.jpg', 'Casa MSJ patio.JPG']
ORIGEN = (-74.07614, 4.59492)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 9.6, 'altura_tipo': 'deducida'}
COLORES = {'cal-crema': ((240, 226, 182), .95, 0), 'cal-almagre': ((122, 36, 34), .9, 0), 'cal-ocre': ((206, 156, 66), .9, 0), 'piedra': ((150, 142, 128), .95, 0), 'hierro': ((26, 26, 28), .6, .4),
           'madera-azul': ((28, 38, 132), .5, 0), 'madera-verde': ((156, 148, 82), .7, 0), 'vidrio': ((58, 62, 58), .3, 0), 'teja': ((150, 92, 68), .95, 0), 'cal': ((240, 238, 230), .95, 0)}
m = Marco(0, 0, -28); X = Malla('x')
E_, N_, S_, O_ = (Muro(X, m(*a), m(*b)) for a, b in (((7.2, -17.7), (6.4, 14.0)), ((6.4, 14.0), (-54, 15.2)), ((-27.1, -18.9), (7.2, -17.7)), ((-26.8, 8), (-27.1, -18.9))))
c3 = lambda s, d, z: (*E_.l.p(s, d), z)
PT, V, Z = 15.85, (2.9, 9.9, 22.1), 7.1
CAMARAS = [(c3(26.2, 7.2, 1.65), c3(17.4, 0, 3.9), 26), (c3(62, 34, 34), c3(12, -14, 2), 38), (c3(11.2, 6.2, 1.6), c3(18.6, 0, 3.5), 25)]
SOL = 78


def farol(M, F, s, z=5.45):
    b = F.g; barra(M, 'hierro', b(s, .02, z + .1), b(s, .5, z + .1), .025, 3); barra(M, 'hierro', b(s, .04, z - .75), b(s, .04, z + .15), .025, 3); barra(M, 'hierro', b(s, .5, z - .12), b(s, .5, z + .1), .02, 3); u, v = F.l.p(s, .5)
    revolucion(M, 'hierro', u, v, [(.03, z - .08), (.13, z - .2), (.15, z - .26)], 6); revolucion(M, 'vidrio', u, v, [(.12, z - .7), (.13, z - .26)], 6); revolucion(M, 'hierro', u, v, [(0, z - .92), (.05, z - .86), (.05, z - .8), (.14, z - .7), (.12, z - .69)], 6)
    for i in range(0, 6, 2): a = math.pi / 3 * i; barra(M, 'hierro', (u + .125 * math.cos(a), v + .125 * math.sin(a), z - .7), (u + .135 * math.cos(a), v + .135 * math.sin(a), z - .26), .014, 3)


def balconcito(M, F, c, cerca):
    """Puerta-ventana con marco ocre de orejas, balcón de hierro y tornapuntas en S."""
    b, k = F.bloque, 'cal-ocre'
    for x in (-1, 1): b(k, *sorted((c + x * .56, c + x * .9)), 3.55, 6.2, .1)
    b(k, c - 1.0, c + 1.0, 6.2, 6.55, .14); F.rect('madera-verde', c - .05, c + .05, 3.6, 6.2, -.3)
    if cerca:
        reticula(F, 'madera-verde', c, .56, 3.6, 6.2, 4, 6, -.35); F.rect('madera-verde', c - .5, c + .5, 3.65, 4.2, -.3)
    b('hierro', c - .98, c + .98, 3.6, 3.66, .48)
    n = 9 if cerca else 3
    for a, e in ((-.98, .98),): b('hierro', c + a, c + e, 4.58, 4.63, .48, .44)
    for i in range(n + 1): s = c - .96 + 1.92 * i / n; liston(F, 'hierro', s - .013, s + .013, 3.66, 4.58, .47, .445) if cerca else F.rect('hierro', s - .03, s + .03, 3.66, 4.58, .46)
    for x in (-1, 1): cerca and barra(M, 'hierro', F.g(c + x * .96, 0, 4.6), F.g(c + x * .96, .46, 4.6), .022, 3); cerca and [barra(M, 'hierro', F.g(c + x * .96, d, 3.66), F.g(c + x * .96, d, 4.6), .013, 3) for d in (.15, .3)]
    for x in (-.8, 0, .8) if cerca else ():
        q = [(.45, 3.6), (.3, 3.42), (.45, 3.12), (.32, 3.0)]; [barra(M, 'hierro', F.g(c + x, *p), F.g(c + x, *r), .02, 3) for p, r in zip(q, q[1:])]


def ventanita(M, F, c, cerca):
    F.plano('cal-ocre', [(c - .68, 2.72), (c + .68, 2.72), (c + .68, 2.86), (c + .56, 2.96), (c + .1, 3.42), (c - .1, 3.42), (c - .56, 2.96), (c - .68, 2.86)], .09); F.bloque('cal-ocre', c - .68, c + .68, 2.72, 2.8, .12)
    if cerca: reja(F, 'hierro', c, .52, 1.42, 2.7, 5, 5, .17, .016); reticula(F, 'madera-verde', c, .5, 1.45, 2.7, 2, 3, -.25)


def portada(M, F, cerca):
    b, k, c = F.bloque, 'cal-ocre', PT
    for x in (-1, 1):
        q = lambda a, e: sorted((c + x * a, c + x * e)); b('piedra', *q(.95, 1.92), 0, 1.2, .3); b(k, *q(.96, 1.9), 1.2, 2.5, .27)
        for i, d in enumerate((.32, .38, .43)) if cerca else ((1, .4),): b(k, *q(.95 - (d - .27) * .3, 1.9 + d - .27), 2.5 + i * .1, 2.6 + i * .1, d)
        if cerca:                                            # zapata de piedra que se abre abajo
            F.plano('piedra', [(p, z) for p, z in ([(c + x * .93, -.3), (c + x * 2.1, -.3), (c + x * 2.02, .3), (c + x * 1.93, .5), (c + x * .93, .5)][::x])], .36); b('piedra', *q(.93, 2.08), -.6, .22, .5); b('piedra', *q(.94, 1.99), .22, .42, .4); [b('hierro', *q(.945, 1.925), z, z + .015, .305) for z in (.78,)]
        b(k, *q(1.0, 1.5), 4.2, 6.35, .16)
        if cerca: b(k, *q(.96, 1.56), 4.2, 4.42, .24); b(k, *q(.98, 1.55), 5.95, 6.1, .23)
    b(k, c - 1.9, c + 1.9, 2.8, 3.32, .27); cerca and b(k, c - 1.94, c + 1.94, 3.08, 3.14, .31)
    for i, d in enumerate((.34, .42, .55, .7, .82)) if cerca else ((1, .5), (3.4, .82)): b(k, c - 1.9 - (d - .27), c + 1.9 + (d - .27), 3.32 + i * .17, 3.32 + (i + 1) * .17 + (0 if cerca else .1), d)
    b(k, c - 1.55, c + 1.55, 6.35, 6.6, .2); b(k, c - 1.62, c + 1.62, 6.6, 6.85, .3)
    if cerca:
        for x0, x1 in ((c - .93, c - .02), (c + .02, c + .93)):   # hojas azules de tableros
            for z0, z1 in ((.12, .75), (.85, 1.1), (1.2, 1.65), (1.75, 2.0), (2.08, 2.6)):
                for a, e in ((x0 + .08, (x0 + x1) / 2 - .04), ((x0 + x1) / 2 + .04, x1 - .08)): b('madera-azul', a, e, z0, z1, -.4, -.45); 
        F.rect('hierro', c - .012, c + .012, 0, 2.75, -.43)
        reja(F, 'hierro', c, .95, 4.45, 6.5, 8, 7, .42, .016); reticula(F, 'madera-verde', c, .9, 4.4, 6.35, 4, 6, -.3)
        for i in range(9): a = math.pi * i / 8; barra(M, 'hierro', F.g(c + .2 * math.cos(a), .42, 6.5), F.g(c + .62 * math.cos(a), .42, 6.52 + .36 * math.sin(a)), .016, 3)
        for z in (4.45, 5.45, 6.5): [barra(M, 'hierro', F.g(c + x * .95, 0, z), F.g(c + x * .95, .42, z), .018, 3) for x in (-1, 1)]
    else: F.rect('hierro', c - .8, c + .8, 4.45, 6.4, .1)


def esquina(M, F, N, cerca):
    """Balcón de madera que dobla la esquina, con tejadillo, y puerta de la tienda con columna de piedra."""
    s0, w = 26.7, 1.05; paso = .27 if cerca else 9
    for W, a, b_ in ((F, s0, F.L + w), (N, 0, 5.0)):
        balcon(W, 'madera-verde', a, b_, 3.6, w, .95, None, paso, 0, .028); W.bloque('madera-verde', a, b_, 3.28, 3.4, w - .12)
        for s in ([a + .08, (a + b_) / 2, b_ - .06] if W is F else [b_ / 2, b_ - .08]): u, v = W.l.p(s, w - .08); revolucion(M, 'madera-verde', u, v, [(.07, 3.6), (.07, 4.5), (.05, 4.6), (.065, 5.7), (.1, 5.85)], 6 if cerca else 3)
        W.bloque('madera-verde', a, b_, 5.85, 5.98, w, w - .14)
        p = [(a - .15, w + .35, 5.88), (b_ + (.35 if W is F else .15), w + .35, 5.88), (b_ + (-w if W is F else .15), 0, 6.45), (a - .15 if W is F else 0, 0, 6.45)] if W is F else [(-w - .35, w + .35, 5.88), (b_ + .15, w + .35, 5.88), (b_ + .15, 0, 6.45), (0, 0, 6.45)]
        M.cara('teja', [W.g(*q) for q in p]); M.cara('madera-verde', [W.g(s, d, z - .1) for s, d, z in p][::-1]); q = p[:2]; M.cara('teja', [W.g(q[0][0], q[0][1], 5.78), W.g(q[1][0], q[1][1], 5.78), W.g(*q[1]), W.g(*q[0])])
        for e, x in ((p[0], p[3]), (p[1], p[2])): z = [W.g(e[0], e[1], e[2] - .1), W.g(x[0], x[1], x[2] - .1), W.g(*x), W.g(*e)]; M.cara('teja', z if e is p[1] else z[::-1])
        if cerca:
            n = int((b_ - a) / .45)
            for i in range(n):
                s = a + (i + .5) * (b_ - a) / n
                for x, y, h0, h1 in ((-.09, 0, 0, .1), (0, .09, .1, 0)): M.cara('teja', [W.g(s + x, w + .4, 5.87 + h0), W.g(s + y, w + .4, 5.87 + h1), W.g(s + y, .1 if W is F and s < F.L else .5, (6.42 if W is F and s < F.L else 6.25) + h1), W.g(s + x, .1 if W is F and s < F.L else .5, (6.42 if W is F and s < F.L else 6.25) + h0)])
    for x in (29.3, 30.75): F.bloque('cal-almagre', x - .16, x + .16, 0, 2.45, .1)
    F.bloque('cal-almagre', 29.1, 30.95, 2.45, 2.75, .14); u, v = F.l.p(F.L - .1, .1); revolucion(M, 'piedra', u, v, [(.3, -.3), (.3, .25), (.22, .3), (.2, 2.2), (.28, 2.4), (.3, 2.6)], 10 if cerca else 4)


def hacer(cerca=True):
    M = Malla('marques'); S = 8 if cerca else 3; mu = lambda a, b: Muro(M, a, b, S); F, N, U, O = (Muro(M, W.l.p(0, 0), W.l.p(W.L, 0), S) for W in (E_, N_, S_, O_)); C = 'cal-crema'
    # Carrera 6: primer piso y segundo piso con huecos
    lim = [0, 13.9, 17.8, F.L]; bajo = [(c, .5, 1.45, 2.7, 0) for c in V] + [(30.02, .57, 0, 2.45, 0)]; alto = [(c, .56, 3.62, 6.2, 0) for c in V] + [(29.2, .55, 3.62, 5.6, 0)]
    for a, e in ((0, 13.93), (17.77, F.L)): pared(F, C, a, e, -3, 3.45, [v for v in bajo if a < v[0] < e], .4); F.bloque('cal-almagre', a, e if e < 20 else 29.1, -3, 1.03, .035)
    pared(F, C, 13.93, 17.77, -3, 3.45, [(PT, .94, 0, 2.8, 0)], .45, 'madera-azul'); pared(F, C, 0, F.L, 3.45, 7.0, alto + [(PT, .9, 4.4, 6.35, 0)], .4)
    for a, e in ((0, 13.95), (17.75, 26.7)): F.bloque('cal-ocre', a, e, 3.36, 3.55, .14); cerca and F.bloque('cal-ocre', a, e, 3.27, 3.36, .08)
    F.bloque(C, 0, F.L, 6.72, 6.86, .14); F.bloque('cal-ocre' if cerca else C, 0, F.L, 6.86, 7.0, .24)
    for c in V: balconcito(M, F, c, cerca); ventanita(M, F, c, cerca)
    portada(M, F, cerca); esquina(M, F, N, cerca)
    if cerca: [farol(M, F, s) for s in (5.6, 12.4, 19.3, 24.4)]; reticula(F, 'madera-verde', 29.2, .55, 3.62, 5.6, 4, 6, -.35)
    # Calle 8 y costados
    for W in (N, U, O):
        W.rect(C, 0, W.L, -3, 7.0 if W is not O else 6.7, 0); W.rect('cal-almagre', 0, W.L, -3, 1.03, .03); W is not O and W.bloque(C, 0, W.L, 6.8, 6.98, .2)
    N.bloque('cal-ocre', 5, N.L, 3.36, 3.55, .12)
    for i in range(9):
        c = 8.2 + i * 5.9
        for z0, z1 in ((1.45, 2.7), (3.62, 6.0)): N.rect('madera-verde', c - .56, c + .56, z0, z1, .03); cerca and [N.rect('vidrio', *sorted((c + x * .05, c + x * .46)), z0 + .1, z1 - .1, .05) for x in (-1, 1)]
    # Patio de corredores
    H = [(-12.0, 7.1), (-12.3, -7.8), (-4.1, -7.5), (-3.8, 6.9)]
    for i in range(4):
        W = mu(m(*H[i]), m(*H[(i + 1) % 4])); W.rect(C, 0, W.L, -.2, 3.4, 0); W.rect('cal', 0, W.L, 3.4, 6.75, 0); W.rect('cal-almagre', 0, W.L, 0, .9, .03)
        for s in ([W.L * (j + .5) / 4 for j in range(4)] if W.L > 10 else [W.L / 2]): W.rect('madera-verde', s - .6, s + .6, 3.65, 6.0, .03); cerca and [W.rect('vidrio', *sorted((s + x * .05, s + x * .5)), 4.3, 5.9, .05) for x in (-1, 1)]
        balcon(W, 'madera-verde', 1.2, W.L - 1.2, 3.6, 1.2, .95, None, 1.1, 0, .06) if cerca else W.bloque('madera-verde', 1.2, W.L - 1.2, 3.4, 4.5, 1.2)
        for j in range(6 if W.L > 10 else 3) if cerca else (): u, v = W.l.p(1.25 + (W.L - 2.5) * j / (5 if W.L > 10 else 2), 1.12); revolucion(M, 'madera-verde', u, v, [(.06, 3.6), (.05, 6.55)], 4)
    M.cara('piedra', [(*m(*p), .02) for p in H]); u, v = m(-8, -.3)
    revolucion(M, 'piedra', u, v, [(1.3, 0), (1.3, .75), (1.1, .75), (1.1, .4), (.2, .4), (.16, 1.0), (.6, 1.35), (.6, 1.45), (0, 1.4)] if cerca else [(1.3, 0), (1.3, .7), (0, .7)], 10 if cerca else 5)
    # Cubiertas: cada ala con su caballete; se enchufan unas en otras con 5 cm de desfase
    def simple(W, s0, s1, d, z, e):                          # de lejos: solo las cuatro aguas
        r = d / 2; h = z + r * .4; b = z - e * .4; P = W.g; A, B, C_, D, G, H_ = P(s0 - e, e, b), P(s1 + e, e, b), P(s1 + e, -d - e, b), P(s0 - e, -d - e, b), P(s0 + r, -r, h), P(s1 - r, -r, h)
        for q in ([A, B, H_, G], [C_, D, G, H_], [D, A, G], [B, C_, H_]): M.cara('teja', q)
    ala = lambda W, s0, s1, d, z, k0=1, k1=1, e=.65: simple(W, s0, s1, d, z, e) if W is not F and (not cerca or W.L < 28) else techo(M, lambda a, b: W.l.p(a, b), s0, s1, -d, 0, z, .4, e, k0, k1, 'teja', 'madera-verde' if cerca and W is F else 'teja', C)
    ala(F, 0, F.L, 10.9, Z); ala(N, 3, N.L, 7.4, Z - .05, 1, 1); ala(U, 0, U.L - 3, 11, Z - .1); ala(O, 1, O.L - .5, 14.4, Z - .16)
    if cerca: canes(F, 'madera-verde', Z, .62, .8, 0, None, .4, .13); cobijas(F, 'teja', Z, .65, 0, F.L, .4, .48, .7)
    for a, b_, w in (((-38.6, 2), (-38.8, -11.3), 5.6), ((-47, 9), (-47.1, -13.9), 6.6)):   # cuerpos del fondo
        W = mu(m(*b_), m(*a)); [mu(W.l.p(*p), W.l.p(*q)).rect(C, 0, math.dist(p, q), -3, 6.6, 0) for p, q in (((0, 0), (W.L, 0)), ((W.L, -w), (0, -w)), ((0, -w), (0, 0)), ((W.L, 0), (W.L, -w)))]; ala(W, 0, W.L, w, 6.7, 1, 1, .5)
    W = mu(m(-27, 7), m(-54, 7.8)); W = mu(m(-54, 7.8), m(-27, 7)); W.rect(C, 0, W.L, -3, 7, 0); mu(m(-54, 15.2), m(-54.4, 7.8)).rect(C, 0, 7.4, -3, 7, 0)
    return M
