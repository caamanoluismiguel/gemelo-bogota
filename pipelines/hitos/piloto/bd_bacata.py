"""BD Bacatá. Planta y número de pisos de cada escalón: Catastro. Alto de 216 m de la torre sur: Wikipedia.
Paneles de vidrio, ranuras y muro de concreto: fotos de Commons de 2015 y 2016, con la obra ya en su altura."""
import json, os
from piezas import Malla, Muro, Marco, muros, limpia

PROCEDENCIA = ('MEDIDO: planta y pisos de cada escalón (torre sur 14, 23, 32, 41, 50, 58 y 67; torre norte 17, 24, 38, 46 y 55), Catastro Bogotá. Alto de 216 m de la torre alta: publicado por CTBUH, no es medida de Catastro. '
               'DEDUCIDO: alto de piso de 3,15 m (216 m menos el remate, entre 67 pisos); ranuras oscuras, vacío vertical y muro de concreto oriental, en "Bacata18-4-16" y "Edificio Bacatá (20796357625)" (Commons, 2015 y 2016). '
               'SUPUESTO: fachadas de la torre norte (sin foto; se le dio el mismo vidrio), los cinco pisos bajos, las caras norte y occidental, y el remate final: las fotos son anteriores al fin de la obra.')
HUELLAS = [609291, 609290, 609289, 609288, 609285, 609284, 609283, 609282, 609281, 609275, 609280, 609274, 609378, 609379, 609382, 609655]
FOTOS = ['Bacata18-4-16.JPG', 'Edificio Bacatá (20796357625).jpg']
ORIGEN = (-74.0702, 4.60505)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 216, 'altura_tipo': 'citada', 'altura_fuente': 'CTBUH, torre sur'}
COLORES = {'vidrio': ((110, 128, 128), .16, .25), 'perfil': ((206, 212, 210), .5, .3), 'oscuro': ((38, 46, 52), .25, .1), 'concreto': ((158, 156, 150), .92, 0),
           'junta': ((122, 120, 114), 1, 0), 'losa': ((176, 176, 170), .85, 0), 'base': ((92, 98, 100), .5, 0)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bd-bacata-huella.json')))['piezas']}
m = Marco(0, 0, -30.3)                       # u al oriente por la calle 19, v al norte
PISO, ALTO, RANURA, MOD = 3.15, 216.0, 2.3, 2.0
S0, S1 = -33.35, -13.7                       # fondo de la torre sur
SUR = [(5, 14, -35.4), (14, 23, -19.0), (23, 32, -9.7), (32, 41, -3.4), (41, 50, 2.4), (50, 58, 8.0), (58, 67, 16.6)]      # piso inicial, final y borde occidental
NORTE = [(5, 17, -35.1, 15.2, 11.3, 33.6), (17, 24, -28.0, 15.2, 11.3, 33.6), (24, 38, -2.3, 15.2, 11.3, 33.6), (24, 38, -11.2, -2.4, 24.4, 33.6), (38, 46, -2.3, 15.2, 11.3, 33.6), (46, 55, -2.3, 15.2, 11.3, 33.6),
         (5, 17, -3.4, 18.4, 2.4, 11.2), (17, 24, -3.4, 18.4, 2.4, 11.2), (24, 38, -3.4, 18.4, 2.4, 11.2), (38, 46, -3.4, 18.4, 2.4, 11.2)]
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-14, -78, 1.7), cam(-3, -30, 88), 17), (cam(-150, -210, 230), cam(-6, 0, 82), 32), (cam(92, -118, 1.7), cam(12, -24, 96), 22)]
SOL = 25


