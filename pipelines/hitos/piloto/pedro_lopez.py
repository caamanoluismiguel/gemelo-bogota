"""Edificio Pedro A. López. Planta: Catastro. Fachada: alzado fotográfico de la ficha de inventario del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco, revolucion

PROCEDENCIA = ('MEDIDO: planta con sus dos portadas salientes (44,0 por 48,3 m) y patio, Catastro Bogotá (606535, 606536). '
               'DEDUCIDO: alturas, ocho ejes de ventanas dobles, pilastras y columnas, por proporción con el ancho de 44 m en el alzado de la ficha de inventario 003110009001 del IDPC (sisbic.idpc.gov.co). '
               'SUPUESTO: fachada sur y cubierta, que no salen en las fotos; número de ejes de los costados, aproximado.')
HUELLAS = [606535, 606536]
FOTOS = ['Ficha de inventario IDPC 003110009001 (referencia, no Commons)']
ORIGEN = (-74.0742, 4.6016)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.3, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((206, 180, 128), .9, 0), 'piedra-clara': ((220, 199, 152), .9, 0), 'piedra-junta': ((142, 120, 80), .95, 0), 'vidrio': ((66, 76, 84), .2, .2),
           'hierro': ((40, 38, 36), .6, .3), 'bronce': ((128, 96, 46), .5, .5), 'concreto-cubierta': ((150, 146, 136), .95, 0), 'verdin': ((74, 88, 76), .8, 0)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pedro-lopez-huella.json')))['piezas']}
A, B, C, D = (19.22, 3.13), (-18.31, 26.09), (-43.51, -15.09), (-6.08, -37.99)      # A-B es la avenida Jiménez
G = math.degrees(math.atan2(B[1] - A[1], B[0] - A[0])); m = Marco(*A, G)           # u de oriente a occidente, v negativo hacia la calle
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(60, -34, 1.7), cam(24, 4, 8.2), 28), (cam(60, -50, 48), cam(20, 20, 6), 32), (cam(20, -15, 1.7), cam(9, 0, 9), 24)]
SOL = 160
ZT, ZE, ZC, ZA = 4.2, 13.9, 15.2, 18.3             # zócalo almohadillado, entablamento, cornisa y remate


def calado(W, mat, s0, s1, z0, z1, H, hondo, cerca, d=0.0, juntas=(), mj=None):
    """Muro con huecos de verdad. H = [(s0, s1, z0, z1, material del fondo)]."""
    M, g = W.M, W.g
    if not cerca:
        W.rect(mat, s0, s1, z0, z1, d)
        for h in H: W.rect(h[4], *h[:4], d + .04)
        return
    Z = sorted({z0, z1, *[h[2] for h in H], *[h[3] for h in H]})

    def libre(a, b, zm):
        x = a; r = []
        for h in sorted(H):
            if h[2] < zm < h[3]:
                if h[0] > x: r.append((x, h[0]))
                x = h[1]
        return r + ([(x, b)] if x < b else [])
    for a, b in zip(Z, Z[1:]):
        for p, q in libre(s0, s1, (a + b) / 2): W.rect(mat, p, q, a, b, d)
    for z in juntas:
        for p, q in libre(s0, s1, z): W.rect(mj, p, q, z - .035, z + .035, d + .02)
    e = d - hondo
    for a, b, c, f, x in H:
        for q in ([(a, e, c), (a, e, f), (a, d, f), (a, d, c)], [(b, d, c), (b, d, f), (b, e, f), (b, e, c)], [(a, e, c), (a, d, c), (b, d, c), (b, e, c)], [(b, e, f), (b, d, f), (a, d, f), (a, e, f)]):
            M.cara(mat, [g(*p) for p in q])
        W.rect(x, a, b, c, f, e)


def hacer(cerca=True):
    M = Malla('pedro-lopez')

    def ejes(W, cs, salta=()):
        """Ventanas dobles en cinco pisos, sobre los ejes cs."""
        bajo = [(c + k - .62, c + k + .62, .35, 2.95, 'hierro') for i, c in enumerate(cs) if i not in salta for k in (-.88, .88)]
        alto = [(c + k - .62, c + k + .62, a, b, x) for c in cs for k in (-.88, .88) for a, b, x in ((4.55, 6.75, 'hierro'), (7.9, 10.05, 'vidrio'), (11.25, 13.3, 'vidrio'))]
        atico = [(c + k - .62, c + k + .62, 15.55, 16.75, 'vidrio') for c in cs for k in (-.88, .88)]
        W.rect('piedra', 0, W.L, -3, 0, 0)
        calado(W, 'piedra-clara', 0, W.L, 0, ZT - .75, bajo, .4, cerca, 0, [.5, 1.0, 1.5, 2.0, 2.5, 3.0], 'piedra-junta')
        calado(W, 'piedra', 0, W.L, ZT - .75, ZE, alto, .38, cerca)
        calado(W, 'piedra', .35, W.L - .35, ZE, ZA, atico, .3, cerca, -.35)
        M.cara('piedra-clara', [W.g(0, 0, ZC), W.g(W.L, 0, ZC), W.g(W.L - .35, -.35, ZC), W.g(.35, -.35, ZC)])
        W.bloque('piedra-clara', 0, W.L + .12, ZT - .75, ZT - .1, .12); W.bloque('piedra-clara', 0, W.L + .25, ZT - .1, ZT + .1, .25)
        W.bloque('piedra', 0, W.L + .1, ZE, ZC - .75, .1)
        W.cornisa('piedra-clara', ZC - .75, .75, 1.0, pasos=3 if cerca else 1, dentil=.55 if cerca and W is N else 0)
        W.bloque('piedra-clara', 0, W.L + .15, 17.15, 17.45, .15, -.4); W.bloque('piedra-clara', 0, W.L, 18.1, ZA + .02, -.2, -.7)
        if not cerca: return
        W.bloque('piedra-clara', 0, W.L + .12, -.5, .32, .12)
        for c in cs:
            for z in (4.5, 7.85, 11.2): W.bloque('piedra-clara', c - 1.7, c + 1.7, z - .16, z, .16)
            W.bloque('piedra-clara', c - 1.7, c + 1.7, 13.35, 13.5, .1); W.rect('piedra-clara', c - 1.5, c + 1.5, 10.35, 10.95, .05)
            for k in (-.88, .88):
                for z, x in ((5.8, 'bronce'), (9.3, 'piedra-junta'), (12.6, 'piedra-junta')): W.rect(x, c + k - .62, c + k + .62, z - .04, z + .04, -.33)
                for z0, z1 in ((8, 10), (11.3, 13.25)): W.rect('piedra-junta', c + k - .03, c + k + .03, z0, z1, -.33)
                for t in (-.31, 0, .31) if W is N or W is O else (): W.rect('piedra-junta', c + k + t - .02, c + k + t + .02, 4.6, 6.7, -.34)
                if W is N or W is O:
                    for t in (-.31, 0, .31): W.rect('piedra-junta', c + k + t - .02, c + k + t + .02, .4, 2.9, -.36)

    def capitel(x, y, z0, z1, r):
        revolucion(M, 'piedra-clara', x, y, [(r * .9, z0), (r * 1.12, z0 + (z1 - z0) * .35), (r * .98, z0 + (z1 - z0) * .4), (r * 1.3, z0 + (z1 - z0) * .75), (r * 1.1, z0 + (z1 - z0) * .8), (r * 1.6, z1)], 12 if cerca else 6)

    def pilastra(W, s):
        W.bloque('piedra-clara', s - .75, s + .75, ZT + .1, ZT + .7, .42); W.bloque('piedra', s - .58, s + .58, ZT + .7, 12.7, .28)
        if cerca: W.bloque('piedra-clara', s - .62, s + .62, 12.7, 13.3, .36); W.bloque('piedra-clara', s - .72, s + .72, 13.3, 13.75, .46); 
        W.bloque('piedra-clara', s - .8, s + .8, 13.75 if cerca else 12.7, ZE, .54)
        if cerca or W is N: W.bloque('piedra', s - .6, s + .6, ZC, 17.15, -.12, -.35); W.bloque('piedra-clara', s - .7, s + .7, 17.45, ZA + .1, 0, -.6)
        if cerca:
            for k in (-.3, .3): W.rect('piedra-junta', s + k - .04, s + k + .04, ZT + 1.2, 12.3, .3)

    N, O, S, E = Muro(M, A, B), Muro(M, B, C), Muro(M, C, D), Muro(M, D, A)
    LN = N.L
    ejes(N, [3.5, 9.0, 14.0, 19.2, LN - 19.2, LN - 14.0, LN - 9.0, LN - 3.5], (1, 6))
    for s in (.75, 16.6, LN / 2, LN - 16.6, LN - .75): pilastra(N, s)
    for W, n in ((O, 9), (S, 8), (E, 9)):
        a = (W.L - 3) / n; ejes(W, [1.5 + a * (i + .5) for i in range(n)])
        for i in range(n + 1):
            if W is O or cerca and i in (0, n) or cerca and W is E or i in (0, n): pilastra(W, min(max(1.5 + a * i, .75), W.L - .75))

    # Portadas salientes con dos columnas corintias de tres pisos
    for s0 in (6.0, LN - 12.0):
        s1, d = s0 + 6.0, 1.6; c = (s0 + s1) / 2
        F = Muro(M, N.l.p(s0, d), N.l.p(s1, d))
        for a, b in (((s0, 0), (s0, d)), ((s1, d), (s1, 0))):
            T = Muro(M, N.l.p(*a), N.l.p(*b)); T.rect('piedra-clara', 0, T.L, -3, ZT, 0)
        F.rect('piedra', 0, 6, -3, 0, 0)
        calado(F, 'piedra-clara', 0, 6, 0, ZT, [(1.5, 4.5, .1, 3.05, 'bronce')], 1.0, cerca, 0, [.5, 1, 1.5, 2, 2.5, 3], 'piedra-junta')
        M.cara('piedra-clara', [N.g(s0, d, ZT), N.g(s1, d, ZT), N.g(s1, .3, ZT), N.g(s0, .3, ZT)])
        F.bloque('piedra-clara', -.15, 6.15, ZT - .1, ZT + .15, .25, -1.3); F.bloque('piedra-clara', -.08, 6.08, ZT - .8, ZT - .65, .1, -1.55)
        if cerca:
            F.bloque('piedra-clara', 1.1, 4.9, 3.05, 3.3, .18)
            for k in (1.5, 2.5, 3.5, 4.5): F.rect('hierro', k - .05, k + .05, .1, 3.05, -.96)
            for k in (2.0, 3.0, 4.0):
                for z in (.4, 1.3): F.rect('hierro', k - .3, k + .3, z, z + .7, -.96)
            F.rect('hierro', 1.5, 4.5, 2.3, 2.4, -.95)
            for k in (.75, 5.25): F.bloque('verdin', k - .16, k + .16, 2.2, 2.9, .35, .08)
        for k in (.72, 5.28):
            x, y = F.l.p(k, -.75); r = .56
            F.bloque('piedra-clara', k - .72, k + .72, ZT + .15, ZT + .5, -.03, -1.47)
            revolucion(M, 'piedra-clara', x, y, [(.72, ZT + .5), (.72, ZT + .68), (r, ZT + .85)], 14 if cerca else 6)
            n = 24 if cerca else 8; q = [(x + r * (.9 if cerca and i % 2 else 1) * math.cos(2 * math.pi * i / n), y + r * (.9 if cerca and i % 2 else 1) * math.sin(2 * math.pi * i / n)) for i in range(n)]
            for i in range(n):
                a, b = q[i], q[(i + 1) % n]; t = lambda p: (x + (p[0] - x) * .86, y + (p[1] - y) * .86)
                M.cara('piedra', [(*a, ZT + .85), (*b, ZT + .85), (*t(b), 12.6), (*t(a), 12.6)])
            capitel(x, y, 12.6, 13.75, r); F.bloque('piedra-clara', k - .85, k + .85, 13.7, 13.95, .1, -1.6)
            revolucion(M, 'verdin', x, y, [(.2, 16.35), (.42, 16.55), (.5, 16.95), (.2, 17.2), (.28, 17.35), (0, 17.6)], 10 if cerca else 5)
            F.bloque('piedra', k - .55, k + .55, ZC + .2, 16.4, -.2, -1.6)
        F.bloque('piedra', 0, 6, 13.95, 14.6, 0, -1.58)
        for i in range(3): F.bloque('piedra-clara', -.33 * (i + 1), 6 + .33 * (i + 1), 14.6 + .27 * i, 14.87 + .27 * i, .33 * (i + 1), -1.1)
        if cerca:
            for i in range(11): F.bloque('piedra-clara', .15 + i * .54, .4 + i * .54, 14.42, 14.6, .24)

    # Cubierta alrededor del patio
    c4 = [D, A, B, C]; H = [(-11.54, -12.62), (-6.06, -3.67), (-18.84, 4.15), (-24.32, -4.79)]; W = Muro(M, D, A)
    for i in range(4):
        j = (i + 1) % 4; z = 17.3
        M.cara('concreto-cubierta', [(*c4[i], z), (*c4[j], z), (*H[j], z), (*H[i], z)]); M.cara('piedra', [(*H[j], 9), (*H[i], 9), (*H[i], z), (*H[j], z)])
        q = Muro(M, c4[j], c4[i]); q.rect('piedra', .5, q.L - .5, 17.3, ZA, .7)
    M.cara('vidrio', [(*p, 9.0) for p in H])
    for u in (.3, N.L - 1.3):                          # machones que cierran las esquinas del ático
        for v in (.3, O.L - 1.3): M.prisma('piedra', m.rect(u, u + 1, v, v + 1), ZC, 18.25)
    return M
