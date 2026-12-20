"""Apalancamiento máximo vivo de cada santo en MEXC.

La mano usa el máximo que MEXC muestra hoy en el contrato propio del santo.
No usa el mapa de noviembre de la casa de papel, ni Bybit, ni OKX, ni un 50 de costumbre.
Si no hay máximo vivo, no se inventa.
"""
from __future__ import annotations

import json
import os
from typing import Any

from core import mexc_api
from core import mexc_subranking

_GUARDADO_CACHE: dict[str, float] | None = None


def _root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_guardado() -> str:
    return os.path.join(_root(), "data", "mexc_apalancamientos.json")


def _leer(ruta: str) -> dict[str, Any]:
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def _guardado() -> dict[str, float]:
    global _GUARDADO_CACHE
    if _GUARDADO_CACHE is None:
        crudo = _leer(ruta_guardado()).get("mexc") or {}
        _GUARDADO_CACHE = {str(k).upper(): float(v) for k, v in crudo.items() if float(v or 0) > 0}
    return _GUARDADO_CACHE


def _escribir(mapa: dict[str, float]) -> None:
    global _GUARDADO_CACHE
    _GUARDADO_CACHE = {str(k).upper(): float(v) for k, v in mapa.items() if float(v or 0) > 0}
    cuerpo = {
        "casa": "MEXC",
        "fuente": "contrato publico de hoy",
        "mexc": dict(sorted(_GUARDADO_CACHE.items())),
    }
    with open(ruta_guardado(), "w", encoding="utf-8") as fh:
        json.dump(cuerpo, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _publico_del_contrato(santo: str) -> float:
    contrato = mexc_subranking.contrato_de(santo)
    if not contrato:
        return 0.0
    data = mexc_api.get_publico("/api/v1/contract/detail", {"symbol": contrato})
    filas = data if isinstance(data, list) else [data]
    for row in filas:
        if not isinstance(row, dict):
            continue
        if str(row.get("symbol") or "").upper() != contrato.upper():
            continue
        valor = float(row.get("maxLeverage") or 0)
        if valor > 0:
            return valor
    return 0.0


def maximo(santo: str, *, buscar: bool = True) -> float:
    """Máximo vivo de MEXC del contrato propio. Cero si no hay dato: no se inventa."""
    fila = mexc_subranking.fila_de(santo)
    nombre = str((fila or {}).get("santo") or santo or "").upper().strip()
    if not nombre:
        return 0.0
    guardado = _guardado()
    if nombre in guardado:
        return float(guardado[nombre])
    if not buscar:
        return 0.0
    valor = _publico_del_contrato(nombre)
    if valor > 0:
        actual = dict(guardado)
        actual[nombre] = valor
        _escribir(actual)
    return valor


def actualizar_hoy() -> dict[str, float]:
    """Guarda el máximo público de hoy de cada santo con contrato. No toca el mapa de papel."""
    detalle = mexc_api.get_publico("/api/v1/contract/detail")
    por_contrato: dict[str, float] = {}
    if isinstance(detalle, list):
        for row in detalle:
            if isinstance(row, dict) and row.get("symbol"):
                por_contrato[str(row["symbol"]).upper()] = float(row.get("maxLeverage") or 0)
    vivos: dict[str, float] = {}
    for row in mexc_subranking.cargar().get("santos") or []:
        if not isinstance(row, dict) or not row.get("contrato"):
            continue
        nombre = str(row.get("santo") or "").upper()
        valor = float(por_contrato.get(str(row.get("contrato") or "").upper()) or 0)
        if nombre and valor > 0:
            vivos[nombre] = valor
    _escribir(vivos)
    return vivos
