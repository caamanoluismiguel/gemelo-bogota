#!/usr/bin/env python3
"""Prueba de resumir_predios.py con una ciudad inventada. Uso: python3 prueba.py [cuántas construcciones]
Sin red y sin datos reales: se sabe la respuesta y se revisa que salga."""
import array
import os
import random
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import resumir_predios as R  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
CABEZA = ("PRECBARRIO,PRENBARRIO,PRECMANZ,PRECPREDIO,PRECCONS,PRECRESTO,PRECHIP,PRECEDCATA,PRENUPRE,PRETPROP,PREFINCORP,"
          "PRECLASE,PREDIRECC,PREMDIRECC,PRETDIRECC,PREDSI,PREATERRE,PREACONST,PRECZHF,PRECDESTIN,PREVETUSTZ,PREVFORMA,"
          "PREVACTUAL,PRECUSO,PREAUSO,PREUSOPH,PREUSONPH,PREUVIVIEN,PREUCALIF,PREFCALIF,PREEARMAZ,PREEMUROS,PREECUBIER,"
          "PREECONS,PREAFACHAD,PREACUBIER,PREAPISOS,PREACONS,PREBTAMANO,PREBENCHAP,PREBMOBILI,PREBCONS,PRECTAMANO,"
          "PRECENCHAP,PRECMOBILI,PRECCONSE,PRECINDUS,PREACERCHA,PRECLCONS,BARMANPRE,PREPUNTAJE").split(",")
fallas = 0


def revisar(que, bien, detalle=""):
    global fallas
    fallas += not bien
    print(("PASA  " if bien else "FALLA ") + que + (" " + str(detalle) if not bien else ""))


def fila(lote, uso, area, anio, muros, fachada):
    f = dict.fromkeys(CABEZA, "")
    f.update(BARMANPRE=lote, PRECUSO="%03d" % uso, PREAUSO="%.8f" % area, PREACONST="%.8f" % area, PREVETUSTZ=str(anio),
             PREEMUROS=str(muros), PREAFACHAD=str(fachada), PREDIRECC='"CL 1 2 3, SECRETA"', PRECHIP="AAA0000SECRETO")
    return ",".join(f[c] for c in CABEZA)


def anillo(pts, z):
    return struct.pack("<I", len(pts)) + b"".join(struct.pack("<ddd" if z else "<dd", *(p + ((9.0,) if z else ()))) for p in pts)


def blob(piezas, z=False, multi=False):
    """GPKG con sobre de rectángulo."""
    todos = [p for a in piezas for r in a for p in r]
    xs, ys = [p[0] for p in todos], [p[1] for p in todos]
    t = 1003 if z else 3
    pol = [struct.pack("<BII", 1, t, len(a)) + b"".join(anillo(r, z) for r in a) for a in piezas]
    cuerpo = struct.pack("<BII", 1, t + 3, len(pol)) + b"".join(pol) if multi else pol[0]
    return b"GP" + struct.pack("<BBi4d", 0, 1 | (1 << 1), 4326, min(xs), max(xs), min(ys), max(ys)) + cuerpo


def dentro(p, anillos):
    r = False
    for a in anillos:
        for (x0, y0), (x1, y1) in zip(a, a[1:]):
            if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
                r = not r
    return r


def leer(ruta):
    with zipfile.ZipFile(ruta) as z:
        s = {}
        for n, t in R.CAMPOS:
            b, w = z.read(n + ".bin"), struct.calcsize(t)
            k = len(b) // w
            v = [sum(b[j * k + i] << (8 * j) for j in range(w)) for i in range(k)] if k < 50000 else [0] * k
            if n in ("x", "y"):
                ac, q = 0, []
                for d in v:
                    ac += (d >> 1) ^ -(d & 1)
                    q.append(ac)
                v = q
            s[n] = v
        return s, z.read("resumen.txt").decode(), z.read("LICENCIA.txt").decode(), z.read("formato.txt").decode(), z.namelist()


