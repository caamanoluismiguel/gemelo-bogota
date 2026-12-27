"""Santa Bárbara de Usaquén. Planta: Catastro. Fachada y torre: fotos de Visit Bogotá (solo referencia de forma)."""
import math
from piezas import Malla, Muro, Marco, barra, revolucion, cupula, columna

PROCEDENCIA = ('MEDIDO: planta del templo y ancho de fachada de 14,2 m, Catastro Bogotá (UAECD, CC BY 4.0), construcción 132696. '
               'DEDUCIDO: alturas, torre de tres cuerpos, vanos, portada, culata y muro de piedra por proporción con el ancho de Catastro en las fotos de la Parroquia Santa Bárbara y de la plaza publicadas en https://visitbogota.co/en/what-to-do-in-bogota/culture/santa-barbara-de-usaquen-parish ; cubierta de teja en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: fondo de la torre igual a su ancho, pendiente del faldón norte y muros laterales y posterior sin vanos, que no se ven en las fotos.')
HUELLAS = [132696]
FOTOS = []                                              # las de Commons de la carpeta no muestran el templo
ORIGEN = (-74.0312, 4.6951)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 26.4, 'altura_tipo': 'deducida'}
COLORES = {'cal': ((236, 235, 230), .9, 0), 'cal-ocre': ((205, 156, 84), .8, 0), 'piedra': ((178, 150, 116), .95, 0), 'teja': ((184, 106, 72), .95, 0),
           'teja-oscura': ((136, 76, 54), .95, 0), 'vidrio': ((44, 52, 60), .3, 0), 'madera': ((74, 50, 36), .8, 0), 'hierro': ((38, 38, 42), .5, .5)}
m = Marco(66.44, -14.67, -20.8)                         # u hacia el fondo de la nave (oriente), v hacia el norte
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-24, 1.5, 1.8), c3(0, 7.6, 11), 21), (c3(-34, -40, 40), c3(13, 6, 7), 38), (c3(-15, -4, 17), c3(2, 9, 20.5), 38)]
SOL = -50


