"""CEFE Chapinero: losas de concreto claro que se corren a un lado y al otro, unidas por una escalera exterior que da la vuelta. Planta: Catastro."""
import json, math, os
from piezas import Malla, Marco, Muro

PROCEDENCIA = ('MEDIDO: rectángulo de 39 m por 31,6 m, Catastro Bogotá. '
               'CITADO: 45 m de altura y diez pisos (xataka.com.co). '
               'DEDUCIDO: nivel, grueso y vuelo de cada losa en el corte del proyecto y las fotos de noticiasarquitectura.info y revistaaxxis.com.co, llevados a escala con los 45 m; recorrido de la escalera, barandas de vidrio, pisos de ladrillo y jardineras en esas fotos y en la de bogota.gov.co tomada desde la carrera 11. '
               'SUPUESTO: tramos de la escalera por el costado suroccidental, visto solo en parte; ancho de los vanos en la cubierta; pisos bajos, tapados por los árboles; reparto exacto de vidrio y muro en el núcleo. No se modelan las piscinas ni el sótano.')
HUELLAS = [522457, 522459, 522460, 522455, 522458]
FOTOS = []                                                     # las de Commons revisadas no muestran el exterior
ORIGEN = (-74.05284, 4.66531)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 45, 'altura_que': 'el volumen de la cubierta', 'altura_tipo': 'citada', 'altura_fuente': 'Xataka Colombia'}
COLORES = {'concreto-claro': ((226, 214, 194), .9, 0), 'concreto-cielo': ((196, 174, 146), .95, 0), 'ladrillo-piso': ((158, 106, 86), .95, 0), 'vidrio-oscuro': ((70, 88, 92), .15, .2),
           'vidrio-baranda': ((156, 180, 178), .15, .1), 'grava': ((92, 92, 92), 1, 0), 'follaje': ((88, 104, 60), 1, 0)}
F = Marco(-8.65, 26.85, math.degrees(math.atan2(-20.65, 33.18)))   # u desde la carrera 11 hacia el oriente; v hacia adentro desde la calle 82
LU, LV, E = 39.0, 31.6, 2.6                                     # planta y ancho de la escalera
G = lambda u, v: F(u, -v)
c3 = lambda u, v, z: (*G(u, v), z)
CAMARAS = [(c3(3, -23, 2), c3(14, 5, 25), 19), (c3(-34, -52, 78), c3(18, 14, 19), 36), (c3(-24, 44, 8), c3(8, 20, 27), 24)]
SOL = 120
# Losas: nivel del piso, grueso, de u a u. Las que salen a la carrera 11 empiezan en 0; las otras llegan al fondo.
LOSAS = [(40.5, 1, E, LU), (36, 1, 0, LU - E), (31.4, 1.7, 4.5, LU), (26.4, 1, 0, LU - E), (22.2, 1, E, LU), (18.1, 1, 0, LU - E), (13, 1, 4.5, LU), (8.3, 1, 0, LU - E), (3.9, .8, 25, LU)]


