"""Biblioteca Pública El Tintal Manuel Zapata Olivella. Planta: Catastro. Cajas curvas, lucernarios, ventanas redondas y viaducto: fotos de Commons y texto de ArchDaily."""
import math
from piezas import Malla, Muro, Marco, revolucion

PROCEDENCIA = 'MEDIDO: planta de la nave y del cuerpo de cabeza redonda, Catastro Bogotá. DEDUCIDO: alturas, diez cajas curvas por costado, siete lucernarios (cuatro y tres), ventanas redondas y vidrieras, por escala de fotos de Commons de noviembre contra la planta. ArchDaily: viaducto de 75 m y siete lucernarios que miran al norte. SUPUESTO: ancho, pendiente, apoyos y jardineras del viaducto, cúpula ovalada del centro, testero suroriental y parte baja del costado suroccidental, tapada por árboles.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 17.3, 'altura_tipo': 'deducida'}
COLORES = {'concreto-claro': ((212, 208, 196), .9, 0), 'concreto-gris': ((160, 158, 150), .95, 0), 'concreto-cubierta': ((170, 168, 160), .95, 0),
           'vidrio': ((56, 68, 74), .15, .2), 'metal-perfil': ((206, 208, 204), .5, .3), 'cobre-verde': ((142, 172, 154), .7, .1), 'ladrillo-piso': ((166, 128, 108), .95, 0), 'cesped': ((88, 114, 62), .95, 0)}
ORIGEN = (-74.15481, 4.64307)
HUELLAS = [1474582, 1474583]
FOTOS = ['File:Biblioteca El Tintal.jpg', 'File:Facade of a historic building in Bogotá, Colombia..jpg', 'File:Facade of a historic building in Bogotá, Colombia. (16913).jpg']
A = Marco(0, 0, -55.5)                                # u: a lo largo de la nave, hacia el suroriente; v: hacia el nororiente
CAMARAS = [((*A(-56, 42), 1.8), (*A(-22, 12), 6.6), 20), ((*A(-105, -78), 40), (*A(2, 0), 5), 34), ((*A(9, 118), 10), (*A(6, 20), 6), 28)]
SOL = 20
R, H = 13.2, 14.0                                     # cubierta y borde de las cajas


