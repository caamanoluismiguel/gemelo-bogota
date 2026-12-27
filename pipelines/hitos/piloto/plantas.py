"""python3 plantas.py <insumos> : guarda en plantas/<hito>.json las construcciones de Catastro que cada modelo reemplaza (HUELLAS)."""
import ast, glob, json, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); os.makedirs(AQUI + '/plantas', exist_ok=True)
for f in sorted(glob.glob(AQUI + '/*.py')):
    s = open(f).read(); m = re.search(r'^HUELLAS = (\[[^\]]*\])', s, re.M); h = os.path.basename(f)[:-3].replace('_', '-'); p = f'{sys.argv[1]}/{h}/planta.json'
    if not m or not os.path.exists(p) or re.search(r'^ANILLOS', s, re.M): continue
    P = json.load(open(p)); ids = ast.literal_eval(m[1]); L = [x for x in P['piezas'] if x['id'] in ids]
    if len(L) != len(ids): print('FALTAN HUELLAS', h, set(ids) - {x['id'] for x in L})
    json.dump({'fuente': P['fuente'], 'origen_lonlat': P['origen_lonlat'], 'piezas': L}, open(f'{AQUI}/plantas/{h}.json', 'w'), ensure_ascii=False)
