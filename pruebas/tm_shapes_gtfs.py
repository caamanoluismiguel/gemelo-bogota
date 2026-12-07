"""Pruebas sin red de pipelines/tm-buses/tm_shapes.py sobre un GTFS de juguete.

Una ruta troncal, una dual, una zonal que no entra, una forma con puntos de más que la
simplificación a 5 m debe quitar, y una segunda corrida que no debe cambiar nada.
Solo biblioteca estándar.
"""

import json
import math
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SCRIPT = RAIZ / "pipelines" / "tm-buses" / "tm_shapes.py"
sys.path.insert(0, str(SCRIPT.parent))
import tm_shapes as T  # noqa: E402

fallas = 0
pasan = 0


def revisar(nombre, ok, detalle=""):
    global fallas, pasan
    if ok:
        pasan += 1
    else:
        fallas += 1
    print(f"{'PASA ' if ok else 'FALLA'}  {nombre}" + (f"  ({detalle})" if detalle and not ok else ""))


# Forma 10: recta de 1 km hacia el oriente con 11 puntos casi alineados (se quedan 2).
# Forma 20: una L (se quedan 3). Forma 30: zonal.
def recta():
    return [(4.65 + (0.00001 if i % 2 else 0), -74.10 + i * 0.0009) for i in range(11)]


FORMAS = {
    "10": recta(),
    "20": [(4.64, -74.10), (4.64, -74.09), (4.65, -74.09)],
    "30": [(4.60, -74.20), (4.61, -74.20)],
}
shapes = "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n" + "".join(
    f"{s},{lat},{lon},{i + 1}\n" for s, pts in FORMAS.items() for i, (lat, lon) in reversed(list(enumerate(pts))))
ARCHIVOS = {
    "routes.txt": "agency_id,route_id,route_short_name,route_type\n1,R1,B10,3\n6,D1,8-1,3\n3,Z1,Z99,3\n",
    "trips.txt": "route_id,service_id,shape_id,trip_id\nR1,1,10,t1\nR1,1,10,t2\nD1,1,20,t3\nZ1,1,30,t4\n",
    "shapes.txt": shapes,
    "feed_info.txt": "feed_publisher_name,feed_start_date,feed_end_date\nX,20261201,20261231\n",
}

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    zp = tmp / "GTFS_20261204.zip"
    with zipfile.ZipFile(zp, "w") as z:
        for n, t in ARCHIVOS.items():
            z.writestr(n, t)
    d = T.calcular(zp)
    revisar("solo troncal y dual: 2 formas, 2 rutas", len(d["formas"]) == 2 and len(d["rutas"]) == 2, str(len(d["formas"])))
    revisar("la zonal queda en otras_rutas", d["otras_rutas"] == ["Z1"], str(d["otras_rutas"]))
    f10, f20 = d["formas"]
    revisar("tipos: 1 troncal, 2 dual", f10["tipo"] == 1 and f20["tipo"] == 2)
    revisar("simplificada a 5 m: la recta queda en sus dos puntas", len(f10["puntos"]) == 2, str(len(f10["puntos"])))
    revisar("la L guarda su codo", len(f20["puntos"]) == 3)
    revisar("puntos en orden de shape_pt_sequence", f10["puntos"][0][0] < f10["puntos"][-1][0])
    largo = T.largo_m(f10["puntos"])
    revisar("largo de la recta en metros (~1 km)", abs(largo - 10 * 0.0009 * T.KX) < 2, f"{largo:.1f}")
    b = T.binario(d["formas"], d["rutas"])
    formas, rutas = T.leer_binario(b)
    revisar("binario ida y vuelta", [f["puntos"] for f in formas] == [f["puntos"] for f in d["formas"]] and [f["tipo"] for f in formas] == [1, 2])
    revisar("rutas en orden de route_id, con nombre corto y forma", rutas == [{"id": "D1", "nombre": "8-1", "forma": 1}, {"id": "R1", "nombre": "B10", "forma": 0}], str(rutas))
    revisar("empieza con TMS1 y la tolerancia en decímetros", b[:4] == b"TMS1" and int.from_bytes(b[6:8], "little") == 50)

    salida = tmp / "salida"
    r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--zip", str(zp), "--sin-red", "--salida", str(salida)], capture_output=True, text=True)
    revisar("el script corre sin red", r.returncode == 0, r.stderr[-300:])
    idx = json.loads((salida / "tm-shapes.json").read_text())
    binarios = sorted(p.name for p in salida.glob("tm-shapes-*.bin"))
    revisar("escribe un binario con la versión en el nombre", binarios == [f"tm-shapes-{idx['version']}.bin"], str(binarios))
    import hashlib
    datos = (salida / binarios[0]).read_bytes()
    revisar("la versión son los 8 primeros del sha256 del binario", hashlib.sha256(datos).hexdigest()[:8] == idx["version"] and idx["sha256"] == hashlib.sha256(datos).hexdigest())
    revisar("índice con licencia CC BY-SA 4.0, fuente y fecha", idx["licencia"]["id"] == "CC-BY-SA-4.0" and idx["fuente"]["nombre"] == "GTFS de TransMilenio S.A." and idx["fuente"]["fecha"] == "2026-12-04")
    revisar("índice con el sha256 de shapes.txt", len(idx["fuente"]["sha256_shapes_txt"]) == 64)
    r2 = subprocess.run([sys.executable, "-I", str(SCRIPT), "--zip", str(zp), "--sin-red", "--salida", str(salida)], capture_output=True, text=True)
    revisar("segunda corrida con el mismo GTFS: no escribe otro binario", "sin cambios" in r2.stdout and len(list(salida.glob("tm-shapes-*.bin"))) == 1, r2.stdout)
    # Repo vivo: recuperar.py trae todo lo publicado. Quedan solo la versión de ahora y la anterior.
    (salida / "tm-shapes-00000000.bin").write_bytes(b"viejo")
    (salida / "tm-shapes-11111111.bin").write_bytes(b"anterior")
    idx_viejo = dict(idx, version="11111111", archivo="tm-shapes-11111111.bin")
    (salida / "tm-shapes.json").write_text(json.dumps(idx_viejo))
    r3 = subprocess.run([sys.executable, "-I", str(SCRIPT), "--zip", str(zp), "--sin-red", "--salida", str(salida)], capture_output=True, text=True)
    quedan = sorted(p.name for p in salida.glob("tm-shapes-*.bin"))
    revisar("quedan la versión de ahora y la anterior; la más vieja se borra", r3.returncode == 0 and quedan == sorted([f"tm-shapes-{idx['version']}.bin", "tm-shapes-11111111.bin"]), str(quedan) + r3.stderr[-200:])

print(f"tm_shapes (Python): {pasan} pasan, {fallas} fallan")
sys.exit(1 if fallas else 0)
