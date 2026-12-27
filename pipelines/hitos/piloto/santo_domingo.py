"""Centro Cultural Biblioteca Pública Julio Mario Santo Domingo. Planta: Catastro. Entrada, vanos, teatro rosado y torre de tramoya: fotos de Commons."""
import math
from piezas import Malla, Muro, Marco, revolucion

PROCEDENCIA = 'MEDIDO: planta de los cinco cuerpos y su giro, Catastro Bogotá. DEDUCIDO: alturas, terraza de acceso a 3,2 m, columnas de la fachada, pórtico, dos cilindros, torre de la escalera, caja rosada de la esquina, torre de tramoya y seis módulos del costado norte, por escala de fotos de Commons contra la planta. SUPUESTO: contorno del auditorio bajo la cubierta, número y fondo de las gradas con jardín, terraza norte baja y fachada occidental, que se ve poco.'
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.0, 'altura_tipo': 'deducida'}
COLORES = {'concreto-claro': ((226, 222, 212), .9, 0), 'concreto-junta': ((176, 172, 162), .95, 0), 'concreto-rosado': ((214, 162, 140), .9, 0),
           'concreto-cubierta': ((172, 168, 160), .95, 0), 'vidrio': ((54, 66, 74), .15, .2), 'metal-perfil': ((150, 152, 150), .5, .3),
           'ladrillo-piso': ((186, 112, 88), .95, 0), 'cesped': ((84, 112, 62), .95, 0)}
ORIGEN = (-74.06263, 4.75661)
HUELLAS = [269559, 269560, 271285, 269558, 269557]
FOTOS = ['File:Btá JSD.jpeg', 'File:Biblioteca JMSD pan tres Btá.jpg', 'File:Biblioteca Pública Julio Mario Santo Domingo pan, Bogotá-Col.jpeg',
         'File:Biblioteca Julio Mario Santodomingo .jpg', 'File:Parque Babaria y la biblioteca JMSD Bogotá N.jpg', 'File:En la mañana bjsd Btá.jpg']
A = Marco(0, 0, -36.5)                                # u: a lo largo de la entrada; v: hacia el norte
CAMARAS = [((*A(112, -56), 5), (*A(14, 4), 9), 38), ((*A(34, -120), 78), (*A(-12, 0), 3), 28), ((*A(-2, -76), 6.5), (*A(2, -20), 7), 20)]
SOL = 150
T, R = 3.2, 12.4                                      # terraza de la entrada y cubierta general


