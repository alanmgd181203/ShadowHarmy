"""Apalancamiento máximo vivo de cada santo en OKX. Si no hay dato, no se inventa."""
from __future__ import annotations

import json
import os

from core import okx_api
from core import okx_subranking

_CACHE: dict[str, float] | None = None


def _ruta() -> str:
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(raiz, "data", "okx_apalancamientos.json")


def _guardado() -> dict[str, float]:
    global _CACHE
    if _CACHE is None:
        try:
            with open(_ruta(), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            data = {}
        crudo = data.get("okx") if isinstance(data, dict) else {}
        _CACHE = {str(k).upper(): float(v) for k, v in (crudo or {}).items() if float(v or 0) > 0}
    return _CACHE


def _escribir(mapa: dict[str, float]) -> None:
    global _CACHE
    _CACHE = dict(mapa)
    with open(_ruta(), "w", encoding="utf-8") as fh:
        json.dump({"casa": "OKX", "okx": dict(sorted(mapa.items()))}, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def maximo(santo: str, *, buscar: bool = True) -> float:
    fila = okx_subranking.fila_de(santo)
    nombre = str((fila or {}).get("santo") or santo or "").upper()
    if nombre in {"BTCUSDT", "BTC_USDT", "BTC-USDT-SWAP", "BTCUSDT_LINEAL"}:
        nombre = "BTC"
    guardado = _guardado()
    if nombre in guardado:
        return float(guardado[nombre])
    valor = float((fila or {}).get("maxLeverage") or 0)
    if valor <= 0 and buscar:
        contrato = okx_subranking.contrato_de(santo) or ("BTC-USDT-SWAP" if nombre == "BTC" else "")
        if contrato:
            data = okx_api.get_publico("/api/v5/public/instruments", {"instType": "SWAP", "instId": contrato})
            fila_okx = data[0] if isinstance(data, list) and data else {}
            valor = float((fila_okx or {}).get("lever") or 0)
    if valor > 0 and nombre:
        actual = dict(guardado)
        actual[nombre] = valor
        _escribir(actual)
    return valor


def actualizar_hoy() -> dict[str, float]:
    vivos = {}
    for row in okx_subranking.cargar().get("santos") or []:
        if not isinstance(row, dict) or not row.get("contrato"):
            continue
        nombre = str(row.get("santo") or "").upper()
        valor = float(row.get("maxLeverage") or 0)
        if nombre and valor > 0:
            vivos[nombre] = valor
    btc = maximo("BTC")
    if btc > 0:
        vivos["BTC"] = btc
    _escribir(vivos)
    return vivos
