#!/usr/bin/env python3
"""Recorridos (shapes) de las rutas troncales y duales de TransMilenio, para los buses en movimiento.

Del GTFS estático toma la forma de cada ruta troncal (agencia 1) y dual (agencia 6), la
simplifica a 5 m y la escribe en un binario chico que usan los dos lados del vivo:

  * el Durable Object BusesVivo del Worker, que pega cada bus a su recorrido y entrega
    cuántos metros lleva sobre él;
  * el visor (site/buses-vivo.js), que convierte esos metros otra vez en un punto del mapa.

Los dos tienen que leer exactamente la misma geometría, porque un metro solo vale sobre esa
línea. Por eso el nombre del binario lleva su versión: los 8 primeros caracteres del sha256
del propio binario. Si cambian las formas o qué rutas entran, cambia la versión; si no cambia
nada, la corrida no escribe nada.

Salida (en --salida):
  tm-shapes-<version>.bin   las formas (formato abajo)
  tm-shapes.json            índice: versión, ruta → forma, licencia, fuente y fecha

Formato del binario (little-endian), versión de formato 1:
  0   4 B   «TMS1»
  4   u16   n, número de formas
  6   u16   tolerancia de la simplificación en decímetros (50 = 5 m)
  8   n×u32 puntos de cada forma
  …   n×u8  tipo de cada forma: 1 troncal, 2 dual
  …   relleno con ceros hasta múltiplo de 4
  …   por cada punto, dos i32: lon y lat en cienmilésimas de grado (1e-5), como diferencia con
      el punto anterior (el primero de todos, con 0). Las formas van una tras otra.
  …   u16   r, número de rutas; luego por cada ruta, en orden de route_id:
            u16 forma, u8 largo + route_id en UTF-8, u8 largo + nombre corto en UTF-8
      La respuesta del Worker nombra cada bus por su índice de ruta en esta lista: así el
      visor dice «Ruta B10» con el mismo binario, sin otro archivo.

Metros sobre la forma: x = lon·KX, y = lat·KY con LAT0 = 4,65 (KX = 111 320·cos LAT0,
KY = 110 574), sumando la distancia recta entre puntos. El Worker y el visor usan la misma cuenta.

Licencia: CC BY-SA 4.0, como el GTFS de TransMilenio S.A. Solo biblioteca estándar. Sin claves.

Uso:
    python3 -I pipelines/tm-buses/tm_shapes.py --salida _site/tm                  (repo vivo: baja el GTFS si hay uno nuevo)
    python3 -I pipelines/tm-buses/tm_shapes.py --zip GTFS.zip --salida site/datos/transporte
    python3 -I pipelines/tm-buses/tm_shapes.py --zip GTFS.zip --sin-red --salida /tmp/x  (pruebas)
"""

from __future__ import annotations

import argparse
import hashlib
import math
import re
import struct
import sys
import tempfile
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "vivo"))
sys.path.insert(0, str(AQUI.parent / "frecuencia"))
import comun  # noqa: E402
import frecuencia as F  # noqa: E402

ESQUEMA = "bogotwin/tm-shapes/1"
MAGIA = b"TMS1"
AGENCIAS = {"1": 1, "6": 2}          # agency_id → tipo: 1 troncal, 2 dual
NOMBRE_TIPO = {1: "troncal", 2: "dual"}
TOLERANCIA_M = 5.0
LAT0 = 4.65
KX = 111320.0 * math.cos(math.radians(LAT0))
KY = 110574.0


def _orden(s: str):
    """Ids numéricos en orden de número; los demás, después, en orden de texto."""
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def _dp(pts: list[tuple[float, float]], tol: float) -> list[tuple[float, float]]:
    """Douglas-Peucker en metros sobre (lon, lat), sin recursión. Distancia al segmento."""
    if len(pts) < 3:
        return pts
    m = [(lon * KX, lat * KY) for lon, lat in pts]
    guardar = [False] * len(pts)
    guardar[0] = guardar[-1] = True
    pila = [(0, len(pts) - 1)]
    while pila:
        i, j = pila.pop()
        (ax, ay), (bx, by) = m[i], m[j]
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        k, dmax = -1, 0.0
        for q in range(i + 1, j):
            px, py = m[q]
            u = ((px - ax) * dx + (py - ay) * dy) / ll if ll else 0.0
            u = 0.0 if u < 0 else 1.0 if u > 1 else u
            d = math.hypot(px - ax - u * dx, py - ay - u * dy)
            if d > dmax:
                k, dmax = q, d
        if dmax > tol and k > 0:
            guardar[k] = True
            pila += [(i, k), (k, j)]
    return [p for p, g in zip(pts, guardar) if g]


