"""Teatro San Jorge. Fachada art déco azul entre dos torres desiguales, con zigurat al centro. Planta: Catastro."""
import json, math, os
from piezas import Malla, Muro
from archivo_general import tapa
from palacio_san_francisco import pared
from biblioteca_nacional import letrero

PROCEDENCIA = ('MEDIDO: planta de las dos torres, del cuerpo de fachada y de la sala, y número de pisos (torre de la esquina 5, torre menor 4, cuerpo central 3), Catastro Bogotá (602550, 602548, 602551, 602555, 602554, 602557). '
               'DEDUCIDO: alturas y vanos por proporción con los 17,5 m del cuerpo central en «Teatro San Jorge Bogotá.JPG» y «Bogotá Teatro San Jorge.JPG»; torre de la esquina en «Barrio San Victorino, Avenida Jiménez teatro San Jorge, Bogotá.JPG» y «Bogotá, carrera 14 calle 15 teatro San Jorge.JPG». '
               'SUPUESTO: alto y cubierta de la sala, sin foto. Los relieves van simplificados, sin figura; el azul se pinta entero, sin los desconchados.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 20.5, 'altura_tipo': 'deducida'}
HUELLAS = [602550, 602548, 602551, 602555, 602554, 602557]
FOTOS = ['File:Bogotá, carrera 14 calle 15 teatro San Jorge.JPG', 'File:Teatro San Jorge Bogotá.JPG', 'File:Bogotá Teatro San Jorge.JPG', 'File:Barrio San Victorino, Avenida Jiménez teatro San Jorge, Bogotá.JPG', 'File:BOG teatro San Jorge.JPG', 'File:Bogotá, Teatro San Jorge.JPG']
ORIGEN = (-74.08033, 4.60489)
COLORES = {'cal-azul': ((112, 158, 204), .9, 0), 'cal-azul-hondo': ((84, 128, 176), .9, 0), 'cal-crema': ((222, 206, 170), .95, 0), 'cal-blanca': ((228, 226, 220), .95, 0), 'piedra-relieve': ((150, 150, 144), .9, 0), 'piedra-sombra': ((112, 112, 108), .95, 0),
           'vidrio': ((40, 46, 52), .25, 0), 'hierro': ((52, 52, 54), .6, .4), 'metal-rojo': ((132, 40, 38), .6, .2), 'zinc': ((142, 142, 138), .8, .2)}
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'san-jorge-huella.json')))['piezas']}
CAMARAS = [((46, -3.5, 1.7), (20.5, -5.5, 8.8), 21), ((62, -26, 36), (14, -6, 5), 34), ((33, -22, 1.7), (17.5, -10.7, 7.0), 22)]
SOL = 95
HB, HC, HZ, HT, HM = 11.5, 10.4, 12.6, 20.5, 14.5    # bloques laterales, paño central, zigurat, torre de esquina, torre menor


