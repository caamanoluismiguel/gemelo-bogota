"""Velódromo Primero de Mayo. Edificaciones: Catastro. Pista, tribunas, óvalo de patinaje y plazoleta: imagen satelital y fotos del IDRD."""
import json, math, os
from piezas import Malla, Marco, Muro, barra, revolucion, area

PROCEDENCIA = ('MEDIDO: planta de las dos edificaciones sobre la tribuna nororiental, Catastro Bogotá (UAECD, CC BY 4.0). Catastro no tiene ni la pista ni las tribunas. '
               'DEDUCIDO: trazado de la pista (unos 175 m por 80 m), tribunas, óvalo de patinaje, cancha y plazoleta redonda, calcados de la imagen satelital World Imagery (Esri) y corridos 4 m para casar con Catastro; casetas de ladrillo con franja de ventanas, pista amarilla con banda azul y líneas, graderías grises con escaleras amarillas y barandas en la foto «Tribuna principal Velódromo Primero de Mayo» y en las del IDRD publicadas en '
               'https://bogota.gov.co/mi-ciudad/cultura-deporte-y-recreacion/alcaldia-penalosa-remodelo-velodromo-primero-de-mayo . '
               'SUPUESTO: alto exacto del peralte (3,4 m en curva y 0,9 m en recta), alto y número de gradas, alto y lugar de las cuatro torres de luz, lugar exacto de la línea de meta y alto de las edificaciones.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 9.6, 'altura_que': 'las edificaciones sobre la tribuna; las torres de luz llegan a unos 20 m', 'altura_tipo': 'supuesta'}
COLORES = {'concreto-pista': ((236, 188, 62), .8, 0), 'concreto': ((168, 165, 158), .9, 0), 'concreto-grada': ((128, 134, 144), .9, 0), 'cesped': ((92, 124, 58), .95, 0),
           'concreto-claro': ((222, 218, 206), .85, 0), 'ladrillo-patin': ((168, 62, 54), .9, 0), 'metal-amarillo': ((232, 178, 40), .5, .1), 'metal-verde': ((40, 78, 62), .6, .2),
           'ladrillo': ((150, 78, 54), .9, 0), 'metal-azul': ((66, 150, 196), .7, 0)}
ORIGEN = (-74.08877, 4.57347)
HUELLAS = [87543, 87324]
FOTOS = ['File:Tribuna principal Velódromo Primero de Mayo.jpg', 'File:Velodromo Primero de Mayo Bogotá.jpg', 'File:Velodromo Primero de Mayo en Bogotá.jpg']
P = {p['id']: [tuple(q) for q in p['planta']] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'velodromo-huella.json')))['piezas']}
E = Marco(-44, -48, -41)                    # u hacia el suroriente, v hacia el nororiente
cam = lambda u, v, z: (*E(u, v), z)
R, H, ANCHO = 40.3, 47.5, 8.0               # radio exterior, media recta y ancho de la pista
CAMARAS = [(cam(38, 26, 3.4), cam(-32, 39, 1.6), 22), (cam(120, -105, 95), cam(0, 0, 0), 32), (cam(-26, 27, 2.6), cam(20, 47, 4.6), 26)]
SOL = 60
SUELO_EN = [E(u, v) for u in (-60, -30, 0, 30, 60) for v in (-20, 0, 20)]


def ovalo(r, h, n):
    """Estadio de radio r y media recta h: (u, v, normal u, normal v, qué tanto está en curva)."""
    q = []
    for sg in (1, -1):
        for i in range(n + 1):
            t = -math.pi / 2 + math.pi * i / n
            k = min(1, .45 + 2.2 * min(i, n - i) / n)
            c, s = math.cos(t) * sg, math.sin(t) * sg
            q.append((sg * h + r * c, r * s, c, s, k))
        for f, k in ((.78, .3), (.5, .1), (0, 0), (-.5, .1), (-.78, .3)): q.append((sg * h * f, sg * r, 0, sg, k))
    return q


