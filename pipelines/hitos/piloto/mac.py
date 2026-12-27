"""Museo de Arte Contemporáneo del Minuto de Dios. Planta: Catastro. Cuerpo cónico blanco, dintel volado y torre pequeña: foto de Commons."""
import math
from piezas import Malla, Muro, revolucion, area

PROCEDENCIA = ('MEDIDO: planta de los tres cuerpos, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: alturas, inclinación de los muros, dintel sobre la entrada, puerta, mural y plataforma de ladrillo por proporción con el muro del mural (7,1 m en Catastro) en la foto de fachada de Commons; centro del cuerpo cónico y borde de la plataforma en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: curva exacta de los muros, cubiertas y caras de atrás, que no salen en la foto. No se modelan el letrero ni las hojas pegadas a la torre.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 11.1, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((236, 235, 230), .85, 0), 'cal-sombra': ((206, 204, 198), .9, 0), 'ladrillo-piso': ((132, 80, 58), .85, 0), 'ladrillo-mural': ((74, 68, 66), .95, 0),
           'madera': ((62, 40, 34), .7, 0), 'vidrio': ((56, 62, 68), .25, .1), 'concreto': ((150, 148, 142), .95, 0)}
ORIGEN = (-74.0905, 4.6987)
HUELLAS = [383128, 383129, 383130]
FOTOS = ['File:Museo de Arte Contemporáneo de Bogotá con instalación de Abel Azcona.jpg', 'File:Museo de arte contemporáneo, Engativá.jpg']
CAMARAS = [((17.5, -20.5, 2.0), (-2.2, -3.6, 4.6), 26), ((26, -34, 30), (-4, -4, 3), 34), ((11, -10, 2.2), (-1, -4, 4.6), 22)]
SOL = 25
Z = 1.1                                     # la plataforma queda un metro arriba de la plazoleta
CX, CY = -5.0, -3.8


