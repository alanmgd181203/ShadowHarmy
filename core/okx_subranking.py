"""Subranking de OKX: el mismo Coliseo, quedándose con los santos que OKX deja operar en la Red.

El orden es el del Coliseo. Un contrato, un santo.
"""
from __future__ import annotations

import json
import os
from typing import Any

from core import okx_api

_ALIAS = {
    "BEAM": ("BEAM", "BEAMX"),
    "1000NEIROCTO": ("1000NEIROCTO", "NEIROCTO", "NEIRO"),
}
_PREFIJOS = ("1000000", "10000", "1000", "100")


def _root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_subranking() -> str:
    return os.path.join(_root(), "data", "okx_subranking.json")


def ruta_tabla() -> str:
    return os.path.join(_root(), "calculadora de papel", "coliseo_resultados", "tabla_viva.json")


def _prefijo(santo: str) -> tuple[float, str]:
    nombre = str(santo or "").strip().upper()
    for pref in _PREFIJOS:
        if nombre.startswith(pref) and len(nombre) > len(pref):
            return float(pref), nombre[len(pref):]
    return 1.0, nombre


def _bases_locales(santo: str) -> tuple[str, ...]:
    nombre = str(santo or "").strip().upper()
    if nombre.endswith("STOCK"):
        corto = nombre[: -len("STOCK")]
        return (nombre, corto) if corto else (nombre,)
    if nombre in _ALIAS:
        return _ALIAS[nombre]
    candidatos = [nombre, nombre + "STOCK"]
    escala, corto = _prefijo(nombre)
    if escala > 1 and corto:
        candidatos.append(corto)
    return tuple(candidatos)


def _escala_de(santo: str, base_okx: str) -> float:
    nombre = str(santo or "").strip().upper()
    base = str(base_okx or "").strip().upper()
    if not nombre or not base or nombre == base:
        return 1.0
    escala, corto = _prefijo(nombre)
    if escala > 1 and corto == base:
        return escala
    return 1.0


def _contratos() -> dict[str, dict[str, Any]]:
    detalle = okx_api.get_publico("/api/v5/public/instruments", {"instType": "SWAP"})
    tickers = okx_api.get_publico("/api/v5/market/tickers", {"instType": "SWAP"})
    if not isinstance(detalle, list) or not isinstance(tickers, list):
        raise okx_api.OkxRechazo("OKX no entregó la lista pública de contratos")
    precio = {str(t.get("instId") or ""): float(t.get("last") or 0) for t in tickers if isinstance(t, dict)}
    salida: dict[str, dict[str, Any]] = {}
    for row in detalle:
        if not isinstance(row, dict):
            continue
        if str(row.get("settleCcy") or "") != "USDT" or str(row.get("state") or "") != "live":
            continue
        if str(row.get("ctType") or "linear") != "linear":
            continue
        inst = str(row.get("instId") or "")
        base = okx_api.santo_de_contrato(inst)
        px = float(precio.get(inst) or 0)
        ct = float(row.get("ctVal") or 0) * float(row.get("ctMult") or 1)
        if not base or not inst or px <= 0 or ct <= 0:
            continue
        minimo = float(row.get("minSz") or 0)
        salida[base] = {
            "contrato": inst,
            "contractSize": ct,
            "minVol": minimo,
            "volUnit": float(row.get("lotSz") or 0) or minimo,
            "priceUnit": float(row.get("tickSz") or 0),
            "lote_min_usd": round(minimo * ct * px, 8),
            "maxLeverage": float(row.get("lever") or 0),
        }
    return salida


def _fila_santo(santo: str, fila: dict[str, Any], contrato: dict[str, Any], base: str) -> dict[str, Any]:
    escala = _escala_de(santo, base)
    return {
        "santo": santo,
        "puesto_ranking": fila.get("puesto"),
        "margen": fila.get("margen"),
        "contrato": contrato["contrato"],
        "frente": okx_api.frente_lineal(santo),
        "escala": escala,
        "contractSize": contrato["contractSize"],
        "minVol": contrato["minVol"],
        "volUnit": contrato["volUnit"],
        "priceUnit": float(contrato.get("priceUnit") or 0) * escala,
        "lote_min_usd": contrato["lote_min_usd"],
        "maxLeverage": contrato.get("maxLeverage"),
    }


def _puesto(row: dict[str, Any]) -> int:
    try:
        return int(row.get("puesto_ranking") or 10**9)
    except (TypeError, ValueError):
        return 10**9


