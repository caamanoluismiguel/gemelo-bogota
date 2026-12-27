"""Página local con la foto al lado del modelo de cada hito. Uso: python3 pagina.py <insumos> <salida>"""
import ast, html, json, re, subprocess, sys, unicodedata
from pathlib import Path
A = Path(__file__).resolve().parent
ins, sal = Path(sys.argv[1]), Path(sys.argv[2]); sal.mkdir(parents=True, exist_ok=True)
ids = [h['id'] for h in json.loads((A / '../fichas/arquitectura.json').read_text())['hitos']]
cat = {h['id']: h for h in json.loads((A / '../../../site/hitos/catalogo.json').read_text())['hitos']}
e = lambda s: html.escape(str(s), quote=True)
lim = lambda s: unicodedata.normalize('NFC', re.sub(r'^File:', '', s)).replace('_', ' ').lower()
def lista(m):
    for n in ast.parse((A / f"{m.replace('-', '_')}.py").read_text()).body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'FOTOS': return ast.literal_eval(n.value)
    return []
def chica(o, d, w): subprocess.run(['magick', str(o), '-auto-orient', '-resize', f'{w}x>', '-quality', '82', str(sal / d)], check=True)
PIL = {'san-ignacio': ('foto-i7.jpg', 'Cuauhtemoc sanchez fernandez', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Iglesia_de_S._Ignacio_B.JPG'),
       'torres-parque': ('foto-par2.jpg', 'Felipe Restrepo Acosta', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Bogot%C3%A1_Torres_del_Parque_desde_av_7.jpg')}
filas, sin = [], []
for i in ids:
    h, foto = cat[i], None
    if i in PIL: foto = (A / '../../../docs/piloto-hitos' / PIL[i][0], *PIL[i][1:])
    elif i == 'colpatria':
        m = re.search(r'src="(foto-col1\.jpg)".*?Foto: (.*?), <a href="(.*?)">Commons</a>, (.*?)<', (A / '../../../docs/piloto-hitos/index.html').read_text())
        if m: foto = (A / '../../../docs/piloto-hitos' / m[1], m[2], m[4], m[3])
    else:
        d = ins / i / 'fotos.json'; fs = {lim(f['titulo']): f for f in json.loads(d.read_text())} if d.exists() else {}
        for t in lista(i):
            f = fs.get(lim(t))
            if f and (ins / i / 'fotos' / f['n']).exists(): foto = (ins / i / 'fotos' / f['n'], f['autor'], f['licencia'], f['pagina']); break
    vista = ins / i / 'sal/vista.jpg'
    if i == 'virgilio-barco': vista = ins.parent / 'ver/v-vb-1200.png'
    chica(vista, f'{i}-modelo.jpg', 1500)
    if foto: chica(foto[0], f'{i}-foto.jpg', 900); izq = f'<figure><img loading="lazy" alt="Foto de {e(h["nombre"])}" src="{i}-foto.jpg"><figcaption>Foto: {e(foto[1])}, <a href="{e(foto[3])}">Commons</a>, {e(foto[2])}</figcaption></figure>'
    else: sin.append(i); izq = '<p class="no">Sin foto de uso libre. Se comparó con prensa, entidades y arquitectos.</p>'
    filas.append(f'<section id="{i}"><h2>{len(filas) + 1}. {e(h["nombre"])}</h2><p>{e(h.get("altoTexto") or "")}</p><div class="g">{izq}<figure><img loading="lazy" alt="Modelo de {e(h["nombre"])}" src="{i}-modelo.jpg"><figcaption>{"Fotogrametría que ya estaba en Bogotwin, vista en el visor" if i == "virgilio-barco" else "Modelo en Blender"}</figcaption></figure></div></section>')
(sal / 'index.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Los 50 hitos: foto y modelo</title><style>body{font:16px/1.5 system-ui;margin:0;background:#fff;color:#1d1d1b}main{max-width:1300px;margin:auto;padding:28px 18px}h1{font-size:30px;margin:0}h2{margin:44px 0 4px;font-size:21px}.g{display:grid;grid-template-columns:1fr 2fr;gap:10px;align-items:start}img{width:100%;max-height:560px;object-fit:contain;object-position:left top;display:block}figure,p{margin:0 0 6px}figcaption{font-size:14px;color:#444;padding-top:4px}a{color:#8a3d22}.no{background:#f1f1ee;padding:18px}@media(max-width:700px){.g{grid-template-columns:1fr}}</style><main><h1>Los 50 hitos: foto y modelo</h1><p>Borrador local, sin publicar.</p>' + ''.join(filas) + '</main></html>')
print(len(filas), 'hitos; sin foto:', *sin)
