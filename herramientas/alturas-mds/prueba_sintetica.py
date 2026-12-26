#!/usr/bin/env python3
"""Prueba de comparar_alturas.py con un modelo INVENTADO: huellas reales de Bogotwin (públicas) y
alturas puestas aquí, así se sabe la respuesta. No usa ni un dato del MDS de la EAAB-ESP.

    python -I prueba_sintetica.py CARPETA_DE_TRABAJO [epsg esri sin-crs]    # baja 64 MB de teselas la primera vez
"""
import hashlib
import importlib.util
import os
import shutil
import sys

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.features import rasterize
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, reproject, transform, transform_bounds

aqui = os.path.dirname(os.path.abspath(__file__))
esp = importlib.util.spec_from_file_location("comparar_alturas", os.path.join(aqui, "comparar_alturas.py"))
C = importlib.util.module_from_spec(esp)
esp.loader.exec_module(C)

RES, DX, DY, DESFASE, LADO = 0.5, 1.5, -1.0, 0.8, 1000   # LADO en píxeles: cuadros de 500 m
fallas = 0


def revisar(que, bien, detalle=""):
    global fallas
    fallas += not bien
    print(("bien   " if bien else "FALLA  ") + que + ("  [" + str(detalle) + "]" if detalle != "" else ""))


def huella_carpeta(d):
    return {n: (os.path.getsize(os.path.join(d, n)), os.path.getmtime(os.path.join(d, n)),
                hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()) for n in sorted(os.listdir(d))}


def inventar(datos, carpeta, crs, con_crs=True):
    """Escribe el MDS inventado en cuadros y el terreno aparte. Devuelve la verdad por edificio."""
    azar = np.random.default_rng(7)
    b = transform_bounds("EPSG:4326", crs, *C.BBOX)
    izq, arr = np.floor(b[0] / 500) * 500, np.ceil(b[3] / 500) * 500
    n, m = int(np.ceil((arr - b[1] + 100) / 500)) * LADO, int(np.ceil((b[2] - izq + 100) / 500)) * LADO
    tr = from_origin(izq, arr, RES, RES)
    yy, xx = np.mgrid[0:n, 0:m] * RES
    suelo = (2600 + 0.05 * xx + 12 * np.maximum(0, xx / 900 - 1) ** 2 + 1.5 * np.sin(yy / 90)).astype(np.float32)
    items, _ = C.leer_bogotwin(datos, C.BBOX)
    C.a_metros(items, crs)
    verdad, piezas = {}, []
    for it in items:
        q = azar.random()
        if it["fuente"] != "Catastro":
            clase, f = ("igual", 1.0) if q < 0.7 else ("corto", 1.4)
        elif q < 0.55:
            clase, f = "igual", 1.0
        elif q < 0.75:
            clase, f = "piso-alto", 1.2
        elif q < 0.82:
            clase, f = "sin-edificio", 0.0
        elif q < 0.91:
            clase, f = "pisos-de-menos", 2.0
        else:
            clase, f = "pisos-de-más", 0.5
        verdad[(it["fuente"], it["id"])] = (clase, f)
        piezas += [(g, h * f) for g, h in it["geo"]]
    piezas.sort(key=lambda v: v[1])
    # Las huellas se corren a propósito: el script tiene que darse cuenta.
    techo = rasterize(piezas, out_shape=(n, m), transform=Affine(RES, 0, izq - DX, 0, -RES, arr - DY), dtype="float32")
    mds = suelo + techo + azar.normal(0, 0.08, (n, m)).astype(np.float32)
    arb = C.leer_arboles(datos, C.BBOX, crs)
    for x, y, h in arb[arb[:, 2] > 5]:
        r = max(2.0, h / 4)
        c, f = int((x - izq) / RES), int((arr - y) / RES)
        k = int(r / RES)
        if k <= f < n - k and k <= c < m - k:
            v = (slice(f - k, f + k + 1), slice(c - k, c + k + 1))
            q = np.mgrid[-k:k + 1, -k:k + 1] * RES
            copa = suelo[v] + h * np.sqrt(np.clip(1 - (q ** 2).sum(0) / r ** 2, 0, 1)) - azar.random((2 * k + 1, 2 * k + 1)) * 2.5
            mds[v] = np.where((q ** 2).sum(0) < r * r, np.maximum(mds[v], copa), mds[v])
    hueco = (slice(1000, 1120), slice(1200, 1320))
    mds[hueco] = -9999
    os.makedirs(carpeta)
    for i in range(0, n, LADO):
        for j in range(0, m, LADO):
            with rasterio.open(os.path.join(carpeta, "MDS_%d_%d.tif" % (i, j)), "w", driver="GTiff", width=LADO, height=LADO, count=1,
                               dtype="float32", crs=crs if con_crs else None, transform=tr * Affine.translation(j, i), nodata=-9999, compress="lzw") as d:
                d.write(mds[i:i + LADO, j:j + LADO].astype(np.float32), 1)
    # Basura que se ve en discos externos y zip de Drive: restos de macOS, una foto y un cuadro lejano.
    open(os.path.join(carpeta, "._MDS_0_0.tif"), "wb").write(b"\0\5\26\7basura")
    open(os.path.join(carpeta, "roto.tif"), "wb").write(b"no soy un tif")
    with rasterio.open(os.path.join(carpeta, "foto.tif"), "w", driver="GTiff", width=50, height=50, count=3, dtype="uint8", crs=crs, transform=tr) as d:
        d.write(np.zeros((3, 50, 50), np.uint8))
    with rasterio.open(os.path.join(carpeta, "MDS_lejos.tif"), "w", driver="GTiff", width=50, height=50, count=1, dtype="float32", crs=crs,
                       transform=from_origin(izq - 9000, arr, RES, RES)) as d:
        d.write(np.full((1, 50, 50), 2550, np.float32))
    p = 1 / 108000
    o, s, e, t = C.BBOX[0] - 0.001, C.BBOX[1] - 0.001, C.BBOX[2] + 0.0008, C.BBOX[3] + 0.001
    w, h = int((e - o) / p), int((t - s) / p)
    mdt = np.full((h, w), np.nan, np.float32)
    reproject(suelo - DESFASE, mdt, src_transform=tr, src_crs=crs, dst_transform=from_origin(o, t, p, p), dst_crs="EPSG:4326", dst_nodata=np.nan, resampling=Resampling.bilinear)
    with rasterio.open(carpeta + "-mdt.tif", "w", driver="GTiff", width=w, height=h, count=1, dtype="float32", crs="EPSG:4326", transform=from_origin(o, t, p, p), nodata=np.nan) as d:
        d.write(mdt, 1)
    return verdad


