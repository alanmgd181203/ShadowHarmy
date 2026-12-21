"""Lote mínimo de un contrato lineal de MEXC.

Si no alcanza un lote entero, la orden espera.
"""
from __future__ import annotations

import math
from typing import Any

from core import mexc_api
from core import mexc_subranking


def paso_moneda(frente: str) -> float:
    """Monedas de un lote entero. Si el santo lleva prefijo, el paso se divide entre esa escala."""
    filt = filtros_lote(frente)
    if not filt.get("ok"):
        return 0.0
    return float(filt.get("minOrderQty") or 0)


def filtros_lote(frente: str) -> dict[str, Any]:
    fila = mexc_subranking.fila_de(frente)
    if not fila:
        return {
            "base": "",
            "clave": "linear",
            "frente": frente,
            "minOrderQty": 0.0,
            "qtyStep": 0.0,
            "minNotionalValue": 0.0,
            "min_usd_est": 0.0,
            "unidad_min_qty": "base_coin",
            "tickSize": None,
            "fuente": "mexc_fuera_subranking",
            "ok": False,
        }
    tam_mercado = float(fila.get("contractSize") or 0)
    escala = float(fila.get("escala") or 1) or 1.0
    tam = tam_mercado / escala if escala > 0 else tam_mercado
    min_vol = float(fila.get("minVol") or 0)
    paso = float(fila.get("volUnit") or 0) or min_vol
    return {
        "base": fila.get("santo"),
        "clave": "linear",
        "frente": fila.get("frente") or frente,
        "symbol": fila.get("contrato"),
        "minOrderQty": min_vol * tam,
        "qtyStep": paso * tam,
        "minNotionalValue": float(fila.get("lote_min_usd") or 0),
        "min_usd_est": float(fila.get("lote_min_usd") or 0),
        "unidad_min_qty": "base_coin",
        "tickSize": fila.get("priceUnit"),
        "contractSize": tam,
        "contractSizeMercado": tam_mercado,
        "escala": escala,
        "minVol": min_vol,
        "volUnit": paso,
        "fuente": "mexc_subranking",
        "ok": tam > 0 and min_vol > 0,
    }


def contratos_desde_qty(qty_moneda: float, frente: str) -> dict[str, Any]:
    filt = filtros_lote(frente)
    tam = float(filt.get("contractSize") or 0)
    paso = float(filt.get("volUnit") or 0)
    minimo = float(filt.get("minVol") or 0)
    if not filt.get("ok") or tam <= 0 or paso <= 0 or minimo <= 0:
        return {"ok": False, "espera": True, "vol": 0.0, "motivo": "sin_lote_mexc"}
    vol = math.floor(((float(qty_moneda or 0) / tam) / paso) + 1e-12) * paso
    if vol + 1e-12 < minimo:
        return {"ok": False, "espera": True, "vol": 0.0, "motivo": "no_alcanza_un_lote"}
    return {"ok": True, "espera": False, "vol": vol, "qty_moneda": vol * tam, "motivo": ""}
