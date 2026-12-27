"""Museo del Chicó: casa de hacienda de cal y teja, con balcón de madera y espadaña. Planta: Catastro y ortoimagen. Alzado sur: video de la Voz de América."""
import math
from piezas import Malla, Marco, Muro as MuroP, revolucion

PROCEDENCIA = ('MEDIDO: planta, patios y cuerpos de dos pisos, Catastro Bogotá (UAECD, CC BY 4.0); cumbreras, tapia y patio con fuente en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: fachada sur (balcón volado de madera, portal de piedra, espadaña, caseta delantera y aleros) por proporción en la vista aérea del reportaje de la Voz de América (vozdeamerica.com/a/7271160.html) y en la foto que publica Pulzo (PP4393124); error cercano a 0,6 m. '
               'SUPUESTO: vanos de los costados y de los patios, y detalle de la espadaña por detrás. La portada de piedra de «Museo del Chicó, Bogotá» no se modela porque su sitio exacto en el parque no se pudo comprobar.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 10.6, 'altura_tipo': 'deducida', 'altura_que': 'remate de la espadaña; la cumbrera de la casa de dos pisos está a 8,6 m'}
HUELLAS = [525201, 525203, 525202, 525200]
FOTOS = ['https://www.vozdeamerica.com/a/casa-museo-bogota-expone-arte-colonial-/7271160.html', 'https://www.pulzo.com/nacion/bogota/cual-es-casa-antigua-bogota-tiene-400-anos-permite-verla-adentro-PP4393124', 'File:Museo del Chicó, Bogotá.jpg']
ORIGEN = (-74.04406, 4.67397)
COLORES = {'cal': ((240, 239, 233), .95, 0), 'teja': ((182, 112, 80), .95, 0), 'teja-oscura': ((134, 78, 58), .95, 0), 'madera-verde': ((38, 56, 54), .8, 0), 'vidrio': ((64, 76, 92), .25, .1), 'piedra': ((172, 164, 148), .95, 0), 'sombra': ((44, 42, 40), 1, 0), 'jardin': ((94, 112, 66), 1, 0)}
m = Marco(0, 0, 58.7)                                   # -u hacia la fachada sur, +v hacia el occidente
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-61, -3, 13), c3(-30, -6, 4.2), 24), (c3(-62, 42, 48), c3(0, -4, 0), 36), (c3(-49, -11, 1.7), c3(-34, -3.5, 4.2), 22)]
SOL = 215


