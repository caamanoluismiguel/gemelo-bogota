"""Cinemateca de Bogotá (Colectivo 720, 2019). Dos volúmenes forrados en parales metálicos sobre un zócalo de concreto."""
import json, math, os, random
from piezas import Malla, Muro, Marco, barra

PROCEDENCIA = ('MEDIDO: costados oriental, occidental y norte, Catastro Bogotá (577546, dibujado como un solo rectángulo). '
               'DEDUCIDO: quiebre del frente hacia la glorieta y zócalo sur (contorno de OpenStreetMap 640058487), división en dos volúmenes, separación, alto de 22 m, parales y vanos, '
               'por proporción en las fotos de la obra publicadas por ArchDaily (artículos 1120484 y 1053536) y por la Alcaldía de Bogotá. SUPUESTO: fachada oriental y cubierta.')
HUELLAS = [577546]
FOTOS = ['ArchDaily 1120484, LlanoFotografia (referencia, no Commons)', 'Alcaldía de Bogotá, vista aérea 2019 (referencia, no Commons)']
ORIGEN = (-74.06753, 4.60331)              # planta.json traía un punto sobre la calle 18; este es el edificio
DATOS = {'procedencia': PROCEDENCIA, 'altura_m': 22.0, 'altura_tipo': 'deducida'}
COLORES = {'metal-cafe': ((112, 66, 44), .55, .25), 'metal-cafe-claro': ((134, 82, 56), .55, .25), 'metal-sombra': ((58, 38, 30), .7, .1), 'concreto': ((178, 174, 164), .95, 0), 'concreto-sombra': ((120, 116, 108), .95, 0),
           'vidrio': ((44, 54, 60), .12, .25), 'vidrio-claro': ((176, 192, 198), .25, .1), 'cubierta-blanca': ((226, 228, 226), .8, 0), 'bronce': ((186, 146, 62), .35, .7), 'hierro': ((54, 54, 56), .5, .5)}
m = Marco(-.8, -20.3, 64.9)                # u hacia el norte por la carrera 3, v hacia el occidente
cam = lambda u, v, z: (*m(u, v), z)
CAMARAS = [(cam(-52, 52, 1.7), cam(-3, 18, 10), 30), (cam(14, 100, 46), cam(20, 14, 6), 34), (cam(3, 48, 1.7), cam(24, 20, 7), 36)]
SOL = 262
ZP, ZL, ZT = 5.6, 4.75, 21.7
ZOC = [(-26.2, -.3), (66, -.3), (66, 27.6), (53.6, 28.6), (32.9, 26.9), (14.3, 25.1), (-7.7, 24.6), (-26.2, 10.7)]
SUR = [(-9.9, .2), (17.5, .2), (17.5, 23.9), (1.5, 24.2), (-7.7, 23.6), (-21.2, 13.6)]
NOR = [(27.5, .2), (62, .2), (62, 25.2), (27.5, 23.4)]


def parales(W, cerca, tipo, semilla):
    """tipo 0: lámina acanalada. 1: parales cerrados con franjas. 2: parales con vidrio claro a la vista."""
    M, L, R = W.M, W.L, random.Random(semilla); z0, z1 = ZP - .15, ZT + .3
    niv = [9.05, 12.35, 15.65, 18.95]
    def paral(s, a, z, zt, d0, d1, mat):
        q = [W.l.p(s, d0), W.l.p(s, d1), W.l.p(s + a, d1), W.l.p(s + a, d0)]
        for p, r in zip(q, q[1:]): M.cara(mat, [(*p, z), (*r, z), (*r, zt), (*p, zt)])
    if not tipo:
        W.rect('metal-cafe', 0, L, z0, z1, .1); n = max(2, int(L / (.55 if cerca else 3)))
        for i in range(n): paral(L * i / n + .05, .16, z0, z1, .1, .24, 'metal-cafe')
        if cerca: [W.rect('metal-sombra', 0, L, z - .03, z + .03, .13) for z in niv]
        return
    W.rect('metal-sombra', 0, L, ZP, ZT - .1, 0); W.rect('vidrio', 0, L, ZP + .1, niv[0] - .35, .05)
    s = .05
    while s < L - .3:                          # grupos de parales, separados por láminas anchas o por vidrio
        g = min(L - s, R.uniform(1.3, 3.1)); claro = tipo == 2 and R.random() < .55
        if claro:
            for a, b in zip(niv, niv[1:] + [ZT - .2]): W.rect('vidrio-claro', s, s + g, a + .5, b - .15, .05)
        e = .27 if cerca else 1.3; an = .085 if cerca else .5; k = int(g / e)
        for i in range(k):
            x = s + i * e; d = .52
            paral(x, an, niv[0] - .1, z1 - (.0 if i % 2 else .12), .16, d, 'metal-cafe')
            if i % 2 == 0 or not cerca: paral(x + .04, an, z0 - (.1 if i % 4 else 0), niv[0] + (.25 if i % 4 else -.12), .2, d + .1, 'metal-cafe')
        x = s + k * e
        if x + .3 < L:
            if claro and R.random() < .6: W.rect('vidrio-claro', x, x + .34, ZP + .3, ZT - .15, .1)
            else: paral(x, .3, z0, z1 - .05, .1, .42, 'metal-cafe-claro')
        s = x + .42
    for z in niv: W.bloque('metal-sombra', 0, L, z - .06, z + .06, .15)


