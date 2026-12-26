#!/usr/bin/env python3
"""Saca de la tabla de predios de Catastro solo lo que Bogotwin necesita para dibujar fachadas:
uso, año, material de muros y calidad de fachada de cada construcción. Nada más sale de aquí.

    python3 -I resumir_predios.py                  # busca la tabla en Descargas
    python3 -I resumir_predios.py --predios X.zip --construcciones Y.zip --salida CARPETA

Sin dependencias. Lee dos archivos públicos de la UAECD (Catastro Bogotá), los dos CC BY 4.0:
  * Predios (CSV): un renglón por predio. De sus 51 columnas se leen 7. No se guardan dirección,
    CHIP, cédula catastral, código de lote ni avalúos o puntajes.
  * Construcciones (GPKG): la huella de cada construcción. Solo se guarda un punto de adentro y
    sus pisos. Si no está en el computador, la baja del portal (393 MB).

No sube nada. Escribe en ~/Bogotwin-fachadas y no toca los archivos originales.

Qué es dato y qué no: Catastro da uso y año por predio, no por construcción. Aquí se juntan por
lote y gana lo que cubre más área construida. En un lote con varias construcciones, todas quedan
con lo mismo: es una inferencia, y así debe marcarse en el sitio.
"""
import argparse
import array
import collections
import csv
import glob
import io
import math
import os
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

VERSION = "1"
PORTAL = "https://datosabiertos.bogota.gov.co/dataset/"
URL_PREDIOS = PORTAL + "e812efbe-acc3-4e70-9bfc-30fd2134afdd/resource/6496aaf1-5f56-4773-8728-93b2cf3c3b83/download/tpredio.csv.11.26.zip"
URL_CONST = PORTAL + "397ccbd8-e2c5-4700-b90e-b68d101ab0c5/resource/2e619105-f07a-45c9-944b-ecc8ee206ef1/download/const.gpkg.10.26.zip"
COLUMNAS = ["BARMANPRE", "PRECUSO", "PREAUSO", "PREACONST", "PREVETUSTZ", "PREEMUROS", "PREAFACHAD"]
LADO = 1024 << 16          # el mundo en Mercator, en 1024 partes por tesela z16 (0,6 m en Bogotá)
CAMPOS = [("x", "I"), ("y", "I"), ("pisos", "B"), ("uso", "H"), ("uso2", "H"), ("uso2_pct", "B"),
          ("anio", "H"), ("muros", "H"), ("fachada", "H")]


def decir(*a):
    print(*a, flush=True)


def salir(texto):
    raise SystemExit("\nNo se pudo seguir: " + texto)


def entero(s):
    try:
        v = int(float(s))
        return v if 0 <= v < 65536 else 0
    except (ValueError, OverflowError):
        return 0


def real(s):
    try:
        v = float(s)
        return v if 0 < v < 1e8 else 0.0
    except ValueError:
        return 0.0


# ------------------------------------------------------------------ encontrar los archivos

def sirve(ruta, extension):
    try:
        with zipfile.ZipFile(ruta) as z:
            return any(n.lower().endswith(extension) for n in z.namelist())
    except (zipfile.BadZipFile, OSError):
        return False


def buscar(nombres, patrones, extension):
    casa = os.path.expanduser("~")
    vistos = [r for p in patrones for r in glob.glob(os.path.join(casa, "Downloads", p))]
    for n in nombres:
        try:
            vistos += subprocess.run(["mdfind", "-name", n], capture_output=True, text=True, timeout=30).stdout.split("\n")
        except (OSError, subprocess.SubprocessError):
            pass
    vistos = [r for r in dict.fromkeys(vistos) if r.lower().endswith(".zip") and os.path.isfile(r)]
    vistos.sort(key=os.path.getmtime, reverse=True)
    return next((r for r in vistos if sirve(r, extension)), None)


def conseguir(dado, que, url, nombres, patrones, extension, carpeta):
    if dado:
        if not sirve(dado, extension):
            salir("%s no es un zip con un archivo %s, o está incompleto." % (dado, extension))
        return dado
    destino = os.path.join(carpeta, url.rsplit("/", 1)[1])
    ruta = destino if sirve(destino, extension) else buscar(nombres, patrones, extension)
    if ruta:
        decir("%s: encontré %s" % (que, ruta))
        return ruta
    decir("%s: no está completa en este computador, la bajo del portal de Catastro." % que)
    r = subprocess.run(["curl", "-fL", "--retry", "3", "-#", "-o", destino + ".parte", url])
    if r.returncode or not sirve(destino + ".parte", extension):
        salir("no se pudo bajar %s. Prueba otra vez en un rato." % url)
    os.replace(destino + ".parte", destino)
    return destino