def hacer(cerca=True):
    M = Malla('chico')

    class Muro(MuroP):
        def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
            if cerca or d > .5: super().bloque(mat, s0, s1, z0, z1, d, d0)
            else: self.rect(mat, s0, s1, z0, z1, d)
    muro = lambda a, b: Muro(M, m(*a), m(*b), 8 if cerca else 4)

    def agua(p, bajo='madera-verde'):
        """Faldón de teja (u, v, z) con espesor y canales."""
        a, b, c = p[:3]
        nx, ny, nz = ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if nz < 0: p = p[::-1]; nx, ny = -nx, -ny
        M.cara('teja', [c3(*q) for q in p]); M.cara(bajo, [c3(x, y, z - .18) for x, y, z in p[::-1]])
        for q, r in zip(p, p[1:] + p[:1]): M.cara(bajo, [c3(q[0], q[1], q[2] - .18), c3(r[0], r[1], r[2] - .18), c3(*r), c3(*q)])
        L = math.hypot(nx, ny)
        if not cerca or L < 1e-6: return
        ex, ey = -ny / L, nx / L; T = [q[0] * ex + q[1] * ey for q in p]; t = min(T) + .2

        def corte(t):
            r = []
            for i in range(len(p)):
                j = (i + 1) % len(p)
                if (T[i] - t) * (T[j] - t) < 0: k = (t - T[i]) / (T[j] - T[i]); r.append(tuple(p[i][n] + (p[j][n] - p[i][n]) * k for n in range(3)))
            return sorted(r, key=lambda q: q[2])
        while t < max(T) - .2:
            A, B = corte(t), corte(t + .17)
            if len(A) == 2 == len(B):
                f = [A[0], B[0], B[1], A[1]]; w = (f[1][0] - f[0][0]) * (f[2][1] - f[0][1]) - (f[1][1] - f[0][1]) * (f[2][0] - f[0][0])
                M.cara('teja-oscura', [c3(x, y, z + .04) for x, y, z in (f if w > 0 else f[::-1])])
            t += .6

    def casa(u0, u1, v0, v1, z, h, k0=1, k1=1, e=.7, cuerpo=True):
        """Casa con cumbrera en el lado largo; k = 1 faldón en la punta, 0 culata."""
        largo = u1 - u0 >= v1 - v0; g = (lambda s, t, z: (s, t, z)) if largo else (lambda s, t, z: (t, s, z))
        a0, a1, b0, b1 = (u0, u1, v0, v1) if largo else (v0, v1, u0, u1); c = (b0 + b1) / 2; r = (b1 - b0) / 2 + e
        if cuerpo: M.prisma('cal', m.rect(u0, u1, v0, v1), -3, z)
        ex = [e if k else .25 for k in (k0, k1)]; ca, cb = a0 - ex[0] + r * k0, a1 + ex[1] - r * k1; zc = z + h
        A, B, C, D, E, F = g(a0 - ex[0], b0 - e, z), g(a1 + ex[1], b0 - e, z), g(a1 + ex[1], b1 + e, z), g(a0 - ex[0], b1 + e, z), g(ca, c, zc), g(cb, c, zc)
        for f, k in (([A, B, F, E], 1), ([C, D, E, F], 1), ([D, A, E], k0), ([B, C, F], k1)):
            if k: agua([(x, y, w + .12) for x, y, w in f])
        for k, s in ((k0, a0), (k1, a1)):
            if not k: f = [c3(*g(s, b0, z)), c3(*g(s, b1, z)), c3(*g(s, c, zc - .25))]; M.cara('cal', f); M.cara('cal', f[::-1])

    def vanos(a, b, n, z0, z1, w=.6, s0=0, s1=None):
        W = muro(a, b); s1 = W.L if s1 is None else s1
        for i in range(n): c = s0 + (s1 - s0) * (i + .5) / n; W.bloque('madera-verde', c - w - .12, c + w + .12, z0, z1 + .12, .06); W.rect('vidrio', c - w, c + w, z0 + .1, z1, .09)
        return W

    # Crujías de un piso en torno a los dos patios
    casa(-24.3, 33.7, -20.4, -8.4, 3.4, 2.9, 0, 0, .6); casa(-24.5, .8, .3, 10, 3.4, 2.5, 0, 1, .6); M.prisma('cal', m.rect(-17.2, -6.5, -8.5, .4), -3, 3.4); casa(-17.2, -6.5, -14.4, 5.1, 3.4, 2.45, 0, 0, .6, False)
    M.prisma('cal', m.rect(2.6, 27.5, -26.4, -20.2), -3, 2.5); agua([(2.2, -27, 2.55), (27.9, -27, 2.55), (27.9, -20.2, 3.95), (2.2, -20.2, 3.95)])
    for u in (2.6, 27.5): f = [c3(u, -26.4, 2.5), c3(u, -20.2, 2.5), c3(u, -20.2, 3.75)]; M.cara('cal', f); M.cara('cal', f[::-1])
    casa(26.8, 33.4, -8.4, 18.4, 3.1, 1.9, 0, 0, .5); casa(23.4, 28.6, -5.7, -.9, 3.2, 1.5, 0, 0, .3)
    W = muro((23.4, -.9), (23.4, -5.7)); W.rect('madera-verde', W.L / 2 - .7, W.L / 2 + .7, 0, 2.3, .05)
    vanos((26.8, 18.4), (26.8, 6.5), 3, .9, 2.4); vanos((33.4, -8.4), (33.4, 18.4), 5, .9, 2.4)
    M.prisma('cal', m.rect(.8, 26.8, 5.6, 6.0), -3, 2.2); casa(.8, 26.8, 5.5, 6.1, 2.2, .3, 0, 0, .15, False)
    M.prisma('jardin', m.rect(-24.3, -17.2, -8.4, .3), -3, .06); M.prisma('jardin', m.rect(-6.5, 26.8, -8.4, 5.6), -3, .06)
    revolucion(M, 'piedra', *m(-20.8, -4), [(1.1, 0), (1.1, .6), (.9, .6), (.9, .4), (.18, .4), (.15, 1.3), (.5, 1.45), (0, 1.6)], 10 if cerca else 6)
    vanos((-24.3, 10), (.8, 10), 0, 0, 1); vanos((.8, 10), (-24.4, 10), 5, .9, 2.5); vanos((-6.5, -8.4), (26.8, -8.4), 0, 0, 1); vanos((26.8, -8.4), (-6.5, -8.4), 6, .3, 2.5); vanos((-24.3, -20.4), (2.6, -20.4), 5, .9, 2.5, .6); vanos((2.6, -26.4), (27.5, -26.4), 4, .7, 2.2)

    # Casa de dos pisos con balcón volado: galería abierta al occidente y vidriera al oriente
    casa(-34.6, -24.4, -6.7, 6.8, 6.1, 2.3, 1, 1, 1.35); W = muro((-34.6, 6.8), (-34.6, -6.7)); L = W.L; d = 1.1
    W.bloque('madera-verde', -.1, L + .05, 3.05, 3.4, d); W.rect('sombra', 0, L * .36, 3.4, 6.1, .03); W.rect('cal', .4, L * .34, 3.4, 5.9, .06)
    W.bloque('madera-verde', 0, L, 5.8, 6.1, d, d - .15); W.bloque('madera-verde', 0, L, 4.3, 4.42, d, d - .12)
    W.rect('madera-verde', 0, L, 3.4, 4.3, d - .06); W.bloque('vidrio', L * .36, L, 4.4, 5.85, d - .08)
    for i in range(9): s = min(L * i / 8 + .07, L - .07); i in (1,) or W.bloque('madera-verde', s - .07, s + .07, 3.4, 5.85, d + .02, d - .13)
    if cerca:
        for i in range(24): s = .35 + (L - .7) * i / 23; W.rect('cal' if i % 3 == 1 else 'vidrio', s - .13, s + .13, 3.65, 4.1, d - .02)
        for i in range(15): s = L * .36 + L * .64 * (i + .5) / 15; W.rect('madera-verde', s - .03, s + .03, 4.42, 5.85, d - .04)
        W.rect('madera-verde', L * .36, L, 5.05, 5.12, d - .03); W.rect('madera-verde', L * .36, L, 5.45, 5.52, d - .03)
        for i in range(14): s = .3 + (L - .6) * i / 13; W.bloque('madera-verde', s - .07, s + .07, 2.85, 3.05, d - .1)
    for u0, u1, v, k in ((-24.4, -34.6, 6.8, 1), (-34.6, -24.4, -6.7, 0)): S = muro((u0, v), (u1, v)); [S.rect('vidrio', S.L * (i + .5) / 2 - .5, S.L * (i + .5) / 2 + .5, 4.2, 5.6, .04) for i in range(2)]
    W.rect('piedra', 10.6, 11.7, 1.2, 2.5, .04)

    # Paso de entrada con portal de piedra
    M.prisma('cal', m.rect(-33.9, -24.3, -11.6, -6.7), -3, 3.5); agua([(-34.7, -11.55, 3.45), (-34.7, -6.75, 3.45), (-24.2, -6.75, 6.0), (-24.2, -11.55, 6.0)])
    W = muro((-33.9, -6.7), (-33.9, -11.6)); W.bloque('sombra', .5, 1.75, 0, 2.6, .03)
    for a, b in ((.15, .5), (1.75, 2.1)): W.bloque('piedra', a, b, -1, 2.6, .28)
    W.bloque('piedra', .1, 2.15, 2.6, 2.9, .34); W.bloque('madera-verde', 2.75, 4.25, 1.15, 2.6, .05); W.rect('sombra', 2.85, 4.15, 1.25, 2.5, .08)
    for i in range(1, 6 if cerca else 1): c = 2.85 + 1.3 * i / 6; W.rect('cal', c - .015, c + .015, 1.25, 2.5, .1)
    for i, z in enumerate((.02, .17, .32)): M.prisma('piedra', m.rect(-37.2 + i * .9, -33.9, -16.5, -6.2), -3, z + .06)

    # Cuerpo de la espadaña
    a, b, v0, v1 = -34.3, -24.3, -19.4, -11.5; casa(a, b, v0, v1, 5.9, 1.7, 1, 1, .5)
    W = muro((a, v1), (a, v0)); L = W.L; E = muro((a, v0), (b, v0))
    W.bloque('cal', 0, L, 3.35, 3.5, .1); E.bloque('cal', 0, E.L, 3.35, 3.5, .1)
    for w, t in ((W, (1.4, 5.6)), (E, (2.2, 5, 7.8))):
        for c in t: w.rect('piedra', c - .8, c + .8, .6 if c < 3 or w is E else 0, 2.95, .04); w.rect('sombra', c - .62, c + .62, .75 if c < 3 or w is E else 0, 2.8, .07); w.rect('vidrio', c - .42, c + .42, 4.0, 5.2, .05)
    # Espadaña en ángulo sobre la esquina suroriental
    def espadana(p, q, arco):
        for x, y in ((p, q), (q, p)):
            W = muro(x, y); L = W.L; n = 3; r = .34; z0, zi = 6.75, 7.35; k = 6 if cerca else 4; d = .22; w = (L - .2) / n
            W.plano('cal', [(0, 5.7), (L, 5.7), (L, z0), (0, z0)], d)
            for i in range(n):
                x0, x1 = .1 + w * i - (.1 if not i else 0), .1 + w * (i + 1) + (.1 if i == n - 1 else 0); c = .1 + w * (i + .5)
                W.plano('cal', [(x0, z0), (c - r, z0), (c - r, zi), (c - r, 8.0), (x0, 8.0)], d); W.plano('cal', [(c + r, z0), (x1, z0), (x1, 8.0), (c + r, 8.0), (c + r, zi)], d)
                A = [(c - r * math.cos(math.pi * j / k), zi + r * math.sin(math.pi * j / k)) for j in range(k + 1)]
                for e, f in zip(A, A[1:]): W.plano('cal', [e, f, (f[0], 8.0), (e[0], 8.0)], d); M.cara('cal', [W.g(e[0], d, e[1]), W.g(f[0], d, f[1]), W.g(f[0], -d, f[1]), W.g(e[0], -d, e[1])][::-1])
            W.plano('cal', [(0, 8.0), (L, 8.0), (L, 8.12), (0, 8.12)], d + .1)
        W = muro(p, q); L = W.L; W.bloque('cal', -.32, L + .32, 8.0, 8.2, .34, -.34)
        for s in (-1, 1): x = L / 2 + s * L * .2; W.bloque('cal', x - .22, x + .22, 8.2, 9.3, .2, -.2) if arco else None
        if arco: W.anillo('cal', L / 2, 9.3, L * .2 - .22, .44, .2); B = muro(q, p); B.anillo('cal', L / 2, 9.3, L * .2 - .22, .44, .2); W.bloque('cal', L / 2 - .12, L / 2 + .12, 9.3 + L * .2 + .18, 10.6, .12, -.12)
        for s in ((.05, L - .05) if arco else (L * .5, L)): x, y = W.g(s, 0, 0)[:2]; W.bloque('cal', s - .25, s + .25, 8.2, 8.7, .25, -.25); revolucion(M, 'cal', x, y, [(.34, 8.7), (.3, 8.85), (0, 9.5)], 6 if cerca else 4)
    espadana((a + .05, v0 + 5.0), (a + .05, v0 + .05), True); espadana((a + .3, v0 + .05), (a + 3.9, v0 + .05), False)

    # Caseta delantera
    casa(-41.0, -36.2, -3.3, 3.9, 2.45, 1.5, 1, 1, .6); W = muro((-41, 3.9), (-41, -3.3)); W.bloque('madera-verde', 2.9, 4.3, 0, 2.1, .06)
    for s in (2.5, 4.7): W.bloque('piedra', s - .17, s + .17, -1, 1.5, .4)
    S = muro((-41, -3.3), (-36.2, -3.3)); S.rect('sombra', 3.0, 4.2, .9, 2.0, .04)
    return M
