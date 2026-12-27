"""Juego de piezas de los hitos. Medidas en metros; x al oriente, y al norte, z arriba."""
import math
import bpy


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(nombre, rgb, rugosidad=0.8, metal=0.0):
    m = bpy.data.materials.get(nombre) or bpy.data.materials.new(nombre)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    lin = [((c / 255 + 0.055) / 1.055) ** 2.4 if c > 10 else c / 255 / 12.92 for c in rgb]
    p.inputs['Base Color'].default_value = (*lin, 1)
    p.inputs['Roughness'].default_value = rugosidad
    p.inputs['Metallic'].default_value = metal
    return m


class Malla:
    """Junta caras por material y crea un solo objeto por material."""

    def __init__(self, nombre):
        self.nombre, self.v, self.c = nombre, {}, {}

    def cara(self, mat, pts):
        v = self.v.setdefault(mat, [])
        self.c.setdefault(mat, []).append(list(range(len(v), len(v) + len(pts))))
        v.extend(pts)

    def prisma(self, mat, planta, z0, z1, tapa=None, base=False):
        """Planta sin repetir el primer punto. Siempre queda mirando hacia afuera."""
        if area(planta) < 0:
            planta = planta[::-1]
        n = len(planta)
        for i in range(n):
            a, b = planta[i], planta[(i + 1) % n]
            self.cara(mat, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)])
        self.cara(tapa or mat, [(*p, z1) for p in planta])
        if base:
            self.cara(mat, [(*p, z0) for p in planta[::-1]])

    def crear(self, materiales, datos=None):
        raiz = bpy.data.objects.new(self.nombre, None)
        bpy.context.scene.collection.objects.link(raiz)
        for k, v in (datos or {}).items():
            raiz[k] = v
        for mat, v in self.v.items():
            me = bpy.data.meshes.new(f'{self.nombre}-{mat}')
            me.from_pydata(v, [], self.c[mat])
            me.materials.append(materiales[mat])
            me.update()
            o = bpy.data.objects.new(me.name, me)
            o.parent = raiz
            bpy.context.scene.collection.objects.link(o)
        return raiz

    def triangulos(self):
        return sum(len(c) - 2 for cs in self.c.values() for c in cs)


def area(p):
    return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p))) / 2


class Lado:
    """Sistema local de una fachada: s a lo largo, d hacia afuera."""

    def __init__(self, a, b):
        self.a, self.L = a, math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.u[1], -self.u[0])

    def p(self, s, d):
        return (self.a[0] + self.u[0] * s + self.n[0] * d, self.a[1] + self.u[1] * s + self.n[1] * d)

    def caja(self, s0, s1, d0, d1):
        return [self.p(s0, d1), self.p(s0, d0), self.p(s1, d0), self.p(s1, d1)][::-1]


class Marco:
    """Ejes propios de un edificio: origen (x, y) y giro en grados desde el oriente. m(u, v) devuelve x, y."""

    def __init__(self, x=0, y=0, giro=0):
        self.x, self.y, self.g = x, y, math.radians(giro)

    def __call__(self, u, v):
        c, s = math.cos(self.g), math.sin(self.g)
        return (self.x + u * c - v * s, self.y + u * s + v * c)

    def inv(self, x, y):
        c, s = math.cos(self.g), math.sin(self.g)
        x, y = x - self.x, y - self.y
        return (x * c + y * s, -x * s + y * c)

    def rect(self, u0, u1, v0, v1):
        return [self(u0, v0), self(u1, v0), self(u1, v1), self(u0, v1)]


def rumbo(planta):
    """Giro en grados del lado más largo: sirve para armar el Marco."""
    i = max(range(len(planta)), key=lambda k: math.dist(planta[k], planta[(k + 1) % len(planta)]))
    a, b = planta[i], planta[(i + 1) % len(planta)]
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def limpia(planta, tol=0.15):
    """Quita puntos repetidos o alineados de una huella de Catastro y la deja en sentido antihorario."""
    p = [tuple(q) for q in planta]
    cambio = True
    while cambio and len(p) > 3:
        cambio = False
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            L = math.dist(a, c) or 1e-9
            if math.dist(a, b) < tol or abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / L < tol:
                p.pop(i); cambio = True
                break
    return p if area(p) > 0 else p[::-1]