with tempfile.TemporaryDirectory() as d:
    azar = random.Random(4)
    predios, filas, verdad = [",".join(CABEZA)], [], {}
    m = 1 / 111000
    for i in range(N):
        lote = "%012d" % (1000000000 + i // 3)       # tres construcciones por lote
        x, y = -74.2 + (i % 1500) * 40 * m, 4.5 + (i // 1500) * 40 * m
        a, b = 20 * m, 10 * m
        if i % 4 == 0:      # en L: el centro del rectángulo cae afuera
            piezas = [[[(x, y), (x + a, y), (x + a, y + 2 * m), (x + 2 * m, y + 2 * m), (x + 2 * m, y + a), (x, y + a), (x, y)]]]
        elif i % 4 == 1:    # con patio
            piezas = [[[(x, y), (x + a, y), (x + a, y + a), (x, y + a), (x, y)],
                       [(x + 5 * m, y + 5 * m), (x + 5 * m, y + 15 * m), (x + 15 * m, y + 15 * m), (x + 15 * m, y + 5 * m), (x + 5 * m, y + 5 * m)]]]
        elif i % 4 == 2:    # dos piezas, manda la grande
            piezas = [[[(x, y), (x + m, y), (x + m, y + m), (x, y + m), (x, y)]],
                      [[(x + 5 * m, y), (x + a, y), (x + a, y + b), (x + 5 * m, y + b), (x + 5 * m, y)]]]
        else:
            piezas = [[[(x, y), (x + a, y), (x + a, y + b), (x, y + b), (x, y)]]]
        filas.append((lote if i % 50 else "999999999999", i % 30 + 1, blob(piezas, z=i % 2 == 0, multi=i % 4 == 2)))
        if i % 50:
            verdad[i % 1500, i // 1500] = (piezas, i // 3, i % 30 + 1)
    for l in range(N // 3 + 1):
        lote = "%012d" % (1000000000 + l)
        predios += [fila(lote, 38, 60, 1994, 125, 213), fila(lote, 38, 60, 1994, 125, 213),
                    fila(lote, 3 if l % 2 else 45, 100, 2015, 121, 212), fila(lote, 49, 10, 0, 125, 213)]
    predios += [fila("", 1, 50, 1980, 125, 213), fila("%012d" % 5, 1, 0, 1980, 125, 213)]
    with zipfile.ZipFile(d + "/p.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("TPREDIO.csv", "\r\n".join(predios) + "\r\n")
    db = sqlite3.connect(d + "/c.gpkg")
    db.executescript("CREATE TABLE gpkg_geometry_columns(table_name, column_name, geometry_type_name, srs_id, z, m);"
                     "INSERT INTO gpkg_geometry_columns VALUES('CONST','Shape','MULTIPOLYGON',4326,0,0);"
                     "CREATE TABLE CONST(OBJECTID INTEGER PRIMARY KEY, LoteCodigo TEXT, ConnPisos INTEGER, Shape BLOB)")
    db.executemany("INSERT INTO CONST(LoteCodigo,ConnPisos,Shape) VALUES(?,?,?)", filas)
    db.commit()
    db.close()
    with zipfile.ZipFile(d + "/c.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        z.write(d + "/c.gpkg", "CONST.gpkg")
    t = time.time()
    r = subprocess.run([sys.executable, "-I", AQUI + "/resumir_predios.py", "--predios", d + "/p.zip", "--construcciones", d + "/c.zip",
                        "--salida", d + "/salida"], capture_output=True, text=True)
    print(r.stdout[-700:], r.stderr[-900:], "segundos: %.0f" % (time.time() - t))
    revisar("termina bien", r.returncode == 0)
    s, resumen, licencia, formato, nombres = leer(d + "/salida/bogotwin-fachadas.zip")
    revisar("no queda nada temporal", os.listdir(d + "/salida") == ["bogotwin-fachadas.zip"], os.listdir(d + "/salida"))
    revisar("cuenta de construcciones", len(s["x"]) == N - (N + 49) // 50, len(s["x"]))
    if N < 50000:
        import math
        malos = pisos_mal = 0
        for x, y, p in zip(s["x"], s["y"], s["pisos"]):
            lon = (x + 0.5) / R.LADO * 360 - 180
            lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 0.5) / R.LADO))))
            v = verdad.get((int((lon + 74.2) / m / 40), int((lat - 4.5) / m / 40)))
            if not v or not any(dentro((lon, lat), a) for a in v[0]):
                malos += 1
            elif v[2] != p:
                pisos_mal += 1
        revisar("cada punto cae dentro de su huella", malos == 0, malos)
        revisar("los pisos son los de esa construcción", pisos_mal == 0, pisos_mal)
        revisar("gana el uso con más área (dos apartamentos suman)", set(s["uso"]) == {38}, set(s["uso"]))
        revisar("segundo uso y su parte del área", set(s["uso2"]) == {3, 45} and set(s["uso2_pct"]) == {43}, (set(s["uso2"]), set(s["uso2_pct"])))
        revisar("año, muros y fachada", (set(s["anio"]), set(s["muros"]), set(s["fachada"])) == ({1994}, {125}, {213}))
    todo = b"".join(zipfile.ZipFile(d + "/salida/bogotwin-fachadas.zip").read(n) for n in nombres)
    revisar("no salen direcciones, CHIP ni código de lote", b"SECRET" not in todo and b"000100000" not in todo)
    revisar("lleva la licencia", "CC BY 4.0" in licencia and "Modificado" in licencia)
    with open(d + "/roto.zip", "wb") as f:
        f.write(open(d + "/p.zip", "rb").read()[:-200])
    r = subprocess.run([sys.executable, "-I", AQUI + "/resumir_predios.py", "--predios", d + "/roto.zip", "--salida", d + "/s2"], capture_output=True, text=True)
    revisar("avisa si la descarga quedó incompleta", r.returncode != 0 and "incompleto" in r.stderr, r.stderr)
print("Todo pasa" if not fallas else "%d fallas" % fallas)
sys.exit(1 if fallas else 0)
