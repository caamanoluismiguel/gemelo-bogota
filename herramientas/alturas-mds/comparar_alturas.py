#!/usr/bin/env python3
"""Compara la altura con que Bogotwin dibuja cada edificio con la que midió el modelo de
superficie (MDS) del Acueducto (EAAB-ESP), en un sector.

Solo lee el MDS. No escribe nada en su carpeta, no cambia el sitio ni el repo y no sube nada.
Lo que sale del MDS queda en el computador donde corre.

    python -I comparar_alturas.py                       # busca el MDS en /Volumes
    python -I comparar_alturas.py --mds /ruta/carpeta   # si no lo encuentra
    python -I comparar_alturas.py --bbox=-74.09,4.65,-74.08,4.66 --nombre otro-sector

Única dependencia: rasterio (trae numpy y GDAL).

Qué es dato y qué no
  * Altura dibujada: la del visor. Catastro publica pisos y el visor los dibuja a 3 m cada uno
    (PISO_M en site/mapa.js). Donde hay partes de OpenStreetMap se usa su alto en metros.
  * Techo medido: mediana del MDS dentro de la huella, sin el borde.
  * Suelo: Modelo Digital de Terreno de Bogotá 2025 (SDP y UAECD, CC BY 4.0), corregido con la
    diferencia constante que se mide en calles y plazas. Si el servicio no responde, el suelo sale
    del propio MDS alrededor de cada edificio, y la confianza baja.
  * La causa probable es una regla escrita aquí, no una verdad: orienta qué mirar primero.
"""
import argparse
import csv
import datetime
import gzip
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import zlib
from base64 import b64encode

import numpy as np
import rasterio
from rasterio.crs import CRS
from rasterio.features import rasterize
from rasterio.transform import Affine, from_origin
from rasterio.warp import Resampling, reproject, transform, transform_bounds

VERSION = "1.0"
PISO_M = 3.0                                   # PISO_M en site/mapa.js
BBOX = (-74.0750, 4.6095, -74.0655, 4.6200)    # Centro Internacional: de la calle 24 a la 35, de la Caracas a la carrera 5 (aprox.)
CRS_BOGOTA = "EPSG:6247"                       # MAGNA-SIRGAS Ciudad Bogotá, el de la carta de entrega
MARGEN = 60                                    # metros de más alrededor del sector
RELEASE = "https://github.com/caamanoluismiguel/gemelo-bogota/releases/download/teselas-2026-11-25/"
CRUDO = "https://raw.githubusercontent.com/caamanoluismiguel/gemelo-bogota/main/site/"
TESELAS = {  # los mismos archivos y huellas de mapa-base/teselas-publicadas.json
    "catastro-pisos-bogota.pmtiles": "e2c22f254facfd2dc7071eacd3b177bfb8b5b3d5cda5d944d0f8ba4e4b686469",
    "osm-3d-bogota.pmtiles": "391114958e6d730e8f926455b367d7734dd256dd6f28e6cd4ddd4cec6b6b8a3b",
    "arboles-bogota.pmtiles": "d4c61f9e410dcbec1a87cad7901c385d81992f2eb94b7e2f40a09a4e1387580d",
}
MDT = ("https://serviciosgis.catastrobogota.gov.co/image/rest/services/"
       "Imagenes/modelodigitalterreno2025funcion/ImageServer/exportImage")
SITIO = "https://caamanoluismiguel.github.io/gemelo-bogota/"


def decir(*a):
    print(*a, flush=True)


def salir(texto):
    raise SystemExit("\nNo se pudo seguir: " + texto)


# ---------------------------------------------------------------- lectura de PMTiles y MVT

def varint(b, p):
    v = s = 0
    while True:
        x = b[p]
        p += 1
        v |= (x & 0x7F) << s
        if x < 0x80:
            return v, p
        s += 7


def id_tesela(z, x, y):
    acc = (4 ** z - 1) // 3
    d, s = 0, 2 ** (z - 1)
    while s:
        rx, ry = int(bool(x & s)), int(bool(y & s))
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx:
                x, y = s - 1 - (x & (s - 1)), s - 1 - (y & (s - 1))
            x, y = y, x
        s //= 2
    return acc + d


class PMTiles:
    """Lector mínimo de PMTiles v3 (especificación de Protomaps)."""

    def __init__(self, ruta):
        self.f = open(ruta, "rb")
        h = self._leer(0, 127)
        if h[:7] != b"PMTiles":
            salir(os.path.basename(ruta) + " no es un archivo PMTiles.")
        self.raiz_o, self.raiz_n, self.meta_o, self.meta_n, self.hoja_o = struct.unpack_from("<5Q", h, 8)
        self.datos_o = struct.unpack_from("<Q", h, 56)[0]
        self.ci, self.ct = h[97], h[98]
        self.raiz = self._dir(self._des(self._leer(self.raiz_o, self.raiz_n), self.ci))

    def _leer(self, o, n):
        self.f.seek(o)
        return self.f.read(n)

    @staticmethod
    def _des(b, c):
        return gzip.decompress(b) if c == 2 else b

    @staticmethod
    def _dir(b):
        n, p = varint(b, 0)
        cols = []
        for _ in range(4):
            col = []
            for _ in range(n):
                v, p = varint(b, p)
                col.append(v)
            cols.append(col)
        ids, runs, lens, offs = cols
        out, t, prev = [], 0, 0
        for i in range(n):
            t += ids[i]
            o = prev if offs[i] == 0 and i else offs[i] - 1
            out.append((t, runs[i], lens[i], o))
            prev = o + lens[i]
        return out

    def metadatos(self):
        return json.loads(self._des(self._leer(self.meta_o, self.meta_n), self.ci).decode("utf-8"))

    def tesela(self, z, x, y):
        t, d = id_tesela(z, x, y), self.raiz
        for _ in range(4):
            lo, hi = 0, len(d) - 1
            while lo <= hi:
                m = (lo + hi) // 2
                if d[m][0] <= t:
                    lo = m + 1
                else:
                    hi = m - 1
            if hi < 0:
                return None
            t0, run, n, o = d[hi]
            if run:
                return self._des(self._leer(self.datos_o + o, n), self.ct) if t < t0 + run else None
            d = self._dir(self._des(self._leer(self.hoja_o + o, n), self.ci))
        return None


def campos(b):
    """Campos de un mensaje protobuf: (número, tipo, valor)."""
    p, n = 0, len(b)
    while p < n:
        t, p = varint(b, p)
        tipo = t & 7
        if tipo == 0:
            v, p = varint(b, p)
        elif tipo == 2:
            k, p = varint(b, p)
            v, p = b[p:p + k], p + k
        elif tipo == 5:
            v, p = b[p:p + 4], p + 4
        elif tipo == 1:
            v, p = b[p:p + 8], p + 8
        else:
            raise ValueError("protobuf")
        yield t >> 3, tipo, v


def varints(b):
    p, out = 0, []
    while p < len(b):
        v, p = varint(b, p)
        out.append(v)
    return out


def zz(v):
    return (v >> 1) ^ -(v & 1)


def valor_mvt(b):
    for c, _, v in campos(b):
        if c == 1:
            return v.decode("utf-8", "replace")
        if c == 2:
            return struct.unpack("<f", v)[0]
        if c == 3:
            return struct.unpack("<d", v)[0]
        if c in (4, 5):
            return v
        if c == 6:
            return zz(v)
        if c == 7:
            return bool(v)
    return None


def leer_capa(b, buscada, tipo_geom):
    """(extensión, [(id, propiedades, anillos)]) de una capa de la tesela."""
    for c, _, capa in campos(b):
        if c != 3:
            continue
        partes = list(campos(capa))
        if next(v for k, _, v in partes if k == 1).decode() != buscada:
            continue
        claves = [v.decode() for k, _, v in partes if k == 3]
        valores = [valor_mvt(v) for k, _, v in partes if k == 4]
        ext = next((v for k, _, v in partes if k == 5), 4096)
        out = []
        for k, _, r in partes:
            if k != 2:
                continue
            fid, tags, tipo, geo = None, [], 0, []
            for c2, _, v in campos(r):
                if c2 == 1:
                    fid = v
                elif c2 == 2:
                    tags = varints(v)
                elif c2 == 3:
                    tipo = v
                elif c2 == 4:
                    geo = varints(v)
            if tipo != tipo_geom:
                continue
            anillos, x, y, i = [], 0, 0, 0
            while i < len(geo):
                cmd, veces = geo[i] & 7, geo[i] >> 3
                i += 1
                if cmd == 7:
                    continue
                for _ in range(veces):
                    x += zz(geo[i])
                    y += zz(geo[i + 1])
                    i += 2
                    if cmd == 1:
                        anillos.append([])
                    anillos[-1].append((x, y))
            out.append((fid, {claves[tags[j]]: valores[tags[j + 1]] for j in range(0, len(tags), 2)}, anillos))
        return ext, out
    return 4096, []