def hacer(cerca=True):
    M = Malla('cinemateca'); P = [m(*q) for q in ZOC]; ent = 7.2
    # Losa del zócalo, que es la terraza
    M.prisma('concreto', P, ZL, ZP, 'concreto', base=True)
    muro = lambda a, b: Muro(M, m(*a), m(*b))
    # Volúmenes
    for V, tipos in ((SUR, (0, 0, 2, 2, 1, 0)), (NOR, (0, 0, 2, 0))):
        n = len(V); M.cara('cubierta-blanca', [(*m(*q), ZT - .1) for q in V])
        for i in range(n): parales(muro(V[i], V[(i + 1) % n]), cerca, tipos[i], i + n)
    # Zócalo sobre la glorieta: concreto a la vista con ranuras
    W = muro(ZOC[6], ZOC[7]); X = [(2.8, 3.2), (4.0, 4.9), (12.4, 12.75), (13.25, 13.6), (14.8, 15.6), (16.1, 16.4), (17.3, 18.1)]; a = 0
    for x0, x1 in X + [(W.L, W.L)]:
        W.rect('concreto', a, x0, 1.1, 4.4, 0); a = x1
        if x1 == x0: break
        W.rect('vidrio', x0, x1, 1.1, 4.4, -.35)
        for q in ([(x0, -.35, 1.1), (x0, -.35, 4.4), (x0, 0, 4.4), (x0, 0, 1.1)], [(x1, 0, 1.1), (x1, 0, 4.4), (x1, -.35, 4.4), (x1, -.35, 1.1)], [(x0, -.35, 1.1), (x0, 0, 1.1), (x1, 0, 1.1), (x1, -.35, 1.1)]): M.cara('concreto-sombra', [W.g(*p) for p in q])
    W.rect('concreto', 0, W.L, -3, 1.1, 0); W.rect('concreto', 0, W.L, 4.4, ZL, 0)
    if cerca:
        for s in (1.4, 5.6, 11.6, 18.9): W.rect('concreto-sombra', s, s + .02, 0, ZP - .05, .03)
        W.rect('concreto-sombra', 0, W.L, 1.06, 1.08, .03)
        W.anillo('bronce', 8.7, 3.72, .74, .1, .07, 0, 2 * math.pi); W.anillo('bronce', 8.7, 3.72, .46, .09, .07, .5, 5.8); W.anillo('bronce', 8.7, 3.72, .2, .08, .07, .4, 5.6); W.bloque('bronce', 8.72, 9.42, 3.68, 3.76, .07)
        letras(M, W, 'DE BOGOTÁ', 7.6, 9.75, 2.02, .27, 1, .06, .06)
    else: W.anillo('bronce', 8.7, 3.72, .5, .3, .07, 0, 2 * math.pi)
    letras(M, W, 'CINEMATECA', 6.2, 11.1, 2.42, .46, cerca, .07, .07)
    for a, b in ((ZOC[7], ZOC[0]), (ZOC[0], ZOC[1]), (ZOC[1], ZOC[2])): W = muro(a, b); W.rect('concreto', 0, W.L, -3, ZL, 0)
    W = muro(ZOC[1], ZOC[2]); [W.rect('vidrio', s, s + 3.4, .5, 4.2, .04) for s in (4, 9, 14, 19)]
    # Frente vidriado de la carrera 3, bajo la losa
    def vidriera(a, b, r, col):
        W = muro(a, b); L = W.L; W.rect('vidrio', 0, L, -.1, ZL, -r); W.bloque('concreto', 0, L, -3, .12, .0, -r); n = max(2, round(L / 1.25))
        for i in range(n + 1): s = min(L * i / n, L - .06); W.bloque('hierro', s, s + .06, .12, ZL, -r + .08, -r) if cerca or i % 4 == 0 else None
        if cerca: W.bloque('hierro', 0, L, 2.7, 2.78, -r + .07, -r)
        for s in col: W.bloque('concreto', s - .3, s + .3, -.1, ZL, -.25, -.85)
    E0, E1 = (27.4, 26.35), (15.8, 25.25)      # boca de la entrada
    vidriera((66, 27.6), (53.6, 28.6), 1.5, (.6, 6)); vidriera((53.6, 28.6), (32.9, 26.9), 1.5, (.4, 5.4, 10.4, 15.4)); vidriera((32.9, 26.9), E0, 1.5, (.4, 5.1))
    vidriera((9.5, 25.0), (-2.6, 24.72), .3, ())
    for a, b in ((E1, (9.5, 25.0)), ((-2.6, 24.72), (-7.7, 24.6))): W = muro(a, b); W.rect('concreto', 0, W.L, -3, ZL, 0)
    W = muro((9.5, 25.0), (-2.6, 24.72)); W.bloque('concreto', 0, W.L, -3, 1.0, 0, -.3); [W.bloque('concreto', s - .35, s + .35, 1, ZL, 0, -.3) for s in (.35, 6, W.L - .35)]
    pr = 11.0                                  # galería que cruza el edificio
    for a, b, mat in (((27.4, 26.35), (27.4, 26.35 - pr), 'concreto-sombra'), ((27.4, 26.35 - pr), (15.8, 25.25 - pr), 'vidrio'), ((15.8, 25.25 - pr), (15.8, 25.25), 'concreto')): W = muro(a, b); W.rect(mat, 0, W.L, -.1, ZL, 0)
    M.cara('concreto-sombra', [(*m(*q), .03) for q in ((15.8, 25.25 - pr), (27.4, 26.35 - pr), E0, E1)])
    W = muro(E0, E1); letras(M, W, 'CINEMATECA', 2.6, 8.6, ZL + .17, .52, cerca, .12, .1)
    W = muro((27.4, 26.35 - pr), (15.8, 25.25 - pr)); [W.bloque('hierro', s, s + .09, 0, 3, .08) for s in [i * 1.45 for i in range(9)]]; W.bloque('concreto-sombra', 0, W.L, 3, ZL, .1)
    # Baranda y jardineras de la terraza en la separación
    a, b = cam(27.4, 26.1, ZP), cam(17.6, 25.1, ZP)
    for h in (1.0, .55) if cerca else (1.0,): barra(M, 'hierro', (*a[:2], ZP + h), (*b[:2], ZP + h), .04)
    for i in range(9 if cerca else 4): k = i / (8 if cerca else 3); q = [a[j] + (b[j] - a[j]) * k for j in (0, 1)]; barra(M, 'hierro', (*q, ZP), (*q, ZP + 1), .03)
    return M


