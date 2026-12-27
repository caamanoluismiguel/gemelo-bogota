"""Templete Eucarístico del parque Simón Bolívar. Planta: Catastro. Alzado: fotos de la UNAD y la Arquidiócesis (solo referencia de forma)."""
import math
from piezas import Malla, Muro, barra

PROCEDENCIA = ('MEDIDO: círculo de 42 m de diámetro, Catastro Bogotá (UAECD, CC BY 4.0), construcción 1089674; cúpula de 40 m de unidades prefabricadas, publicada por https://www.religiondigital.org/el_blog_de_dumar_espinosa/templete-Bogota-1968_7_2530616936.html ; '
               'doce columnas de concreto, Resolución 352 de 2020 (SCRD), https://ant.culturarecreacionydeporte.gov.co/sites/default/files/documentos_transparencia/resolucion_352_2020.pdf ; Gran Cruz de unos 19 m según https://ulianamolano.wixsite.com/artepublico-unad/post/templete-eucar%C3%ADstico . '
               'DEDUCIDO: columnas de 11,2 m por la separación de 10,6 m entre ellas en las fotos de esa misma página y de https://arquibogota.org.co/centro-de-informacion/articulos/historia-templete-eucaristico ; altura total de 14,5 m; flecha de la cúpula, casetones, antepecho y reja; giro de las columnas, explanada, rampa y sitio de la Gran Cruz en la imagen satelital World Imagery (Esri). '
               'SUPUESTO: piso a 1,4 m sobre el prado y pendiente suave de la explanada, porque el terreno real es un montículo; altar y jardineras en posición aproximada; no se modela el salón de abajo ni la zanja de la rampa.')
HUELLAS = [1089674]
FOTOS = []                                              # la de Commons de la carpeta solo muestra el lago y la cruz
ORIGEN = (-74.09409, 4.66073)
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.5, 'altura_que': 'la Gran Cruz', 'altura_tipo': 'deducida'}
COLORES = {'concreto': ((176, 172, 158), .95, 0), 'concreto-musgo': ((108, 113, 92), .98, 0), 'concreto-musgo-oscuro': ((97, 102, 83), .98, 0), 'ladrillo': ((176, 82, 58), .9, 0), 'piedra-piso': ((140, 134, 130), .95, 0),
           'cal': ((226, 224, 216), .95, 0), 'hueco': ((40, 38, 38), .9, 0), 'hierro-verde': ((38, 72, 58), .6, .3), 'concreto-cruz': ((150, 146, 138), .95, 0)}
X, Y, P = -1.46, -2.79, 1.4                              # centro y nivel del piso
CAMARAS = [((4.2, -44, 3.2), (-.6, -3, 7.6), 24), ((48, -62, 44), (0, -14, 2), 32), ((-34, -30, 3.0), (-1, -6, 7.4), 28)]
SOL = 225
SUELO_EN = [(-1.46, -8), (1, -14), (-5, -17)]