def tesela_de(lon, lat, z=16):
    n = 2 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def capa_en(pm, capa, bbox, tipo=3, z=16):
    """Rasgos de la capa en el recuadro, con coordenadas en longitud y latitud."""
    x0, y0 = tesela_de(bbox[0], bbox[3], z)
    x1, y1 = tesela_de(bbox[2], bbox[1], z)
    n = 2 ** z
    for tx in range(x0, x1 + 1):
        for ty in range(y0, y1 + 1):
            b = pm.tesela(z, tx, ty)
            if not b:
                continue
            ext, rasgos = leer_capa(b, capa, tipo)
            for fid, p, anillos in rasgos:
                yield fid, p, [[((tx + x / ext) / n * 360 - 180,
                                 math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty + y / ext) / n)))))
                                for x, y in a] for a in anillos]


# ---------------------------------------------------------------- descargas públicas

def sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bajar(url, destino, sha=None):
    if os.path.exists(destino) and (sha is None or sha256(destino) == sha):
        return True
    parcial = destino + ".parcial"
    r = subprocess.run(["curl", "-fsSL", "--retry", "3", "--max-time", "600", "-o", parcial, url],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if r.returncode:
        decir("  no bajó:", r.stderr.decode("utf-8", "replace").strip()[:200])
        return False
    if sha and sha256(parcial) != sha:
        os.remove(parcial)
        salir(os.path.basename(destino) + " llegó distinto del publicado. Vuelve a correrlo.")
    os.replace(parcial, destino)
    return True


# ---------------------------------------------------------------- el MDS en el disco

def buscar_mds(raices):
    """Archivos .tif bajo las carpetas. Salta los «._» que macOS deja en discos exFAT."""
    tifs, vistas = [], 0
    for raiz in raices:
        for carpeta, subs, archivos in os.walk(raiz, onerror=lambda e: None):
            subs[:] = sorted(s for s in subs if not s.startswith(".") and not s.endswith((".app", ".photoslibrary", ".backupdb"))
                             and s not in ("node_modules", "System", "Library")
                             and not os.path.islink(os.path.join(carpeta, s)))
            vistas += 1
            if vistas % 5000 == 0:
                decir(f"  {vistas} carpetas revisadas, {len(tifs)} .tif hasta ahora")
            tifs += [os.path.join(carpeta, a) for a in archivos
                     if a.lower().endswith((".tif", ".tiff")) and not a.startswith("._")]
    return tifs


def elegir_teselas(tifs, bbox):
    """Abre solo la cabecera de cada .tif y se queda con las que tocan el sector y parecen el MDS."""
    todas, tocan, descartadas, rotas = 0, [], 0, []
    for i, ruta in enumerate(sorted(tifs)):
        if i and i % 200 == 0:
            decir(f"  {i} de {len(tifs)} cabeceras leídas")
        try:
            with rasterio.open(ruta) as d:
                crs, supuesto = d.crs, False
                if d.count != 1 or d.dtypes[0] not in ("float32", "float64", "int16", "uint16", "int32"):
                    descartadas += 1
                    continue
                if crs is None:
                    crs, supuesto = CRS.from_user_input(CRS_BOGOTA), True
                b = transform_bounds("EPSG:4326", crs, *bbox)
                todas += 1
                if d.bounds.left < b[2] and d.bounds.right > b[0] and d.bounds.bottom < b[3] and d.bounds.top > b[1]:
                    tocan.append({"ruta": ruta, "crs": crs, "crs_supuesto": supuesto, "res": d.res[0], "tipo": d.dtypes[0],
                                  "nodata": d.nodata, "ancho": d.width, "alto": d.height, "tags": d.tags(),
                                  "limites": tuple(round(v, 2) for v in d.bounds)})
        except Exception as e:  # un archivo dañado no debe parar todo
            rotas.append((os.path.basename(ruta), str(e)[:120]))
    # El mismo cuadro puede venir en dos zip: se deja uno.
    unicas = {}
    for t in tocan:
        unicas.setdefault((os.path.basename(t["ruta"]).lower(), t["limites"]), t)
    return list(unicas.values()), {"mds_leidas": todas, "otros_tif": descartadas, "danadas": rotas}


def armar(teselas, bbox):
    """Une los cuadros del sector en una rejilla. Devuelve (matriz, transformación, crs)."""
    ref = teselas[0]
    crs, res = ref["crs"], ref["res"]
    metros = res if res > 0.01 else 0.5
    if res <= 0.01:                             # vino en grados: se pasa a metros
        crs, res = CRS.from_user_input(CRS_BOGOTA), 0.5
    b = transform_bounds("EPSG:4326", crs, *bbox)
    ox, oy = (ref["limites"][0], ref["limites"][3]) if ref["res"] > 0.01 else (0, 0)
    izq = ox + math.floor((b[0] - MARGEN - ox) / res) * res
    arr = oy + math.ceil((b[3] + MARGEN - oy) / res) * res
    w = int(math.ceil((b[2] + MARGEN - izq) / res))
    h = int(math.ceil((arr - (b[1] - MARGEN)) / res))
    if w * h > 120e6:
        salir("el sector es muy grande. Usa un --bbox de unos 2 o 3 km de lado.")
    tr = from_origin(izq, arr, res, res)
    mds = np.full((h, w), np.nan, np.float32)
    for t in teselas:
        with rasterio.open(t["ruta"]) as d:
            tmp = np.full((h, w), np.nan, np.float32)
            igual = t["crs"] == crs and abs(t["res"] - res) < 1e-6
            reproject(rasterio.band(d, 1), tmp, src_crs=t["crs"], src_nodata=d.nodata, dst_transform=tr, dst_crs=crs,
                      dst_nodata=np.nan, resampling=Resampling.nearest if igual else Resampling.bilinear)
        falta = np.isnan(mds)
        mds[falta] = tmp[falta]
    mds[(mds < 2300) | (mds > 4200)] = np.nan   # Bogotá urbana: de unos 2.530 a 3.200 m
    return mds, tr, crs, metros


# ---------------------------------------------------------------- filtros con numpy

def suma_caja(a, r):
    """Suma en una ventana cuadrada de lado 2r+1."""
    s = np.pad(np.cumsum(np.cumsum(np.pad(a.astype(np.float64), r), 0), 1), ((1, 0), (1, 0)))
    k = 2 * r + 1
    return s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]


def dilatar(m, r):
    return suma_caja(m, r) > 0.5


def encoger(m, r):
    return suma_caja(m, r) > (2 * r + 1) ** 2 - 0.5


