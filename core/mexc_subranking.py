"""Subranking oficial de MEXC: cripto del Coliseo que esa casa deja y cuyo paso cabe en la Red.

No es el ranking general. El orden es el del Coliseo.
Un contrato, un santo. Si el nombre lleva prefijo, el precio y el paso se escalan.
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
_PREFIJOS = ("1000000", "10000", "1000", "100")


def _root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_subranking() -> str:
    return os.path.join(_root(), "data", "mexc_subranking.json")


def ruta_tabla() -> str:
    return os.path.join(_root(), "calculadora de papel", "coliseo_resultados", "tabla_viva.json")


def _prefijo(santo: str) -> tuple[float, str]:
    nombre = str(santo or "").strip().upper()
    for pref in _PREFIJOS:
        if nombre.startswith(pref) and len(nombre) > len(pref):
            return float(pref), nombre[len(pref) :]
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


def _escala_de(santo: str, base_mexc: str) -> float:
    nombre = str(santo or "").strip().upper()
    base = str(base_mexc or "").strip().upper()
    if not nombre or not base or nombre == base:
        return 1.0
    escala, corto = _prefijo(nombre)
    if escala > 1 and corto == base:
        return escala
    if nombre in _ALIAS and base in _ALIAS[nombre] and base != nombre:
        escala, corto = _prefijo(nombre)
        return escala if escala > 1 else 1.0
    return 1.0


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


def _fila_santo(santo: str, fila: dict[str, Any], contrato: dict[str, Any], base: str) -> dict[str, Any]:
    escala = _escala_de(santo, base)
    paso_px = float(contrato.get("priceUnit") or 0) * escala
    return {
        "santo": santo,
        "puesto_ranking": fila.get("puesto"),
        "margen": fila.get("margen"),
        "contrato": contrato["contrato"],
        "frente": mexc_api.frente_lineal(santo),
        "escala": escala,
        "contractSize": contrato["contractSize"],
        "minVol": contrato["minVol"],
        "volUnit": contrato["volUnit"],
        "priceUnit": paso_px,
        "lote_min_usd": contrato["lote_min_usd"],
    }


def _puesto(row: dict[str, Any]) -> int:
    try:
        return int(row.get("puesto_ranking") or 10**9)
    except (TypeError, ValueError):
        return 10**9


def _un_contrato_un_santo(santos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Si dos santos caen en el mismo contrato, se queda el mejor puesto del Coliseo."""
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
            limpia["escala"] = float(row.get("escala") or 1) or 1.0
            salida.append(limpia)
            continue
        salida.append(row)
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
        "casa": "MEXC",
        "fuente": "tabla_viva",
        "orden": "coliseo",
        "red_usd": tabla.get("bocado_red"),
        "n": len(santos),
        "sin_contrato": sin_contrato,
        "santos": santos,
    }


def _mercados_guardados(santos: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    por_base: dict[str, dict[str, Any]] = {}
    for row in santos:
        contrato = str(row.get("contrato") or "")
        if not contrato:
            continue
        por_base[mexc_api.santo_de_contrato(contrato)] = row
        por_base[str(row.get("santo") or "").upper()] = row
    return por_base


def _devolver_contrato(santo: str, row: dict[str, Any], mercados: dict[str, dict[str, Any]]) -> dict[str, Any]:
    nuevo = dict(row)
    if nuevo.get("contrato"):
        return nuevo
    for base in _bases_locales(santo):
        dueño = mercados.get(base)
        if not dueño or not dueño.get("contrato"):
            continue
        escala = _escala_de(santo, mexc_api.santo_de_contrato(str(dueño.get("contrato") or "")))
        nuevo["contrato"] = dueño["contrato"]
        nuevo["contractSize"] = dueño.get("contractSize")
        nuevo["minVol"] = dueño.get("minVol")
        nuevo["volUnit"] = dueño.get("volUnit")
        nuevo["lote_min_usd"] = dueño.get("lote_min_usd")
        base_px = float(dueño.get("priceUnit") or 0)
        escala_dueño = float(dueño.get("escala") or 1) or 1.0
        nuevo["priceUnit"] = (base_px / escala_dueño) * escala if base_px > 0 else dueño.get("priceUnit")
        nuevo["escala"] = escala
        return nuevo
    return nuevo


def sellar_existente(pack: dict[str, Any] | None = None) -> dict[str, Any]:
    """Relee el subranking ya guardado. No toca el Coliseo ni cambia el orden."""
    data = pack if isinstance(pack, dict) else cargar()
    crudos = [row for row in (data.get("santos") or []) if isinstance(row, dict) and row.get("santo")]
    mercados = _mercados_guardados(crudos)
    santos = []
    for row in crudos:
        santo = str(row.get("santo") or "").upper()
        nuevo = _devolver_contrato(santo, row, mercados)
        contrato = str(nuevo.get("contrato") or "")
        base = mexc_api.santo_de_contrato(contrato) if contrato else ""
        escala = _escala_de(santo, base) if contrato else (float(nuevo.get("escala") or 1) or 1.0)
        if escala <= 0:
            escala = 1.0
        nuevo["santo"] = santo
        nuevo["frente"] = mexc_api.frente_lineal(santo)
        nuevo["escala"] = escala
        santos.append(nuevo)
    santos = _un_contrato_un_santo(santos)
    data = dict(data)
    data["santos"] = santos
    data["n"] = len(santos)
    data["sin_contrato"] = sum(1 for row in santos if not row.get("contrato"))
    return data


def guardar(pack: dict[str, Any] | None = None) -> dict[str, Any]:
    data = pack if isinstance(pack, dict) else armar()
    ruta = ruta_subranking()
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return data


def cargar() -> dict[str, Any]:
    ruta = ruta_subranking()
    if not os.path.exists(ruta):
        return {"casa": "MEXC", "n": 0, "santos": []}
    with open(ruta, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else {"casa": "MEXC", "n": 0, "santos": []}


def _nombre_pedido(santo: str) -> str:
    crudo = str(santo or "").upper().strip()
    if crudo.endswith("_LINEAL"):
        crudo = crudo[: -len("_LINEAL")]
    if crudo.endswith("USDT") and "_" not in crudo:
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
            return row
    hallados = []
    for row in filas:
        contrato = str(row.get("contrato") or "").upper()
        if contrato and (contrato == crudo or contrato == pedido or mexc_api.santo_de_contrato(contrato) == pedido):
            hallados.append(row)
    if len(hallados) == 1:
        return hallados[0]
    return None


def contrato_de(santo: str) -> str:
    fila = fila_de(santo)
    if fila and fila.get("contrato"):
        return str(fila["contrato"])
    return ""


def reconoce(santo: str) -> bool:
    fila = fila_de(santo)
    return bool(fila and fila.get("contrato"))


def escala_de(santo: str) -> float:
    fila = fila_de(santo)
    try:
        escala = float((fila or {}).get("escala") or 1)
    except (TypeError, ValueError):
        escala = 1.0
    return escala if escala > 0 else 1.0


def precio_santo(santo: str, precio_mercado: float) -> float:
    return float(precio_mercado or 0) * escala_de(santo)