def hacer(cerca=True):
    M = Malla('bd-bacata')

    def malla(W, z0, z1, pisos):             # perfiles de aluminio: montantes cada 2 m y una línea por piso
        n = max(1, round(W.L / MOD)); h = (z1 - z0) / pisos
        for k in range(0, n + 1, 1 if cerca else 2): s = min(max(W.L * k / n, .07), W.L - .07); W.rect('perfil', s - .06, s + .06, z0, z1, .05)
        for i in range(0, pisos + 1, 1 if cerca else 2): z = min(z0 + i * h, z1 - .1); W.rect('perfil', 0, W.L, z, z + .1, .08)
        if cerca:                            # tiras claras serigrafiadas en el vidrio
            for k in range(n): s = W.L * (k + .5) / n; W.rect('perfil', s - .22, s - .16, z0, z1, .03); W.rect('perfil', s + .16, s + .22, z0, z1, .03)

    def panel(a, b, u0, u1, v0, v1, ciegos=()):
        """Caja de vidrio de un escalón; abajo queda la ranura oscura que la separa del anterior."""
        z0, z1 = a * PISO + RANURA, b * PISO
        M.prisma('oscuro', m.rect(u0 + .8, u1 - .8, v0 + .8, v1 - .8), a * PISO - .1, z0 + .1)
        M.prisma('vidrio', m.rect(u0, u1, v0, v1), z0, z1 + .5, 'losa', base=True)
        for i, W in enumerate(muros(M, m.rect(u0, u1, v0, v1))):
            if i in ciegos: continue
            malla(W, z0, z1, b - a - 1)
            if cerca: W.bloque('perfil', 0, W.L, z0 - .12, z0, .22, -.3); W.bloque('perfil', 0, W.L, z1 + .38, z1 + .6, .12, -.3)

    # Torre sur: escalones hacia el occidente, contra un muro de concreto al oriente
    for a, b, u in SUR:
        if u < -11.7:                        # abajo, un vacío vertical oscuro parte la fachada en dos
            panel(a, b, u, -11.7, S0, S1, (1,)); M.prisma('oscuro', m.rect(-11.8, -9.6, S0 + 1.3, S1 - .8), a * PISO, b * PISO, 'losa'); panel(a, b, -9.7, 18.5, S0, S1, (1, 3))
        else: panel(a, b, u, 18.5, S0, S1, (1,))
    M.prisma('oscuro', m.rect(18.4, 20.0, S0 + 1.2, S1 - .8), -3, 67 * PISO, 'losa')
    M.prisma('concreto', m.rect(19.9, 22.2, S0 - .05, S1 + .1), -3, ALTO, 'losa')
    for W in muros(M, m.rect(19.9, 22.2, S0 - .05, S1 + .1)):
        if W.L > 5: continue
        for i in range(1, 68 if cerca else 0): W.rect('junta', 0, W.L, i * PISO - .04, i * PISO + .04, .03)
    E = Muro(M, m(22.2, S0 + 1.3), m(22.2, S1 - .5))        # cara oriental: los mismos paneles, volados sobre el concreto
    for a, b, _ in SUR:
        z0, z1 = a * PISO + RANURA, b * PISO + .4
        E.rect('oscuro', 0, E.L, a * PISO - .1, z0, .04); E.bloque('vidrio', 0, E.L, z0, z1, .35)
        R = Muro(M, E.l.p(0, .35), E.l.p(E.L, .35)); malla(R, z0, z1, b - a - 1)
    # Torre norte
    for a, b, u0, u1, v0, v1 in NORTE:
        panel(a, b, u0, u1, v0, v1, ((1,) if u1 < 0 else (2,) if v0 < 5 else (0,) if a > 5 and a < 46 else ()))
    # Cinco pisos bajos y plataforma
    for r, ciego in (((-35.4, 20.0, S0 + .4, S1), 1), ((-35.1, 15.2, 11.3, 33.4), 0)):
        M.prisma('base', m.rect(*r), -3, 5 * PISO + .02, 'losa')
        for W in muros(M, m.rect(*r)):
            if W.L < 10: continue
            n = round(W.L / 5.5)
            for i in range(3):
                for k in range(n): s = W.L * (k + .5) / n; W.rect('oscuro', s - 2.45, s + 2.45, .3 + i * 5.1, 4.7 + i * 5.1, .04)
            for i in range(3): W.bloque('losa', 0, W.L, 4.75 + i * 5.1, 5.15 + i * 5.1, .3)
    q = limpia(P[609289], .3); M.prisma('base', q, -3, 5 * PISO - .3, 'losa')
    for W in muros(M, q, minimo=12):         # vitrinas de la plataforma
        n = round(W.L / 5.5)
        for i in range(3):
            for k in range(n): s = W.L * (k + .5) / n; W.rect('oscuro', s - 2.3, s + 2.3, .3 + i * 5.1, 4.5 + i * 5.1, .04)
    M.prisma('base', limpia(P[609655], .3), -3, 5 * PISO - .5, 'losa')
    M.prisma('losa', limpia(P[609281], .3), -3, 5.0); M.prisma('losa', limpia(P[609282], .3), -3, .12)
    return M
