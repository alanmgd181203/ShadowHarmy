"""Cierre de todas las posiciones de OKX al apagar el ejército.

No es un cierre de Iron. Es el apagado: cancela lo pendiente, cierra cada
posición con nombre propio y solo da la casa por plana si OKX ya no muestra nada.
"""
from __future__ import annotations

import time
import uuid
from typing import Any

import core.config as config
from core import okx_api
from core import sello_papel


def _motivo(exc: Exception) -> str:
    return str(exc)[:160]


def _cancelar_pendientes(llave: str, secreto: str) -> tuple[int, list[str]]:
    canceladas = 0
    fallos: list[str] = []
    try:
        data = okx_api.get_privado("/api/v5/trade/orders-pending", llave, secreto, {"instType": "SWAP"})
    except Exception as exc:
        return 0, [_motivo(exc)]
    for orden in data if isinstance(data, list) else []:
        if not isinstance(orden, dict) or not orden.get("ordId"):
            continue
        try:
            okx_api.post_privado(
                "/api/v5/trade/cancel-order", llave, secreto,
                {"instId": orden.get("instId"), "ordId": orden.get("ordId")},
            )
            canceladas += 1
        except Exception:
            fallos.append("órdenes pendientes")
    return canceladas, fallos


def _espero_lleno(llave: str, secreto: str, inst: str, oid: str) -> bool:
    limite = time.time() + 8
    while time.time() < limite:
        try:
            vista = okx_api.orden_por_id(llave, secreto, inst, oid)
        except Exception:
            vista = {}
        if int((vista or {}).get("state") or 0) == 3:
            okx_api.olvidar_cuenta()
            return True
        if int((vista or {}).get("state") or 0) == 4:
            okx_api.olvidar_cuenta()
            return False
        time.sleep(0.4)
    okx_api.olvidar_cuenta()
    return False


def cerrar_posiciones() -> dict[str, Any]:
    """Cierra lo que OKX muestre abierto. No inventa una casa plana si no pudo leer."""
    llave = config.OKX_API_KEY or ""
    secreto = config.OKX_API_SECRET or ""
    if not llave or not secreto:
        return {
            "cerradas": 0,
            "fallos": ["llaves"],
            "confirmado_plano": False,
            "mensaje": "Faltan las llaves de OKX, así que no se pudieron cerrar las posiciones.",
        }
    canceladas, fallos = _cancelar_pendientes(llave, secreto)
    try:
        posiciones = okx_api.posiciones_abiertas(llave, secreto)
    except Exception as exc:
        return {
            "cerradas": 0,
            "fallos": ["lectura"] + fallos,
            "confirmado_plano": False,
            "mensaje": _motivo(exc) + " No se pudieron cerrar las posiciones.",
        }
    cerradas = 0
    for pos in posiciones:
        vol = float(pos.get("holdVol") or 0)
        if vol <= 0:
            continue
        largo = int(pos.get("positionType") or 0) == 1
        inst = str(pos.get("symbol") or "")
        sello = ("C" + uuid.uuid4().hex)[:32]
        cuerpo = {
            "symbol": inst,
            "vol": vol,
            "side": "sell" if largo else "buy",
            "reduceOnly": True,
            "clOrdId": sello,
        }
        try:
            data = okx_api.enviar_orden(llave, secreto, cuerpo)
            oid = okx_api.id_de_orden(data)
            if oid and _espero_lleno(llave, secreto, inst, oid):
                cerradas += 1
            else:
                fallos.append(inst)
        except Exception:
            fallos.append(inst or "posición")
    mensaje = f"Cierres confirmados en OKX: {cerradas}."
    if canceladas:
        mensaje += f" Órdenes pendientes canceladas: {canceladas}."
    if fallos:
        mensaje += " No se pudieron cerrar: " + ", ".join(fallos) + "."
    confirmado_plano = False
    try:
        quedan = [p for p in okx_api.posiciones_abiertas(llave, secreto) if float(p.get("holdVol") or 0) > 0]
        if quedan:
            mensaje += " Siguen abiertas: " + ", ".join(str(p.get("symbol")) for p in quedan) + "."
        else:
            mensaje += " OKX ya no muestra posiciones abiertas."
            confirmado_plano = not fallos
    except Exception:
        mensaje += " No se pudo comprobar si quedaron posiciones abiertas."
    if confirmado_plano:
        sello_papel.descartar_al_reiniciar()
    return {
        "cerradas": cerradas,
        "fallos": fallos,
        "confirmado_plano": confirmado_plano,
        "mensaje": mensaje,
    }
