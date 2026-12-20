"""Lienzo vivo de un santo: velas de MEXC y marcas de lo que ya hicieron los generales.

Solo lee. No despierta al ejército y no manda órdenes.
"""
from __future__ import annotations

import time
from typing import Any

from core import lienzo_marcas
from core import mexc_api
from core import mexc_subranking

_MINUTO_MS = 60_000
_VELAS = 360


def _num(valor: Any) -> float:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def _contrato(santo: str) -> str:
    fila = mexc_subranking.fila_de(santo)
    if fila and fila.get("contrato"):
        return str(fila["contrato"])
    return mexc_api.contrato_de_santo(santo)


def velas_mexc(santo: str, cuantas: int = _VELAS) -> list[dict[str, Any]]:
    contrato = _contrato(santo)
    if not contrato:
        raise ValueError("Ese santo no tiene contrato en MEXC.")
    escala = mexc_subranking.escala_de(santo)
    data = mexc_api.get_publico(f"/api/v1/contract/kline/{contrato}", {"interval": "Min1"})
    if not isinstance(data, dict) or not data.get("time"):
        raise ValueError(f"MEXC no dio las velas de {santo}.")
    tiempos = data.get("time") or []
    n = len(tiempos)
    desde = max(0, n - max(1, int(cuantas)))
    salida = []
    for i in range(desde, n):
        t = int(tiempos[i])
        if t < 10_000_000_000:
            t *= 1000
        salida.append({
            "t": t,
            "o": _num((data.get("open") or [0])[i]) * escala,
            "h": _num((data.get("high") or [0])[i]) * escala,
            "l": _num((data.get("low") or [0])[i]) * escala,
            "c": _num((data.get("close") or [0])[i]) * escala,
            "v": _num((data.get("vol") or [0])[i]) if i < len(data.get("vol") or []) else 0.0,
        })
    if not salida:
        raise ValueError(f"MEXC no trajo velas de {santo}.")
    return salida


def minuto_cerrado(santo: str, ahora_ms: int | None = None) -> dict[str, Any] | None:
    """Último minuto ya cerrado de MEXC. El minuto que todavía corre no entra."""
    ahora = int(ahora_ms if ahora_ms is not None else time.time() * 1000)
    try:
        velas = velas_mexc(santo, 4)
    except ValueError:
        return None
    cerradas = [v for v in velas if int(v.get("t") or 0) + _MINUTO_MS <= ahora]
    if not cerradas:
        return None
    vela = cerradas[-1]
    if min(float(vela.get("o") or 0), float(vela.get("h") or 0), float(vela.get("l") or 0), float(vela.get("c") or 0)) <= 0:
        return None
    return vela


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
        "casa": "MEXC",
        "santo": nombre,
        "contrato": contrato,
        "titulo": nombre + " en MEXC",
        "nota": "Velas de un minuto de MEXC, en vivo. Las etiquetas salen de lo que ya hicieron Beru, Iron e Igris.",
        "paso_nombre": "Vela",
        "modo": "anio",
        "ts": time.time(),
        "dias": dias,
        "igris_de_baja": not bool((marcas.get("igris") or {}).get("vivo")),
    }
