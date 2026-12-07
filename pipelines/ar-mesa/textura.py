#!/usr/bin/env python3
"""Terreno, ortoimagen y texturas de la maqueta de «Bogotwin en tu mesa».

Lo llama generar.mjs; no se corre solo. Tres pasos, cada uno lee un JSON de trabajo que deja
generar.mjs en pipelines/ar-mesa/trabajo/<zona>/ y escribe su salida al lado:

  textura.py terreno <carpeta>   rejilla de alturas de la caja (MDT 2025 a 10 m si los exportes
                                 locales la cubren sin huecos; si no, el mosaico de 1" ~ 30 m)
  textura.py orto <carpeta>      mosaico de la ortoimagen IDECA 2025 recortado a la caja
                                 (cerros z16 ampliado debajo, urbana z17 o z18 encima)
  textura.py atlas <carpeta>     una textura JPEG por momento: el piso con la sombra horneada
                                 arriba y la franja de papel con el rótulo abajo

Pillow y numpy, como el resto de mapa-base. Las teselas de la orto se leen con la herramienta
`pmtiles` (pmtiles tile archivo z x y), la misma que usó el experto en datos para medir.
"""
import io
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
RAD = math.pi / 180

PAPEL = (239, 233, 222)       # #efe9de
TINTA = (29, 29, 27)          # #1d1d1b
VACIO = (200, 200, 190)       # donde no hay foto (se cuenta y se dice)


def leer_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def escribir_json(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")


# ── Terreno ────────────────────────────────────────────────────────────────

def geotiff(ruta):
    im = Image.open(ruta)
    escala = im.tag_v2.get(33550)
    punto = im.tag_v2.get(33922)
    a = np.asarray(im, dtype=np.float32)
    return {"lon0": punto[3], "lat0": punto[4], "dlon": escala[0], "dlat": escala[1], "a": a, "ruta": str(ruta)}


def bilineal(a, cf, ff):
    nf, nc = a.shape
    c0 = np.clip(np.floor(cf).astype(int), 0, nc - 2)
    f0 = np.clip(np.floor(ff).astype(int), 0, nf - 2)
    dc = np.clip(cf - c0, 0, 1)
    df = np.clip(ff - f0, 0, 1)
    return (a[f0, c0] * (1 - dc) * (1 - df) + a[f0, c0 + 1] * dc * (1 - df)
            + a[f0 + 1, c0] * (1 - dc) * df + a[f0 + 1, c0 + 1] * dc * df)


def terreno(carpeta):
    t = leer_json(carpeta / "terreno-trabajo.json")
    lons = np.array(t["lons"])[None, :]
    lats = np.array(t["lats"])[:, None]
    lons, lats = np.broadcast_arrays(lons, lats)
    elegido = None
    for ruta in t["mdt10"]:
        g = geotiff(ruta)
        cf = (lons - g["lon0"]) / g["dlon"]
        ff = (g["lat0"] - lats) / g["dlat"]
        nf, nc = g["a"].shape
        if cf.min() < 0 or ff.min() < 0 or cf.max() > nc - 1 or ff.max() > nf - 1:
            continue
        # Los cuatro vecinos de cada nodo tienen que tener dato: un hueco no se interpola.
        c0, f0 = np.floor(cf).astype(int), np.floor(ff).astype(int)
        vec = np.stack([g["a"][f0, c0], g["a"][f0, c0 + 1], g["a"][f0 + 1, c0], g["a"][f0 + 1, c0 + 1]])
        malos = ~np.isfinite(vec) | (vec < -1000) | (vec > 9000)
        if malos.any():
            print(f"terreno: {Path(ruta).name} cubre la caja pero con {int(malos.any(axis=0).sum())} nodos sin dato", file=sys.stderr)
            continue
        elegido = {"h": bilineal(g["a"], cf, ff), "fuente": "MDT 2025 SDP y UAECD, exporte local a 1/3 de segundo de arco (unos 10 m)",
                   "archivo": Path(ruta).name, "paso_fuente_m": 10}
        break
    if elegido is None:
        buf = Path(t["mosaico"]).read_bytes()
        hl = int.from_bytes(buf[8:10], "little")
        cab = buf[10:10 + hl].decode()
        m = leer_json(t["mosaico_json"])["rejilla"]
        a = np.frombuffer(buf[10 + hl:], dtype="<f4").reshape(m["nfil"], m["ncol"])
        cf = (lons - m["lon_min_centro"]) / m["paso_grados"]
        ff = (m["lat_max_centro"] - lats) / m["paso_grados"]
        elegido = {"h": bilineal(a, cf, ff), "fuente": "mosaico de terreno de Bogotwin a 1 segundo de arco (unos 30 m): MDT 2025 SDP y UAECD en el Distrito; fuera del Distrito, Copernicus DEM GLO-30",
                   "archivo": Path(t["mosaico"]).name, "paso_fuente_m": 30, "cabecera": cab[:60]}
    h = elegido.pop("h").astype("<f4")
    (carpeta / "terreno.bin").write_bytes(h.tobytes())
    elegido.update({"nx": int(h.shape[1]), "ny": int(h.shape[0]), "min": float(h.min()), "max": float(h.max())})
    escribir_json(carpeta / "terreno.json", elegido)
    print(f"terreno: {elegido['archivo']} · {h.shape[1]} × {h.shape[0]} nodos · {h.min():.1f} a {h.max():.1f} m")


# ── Ortoimagen ─────────────────────────────────────────────────────────────

def tesela_xy(lon, lat, z):
    n = 2 ** z
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(lat * RAD) + 1 / math.cos(lat * RAD)) / math.pi) / 2 * n


