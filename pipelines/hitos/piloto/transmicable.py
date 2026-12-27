"""TransMiCable, estación Manitas: estación en ángulo con dos bocas rojas, sus pilonas vecinas y cabinas."""
import math
from piezas import Malla, Marco, Muro, barra, revolucion

PROCEDENCIA = ('MEDIDO: contorno de la estación, unión de 24 construcciones de Catastro Bogotá (UAECD, CC BY 4.0), que la tiene partida por los lotes viejos; se dejan en pie el CADE vecino y las casas. '
               'DEDUCIDO: altura de 14,2 m por la proporción de la fachada occidental en la foto «Manitas TransMiCable» contra su ancho medido (OpenStreetMap, ODbL, anota 15 m y 3 pisos); franja oscura con letrero, persianas blancas, base de concreto y boca roja de la misma foto; '
               'cubierta verde, lugar de las dos bocas, soporte de la salida occidental y pilona nororiental de la imagen satelital World Imagery (Esri), corregida por la inclinación de la toma; rumbo de la línea y pilona occidental de OpenStreetMap; pilona y cabinas en las fotos «TransMiCable P1140573» y «TransMiCable P1140725». '
               'SUPUESTO: detalle de las fachadas sur, suroriental y nororiental, que no salen en las fotos y repiten la occidental; persianas donde en 2018 había un aviso azul temporal; altura de las pilonas y terreno plano: en la realidad la ladera sube al occidente.')
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 14.2, 'altura_tipo': 'deducida', 'altura_que': 'borde de la cubierta de la estación'}
COLORES = {'concreto': ((172, 168, 160), .9, 0), 'concreto-bloque': ((138, 138, 136), .95, 0), 'metal-oscuro': ((52, 53, 60), .5, .3), 'metal-cubierta': ((28, 98, 90), .6, .2), 'metal-blanco': ((226, 226, 222), .5, .1),
           'vidrio': ((44, 52, 60), .15, .2), 'metal-rojo': ((206, 34, 58), .4, .1), 'metal': ((150, 156, 160), .5, .4), 'sombra': ((34, 34, 38), .95, 0)}
ORIGEN = (-74.15057, 4.55028)
HUELLAS = [1946499, 1946511, 1946512, 1946513, 1946514, 1946515, 1946516, 1946517, 1946518, 1946519, 1946521, 1946522, 1946523, 1946524, 1946525, 1946526, 1946529, 1946530, 1946531, 1946551, 1946552, 1946553, 1946554, 1946555]
FOTOS = ['File:Manitas TransMiCable.jpg', 'File:TransMiCable P1140573 (46440071102).jpg', 'File:TransMiCable P1140725.jpg']
CAMARAS = [((-62, -22, 5), (-15, 1, 6.6), 30), ((-95, 12, 42), (-6, 1, 5), 34), ((-42, 14, 3), (-17, 0, 7.6), 24)]
SOL = 250
PLANTA = [(-14.7, -12.3), (13.6, -11.6), (28, 12.9), (7.8, 24.5), (-1.5, 11.2), (-14.7, 10.8)]
OCC, NOR = Marco(-14.7, -.2, 180), Marco(16.1, 19.75, 60.1)     # bocas: u sale de la fachada, v a lo ancho
VIA, PISO, LUZ, BORDE = 3.05, 4.3, 11.3, 14.2                  # media separación de vías, andén, arranque y tope de la franja oscura
LETRAS = {'M': '1000111011101011000110001', 'a': '0000001110100101001001101', 'n': '0000010110110011000110001', 'i': '0010000000001000010000100', 't': '0100011100010000100000110', 's': '0000001110110000011011100'}


def fuera(p, d):
    """Contorno corrido d hacia afuera."""
    q = []
    for i, (x, y) in enumerate(p):
        (a, b), (c, e) = p[i - 1], p[(i + 1) % len(p)]
        l, m = math.dist((a, b), (x, y)), math.dist((x, y), (c, e)); n = ((y - b) / l, -(x - a) / l); k = ((e - y) / m, -(c - x) / m); s = 1 + n[0] * k[0] + n[1] * k[1]
        q.append((x + (n[0] + k[0]) * d / s, y + (n[1] + k[1]) * d / s))
    return q


