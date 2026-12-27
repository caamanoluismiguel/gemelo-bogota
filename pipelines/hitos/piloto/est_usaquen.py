"""Estación de Usaquén, Ferrocarril del Nordeste. Planta: Catastro. Alzados y techos: fotos de Commons."""
import math
from piezas import Malla, Marco, Muro as MuroP, barra as barraP

PROCEDENCIA = ('MEDIDO: planta de la estación y de las dos casetas vecinas, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas, techos, puertas, ventanas, marquesinas y esquinas dentadas por proporción en «Ferrocarril de la Sabana, Estación Usaquén 03» (costado de la vía) y «Usaquen station» (culata sur), con el largo de Catastro como escala (error cercano a 0,3 m). '
               'SUPUESTO: vanos bajo la marquesina de los andenes, iguales a los de la calle; caseta menor simplificada.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 9.1, 'altura_tipo': 'deducida'}
HUELLAS = [122737, 122738, 122739, 122740]
FOTOS = ['File:Ferrocarril de la Sabana, Estación Usaquén, Bogotá, Colombia 03.JPG', 'File:Usaquen station.JPG', 'File:Ferrocarril de la Sabana, Estación Usaquén, Bogotá, Colombia 06.JPG', 'File:FF. Usaquén, vista sur.JPG']
ORIGEN = (-74.03781, 4.69076)
COLORES = {'cal': ((236, 233, 222), .95, 0), 'cal-verde': ((20, 104, 80), .85, 0), 'madera-verde': ((24, 66, 52), .8, 0), 'madera-hoja': ((22, 40, 36), .6, 0), 'vidrio-oscuro': ((40, 50, 54), .25, 0),
           'teja': ((178, 100, 70), .95, 0), 'teja-oscura': ((128, 70, 52), .95, 0), 'piedra-anden': ((160, 154, 144), .95, 0)}
m = Marco(0, 0, 29.4)                                   # u a lo largo de la vía, v hacia los rieles (noroccidente)
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-4.5, -26, 1.7), c3(-2.6, -4.5, 4.3), 34), (c3(26, -34, 24), c3(1, -1, 3), 36), (c3(-27, -10, 1.7), c3(-8, -1.4, 4.3), 34)]
SOL = -20
V0, V1 = -4.5, 2.0


