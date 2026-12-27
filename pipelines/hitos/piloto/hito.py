"""python3 hito.py <hito>: arma, renderiza y revisa. Máximo 3 Blender a la vez; el turno se suelta solo al terminar."""
import fcntl, glob, gzip, json, os, re, struct, subprocess, sys, time
A = os.path.dirname(os.path.abspath(__file__)); h = sys.argv[1]
B = os.environ['INSUMOS']; O = f'{B}/{h}/sal'
os.makedirs(O, exist_ok=True)
turno = None
while not turno:
    for k in (1, 2, 3):
        f = open(f'{B}/turno-{k}.lock', 'w')
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); turno = f; break
        except OSError:
            f.close()
    else:
        time.sleep(1)
r = subprocess.run(['/Applications/Blender.app/Contents/MacOS/Blender', '-b', '-t', '4', '-P', A + '/construir.py', '--', h, O], capture_output=True, text=True, timeout=400)
turno.close()
t = r.stdout + r.stderr
if 'Traceback' in t:
    sys.exit(t[t.index('Traceback'):][:2500])
n_cam = len(re.findall(r'Saved: .*\.png', t))
subprocess.run(['magick', *[f'{O}/{h}-{i}.png' for i in range(n_cam)], '+append', '-resize', '1800x', O + '/vista.jpg'])
n = next(x for x in json.load(open(A + '/../fichas/arquitectura.json'))['hitos'] if x['id'] == h)['nivel']
T = {'A': (180, 6000, 500, 30000), 'B': (90, 3000, 250, 14000), 'C': (45, 1500, 120, 6000)}[n]; mal = []
for k, v in enumerate(('lejos', 'cerca')):
    b = open(f'{O}/{h}-{v}.glb', 'rb').read(); j = json.loads(b[20:20 + struct.unpack('<I', b[12:16])[0]])
    pr = [p for m in j['meshes'] for p in m['primitives']]
    tri = sum(j['accessors'][p['indices']]['count'] // 3 for p in pr); kb = len(gzip.compress(b, 9)) // 1024
    P = [j['accessors'][p['attributes']['POSITION']] for p in pr]
    d = [max(a['max'][i] for a in P) - min(a['min'][i] for a in P) for i in range(3)]
    if kb > T[2 * k]: mal.append(f'{v}: {kb} KB > {T[2 * k]}')
    if tri > T[2 * k + 1]: mal.append(f'{v}: {tri} triángulos > {T[2 * k + 1]}')
    if not any(x.get('extras', {}).get('nombre') for x in j['nodes']): mal.append(v + ': sin datos')
    print(f'{h} nivel {n} {v}: {tri} tri, {kb} KB gzip, ancho {d[0]:.0f} fondo {d[2]:.0f} alto {max(a["max"][1] for a in P):.1f} m')
s = open(f'{A}/{h.replace("-", "_")}.py').read()
mal += ['falta ' + w for w in ('MEDIDO', 'DEDUCIDO', 'SUPUESTO') if w not in s]
print('REVISION', h, 'FALLA: ' + '; '.join(mal) if mal else 'BIEN'); print('VISTA', O + '/vista.jpg')
