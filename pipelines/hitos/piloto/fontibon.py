"""Catedral de Santiago Apóstol de Fontibón. Planta: Catastro. Fachada, torre del reloj y espadaña: foto de Commons."""
import math
from piezas import Malla, Muro, barra, revolucion, cupula

PROCEDENCIA = ('MEDIDO: planta de la iglesia, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas, torre del reloj, espadaña, portada y vanos por proporción con la fachada de 17,1 m en «Catedral Santiago Apóstol Fontibón.jpg»; cubierta de teja, nave lateral y presbiterio más alto en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: fondo de las dos torres, muros laterales y testero, que no salen en la foto. No se modelan el pendón de la fachada ni el claustro vecino (Catastro 1464880).')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 19.0, 'altura_tipo': 'deducida', 'altura_que': 'cruz de la torre del reloj'}
COLORES = {'cal': ((238, 236, 228), .9, 0), 'piedra': ((190, 152, 92), .9, 0), 'piedra-oscura': ((112, 92, 66), .95, 0), 'teja': ((164, 88, 60), .95, 0), 'madera': ((98, 44, 32), .75, 0),
           'sombra': ((40, 36, 36), .95, 0), 'hierro': ((38, 36, 38), .6, .4), 'metal': ((168, 176, 172), .6, .2), 'metal-bronce': ((92, 82, 58), .5, .6)}
ORIGEN = (-74.144, 4.6732)
HUELLAS = [1464872]
FOTOS = ['File:Catedral Santiago Apóstol Fontibón.jpg']
CAMARAS = [((-23, 18.5, 1.7), (-7.6, -5.4, 7.6), 28), ((-34, 22, 26), (4, -16, 3), 34), ((-14.5, 7.5, 1.7), (-7.2, -5.0, 4.6), 24)]
SOL = -10
NE, NO, SO, SE = (-.99, -.04), (-13.92, -11.21), (20.1, -49.08), (32.06, -38.46)


