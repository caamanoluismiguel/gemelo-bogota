"""Estadio Alfonso López Pumarejo, Universidad Nacional. Planta: Catastro y ortoimagen. Alzados: fotos de Commons."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, area

PROCEDENCIA = ('MEDIDO: óvalo y edificio anexo, Catastro Bogotá (UAECD, CC BY 4.0); pista, cancha, tribuna cubierta, viga por viga, portada norte y cuerpos salientes en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: siete filas de grada, muro blanco posterior a 6,8 m y dos torres de la portada norte a unos 18 m por proporción con personas y arcos en «Bogota-Academia» y «EstadioLopesPumarejoUNAL» (error cercano a 1 m en el muro y 2 m en las torres); voladizo con vigas a la vista en la segunda foto. '
               'SUPUESTO: alto de la cubierta de la tribuna (12 m) y del anexo, su espalda oriental, puerta sur y cuerpos salientes, simplificados: ninguna foto usada los muestra por fuera.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.0, 'altura_tipo': 'deducida', 'altura_que': 'las dos torres de la portada norte; las graderías llegan a 6,8 m'}
HUELLAS = [639986, 639983]
FOTOS = ['File:EstadioLopesPumarejoUNAL.JPG', 'File:Bogota-Academia.JPG']
ORIGEN = (-74.08646, 4.64036)
COLORES = {'cal-blanca': ((232, 231, 224), .9, 0), 'concreto-grada': ((142, 138, 128), .95, 0), 'concreto-piso': ((166, 161, 150), .95, 0), 'concreto-cubierta': ((208, 205, 196), .9, 0), 'madera-banca': ((104, 78, 64), .9, 0),
           'asfalto-pista': ((66, 67, 72), .95, 0), 'cesped': ((84, 126, 54), .95, 0), 'cesped-claro': ((108, 148, 66), .95, 0), 'teja': ((164, 96, 72), .95, 0), 'vidrio': ((60, 72, 82), .25, 0)}
H = {p['id']: p for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'alfonso-lopez-huella.json')))['piezas']}
C = Marco(5, -.5, 73.8)                                 # cancha: u hacia el norte, v hacia el occidente
T = Marco(73, -18, 76.2)                                # tribuna: u hacia el norte, v hacia la cancha
CAMARAS = [((60, -34, 11.5), (6, 60, 3.0), 26), ((150, -170, 120), (2, -2, 0), 34), ((-6, 8, 1.8), (70, -20, 7.2), 34)]
SOL = 200
SUELO_EN = [C(u, v) for u in (-75, -40, 0, 40, 75) for v in (-20, 0, 20)] + [C(u, v) for u in (-35, 0, 35) for v in (-40, 40)]


def hacer(cerca=True):
    M = Malla('alfonso-lopez')
    B = H[639986]['huecos'][0]; B = B if area(B) > 0 else B[::-1]
    # Borde interior remuestreado y normales hacia afuera
    L = [0]
    for a, b in zip(B, B[1:] + B[:1]): L.append(L[-1] + math.dist(a, b))
    n = 96 if cerca else 44; R = []
    for k in range(n):
        s = L[-1] * k / n; i = max(j for j in range(len(B)) if L[j] <= s); a, b = B[i], B[(i + 1) % len(B)]; t = (s - L[i]) / (L[i + 1] - L[i]); R.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    nor = []
    for i in range(n):
        a, b = R[i - 2], R[(i + 2) % n]; d = math.dist(a, b); nor.append(((b[1] - a[1]) / d, -(b[0] - a[0]) / d))
    q = lambda i, d, z: (R[i % n][0] + nor[i % n][0] * d, R[i % n][1] + nor[i % n][1] * d, z)

    def tipo(i):
        x, y, _ = q(i, 8, 0); X, Y, _ = q(i + 1, 8, 0); x, y = (x + X) / 2, (y + Y) / 2; u, v = T.inv(x, y)
        if x > 40 and -29 < u < 27: return 'tribuna'
        if math.dist((x, y), (31, 92)) < 6.5: return 'puerta'
        if math.dist((x, y), (-26, -87)) < 8: return 'plataforma'
        if math.dist((x, y), (-66, 24)) < 13: return 'centro'
        return 'grada'
    tp = [tipo(i) for i in range(n)]
    D0, P, Z0, F = 5.6, 1.15, 1.5, 7 if cerca else 1       # inicio de la grada, huella, primer alto y filas
    paso, h = P * 7 / F, 2.8 / F; DF = D0 + P * 7

    def perfil(t):
        g = [('concreto-piso', (0, -1), (0, .9)), ('concreto-piso', (0, .9), (D0, .9))]
        if t == 'tribuna': return g + [('concreto-piso', (D0, .9), (12, .9))]
        if t == 'puerta': return [('concreto-piso', (0, -1), (0, .25)), ('concreto-piso', (0, .25), (16, .25))]
        if t == 'plataforma': return g + [('cal-blanca', (D0, .9), (D0, 4.3)), ('concreto-piso', (D0, 4.3), (DF + 1.2, 4.3)), ('cal-blanca', (DF + 1.2, 4.3), (DF + 1.2, 6.8)), ('cal-blanca', (DF + 1.2, 6.8), (DF + 1.6, 6.8)), ('cal-blanca', (DF + 1.6, 6.8), (DF + 1.6, -3))]
        k0 = 0
        if t == 'centro': g += [('cal-blanca', (D0 - 2.5, .9), (D0 - 2.5, 3.0)), ('concreto-piso', (D0 - 2.5, 3.0), (D0 + 3 * P, 3.0))]; k0 = 3 * F // 7
        for k in range(k0, F):
            z, d = Z0 + h * k, D0 + paso * k; g += [('concreto-grada', (d, .9 if k == 0 else z), (d, z + (h if cerca else 0))), ('concreto-grada', (d, z + (h if cerca else 0)), (d + paso, z + h))]
        return g + [('concreto-piso', (DF, 4.3), (DF + 1.2, 4.3)), ('cal-blanca', (DF + 1.2, 4.3), (DF + 1.2, 6.8)), ('cal-blanca', (DF + 1.2, 6.8), (DF + 1.6, 6.8)), ('cal-blanca', (DF + 1.6, 6.8), (DF + 1.6, -3))]
    for i in range(n):
        S = perfil(tp[i])
        for mat, (d0, z0), (d1, z1) in S: M.cara(mat, [q(i + 1, d0, z0), q(i, d0, z0), q(i, d1, z1), q(i + 1, d1, z1)])
        for j, k in ((i - 1, i), (i + 1, i + 1)):            # tapas donde cambia la sección
            if tp[j % n] != tp[i] and tp[i] not in ('tribuna', 'puerta'):
                c = [q(k, d, z) for d, z in [(D0, -1), (DF + 1.6, -1), (DF + 1.6, 6.8), (DF + 1.2, 6.8), (DF + 1.2, 4.3), (DF, 4.3)] + ([(D0 + P * k_, Z0 + .4 * k_) for k_ in range(6, -1, -1)] if tp[i] != 'plataforma' else [(D0, 4.3)])]
                M.cara('cal-blanca', c if j < i else c[::-1])
        if cerca and tp[i] in ('grada', 'centro') and i % 6 == 0:                 # escaleras de la grada
            a, b = q(i, D0, Z0 + .45), q(i, DF, 4.75); t = nor[i]; w = .55
            M.cara('concreto-piso', [(a[0] + t[1] * w, a[1] - t[0] * w, a[2]), (a[0] - t[1] * w, a[1] + t[0] * w, a[2]), (b[0] - t[1] * w, b[1] + t[0] * w, b[2]), (b[0] + t[1] * w, b[1] - t[0] * w, b[2])][::-1])
        if cerca and tp[i] == 'grada':                        # estrías del muro blanco
            for f in (.25, .75):
                a, b = q(i, DF + 1.16, 5.0), q(i + 1, DF + 1.16, 5.0); p = [a[k] + (b[k] - a[k]) * f for k in (0, 1)]; t = nor[i]; M.cara('concreto-cubierta', [(p[0] + t[1] * .1, p[1] - t[0] * .1, 6.0), (p[0] - t[1] * .1, p[1] + t[0] * .1, 6.0), (p[0] - t[1] * .1, p[1] + t[0] * .1, 6.35), (p[0] + t[1] * .1, p[1] - t[0] * .1, 6.35)][::-1])
        if cerca: barra(M, 'vidrio', q(i, .3, .9), q(i, .3, 2.1), .04, 3); barra(M, 'vidrio', q(i, .3, 2.05), q(i + 1, .3, 2.05), .03, 3)

    # Pista y cancha
    def ovalo(r, l, m): return [C(l + r * math.cos(t), r * math.sin(t)) for t in (-math.pi / 2 + math.pi * i / m for i in range(m + 1))] + [C(-l - r * math.cos(t), -r * math.sin(t)) for t in (-math.pi / 2 + math.pi * i / m for i in range(m + 1))]
    s = 16 if cerca else 8; A, I = ovalo(45, 40, s), ovalo(36, 41, s)
    M.cara('cesped', [(*p, .04) for p in R]); M.cara('asfalto-pista', [(*p, .12) for p in A]); M.cara('cesped', [(*p, .16) for p in I])
    for k in range(-3, 4, 2) if cerca else (): M.cara('cesped-claro', [(*p, .19) for p in C.rect(k * 15 - 7.5, k * 15 + 7.5, -33.5, 33.5)])
    lin = lambda u0, u1, v0, v1: M.cara('cal-blanca', [(*p, .225) for p in C.rect(u0, u1, v0, v1)])
    w = .15
    for a in ((-52.5, 52.5, -33.5 - w, -33.5 + w), (-52.5, 52.5, 33.5 - w, 33.5 + w), (-52.5 - w, -52.5 + w, -33.5, 33.5), (52.5 - w, 52.5 + w, -33.5, 33.5), (-w, w, -33.5, 33.5)): lin(*a)
    if cerca:
        for g in (-1, 1):
            lin(*sorted((g * 36, g * (36 + 2 * w))), -20, 20)
            for v in (-20, 20): lin(*sorted((g * 36, g * 52.5)), v - w, v + w)
            for v in (-3.66, 3.66): barra(M, 'cal-blanca', (*C(g * 52.5, v), 0), (*C(g * 52.5, v), 2.44), .07)
            barra(M, 'cal-blanca', (*C(g * 52.5, -3.66), 2.44), (*C(g * 52.5, 3.66), 2.44), .07)
        for i in range(24):
            a, b = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24; M.cara('cal-blanca', [(*C(r * math.cos(t), r * math.sin(t)), .225) for r, t in ((9, a), (9.3, a), (9.3, b), (9, b))])
        for k in range(1, 8):                               # carriles
            r = ovalo(36 + k * 9 / 8, 41 - k / 8, 12); 
            for a, b in zip(r, r[1:] + r[:1]): d = math.dist(a, b); x, y = (b[1] - a[1]) / d * .04, -(b[0] - a[0]) / d * .04; M.cara('concreto-piso', [(a[0] + x, a[1] + y, .17), (b[0] + x, b[1] + y, .17), (b[0] - x, b[1] - y, .17), (a[0] - x, a[1] - y, .17)])

    # Tribuna oriental: grada alta de madera, espalda blanca y losa en voladizo con vigas
    U0, U1, VF, VE = -26, 25, 6.0, -4.6
    M.prisma('cal-blanca', T.rect(U0, U1, VE - 1, VF), -3, 3.4, 'concreto-piso'); M.prisma('cal-blanca', T.rect(U0, U1, VF - .3, VF), 3.4, 4.5)
    f = 10 if cerca else 3
    for i in range(f):
        v1 = VF - 1.4 - i * 7.6 / f; M.prisma('madera-banca' if cerca else 'concreto-grada', T.rect(U0 + .6, U1 - .6, VE, v1), 3.4 + 4 * i / f, 3.4 + 4 * (i + 1) / f)
    M.prisma('cal-blanca', T.rect(U0, U1, VE - 1, VE), 3.0, 11.2)
    for u in (U0, U1 - .4): M.prisma('cal-blanca', T.rect(u, u + .4, VE, VF), 3.0, 5.2)
    LO = [(-23.0, -5.6), (22.6, -5.6), (27.5, -1.5), (24.5, 5.8), (23.5, 7.2), (-23.5, 7.2), (-30.5, 6.2), (-29.8, 3.0)]; zc = lambda v: 11.3 + (v + 5.6) * .09
    t3 = lambda u, v, dz=0: (*T(u, v), zc(v) + dz)
    M.cara('concreto-cubierta', [t3(*p, .28) for p in LO]); M.cara('cal-blanca', [t3(*p) for p in LO[::-1]])
    for a, b in zip(LO, LO[1:] + LO[:1]): M.cara('cal-blanca', [t3(*a, -.35), t3(*b, -.35), t3(*b, .5), t3(*a, .5)]); M.cara('cal-blanca', [t3(*b, -.35), t3(*a, -.35), t3(*a, .5), t3(*b, .5)])
    for k in range(8 if cerca else 4):                    # vigas del voladizo, más altas hacia la espalda
        u = -23 + 45.4 * k / (7 if cerca else 3); s3 = lambda du, v, dz: (*T(u + du, v), zc(v) + dz); c = [(-4.6, -2.2), (7.0, -.35), (7.0, .0), (-4.6, .0)]
        M.cara('cal-blanca', [s3(.18, *p) for p in c][::-1]); M.cara('cal-blanca', [s3(-.18, *p) for p in c]); M.cara('cal-blanca', [s3(.18, *c[0]), s3(.18, *c[1]), s3(-.18, *c[1]), s3(-.18, *c[0])][::-1])
        M.cara('cal-blanca', [(*T(u + a, v), zc(v) + .45) for a, v in ((-.15, 7.0), (-.15, -5.4), (.15, -5.4), (.15, 7.0))])
    W = Muro(M, T(U0, VE - 1), T(U1, VE - 1))
    for i in range(12 if cerca else 6): c = W.L * (i + .5) / (12 if cerca else 6); W.rect('vidrio', c - 1.2, c + 1.2, 1.2, 2.6, .04); W.rect('vidrio', c - 1.2, c + 1.2, 5.6, 7.2, .04); cerca and W.bloque('cal-blanca', c - W.L / 24 - .15, c - W.L / 24 + .15, -1, 11, .3)
    W = Muro(M, T(U1, VF), T(U0, VF))
    for i in range(9): c = W.L * (i + .5) / 9; W.rect('vidrio', c - 1.1, c + 1.1, 1.6, 2.6, .04)

    # Portada norte: dos torres pareadas y estrías verticales
    for x, y, g in ((26.8, 96.3, 80), (37.7, 92.8, 60)):
        Q = Marco(x, y, g); M.prisma('cal-blanca', Q.rect(-1.5, 1.5, -.55, .55), -3, 18); M.prisma('cal-blanca', Q.rect(-1.9, 1.1, -1.15, -.55), -3, 14.5); M.prisma('cal-blanca', Q.rect(-2.8, 2.2, -1.5, 1.5), -3, 4.3, 'concreto-piso')
    M.prisma('cal-blanca', Marco(31.8, 92.8, 70).rect(-.8, .8, -.6, .6), -3, 5.2)
    # Cuerpos salientes del occidente y del sur
    for P_ in ([(-72, 38), (-79, 14), (-71.5, 11), (-66, 35)], [(-80.5, -38.5), (-68.5, -71.5), (-60.5, -67), (-72, -38.5)], [(-37, -90), (-33, -104), (-17, -101), (-17, -94)], [(75, 62), (81, 38), (76.5, 38), (72, 60)]):
        M.prisma('cal-blanca', P_, -3, 4.3, 'concreto-piso')
        for i, (a, b) in enumerate(zip(P_, P_[1:] + P_[:1])):
            if i < 3: N = Muro(M, *((a, b) if area(P_) > 0 else (b, a))); N.bloque('cal-blanca', 0, N.L, 4.3, 5.4, 0, -.3)

    # Edificio anexo del oriente, de dos pisos y teja
    E = Marco(0, 0, 28.0); pu = [E.inv(*p) for p in [(80.5, 12), (85.5, 2.6), (126.7, 24.8), (113, 11.8), (102.4, 6), (100, 10.3)]]
    v0, v1 = pu[1][1], pu[0][1] - .4; u0, u1 = 76.5, 122.5
    for (a, b, c, d) in ((u0, u1, v0, v1), (E.inv(100, 10.3)[0], E.inv(113, 11.8)[0], E.inv(102.4, 6)[1], v0 + .5)):
        M.prisma('cal-blanca', E.rect(a, b, c, d), -3, 6.6); r = (d - c) / 2 + .5; k = (c + d) / 2; e = lambda u, v, z: (*E(u, v), z); A_, B_ = a - .5, b + .5; K = min(r, (b - a) / 2)
        g = [e(A_, c - .5, 6.5), e(B_, c - .5, 6.5), e(B_, d + .5, 6.5), e(A_, d + .5, 6.5), e(A_ + K, k, 8.6), e(B_ - K, k, 8.6)]
        for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)): M.cara('teja', [g[i] for i in f])
    for a, b in (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1))):
        W = Muro(M, E(*a), E(*b)); j = max(2, round(W.L / 3.8)); W.ventanas('vidrio', 2, j, 1.5, 1.5, 1.0, 3.1, None, 0, W.L, .04)
    return M