def rango3(a):
    """Máximo menos mínimo en 3 × 3: casi 0 en una losa, grande en copas de árbol."""
    p = np.pad(a, 1, mode="edge")
    v = np.stack([p[1 + i:p.shape[0] - 1 + i, 1 + j:p.shape[1] - 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    return v.max(0) - v.min(0)


def rellenar(a):
    """Llena los huecos con el promedio de lo que haya cerca, cada vez más lejos."""
    a, r = a.copy(), 2
    while np.isnan(a).any() and r < max(a.shape):
        ok = ~np.isnan(a)
        n = suma_caja(ok, r)
        s = suma_caja(np.where(ok, a, 0), r)
        poner = ~ok & (n > 0)
        a[poner] = (s[poner] / n[poner])
        r *= 2
    return a


def suelo_del_mds(mds, huellas, res):
    """Suelo aproximado sin MDT: lo bajo del MDS fuera de las construcciones, por cuadros de 30 m."""
    k = int(round(30 / res))
    libre = np.where(dilatar(huellas, 2), np.nan, mds)
    h, w = mds.shape
    nh, nw = -(-h // k), -(-w // k)
    g = np.full((nh, nw), np.nan, np.float64)
    for i in range(nh):
        for j in range(nw):
            v = libre[i * k:(i + 1) * k, j * k:(j + 1) * k]
            v = v[~np.isnan(v)]
            if v.size > 0.03 * k * k:
                g[i, j] = np.percentile(v, 10)
    g = rellenar(g)
    fi = np.clip((np.arange(h) + 0.5) / k - 0.5, 0, nh - 1)
    ci = np.clip((np.arange(w) + 0.5) / k - 0.5, 0, nw - 1)
    f0, c0 = np.minimum(fi.astype(int), max(nh - 2, 0)), np.minimum(ci.astype(int), max(nw - 2, 0))
    f1, c1 = np.minimum(f0 + 1, nh - 1), np.minimum(c0 + 1, nw - 1)
    a, b = (fi - f0)[:, None], (ci - c0)[None, :]
    return ((1 - a) * ((1 - b) * g[f0][:, c0] + b * g[f0][:, c1]) + a * ((1 - b) * g[f1][:, c0] + b * g[f1][:, c1])).astype(np.float32)


def bajar_mdt(bbox, destino):
    """MDT 2025 a 1 m del servicio público de Catastro (el mismo que usa mapa-base/terreno)."""
    paso = 1 / 108000                           # 1,03 m
    m = (MARGEN + 40) / 111000
    o, s = bbox[0] - m, bbox[1] - m
    w, h = int(math.ceil((bbox[2] + m - o) / paso)), int(math.ceil((bbox[3] + m - s) / paso))
    if max(w, h) > 4000:
        decir("  el sector pasa del máximo del servicio; se usa el suelo del propio MDS")
        return None
    e, n = o + w * paso, s + h * paso
    q = ("bbox=%.10f,%.10f,%.10f,%.10f&bboxSR=4326&imageSR=4326&size=%d,%d&format=tiff&pixelType=F32&noData=-9999"
         "&noDataInterpretation=esriNoDataMatchAny&interpolation=RSP_BilinearInterpolation&compression=LZW&f=image") % (o, s, e, n, w, h)
    if not bajar(MDT + "?" + q, destino):
        return None
    try:
        with rasterio.open(destino) as d:
            if (d.width, d.height) != (w, h):
                raise ValueError("tamaño distinto del pedido")
    except Exception as x:
        decir("  el servicio del terreno respondió algo que no es una imagen:", str(x)[:120])
        os.remove(destino)
        return None
    return Affine(paso, 0, o, 0, -paso, n)


def leer_mdt(ruta, tr_origen, tr, crs, forma):
    out = np.full(forma, np.nan, np.float32)
    with rasterio.open(ruta) as d:
        a = d.read(1).astype(np.float32)
        a[(a < 2300) | (a > 4200)] = np.nan
        src_tr, src_crs = (tr_origen, CRS.from_epsg(4326)) if tr_origen is not None else (d.transform, d.crs)
    reproject(a, out, src_transform=src_tr, src_crs=src_crs, src_nodata=np.nan, dst_transform=tr, dst_crs=crs,
              dst_nodata=np.nan, resampling=Resampling.bilinear)
    return out


# ---------------------------------------------------------------- lo que dibuja Bogotwin

def leer_bogotwin(datos, bbox):
    """Las cajas y partes que el visor dibuja de cerca (z16), con su alto en metros."""
    m = (MARGEN + 40) / 111000
    b = (bbox[0] - m, bbox[1] - m, bbox[2] + m, bbox[3] + m)
    osm = PMTiles(os.path.join(datos, "osm-3d-bogota.pmtiles"))
    oc = osm.metadatos().get("ocultas") or {}
    if isinstance(oc, str):
        oc = json.loads(oc)
    ocultas, ocultas_osm = set(oc.get("cerca", [])), set()
    hitos = []
    with open(os.path.join(datos, "hitos.json"), encoding="utf-8") as f:
        for h in json.load(f)["hitos"]:
            ocultas |= set(h["ocultar"]["cerca"])
            ocultas_osm |= set(h["ocultar"].get("osm", []))
            if bbox[0] <= h["lon"] <= bbox[2] and bbox[1] <= h["lat"] <= bbox[3]:
                hitos.append(h["nombre"])
    items = {}
    for fid, p, an in capa_en(PMTiles(os.path.join(datos, "catastro-pisos-bogota.pmtiles")), "construcciones", b):
        if fid in ocultas:
            continue
        pisos = max(1, int(p.get("pisos") or 1))
        it = items.setdefault(("c", fid), {"fuente": "Catastro", "id": str(fid), "pisos": pisos, "sotanos": p.get("sotanos"),
                                           "nombre": "", "piezas": []})
        it["piezas"].append((an, pisos * PISO_M))
    for fid, p, an in capa_en(osm, "partes", b):
        if p.get("id_osm") in ocultas_osm:
            continue
        it = items.setdefault(("o", p.get("id_osm")), {"fuente": "OpenStreetMap", "id": str(p.get("id_osm")), "pisos": None,
                                                       "sotanos": None, "nombre": p.get("nombre") or "", "piezas": [],
                                                       "alto_de": p.get("fuente_alto")})
        it["piezas"].append((an, float(p.get("alto") or 0)))
    return [i for i in items.values() if any(h > 0 for _, h in i["piezas"])], hitos


def leer_arboles(datos, bbox, crs):
    pts = [(a[0][0][0], a[0][0][1], (p.get("h") or 0) / 10.0)
           for _, p, a in capa_en(PMTiles(os.path.join(datos, "arboles-bogota.pmtiles")), "arboles", bbox, tipo=1)]
    if not pts:
        return np.zeros((0, 3))
    x, y = transform("EPSG:4326", crs, [p[0] for p in pts], [p[1] for p in pts])
    return np.column_stack([x, y, [p[2] for p in pts]])


def a_metros(items, crs):
    """Pasa los anillos al sistema del MDS y arma geometrías GeoJSON."""
    for it in items:
        it["geo"] = []
        for anillos, alto in it["piezas"]:
            polis = []
            for a in anillos:
                if len(a) < 3:
                    continue
                x, y = transform("EPSG:4326", crs, [q[0] for q in a], [q[1] for q in a])
                r = list(zip(x, y)) + [(x[0], y[0])]
                area = sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1)) / 2
                # En MVT el anillo exterior queda horario con el norte arriba (área negativa).
                if area < 0 or not polis:
                    polis.append([r])
                else:
                    polis[-1].append(r)
            if polis:
                it["geo"].append(({"type": "MultiPolygon", "coordinates": polis}, alto))


def pintar(items, tr, forma, dx=0.0, dy=0.0):
    """Rejillas con el alto dibujado y con el número del edificio que queda encima."""
    t2 = Affine(tr.a, 0, tr.c - dx, 0, tr.e, tr.f - dy)
    piezas = sorted(((h, k, g) for k, it in enumerate(items, 1) for g, h in it["geo"]), key=lambda v: (v[0], v[1]))
    quien = rasterize([(g, k) for h, k, g in piezas], out_shape=forma, transform=t2, dtype="int32")
    alto = rasterize([(g, h) for h, k, g in piezas], out_shape=forma, transform=t2, dtype="float32")
    return quien, alto


def corrimiento(huellas, alto_mds, res, radio=20):
    """Cuánto hay que mover las huellas para que calcen con lo construido en el MDS."""
    a = huellas.astype(np.float32) - huellas.mean()
    b = ((alto_mds > 2.5) & ~np.isnan(alto_mds)).astype(np.float32)
    b -= b.mean()
    s = [2 ** math.ceil(math.log2(n)) for n in a.shape]
    c = np.fft.irfft2(np.fft.rfft2(b, s) * np.conj(np.fft.rfft2(a, s)), s)
    k = int(radio / res)
    v = np.roll(np.roll(c, k, 0), k, 1)[:2 * k + 1, :2 * k + 1]
    f, col = np.unravel_index(np.argmax(v), v.shape)
    norma = math.sqrt(float((a ** 2).sum()) * float((b ** 2).sum())) or 1.0
    return (col - k) * res, -(f - k) * res, float(v.max()) / norma


# ---------------------------------------------------------------- medir y explicar

def medir(items, mds, suelo, con_mdt, tr, crs, res, bbox, desv, arboles, dx, dy):
    forma = mds.shape
    quien, dibujado = pintar(items, tr, forma, dx, dy)
    t2 = Affine(tr.a, 0, tr.c - dx, 0, tr.e, tr.f - dy)
    libre = ~dilatar(quien > 0, 2)
    filas = []
    for k, it in enumerate(items, 1):
        xs = [q[0] for g, _ in it["geo"] for p in g["coordinates"] for r in p for q in r]
        ys = [q[1] for g, _ in it["geo"] for p in g["coordinates"] for r in p for q in r]
        if not xs:
            continue
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        lon, lat = (v[0] for v in transform(crs, "EPSG:4326", [cx], [cy]))
        if not (bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]):
            continue
        ml = int(16 / res)
        c0, f0 = ~t2 * (min(xs), max(ys))
        c1, f1 = ~t2 * (max(xs), min(ys))
        f0, c0 = max(0, int(f0) - ml), max(0, int(c0) - ml)
        f1, c1 = min(forma[0], int(f1) + ml + 1), min(forma[1], int(c1) + ml + 1)
        v = (slice(f0, f1), slice(c0, c1))
        propia = rasterize([(g, 1) for g, _ in it["geo"]], out_shape=(f1 - f0, c1 - c0),
                           transform=t2 * Affine.translation(c0, f0), dtype="uint8") > 0
        visible = quien[v] == k
        n_huella, n_vis = int(propia.sum()), int(visible.sum())
        fila = {"n": k, "it": it, "lon": lon, "lat": lat, "area": n_huella * res * res,
                "dibujada": float(np.median(dibujado[v][visible])) if n_vis else max(h for _, h in it["geo"]),
                "visible": n_vis / n_huella if n_huella else 0.0}
        filas.append(fila)
        nucleo = encoger(visible, max(1, int(round(1 / res))))
        fila["sin_borde"] = bool(nucleo.sum() >= 24)
        if not fila["sin_borde"]:
            nucleo = visible
        z = mds[v][nucleo]
        ok = ~np.isnan(z)
        fila["con_dato"] = float(ok.mean()) if z.size else 0.0
        if ok.sum() < 8:
            fila["medida"] = None
            continue
        g = suelo[v][propia]
        g = g[~np.isnan(g)]
        anillo = mds[v][libre[v] & dilatar(propia, int(12 / res))]
        anillo = anillo[~np.isnan(anillo)]
        por_calle = float(np.percentile(anillo, 25)) if anillo.size > 60 else None
        if g.size == 0:
            if por_calle is None:
                fila["medida"] = None
                continue
            base = por_calle
        else:
            base = float(np.median(g))
        fila["ladera"] = float(np.percentile(g, 95) - np.percentile(g, 5)) if g.size else 0.0
        fila["suelo_duda"] = abs(base - por_calle) if por_calle is not None else None
        h = z[ok] - base
        med = float(np.median(h))
        dif = float(np.median(h - dibujado[v][nucleo][ok]))
        fila["medida"] = fila["dibujada"] + dif if it["fuente"] != "Catastro" else med
        fila["dif"] = dif
        fila["tope"] = float(np.percentile(h, 98))
        fila["p10"], fila["p90"] = float(np.percentile(h, 10)), float(np.percentile(h, 90))
        fila["parejo"] = float((np.abs(h - med) <= 1.5).mean())
        zona = np.where(np.isnan(mds[v]), base, mds[v])
        fila["rugoso"] = float(np.median(rango3(zona)[nucleo]))
        fila["error"] = math.sqrt(desv ** 2 + (fila["ladera"] / 4) ** 2 + (0.3 if con_mdt else 1.5) ** 2)
        borde = dilatar(propia, 3) & ~propia
        fila["vecinos"] = [int(q) for q in np.unique(quien[v][borde]) if q and q != k]
        if len(arboles):
            d = np.hypot(arboles[:, 0] - (cx + dx), arboles[:, 1] - (cy + dy))
            cerca = arboles[d < 0.75 * math.hypot(max(xs) - min(xs), max(ys) - min(ys)) + 5]
            toca = [a[2] for a in cerca if _toca(a, propia, tr, f0, c0, res)]
            fila["arbol"] = max(toca) if toca else 0.0
        else:
            fila["arbol"] = 0.0
    por_n = {f["n"]: f for f in filas}
    for f in filas:
        explicar(f, por_n, con_mdt)
    return filas


def _toca(a, propia, tr, f0, c0, res):
    """¿La copa del árbol (radio supuesto: un cuarto de su altura) alcanza la huella?"""
    c, f = ~tr * (a[0], a[1])
    c, f, r = int(c) - c0, int(f) - f0, max(2, int(max(2.0, a[2] / 4) / res))
    return bool(propia[max(0, f - r):max(0, f + r + 1), max(0, c - r):max(0, c + r + 1)].any())


def explicar(f, por_n, con_mdt):
    """Pone estado, confianza y causa probable. Reglas, no verdades."""
    it = f["it"]
    dib, med = f["dibujada"], f.get("medida")
    pisos = it["pisos"]
    f["m_piso"] = med / pisos if med is not None and pisos and med > 2 else None
    if med is None or f["con_dato"] < 0.4:
        f.update(estado="sin comparar", confianza="ninguna", causa="El modelo no tiene dato ahí")
        return
    dif = f["dif"]
    a, d = abs(dif), max(dib, med)
    if a <= 3 or a <= 0.10 * d:
        estado = "cerca"
    elif a >= 6 and a >= 0.15 * d:
        estado = "lejos"
    else:
        estado = "algo"
    duda = f["suelo_duda"] if f["suelo_duda"] is not None else 0.0
    baja = (f["area"] < 20 or f["parejo"] < 0.45 or f["con_dato"] < 0.7 or f["rugoso"] > 1.5 or duda > 5 or f["visible"] < 0.5)
    alta = (f["area"] >= 40 and f["sin_borde"] and f["parejo"] >= 0.7 and f["con_dato"] >= 0.9 and f["rugoso"] <= 0.6
            and duda <= 3 and f["ladera"] <= 4 and f["visible"] >= 0.8 and con_mdt)
    conf = "baja" if baja else "alta" if alta else "media"
    causa = ""
    # Un vecino más alto cuyo techo coincide con el que se midió aquí.
    vecino = any(abs(por_n[q]["medida"] - f["p90"]) < 1.5 and por_n[q]["dibujada"] > dib + 2.5
                 for q in f["vecinos"] if q in por_n and por_n[q].get("medida") is not None)
    if f["area"] < 12:
        estado, conf, causa = "sin comparar", "baja", "Huella muy pequeña para medirla"
    elif med < 1.8 and dib >= 3 and f["p90"] < 3:
        estado, causa = "sin comparar", "En 2020 no había edificio ahí: obra posterior o lote vacío"
        conf = "media" if conf == "alta" else conf
    elif dif > 3 and f["rugoso"] > 1.0 and f["arbol"] >= 0.6 * med:
        estado, conf, causa = "sin comparar", "baja", "Árbol encima del techo"
    elif estado == "cerca":
        causa = "Coincide"
    elif f["parejo"] < 0.45:
        causa = "Pared del vecino o huella corrida" if vecino and dif > 0 else "Varios niveles en una sola huella"
    elif f["rugoso"] > 1.5:
        causa = "Techo muy irregular: árboles, cubierta liviana u obra"
    elif dif > 0 and vecino and f["area"] < 60:
        causa, conf = "Pared del vecino o huella corrida", "baja"
    elif it["fuente"] != "Catastro":
        causa = "El alto de OpenStreetMap se queda corto" if dif > 0 else "El alto de OpenStreetMap se pasa, u obra posterior a 2020"
    elif dif > 0:
        if pisos <= 2 and f["m_piso"] > 4.6:
            causa = "Pocos pisos muy altos (iglesia, bodega, local) o edificio cambiado después de 2020"
        elif f["m_piso"] <= 4.6:
            causa = "Pisos de más de 3 m"
        else:
            causa = "Catastro cuenta pisos de menos, o se demolió después de 2020"
    elif f["m_piso"] is None or f["m_piso"] < 2.3:
        causa = "Obra posterior a 2020, o Catastro cuenta pisos de más"
    else:
        causa = "Pisos de menos de 3 m"
    f.update(estado=estado, confianza=conf, causa=causa)


# ---------------------------------------------------------------- referencias para encontrar cada edificio

def referencias(filas, datos):
    """Nombre de OSM y esquina más cercana, para reconocer el edificio en la tabla."""
    try:
        with open(os.path.join(datos, "calles.json"), encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return
    for s in d["sitios"]:
        if s[1] != "Edificio":
            continue
        dentro = [f for f in filas if s[2] <= f["lon"] <= s[4] and s[3] <= f["lat"] <= s[5]]
        if dentro:
            g = max(dentro, key=lambda f: f["area"])
            g["it"]["nombre"] = g["it"]["nombre"] or s[0]
    ox, oy, paso = d["origen"][0], d["origen"][1], d["paso"]
    if not filas:
        return
    lo0, lo1 = min(f["lon"] for f in filas) - 0.003, max(f["lon"] for f in filas) + 0.003
    la0, la1 = min(f["lat"] for f in filas) - 0.003, max(f["lat"] for f in filas) + 0.003
    calles, carreras = [], []
    for c in d["calles"]:
        pal = c[0].split()[0].lower() if c[0].split() else ""
        destino = calles if pal in ("calle", "cl", "ac", "dg", "diagonal") or c[0].lower().startswith("avenida calle") else \
            carreras if pal in ("carrera", "kr", "ak", "tv", "transversal") or c[0].lower().startswith("avenida carrera") else None
        if destino is None:
            continue
        for t in c[1:]:
            p = np.array(t, float).reshape(-1, 2).cumsum(0) * paso + (ox, oy)
            if p[:, 0].max() < lo0 or p[:, 0].min() > lo1 or p[:, 1].max() < la0 or p[:, 1].min() > la1:
                continue
            for q, r in zip(p[:-1], p[1:]):
                destino.append((c[0], q[0], q[1], r[0], r[1]))
    for f in filas:
        partes = []
        for lista in (carreras, calles):
            if lista:
                s = np.array([v[1:] for v in lista])
                q, u, x = s[:, :2], s[:, 2:] - s[:, :2], np.array([f["lon"], f["lat"]])
                t = np.clip(((x - q) * u).sum(1) / np.maximum((u ** 2).sum(1), 1e-18), 0, 1)[:, None]
                partes.append(lista[int(np.argmin(((q + t * u - x) ** 2).sum(1)))][0])
        f["ref"] = " con ".join(partes)


# ---------------------------------------------------------------- salidas

def num(v, d=1):
    return "" if v is None else ("%.*f" % (d, v)).replace(".", ",")


def escribir_csv(filas, ruta):
    with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Edificio", "Cerca de", "Fuente", "Id", "Pisos Catastro", "Altura en Bogotwin (m)", "Altura medida 2020 (m)",
                    "Diferencia (m)", "Estado", "Confianza", "Causa probable", "Metros por piso", "Punto más alto (m)",
                    "Error estimado (m)", "Área (m2)", "Longitud", "Latitud", "Ver en Bogotwin"])
        for r in filas:
            it = r["it"]
            w.writerow([it["nombre"], r.get("ref", ""), it["fuente"], it["id"], it["pisos"] or "", num(r["dibujada"]), num(r.get("medida")),
                        num(r.get("dif")), r["estado"], r["confianza"], r["causa"], num(r.get("m_piso"), 2), num(r.get("tope")),
                        num(r.get("error")), num(r["area"], 0), "%.6f" % r["lon"], "%.6f" % r["lat"], enlace(r)])


