"""Subranking oficial de MEXC: cripto del Coliseo que esa casa deja y cuyo paso cabe en la Red.

No es el ranking general. El orden es el del Coliseo.
"""
from __future__ import annotations

import json
import os
from typing import Any

from core import mexc_api

_ALIAS = {
    "BEAM": ("BEAM", "BEAMX"),
    "1000NEIROCTO": ("1000NEIROCTO", "NEIROCTO", "NEIRO"),
}


def _root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_subranking() -> str:
    return os.path.join(_root(), "data", "mexc_subranking.json")


def ruta_tabla() -> str:
    return os.path.join(_root(), "calculadora de papel", "coliseo_resultados", "tabla_viva.json")


def _bases_locales(santo: str) -> tuple[str, ...]:
    nombre = str(santo or "").strip().upper()
    if nombre.endswith("STOCK"):
        corto = nombre[: -len("STOCK")]
        return (nombre, corto) if corto else (nombre,)
    if nombre in _ALIAS:
        return _ALIAS[nombre]
    candidatos = [nombre, nombre + "STOCK"]
    for pref in ("1000000", "10000", "1000", "100"):
        if nombre.startswith(pref) and len(nombre) > len(pref):
            candidatos.append(nombre[len(pref) :])
    return tuple(candidatos)


def _contratos() -> dict[str, dict[str, Any]]:
    detalle = mexc_api.get_publico("/api/v1/contract/detail")
    tickers = mexc_api.get_publico("/api/v1/contract/ticker")
    if not isinstance(detalle, list) or not isinstance(tickers, list):
        raise mexc_api.MexcRechazo("MEXC no entregó la lista pública de contratos")
    precio = {str(t.get("symbol") or ""): float(t.get("lastPrice") or 0) for t in tickers if isinstance(t, dict)}
    salida: dict[str, dict[str, Any]] = {}
    for row in detalle:
        if not isinstance(row, dict):
            continue
        if str(row.get("settleCoin") or "") != "USDT" or int(row.get("state") or 0) != 0:
            continue
        base = str(row.get("baseCoin") or "").upper()
        symbol = str(row.get("symbol") or "")
        px = float(precio.get(symbol) or 0)
        if not base or not symbol or px <= 0:
            continue
        salida[base] = {
            "contrato": symbol,
            "contractSize": float(row.get("contractSize") or 0),
            "minVol": float(row.get("minVol") or 0),
            "volUnit": float(row.get("volUnit") or 0) or float(row.get("minVol") or 0),
            "priceUnit": float(row.get("priceUnit") or 0),
            "lote_min_usd": round(float(row.get("minVol") or 0) * float(row.get("contractSize") or 0) * px, 8),
        }
    return salida


def armar() -> dict[str, Any]:
    ruta = ruta_tabla()
    if not os.path.exists(ruta):
        raise mexc_api.MexcRechazo("No está la tabla oficial del Coliseo")
    with open(ruta, encoding="utf-8") as fh:
        tabla = json.load(fh)
    contratos = _contratos()
    santos = []
    sin_contrato = 0
    for fila in tabla.get("filas") or []:
        if not isinstance(fila, dict) or fila.get("tradfi") or fila.get("mexc_red") != "si":
            continue
        santo = str(fila.get("santo") or "").upper()
        contrato = None
        for base in _bases_locales(santo):
            if base in contratos:
                contrato = contratos[base]
                break
        if not santo or contrato is None:
            sin_contrato += 1
            continue
        santos.append({
            "santo": santo,
            "puesto_ranking": fila.get("puesto"),
            "margen": fila.get("margen"),
            "contrato": contrato["contrato"],
            "frente": mexc_api.frente_lineal(santo),
            "contractSize": contrato["contractSize"],
            "minVol": contrato["minVol"],
            "volUnit": contrato["volUnit"],
            "priceUnit": contrato["priceUnit"],
            "lote_min_usd": contrato["lote_min_usd"],
        })
    return {
        "casa": "MEXC",
        "fuente": "tabla_viva",
        "orden": "coliseo",
        "red_usd": tabla.get("bocado_red"),
        "n": len(santos),
        "sin_contrato": sin_contrato,
        "santos": santos,
    }


def guardar() -> dict[str, Any]:
    pack = armar()
    ruta = ruta_subranking()
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(pack, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return pack


def cargar() -> dict[str, Any]:
    ruta = ruta_subranking()
    if not os.path.exists(ruta):
        return {"casa": "MEXC", "n": 0, "santos": []}
    with open(ruta, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {"casa": "MEXC", "n": 0, "santos": []}


def fila_de(santo: str) -> dict[str, Any] | None:
    crudo = str(santo or "").upper().strip()
    pedido = {crudo, mexc_api.santo_de_contrato(mexc_api.contrato_de_santo(crudo))}
    for row in cargar().get("santos") or []:
        if not isinstance(row, dict):
            continue
        nombre = str(row.get("santo") or "").upper()
        contrato = str(row.get("contrato") or "").upper()
        if nombre in pedido or contrato in pedido or mexc_api.santo_de_contrato(contrato) in pedido:
            return row
    return None


def contrato_de(santo: str) -> str:
    fila = fila_de(santo)
    if fila and fila.get("contrato"):
        return str(fila["contrato"])
    return ""


def reconoce(santo: str) -> bool:
    return fila_de(santo) is not None