def _un_contrato_un_santo(santos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dueños: dict[str, dict[str, Any]] = {}
    for row in santos:
        contrato = str(row.get("contrato") or "")
        if not contrato:
            continue
        actual = dueños.get(contrato)
        if actual is None or _puesto(row) < _puesto(actual):
            dueños[contrato] = row
    salida = []
    for row in santos:
        contrato = str(row.get("contrato") or "")
        if contrato and dueños.get(contrato) is not row:
            limpia = dict(row)
            limpia["contrato"] = ""
            salida.append(limpia)
            continue
        salida.append(row)
    return salida


def armar() -> dict[str, Any]:
    ruta = ruta_tabla()
    if not os.path.exists(ruta):
        raise okx_api.OkxRechazo("No está la tabla oficial del Coliseo")
    with open(ruta, encoding="utf-8") as fh:
        tabla = json.load(fh)
    contratos = _contratos()
    santos = []
    sin_contrato = 0
    for fila in tabla.get("filas") or []:
        if not isinstance(fila, dict) or fila.get("tradfi") or fila.get("okx_red") != "si":
            continue
        santo = str(fila.get("santo") or "").upper()
        hallado = None
        base_usada = ""
        for base in _bases_locales(santo):
            if base in contratos:
                hallado = contratos[base]
                base_usada = base
                break
        if not santo or hallado is None:
            sin_contrato += 1
            continue
        santos.append(_fila_santo(santo, fila, hallado, base_usada))
    santos = _un_contrato_un_santo(santos)
    sin_contrato += sum(1 for row in santos if not row.get("contrato"))
    return {
        "casa": "OKX",
        "fuente": "tabla_viva",
        "orden": "coliseo",
        "red_usd": tabla.get("bocado_red"),
        "n": len(santos),
        "sin_contrato": sin_contrato,
        "santos": santos,
    }


def guardar(pack: dict[str, Any] | None = None) -> dict[str, Any]:
    data = pack if isinstance(pack, dict) else armar()
    ruta = ruta_subranking()
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return data


_SUBRANKING: dict[str, Any] | None = None
_SUBRANKING_MTIME = 0.0


def cargar() -> dict[str, Any]:
    global _SUBRANKING, _SUBRANKING_MTIME
    ruta = ruta_subranking()
    if not os.path.exists(ruta):
        return {"casa": "OKX", "n": 0, "santos": []}
    mtime = os.path.getmtime(ruta)
    if _SUBRANKING is not None and mtime == _SUBRANKING_MTIME:
        return _SUBRANKING
    with open(ruta, encoding="utf-8") as fh:
        data = json.load(fh)
    _SUBRANKING = data if isinstance(data, dict) else {"casa": "OKX", "n": 0, "santos": []}
    _SUBRANKING_MTIME = mtime
    return _SUBRANKING


def _nombre_pedido(santo: str) -> str:
    crudo = str(santo or "").upper().strip()
    if crudo.endswith("_LINEAL"):
        crudo = crudo[: -len("_LINEAL")]
    if crudo.endswith("-USDT-SWAP"):
        crudo = crudo[: -len("-USDT-SWAP")]
    if crudo.endswith("USDT") and "_" not in crudo and "-" not in crudo:
        crudo = crudo[: -len("USDT")]
    if crudo.endswith("_USDT"):
        crudo = crudo[: -len("_USDT")]
    return crudo


def fila_de(santo: str) -> dict[str, Any] | None:
    pedido = _nombre_pedido(santo)
    crudo = str(santo or "").upper().strip()
    filas = [row for row in (cargar().get("santos") or []) if isinstance(row, dict)]
    for row in filas:
        nombre = str(row.get("santo") or "").upper()
        frente = str(row.get("frente") or "").upper()
        if nombre == pedido or frente == crudo:
            return dict(row)
    hallados = []
    for row in filas:
        contrato = str(row.get("contrato") or "").upper()
        if contrato and (contrato == crudo or okx_api.santo_de_contrato(contrato) == pedido):
            hallados.append(row)
    if len(hallados) == 1:
        return dict(hallados[0])
    return None


def contrato_de(santo: str) -> str:
    fila = fila_de(santo)
    if fila and fila.get("contrato"):
        return str(fila["contrato"])
    if str(santo or "").upper() in {"BTC", "BTCUSDT", "BTC_USDT", "BTC-USDT-SWAP", "BTCUSDT_LINEAL"}:
        return "BTC-USDT-SWAP"
    return ""


def reconoce(santo: str) -> bool:
    return bool(contrato_de(santo)) and (
        str(santo or "").upper() in {"BTC", "BTCUSDT", "BTC_USDT", "BTC-USDT-SWAP", "BTCUSDT_LINEAL"}
        or bool((fila_de(santo) or {}).get("contrato"))
    )


def escala_de(santo: str) -> float:
    fila = fila_de(santo)
    try:
        escala = float((fila or {}).get("escala") or 1)
    except (TypeError, ValueError):
        escala = 1.0
    return escala if escala > 0 else 1.0
