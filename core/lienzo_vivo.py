"""Lienzo vivo de un santo: velas de OKX y marcas de lo que ya hicieron los generales.

Solo lee. No despierta al ejército y no manda órdenes.
"""
from __future__ import annotations

import time
from typing import Any

from core import lienzo_marcas
from core import okx_api
from core import okx_fila
from core import okx_rio
from core import okx_subranking

_MINUTO_MS = 60_000
_VELAS = 360


def _num(valor: Any) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _contrato(santo: str) -> str:
    fila = okx_subranking.fila_de(santo)
    if fila and fila.get("contrato"):
        return str(fila["contrato"])
    return okx_api.contrato_de_santo(santo)


def _escalar(velas: list[dict[str, Any]], escala: float, cuantas: int, desde_ms: int | None) -> list[dict[str, Any]]:
    elegidas = list(velas)
    if desde_ms is not None:
        inicio = int(desde_ms)
        if 0 < inicio < 10_000_000_000:
            inicio *= 1000
        elegidas = [v for v in elegidas if int(v.get("t") or 0) >= inicio]
    elegidas = elegidas[-max(1, int(cuantas)):]
    return [{
        "t": int(v["t"]),
        "o": _num(v.get("o")) * escala,
        "h": _num(v.get("h")) * escala,
        "l": _num(v.get("l")) * escala,
        "c": _num(v.get("c")) * escala,
        "v": _num(v.get("v")),
    } for v in elegidas]


def velas_mexc(santo: str, cuantas: int = _VELAS, desde_ms: int | None = None) -> list[dict[str, Any]]:
    contrato = _contrato(santo)
    if not contrato:
        raise ValueError("Ese santo no tiene contrato en OKX.")
    escala = okx_subranking.escala_de(santo)
    pide = max(1, int(cuantas)) + 2
    okx_rio.asegurar_rio()
    guardadas = okx_rio.historial_util(contrato, pide, desde_ms)
    if guardadas:
        salida = _escalar(guardadas, escala, cuantas, desde_ms)
        if salida:
            return salida
    pedido_en = time.time()
    crudas = okx_api.velas_1m(contrato, pide)
    okx_rio.guardar_historial(contrato, crudas, desde_ms=desde_ms, pedido_en=pedido_en)
    if desde_ms is not None:
        inicio = int(desde_ms)
        if 0 < inicio < 10_000_000_000:
            inicio *= 1000
        crudas = [v for v in crudas if int(v.get("t") or 0) >= inicio]
    salida = _escalar(crudas, escala, cuantas, desde_ms)
    if not salida:
        raise ValueError(f"OKX no trajo velas de {santo}.")
    return salida


def minutos_cerrados(santo: str, ahora_ms: int | None = None, cuantas: int = 1000) -> list[dict[str, Any]]:
    """Minutos ya cerrados de OKX, del más viejo al más nuevo. El minuto abierto no entra."""
    ahora = int(ahora_ms if ahora_ms is not None else okx_api.ahora_ms())
    n = max(8, int(cuantas))
    desde = ahora - n * _MINUTO_MS
    try:
        velas = velas_mexc(santo, n + 2, desde_ms=desde)
    except Exception as exc:
        if okx_fila.es_frecuencia(exc):
            raise
        # Si la ventana no entra, se piden las recientes sin recortar a cuatro.
        velas = velas_mexc(santo, n + 2)
    cerradas = []
    for vela in velas:
        t = int(vela.get("t") or 0)
        if t <= 0 or t + _MINUTO_MS > ahora:
            continue
        if min(float(vela.get("o") or 0), float(vela.get("h") or 0), float(vela.get("l") or 0), float(vela.get("c") or 0)) <= 0:
            continue
        cerradas.append(vela)
    cerradas.sort(key=lambda v: int(v.get("t") or 0))
    return cerradas


def minuto_cerrado(santo: str, ahora_ms: int | None = None) -> dict[str, Any] | None:
    """Último minuto ya cerrado de OKX. El minuto que todavía corre no entra."""
    try:
        cerradas = minutos_cerrados(santo, ahora_ms, cuantas=8)
    except ValueError:
        return None
    return cerradas[-1] if cerradas else None


def _minuto(t: int) -> int:
    ms = int(t)
    if ms < 10_000_000_000:
        ms *= 1000
    return ms - (ms % _MINUTO_MS)


def _foto_viva(marcas: dict[str, Any], cierre: float) -> dict[str, Any]:
    beru = marcas.get("beru") or {}
    iron = marcas.get("iron") or {}
    igris = marcas.get("igris") or {}
    caza = marcas.get("caza")
    monedas = _num(beru.get("monedas"))
    return {
        "margen": {
            "aire": None,
            "monedas": monedas,
            "vacio": False,
            "flotante": None,
        },
        "caza": caza,
        "beru": {
            "vivo": bool(beru.get("vivo")),
            "texto": beru.get("texto"),
            "perfil": beru.get("perfil") or "reloj",
            "monedas": monedas,
            "quiebre": beru.get("quiebre"),
            "suelo": beru.get("suelo"),
            "promedio": beru.get("promedio"),
            "sello": beru.get("sello"),
            "clase_camino": beru.get("clase_camino") or beru.get("estado"),
            "cero": beru.get("cero"),
            "oz": beru.get("oz"),
            "red": beru.get("red"),
        },
        "iron": iron,
        "igris": igris,
        "fantasma": {"vivo": False, "texto": "Fantasma quieto"},
        "cierre": cierre,
    }


def armar(santo: str, cuantas: int = _VELAS) -> dict[str, Any]:
    nombre = str(santo or "").upper().strip()
    if not nombre:
        raise ValueError("Falta el santo.")
    velas = velas_mexc(nombre, cuantas)
    marcas = lienzo_marcas.leer_santo(nombre)
    por_minuto: dict[int, list[dict[str, Any]]] = {}
    for hecho in marcas.get("hechos") or []:
        clave = _minuto(int(hecho.get("t") or 0))
        por_minuto.setdefault(clave, []).append(hecho)
    dias = []
    ultima = len(velas) - 1
    for i, vela in enumerate(velas):
        hechos = list(por_minuto.get(_minuto(int(vela["t"]))) or [])
        foto = _foto_viva(marcas, float(vela["c"]))
        dias.append({
            "etiqueta": "",
            "t": int(vela["t"]),
            "o": vela["o"],
            "h": vela["h"],
            "l": vela["l"],
            "c": vela["c"],
            "v": vela["v"],
            "aire": None,
            "marcas": [],
            "hechos": hechos,
            "btc": None,
            "foto": foto,
        })
    contrato = _contrato(nombre)
    return {
        "tipo": "racha",
        "vivo": True,
        "casa": "OKX",
        "santo": nombre,
        "contrato": contrato,
        "titulo": nombre + " en OKX",
        "nota": "Velas de un minuto de OKX, en vivo. Las etiquetas salen de lo que ya hicieron Beru, Iron e Igris.",
        "paso_nombre": "Vela",
        "modo": "anio",
        "ts": time.time(),
        "dias": dias,
        "igris_de_baja": not bool((marcas.get("igris") or {}).get("vivo")),
    }