def hacer(cerca=True):
    M = Malla('usaquen'); seg = 8 if cerca else 4
    sube = lambda mat, p: M.cara(mat, [c3(*q) for q in p])
    VC, ZC, ZS, ZN = 5.3, 9.3, 6.2, 6.7                 # cumbrera, alero sur y alero norte
    zs = lambda v: ZS + (ZC - ZS) * v / VC
    # Nave: muros hasta el alero y dos faldones; el sur se recorta en el patio
    cont = [(0, 0), (10.5, 0), (10.5, 3.5), (25.9, 3.5), (25.9, 0), (40.45, 0), (40.45, VC), (40.45, 14.2), (0, 14.2), (0, VC)]
    alto = lambda v: zs(v) if v <= VC else ZC + (ZN - ZC) * (v - VC) / (14.2 - VC)
    for a, b in zip(cont, cont[1:] + cont[:1]):
        sube('cal', [(*a, -3), (*b, -3), (*b, alto(b[1]) - .1), (*a, alto(a[1]) - .1)])
    e = .5
    F = [[(.3, -e, zs(-e)), (10.9, -e, zs(-e)), (10.9, VC, ZC), (.3, VC, ZC)], [(10.9, 3.1, zs(3.1)), (25.5, 3.1, zs(3.1)), (25.5, VC, ZC), (10.9, VC, ZC)],
         [(25.5, -e, zs(-e)), (40.8, -e, zs(-e)), (40.8, VC, ZC), (25.5, VC, ZC)], [(40.8, 14.2, ZN), (.3, 14.2, ZN), (.3, VC, ZC), (40.8, VC, ZC)]]
    for f in F:
        sube('teja', f)
        a, b = f[0], f[1]; sube('teja-oscura', [(a[0], a[1], a[2] - .25), (b[0], b[1], b[2] - .25), b, a]); sube('teja-oscura', [(x, y, z - .25) for x, y, z in f[::-1]])
        n = int(abs(b[0] - a[0]) / 1.1) if cerca else 0
        for i in range(1, n):                           # canales de la teja
            x = a[0] + (b[0] - a[0]) * i / n; w = .12 if b[0] > a[0] else -.12
            sube('teja-oscura', [(x - w, a[1], a[2] + .05), (x + w, a[1], a[2] + .05), (x + w, VC, ZC + .05), (x - w, VC, ZC + .05)])
    barra(M, 'teja-oscura', c3(.3, VC, ZC + .03), c3(40.8, VC, ZC + .03), .16)

    # Fachada: s de norte a sur, como la ve quien mira desde la plaza
    W = Muro(M, m(0, 14.2), m(0, 0), seg); L = W.L; sa = L - VC
    perfil = [(0, -3), (L, -3), (L, 6.3), (sa, 9.75), (sa - 1.7, 8.6), (0, 8.0)]
    for d, k in ((.12, 1), (-.45, -1)): W.plano('cal', perfil[::k], d)
    for a, b in zip(perfil[1:], perfil[2:] + perfil[:1]): M.cara('cal', [W.g(a[0], .12, a[1]), W.g(a[0], -.45, a[1]), W.g(b[0], -.45, b[1]), W.g(b[0], .12, b[1])])
    q = [(sa, 9.75), (L + .1, 6.3), (L + .1, 5.85), (sa, 9.25)]   # faja de la culata
    W.plano('cal', q[::-1], .26); M.cara('cal', [W.g(*(q[0][0], .12, q[0][1])), W.g(q[0][0], .26, q[0][1]), W.g(q[1][0], .26, q[1][1]), W.g(q[1][0], .12, q[1][1])]); M.cara('cal', [W.g(q[3][0], .26, q[3][1]), W.g(q[3][0], .12, q[3][1]), W.g(q[2][0], .12, q[2][1]), W.g(q[2][0], .26, q[2][1])])
    W.rect('piedra', 0, 9.2, -3, 4.5, .16)
    W.plano('piedra', [(9.2, -3), (L - .02, -3), (L - .02, 5.4), (10.9, 7.45), (9.2, 7.45)], .16)
    for i in range(6 if cerca else 0): W.rect('piedra', 9.0 if i % 2 else 8.85, 9.2, 4.75 + .45 * i, 5.2 + .45 * i, .16)
    W.bloque('cal', 0, 9.4, 4.5, 4.75, .34, .12); W.bloque('cal', 0, 2.5, 7.2, 7.35, .24, .12)
    W.vano('vidrio', 11.7, 0, 2.2, 1.25, .2); W.anillo('cal', 11.7, 2.2, 1.25, .28, .34)
    for x in (10.45, 12.95): W.bloque('cal', x - (.28 if x < 11 else 0), x + (0 if x < 11 else .28), 0, 2.2, .34, .12)
    if cerca:
        for i in (-1, 0, 1): W.rect('madera', 11.7 + .62 * i - .04, 11.7 + .62 * i + .04, 0, 2.2 + math.sqrt(1.56 - (.62 * i) ** 2), .24)
        W.rect('madera', 10.45, 12.95, 2.15, 2.25, .26)

    # Torre: tres cuerpos que se angostan, centro en s = 5
    C, D = 5.0, .55
    caja = lambda w, d=0: [W.l.p(C - w / 2 - d, D + d), W.l.p(C + w / 2 + d, D + d), W.l.p(C + w / 2 + d, D - w - d), W.l.p(C - w / 2 - d, D - w - d)]
    lados = lambda w: [Muro(M, a, b, seg) for a, b in zip(caja(w), caja(w)[1:] + caja(w)[:1])]
    M.prisma('cal', caja(5.0), 4.5, 9.4); M.prisma('piedra', caja(5.0), -3, 4.5)
    def remate(w, z, h, n=3 if cerca else 1):
        for i in range(n): M.prisma('cal', caja(w, .12 + .13 * i if cerca else .3), z + h * i / n, z + h * (i + 1) / n, base=True)
    remate(5.0, 9.4, .5); M.prisma('cal', caja(4.7), 9.9, 15.1); remate(4.7, 15.1, .6); M.prisma('cal', caja(4.2), 15.7, 21.2)
    T = lados(5.0)[0]                                   # cara a la plaza
    for S in lados(5.0)[:2]: S.bloque('cal', .0, S.L, 7.9, 8.05, .14)
    for x in (2.07, 2.93): T.vano('vidrio', x, 5.4, 6.7, .29, .05)
    T.anillo('cal', 2.5, 7.0, .85, .14, .12); T.bloque('cal', 1.5, 3.5, 5.2, 5.38, .2)
    for x in (1.58, 3.42): T.bloque('cal', x - .07, x + .07, 5.38, 7.0, .12)
    if cerca: T.plano('vidrio', [(2.5 + .14 * math.cos(i * math.pi / 5), 7.32 + .14 * math.sin(i * math.pi / 5)) for i in range(10)], .06)
    # Portada de piedra con frontón partido
    for x in (-.15, 4.2): T.bloque('piedra', x, x + .95, -3, 4.3, .3); T.bloque('piedra', x + .2, x + .75, 0, 4.3, .42)
    T.bloque('cal', -.4, 5.4, 4.3, 4.55, .5); T.bloque('cal', -.6, 5.6, 4.55, 4.85, .7)
    for sg in (-1, 1):
        q = [(2.5 + sg * 3.0, 4.85), (2.5 + sg * 1.35, 4.85), (2.5 + sg * 1.35, 5.4)]
        T.plano('cal', q if sg < 0 else q[::-1], .6); M.cara('cal', [T.g(q[0][0], .05 if sg < 0 else .6, q[0][1]), T.g(q[0][0], .6 if sg < 0 else .05, q[0][1]), T.g(q[2][0], .6 if sg < 0 else .05, q[2][1]), T.g(q[2][0], .05 if sg < 0 else .6, q[2][1])])
        x = 2.5 + sg * 1.62; T.bloque('cal', x - .28, x + .28, 4.85, 5.9, .55); T.bloque('cal', x - .36, x + .36, 5.9, 6.05, .62)
        if cerca: T.bloque('cal', x - .2, x + .2, 6.05, 6.45, .45)
    T.vano('madera', 2.5, 0, 2.5, 1.2, .06); T.anillo('cal', 2.5, 2.5, 1.2, .28, .2)
    for x in (1.3, 3.7): T.bloque('cal', x - (.28 if x < 2 else 0), x + (0 if x < 2 else .28), 2.25, 2.5, .22)
    # Cuerpo de dos vanos y campanario de tres
    for S in lados(4.7):
        for x in (1.45, 3.25):
            S.vano('vidrio', x, 10.9, 13.5, .4, .04)
            if cerca: S.anillo('cal', x, 13.5, .4, .14, .12); S.bloque('cal', x - .55, x + .55, 10.72, 10.88, .14)
        for x in (0, 4.2): S.bloque('cal', x, x + .5, 9.9, 15.1, .07)
    for S in lados(4.2):
        for x in (1.25, 2.1, 2.95):
            S.vano('vidrio', x, 16.8, 18.7, .31, .04)
            if cerca: S.anillo('cal', x, 18.7, .31, .1, .1)
        for x in (.83, 1.675, 2.525, 3.37): revolucion(M, 'cal', *S.l.p(x, .1), [(.15, 16.8), (.1, 17), (.1, 18.4), (.17, 18.7), (0, 18.7)], 5) if cerca else S.bloque('cal', x - .1, x + .1, 16.8, 18.7, .14)
        S.bloque('cal', .5, 3.7, 16.55, 16.8, .16)
        S.plano('cal' if cerca else 'piedra', [(2.1 + .5 * math.cos(i * math.pi / seg), 20.25 + .5 * math.sin(i * math.pi / seg)) for i in range(2 * seg)], .06)
        if cerca: S.anillo('cal', 2.1, 20.25, .44, .1, .12, 0, 2 * math.pi)
        if cerca: S.bloque('hierro', 2.07, 2.13, 20.25, 20.6, .1, .07); S.bloque('hierro', 2.1, 2.36, 20.22, 20.28, .1, .07)
        for x in (0, 3.65): S.bloque('cal', x, x + .55, 19.9, 20.7, .12)
        q = [(-.15, 21.2), (2.1, 22.1), (4.35, 21.2)]     # frontón de cada cara
        S.plano('cal', [(0, 21.1), (4.2, 21.1), (4.2, 21.2), (2.1, 22.05), (0, 21.2)], .02)
        for a, b in zip(q, q[1:]):
            lo = lambda p, d, h=0: S.g(p[0], d, p[1] + h)
            M.cara('cal', [lo(a, .2, -.25), lo(b, .2, -.25), lo(b, .2, .08), lo(a, .2, .08)])
            M.cara('cal', [lo(a, .2, .08), lo(b, .2, .08), lo(b, -.7, .08), lo(a, -.7, .08)]); M.cara('cal', [lo(a, 0, -.25), lo(b, 0, -.25), lo(b, .2, -.25), lo(a, .2, -.25)])
            M.cara('cal', [lo(b, -.7, -.9), lo(a, -.7, -.9), lo(a, -.7, .08), lo(b, -.7, .08)])
        x, y = S.l.p(.12, -.12); revolucion(M, 'cal', x, y, [(.2, 21.2), (.27, 21.55), (.17, 21.95), (0, 22.2)], 6 if cerca else 4)
    x, y = W.l.p(C, D - 2.1); n = 16 if cerca else 8
    revolucion(M, 'cal-ocre', x, y, cupula(1.75, 1.5, 21.4, 5 if cerca else 3), n)
    revolucion(M, 'cal', x, y, [(.5, 22.6), (.42, 22.9), (.42, 24.2), (.55, 24.4), (.78, 24.75), (.78, 24.95), (.3, 25.1), (0, 25.35)], 10 if cerca else 6)
    if cerca:
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2; b = Muro(M, (x + .43 * math.cos(a) + .13 * math.sin(a), y + .43 * math.sin(a) - .13 * math.cos(a)), (x + .43 * math.cos(a) - .13 * math.sin(a), y + .43 * math.sin(a) + .13 * math.cos(a)))
            b.rect('vidrio', 0, .26, 23.1, 24, .02)
    a = W.g(C - .33, D - 2.1, 25.95); b = W.g(C + .33, D - 2.1, 25.95); barra(M, 'hierro', (x, y, 25.2), (x, y, 26.4), .04); barra(M, 'hierro', a, b, .04)
    return M