def hacer(cerca=True):
    M = Malla('est-usaquen')

    class Muro(MuroP):
        def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):   # de lejos el relieve menor queda en una sola cara
            if cerca: super().bloque(mat, s0, s1, z0, z1, d, d0)
            else: self.rect(mat, s0, s1, z0, z1, d)

    def barra(M, mat, p, q, r):
        if cerca or r > .1: barraP(M, mat, p, q, r, 4 if cerca else 3)

    def agua(p):
        """Faldón de teja en (u, v, z), con espesor y canales en la dirección de la pendiente."""
        a, b, c = p[:3]
        nx, ny, nz = ((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]), (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]), (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        if nz < 0: p = p[::-1]; nx, ny = -nx, -ny
        M.cara('teja', [c3(*q) for q in p]); M.cara('madera-verde', [c3(x, y, z - .14) for x, y, z in p[::-1]])
        for q, r in zip(p, p[1:] + p[:1]): M.cara('teja-oscura', [c3(q[0], q[1], q[2] - .14), c3(r[0], r[1], r[2] - .14), c3(*r), c3(*q)])
        L = math.hypot(nx, ny)
        if not cerca or L < 1e-6: return
        ex, ey = -ny / L, nx / L; T = [q[0] * ex + q[1] * ey for q in p]; t = min(T) + .12

        def corte(t):
            r = []
            for i in range(len(p)):
                j = (i + 1) % len(p)
                if (T[i] - t) * (T[j] - t) < 0: k = (t - T[i]) / (T[j] - T[i]); r.append(tuple(p[i][n] + (p[j][n] - p[i][n]) * k for n in range(3)))
            return sorted(r, key=lambda q: q[2])
        while t < max(T) - .12:
            A, B = corte(t), corte(t + .11)
            if len(A) == 2 == len(B):
                f = [A[0], B[0], B[1], A[1]]; w = (f[1][0] - f[0][0]) * (f[2][1] - f[0][1]) - (f[1][1] - f[0][1]) * (f[2][0] - f[0][0])
                M.cara('teja-oscura', [c3(x, y, z + .035) for x, y, z in (f if w > 0 else f[::-1])])
            t += .3

    def cuerpo(u0, u1, v0, v1, z, h, eje='u'):
        """Muros con culatas."""
        c = (v0 + v1) / 2 if eje == 'u' else (u0 + u1) / 2
        Q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        for i in range(4):
            a, b = Q[i], Q[(i + 1) % 4]; p = [c3(*a, -3), c3(*b, -3), c3(*b, z), c3(*a, z)]
            if (i % 2 == 1) == (eje == 'u'): p.insert(3, c3(*((a[0], c) if eje == 'u' else (c, a[1])), z + h))
            M.cara('cal', p)

    def esquina(W, z1, z0=.75, s=(0, 1)):
        """Sillares dentados pintados de verde en los extremos del muro."""
        n = max(2, round((z1 - z0) / (.46 if cerca else .8))); h = (z1 - z0) / n
        for k in s:
            for i in range(n):
                w = .72 if i % 2 else .42; a, b = (-.05, w) if k == 0 else (W.L - w, W.L + .05)
                W.bloque('cal-verde', a, b, z0 + h * i, z0 + h * (i + 1), .05)

    def vano(W, c, z0, z1, w=.55, puerta=False):
        W.rect('madera-hoja' if puerta else 'vidrio-oscuro', c - w, c + w, z0, z1, .02)
        for a, b in ((c - w - .17, c - w), (c + w, c + w + .17)): W.bloque('cal-verde', a, b, z0, z1, .08)
        W.bloque('cal-verde', c - w - .17, c + w + .17, z1, z1 + .2, .08)
        for s in (-1, 1): W.bloque('cal-verde', c + s * (w + .26) - .09, c + s * (w + .26) + .09, z1 - .55, z1 + .06, .07)
        cerca and W.bloque('cal-verde', c - .1, c + .1, z1 + .2, z1 + .33, .1)
        if not puerta: W.bloque('cal-verde', c - w - .28, c + w + .28, z0 - .15, z0, .14)
        if cerca:
            W.bloque('madera-verde', c - .035, c + .035, z0, z1, .05)
            n = 5 if not puerta else 3
            for i in range(1, n): W.rect('madera-verde', c - w, c + w, z0 + (z1 - z0) * i / n - .025, z0 + (z1 - z0) * i / n + .025, .04)
            for s in (-.5, .5): W.rect('madera-verde', c + s * w - .02, c + s * w + .02, z0, z1, .035)

    zocalo = lambda W, z=.6: W.bloque('cal-verde', -.06, W.L + .06, -3, z, .06)
    muro = lambda a, b: Muro(M, m(*a), m(*b))
    # Cuerpo de dos pisos (u -5 a 6) y cuerpo de un piso al sur
    Z, HC, ZB, HB = 7.35, 1.6, 3.15, 1.25; c = (V0 + V1) / 2; o = .5; k = HC / 3.25; q = HB / 3.25
    cuerpo(-5.05, 5.95, V0, V1, Z, HC); cuerpo(-11.75, -5.05, V0, V1, ZB, HB)
    U0, U1, um = -5.6, 6.5, .45; ap = .12              # cumbrera a 9,1 m; frontoncito central a cada lado
    zc = Z + HC + ap
    for s in (-1, 1):
        e = c + s * (3.25 + o); ze = Z + ap - o * k; g = 2.15; vv = c
        agua([(U0, e, ze), (um - g, e, ze), (um, vv, zc), (U0, vv, zc)]); agua([(um + g, e, ze), (U1, e, ze), (U1, vv, zc), (um, vv, zc)])
        agua([(um - g, e, ze), (um, e, zc), (um, vv, zc)]); agua([(um, e, zc), (um + g, e, ze), (um, vv, zc)])
        W = muro((-5.05, V0), (5.95, V0)) if s < 0 else muro((5.95, V1), (-5.05, V1)); f = um + 5.05 if s < 0 else 5.95 - um
        W.plano('cal', [(f - g + .1, Z - .3), (f + g - .1, Z - .3), (f, zc - .2)], .035)
        for a, b in (((U0, ze), (um - g, ze)), ((um - g, ze), (um, zc)), ((um, zc), (um + g, ze)), ((um + g, ze), (U1, ze))):
            barra(M, 'madera-verde', c3(a[0], e - s * .06, a[1] - .24), c3(b[0], e - s * .06, b[1] - .24), .12)
    for u in (U0, U1):
        for s in (-1, 1): barra(M, 'madera-verde', c3(u, c + s * 3.75, Z + ap - o * k - .24), c3(u, c, zc - .24), .13)
    cb = -12.2; z0 = ZB + .1; ze = z0 - o * q
    for s in (-1, 1):
        agua([(cb, c + s * (3.25 + o), ze), (-5.05, c + s * (3.25 + o), ze), (-5.05, c, z0 + HB), (cb, c, z0 + HB)])
        barra(M, 'madera-verde', c3(cb, c + s * 3.75, ze - .2), c3(cb, c, z0 + HB - .2), .12); barra(M, 'madera-verde', c3(cb, c + s * 3.7, ze - .22), c3(-5.3, c + s * 3.7, ze - .22), .09)

    for s in (-1, 1):                                   # costados largos: calle y andén
        W = muro((-5.05, V0), (5.95, V0)) if s < 0 else muro((5.95, V1), (-5.05, V1)); x = lambda t: t if s < 0 else W.L - t
        zocalo(W); esquina(W, Z - .25)
        for t, a, b in ((1.8, 4.85, 6.85), (5.4, 4.95, 7.15), (8.95, 4.85, 6.85)): vano(W, x(t), a, b)
        vano(W, x(1.9), .05, 2.6, .58, True); vano(W, x(5.4), .95, 2.6, .55); vano(W, x(8.9), .05, 2.6, .75, True)
        for a, b in ((.7, 1.1), (2.65, 4.6), (6.2, 7.95), (9.85, 10.3)): W.bloque('cal-verde', *sorted((x(a), x(b))), 1.75, 1.95, .05)
        W.bloque('cal-verde', x(5.4) - 1.75, x(5.4) + 1.75, 4.05, 4.75, .12); W.rect('cal', x(5.4) - 1.45, x(5.4) + 1.45, 4.2, 4.62, .15)
        for d in (-1.7, 1.7): W.bloque('cal-verde', x(5.4) + d - .15, x(5.4) + d + .15, 4.05, 5.0, .16)
        # Marquesina a tres aguas sobre ménsulas de madera
        v = V0 if s < 0 else V1; e = v + s * 2.3; A, B, C, D = (-5.9, e, 2.85), (6.6, e, 2.85), (5.4, v, 4.02), (-4.6, v, 4.02)
        agua([A, B, C, D]); agua([A, D, (-5.9, v, 2.85)]); agua([B, (6.6, v, 2.85), C])
        barra(M, 'madera-verde', c3(-5.8, e - s * .1, 2.62), c3(6.5, e - s * .1, 2.62), .09)
        for u in (-4.9, -1.6, 1.9, 5.8): barra(M, 'madera-verde', c3(u, v, 1.5), c3(u, e - s * .3, 2.6), .07); barra(M, 'madera-verde', c3(u, v, 2.62), c3(u, e - s * .1, 2.62), .07)
        W = muro((-11.75, V0), (-5.05, V0)) if s < 0 else muro((-5.05, V1), (-11.75, V1)); zocalo(W); esquina(W, ZB - .15); vano(W, W.L / 2, .05, 2.6, .65, True)
        for a, b in ((.6, W.L / 2 - .85), (W.L / 2 + .85, W.L - .6)): W.bloque('cal-verde', a, b, 1.75, 1.95, .05)
    W = muro((-11.75, V1), (-11.75, V0)); zocalo(W, .7); esquina(W, ZB - .1); vano(W, 3.25, 1.0, 2.55, .65)
    for a, b in ((.6, 2.4), (4.1, 5.9)): W.bloque('cal-verde', a, b, 1.75, 1.95, .05)
    W = muro((-5.05, V1), (-5.05, V0)); esquina(W, Z - .2, 3.6); vano(W, 3.25, 5.0, 6.85)
    W = muro((5.95, V0), (5.95, V1)); zocalo(W); esquina(W, Z - .2); vano(W, 3.25, 5.0, 6.85); vano(W, 3.25, 1.0, 2.6)
    for a, b in ((.6, 2.4), (4.1, 5.9)): W.bloque('cal-verde', a, b, 1.75, 1.95, .05)
    M.prisma('piedra-anden', m.rect(-13.2, 7.6, V0 - 2.6, V1 + 2.6), -3, .05)
    # Casetas del norte
    for u0, u1, v0, v1, z, h in ((14.35, 18.05, -2.25, 2.75, 2.35, .95), (9.1, 11.5, -1.2, .6, 2.1, .5)):
        cuerpo(u0, u1, v0, v1, z, h, 'v'); c = (u0 + u1) / 2; r = (u1 - u0) / 2; k = h / r
        for s in (-1, 1): agua([(c + s * (r + .4), v0 - .4, z + .08 - .4 * k), (c + s * (r + .4), v1 + .4, z + .08 - .4 * k), (c, v1 + .4, z + h + .08), (c, v0 - .4, z + h + .08)])
        for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0))): zocalo(muro(a, b), .4)
        W = muro((u1, v1), (u0, v1)); vano(W, W.L / 2, .05, 1.95, min(.6, r * .5), True)
    return M
