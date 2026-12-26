#!/usr/bin/env python3
"""Pruebas de lluvia_reciente (pipelines/cielo/cielo.py). Sin red. Uso: python3 pruebas/lluvia_reciente.py"""
import datetime as d
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "pipelines", "cielo"))
import cielo  # noqa: E402

HOY = d.date(2026, 12, 26)
fallas = 0


def e(mm, hora, **k):
    return dict(acumulado_hoy_mm=mm, hora_dato=hora, **k)


def revisar(nombre, dio, espera):
    global fallas
    ok = dio == espera
    fallas += not ok
    print("PASA " if ok else "FALLA", nombre, "" if ok else f"{dio} != {espera}")


f = cielo.lluvia_reciente
T, A = "2026-12-26T15:00:00Z", "2026-12-26T14:40:00Z"
revisar("subió el acumulado", f(e(3.0, T), e(1.0, A), HOY), {"ultima_lluvia": T, "lluvia_tramo_mm": 2.0})
revisar("no subió: conserva la última", f(e(3.0, T), e(3.0, A, ultima_lluvia="2026-12-26T14:20:00Z", lluvia_tramo_mm=2.0), HOY),
        {"ultima_lluvia": "2026-12-26T14:20:00Z", "lluvia_tramo_mm": 2.0})
revisar("después de medianoche cuenta lo de hoy", f(e(0.4, "2026-12-26T05:20:00Z"), e(9.0, "2026-12-26T04:50:00Z"), HOY),
        {"ultima_lluvia": "2026-12-26T05:20:00Z", "lluvia_tramo_mm": 0.4})
revisar("sin lectura anterior no inventa", f(e(3.0, T), None, HOY), {})
revisar("lo de hace más de 3 horas se borra", f(e(3.0, T), e(3.0, A, ultima_lluvia="2026-12-26T09:20:00Z"), HOY), {})
revisar("sin dato de hoy no dice nada", f(e(None, T), e(1.0, A), HOY), {})
sys.exit(1 if fallas else 0)
