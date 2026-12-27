"""Planetario de Bogotá: cúpula, tambor de piedra, ala occidental y marquesina. Planta: Catastro. Forma: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, cupula, revolucion

PROCEDENCIA = ('MEDIDO: contorno del edificio y círculo de la cúpula (radio de 13 m por fuera), Catastro Bogotá; El Tiempo cita 23 m de diámetro, que puede ser el interior. '
               'DEDUCIDO: alto de la cúpula (0,73 del radio) y de los volúmenes, por proporción con el diámetro de la cúpula y con los peldaños en fotos de Emilce Ardila y Felipe Restrepo Acosta; '
               'marquesina con 11 vigas, claraboya, terraza roja y ala volada, de las fotos aéreas. '
               'SUPUESTO: profundidad del pórtico, tamaño del cuarto de máquinas y nivel del terreno en el costado oriental.')
HUELLAS = [610291, 564800]
FOTOS = ['File:Planetario de Bogotá.JPG', 'File:Planetario Distrital Bogotá - panoramio.jpg', 'File:Planetario Distrital de Bogotá.JPG', 'File:Bogota Arena and Surroundings.jpg',
         'File:Bogotá, Centro y Planetario Distrital - panoramio.jpg', 'File:Bogotá - planetario - panoramio.jpg']
ORIGEN = (-74.06889, 4.61222)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 18.6, 'altura_tipo': 'deducida'}
COLORES = {'piedra': ((208, 186, 140), .85, 0), 'cupula': ((222, 224, 226), .5, .1), 'cubierta': ((86, 104, 98), .9, 0), 'concreto': ((166, 164, 156), .95, 0), 'vidrio': ((46, 62, 78), .25, .3),
           'terraza': ((176, 88, 66), .9, 0), 'peldano': ((156, 88, 66), .92, 0), 'persiana': ((178, 182, 184), .5, .3), 'sombra': ((40, 40, 42), .9, 0), 'azul': ((58, 104, 160), .7, 0)}
HU = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'planetario-huella.json')))['piezas']
X, Y, RC = 11.98, -21.7, 13.0


def pol(r, g):
    return (X + r * math.cos(math.radians(g)), Y + r * math.sin(math.radians(g)))


ang = lambda p: math.degrees(math.atan2(p[1] - Y, p[0] - X)) % 360
rad = lambda p: math.dist(p, (X, Y))
PER = sorted(((ang(p), rad(p)) for p in HU['610291']['planta']), key=lambda q: q[0])
cam = lambda r, g, z: (*pol(r, g), z)
CAMARAS = [(cam(58, 113, 1.7), cam(12, 118, 7), 28), (cam(95, 172, 62), cam(4, 180, 3), 36), (cam(62, 205, 14), cam(16, 195, 6), 32)]
SOL = 330
ZP, ZS, ZM, ZD, ZW, ZV = 2.7, 6.8, 8.3, 9.0, 8.4, 3.4         # plataforma, cielo y borde de la marquesina, tambor, ala, piso volado del ala


def contorno(g0, g1, paso, r0=0, r1=99):
    """Radio de Catastro cada tantos grados, para no cargar los 318 puntos."""
    sal = []
    n = max(1, round((g1 - g0) / paso))
    for i in range(n + 1):
        g = g0 + (g1 - g0) * i / n
        c = [q for q in PER if r0 <= q[1] <= r1]
        sal.append((g, min(c, key=lambda q: abs((q[0] - g + 180) % 360 - 180))[1]))
    return sal


def hacer(cerca=True):
    M = Malla('planetario')
    paso = 4 if cerca else 9
    tambor = contorno(-92, 90, paso, 25.2, 27)                   # costado oriental, casi circular
    ala = contorno(147.5, 236, paso, 29.3, 38.7)
    marq = contorno(92, 144, 4 if cerca else 8, 28.6, 31.3)

    def sector(m, borde, r0, z0, z1, tapa=None, base=False):     # corona entre r0 y el contorno, por tramos
        for i, ((g, r), (h, s)) in enumerate(zip(borde, borde[1:])):
            a, b, c, d = pol(r0, g), pol(r, g), pol(s, h), pol(r0, h)
            M.cara(m, [(*b, z0), (*c, z0), (*c, z1), (*b, z1)]); M.cara(m, [(*d, z0), (*a, z0), (*a, z1), (*d, z1)])
            M.cara(tapa or m, [(*a, z1), (*b, z1), (*c, z1), (*d, z1)])
            if base: M.cara(m, [(*d, z0), (*c, z0), (*b, z0), (*a, z0)])
        for (g, r), rev in ((borde[0], 1), (borde[-1], 0)):
            q = [(*pol(r0, g), z0), (*pol(r, g), z0), (*pol(r, g), z1), (*pol(r0, g), z1)]
            M.cara(m, q if rev else q[::-1])
    fijo = lambda r, g0, g1, p=paso: [(g0 + (g1 - g0) * i / max(1, round((g1 - g0) / p)), r) for i in range(max(1, round((g1 - g0) / p)) + 1)]
    borde = lambda b, e: [(g, r - e) for g, r in b]

    # Tambor de piedra con antepecho; el pórtico queda hundido entre 92 y 146 grados
    sector('piedra', tambor, 10, -3, ZD - .45, 'cubierta')
    for (g, r), (h, s) in zip(tambor, tambor[1:]):
        sector('piedra', [(g, r), (h, s)], r - .45, ZD - .5, ZD, 'concreto')
    sector('piedra', fijo(20.5, 90, 146), 10, -3, ZD - .45, 'cubierta')
    sector('piedra', fijo(25.5, 90, 146), 20.4, ZS + .02, ZD - .45, 'cubierta', True)
    sector('piedra', fijo(25.55, 90, 146), 25.1, ZS + .5, ZD, 'concreto')
    # sur, bajo la zona de máquinas
    sur = contorno(236, 268, paso, 24.9, 30)
    sector('piedra', sur, 10, -3, ZD - .8, 'cubierta')
    # terraza roja al suroriente, con baranda
    sector('terraza', fijo(25.6, -58, -18), 13.6, ZD - .5, ZD - .36)
    if cerca:
        for g in (-58, -18):
            w = Muro(M, pol(13.6, g), pol(25.6, g)); w.bloque('concreto', 0, w.L, ZD + .55, ZD + .62, .05)
            for k in range(9): w.bloque('concreto', k * w.L / 8 - .03, k * w.L / 8 + .03, ZD - .4, ZD + .55, .05)
        for g in range(-84, -58, 5):                             # ventanas bajas del costado sur
            w = Muro(M, pol(26.62, g), pol(26.62, g + 1.6)); w.rect('sombra', 0, w.L, .6, 1.7, .08)

    # Pórtico: plataforma, muro curvo con ventanas pequeñas, marquesina con vigas
    sector('piedra', [(g, r - 1.2) for g, r in contorno(112, 146, paso, 28.6, 31.3)], 20, -3, ZP + .95, 'concreto')
    sector('concreto', fijo(28.2, 91, 112), 20, -3, ZP)
    for i in range(6 if cerca else 0):
        g = 121 + i * 4.2; r = contorno(g, g + 1, 1, 28.6, 31.3)[0][1] - 1.2
        w = Muro(M, pol(r, g), pol(r, g + 1.7)); w.rect('sombra', 0, w.L, .7, 1.8, .1); w.bloque('concreto', -.08, w.L + .08, .58, .7, .16)
    sector('concreto', marq, 25.5, ZS, ZS + .25, 'concreto', True)
    for (g, r), (h, s) in zip(marq, marq[1:]):
        sector('piedra', [(g, r), (h, s)], r - .4, ZS - .02, ZM, 'concreto', True)
    for i in range(11 if cerca else 6):                          # vigas invertidas de la marquesina
        n = 11 if cerca else 6; g = 92.6 + i * 51 / (n - 1); r = contorno(g, g + 1, 1, 28.6, 31.3)[0][1]
        M.prisma('concreto', [pol(25.5, g - .35), pol(r - .3, g - .3), pol(r - .3, g + .3), pol(25.5, g + .35)], ZS + .2, ZM - .12)
    M.prisma('piedra', [pol(25.3, 143.6), pol(30.2, 143.2), pol(30.4, 147.6), pol(25.3, 147.6)], -3, ZM + .1, 'concreto')
    # Escalera de dos tramos hacia la plazoleta
    n = 15 if cerca else 5
    for i in range(n):
        z = ZP * (n - i) / n
        r = 28.2 + i * 5.6 / n + (1.4 if i >= n * .6 else 0)
        r1 = 28.2 + (i + 1) * 5.6 / n + (1.4 if i + 1 >= n * .6 else 0)
        e = 0 if i < n * .6 else 2.2
        sector('peldano', fijo(r1, 95, 111 + e, 8), r - .02, -3, z - ZP / n * .5)
        if cerca: sector('concreto', fijo(r1 + .16, 99.5, 105.5, 6), r - .02, -3, z - ZP / n * .5 + .04)
    for g, e in ((94, 0), (111.6, 0)):                           # alfajías inclinadas a los lados
        a, b, c, d = pol(28, g), pol(36, g + e), pol(36, g + e + .9), pol(28, g + .9)
        zs = (ZP + .9, .8, .8, ZP + .9); q = [a, b, c, d]
        M.cara('concreto', [(*p, z) for p, z in zip(q, zs)])
        for i in range(4):
            j = (i + 1) % 4; M.cara('concreto', [(*q[i], -3), (*q[j], -3), (*q[j], zs[j]), (*q[i], zs[i])])
    if cerca:                                                    # baranda del balcón
        for (g, r), (h, s) in zip(marq[5:], marq[6:]):
            w = Muro(M, pol(r - 1.5, g), pol(s - 1.5, h)); w.bloque('persiana', 0, w.L, ZP + 1.35, ZP + 1.42, .03, -.03); w.bloque('persiana', 0, .06, ZP + .9, ZP + 1.35, .03, -.03)

    # Ala occidental: volumen de piedra volado con ventana corrida y parejas de parales; abajo, vidrio retirado
    sector('piedra', ala, 12, ZV, ZW - .3, 'cubierta', True)
    for (g, r), (h, s) in zip(ala, ala[1:]):
        sector('piedra', [(g, r), (h, s)], r - .4, ZW - .35, ZW, 'concreto')
        w = Muro(M, pol(r, g), pol(s, h))
        w.bloque('persiana', 0, w.L, 4.9, 7.0, .05, -.02)
        w.bloque('piedra', 0, w.L, 4.72, 4.9, .09); w.bloque('piedra', 0, w.L, 7.0, 7.15, .09)
    for i in range(14 if cerca else 0):
        g = 150 + i * 6.4; r = contorno(g, g + 1, 1, 29.3, 38.7)[0][1]; w = Muro(M, pol(r, g), pol(r, g + 1))
        for s in (0, .4): w.bloque('sombra', s, s + .09, 4.3, 7.6, .28)
    bajo = [(g, r - 3.2) for g, r in ala if g > 163]
    sector('vidrio', bajo, 12, -3, ZV)
    for (g, r), (h, s) in zip(bajo, bajo[1:]):
        w = Muro(M, pol(r, g), pol(s, h)); w.bloque('concreto', 0, w.L, -3, .75, .12); w.bloque('concreto', 0, .3, .75, ZV, .3)
        if cerca: w.bloque('sombra', w.L / 2 - .05, w.L / 2 + .05, .75, ZV, .1)
    w = Muro(M, (-19.59, .35), pol(12.6, 146.4))
    w.bloque('piedra', 0, w.L, ZV, ZD + .1, .25, -.3)            # muro radial que sube hasta la cúpula
    if cerca: w.rect('persiana', 1.5, 7.5, 4.9, 7.0, .29)

    # Claraboya entre la cúpula y el ala, con costillas y anillos
    sector('cubierta', fijo(24.5, 147.5, 236), 12, ZW - .4, ZD + .1, 'cubierta')
    c = fijo(24.1, 148, 235, 4 if cerca else 11)
    for (g, _), (h, _) in zip(c, c[1:]):
        M.cara('vidrio', [(*pol(13.2, g), ZD + .75), (*pol(24.1, g), ZD + .3), (*pol(24.1, h), ZD + .3), (*pol(13.2, h), ZD + .75)])
        M.cara('cubierta', [(*pol(24.1, g), ZD), (*pol(24.1, h), ZD), (*pol(24.1, h), ZD + .3), (*pol(24.1, g), ZD + .3)])
        if cerca:
            M.prisma('concreto', [pol(13.2, g - .3), pol(24.2, g - .16), pol(24.2, g + .16), pol(13.2, g + .3)], ZD + .1, ZD + .86)
            for k in range(1, 6):
                r = 13.2 + k * 1.82; z = ZD + .79 - .45 * k / 6
                M.cara('persiana', [(*pol(r, g), z), (*pol(r + .14, g), z), (*pol(r + .14, h), z), (*pol(r, h), z)])
    for i in range(13 if cerca else 6):                          # domos blancos sobre el ala
        n = 13 if cerca else 6; x, y = pol(26.6, 151 + i * 62 / (n - 1)); revolucion(M, 'cupula', x, y, [(.62, ZW - .3), (.62, ZW - .1), (.4, ZW + .1), (0, ZW + .18)], 8 if cerca else 5)

    # Cúpula con gajos, reborde y ojo; máquinas al sur y caseta azul
    n = 48 if cerca else 24
    revolucion(M, 'cubierta', X, Y, [(13.7, ZD - .5), (13.7, ZD), (RC, ZD)], n)
    revolucion(M, 'cupula', X, Y, [(RC + .3, ZD - .1), (RC + .3, ZD + .25), (RC, ZD + .27)], n)
    revolucion(M, 'cupula', X, Y, [(r, z) for r, z in cupula(RC - .02, 9.3, ZD + .2, 12 if cerca else 7)], n)
    revolucion(M, 'concreto', X, Y, [(.55, ZD + 9.3), (.55, ZD + 9.6), (0, ZD + 9.6)], 10)
    if cerca:
        pf = cupula(RC + .02, 9.33, ZD + .2, 10, .97)
        for i in range(24):
            for (r0, z0), (r1, z1) in zip(pf, pf[1:]):
                a, b = math.radians(i * 15 - .22), math.radians(i * 15 + .22); f = lambda r, t: (X + (r + .02) * math.cos(t), Y + (r + .02) * math.sin(t))
                M.cara('persiana', [(*f(r0, a), z0), (*f(r0, b), z0), (*f(r1, b), z1), (*f(r1, a), z1)])
    caja = lambda m, g, r0, r1, dg, z0, z1, t=None: M.prisma(m, [pol(r0, g - dg), pol(r1, g - dg), pol(r1, g + dg), pol(r0, g + dg)], z0, z1, t, base=True)
    caja('piedra', 247, 17.5, 21, 5, ZD - .9, ZD + 1.7); caja('concreto', 247, 16.5, 23.5, 9, ZD + 1.7, ZD + 2.0, 'cubierta')
    revolucion(M, 'concreto', *pol(19.5, 250), [(.9, ZD + 2), (.9, ZD + 2.7), (0, ZD + 2.8)], 10)
    caja('azul', 86, 21.5, 24, 2.2, ZD - .5, ZD + 1.7)
    return M
