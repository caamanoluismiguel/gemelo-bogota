"""Biblioteca Nacional. Planta: Catastro, simplificada a rectángulos en el eje del edificio (giro -28,9 grados).
Fachadas, pisos y remates: forma tomada de fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco

PROCEDENCIA = ('MEDIDO: planta de los cuerpos, patios y terraza, Catastro Bogotá (UAECD, CC BY 4.0). '
               'DEDUCIDO: altura de 17,7 m del cuerpo occidental sobre la terraza, por perspectiva de la foto Biblioteca Nacional 1; torre de la entrada por la aérea de ProtoplasmaKid; vanos contados en esas fotos y en la de JuanGris. '
               'SUPUESTO: la fachada oriental repite la occidental, los muros de los patios van lisos, desnivel de la entrada de 1,5 m.')
HUELLAS = [577241, 577242, 577243, 577244, 577245, 577246, 577247, 577248, 577249, 577250, 577251, 577252, 577253, 610276]
FOTOS = ['File:Biblioteca Nacional 1.jpg', 'File:Una historia bien contada....JPG', 'File:Vista aérea Bogotá - 23.jpg']
ORIGEN = (-74.06854, 4.60955)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 25.3, 'altura_tipo': 'deducida'}
COLORES = {'crema': ((236, 221, 180), .9, 0), 'crema-claro': ((242, 232, 202), .9, 0), 'rojo': ((146, 48, 38), .8, 0), 'vidrio': ((58, 64, 74), .25, .1),
           'marco': ((32, 32, 36), .6, .2), 'azotea': ((92, 92, 94), .95, 0), 'cubierta': ((58, 66, 76), .4, .3), 'piedra': ((140, 130, 114), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'biblioteca-nacional-huella.json')))
m = Marco(0, 0, H['giro_grados'])
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-72, 62, 3), c3(-22, 2, 9), 30), (c3(-75, 75, 62), c3(-3, -3, 8), 38), (c3(-10, -50, 2.2), c3(4, -25, 11.5), 24)]
SOL = -75
F = 1.5                                                 # terraza sobre el andén de la entrada


def pano(M, W, mat, z0, z1, huecos=(), vidrio='vidrio', marco=None, prof=.35, s0=0.0, s1=None):
    """Muro con huecos de verdad: (s0, s1, z0, z1, divisiones a lo ancho, a lo alto). Un hueco que llega al borde dobla la esquina."""
    s1 = W.L if s1 is None else s1
    if not prof:                                        # versión de lejos: hueco pintado
        W.rect(mat, s0, s1, z0, z1, 0)
        for a, b, c, d, *n in huecos: W.rect(vidrio, max(a, s0), min(b, s1), c, d, .04)
        return
    huecos = [(max(a, s0), min(b, s1), *r) for a, b, *r in huecos]
    zs = sorted({z0, z1, *[z for h in huecos for z in h[2:4]]})
    for a, b in zip(zs, zs[1:]):
        s = s0
        for h in sorted(h for h in huecos if h[2] < b - 1e-6 and h[3] > a + 1e-6):
            if h[0] > s + 1e-4: W.rect(mat, s, h[0], a, b, 0)
            s = h[1]
        if s < s1 - 1e-4: W.rect(mat, s, s1, a, b, 0)
    for a, b, c, d, *n in huecos:
        ia, ib = a <= s0 + 1e-6, b >= s1 - 1e-6
        a2, b2 = a + prof * ia, b - prof * ib
        g = W.g
        W.rect(vidrio, a2, b2, c, d, -prof)
        M.cara(mat, [g(a, 0, c), g(b, 0, c), g(b2, -prof, c), g(a2, -prof, c)])
        M.cara(mat, [g(a2, -prof, d), g(b2, -prof, d), g(b, 0, d), g(a, 0, d)])
        if not ia: M.cara(mat, [g(a, 0, c), g(a, -prof, c), g(a, -prof, d), g(a, 0, d)])
        if not ib: M.cara(mat, [g(b, -prof, c), g(b, 0, c), g(b, 0, d), g(b, -prof, d)])
        if marco and n:
            for i in range(1, n[0]):
                x = a2 + (b2 - a2) * i / n[0]; W.rect(marco, x - .04, x + .04, c, d, .04 - prof)
            for i in range(1, n[1]):
                x = c + (d - c) * i / n[1]; W.rect(marco, a2, b2, x - .04, x + .04, .05 - prof)


def hacer(cerca=True):
    M = Malla('biblioteca-nacional')
    mk = 'marco' if cerca else None
    caja = lambda mat, u0, u1, v0, v1, z0, z1, t=None: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)

    def vol(u0, u1, v0, v1, z1, S=(), E=(), N=(), O=(), filo='SENO', z0=-3, bandas=(0,), mat='crema', tapa='azotea'):
        """Cuerpo rectangular. Los huecos van en coordenadas u o v del edificio: (centro, medio ancho, z0, z1, nx, nz)."""
        P = {'S': ((u0, v0), (u1, v0), lambda x: x - u0, S), 'E': ((u1, v0), (u1, v1), lambda x: x - v0, E),
             'N': ((u1, v1), (u0, v1), lambda x: u1 - x, N), 'O': ((u0, v1), (u0, v0), lambda x: v1 - x, O)}
        for k, (a, b, f, hs) in P.items():
            W = Muro(M, m(*a), m(*b))
            pano(M, W, mat, z0, z1, [(f(h[0]) - h[1], f(h[0]) + h[1], *h[2:]) for h in hs], marco=mk, prof=.35 if cerca else 0)
            if k in filo:                               # filete rojo que remata los muros
                for x in bandas: W.bloque('rojo', 0, W.L + .16, z1 - x - .1, z1 - x + .22, .16, -.25)
        M.cara(tapa, [(*p, z1) for p in m.rect(u0, u1, v0, v1)])

    fila4 = [(F + a, F + b) for a, b in ((3.3, 4.8), (7.8, 9.3), (10.9, 12.4), (13.9, 15.4))]
    T1, TA, TB, TN = F + 17.7, F + 19.2, F + 18.5, F + 16.6
    # Cuerpos occidental y oriental: 7 ejes, dos angostos en las puntas
    lar = []
    for k in range(7):
        v = 8.8 - 24.4 * (k + .5) / 7
        if k in (0, 6): lar += [(v, .75, a, b, 2, 2) for a, b in fila4]
        else: lar += [(v, .85, F + 2.6, F + 5.1, 2, 3)] + [(v, 1.1, F + a, F + b, 3, 2) for a, b in ((7, 9.4), (10.5, 12.6), (13.4, 15.5))]
    vol(-31.6, -20.8, -15.7, 8.9, T1, O=lar, filo='O', bandas=(0, 1.0))
    vol(17.4, 30.6, -15.7, 8.9, T1, E=lar, filo='E', bandas=(0, 1.0))
    for lado, a, b in (('O', m(-31.6, 8.8), m(-31.6, -15.6)), ('E', m(30.6, -15.6), m(30.6, 8.8))):
        W = Muro(M, a, b); W.bloque('rojo', 0, W.L, F + 6.1, F + 6.35, .14)
        for k in range(2, 6): W.bloque('crema', 24.4 * k / 7 - .3, 24.4 * k / 7 + .3, F + 6.35, F + 16.4, .16)
    vol(-20.8, -7.7, -9, 3.2, T1 - .4, filo=''); vol(4.3, 17.4, -9, 3.2, T1 - .4, filo='')
    # Alas norte y sur: 3 pisos altos, como en Catastro
    alta = lambda us: [(u, .8, F + a, F + b, 2, n) for u in us for a, b, n in ((1.6, 5.0, 4), (6.9, 9.8, 3), (11.6, 13.9, 2))]
    tri = lambda u: [(u + d, .27, F + a, F + b) for d in (-1.0, 0, 1.0) for a, b in ((7.5, 9.0), (12, 13.5))]
    chica = lambda u: [(u, .7, F + a, F + b, 2, 1) for a, b in ((3.3, 4.8), (7.8, 9.3), (12, 13.5))]
    nO, nE, sO, sE = (-16.6, -14.2, -11.8, -9.4), (5.6, 8, 10.4, 12.8), (-18, -14.9, -11.8), (9.2, 12.3, 15.4)
    vol(-23.7, -8.1, 10.2, 18, TN, N=alta(nO) + tri(-20.6), filo='N', bandas=(0, 1.0))
    vol(4, 21.8, 10.3, 18, TN, N=alta(nE) + tri(17.4), filo='N', bandas=(0, 1.0))
    vol(-23.2, -7.3, -24.8, -15.9, TN, S=alta(sO) + tri(-21) + chica(-8.9), filo='S', bandas=(0, 1.0))
    vol(4.6, 22.8, -24.9, -15.8, TN, S=alta(sE) + tri(19.6) + chica(6.2), filo='S', bandas=(0, 1.0))
    for us, v, a in ((nO, 18, 1), (nE, 18, 1), (sO, -24.8, -1), (sE, -24.9, -1)):   # antepechos rojos
        for z in (6.9, 11.6):
            for u in us: caja('rojo', u - .95, u + .95, *sorted((v - .05 * a, v + .16 * a)), F + z - .24, F + z)
        caja('rojo', us[0] - 1.1, us[-1] + 1.1, *sorted((v - .05 * a, v + .16 * a)), F + 1.3, F + 1.6)
    for u0, u1, v0, v1, s in ((-24, -18.7, 17.9, 19.4, 'N'), (15.4, 22, 17.9, 19.4, 'N'), (-23.6, -18.8, -26.1, -24.7, 'S'), (17.5, 23, -26.1, -24.7, 'S')):
        h = [(u0 + (u1 - u0) * .3, .45, F + 1.6, F + 4.4, 1, 3)] + [(u0 + (u1 - u0) * x, .2, F + 2.4, F + 4.2) for x in (.6, .74, .88)]
        vol(u0, u1, v0, v1, F + 6.2, filo=s, **{s: h if s == 'N' else h[:1]})
    # Esquinas escalonadas, con ventanas que doblan
    for sg, (a0, a1, a2, a3, a4) in ((-1, (-32.9, -32.4, -27.3, -23.7, -28.0)), (1, (31.3, 30.9, 25.4, 21.8, 27.2))):
        L, cara = ('O', 'O') if sg < 0 else ('E', 'E')
        o = lambda x, y: (min(x, y), max(x, y))
        vol(*o(a1, a3), 8.9, 19, TA, filo='SENO', mat='crema')
        esq = [(21.9, 2.3, a, b, 3, 2) for a, b in fila4]; seg = [(17.1, 1.1, a, b, 3, 2) for a, b in fila4[1:]]
        vol(*o(a0, a2), 14.2, 21.9, TB, filo='N' + L, N=[(a0, 1.6, a, b, 2, 2) for a, b in fila4], **{L: esq + seg})
        vol(*o(a0 + sg * .22, a1 - sg * 2), 8.7, 14.3, F + 6.9, filo=L, **{L: [(12, 1.7, *fila4[0], 5, 2)]})
        vol(*o(a1 - sg * .3, a3 if sg > 0 else -23.2), -25.7, -15.6, TA, filo='SENO', **{L: [(-19, 1.6, *fila4[0], 5, 2)]})
        vol(*o(a0 - sg * .35, a4), -25.95, -21.6, TB, filo='S' + L, S=[(a0 - sg * .35, 2, a, b, 2, 2) for a, b in fila4], **{L: [(-25.95, 1.8, a, b, 2, 2) for a, b in fila4]})
        W = Muro(M, m(a1 - sg * .3, 0), m(a1 - sg * .3, sg))
        for v in (-21.0, -20.6, -20.2): caja('crema-claro', *o(a1 - sg * .5, a1 - sg * .3 + sg * (.3 + (v + 20.2) * -.1)), v - .12, v + .12, F + 6.6, TB - .3)
        for u0, u1, v0 in ((a1 - sg * 3, a1 - sg * 6, 11), ): caja('crema-claro', *o(u0, u1), v0, v0 + 4, TA, TA + 1.9, 'azotea')

    # Pórtico norte: panel del letrero sobre dos pilares y tres vanos altos
    vol(-8.1, 4, 3.2, 17.9, F + 17.6, filo='', N=[])
    W = Muro(M, m(1.9, 18.9), m(-6, 18.9)); L = W.L
    pano(M, W, 'crema', -3, F + 18.6, [(1, L - 1, F, F + 13.2)], vidrio='marco', prof=.85)
    for k in range(3): caja('vidrio', -4.7 + k * 2.1, -3.5 + k * 2.1, 17.8, 18.12, F + .3, F + 13)
    for u in (-3.05, -.95): caja('crema-claro', u - .38, u + .38, 18.1, 18.8, F, F + 13.2)
    caja('crema', -6, 1.9, 17, 18.9 - .02, F + 17, F + 18.58, 'azotea'); caja('rojo', -6.12, 2.02, 16.9, 19.02, F + 18.6, F + 18.85)
    # Torre de la entrada sur: machones escalonados, gran ventanal, cuatro ventanas y remate en gradas
    vol(-7.3, 4.6, -24.75, -9, F + 18.4, filo='')
    ZT, C = F + 23.6, -1.35
    for sg in (-1, 1):
        for r, z, v in ((5.95, 18.9, -25.85), (5.35, 19.8, -25.7), (4.95, 20.6, -25.3), (4.6, 21.4, -25.0), (4.25, 22.2, -24.7)):
            u0, u1 = sorted((C + sg * 3.25, C + sg * r)); caja('crema', u0, u1, v, -13, -3, F + z, 'crema-claro')
        caja('crema-claro', *sorted((C + sg * 3.25, C + sg * 3.6)), -26.02, -25.8, F, F + 13.6)
    W = Muro(M, m(C - 3.25, -25.5), m(C + 3.25, -25.5))
    pano(M, W, 'crema', F + 13.6, ZT, [(3.25 + d - .33, 3.25 + d + .33, F + 16.7, F + 18.3) for d in (-1.8, -.6, .6, 1.8)])
    M.cara('crema', [c3(C - 3.25, -25.5, F + 13.6), c3(C - 3.25, -24.7, F + 13.6), c3(C + 3.25, -24.7, F + 13.6), c3(C + 3.25, -25.5, F + 13.6)])
    caja('crema', C - 3.24, C + 3.24, -25.48, -13, F + 18.5, ZT - .02, 'crema-claro')
    caja('rojo', C - 3.7, C + 3.7, -25.75, -23.2, ZT, ZT + .3); caja('crema-claro', C - 2.7, C + 2.7, -23, -14, ZT, ZT + .7); caja('crema-claro', C - .9, C + .9, -21, -18, ZT + .7, ZT + 1.5)
    W = Muro(M, m(C - 3.25, -24.72), m(C + 3.25, -24.72))
    W.rect('vidrio', .05, 6.45, F + 6.3, F + 13.5, .04); W.bloque('rojo', 0, 6.5, F + 6.0, F + 6.3, .5)
    for s in (1.35, 5.15): W.bloque('crema-claro', s - .28, s + .28, F + 6.3, F + 13.6, .5)
    for s in (.7, 2.6, 3.9, 5.8): W.rect('marco', s - .05, s + .05, F + 6.3, F + 13.6, .07)
    for z in (7.7, 9.1, 10.5, 11.9): W.rect('marco', 0, 6.5, F + z - .05, F + z + .05, .08)
    W.rect('marco', 2.0, 4.5, F, F + 4.3, .06)
    for s in (.75, 5.75): W.rect('vidrio', s - .5, s + .5, F + 1.5, F + 4.5, .05)
    for s in (1.7, 4.8):
        W.bloque('crema-claro', s - .32, s + .32, F, F + 4.5, .75)
        if cerca:
            for d in (-.16, 0, .16): W.bloque('crema-claro', s + d - .05, s + d + .05, F + .5, F + 3.9, .81, .74)
        W.bloque('crema-claro', s - .42, s + .42, F + 4.5, F + 5.1, .9)
    W.bloque('crema-claro', 1.3, 5.2, F + 5.1, F + 5.45, 1.1); W.bloque('crema-claro', 2.02, 4.48, F + 4.35, F + 5.1, .6)
    if cerca:                                           # letreros que existen en las dos fachadas
        letrero(M, 'marco', Muro(M, m(C - 3.25, -25.5), m(C + 3.25, -25.5)), 3.25, F + 15.35, ('BIBLIOTECA', 'NACIONAL'), 1.0, 5.6)
        letrero(M, 'marco', Muro(M, m(1.9, 18.9), m(-6, 18.9)), 3.95, F + 15.9, ('BIBLIOTECA', 'NACIONAL'), 1.0, 5.2)
    # Lucernario a cuatro aguas sobre el vestíbulo
    caja('crema-claro', -8, 4.7, -9.3, 3.5, 5, F + 18.6)
    q = m.rect(-8.6, 5.3, -9.9, 4.1); a, b = c3(-3.6, -2.9, F + 21.6), c3(.3, -2.9, F + 21.6); z = F + 18.65; q = [(*p, z) for p in q]
    for f in ([q[0], q[1], b, a], [q[1], q[2], b], [q[2], q[3], a, b], [q[3], q[0], a]): M.cara('cubierta', f)
    # Terraza de Catastro, baranda, sótano y gradas
    p = [tuple(x) for x in next(x for x in H['piezas'] if x['id'] == 577252)['planta']]
    M.prisma('crema', p, -5, F, 'piedra')
    for a, b in (((-7.4, 23.6), (-36.1, 24.3)), ((-36.1, 24.3), (-35.1, -31.2)), ((-35.1, -31.2), (-7.3, -32))):
        W = Muro(M, m(*a), m(*b)); n = round(W.L / 4.2)
        W.bloque('crema-claro', 0, W.L, F - .35, F + .02, .12, -.3)
        for k in range(n + 1 if cerca else 0):
            s = min(max(W.L * k / n, .3), W.L - .3); W.bloque('crema-claro', s - .28, s + .28, F, F + 1.05, 0, -.4)
            if k < n:
                for z in (.45, .85): W.bloque('marco', s + .28, W.L * (k + 1) / n - .28, F + z, F + z + .06, -.17, -.23)
    W = Muro(M, m(-36.1, 24.3), m(-35.1, -31.2))
    for k in range(6): W.rect('vidrio', 17.3 + k * 3.49, 19 + k * 3.49, F - 3.0, F - 1.3, .03)
    for k in range(6):
        z = F - .25 * k; caja('piedra', -7.2, 5.6, -27.4 - .45 * k, -24.8, -3, z - .001 * k); caja('piedra', -8.1, 6.5, 17, 21.2 + .45 * k, -5, z - .001 * k)
    for sg in (-1, 1): caja('crema-claro', *sorted((C + sg * 3.3, C + sg * 6.0)), -28.6, -25.6, -3, F + 1.5)
    caja('crema', 6.0, 31.5, -28.4, -24, -5, F - .03, 'piedra')
    return M


def letrero(M, mat, W, c, z, lineas, alto, ancho):
    """Letras planas de Blender, dos renglones, centradas en s = c y pegadas al muro."""
    import bpy
    for i, t in enumerate(lineas):
        k = bpy.data.curves.new('t', 'FONT'); k.body = t; k.align_x = 'CENTER'; k.resolution_u = 1
        o = bpy.data.objects.new('t', k); me = o.to_mesh()
        xs = [v.co.x for v in me.vertices]; e = min(ancho / (max(xs) - min(xs)), alto * 1.3)
        for f in me.polygons:
            q = [(c + me.vertices[j].co.x * e, z - i * alto + me.vertices[j].co.y * e) for j in f.vertices]
            if sum(q[j - 1][0] * q[j][1] - q[j][0] * q[j - 1][1] for j in range(len(q))) < 0: q = q[::-1]
            W.plano(mat, q, .05)
        o.to_mesh_clear()
