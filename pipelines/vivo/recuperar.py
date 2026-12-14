#!/usr/bin/env python3
"""Recupera lo que ya está publicado en Pages del repo vivo antes de una corrida.

`deploy-pages` reemplaza el sitio entero. Por eso cada corrida trae primero lo
publicado (según `indice.json`, que trae bytes y sha256 de cada archivo), cambia
solo lo que le toca y vuelve a publicar todo.

Fuente principal: el artefacto `github-pages` de la última cosecha cuyo paso
`publicar` salió bien. Es exactamente lo que quedó publicado y se baja por la API
de GitHub, sin pasar por la caché de Pages. Desde el 13 dic 2026 la caché de
Pages entregó durante horas un `indice.json` viejo, archivos de dos versiones
mezcladas o un `indice.json` ilegible, y la cosecha dejó de publicar.

Respaldo: si el artefacto no se puede usar (sin GH_TOKEN, sin permiso
`actions: read`, vencido), se baja del sitio publicado como antes.

Si un archivo del índice no se puede traer o su huella no coincide, sale con
código 1 y la corrida NO publica: el sitio anterior queda intacto. Es mejor
un dato que envejece a la vista que un sitio al que le falta la mitad.

Uso:
    python3 -I pipelines/vivo/recuperar.py --salida _site [--base URL] [--sin-artefacto]
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comun  # noqa: E402

# Antes de que existiera indice.json solo se publicaba la tarjeta del cielo.
SIN_INDICE = ["cielo/ahora.json", "cielo/goes19-bogota.jpg"]
API = "https://api.github.com"
ARTEFACTO = "github-pages"
TRABAJO_PUBLICAR = "publicar"
TOPE_ARTEFACTO = 64 * 1024 * 1024  # el sitio vivo tiene tope de 3 MB; esto es solo un freno


def ruta_segura(nombre: str) -> bool:
    p = Path(nombre)
    return not p.is_absolute() and ".." not in p.parts and nombre == p.as_posix() and nombre != "indice.json"


def huella_ok(datos: bytes, info: dict) -> bool:
    return len(datos) == info.get("bytes") and hashlib.sha256(datos).hexdigest() == info.get("sha256")


# --- Fuente principal: el artefacto de la última publicación ----------------


def pedir_api(url: str, token: str, acepta: str = "application/vnd.github+json", intentos: int = 3) -> bytes:
    ultimo: Exception | None = None
    for i in range(intentos):
        req = urllib.request.Request(url, headers={
            "User-Agent": comun.AGENTE, "Accept": acepta, "X-GitHub-Api-Version": "2022-11-28"})
        # Sin reenvío: la descarga del zip redirige a un almacén que rechaza este encabezado.
        req.add_unredirected_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                datos = r.read(TOPE_ARTEFACTO + 1)
            if len(datos) > TOPE_ARTEFACTO:
                raise ValueError("respuesta demasiado grande")
            return datos
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            ultimo = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (401, 403, 404, 410):
                break
            if i < intentos - 1:
                time.sleep(5 * (i + 1))
    assert ultimo is not None
    raise ultimo


def ultimo_publicado(repo: str, token: str, api: str = API) -> dict | None:
    """El artefacto github-pages más reciente cuya corrida publicó bien, o None."""
    datos = json.loads(pedir_api(f"{api}/repos/{repo}/actions/artifacts?name={ARTEFACTO}&per_page=50", token))
    vivos = [a for a in datos.get("artifacts", []) if a.get("name") == ARTEFACTO and not a.get("expired")]
    vivos.sort(key=lambda a: a.get("created_at") or "", reverse=True)  # la API no los da en orden
    for art in vivos[:10]:
        run = (art.get("workflow_run") or {}).get("id")
        if not run:
            continue
        trabajos = json.loads(pedir_api(f"{api}/repos/{repo}/actions/runs/{run}/jobs?per_page=50", token))
        publicar = [t for t in trabajos.get("jobs", []) if t.get("name") == TRABAJO_PUBLICAR]
        if publicar and publicar[0].get("conclusion") == "success":
            return art
        # Corrida sin publicar (armar o publicar fallaron): ese sitio nunca salió; se mira la anterior.
    return None


def abrir_artefacto(zip_bytes: bytes) -> dict[str, bytes]:
    """Del zip de upload-pages-artifact (un artifact.tar adentro) saca {ruta: bytes}."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        tars = [n for n in z.namelist() if n.endswith(".tar")]
        if len(tars) != 1:
            raise ValueError(f"se esperaba un .tar en el artefacto y hay {len(tars)}")
        tar_bytes = z.read(tars[0])
    archivos: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as t:
        for m in t.getmembers():
            if m.isdir():
                continue
            if not m.isfile():
                raise ValueError(f"{m.name}: el artefacto trae algo que no es un archivo")
            nombre = m.name[2:] if m.name.startswith("./") else m.name
            if nombre != "indice.json" and not ruta_segura(nombre):
                raise ValueError(f"{m.name}: nombre no permitido")
            f = t.extractfile(m)
            assert f is not None
            archivos[nombre] = f.read()
    return archivos


