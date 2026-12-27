"""Biblioteca Pública Gabriel García Márquez, El Tunal. Planta: Catastro. Ladrillo, celosías de concreto, pabellón de vidrio y cubierta curva: fotos de Commons."""
from piezas import Malla, Muro, Marco, revolucion

PROCEDENCIA = 'MEDIDO: planta de los cinco cuerpos, Catastro Bogotá. DEDUCIDO: alturas, alero y curva de la cubierta, cajas de ladrillo del acceso, cilindro, ventanales y celosías, por escala de fotos de Commons y de la maqueta del proyecto. SUPUESTO: contorno exacto de la cubierta y su lucernario, número de lamas, fachada oriental y lado del estanque.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 15.6, 'altura_tipo': 'deducida'}
COLORES = {'ladrillo': ((186, 92, 62), .9, 0), 'ladrillo-junta': ((128, 60, 44), .95, 0), 'concreto': ((198, 194, 182), .9, 0), 'concreto-cubierta': ((168, 164, 156), .95, 0),
           'vidrio': ((58, 70, 78), .15, .2), 'metal-blanco': ((226, 228, 226), .5, .1), 'metal-perfil': ((170, 174, 174), .5, .3), 'agua': ((78, 94, 88), .08, .1)}
ORIGEN = (-74.13004, 4.57211)
HUELLAS = [2059591, 2058764, 2059592, 2059590, 2059589]
FOTOS = ['File:Biblioteca parque El Tuna Btá.jpeg', 'File:Biblioteca El Tunal.jpg', 'File:Biblioteca El Tunal Bogotá.JPG', 'File:Biblioteca Publica el Tunal.JPG', 'File:Charca en la entrada biblioteca el tuna Btá.jpg']
CAMARAS = [((-48, 92, 2.2), (-3, 32, 7), 26), ((-75, 105, 62), (6, -2, 3), 30), ((-46, -78, 4), (0, -36, 6), 22)]
SOL = 300
A = Marco(0, 0, .55)