def enlace(r):
    return "%s#18/%.5f/%.5f" % (SITIO, r["lat"], r["lon"])


def nombre_de(r):
    return r["it"]["nombre"] or r.get("ref") or "%.5f, %.5f" % (r["lat"], r["lon"])


def resumen(filas, inf):
    comp = [r for r in filas if r["estado"] != "sin comparar"]
    cuenta = lambda e, l=comp: sum(r["estado"] == e for r in l)  # noqa: E731
    lejos = [r for r in comp if r["estado"] == "lejos"]
    firmes = [r for r in lejos if r["confianza"] in ("alta", "media")]
    L = ["COMPARACIÓN DE ALTURAS: %s" % inf["nombre"], "Hecha el %s, versión %s" % (inf["fecha"], VERSION), ""]
    L += ["Edificios en el sector: %d" % len(filas),
          "Se pudieron comparar: %d" % len(comp),
          "  Cerca (hasta 3 m o 10 %%): %d" % cuenta("cerca"),
          "  Con algo de diferencia: %d" % cuenta("algo"),
          "  Lejos (6 m o más, y 15 %% o más): %d, de ellos %d con confianza alta o media" % (len(lejos), len(firmes)),
          "Sin comparar: %d" % (len(filas) - len(comp)), ""]
    for titulo, lista in (("Por qué están lejos (causa probable):", lejos), ("Por qué no se compararon:", [r for r in filas if r["estado"] == "sin comparar"])):
        if lista:
            c = {}
            for r in lista:
                c.setdefault(r["causa"], []).append(r)
            L.append(titulo)
            L += ["  %d  %s" % (len(v), k) for k, v in sorted(c.items(), key=lambda q: -len(q[1]))] + [""]
    L.append("Bogotwin se queda corto (candidatos a corregir): %d" % sum(r["dif"] > 0 for r in firmes))
    L.append("Bogotwin se pasa (mirar primero si se construyó después de 2020): %d" % sum(r["dif"] < 0 for r in firmes))
    L.append("(estas dos cuentas son de los que están lejos, con confianza alta o media)")
    base = [r for r in comp if r["it"]["pisos"] and r["it"]["pisos"] >= 5 and r["confianza"] == "alta" and r["m_piso"] and 2.3 <= r["m_piso"] <= 4.6]
    if len(base) >= 10:
        mp = float(np.median([r["m_piso"] for r in base]))
        antes = [abs(r["it"]["pisos"] * PISO_M - r["medida"]) for r in base]
        despues = [abs(r["it"]["pisos"] * mp - r["medida"]) for r in base]
        L += ["", "En %d edificios de 5 pisos o más, con confianza alta, cada piso mide %s m (Bogotwin usa 3)." % (len(base), num(mp, 2)),
              "  Diferencia típica hoy: %s m. Con ese valor: %s m." % (num(float(np.median(antes))), num(float(np.median(despues))))]
    if firmes:
        L += ["", "Los 20 más lejos, con confianza alta o media (Bogotwin -> medida):"]
        for r in sorted(firmes, key=lambda q: -abs(q["dif"]))[:20]:
            p = "%s pisos, " % r["it"]["pisos"] if r["it"]["pisos"] else ""
            L.append("  %s: %s -> %s m (%s%s; confianza %s)" % (nombre_de(r), num(r["dibujada"], 0), num(r["medida"], 0), p, r["causa"].lower(), r["confianza"]))
    L += ["", "CÓMO SE MIDIÓ"] + ["  " + t for t in inf["notas"]]
    if inf["alertas"]:
        L += ["", "OJO"] + ["  " + t for t in inf["alertas"]]
    L += ["", "LICENCIA",
          "  Estas alturas salen del Modelo Digital de Superficie de la EAAB-ESP (LiDAR de diciembre de 2020), CC BY-NC-SA 4.0.",
          "  No se suben al repo ni al sitio sin decidir antes cómo cumplir esa licencia.", ""]
    return "\n".join(L)