def hacer(cerca=True):
    M = Malla('santo-domingo')
    P = lambda *q: [A(*p) for p in q]
    B = lambda mat, u0, u1, v0, v1, z0, z1, tapa=None, base=False: M.prisma(mat, A.rect(u0, u1, v0, v1), z0, z1, tapa, base)
    W = lambda u0, v0, u1, v1: Muro(M, A(u0, v0), A(u1, v1))
    C, Q, V, J, K, L = 'concreto-claro', 'concreto-rosado', 'vidrio', 'concreto-junta', 'concreto-cubierta', 'ladrillo-piso'
    arco = lambda u, v, r, a, b, n: [A(u + r * math.cos(math.radians(a + (b - a) * i / n)), v + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
    n = 12 if cerca else 6

    def juntas(w, zs, s0=0, s1=None):                 # dilataciones horizontales del concreto
        if cerca:
            for z in zs: w.rect(J, s0, w.L if s1 is None else s1, z, z + .07, .03)

    def cristal(w, s0, s1, z0, z1, nx, nz, d=.05):
        w.rect(V, s0, s1, z0, z1, d)
        if cerca:
            for i in range(nx + 1): s = s0 + (s1 - s0) * i / nx; w.rect('metal-perfil', s - .05, s + .05, z0, z1, d + .04)
            for i in range(1, nz): z = z0 + (z1 - z0) * i / nz; w.rect('metal-perfil', s0, s1, z - .05, z + .05, d + .04)

    # ---- Cuerpo principal, con la fachada de vidrio metida bajo la viga
    M.prisma(C, P((-85, -7.5), (-75, -7.5), (-75, -23), (-26, -23), (-26, -21.2), (24, -21.2), (24, -23), (34.3, -23), (34.3, -20.5), (32.8, -20.5), (32.8, 2), (34.3, 2), (34.3, 27), (10, 29.5), (-9, 29.5), (-9, 19.6), (-60, 19.6), (-60, 13.6), (-75, 13.6), (-75, 9.2), (-85, 9.2)), -3, R, K)
    B(C, -26.02, 24.02, -23.05, -21.1, T + 6.7, R + .02, K, True); B(C, 32.7, 34.32, -20.6, 2.05, T + 7.2, R + .02, K, True)
    w = W(-26, -21.2, 24, -21.2); cristal(w, .1, w.L - .1, T, T + 6.7, 24, 4)
    for u in (-22, -13.4, -4.7, 4.1, 12.9, 21.6): B(C, u - .4, u + .4, -22.6, -21.1, T - .1, T + 6.8)
    w = W(32.8, -20.5, 32.8, 2); cristal(w, .1, w.L - .1, T, T + 7.2, 11, 4)
    juntas(W(-26, -23.05, 24, -23.05), (T + 7.4,)); juntas(W(-75, -23, -26, -23), (9.0, 10.8)); juntas(W(29.5, -23, 34.3, -23), (5.6, 8, 10.4))
    # Torre de la escalera, al oriente de la entrada
    B(C, 24.2, 29.4, -25.2, -19.5, -3, 17.2, K)
    for a, b in (((24.2, -25.2), (29.4, -25.2)), ((29.4, -25.2), (29.4, -19.5)), ((24.2, -19.5), (24.2, -25.2))): juntas(W(*a, *b), (5.6, 8, 10.4, 12.8, 15.2))
    w = W(29.4, -23, 34.3, -23); cristal(w, .3, 1.8, T, T + 6.4, 1, 4)
    # Bloque bajo de la esquina curva y cuerpo corto del costado occidental
    M.prisma(C, P((-80, -7.5), (-80, -42.4), (-73, -42.4), (-73, -47.4), (-40.6, -47.4), (-40.6, -40.7)) + arco(-35.1, -34.5, 6.2, -90, 0, n) + P((-28.9, -23.03), (-75.03, -23.03), (-75.03, -7.5)), -3, 7.2, K)
    for a, b in (((-73, -47.4), (-40.6, -47.4)), ((-80, -7.5), (-80, -42.4)), ((-73, -42.4), (-73, -47.4))): w = W(*a, *b); juntas(w, (2.4, 4.8)); w.rect(V, w.L * .4, w.L * .4 + 2.2, .4, 4.6, .06)
    w = W(-85, 9.2, -85, -7.5); juntas(w, (4.8, 7.2, 9.6)); cristal(w, 5, 14, 7.4, 10.4, 5, 1)
    # Terraza de la entrada, pórtico y cilindros
    B(C, -28.9, 34.3, -29, -21, -3, T, L); M.prisma(C, P((-28.9, -29.03), (-28.9, -34), (-16.5, -34)) + arco(2, -6, 29, -124, -52.5, n), -3, T, L)
    B(C, -20, -14.2, -28.2, -21.1, T - .1, T + 3.9); B(C, -5.2, -3, -28.2, -21.1, T - .1, T + 3.9); B(C, -14.3, -5.1, -28.2, -21.1, T + 2.8, T + 3.9, K, True)
    w = W(-14.2, -26, -5.2, -26); cristal(w, 0, w.L, T, T + 2.8, 7, 1)
    B(Q, -11.4, -4.4, -34, -26.2, T + 3.2, T + 3.5, base=True); B(C, -11.5, -4.3, -34.1, -28.25, T + 3.5, T + 4.8, K, True)
    for u in (-11.1, -5.3): B(C, u, u + .6, -33.8, -33.2, T - .1, T + 3.25)
    for u in (-21, 6): revolucion(M, C, *A(u, -31.6), [(1.6, T - .1), (1.6, T + 4.4), (0, T + 4.4)], 20 if cerca else 10)
    # Gradas anchas con jardineras que bajan a la calle
    m = 11
    for i in range(m):
        r0, r1, z = 29 + 2.2 * i, 31.2 + 2.2 * i, T - (i + 1) * T / (m + 1); a0, a1, k = -124 - .3 * i, -48 + 1.2 * i, 8 if cerca else 5
        M.prisma(C, arco(2, -6, r1, a0, a1, k) + arco(2, -6, r0, a0, a1, k)[::-1], -3, z)
        for j in range(3 if cerca else 1):            # franjas sembradas, alternadas
            b0 = a0 + 5 + ((i * 17 + j * 27) % 58); b1 = b0 + 9 + (i * 5 + j) % 5
            if b1 < a1 - 2 and (j == 0 or b0 > c1 + 1 or b1 < c0 - 1): M.prisma('cesped', arco(2, -6, r1 - .3, b0, b1, 3) + arco(2, -6, r0 + .5, b0, b1, 3)[::-1], z - .1, z + .28); c0, c1 = (b0, b1) if j == 0 else (min(c0, b0), max(c1, b1))
    # Terraza baja al pie de la caja rosada, con muro blanco
    M.prisma(C, P((34.32, -25.6), (41, -25.6), (41, -21), (45.4, -21), (45.4, 2), (34.32, 2)), -3, 1.0, L)
    for a, b in (((34.32, -25.6), (41, -25.6)), ((41, -25.6), (41, -21)), ((41, -21), (45.4, -21)), ((45.4, -21), (45.4, 2))): W(*a, *b).bloque(C, 0, math.dist(a, b), -3, 3.0, .04, -.35)
    B(C, 36, 43, -2.5, 2.0, .9, 6.0, K)

    # ---- Caja rosada de la esquina oriental
    B(Q, 19.8, 45.4, 2.02, 26.8, -3, 14.2, K)
    w = W(45.4, 2.02, 45.4, 26.8); juntas(w, (2.4, 4.8, 7.2, 9.6, 12)); w.bloque(C, 8.9, 13.1, 5.4, 9.6, .1); w.rect(V, 9.1, 12.9, 5.6, 9.4, .14)
    w.rect(C, 10.93, 11.07, 5.6, 9.4, .18); w.rect(C, 9.1, 12.9, 7.43, 7.57, .18)
    w = W(19.8, 2.02, 45.4, 2.02); juntas(w, (4.8, 7.2, 9.6, 12))
    # Cuerpo blanco de servicios, con ventanas cuadradas pequeñas
    M.prisma(C, P((.6, 29.5), (10.8, 29.5), (10.8, 26.85), (45.4, 26.85), (45.4, 49.6), (40.6, 49.6), (40.6, 54), (.6, 54)), -3, 9.2, K)
    for a, b, k in (((45.4, 26.85), (45.4, 49.6), 6), ((40.6, 54), (8.7, 54), 8)):
        w = W(*a, *b); juntas(w, (4.4,))
        for i in range(k):
            s = w.L * (i + .5) / k; w.rect(V, s - .6, s + .6, 5.4, 7.2, .05); w.rect('metal-perfil' if i % 2 else V, s - 1.0, s + 1.0, 0, 2.9, .05)
    # ---- Auditorio rosado de muro curvo y torre de tramoya
    cu = arco(-1.7, 28, 25, -148, -38, 18 if cerca else 9)
    M.prisma(Q, cu + P((8.6, 41.5), (-12, 41.5)), R - .1, 17.6, K)
    M.prisma(C, arco(-1.7, 28, 25.6, -148, -38, 18 if cerca else 9) + P((8.6, 41.5), (-12, 41.5)), R - .1, R + 1.3, K)
    for i in range(4 if cerca else 2, 9 if cerca else 4):
        w = Muro(M, cu[i], cu[i + 1])
        for a in (.12, .58): w.rect(V, w.L * a, w.L * (a + .3), 15.2, 16.6, .05)
    if cerca:
        for p, q in zip(cu, cu[1:]): juntas(Muro(M, p, q), (14.8,))
    B(C, -12, 8.65, 35, 54.02, -3, 22, K)
    for a, b in (((8.65, 35), (8.65, 54.02)), ((8.65, 54.02), (-12, 54.02)), ((-12, 54.02), (-12, 35)), ((-12, 35), (8.65, 35))): juntas(W(*a, *b), (10, 12.4, 14.8, 17.2, 19.6))
    B(C, 8.6, 13.5, 36, 42, 9.1, 17, K)

    # ---- Costado norte: seis módulos ciegos sobre columnas, y claraboyas en la cubierta
    p = 51 / 6
    w = W(-9, 19.6, -60, 19.6); cristal(w, .1, w.L - .1, .9, 5.2, 24, 2)
    for i in range(6):
        u = -60 + p * i; B(C, u + .25, u + p - .25, 19.55, 21.1, 5.2, R + .3, K, True); B(C, u + .1, u + .9, 20, 20.8, -3, 5.25); juntas(W(u + p - .25, 21.1, u + .25, 21.1), (7.6, 10))
        w = W(u + p, 19.6, u, 19.6); w.rect(V, -.24, .24, 5.2, R - .3, .05)
        if i: B(V, u - 2.9, u + 2.9, -4, 17, R - .1, R + 1.0, K); B(K, u - 3.3, u + 3.3, -4.4, 17.4, R + 1.0, R + 1.3, base=True)
    # Terraza norte baja, con su muro
    norte = [(-114.7, -3.2), (-85.03, -3.2), (-85.03, 9.23), (-75.03, 9.23), (-75.03, 13.63), (-60.03, 13.63), (-60.03, 21.12), (-9.03, 21.12), (-9.03, 29.53), (-12.03, 29.53), (-12.03, 54), (-17, 54), (-17, 37.5), (-20, 35), (-114.7, 34.6)]
    M.prisma('cesped', P(*norte), -3, .6)
    for a, b in (((-20, 35), (-114.7, 34.6)), ((-114.7, 34.6), (-114.7, -3.2)), ((-17, 37.5), (-20, 35)), ((-17, 54), (-17, 37.5))): W(*a, *b).bloque(C, 0, math.dist(a, b), -3, 1.6, .04, -.35)
    return M