def hacer(cerca=True):
    M = Malla('cefe-chapinero')

    def losa(z1, g, us, vs, lleno=lambda i, k: True, piso='ladrillo-piso', cielo='concreto-cielo', canto='concreto-claro'):
        """Placa por celdas: solo pone los cantos que quedan a la vista."""
        ok = lambda i, k: 0 <= i < len(us) - 1 and 0 <= k < len(vs) - 1 and lleno(i, k); z0 = z1 - g
        for i in range(len(us) - 1):
            for k in range(len(vs) - 1):
                if not ok(i, k): continue
                a, b, c, d = us[i], us[i + 1], vs[k], vs[k + 1]
                M.cara(piso, [c3(a, d, z1), c3(b, d, z1), c3(b, c, z1), c3(a, c, z1)]); M.cara(cielo, [c3(a, c, z0), c3(b, c, z0), c3(b, d, z0), c3(a, d, z0)])
                for (p, q), v in ((((b, c), (a, c)), ok(i, k - 1)), (((a, d), (b, d)), ok(i, k + 1)), (((a, c), (a, d)), ok(i - 1, k)), (((b, d), (b, c)), ok(i + 1, k))):
                    if not v: M.cara(canto, [c3(*p, z0), c3(*q, z0), c3(*q, z1), c3(*p, z1)])

    def baranda(p, q, z, zq=None, h=1.0):
        zq = z if zq is None else zq; M.cara('vidrio-baranda', [c3(*p, z), c3(*q, zq), c3(*q, zq + h), c3(*p, z + h)])
        if cerca: M.cara('concreto-claro', [c3(*p, z + h), c3(*q, zq + h), c3(*q, zq + h + .07), c3(*p, z + h + .07)])

    def mata(u0, u1, v0, v1, z):
        """Jardinera de borde; las matas asoman sobre el canto."""
        n = max(1, round(max(u1 - u0, v1 - v0) / .7)) if cerca else 1; largo = u1 - u0 > v1 - v0
        for i in range(n):
            h, b = .2 + .5 * ((i * 5 + int(z)) % 7) / 6, .06 + .5 * ((i * i + 3 * i + int(z)) % 6) / 5
            a = (u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n, v0, v1) if largo else (u0, u1, v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n)
            M.prisma('follaje', [G(a[0], a[2]), G(a[1], a[2]), G(a[1], a[3]), G(a[0], a[3])], z - b, z + h, base=True)

    def escalera(za, zb, lado):
        """Franja plegada del borde: za en la punta oriental, zb hacia la carrera 11; lado 0 = calle 82, 1 = costado suroccidental."""
        ve, vi = (0, E) if not lado else (LV, LV - E); ga, gb = (1 if za < 36 else 1), 1; zm = (za + zb) / 2; ub = 0 if zb > 1 else 11
        P = [(LU, za), (30.5, za), (24.2, zm), (20.8, zm), (14.5, zb), (ub, zb)]
        if zb < 1: P = P[:-1]
        cara = lambda m, q: M.cara(m, q if not lado else q[::-1])
        for (u0, z0), (u1, z1) in zip(P, P[1:]):
            b0, b1 = max(z0 - 1, 0), max(z1 - 1, 0)
            cara('concreto-claro', [c3(u0, ve, b0), c3(u1, ve, b1), c3(u1, ve, z1), c3(u0, ve, z0)])
            cara('concreto-claro', [c3(u1, vi, b1), c3(u0, vi, b0), c3(u0, vi, z0), c3(u1, vi, z1)])
            cara('concreto-cielo', [c3(u0, vi, b0), c3(u1, vi, b1), c3(u1, ve, b1), c3(u0, ve, b0)])
            if z0 != z1 and cerca:
                n = 12; e = .12 if not lado else -.12
                for i in range(n):
                    a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n; h, k = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
                    cara('ladrillo-piso', [c3(a, ve + e, h), c3(b, ve + e, h), c3(b, vi, h), c3(a, vi, h)]); cara('ladrillo-piso', [c3(b, ve + e, h), c3(b, ve + e, k), c3(b, vi, k), c3(b, vi, h)])
            else: cara('ladrillo-piso', [c3(u0, ve, z0), c3(u1, ve, z1), c3(u1, vi, z1), c3(u0, vi, z0)])
            o = (lambda p, q, z, y: baranda(p, q, z, y)) if not lado else (lambda p, q, z, y: baranda(q, p, y, z)); s = .06 if not lado else -.06
            o((u0, ve + s), (u1, ve + s), z0, z1)
            if z0 != z1 or z0 == zm: o((u0, vi), (u1, vi), z0, z1)
        for u, z in ((LU, za), (ub, zb)):
            if z > 1:
                a, b = (u, vi), (u, ve)
                if (u > 0) == bool(lado): a, b = b, a
                M.cara('concreto-claro', [c3(*a, z - 1), c3(*b, z - 1), c3(*b, z), c3(*a, z)])

    # Plataforma, losas y escalera corrida que baja dando la vuelta
    M.prisma('concreto-claro', [G(0, 0), G(LU, 0), G(LU, LV), G(0, LV)], -3, .05, 'ladrillo-piso')
    for z, g, u0, u1 in LOSAS: losa(z, g, [u0, u1], [E, LV - E])
    Z = [40.5, 36, 31.4, 26.4, 22.2, 18.1, 13, 8.3, 3.9, 0.05]
    for i in range(9): escalera(max(Z[i], Z[i + 1]) if i % 2 == 0 else Z[i + 1], Z[i + 1] if i % 2 == 0 else Z[i], i % 2)
    for z, g, u0, u1 in LOSAS:                                 # barandas y jardineras de las puntas
        occ = u0 == 0; e = .06
        a = 0 if occ else E; b = LV if occ else LV - E
        if u0 < 20: baranda((u0 + e, a), (u0 + e, b), z)
        a, b = (0, LV if z < 40 else LV - E) if not occ else (E, LV - E); baranda((u1 - e, b), (u1 - e, a), z)
        for v, s in ((E, 1), (LV - E, -1)):                    # borde interior, donde la escalera va a otro nivel
            r = (max(u0, 14.5), u1) if occ else (u0, 30.5)
            baranda(*(((r[1], v), (r[0], v)) if s > 0 else ((r[0], v), (r[1], v))), z)
        if occ: mata(-.12, .55, 5, 11, z); mata(-.12, .55, 21, 27.5, z); mata(2.5, 8.8, -.12, .5, z)
        elif u0 < 20: mata(u1 - .55, u1 + .12, 6, 14, z); mata(31.5, 37, -.12, .5, z)

    # Cubierta: patio central y vanos sobre la escalera
    us, vs = [0, 3, 12, 14, 25.5, 28, 37.6, LU], [0, .9, 4.4, 10, 21.5, 27.2, 30.7, LV]
    hueco = {(3, 3), (5, 1), (1, 5)}
    losa(45, .85, us, vs, lambda i, k: (i, k) not in hueco, 'concreto-claro')
    M.prisma('grava', [G(a, b) for a, b in ((1.2, 5.4), (13, 5.4), (13, 26.2), (1.2, 26.2))], 45, 45.12); M.prisma('grava', [G(a, b) for a, b in ((26.5, 5.4), (37.8, 5.4), (37.8, 26.2), (26.5, 26.2))], 45, 45.12)
    M.prisma('grava', [G(a, b) for a, b in ((14, 1.2), (25.5, 1.2), (25.5, 9), (14, 9))], 45, 45.12); M.prisma('concreto-claro', [G(a, b) for a, b in ((16, 4), (20.5, 4), (20.5, 8), (16, 8))], 45.12, 47)
    M.prisma('concreto-claro', [G(a, b) for a, b in ((29, 8), (32.5, 8), (32.5, 19), (29, 19))], 45.12, 46.4)

    # Núcleo: vidrio con parteluces claros hacia la carrera 11 y muros de concreto al fondo
    def nucleo(u0, u1, v0, v1, z0, z1, corte):
        for (p, q), t in ((((u1, v0), (u0, v0)), 0), (((u0, v0), (u0, v1)), 1), (((u0, v1), (u1, v1)), 2), (((u1, v1), (u1, v0)), 3)):
            w = Muro(M, G(*p), G(*q)); r = {0: (w.L - corte, w.L), 1: (0, w.L), 2: (0, corte), 3: (4, w.L - 4)}[t]
            if t != 1: w.plano('concreto-claro', [(0, z0), (w.L, z0), (w.L, z1), (0, z1)], 0)
            w.plano('vidrio-oscuro', [(r[0], z0), (r[1], z0), (r[1], z1), (r[0], z1)], .05)
            n = max(2, round((r[1] - r[0]) / (1.5 if cerca else 3.5)))
            for i in range(n + 1):
                s = r[0] + .1 + (r[1] - r[0] - .2) * i / n
                if cerca: w.bloque('concreto-claro', s - .1, s + .1, z0, z1, .32, .05)
                else: w.rect('concreto-claro', s - .12, s + .12, z0, z1, .1)
            if z1 - z0 > 5: w.rect('concreto-claro', r[0], r[1], (z0 + z1) / 2 - .15, (z0 + z1) / 2 + .15, .2)
        for v in (v0 - .15, v1 - 1.05): M.prisma('concreto-claro', [G(u0 - .5, v), G(u0 + .9, v), G(u0 + .9, v + 1.2), G(u0 - .5, v + 1.2)], z0, z1)

    nucleo(8, 13, 6, 25.5, 40.5, 44.15, 5); nucleo(26.5, 32.5, 6, 25.5, 40.5, 44.15, 3)
    nucleo(8, 32, 5.2, 26.4, 36, 39.5, 11); nucleo(6, 32, 5.2, 26.4, 31.4, 35, 13); nucleo(6, 32, 5.2, 26.4, 26.4, 29.7, 13); nucleo(8, 32, 5.2, 26.4, 22.2, 25.4, 11)
    nucleo(8, 32, 5.2, 26.4, 18.1, 21.2, 11); nucleo(6, 32, 5.2, 26.4, 13, 17.1, 13); nucleo(6, 32, 5.2, 26.4, 8.3, 12, 13); nucleo(10, 32, 5.2, 26.4, .05, 7.3, 14)
    return M
