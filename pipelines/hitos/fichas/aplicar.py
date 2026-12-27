"""python3 aplicar.py : pasa verificacion.json a arquitectura.json. Lo que no tiene fuente queda en null; el texto se arma solo con lo verificado."""
import json, os
A = os.path.dirname(os.path.abspath(__file__)); V = json.load(open(A + '/verificacion.json')); D = json.load(open(A + '/arquitectura.json'))
for h in D['hitos']:
    v = V.get(h['id'])
    if not v: print('sin verificar', h['id']); continue
    ok = v['estado'] != 'sin confirmar'; o = {}
    for k in ('arquitectos', 'inicio', 'fin', 'estilo', 'materiales', 'uso_original', 'uso_actual'): o[k] = v.get(k) if ok else None
    a = o['arquitectos']; a = ', '.join(a) if isinstance(a, list) else a
    f = f"{o['inicio']} a {o['fin']}" if o['inicio'] and o['fin'] and o['inicio'] != o['fin'] else str(o['fin'] or (f"desde {o['inicio']}" if o['inicio'] else ''))
    f = v.get('fechas') or f                              # fechas redactadas a mano cuando el rango solo engaña
    o['texto'] = '. '.join(x.rstrip('.') for x in (a, f) if x) or None
    if o['texto']: o['texto'] = o['texto'][0].upper() + o['texto'][1:]
    o['estado'] = v['estado']; o['conflictos'] = v.get('conflictos'); o['fuentes'] = sorted({x['url'] for x in v.get('fuentes', []) if x.get('url')}) if ok else []
    h['obra'] = o
    if v.get('declaratoria'): h['patrimonio']['declaratoria'] = v['declaratoria']
json.dump(D, open(A + '/arquitectura.json', 'w'), ensure_ascii=False, indent=1)
for h in D['hitos']: print(h['id'], '|', h['obra']['texto'], '|', h['obra']['estado'])
