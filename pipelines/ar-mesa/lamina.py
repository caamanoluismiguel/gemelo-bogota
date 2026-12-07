#!/usr/bin/env python3
"""Lámina 2D de una localidad (panel/ar/SINTESIS-LOCALIDADES.md §5.4): las huellas originales de CONST.gpkg
en gris y las piezas generalizadas encima como contorno (azul: bloque por manzana; rojo: una por una;
gris: torre de afuera), para ver la generalización sin el 3D.

Uso: lamina.py <carpeta trabajo/<id>> <centro_lon> <centro_lat> <escala> <ancho_m> <alto_m> <salida_prefijo>

Escribe <prefijo>-general.png (la localidad entera a 4 px por mm de mesa) y tres recortes de 50 × 35 mm a
20 px por mm (<prefijo>-detalle-1.png …): el más denso en piezas, el de la torre más alta y el centro.
La lámina entera a 20 px por mm pasaría de 200 millones de píxeles en Kennedy; los recortes muestran lo
mismo a esa resolución.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
R, RAD = 6378137, math.pi / 180


def leer(p):
    for l in Path(p).read_text(encoding="utf-8").splitlines():
        l = l.strip().lstrip("\x1e")
        if l:
            yield json.loads(l)


def main():
    carpeta = Path(sys.argv[1])
    lon0, lat0, escala, W, H = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
    pref = sys.argv[7]
    kx, ky = R * RAD * math.cos(lat0 * RAD), R * RAD
    aM = lambda c: ((c[0] - lon0) * kx, (c[1] - lat0) * ky)
    orig = [(f["properties"], [[aM(c) for c in r] for r in (f["geometry"]["coordinates"])]) for f in leer(carpeta / "originales.geojsonseq")]
    piezas = [(f["properties"], [[aM(c) for c in r] for r in (f["geometry"]["coordinates"])]) for f in leer(carpeta / "piezas.geojsonseq")]

    def dibujar(x0, n1, ancho_m, alto_m, pxmm, salida):
        pxm = pxmm * 1000 / escala
        im = Image.new("RGB", (round(ancho_m * pxm), round(alto_m * pxm)), (250, 248, 243))
        d = ImageDraw.Draw(im)
        P = lambda q: ((q[0] - x0) * pxm, (n1 - q[1]) * pxm)
        dentro = lambda anillo: any(x0 - 50 <= q[0] <= x0 + ancho_m + 50 and n1 - alto_m - 50 <= q[1] <= n1 + 50 for q in anillo)
        for pr, rs in orig:
            if dentro(rs[0]):
                d.polygon([P(q) for q in rs[0]], fill=(196, 192, 184) if pr.get("dentro") else (222, 219, 212))
        w = max(1, round(pxmm / 8))
        for pr, rs in piezas:
            if not dentro(rs[0]):
                continue
            color = (120, 120, 120) if pr.get("afuera") else (47, 79, 115) if pr.get("tipo") == "bloque" else (166, 74, 52)
            for r in rs:
                d.polygon([P(q) for q in r], outline=color, width=w)
        # escala gráfica de 1 cm de mesa
        d.rectangle([10, im.height - 20, 10 + 10 * pxmm, im.height - 14], fill=(25, 25, 25))
        d.text((10, im.height - 40), f"1 cm de mesa = {escala / 100:g} m", fill=(25, 25, 25))
        im.save(salida, optimize=True)
        return salida

    dibujar(-W / 2, H / 2, W, H, 4, f"{pref}-general.png")
    # recortes de 50 × 35 mm a 20 px por mm
    rw, rh = 0.050 * escala, 0.035 * escala
    celdas = {}
    for pr, rs in piezas:
        if pr.get("afuera"):
            continue
        x, n = rs[0][0]
        celdas[(math.floor(x / rw), math.floor(n / rh))] = celdas.get((math.floor(x / rw), math.floor(n / rh)), 0) + 1
    densa = max(celdas, key=celdas.get)
    alta = max((p for p in piezas if not p[0].get("afuera")), key=lambda p: p[0]["pisos"])
    ax = sum(q[0] for q in alta[1][0]) / len(alta[1][0]); an = sum(q[1] for q in alta[1][0]) / len(alta[1][0])
    centros = [((densa[0] + 0.5) * rw, (densa[1] + 0.5) * rh), (ax, an), (0, 0)]
    for i, (cx, cn) in enumerate(centros, 1):
        dibujar(cx - rw / 2, cn + rh / 2, rw, rh, 20, f"{pref}-detalle-{i}.png")
    print(json.dumps({"general": f"{pref}-general.png", "detalles": [f"{pref}-detalle-{i}.png" for i in (1, 2, 3)], "piezas": len(piezas), "originales": len(orig)}))


if __name__ == "__main__":
    main()
