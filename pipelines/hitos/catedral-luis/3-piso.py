# Paso 3: el piso de la plaza. Los adoquines del modelo de Luis (más de un millón de triángulos) se
# dibujan una sola vez desde arriba en una imagen: python3 3-piso.py modelo-leido salida.jpg
# «modelo-leido» trae pos.f32, idx.u32 y obj.json (todos los objetos ya puestos en su sitio).
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D, SAL = sys.argv[1:3]
X0, X1, Z0, Z1, W, H = -32.0, 88.0, 18.0, 111.0, 2048, 1588
K = 2                                             # se dibuja al doble y se reduce: juntas suaves
o = json.load(open(f'{D}/obj.json')); mats = [m['n'] for m in o['mats']]
P = np.fromfile(f'{D}/pos.f32', np.float32).reshape(-1, 3); I = np.fromfile(f'{D}/idx.u32', np.uint32)
COL = {'IDPC paving | clay 0': (158, 128, 106), 'IDPC paving | clay 1': (149, 120, 101), 'IDPC paving | clay 2': (166, 136, 112)}
for i, c in enumerate([(186, 174, 152), (178, 166, 146), (192, 181, 160), (173, 162, 143), (184, 170, 146)]): COL[f'IDPC paving | sandstone {i}'] = c
im = Image.new('RGB', (W * K, H * K), (118, 110, 100)); d = ImageDraw.Draw(im); az = np.random.default_rng(7)
n = 0
for ob in o['O']:
    if 'cam' in ob or mats[ob['m']] not in COL: continue
    t = P[ob['v0'] + I[ob['i0']:ob['i0'] + ob['ni']].astype(int)].reshape(-1, 3, 3)
    u, v = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; a = np.cross(u, v); arriba = a[:, 1] > .9 * np.linalg.norm(a, axis=1)
    q = t[arriba][:, :, [0, 2]]; q = (q - [X0, Z0]) * [W * K / (X1 - X0), H * K / (Z1 - Z0)]
    base = np.array(COL[mats[ob['m']]])
    r = None
    for k, tri in enumerate(q):
        c = tri.mean(0); r = az.integers(-9, 10) if k % 2 == 0 else r
        d.polygon([tuple(p) for p in tri], fill=tuple(int(x) for x in np.clip(base + r, 0, 255))); n += 1
im = im.resize((W, H), Image.LANCZOS)
# Uso y humedad: manchas suaves, para que no se vea recién puesto (supuesto).
g = np.zeros((H, W), np.float32)
for e, f in ((8, .45), (32, .3), (128, .25)): g += f * np.asarray(Image.fromarray((az.random((H * e // W + 2, e + 2)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
a = np.asarray(im, np.float32) * (0.86 + 0.28 * g[..., None])
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(SAL, quality=72, optimize=True); print(n, 'caras')