def hacer(cerca=True):
    M = Malla('san-jorge'); SEG = 6 if cerca else 3; lin = lambda a, b: Muro(M, a, b, SEG); F = lin((12.46, -17.94), (22.42, -3.55)); L = F.L; c = L / 2
    cz = 'hierro' if cerca else None

    def reja(W, a, b, z0, z1, d, nx, nz):
        W.rect('vidrio', a, b, z0, z1, d)
        if cerca:
            for i in range(nx + 1): s = a + (b - a) * i / nx; W.rect('hierro', s - .03, s + .03, z0, z1, d + .03)
            for i in range(nz + 1): z = z0 + (z1 - z0) * i / nz; W.rect('hierro', a, b, z - .03, z + .03, d + .035)

    def relieve(W, a, b, z0, z1, d, alto):
        """Panel de relieve reducido a rayos, ondas y arcos."""
        W.rect('piedra-relieve', a, b, z0, z1, d)
        if not cerca: return
        w, h, x = b - a, z1 - z0, (a + b) / 2
        if alto:
            for i in range(1, 8): t = math.pi * i / 8; r = min(w / 2 / max(abs(math.cos(t)), .01), h * .72 / math.sin(t)) * .97; p = (x, z0 + h * .26); q = (x + r * math.cos(t), p[1] + r * math.sin(t)); n = (-math.sin(t) * .035, math.cos(t) * .035); W.plano('piedra-sombra', [(p[0] - n[0], p[1] - n[1]), (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1]), (p[0] + n[0], p[1] + n[1])], d + .02)
            for k, s in enumerate((-.25, .25, 0)): [W.anillo('piedra-sombra', x + s * w, z0 + .04, r, .05, d + .04 + .01 * k) for r in (.42, .28, .14)]
            W.bloque('piedra-relieve', x - .11, x + .11, z0 + h * .3, z0 + h * .72, d + .12, d); W.anillo('piedra-relieve', x, z0 + h * .84, .14, .07, d + .1, 0, 2 * math.pi)
        else:
            for r in (.95, .75, .55, .35): W.anillo('piedra-sombra', x + w * .16, z0 + h * .3, r * h * .66, .05, d + .02, -.2, math.pi)
            for i in range(5): z = z0 + .1 + i * .13; W.rect('piedra-sombra', a + .08, a + w * .3 - i * .08, z, z + .05, d + .025)
            W.plano('piedra-relieve', [(a + w * .25, z0 + h * .2), (a + w * .36, z0 + h * .14), (a + w * .74, z0 + h * .72), (a + w * .64, z0 + h * .82)], d + .08)

    # ---- cuerpo central: vestíbulo hundido con tres rejas, marquesina y paños
    for a, b in ((0, 1.6), (L - 1.6, L)): F.bloque('cal-crema', a, b, -3, 4.1, 0, -.8)
    F.rect('cal-azul-hondo', 0, L, -3, 4.1, -.8)
    for k in range(3):
        a = 1.9 + (L - 3.8) * k / 3 + .25; b = 1.9 + (L - 3.8) * (k + 1) / 3 - .25; F.rect('vidrio', a, b, 0, 3.5, -.75)
        for i in range(12 if cerca else 0): s = a + (b - a) * (i + .5) / 12; F.rect('hierro', s - .035, s + .035, 0, 3.5, -.7)
        if k: F.bloque('cal-blanca', a - .5, a, -3, 2.5, -.62, -.8)
    e = 3.9                                       # ancho de los bloques laterales
    F.rect('cal-azul', e, L - e, 4.1, HC, -.35); M.prisma('cal-crema', F.l.caja(0, L, -4.3, -.36), 4.0, HC - .02, 'zinc', base=True)
    F.rect('cal-crema', e, L - e, HC - .25, HC, -.3)
    for a, b, k in ((0, e, 1), (L - e, L, -1)):
        q = F.l.caja(a, b, -1.2, .25); M.prisma('cal-azul', q, 4.1, HB, 'cal-crema', base=True)
        r = (a + 1.25, b - .45) if k > 0 else (a + .45, b - 1.25); relieve(F, *r, 9.05, 10.65, .28, False)
        if cerca: [F.rect('piedra-sombra', x, y, z, w, .3) for x, y, z, w in ((r[0] - .06, r[1] + .06, 10.65, 10.71), (r[0] - .06, r[1] + .06, 8.99, 9.05))]
        s = (b - 1.55, b) if k > 0 else (a, a + 1.55); reja(F, *s, 5.0, 8.4, .3, 3, 6)              # ventana que dobla la esquina
        W = lin(F.l.p(b, .28), F.l.p(b, -.35)) if k > 0 else lin(F.l.p(a, -.35), F.l.p(a, .28)); reja(W, 0, W.L, 5.0, 8.4, .04, 1, 6)
    for x in (e + 1.6, L - e - 1.6): reja(F, x - 1.05, x + 1.05, 5.9, 7.9, -.3, 6, 2)
    reja(F, e + .25, e + 1.2, 9.2, 10.0, -.3, 1, 3)
    for w, z, d in ((1.78, HZ - 1.3, -.1), (1.55, HZ - .85, .02), (1.32, HZ - .4, .14)): F.bloque('cal-azul', c - w, c + w, 4.1, z, d, -1.0)      # zigurat
    pared(F, 'cal-azul', c - 1.08, c + 1.08, 4.1, HZ, [(c, .8, 4.6, 8.4, 0)], .12, 'vidrio', d=.28); F.bloque('cal-azul', c - 1.08, c + 1.08, HZ - .1, HZ, .28, -1.0)
    for x, k in ((c - 1.08, 1), (c + 1.08, -1)): M.cara('cal-azul', [F.g(x, -.1, 4.1), F.g(x, .28, 4.1), F.g(x, .28, HZ), F.g(x, -.1, HZ)][::k])
    M.cara('cal-azul', [F.g(c + 1.08, -1.0, HZ - 1.4), F.g(c - 1.08, -1.0, HZ - 1.4), F.g(c - 1.08, -1.0, HZ), F.g(c + 1.08, -1.0, HZ)])
    if cerca:
        for i in range(5): s = c - .8 + 1.6 * i / 4; F.rect('hierro', s - .03, s + .03, 4.6, 7.4, .18)
        for i in range(7): F.rect('piedra-sombra', c - .8, c + .8, 7.45 + i * .14, 7.53 + i * .14, .19)
        for sg in (-1, 1): F.rect('piedra-sombra', *sorted((c + sg * .8, c + sg * .86)), 8.8, 12.2, .29)
    relieve(F, c - .8, c + .8, 8.85, 12.15, .3, True)
    F.bloque('cal-azul', .15, L - .15, 4.1, 4.55, 2.0); q = F.l.caja(.3, L - .3, 1.75, 1.9)      # marquesina y su caja de luz
    F.bloque('hierro', .25, L - .25, 4.55, 4.7, 1.95, 1.5); F.bloque('hierro', .25, L - .25, 5.85, 6.0, 1.95, 1.5); F.rect('piedra-relieve', .3, L - .3, 4.7, 5.85, 1.6); F.rect('piedra-relieve', .3, L - .3, 4.7, 5.85, 1.6)
    W = lin(F.l.p(L - .3, 1.55), F.l.p(.3, 1.55)); W.rect('piedra-sombra', 0, W.L, 4.7, 5.85, 0)
    for i in range(13 if cerca else 0): s = .3 + (L - .7) * i / 12; F.rect('hierro', s, s + .08, 4.7, 5.85, 1.9)
    for z in (4.95, 5.2, 5.5) if cerca else (): F.rect('metal-rojo', .3, L - .3, z, z + .06, 1.7)

    # ---- torres
    def torre(pl, alto, zc, zs, cara_ne):
        """Torre: frente con vano hundido entre estrías escalonadas, cornisa de tres filetes y corona."""
        (a, b) = pl; W = lin(a, b); w = W.L; D = 5.4; x = w / 2; h = w * .17
        pared(W, 'cal-azul', 0, w, -3, alto, [(x, h * 1.9, -3, alto - 1.0, 0)], .5, 'cal-azul-hondo')
        pared(W, 'cal-azul', x - h * 1.9, x + h * 1.9, -3, alto - 1.0, [(x, h * 1.45, -3, alto - 1.02, 0)], .16, 'cal-azul-hondo', d=-.16)
        for i, (z0, z1) in enumerate(zs): reja(W, x - h * 1.05, x + h * 1.05, z0, z1, -.27, 3, 5)
        W.bloque('cal-azul', x - h * 2.7, x - h * 1.75, -3, 5.0, .14); W.bloque('cal-azul', x + h * 1.75, x + h * 2.7, -3, 5.0, .14); W.bloque('cal-azul', x - h * 1.9, x + h * 1.9, 4.2, 4.6, .1, -.3)
        W.rect('cal-crema', x - h * 1.45, x + h * 1.45, 0, 3.3, -.26)
        if cerca:
            for sg in (-1, 1):
                for k in (2.15, 2.4): s = x + sg * h * k; W.rect('cal-azul-hondo', s - .035, s + .035, 5.0, zc - .1, .012)
                W.rect('cal-crema', *sorted((x + sg * h * 1.98, x + sg * h * 2.6)), zc + 1.2, alto - .9, .012)
        lados = [lin(b, W.l.p(w, -D)), lin(W.l.p(w, -D), W.l.p(0, -D)), lin(W.l.p(0, -D), a)]
        for i, V in enumerate(lados):
            m = 'cal-crema' if i == 0 and cara_ne else 'cal-azul'; V.rect(m, 0, V.L, -3, alto, 0)
            if i == 0 and cara_ne: V.rect('cal-blanca', 0, V.L, 0, 5.2, .02)
        for V, tr in [(W, ((0, x - h * 1.9), (x + h * 1.9, w)))] + [(V, ((0, V.L),)) for V in lados]:
            for s, t in tr:
                for k in range(3 if cerca else 1): V.bloque('cal-azul-hondo' if k % 2 == 0 else 'cal-azul', s - (.1 + .07 * k if s < .01 else 0), t + (.1 + .07 * k if t > V.L - .01 else 0), zc + .22 * k, zc + (.22 * (k + 1) if cerca else .6), .1 + .07 * k)
        tapa(M, 'zinc', W.l.caja(0, w, -D, 0), alto, []); return W, w, x
    T, w, x = torre(((23.23, -4.15), (26.58, .69)), HT, 16.3, ((5.0, 8.6), (9.4, 12.2)), True)
    torre(((10.65, -22.33), (13.27, -18.54)), HM, 11.8, ((5.0, 7.4), (8.6, 10.4)), False)
    # aviso en bandera de la torre, con sus letras, y rótulo de la corona
    z0, z1 = 12.4, 20.0; A, B = T.l.p(x, -.1), T.l.p(x, 1.35); n = T.l.p(x + .12, -.1); n2 = T.l.p(x + .12, 1.35)
    V = [lin(n2, n), lin(A, B)] if (Muro(M, n2, n).g(0, 1, 0)[0] - n2[0]) * (n[0] - A[0]) + (Muro(M, n2, n).g(0, 1, 0)[1] - n2[1]) * (n[1] - A[1]) > 0 else [lin(n, n2), lin(B, A)]
    M.prisma('metal-rojo', T.l.caja(x, x + .12, -.1, 1.35), z0, z1, base=True)
    for U in V:
        for i, l in enumerate('SAN JORGE'):
            z = z1 - .82 - i * .82
            if l != ' ' and cerca: letrero(M, 'cal-blanca', Muro(M, U.g(0, .03, 0)[:2], U.g(U.L, .03, 0)[:2]), U.L / 2, z, [l], .7, .85)
    if cerca: letrero(M, 'metal-rojo', Muro(M, T.g(0, -.1, 0)[:2], T.g(w, -.1, 0)[:2]), x, HT + .08, ['TEATRO-CINE'], .75, w - .5)

    # ---- sala y dependencias
    S = [(10.0, 7.61), (12.46, 10.33), (22.04, 3.79), (6.13, -19.19), (-2.9, -12.92), (-10.6, -1.41), (-23.22, 7.33), (-10.6, 22.57), (-8.75, 24.81)]
    S = [(22.04, 3.79), (-8.75, 24.81), (-10.6, 22.57), (-23.22, 7.33), (-10.6, -1.41), (-2.9, -12.92), (6.13, -19.19), (8.86, -15.25), (18.83, -.86)]
    M.prisma('cal-crema', S, -3, 10.6, 'zinc'); W = lin(S[0], S[1]); W.rect('cal-blanca', 0, W.L, 0, 5.2, .02)
    k = lambda s, d, z: (*W.l.p(s, -d), z); a, b, D, zr = .6, W.L - .5, 21.5, 13.4      # cubierta a dos aguas de la sala
    M.cara('zinc', [k(a, .3, 10.7), k(b, .3, 10.7), k(b, D / 2, zr), k(a, D / 2, zr)]); M.cara('zinc', [k(b, D, 10.7), k(a, D, 10.7), k(a, D / 2, zr), k(b, D / 2, zr)])
    M.cara('cal-crema', [k(a, D, 10.6), k(a, .3, 10.6), k(a, D / 2, zr)]); M.cara('cal-crema', [k(b, .3, 10.6), k(b, D, 10.6), k(b, D / 2, zr)])
    q = P[602557]; q = q if sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q))) > 0 else q[::-1]
    M.prisma('cal-crema', q, -3, 4.6, 'zinc')
    return M