def evaluar(filas, verdad, titulo, tope_alta, tope_media):
    print("\n" + titulo)
    err, por = {"alta": [], "media": [], "baja": []}, {}
    for r in filas:
        clase, f = verdad[(r["it"]["fuente"], r["it"]["id"])]
        por.setdefault(clase, []).append(r)
        if r.get("medida") is not None and r["confianza"] in err:
            err[r["confianza"]].append(abs(r["medida"] - r["dibujada"] * f))
    for c, v in err.items():
        if v:
            print("  confianza %-5s %5d edificios, error mediano %.2f m, percentil 95 %.2f m" % (c, len(v), np.median(v), np.percentile(v, 95)))
    if err["alta"]:
        revisar("con confianza alta, 95 de cada 100 quedan a menos de %s m de la verdad" % tope_alta, np.percentile(err["alta"], 95) < tope_alta)
    revisar("con confianza media, la mitad queda a menos de %s m" % tope_media, np.median(err["media"]) < tope_media)
    return por


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    pedidas = sys.argv[2:] or ["epsg", "esri", "sin-crs"]
    trabajo = os.path.abspath(sys.argv[1])
    datos = os.path.join(trabajo, "salida", "datos-publicos")
    os.makedirs(datos, exist_ok=True)
    for n, s in C.TESELAS.items():
        assert C.bajar(C.RELEASE + n, os.path.join(datos, n), s)
    for n, u in (("hitos.json", "hitos/catalogo.json"), ("calles.json", "datos/calles.json")):
        assert C.bajar(C.CRUDO + u, os.path.join(datos, n))

    # Sistemas de coordenadas: tres formas de escribir el mismo deben dar el mismo punto.
    esri = CRS.from_string("+proj=tmerc +lat_0=4.680486111111111 +lon_0=-74.1465916666667 +k=1.0003998 +x_0=92334.879 +y_0=109320.965 +ellps=GRS80 +units=m")
    p1 = transform("EPSG:4326", CRS.from_epsg(6247), [-74.0702], [4.6145])
    p2 = transform("EPSG:4326", esri, [-74.0702], [4.6145])
    revisar("MAGNA Ciudad Bogotá, versión EPSG y versión ESRI, a menos de 10 cm", abs(p1[0][0] - p2[0][0]) < 0.1 and abs(p1[1][0] - p2[1][0]) < 0.1)

    # La lectura de teselas pone la Torre Colpatria donde dice el catálogo de hitos.
    pm = C.PMTiles(os.path.join(datos, "osm-3d-bogota.pmtiles"))
    a = next(a for _, p, a in C.capa_en(pm, "partes", C.BBOX) if p["id_osm"] == "way/1175248695")[0]
    lon, lat = (min(q[0] for q in a) + max(q[0] for q in a)) / 2, (min(q[1] for q in a) + max(q[1] for q in a)) / 2
    revisar("Colpatria queda a menos de 5 m de su sitio", abs(lon + 74.0702368) * 110800 < 5 and abs(lat - 4.6109538) * 110600 < 5, "%.6f %.6f" % (lon, lat))

    for nombre, crs, con_crs in (("epsg", CRS.from_epsg(6247), True), ("esri", esri, True), ("sin-crs", CRS.from_epsg(6247), False)):
        if nombre not in pedidas:
            continue
        carpeta = os.path.join(trabajo, "mds-inventado-" + nombre)
        shutil.rmtree(carpeta, ignore_errors=True)
        verdad = inventar(datos, carpeta, crs, con_crs)
        antes = huella_carpeta(carpeta)
        filas, inf, sal = C.main(["--mds", carpeta, "--mdt", carpeta + "-mdt.tif", "--salida", os.path.join(trabajo, "salida"), "--no-abrir", "--nombre", "Prueba " + nombre])
        por = evaluar(filas, verdad, "=== Datos inventados, " + nombre, 1.0, 1.5)
        revisar("la carpeta del modelo quedó idéntica", huella_carpeta(carpeta) == antes)
        txt = " ".join(inf["notas"])
        revisar("detecta que las huellas están corridas 1,5 m y -1,0 m", "1,5 m al oriente y -1,0 m al norte" in txt)
        revisar("detecta la diferencia de 0,8 m entre los suelos", "queda a 0,8" in txt or "queda a 0,7" in txt, [t for t in inf["notas"] if "queda a" in t])
        firme = lambda l: [r for r in l if r["confianza"] in ("alta", "media")]  # noqa: E731
        ig = firme(por["igual"])
        revisar("de los iguales, menos de 2 % sale lejos con confianza", sum(r["estado"] == "lejos" for r in ig) < 0.02 * len(ig), "%d de %d" % (sum(r["estado"] == "lejos" for r in ig), len(ig)))
        men = [r for r in por["pisos-de-menos"] if r["confianza"] == "alta" and r["dibujada"] >= 9]
        revisar("los que tienen el doble de alto salen lejos", all(r["estado"] == "lejos" and r["dif"] > 0 for r in men), len(men))
        sin = [r for r in por["sin-edificio"] if r["confianza"] != "baja" and r["dibujada"] >= 6 and r.get("medida") is not None]
        revisar("los que no existían no cuentan como error", np.mean([r["estado"] == "sin comparar" for r in sin]) > 0.95, len(sin))
        revisar("avisa del archivo dañado y no se detiene", any("roto.tif" in t for t in inf["alertas"]))
        if not con_crs:
            revisar("avisa que supuso el sistema de coordenadas", any("sin sistema" in t for t in inf["alertas"]))
        if nombre == "epsg":
            filas, inf, _ = C.main(["--mds", carpeta, "--sin-mdt", "--salida", os.path.join(trabajo, "salida"), "--no-abrir", "--nombre", "Prueba sin terreno"])
            evaluar(filas, verdad, "=== Sin el terreno de Catastro", 0, 2.5)
            revisar("sin terreno, ninguna confianza es alta", not any(r["confianza"] == "alta" for r in filas))
    try:
        C.main(["--mds", carpeta, "--salida", os.path.join(carpeta, "dentro")])
        revisar("se niega a escribir dentro de la carpeta del modelo", False)
    except SystemExit:
        revisar("se niega a escribir dentro de la carpeta del modelo", True)
    print("\n%s" % ("TODO BIEN" if not fallas else "%d FALLAS" % fallas))
    sys.exit(bool(fallas))


if __name__ == "__main__":
    main()