def hacer(cerca=True):
    M = Malla('fontibon'); seg = 12 if cerca else 6; F = Muro(M, NE, NO, seg); L = F.L; FONDO = 50.4; p = F.l.p; g = F.g
    def caja(m, s0, s1, d0, d1, z0, z1, tapa=None, base=False): M.prisma(m, [p(s0, d1), p(s1, d1), p(s1, d0), p(s0, d0)], z0, z1, tapa, base)
    CX, PEND = 8.35, .43; H = lambda s: 9.3 - PEND * abs(s - CX)
    # Frente: hastial blanco, y cuerpo de la nave detrás
    fr = [(0, -3), (L, -3), (L, 7.0), (12.5, 7.0), (12.5, 7.5), (CX, 9.35), (4.25, 7.55), (0, 7.55)]
    F.plano('cal', fr, 0)
    for a, b in ((0, 1), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7)):
        a, b = fr[a], fr[b]
        if a[1] < 0: continue
        M.cara('teja' if a[1] != b[1] else 'cal', [g(a[0], 0, a[1]), g(b[0], 0, b[1]), g(b[0], -.7, b[1]), g(a[0], -.7, a[1])])
    M.cara('cal', [g(s, -.7, z) for s, z in fr[::-1]])
    for s0, s1 in ((4.25, CX), (CX, 12.5)):                 # albardilla del hastial
        z = lambda s: 9.35 - (1.8 / 4.1 if s < CX else 1.85 / 4.15) * abs(s - CX)
        q = [(s0, z(s0)), (s1, z(s1)), (s1, z(s1) + .16), (s0, z(s0) + .16)]; F.plano('teja', q, .16)
        M.cara('teja', [g(s0, .16, q[3][1]), g(s1, .16, q[2][1]), g(s1, -.8, q[2][1]), g(s0, -.8, q[3][1])]); M.cara('teja', [g(s1, .16, q[1][1]), g(s0, .16, q[0][1]), g(s0, 0, q[0][1]), g(s1, 0, q[1][1])])
    F.bloque('teja', 12.5, 13.6, 7.0, 7.12, .14, -.7)
    def nave(d0, d1, sube):
        z = lambda s: H(s) + sube; e = .45
        for s, a, b in ((0, d1, d0), (L, d0, d1)): M.cara('cal', [g(s, a, -3), g(s, b, -3), g(s, b, z(s)), g(s, a, z(s))])
        M.cara('cal', [g(L, d1, -3), g(0, d1, -3), g(0, d1, z(0)), g(CX, d1, z(CX)), g(L, d1, z(L))])
        if sube: M.cara('cal', [g(0, d0, 4), g(L, d0, 4), g(L, d0, z(L)), g(CX, d0, z(CX)), g(0, d0, z(0))])
        for a, b in ((-e, CX), (CX, L + e)):
            M.cara('teja', [g(a, d0 + (.3 if sube else 0), z(a) + .1), g(b, d0 + (.3 if sube else 0), z(b) + .1), g(b, d1 - .3, z(b) + .1), g(a, d1 - .3, z(a) + .1)])
            M.cara('teja', [g(b, d0 + (.3 if sube else 0), z(b) - .06), g(a, d0 + (.3 if sube else 0), z(a) - .06), g(a, d1 - .3, z(a) - .06), g(b, d1 - .3, z(b) - .06)])
        for s, a, b in ((-e, d1 - .3, d0), (L + e, d0, d1 - .3)): M.cara('teja', [g(s, a, z(s) - .06), g(s, b, z(s) - .06), g(s, b, z(s) + .1), g(s, a, z(s) + .1)])
        if cerca:
            n = int((d0 - d1) / 1.5)
            for i in range(1, n):
                d = d0 + (d1 - d0) * i / n
                for a, b in ((-e, CX), (CX, L + e)): barra(M, 'teja', g(a, d, z(a) + .11), g(b, d, z(b) + .11), .07, 3)
        barra(M, 'teja', g(CX, d0, z(CX) + .1), g(CX, d1, z(CX) + .1), .16, 5 if cerca else 3)
    nave(-.65, -33, 0); nave(-33, -FONDO, .9)
    for a, b, n in ((SE, NE, 6), (NO, SO, 5)):
        W = Muro(M, a, b, seg)
        for i in range(n): s = W.L * (i + .7) / (n + .5); W.bloque('cal', s - .85, s + .85, 2.5, 4.55, .08); W.rect('sombra', s - .6, s + .6, 2.8, 4.3, .11)
        W.bloque('piedra', 0, W.L, -3, .5, .06)
    F.bloque('piedra', 0, L, -3, .5, .09)

    def pilar(s0, s1, d0, d1, z0, z1, m='piedra'): caja(m, s0, s1, d0, d1, z0, z1)
    def torre(z0, z1, a, fondo, huecos, zi, r, grosor):
        """Cuerpo de campanas abierto: pilastras de piedra en las esquinas, paños calados y techo."""
        s0, s1 = a; w = .85; d1 = -fondo
        for x0, x1 in ((s0, s0 + w), (s1 - w, s1)):
            for y0, y1 in ((-w, 0), (d1, d1 + w)): pilar(x0, x1, y0, y1, z0, z1)
        for q0, q1, c in ((p(s0, -.12), p(s1, -.12), 'f'), (p(s1 - .12, 0), p(s1 - .12, d1), 'l'), (p(s1, d1 + .12), p(s0, d1 + .12), 'f'), (p(s0 + .12, d1), p(s0 + .12, 0), 'l')):
            W = Muro(M, q0, q1, seg); W.rect('cal', w, W.L - w, z0, z1, 0)
            for h, rr in zip(huecos, r):
                c_ = W.L / 2 + h; W.vano('sombra', c_, z0 + .55, zi, rr, .03)
                if cerca: W.anillo('cal', c_, zi, rr, .1, .09, k=1.0)
    def cornisa(a, fondo, z, v=.3):
        s0, s1 = a
        for i, (k, h0, h1) in enumerate(((v * .5, 0, .16), (v, .16, .34)) if cerca else ((v, 0, .34),)): caja('piedra-oscura', s0 - k, s1 + k, -fondo - k, k, z + h0, z + h1, base=True)
    # Torre del reloj
    A = (.08, 4.2); f = 4.2
    caja('cal', 0, 4.25, -4.3, .03, 0, 7.6); caja('piedra-oscura', -.15, 4.4, -4.45, .2, 7.55, 7.72, base=True)
    torre(7.72, 10.55, A, f, (0,), 9.75, (.55,), .3); cornisa(A, f, 10.55, .36); torre(10.89, 13.3, A, f, (-.84, 0, .84), 12.45, (.23, .38, .23), .3); cornisa(A, f, 13.3, .36)
    W = Muro(M, p(A[0], 0), p(A[1], 0), seg); c = W.L / 2
    if cerca:
        for i in range(5): W.bloque('hierro', c - .4 + .2 * i - .02, c - .4 + .2 * i + .02, 8.3, 9.9, .0, -.05)
        for z in (8.35, 9.2): W.bloque('hierro', c - .5, c + .5, z, z + .05, .0, -.05)
        for sg, r in ((-.84, .12), (0, .28), (.84, .12)): x, y = W.l.p(c + sg, .02 if r < .2 else -.02); revolucion(M, 'metal-bronce', x, y, [(r, 11.75), (r * .75, 11.95), (r * .55, 12.25), (0, 12.4)], 8)
        for x in (.5, 1.14): W.bloque('cal', c - x - .06, c - x + .06, 11.4, 12.5, .0, -.1); W.bloque('cal', c + x - .06, c + x + .06, 11.4, 12.5, .0, -.1)
        W.bloque('cal', c - 1.25, c + 1.25, 11.25, 11.38, .04, -.1); W.bloque('cal', c - .75, c + .75, 8.12, 8.24, .04, -.1); W.bloque('cal', c - 1.2, c + 1.2, 9.6, 9.7, -.02, -.12)
    B = (.72, 3.56); caja('cal', B[0], B[1], -3.55, -.7, 13.64, 15.7)
    for x in (B[0], B[1] - .4):
        for y in (-3.6, -1.05): caja('piedra', x - .04, x + .44, y, y + .45, 13.64, 15.7)
    cx, cy = p(2.14, -2.12); caja('piedra-oscura', B[0] - .22, B[1] + .22, -3.8, -.42, 15.7, 15.95, base=True)
    if cerca:
        for x, sg in ((B[0] - .04, -1), (B[1] + .04, 1)): F.plano('piedra', [(x, 13.64), (x, 14.9), (x + sg * .25, 14.2), (x + sg * .55, 13.64)] if sg < 0 else [(x, 13.64), (x + .55, 13.64), (x + .25, 14.2), (x, 14.9)], -.75); revolucion(M, 'piedra', *p(x + sg * .55, -.8), [(.14, 13.64), (.2, 13.95), (.1, 14.2), (0, 14.35)], 6)
    for a, b in ((p(B[0], -.7), p(B[1], -.7)), (p(B[1], -.7), p(B[1], -3.55)), (p(B[1], -3.55), p(B[0], -3.55)), (p(B[0], -3.55), p(B[0], -.7))):
        K = Muro(M, a, b); m = K.L / 2; ce = lambda r, n: [(m + r * math.cos(2 * math.pi * i / n), 14.72 + r * math.sin(2 * math.pi * i / n)) for i in range(n)]; n = 20 if cerca else 10
        K.plano('sombra', ce(.66, n), .05); K.plano('cal', ce(.58, n), .08)
        if cerca:
            for i in range(12): t = math.pi * i / 6; q = [(m + r * math.cos(t) + w * math.sin(t), 14.72 + r * math.sin(t) - w * math.cos(t)) for r, w in ((.42, .025), (.54, .025), (.54, -.025), (.42, -.025))]; K.plano('sombra', q, .1)
        for t, r in ((.35, .32), (-1.75, .44)): u, v = math.cos(t), math.sin(t); K.plano('sombra', [(m - v * .03, 14.72 + u * .03), (m + v * .03, 14.72 - u * .03), (m + u * r + v * .02, 14.72 + v * r - u * .02), (m + u * r - v * .02, 14.72 + v * r + u * .02)], .11)
    revolucion(M, 'metal', cx, cy, cupula(1.35, 1.15, 15.95, 5), 20 if cerca else 10)
    def cruz(x, y, z, h, a):
        u = F.l.u; barra(M, 'hierro', (x, y, z), (x, y, z + h), .05, 4); barra(M, 'hierro', (x - u[0] * a, y - u[1] * a, z + h * .66), (x + u[0] * a, y + u[1] * a, z + h * .66), .05, 4)
        if cerca:
            for e in ((x, y, z + h), (x - u[0] * a, y - u[1] * a, z + h * .66), (x + u[0] * a, y + u[1] * a, z + h * .66)): revolucion(M, 'hierro', e[0], e[1], [(0, e[2] - .1), (.1, e[2]), (0, e[2] + .1)], 6)
    revolucion(M, 'piedra-oscura', cx, cy, [(.16, 17.0), (.2, 17.15), (0, 17.35)], 8); cruz(cx, cy, 17.2, 1.8, .55)
    # Espadaña de la derecha
    E = (13.65, 16.95); caja('cal', 13.55, L, -2.4, .03, 0, 7.3); caja('piedra-oscura', E[0] - .1, L + .1, -2.5, .16, 7.3, 7.45, base=True)
    M.cara('cal', [g(L, .03, -3), g(L + .55, .03, -3), g(L, .03, 5.2)]); M.cara('cal', [g(L + .55, .03, -3), g(L + .55, -2.4, -3), g(L, -2.4, 5.2), g(L, .03, 5.2)]); M.cara('cal', [g(L + .55, -2.4, -3), g(L, -2.4, -3), g(L, -2.4, 5.2)])
    S = Muro(M, p(E[0], -.1), p(E[1], -.1), seg); R = Muro(M, p(E[1], -1.3), p(E[0], -1.3), seg); m = S.L / 2
    caja('piedra', E[0], E[1], -1.3, -.1, 7.45, 9.4); caja('piedra-oscura', E[0] - .15, E[1] + .15, -1.45, .05, 9.4, 9.62, base=True); caja('piedra', E[0] + .6, E[1] - .6, -1.2, -.2, 9.62, 11.0); caja('piedra-oscura', E[0] + .5, E[1] - .5, -1.3, -.1, 11.0, 11.15, base=True)
    for K in (S, R):
        for h in (-1, 0, 1):
            K.vano('sombra', m + h, 7.7, 8.75, .3, .03)
            if cerca: K.anillo('piedra', m + h, 8.75, .3, .09, .09); [K.bloque('cal', m + h + e - .05, m + h + e + .05, 7.7, 8.75, .1) for e in (-.36, .36)]
        K.vano('sombra', m, 9.85, 10.4, .24, -.07)
        K.plano('piedra', [(m - 1.0, 11.15), (m + 1.0, 11.15), (m + .55, 11.45), (m, 11.62), (m - .55, 11.45)], -.12)
        for sg in (-1, 1): K.plano('piedra', [(m + sg * 1.05, 9.62), (m + sg * 1.6, 9.62), (m + sg * 1.25, 10.0), (m + sg * 1.05, 10.6)][::sg], -.12)
    if cerca:
        for h in (-1, 0, 1): revolucion(M, 'metal-bronce', *S.l.p(m + h, .05), [(.17, 8.2), (.12, 8.4), (.08, 8.62), (0, 8.7)], 7)
    x, y = p((E[0] + E[1]) / 2, -.7); cruz(x, y, 11.4, 2.1, .6)
    # Remate del hastial
    x, y = p(CX, -.3); F.plano('piedra-oscura', [(CX - .65, 9.2), (CX + .65, 9.2), (CX + .3, 9.75), (CX - .3, 9.75)], .1); revolucion(M, 'piedra-oscura', x, y, [(.26, 9.4), (.3, 9.8), (.12, 9.95), (.22, 10.15), (0, 10.75)], 8 if cerca else 5)
    # Portada de piedra
    c = 8.35; F.bloque('piedra', c - 2.0, c + 2.0, 0, 4.55, .22); F.vano('sombra', c, 0, 2.2, 1.24, .24); F.vano('madera', c, 0, 2.2, 1.16, .27); F.anillo('piedra', c, 2.2, 1.2, .24, .36)
    for sg in (-1, 1):
        a = c + sg * 1.68; F.bloque('piedra', a - .28, a + .28, 0, 4.4, .42); F.bloque('piedra', a - .36, a + .36, 0, .5, .5); F.bloque('piedra', a - .36, a + .36, 3.3, 3.5, .5); F.bloque('piedra', *sorted((c + sg * 1.2, c + sg * 1.4)), 0, 2.2, .36)
    F.bloque('piedra', c - 2.1, c + 2.1, 4.1, 4.4, .5); F.bloque('piedra-oscura', c - 2.25, c + 2.25, 4.4, 4.62, .66)
    F.bloque('piedra', c - .95, c + .95, 4.62, 7.15, .2); F.bloque('piedra-oscura', c - 1.0, c + 1.0, 7.15, 7.27, .3); F.rect('sombra', c - .62, c + .62, 5.05, 6.95, .23); F.bloque('piedra-oscura', c - .75, c + .75, 4.92, 5.05, .34)
    for sg in (-1, 1): F.plano('piedra', [(c + sg * .95, 4.62), (c + sg * 1.95, 4.62), (c + sg * 1.85, 5.0), (c + sg * 1.35, 5.1), (c + sg * 1.12, 5.7), (c + sg * .95, 5.9)][::sg], .2)
    if cerca:
        F.rect('sombra', c - .02, c + .02, 0, 3.36, .3)
        for i in range(-2, 3):
            for j in range(6):
                s, z = c + i * .42, .35 + j * .5
                if i and math.hypot(s - c, max(0, z - 2.2)) < 1.0: F.bloque('metal-bronce', s - .035, s + .035, z - .035, z + .035, .31, .27)
        for i in range(1, 4): F.bloque('hierro', c - .62 + .31 * i - .02, c - .62 + .31 * i + .02, 5.05, 6.95, .28, .23)
    # Ventana con reja, hornacina, ventana baja y placas
    F.bloque('piedra-oscura', 1.33, 3.0, 3.15, 3.27, .3); F.rect('sombra', 1.4, 2.95, 3.27, 5.1, .05); F.plano('sombra', [(1.4, 5.1), (2.95, 5.1), (2.6, 5.24), (1.75, 5.24)], .05)
    if cerca:
        for i in range(7): s = 1.45 + 1.45 * i / 6; F.bloque('hierro', s - .02, s + .02, 3.27, 5.12, .18, .13)
        for z in (3.7, 4.3, 4.9): F.bloque('hierro', 1.4, 2.95, z, z + .04, .19, .13)
    F.bloque('piedra', 11.5, 12.1, 1.75, 1.85, .3); F.vano('piedra-oscura', 11.8, 1.85, 2.9, .3, .05); revolucion(M, 'cal', *p(11.8, .16), [(.15, 1.85), (.17, 2.3), (.12, 2.6), (.09, 2.72), (.1, 2.85), (0, 2.98)], 8 if cerca else 4)
    F.rect('sombra', 14.75, 16.2, 1.9, 3.3, .06); F.bloque('piedra-oscura', 14.65, 16.3, 1.8, 1.9, .2); F.rect('piedra', 5.2, 5.65, 2.1, 2.8, .05); F.rect('piedra-oscura', 16.5, 17.0, .95, 1.4, .07)
    return M
