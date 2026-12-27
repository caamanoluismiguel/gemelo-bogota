"""Iglesia de Nuestra Señora de Egipto. Planta: Catastro. Fachada, torre, atrio y escalinata: fotos de Commons.
z = 0 es la plazuela; el piso del templo queda a 9 m, sobre el muro de piedra."""
import json, math, os
from piezas import Malla, Muro as Base, barra, revolucion
from archivo_general import cuerpo

PROCEDENCIA = ('MEDIDO: contorno del templo y la casa parroquial y saliente de la torre de 5,8 m, Catastro Bogotá. '
               'DEDUCIDO: alturas de torre, naves y casas por proporción con el ancho de la torre en Iglesia de Nuestra Señora de Egipto - 2.jpg; atrio a unos 9 m de la plazuela por la baranda y un carro en la misma foto; '
               'costado norte de franjas blancas y rojas con 5 tramos de ventanas pareadas por Iglesia de Egipto, Bogotá.JPG. '
               'SUPUESTO: medidas en planta del atrio y la escalinata, que no están en Catastro; costado sur igual al norte y parte de atrás sin detalle.')
HUELLAS = [587214, 587212, 587213, 587210, 587211]
FOTOS = ['Iglesia de Nuestra Señora de Egipto - 2.jpg', 'Iglesia de Egipto.JPG', 'Iglesia de Ntra Sra de Egipto - Exterior.jpg', 'Iglesia de Egipto, Bogotá.JPG']
ORIGEN = (-74.0686, 4.5935)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 39.0, 'altura_tipo': 'deducida'}
COLORES = {'crema': ((240, 229, 203), .9, 0), 'ocre': ((210, 156, 66), .85, 0), 'rojo': ((150, 66, 54), .8, 0), 'piedra': ((166, 138, 110), .95, 0), 'piedra-roja': ((136, 98, 82), .95, 0),
           'hueco': ((44, 40, 42), .8, 0), 'blanco': ((246, 244, 238), .8, 0), 'teja': ((142, 86, 64), .95, 0), 'casa': ((230, 218, 180), .9, 0), 'escalon': ((120, 114, 106), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'egipto-huella.json')))
E, N, A = H['eje'], H['norte_fachada'], 9.0


def p(t, o):
    """t = metros al norte del eje, o = metros hacia la plazuela."""
    return (E[0] + N[0] * t - N[1] * o, E[1] + N[1] * t + N[0] * o)


class Muro(Base):
    """Muro con relieve sin caras escondidas; de lejos el relieve queda plano, apenas despegado."""
    def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
        if not self.M.cerca or d < .1: return self.rect(mat, s0, s1, z0, z1, d if self.M.cerca else min(d, .05 + d * .2))
        g = self.g; self.rect(mat, s0, s1, z0, z1, d)
        for q in ([(s0, d, z1), (s1, d, z1), (s1, 0, z1), (s0, 0, z1)], [(s0, 0, z0), (s1, 0, z0), (s1, d, z0), (s0, d, z0)], [(s0, 0, z0), (s0, d, z0), (s0, d, z1), (s0, 0, z1)], [(s1, d, z0), (s1, 0, z0), (s1, 0, z1), (s1, d, z1)]): self.M.cara(mat, [g(*x) for x in q])

    def anillo(self, mat, c, zi, r, w, d, t0=0.0, t1=math.pi, k=1.0):
        n = self.seg * (2 if t1 - t0 > 4 else 1); d = d if self.M.cerca else .1
        q = lambda x, i: (c + x * math.cos(t0 + (t1 - t0) * i / n), zi + x * math.sin(t0 + (t1 - t0) * i / n))
        for i in range(n):
            b, e = q(r + w, i), q(r + w, i + 1); self.plano(mat, [q(r, i), b, e, q(r, i + 1)], d)
            if self.M.cerca: self.M.cara(mat, [self.g(b[0], 0, b[1]), self.g(e[0], 0, e[1]), self.g(e[0], d, e[1]), self.g(b[0], d, b[1])])