def hacer(cerca=True):
    M = Malla('tintal')
    B = lambda mat, u0, u1, v0, v1, z0, z1, tapa=None, base=False: M.prisma(mat, A.rect(u0, u1, v0, v1), z0, z1, tapa, base)
    W = lambda u0, v0, u1, v1: Muro(M, A(u0, v0), A(u1, v1))
    C, G, K, V, P, Q = 'concreto-claro', 'concreto-gris', 'concreto-cubierta', 'vidrio', 'metal-perfil', 'cobre-verde'

    def cristal(w, s0, s1, z0, z1, nx, nz, d=.05):
        w.rect(V, s0, s1, z0, z1, d)
        if cerca:
            for i in range(nx + 1): s = s0 + (s1 - s0) * i / nx; w.rect(P, s - .05, s + .05, z0, z1, d + .04)
            for i in range(1, nz): z = z0 + (z1 - z0) * i / nz; w.rect(P, s0, s1, z - .05, z + .05, d + .04)

    # Nave y sus dos cabezas ciegas
    U0, p = -35.0, 8.2
    B(C, U0, U0 + 10 * p, -11.2, 11.0, -3, R, K); B(C, -44.9, U0, -13.4, 13.4, -3, 13.6, K); B(C, U0 + 10 * p, 54, -13.4, 12.6, -3, 13.6, K)
    if cerca:
        for a in ((-44.9, -13.4, U0, -13.4), (U0, 13.4, -44.9, 13.4), (47, -13.4, 54, -13.4), (54, 12.6, 47, 12.6), (-44.9, 13.4, -44.9, -13.4)):
            w = W(*a); [w.rect(G, 0, w.L, z, z + .06, .03) for z in (4.6, 9.2)]
    w = W(-44.9, 13.4, -44.9, -13.4)                      # testero noroccidental: dos vanos por piso
    for z0, z1 in ((.6, 5.0), (7.6, 12)): w.rect(G, 15.6, 21.4, z0, z1, .05); cristal(w, 16.2, 21.2, z0 + .1, z1 - .1, 4, 3, .08)
    w = W(54, -13.4, 54, 12.6); cristal(w, 9.5, 16.5, 7.6, 12, 5, 3)

    # Cajas de concreto de fondo curvo, a los dos costados
    k = 8 if cerca else 4
    perfil = [(.02, 7.9)] + [(.02 + 2.2 * math.sin(math.pi / 2 * i / k), 10.6 - 2.7 * math.cos(math.pi / 2 * i / k)) for i in range(1, k + 1)] + [(2.22, H)]
    def caja(w, s0, s1):
        g = w.g
        for (d0, z0), (d1, z1) in zip(perfil, perfil[1:]): M.cara(C, [g(s0, d0, z0), g(s1, d0, z0), g(s1, d1, z1), g(s0, d1, z1)])
        M.cara(C, [g(s1, .02, 7.9), g(s1, .02, H)] + [g(s1, d, z) for d, z in perfil[:0:-1]])
        M.cara(C, [g(s0, d, z) for d, z in perfil] + [g(s0, .02, H)])
        M.cara(K, [g(s0, 2.22, H), g(s1, 2.22, H), g(s1, -.8, H), g(s0, -.8, H)]); M.cara(C, [g(s1, -.8, R), g(s0, -.8, R), g(s0, -.8, H), g(s1, -.8, H)])
        for s, sg in ((s0, 1), (s1, -1)): M.cara(C, [g(s, .02, R), g(s, .02, H), g(s, -.8, H), g(s, -.8, R)][::sg])
    so, no = W(U0, -11.2, U0 + 10 * p, -11.2), W(U0 + 10 * p, 11.0, U0, 11.0)
    for i in range(10):
        s = i * p; caja(so, s + .75, s + p - .75)
        if i < 3 or i > 4: caja(no, s + .75, s + p - .75)
        for w in (so, no): w.bloque(C, s - .4 if i else 0, s + .4, -3, R + .2, .5)
        # costado suroccidental: vidriera, y después ventanas bajas alargadas
        if i == 0: cristal(so, .75, p - .75, 2.2, 5.6, 6, 2)
        else: cristal(so, s + .9, s + p - .9, 4.9, 5.8, 4, 1)
        so.rect(G, s + .4, s + p - .4, 5.95, 6.5, .04)
        # costado nororiental: vidrieras y círculos alternados, al norte del cuerpo redondo
        if i >= 5:
            no.rect(G, s + .4, s + p - .4, 6.0, 6.5, .06)
            if i % 2: cristal(no, s + .75, s + p - .75, .1, 6.0, 5, 3)
            else:
                m = s + p / 2; no.rect(G, s + .4, s + p - .4, -.5, 6.0, .03); n = 28 if cerca else 14; an = lambda r, j: no.g(m + r * math.cos(2 * math.pi * j / n), d, 2.9 + r * math.sin(2 * math.pi * j / n))
                d = .2; M.cara(V, [an(2.05, j) for j in range(n)])
                for j in range(n):
                    d = .26; a, b = an(2.05, j), an(2.05, j + 1); c, e = an(2.35, j + 1), an(2.35, j); M.cara(C, [a, e, c, b])
                    d = .02; f, h = an(2.35, j), an(2.35, j + 1); M.cara(C, [e, f, h, c])
                if cerca: no.rect(P, m - .05, m + .05, .9, 4.9, .24); no.rect(P, m - 2, m + 2, 2.85, 2.95, .24)
    no.bloque(C, 10 * p - .4, 10 * p, -3, R + .2, .5); so.bloque(C, 10 * p - .4, 10 * p, -3, R + .2, .5)

    # Siete lucernarios verdes: vidrio al noroccidente, espalda inclinada al suroriente
    for i in (0, 1, 2, 3, 7, 8, 9):
        u = U0 + i * p + .6; q = lambda a, b, z: (*A(a, b), z); z0, z1 = R - .05, 17.3; v, t = 8.6, 5.0
        a, b, c, d = q(u, -v, z0), q(u, v, z0), q(u + .7, t, z1), q(u + .7, -t, z1)
        e, f, g, h = q(u + 7.0, -v, z0), q(u + 7.0, v, z0), q(u + 3.2, t, z1), q(u + 3.2, -t, z1)
        M.cara(V, [b, a, d, c]); M.cara(Q, [e, f, g, h]); M.cara(Q, [d, h, g, c]); M.cara(Q, [a, e, h, d]); M.cara(Q, [f, b, c, g])
        if cerca:
            for j in range(9):
                r = -1 + j / 4; M.cara(Q, [q(u - .04, v * r + .1, z0), q(u - .04, v * r - .1, z0), q(u + .66, t * r - .1, z1), q(u + .66, t * r + .1, z1)])
                if j % 2: M.cara('concreto-cubierta', [q(u + 7.05, v * r - .05, z0), q(u + 7.05, v * r + .05, z0), q(u + 3.25, t * r + .05, z1), q(u + 3.25, t * r - .05, z1)])
            M.cara(P, [q(u + .3, v * .77 , 15.2), q(u + .3, -v * .77, 15.2), q(u + .33, -v * .765, 15.35), q(u + .33, v * .765, 15.35)])
    # Cúpula ovalada del centro
    n = 28 if cerca else 14
    ov = lambda f: [A(6 + 7 * f * math.cos(2 * math.pi * i / n), 4.8 * f * math.sin(2 * math.pi * i / n)) for i in range(n)]
    M.prisma(V, ov(1), R - .05, 14.9); M.prisma(C, ov(1.1), 14.85, 15.5, K, True)

    # Cuerpo de cabeza redonda, con la entrada alta sobre el viaducto
    n = 16 if cerca else 8; r = 5.25
    cu = [A(18.3, 14.95), A(18.3, 25.45)] + [A(-3.6 + r * math.cos(math.radians(90 + 180 * i / n)), 20.2 + r * math.sin(math.radians(90 + 180 * i / n))) for i in range(n + 1)]
    M.prisma(C, cu, -3, 12.4, K); B(C, .7, 12.4, 10.9, 15, -3, 11.6, K)
    w = W(18.3, 25.45, 0, 25.45); cristal(w, .6, 16.8, 6.2, 9.8, 9, 2); w.bloque(C, 0, 17.4, 9.8, 10.0, .3)
    if cerca:
        for a, b in zip(cu[1:], cu[2:]): w = Muro(M, a, b); w.rect(G, 0, w.L, 5.9, 5.96, .03)

    # Viaducto de 75 m que baja del segundo piso al parque
    k, L_, u0, u1 = 10, 75, 3.0, 15.4; z = lambda v: 6.2 - 6.1 * max(0, min(1, (v - 33.5) / (L_ - 8)))
    q = lambda a, b, h: (*A(a, b), h)
    for i in range(k):
        a, b = 25.5 + L_ * i / k, 25.5 + L_ * (i + 1) / k; za, zb = z(a), z(b); ha, hb = max(za - 1.1, -3), max(zb - 1.1, -3)
        M.cara('ladrillo-piso', [q(u0, a, za), q(u1, a, za), q(u1, b, zb), q(u0, b, zb)]); M.cara(G, [q(u0, b, hb), q(u1, b, hb), q(u1, a, ha), q(u0, a, ha)])
        M.cara(C, [q(u1, a, ha), q(u1, b, hb), q(u1, b, zb + .5), q(u1, a, za + .5)]); M.cara(C, [q(u0, b, hb), q(u0, a, ha), q(u0, a, za + .5), q(u0, b, zb + .5)])
        for x0, x1 in ((u0, u0 + .5), (u1 - .5, u1)):     # pretiles y barandas
            M.cara('ladrillo-piso', [q(x0, a, za + .5), q(x1, a, za + .5), q(x1, b, zb + .5), q(x0, b, zb + .5)])
            x, sg = (x1, 1) if x0 == u0 else (x0, -1); M.cara('ladrillo-piso', [q(x, a, za), q(x, b, zb), q(x, b, zb + .5), q(x, a, za + .5)][::sg])
            x = (x0 + x1) / 2
            for h in ((.8, 1.1, 1.4) if cerca else (1.35,)):
                e = [q(x, a, za + h), q(x, b, zb + h), q(x, b, zb + h + .09), q(x, a, za + h + .09)]; M.cara(P, e); M.cara(P, e[::-1])
            if cerca: B(P, x - .06, x + .06, a, a + .12, za + .4, za + 1.5)
        if za > 2.2 and i: B(G, u0 + 1.5, u0 + 2.3, a - .4, a + .4, -3, ha + .1); B(G, u1 - 2.3, u1 - 1.5, a - .4, a + .4, -3, ha + .1)
    for x0, x1 in ((u0, u0 + .5), (u1 - .5, u1)): M.cara(C, [q(x1, b, hb), q(x0, b, hb), q(x0, b, zb + .5), q(x1, b, zb + .5)])
    M.cara(C, [q(u1 - .5, b, hb), q(u0 + .5, b, hb), q(u0 + .5, b, zb), q(u1 - .5, b, zb)])
    for v in (42, 55, 68): zz = z(v); B(C, 7.6, 10.8, v, v + 5, zz - 1, zz + .85); B('cesped', 7.9, 10.5, v + .3, v + 4.7, zz, zz + .9)
    return M
