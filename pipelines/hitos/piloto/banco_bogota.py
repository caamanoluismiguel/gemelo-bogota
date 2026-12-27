"""Edificio Banco de Bogotá (Skidmore, Owings & Merrill, 1959). Planta: Catastro. Pisos, corte y fachada: ficha de inventario del IDPC."""
import json, math, os
from piezas import Malla, Muro, Marco

PROCEDENCIA = ('MEDIDO: planta de la torre (40 por 23 m), de la base y del cuerpo de la calle 14, y 22 pisos, Catastro Bogotá (601151, 600960, 600956, 601153). '
               'DEDUCIDO: alto de pisos, base de 17,8 m, piso de transición y remate de persianas, del corte longitudinal y el alzado oriental de la ficha 003108021001 del IDPC (sisbic.idpc.gov.co); 33 módulos en la torre y 41 en la base, contados en ese alzado. El alto total de 87 m es el citado en publicaciones y cuadra con el corte. '
               'SUPUESTO: tono de cada vidrio, cara occidental igual a la oriental, terraza de la base, cubierta y número de módulos de los costados.')
HUELLAS = [601151, 600960, 600956, 601153]
FOTOS = ['Ficha de inventario IDPC 003108021001 (referencia, no Commons)']
ORIGEN = tuple(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'banco-bogota-huella.json')))['origen_lonlat'])
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 87, 'altura_tipo': 'deducida', 'altura_fuente': 'Deducida de los pisos y del corte de la ficha del IDPC; sin medición oficial'}
COLORES = {'piedra-clara': ((206, 204, 198), .8, 0), 'aluminio': ((176, 178, 176), .45, .4), 'vidrio': ((106, 113, 116), .18, .25), 'vidrio-claro': ((150, 158, 160), .2, .2),
           'vidrio-oscuro': ((44, 50, 56), .15, .2), 'vidrio-verde': ((166, 188, 180), .3, .1), 'antepecho': ((60, 62, 64), .5, .2), 'persiana': ((78, 74, 74), .7, .2),
           'concreto': ((168, 166, 160), .9, 0), 'concreto-cubierta': ((132, 130, 124), .95, 0)}
m = Marco(4.99, -42.86, 57.3)                      # u por la carrera 10, de sur a norte; v hacia el occidente
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-26, -46, 1.7), cam(17, 10, 37), 21), (cam(-70, -90, 120), cam(24, 24, 36), 36), (cam(-9, -14, 1.7), cam(15, 0, 9), 22)]
SOL = 105
LU, LN, ZS, ZB, ZT, ZP, ALTO = 52.3, 29.6, 4.3, 17.8, 21.5, 79.1, 87.0
U0, U1, V0, V1 = .9, 40.8, 13.4, 36.4                # torre
PISO = (ZP - ZT) / 16
TONOS = ('vidrio', 'vidrio', 'vidrio-oscuro', 'vidrio', 'vidrio-claro', 'vidrio-oscuro', 'vidrio')


