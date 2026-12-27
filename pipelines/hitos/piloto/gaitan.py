"""Teatro Jorge Eliécer Gaitán. Planta: Catastro. Fachada: alzado fotográfico de la ficha de inventario del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco, muros, limpia, revolucion

PROCEDENCIA = ('MEDIDO: planta del teatro, con la curva del vestíbulo, Catastro Bogotá (609715, 609722, 609728, 609730); frente de 39 m, ficha 003102009020 del IDPC (sisbic.idpc.gov.co). '
               'DEDUCIDO: alturas, cuatro aletas, cinco calles de relieves, ventanas y marquesina, por proporción con el frente de 39 m en el alzado de esa ficha; alto de la sala, de su corte longitudinal. '
               'SUPUESTO: los bajorrelieves de Bernardo Vieco van como textura rugosa, sin copiar las figuras; muros laterales y cubierta lisos; vuelo de la marquesina.')
HUELLAS = [609722, 609728, 609715, 609730]
FOTOS = ['Ficha de inventario IDPC 003102009020 (referencia, no Commons)']
ORIGEN = (-74.07077, 4.60872)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 23.4, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((214, 202, 170), .9, 0), 'piedra-relieve': ((192, 176, 138), .95, 0), 'piedra-junta': ((168, 154, 122), .95, 0), 'marmol': ((176, 156, 130), .5, 0),
           'bronce': ((82, 74, 64), .4, .5), 'dorado': ((196, 160, 82), .4, .5), 'vidrio': ((150, 164, 168), .3, .1), 'vidrio-oscuro': ((38, 40, 42), .2, .1),
           'madera': ((116, 58, 34), .5, 0), 'cal': ((232, 230, 222), .9, 0)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gaitan-huella.json')))['piezas']}
m = Marco(8.85, -22.62, 74.23)                     # u de sur a norte por la carrera Séptima; v hacia adentro
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(6, -25, 1.7), cam(20.5, 0, 10.2), 20), (cam(-22, -48, 46), cam(20, 18, 8), 32), (cam(3, -13, 1.7), cam(16, 0, 6.5), 22)]
SOL = 120
E = .0291                                          # metros por píxel del alzado
X, Z = lambda x: (x - 126) * E, lambda y: (768 - y) * E


def hacer(cerca=True):
    M = Malla('gaitan'); F = Muro(M, m(0, 0), m(39, 0)); g = F.g

    def laja(mat, pts, d0, d1):
        """Placa con contorno antihorario en el plano de la fachada."""
        F.plano(mat, pts, d1); F.plano(mat, pts[::-1], d0)
        for (a, b), (c, e) in zip(pts, pts[1:] + pts[:1]): M.cara(mat, [g(a, d1, b), g(a, d0, b), g(c, d0, e), g(c, d1, e)])

    def rugoso(s0, s1, z0, z1, d, amp, nx, nz, redondo=False):
        """Bajorrelieve: superficie quebrada, sin figuras."""
        def q(i, j):
            x, y = i / nx, j / nz
            if redondo:
                r, t = x, 2 * math.pi * y; c, h, R = (s0 + s1) / 2, (z0 + z1) / 2, (s1 - s0) / 2
                return g(c + R * r * math.cos(t) * (.9 + .1 * (j % 2)), d + amp * (1 - r * r) * (.6 + .4 * ((i * 7 + j % nz * 5) % 3) / 2), h + R * r * math.sin(t) * (.9 + .1 * (j % 2)))
            borde = i in (0, nx) or j in (0, nz)
            return g(s0 + (s1 - s0) * x, d + (0 if borde else amp * (((i * 13 + j * 7 + i * j * 5) % 11) / 10)), z0 + (z1 - z0) * y)
        for i in range(nx):
            for j in range(nz):
                f = [q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)]
                if redondo and i == 0: f = f[:3]
                M.cara('piedra-relieve', f)

    y0 = Z(640)
    # Volúmenes: frente, sala y escena
    for u0, u1, h in ((0, X(268), Z(172)), (X(1330), 39, Z(175))):
        M.prisma('piedra', m.rect(u0, u1, .01, 9.6), Z(640), h - .4, 'cal'); M.prisma('piedra', m.rect(u0, u1, .15, .75), h - .5, h)
        M.prisma('piedra', m.rect(u0 + .3, u1 - .3, .4, 1.4), h, h + .35)
    M.prisma('piedra', m.rect(X(268), X(1330), .62, 9.6), Z(600), 20.0, 'cal')
    M.prisma('piedra', m.rect(0, 39, 6.3, 9.6), -3, Z(600))
    for k in (609728, 609722): M.prisma('cal', limpia(P[k]), -3, 23.4 if k == 609728 else 23.35, 'cal')
    M.prisma('cal', limpia(P[609730]), -3, 22.4, 'cal')
    for W in muros(M, limpia(P[609728]), minimo=12) if cerca else ():
        for i in range(int(W.L // 5) + 1): W.bloque('cal', min(i * 5, W.L - .5), min(i * 5, W.L - .5) + .5, -3, 23.0, .22)

    # Dos torres lisas con sus nervios
    for a, b, c in ((268, 457, 362), (1117, 1330, 1226)):
        h = Z(48 if a < 500 else 42); F.bloque('piedra', X(a), X(b), y0, h, 0, -.9)
        for x in (-10, 0, 10): F.bloque('piedra', X(c + x) - .1, X(c + x) + .1, Z(490), h - .02 + (.12 if x == 0 else 0), .16 if x else .24)
        if cerca:
            for i in range(1, 22):
                z = Z(490) + i * .58
                if z < h: [F.rect('piedra-junta', X(p), X(q), z - .015, z + .015, .02) for p, q in ((a, c - 14), (c + 14, b))]
            x = X(306 if a < 500 else 1283); F.rect('vidrio-oscuro', x - .3, x + .3, Z(460), Z(420), .03)
            for i in range(4): F.rect('piedra', x - .3 + i * .18, x - .24 + i * .18, Z(460), Z(420), .05); F.rect('piedra', x - .3, x + .3, Z(460) + i * .36, Z(460) + i * .36 + .07, .06)
        F.bloque('piedra', X(a) + .02, X(b) - .02, h - .3, h - .12, .07)
    # Cinco calles de relieves entre cuatro aletas escalonadas
    calles = ((457, 530), (615, 690), (762, 828), (893, 965), (1042, 1117))
    for a, b in calles:
        a, b = X(a), X(b); F.rect('piedra', a, b, Z(490), Z(80), -.6)
        F.bloque('piedra', a, b, Z(92), Z(76), -.35, -.9); F.bloque('piedra', a, b, Z(375), Z(367), -.3, -.6); F.bloque('piedra', a, b, Z(470), Z(459), -.25, -.6)
        F.rect('vidrio', a + .08, b - .08, Z(458), Z(376), -.55)
        if cerca:
            rugoso(a + .1, b - .1, Z(145), Z(95), -.58, .34, 3, 12, True)
            for q0, q1 in ((222, 160), (292, 232), (367, 302)): rugoso(a, b, Z(q0), Z(q1), -.58, .2, 7, 6); F.bloque('piedra', a, b, Z(q1) + .02, Z(q1) + .16, -.45, -.6)
            for i in range(5): t = a + .08 + (b - a - .16) * i / 4; F.bloque('piedra-relieve', t - .035, t + .035, Z(458), Z(376), -.44, -.55)
            for i in range(5): z = Z(458) + (Z(376) - Z(458)) * i / 4; F.bloque('piedra-relieve', a, b, z - .035, z + .035, -.46, -.55)
        else: F.rect('piedra-relieve', a, b, Z(367), Z(160), -.56)
    for a, b in ((530, 615), (690, 762), (828, 893), (965, 1042)):
        a, b = X(a), X(b); c = (a + b) / 2; r = (b - a) / 2; zt = Z(66)
        F.bloque('piedra', a, b, Z(490), zt, 0, -.9)
        for w, d in ((.62, .14), (.4, .28), (.17, .42)): F.bloque('piedra', c - r * w, c + r * w, Z(490), zt + .1, d)
        n = 10 if cerca else 5                       # remate en abanico
        for w, d, h in ((1, .1, 1.05), (.72, .32, 1.3)):
            laja('piedra', [(c - r * w, zt), (c + r * w, zt)] + [(c + r * w * math.cos(math.pi * i / n), zt + .25 + (h - .25) * math.sin(math.pi * i / n)) for i in range(n + 1)], -.85, d)
        if cerca:
            for i in range(1, 8):
                t = math.pi * i / 8; x, z = c + r * .66 * math.cos(t), zt + .22 + 1.0 * math.sin(t); k = .045
                laja('piedra-relieve', [(c - k, zt + .15), (c + k, zt + .15), (x + k * 1.6, z), (x - k * 1.6, z)] if abs(x - c) < .5 else ([(c, zt + .12), (x, z - .05), (x, z + .09), (c, zt + .24)] if x > c else [(c, zt + .24), (x, z + .09), (x, z - .05), (c, zt + .12)]), .3, .38)
    # Alas: ventanal vertical de bloque de vidrio
    for a, b in ((180, 217), (1376, 1412)):
        a, b = X(a), X(b); F.rect('vidrio', a, b, Z(622), Z(232), .03)
        for s in (a - .1, b): F.bloque('piedra', s, s + .1, Z(622), Z(225), .14)
        F.bloque('piedra', a - .1, b + .1, Z(232), Z(222), .14)
        for y in (302, 378, 460, 545) if cerca else (): F.bloque('piedra', a, b, Z(y) - .12, Z(y) + .12, .09)
        if cerca:
            for i in range(1, 38): F.rect('piedra-junta', a, b, Z(622) + i * .3, Z(622) + i * .3 + .02, .045)
            for i in range(1, 4): s = a + (b - a) * i / 4; F.rect('piedra-junta', s - .01, s + .01, Z(622), Z(232), .05)
    for u in (X(134), X(258), X(1340), X(1456)): F.bloque('piedra', u - .06, u + .06, Z(630), Z(180), .1)

    # Marquesina de bronce con el tablero de luz
    a, b, v = X(335), X(1257), 2.9
    def tapa(r, k=0): return [(a - k, 0), (a - k, v - 1.1 + k)] + [(a - k + 1.1 - 1.1 * math.cos(math.pi / 2 * i / 4), v + k - 1.1 + 1.1 * math.sin(math.pi / 2 * i / 4)) for i in range(1, 5)] + [(b + k - 1.1 + 1.1 * math.sin(math.pi / 2 * i / 4), v + k - 1.1 + 1.1 * math.cos(math.pi / 2 * i / 4)) for i in range(5)] + [(b + k, 0)]
    M.prisma('bronce', [F.l.p(*q) for q in tapa(0)], Z(585), Z(490), base=True)
    for i in range(5 if cerca else 0): z = Z(583) + i * (Z(494) - Z(583)) / 4.6; M.prisma('bronce', [F.l.p(*q) for q in tapa(0, .12)], z, z + .24, base=True)
    M.prisma('bronce', [F.l.p(*q) for q in tapa(0, .05)], Z(490), Z(486)); M.prisma('cal', [F.l.p(*q) for q in tapa(0, -.5)], Z(600), Z(584), base=True)
    T = Muro(M, F.l.p(X(437), v), F.l.p(X(1090), v)); T.bloque('dorado', -.1, T.L + .1, Z(570), Z(500), .2); T.rect('cal', .05, T.L - .05, Z(566), Z(504), .24)
    if cerca:
        for i in range(1, 6): z = Z(566) + i * (Z(504) - Z(566)) / 6; T.rect('piedra-junta', .05, T.L - .05, z - .012, z + .012, .26)
        for i in range(1, 15): T.rect('piedra-junta', T.L * i / 15 - .012, T.L * i / 15 + .012, Z(566), Z(504), .27)
        letras(M, T, 'TEATRO MUNICIPAL JORGE ELIECER GAITAN', X(432) - X(437), X(1113) - X(437), Z(487), .74)

    # Primer piso: vitrinas de mármol y vestíbulo curvo con puertas de madera
    for a, b, h in ((0, 465, ((160, 250, 0, 3.3), (287, 383, .55, 3.25), (402, 434, 1.3, 3.1))), (1105, 1466, ((1130, 1168, 1.3, 3.1), (1188, 1308, .55, 3.2), (1378, 1412, .9, 2.7), (1428, 1452, .1, 2.7), (1330, 1362, .1, 2.7)))):
        a, b = max(0, X(a)), X(b); M.prisma('marmol', m.rect(a, b, .02, 6.4), -3, y0)
        for p, q, z0, z1 in h:
            F.rect('vidrio-oscuro', X(p), X(q), z0, z1, .03)
            for s0, s1, h0, h1 in ((X(p) - .08, X(p), z0, z1), (X(q), X(q) + .08, z0, z1), (X(p) - .08, X(q) + .08, z1, z1 + .1), (X(p) - .08, X(q) + .08, z0 - .08, z0)): F.bloque('dorado', s0, s1, h0, h1, .1)
    for a, b in ((0, 4.12), (35.05, 39.05)): F.bloque('dorado', a, b, y0 - .1, y0 + .12, .5)
    for a, b in ((4.15, 9.85), (28.5, 35.0)): F.bloque('bronce', a, b, y0 - .1, y0 + .1, .45)
    for a, b in ((X(340), X(465)), (X(1105), X(1250))):
        F.bloque('dorado', a, b, y0 + .1, Z(600), .9)
        for i in range(4 if cerca else 0): F.bloque('bronce', a - .05, b + .05, y0 + .2 + i * .28, y0 + .3 + i * .28, 1.0)
    curva = [(X(465), 4.4), (12.1, 5.5), (16.5, 6.0), (21.3, 6.05), (25.2, 5.6), (X(1105), 4.4)]
    M.cara('marmol', [cam(u, v, .1) for u, v in [(X(465) - .3, -.2), (X(1105) + .3, -.2)] + curva[::-1]])
    M.cara('cal', [cam(u, v, Z(602)) for u, v in ([(X(465), -.2), (X(1105), -.2)] + curva[::-1])[::-1]])
    M.cara('marmol', [cam(X(465) - .3, -.2, -3), cam(X(1105) + .3, -.2, -3), cam(X(1105) + .3, -.2, .1), cam(X(465) - .3, -.2, .1)])
    for p, q in zip(curva, curva[1:]):
        W = Muro(M, m(*p), m(*q)); W.rect('bronce', 0, W.L, 2.95, Z(602), 0); W.rect('madera', 0, W.L, .1, 2.95, 0); W.bloque('dorado', 0, W.L, 2.9, 3.05, .12)
        n = max(2, round(W.L / 1.0))
        for i in range(n if cerca else 0):
            s = W.L * (i + .5) / n; W.bloque('madera', s - .42, s + .42, .15, 2.85, .07); W.rect('dorado', s - .4, s + .4, .15, .5, .09); W.vano('vidrio-oscuro', s, 1.95, 2.02, .15, .09); W.rect('dorado', s + .3, s + .34, .9, 1.6, .1)
        for i in range(4 if cerca else 0): W.bloque('bronce', 0, W.L, 3.3 + i * .4, 3.45 + i * .4, .1)
    return M


def letras(M, W, texto, s0, s1, z, alto, d=.05):
    """Letrero real de la marquesina, con la letra que trae Blender."""
    import bpy
    c = bpy.data.curves.new('letras', 'FONT'); c.body = texto; c.size = 1; c.resolution_u = 1; c.extrude = 0
    o = bpy.data.objects.new('letras', c); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = [v.co.copy() for v in me.vertices]; C = [list(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    x0, x1, y1 = min(v.x for v in V), max(v.x for v in V), max(v.y for v in V)
    q = lambda v, d: W.g(s0 + (v.x - x0) / (x1 - x0) * (s1 - s0), d, z + max(v.y, 0) / y1 * alto)
    cuenta = {}
    for f in C:
        n = sum((V[a].x * V[b].y - V[b].x * V[a].y) for a, b in zip(f, f[1:] + f[:1])); f = f if n > 0 else f[::-1]
        M.cara('dorado', [q(V[i], d) for i in f])
        for a, b in zip(f, f[1:] + f[:1]): cuenta[(a, b)] = 1
    for a, b in cuenta:
        if (b, a) not in cuenta: M.cara('dorado', [q(V[a], d), q(V[a], d - .18), q(V[b], d - .18), q(V[b], d)])