def calcular(ruta_zip: Path, tol: float = TOLERANCIA_M) -> dict:
    """Lee el GTFS y arma las formas troncales y duales ya simplificadas y cuantizadas."""
    with zipfile.ZipFile(ruta_zip) as z:
        agencia, corto, otras = {}, {}, []
        for r in F.leer_csv(z, "routes.txt"):
            rid = r["route_id"]
            if r.get("agency_id") in AGENCIAS:
                agencia[rid] = AGENCIAS[r["agency_id"]]
                corto[rid] = (r.get("route_short_name") or "").strip()
            else:
                otras.append(rid)
        formas_de_ruta: dict[str, set] = {}
        for r in F.leer_csv(z, "trips.txt"):
            rid = r["route_id"]
            if rid in agencia and r.get("shape_id"):
                formas_de_ruta.setdefault(rid, set()).add(r["shape_id"])
        queridas = {s for ss in formas_de_ruta.values() for s in ss}
        crudas: dict[str, list] = {}
        h = hashlib.sha256()
        with z.open("shapes.txt") as f:
            for bloque in iter(lambda: f.read(1 << 20), b""):
                h.update(bloque)
        for r in F.leer_csv(z, "shapes.txt"):
            sid = r["shape_id"]
            if sid in queridas:
                crudas.setdefault(sid, []).append((int(r["shape_pt_sequence"]), float(r["shape_pt_lon"]), float(r["shape_pt_lat"])))
        sha_shapes = h.hexdigest()
        feed = next(F.leer_csv(z, "feed_info.txt"), {}) if "feed_info.txt" in z.namelist() else {}

    ids = sorted((s for s in queridas if len(crudas.get(s, [])) >= 2), key=_orden)
    indice = {s: i for i, s in enumerate(ids)}
    formas = []
    for s in ids:
        pts = [(lon, lat) for _, lon, lat in sorted(crudas[s])]
        q = []
        for lon, lat in _dp(pts, tol):
            p = (round(lon * 1e5), round(lat * 1e5))
            if not q or q[-1] != p:
                q.append(p)
        if len(q) < 2:
            q = [q[0], q[0]]
        tipos = {agencia[r] for r, ss in formas_de_ruta.items() if s in ss}
        nombres = sorted({corto[r] for r, ss in formas_de_ruta.items() if s in ss and corto[r]})
        formas.append({"id": s, "tipo": min(tipos), "puntos": q, "rutas": nombres})
    # Cada ruta troncal y dual tiene una sola forma (medido el 4 dic: 153 y 153). Si un día trae
    # varias, queda la de más puntos y la prueba del pipeline lo avisa.
    rutas = []
    for r, ss in sorted(formas_de_ruta.items(), key=lambda kv: _orden(kv[0])):
        cand = [indice[s] for s in ss if s in indice]
        if cand:
            rutas.append({"id": r, "nombre": corto[r] or r, "forma": max(cand, key=lambda i: len(formas[i]["puntos"])),
                          "formas": len(cand)})
    return {"formas": formas, "rutas": rutas, "otras_rutas": sorted(otras, key=_orden), "sha256_shapes_txt": sha_shapes,
            "tolerancia_m": tol, "vigencia": [feed.get("feed_start_date"), feed.get("feed_end_date")]}