def hacer(cerca=True):
    M = Malla('banco-bogota')
    lado = lambda a, b: Muro(M, m(*a), m(*b))

    def vidrios(W, a, b, z0, z1, n, d, k):
        """Fila de vidrios, cada uno con su tono; de lejos, una sola banda."""
        if not cerca: W.rect('vidrio' if k % 3 else 'vidrio-oscuro', a, b, z0, z1, d); return
        p = (b - a) / n; i = 0
        while i < n:
            t = TONOS[(i * i * 3 + k * 5 + i // 4 * k) % 7]; j = i + 1
            while j < n and TONOS[(j * j * 3 + k * 5 + j // 4 * k) % 7] == t: j += 1
            W.rect(t, a + p * i, a + p * j, z0, z1, d); i = j

    def aletas(W, a, b, z0, z1, n, d0, d1, g, k0=0, k1=None):
        paso = 1 if cerca else 3
        for i in range(k0, (n if k1 is None else k1) + 1):
            if i % paso: continue
            s = a + (b - a) * i / n; W.bloque('aluminio', s - g, s + g, z0, z1, d1, d0)

    # Base de tres pisos sobre un primer piso retirado
    B = [(0, 0), (LU, 0), (51.5, LN), (U1, LN), (U1, V1), (20.3, V1), (20.3, 59.4), (.6, 59.6)]
    z = lambda y: ZB - (y - 30) * .02755
    M.cara('concreto-cubierta', [(*m(*p), ZB - .5) for p in B]); M.cara('concreto', [(*m(*p), ZS) for p in B[::-1]])
    M.prisma('vidrio-oscuro', [m(*p) for p in ((3.2, 3.6), (LU - 3, 3.6), (48.5, LN - .1), (U1, LN - .1), (U1, V1 - .1), (20.1, V1 - .1), (20.1, 59.2), (3.4, 59.4))], -3, ZS)
    for a, b, frente in (((0, 0), (LU, 0), 1), ((.6, 59.6), (0, 0), 1), ((LU, 0), (51.5, LN), 1), ((51.5, LN), (U1, LN), 0), ((20.3, V1), (20.3, 59.4), 0), ((20.3, 59.4), (.6, 59.6), 1)):
        W = lado(a, b); n = round(W.L / 1.275)
        W.rect('piedra-clara', 0, W.L, ZS, z(475), .0); W.rect('piedra-clara', 0, W.L, z(80), ZB, .0)
        q = [W.g(0, 0, ZB), W.g(W.L, 0, ZB), W.g(W.L, -.4, ZB), W.g(0, -.4, ZB)]; M.cara('piedra-clara', q); M.cara('piedra-clara', [W.g(W.L, -.4, ZB - .5), W.g(0, -.4, ZB - .5), W.g(0, -.4, ZB), W.g(W.L, -.4, ZB)])
        if not frente: W.rect('concreto', 0, W.L, z(475), z(80), 0); continue
        for i, (y1, y0) in enumerate(((475, 455), (443, 360), (320, 297), (287, 220), (178, 155), (147, 80))): vidrios(W, 0, W.L, z(y1), z(y0), n, -.22, i // 2 + 1)
        for y1, y0 in ((360, 320), (220, 178)): W.rect('vidrio-verde', 0, W.L, z(y1), z(y0), -.2)
        for y1, y0 in ((455, 443), (297, 287), (155, 147)): W.rect('antepecho', 0, W.L, z(y1), z(y0), -.2)
        for y, s in ((475, 1), (80, -1)):              # alféizar y dintel de la caja de piedra
            f = [W.g(0, -.22, z(y)), W.g(0, 0, z(y)), W.g(W.L, 0, z(y)), W.g(W.L, -.22, z(y))]; M.cara('piedra-clara', f if s > 0 else f[::-1])
        if cerca:
            for y in (360, 320, 220, 179): W.bloque('aluminio', 0, W.L, z(y) - .04, z(y) + .04, -.12, -.2)
        aletas(W, 0, W.L, z(500), z(55), n, -.22, .3, .055)
    for u in (1.6, 14.0, 27.5, 39.5, LU - 1.4): M.prisma('piedra-clara', m.rect(u - .55, u + .55, .7, 1.8), -3, ZS + .02)
    for i in range(1, 7): M.prisma('piedra-clara', m.rect(1.1, 2.2, 1.2 + 9.3 * i - .55, 1.2 + 9.3 * i + .55), -3, ZS + .02)
    for i in range(1, 4): M.prisma('piedra-clara', m.rect(LU - 2, LU - .9, 1 + 9 * i - .5, 1 + 9 * i + .5), -3, ZS + .02)
    W = lado((3.2, 3.6), (LU - 3, 3.6)); W.bloque('concreto', -.1, W.L + .1, -3, .12, .4)
    S = lado((3.4, 59.4), (3.2, 3.6))
    if cerca:
        for w, n in ((W, 30), (S, 36)):
            for i in range(n + 1): s = w.L * i / n; w.bloque('aluminio', s - .04, s + .04, .12, ZS, .1)
            w.bloque('aluminio', 0, w.L, 2.9, 3.0, .1)
        for c in (13.5, 33.5): W.bloque('antepecho', c - 2.6, c + 2.6, 2.75, 3.05, 1.7); W.rect('vidrio-claro', c - 2.2, c + 2.2, .15, 2.7, .12)

    # Piso de transición: vidrio retirado y columnas a la vista
    M.prisma('vidrio-oscuro', m.rect(U0 + 2.6, U1 - 2.6, V0 + 2.6, V1 - 2.6), ZB - .5, ZT)
    for u in (U0 + 1.3, U0 + 13.6, U1 - 13.6, U1 - 1.3):
        for v in (V0 + 1.3, V1 - 1.3): M.prisma('piedra-clara', m.rect(u - .5, u + .5, v - .5, v + .5), ZB - .5, ZT)
    for v in (V0 + 9, V1 - 8): M.prisma('piedra-clara', m.rect(U0 + .8, U0 + 1.8, v - .5, v + .5), ZB - .5, ZT)
    M.prisma('piedra-clara', m.rect(1.4, 47, 6.2, 7.2), ZB - .5, ZB + .25)      # jardinera de la terraza
    M.cara('concreto', [(*p, ZT) for p in m.rect(U0, U1, V0, V1)[::-1]])

    # Torre: muro cortina al oriente, sur y occidente; pantallas de concreto al norte
    for a, b, n in (((U0, V0), (U1, V0), 33), ((U0, V1), (U0, V0), 19), ((U1, V1), (U0, V1), 33)):
        W = lado(a, b); g = .32; a, b = g, W.L - g
        for i in range(16):
            y = ZT + i * PISO
            W.rect('antepecho', a, b, y, y + .55, -.16); vidrios(W, a, b, y + .55, y + 2.35, n, -.18, i + 1); W.rect('vidrio-verde', a, b, y + 2.35, y + PISO, -.17)
            if cerca: W.bloque('antepecho', a, b, y + .42, y + .58, -.06, -.16); W.bloque('aluminio', a, b, y + 2.3, y + 2.38, -.1, -.17)
        W.rect('persiana', a, b, ZP, ALTO - .7, -.17)
        if cerca:
            for i in range(1, 14): y = ZP + (ALTO - .7 - ZP) * i / 14; W.rect('antepecho', a, b, y - .07, y + .07, -.15)
        W.bloque('aluminio', 0, W.L, ALTO - .7, ALTO, .1, -.5); W.bloque('aluminio', 0, W.L, ZT - .15, ZT + .12, .1, -.4)
        aletas(W, a, b, ZT + .1, ALTO - .6, n, -.18, .08, .05)
        for s in (0, W.L - g): W.bloque('aluminio', s, s + g, ZT, ALTO - .6, .1, -.3)
    W = lado((U1, V0), (U1, V1)); c = W.L / 2
    W.rect('concreto', 0, c - 2, ZT, ALTO, 0); W.rect('concreto', c + 2, W.L, ZT, ALTO, 0); W.rect('antepecho', c - 2, c + 2, ZT, ALTO, -.5)
    for s, k in ((c - 2, 1), (c + 2, -1)): f = [W.g(s, 0, ZT), W.g(s, -.5, ZT), W.g(s, -.5, ALTO), W.g(s, 0, ALTO)]; M.cara('concreto', f if k > 0 else f[::-1])
    for i in range(16): W.rect('vidrio', c - 1.9, c + 1.9, ZT + i * PISO + 1, ZT + i * PISO + 3, -.46)
    M.cara('concreto-cubierta', [(*p, ALTO - .6) for p in m.rect(U0, U1, V0, V1)])
    M.prisma('concreto', m.rect(U1 - 15, U1 - 3, V0 + 6, V1 - 5), ALTO - .6, ALTO + 1.6, 'concreto-cubierta')
    return M
