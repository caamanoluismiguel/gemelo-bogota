"""Biblioteca Luis Ángel Arango. Cuatro cuerpos: edificio de 1958 en la esquina, bloque claro con bóveda, sala de conciertos de piedra bandeada y ampliación de muros ciegos.
Planta: Catastro. Fachadas y alturas: fotos de Commons."""
import json, math, os, random
from piezas import Malla, Muro, Marco
from archivo_general import muro_vanos, adentro, tapa

PROCEDENCIA = ('MEDIDO: planta de los cuatro cuerpos, Catastro Bogotá. '
               'DEDUCIDO: por proporción con la gente en las fotos: ampliación con muros ciegos de 8 a 10 m sobre la carrera 4 (BLAA costado oriental.JPG) y de unos 12 m sobre la carrera 5, más baja (BLAA occidental.JPG, Costado suroccidental BLAA.jpg), '
               'todo a un mismo nivel de cubierta, 5,9 m sobre la entrada de la calle 11; por eso los 6 a 10 pisos de Catastro no se levantan sobre ese nivel. '
               'Sala de conciertos con dos franjas de celosía de madera, machón y torre de vidrio (Sala de conciertos LiusAngel Arango.JPG); bloque claro sobre base negra, alero y bóveda (Entrada principal BLAA.jpg, Filas en la entrada.jpg); '
               'edificio de esquina con dos niveles de vidrio y piso alto, hasta 13,8 m (Minerva 2 - Bogotá.jpg y Filas en la entrada.jpg). '
               'Las calles bajan unos 5 m hacia la carrera 5 y 4 m hacia el norte según el relieve del visor, y los muros siguen hasta allá. SUPUESTO: lugar exacto de portales y ventanas a lo largo de las carreras, reparto de las claraboyas, caseta de la cubierta y costados norte, sin foto. '
               'El tono de cada placa de piedra es solo indicativo.')
HUELLAS = [607189, 607136, 607190, 607186, 607118, 607197, 607116, 607187, 607188, 607196, 607200, 607117, 607108, 607191, 607193, 607199, 607113, 607107, 607192, 607195, 607198,
           607114, 607106, 607104, 607194, 607201, 607115, 607109, 607111, 607105, 607103, 607289, 607284, 607110, 607102, 607290, 607135]
FOTOS = ['Sala de conciertos LiusAngel Arango.JPG', 'Biblioteca Luis Ángel Arango (Bogotá) 01.JPG', 'Entrada principal BLAA.jpg', 'Filas en la entrada.jpg', 'BLAA occidental.JPG', 'Costado suroccidental BLAA.jpg',
         'BLAA costado oriental.JPG', 'Biblioteca LAA carrera Cuarta.JPG', 'Minerva 2 - Bogotá.jpg', 'Hemeroteca Biblioteca Luis Angel Arango, Bogota.jpg']
ORIGEN = (-74.07284, 4.59721)
SUELO_EN = [(0, -45), (4, -46.5), (8, -48)]                                 # el andén de la entrada: las carreras quedan más arriba y más abajo
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 13.8, 'altura_tipo': 'deducida'}
COLORES = {'piedra-bandeada': ((198, 172, 130), .95, 0), 'piedra-veta': ((184, 157, 115), .95, 0), 'piedra-clara': ((216, 210, 196), .9, 0), 'piedra-negra': ((46, 44, 46), .5, 0), 'concreto': ((146, 134, 114), .95, 0),
           'concreto-cubierta': ((140, 136, 128), .95, 0), 'ladrillo-cielo': ((156, 72, 50), .95, 0), 'madera': ((128, 76, 48), .85, 0), 'vidrio': ((50, 58, 62), .2, .2), 'aluminio': ((206, 208, 208), .4, .3)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'luis-angel-arango-huella.json')))
S = [tuple(p) for p in H['sala']]; GR = [tuple(p) for p in H['ampliacion']]; BL = [tuple(p) for p in H['bloque']]; ES = [tuple(p) for p in H['esquina']]
giro = math.degrees(math.atan2(S[1][1] - S[0][1], S[1][0] - S[0][0]))
mS, mB, mE = Marco(*S[0], giro), Marco(*BL[0], giro), Marco(*ES[0], giro)     # u: hacia el oriente por la calle 11; v: hacia el norte
CAMARAS = [((*mE(37, -21), 6.5), (*mE(10, 5), 5.6), 26), ((-52, -112, 78), (2, -4, 2), 33), ((*mS(-15, -19), 1.6), (*mS(3, 1), 4.2), 26)]
SOL = -20
ZF, ZG, ZS = -9, 5.9, 7.9                             # fondo de los muros, nivel de la ampliación, tope de la sala


