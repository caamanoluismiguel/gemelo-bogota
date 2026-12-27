"""Centro de Comercio Internacional. Planta en doble cuña: Catastro. Aletas, crujías y remate: fotos de Commons."""
import json, math, os
from piezas import Malla, Muro, Marco, barra, limpia

PROCEDENCIA = ('MEDIDO: planta de la torre y del zócalo, Catastro Bogotá (UAECD, CC BY 4.0). Techo a 190 m, dato de Wikipedia; CTBUH publica 192 m. '
               'DEDUCIDO: 3 crujías por fachada larga con 16 módulos, remate en V de 6,5 m, vestíbulo alto y volumen gris verdoso del costado occidental, de las fotos de sep. 2017 y Centro Internacional 2. '
               'SUPUESTO: 46 filas de ventanas de 3,8 m (Catastro anota 43 pisos), cuarto de máquinas y altura del zócalo.')
HUELLAS = [610515, 610514, 610513, 610512, 610511]
FOTOS = ['File:Centro comercio Int de Bogotá sep 2017.jpg', 'File:Bancafe CI.JPG', 'File:Edi Cci Btá.jpg', 'File:Centro Internacional 2.jpg']
ORIGEN = (-74.07131, 4.61572)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 190, 'altura_tipo': 'citada', 'altura_fuente': 'Wikipedia; CTBUH publica 192 m'}
COLORES = {'concreto': ((186, 178, 158), .9, 0), 'junta': ((140, 134, 120), .95, 0), 'vidrio': ((44, 50, 60), .2, .2), 'aluminio': ((214, 212, 204), .5, .2),
           'gris-verde': ((112, 124, 120), .7, 0), 'oscuro': ((38, 40, 48), .8, 0), 'blanco': ((226, 224, 214), .85, 0), 'oxido': ((128, 82, 62), .9, 0), 'azotea': ((120, 118, 112), .95, 0)}
H = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cci-huella.json')))
m = Marco(0, 0, H['giro_grados'])
c3 = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(c3(-105, -165, 3), c3(4, 0, 88), 28), (c3(230, -150, 250), c3(0, 0, 95), 45), (c3(-75, -75, 135), c3(-6, -4, 176), 34)]
SOL = -50
ALTO, CUERPO, BASE, FILAS = 189.6, 182.6, 10.2, 46
PASO = (CUERPO - BASE) / FILAS


