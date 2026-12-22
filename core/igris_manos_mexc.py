"""Manos de Igris hacia BTC_USDT en MEXC.

BTC_USDT es el contrato lineal de BTC con el tramo más pequeño: un contrato
equivale a 0,0001 BTC. BTC queda fuera de los santos de Beru. Este camino
sirve solo al escudo de Igris.

Igris tiene una sola posición, larga o corta. La orden acerca la posición
de MEXC a la posición que Igris tiene en papel. Si el papel de Igris quedó
en cero, se cierra toda la posición de BTC_USDT que siga abierta.
Con las manos cerradas la orden queda preparada y no sale.
"""
from __future__ import annotations

import math
from typing import Any

import core.config as config
from core import mexc_api
from core.bridge import OrdenResultado

CONTRATO = "BTC_USDT"
TAM_CONTRATO = 0.0001
UNA_VIA = 2


def _manos_abiertas() -> bool:
    return bool(getattr(config, "MEXC_MANOS", False))


def detalle_contrato() -> dict[str, Any]:
    data = mexc_api.get_publico("/api/v1/contract/detail", {"symbol": CONTRATO})
    filas = data if isinstance(data, list) else [data]
    for row in filas:
        if isinstance(row, dict) and str(row.get("symbol") or "").upper() == CONTRATO:
            return row
    return {}


def posiciones_btc() -> list[dict[str, Any]] | None:
    try:
        filas = mexc_api.posiciones_abiertas(
            config.MEXC_API_KEY or "", config.MEXC_API_SECRET or "", CONTRATO,
        )
    except Exception:
        return None
    return [
        p for p in filas
        if str(p.get("symbol") or "").upper() == CONTRATO and float(p.get("holdVol") or 0) > 0
    ]


def firmado_mexc(posiciones: list[dict[str, Any]], tam: float) -> float:
    """BTC firmado que MEXC tiene abierto en BTC_USDT: largo positivo, corto negativo."""
    total = 0.0
    for pos in posiciones:
        btc = float(pos.get("holdVol") or 0) * tam
        if int(pos.get("positionType") or 0) == 1:
            total += btc
        else:
            total -= btc
    return total


def contratos_objetivo(firmado_usd: float, precio: float, tam: float) -> int:
    """Contratos enteros que representan la posición firmada de Igris, al más cercano."""
    if precio <= 0 or tam <= 0:
        return 0
    btc = float(firmado_usd) / precio
    return int(math.floor(abs(btc) / tam + 0.5)) * (1 if btc >= 0 else -1)


def plan_ajuste(
    objetivo_contratos: int,
    posiciones: list[dict[str, Any]],
    tam: float,
) -> list[dict[str, Any]]:
    """Órdenes que llevan la posición de MEXC hasta el objetivo de Igris."""
    actual = 0
    for pos in posiciones:
        vol = int(round(float(pos.get("holdVol") or 0)))
        actual += vol if int(pos.get("positionType") or 0) == 1 else -vol
    if objetivo_contratos == 0:
        ordenes = []
        for pos in posiciones:
            vol = int(round(float(pos.get("holdVol") or 0)))
            if vol <= 0:
                continue
            largo = int(pos.get("positionType") or 0) == 1
            ordenes.append({
                "symbol": CONTRATO,
                "price": 0,
                "vol": vol,
                "side": 4 if largo else 2,
                "type": 5,
                "openType": int(pos.get("openType") or 2),
                "positionId": pos.get("positionId"),
                "positionMode": UNA_VIA,
                "reduceOnly": True,
                "cierre_completo": True,
            })
        return ordenes
    if actual == objetivo_contratos:
        return []

    ordenes: list[dict[str, Any]] = []
    # Si el objetivo está del lado contrario, primero se cierra lo abierto.
    if actual != 0 and (actual > 0) != (objetivo_contratos > 0):
        for pos in posiciones:
            vol = int(round(float(pos.get("holdVol") or 0)))
            if vol <= 0:
                continue
            largo = int(pos.get("positionType") or 0) == 1
            ordenes.append({
                "symbol": CONTRATO,
                "price": 0,
                "vol": vol,
                "side": 4 if largo else 2,
                "type": 5,
                "openType": int(pos.get("openType") or 2),
                "positionId": pos.get("positionId"),
                "positionMode": UNA_VIA,
                "reduceOnly": True,
            })
        actual = 0

    diferencia = objetivo_contratos - actual
    if diferencia == 0:
        return ordenes
    reduce = actual != 0 and abs(objetivo_contratos) < abs(actual) and (actual > 0) == (objetivo_contratos > 0)
    if reduce:
        lado = 4 if actual > 0 else 2
    else:
        lado = 1 if diferencia > 0 else 3
    orden = {
        "symbol": CONTRATO,
        "price": 0,
        "vol": abs(diferencia),
        "side": lado,
        "type": 5,
        "openType": 2,
        "positionMode": UNA_VIA,
        "reduceOnly": reduce,
    }
    if reduce:
        for pos in posiciones:
            largo = int(pos.get("positionType") or 0) == 1
            if largo == (actual > 0):
                orden["positionId"] = pos.get("positionId")
                orden["openType"] = int(pos.get("openType") or 2)
                break
    ordenes.append(orden)
    return ordenes


def enviar(cuerpo: dict[str, Any], leverage: int | None = None) -> OrdenResultado:
    if not _manos_abiertas():
        return OrdenResultado(
            False,
            mensaje="manos de MEXC preparadas y en espera",
            datos={"preparada": True, "disparo": False, "orden": cuerpo},
        )
    salida = dict(cuerpo)
    if not salida.get("reduceOnly") and leverage and leverage > 0 and "leverage" not in salida:
        salida["leverage"] = int(leverage)
    try:
        data = mexc_api.post_privado(
            "/api/v1/private/order/submit",
            config.MEXC_API_KEY or "",
            config.MEXC_API_SECRET or "",
            salida,
        )
    except Exception as exc:
        return OrdenResultado(False, mensaje=str(exc), datos={"orden": salida})
    oid = str(data if not isinstance(data, dict) else data.get("orderId") or data)
    return OrdenResultado(True, order_id=oid, datos={"vol": salida.get("vol"), "orden": salida})