def binario(formas: list, rutas: list, tol: float = TOLERANCIA_M) -> bytes:
    n = len(formas)
    if n > 65535:
        raise ValueError("demasiadas formas")
    partes = [MAGIA, struct.pack("<HH", n, int(round(tol * 10)))]
    partes.append(struct.pack(f"<{n}I", *[len(f["puntos"]) for f in formas]))
    partes.append(bytes(f["tipo"] for f in formas))
    cab = 8 + 5 * n
    partes.append(b"\0" * ((4 - cab % 4) % 4))
    px = py = 0
    vals = []
    for f in formas:
        for x, y in f["puntos"]:
            vals += [x - px, y - py]
            px, py = x, y
    partes.append(struct.pack(f"<{len(vals)}i", *vals))
    if len(rutas) > 65535:
        raise ValueError("demasiadas rutas")
    partes.append(struct.pack("<H", len(rutas)))
    for r in rutas:
        rid, nom = r["id"].encode("utf-8")[:255], r["nombre"].encode("utf-8")[:255]
        partes.append(struct.pack("<HB", r["forma"], len(rid)) + rid + struct.pack("<B", len(nom)) + nom)
    return b"".join(partes)


def leer_binario(b: bytes) -> tuple[list, list]:
    """Lo inverso de binario(): (formas {tipo, puntos en enteros 1e-5}, rutas {id, nombre, forma}). Para pruebas."""
    if b[:4] != MAGIA:
        raise ValueError("no es un TMS1")
    n, _ = struct.unpack_from("<HH", b, 4)
    cuantos = struct.unpack_from(f"<{n}I", b, 8)
    tipos = b[8 + 4 * n: 8 + 5 * n]
    o = 8 + 5 * n
    o += (4 - o % 4) % 4
    px = py = 0
    out = []
    for k in range(n):
        pts = []
        for _ in range(cuantos[k]):
            dx, dy = struct.unpack_from("<ii", b, o)
            o += 8
            px += dx
            py += dy
            pts.append((px, py))
        out.append({"tipo": tipos[k], "puntos": pts})
    (nr,) = struct.unpack_from("<H", b, o)
    o += 2
    rutas = []
    for _ in range(nr):
        forma, li = struct.unpack_from("<HB", b, o)
        o += 3
        rid = b[o:o + li].decode("utf-8")
        o += li
        ln = b[o]
        o += 1
        rutas.append({"id": rid, "nombre": b[o:o + ln].decode("utf-8"), "forma": forma})
        o += ln
    if o != len(b):
        raise ValueError("sobran bytes")
    return out, rutas


def largo_m(puntos: list) -> float:
    t = 0.0
    for (x0, y0), (x1, y1) in zip(puntos, puntos[1:]):
        t += math.hypot((x1 - x0) * 1e-5 * KX, (y1 - y0) * 1e-5 * KY)
    return t


def indice(datos: dict, version: str, bin_: bytes, fuente: dict, licencia: dict) -> dict:
    return {
        "esquema": ESQUEMA,
        "version": version,
        "archivo": f"tm-shapes-{version}.bin",
        "bytes": len(bin_),
        "sha256": hashlib.sha256(bin_).hexdigest(),
        "generado": comun.iso(comun.ahora_utc()),
        "que": "Recorrido simplificado a 5 m de cada ruta troncal y dual de TransMilenio, para ubicar sobre él "
               "los buses que reporta el GTFS Realtime. Formato en pipelines/tm-buses/tm_shapes.py. "
               "otras_rutas son las demás rutas del mismo GTFS (zonal, alimentador, cable): el Worker las usa solo "
               "para contar aparte los buses cuya ruta no está en el horario publicado.",
        "fuente": dict(fuente, nombre="GTFS de TransMilenio S.A.", sha256_shapes_txt=datos["sha256_shapes_txt"],
                       vigencia=datos["vigencia"]),
        "licencia": {"id": "CC-BY-SA-4.0", "nombre": "CC BY-SA 4.0", "url": F.LICENCIA_URL["CC-BY-SA-4.0"],
                     "revisada": licencia.get("revisada")},
        "tolerancia_m": datos["tolerancia_m"],
        "tipos": {"1": "troncal", "2": "dual"},
        "formas": [{"tipo": NOMBRE_TIPO[f["tipo"]], "rutas": f["rutas"], "m": round(largo_m(f["puntos"]))} for f in datos["formas"]],
        "rutas": len(datos["rutas"]),
        "rutas_con_varias_formas": [r["id"] for r in datos["rutas"] if r["formas"] > 1],
        "otras_rutas": datos["otras_rutas"],
    }