def letras(M, W, texto, s0, s1, z, alto, cerca, d=.1, fondo=.35):
    """Letrero de bronce, con la letra que trae Blender."""
    import bpy
    c = bpy.data.curves.new('letras', 'FONT'); c.body = texto; c.size = 1; c.resolution_u = 2 if cerca else 1; c.offset = .01
    o = bpy.data.objects.new('letras', c); bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = [v.co.copy() for v in me.vertices]; C = [list(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    x0, x1, y0, y1 = min(v.x for v in V), max(v.x for v in V), min(v.y for v in V), max(v.y for v in V); n = {}
    q = lambda v, e: W.g(s0 + (v.x - x0) / (x1 - x0) * (s1 - s0), e, z + (v.y - y0) / (y1 - y0) * alto)
    for f in C:
        k = sum(V[a].x * V[b].y - V[b].x * V[a].y for a, b in zip(f, f[1:] + f[:1])); f = f if k > 0 else f[::-1]
        M.cara('bronce', [q(V[i], d) for i in f]); M.cara('bronce', [q(V[i], d - fondo) for i in f[::-1]])
        for e in zip(f, f[1:] + f[:1]): n[e] = 1
    for a, b in n:
        if (b, a) not in n: M.cara('bronce', [q(V[a], d), q(V[a], d - fondo), q(V[b], d - fondo), q(V[b], d)])
