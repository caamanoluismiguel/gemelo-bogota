"""Edificio Avianca. Torre: rectángulo de Catastro. Alto de 161 m: Wikipedia. Machones de concreto y muro cortina: fotos de Commons
donde la torre sale al fondo; no hubo foto dedicada ni de la planta baja."""
import json, os
from piezas import Malla, Muro, Marco, muros, limpia

PROCEDENCIA = ('MEDIDO: planta de la torre (38 por 18 m) y de la plataforma, y 37 pisos, Catastro Bogotá (607536, 607563). Alto de 161 m: publicado en Wikipedia, no es medida de Catastro. '
               'DEDUCIDO: ancho de los machones y ritmo de 28 parteluces en la cara larga, contados en "Edificio de la Gobernación de Cundinamarca 2" y "Iglesia de San Francisco. Bogotá" (Commons), donde la torre se ve detrás. '
               'SUPUESTO: vestíbulo, plataforma baja y cubierta, que no salen en las fotos; ritmo de las caras cortas aproximado.')
HUELLAS = [607536, 607563]
FOTOS = ['Edificio de la Gobernación de Cundinamarca 2.jpg', 'Iglesia de San Francisco. Bogotá.jpg']
ORIGEN = (-74.07239, 4.60254)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 161, 'altura_tipo': 'citada', 'altura_fuente': 'Wikipedia'}
COLORES = {'concreto': ((176, 178, 168), .9, 0), 'junta': ((138, 140, 132), 1, 0), 'vidrio': ((112, 124, 132), .2, .2), 'antepecho': ((50, 54, 58), .45, .1),
           'parteluz': ((150, 154, 150), .6, .2), 'azul': ((96, 116, 150), .25, .1), 'vestibulo': ((40, 44, 48), .2, .1), 'azotea': ((128, 128, 124), .95, 0)}
P = {p['id']: p['planta'] for p in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'avianca-huella.json')))['piezas']}
m = Marco(-10.06, 20.95, -30.5)              # u: cara larga norte; v negativo hacia el parque Santander y la avenida
LU, LV, ALTO, Z0 = 38.0, 18.2, 161.0, 9.0
MACHON, FONDO, RET = 4.3, 1.8, .7            # frente del machón, canto en la cara corta, retiro del vidrio
PISOS = 36; PISO = (ALTO - 7.0 - Z0) / PISOS
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-62, -140, 6), cam(18, -9, 86), 27), (cam(-110, -170, 190), cam(18, -4, 72), 32), (cam(-16, -48, 1.7), cam(12, -14, 40), 20)]
SOL = 15


def hacer(cerca=True):
    M = Malla('avianca')
    M.prisma('vestibulo', m.rect(3, LU - 3, -LV + 2.5, -2.5), -3, Z0 + .1)
    M.prisma('vidrio', m.rect(RET, LU - RET, -LV + RET, -RET), Z0, ALTO - 1.0, 'azotea', base=True)
    for u in (0, LU - MACHON):               # cuatro machones de esquina, a plomo hasta el andén
        for v0, v1 in ((-LV, -LV + FONDO), (-FONDO, 0)):
            M.prisma('concreto', m.rect(u, u + MACHON, v0, v1), -3, ALTO, 'concreto')
    for W in muros(M, m.rect(0, LU, -LV, 0)):
        larga = W.L > 25; a = MACHON if larga else FONDO; b = W.L - a; n = 28 if larga else 14
        z = lambda i: Z0 + i * PISO
        W.bloque('concreto', a, b, Z0 - .8, Z0, -.15, -RET - .3)
        for i in range(PISOS):               # antepecho oscuro y vidrio claro en cada piso
            if cerca: W.bloque('antepecho', a, b, z(i), z(i) + PISO * .47, -RET + .16, -RET)
            else: W.rect('antepecho', a, b, z(i), z(i) + PISO * .47, -RET + .1)
        W.rect('azul', a, b, z(PISOS), z(PISOS) + 3.0, -RET + .06)
        W.rect('antepecho', a, b, z(PISOS) + 3.0, ALTO - 1, -RET + .06); W.bloque('concreto', a, b, ALTO - 1.0, ALTO - .3, -.25, -RET - .5)
        for k in range(n + 1):
            s = a + .1 + (b - a - .2) * k / n; g = .11 if k % 2 == 0 else .07
            if cerca or k % 2 == 0: W.bloque('parteluz', s - g, s + g, Z0, ALTO - 1.0, -.22 if k % 2 == 0 else -.34, -RET)
        if cerca:                            # juntas de vaciado del concreto, piso a piso
            for i in range(-1, PISOS + 2):
                for s0, s1 in ((0, a), (b, W.L)): W.rect('junta', s0, s1, z(i) - .04, z(i) + .04, .03)
    M.prisma('concreto', m.rect(12, 26, -13, -5), ALTO - 1, ALTO - .2, 'azotea')
    p = limpia(P[607563])                    # plataforma baja detrás de la torre
    M.prisma('concreto', p, -3, 7.2, 'azotea')
    for W in muros(M, p, minimo=5):
        n = max(1, int(W.L // 4)); W.bloque('concreto', 0, W.L, 6.6, 7.6, .25)
        for k in range(n): s = W.L * (k + .5) / n; W.rect('vestibulo', s - 1.5, s + 1.5, .6, 5.8, .03)
    return M
