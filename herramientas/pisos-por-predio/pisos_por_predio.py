#!/usr/bin/env python3
"""Cuenta, con la tabla pública de predios de Catastro, hasta qué piso llega cada edificio.

    python3 -I pisos_por_predio.py            # las cuatro torres de la calle 32 en Bogotá
    python3 -I pisos_por_predio.py --predios X.zip --construcciones Y.zip --punto=-74.0689,4.6188

Sin dependencias y sin subir nada. Lee dos archivos de la UAECD (Catastro Bogotá), CC BY 4.0, y
escribe en la pantalla y en ~/Bogotwin-pisos/pisos.txt cuántos predios hay por piso. No muestra
direcciones, CHIP, cédulas catastrales ni avalúos.

De dónde sale el piso, por dos caminos que se comparan:
  * el código catastral: los dos primeros de los cinco dígitos finales (PRECRESTO) de un predio en
    propiedad horizontal son su piso. Es la costumbre catastral; aquí se comprueba, no se supone;
  * el número de apartamento u oficina de la dirección: 1203 es piso 12.
"""
import argparse
import collections
import csv
import glob
import io
import os
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zipfile

PUNTOS = [("Carrera 13 con 32, torre norte", -74.069012, 4.619125), ("Carrera 13 con 32, torre sur", -74.068872, 4.618838),
          ("Carrera 6B con 32, bloque occidental", -74.067670, 4.618213), ("Carrera 6B con 32, bloque central", -74.067591, 4.618198),
          ("Para comparar: Panorama, 25 pisos en Catastro", -74.070533, 4.618065)]
UNIDAD = re.compile(r"\b(?:AP|APTO|APARTAMENTO|OF|OFICINA|LC|LOCAL)\s*\.?\s*(\d{3,4})\b")


def salir(t):
    raise SystemExit("\nNo se pudo seguir: " + t)


def sirve(ruta, ext):
    try:
        with zipfile.ZipFile(ruta) as z:
            return any(n.lower().endswith(ext) for n in z.namelist())
    except (zipfile.BadZipFile, OSError):
        return False


def buscar(nombres, patrones, ext, que):
    casa = os.path.expanduser("~")
    r = [x for c in ("Bogotwin-fachadas", "Downloads") for p in patrones for x in glob.glob(os.path.join(casa, c, p))]
    for n in nombres:
        try:
            r += subprocess.run(["mdfind", "-name", n], capture_output=True, text=True, timeout=30).stdout.split("\n")
        except (OSError, subprocess.SubprocessError):
            pass
    for x in dict.fromkeys(r):
        if x.lower().endswith(".zip") and sirve(x, ext):
            print("%s: %s" % (que, x), flush=True)
            return x
    salir("no encontré %s. Dale la ruta con --predios o --construcciones." % que.lower())


