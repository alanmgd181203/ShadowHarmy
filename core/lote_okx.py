"""Lote mínimo de un perpetuo de OKX. Si no alcanza el mínimo, la orden espera."""
from __future__ import annotations

import math
from typing import Any

from core import okx_subranking


def paso_moneda(frente: str) -> float:
    filt = filtros_lote(frente)
    if not filt.get("ok"):
        return 0.0
    return float(filt.get("minOrderQty") or 0)


def filtros_lote(frente: str) -> dict[str, Any]:
    fila = okx_subranking.fila_de(frente)
    if not fila and okx_subranking.contrato_de(frente) == "BTC-USDT-SWAP":
        fila = {
            "santo": "BTC",
            "frente": "BTCUSDT_LINEAL",
            "contrato": "BTC-USDT-SWAP",
            "contractSize": 0.01,
            "minVol": 0.01,
            "volUnit": 0.01,
            "escala": 1,
            "lote_min_usd": 0,
            "priceUnit": 0.1,
        }
    if not fila:
        return {"ok": False, "minOrderQty": 0.0, "qtyStep": 0.0, "contractSize": 0.0, "minVol": 0.0, "volUnit": 0.0}
    tam_mercado = float(fila.get("contractSize") or 0)
    escala = float(fila.get("escala") or 1) or 1.0
    tam = tam_mercado / escala if escala > 0 else tam_mercado
    min_vol = float(fila.get("minVol") or 0)
    paso = float(fila.get("volUnit") or 0) or min_vol
    return {
        "base": fila.get("santo"),
        "frente": fila.get("frente") or frente,
        "symbol": fila.get("contrato"),
        "minOrderQty": min_vol * tam,
        "qtyStep": paso * tam,
        "minNotionalValue": float(fila.get("lote_min_usd") or 0),
        "contractSize": tam,
        "contractSizeMercado": tam_mercado,
        "escala": escala,
        "minVol": min_vol,
        "volUnit": paso,
        "ok": tam > 0 and min_vol > 0 and paso > 0,
    }


def contratos_desde_qty(qty_moneda: float, frente: str) -> dict[str, Any]:
    filt = filtros_lote(frente)
    tam = float(filt.get("contractSize") or 0)
    paso = float(filt.get("volUnit") or 0)
    minimo = float(filt.get("minVol") or 0)
    if not filt.get("ok") or tam <= 0 or paso <= 0 or minimo <= 0:
        return {"ok": False, "espera": True, "vol": 0.0, "motivo": "sin_lote_okx"}
    vol = math.floor(((float(qty_moneda or 0) / tam) / paso) + 1e-12) * paso
    if vol + 1e-12 < minimo:
        return {"ok": False, "espera": True, "vol": 0.0, "motivo": "no_alcanza_un_lote"}
    # Evita restos binarios al mandar el tamaño.
    vol = float(f"{vol:.10f}".rstrip("0").rstrip(".") or "0")
    return {"ok": True, "espera": False, "vol": vol, "qty_moneda": vol * tam, "motivo": ""}
