"""blender -b -P construir.py -- <hito> <carpeta de salida>: modelo .blend, GLB de lejos y cerca, y render."""
import importlib, json, math, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bpy
from mathutils import Vector
import piezas

hito, salida = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(salida, exist_ok=True)
H = importlib.import_module(hito.replace('-', '_'))
ficha = next(h for h in json.load(open(f'{AQUI}/../fichas/arquitectura.json'))['hitos'] if h['id'] == hito)
datos = {'nombre': ficha['nombre'], 'obra': ficha['obra']['texto'], 'estado_datos': ficha['obra']['estado'],
         'lista_nacional': str(ficha['patrimonio']['lista_nacional']), 'familia': ficha['familia'], **getattr(H, 'DATOS', {})}
for version in ('lejos', 'cerca'):
    piezas.limpiar()
    mats = {k: piezas.material(k, *v) for k, v in H.COLORES.items()}
    M = H.hacer(version == 'cerca')
    M.crear(mats, datos)
    f = f'{salida}/{hito}-{version}.glb'
    bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_extras=True)
    print('RESULTADO', version, M.triangulos(), 'triangulos', os.path.getsize(f) // 1024, 'KB sin comprimir')
bpy.ops.wm.save_as_mainfile(filepath=f'{salida}/{hito}.blend')
s = bpy.context.scene
pts = [Vector(v) for vs in M.v.values() for v in vs if v[2] >= 0]
alto = max(p.z for p in pts)
bpy.ops.mesh.primitive_plane_add(size=2000)
bpy.context.object.data.materials.append(piezas.material('suelo', (150, 148, 142)))
sol = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN'))
sol.data.energy, sol.rotation_euler = 3.2, (math.radians(48), 0, math.radians(H.__dict__.get('SOL', 35)))
s.collection.objects.link(sol)
w = bpy.data.worlds.new('cielo'); s.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .5, .75, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
s.render.engine = 'CYCLES'; s.cycles.samples = 16; s.cycles.use_denoising = True
s.view_settings.view_transform = 'AgX'
s.render.resolution_x, s.render.resolution_y = 700, 900
xs, ys = [p.x for p in pts], [p.y for p in pts]
cx, cy, R = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(max(xs) - min(xs), max(ys) - min(ys), alto)
defecto = [((cx - R * 1.3, cy - R * 1.6, R * .8), (cx, cy, alto * .45), 35), ((cx + R * 1.3, cy + R * 1.6, R * .8), (cx, cy, alto * .45), 35)]
for i, (pos, mira, lente) in enumerate(getattr(H, 'CAMARAS', defecto)):
    cam.location = pos; cam.data.lens = lente
    cam.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{salida}/{hito}-{i}.png'
    bpy.ops.render.render(write_still=True)