def escribir(salida: Path, datos: dict, fuente: dict, licencia: dict, anterior: str | None = None) -> tuple[str, bool]:
    """Escribe el binario (solo si es nuevo) y el índice. Devuelve (versión, si el binario es nuevo).

    Si las formas no cambiaron, el binario queda igual y el índice solo actualiza de qué GTFS
    salió, para que la corrida siguiente no vuelva a bajar el mismo zip.

    En el repo vivo, recuperar.py trae cada corrida todo lo publicado, así que los binarios viejos
    se acumularían. Quedan solo el de ahora y el anterior (`anterior`, la versión del índice que
    había): un visor abierto con la versión de ayer todavía la encuentra."""
    b = binario(datos["formas"], datos["rutas"], datos["tolerancia_m"])
    version = hashlib.sha256(b).hexdigest()[:8]
    salida.mkdir(parents=True, exist_ok=True)
    destino = salida / f"tm-shapes-{version}.bin"
    nuevo = not (destino.exists() and destino.read_bytes() == b)
    if nuevo:
        destino.write_bytes(b)
    comun.escribir_json(salida / "tm-shapes.json", indice(datos, version, b, fuente, licencia))
    quedan = {f"tm-shapes-{v}.bin" for v in (version, anterior) if v}
    for viejo in salida.glob("tm-shapes-*.bin"):
        if viejo.name not in quedan:
            viejo.unlink()
            print(f"{viejo.name}: se borra (ya no es ni la versión de ahora ni la anterior)")
    return version, nuevo


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--zip", type=Path, help="GTFS ya bajado")
    ap.add_argument("--sin-red", action="store_true", help="con --zip: no consulta la licencia (pruebas)")
    a = ap.parse_args()
    anterior = comun.leer_json(a.salida / "tm-shapes.json") or {}
    licencia = anterior.get("licencia") or {}
    if not a.sin_red:
        try:
            licencia = F.licencia_de_ficha()
        except F.LicenciaNoAceptada as exc:
            print(f"::error::La licencia del GTFS cambió ({exc}). No se publica nada nuevo.")
            return 1
        except Exception as exc:
            print(f"::warning::Ficha sin respuesta ({type(exc).__name__}); queda la licencia anterior")
        if licencia.get("id") not in (None, "CC-BY-SA-4.0"):
            # Este archivo se publica como CC BY-SA 4.0; otra licencia pide revisar antes de seguir.
            print(f"::error::La licencia del GTFS ahora es {licencia.get('id')}; revisar antes de publicar.")
            return 1

    if a.zip:
        fuente = {"archivo": a.zip.name, "url": F.BUCKET + a.zip.name, "bytes": a.zip.stat().st_size}
        datos = calcular(a.zip)
    else:
        nuevo = F.ultimo_del_bucket()
        fa = anterior.get("fuente") or {}
        if fa.get("archivo") == nuevo["archivo"] and fa.get("bytes") == nuevo["bytes"]:
            print(f"{nuevo['archivo']} ya está procesado; no se baja de nuevo.")
            return 0
        with tempfile.TemporaryDirectory() as tmp:
            zp = Path(tmp) / nuevo["archivo"]
            print(f"Bajando {nuevo['url']} ({nuevo['bytes'] / 1e6:.1f} MB)")
            F.bajar_a(nuevo["url"], zp)
            datos = calcular(zp)
        fuente = {"archivo": nuevo["archivo"], "url": nuevo["url"], "bytes": nuevo["bytes"]}
    m = re.search(r"GTFS_(\d{4})(\d{2})(\d{2})", fuente["archivo"])
    fuente["fecha"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None
    if not datos["formas"]:
        print("::error::El GTFS no dio ninguna forma troncal ni dual; no se publica.")
        return 1
    previa = anterior.get("version")
    previa = previa if isinstance(previa, str) and re.fullmatch(r"[0-9a-f]{8}", previa) else None
    version, nuevo_ = escribir(a.salida, datos, fuente, licencia, previa)
    pts = sum(len(f["puntos"]) for f in datos["formas"])
    print(f"tm-shapes-{version}.bin: {len(datos['formas'])} formas, {pts} puntos, {len(datos['rutas'])} rutas"
          + ("" if nuevo_ else " (sin cambios, no se escribió nada)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