def hacer(cerca=True):
    M = Malla('luis-angel-arango'); R = random.Random(4); PB = 'piedra-bandeada'

    def remate(p, z, g=.35, h=.4, mat=PB):               # antepecho y cubierta plana
        d = adentro(p, g); tapa(M, 'concreto-cubierta', p, z - h)
        for i in range(len(p)):
            a, b, c, e = p[i], p[(i + 1) % len(p)], d[(i + 1) % len(p)], d[i]
            M.cara(mat, [(*a, z), (*b, z), (*c, z), (*e, z)]); M.cara(mat, [(*c, z - h), (*e, z - h), (*e, z), (*c, z)])

    def placas(W, z0, z1, libres=(), paso=3.6, d=.012):  # juntas cada 3,6 m y placas de veta cruzada
        n = max(1, round(W.L / paso)); q = W.L / n; f = max(1, round((z1 - z0) / paso)); t = (z1 - z0) / f
        ok = lambda s0, s1, a, b: all(s1 <= x0 or s0 >= x1 or b <= y0 or a >= y1 for x0, x1, y0, y1 in libres)
        for j in range(1, f):
            for k in range(n):
                if ok(q * k, q * (k + 1), z0 + t * j - .1, z0 + t * j + .1): W.rect('piedra-veta', q * k, q * (k + 1), z0 + t * j - .03, z0 + t * j + .03, d + .01)
        if not cerca: return
        for k in range(1, n):
            for j in range(f):
                if ok(q * k - .1, q * k + .1, z0 + t * j, z0 + t * (j + 1)): W.rect('piedra-veta', q * k - .025, q * k + .025, z0 + t * j, z0 + t * (j + 1), d)
        e, g = q / 3, t / 4
        for k in range(3 * n):
            for j in range(4 * f):
                if R.random() < .3 and ok(e * k, e * (k + 1), z0 + g * j, z0 + g * (j + 1)): W.rect('piedra-veta', e * k + .04, e * (k + 1) - .04, z0 + g * j + .04, z0 + g * (j + 1) - .04, d)

    def celosia(W, s0, s1, z0, z1, f):                   # vidrio al fondo y tablas de madera
        W.rect('vidrio', s0, s1, z0, z1, -f); W.rect('madera', s0, s1, z1 - .35, z1, -f + .25)
        n = round((s1 - s0) / (.42 if cerca else 1.3)); q = (s1 - s0) / n
        for k in range(n):
            s = s0 + q * (k + .5); h = (z1 - z0) * (.08 if k % 3 else .2)
            if cerca: W.bloque('madera', s - .05, s + .05, z0 + .05, z1 - h, -.2, -.42)
            else: W.rect('madera', s - .3, s + .3, z0 + .05, z1 - .3, -.25)

    # 1. Sala de conciertos: caja volada de piedra bandeada, abierta en la esquina
    n = len(S); ZB = -1.0
    for i in range(n):
        a, b = S[i], S[(i + 1) % n]; L = math.dist(a, b); V = []
        if i == 0: V = [(0, L - 2.4, .3, 2.8, .8, None)]
        if i == n - 1: V = [(.35, L, .3, 2.8, .8, None), (1.0, L - .8, 4.7, 6.2, .6, None)]
        W = muro_vanos(M, PB, a, b, ZB if i in (0, n - 1) else ZF, ZS, V)
        if i == 0: celosia(W, .8, L - 2.4, .3, 2.8, .8); placas(W, 2.8, ZS, paso=2.6); placas(W, ZB, .3, paso=2.6); SW = W
        if i == n - 1: celosia(W, .35, L - .8, .3, 2.8, .8); celosia(W, 1.0, L - .8, 4.7, 6.2, .6)
    remate(S, ZS); L = SW.L
    caja = lambda f, mat, u0, u1, v0, v1, z0, z1, t=None: M.prisma(mat, f.rect(u0, u1, v0, v1), z0, z1, t, base=True)
    M.cara('concreto', [(*p, ZB) for p in S[::-1]])
    caja(mS, PB, 2.6, L - 1.8, 5.2, 17, ZF, ZB - .03); caja(mS, PB, L - 1.8, L - .05, .05, 6, ZF, ZB - .02)     # vestíbulo retrocedido y apoyo oriental
    F = Muro(M, mS(2.6, 5.2), mS(L - 1.8, 5.2)); F.rect('vidrio', 3, F.L - 3, -4.2, ZB - .3, .04)
    for k in range(13 if cerca else 0): F.bloque('aluminio', 3 + (F.L - 6) * k / 12 - .05, 3 + (F.L - 6) * k / 12 + .05, -4.2, ZB - .3, .1)
    for u in (4.5, 14, 23.5, 32): caja(mS, 'concreto', u - .5, u + .5, 2.6, 3.6, ZF, ZB - .02)
    for k in range(6): caja(mS, 'ladrillo-cielo', .6 + .4 * k, L - 2, 1.2 + .4 * k, 5.2, ZF, -5.1 + .16 * k)
    # machón y torre de vidrio hacia la plazoleta de la carrera 5
    v = mS.inv(*S[-1])[1]
    caja(mS, PB, -1.5, 3.4, v, v + 3.0, ZF, 8.9, 'concreto-cubierta')
    T = [mS(*q) for q in ((-8, v + 3.6), (-6.4, v + 2.0), (3.3, v + 2.0), (3.3, v + 7.0), (-8, v + 7.0))]; zt, zz = 5.0, -5.4; I = adentro(T, .9)
    for i in range(5):
        a, b = T[i], T[(i + 1) % 5]; W = Muro(M, a, b)
        if i in (0, 1, 4):
            W.rect('piedra-negra', 0, W.L, ZF, zz, 0); W.rect('vidrio', 0, W.L, zz, zt, 0); q = max(1, round(W.L / 1.05)); p = lambda s, z, d: W.rect('concreto', s - .035, s + .035, z, d, .03)
            M.cara('vidrio', [(*a, zt), (*b, zt), (*I[(i + 1) % 5], zt + .9), (*I[i], zt + .9)])
            for k in range(0, q + 1, 1 if cerca else 3): W.rect('concreto', max(0, W.L * k / q - .035), min(W.L, W.L * k / q + .035), zz, zt, .03)
            for k in range(0, 11, 1 if cerca else 2): W.rect('concreto', 0, W.L, zz + 1.04 * k - .035, zz + 1.04 * k + .035, .035)
    M.cara('vidrio', [(*q, zt + .9) for q in I]); M.cara('vidrio', [(*T[2], zt), (*T[3], zt), (*I[3], zt + .9), (*I[2], zt + .9)]); M.cara('vidrio', [(*T[3], zt), (*T[4], zt), (*I[4], zt + .9), (*I[3], zt + .9)])

    # 2. Ampliación: muros ciegos de piedra, portales hundidos y miradores
    n = len(GR); LO = math.dist(GR[-1], GR[0])
    for i in range(n):
        a, b = GR[i], GR[(i + 1) % n]; L = math.dist(a, b); V = []; ori = L > 65 and a[0] > 20; occ = i == n - 1
        if ori: V = [(14, 34, ZF, 3.6, 5, PB)]
        if occ: V = [(3.3, 28.6, ZF, 0, 6, PB), (34, 35.3, -2.3, -.4, .3, 'vidrio'), (42, 47, -5.6, 3, .9, PB)]
        W = muro_vanos(M, PB, a, b, ZF, ZG, V)
        if ori or occ:
            placas(W, -5.2 if occ else -3.0, ZG - .5, [(x[0], x[1], x[2], x[3]) for x in V] + ([(42, 47, -.7, 5.9)] if occ else [(55.5, 57.8, -.3, 4.3)])); W.rect('piedra-veta', 0, L, ZG - .5, ZG - .42, .02)
        if ori or occ:                                   # portal: cielo rojo con vigas, balcón y puertas oscuras
            s0, s1, _, zp, f, _ = V[0]; W.bloque('ladrillo-cielo', s0 + .02, s1 - .02, zp - .06, zp - .02, -.7, -f)
            for k in range(1, 6): W.bloque('piedra-negra', s0 + (s1 - s0) * k / 6 - .1, s0 + (s1 - s0) * k / 6 + .1, zp - .22, zp - .08, -.7, -f)
            zb = zp - 3.6; W.bloque(PB, s0 + .02, s1 - .02, zb, zb + 1.0, -f + 1.4, -f); m = round((s1 - s0) / 3.6); q = (s1 - s0) / m
            for k in range(m): W.rect('vidrio', s0 + q * k + .4, s0 + q * (k + 1) - .4, ZF, zb - .1, -f + .05); W.rect('vidrio', s0 + q * k + .5, s0 + q * (k + 1) - .5, zb + 1.1, zp - .6, -f + .05)
        for s0, s1, z0, z1, z2, z3, d in ([(42.02, 46.98, -.6, .9, 4.6, 5.7, 1.1)] if occ else [(55.5, 57.8, -.2, .6, 3.2, 4.1, .8)] if ori else []):
            W.bloque('piedra-clara', s0, s1, z0, z1, d, -.05); W.bloque('vidrio', s0 + .12, s1 - .12, z1, z2, d - .15); W.bloque('piedra-clara', s0, s1, z2, z3, d)
            for k in range(1, 2 if ori else 5): s = s0 + (s1 - s0) * k / (2 if ori else 5); W.bloque('piedra-negra', s - .05, s + .05, z1, z2, d - .08, d - .16)
        if occ: W.rect('vidrio', 43.2, 45.8, -5.0, -1.0, -.85)
    remate(GR, ZG)
    p = [tuple(q) for q in H['baja']]; M.prisma(PB, p, ZF, -.05); remate(p, .5)
    for i in range(len(p)): Muro(M, p[i], p[(i + 1) % len(p)]).rect(PB, 0, math.dist(p[i], p[(i + 1) % len(p)]), -.05, .5, 0)

    # 3. Bloque claro de la calle 11: base negra hundida, muro, alero inclinado y bóveda con claraboyas
    A = math.dist(BL[0], BL[1]); zw = 9.5; dentro = [mB(.05, .7), mB(A - .7, .7), mB(A - .7, 20), mB(.05, 20)]
    M.prisma('piedra-negra', dentro, ZF, 1.35); M.prisma('piedra-clara', BL, 1.3, zw, base=True)
    for a, b in ((BL[0], BL[1]), (BL[1], BL[2])):
        W = Muro(M, a, b); n = round(W.L / 2.4)
        for k in range(1, 7): W.rect('concreto', 0, W.L, 1.3 + 1.17 * k - .012, 1.3 + 1.17 * k + .012, .012) if cerca else None
        for k in range(1, n if cerca else 1): W.rect('concreto', W.L * k / n - .012, W.L * k / n + .012, 1.3, zw, .014)
    vv, N = 27.0, 14 if cerca else 7
    per = [(-1.5, 10.55), (3.2, 9.8)] + [(3.2 + (vv - 3.2) * k / N, 9.8 + 3.0 * math.sin(math.pi * k / N) ** .85) for k in range(1, N + 1)]
    u0, u1 = -.6, A + .5; g = lambda u, v, z: (*mB(u, v), z)
    for (a, x), (b, y) in zip(per, per[1:]): M.cara('concreto-cubierta', [g(u0, a, x), g(u1, a, x), g(u1, b, y), g(u0, b, y)])
    M.cara('concreto', [g(u0, -1.5, 10.25), g(u1, -1.5, 10.25), g(u1, -1.5, 10.55), g(u0, -1.5, 10.55)]); M.cara('concreto', [g(u0, .02, zw), g(u1, .02, zw), g(u1, -1.5, 10.25), g(u0, -1.5, 10.25)])
    for u, sg in ((u1, 1), (u0, -1)):
        q = [g(u, .02, zw), g(u, vv, zw)] + [g(u, v, z) for v, z in per[::-1]] + [g(u, -1.5, 10.25)]; M.cara('concreto', q if sg > 0 else q[::-1])
    M.cara('concreto', [g(u1, vv, zw), g(u0, vv, zw), g(u0, vv, per[-1][1]), g(u1, vv, per[-1][1])])
    alt = lambda v: next(x + (y - x) * (v - a) / (b - a) for (a, x), (b, y) in zip(per, per[1:]) if a <= v <= b + 1e-6)
    nu, nv = (10, 8) if cerca else (6, 4)
    for i in range(nu):
        for j in range(nv):
            u, v, r = 1.8 + (A - 3.6) * (i + (.75 if j % 2 else .25)) / nu, 5.2 + 20 * (j + .5) / nv, .85 if cerca else 1.3
            M.cara('aluminio', [g(u + r, v, alt(v) + .14), g(u, v + r, alt(v + r) + .14), g(u - r, v, alt(v) + .14), g(u, v - r, alt(v - r) + .14)])

    # 4. Edificio de la esquina: dos niveles de vidrio con antepecho de aluminio, losa volada y piso alto
    B, D = math.dist(ES[0], ES[1]), math.dist(ES[1], ES[2]); ZL = 7.2; q0, q1 = mE(0, 0), mE(B, 0); q2, q3 = mE(B, D), mE(0, D)
    for k, (a, b) in enumerate(((q0, q1), (q1, q2), (q2, q3), (q3, q0))):
        L = math.dist(a, b); m = round(L / 2.6); q = L / m
        W = muro_vanos(M, 'concreto', a, b, ZF, ZL, [(q * i + .16, q * (i + 1) - .16, .5 if k else .1, 6.75, .5, 'vidrio') for i in range(m)] if k < 2 else [])
        for i in range(m if k < 2 else 0):
            x0, x1 = q * i + .16, q * (i + 1) - .16; W.bloque('aluminio', x0, x1, 3.2, 4.1, -.15, -.45)
            if cerca:
                for j in range(5): W.rect('concreto', x0, x1, 3.3 + .17 * j, 3.33 + .17 * j, -.135)
                W.bloque('aluminio', x0, x1, 6.65, 6.75, -.35, -.48); W.bloque('aluminio', x0, x0 + .06, .5, 6.75, -.38, -.48)
        for i in range(m + 1 if cerca and k < 2 else 0): s = min(max(q * i, .16), L - .16); W.bloque('concreto', s - .1, s + .1, ZF, 6.8, .14)
    caja(mE, 'concreto', -.6, B + .9, -.9, D, ZL - .35, ZL + .12); caja(mE, 'concreto-cubierta', -.55, B + .85, -.85, D, ZL + .12, ZL + .16)
    caja(mE, 'piedra-negra', 5.6, B - .2, .9, D - .2, ZL + .16, ZL + .6)
    a0, a1, b0, b1, z0, z1 = 5.2, B + .1, .5, D, ZL + .6, 13.3
    Q = [mE(a0, b0), mE(a1, b0), mE(a1, b1), mE(a0, b1)]; M.cara('concreto', [(*x, z0) for x in Q[::-1]])
    for k in range(4):
        L = math.dist(Q[k], Q[(k + 1) % 4]); m = round(L / 2.6); q = (L - .5) / m
        W = muro_vanos(M, 'piedra-clara' if k != 1 else 'concreto', Q[k], Q[(k + 1) % 4], z0, z1, [(.25 + q * i + .17, .25 + q * (i + 1) - .17, z0 + .7, z1 - .3, .45, 'vidrio') for i in range(m)] if k == 1 else [])
        for i in range(m if k == 1 else 0): W.bloque('piedra-clara', .25 + q * i + .17, .25 + q * (i + 1) - .17, z0 + .7, z0 + 1.75, -.12, -.42)
        if k == 0 and cerca:
            for j in range(1, 5): W.rect('concreto', 0, L, z0 + 1.08 * j, z0 + 1.08 * j + .025, .012)
    caja(mE, 'concreto', a0 - 1.0, a1 + 1.1, b0 - 1.1, b1, z1 + .1, z1 + .5, 'concreto-cubierta')
    caja(mE, 'concreto', a0 - .5, a1 + .6, b0 - .6, b1, z1, z1 + .1)
    caja(mE, 'concreto', a0 + .5, a0 + 5.5, D - 8, D - 3, z1 + .5, z1 + 2.6, 'concreto-cubierta')
    caja(mE, 'concreto', .3, 4.6, -3.2, -.95, 2.9, 3.1)   # marquesina y gradas de la entrada
    for k in range(5): caja(mE, 'piedra-negra', -1.9 + .02 * k, 5.2 - .02 * k, -1.2 - .36 * (5 - k), -.02, ZF, -.85 + .17 * k)
    return M