def hacer(cerca=True):
    M = Malla('tunal')
    B = lambda mat, u0, u1, v0, v1, z0, z1, tapa=None, base=False: M.prisma(mat, A.rect(u0, u1, v0, v1), z0, z1, tapa, base)
    W = lambda u0, v0, u1, v1: Muro(M, A(u0, v0), A(u1, v1))
    L, J, C, V, K, P = 'ladrillo', 'ladrillo-junta', 'concreto', 'vidrio', 'concreto-cubierta', 'metal-perfil'

    def caja(u0, u1, v0, v1, z, js=(2.4, 4.8)):       # caja de ladrillo con antepecho y juntas hundidas
        B(L, u0, u1, v0, v1, -3, z, K)
        for a in ((u0, v0, u1, v0), (u1, v0, u1, v1), (u1, v1, u0, v1), (u0, v1, u0, v0)):
            w = W(*a); w.bloque(L, 0, w.L, z - .05, z + .6, .04, -.3)
            if cerca:
                for h in js: w.rect(J, 0, w.L, h, h + .1, .03)

    def cristal(w, s0, s1, z0, z1, nx, nz, d=.06):
        w.rect(V, s0, s1, z0, z1, d)
        if cerca:
            for i in range(nx + 1): s = s0 + (s1 - s0) * i / nx; w.rect(P, s - .05, s + .05, z0, z1, d + .04)
            for i in range(1, nz): z = z0 + (z1 - z0) * i / nz; w.rect(P, s0, s1, z - .05, z + .05, d + .04)

    def celosia(w, s0, s1):                           # lamas horizontales de concreto entre machones de ladrillo
        w.rect(V, s0, s1, .6, 9.6, .05); k = 15 if cerca else 8
        for i in range(k): z = .9 + 8.6 * i / k; w.bloque(C, s0, s1, z, z + 8.6 / k * .58, .32, .08)
        if cerca:
            for i in range(9): s = s0 + (s1 - s0) * i / 8; w.bloque(C, s - .12, s + .12, .6, 9.6, .38, .08)

    alto = (2.4, 4.8, 7.2, 9.6)
    # Nave occidental y nave oriental
    caja(-10, -.5, -34.2, 25.85, 11.0, alto); celosia(W(-10, 25.85, -10, -34.2), 5.5, 54.5)
    caja(15.9, 29.9, 10.9, 42.9, 10.4, alto); caja(16.2, 29.9, -47.1, -19.1, 10.4, alto); B(L, 15.95, 22, -19.1, 10.9, -3, 11, K); B(C, 21.9, 29.9, -19.1, 10.9, -3, 4.2, K)
    celosia(W(29.9, 10.9, 29.9, 42.9), 4, 28); celosia(W(29.9, -47.1, 29.9, -19.1), 4, 24)
    w = W(22, -19.1, 22, 10.9); cristal(w, 1.5, 28.5, 5, 9.8, 12, 3)
    # Ventanales entre machones de ladrillo en las dos cabeceras de la nave
    for w in (W(-10, -34.2, -.5, -34.2), W(-.5, 25.85, -10, 25.85)):
        s = 3.4; cristal(w, s, s + 3.2, 3.6, 9.3, 2, 6, .07); w.rect(C, s, s + 3.2, 9.3, 10.9, .07); w.rect(V, s, s + 3.2, .2, 2.7, .07); w.bloque(C, s - .2, s + 3.4, 2.7, 3.5, .5)
    # Pabellón central de vidrio
    B(C, -.52, 16, -34.2, 25.85, -3, 12.7, K)
    for w, a in ((W(16, 25.85, -.5, 25.85), 7), (W(-.5, -34.2, 8.05, -34.2), 4)):
        cristal(w, .2, w.L - .2, 4.6 if a == 7 else .3, 12.4, a, 7 if a == 7 else 10)
        if a == 4: w.bloque(C, 0, w.L, 3.4, 4.6, .12); w.bloque(C, 0, w.L, 7.8, 8.8, .12)
    for a in ((-.52, 25.85, -.52, -34.2), (16, -34.2, 16, 25.85)): w = W(*a); cristal(w, .2, w.L - .2, 11.05, 12.4, 26, 1)
    # Cubierta blanca con gran alero y lomo curvo de vidrio
    B('metal-blanco', -5.5, 20.5, -38.5, 31.5, 12.65, 13.1, base=True)
    n = 10 if cerca else 6; ar = [(7.5 - 9 * (1 - 2 * i / n), 13.1 + 2.5 * (1 - (1 - 2 * i / n) ** 2)) for i in range(n + 1)]; q = lambda p, v: (*A(p[0], v), p[1])
    for v0, v1, vid in ((-37, -26, 0), (-26, 18, 1), (18, 30, 0)):
        for i in range(n): M.cara(V if vid and n * .25 <= i < n * .75 else 'metal-blanco', [q(ar[i], v0), q(ar[i + 1], v0), q(ar[i + 1], v1), q(ar[i], v1)])
    M.cara(V, [q(p, -37) for p in ar][::-1]); M.cara(V, [q(p, 30) for p in ar])
    if cerca:
        for k in range(12): v = -26 + 4 * k; [M.cara('metal-blanco', [(*A(ar[i][0], v - .12), ar[i][1] + .06), (*A(ar[i + 1][0], v - .12), ar[i + 1][1] + .06), (*A(ar[i + 1][0], v + .12), ar[i + 1][1] + .06), (*A(ar[i][0], v + .12), ar[i][1] + .06)]) for i in range(2, 8)]
    # Cajas del acceso norte: auditorio, vestíbulo y sala del cilindro
    caja(2.9, 15.87, 36, 58.85, 7.6); B(L, 2.6, 15.87, 25.9, 36, -3, 4.4, K); caja(-15.1, -1.4, 30.75, 42.75, 7.6); B(C, -1.4, 2.9, 30.75, 40.5, -3, 4.4, K); B(L, -9.9, 2.6, 25.9, 30.75, -3, 4.4, K)
    cristal(W(2.9, 40.5, -1.4, 40.5), .2, 4.1, .2, 4.0, 3, 3)
    w = W(-1.4, 42.75, -15.1, 42.75); cristal(w, 3.4, 8.8, 1.0, 5.8, 3, 5)
    revolucion(M, C, *A(-9.5, 36.5), [(3.1, 7.5), (3.1, 9.0), (2.8, 9.0), (2.8, 8.8), (0, 8.8)], 22 if cerca else 12)
    w = W(2.9, 58.85, 2.9, 36); w.rect(P, 17.5, 19, 0, 2.4, .05)
    # Ala sur
    caja(.3, 23.1, -68.6, -47.12, 7.6); caja(.35, 16.1, -74.1, -68.62, 7.6); caja(8.1, 16.2, -47.1, -34.22, 9.6, (2.4,))
    w = W(8.1, -34.22, 8.1, -47.1)
    for z0, z1 in ((.4, 2.6), (3.6, 4.9), (6.4, 8.4)): cristal(w, .8, 12, z0, z1, 6, 1)
    for z0, z1 in ((2.7, 3.5), (5.0, 6.3)): w.rect(C, .8, 12, z0, z1, .07)
    # Estanque angosto al pie de la celosía
    B(C, -14.2, -10.1, -29, 20, -3, .3); B('agua', -13.8, -10.45, -28.6, 19.6, .2, .34)
    return M
