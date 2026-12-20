"""Apalancamiento máximo de cada santo en MEXC.

Primero el mapa de la calculadora, con el nombre propio del santo.
Si falta, se lee el máximo público de su contrato y se guarda.
No usa Bybit, ni OKX, ni un 50 de costumbre.
"""
from __future__ import annotations

import json
import os
from typing import Any

from core import mexc_api
from core import mexc_subranking

_MAPA_CACHE: dict[str, float] | None = None
_GUARDADO_CACHE: dict[str, float] | None = None


def _root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_mapa() -> str:
    return os.path.join(_root(), "calculadora de papel", "casa", "apalancamientos.json")


def ruta_guardado() -> str:
    return os.path.join(_root(), "data", "mexc_apalancamientos.json")


def _leer(ruta: str) -> dict[str, Any]:
    if not os.path.exists(ruta):
        return {}
    with open(ruta, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {}


def _mapa_mexc() -> dict[str, float]:
    global _MAPA_CACHE
    if _MAPA_CACHE is None:
        crudo = (_leer(ruta_mapa()).get("mexc") or {})
        _MAPA_CACHE = {str(k).upper(): float(v) for k, v in crudo.items() if float(v or 0) > 0}
    return _MAPA_CACHE


def _guardado() -> dict[str, float]:
    global _GUARDADO_CACHE
    if _GUARDADO_CACHE is None:
        crudo = _leer(ruta_guardado()).get("mexc") or _leer(ruta_guardado())
        _GUARDADO_CACHE = {str(k).upper(): float(v) for k, v in crudo.items() if str(k) != "casa" and float(v or 0) > 0}
    return _GUARDADO_CACHE


def _guardar(nombre: str, valor: float) -> None:
    global _GUARDADO_CACHE
    actual = dict(_guardado())
    actual[nombre] = float(valor)
    _GUARDADO_CACHE = actual
    cuerpo = {"casa": "MEXC", "fuente": "contrato publico", "mexc": dict(sorted(actual.items()))}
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
    """Máximo de MEXC del nombre propio. Cero si no hay dato: no se inventa."""
    fila = mexc_subranking.fila_de(santo)
    nombre = str((fila or {}).get("santo") or santo or "").upper().strip()
    if not nombre:
        return 0.0
    mapa = _mapa_mexc()
    if nombre in mapa:
        return float(mapa[nombre])
    guardado = _guardado()
    if nombre in guardado:
        return float(guardado[nombre])
    if not buscar:
        return 0.0
    valor = _publico_del_contrato(nombre)
    if valor > 0:
        _guardar(nombre, valor)
    return valor


def completar_faltantes() -> dict[str, float]:
    """Busca en MEXC el máximo de los santos del subranking que el mapa no trae."""
    hallados: dict[str, float] = {}
    detalle = mexc_api.get_publico("/api/v1/contract/detail")
    por_contrato = {}
    if isinstance(detalle, list):
        for row in detalle:
            if isinstance(row, dict) and row.get("symbol"):
                por_contrato[str(row["symbol"]).upper()] = float(row.get("maxLeverage") or 0)
    for row in mexc_subranking.cargar().get("santos") or []:
        if not isinstance(row, dict) or not row.get("contrato"):
            continue
        nombre = str(row.get("santo") or "").upper()
        if not nombre or maximo(nombre, buscar=False) > 0:
            continue
        valor = float(por_contrato.get(str(row.get("contrato") or "").upper()) or 0)
        if valor <= 0:
            continue
        _guardar(nombre, valor)
        hallados[nombre] = valor
    return hallados