def hacer(cerca=True):
    M = Malla('transmicable'); n = 6
    M.prisma('concreto-bloque', PLANTA, -3, 2.6); M.prisma('concreto', fuera(PLANTA, .12), 2.6, PISO, base=True); M.prisma('vidrio', fuera(PLANTA, -.05), PISO, 13.2)
    # Franja oscura volada, antepecho y cubierta de dos aguas muy tendidas
    a, b, c = fuera(PLANTA, .1), fuera(PLANTA, .55), fuera(PLANTA, .2)
    A, B, C, D, E, F = [(*p, 13.7) for p in c]; m = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 14.05); P, Q, R = m(A, F), m(B, E), m(C, D)
    for f in ((A, B, Q, P), (B, C, R, Q), (D, E, Q, R), (E, F, P, Q)): M.cara('metal-cubierta', f[:3]); M.cara('metal-cubierta', (f[0], f[2], f[3]))
    M.cara('metal-cubierta', (F, A, P)); M.cara('metal-cubierta', (C, D, R))
    for i in range(n):
        j = (i + 1) % n; k = lambda p, z: (*p, z)
        M.cara('metal-oscuro', [k(b[i], LUZ), k(b[j], LUZ), k(b[j], BORDE), k(b[i], BORDE)]); M.cara('metal-oscuro', [k(a[j], LUZ), k(b[j], LUZ), k(b[i], LUZ), k(a[i], LUZ)])
        M.cara('metal', [k(b[i], BORDE), k(b[j], BORDE), k(c[j], BORDE), k(c[i], BORDE)]); M.cara('metal-oscuro', [k(c[j], 13.7), k(c[i], 13.7), k(c[i], BORDE), k(c[j], BORDE)])
        W = Muro(M, PLANTA[i], PLANTA[j]); boca = {5: OCC, 2: NOR}.get(i)
        def persiana(s0, s1):
            q = 15 if cerca else 5
            for f in range(q):
                z = PISO + .15 + (LUZ - PISO - .3) * f / q
                if cerca: W.bloque('metal-blanco', s0, s1, z, z + .22, .5, .28)
                else: W.rect('metal-blanco', s0, s1, z, z + .75, .3)
            t = max(1, round((s1 - s0) / 3))
            for f in range(t + 1) if cerca else (): s = s0 + .06 + (s1 - s0 - .12) * f / t; W.bloque('metal-oscuro', s - .06, s + .06, PISO, LUZ, .27)
        if boca:                              # hueco del cable entre dos paños de persiana
            s = (W.l.inv(*boca(0, 0))[0] if hasattr(W.l, 'inv') else math.dist(PLANTA[i], boca(0, 0))); s0, s1 = s - 5.6, s + 5.4
            W.rect('sombra', s0, s1, PISO + .02, LUZ, .04); persiana(.1, s0); persiana(s1, W.L - .1)
            for x in (s0, s1): W.bloque('metal-oscuro', x - .15, x + .15, PISO, LUZ, .55)
            W.bloque('metal', s0, s1, PISO, PISO + .15, .8); W.rect('sombra', s - 3.4, s + .2, .05, 2.5, .05)
            if cerca:
                for x in (s - 4.5, s + 4.5): W.bloque('metal', x - .2, x + .2, PISO + .15, 9.4, .5)
                for h in (.6, .85, 1.1):
                    for x, y in ((s0, s0 + 1.2), (s1 - 1.2, s1)): W.bloque('metal', x, y, PISO + h, PISO + h + .05, .75, .7)
        else:
            persiana(.1, W.L - .1); t = max(1, round(W.L / 4.6))
            for f in range(t): s = W.L * (f + .5) / t; W.rect('vidrio', s - 1.5, s + 1.5, .7, 2.3, .04)
    # Letrero de la fachada occidental: cuadro con la T y el nombre
    W = Muro(M, PLANTA[5], PLANTA[0]); d = .58; u0 = .5
    for r in ((0, 1.6, 0, .1), (0, 1.6, 1.4, 1.5), (0, .1, .1, 1.4), (1.5, 1.6, .1, 1.4), (.45, 1.15, .95, 1.12), (.71, .89, .35, .95)): W.rect('metal-blanco', u0 + r[0], u0 + r[1], 12 + r[2], 12 + r[3], d)
    if cerca:
        s = u0 + 2.1; e = .165
        for l in 'Manitas':
            for f in range(5):
                g = LETRAS[l][f * 5:f * 5 + 5]; x = 0
                while x < 5:
                    if g[x] == '1':
                        y = x
                        while y < 5 and g[y] == '1': y += 1
                        W.rect('metal-blanco', s + x * e, s + y * e, 12.25 + (4 - f) * .2, 12.25 + (5 - f) * .2, d); x = y
                    else: x += 1
            s += 5.6 * e
    else: W.rect('metal-blanco', u0 + 2.2, u0 + 7.6, 12.4, 13, d)

    def sale(G, linea, apoyos, cabinas):
        """Boca roja, pilonas, cables y cabinas sobre el eje de una salida."""
        g = lambda u, v, z: (*G(u, v), z)
        pf = [(-4.9, 6.4), (-4.7, 8.1), (-3.9, 9.3), (-2.6, 10.1), (2.6, 10.1), (3.9, 9.3), (4.7, 8.1), (4.9, 6.4)]; x1, x2 = .1, 5.3; q = lambda y, h: (y * .84, 6.4 + (h - 6.4) * .74)
        for (u, z), (v, w) in zip(pf, pf[1:]):
            (u2, z2), (v2, w2) = q(u, z), q(v, w)
            M.cara('metal-rojo', [g(x1, u, z), g(x2, u, z), g(x2, v, w), g(x1, v, w)]); M.cara('metal-rojo', [g(x2, u, z), g(x2, u2, z2), g(x2, v2, w2), g(x2, v, w)])
            M.cara('sombra', [g(x2, v2, w2), g(x2, u2, z2), g(x1, u2, z2), g(x1, v2, w2)])
        for (u, z), sg in ((pf[0], 1), (pf[-1], -1)): u2 = u * .84; M.cara('metal-rojo', [g(x1, u, z), g(x1, u2, z), g(x2, u2, z), g(x2, u, z)][::sg])
        M.prisma('metal', G.rect(1.2, 4.6, -2.1, 2.1), 10.13, 10.35)
        for u in (1.6, 4.4): M.prisma('metal', G.rect(u - .2, u + .2, -.25, .25), PISO + .16 if u < .8 else 2.7, 9.0, base=True)
        M.prisma('metal', G.rect(.6, 5, -.3, .3), 8.6, 8.95, base=True); W = Muro(M, G(4.7, -2.9), G(4.7, 2.9)); W.bloque('metal', 0, W.L, 8.65, 8.9, .1, -.1)
        if cerca:
            for sg in (-1, 1):
                for u in (1, 2.2, 3.4, 4.6): barra(M, 'sombra', g(u, sg * VIA - .07, 9.3), g(u, sg * VIA + .07, 9.3), .22, 8)
        for px, zc, corona in apoyos:         # pilona con cabezal, balancines y pasarela
            revolucion(M, 'metal', *G(px, 0), [(.8, -6), (.8, -.2), (.62, .1), (.42, zc - .6)], 14 if cerca else 7); revolucion(M, 'concreto', *G(px, 0), [(1.2, -6), (1.2, .6), (0, .6)], 8)
            viga = lambda a, b, r: barra(M, 'metal', g(px + a[0], a[1], zc + a[2]), g(px + b[0], b[1], zc + b[2]), r, 4)
            viga((0, -2.7, -.5), (0, 2.7, -.5), .3)
            for sg in (-1, 1):
                viga((-2.2, sg * VIA, -.32), (2.2, sg * VIA, -.32), .13)
                if corona: viga((0, sg * 2.2, -.6), (0, sg * 3.05, 1.7), .22); viga((0, sg * 1.2, -.5), (0, sg * 3.05, 1), .12)
                for i in range(8 if cerca else 0): u = px - 2.1 + .6 * i; barra(M, 'sombra', g(u, sg * VIA - .07, zc - .2), g(u, sg * VIA + .07, zc - .2), .2, 8)
            if corona: viga((0, -3.3, 1.7), (0, 3.3, 1.7), .12)
            if cerca:
                for x in (-.55, .55): viga((x, -2.7, .4), (x, 2.7, .4), .035); [viga((x, y, -.4), (x, y, .4), .03) for y in (-2.7, -1.35, 0, 1.35, 2.7)]
        def cable(x):
            for (x0, z0), (x1, z1) in zip(linea, linea[1:]):
                if x0 <= x <= x1: return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        for sg in (-1, 1):
            for (x, z), (X, Z) in zip(linea, linea[1:]): barra(M, 'sombra', g(x, sg * VIA, z), g(X, sg * VIA, Z), .05 if cerca else .08, 4 if cerca else 3)
        for x, sg in cabinas:                 # cabina de diez puestos: barril de vidrio negro, aro rojo, panel solar y brazo
            y, zt = sg * VIA, cable(x); z0 = zt - 4.7; w = 1.02
            P = [(-.95, 0), (.95, 0), (1.3, .55), (1.42, 1.25), (1.32, 1.85), (1.05, 2.35), (-1.05, 2.35), (-1.32, 1.85), (-1.42, 1.25), (-1.3, .55)]; m = len(P); h = lambda p, d, k=1.0: g(x + p[0] * k, y + d, z0 + 1.2 + (p[1] - 1.2) * k)
            M.cara('vidrio', [h(p, -w) for p in P]); M.cara('vidrio', [h(p, w) for p in P[::-1]])
            for i in range(m):
                p, r = P[i], P[(i + 1) % m]; M.cara('metal-rojo' if i in (0, 5) else 'vidrio', [h(p, -w), h(p, w), h(r, w), h(r, -w)])
                for d, o in ((-w, 1), (w, -1)):
                    if cerca: barra(M, 'metal-rojo', h(p, d), h(r, d), .085, 4)
                    else: d *= 1.02; M.cara('metal-rojo', [h(p, d), h(r, d), h(r, d, .86), h(p, d, .86)][::o])
            M.prisma('metal-oscuro', G.rect(x - .8, x + .8, y - .75, y + .75), z0 + 2.5, z0 + 2.58, base=True)
            if cerca:
                for d, p, r in ((-w - .03, x - .75, x + .45), (w + .03, x + .75, x - .45)): V = Muro(M, G(p, y + d), G(r, y + d)); V.rect('metal-blanco', 0, .24, z0 + .55, z0 + .8, 0); V.rect('metal-blanco', .34, 1.2, z0 + .6, z0 + .72, 0)
                for d in (-w - .02, w + .02): V = Muro(M, *((G(x - .02, y + d), G(x + .02, y + d))[::1 if d < 0 else -1])); V.rect('metal-rojo', 0, .04, z0 + .3, z0 + 2.2, 0)
            barra(M, 'metal', g(x, y, z0 + 2.35), g(x + .25, y, z0 + 3.3), .09, 4); barra(M, 'metal', g(x + .25, y, z0 + 3.3), g(x, y, zt - .05), .09, 4); barra(M, 'sombra', g(x - .4, y, zt + .06), g(x + .4, y, zt + .06), .11, 4)
    sale(OCC, [(.5, 9.1), (5.3, 9.15), (11.3, 9.5), (35, 13), (50, 15.6)], [(11.3, 9.5, False), (35, 13, True)], [(7.6, 1), (17.5, -1), (43, 1)])
    sale(NOR, [(.5, 9.1), (5.3, 9.15), (18.5, 11), (36, 10.4)], [(18.5, 11, True)], [(8, -1), (13.5, 1)])
    return M
