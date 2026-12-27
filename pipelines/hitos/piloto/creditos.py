"""python3 creditos.py: rehace en fuentes.html la fila de los hitos modelados, con los nombres de catalogo.json."""
import html, json, os, re
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../site/')
N = sorted((h['nombre'] for h in json.load(open(S + 'hitos/catalogo.json'))['hitos'] if h['tipo'] == 'modelado'), key=str.casefold)
SUP = '<span class="marca" data-marca="supuesto">supuesto</span>'
FILA = ('      <tr><td>Hitos 3D de la ciudad: ' + '; '.join(html.escape(n, False) for n in N) + '</td><td>Los modelamos en Blender para Bogotwin a partir de la huella de Catastro Bogotá (UAECD). La planta de la Ciudad Autoconstruida y la del Monumento a las Banderas, que no están en Catastro, salen de <a href="https://www.openstreetmap.org/copyright">© colaboradores de OpenStreetMap</a> (<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>). '
        f'La forma es un {SUP} ilustrativo, no una medida: ventanas, arcos y cubiertas salen de contar y comparar en fotos públicas, de Wikimedia Commons, prensa, entidades y arquitectos, que sirvieron solo para mirar; ninguna va pegada al modelo. '
        'Cada ficha dice si el alto es de fuente o aproximado. Quién lo diseñó, cuándo y con qué materiales, cuando hay fuente que lo diga, está en <a href="hitos/catalogo.json">hitos/catalogo.json</a>, y cada modelo trae su archivo de procedencia, donde dice qué partes son supuestas. '
        'Mientras el hito se dibuja, se esconden sus cajas de Catastro y de OSM. Los árboles del censo que caen bajo su techo no se dibujan</td><td><a href="https://creativecommons.org/licenses/by/4.0/deed.es">CC BY 4.0</a></td><td>27 dic 2026</td></tr>\n')
t = open(S + 'fuentes.html').read(); t, n = re.subn(r'      <tr><td>Hitos 3D de la (?:vista de calle|ciudad): .*\n', lambda m: FILA, t); assert n == 1, n
open(S + 'fuentes.html', 'w').write(t); print(len(N), 'hitos acreditados')