def anillos(b, p):
    e = "<" if b[p] else ">"
    t = struct.unpack_from(e + "I", b, p + 1)[0]
    p += 5
    dim = 2 + bool(t & 0x80000000) + bool(t & 0x40000000)
    t &= 0xFFFF
    dim += (0, 1, 1, 2)[t // 1000]
    n = struct.unpack_from(e + "I", b, p)[0]
    p += 4
    out = []
    for _ in range(n):
        if t % 1000 == 6:
            q, p = anillos(b, p)
            out += q
        else:
            m = struct.unpack_from(e + "I", b, p)[0]
            c = struct.unpack_from("%s%dd" % (e, m * dim), b, p + 4)
            p += 4 + 8 * m * dim
            out.append(list(zip(c[0::dim], c[1::dim])))
    return out, p


def dentro(x, y, rs):
    si = False
    for r in rs:
        for (ax, ay), (bx, by) in zip(r, r[1:]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                si = not si
    return si


def leer_huellas(ruta, puntos, carpeta):
    """Construcciones que cubren cada punto: [(lote, pisos)], de la más alta a la más baja."""
    tmp = tempfile.mkdtemp(prefix="temporal-", dir=carpeta)
    try:
        with zipfile.ZipFile(ruta) as z:
            i = next(i for i in z.infolist() if i.filename.lower().endswith(".gpkg"))
            if shutil.disk_usage(carpeta).free < i.file_size * 1.1:
                salir("faltan %.1f GB libres." % (i.file_size / 1e9))
            g = os.path.join(tmp, "c.gpkg")
            with z.open(i) as a, open(g, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 22)
        db = sqlite3.connect(g)
        for tabla, geo in db.execute("SELECT table_name, column_name FROM gpkg_geometry_columns").fetchall():
            n = {c[1].upper(): c[1] for c in db.execute('PRAGMA table_info("%s")' % tabla)}
            if "LOTECODIGO" in n and "CONNPISOS" in n:
                break
        else:
            salir("las construcciones no traen LOTECODIGO y CONNPISOS.")
        out = [[] for _ in puntos]
        for lote, pisos, b in db.execute('SELECT "%s","%s","%s" FROM "%s"' % (n["LOTECODIGO"], n["CONNPISOS"], geo, tabla)):
            if not b or b[:2] != b"GP":
                continue
            s = (0, 32, 48, 48, 64)[(b[3] >> 1) & 7]
            if s:
                x0, x1, y0, y1 = struct.unpack_from(("<" if b[3] & 1 else ">") + "4d", b, 8)
                cerca = [k for k, (_, x, y) in enumerate(puntos) if x0 <= x <= x1 and y0 <= y <= y1]
            else:
                cerca = range(len(puntos))
            for k in cerca:
                if dentro(puntos[k][1], puntos[k][2], anillos(b, 8 + s)[0]):
                    out[k].append((str(lote or "").strip(), int(pisos or 0)))
        db.close()
        return [sorted(v, key=lambda q: -q[1]) for v in out]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def leer_predios(ruta, lotes):
    """lote -> {construcción: [piso por código, piso por dirección]} con cuántos predios hay en cada piso."""
    r = {l: collections.defaultdict(lambda: [collections.Counter(), collections.Counter(), 0, 0]) for l in lotes}
    with zipfile.ZipFile(ruta) as z:
        with z.open(next(n for n in z.namelist() if n.lower().endswith(".csv"))) as c:
            filas = csv.reader(io.TextIOWrapper(c, encoding="latin-1", newline=""))
            cab = [x.strip().strip("\ufeffï»¿").upper() for x in next(filas)]
            try:
                il, ic, ir, idi = (cab.index(x) for x in ("BARMANPRE", "PRECCONS", "PRECRESTO", "PREDIRECC"))
            except ValueError:
                salir("la tabla no trae las columnas que hacen falta. Trae: " + ", ".join(cab))
            for f in filas:
                if len(f) != len(cab) or f[il].strip() not in r:
                    continue
                d = r[f[il].strip()][f[ic].strip()]
                d[2] += 1
                cod, u = f[ir].strip().zfill(5), UNIDAD.search(f[idi].upper())
                a = int(cod[:2]) if cod.isdigit() and len(cod) == 5 and cod != "00000" else None
                b = int(u.group(1)) // 100 if u else None
                if a:
                    d[0][a] += 1
                if b:
                    d[1][b] += 1
                if a and b and a == b:
                    d[3] += 1
    return r


def linea(c):
    if not c:
        return "sin dato"
    return "llega al %d; predios por piso: %s" % (max(c), " ".join("%d:%d" % (p, c[p]) for p in sorted(c)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--predios")
    ap.add_argument("--construcciones")
    ap.add_argument("--punto", action="append", help="longitud,latitud")
    ap.add_argument("--salida", default=os.path.expanduser("~/Bogotwin-pisos"))
    o = ap.parse_args()
    puntos = [("Punto " + p, *map(float, p.split(","))) for p in o.punto] if o.punto else PUNTOS
    os.makedirs(o.salida, exist_ok=True)
    pr = o.predios or buscar(["tpredio.csv"], ["tpredio.csv*.zip"], ".csv", "Tabla de predios")
    co = o.construcciones or buscar(["construcciones.gpkg.zip", "const.gpkg"], ["const.gpkg*.zip"], ".gpkg", "Construcciones")
    print("Leo las construcciones y luego los predios. Son un par de minutos.", flush=True)
    hu = leer_huellas(co, puntos, o.salida)
    pre = leer_predios(pr, {l for h in hu for l, _ in h if l})
    # Los lotes se numeran: el código catastral no hace falta para contar pisos.
    num, t = {}, ["PISOS SEGÚN LOS PREDIOS DE CATASTRO", "Fuente: UAECD, Datos Abiertos Bogotá, CC BY 4.0", ""]
    for (n, _, _), h in zip(puntos, hu):
        if not h:
            t += [n, "  Catastro no tiene construcción en ese punto", ""]
            continue
        l = h[0][0]
        k = num.setdefault(l, len(num) + 1)
        t += [n, "  Construcción: %s pisos. Lote %d" % (h[0][1], k)]
        for c, (a, b, total, igual) in sorted(pre.get(l, {}).items(), key=lambda q: -q[1][2])[:8]:
            t += ["  Edificio %s, %d predios (coinciden los dos caminos en %d)" % (c or "?", total, igual),
                  "    por código:    " + linea(a), "    por dirección: " + linea(b)]
        t.append("")
    s = "\n".join(t)
    with open(os.path.join(o.salida, "pisos.txt"), "w", encoding="utf-8") as f:
        f.write(s)
    print("\n" + s)


if __name__ == "__main__":
    main()
