"""python3 visitas.py: escribe site/hitos/visitas.json, lo que usa el menú «100 hitos en 3D»
(site/hitos-lista.js). Zonas en orden de caminata; el renglón se escribe a mano (autor corto y año,
solo con fuente en fichas/verificacion.json). El encuadre sale de vistas.json y el alto, del catálogo."""
import json, os
A = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(A, '..', '..')
Z = [('Centro histórico', '''
archivo-general|Rogelio Salmona, 1994
san-agustin|1637 a 1668
casa-narino|Gastón Lelarge y Julián Lombana, 1908
observatorio|Fray Domingo de Petrés, 1803
santa-clara|Matías de Santiago, 1647
san-ignacio|Juan Bautista Coluccini, 1610 a 1694
santuario-carmen|Giovanni Buscaglione, 1938
teatro-colon|Pietro Cantini, 1895
cc-garcia-marquez|Rogelio Salmona, 2008
luis-angel-arango|Germán Samper y su firma, 1958
egipto|
la-candelaria|Diego Sánchez de Montemayor, 1686 a 1703
bordadita|
casa-moneda|Tomás Sánchez Reciente, 1753 a 1756
marques|
san-carlos|1585
camarin|
echeverry|Gastón Lelarge, 1904
la-concepcion|1583 a 1595
la-pena|'''),
('Jiménez y Séptima', '''
museo-oro|Germán Samper y su firma, 1968
san-francisco|1557 a 1567
palacio-san-francisco|Gastón Lelarge y Arturo Jaramillo, 1933
avianca|Esguerra, Sáenz, Urdaneta, Samper, 1969
bd-bacata|Alonso Balaguer, 2018
faenza|Ernesto González Concha, 1924
la-veracruz|Desde 1631
la-tercera|Isidro Díaz de Acuña y Esteban Lozano, 1761 a 1782
pedro-lopez|Robert M. Farrington, 1919 a 1924
el-tiempo|Bruno Violi, 1961
banco-bogota|Skidmore, Owings & Merrill, 1959
las-aguas|1640 a 1690
quinta-bolivar|
gaitan|Richard Aeck, 1940
cinemateca|Colectivo 720, 2019'''),
('Centro Internacional', '''
biblioteca-nacional|Alberto Wills Ferro, 1938
mambo|Rogelio Salmona, 1985
colpatria|Obregón Valenzuela, 1978
planetario|Pizano, Pradilla, Caro y Restrepo, 1969
santamaria|Abierta en 1931, fachada de Santiago de la Mora
torres-parque|Rogelio Salmona, 1970
museo-nacional|Thomas Reed, desde 1874
san-diego|Recoleta fundada en 1606
cci|Cuéllar Serrano Gómez, 1977
tequendama|Holabird & Root & Burgee, 1953
atrio|Rogers Stirk Harbour y Mazzanti, 2019
centro-memoria|Juan Pablo Ortiz, 2012
ecopetrol|Cuéllar Serrano Gómez, 1957 a 1958
bavaria|1889 a 1891
ugi|Hernando Vargas Rubiano, 1973 a 1974'''),
('Los Mártires', '''
cementerio-central|1836, portada de Julián Lombana
estacion-sabana|Mariano Sanz de Santamaría, 1917
voto-nacional|Julián Lombana y otros, 1938
martires|Thomas Reed, 1880
san-jose|Pietro Cantini, 1925
medicina|Gaston Lelarge y otros, 1916 a 1936
tecnico-central|
san-jorge|Alberto Manrique Martín, 1938'''),
('Cerros', '''
monserrate|González, Nasi y Jaramillo, 1955
guadalupe|Virgen de Gustavo Arcila Uribe'''),
('Norte', '''
lourdes|Julián Lombana y Arturo Jaramillo, desde 1875
cefe-chapinero|Alejandro Rogelis, 2024
usaquen|
santo-domingo|Daniel Bermúdez, 2010
santa-teresita|1933 a 1941
chiquinquira|Orjuela y Acebedo, 1919 a 1959
porciuncula|Juan Bautista Arnaud, 1919 a 1943
gimnasio|Robert M. Farrington
seminario|José María Montoya Valenzuela, 1943 a 1946
chico|
hacienda-sb|Centro comercial desde 1989
est-usaquen|
templo-sud|Cuéllar Serrano Gómez, 1993 a 1999'''),
('Occidente', '''
campin|Federico Leder Müller, 1938
virgilio-barco|Rogelio Salmona, 2001
templete|Gabriel Serrano Camargo, 1968
leon-greiff|Eugenia Mantilla de Cardoso, 1973
agora|Juan Herreros y Daniel Bermúdez, 2017
eldorado|Zyscovich, 2012
tintal|Daniel Bermúdez, 2001
banderas|Alonso Neira Martínez, 1948
movistar|1971 a 1973, renovado en 2018
alfonso-lopez|Leopoldo Rother, 1938
rother|Leopoldo Rother, 1948
cuan|Esguerra, García Merlano y otros, 1952 a 1958
tropicario|DARP, 2017 a 2021
maloka|1998
mac|Eduardo del Valle y Jairo López, 1970
mezquita|2010 a 2011
engativa|1960
fontibon|1621 a 1632
techo|1959'''),
('Sur', '''
bosa|
tunal|Vargas Nóbrega, Guerrero y Wanderley, 2001
veinte-julio|Giovanni Buscaglione, 1942
ciudad-autoconstruida|
cruces|1924 a 1928
san-juan-dios|
velodromo|1951
transmicable|2018''')]
cat = {h['id']: h for h in json.load(open(f'{R}/site/hitos/catalogo.json'))['hitos']}
vis = json.load(open(f'{A}/vistas.json'))
fijas = json.load(open(f'{A}/tomas-fijas.json')) if os.path.exists(f'{A}/tomas-fijas.json') else {}   # la foto de cada hito, resuelta por toma.js
suelo = json.load(open(f'{A}/suelos.json'))   # metros sobre el mar, leídos del relieve del mapa
zonas = []
for nombre, filas in Z:
    hs = []
    for l in filas.strip().split('\n'):
        i, de = l.split('|'); c = cat[i]
        hs.append(dict(id=i, nombre=c['nombre'], **({'de': de} if de else {}), altos=[{k: a[k] for k in ('que', 'valor', 'tipo') if k in a} for a in c.get('altos') or []],
                       lon=c['lon'], lat=c['lat'], suelo=suelo[i], alto=c['alto'], contorno=c['contorno'], vista={k: vis[i][k] for k in ('giro', 'inclinacion', 'zoom') if k in vis[i]}, **({'toma': fijas[i]} if i in fijas else {})))
    zonas.append(dict(nombre=nombre, **({'plaza': True} if nombre == 'Centro histórico' else {}), hitos=hs))
ids = [h['id'] for z in zonas for h in z['hitos']]
assert len(ids) == len(set(ids)) == 100 and set(ids) == {i for i, h in cat.items() if h.get('arquitectura')}, len(ids)
json.dump(dict(zonas=zonas), open(f'{R}/site/hitos/visitas.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print(len(ids), 'hitos,', os.path.getsize(f'{R}/site/hitos/visitas.json'), 'bytes')
