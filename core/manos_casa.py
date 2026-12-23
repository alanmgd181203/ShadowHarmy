"""Manos de OKX: se abren al despertar el ejército y se cierran al apagarlo.

El sobre guarda el estado para que el panel lo vea. No imprime llaves.
"""
from __future__ import annotations

import os
from pathlib import Path

import core.config as config

RUTA = Path(__file__).resolve().parents[1] / ".env"


def _poner(abiertas: bool) -> None:
    valor = "true" if abiertas else "false"
    os.environ["OKX_MANOS"] = valor
    config.OKX_MANOS = abiertas
    try:
        lineas = RUTA.read_text(encoding="utf-8").splitlines() if RUTA.exists() else []
    except OSError:
        return
    salida = []
    visto = False
    for linea in lineas:
        if linea.strip().startswith("OKX_MANOS="):
            salida.append(f"OKX_MANOS={valor}")
            visto = True
        else:
            salida.append(linea)
    if not visto:
        salida.append(f"OKX_MANOS={valor}")
    try:
        RUTA.write_text("\n".join(salida) + "\n", encoding="utf-8")
    except OSError:
        pass


def abrir() -> None:
    """Al prender el ejército, las manos quedan abiertas."""
    _poner(True)


def cerrar() -> None:
    """Al apagar el ejército, las manos quedan cerradas."""
    _poner(False)


def abiertas() -> bool:
    """Lee el sobre. Si no está, usa lo que ya cargó la casa."""
    try:
        if RUTA.exists():
            for linea in RUTA.read_text(encoding="utf-8").splitlines():
                if linea.strip().startswith("OKX_MANOS="):
                    return linea.split("=", 1)[1].strip().strip('"').strip("'").lower() == "true"
    except OSError:
        pass
    return bool(getattr(config, "OKX_MANOS", False))