class Muro:
    """Fachada plana de a hacia b, con la planta en sentido antihorario: la cara mira hacia afuera.
    s = metros a lo largo (izquierda a derecha de quien la mira), d = metros hacia afuera, z = alto."""

    def __init__(self, M, a, b, seg=12):
        self.M, self.l, self.seg = M, Lado(a, b), seg
        self.L = self.l.L

    def g(self, s, d, z):
        return (*self.l.p(s, d), z)

    def plano(self, mat, pts, d=.03):
        self.M.cara(mat, [self.g(s, d, z) for s, z in pts])

    def rect(self, mat, s0, s1, z0, z1, d=.03):
        self.plano(mat, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], d)

    def bloque(self, mat, s0, s1, z0, z1, d, d0=0.0):
        self.M.prisma(mat, [self.l.p(s0, d0), self.l.p(s1, d0), self.l.p(s1, d), self.l.p(s0, d)], z0, z1, base=True)

    def vano(self, mat, c, z0, zi, r, d=.03, k=1.0):
        """Hueco con arco: centro c, base z0, arranque del arco zi, medio ancho r. k>1 da arco peraltado."""
        self.plano(mat, [(c - r, z0), (c + r, z0)] + [(c + r * math.cos(math.pi * i / self.seg), zi + k * r * math.sin(math.pi * i / self.seg)) for i in range(self.seg + 1)], d)

    def ojiva(self, mat, c, z0, zi, r, d=.03):
        """Hueco apuntado neogótico (arcos de radio 2r)."""
        n = max(3, self.seg // 2)
        der = [(c - r + 2 * r * math.cos(math.pi / 3 * i / n), zi + 2 * r * math.sin(math.pi / 3 * i / n)) for i in range(n + 1)]
        self.plano(mat, [(c - r, z0), (c + r, z0)] + der + [(2 * c - x, z) for x, z in der[-2::-1]], d)

    def anillo(self, mat, c, zi, r, w, d, t0=0.0, t1=math.pi, k=1.0):
        """Moldura en arco (t en radianes; 0 a 2*pi da un óculo)."""
        n = self.seg * (2 if t1 - t0 > 4 else 1)
        q = lambda x, i: (c + x * math.cos(t0 + (t1 - t0) * i / n), zi + k * x * math.sin(t0 + (t1 - t0) * i / n))
        g = self.g
        for i in range(n):
            a, b, e, f = q(r, i), q(r + w, i), q(r + w, i + 1), q(r, i + 1)
            self.plano(mat, [a, b, e, f], d)
            self.M.cara(mat, [g(b[0], 0, b[1]), g(e[0], 0, e[1]), g(e[0], d, e[1]), g(b[0], d, b[1])])
            self.M.cara(mat, [g(a[0], d, a[1]), g(f[0], d, f[1]), g(f[0], 0, f[1]), g(a[0], 0, a[1])])

    def cornisa(self, mat, z, alto=1.0, vuelo=.6, s0=0.0, s1=None, pasos=3, dentil=0.0):
        """Cornisa escalonada. Solo dobla por un extremo para no encimar caras en las esquinas."""
        s1 = self.L if s1 is None else s1
        for i in range(pasos):
            x = vuelo * (i + 1) / pasos
            self.bloque(mat, s0, s1 + x, z + alto * i / pasos, z + alto * (i + 1) / pasos, x)
        if dentil:
            s = s0
            while s + dentil < s1:
                self.bloque(mat, s, s + dentil * .5, z + alto / pasos * .6, z + alto / pasos, vuelo / pasos + dentil * .4)
                s += dentil

    def pilastra(self, mat, c, z0, z1, ancho=1.0, d=.3, base=None, capitel=None):
        if base:
            self.bloque(base, c - ancho * .6, c + ancho * .6, z0, z0 + ancho, d * 1.4)
        self.bloque(mat, c - ancho / 2, c + ancho / 2, z0, z1, d)
        if capitel:
            self.bloque(capitel, c - ancho * .62, c + ancho * .62, z1 - ancho * .5, z1, d * 1.6)

    def ventanas(self, mat, filas, columnas, ancho, alto, z0, paso_z, marco=None, s0=0.0, s1=None, d=.03):
        s1 = self.L if s1 is None else s1
        for f in range(filas):
            for k in range(columnas):
                c = s0 + (s1 - s0) * (k + .5) / columnas
                z = z0 + f * paso_z
                self.rect(mat, c - ancho / 2, c + ancho / 2, z, z + alto, d)
                if marco:
                    self.bloque(marco, c - ancho / 2 - .12, c + ancho / 2 + .12, z - .2, z, .18)
                    self.bloque(marco, c - ancho / 2 - .12, c + ancho / 2 + .12, z + alto, z + alto + .22, .22)

    def fronton(self, mat, marco, c, z, medio, alto, d=.3, w=.4):
        self.plano(mat, [(c - medio, z), (c + medio, z), (c, z + alto)], d * .3)
        for sg in (-1, 1):
            q = [(c + sg * medio, z), (c, z + alto), (c, z + alto + w), (c + sg * medio, z + w)]
            q = q if sg < 0 else q[::-1]
            self.plano(marco, q, d)
            for i in (0, 2):
                m, n = q[i], q[i + 1]
                self.M.cara(marco, [self.g(m[0], 0, m[1]), self.g(n[0], 0, n[1]), self.g(n[0], d, n[1]), self.g(m[0], d, m[1])])


def muros(M, planta, seg=12, minimo=0.0):
    """Una fachada por cada lado de la planta."""
    p = planta if area(planta) > 0 else planta[::-1]
    return [Muro(M, p[i], p[(i + 1) % len(p)], seg) for i in range(len(p)) if math.dist(p[i], p[(i + 1) % len(p)]) > minimo]


def revolucion(M, mat, x, y, perfil, n=24, giro=0.0, t0=0.0, t1=2 * math.pi):
    """Cúpulas, columnas, chapiteles y tambores. perfil = [(radio, z), ...] de abajo hacia arriba."""
    for i in range(n):
        a, b = giro + t0 + (t1 - t0) * i / n, giro + t0 + (t1 - t0) * (i + 1) / n
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            q = [(x + r0 * math.cos(a), y + r0 * math.sin(a), z0), (x + r0 * math.cos(b), y + r0 * math.sin(b), z0),
                 (x + r1 * math.cos(b), y + r1 * math.sin(b), z1), (x + r1 * math.cos(a), y + r1 * math.sin(a), z1)]
            if r1 < .01:
                q = q[:3]
            elif r0 < .01:
                q = [q[0], q[2], q[3]]
            M.cara(mat, q)


def cupula(r, alto, z, n=7, corte=1.0):
    """Perfil de media elipse para revolucion(). corte<1 deja abierto el ojo de la linterna."""
    return [(r * math.cos(math.pi / 2 * corte * i / n), z + alto * math.sin(math.pi / 2 * corte * i / n)) for i in range(n + 1)]


def columna(M, mat, x, y, z0, z1, r, n=10):
    h = z1 - z0
    revolucion(M, mat, x, y, [(r * 1.35, z0), (r * 1.35, z0 + h * .04), (r, z0 + h * .06), (r * .85, z1 - h * .08), (r * 1.3, z1 - h * .03), (r * 1.3, z1), (0, z1)], n)


def dos_aguas(M, mat, marco, u0, u1, v0, v1, z, alto, muro=None, eje='u'):
    """Techo a dos aguas sobre un rectángulo del Marco; la cumbrera corre por el eje dado."""
    if eje == 'u':
        c = (v0 + v1) / 2
        A, B, C, D, E, F = (u0, v0), (u1, v0), (u1, v1), (u0, v1), (u0, c), (u1, c)
    else:
        c = (u0 + u1) / 2
        A, B, C, D, E, F = (u1, v0), (u1, v1), (u0, v1), (u0, v0), (c, v0), (c, v1)
    g = lambda p, h=0: (*marco(*p), z + h)
    M.cara(mat, [g(A), g(B), g(F, alto), g(E, alto)])
    M.cara(mat, [g(C), g(D), g(E, alto), g(F, alto)])
    M.cara(muro or mat, [g(B), g(C), g(F, alto)])
    M.cara(muro or mat, [g(D), g(A), g(E, alto)])


def barra(M, mat, p, q, r=.15, n=4):
    """Tubo o viga entre dos puntos 3D: exoesqueletos, astas, cruces."""
    from mathutils import Vector
    p, q = Vector(p), Vector(q)
    w = (q - p).normalized()
    u = w.cross(Vector((0, 0, 1)) if abs(w.z) < .95 else Vector((1, 0, 0))).normalized()
    v = w.cross(u)
    c = [[tuple(o + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r) for i in range(n)] for o in (p, q)]
    for i in range(n):
        j = (i + 1) % n
        M.cara(mat, [c[0][i], c[0][j], c[1][j], c[1][i]])
    M.cara(mat, c[0][::-1]); M.cara(mat, c[1])