def hacer(cerca=True):
    M = Malla('cci')
    caja = lambda mat, u0, u1, v0, v1, z0, z1, t=None: M.prisma(mat, m.rect(u0, u1, v0, v1), z0, z1, t, base=z0 > 0)
    # Cuerpo de concreto; las fachadas largas van 1 m adentro del filo de Catastro
    S0, S1, N0, N1 = -24.9, 27.8, -25.0, 27.5
    planta = [(-24.4, -13.7), (27.2, -13.7), (19.8, -.8), (19.7, 2.9), (26.95, 15.8), (-24.45, 15.8), (-17.1, 2.8), (-16.9, -.9)]
    M.prisma('concreto', [m(*p) for p in planta], -3, CUERPO, 'azotea')
    for a, b in (((S0, -14.7), (S1, -14.7)), ((N1, 16.8), (N0, 16.8))):
        W = Muro(M, m(*a), m(*b)); L = W.L
        W.bloque('concreto', 0, .95, -3, ALTO - .5, 0, -1.02); W.bloque('concreto', L - .95, L, -3, ALTO - .5, 0, -1.02)
        paso = (L - .95 * 2 + 1.8) / 3
        for k in (1, 2):
            s = .95 + paso * k - 1.8; W.bloque('concreto', s, s + 1.8, -3, CUERPO, .15, -1.02); W.bloque('concreto', s, s + 1.8, CUERPO, ALTO - .3, .15, -3.4)
        for k in range(3):
            x0 = .95 + paso * k; x1 = x0 + paso - 1.8
            W.rect('vidrio', x0, x1, 0, CUERPO, -.97)
            for i in range(FILAS + 1):                  # antepecho claro y ranura oscura en cada piso
                z = BASE + i * PASO
                W.rect('aluminio', x0, x1, z - .75, z - .1, -.9)
                if cerca: W.rect('oscuro', x0, x1, z - .42, z - .28, -.87); W.rect('oscuro', x0, x1, z - 1.0, z - .75, -.92)
            n = 16 if cerca else 8
            for i in range(1, n):                       # parteluces verticales con relieve
                s = x0 + (x1 - x0) * i / n; g = W.g; w = .06 if cerca else .1
                W.rect('aluminio', s - w, s + w, 0, CUERPO, -.62)
                for q in (s - w, s + w):
                    f = [g(q, -.97, 0), g(q, -.62, 0), g(q, -.62, CUERPO), g(q, -.97, CUERPO)]
                    M.cara('aluminio', f if q < s else f[::-1])
            W.bloque('oscuro', x0, x1, CUERPO, CUERPO + .5, -.6, -1.4)
        W.bloque('oscuro', 2.9, L - 2.9, CUERPO, ALTO - 1.6, -3.4, -4.0)     # fondo oscuro del remate
        for z, r in ((ALTO - .6, .16), (ALTO + .3, .07)) if cerca else ((ALTO - .5, .2),):
            barra(M, 'oxido', W.g(.9, -.3, z), W.g(L - .9, -.3, z), r)
        for i in range(25 if cerca else 0):
            s = 1.4 + (L - 2.8) * i / 24; barra(M, 'oxido', W.g(s, -.3, ALTO - .6), W.g(s, -.3, ALTO + .3), .06, 3)

    # Testeros plegados: muros ciegos que suben del centro a la punta
    for a, b in (((-24.95, -14.7), (-16.9, -.9)), ((-25, 16.8), (-17.1, 2.8)), ((27.8, -14.7), (19.8, -.8)), ((27.5, 16.8), (19.7, 2.9))):
        A, B = m(*a), m(*b); L = math.dist(A, B); t = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
        cx = m(1.4, a[1]); q = (-t[1], t[0]); q = q if (cx[0] - A[0]) * q[0] + (cx[1] - A[1]) * q[1] > 0 else (t[1], -t[0])
        P = lambda s, d, z: (A[0] + t[0] * s + q[0] * d, A[1] + t[1] * s + q[1] * d, z)
        z0, z1, e, k = CUERPO - .2, CUERPO + .3, 1.0, .6     # k corta la punta para no salir de la fachada
        caras = [[P(0, 0, -3), P(L, 0, -3), P(L, 0, z1), P(0, 0, ALTO)], [P(k, e, z0), P(k, e, ALTO - .3), P(L, e, z1), P(L, e, z0)],
                 [P(0, 0, ALTO), P(L, 0, z1), P(L, e, z1), P(k, e, ALTO - .3)], [P(0, 0, z0), P(0, 0, ALTO), P(k, e, ALTO - .3), P(k, e, z0)]]
        giro = (P(0, 0, 0)[0] - P(0, 1, 0)[0]) * -t[1] + (P(0, 0, 0)[1] - P(0, 1, 0)[1]) * t[0]
        for f in caras: M.cara('concreto', f if giro < 0 else f[::-1])
        if cerca:                                       # juntas de los paneles
            for i in range(1, 25):
                z = i * 7.6; f = [P(.02, -.03, z), P(L, -.03, z), P(L, -.03, z + .14), P(.02, -.03, z + .14)]
                M.cara('junta', f if giro < 0 else f[::-1])

    # Costado oriental: franja de ventanas en el quiebre
    W = Muro(M, m(19.8, -.8), m(19.7, 2.9)); W.rect('vidrio', .15, W.L - .15, 0, CUERPO - .3, .05)
    for i in range(FILAS + 1): W.bloque('aluminio', .1, W.L - .1, BASE + i * PASO - 1.3, BASE + i * PASO, .16)
    # Costado occidental: volumen gris verdoso sobre pedestal
    bahia = [m(*p) for p in ((-19.0, -4.6), (-17, -1), (-17, 3), (-19.1, 6.4), (-21.6, 3.2), (-21.6, -1.3))]
    M.prisma('gris-verde', bahia, 9.5, CUERPO - 1, 'azotea', True); M.prisma('oscuro', [m(*p) for p in ((-18.4, -3.2), (-17, -1), (-17, 3), (-18.5, 5), (-21, 3), (-21, -1.1))], CUERPO - 1, CUERPO + 2, 'oscuro')
    M.prisma('concreto', [m(*p) for p in ((-19.5, -5.6), (-17, -1), (-17, 3), (-19.6, 7.4), (-22.5, 3.9), (-22.5, -2))], -3, 9.5)
    B = [m(-19.1, 6.4), m(-21.6, 3.2), m(-21.6, -1.3), m(-19.0, -4.6)]
    for k in range(3):
        W = Muro(M, B[k], B[k + 1])
        for i in range(FILAS):
            z = BASE + i * PASO
            if cerca: W.rect('oscuro', 0, W.L, z + .1, z + .2, .03)
            if k == 1:
                for j in range(4 if cerca else 1):
                    a, b = (.5 + j * .92, 1.2 + j * .92) if cerca else (.5, 4)
                    W.rect('vidrio', a, b, z + 1.2, z + 2.9, .04)

    # Remate, marquesina sur y zócalo de Catastro
    caja('oxido', -8, 11, -4.5, 6.5, CUERPO, CUERPO + 4)
    caja('blanco', 2.5, 23.5, -18.8, -13.9, 3.6, 5.6); caja('oscuro', 3.5, 22.5, -17.4, -13.9, -3, 3.6)
    for p in H['piezas']:
        if p['id'] == 610515: continue
        q = limpia(p['planta'], .3); z = {610514: 8.4, 610513: 5.2, 610512: 4.2, 610511: .25}[p['id']]
        M.prisma('blanco' if z > 1 else 'junta', q, -3, z, 'azotea')
        if z < 5: continue
        for i in range(len(q)):
            W = Muro(M, q[i], q[(i + 1) % len(q)])
            if W.L > 8 and p['id'] == 610514: W.rect('vidrio', .6, W.L - .6, 5.6, 7.4, .05)
            if W.L > 8 and p['id'] == 610513: W.rect('vidrio', .6, W.L - .6, .3, 3.2, .05)
    return M