# ------------------------------------------------------------------ predios -> lotes

def leer_predios(ruta):
    """Devuelve lote -> (uso, uso2, % de uso2, año, muros, fachada) y las cuentas para el resumen."""
    lotes, pesos = {}, [collections.defaultdict(float) for _ in range(4)]
    total = sin_lote = 0
    with zipfile.ZipFile(ruta) as z:
        nombre = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(nombre) as crudo:
            filas = csv.reader(io.TextIOWrapper(crudo, encoding="latin-1", newline=""))
            cabeza = [c.strip().strip("\ufeffï»¿").upper() for c in next(filas)]
            falta = [c for c in COLUMNAS if c not in cabeza]
            if falta:
                salir("la tabla no trae las columnas %s." % ", ".join(falta))
            il, iu, iau, iac, iv, im, ifa = (cabeza.index(c) for c in COLUMNAS)
            for f in filas:
                if len(f) != len(cabeza):
                    continue
                total += 1
                if total % 500000 == 0:
                    decir("  %s predios leídos" % format(total, ",").replace(",", "."))
                lote = f[il].strip()
                if len(lote) != 12 or not lote.isdigit():
                    sin_lote += 1
                    continue
                area = real(f[iau]) or real(f[iac])
                if not area:
                    continue          # lote sin construir
                k = lotes.setdefault(lote, len(lotes)) << 16
                for d, v in zip(pesos, (f[iu], f[iv], f[im], f[ifa])):
                    v = entero(v)
                    if v:
                        d[k | v] += area
    n = len(lotes)
    gana = [array.array("H", bytes(2 * n)) for _ in range(4)]
    mejor = [array.array("f", bytes(4 * n)) for _ in range(4)]
    uso2, peso2, suma = array.array("H", bytes(2 * n)), array.array("f", bytes(4 * n)), array.array("f", bytes(4 * n))
    for j, d in enumerate(pesos):
        for clave, a in d.items():
            i, v = clave >> 16, clave & 65535
            if j == 0:
                suma[i] += a
            if a > mejor[j][i]:
                if j == 0:
                    uso2[i], peso2[i] = gana[0][i], mejor[0][i]
                gana[j][i], mejor[j][i] = v, a
            elif j == 0 and a > peso2[i]:
                uso2[i], peso2[i] = v, a
    pct = array.array("B", (min(100, round(100 * p / s)) if s else 0 for p, s in zip(peso2, suma)))
    areas = collections.Counter()
    for clave, a in pesos[0].items():
        areas[clave & 65535] += a
    return lotes, gana, uso2, pct, dict(predios=total, sin_lote=sin_lote, areas=areas)


# ------------------------------------------------------------------ construcciones -> puntos

