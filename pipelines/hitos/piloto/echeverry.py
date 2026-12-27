"""Palacio Echeverri, carrera 8 con calle 8. Planta: Catastro. Fachada oriental: contada en 'Palacio Echeverry 1' (Commons)."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, revolucion, cupula
from palacio_san_francisco import pared
from archivo_general import cuerpo
from casa_moneda import faldon, liston, reticula

PROCEDENCIA = ('MEDIDO: planta, patios y largo de 50,9 m sobre la carrera 8, Catastro Bogotá (601439, 601440, 601441, 601442, 601444, 601460). '
               'DEDUCIDO: composición de la fachada oriental (dos torres de esquina en chaflán, dos cuerpos con arco y doce ventanas), su reparto por perspectiva y sus alturas (cornisa 10,4 m, linterna 18,4 m, remate 20 m) en "Palacio Echeverry 1" (Commons). '
               'SUPUESTO: chaflán y torre del sur iguales a los del norte, vanos del primer piso que tapan los árboles, fachada de la calle 8, cuerpos y cubiertas de atrás; la reja de la calle no se modela.')
HUELLAS = [601439, 601440, 601441, 601442, 601444, 601460]
FOTOS = ['Palacio Echeverry 1.jpg']
ORIGEN = (-74.07783, 4.59648)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 20.0, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((226, 208, 164), .85, 0), 'piedra-ocre': ((208, 172, 112), .9, 0), 'piedra-oscura': ((104, 94, 78), .95, 0), 'piedra-rosa': ((172, 146, 130), .9, 0), 'pizarra': ((74, 74, 84), .7, 0), 'pizarra-cafe': ((112, 94, 78), .75, 0),
           'plomo': ((124, 132, 138), .55, .2), 'vidrio': ((44, 50, 58), .2, 0), 'madera-blanca': ((234, 234, 228), .6, 0), 'hierro': ((34, 34, 36), .5, .4)}
m = Marco(0, 0, -31); A, B = m(20.7, -25.9), m(19.6, 25.0); F0 = Muro(Malla('x'), A, B); L = F0.L; MID = L / 2
c3 = lambda s, d, z: (*F0.l.p(s, d), z)
P_, CH, LADO = 2.313, 1.84, 2.6                              # paso de ventanas, chaflán en planta y su frente
PAB = [MID - 4.15 * P_, MID + 4.15 * P_]
CEN = [MID + k * P_ for k in (-2.5, -1.5, -.5, .5, 1.5, 2.5)]
ALA = [[MID + e * k * P_ for k in (5.87, 6.87, 7.87)] for e in (-1, 1)]
TOR = [MID - 9.57 * P_, MID + 9.57 * P_]
CAMARAS = [(c3(L + 31, 37, 1.7), c3(34, 0, 9.0), 42), (c3(74, 52, 44), c3(25, -8, 5), 40), (c3(L + 7, 13, 1.7), c3(L - 5, -1, 9.4), 46)]
SOL = 78


def ventana(W, c, r, z0, zi, k, cerca, nx=4, nz=6, prof=.3):
    """Marco blanco y cuarterones, moldura ocre y clave."""
    top = zi + k * r
    if not cerca: W.rect('madera-blanca', c - .05, c + .05, z0, top - .05, -prof + .04); W.rect('madera-blanca', c - r, c + r, zi - .05, zi + .05, -prof + .05); return
    d = -prof
    for a, b in ((c - r, c - r + .08), (c + r - .08, c + r), (c - .055, c + .055)): W.rect('madera-blanca', a, b, z0, zi if a != c - .055 else top - .02, d + .06)
    W.rect('madera-blanca', c - r, c + r, zi - .06, zi + .05, d + .07); W.rect('madera-blanca', c - r, c + r, z0, z0 + .5, d + .05)
    for i in range(1, nx):
        if i * 2 != nx: s = c - r + 2 * r * i / nx; W.rect('madera-blanca', s - .02, s + .02, z0 + .5, zi, d + .04)
    for i in range(1, nz - 1): z = z0 + .5 + (zi - z0 - .5) * i / (nz - 1); W.rect('madera-blanca', c - r, c + r, z - .02, z + .02, d + .03)
    W.anillo('piedra-ocre', c, zi, r + .02, .27, .07, k=k * r / (r + .02) if k < 1 else 1)
    for x in (-1, 1): a, b = sorted((c + x * (r + .02), c + x * (r + .29))); liston(W, 'piedra-ocre', a, b, z0, zi, .07)
    t = top + .02; W.plano('piedra-rosa', [(c - .1, t), (c + .1, t), (c + .24, t + .3), (c + .16, t + .62), (c, t + .74), (c - .16, t + .62), (c - .24, t + .3)], .17); liston(W, 'piedra-rosa', c - .14, c + .14, t + .02, t + .6, .22)


def buhardilla(D, c, z0, cerca, e=1.0, f=.62):
    """Ventana de mansarda con frontón curvo. D: muro auxiliar metido en la mansarda; f, cuánto sale."""
    w, h, k = .56 * e, 1.5 * e, 'piedra-rosa'; S = D.seg
    if cerca: pared(D, k, c - w, c + w, z0, z0 + h, [(c, .3 * e, z0 + .08, z0 + .95 * e, 1)], .18, 'vidrio', d=f)
    else: D.rect(k, c - w, c + w, z0, z0 + h, f); D.vano('vidrio', c, z0 + .08, z0 + .95 * e, .3 * e, f + .03)
    M, g = D.M, D.g
    for x in (-1, 1): p = [g(c + x * w, 0, z0), g(c + x * w, f, z0), g(c + x * w, f, z0 + h), g(c + x * w, 0, z0 + h)]; M.cara(k, p[::-x])
    cerca and D.bloque(k, c - w - .1, c + w + .1, z0 + h, z0 + h + .12, f + .12); R = 1.05 * e; zc = z0 + h + .12 + .27 * e - R; t = math.asin((w + .1) / R); q = [(c + R * math.sin(t - 2 * t * i / 6), zc + R * math.cos(t - 2 * t * i / 6)) for i in range(7)]
    if not cerca: q = [q[0], q[2], q[4], q[6]]
    D.plano(k, q, f + .02)
    if cerca:
        D.anillo(k, c, zc, R - .1, .16, f + .16, math.pi / 2 - t, math.pi / 2 + t)
        D.rect('madera-blanca', c - .035, c + .035, z0 + .08, z0 + 1.22 * e, f - .13); D.rect('madera-blanca', c - .3 * e, c - .3 * e + .06, z0 + .08, z0 + .95 * e, f - .13); D.rect('madera-blanca', c + .3 * e - .06, c + .3 * e, z0 + .08, z0 + .95 * e, f - .13)
        for x in (-1, 1):                                    # volutas de los lados
            q = [(c + x * w, z0), (c + x * (w + .3 * e), z0), (c + x * (w + .27 * e), z0 + .28 * e), (c + x * (w + .1 * e), z0 + .5 * e), (c + x * w, z0 + .95 * e)]; D.plano(k, q[::x], f - .1); M.cara(k, [g(q[i][0], y, q[i][1]) for i, y in ((1, 0), (1, f - .1), (2, f - .1), (2, 0))][::-x])
    else:
        for a, b in zip(q, q[1:]): M.cara(k, [g(a[0], 0, a[1]), g(b[0], 0, b[1]), g(b[0], f + .02, b[1]), g(a[0], f + .02, a[1])])


def entablamento(W, s0, s1, cerca, huecos=()):
    """Arquitrabe, friso con tableros, cornisa oscura y antepecho; se corta donde pasan los arcos."""
    x = [s0] + [y for c in huecos for y in (c - 1.9, c + 1.9)] + [s1]
    for a, b in zip(x[::2], x[1::2]):
        W.bloque('piedra', a, b, 8.98, 9.1, .1); W.bloque('piedra-ocre', a, b, 9.55, 9.68, .13) if cerca else None
        if cerca: W.bloque('piedra', a, b, 9.95, 10.1, .2)
        W.bloque('piedra-oscura', a, b, 10.1, 10.42, .5 if cerca else .4)
        for i in range(int((b - a) / .75) if cerca else 0): s = a + (i + .5) * (b - a) / int((b - a) / .75); liston(W, 'piedra', s - .11, s + .11, 9.9, 10.1, .4, .2)
    W.rect('piedra', s0, s1, 10.0, 11.15, -.02); W.bloque('piedra', s0, s1, 11.05, 11.2, .08, -.35)


def baranda(W, s0, s1, cerca, d=.92, z=4.9):
    W.bloque('piedra-oscura', s0, s1, z - .24, z, d + .06); g = W.g
    for a, b in ((.05, .09), (.96, 1.02)): W.bloque('hierro', s0, s1, z + a, z + b, d, d - .04)
    n = max(1, round((s1 - s0) / 1.16)); t = (s1 - s0) / n
    if not cerca:
        for i in range(n): s = s0 + (i + .5) * t; W.rect('hierro', s - .05, s + .05, z + .09, z + .96, d - .02)
        return
    def aro(c, h, r, w=.022, a0=0., a1=2 * math.pi, k=6):
        for i in range(k): u, v = (a0 + (a1 - a0) * j / k for j in (i, i + 1)); W.plano('hierro', [(c + R * math.cos(y), h + R * math.sin(y)) for R, y in ((r, u), (r + w, u), (r + w, v), (r, v))], d - .02)
    for i in range(n):
        a = s0 + i * t; c = a + t / 2
        for s, w in ((a + .02, .02), (a + .12, .011), (a + t - .12, .011)): W.rect('hierro', s - w, s + w, z + .09, z + .96, d - .01)
        aro(c, z + .5, .13); aro(c - .24, z + .7, .13, a0=-1.6, a1=3.1, k=5); aro(c - .24, z + .3, .13, a0=0, a1=4.7, k=5); aro(c + .24, z + .7, .13, a0=-3.1, a1=1.6, k=5)


def torre(M, sc, S, cerca, caras):
    """Torre de esquina: ochavo de 6,28 m, mansarda, media naranja de pizarra, nervios de plomo y linterna."""
    x, y = F0.l.p(sc, -3.14); a = F0.l.p(0, 1); o = F0.l.p(0, 0); fi = math.atan2(a[1] - o[1], a[0] - o[0]); k = 1 / math.cos(math.pi / 8); n = 8; gi = fi + math.pi / 8
    R = lambda mat, p, m_=8: revolucion(M, mat, x, y, [(r * k, z) for r, z in p], m_, gi)
    R('piedra', [(3.12, 10.9), (3.12, 11.2), (2.9, 11.2)]); R('pizarra', [(2.92, 11.15), (2.72, 13.6)]); R('piedra-rosa', [(2.72, 13.55), (2.9, 13.62), (2.9, 13.76), (3.0, 13.8), (3.0, 13.92), (2.7, 13.96)])
    j = 6 if cerca else 4; D = [(.95 + 1.78 * math.cos(math.pi / 2 * i / j), 13.94 + 3.5 * math.sin(math.pi / 2 * i / j)) for i in range(j)] + [(.95, 17.44)]; R('pizarra-cafe', D)
    R('plomo', [(1.0, 17.3), (1.16, 17.4), (1.16, 17.52), (.95, 17.6), (.86, 18.0), (1.02, 18.12), (1.02, 18.26), (.3, 18.42)] if cerca else [(1.1, 17.4), (.9, 18.0), (1.0, 18.26), (.3, 18.42)])
    revolucion(M, 'plomo', x, y, [(.22, 18.38), (.1, 18.6), (.22, 18.82), (.24, 18.95), (.08, 19.15), (.12, 19.3), (.03, 19.4), (.02, 20.0)] if cerca else [(.24, 18.4), (.03, 20.0)], 8 if cerca else 3)
    for i in range(8):
        t = gi + math.pi / 4 * i; q = lambda r, z: (x + r * k * math.cos(t), y + r * k * math.sin(t), z)
        cerca and barra(M, 'piedra-rosa', q(2.91, 11.2), q(2.73, 13.6), .1, 4)
        for a, b in zip(D[:-1:1 if cerca else 2], D[1::1 if cerca else 2]) if cerca else ((D[0], D[2]), (D[2], D[4])): (cerca or i % 2) and barra(M, 'plomo', q(*a), q(*b), .1, 3)
        if cerca and sc > 9:                                 # rollos al pie de los nervios y guirnaldas de la linterna
            for w in (-.24, .24): b = (-math.sin(t) * w, math.cos(t) * w); p = q(2.66, 14.12); revolucion(M, 'plomo', p[0] + b[0], p[1] + b[1], [(.14, 13.95), (.17, 14.12), (0, 14.28)], 6)
    for i, e in caras:                                       # buhardillas en las caras a la calle
        p, q = [(x + 2.3 * k * math.cos(gi + math.pi / 4 * (i + j)), y + 2.3 * k * math.sin(gi + math.pi / 4 * (i + j))) for j in (-1, 0)]
        W = Muro(M, p, q, S); buhardilla(W, W.L / 2, 11.22, cerca, e, .72)


def hacer(cerca=True):
    M = Malla('echeverry'); S = 8 if cerca else 3; F = Muro(M, A, B, S); b = F.bloque; N = Muro(M, F.l.p(L - CH, 0), F.l.p(L, -CH), S); U = Muro(M, F.l.p(0, -CH), F.l.p(CH, 0), S); J = 'piedra-oscura' if cerca else None
    # Piso bajo almohadillado
    todos = [(s, .48, 1.0, 3.0, 0) for s in CEN] + [(ALA[0][0], .4, 1.1, 2.7, 0), (ALA[0][1], .48, 1.0, 3.0, 0), (ALA[0][2], .48, 1.0, 3.0, 0), (ALA[1][0], .48, 1.0, 3.0, 0), (ALA[1][2], .34, 1.1, 2.6, 0)]
    puertas = [(PAB[0], .85, 0, 2.9, .55), (PAB[1], .85, 0, 2.9, .55), (ALA[1][1], .8, 0, 2.9, .55), (TOR[0], .5, 0, 3.1, 0), (TOR[1], .5, 0, 3.1, 0)]
    cortes = sorted([(v, 'vidrio') for v in todos] + [(v, 'madera-blanca') for v in puertas]); lim = [CH] + [(p[0][0] + q[0][0]) / 2 for p, q in zip(cortes, cortes[1:])] + [L - CH]
    for (v, k), s0, s1 in zip(cortes, lim, lim[1:]): pared(F, 'piedra', s0, s1, -3, 4.68, [v], .4, k)
    for W in (N, U): pared(W, 'piedra', 0, W.L, -3, 4.68, [(LADO / 2, .72, .9, 3.2, 0)], .3, 'madera-blanca')
    if cerca:
        for W, V in ((F, todos + puertas), (N, [(LADO / 2, .72, .9, 3.2, 0)]), (U, [(LADO / 2, .72, .9, 3.2, 0)])):
            s0, s1 = (CH, L - CH) if W is F else (0, W.L)
            for z in [.62 * i for i in range(1, 7)]:         # estrías
                x = s0
                for c, r, zb, zi, k in sorted(V):
                    if zb - .05 < z < zi + r * k + .05: W.rect('piedra-oscura', x, c - r, z, z + .04, .012); x = c + r
                W.rect('piedra-oscura', x, s1, z, z + .04, .012)
            for c, r, zb, zi, k in V:
                t = zi + r * k; W.plano('piedra-ocre', [(c - .13, t), (c + .13, t), (c + .22, t + .62), (c - .22, t + .62)], .1); W.plano('piedra', [(c + .16, t), (c + .36, t), (c + .56, t + .62), (c + .26, t + .62)], .06); W.plano('piedra', [(c - .36, t), (c - .16, t), (c - .26, t + .62), (c - .56, t + .62)], .06)
        for c, r, zb, zi, k in puertas:
            F.rect('hierro', c - .02, c + .02, 0, zi, -.37); F.rect('piedra', c - r, c + r, 2.5, 2.6, -.36)
            for x in (-1, 1): F.rect('vidrio', *sorted((c + x * .12, c + x * (r - .14))), 1.3 if r < .6 else 2.65, 2.85, -.37)
        for v in todos: F.rect('madera-blanca', v[0] - .04, v[0] + .04, v[2], v[3], -.36); F.rect('madera-blanca', v[0] - v[1], v[0] + v[1], 2.2, 2.28, -.35)
    # Piso noble
    r, z0, zi = .52, 5.0, 7.95; nob = CEN + ALA[0] + ALA[1] + TOR; x = [CH, PAB[0] - 2.3, PAB[0] + 2.3, PAB[1] - 2.3, PAB[1] + 2.3, L - CH]
    for i in (0, 2, 4): pared(F, 'piedra', x[i], x[i + 1], 4.68, 10.0, [(s, r, z0, zi, .9) for s in sorted(nob) if x[i] < s < x[i + 1]], .3)
    for s in nob: ventana(F, s, r, z0, zi, .9, cerca)
    for W in (N, U): pared(W, 'piedra', 0, W.L, 4.68, 10.0, [(LADO / 2, .72, z0, zi, .62)], .3); ventana(W, LADO / 2, .72, z0, zi, .62, cerca); entablamento(W, 0, W.L, cerca)
    entablamento(F, CH, L - CH, cerca, PAB)
    for c in PAB:                                            # cuerpos con arco, pilastras de fajas y concha
        pared(F, 'piedra', c - 2.3, c + 2.3, 4.68, 8.62, [(c, .66, z0, 8.2, 0)], .4); F.rect('madera-blanca', c - .05, c + .05, z0, 8.2, -.33); F.rect('madera-blanca', c - .66, c + .66, 7.4, 7.5, -.32)
        pared(F, 'piedra', c - 2.3, c + 2.3, 8.62, 10.0, [(c, 1.0, 8.66, 8.8, 1)], .22, 'piedra-ocre'); t = math.asin(.5 / 1.9); F.plano('piedra', [(c + 1.9 * math.cos(t + (math.pi - 2 * t) * i / 10), 9.5 + 1.9 * math.sin(t + (math.pi - 2 * t) * i / 10)) for i in range(11)], .06)
        for q0, w, d, k in ((1.5, .42, .56, 'piedra-oscura'), (1.32, .18, .3, 'piedra')) if cerca else ((1.5, .42, .56, 'piedra-oscura'),): F.seg = 14 if cerca else 6; F.anillo(k, c, 9.5, q0, w, d); F.seg = S
        for e in (-1, 1): b('piedra-oscura', *sorted((c + e * 1.48, c + e * 1.95)), 9.2, 9.5, .56)
        for e in (-1, 1):
            q = sorted((c + e * 1.15, c + e * 2.1)); b('piedra', *q, 4.9, 9.0, .22); b('piedra-ocre', q[0] - .05, q[1] + .05, 8.85, 9.02, .3)
            for i in range(8 if cerca else 0): F.rect('piedra-oscura', *q, 5.3 + i * .44, 5.35 + i * .44, .235)
        if cerca:
            for i in range(1, 7): F.rect('madera-blanca', c - .66, c + .66, z0 + i * .35, z0 + i * .35 + .035, -.34)
            for s in (-.62, -.33, .33, .62): F.rect('madera-blanca', c + s - .03, c + s + .03, z0, 8.2, -.33)
            F.anillo('piedra', c, 8.8, 1.0, .16, .1)
            for i in range(9):                                # gajos de la concha
                a = math.pi * (i + .5) / 9; p = lambda R, y: (c + R * math.cos(y), 8.72 + R * math.sin(y)); F.plano('piedra', [p(.3, a - .1), p(.92, a - .12), p(.98, a), p(.92, a + .12), p(.3, a + .1)], -.1)
            F.plano('piedra-rosa', [(c - .75, 8.66), (c + .75, 8.66), (c + .2, 8.98), (c, 9.25), (c - .2, 8.98)], .05); b('piedra-ocre', c - .85, c + .85, 8.3, 8.42, .12)
    for s in (MID - 8.6 * P_, MID + 8.6 * P_):               # pilastra que separa la torre
        b('piedra', s - .5, s + .5, 4.9, 8.98, .12)
        for i in range(8 if cerca else 0): F.rect('piedra-oscura', s - .5, s + .5, 5.3 + i * .44, 5.35 + i * .44, .135)
    if cerca:                                                # ménsulas bajo el balcón y cartelas de la torre
        for W, ss in ((F, sorted([(p + q) / 2 for p, q in zip(sorted(nob + PAB), sorted(nob + PAB)[1:])])), (N, [.12, LADO - .12]), (U, [.12, LADO - .12])):
            for s in ss: W.bloque('piedra', s - .17, s + .17, 4.4, 4.66, .75); W.bloque('piedra', s - .14, s + .14, 4.12, 4.4, .42); W.plano('piedra-rosa', [(s - .14, 4.12), (s - .14, 3.8), (s, 3.6), (s + .14, 3.8), (s + .14, 4.12)], .09)
        for W in (N, U):
            for s in (.2, LADO - .2): W.bloque('piedra-rosa', s - .3, s + .3, 9.1, 9.5, .2); W.plano('piedra-rosa', [(s - .26, 9.1), (s - .2, 8.7), (s, 8.35), (s + .2, 8.7), (s + .26, 9.1)], .12)
    baranda(F, CH - .4, L - CH + .4, cerca); baranda(N, -.4, N.L, cerca); baranda(U, 0, U.L + .4, cerca)
    for W, s in ((N, N.L), (U, 0)): [W.bloque('hierro', s - .02, s + .02, 4.9 + z, 4.94 + z, .9, 0) for z in (.05, .95)]; [W.bloque('hierro', s - .012, s + .012, 4.95, 5.86, d, d - .024) for d in ((.15, .35, .55, .75) if cerca else ())]
    # Mansarda, buhardillas y cubierta de plomo del cuerpo delantero
    s0, s1 = 5.0, L - 5.0; D = Muro(M, F.l.p(0, -1.0), F.l.p(L, -1.0), S); g = F.g
    M.cara('pizarra', [g(s0, -.35, 11.15), g(s1, -.35, 11.15), g(s1, -.8, 13.4), g(s0, -.8, 13.4)]); b('piedra-rosa', s0, s1, 13.38, 13.52, -.62, -1.0)
    M.cara('plomo', [g(s0, -.6, 13.53), g(s1, -.6, 13.53), g(s1, -5.0, 15.0), g(s0, -5.0, 15.0)]); M.cara('plomo', [g(s1, -10.1, 13.3), g(s0, -10.1, 13.3), g(s0, -5.0, 15.0), g(s1, -5.0, 15.0)]); b('piedra-ocre', s0, s1, 14.97, 15.1, -4.9, -5.1)
    for i in range(int((s1 - s0) / .85) if cerca else 0): s = s0 + .4 + i * .85; barra(M, 'plomo', g(s, -.62, 13.55), g(s, -5.0, 15.02), .035, 3)
    for e in (s0, s1): p = [g(e, -.35, 11.0), g(e, -.8, 13.4), g(e, -5.0, 15.0), g(e, -10.1, 13.3), g(e, -10.1, 11.0)]; M.cara('pizarra', p if e == s0 else p[::-1])
    for s in CEN + ALA[0] + ALA[1]: buhardilla(D, s, 11.22, cerca)
    for c in PAB:
        h, z1 = 1.95, 15.3; q = lambda k, d0, d1, z: [g(c - h + k, d0, z), g(c + h - k, d0, z), g(c + h - k, d1, z), g(c - h + k, d1, z)]; a, t = q(0, -.1, -5.0, 11.15), q(.5, -1.05, -4.4, z1)
        for i in range(4): j = (i + 1) % 4; M.cara('pizarra', [a[i], a[j], t[j], t[i]]); i < 4 and barra(M, 'piedra-rosa', a[i], t[i], .09, 4 if cerca else 3)
        b('piedra-rosa', c - 1.6, c + 1.6, z1 - .05, z1 + .18, -.9, -4.55); e, w = q(.42, -.97, -4.48, z1 + .19), g(c, -2.7, z1 + 1.0)
        for i in range(4): M.cara('plomo', [e[i], e[(i + 1) % 4], w]); cerca and barra(M, 'plomo', e[i], w, .045, 4)
        u, v = F.l.p(c, -2.7); revolucion(M, 'plomo', u, v, [(.14, z1 + .85), (.14, z1 + 1.25), (0, z1 + 1.3)], 6 if cerca else 3)
        W = Muro(M, F.l.p(0, -1.1), F.l.p(L, -1.1), S); buhardilla(W, c, 11.75, cerca, 1.05, 1.0)
    torre(M, L - 3.14, S, cerca, ((0, 1.0), (1, 1.25))); torre(M, 3.14, S, cerca, ((0, 1.0), (7, 1.25)))
    # Costados y espalda del cuerpo delantero; cuerpos de atrás con sus patios
    for a, c in (((L, -CH), (L, -10.1)), ((L, -10.1), (0, -10.1)), ((0, -10.1), (0, -CH))):
        W = Muro(M, F.l.p(*a), F.l.p(*c), S); W.rect('piedra', 0, W.L, -3, 11.15, 0)
        if a[0] == c[0]: W.bloque('piedra-oscura', 0, W.L, 10.1, 10.42, .4); W.rect('plomo', 0, W.L, 11.15, 11.2, 0)
        if a[0] == 0:
            for s in (2.4, 5.4): W.vano('vidrio', s, z0, zi, r, .03, .9); W.rect('vidrio', s - .48, s + .48, 1, 3, .03); cerca and [W.anillo('piedra-ocre', s, zi, r + .02, .25, .07, k=.9), [liston(W, 'piedra-ocre', *sorted((s + x * .54, s + x * .79)), z0, zi, .07) for x in (-1, 1)]]
    for q in ([(0, -CH), (L, -CH), (L, -10.1), (0, -10.1)], [(CH, 0), (L - CH, 0), (L, -CH), (0, -CH)]): M.cara('plomo', [g(s, d, 11.05 if d or q[0][0] else 11.05) for s, d in q])
    R = [(10.9, -26.1), (10.9, -19.2), (4.1, -19.2), (4.1, -7.1), (10.9, -7.1), (10.9, 6), (3.9, 6), (3.9, 16.5), (-4.2, 16.5), (-4.2, 20.3), (10.9, 20.3), (10.9, 25.2), (-4.4, 25.5), (-15.9, 25.8), (-15.2, -12.7), (-10.3, -12.7), (-10.3, -19.4), (-14.8, -19.5), (-14.7, -26.2)]
    cuerpo(M, 'piedra', [m(*p) for p in R], -3, 10.7, {}, [[m(*p) for p in ((-9.4, -6.6), (-5.3, -6.6), (-5.3, 5.3), (-9.4, 5.3))]], 'plomo', .5)
    W = Muro(M, m(*R[-1]), m(*R[0]), S); W.bloque('piedra-oscura', 0, W.L, 10.0, 10.3, .35); W.bloque('piedra', 0, W.L, 4.6, 4.85, .15)
    for i in range(9): s = (i + .5) * W.L / 9; W.vano('vidrio', s, z0, 7.6, r, .03, .9); W.rect('vidrio', s - .48, s + .48, 1, 3, .03); cerca and [W.anillo('piedra-ocre', s, 7.6, r + .02, .25, .07, k=.9), [liston(W, 'piedra-ocre', *sorted((s + x * .54, s + x * .79)), z0, 7.6, .07) for x in (-1, 1)]]
    return M