def hacer(cerca=True):
    M = Malla('velodromo')
    n = 22 if cerca else 9
    O = ovalo(R, H, n); N = len(O)
    g = lambda i, d, z: (*E(O[i % N][0] + O[i % N][2] * d, O[i % N][1] + O[i % N][3] * d), z)
    alto = lambda i: .9 + 2.5 * O[i % N][4] ** 1.3
    def anillo(m, f):
        for i in range(N):
            (d0, a0, d1, a1), (c0, b0, c1, b1) = f(i), f(i + 1)
            M.cara(m, [g(i, d1, a1), g(i, d0, a0), g(i + 1, c0, b0), g(i + 1, c1, b1)][::-1] if d0 <= d1 else [g(i, d0, a0), g(i, d1, a1), g(i + 1, c1, b1), g(i + 1, c0, b0)][::-1])
    # Campo y pista peraltada: la sección se curva hacia arriba
    borde = [g(i, -ANCHO, 0)[:2] for i in range(N)]
    M.cara('cesped', [(*p, .05) for p in (borde if area(borde) > 0 else borde[::-1])])
    anillo('metal-azul', lambda i: (-ANCHO - .1, .1, -ANCHO + .7, .12))
    for a, b, za, zb in ((0, .35, 0, .22), (.35, .7, .22, .58), (.7, 1, .58, 1)):
        anillo('concreto-pista', lambda i: (-ANCHO + .7 + (ANCHO - .7) * a, .12 + (alto(i) - .12) * za, -ANCHO + .7 + (ANCHO - .7) * b, .12 + (alto(i) - .12) * zb))
    def zp(t, h):                           # alto de la pista a t (0 adentro, 1 afuera)
        return .15 + (h - .12) * (t / .35 * .22 if t < .35 else .22 + (t - .35) / .35 * .36 if t < .7 else .58 + (t - .7) / .3 * .42)
    for m, t in (('metal-verde', .03), ('ladrillo-patin', .13), ('metal-azul', .36)) if cerca else ():      # líneas negra, roja y azul
        anillo(m, lambda i: (-ANCHO + .7 + (ANCHO - .7) * t, zp(t, alto(i)), -ANCHO + .8 + (ANCHO - .7) * t, zp(t + .0137, alto(i))))
    for t0, t1 in ((0, .35), (.35, .7), (.7, .99)):      # meta, frente a la tribuna principal
        q = [(-.45, t0), (.45, t0), (.45, t1), (-.45, t1)]; M.cara('concreto-claro', [(*E(u, R - ANCHO + .7 + (ANCHO - .7) * t), zp(t, .9) + .03) for u, t in q])
    # Bordillo, andén exterior y talud
    anillo('concreto', lambda i: (0, alto(i), .001, alto(i) + .3)); anillo('concreto', lambda i: (.001, alto(i) + .3, .35, alto(i) + .3))
    for i in range(N): M.cara('concreto', [g(i, .35, alto(i) - .25), g(i + 1, .35, alto(i + 1) - .25), g(i + 1, .35, alto(i + 1) + .3), g(i, .35, alto(i) + .3)])
    anillo('concreto', lambda i: (.35, alto(i) - .25, 2.6, alto(i) - .25))
    anillo('cesped', lambda i: (2.6, alto(i) - .25, 9, -3))
    # Baranda amarilla
    for i in range(N):
        a, b = g(i, .18, alto(i) + 1.2), g(i + 1, .18, alto(i + 1) + 1.2); barra(M, 'metal-amarillo', a, b, .07 if cerca else .1, 4 if cerca else 3)
        if cerca:
            m = max(1, round(math.dist(a, b) / 3))
            for k in range(m):
                p = [a[j] + (b[j] - a[j]) * k / m for j in range(3)]; barra(M, 'metal-amarillo', (p[0], p[1], p[2] - .92), p, .05, 3)

    # Tribunas de las dos rectas
    filas = 11 if cerca else 4; Z0, Z1, V0, V1 = .95, 5.4, 42.9, 51.4
    def tribuna(sg, u0, u1, fondo):
        q = lambda u, v: E(u, sg * v)
        caja = lambda m, a, b, c, d, z0, z1, t=None: M.prisma(m, [q(a, c), q(b, c), q(b, d), q(a, d)], z0, z1, t)
        for k in range(filas):
            v = V0 + (V1 - V0) * k / filas; z = Z0 + (Z1 - Z0) * (k + 1) / filas
            c = [(*q(u0, v), z - (Z1 - Z0) / filas), (*q(u1, v), z - (Z1 - Z0) / filas), (*q(u1, v), z), (*q(u0, v), z)]
            M.cara('concreto', c if sg < 0 else c); w = V0 + (V1 - V0) * (k + 1) / filas
            c = [(*q(u0, v), z), (*q(u1, v), z), (*q(u1, w), z), (*q(u0, w), z)]
            M.cara('concreto-grada', c if sg > 0 else c[::-1])
            for u in ((u0, 1), (u1, -1)):     # costados
                c = [(*q(u[0], v), -3), (*q(u[0], w), -3), (*q(u[0], w), z), (*q(u[0], v), z)]
                M.cara('concreto', c if u[1] * sg < 0 else c[::-1])
        for j in range(6 if cerca else 0):    # escaleras con filo amarillo
            u = u0 + 4 + (u1 - u0 - 8) * j / 5
            for k in range(filas):
                v = V0 + (V1 - V0) * k / filas; z = Z0 + (Z1 - Z0) * k / filas; h = (Z1 - Z0) / filas
                caja('metal-amarillo', u - .7, u + .7, v - .42, v, z + .02, z + h / 2 + .02)
        caja('concreto', u0, u1, V1, V1 + .5, -3, Z1 + fondo)
        caja('concreto', u0, u1, V0 - .3, V0 - .08, 0, Z0 + .55)
        if cerca:
            barra(M, 'metal-verde', (*q(u0, V0 - .19), Z0 + 1.0), (*q(u1, V0 - .19), Z0 + 1.0), .05, 3)
            for j in range(40): u = u0 + (u1 - u0) * (j + .5) / 40; barra(M, 'metal-verde', (*q(u, V0 - .19), Z0 + .5), (*q(u, V0 - .19), Z0 + 1.0), .04, 3)
    tribuna(1, -57, 57, .25); tribuna(-1, -55, 57, 1.9)
    # Gradas bajas de la curva noroccidental
    for i in range(N):
        a, b = O[i], O[(i + 1) % N]
        if a[0] < -H - 1 and b[0] < -H - 1:
            for k in range(3):
                z = lambda j: alto(j) - .25 + .42 * (k + 1); d = 2.6 + .85 * k
                M.cara('concreto', [g(i, d, z(i) - .42), g(i + 1, d, z(i + 1) - .42), g(i + 1, d, z(i + 1)), g(i, d, z(i))][::-1])
                M.cara('concreto-grada', [g(i, d, z(i)), g(i, d + .85, z(i)), g(i + 1, d + .85, z(i + 1)), g(i + 1, d, z(i + 1))])
            M.cara('concreto', [g(i, 5.15, -3), g(i + 1, 5.15, -3), g(i + 1, 5.15, alto(i + 1) + 1.01), g(i, 5.15, alto(i) + 1.01)])

    # Edificaciones sobre la tribuna nororiental
    for k, z in ((87543, 9.3), (87324, 9.1)):
        p = P[k] if area(P[k]) > 0 else P[k][::-1]
        M.prisma('ladrillo', p, -3, z, 'concreto')
        c = [sum(x[j] for x in p) / len(p) for j in (0, 1)]
        M.prisma('concreto-grada', [(x + (x - c[0]) * .03, y + (y - c[1]) * .06) for x, y in p], z, z + .3, base=True)
        for a, b in zip(p, p[1:] + p[:1]):
            W = Muro(M, a, b)
            if W.L < 9: continue
            m = max(1, round(W.L / 9))
            for j in range(m):              # franja de ventanas con dintel amarillo, entre machones de ladrillo
                a_, b_ = W.L * j / m + .5, W.L * (j + 1) / m - .5; W.rect('metal-verde', a_, b_, 6.7, 8.4, .04)
                if not cerca: W.rect('metal-amarillo', a_, b_, 8.5, 8.85, .05); continue
                W.bloque('metal-amarillo', a_, b_, 8.45, 8.8, .12); W.bloque('ladrillo', a_, b_, 6.5, 6.7, .1)
                for k in range(1, 5): x = a_ + (b_ - a_) * k / 5; W.rect('concreto', x - .04, x + .04, 6.7, 8.4, .07)

    # Óvalo de patinaje con su cancha: unidades en metros dentro del campo
    C = Marco(-28, -62.8, -41)
    def disco(m, r, h, z, r1=None):
        A = ovalo(r, h, 14 if cerca else 7); p = [C(a[0], a[1]) for a in A]
        if r1 is None: M.cara(m, [(*x, z) for x in p]); return
        q = [C(a[0], a[1]) for a in ovalo(r1, h, 14 if cerca else 7)]
        for i in range(len(p)): j = (i + 1) % len(p); M.cara(m, [(*q[i], z), (*p[i], z), (*p[j], z), (*q[j], z)])
    disco('ladrillo-patin', 26.6, 25, .12, 25.6); disco('ladrillo-patin', 22, 25, .13, 15); disco('concreto', 22.35, 25, .18, 22); disco('concreto', 15, 25, .18, 14.7)
    M.prisma('concreto-claro', C.rect(-23, 23, -12.5, 12.5), 0, .16)
    r = C.rect(-23, 23, -12.5, 12.5)
    for a, b in zip(r, r[1:] + r[:1]):
        W = Muro(M, a, b); W.bloque('concreto-claro', 0, W.L, .16, .9, -.05, -.25)
        barra(M, 'concreto-claro', W.g(0, -.15, 1.3), W.g(W.L, -.15, 1.3), .06, 3)
        if cerca:
            e = W.L < 30; z = 5 if e else 1.3; m = 8 if e else 14
            for j in range(m): barra(M, 'concreto-claro', W.g(W.L * j / m, -.15, .8), W.g(W.L * j / m, -.15, z), .06, 3)
            if e:
                for z in (2.6, 3.8, 5): barra(M, 'concreto-claro', W.g(0, -.15, z), W.g(W.L, -.15, z), .05, 3)
    # Plazoleta redonda con tres graderías bajas
    x, y = -79.6, -17.3
    T = lambda r, t, z: (x + r * math.cos(t), y + r * math.sin(t), z)
    m = 24 if cerca else 12
    M.cara('concreto', [T(10.8, 2 * math.pi * i / m, .15) for i in range(m)])
    for t0, t1 in ((85, 215), (232, 312), (-22, 42)):
        s = max(2, round((t1 - t0) / (13 if cerca else 32)))
        for i in range(s):
            a, b = math.radians(t0 + (t1 - t0) * i / s), math.radians(t0 + (t1 - t0) * (i + 1) / s)
            for k in range(3):
                r0, r1 = 10.8 + 1.5 * k, 12.3 + 1.5 * k; z = .5 * (k + 1)
                M.cara('concreto', [T(r0, b, z - .5), T(r0, a, z - .5), T(r0, a, z), T(r0, b, z)]); M.cara('concreto-claro', [T(r0, a, z), T(r1, a, z), T(r1, b, z), T(r0, b, z)])
                for t, sg in ((a, 1), (b, -1)):
                    if (i == 0 and sg > 0) or (i == s - 1 and sg < 0): M.cara('concreto', [T(r0, t, 0), T(r1, t, 0), T(r1, t, z), T(r0, t, z)][::sg])
            M.cara('concreto', [T(15.3, a, 0), T(15.3, b, 0), T(15.3, b, 1.5), T(15.3, a, 1.5)])
    # Senderos de concreto
    def camino(p, w=1.6):
        for (a, b), (c, d) in zip(p, p[1:]):
            L = math.dist((a, b), (c, d)); s, t = -(d - b) / L * w / 2, (c - a) / L * w / 2
            M.cara('concreto', [(a - s, b - t, .09), (c - s, d - t, .09), (c + s, d + t, .09), (a + s, b + t, .09)])
    camino([(-90, -26), (-93, -30), (-91, -47), (-64, -76)]); camino([(-71, -8), (-56, -5), (-45, -15), (-24, -32)]); camino([(-74, -11), (-63, 4)], 3)
    # Torres de luz
    for u, v in ((-44, 56), (44, 56), (-44, -56), (44, -56)):
        a = E(u, v); revolucion(M, 'metal-verde', *a, [(.32, -3), (.16, 19.5), (0, 19.5)], 6 if cerca else 4)
        F = Marco(*a, -41); M.prisma('concreto-claro', F.rect(-1.5, 1.5, -.25, .25), 18.6, 20, base=True)
    return M


SOMBRA_EXTRA = [(*E(u, v), 1.2, 19.8) for u, v in ((-44, 56), (44, 56), (-44, -56), (44, -56))]   # torres de luz
