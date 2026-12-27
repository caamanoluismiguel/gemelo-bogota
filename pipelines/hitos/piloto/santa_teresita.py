"""Iglesia de Santa Teresita, barrio Santa Teresita. Planta: Catastro y ortoimagen. Alzados: foto de Commons."""
import math
from piezas import Malla, Marco, Muro as MuroP, barra, revolucion

PROCEDENCIA = ('MEDIDO: planta de la iglesia y de la nave, Catastro Bogotá (UAECD, CC BY 4.0); ritmo de contrafuertes, ábside, ubicación de la torre y color actual del techo en la ortoimagen 2025 de Catastro (CC BY 4.0). '
               'DEDUCIDO: la huella se identificó porque ábside, esquina curva y torre al oriente coinciden con la foto «Iglesia Santa Teresita, barrio Santa Teresita, Bogotá»; alturas, vanos, barandas, hastiales, pináculos y torre medidos en esa foto con la cámara ubicada sobre la planta (error cercano a 1 m, 2 m en la torre). '
               'SUPUESTO: fachada oriental y costado sur, que ninguna foto usada muestra: se repite el lenguaje del costado norte. El techo se ve verde en la foto y rojo en la ortoimagen de 2025; se usa el rojo. No se modela la reja.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 45.5, 'altura_tipo': 'deducida', 'altura_que': 'cruz de la torre'}
HUELLAS = [616123, 616124]
FOTOS = ['File:Iglesia Santa Teresita, barrio Santa Teresita, Bogotá.jpg']
ORIGEN = (-74.0718, 4.633)
COLORES = {'ladrillo': ((168, 106, 86), .95, 0), 'ladrillo-oscuro': ((140, 86, 70), .95, 0), 'piedra-ocre': ((226, 202, 136), .9, 0), 'cal-crema': ((226, 222, 204), .95, 0), 'piedra-zocalo': ((178, 168, 148), .95, 0),
           'vidrio-vitral': ((48, 52, 62), .25, 0), 'metal-techo': ((132, 54, 56), .7, .1), 'metal-junta': ((104, 42, 44), .7, .1), 'metal-hierro': ((44, 44, 48), .5, .6), 'cal-reloj': ((238, 238, 232), .7, 0)}
_g = math.radians(-10.6); m = Marco(60.9 * math.sin(_g), -60.9 * math.cos(_g), -10.6)      # u hacia el oriente, v hacia el norte, eje de la nave en v = 0
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [((-30.2, -29.3, 1.7), c3(2, 0, 12.8), 26), (c3(-34, 48, 46), c3(17, 0, 9), 34), (c3(-12, 30, 1.7), c3(4, 8, 9.5), 26)]
SOL = 115
UO, UE, VN, PB = -6.3, 39.4, 10.2, 4.857                 # paños exteriores y paso de contrafuertes


def hacer(cerca=True):
    M = Malla('santa-teresita'); SEG = 10 if cerca else 4

    class Muro(MuroP):
        def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
            if cerca or d > .35: super().bloque(mat, s0, s1, z0, z1, d, d0)
            else: self.rect(mat, s0, s1, z0, z1, d)
    muro = lambda a, b: Muro(M, m(*a), m(*b), SEG)

    def techito(u, v, r, z, h, mat='piedra-ocre'):
        Q = m.rect(u - r, u + r, v - r, v + r)
        for i in range(4): M.cara(mat, [(*Q[i], z), (*Q[(i + 1) % 4], z), c3(u, v, z + h)])

    def pinaculo(u, v, z, h, r=.3):
        """Remate ocre: fuste corto, cuatro gabletes y aguja."""
        M.prisma('piedra-ocre', m.rect(u - r, u + r, v - r, v + r), z, z + h * .3, base=True)
        if cerca:
            Q = m.rect(u - r * 1.25, u + r * 1.25, v - r * 1.25, v + r * 1.25)
            for i in range(4):
                a, b = Q[i], Q[(i + 1) % 4]; k = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); M.cara('piedra-ocre', [(*a, z + h * .22), (*b, z + h * .22), (*k, z + h * .44)]); M.cara('piedra-ocre', [(*k, z + h * .44), (*b, z + h * .22), c3(u, v, z + h * .44)]); M.cara('piedra-ocre', [(*a, z + h * .22), (*k, z + h * .44), c3(u, v, z + h * .44)])
        techito(u, v, r * .95, z + h * .3, h * .7)

    def lanceta(W, c, z0, z1, r, clave=True, d=.02):
        if not cerca: return W.plano('vidrio-vitral', [(c - r, z0), (c + r, z0), (c + r, z1 - 1.2 * r), (c, z1), (c - r, z1 - 1.2 * r)], d)
        W.ojiva('vidrio-vitral', c, z0, z1 - 1.73 * r, r, d)
        if cerca and clave: W.bloque('piedra-ocre', c - .09, c + .09, z1 - .02, z1 + .3, d + .05); W.bloque('piedra-ocre', c - r - .1, c + r + .1, z0 - .16, z0, d + .08)

    def terna(W, c, z0, z1, r=.27, paso=.82, baja=.75, d=.02):
        for k in (-1, 0, 1): lanceta(W, c + k * paso, z0, z1 - (baja if k else 0), r, True, d)

    def baranda(W, s0, s1, z0, z1, d=.05, ciega=False):
        W.bloque('piedra-ocre', s0, s1, z1 - .2, z1, d + .12, d - .22); W.bloque('piedra-ocre', s0, s1, z0, z0 + .16, d + .1, d - .2)
        if ciega or not cerca: W.rect('ladrillo-oscuro' if ciega else 'piedra-ocre', s0, s1, z0 + .1, z1 - .1, .02 if ciega else d)
        if cerca:
            n = max(2, round((s1 - s0) / .42))
            for i in range(n + 1):
                s = s0 + .06 + (s1 - s0 - .12) * i / n; W.rect('piedra-ocre', s - .06, s + .06, z0 + .16, z1 - .2, d)
                if not ciega: M.cara('piedra-ocre', [W.g(s + .06, d - .1, z0 + .16), W.g(s - .06, d - .1, z0 + .16), W.g(s - .06, d - .1, z1 - .2), W.g(s + .06, d - .1, z1 - .2)])

    def contrafuerte(W, s, d=.85, w=.42, zt=14.4, alto=2.6):
        """Dos cuerpos con caída inclinada y pináculo."""
        W.bloque('ladrillo', s - w, s + w, -3, 5.4, d); W.bloque('ladrillo', s - w, s + w, 5.4, zt, .35)
        g = W.g; W.M.cara('piedra-zocalo', [g(s - w - .05, d + .08, 5.35), g(s + w + .05, d + .08, 5.35), g(s + w + .05, .34, 6.5), g(s - w - .05, .34, 6.5)])
        for a in (-1, 1): q = [g(s + a * w, .35, 5.4), g(s + a * w, d, 5.4), g(s + a * w, .35, 6.45)]; W.M.cara('ladrillo', q[::-1] if a < 0 else q[::1])
        if alto: p = W.l.p(s, .02); u, v = m.inv(*p); pinaculo(u, v, zt, alto, .36)

    def hastial(W, c, medio, z0, zp, pie, ojo=True):
        """Paño con frontón agudo: ladrillo, vigas ocres y cruz."""
        for d, s in ((.06, 1), (-.4, -1)): W.plano('ladrillo', [(c - medio, z0), (c + medio, z0), (c + medio, pie), (c, zp - .3), (c - medio, pie)][::s], d)
        for sg in (-1, 1):
            a, b, w = (c + sg * (medio + .1), pie - .5), (c, zp), .75; q = [a, b, (b[0], b[1] + w), (a[0], a[1] + w)]; q = q if sg < 0 else [a, (a[0], a[1] + w), (b[0], b[1] + w), b]
            if sg > 0: q = q[::-1]; q = q[::-1]
            f = [W.g(s, .42, z) for s, z in q]; t = [W.g(s, -.45, z) for s, z in q]
            A = lambda p: sum(p[i][0] * p[(i + 1) % 4][1] - p[(i + 1) % 4][0] * p[i][1] for i in range(4))
            if A(q) < 0: f, t = f[::-1], t[::-1]
            M.cara('piedra-ocre', f); M.cara('piedra-ocre', t[::-1])
            for i in range(4): j = (i + 1) % 4; M.cara('piedra-ocre', [f[i], t[i], t[j], f[j]])
        if ojo and cerca: z = zp - 2.1; W.anillo('piedra-ocre', c, z, .42, .18, .16, 0, 2 * math.pi); W.anillo('vidrio-vitral', c, z, .02, .42, .09, 0, 2 * math.pi)

    # Naves bajas: contorno con esquina curva al noroccidente
    r = 3.0; arco = [(UO + r - r * math.sin(math.pi / 2 * i / SEG), VN - r + r * math.cos(math.pi / 2 * i / SEG)) for i in range(SEG + 1)]
    plano = [(UO, -VN), (UE, -VN), (UE, VN), *arco]
    M.prisma('ladrillo', [m(*p) for p in plano], -3, 11.2, 'metal-junta')
    x, y = m(UO + r, VN - r); vuelta = lambda mat, p: revolucion(M, mat, x, y, p, SEG, _g, math.pi / 2, math.pi)
    vuelta('piedra-ocre', [(r, 9.4), (r + .3, 9.6), (r + .3, 10.15), (r, 10.4)]); vuelta('piedra-ocre', [(r, 11.15), (r + .16, 11.2), (r + .16, 11.4), (r - .1, 11.4)]); vuelta('piedra-ocre', [(r - .1, 12.12), (r + .16, 12.12), (r + .16, 12.4), (r - .12, 12.4), (r - .12, 12.12)])
    for i in range(SEG if cerca else 0):
        a = math.pi / 2 * (i + .5) / SEG; u, v = UO + r - r * math.sin(a), VN - r + r * math.cos(a); M.prisma('piedra-ocre', m.rect(u - .07, u + .07, v - .07, v + .07), 11.38, 12.14)

    # Costados largos: hastial, siete tramos y hastial
    for sg in (1, -1):
        W = muro((UE, VN), (UO, VN)) if sg > 0 else muro((UO, -VN), (UE, -VN)); s = lambda u: UE - u if sg > 0 else u - UO
        W.bloque('piedra-zocalo', 0, W.L - (r if sg > 0 else 0), -3, 1.5, .12)
        jun = [.6 + PB * k for k in range(8)]
        for k, u in enumerate(jun): contrafuerte(W, s(u), zt=14.4 if 0 < k < 7 else 12.4, alto=2.7 if 0 < k < 7 else 0)
        for k in range(7):
            a, b = sorted((s(jun[k] + .42), s(jun[k + 1] - .42))); c = (a + b) / 2; puerta = k == 3
            W.bloque('piedra-ocre', a, b, 6.75, 7.2, .22); W.bloque('piedra-ocre', a, b, 11.35, 11.75, .16)
            baranda(W, a, b, 7.75, 9.0, .06, True); baranda(W, a, b, 11.8, 13.1, .1)
            if puerta and sg > 0:
                W.ojiva('vidrio-vitral', c, .1, 2.6, .85, .16)
                for q in (-1, 1): barra(M, 'piedra-ocre', W.g(c + q * 1.35, .5, 4.6), W.g(c, .5, 8.9), .24); W.bloque('ladrillo', c + q * 1.35 - .3, c + q * 1.35 + .3, -3, 4.7, .5)
            elif cerca or sg > 0:
                for q in (-.72, .72): lanceta(W, c + q, 2.3, 5.6, .4)
            for q in (-1, 0, 1) if cerca or sg > 0 else (): lanceta(W, c + q * 1.0, 9.3, 11.15, .34, False)
        for u0, u1 in ((-3.7, .6), (34.6, 39.1)):
            c = s((u0 + u1) / 2); hastial(W, c, abs(u1 - u0) / 2 - .35, 8, 14.1, 10.3)
            terna(W, c, 2.6, 5.7, .3, .85); terna(W, c, 8.5, 11.5, .28, .85, 1.1, .09); W.bloque('piedra-ocre', c - 1.6, c + 1.6, 8.1, 8.35, .16)
            for u in (u0, u1):
                q = W.l.p(s(u), .05); a, b = m.inv(*q)
                M.prisma('piedra-ocre', m.rect(a - .42, a + .42, b - .42, b + .42), 10.9, 14.0, base=True); pinaculo(a, b, 14.0, 4.3, .46)
                if cerca: M.prisma('piedra-ocre', m.rect(a - .55, a + .55, b - .55, b + .55), 10.6, 10.95, base=True)
            q = W.l.p(c, 0); u, v = m.inv(*q)
            if cerca: M.prisma('piedra-ocre', m.rect(u - .22, u + .22, v - .22, v + .22), 14.2, 15.3); barra(M, 'piedra-ocre', c3(u, v, 15.3), c3(u, v, 16.2), .08); barra(M, 'piedra-ocre', c3(u - .32, v, 15.85), c3(u + .32, v, 15.85), .08)
        if sg > 0: contrafuerte(W, s(-3.75), zt=9.4, alto=0)

    # Costado occidental: hastial con gran ventanal y tres ejes de ventanas
    W = muro((UO, VN - r), (UO, -VN)); W.bloque('piedra-zocalo', 0, W.L, -3, 1.4, .12); c = 3.3
    for s in (.9, 5.7): contrafuerte(W, s, .7, .36, 9.4, 0)
    hastial(W, c, 2.35, 8, 14.6, 11.0, False); W.rect('ladrillo', c - 2.1, c + 2.1, 5.9, 9, .05)
    W.ojiva('piedra-ocre', c, 6.0, 9.4, 1.3, .1); W.ojiva('vidrio-vitral', c, 7.0, 9.4, 1.12, .13)
    if cerca:
        for q in (-.56, 0, .56): W.bloque('cal-crema', c + q - .05, c + q + .05, 7.0, 9.7, .2)
        W.anillo('cal-crema', c, 10.45, .3, .1, .2, 0, 2 * math.pi)
        for q in (-.56, .56): W.anillo('cal-crema', c + q, 9.55, .46, .1, .2, 0, math.pi)
    W.bloque('piedra-ocre', c - 2.1, c + 2.1, 5.35, 5.75, .28)
    for q in (-.85, 0, .85): W.rect('vidrio-vitral', c + q - .33, c + q + .33, 2.4, 4.9, .08)
    a, b = 6.1, W.L; W.bloque('piedra-ocre', a, b, 5.1, 5.5, .25); W.bloque('piedra-ocre', a, b, 10.3, 11.0, .3); baranda(W, a, b, 11.3, 12.5, .1)
    for i in range(3):
        k = a + (b - a) * (i + .5) / 3
        W.rect('vidrio-vitral', k - .48, k + .48, 7.4, 9.7, .03); W.bloque('piedra-ocre', k - .75, k + .75, 6.6, 6.95, .16); W.vano('vidrio-vitral', k, 2.4, 4.6, .48, .03, .4)
        if cerca: W.bloque('metal-hierro', k - .03, k + .03, 7.4, 9.7, .06); W.rect('metal-hierro', k - .48, k + .48, 8.9, 8.96, .05)
    revolucion(M, 'metal-techo', *m(-5.0, 0), [(1.45, 11.2), (1.45, 12.0), (1.2, 12.9), (.7, 13.5), (0, 13.7)], 12 if cerca else 6)

    # Nave mayor: claristorio con paños de cal, cornisa ocre y techo con ábside facetado
    N, A = 5.0, [(-.2, 5.0), (-3.0, 2.4), (-3.0, -2.4), (-.2, -5.0)]
    nave = [(UE, -N), (UE, N), *A]; nave = [nave[0], nave[1], *A]
    M.prisma('ladrillo', [m(*p) for p in nave], 11, 17.3, 'metal-junta')
    exp = lambda e: [(UE - .2, -N - e), (UE - .2, N + e), (-.2 - e * .4, N + e), (-3 - e, 2.4 + e * .4), (-3 - e, -2.4 - e * .4), (-.2 - e * .4, -N - e)]
    for z0, z1, e in ((17.3, 17.75, .25), (17.75, 18.4, .5)): M.prisma('piedra-ocre', [m(*p) for p in exp(e)], z0, z1, base=True)
    E = exp(.3); ap, fin, zt = (1.7, 0), (UE - .3, 0), 23.0; e = lambda p, z=18.42: c3(*p, z)
    M.cara('metal-techo', [e(E[1]), e(E[2]), e(ap, zt), e(fin, zt)]); M.cara('metal-techo', [e(E[5]), e(E[0]), e(fin, zt), e(ap, zt)])
    for i in (2, 3, 4): M.cara('metal-techo', [e(E[i]), e(E[i + 1]), e(ap, zt)])
    if cerca:
        for i in range(1, 38):
            u = 1.7 + i * 1.0
            for sg in (1, -1): q = [c3(u + a, sg * v, z + .05) for a, v, z in ((-.05, 5.3, 18.42), (.05, 5.3, 18.42), (.05, 0, zt), (-.05, 0, zt))]; M.cara('metal-junta', q if sg < 0 else q[::-1])
    for a, b in ((E[2], ap), (E[3], ap), (E[4], ap), (E[5], ap)): barra(M, 'metal-junta', e(a), e(b, zt), .09)
    barra(M, 'metal-junta', e(ap, zt), e(fin, zt), .12)
    for sg in (1, -1):
        W = muro((UE, N), (-.2, N)) if sg > 0 else muro((-.2, -N), (UE, -N)); s = lambda u: UE - u if sg > 0 else u + .2
        for k in range(-1, 8):
            a, b = sorted((s(max(.3, .6 + PB * k + .45)), s(min(UE - .4, .6 + PB * (k + 1) - .45))))
            if b - a < .8: continue
            c = (a + b) / 2; W.rect('cal-crema', a, b, 12.4, 16.9, .03); 
            if b - a > 2:
                if cerca: W.ojiva('piedra-ocre', c, 12.4, 13.7, .85, .06)
                W.ojiva('vidrio-vitral', c, 12.4, 13.6, .62, .09)
    for i, (a, b) in enumerate(zip(A, A[1:])):
        W = muro(a, b); c = W.L / 2; w = W.L / 2 - .5; W.rect('cal-crema', c - w, c + w, 12.4, 17.0, .03)
        W.ojiva('piedra-ocre', c, 12.4, 13.9, 1.05, .07); W.ojiva('vidrio-vitral', c, 12.4, 13.85, .8, .1)
        if cerca:
            for q in (-.27, .27): W.bloque('piedra-ocre', c + q - .04, c + q + .04, 12.4, 14.0, .16)
            W.anillo('piedra-ocre', c, 14.5, .26, .09, .16, 0, 2 * math.pi)
        for s in (.25, W.L - .25): W.bloque('piedra-ocre', s - .3, s + .3, 13.7, 14.6, .22)

    # Fachada oriental y torre
    W = muro((UE, -VN), (UE, VN)); W.bloque('piedra-zocalo', 0, W.L, -3, 1.5, .12)
    for q in (-1, 1):
        c = VN + q * 7.4; hastial(W, c, 2.1, 8, 14.1, 10.6); terna(W, c, 8.5, 11.5, .28, .85, 1.1, .09); W.ojiva('vidrio-vitral', c, .2, 2.7, .8, .05); W.anillo('piedra-ocre', c, 2.7, .8, .16, .12, 0, math.pi, 1.73) if cerca else None
        for s in (c - 2.5, c + 2.5): contrafuerte(W, s, zt=12.4, alto=0); a, b = m.inv(*W.l.p(s, .05)); pinaculo(a, b, 12.4, 4.5, .42)
    hastial(W, VN, 4.6, 17, 24.2, 18.3, False)
    for q in (-1, 1): a, b = m.inv(*W.l.p(VN + q * 4.9, 0)); pinaculo(a, b, 18.3, 4.2, .45)
    cu, cv, h = 40.0, -.6, 2.9
    M.prisma('ladrillo', m.rect(cu - h, cu + h, cv - h, cv + h), -3, 23.8, 'piedra-zocalo'); M.prisma('piedra-ocre', m.rect(cu - h - .25, cu + h + .25, cv - h - .25, cv + h + .25), 23.6, 24.2, base=True); M.prisma('piedra-ocre', m.rect(cu - h - .2, cu + h + .2, cv - h - .2, cv + h + .2), 8.2, 8.7, base=True)
    W = muro((cu + h, cv - h), (cu + h, cv + h)); W.ojiva('piedra-ocre', h, 0, 3.2, 1.75, .08); W.ojiva('ladrillo-oscuro', h, 0, 3.2, 1.45, .11); W.ojiva('vidrio-vitral', h, 0, 2.9, 1.15, .14); terna(W, h, 9.6, 13.8, .38, 1.15, 1.2)
    W.anillo('piedra-ocre', h, 17.8, 1.2, .3, .2, 0, 2 * math.pi); W.anillo('vidrio-vitral', h, 17.8, .02, 1.18, .06, 0, 2 * math.pi)
    for a, b in ((-h, -h), (h, -h), (h, h), (-h, h)): M.prisma('ladrillo', m.rect(cu + a - .5, cu + a + .5, cv + b - .5, cv + b + .5), -3, 20.6); pinaculo(cu + a, cv + b, 20.6, 4.6, .45)
    g8 = lambda R, k: (cu + R * math.cos(math.pi / 8 + math.pi / 4 * k), cv + R * math.sin(math.pi / 8 + math.pi / 4 * k)); oct_ = lambda R: [g8(R, k) for k in range(8)]
    M.prisma('ladrillo', [m(*p) for p in oct_(2.85)], 24, 30.6, 'piedra-zocalo')
    for k in range(8):
        a, b = g8(2.85, k), g8(2.85, k + 1); W = muro(a, b); c = W.L / 2; lanceta(W, c, 24.8, 29.3, .5, False)
        W.fronton('ladrillo', 'piedra-ocre', c, 30.5, c - .15, 2.6, .16, .4)
        M.cara('ladrillo', [W.g(2 * c - .15, 0, 30.5), W.g(.15, 0, 30.5), W.g(c, 0, 33.1)])
        if k % 2 == 1 and cerca: W.anillo('metal-hierro', c, 31.0, .52, .08, .12, 0, 2 * math.pi); W.anillo('cal-reloj', c, 31.0, .02, .5, .1, 0, 2 * math.pi)
        u, v = g8(2.95, k); M.prisma('piedra-ocre', m.rect(u - .2, u + .2, v - .2, v + .2), 29.4, 32.4, base=True); pinaculo(u, v, 32.2, 3.4, .24)
    giro = math.radians(-10.6 + 22.5); x, y = m(cu, cv)
    revolucion(M, 'ladrillo', x, y, [(1.5, 30.6), (1.4, 36.6)], 8, giro); revolucion(M, 'piedra-ocre', x, y, [(1.4, 36.6), (1.7, 37.0), (1.7, 37.3)], 8, giro)
    revolucion(M, 'metal-hierro', x, y, [(1.7, 37.3), (2.15, 37.4), (2.15, 37.6), (1.0, 37.62)], 8, giro)
    if cerca:
        P = [(*m(*g8(2.1, k)), 38.6) for k in range(8)]
        for k in range(8): barra(M, 'metal-hierro', P[k], P[(k + 1) % 8], .04); barra(M, 'metal-hierro', (*P[k][:2], 37.6), P[k], .035)
    revolucion(M, 'ladrillo', x, y, [(1.05, 37.6), (1.0, 39.0), (0, 44.6)], 8, giro)
    for k in range(8):
        a, b = g8(1.1, k), g8(.1, k); cerca and barra(M, 'piedra-ocre', c3(*a, 38.6), c3(*b, 44.3), .07, 3)
        if cerca and k % 2 == 0: pinaculo(*g8(1.15, k), 38.2, 1.9, .17)
    barra(M, 'metal-hierro', c3(cu, cv, 44.3), c3(cu, cv, 45.5), .07); barra(M, 'metal-hierro', c3(cu, cv - .45, 45.0), c3(cu, cv + .45, 45.0), .07)
    return M
