"""Santuario del Divino Niño, barrio 20 de Julio. Planta: Catastro. Fachadas, cortes y foto: ficha de valoración del IDPC (solo referencia de forma)."""
import math
from piezas import Malla, Muro, Marco, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta del templo, el ábside, el patio y la casa salesiana, y ancho de 25,3 m, Catastro Bogotá (UAECD, CC BY 4.0), construcciones 2146866, 2146867, 2146865 y 2146864. '
               'DEDUCIDO: alturas (torre de 28 m con el asta, linterna de 22,5 m, nave de 14,9 m), ocho tramos de vanos, nártex, torre y linterna, por proporción sobre las fachadas y cortes dibujados en la ficha de valoración individual del IDPC, '
               'https://mail.culturarecreacionydeporte.gov.co/sites/default/files/2026-02/20243300349113_anexo_ficha_de_valoracion_individual-iglesia_20_de_julio.pdf , cotejadas con su foto de la fachada; las escalas de los dibujos difieren entre sí hasta en un 15 %. Cubiertas en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: grueso de la torre, reparto de vanos en los costados de la casa salesiana y el colegio que no salen en la foto, forma simplificada del ábside y de la capilla posterior, y fachada hacia el patio sin vanos.')
HUELLAS = [2146866, 2146867, 2146865, 2146864]
FOTOS = []                                              # la foto que sirvió es la de la ficha del IDPC
ORIGEN = (-74.09552, 4.56824)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 28, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((184, 126, 94), .9, 0), 'ladrillo-claro': ((212, 158, 122), .9, 0), 'ladrillo-rosado': ((172, 112, 96), .9, 0), 'teja': ((190, 100, 64), .95, 0), 'concreto': ((156, 150, 138), .95, 0),
           'cal': ((238, 236, 230), .9, 0), 'cal-amarilla': ((236, 194, 88), .9, 0), 'metal-rojo': ((198, 70, 66), .6, .1), 'vidrio-oscuro': ((46, 52, 60), .3, 0), 'madera': ((86, 44, 36), .85, 0)}
m = Marco(34.63, 8.98, 45.8)                            # u hacia la plazoleta (nororiente), v hacia la casa salesiana (noroccidente)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(43, 19, 1.8), c3(0, 17.5, 11), 30), (c3(45, -62, 58), c3(-24, 20, 2), 32), (c3(24, 7, 3), c3(4, 12.6, 11.5), 30)]
SOL = 60