def tesela(archivo, z, x, y):
    r = subprocess.run(["pmtiles", "tile", archivo, str(z), str(x), str(y)], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return Image.open(io.BytesIO(r.stdout)).convert("RGBA")


def orto(carpeta):
    t = leer_json(carpeta / "orto-trabajo.json")
    W, S, E, N = t["caja"]
    z = t["zoom"]
    x0, y0 = tesela_xy(W, N, z)
    x1, y1 = tesela_xy(E, S, z)
    X0, Y0, X1, Y1 = int(x0), int(y0), int(x1), int(y1)
    lienzo = Image.new("RGBA", ((X1 - X0 + 1) * 256, (Y1 - Y0 + 1) * 256), VACIO + (255,))
    usadas = {"cerros": 0, "urbana": 0}
    # Cerros: solo existe hasta z16; se amplía debajo de la urbana.
    zc = min(z, t["zoom_max_cerros"])
    f = 2 ** (z - zc)
    for xc in range(X0 // f, X1 // f + 1):
        for yc in range(Y0 // f, Y1 // f + 1):
            im = tesela(t["cerros"], zc, xc, yc)
            if im is None:
                continue
            usadas["cerros"] += 1
            im = im.resize((256 * f, 256 * f), Image.LANCZOS)
            lienzo.alpha_composite(im, ((xc * f - X0) * 256, (yc * f - Y0) * 256))
    for x in range(X0, X1 + 1):
        for y in range(Y0, Y1 + 1):
            im = tesela(t["urbana"], z, x, y)
            if im is None:
                continue
            usadas["urbana"] += 1
            lienzo.alpha_composite(im, ((x - X0) * 256, (y - Y0) * 256))
    caja = (round((x0 - X0) * 256), round((y0 - Y0) * 256), round((x1 - X0) * 256), round((y1 - Y0) * 256))
    im = lienzo.crop(caja).convert("RGB")
    nativo = im.size
    ancho, alto = t["salida_px"]
    im = im.resize((ancho, alto), Image.LANCZOS)
    a = np.asarray(im).astype(int)
    vacio = float((np.abs(a - np.array(VACIO)).sum(axis=2) < 3).mean())
    im.save(carpeta / "orto.png")
    info = {"zoom": z, "teselas": usadas, "px_nativo": list(nativo), "px": [ancho, alto], "sin_foto": round(vacio, 5)}
    escribir_json(carpeta / "orto.json", info)
    print(f"orto: z{z} · {usadas} · nativo {nativo} · {ancho} × {alto} · sin foto {vacio:.2%}")


# ── Atlas: piso con sombra + franja de papel ──────────────────────────────

def fuente(ruta, px):
    return ImageFont.truetype(ruta, px)


def dibujar_franja(t, ancho, alto, lineas):
    """Franja de papel con el rótulo, en el tamaño de la cara sur del zócalo."""
    im = Image.new("RGB", (ancho, alto), PAPEL)
    d = ImageDraw.Draw(im)
    margen = round(alto * 0.14)
    tam = round((alto - 2 * margen) / len(lineas) * 0.78)
    # Se achica hasta que la línea más larga quepa.
    while tam > 8:
        f = fuente(t["fuente"], tam)
        if max(d.textlength(l.replace("↑", "M"), font=f) for l in lineas) <= ancho - 2 * margen:
            break
        tam -= 1
    f = fuente(t["fuente"], tam)
    paso = (alto - 2 * margen) / len(lineas)
    for i, l in enumerate(lineas):
        y = margen + paso * i + (paso - tam) / 2 - tam * 0.12
        # La flecha «↑» no está en Noto Sans: se dibuja (y ocupa el ancho de una «M»).
        x = margen
        for k, trozo in enumerate(l.split("↑")):
            if k:
                w = d.textlength("M", font=f)
                cx, y0, y1 = x + w / 2, y + tam * 0.22, y + tam * 1.02
                d.polygon([(cx, y0), (cx + w * 0.32, y0 + tam * 0.36), (cx + w * 0.1, y0 + tam * 0.36), (cx + w * 0.1, y1),
                           (cx - w * 0.1, y1), (cx - w * 0.1, y0 + tam * 0.36), (cx - w * 0.32, y0 + tam * 0.36)], fill=TINTA)
                x += w
            d.text((x, y), trozo, font=f, fill=TINTA)
            x += d.textlength(trozo, font=f)
    return im, tam


def dibujar_norte_escala(im, t):
    """Flecha N y escala gráfica (100 m, o la de la zona) en la esquina suroeste del piso, sobre un recuadro de papel."""
    d = ImageDraw.Draw(im)
    pxm = t["px_por_m"]                  # píxeles de textura por metro real
    barra_m = t.get("barra_m", 100)
    barra = barra_m * pxm
    lado = max(48, round(barra * 1.25))
    f = fuente(t["fuente"], max(12, round(lado * 0.2)))
    x0, y1 = round(im.width * 0.012), round(im.height * (1 - 0.018))
    alto = round(lado * 1.55)
    d.rectangle([x0, y1 - alto, x0 + lado, y1], fill=PAPEL, outline=TINTA, width=max(1, lado // 40))
    cx = x0 + lado / 2
    # flecha al norte (arriba de la textura)
    top, base = y1 - alto + lado * 0.32, y1 - alto + lado * 0.92
    d.polygon([(cx, top), (cx + lado * 0.16, base), (cx, base - lado * 0.14), (cx - lado * 0.16, base)], fill=TINTA)
    d.text((cx, top - lado * 0.04), "N", font=f, fill=TINTA, anchor="md")
    # barra de 100 m
    yb = y1 - lado * 0.36
    xa = cx - barra / 2
    d.rectangle([xa, yb, xa + barra, yb + max(2, lado * 0.06)], fill=TINTA)
    etiqueta = f"{barra_m / 1000:g} km" if barra_m >= 1000 else f"{barra_m:g} m"
    d.text((cx, yb + lado * 0.1), etiqueta, font=f, fill=TINTA, anchor="ma")


def poligonos_sombra(t, ancho, alto):
    """Máscara 0..255 de la sombra de las construcciones (polígonos ya en píxeles de textura)."""
    m = Image.new("L", (ancho, alto), 0)
    d = ImageDraw.Draw(m)
    for p in t["poligonos"]:
        if len(p) >= 6:
            d.polygon(list(zip(p[0::2], p[1::2])), fill=255)
    return np.asarray(m).astype(np.float32) / 255


def cerros(t, ancho, alto):
    """Sombra de los cerros (0..1) en cada píxel: la rejilla de nodos con interpolación lineal."""
    g = np.array(t["cerros"]["valores"], dtype=np.float32).reshape(t["cerros"]["ny"], t["cerros"]["nx"])
    im = Image.fromarray((g * 255).astype(np.uint8), "L").resize((ancho, alto), Image.BILINEAR)
    return np.asarray(im).astype(np.float32) / 255


def atlas(carpeta):
    t = leer_json(carpeta / "atlas-trabajo.json")
    piso = Image.open(carpeta / "orto.png").convert("RGB")
    ancho, alto_piso = piso.size
    alto_franja = t["franja_px"]
    alto_total = alto_piso + alto_franja + t["papel_px"]
    salidas = {}
    for trabajo in t["atlas"]:
        base = np.asarray(piso).astype(np.float32)
        sombra = None
        if trabajo.get("sombras"):
            s = leer_json(carpeta / trabajo["sombras"])
            edif = poligonos_sombra(s, ancho, alto_piso)
            cer = cerros(s, ancho, alto_piso)
            sombra = np.maximum(edif, cer)
            base = base * (1 - t["oscuridad"] * sombra[:, :, None])
        im = Image.new("RGB", (ancho, alto_total), PAPEL)
        pi = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")
        dibujar_norte_escala(pi, t)
        im.paste(pi, (0, 0))
        franja, tam = dibujar_franja(t, ancho, alto_franja, trabajo["rotulo"])
        im.paste(franja, (0, alto_piso))
        im.save(carpeta / trabajo["salida"], "JPEG", quality=t["calidad"], optimize=True, progressive=False)
        info = {"bytes": (carpeta / trabajo["salida"]).stat().st_size, "px": [ancho, alto_total], "rotulo_dibujado": trabajo["rotulo"],
                "letra_px": tam}
        if sombra is not None:
            info["fraccion_sombra"] = round(float((sombra >= 0.5).mean()), 4)
            info["fraccion_sombra_cerros"] = round(float((cer >= 0.5).mean()), 4)
        salidas[trabajo["salida"]] = info
        print(f"atlas: {trabajo['salida']} · {info['bytes']} B")
    escribir_json(carpeta / "atlas.json", salidas)


if __name__ == "__main__":
    paso, carpeta = sys.argv[1], Path(sys.argv[2])
    {"terreno": terreno, "orto": orto, "atlas": atlas}[paso](carpeta)
