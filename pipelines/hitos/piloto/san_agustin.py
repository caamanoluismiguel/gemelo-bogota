"""Iglesia de San Agustín. Planta: Catastro. Fachada norte, torre y costado occidental: forma tomada de fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, limpia, revolucion, cupula, columna

PROCEDENCIA = ('MEDIDO: contorno de la iglesia y ancho de fachada de 22,7 m, Catastro Bogotá. '
               'DEDUCIDO: alturas, torre, portada, vanos, frontón, pináculos y arcadas blancas del costado occidental por proporción con el ancho de fachada en fotos de Commons de 2006 y 2012. '
               'SUPUESTO: vanos del costado occidental lejos de la esquina, costado oriental liso, crucero, cabecera y pendiente de las cubiertas, que no se ven en las fotos.')
HUELLAS = [599408]
FOTOS = ['Iglesia de San Agustín 11.JPG', 'Iglesia en el centro.JPG']
ORIGEN = (-74.078, 4.59391)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.6, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((168, 146, 112), .95, 0), 'ladrillo': ((148, 116, 90), .95, 0), 'sillar': ((186, 165, 128), .95, 0), 'cal': ((238, 235, 226), .9, 0),
           'moldura': ((206, 192, 160), .9, 0), 'oscura': ((112, 98, 78), .95, 0), 'hueco': ((34, 30, 30), .8, 0), 'teja': ((172, 104, 74), .95, 0),
           'roja': ((166, 62, 58), .7, 0), 'zinc': ((160, 160, 156), .6, .2)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-agustin-huella.json')))['piezas']['599408']['planta']
A, B = (40.54, 40.88), (19.85, 50.22)                # esquinas oriental y occidental de la fachada
f = Marco(*A, math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])))   # u: a lo largo de la fachada; v negativo: hacia la plazoleta
m = Marco(*B, -120.31)                               # u: del frente al fondo; v: hacia el oriente
c = lambda u, v, z: (*f(u, v), z)
CAMARAS = [(c(33.5, -20, 1.7), c(14, 4, 8.6), 29), (c(62, -45, 44), c(14, 16, 5), 36), (c(11.4, -17, 1.7), c(10.5, 0, 9.5), 24)]
SOL = -125
Z, ZV = 11.8, 16.2                                   # cornisa de fachada y vértice del hastial


def hacer(cerca=True):
    M = Malla('san-agustin'); SG = 10 if cerca else 5
    P = limpia(H, .5)
    M.prisma('piedra', P, -3, 9.2, 'teja')
    F = Muro(M, A, B, SG); L = F.L; E = L / 2; K0, K1 = 6.4, L - 6.4       # arranques del hastial
    # frente macizo de 1,2 m con hastial escalonado en su silueta
    sil = [(0, -3), (L, -3), (L, Z), (K1, Z), (E, ZV), (K0, Z), (0, Z)]
    M.cara('piedra', [F.g(s, 0, z) for s, z in sil]); M.cara('piedra', [F.g(s, -1.2, z) for s, z in sil[::-1]])
    for (a, z0), (b, z1) in zip(sil[1:], sil[2:] + sil[:1]): M.cara('piedra', [F.g(a, 0, z0), F.g(a, -1.2, z0), F.g(b, -1.2, z1), F.g(b, 0, z1)])

    def vuelo(W, mat, pts, h0, h1, d, dd=-1.3):
        """Moldura que sigue una línea quebrada: frente, tapa y sofito."""
        for (a, z0), (b, z1) in zip(pts, pts[1:]):
            M.cara(mat, [W.g(a, d, z0 + h0), W.g(b, d, z1 + h0), W.g(b, d, z1 + h1), W.g(a, d, z0 + h1)])
            M.cara(mat, [W.g(a, d, z0 + h1), W.g(b, d, z1 + h1), W.g(b, dd, z1 + h1), W.g(a, dd, z0 + h1)])
            M.cara(mat, [W.g(b, d, z1 + h0), W.g(a, d, z0 + h0), W.g(a, 0, z0 + h0), W.g(b, 0, z1 + h0)])
            M.cara(mat, [W.g(b, dd, z1 - .1), W.g(a, dd, z0 - .1), W.g(a, dd, z0 + h1), W.g(b, dd, z1 + h1)])
        for (s, z), o in ((pts[0], 1), (pts[-1], -1)): q = [W.g(s, dd, z + h0), W.g(s, d, z + h0), W.g(s, d, z + h1), W.g(s, dd, z + h1)]; M.cara(mat, q[::o])
    linea = [(-.3, Z), (K0, Z), (E, ZV), (K1, Z), (L + .3, Z)]
    for h0, h1, d in ((-.12, .14, .2), (.14, .34, .36), (.34, .55, .55)) if cerca else ((-.1, .55, .45),): vuelo(F, 'moldura', linea, h0, h1, d)

    def bolo(x, y, z, e=1.0):
        """Dado de piedra con bola y punta."""
        n = 8 if cerca else 4; t = f.g + math.pi / 4
        revolucion(M, 'sillar', x, y, [(.42 * e, z), (.42 * e, z + .9 * e), (.55 * e, z + .92 * e), (.55 * e, z + 1.05 * e), (0, z + 1.08 * e)] if cerca else [(.42 * e, z), (.42 * e, z + e), (0, z + e)], 4, t)
        revolucion(M, 'oscura', x, y, [(.12 * e, z + 1.05 * e), (.32 * e, z + 1.3 * e), (.3 * e, z + 1.5 * e), (.1 * e, z + 1.7 * e), (.07 * e, z + 1.9 * e), (0, z + 2.25 * e)] if cerca else [(.3 * e, z + 1.1 * e), (0, z + 2.2 * e)], n)
    for s, z in ((E, ZV + .5), (K1 + .1, Z + .5), (L - .5, Z + .5)): bolo(*F.l.p(s, -.5), z)

    # aparejo: sillares de tres tonos en hiladas y verdugadas de ladrillo, solo en la versión de cerca
    def aparejo(W, s0, s1, z0, z1, evita=()):
        libre = lambda a, b, y0, y1: not any(b > e0 and a < e1 and y1 > g0 and y0 < g1 for e0, e1, g0, g1 in evita)
        z, k = z0, int(z0 * 7)
        while z + .5 < z1:
            a = s0 + (k * 13 % 5) * .1
            while a < s1 - .3:
                k += 1; w = .5 + (k * 37 % 11) * .07; b = min(a + w, s1)
                if k * 53 % 7 < 4 and libre(a, b, z, z + .5): W.rect(('sillar', 'ladrillo', 'sillar', 'moldura', 'sillar', 'ladrillo', 'oscura')[k * 31 % 7], a, b, z + .04, z + .3 + (k * 17 % 4) * .05, .02)
                a = b + .06
            if int(z / .5) % 3 == 0:
                a = s0
                while a < s1 - .1:
                    b = min(a + .9, s1)
                    if libre(a, b, z - .05, z + .02): W.rect('ladrillo', a, b, z - .05, z + .02, .02)
                    a = b
            z += .5

    def ventanita(W, s, z, w=.62, h=1.2):
        W.rect('hueco', s - w, s + w, z, z + h, .06)
        for g in (-1, 1): W.bloque('ladrillo', s + g * (w + .13) - .13, s + g * (w + .13) + .13, z - .1, z + h, .12)
        W.bloque('ladrillo', s - w - .32, s + w + .32, z + h, z + h + .32, .12); W.bloque('sillar', s - w - .2, s + w + .2, z - .28, z - .1, .14)
        if cerca:
            for x in (-.3, 0, .3): W.rect('oscura', s + x - .025, s + x + .025, z, z + h, .09)

    vent = [(2.95, 7.1), (3.05, 9.7), (L - 2.95, 7.1), (L - 3.05, 9.7)]
    if cerca: aparejo(F, 1.0, L - 1.0, .6, ZV - .8, [(E - 3.2, E + 3.2, -1, 6.8), (E - 2.9, E + 2.9, 6.6, 9.2), (E - 2.5, E + 2.5, 9.1, 13.4)] + [(s - 1.0, s + 1.0, z - .35, z + 1.6) for s, z in vent] + [x for i in range(10) for t in [Z - .4 + i * .5] for h in [E - (E - K0) * (ZV - t - .75) / (ZV - Z) if t > Z - .4 else 0] for x in ((-1, h, t, t + .5), (L - h, L + 1, t, t + .5))])
    for s, z in vent: ventanita(F, s, z)
    if cerca:                                        # cadenas de sillería de las esquinas
        for i in range(17):
            for s0, s1 in ((0, .95 if i % 2 else .6), (L - (.95 if i % 2 else .6), L)): F.rect('sillar', s0 + .01, s1 - .01, .05 + i * .68, .66 + i * .68, .035)
    F.bloque('sillar', 0, E - 3, -3, .55, .12); F.bloque('sillar', E + 3, L, -3, .55, .12)

    # portada: arco, dos columnas sobre pedestal, entablamento, ventana con arco, frontoncillo con relieve
    F.bloque('sillar', E - 3.1, E - 1.3, -3, 6.1, .1); F.bloque('sillar', E + 1.3, E + 3.1, -3, 6.1, .1)
    F.bloque('sillar', E - 1.3, E + 1.3, 4.9, 6.1, .1)
    k = SG
    for i in range(k):                               # enjutas sobre el arco de la puerta
        a, b = math.pi * i / k, math.pi * (i + 1) / k; q = lambda t: (E + 1.3 * math.cos(t), 3.55 + 1.3 * math.sin(t))
        F.plano('sillar', [q(a), (q(a)[0], 4.95), (q(b)[0], 4.95), q(b)], .1)
    F.vano('hueco', E, -.3, 3.55, 1.3, .03); F.anillo('sillar', E, 3.55, 1.3, .38, .24)
    for g in (-1, 1): F.bloque('sillar', E + g * 1.5 - .2, E + g * 1.5 + .2, 0, 3.4, .2); F.bloque('moldura', E + g * 1.5 - .28, E + g * 1.5 + .28, 3.35, 3.6, .32)
    F.bloque('oscura', E - .25, E + .25, 4.75, 5.5, .4)
    for g in (-1, 1):
        s = E + g * 2.3; F.bloque('oscura', s - .5, s + .5, -.5, .9, 1.0); F.bloque('sillar', s - .58, s + .58, .9, 1.05, 1.08)
        x, y = F.l.p(s, .55)
        columna(M, 'moldura', x, y, 1.05, 5.55, .29, 12) if cerca else revolucion(M, 'moldura', x, y, [(.29, 1.05), (.26, 5.55)], 6)
        F.bloque('oscura', s - .45, s + .45, 5.55, 5.72, 1.0); F.bloque('sillar', s - .42, s + .42, 5.72, 6.15, .95)
        F.bloque('oscura', s - .4, s + .4, 6.7, 8.3, .72); F.bloque('oscura', s - .52, s + .52, 8.3, 8.45, .84)      # pedestales altos
        x, y = F.l.p(s, .4); revolucion(M, 'oscura', x, y, [(.2, 8.45), (.32, 8.7), (.1, 9.0), (0, 9.1)], 6) if cerca else None
    for a, b, w, d in ((6.1, 6.25, 3.0, .95), (6.25, 6.5, 3.15, 1.1), (6.5, 6.7, 3.35, 1.3)) if cerca else ((6.1, 6.7, 3.2, 1.2),): F.bloque('oscura', E - w, E + w, a, b, d)
    F.bloque('sillar', E - 1.75, E - .62, 6.7, 11.2, .12); F.bloque('sillar', E + .62, E + 1.75, 6.7, 11.2, .12); F.bloque('sillar', E - .62, E + .62, 6.7, 7.35, .16); F.bloque('sillar', E - .62, E + .62, 10.05, 11.2, .12)
    F.vano('hueco', E, 7.35, 9.35, .62, .05)
    for i in range(k):
        a, b = math.pi * i / k, math.pi * (i + 1) / k; q = lambda t: (E + .62 * math.cos(t), 9.35 + .62 * math.sin(t))
        F.plano('sillar', [q(a), (q(a)[0], 10.06), (q(b)[0], 10.06), q(b)], .12)
    F.anillo('moldura', E, 9.35, .62, .3, .22)
    for g in (-1, 1): F.bloque('moldura', E + g * .8 - .26, E + g * .8 + .26, 9.15, 9.35, .3)
    F.fronton('sillar', 'oscura', E, 11.35, 1.75, 1.55, .45, .28); F.bloque('oscura', E - 1.95, E + 1.95, 11.1, 11.35, .5)
    if cerca:                                        # medallón en relieve, sin interpretar la figura
        F.anillo('oscura', E, 12.0, .36, .12, .3, 0, 2 * math.pi, 1.15); F.plano('oscura', [(E - .2, 11.75), (E + .2, 11.75), (E + .16, 12.25), (E, 12.4), (E - .16, 12.25)], .24)
        for g in (-1, 1): F.plano('hueco', [(E + g * 2.2 + .22 * math.cos(math.pi * i / 4), 13.0 + .22 * math.sin(math.pi * i / 4)) for i in range(8)], .04)

    # torre oriental: cuerpo de campanas, segundo cuerpo y cúpula
    T = lambda x, a, b: M.prisma('cal', f.rect(.45 - x, 6.0 + x, .5 - x, 6.05 + x), a, b, base=True)
    M.prisma('piedra', f.rect(.05, 6.35, .05, 6.45), -3, Z, 'moldura')
    M.prisma('cal', f.rect(.45, 6.0, .5, 6.05), Z, 19.0)
    for x, a, b in ((.3, Z + .5, 13.0), (.12, 16.0, 16.2), (.38, 16.2, 16.5), (.12, 18.75, 18.95), (.4, 18.95, 19.25)) if cerca else ((.25, Z + .5, 13.0), (.35, 16.1, 16.5), (.35, 18.9, 19.25)): T(x, a, b)
    for x0, y0, x1, y1 in ((.45, .5, 6.0, .5), (6.0, .5, 6.0, 6.05), (6.0, 6.05, .45, 6.05), (.45, 6.05, .45, .5)):
        W = Muro(M, f(x0, y0), f(x1, y1), SG); s = W.L / 2
        W.vano('hueco', s, 13.0, 14.75, .55, .04); W.vano('hueco', s, 16.7, 17.75, .4, .04)
        if cerca:
            W.anillo('cal', s, 14.75, .55, .2, .14); W.anillo('cal', s, 17.75, .4, .16, .12)
            for g in (-1, 1):
                W.bloque('cal', s + g * .7 - .15, s + g * .7 + .15, 13.0, 14.6, .12); W.bloque('moldura', s + g * .7 - .22, s + g * .7 + .22, 14.6, 14.78, .2)
                for x in (1.55, 2.35): W.bloque('cal', s + g * x - .24, s + g * x + .24, 13.0, 16.0, .12); W.bloque('cal', s + g * x - .3, s + g * x + .3, 15.7, 15.9, .2)
                W.vano('moldura', s + g * 1.55, 16.7, 17.6, .36, .03); W.anillo('cal', s + g * 1.55, 17.6, .36, .1, .1)
                W.bloque('cal', s + g * .95 - .12, s + g * .95 + .12, 16.5, 18.75, .08); W.bloque('cal', s + g * 2.45 - .2, s + g * 2.45 + .2, 16.5, 18.75, .08)
    for u in (.55, 5.9):
        for v in (.6, 5.95): bolo(*f(u, v), 19.25, .68); (bolo(*f(u + (u - 3.2) * .1, v + (v - 3.2) * .1), 13.0 - .3, .6) if cerca else None)
    x, y = f(3.22, 3.27); revolucion(M, 'zinc', x, y, [(2.35, 19.2), (2.35, 19.45)] + cupula(2.3, 2.45, 19.45, 6 if cerca else 3), 20 if cerca else 10)
    revolucion(M, 'oscura', x, y, [(.2, 21.8), (.28, 22.0), (.1, 22.2), (.16, 22.35), (0, 22.6)], 6)

    # cubiertas: nave mayor a dos aguas y faldones laterales
    def faldon(a, b, z0, d, e, z1): M.cara('teja', [(*m(a, d), z0), (*m(b, d), z0), (*m(b, e), z1), (*m(a, e), z1)][:: 1 if d < e else -1])
    u0, u1, v0, v1, vc = 1.1, 57.0, 6.0, 16.8, 11.4
    for a, b, za in ((u0, u1, 11.4),):
        M.prisma('piedra', [m(a, v0), m(b, v0), m(b, v1), m(a, v1)], 9, za, 'teja')
        faldon(a, b, za + .02, v0 - .4, vc, 15.6); faldon(a, b, za + .02, v1 + .4, vc, 15.6)
        M.cara('piedra', [(*m(b, v0), za), (*m(b, v1), za), (*m(b, vc), 15.6)])
        M.cara('teja', [(*m(a, v0 - .4), za), (*m(b, v0 - .4), za), (*m(b, v1 + .4), za), (*m(a, v1 + .4), za)][::1])
    if cerca:                                        # canales de teja
        for u_0, u_1, a, za, b, zb in ((u0, u1, v0 - .4, 11.42, vc, 15.6), (u0, u1, v1 + .4, 11.42, vc, 15.6), (8.2, 56.8, -.45, 9.25, 6.0, 11.23)):
            for i in range(int((u_1 - u_0) / .85)):
                u = u_0 + .4 + i * .85; q = [((*m(u + du, a), za + dz), (*m(u + du, b), zb + dz)) for du, dz in ((-.14, .02), (0, .14), (.14, .02))]
                for (p0, p1), (p2, p3) in zip(q, q[1:]): M.cara('teja', [p0, p2, p3, p1][::1 if a < b else -1])
    S = Muro(M, B, m(58, 0), SG)                     # costado occidental: s crece del frente al fondo
    M.prisma('piedra', [m(.02, .02), m(7.6, .02), m(7.6, 6.2), m(.02, 6.2)], 9, 10.9, 'teja')
    faldon(.9, 7.9, 10.98, -.45, 6.3, 12.6); faldon(7.6, 57, 9.25, -.45, 6.2, 11.3)
    for a, b, z in ((1.0, 7.9, 10.75), (7.7, 57.4, 9.0)): S.bloque('ladrillo', a, b, z - .3, z, .22); S.bloque('teja', a, b, z, z + .24, .45, -.05)
    M.cara('piedra', [(*m(7.6, .02), 10.9), (*m(7.6, 6.2), 10.9), (*m(7.6, 6.2), 12.6)])
    # paño blanco con arcadas: dos vanos gemelos y un tercero, puerta roja con arco
    S.rect('cal', 1.6, 7.6, -1, 4.55, .05); S.rect('cal', 1.6, 4.9, 4.55, 7.3, .05); S.rect('cal', 5.2, 7.6, 4.55, 7.2, .05)
    for s, w, z, k in ((3.25, 1.65, 7.3, .5), (6.4, 1.2, 7.2, .75)):
        S.vano('cal', s, z - .01, z, w, .05, k); S.anillo('ladrillo', s, z, w, .32, .1, 0, math.pi, k)
    for s, r in ((2.6, .56), (3.95, .56), (6.4, .56)):
        S.vano('hueco', s, 4.75, 6.55, r, .08); S.anillo('cal', s, 6.55, r, .14, .16)
        if cerca:
            for x in (-.33, -.11, .11, .33): S.rect('oscura', s + x - .02, s + x + .02, 4.75, 6.95, .11)
    for s in (3.275, 1.92, 4.62): x, y = S.l.p(s, .16); revolucion(M, 'moldura', x, y, [(.17, 4.75), (.1, 4.95), (.1, 6.35), (.19, 6.55)], 6)
    for g in (-1, 1): S.bloque('cal', 6.4 + g * .78 - .16, 6.4 + g * .78 + .16, 4.6, 6.5, .22); S.bloque('moldura', 6.4 + g * .78 - .22, 6.4 + g * .78 + .22, 6.4, 6.6, .3)
    S.bloque('moldura', 1.6, 4.9, 4.5, 4.7, .25); S.bloque('moldura', 5.3, 7.5, 4.4, 4.6, .32)
    S.vano('roja', 4.1, -.5, 2.45, .82, .09); S.anillo('moldura', 4.1, 2.45, .82, .16, .18)
    for g in (-1, 1): S.bloque('moldura', 4.1 + g * .92 - .1, 4.1 + g * .92 + .1, -.5, 2.45, .16)
    for s in ((10.2, 16.5, 23, 29.5) if cerca else (10.2, 20, 29.5)): ventanita(S, s, 6.9, .6, 1.25)
    for s in (13.2, 26.2): S.vano('hueco', s, 2.0, 4.0, .55, .06); S.anillo('ladrillo', s, 4.0, .55, .28, .12)
    # buhardilla blanca
    M.prisma('cal', [m(13, 2.2), m(16, 2.2), m(16, 5.6), m(13, 5.6)], 9.6, 11.7, 'teja'); D = Muro(M, m(13, 2.2), m(16, 2.2), 6); D.bloque('teja', -.2, 3.2, 11.7, 11.9, .3, -3.4); D.rect('hueco', 1.8, 2.7, 10.55, 11.5, .04)
    if cerca:
        aparejo(S, .1, 1.3, .1, 10.4, ()); aparejo(S, 8.0, 57, .1, 8.6, [(s - 1.1, s + 1.1, 6.4, 8.8) for s in (10.2, 16.5, 23, 29.5)] + [(s - 1, s + 1, 1.8, 5.0) for s in (13.2, 26.2)]); aparejo(S, 1.4, 7.6, 9.1, 10.4)
    return M
