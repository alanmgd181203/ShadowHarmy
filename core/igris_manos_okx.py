"""Manos de Igris hacia BTC en OKX.

Igris sigue contando el paso más chico de BTC, 0,0001 BTC.
En OKX ese paso es 0,01 contrato, porque un contrato vale 0,01 BTC.
"""
from __future__ import annotations

import math
import time
from typing import Any

import core.config as config
from core import okx_api
from core.bridge import OrdenResultado

CONTRATO = "BTC-USDT-SWAP"
TAM_CONTRATO = 0.0001
_PASO_OKX = 0.01


def _manos_abiertas() -> bool:
    return bool(getattr(config, "OKX_MANOS", False))


def detalle_contrato() -> dict[str, Any]:
    data = okx_api.get_publico("/api/v5/public/instruments", {"instType": "SWAP", "instId": CONTRATO})
    fila = data[0] if isinstance(data, list) and data else {}
    return {
        "symbol": CONTRATO,
        "contractSize": TAM_CONTRATO,
        "maxLeverage": float((fila or {}).get("lever") or 0),
    }


def posiciones_btc() -> list[dict[str, Any]] | None:
    try:
        filas = okx_api.posiciones_abiertas(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", CONTRATO)
    except Exception:
        return None
    salida = []
    for pos in filas:
        contratos_okx = float(pos.get("holdVol") or 0)
        unidades = contratos_okx / _PASO_OKX
        if unidades <= 0:
            continue
        salida.append({
            "symbol": CONTRATO,
            "holdVol": unidades,
            "positionType": int(pos.get("positionType") or 0),
            "openType": 2,
            "positionId": pos.get("positionId"),
        })
    return salida


def firmado_mexc(posiciones: list[dict[str, Any]], tam: float) -> float:
    total = 0.0
    for pos in posiciones:
        btc = float(pos.get("holdVol") or 0) * tam
        if int(pos.get("positionType") or 0) == 1:
            total += btc
        else:
            total -= btc
    return total


def contratos_objetivo(firmado_usd: float, precio: float, tam: float) -> int:
    if precio <= 0 or tam <= 0:
        return 0
    btc = float(firmado_usd) / precio
    return int(math.floor(abs(btc) / tam + 0.5)) * (1 if btc >= 0 else -1)


def plan_ajuste(objetivo_contratos: int, posiciones: list[dict[str, Any]], tam: float) -> list[dict[str, Any]]:
    del tam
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
            ordenes.append({"symbol": CONTRATO, "vol": vol, "side": 3 if largo else 1, "reduceOnly": True})
        return ordenes
    if actual == objetivo_contratos:
        return []
    ordenes: list[dict[str, Any]] = []
    if actual != 0 and (actual > 0) != (objetivo_contratos > 0):
        for pos in posiciones:
            vol = int(round(float(pos.get("holdVol") or 0)))
            if vol <= 0:
                continue
            largo = int(pos.get("positionType") or 0) == 1
            ordenes.append({"symbol": CONTRATO, "vol": vol, "side": 3 if largo else 1, "reduceOnly": True})
        actual = 0
    diferencia = objetivo_contratos - actual
    if diferencia == 0:
        return ordenes
    reduce = actual != 0 and abs(objetivo_contratos) < abs(actual) and (actual > 0) == (objetivo_contratos > 0)
    ordenes.append({
        "symbol": CONTRATO,
        "vol": abs(diferencia),
        "side": 1 if diferencia > 0 else 3,
        "reduceOnly": reduce,
    })
    return ordenes


def enviar(cuerpo: dict[str, Any], leverage: int | None = None, sello: str | None = None) -> OrdenResultado:
    if not _manos_abiertas():
        return OrdenResultado(False, mensaje="manos de OKX preparadas y en espera", datos={"preparada": True, "disparo": False, "orden": cuerpo})
    unidades = float(cuerpo.get("vol") or 0)
    salida = {
        "symbol": CONTRATO,
        "vol": unidades * _PASO_OKX,
        "side": int(cuerpo.get("side") or 0),
        "reduceOnly": bool(cuerpo.get("reduceOnly")),
    }
    if not salida["reduceOnly"] and leverage:
        salida["leverage"] = int(leverage)
    import uuid
    sello = "".join(ch for ch in str(sello or "") if ch.isalnum())[:32] or ("I" + uuid.uuid4().hex)[:32]
    salida["clOrdId"] = sello
    try:
        previa = okx_api.orden_por_cliente(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", CONTRATO, sello)
    except Exception:
        return OrdenResultado(False, link_id=sello, mensaje="OKX no dejó ver si el ajuste de BTC ya había salido", datos={"orden": salida, "incierta": True})
    if isinstance(previa, dict) and str(previa.get("state") or "") == "filled":
        okx_api.olvidar_cuenta()
        return OrdenResultado(True, order_id=str(previa.get("ordId") or ""), link_id=sello, datos={"vol": salida.get("vol"), "orden": salida, "confirmada": True})
    if isinstance(previa, dict) and str(previa.get("state") or "") in ("live", "partially_filled"):
        return OrdenResultado(False, order_id=str(previa.get("ordId") or ""), link_id=sello, mensaje="El ajuste de BTC sigue en la casa", datos={"orden": salida})
    if isinstance(previa, dict) and str(previa.get("state") or "") in ("canceled", "cancelled"):
        if float(previa.get("accFillSz") or 0) > 0:
            return OrdenResultado(False, order_id=str(previa.get("ordId") or ""), link_id=sello, mensaje="OKX llenó solo una parte del ajuste de BTC", datos={"orden": salida, "parcial": True})
        sello = ("I" + uuid.uuid4().hex)[:32]
        salida["clOrdId"] = sello
    try:
        data = okx_api.enviar_orden(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", salida)
    except Exception as exc:
        previa = None
        try:
            previa = okx_api.orden_por_cliente(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", CONTRATO, sello)
        except Exception:
            return OrdenResultado(False, link_id=sello, mensaje=str(exc), datos={"orden": salida, "incierta": True})
        if isinstance(previa, dict) and str(previa.get("state") or "") == "filled":
            okx_api.olvidar_cuenta()
            return OrdenResultado(True, order_id=str(previa.get("ordId") or ""), link_id=sello, datos={"vol": salida.get("vol"), "orden": salida, "confirmada": True})
        oid_prev = str((previa or {}).get("ordId") or "") if isinstance(previa, dict) else ""
        return OrdenResultado(False, order_id=oid_prev, link_id=sello, mensaje=str(exc), datos={"orden": salida})
    oid = okx_api.id_de_orden(data)
    limite = time.time() + 8
    while time.time() < limite:
        try:
            vista = okx_api.orden_por_id(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", CONTRATO, oid)
        except Exception:
            vista = {}
        if int((vista or {}).get("state") or 0) == 3:
            okx_api.olvidar_cuenta()
            return OrdenResultado(True, order_id=oid, link_id=sello, datos={"vol": salida.get("vol"), "orden": salida, "confirmada": True})
        if (vista or {}).get("parcial"):
            okx_api.olvidar_cuenta()
            return OrdenResultado(False, order_id=oid, link_id=sello, mensaje="OKX llenó solo una parte del ajuste de BTC", datos={"orden": salida, "parcial": True})
        if int((vista or {}).get("state") or 0) == 4:
            okx_api.olvidar_cuenta()
            return OrdenResultado(False, order_id=oid, link_id=sello, mensaje="OKX canceló el ajuste de BTC", datos={"orden": salida})
        time.sleep(0.4)
    okx_api.olvidar_cuenta()
    return OrdenResultado(False, order_id=oid, link_id=sello, mensaje="OKX no confirmó el llenado del ajuste de BTC", datos={"orden": salida, "confirmada": False})