def png_gris(a):
    h, w = a.shape
    crudo = b"".join(b"\0" + a[i].tobytes() for i in range(h))

    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b"")


def fondo(mds, res):
    """Relieve sombreado del MDS a 1 m, para reconocer los edificios en el mapa local."""
    k = max(1, int(round(1 / res)))
    a = rellenar(mds[::k, ::k])
    gy, gx = np.gradient(a, k * res)
    luz = (1 + 0.7 * gx + 0.7 * gy) / np.sqrt(1 + gx ** 2 + gy ** 2) / 1.45
    return png_gris(np.clip(120 + 135 * np.clip(luz, 0, 1), 0, 255).astype(np.uint8)), k


def escribir_mapa(filas, mds, tr, res, dx, dy, inf, texto, ruta):
    png, k = fondo(mds, res)
    t2 = Affine(tr.a * k, 0, tr.c - dx, 0, tr.e * k, tr.f - dy)
    datos = []
    for r in filas:
        it = r["it"]
        pol = []
        for g, _ in it["geo"]:
            for p in g["coordinates"]:
                pol.append([[round(v, 1) for q in a[:-1] for v in ~t2 * q] for a in p])
        datos.append({"p": pol, "n": nombre_de(r), "r": r.get("ref", ""), "f": it["fuente"], "i": it["id"], "s": it["pisos"],
                      "b": round(r["dibujada"], 1), "m": None if r.get("medida") is None else round(r["medida"], 1),
                      "d": None if r.get("dif") is None else round(r["dif"], 1), "e": r["estado"], "c": r["confianza"], "q": r["causa"],
                      "x": None if r.get("tope") is None else round(r["tope"], 1), "u": enlace(r)})
    j = json.dumps({"nombre": inf["nombre"], "fecha": inf["fecha"], "w": mds[::k, ::k].shape[1], "h": mds[::k, ::k].shape[0], "ed": datos, "resumen": texto},
                   ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(PLANTILLA.replace("/*DATOS*/", j).replace("/*FONDO*/", "data:image/png;base64," + b64encode(png).decode()))


PLANTILLA = r"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Alturas de Bogotwin y del Acueducto</title>
<style>
:root{--fondo:#fff;--tinta:#191919;--tinta2:#666;--linea:#e2e2e2;--suave:#f5f5f5}
*{box-sizing:border-box}
body{margin:0;font:14px/1.45 system-ui,sans-serif;color:var(--tinta);background:var(--fondo);height:100vh;display:grid;grid-template:auto 1fr/1fr 430px}
header{grid-column:1/-1;padding:12px 16px;border-bottom:1px solid var(--linea);display:flex;flex-wrap:wrap;gap:8px 24px;align-items:center}
h1{font-size:17px;margin:0 8px 0 0}
label{white-space:nowrap}select,input[type=search]{font:inherit;padding:4px 6px;border:1px solid #bbb;border-radius:5px;background:#fff;color:inherit}
#mapa{position:relative;overflow:hidden;background:#ddd;min-height:320px}
canvas{display:block;width:100%;height:100%;cursor:grab;touch-action:none}
canvas:focus-visible,button:focus-visible,tr:focus-visible{outline:2px solid #1b64be;outline-offset:-2px}
#ley{position:absolute;left:12px;bottom:12px;background:#fffffff2;border:1px solid var(--linea);border-radius:8px;padding:8px 12px;font-size:13px}
#ley div{display:flex;align-items:center;gap:8px}#ley i{width:16px;height:12px;border-radius:2px;border:1px solid #0003}
#zoom{position:absolute;right:12px;top:12px;display:grid;gap:4px}#zoom button{width:34px;height:34px;font-size:18px;border:1px solid #bbb;border-radius:6px;background:#fff;cursor:pointer}
#ficha{position:absolute;left:12px;top:12px;width:300px;max-width:calc(100% - 70px);background:#fff;border:1px solid var(--linea);border-radius:8px;padding:12px;box-shadow:0 2px 10px #0002}
#ficha h2{font-size:15px;margin:0 0 6px}#ficha dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:0 0 8px}#ficha dt{color:var(--tinta2)}#ficha dd{margin:0;text-align:right}
#ficha p{margin:0 0 8px}
aside{border-left:1px solid var(--linea);overflow:auto;min-width:0}
table{border-collapse:collapse;width:100%;font-size:13px}th{position:sticky;top:0;background:var(--suave);text-align:left;font-weight:600}
th button{all:unset;cursor:pointer}th button:focus-visible{outline:2px solid #1b64be}
td,th{padding:6px 8px;border-bottom:1px solid var(--linea);vertical-align:top}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
tbody tr{cursor:pointer}tbody tr:hover,tr.sel{background:#e9f2fd}td small{color:var(--tinta2);display:block}
details{padding:10px 12px;border-bottom:1px solid var(--linea)}summary{cursor:pointer;font-weight:600}pre{white-space:pre-wrap;font:12.5px/1.5 ui-monospace,monospace;margin:8px 0 0}
@media(max-width:820px){body{height:auto;grid-template:auto 60vh auto/1fr}aside{border-left:0}}
</style></head><body>
<header><h1 id="t"></h1>
<label>Mostrar <select id="fe"><option value="lejos">solo los que están lejos</option><option value="dif">lejos y con algo de diferencia</option><option value="todos">todos</option><option value="sin comparar">sin comparar</option></select></label>
<label>Confianza <select id="fc"><option value="am">alta o media</option><option value="alta">solo alta</option><option value="t">cualquiera</option></select></label>
<label>Buscar <input type="search" id="q" placeholder="nombre, calle o causa"></label>
<span id="cuenta" role="status"></span></header>
<div id="mapa"><canvas id="c" tabindex="0" aria-label="Mapa de edificios. La tabla de al lado trae los mismos datos."></canvas>
<div id="ficha" hidden></div><div id="zoom"><button aria-label="Acercar">+</button><button aria-label="Alejar">−</button></div>
<div id="ley"></div></div>
<aside><details><summary>Resumen</summary><pre id="res"></pre></details>
<table><thead><tr><th><button data-k="n">Edificio</button></th><th class="n"><button data-k="b">Bogotwin</button></th><th class="n"><button data-k="m">Medida</button></th><th class="n"><button data-k="d">Diferencia</button></th></tr></thead><tbody id="tb"></tbody></table></aside>
<script>
const D=/*DATOS*/;
const $=i=>document.getElementById(i),E=D.ed,img=new Image();
const COL=[['#1b64be','Bogotwin lo dibuja mucho más bajo'],['#84b9f3','Bogotwin lo dibuja algo más bajo'],['#c9c9c9','Coincide'],['#f0a19e','Bogotwin lo dibuja algo más alto'],['#c22c2d','Bogotwin lo dibuja mucho más alto'],['#ffffff','Sin comparar']];
const tipo=e=>e.e==='sin comparar'?5:e.e==='cerca'?2:e.d>0?(e.e==='lejos'?0:1):(e.e==='lejos'?4:3);
const m=v=>v==null?'sin dato':v.toLocaleString('es-CO',{minimumFractionDigits:1,maximumFractionDigits:1})+' m';
const signo=v=>v==null?'':(v>0?'+':v<0?'−':'')+m(Math.abs(v));
$('t').textContent='Alturas: '+D.nombre;$('res').textContent=D.resumen;
$('ley').innerHTML=COL.map(c=>`<div><i style="background:${c[0]}"></i>${c[1]}</div>`).join('');
const cv=$('c'),g=cv.getContext('2d');let S=1,X=0,Y=0,sel=null,vis=[],orden={k:'abs',d:-1};
for(const e of E){const P=new Path2D();let a=1e9,b=1e9,c=-1e9,d=-1e9;for(const p of e.p)for(const r of p){for(let i=0;i<r.length;i+=2){const x=r[i],y=r[i+1];i?P.lineTo(x,y):P.moveTo(x,y);a=Math.min(a,x);b=Math.min(b,y);c=Math.max(c,x);d=Math.max(d,y)}P.closePath()}e.P=P;e.cx=(a+c)/2;e.cy=(b+d)/2;e.t=tipo(e)}
function medidas(){const r=$('mapa').getBoundingClientRect(),k=devicePixelRatio||1;cv.width=r.width*k;cv.height=r.height*k;return[r.width,r.height,k]}
let W,H,K;function ajustar(){[W,H,K]=medidas();S=Math.min(W/D.w,H/D.h);X=(W-D.w*S)/2;Y=(H-D.h*S)/2;pintar()}
let pend=0;function pintar(){if(pend)return;pend=requestAnimationFrame(()=>{pend=0;g.setTransform(K,0,0,K,0,0);g.fillStyle='#ddd';g.fillRect(0,0,W,H);g.setTransform(K*S,0,0,K*S,K*X,K*Y);g.imageSmoothingEnabled=S<3;if(img.complete)g.drawImage(img,0,0,D.w,D.h);
 for(const e of vis){g.globalAlpha=.78;g.fillStyle=COL[e.t][0];g.fill(e.P);g.globalAlpha=1;g.lineWidth=(e===sel?3:.8)/S;g.strokeStyle=e===sel?'#191919':e.t===5?'#666':'#fff';g.stroke(e.P)}
 if(sel){g.lineWidth=3/S;g.strokeStyle='#191919';g.stroke(sel.P)}})}
function filtrar(){const fe=$('fe').value,fc=$('fc').value,q=$('q').value.trim().toLowerCase();
 vis=E.filter(e=>(fe==='todos'||(fe==='dif'?(e.e==='lejos'||e.e==='algo'):e.e===fe))&&(fc==='t'||fe==='sin comparar'||(fc==='alta'?e.c==='alta':e.c==='alta'||e.c==='media'))&&(!q||(e.n+' '+e.r+' '+e.q+' '+e.i).toLowerCase().includes(q)));
 const k=orden.k,v=e=>k==='abs'?Math.abs(e.d??-1):k==='n'?e.n:(e[k]??-1e9);
 vis.sort((a,b)=>{const x=v(a),y=v(b);return orden.d*(typeof x==='string'?x.localeCompare(y,'es'):x-y)});
 $('cuenta').textContent=vis.length+' de '+E.length+' edificios';
 const tb=$('tb');tb.replaceChildren(...vis.slice(0,600).map(e=>{const tr=document.createElement('tr');tr.tabIndex=0;const td=(t,c)=>{const x=document.createElement('td');if(c)x.className=c;x.textContent=t;tr.append(x);return x};
  const a=td(e.n);const s=document.createElement('small');s.textContent=e.q+(e.c==='ninguna'?'':'. Confianza '+e.c);a.append(s);td(m(e.b),'n');td(m(e.m),'n');td(signo(e.d),'n');e.tr=tr;tr.onclick=()=>elegir(e,true);tr.onkeydown=k=>{if(k.key==='Enter')elegir(e,true)};if(e===sel)tr.className='sel';return tr}));
 if(vis.length>600){const tr=document.createElement('tr'),t=document.createElement('td');t.colSpan=4;t.textContent='La tabla muestra los primeros 600. El archivo alturas.csv trae todos.';tr.append(t);tb.append(tr)}
 pintar()}
function elegir(e,ir){if(sel&&sel.tr)sel.tr.className='';sel=e;const f=$('ficha');f.hidden=!e;if(e){if(e.tr){e.tr.className='sel';if(!ir)e.tr.scrollIntoView({block:'nearest'})}
 f.replaceChildren();const h=document.createElement('h2');h.textContent=e.n;const dl=document.createElement('dl');for(const[a,b]of[['En Bogotwin',m(e.b)],['Medida en 2020',m(e.m)],['Diferencia',signo(e.d)||'sin dato'],['Punto más alto',m(e.x)],['Pisos en Catastro',e.s??'no aplica'],['Confianza',e.c],['Fuente',e.f],['Cerca de',e.r||'sin dato']]){const x=document.createElement('dt'),y=document.createElement('dd');x.textContent=a;y.textContent=b;dl.append(x,y)}
 const p=document.createElement('p');p.textContent=e.q+'.';const a=document.createElement('a');a.href=e.u;a.target='_blank';a.rel='noreferrer';a.textContent='Ver en Bogotwin';f.append(h,dl,p,a);
 if(ir){S=Math.max(S,3);X=W/2-e.cx*S;Y=H/2-e.cy*S}}pintar()}
function acercar(f,x=W/2,y=H/2){const n=Math.min(40,Math.max(.2,S*f));X=x-(x-X)*n/S;Y=y-(y-Y)*n/S;S=n;pintar()}
cv.addEventListener('wheel',e=>{e.preventDefault();acercar(Math.exp(-e.deltaY*.0015),e.offsetX,e.offsetY)},{passive:false});
const dedos=new Map();let movio=0;cv.onpointerdown=e=>{cv.setPointerCapture(e.pointerId);dedos.set(e.pointerId,[e.offsetX,e.offsetY]);if(dedos.size===1)movio=0};
cv.onpointermove=e=>{const a=dedos.get(e.pointerId);if(!a)return;const b=[e.offsetX,e.offsetY];if(dedos.size===1){X+=b[0]-a[0];Y+=b[1]-a[1]}else{const o=[...dedos].find(d=>d[0]!==e.pointerId)[1];acercar(Math.hypot(b[0]-o[0],b[1]-o[1])/Math.max(1,Math.hypot(a[0]-o[0],a[1]-o[1])),o[0],o[1])}movio+=Math.abs(b[0]-a[0])+Math.abs(b[1]-a[1]);dedos.set(e.pointerId,b);pintar()};
cv.onpointerup=cv.onpointercancel=e=>{const uno=dedos.size===1;dedos.delete(e.pointerId);if(e.type==='pointerup'&&uno&&movio<5){g.setTransform(1,0,0,1,0,0);const x=(e.offsetX-X)/S,y=(e.offsetY-Y)/S;let k=null;for(const v of vis)if(g.isPointInPath(v.P,x,y)&&(!k||v.b>k.b))k=v;elegir(k,false)}};
cv.onkeydown=e=>{const k={ArrowLeft:[60,0],ArrowRight:[-60,0],ArrowUp:[0,60],ArrowDown:[0,-60]}[e.key];if(k){X+=k[0];Y+=k[1];pintar();e.preventDefault()}else if(e.key==='+')acercar(1.4);else if(e.key==='-')acercar(1/1.4);else if(e.key==='Escape')elegir(null)};
const[zm,zn]=$('zoom').children;zm.onclick=()=>acercar(1.5);zn.onclick=()=>acercar(1/1.5);
for(const i of['fe','fc'])$(i).onchange=filtrar;$('q').oninput=filtrar;
document.querySelectorAll('th button').forEach(b=>b.onclick=()=>{const k=b.dataset.k;orden={k,d:orden.k===k?-orden.d:k==='n'?1:-1};filtrar()});
img.onload=pintar;img.src='/*FONDO*/';addEventListener('resize',()=>{[W,H,K]=medidas();pintar()});ajustar();filtrar();
</script></body></html>
"""


# ---------------------------------------------------------------- todo junto

def main(argv=None):
    ap = argparse.ArgumentParser(description="Compara alturas de Bogotwin con el MDS del Acueducto. Solo lee el MDS.")
    ap.add_argument("--mds", action="append", help="carpeta con los .tif (se puede repetir). Sin esto, busca en /Volumes")
    ap.add_argument("--bbox", default=",".join(map(str, BBOX)), help="oeste,sur,este,norte en grados")
    ap.add_argument("--nombre", default="Centro Internacional")
    ap.add_argument("--salida", default=os.path.join(os.path.expanduser("~"), "Bogotwin-alturas"))
    ap.add_argument("--mdt", help="ráster de terreno propio, en vez del servicio de Catastro")
    ap.add_argument("--sin-mdt", action="store_true", help="saca el suelo del propio MDS")
    ap.add_argument("--no-abrir", action="store_true", help="no abre el mapa al terminar")
    a = ap.parse_args(argv)
    try:
        bbox = tuple(float(v) for v in a.bbox.split(","))
        assert len(bbox) == 4 and -75 < bbox[0] < bbox[2] < -73 and 3 < bbox[1] < bbox[3] < 6
    except (ValueError, AssertionError):
        salir("el --bbox debe ser oeste,sur,este,norte, por ejemplo " + ",".join(map(str, BBOX)))
    alertas, notas = [], []

    decir("1 de 5. Buscando el modelo del Acueducto (solo lectura)")
    if a.mds:
        raices = [os.path.realpath(os.path.expanduser(r)) for r in a.mds]
    else:
        raices = [os.path.join("/Volumes", v) for v in sorted(os.listdir("/Volumes"))] if os.path.isdir("/Volumes") else []
        raices = [r for r in raices if os.path.realpath(r) != "/" and os.path.isdir(r) and not os.path.basename(r).startswith(".")]
    for r in raices:
        if not os.path.isdir(r):
            salir("no existe la carpeta " + r)
        try:
            os.listdir(r)
        except PermissionError:
            salir("macOS no dejó leer %s. En Ajustes, Privacidad y seguridad, Archivos y carpetas, permite los discos externos para la app donde corres esto." % r)
    salida0 = os.path.realpath(os.path.expanduser(a.salida))
    if a.mds and any(salida0 == r or salida0.startswith(r + os.sep) for r in raices):
        salir("la carpeta de salida está dentro de la del modelo. Elige otra con --salida.")
    tifs = buscar_mds(raices)
    if not tifs:
        salir("no encontré archivos .tif. Conecta el disco, o di la carpeta con --mds \"/Volumes/TuDisco/carpeta\".")
    teselas, inv = elegir_teselas(tifs, bbox)
    if not teselas:
        salir("encontré %d .tif, pero ninguno cubre el sector." % len(tifs))
    decir("  %d .tif del modelo, %d cubren el sector" % (inv["mds_leidas"], len(teselas)))
    for n, e in inv["danadas"]:
        alertas.append("No se pudo abrir %s: %s" % (n, e))
    if any(t["crs_supuesto"] for t in teselas):
        alertas.append("Hay archivos sin sistema de coordenadas; se usó el de la carta (MAGNA-SIRGAS Ciudad Bogotá).")
    mds, tr, crs, res = armar(teselas, bbox)
    falta = float(np.isnan(mds).mean())
    if falta > 0.98:
        salir("los valores no parecen metros sobre el nivel del mar. El script no sabe leer este modelo.")
    if falta > 0.05:
        alertas.append("El modelo no tiene dato en el %d %% del recuadro." % round(100 * falta))

    marca = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    corto = "".join(c if c.isalnum() else "-" for c in a.nombre.lower())
    sal, datos = os.path.join(salida0, corto + "-" + marca), os.path.join(salida0, "datos-publicos")
    os.makedirs(sal)
    os.makedirs(datos, exist_ok=True)

    decir("2 de 5. Bajando lo que dibuja Bogotwin (64 MB la primera vez)")
    for n, s in TESELAS.items():
        if not bajar(RELEASE + n, os.path.join(datos, n), s):
            salir("no bajó " + n + ". Revisa el internet y vuelve a correrlo.")
    for n, u in (("hitos.json", "hitos/catalogo.json"), ("calles.json", "datos/calles.json")):
        if not bajar(CRUDO + u, os.path.join(datos, n)):
            if n == "hitos.json":
                salir("no bajó la lista de hitos.")
    items, hitos = leer_bogotwin(datos, bbox)
    a_metros(items, crs)

    decir("3 de 5. Buscando el suelo")
    tr_mdt, ruta_mdt = None, a.mdt
    if not a.mdt and not a.sin_mdt:
        clave = hashlib.sha256(repr(bbox).encode()).hexdigest()[:8]
        ruta_mdt = os.path.join(datos, "mdt2025-%s.tif" % clave)
        tr_mdt = bajar_mdt(bbox, ruta_mdt)
        if tr_mdt is None:
            ruta_mdt = None
    quien0, _ = pintar(items, tr, mds.shape)
    propio = suelo_del_mds(mds, quien0 > 0, res)
    con_mdt = False
    suelo, desv, desfase = propio, 0.5, None
    if ruta_mdt:
        t = leer_mdt(ruta_mdt, tr_mdt, tr, crs, mds.shape)
        hueco = float(np.isnan(t).mean())
        d = (mds - t)[~dilatar(quien0 > 0, 3)]
        d = d[~np.isnan(d) & (np.abs(d) < 12)]
        if hueco < 0.5 and d.size > 2000:
            h, b = np.histogram(d, bins=np.arange(-12, 12.05, 0.1))
            moda = b[int(np.argmax(np.convolve(h, np.ones(5), "same")))] + 0.05
            cerca = d[np.abs(d - moda) < 1]
            desfase = float(np.median(cerca))
            desv = float(1.4826 * np.median(np.abs(cerca - desfase)))
            suelo, con_mdt = t + desfase, True
            suelo = np.where(np.isnan(suelo), propio, suelo)
            notas.append("Suelo: MDT 2025 de la SDP y la UAECD (CC BY 4.0). En calles y plazas, el modelo de 2020 queda a %s m de él; se corrigió." % num(desfase, 2))
            notas.append("Dispersión en ese suelo abierto: %s m." % num(desv, 2))
            if hueco > 0.02:
                alertas.append("El MDT tiene huecos en el %d %% del recuadro; ahí el suelo salió del modelo de 2020." % round(100 * hueco))
            if abs(desfase) > 2:
                alertas.append("La diferencia entre los dos modelos en el suelo pasa de 2 m: pueden usar referencias de altura distintas.")
        else:
            alertas.append("El MDT no sirvió para este recuadro; se usó el suelo del propio modelo.")
    if not con_mdt:
        notas.append("Suelo: lo más bajo del propio modelo de 2020 alrededor de cada edificio. Menos preciso, por eso ninguna confianza es alta.")

    decir("4 de 5. Midiendo")
    dx, dy, calce = corrimiento(quien0 > 0, mds - suelo, res)
    if math.hypot(dx, dy) < 0.75:
        dx = dy = 0.0
    if math.hypot(dx, dy) > 6 or calce < 0.25:
        alertas.append("Las huellas calzan mal con el modelo (corrimiento de %s m, calce de %s sobre 1). Mira el mapa antes de creerle a la tabla: puede ser el sistema de coordenadas." % (num(math.hypot(dx, dy)), num(calce, 2)))
    m = (MARGEN + 40) / 111000
    arboles = leer_arboles(datos, (bbox[0] - m, bbox[1] - m, bbox[2] + m, bbox[3] + m), crs)
    filas = medir(items, mds, suelo, con_mdt, tr, crs, res, bbox, desv, arboles, dx, dy)
    referencias(filas, datos)
    peso = {"lejos": 0, "algo": 1, "cerca": 2, "sin comparar": 3}
    filas.sort(key=lambda r: (peso[r["estado"]], -abs(r.get("dif") or 0)))

    t0 = teselas[0]
    notas[:0] = ["Modelo: %d cuadros de %s m por píxel, tipo %s, sistema %s%s." % (
        len(teselas), num(t0["res"], 2), t0["tipo"], (t0["crs"].to_string() if len(t0["crs"].to_string()) < 60 else (t0["crs"].to_dict().get("proj", "") + " propio del archivo")),
        " (supuesto)" if t0["crs_supuesto"] else ""),
        "Fecha del vuelo: diciembre de 2020, según la carta de entrega de la EAAB-ESP. Lo construido o demolido después sale distinto sin ser error."]
    fechas = sorted({v for t in teselas for q, v in t["tags"].items() if "DATE" in q.upper()})
    if fechas:
        notas.append("Fechas que traen los archivos por dentro: " + ", ".join(fechas[:4]) + ".")
    notas.append("Huellas movidas %s m al oriente y %s m al norte para calzar con el modelo (calce %s sobre 1)." % (num(dx), num(dy), num(calce, 2)))
    notas.append("Altura de Bogotwin: pisos de Catastro por 3 m, o el alto de OpenStreetMap donde el visor lo usa.")
    if hitos:
        notas.append("No entran los hitos modelados a mano: " + ", ".join(hitos) + ".")
    inf = {"nombre": a.nombre, "fecha": datetime.date.today().isoformat(), "notas": notas, "alertas": alertas}

    decir("5 de 5. Escribiendo los resultados")
    texto = resumen(filas, inf)
    with open(os.path.join(sal, "resumen.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    escribir_csv(filas, os.path.join(sal, "alturas.csv"))
    escribir_mapa(filas, mds, tr, res, dx, dy, inf, texto, os.path.join(sal, "mapa.html"))
    decir("\n" + texto + "\nTodo quedó en: " + sal)
    if sys.platform == "darwin" and not a.no_abrir:
        subprocess.run(["open", os.path.join(sal, "mapa.html")])
    return filas, inf, sal


if __name__ == "__main__":
    main()