CAMARAS = [((*p(13, 42), 2.2), (*p(-1.5, 0), 17), 34), ((*p(62, 30), 48), (*p(0, -14), 13), 36), ((*p(-9, 26), 5), (*p(0, 0), 23), 34)]
SOL = -75


def hacer(cerca=True):
    M = Malla('egipto'); M.cerca = cerca; q4 = lambda t0, t1, o0, o1: [p(t1, o1), p(t0, o1), p(t0, o0), p(t1, o0)]
    caja = lambda m, t0, t1, o0, o1, z0, z1, tapa=None: M.prisma(m, q4(t0, t1, o0, o1), z0, z1, tapa, base=z0 > A)
    muro = lambda t0, t1, o: Muro(M, p(t0, o), p(t1, o), 8 if cerca else 5)

    def arco(W, c, z0, zi, r, w=.22, d=.16, fondo='hueco'):
        W.vano(fondo, c, z0, zi, r, .04)
        if cerca: W.anillo('ocre', c, zi, r, w, d)

    def redondo(W, c, z, r, w, d, fondo):
        n = 12 if cerca else 8; W.plano(fondo, [(c + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)], .06)
        if cerca: s, W.seg = W.seg, 7; W.anillo('ocre', c, z, r, w, d, 0, 2 * math.pi); W.seg = s

    def estatua(t, o, z):
        if cerca: revolucion(M, 'blanco', *p(t, o), [(.38, z), (.3, z + .9), (.36, z + 1.5), (.12, z + 1.75), (.17, z + 1.95), (0, z + 2.2)], 5)

    # Casa parroquial y cuerpos bajos (el frente del templo lo dan las naves laterales, más abajo)
    H_ = {'casa': H['casa'], 'templo': H['templo'][:6] + H['templo'][12:]}
    for k, h in (('casa', 7.2), ('templo', 4.0)): cuerpo(M, 'casa' if k == 'casa' else 'blanco', [tuple(x) for x in H_[k]], -3 if k == 'casa' else A - 1.5, A + h, piso='teja', antepecho=0)
    M.prisma('piedra', [tuple(x) for x in H_['templo']], -3, A - 1.5)
    for sg in (1, -1):
        t0, t1 = sorted((sg * 9.9, sg * 15.35)); caja('casa', t0, t1, -12, -3.2, -3, A + 8.1, 'teja')
        W = muro(t1, t0, -3.2)
        for s in (1.7, 4.0):
            for z in ((A + 1, A + 4.9) if sg > 0 or s > 2 else (A + 4.9,)): W.rect('hueco', s - .6, s + .6, z, z + 1.3, .04)
        t0, t1 = sorted((sg * 5.2, sg * 9.95)); caja('crema', t0, t1, -36, -3.0, -3, A + 7.0, 'teja'); caja('crema', t0, t1, -3.6, -3.0, A + 7, A + 7.8)
        W = muro(t1, t0, -3.0); c = W.L / 2                                    # frente de la nave lateral
        arco(W, c, A, A + 2.5, .72); redondo(W, c, A + 4.75, .45, .22, .14, 'hueco')
        for z, h, d in ((5.75, .4, .32), (7.55, .25, .22)): W.bloque('ocre', 0, W.L, A + z, A + z + h, d)
        if cerca:
            for s in (.62, W.L - .62): W.bloque('crema', s - .5, s + .5, A, A + 5.75, .14); W.bloque('ocre', s - .3, s + .3, A + .8, A + 4.9, .17); W.bloque('crema', s - .24, s + .24, A + .86, A + 4.84, .2)
            for s in (.62, c, W.L - .62): W.bloque('ocre', s - .5, s + .5, A + 6.4, A + 7.25, .05); W.bloque('crema', s - .43, s + .43, A + 6.47, A + 7.18, .08)
    # Nave central: techo de teja y costados de franjas
    Z = A + 12.2; caja('crema', -5.3, 5.3, -36, -2.6, -3, Z)
    for sg in (1, -1):
        q = [(*p(sg * 5.75, -36.2), Z - .15), (*p(sg * 5.75, -2.7), Z - .15), (*p(0, -2.7), Z + 2.3), (*p(0, -36.2), Z + 2.3)]; M.cara('teja', q if sg < 0 else q[::-1])
        W = Muro(M, p(5.3, -36), p(5.3, -2.6), 6) if sg > 0 else Muro(M, p(-5.3, -2.6), p(-5.3, -36), 6)
        a, b = (4.2, 28.4) if sg > 0 else (W.L - 28.4, W.L - 4.2); L = (b - a) / 5
        for i in range(4): W.bloque('rojo', a, b, A + 7.75 + 1.02 * i, A + 8.25 + 1.02 * i, .07)
        for k in range(5):
            for s in (-.62, .62): arco(W, a + L * (k + .5) + s, A + 8.3, A + 9.7, .42, .1, .12)
        if cerca:
            for k in range(6): W.bloque('crema', a + L * k - .3, a + L * k + .3, A + 7, Z - .2, .22)
        W.bloque('ocre', 0, W.L, Z - .3, Z - .1, .2)
    M.cara('crema', [(*p(5.3, -2.7), Z), (*p(-5.3, -2.7), Z), (*p(0, -2.7), Z + 2.3)]); M.cara('crema', [(*p(-5.3, -36), Z), (*p(5.3, -36), Z), (*p(0, -36), Z + 2.3)])
    for sg in (1, -1):                                                          # frente de la nave a cada lado de la torre
        t0, t1 = sorted((sg * 2.9, sg * 5.3)); W = muro(t1, t0, -2.6); c = W.L / 2 + sg * .35
        if cerca: arco(W, c, A + .9, A + 2.9, .5); W.bloque('ocre', c - .6, c + .6, A + 6.6, A + 6.8, .16)
        arco(W, c, A + 6.8, A + 9.1, .5)
        for z, h, d in ((5.75, .4, .3), (11.5, .5, .4)): W.bloque('ocre', 0, W.L, A + z, A + z + h, d)
        e = sorted((sg * 4.3, sg * 5.5)); caja('crema', *e, -3.6, -2.2, -3, A + 11.9); caja('ocre', e[0] - .15, e[1] + .15, -3.75, -2.05, A + 11.9, A + 12.4); caja('crema', *e, -3.6, -2.2, A + 12.4, A + 13.6); caja('ocre', e[0] - .1, e[1] + .1, -3.7, -2.1, A + 13.6, A + 13.8)
        estatua(sg * 4.9, -2.9, A + 13.8)
    # Torre: cuatro cuerpos
    caja('crema', -2.9, 2.9, -5.8, 0, -3, A + 18.3); caja('crema', -2.7, 2.7, -5.6, -.2, A + 18.9, A + 22.5, 'rojo')
    lados = [muro(2.9, -2.9, 0), Muro(M, p(-2.9, 0), p(-2.9, -5.8), 8 if cerca else 5), Muro(M, p(-2.9, -5.8), p(2.9, -5.8), 5), Muro(M, p(2.9, -5.8), p(2.9, 0), 8 if cerca else 5)]
    for t, z0, z1, m in ((.35, A + 18.2, A + 18.55, 'ocre'), (.55, A + 18.55, A + 18.95, 'ocre'), (.2, A + 21.3, A + 21.55, 'ocre'), (.4, A + 21.55, A + 21.85, 'ocre')): caja(m, -2.9 - t, 2.9 + t, -5.8 - t, t, z0, z1)
    for i, W in enumerate(lados):
        c = W.L / 2
        for s in (-1, 1):
            if cerca: W.bloque('crema', c + s * 2.45 - .4, c + s * 2.45 + .4, A + 10.4, A + 18.2, .1)
        for s in (-.8, .8) if i != 2 else (): arco(W, c + s, A + 10.9, A + 13.7, .52, .28, .2)
        if i != 2: redondo(W, c, A + 16.4, .72, .3, .18, 'blanco' if i == 0 else 'crema')
        for s in (-1.05, 0, 1.05): W.vano('hueco', c + s, A + 19.2, A + 20.4, .36, -.16); W.anillo('ocre', c + s, A + 20.4, .36, .13, -.05) if cerca else 0
        if cerca:
            W.bloque('ocre', c - 1.5, c + 1.5, A + 10.65, A + 10.88, .2); W.bloque('crema', c - .16, c + .16, A + 10.9, A + 13.7, .16)
            W.vano('crema', c, A + 22.4, A + 22.45, .85, .0); W.anillo('ocre', c, A + 22.45, .7, .22, .08)
        if i in (1, 3): W.bloque('ocre', 0, W.L, A + 9.8, A + 10.1, .16)
    W = lados[0]; c = W.L / 2                                                    # reloj, frontón, rosetón y portada
    if cerca:
        for k in range(12): t = math.pi / 6 * k; W.rect('hueco', c + .56 * math.cos(t) - .05, c + .56 * math.cos(t) + .05, A + 16.4 + .56 * math.sin(t) - .06, A + 16.4 + .56 * math.sin(t) + .06, .09)
        W.rect('hueco', c - .04, c + .04, A + 16.35, A + 16.85, .1); W.rect('hueco', c - .38, c, A + 16.3, A + 16.4, .1)
    caja('crema', -2.95, 2.95, 0, .55, -3, A + 5.75); W.bloque('ocre', 0, W.L, A + 9.8, A + 10.1, .16)
    P = muro(2.95, -2.95, .55); g = P.L / 2
    P.fronton('crema', 'ocre', g, A + 5.75, 2.95, 4.2, d=.3, w=.55); M.cara('crema', [P.g(g - 2.95, -.5, A + 6.25), P.g(g - 2.95, .1, A + 6.25), P.g(g, .1, A + 10.45), P.g(g, -.5, A + 10.45)][::-1]); M.cara('crema', [P.g(g + 2.95, -.5, A + 6.25), P.g(g + 2.95, .1, A + 6.25), P.g(g, .1, A + 10.45), P.g(g, -.5, A + 10.45)])
    s, redondo_d = P.seg, .14; redondo(P, g, A + 7.2, .72, .3, .22, 'rojo')
    if cerca:
        for k in range(4): t = math.pi / 4 * k; P.plano('ocre', [(g + .68 * math.cos(t + e), A + 7.2 + .68 * math.sin(t + e)) for e in (-.06, .06, math.pi - .06, math.pi + .06)], .09)
    P.vano('hueco', g, A, A + 3.05, 1.35, .04); P.anillo('crema', g, A + 3.05, 1.35, .35, .2); P.anillo('ocre', g, A + 3.05, 1.7, .16, .3)
    for sg in (-1, 1):
        P.bloque('crema', g + sg * 2.05 - .3, g + sg * 2.05 + .3, A, A + 3.0, .35); P.bloque('ocre', g + sg * 2.05 - .4, g + sg * 2.05 + .4, A + 2.75, A + 3.05, .45); P.bloque('ocre', *sorted((g + sg * 2.35, g + sg * 3.1)), A + 5.4, A + 5.8, .35)
    caja('ocre', -.35, .35, .15, .75, A + 10.2, A + 10.6); estatua(0, .45, A + 10.6)
    # Cúpula, linterna y aguja
    x, y = p(0, -2.9); gi = math.atan2(N[1], N[0]); n = 12 if cerca else 8
    revolucion(M, 'rojo', x, y, [(2.6 * math.cos(math.pi / 2 * .75 * i / 4), A + 22.5 + 3.1 * math.sin(math.pi / 2 * .75 * i / 4)) for i in range(5)] if cerca else [(2.6, A + 22.5), (2.1, A + 24.3), (1, A + 25.4)], n, gi)
    if cerca:
        for k in range(4):                                                       # costillas claras en las esquinas
            t = gi + math.pi / 4 + math.pi / 2 * k; f = [(2.68 * math.cos(e), A + 22.5 + 3.18 * math.sin(e)) for e in [math.pi / 2 * .75 * i / 4 for i in range(5)]]
            for (r0, z0), (r1, z1) in zip(f, f[1:]): M.cara('blanco', [(x + r * math.cos(t) - s_ * math.sin(t), y + r * math.sin(t) + s_ * math.cos(t), z) for r, z, s_ in ((r0, z0, -.28), (r0, z0, .28), (r1, z1, .22), (r1, z1, -.22))])
    for w, z0, z1, m in ((.95, 25.2, 25.9, 'crema'), (1.25, 25.9, 26.25, 'ocre')): caja(m, -w, w, -2.9 - w, -2.9 + w, A + z0, A + z1)
    revolucion(M, 'rojo', x, y, [(.85, A + 26.25), (.14, A + 28.7), (0, A + 28.75)], 4, gi + math.pi / 4)
    barra(M, 'hueco', (x, y, A + 28.7), (x, y, A + 30), .05); barra(M, 'hueco', (*p(-.4, -2.9), A + 29.55), (*p(.4, -2.9), A + 29.55), .05)
    # Atrio, muro de piedra en franjas y escalinata doble
    caja('piedra', -11.5, 11.5, -4, 7, -3, A - .02, 'escalon'); caja('piedra', -16, 16, -6, 2.5, -3, A - .05, 'escalon')
    OZ, T1, T2 = 4.6, 2.0, 7.4
    caja('piedra', -T1 - .5, T1 + .5, 7, 11.4, -3, OZ, 'escalon')
    def tramo(t0, t1, o0, o1, z0, z1):
        """Tramo de escalera: zanca maciza y peldaños."""
        k = 11 if cerca else 1; f = lambda i: t0 + (t1 - t0) * i / k; h = lambda i: z0 + (z1 - z0) * i / k
        v = lambda m, q: M.cara(m, [(*p(t, o), z) for t, o, z in (q if (t1 - t0) * 1 < 0 else q[::-1])])
        for i in range(k):
            a, b, za, zb = f(i), f(i + 1), h(i + .5) if cerca else z0, h(i + .5) if cerca else z1
            v('piedra', [(a, o1, -3), (b, o1, -3), (b, o1, zb), (a, o1, za)]); v('escalon', [(a, o1, za), (b, o1, zb), (b, o0, zb), (a, o0, za)])
            if cerca: c, zc = (b, h(i + 1.5) if i < k - 1 else z1); q = [(c, o1, zc), (c, o0, zc), (c, o0, zb), (c, o1, zb)]; v('escalon', q if z1 > z0 else q[::-1])
    for sg in (1, -1):
        tramo(sg * T2, sg * (T1 + .5), 7, 9.2, A - .1, OZ); tramo(sg * (T1 + .5), sg * T2, 9.2, 11.4, OZ, 1.4)
        q = [(*p(sg * T2, 7), 1), (*p(sg * T2, 9.2), 1), (*p(sg * T2, 9.2), A - .1), (*p(sg * T2, 7), A - .1)]; M.cara('piedra', q if sg < 0 else q[::-1])
        caja('piedra', *sorted((sg * T2, sg * (T2 + 1.6))), 7.02, 11.4, -3, 1.4, 'escalon')
        for i in range(7 if cerca else 3): h = 1.4 * (1 - (i + 1) / (8 if cerca else 4)); caja('escalon', *sorted((sg * (T2 + 1.6 + .36 * i), sg * (T2 + 1.6 + .36 * (i + 1)))), 7.02, 11.4, -3, h)

    def franjas(W, s0, s1, alto, fin=None):
        for i in range(6):
            z = .5 + 1.45 * i
            if z + .6 < alto: W.bloque('piedra-roja', s0, fin(z + .6) if fin else s1, z, z + .6, .04)
    for t0, t1, o in ((11.5, -11.5, 7), (16, 11.5, 2.5), (-11.5, -16, 2.5)): franjas(muro(t0, t1, o), 0, abs(t0 - t1), A)
    for a, b in (((16, -6), (16, 2.5)), ((11.5, 2.5), (11.5, 7)), ((-11.5, 7), (-11.5, 2.5)), ((-16, 2.5), (-16, -6))):
        W = Muro(M, *((p(*b), p(*a))[::-1])); W = W if W.l.n[0] * N[0] * a[0] + W.l.n[1] * N[1] * a[0] > 0 else Muro(M, p(*b), p(*a)); franjas(W, 0, W.L, A)
    W = muro(T2, -T2, 11.4)                                                       # frente bajo: las franjas siguen la pendiente
    for z in (.4, 1.75, 3.1): e = T2 - (T2 - T1 - .5) * max(0, z + .55 - 1.4) / (OZ - 1.4) - .15; W.bloque('piedra-roja', T2 - e, T2 + e, z, z + .55, .04)

    def baranda(a, b, za, zb):
        """Balaustrada entre dos puntos (t, o), también en pendiente."""
        a, b = p(*a), p(*b); W = Muro(M, a, b); z = lambda s: za + (zb - za) * s / W.L
        for h0, h1, m, d in ((0, .22, 'ocre', .17), (.78, .98, 'ocre', .17)):
            for dd, sn in ((d, 1), (-d, -1)):
                q = [W.g(0, dd, za + h0), W.g(W.L, dd, zb + h0), W.g(W.L, dd, zb + h1), W.g(0, dd, za + h1)]; M.cara(m, q[::sn])
            M.cara(m, [W.g(0, d, za + h1), W.g(W.L, d, zb + h1), W.g(W.L, -d, zb + h1), W.g(0, -d, za + h1)])
        if cerca:
            n = max(1, round(W.L / .75))
            for i in range(n):
                s = W.L * (i + .5) / n; x, y = W.l.p(s, 0); revolucion(M, 'blanco', x, y, [(.06, z(s) + .2), (.13, z(s) + .42), (.06, z(s) + .8)], 4, .6)
        else:
            for sn in (1, -1): q = [W.g(0, .02 * sn, za + .2), W.g(W.L, .02 * sn, zb + .2), W.g(W.L, .02 * sn, zb + .8), W.g(0, .02 * sn, za + .8)]; M.cara('blanco', q[::sn])
    pilar = lambda t, o, z: (caja('ocre', t - .28, t + .28, o - .28, o + .28, z - .3, z + 1.1), cerca and caja('blanco', t - .34, t + .34, o - .34, o + .34, z + 1.1, z + 1.65))
    baranda((T2, 6.8), (-T2, 6.8), A, A); baranda((T1 + .4, 11.2), (-T1 - .4, 11.2), OZ, OZ)
    for sg in (1, -1):
        for a, b, za, zb in (((11.3, 6.8), (T2, 6.8), A, A), ((16, 2.3), (11.5, 2.3), A, A), ((11.3, 2.5), (11.3, 6.8), A, A), ((T2, 9.1), (T1 + .5, 9.1), A, OZ), ((T2, 11.2), (T1 + .5, 11.2), 1.4, OZ)):
            baranda((sg * a[0], a[1]), (sg * b[0], b[1]), za, zb)
        for t, o, z in ((11.3, 6.8, A), (T2 + .1, 9.0, A), (15.8, 2.3, A), (T1 + .5, 11.2, OZ), (T2 + .1, 11.2, 1.4), (T2 + 1.7, 11.2, 1.4)): pilar(sg * t, o, z)
    return M