def poligonos(b, p):
    """Anillos de un WKB (POLYGON o MULTIPOLYGON, con o sin Z y M). Devuelve [(anillos)], posición."""
    e = "<" if b[p] else ">"
    t = struct.unpack_from(e + "I", b, p + 1)[0]
    p += 5
    dim = 2 + bool(t & 0x80000000) + bool(t & 0x40000000)
    if t & 0x20000000:
        p += 4
    t &= 0xFFFF
    dim += (0, 1, 1, 2)[t // 1000] if t >= 1000 else 0
    t %= 1000
    n = struct.unpack_from(e + "I", b, p)[0]
    p += 4
    salida = []
    if t == 6:
        for _ in range(n):
            q, p = poligonos(b, p)
            salida += q
    elif t == 3:
        anillos = []
        for _ in range(n):
            m = struct.unpack_from(e + "I", b, p)[0]
            c = struct.unpack_from("%s%dd" % (e, m * dim), b, p + 4)
            p += 4 + 8 * m * dim
            anillos.append((c[0::dim], c[1::dim]))
        if anillos and len(anillos[0][0]) > 3:
            salida.append(anillos)
    return salida, p


def punto_adentro(blob):
    """Un punto que cae dentro de la huella (en la pieza más grande), no el centro del rectángulo:
    en una casa en L el centro puede caer en el vecino."""
    if blob[:2] != b"GP":
        return None
    piezas, _ = poligonos(blob, 8 + (0, 32, 48, 48, 64)[(blob[3] >> 1) & 7])
    if not piezas:
        return None
    xs, ys = max(piezas, key=lambda a: (max(a[0][0]) - min(a[0][0])) * (max(a[0][1]) - min(a[0][1])))[0]
    pieza = next(a for a in piezas if a[0][0] is xs)
    bajo, alto = min(ys), max(ys)
    mejor = (0.0, None)
    for f in (0.5, 0.31, 0.69):
        y = bajo + (alto - bajo) * f
        cortes = []
        for ax, ay in pieza:
            x0, y0 = ax[-1], ay[-1]
            for x1, y1 in zip(ax, ay):
                if (y0 > y) != (y1 > y):
                    cortes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
                x0, y0 = x1, y1
        cortes.sort()
        for a, b in zip(cortes[0::2], cortes[1::2]):
            if b - a > mejor[0]:
                mejor = (b - a, ((a + b) / 2, y))
        if mejor[1] and f == 0.5 and len(cortes) == 2:
            break
    return mejor[1]


def leer_construcciones(ruta, carpeta, lotes, gana, uso2, pct):
    tmp = tempfile.mkdtemp(prefix="temporal-", dir=carpeta)
    try:
        with zipfile.ZipFile(ruta) as z:
            info = next(i for i in z.infolist() if i.filename.lower().endswith(".gpkg"))
            if shutil.disk_usage(carpeta).free < info.file_size * 1.2:
                salir("faltan %.1f GB libres en el disco para abrir las construcciones." % (info.file_size / 1e9))
            gpkg = os.path.join(tmp, "construcciones.gpkg")
            with z.open(info) as a, open(gpkg, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 22)
        db = sqlite3.connect("file:%s?mode=ro&immutable=1" % gpkg.replace("%", "%25").replace("?", "%3f").replace("#", "%23"), uri=True)
        for tabla, geo, srs in db.execute("SELECT table_name, column_name, srs_id FROM gpkg_geometry_columns").fetchall():
            nombres = {c[1].upper(): c[1] for c in db.execute('PRAGMA table_info("%s")' % tabla)}
            if "LOTECODIGO" in nombres and "CONNPISOS" in nombres:
                break
        else:
            salir("el archivo de construcciones no trae LOTECODIGO y CONNPISOS.")
        if srs != 4326:
            salir("las construcciones vienen en otra proyección (%s), no en 4326." % srs)
        filas, n, malas, sin_lote = [], 0, 0, 0
        pi = math.pi
        for lote, pisos, blob in db.execute('SELECT "%s", "%s", "%s" FROM "%s"' % (nombres["LOTECODIGO"], nombres["CONNPISOS"], geo, tabla)):
            n += 1
            if n % 500000 == 0:
                decir("  %s construcciones leídas" % format(n, ",").replace(",", "."))
            i = lotes.get(str(lote or "").strip())
            if i is None:
                sin_lote += 1
                continue
            p = punto_adentro(blob) if blob else None
            if p is None:
                malas += 1
                continue
            x = int((p[0] + 180) / 360 * LADO)
            y = int((1 - math.asinh(math.tan(p[1] * pi / 180)) / pi) / 2 * LADO)
            filas.append((y >> 10, x >> 10, y, x, i, min(255, entero(pisos or 0))))
        db.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    filas.sort()
    uso, anio, muros, fachada = gana
    col = {
        "x": array.array("I", (f[3] for f in filas)), "y": array.array("I", (f[2] for f in filas)),
        "pisos": array.array("B", (f[5] for f in filas)),
        "uso": array.array("H", (uso[f[4]] for f in filas)), "uso2": array.array("H", (uso2[f[4]] for f in filas)),
        "uso2_pct": array.array("B", (pct[f[4]] for f in filas)),
        "anio": array.array("H", (anio[f[4]] for f in filas)), "muros": array.array("H", (muros[f[4]] for f in filas)),
        "fachada": array.array("H", (fachada[f[4]] for f in filas)),
    }
    return col, dict(construcciones=n, sin_predio=sin_lote, sin_forma=malas)


# ------------------------------------------------------------------ escribir

def bytes_columna(a):
    """Little-endian y por planos (todos los bytes bajos y luego los altos): comprime mejor."""
    if sys.byteorder == "big":
        a = a[:]
        a.byteswap()
    b, t = a.tobytes(), a.itemsize
    return b"".join(b[k::t] for k in range(t))


def deltas(a):
    s, antes = array.array("I"), 0
    for v in a:
        d = v - antes
        s.append(d << 1 if d >= 0 else (-d << 1) - 1)
        antes = v
    return s


def cuadro(titulo, cuenta, total, cuantos=25):
    r = ["", titulo]
    for k, v in cuenta.most_common(cuantos):
        r.append("  %-8s %12s  %5.1f %%" % (k, format(int(v), ",").replace(",", "."), 100 * v / max(1, total)))
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--predios")
    ap.add_argument("--construcciones")
    ap.add_argument("--salida", default=os.path.expanduser("~/Bogotwin-fachadas"))
    o = ap.parse_args()
    t0 = time.time()
    os.makedirs(o.salida, exist_ok=True)
    p = conseguir(o.predios, "Tabla de predios", URL_PREDIOS, ["tpredio.csv"], ["tpredio.csv*.zip"], ".csv", o.salida)
    c = conseguir(o.construcciones, "Construcciones", URL_CONST, ["construcciones.gpkg.zip", "const.gpkg"],
                  ["const.gpkg*.zip"], ".gpkg", o.salida)
    decir("Leo los predios. Son casi 1,4 GB de texto.")
    lotes, gana, uso2, pct, r1 = leer_predios(p)
    decir("Leo las construcciones.")
    col, r2 = leer_construcciones(c, o.salida, lotes, gana, uso2, pct)
    n = len(col["x"])
    if not n:
        salir("ninguna construcción coincidió con un predio.")
    miles = lambda v: format(v, ",").replace(",", ".")
    decadas = collections.Counter("%ds" % (a // 10 * 10) if 1500 <= a <= 2030 else "raro %d" % a if a else "sin año" for a in col["anio"])
    texto = ["Bogotwin, fachadas según Catastro. Resumen (versión %s, %s)" % (VERSION, time.strftime("%Y-%m-%d %H:%M")),
             "Predios: %s. Sin código de lote: %s. Lotes construidos: %s." % (miles(r1["predios"]), miles(r1["sin_lote"]), miles(len(lotes))),
             "Construcciones: %s. Con predio: %s (%.1f %%). Sin predio: %s. Sin forma: %s." % (
                 miles(r2["construcciones"]), miles(n), 100 * n / r2["construcciones"], miles(r2["sin_predio"]), miles(r2["sin_forma"]))]
    texto += cuadro("Uso que más pesa en cada construcción (código de Catastro)", collections.Counter(col["uso"]), n, 40)
    texto += cuadro("Área construida por uso, m2", r1["areas"], sum(r1["areas"].values()), 40)
    texto += cuadro("Década", decadas, n, 30)
    texto += cuadro("Muros (código)", collections.Counter(col["muros"]), n)
    texto += cuadro("Fachada (código)", collections.Counter(col["fachada"]), n)
    licencia = ("Datos derivados de «Predios. Bogotá D.C.» y «Construcción», Unidad Administrativa Especial de Catastro\n"
                "Distrital (UAECD), Datos Abiertos Bogotá, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/deed.es).\n"
                "Modificado: juntado por lote y reducido a un punto por construcción. La UAECD no hizo ni revisó este cálculo.\n")
    formato = "bogotwin-fachadas v%s; n=%d; mundo=%d; x,y: deltas zigzag; planos de bytes, little-endian; %s\n" % (
        VERSION, n, LADO, " ".join("%s:%s" % f for f in CAMPOS))
    destino = os.path.join(o.salida, "bogotwin-fachadas.zip")
    with zipfile.ZipFile(destino + ".parte", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("formato.txt", formato)
        z.writestr("LICENCIA.txt", licencia)
        z.writestr("resumen.txt", "\n".join(texto) + "\n")
        for nombre, _ in CAMPOS:
            a = deltas(col[nombre]) if nombre in ("x", "y") else col[nombre]
            z.writestr(nombre + ".bin", bytes_columna(a))
    os.replace(destino + ".parte", destino)
    mb = os.path.getsize(destino) / 1e6
    decir("\n" + "\n".join(texto[1:3]))
    decir("\nListo en %d minutos. El archivo para mandar pesa %.1f MB y está aquí:\n  %s" % (round((time.time() - t0) / 60), mb, destino))
    if mb > 30:
        decir("Pesa más de 30 MB: avísalo antes de mandarlo, hay que partirlo.")
    if sys.platform == "darwin":
        subprocess.run(["open", "-R", destino])


if __name__ == "__main__":
    main()
