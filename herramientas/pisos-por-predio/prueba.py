#!/usr/bin/env python3
"""Prueba de pisos_por_predio.py con dos torres inventadas. Uso: python3 prueba.py"""
import os
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
fallas = 0


def revisar(que, bien):
    global fallas
    fallas += not bien
    print(("PASA  " if bien else "FALLA ") + que)


def blob(x, y, l=0.0002):
    r = [(x, y), (x + l, y), (x + l, y + l), (x, y + l), (x, y)]
    w = struct.pack("<BII", 1, 6, 1) + struct.pack("<BII", 1, 3, 1) + struct.pack("<I", 5) + b"".join(struct.pack("<dd", *p) for p in r)
    return b"GP" + struct.pack("<BBi4d", 0, 3, 4326, x, x + l, y, y + l) + w


with tempfile.TemporaryDirectory() as d:
    cab = ["BARMANPRE", "PRECCONS", "PRECRESTO", "PREDIRECC", "PRECHIP"]
    f = [",".join(cab)]
    for p in range(1, 27):
        for u in range(1, 5):
            f.append("008101010001,001,%02d%03d,KR 1 2 3 TO 1 AP %d%02d,SECRETO" % (p, u, p, u))
    for p in range(1, 9):
        f.append("008101010001,002,%02d001,KR 1 2 3 TO 2 AP %d01,SECRETO" % (p, p))
    f.append("008101010002,001,00000,CL 9 9 9,SECRETO")
    f.append("999999999999,001,99001,CL 8 8 8 AP 9901,SECRETO")
    with zipfile.ZipFile(d + "/p.zip", "w") as z:
        z.writestr("TPREDIO.csv", "\r\n".join(f))
    db = sqlite3.connect(d + "/c.gpkg")
    db.executescript("CREATE TABLE gpkg_geometry_columns(table_name, column_name);INSERT INTO gpkg_geometry_columns VALUES('CONST','geom');"
                     "CREATE TABLE CONST(LOTECODIGO TEXT, CONNPISOS INTEGER, geom BLOB)")
    db.executemany("INSERT INTO CONST VALUES(?,?,?)", [("008101010001", 6, blob(-74.07, 4.61)), ("008101010001", 1, blob(-74.07, 4.61, 0.0004)),
                                                        ("008101010002", 2, blob(-74.06, 4.61))])
    db.commit()
    db.close()
    with zipfile.ZipFile(d + "/c.zip", "w") as z:
        z.write(d + "/c.gpkg", "CONST.gpkg")
    r = subprocess.run([sys.executable, "-I", AQUI + "/pisos_por_predio.py", "--predios", d + "/p.zip", "--construcciones", d + "/c.zip", "--salida", d + "/s",
                        "--punto=-74.0699,4.6101", "--punto=-74.0599,4.6101", "--punto=-74.0,4.6"], capture_output=True, text=True)
    s = r.stdout
    print(s, r.stderr)
    revisar("termina bien", r.returncode == 0)
    revisar("la torre de 26 pisos, por los dos caminos", s.count("llega al 26") == 2 and "104 predios (coinciden los dos caminos en 104)" in s)
    revisar("la otra torre del mismo lote sale aparte", s.count("llega al 8") == 2)
    revisar("toma la construcción más alta del punto", "Construcción: 6 pisos" in s)
    revisar("casa sin apartamentos: sin dato", s.count("sin dato") == 2)
    revisar("punto sin construcción", "no tiene construcción" in s)
    revisar("no salen direcciones, códigos ni CHIP", "KR 1" not in s and "SECRETO" not in s and "0081010" not in s)
    revisar("no quedan temporales", os.listdir(d + "/s") == ["pisos.txt"])
sys.exit(bool(fallas))