def hacer(cerca=True):
    M = Malla('mac'); n = 40 if cerca else 16
    # Plataforma de ladrillo con borde en talud
    k = 26 if cerca else 12; t = [math.radians(-125 + 190 * i / k) for i in range(k + 1)]
    A = lambda r, a, z: (-3 + r * math.cos(a), -6 + r * math.sin(a), z)
    for a, b in zip(t, t[1:]):
        M.cara('ladrillo-piso', [A(13.1, a, 0), A(13.1, b, 0), A(12.6, b, Z), A(12.6, a, Z)]); M.cara('ladrillo-piso', [A(13.1, a, -3), A(13.1, b, -3), A(13.1, b, 0), A(13.1, a, 0)])
    borde = [A(12.6, a, Z) for a in t]; M.cara('ladrillo-piso', borde + [(-14, 4, Z), (-14, -12, Z)])
    for p, q in ((borde[-1], (-14, 4, Z)), ((-14, -12, Z), borde[0])): M.cara('ladrillo-piso', [(p[0], p[1], -3), (q[0], q[1], -3), q, p])
    # Cuerpo alto: cono truncado abierto arriba, con la cubierta hundida
    def cono(x, y, r0, r1, z0, z1, m, borde=.35, hondo=1.2):
        H = z1 - z0; f = lambda u: r0 + (r1 - r0) * (1 - (1 - u) ** 1.35)
        revolucion(M, 'cal', x, y, [(f(i / 6), z0 + H * i / 6) for i in range(7)] + [(r1 - borde, z1), (r1 - borde, z1 - hondo)], m); revolucion(M, 'concreto', x, y, [(r1 - borde, z1 - hondo), (0, z1 - hondo)], m)
    cono(CX, CY, 6.2, 4.45, Z - 1, Z + 10, n)
    cono(3.05, 0.15, 2.25, 1.0, Z - 1, Z + 6.9, 24 if cerca else 10, .22, .8)
    # Muro curvo entre los dos, volado sobre la entrada; el borde de arriba baja antes de la torre
    L = [((-2.4, -9.35), 9.95, .0275), ((-1.0, -8.75), 9.3, .0296), ((.3, -7.75), 7.7, .026), ((1.4, -6.5), 6.75, .018), ((2.35, -5.1), 6.3, .013), ((3.1, -3.85), 6.0, .012), ((3.5, -3.1), 5.3, .012), ((3.85, -2.5), 4.6, .012), ((4.15, -1.9), 4.35, .012), ((4.5, -1.2), 4.5, .012)]
    if not cerca: L = [L[i] for i in (0, 2, 4, 5, 7, 9)]
    ab = lambda p, z, k: (p[0] + (CX - p[0]) * k * z, p[1] + (CY - p[1]) * k * z, Z + z)
    d = lambda p, m: (p[0] + (CX - p[0]) / math.dist(p, (CX, CY)) * m, p[1] + (CY - p[1]) / math.dist(p, (CX, CY)) * m)
    zb = 2.75
    for (p, h, a), (q, g, b) in zip(L, L[1:]):
        M.cara('cal', [ab(p, zb, a), ab(q, zb, b), ab(q, g, b), ab(p, h, a)]); P, Q = d(p, .3), d(q, .3)
        M.cara('cal', [ab(p, h, a), ab(q, g, b), ab(Q, g, b), ab(P, h, a)]); M.cara('cal', [ab(Q, 4, b), ab(P, 4, a), ab(P, h, a), ab(Q, g, b)])
        M.cara('cal-sombra', [ab(d(p, 2.6), zb, a), ab(d(q, 2.6), zb, b), ab(q, zb, b), ab(p, zb, a)])
    M.cara('concreto', [ab(d(p, .3), 4.2, a) for p, _, a in L] + [(1.5, 3.5, Z + 4.2), (-2, 1.5, Z + 4.2)])
    # Muro de abajo, retirado: curva hacia la puerta
    B = [(-2.2, -9.3), (-1.0, -8.5), (-.05, -7.5), (.6, -6.4), (1.0, -5.2)]; D = [(1.0, -5.2), (2.2, -2.3)]
    for p, q in zip(B, B[1:]): M.cara('cal', [(*p, 0), (*q, 0), (*q, Z + zb + .05), (*p, Z + zb + .05)])
    W = Muro(M, *D); l = W.L
    W.plano('madera', [(.3, Z), (l - .1, Z), (l + .1, Z + zb), (0, Z + zb)], .02); W.plano('cal', [(0, Z), (.42, Z), (.08, Z + zb), (0, Z + zb)], .12); W.plano('cal', [(l - .3, Z), (l + .3, Z), (l + .3, Z + zb), (l + .05, Z + zb)], .12)
    W.plano('vidrio', [(.75, Z + .1), (1.55, Z + .1), (1.55, Z + 2.3), (.55, Z + 2.3)], .06); W.plano('vidrio', [(1.85, Z + .1), (l - .55, Z + .1), (l - .35, Z + 2.3), (1.85, Z + 2.3)], .06)
    if cerca:
        W.bloque('madera', 1.62, 1.78, Z, Z + zb, .16); W.bloque('madera', .3, l - .1, Z + 2.32, Z + 2.44, .14); W.bloque('madera', 1.85, l - .5, Z + .95, Z + 1.05, .12)
        for s in (.72, 2.9): W.bloque('madera', s, s + .06, Z + .1, Z + 2.3, .12)
    # Cuerpo bajo del mural: frente recto y espalda curva
    P = [(-6.18, -16.4), (-1.12, -11.36), (-3.4, -10.2), (-9.5, -5.6), (-13.08, -.69), (-13.94, -4.24), (-17.89, -6.95), (-16.83, -10.06), (-15.51, -12.19), (-13.06, -14.58), (-9.68, -16.4)]
    alto = lambda p: Z + 4.0 + .55 * min(1, max(0, math.dist(p, (-1.12, -11.36)) / 8)); c = (-9, -10)
    ins = lambda p, m=.35: (p[0] + (c[0] - p[0]) / math.dist(p, c) * m, p[1] + (c[1] - p[1]) / math.dist(p, c) * m)
    for p, q in zip(P, P[1:] + P[:1]):
        M.cara('cal', [(*p, 0), (*q, 0), (*q, alto(q)), (*p, alto(p))]); M.cara('cal', [(*p, alto(p)), (*q, alto(q)), (*ins(q), alto(q)), (*ins(p), alto(p))]); M.cara('cal', [(*ins(q), Z + 3.4), (*ins(p), Z + 3.4), (*ins(p), alto(p)), (*ins(q), alto(q))])
    M.cara('concreto', [(*ins(p), Z + 3.45) for p in P])
    F = Muro(M, P[0], P[1])
    # Mural de ladrillo oscuro en relieve
    e = lambda x, y: (.25 + (x - 130) / 420 * 6.7, Z + (655 - y) / 270 * 4.35)
    formas = [[(262, 552), (258, 520), (225, 512), (212, 490), (230, 462), (265, 450), (330, 455), (350, 474), (372, 476), (392, 464), (440, 478), (458, 498), (456, 525), (420, 540), (350, 552), (342, 540)],
              [(248, 622), (266, 545), (326, 541), (312, 615), (295, 608), (282, 624), (266, 610)], [(386, 618), (380, 545), (424, 536), (434, 618), (422, 606), (410, 622), (398, 608)],
              [(462, 530), (490, 480), (514, 484), (482, 536)], [(326, 628), (346, 578), (378, 571), (372, 588), (344, 630)]]
    for f in formas:
        q = [e(*p) for p in f]; q = q if area(q) > 0 else q[::-1]; F.plano('ladrillo-mural', q, .09)
        for a, b in zip(q, q[1:] + q[:1]) if cerca else (): M.cara('ladrillo-mural', [F.g(a[0], 0, a[1]), F.g(b[0], 0, b[1]), F.g(b[0], .09, b[1]), F.g(a[0], .09, a[1])])
    # Cuerpos de atrás: servicios junto a la torre y muro alto del auditorio
    M.prisma('cal', [(1.2, 1.2), (3.2, 2.35), (-3.32, 7.91), (-3.6, 6.18), (-6, 4.93), (-5, 1)], 0, Z + 4.9, 'concreto')
    q = [(-9, -1), (-20.5, -7.2), (-22.5, -3.5), (-9.5, 5)]; z = (Z + 6.6, Z + 7.3, Z + 7.3, Z + 6.6)
    q, z = q[::-1], z[::-1]
    for i in range(4): j = (i + 1) % 4; M.cara('cal', [(*q[i], 0), (*q[j], 0), (*q[j], z[j]), (*q[i], z[i])])
    M.cara('concreto', [(*p, h) for p, h in zip(q, z)])
    return M