def guardar_verificado(archivos: dict[str, bytes], salida: Path) -> dict:
    """Revisa cada archivo contra el indice.json del mismo artefacto y los escribe."""
    if "indice.json" not in archivos:
        raise ValueError("el artefacto no trae indice.json")
    indice = json.loads(archivos["indice.json"].decode("utf-8"))
    lista = indice.get("archivos", {})
    mal = []
    for nombre, info in sorted(lista.items()):
        if not ruta_segura(nombre):
            mal.append(f"{nombre}: nombre no permitido")
        elif nombre not in archivos:
            mal.append(f"{nombre}: no está en el artefacto")
        elif not huella_ok(archivos[nombre], info):
            mal.append(f"{nombre}: la huella no coincide con su índice")
    if mal:
        raise ValueError("; ".join(mal))
    for nombre in lista:
        destino = salida / nombre
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(archivos[nombre])
    return indice


def desde_artefacto(salida: Path, repo: str, token: str, api: str = API) -> dict:
    art = ultimo_publicado(repo, token, api)
    if art is None:
        raise LookupError("no hay un artefacto github-pages vigente de una corrida que publicó")
    zip_bytes = pedir_api(art["archive_download_url"], token, acepta="application/vnd.github+json")
    indice = guardar_verificado(abrir_artefacto(zip_bytes), salida)
    print(f"Artefacto de la corrida {art['workflow_run']['id']} ({art.get('created_at')})")
    return indice


# --- Respaldo: el sitio publicado --------------------------------------------


def leer_indice_publicado(base: str, marca: str):
    """indice.json del sitio, o None si no existe (404). Reintenta si llega ilegible."""
    ultimo = "desconocido"
    for intento in range(4):
        try:
            datos = comun.bajar(f"{base}indice.json?t={marca}-i{intento}", intentos=3)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            ultimo = str(exc.code)
        except Exception as exc:
            ultimo = type(exc).__name__
        else:
            try:
                return json.loads(datos.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                ultimo = f"{type(exc).__name__}, {len(datos)} B"
        time.sleep(15)
    raise RuntimeError(ultimo)


def desde_sitio(salida: Path, base: str) -> int:
    marca = str(int(time.time()))
    try:
        indice = leer_indice_publicado(base, marca)
    except RuntimeError as exc:
        print(f"::error::No se pudo leer indice.json ({exc}). No se publica.")
        return 1

    if indice is None:
        print("Sin indice.json publicado: primera corrida con índice. Se intenta lo del cielo.")
        for nombre in SIN_INDICE:
            try:
                datos = comun.bajar(f"{base}{nombre}?t={marca}", acepta="*/*")
                destino = salida / nombre
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                print(f"{nombre}: {len(datos)} B")
            except Exception as exc:
                print(f"{nombre}: no estaba ({type(exc).__name__}); se arma de cero")
        return 0

    archivos = indice.get("archivos", {})
    mal = []
    for nombre, info in sorted(archivos.items()):
        if not ruta_segura(nombre):
            mal.append(f"{nombre}: nombre no permitido")
            continue
        ok = False
        motivo = "sin respuesta"
        for intento in range(4):
            try:
                datos = comun.bajar(f"{base}{nombre}?t={marca}-{intento}", acepta="*/*")
            except Exception as exc:
                motivo = type(exc).__name__
                time.sleep(10)
                continue
            if huella_ok(datos, info):
                destino = salida / nombre
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(datos)
                ok = True
                break
            motivo = "la huella no coincide (Pages aún propaga o el archivo cambió)"
            time.sleep(15)
        if ok:
            print(f"{nombre}: ok")
        else:
            mal.append(f"{nombre}: {motivo}")
    if mal:
        for m in mal:
            print(f"::error::{m}")
        print("::error::Falta recuperar lo publicado; esta corrida no publica para no borrar nada.")
        return 1
    print(f"Recuperados {len(archivos)} archivos del sitio, índice de {indice.get('generado')}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--base", default=comun.BASE_PUBLICADA)
    ap.add_argument("--sin-artefacto", action="store_true", help="bajar solo del sitio publicado")
    a = ap.parse_args()
    base = a.base.rstrip("/") + "/"
    a.salida.mkdir(parents=True, exist_ok=True)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    api = os.environ.get("GITHUB_API_URL", API)
    if not a.sin_artefacto and token and repo:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                indice = desde_artefacto(Path(tmp), repo, token, api)
            except Exception as exc:
                print(f"::warning::No se pudo usar el artefacto de la última publicación "
                      f"({type(exc).__name__}: {exc}). Se baja del sitio.")
            else:
                for p in Path(tmp).iterdir():
                    destino = a.salida / p.name
                    if destino.is_dir():
                        shutil.rmtree(destino)
                    elif destino.exists():
                        destino.unlink()
                    shutil.move(str(p), destino)
                print(f"Recuperados {len(indice.get('archivos', {}))} archivos del artefacto, "
                      f"índice de {indice.get('generado')}")
                return 0
    return desde_sitio(a.salida, base)


if __name__ == "__main__":
    sys.exit(main())