def hacer(cerca=True):
    M = Malla('templete'); f0 = math.radians(-6)
    o = lambda r, a, z: (X + r * math.cos(a), Y + r * math.sin(a), z)
    H, R = P + 11.2, 20.0; Z = P + 9.9                   # tope de columnas, radio de la cubierta, cara inferior del anillo
    bajo = lambda r: Z + 2.5 * (1 - (r / 17.2) ** 2); alto = lambda r: Z + .5 + 2.7 * (1 - (r / R) ** 2)

    def anillo(mat, r0, z0, r1, z1, n, a0=0.0, a1=2 * math.pi, inv=False):
        """Faja de revolución de (r0, z0) a (r1, z1): mira arriba si r baja; inv la voltea."""
        for i in range(n):
            a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
            q = [o(r0, a, z0), o(r0, b, z0), o(r1, b, z1), o(r1, a, z1)]; q = q[:3] if r1 < .01 else q
            M.cara(mat, q[::-1] if inv else q)
    N = 72 if cerca else 36
    # Cubierta: cáscara, canto y cielo
    rs = (R, 14, 7, 0) if cerca else (R, 11, 0)
    for i in range(24 if cerca else 12):                # cuñas de tono alterno, como se ven desde el aire
        n = N // (24 if cerca else 12); a, b = f0 + 2 * math.pi * i * n / N, f0 + 2 * math.pi * (i + 1) * n / N
        for r, s in zip(rs, rs[1:]): anillo('concreto-musgo' if i % 2 else 'concreto-musgo-oscuro', r, alto(r), s, alto(s), n, a, b)
    anillo('concreto', R, Z, R, alto(R), N, f0, f0 + 2 * math.pi)
    anillo('concreto', R, Z, 17.2, Z, N, f0, f0 + 2 * math.pi, True)
    anillo('concreto', 17.2, Z, 17.2, Z + .14, N // 2, f0, f0 + 2 * math.pi, True)
    cs = (17.2, 13, 8.5, 3.9) if cerca else (17.2, 10, 3.9)
    for r, s in zip(cs, cs[1:]): anillo('ladrillo', r, bajo(r) + .14, s, bajo(s) + .14, N // 2, f0, f0 + 2 * math.pi, True)
    anillo('concreto', 3.95, bajo(3.95) + .02, 0, bajo(0) - .05, 24 if cerca else 12, 0, 2 * math.pi, True)
    anillo('concreto', 3.95, bajo(3.95) + .02, 3.95, bajo(3.95) + .35, 24 if cerca else 12)
    if cerca: anillo('hueco', .45, bajo(0) - .09, 0, bajo(0) - .09, 8, 0, 2 * math.pi, True)
    k = 84 if cerca else 24
    for i in range(k):                                  # nervios radiales
        a = f0 + 2 * math.pi * (i + .5) / k; w = .11 if cerca else .16
        for r, s in zip(cs, cs[1:]):
            g = lambda t, e: (X + t * math.cos(a) - e * math.sin(a), Y + t * math.sin(a) + e * math.cos(a), bajo(t))
            M.cara('concreto', [g(r, w), g(s, w * .6), g(s, -w * .6), g(r, -w)][::-1])
    for r in ((14.6, 11.8, 9.0, 6.4) if cerca else (10,)): anillo('concreto', r + .1, bajo(r) - .03, r - .1, bajo(r) - .03, 42 if cerca else 24, f0, f0 + 2 * math.pi, True)
    # Doce columnas con ménsula, que asoman sobre el borde
    for i in range(12):
        a = f0 + math.pi * i / 6; q = lambda r, e: (X + r * math.cos(a) - e * math.sin(a), Y + r * math.sin(a) + e * math.cos(a))
        caja = lambda r0, r1, w, z0, z1: M.prisma('concreto', [q(r0, -w), q(r1, -w), q(r1, w), q(r0, w)], z0, z1, base=z0 > P)
        caja(19.35, 20.95, .42, -3, Z + .1); caja(20.06, 20.95, .42, Z + .1, H)
        if cerca: caja(20.9, 21.2, .24, P, H - .9); caja(19.2, 21.05, .56, P - .05, P + .3)
        z0, z1 = Z - 1.0, Z - .02                       # ménsula hacia adentro
        for e in (-.36, .36): t = [(*q(19.4, e), z0), (*q(19.4, e), z1), (*q(17.3, e), z1), (*q(17.3, e), z1 - .3)]; M.cara('concreto', t if e < 0 else t[::-1])
        M.cara('concreto', [(*q(19.4, -.36), z0), (*q(17.3, -.36), z1 - .3), (*q(17.3, .36), z1 - .3), (*q(19.4, .36), z0)])
        M.cara('concreto', [(*q(17.3, -.36), z1 - .3), (*q(17.3, -.36), z1), (*q(17.3, .36), z1), (*q(17.3, .36), z1 - .3)])
    # Plataforma circular con antepecho de piezas prefabricadas
    anillo('piedra-piso', 21.0, P, 0, P, N // 2); anillo('cal', 21.0, -3, 21.0, .28, N // 2); anillo('hueco', 20.75, .28, 20.75, P, N // 2); anillo('cal', 21.0, .28, 20.7, .28, N // 2)
    anillo('cal', 21.0, P - .45, 21.0, P + .02, N // 2); anillo('cal', 21.0, P + .03, 20.2, P + .03, N // 2)
    S0, S1 = math.radians(-101), math.radians(-61); NR = math.radians(97)  # explanada al sur, rampa al norte
    n = 132 if cerca else 40
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n - math.pi
        if S0 < a < S1 or abs(a - NR) < .15: continue
        q = lambda r, e: (X + r * math.cos(a) - e * math.sin(a), Y + r * math.sin(a) + e * math.cos(a)); w = .3 if cerca else .7
        A, B, C, D = q(21.03, -w), q(21.03, w), q(21.3, w), q(21.3, -w); z0, z1 = .26, P - .02
        M.cara('cal', [(*D, z0), (*C, z0), (*C, z1), (*D, z1)]); M.cara('cal', [(*D, z1), (*C, z1), (*B, z1), (*A, z1)])
        if cerca: M.cara('cal', [(*A, z0), (*D, z0), (*D, z1), (*A, z1)]); M.cara('cal', [(*C, z0), (*B, z0), (*B, z1), (*C, z1)])
    # Reja perimetral, con el portón al sur
    n = 144 if cerca else 24; rj = 18.9
    if cerca:
        for i in range(n):
            a = 2 * math.pi * i / n; g = lambda e, z, r=rj: (X + r * math.cos(a) - e * math.sin(a), Y + r * math.sin(a) + e * math.cos(a), z); w = .07 if i % 12 == 6 else .03
            f = [g(-w, P), g(w, P), g(w, P + 2.9), g(-w, P + 2.9)]; M.cara('hierro-verde', f); M.cara('hierro-verde', [(*g(e, z, rj - .02)[:2], z) for e, z in ((w, P), (-w, P), (-w, P + 2.9), (w, P + 2.9))])
    for z in (P + .25, P + 2.4): anillo('hierro-verde', rj + .03, z, rj + .03, z + .08, N // 2); anillo('hierro-verde', rj - .04, z, rj - .04, z + .08, N // 2, inv=True)
    # Explanada sur en trapecio, con bordillos y jardineras
    e0, e1, e2, e3 = (-5.3, -22.6), (8.6, -21.4), (18.2, -44.6), (-8.6, -44.6); zf = .12
    M.cara('piedra-piso', [(e3[0], e3[1], zf), (e2[0], e2[1], zf), (e1[0], e1[1], P + .06), (1.7, -23.75, P + .06), (e0[0], e0[1], P + .06)])
    M.cara('piedra-piso', [(e0[0], e0[1], P + .06), (1.7, -23.75, P + .06), (e1[0], e1[1], P + .06), (*o(20.3, S1 - .06, 0)[:2], P + .06), (*o(20.3, S0 + .06, 0)[:2], P + .06)])
    W = Muro(M, e3, e2); W.rect('concreto', 0, W.L, -3, zf, 0)
    for a, b, sg in ((e2, e1, 1), (e0, e3, 1)):
        W = Muro(M, a, b); za, zb = (zf, P + .06) if a[1] < b[1] else (P + .06, zf); L = W.L; h = .22
        W.plano('concreto', [(0, -3), (L, -3), (L, zb + h), (0, za + h)], .25); W.plano('concreto', [(L, -3), (0, -3), (0, za + h), (L, zb + h)], -.05)
        M.cara('concreto', [W.g(0, .25, za + h), W.g(L, .25, zb + h), W.g(L, -.05, zb + h), W.g(0, -.05, za + h)])
        for s in (0, L): q = [W.g(s, d, z) for d, z in ((-.05, -3), (.25, -3), (.25, (za if s == 0 else zb) + h), (-.05, (za if s == 0 else zb) + h))]; M.cara('concreto', q if s == 0 else q[::-1])
        if cerca:
            for h0 in (.65, 1.0): barra(M, 'hierro-verde', W.g(0, .1, za + h0), W.g(L, .1, zb + h0), .035, 3)
            for i in range(9): s = .1 + (L - .2) * i / 8; z = za + (zb - za) * s / L; barra(M, 'hierro-verde', W.g(s, .1, z), W.g(s, .1, z + 1.0), .035, 3)
    # Rampa norte: muros laterales que bajan y reja del salón
    r0, r1 = (-6.95, 17.9), (-7.9, 36)
    for sx in (-2.4, 2.4):
        A, B = (r0[0] + sx, r0[1]), (r1[0] + sx, r1[1]); W = Muro(M, A, B); L = W.L
        for d, sg in ((.15, 1), (-.15, -1)): q = [(0, -3), (L, -3), (L, .3), (0, P)]; W.plano('concreto', q[::sg], d)
        M.cara('concreto', [W.g(0, .15, P), W.g(L, .15, .3), W.g(L, -.15, .3), W.g(0, -.15, P)]); M.cara('concreto', [W.g(L, .15, -3), W.g(L, -.15, -3), W.g(L, -.15, .3), W.g(L, .15, .3)])
        if cerca:
            barra(M, 'hierro-verde', W.g(0, 0, P + .9), W.g(L, 0, 1.2), .035, 3)
            for i in range(8): s = .1 + (L - .2) * i / 7; z = P + (.3 - P) * s / L; barra(M, 'hierro-verde', W.g(s, 0, z), W.g(s, 0, z + .9), .035, 3)
    M.cara('concreto', [(r0[0] - 2.2, r0[1], .1), (r0[0] + 2.2, r0[1], .1), (r1[0] + 2.2, r1[1], .1), (r1[0] - 2.2, r1[1], .1)])
    # Altar y jardineras blancas
    M.prisma('cal', [(-3.6, 6.4), (.7, 6.4), (.7, 7.8), (-3.6, 7.8)], P - .1, P + 1.1)
    if cerca:
        for x0, x1 in ((-9.5, -3.6), (.8, 6.6)): M.prisma('cal', [(x0, -14.2), (x1, -14.2), (x1, -13.2), (x0, -13.2)], P - .1, P + .4)
    # Gran Cruz sobre su base redonda, al sur
    cx, cy = 6.8, -64.0; c = [(cx + 4.6 * math.cos(2 * math.pi * i / 24), cy + 4.6 * math.sin(2 * math.pi * i / 24)) for i in range(0, 24, 1 if cerca else 2)]
    M.prisma('piedra-piso', c, -3, .2)
    t = lambda w, d, z: [(cx - w, cy - d, z), (cx + w, cy - d, z), (cx + w, cy + d, z), (cx - w, cy + d, z)]
    a, b = t(.62, .5, .15), t(.26, .22, 19.0)
    for i in range(4): j = (i + 1) % 4; M.cara('concreto-cruz', [a[i], a[j], b[j], b[i]])
    M.cara('concreto-cruz', b); M.prisma('concreto-cruz', [(cx - 3.8, cy - .2), (cx + 3.8, cy - .2), (cx + 3.8, cy + .2), (cx - 3.8, cy + .2)], 14.7, 15.3, base=True)
    return M