def hacer(cerca=True):
    M = Malla('veinte-julio'); seg = 8 if cerca else 4; W0, AX, AT = 25.3, 12.75, -55.8

    def sube(mat, *p):
        """Cara de cubierta en (u, v, z), siempre mirando hacia arriba."""
        a = sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
        M.cara(mat, [c3(*q) for q in (p if a > 0 else p[::-1])])
    caja = lambda mat, u0, u1, v0, v1, z0, z1, tapa=None, base=False: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, tapa, base)
    muro = lambda a, b: Muro(M, m(*a), m(*b), seg)

    def cuatro(u0, u1, v0, v1, z, h, mat='teja', q=None):
        """Techo a cuatro aguas; q es el retiro de la cumbrera, que corre por el lado largo."""
        if u1 - u0 >= v1 - v0: q = q or (v1 - v0) / 2; a, b = (u0 + q, (v0 + v1) / 2, z + h), (u1 - q, (v0 + v1) / 2, z + h)
        else: q = q or (u1 - u0) / 2; a, b = ((u0 + u1) / 2, v0 + q, z + h), ((u0 + u1) / 2, v1 - q, z + h)
        A, B, C, D = (u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)
        for f in (((A, B, b, a), (B, C, b), (C, D, a, b), (D, A, a)) if u1 - u0 >= v1 - v0 else ((B, C, b, a), (C, D, b), (D, A, a, b), (A, B, a))): sube(mat, *f)

    def arco(W, c, z0, zi, r, mat='vidrio-oscuro', marco='concreto', w=.16, d=.05):
        W.vano(mat, c, z0, zi, r, d)
        if cerca and marco: W.anillo(marco, c, zi, r, w, d + .06)

    # Nave central, naves laterales y crucero con linterna
    N0, N1 = AX - 5.5, AX + 5.5
    caja('ladrillo', AT, -.45, 0, W0, -3, 8.0); caja('ladrillo', AT + 7.4, -.6, N0, N1, 8, 13.0)
    caja('concreto', -48.4, .25, N0 - .5, N1 + .5, 12.75, 13.15, base=True)
    a, b = (-48.4, AX, 14.9), (-6.2, AX, 14.9); A, B, C, D = [(u, v, 13.17) for u, v in ((-48.4, N0 - .4), (.15, N0 - .4), (.15, N1 + .4), (-48.4, N1 + .4))]
    sube('teja', A, B, b, a); sube('teja', B, C, b); sube('teja', C, D, a, b)
    for v0, v1, s in ((0, N0, -1), (N1, W0, 1)):
        o, i = (v0, v1) if s < 0 else (v1, v0); sube('teja', (-48.4, o, 8.35), (-.5, o, 8.35), (-.5, i, 10.7), (-48.4, i, 10.7))
        x = sorted((o + s * .35, o - s * .5)); caja('concreto', AT, -.5, *x, 7.95, 8.4, base=True)
    # Hastial escalonado de la fachada, con su cornisa quebrada
    F = muro((0, 0), (0, W0)); L = F.L; per = [(0, 8.3), (1.7, 8.3), (6.6, 10.7), (N0 + .1, 10.7)]
    per = per + [(L - s, z) for s, z in per[::-1]]
    for d, sg in ((0, 1), (-.5, -1)): q = [(0, -3), (L, -3)] + per[::-1]; F.plano('ladrillo', q[::sg], d)
    for s, sg in ((0, 1), (L, -1)): M.cara('ladrillo', [F.g(s, d, z) for d, z in ((-.5, -3), (0, -3), (0, 8.3), (-.5, 8.3))][::sg])
    for (s, z), (t, y) in zip(per, per[1:]):
        if t > N1 - .2 and s < N0 + .2: continue
        x = [(s, z - .3), (t, y - .3), (t, y + .25), (s, z + .25)]; F.plano('concreto', x, .35); F.plano('concreto', x[::-1], -.6)
        M.cara('concreto', [F.g(s, .35, z + .25), F.g(t, .35, y + .25), F.g(t, -.6, y + .25), F.g(s, -.6, z + .25)]); M.cara('concreto', [F.g(s, 0, z - .3), F.g(t, 0, y - .3), F.g(t, .35, y - .3), F.g(s, .35, z - .3)])
    for s in (0, L): x = [F.g(s, d, z) for d, z in ((-.6, 8), (.35, 8), (.35, 8.55), (-.6, 8.55))]; M.cara('concreto', x if s == 0 else x[::-1])
    for c in (3.15, L - 3.15):
        F.rect('madera', c - 1.3, c + 1.3, 0, 4.1, .05); F.vano('ladrillo-claro', c, 4.16, 4.3, 1.3, .04) if cerca else None
        if cerca: F.anillo('ladrillo-claro', c, 4.3, 1.3, .3, .08); F.anillo('concreto', c, 4.95, .34, .1, .12, 0, 2 * math.pi); F.plano('vidrio-oscuro', [(c + .34 * math.cos(math.pi * i / 4), 4.95 + .34 * math.sin(math.pi * i / 4)) for i in range(8)], .09)
    H = muro((-.6, N0), (-.6, N1))
    for c in (1.7, 9.3): H.rect('vidrio-oscuro', c - .55, c + .55, 11.3, 12.4, .05)
    # Costados: ocho tramos, con puerta en 2, 5 y 8 contados desde la plazoleta
    T = 6.05
    for a, b, sg in (((AT, 0), (-.5, 0), 1), ((-.5, W0), (-8, W0), -1)):
        W = muro(a, b)
        if sg < 0:
            arco(W, 3.6, 2.3, 5.6, .7); continue
        W.bloque('ladrillo', .1, 7.4, -3, 13.0, .3, 0); arco(W, 3.7, 0, 3.6, 1.1, 'madera', d=.36)
        for k in range(8):
            c = W.L - T * (k + .5) + .1; W.bloque('ladrillo', c - T / 2 - .3, c - T / 2 + .3, -3, 7.95, .22) if k < 7 else None
            if k in (1, 4, 7):
                arco(W, c, 0, 4.15, 2.1, 'ladrillo-claro', 'ladrillo-claro', .35); W.rect('madera', c - 1.95, c + 1.95, 0, 4.0, .1)
                if cerca: W.anillo('concreto', c, 5.05, .45, .14, .14, 0, 2 * math.pi); W.plano('vidrio-oscuro', [(c + .45 * math.cos(math.pi * i / 4), 5.05 + .45 * math.sin(math.pi * i / 4)) for i in range(8)], .11)
            else:
                for i in (-1, 0, 1): arco(W, c + i * 1.65, 2.3, 5.8, .68)
            if cerca: W.bloque('concreto', c - 2.4, c + 2.4, 2.05, 2.25, .12) if k not in (1, 4, 7) else None
    for a, b in (((-48.4, N0), (-.6, N0)), ((-.6, N1), (-48.4, N1))):
        W = muro(a, b)
        for k in range(8):
            c = W.L * (k + .5) / 8
            for i in ((-1, 0, 1) if cerca else (0,)): W.rect('vidrio-oscuro', c + i * 1.5 - (.5 if cerca else 1.9), c + i * 1.5 + (.5 if cerca else 1.9), 11.25, 12.35, .04)
    # Crucero a todo el ancho y linterna encima
    X0, X1 = AT, -48.4; caja('ladrillo', X0, X1, .02, W0 - .02, 7.9, 13.0)
    caja('concreto', X0 - .35, X1 + .35, -.35, W0 + .35, 12.95, 13.4, base=True); cuatro(X0 - .3, X1 + .3, -.3, W0 + .3, 13.42, 1.3)
    P0, P1 = AX - 5.4, AX + 5.4; caja('ladrillo', X0 + .1, X1 - .1, P0, P1, 13.4, 17.7); cu = (X0 + X1) / 2
    caja('concreto', X0 - .3, X1 + .3, P0 - .4, P1 + .4, 17.7, 18.1, base=True)
    for v, sg in ((P0 - .3, 1), (P1 + .3, -1)):
        g = [(X0 - .2, v, 18.1), (X1 + .2, v, 18.1), (cu, v, 20.2)]; M.cara('ladrillo', [c3(*q) for q in g[::sg]])
    for u, sg in ((X1 + .2, 1), (X0 - .2, -1)):
        g = [(u, AX - 2.2, 18.1), (u, AX + 2.2, 18.1), (u, AX, 20.1)]; M.cara('ladrillo', [c3(*q) for q in g[::sg]])
        sube('cal', g[0], g[2], (cu, AX, 20.15)); sube('cal', g[1], g[2], (cu, AX, 20.15))
        sube('cal', (u, P0 - .3, 18.12), (u, P1 + .3, 18.12), (cu, P1 + .3, 20.2), (cu, P0 - .3, 20.2))
    K = [(cu - 2.6, AX - 2.6), (cu + 2.6, AX - 2.6), (cu + 2.6, AX + 2.6), (cu - 2.6, AX + 2.6)]
    for p, q in zip(K, K[1:] + K[:1]): sube('cal', (*p, 18.3), (*q, 18.3), (cu, AX, 22.4)); barra(M, 'metal-rojo', c3(*p, 18.3), c3(cu, AX, 22.5), .13)
    for a, b in (((X1 - .1, P0), (X1 - .1, P1)), ((X0 + .1, P1), (X0 + .1, P0))):
        W = muro(a, b)
        for s in (-2.7, -.95, .95, 2.7): arco(W, W.L / 2 + s, 14.7, 16.3, .42)
        W.anillo('cal', W.L / 2, 19, .35, .16, .36, 0, 2 * math.pi) if cerca else None
    for a, b in (((X0 + .1, P0), (X1 - .1, P0)), ((X1 - .1, P1), (X0 + .1, P1))):
        W = muro(a, b)
        for s in (-1.75, 0, 1.75): arco(W, W.L / 2 + s, 14.5, 16.4, .62)

    # Ábside: deambulatorio bajo y cuerpo alto, redondeados
    def absid(r, u0, z0, z1, h, k, mat):
        """Medio óvalo hacia el fondo, con techo que sube de z1 a h sobre el perfil reducido a k."""
        n = 14 if cerca else 7; p = [(u0 - r[0] * math.sin(math.pi * i / n), AX + r[1] * math.cos(math.pi * i / n)) for i in range(n + 1)]
        M.prisma('ladrillo', [m(*q) for q in p], z0, z1); g = lambda q, e: (u0 + (q[0] - u0) * e, AX + (q[1] - AX) * e)
        for a, b in zip(p, p[1:]):
            A, B = g(a, 1.03), g(b, 1.03); sube(mat, (*A, z1 + .3), (*B, z1 + .3), (*g(b, k), h), (*g(a, k), h))
            M.cara('concreto', [c3(*q) for q in ((*B, z1 - .1), (*A, z1 - .1), (*A, z1 + .3), (*B, z1 + .3))][::-1])
        return p
    p = absid((12.6, 12.6), AT, -3, 7.9, 10.2, .68, 'teja'); q = absid((8.8, 8.2), AT, 7.9, 11.6, 13.2, .12, 'teja')
    if cerca:
        for i in range(1, 13):
            W = muro(p[i], p[i + 1]); W = W if W.l.n[0] * (m(-70, AX)[0] - m(AT, AX)[0]) + W.l.n[1] * (m(-70, AX)[1] - m(AT, AX)[1]) > 0 else muro(p[i + 1], p[i])
            if i not in (6, 7): arco(W, W.L / 2, 4.6, 6.3, .45)
    caja('concreto', -71, -64.6, AX - 3.2, AX + 3.2, -3, 9.2, 'cal')
    # Capilla posterior del Divino Niño, con media cúpula
    n = 12 if cerca else 6; f = [(-70.5 - 9.4 * math.sin(math.pi * i / n), AX - 9.6 * math.cos(math.pi * i / n)) for i in range(n + 1)]
    M.prisma('ladrillo', [m(*x) for x in f], -3, 3.9, 'concreto')
    pf = [(5.4 * math.cos(math.pi / 2 * i / 4), 3.92 + 4.4 * math.sin(math.pi / 2 * i / 4)) for i in range(5)]; pf[-1] = (0, pf[-1][1])
    revolucion(M, 'teja', *m(-70.95, AX), pf, n, math.radians(45.8 + 90), 0, math.pi)

    # Nártex de tres cuerpos y torre
    NB, NC = (5.1, 20.6), (8.7, 17.0); G = 3.9; U = 4.35
    caja('ladrillo', -.02, G, *NB, -3, 6.1); caja('concreto', .05, G + .4, NB[0] - .4, NC[0] - .02, 6.1, 6.75, base=True); caja('concreto', .05, G + .4, NC[1] + .02, NB[1] + .4, 6.1, 6.75, base=True)
    caja('ladrillo', .02, U, *NC, -3, 9.4); caja('concreto', .05, U + .4, NC[0] - .4, NC[1] + .4, 9.4, 10.05, base=True)
    W = muro((G, NB[0]), (G, NB[1])); R = muro((U, NC[0]), (U, NC[1])); z = .75
    while z < 9.2:                                      # hiladas de dos tonos
        R.rect('ladrillo-claro', 0, R.L, z, z + .38, .03)
        if z < 5.7:
            for s0, s1 in ((0, 3.55), (11.95, W.L)): W.rect('ladrillo-claro', s0, s1, z, z + .38, .03)
        z += .85 if cerca else 1.7
    for c in (1.95, W.L - 1.95):
        arco(W, c, 0, 2.2, .75, 'cal-amarilla', 'ladrillo-claro', .25, .07); W.rect('vidrio-oscuro', c - .5, c + .5, 4.2, 5.2, .08)
    c = R.L / 2
    for s in (-.62, .62): R.rect('cal', c + s - .52, c + s + .52, 6.0, 8.1, .08); R.rect('vidrio-oscuro', c + s - .34, c + s + .34, 6.2, 7.9, .12)
    R.bloque('concreto', c - 1.3, c + 1.3, 5.72, 5.95, .25)
    # Pórtico amarillo
    for s in (-1.75, 1.35): R.bloque('cal-amarilla', c + s, c + s + .4, -3, 3.6, 1.3)
    R.bloque('cal-amarilla', c - 1.35, c + 1.35, 2.9, 3.6, 1.28, .05); R.rect('vidrio-oscuro', c - 1.15, c + 1.15, 0, 2.7, .06)
    R.plano('cal-amarilla', [(c - 1.75, 3.6), (c + 1.75, 3.6), (c, 4.9)], 1.3); R.anillo('cal', c, 3.0, 1.0, .12, 1.34) if cerca else None
    for sg in (-1, 1):
        x = [(c + sg * 2.15, 3.45), (c, 5.0)]; t = [R.g(x[0][0], 1.6, x[0][1]), R.g(x[1][0], 1.6, x[1][1]), R.g(x[1][0], .02, x[1][1]), R.g(x[0][0], .02, x[0][1])]
        up = lambda e: [(q[0], q[1], q[2] + e) for q in t]; a = t[::-1] if sg > 0 else t
        M.cara('concreto', [(q[0], q[1], q[2] + .16) for q in a]); M.cara('concreto', a[::-1])
        y = [x[0], x[1], (x[1][0], x[1][1] + .16), (x[0][0], x[0][1] + .16)]; R.plano('concreto', y if sg < 0 else y[::-1], 1.6)
    # Copas blancas sobre las cornisas
    for u, v, z in ((G - .5, NB[0] + .6, 6.75), (G - .5, NB[1] - .6, 6.75), (U - .7, NC[0] + .6, 10.05), (U - .7, NC[1] - .6, 10.05)):
        revolucion(M, 'cal', *m(u, v), [(.2, z), (.18, z + .5), (.5, z + .75), (.42, z + 1.0), (.12, z + 1.3), (.1, z + 1.6), (0, z + 1.75)] if cerca else [(.3, z), (.5, z + .7), (0, z + 1.6)], 8 if cerca else 4)
    # Torre: campanas, reloj, cuatro hastiales y chapitel de nervios rojos
    h = 2.35; t0, t1 = U - .12 - 2 * h, U - .12; tu = (t0 + t1) / 2; v0, v1 = AX - h, AX + h; E0 = 15.8; E1 = 17.6
    caja('ladrillo', t0, t1, v0, v1, 10, E0); caja('concreto', t0 - .12, t1 + .12, v0 - .12, v1 + .12, 11.0, 11.3, base=True)
    q = [(t1, v0), (t1, v1), (t0, v1), (t0, v0)]
    for a, b in zip(q, q[1:] + q[:1]):
        W = muro(a, b); c = W.L / 2; W.plano('ladrillo', [(0, E0), (W.L, E0), (c, E1)], 0)
        for i in range(4 if cerca else 2): W.rect('ladrillo-claro', 0, W.L, 11.7 + i * .95 * (1 if cerca else 2), 12.05 + i * .95 * (1 if cerca else 2), .03)
        for s in (-.78, .78):
            arco(W, c + s, 11.7, 13.9, .45, w=.14, d=.06)
            if cerca: [W.rect('cal', c + s - .42, c + s + .42, 11.85 + .33 * i, 12.0 + .33 * i, .1) for i in range(6)]
        W.vano('cal', c, 15.35, 15.35, .85, .1); W.plano('cal', [(c + .85 * math.cos(math.pi + math.pi * i / seg), 15.35 + .85 * math.sin(math.pi + math.pi * i / seg)) for i in range(seg + 1)], .1)
        if cerca: W.anillo('concreto', c, 15.35, .85, .12, .16, 0, 2 * math.pi); W.plano('metal-rojo', [(c + .36 * math.cos(math.pi * i / 4), 15.35 + .36 * math.sin(math.pi * i / 4)) for i in range(8)], .13)
        for sg in (-1, 1):                              # cornisa inclinada
            y = [(c + sg * (h + .3), E0 - .35), (c, E1 - .1), (c, E1 + .35), (c + sg * (h + .3), E0 + .1)]; y = y if sg < 0 else y[::-1]
            W.plano('concreto', y, .3); W.plano('concreto', y[::-1], -.12)
            i = 2 if sg < 0 else 0; a_, b_ = y[i], y[i + 1]; M.cara('concreto', [W.g(a_[0], -.12, a_[1]), W.g(b_[0], -.12, b_[1]), W.g(b_[0], .3, b_[1]), W.g(a_[0], .3, a_[1])])
            i = 0 if sg < 0 else 2; a_, b_ = y[i], y[i + 1]; M.cara('concreto', [W.g(a_[0], -.12, a_[1]), W.g(b_[0], -.12, b_[1]), W.g(b_[0], .3, b_[1]), W.g(a_[0], .3, a_[1])])
    x, y = m(tu, AX); g8 = math.radians(45.8 + 22.5); r0, r1, z0, z1 = 2.3, .28, E0 + .1, 25.2
    revolucion(M, 'cal', x, y, [(r0, z0), (1.75, 17.9), (r1, z1), (0, z1 + .1)], 8, g8)
    for i in range(8):
        a = g8 + math.pi * i / 4; k = lambda r, z: (x + r * math.cos(a), y + r * math.sin(a), z); barra(M, 'metal-rojo', k(1.78, 17.9), k(r1, z1), .15, 4 if cerca else 3); barra(M, 'metal-rojo', k(r0, z0), k(1.78, 17.9), .15, 4 if cerca else 3)
    for i in range(4):
        a = math.radians(45.8 + 45 + 90 * i); revolucion(M, 'cal', x + 2.75 * math.cos(a), y + 2.75 * math.sin(a), [(.32, E0 - .3), (.28, E0 + .5), (.36, E0 + .7), (0, E0 + 1.7)], 6 if cerca else 4)
        if cerca:
            a = math.radians(45.8 + 90 * i); p = lambda r, s: m(tu + math.cos(math.pi / 2 * i) * r - math.sin(math.pi / 2 * i) * s, AX + math.sin(math.pi / 2 * i) * r + math.cos(math.pi / 2 * i) * s)
            M.prisma('cal', [p(1.2, -.38), p(1.85, -.38), p(1.85, .38), p(1.2, .38)], 18.3, 19.4); W = Muro(M, p(1.85, -.38), p(1.85, .38), 6); W.vano('vidrio-oscuro', .38, 18.5, 18.95, .2, .03)
            for s0, s1 in ((-.48, 0), (0, .48)): e = [(*p(1.95, s0), 19.4 if s0 < 0 else 19.9), (*p(1.95, s1), 19.9 if s0 < 0 else 19.4), (*p(1.0, s1), 19.9 if s0 < 0 else 19.4), (*p(1.0, s0), 19.4 if s0 < 0 else 19.9)]; M.cara('metal-rojo', e)
            M.cara('cal', [(*p(1.85, -.38), 19.4), (*p(1.85, .38), 19.4), (*p(1.85, 0), 19.85)])
    barra(M, 'cal', (x, y, z1), (x, y, 28), .07); barra(M, 'cal', c3(tu, AX - .55, 26.9), c3(tu, AX + .55, 26.9), .07)

    # Casa salesiana, patio cubierto y colegio
    ZC = 11.0

    def bloque(planta, z, techo='cal'):
        M.prisma('ladrillo-rosado', [m(*q) for q in planta], -3, z, techo)

    def crujia(W, n, filas=3, s0=0.0, s1=None, puertas=(), marco='ladrillo-claro'):
        """Tramos con pilastras y ventanas de arco, uno por piso."""
        s1 = W.L if s1 is None else s1; t = (s1 - s0) / n; W.bloque('concreto', s0, s1, ZC - .25, ZC + .2, .35)
        for f, z in enumerate((.9, 4.75, 8.1)[:filas]):
            for i in range(n):
                c = s0 + t * (i + .5); r = .62 if f else .75
                if f == 0 and i in puertas: arco(W, c, 0, 2.3, r, 'cal-amarilla' if i < 4 else 'vidrio-oscuro', 'ladrillo-claro', d=.06)
                else: arco(W, c, z, z + (1.35 if f else 1.4), r, 'vidrio-oscuro', marco, d=.06); W.bloque('concreto', c - r - .15, c + r + .15, z - .18, z, .16) if cerca else None
        if cerca:
            for z in (3.95, 7.4): W.bloque('concreto', s0, s1, z, z + .16, .12)
            for i in range(n + 1): x = min(max(s0 + t * i, s0 + .22), s1 - .22); W.bloque('ladrillo-rosado', x - .2, x + .2, -3, ZC - .25, .1)
    bloque([(-7.9, 25.4), (4.25, 25.4), (4.25, 46.5), (-7.9, 46.5)], ZC, 'ladrillo-rosado'); cuatro(-8.1, 4.5, 25.45, 46.45, ZC + .05, 1.3, 'cal', 4)
    bloque([(-68.6, 46.5), (15.5, 46.5), (15.5, 60), (-68.7, 59.7)], ZC, 'ladrillo-rosado'); cuatro(-68.9, 15.6, 46.55, 60, ZC + .05, 1.6, 'cal')
    bloque([(15.5, 46.45), (43.95, 46.3), (43.9, 54.45), (38.2, 54.5), (38.3, 61.7), (15.5, 62)], 12.4)
    bloque([(-68.5, 30.3), (-55.95, 30.2), (-56.1, 46.5), (-68.6, 46.5)], 9.8, 'teja'); caja('ladrillo-rosado', 3.4, 6.4, 46.9, 49.6, ZC, 14.2, base=False)
    crujia(muro((4.25, 25.4), (4.25, 46.5)), 8, puertas=(2, 3, 4, 5)); crujia(muro((4.3, 46.5), (15.5, 46.5)), 3)
    crujia(muro((15.5, 60), (-68.7, 59.7)), 21 if cerca else 12, marco=None); crujia(muro((-68.7, 59.7), (-68.6, 30.3)), 8 if cerca else 5, marco=None)
    for a, b, n in (((15.5, 46.45), (43.95, 46.3), 7), ((43.95, 46.3), (43.9, 54.45), 2), ((38.3, 61.7), (15.5, 62), 5)):
        W = muro(a, b)
        for z in (.6, 3.6, 6.7, 9.7):
            W.rect('vidrio-oscuro', .3, W.L - .3, z, z + 1.9, .05)
            if cerca: [W.rect('cal', W.L * i / (n * 3) - .05, W.L * i / (n * 3) + .05, z, z + 1.9, .09) for i in range(1, n * 3) if i % 3]; W.bloque('concreto', 0, W.L, z - .25, z, .14)
        for i in range(n + 1): x = min(max(W.L * i / n, .25), W.L - .25); W.bloque('concreto', x - .2, x + .2, -3, 12.4, .22)
    # Bóveda oscura sobre el patio
    n = 10 if cerca else 6; V = [(26.2 + 19.9 * i / n, 9.7 + 4.0 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    for (a, za), (b, zb) in zip(V, V[1:]): sube('vidrio-oscuro', (-55.6, a, za), (-8.3, a, za), (-8.3, b, zb), (-55.6, b, zb))
    for u, sg in ((-8.3, 1), (-55.6, -1)): M.cara('concreto', [c3(u, v, z) for v, z in V][::-sg])
    caja('ladrillo-rosado', -55.7, -8, 25.42, 46.45, -3, 9.6)
    return M
