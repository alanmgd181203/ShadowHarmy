"""Lectura y manos hacia futuros de MEXC. No imprime llaves.

La casa de papel ya calcula el aire. Este módulo solo habla con MEXC.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

# Dirección que MEXC documenta hoy para la API de futuros.
BASE = "https://api.mexc.com"
# Camino que MEXC documenta hoy para enviar una orden de futuros.
RUTA_ORDEN = "/api/v1/private/order/create"
_UA = {"User-Agent": "ShadowHarmy-MEXC/1.0"}


class MexcRechazo(Exception):
    def __init__(self, mensaje: str, *, codigo: Any = None):
        super().__init__(mensaje)
        self.codigo = codigo


def contrato_de_santo(santo: str) -> str:
    """MAVIA o MAVIAUSDT → MAVIA_USDT."""
    s = str(santo or "").upper().strip()
    if not s:
        return ""
    if s.endswith("_USDT"):
        return s
    if s.endswith("USDT") and "_" not in s:
        s = s[: -len("USDT")]
    if s.endswith("_LINEAL"):
        s = s[: -len("_LINEAL")]
        if s.endswith("USDT"):
            s = s[: -len("USDT")]
    return f"{s}_USDT" if s else ""


def santo_de_contrato(symbol: str) -> str:
    s = str(symbol or "").upper().strip()
    if s.endswith("_USDT"):
        return s[: -len("_USDT")]
    return s


def frente_lineal(santo: str) -> str:
    base = str(santo or "").upper().strip()
    if base.endswith("_USDT"):
        base = base[: -len("_USDT")]
    elif base.endswith("USDT") and "_" not in base:
        base = base[: -len("USDT")]
    return f"{base}USDT_LINEAL" if base else ""


def _param_get(params: dict[str, Any] | None) -> str:
    if not params:
        return ""
    partes = []
    for clave in sorted(params):
        valor = params[clave]
        if valor is None:
            continue
        partes.append(f"{clave}={urllib.parse.quote(str(valor), safe='').replace('+', '%20')}")
    return "&".join(partes)


def _firmar(secreto: str, llave: str, momento: str, carga: str) -> str:
    return hmac.new(
        secreto.encode("utf-8"),
        f"{llave}{momento}{carga}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _leer_json(req: urllib.request.Request, timeout: float = 20.0) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            crudo = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise MexcRechazo(f"MEXC rechazó el lugar o la lectura (http {exc.code})", codigo=exc.code) from None
    except urllib.error.URLError as exc:
        raise MexcRechazo(f"MEXC no respondió: {exc.reason}") from None
    try:
        data = json.loads(crudo)
    except json.JSONDecodeError:
        raise MexcRechazo("MEXC devolvió una respuesta que no se puede leer") from None
    if not isinstance(data, dict):
        raise MexcRechazo("MEXC devolvió una respuesta sin forma de cuenta")
    return data


def _ok(data: dict[str, Any], publico: bool) -> Any:
    if data.get("success") is False or int(data.get("code") or 0) != 0:
        quien = "la lectura pública" if publico else "la llave o la cuenta"
        raise MexcRechazo(
            f"MEXC rechazó {quien}: {data.get('message') or data.get('code')}",
            codigo=data.get("code"),
        )
    return data.get("data")


def get_publico(ruta: str, params: dict[str, Any] | None = None) -> Any:
    query = _param_get(params)
    url = BASE + ruta + (("?" + query) if query else "")
    req = urllib.request.Request(url, headers=dict(_UA))

    def llamada() -> Any:
        return _ok(_leer_json(req), True)

    from core import mexc_fila
    return mexc_fila.ejecutar(ruta, "GET", llamada)


def _privado(metodo: str, ruta: str, llave: str, secreto: str, *, params=None, cuerpo=None) -> Any:
    if not llave or not secreto:
        raise MexcRechazo("Faltan las llaves de MEXC en el sobre")
    momento = str(int(time.time() * 1000))
    if metodo == "GET":
        carga = _param_get(params)
        url = BASE + ruta + (("?" + carga) if carga else "")
        body = None
    else:
        carga = "" if cuerpo is None else json.dumps(cuerpo, separators=(",", ":"), ensure_ascii=False)
        url = BASE + ruta
        body = carga.encode("utf-8")
    headers = {
        **_UA,
        "ApiKey": llave,
        "Request-Time": momento,
        "Signature": _firmar(secreto, llave, momento, carga),
        "Content-Type": "application/json",
    }
    req = urllib.request.Request(url, data=body, headers=headers, method=metodo)

    def llamada() -> Any:
        return _ok(_leer_json(req), False)

    from core import mexc_fila
    return mexc_fila.ejecutar(ruta, metodo, llamada)


def get_privado(ruta: str, llave: str, secreto: str, params: dict[str, Any] | None = None) -> Any:
    return _privado("GET", ruta, llave, secreto, params=params)


def post_privado(ruta: str, llave: str, secreto: str, cuerpo: Any) -> Any:
    return _privado("POST", ruta, llave, secreto, cuerpo=cuerpo)


def activos_futuros(llave: str, secreto: str) -> list[dict[str, Any]]:
    data = get_privado("/api/v1/private/account/assets", llave, secreto)
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    if isinstance(data, dict):
        return [data]
    raise MexcRechazo("MEXC no mostró la cuenta de futuros")


def activo_usdt(llave: str, secreto: str) -> dict[str, Any]:
    for row in activos_futuros(llave, secreto):
        if str(row.get("currency") or "").upper() == "USDT":
            return row
    raise MexcRechazo("La cuenta de futuros de MEXC no mostró USDT")


def peaje_de_llave(llave: str, secreto: str, symbol: str = "BTC_USDT") -> dict[str, float]:
    data = get_privado(
        "/api/v1/private/account/tiered_fee_rate",
        llave,
        secreto,
        params={"symbol": symbol},
    )
    if not isinstance(data, dict):
        raise MexcRechazo("MEXC no entregó el peaje de la llave")
    return {"maker": float(data.get("makerFee") or 0), "taker": float(data.get("takerFee") or 0)}


_CAMPOS_ORDEN = (
    "symbol", "price", "vol", "leverage", "side", "type", "openType", "positionId",
    "externalOid", "stopLossPrice", "takeProfitPrice", "positionMode", "reduceOnly",
)


def cuerpo_orden(cuerpo: dict[str, Any]) -> dict[str, Any]:
    """Deja en la orden solo los campos que MEXC recibe. Las marcas internas del ejército no salen."""
    return {clave: cuerpo[clave] for clave in _CAMPOS_ORDEN if clave in cuerpo and cuerpo[clave] is not None}


def id_de_orden(data: Any) -> str:
    """MEXC devuelve el número de la orden dentro de un objeto, o como texto en el camino anterior."""
    if isinstance(data, dict):
        valor = data.get("orderId")
        if valor is None:
            valor = data.get("id")
        return "" if valor is None else str(valor)
    if data is None:
        return ""
    return str(data)


def enviar_orden(llave: str, secreto: str, cuerpo: dict[str, Any]) -> Any:
    """Envía una orden de futuros por el camino actual de MEXC."""
    return post_privado(RUTA_ORDEN, llave, secreto, cuerpo_orden(cuerpo))


def modo_posicion(llave: str, secreto: str) -> int:
    """1 si la cuenta está en dos vías, 2 si está en una sola vía."""
    data = get_privado("/api/v1/private/position/position_mode", llave, secreto)
    if isinstance(data, dict):
        return int(data.get("positionMode") or 0)
    return int(data or 0)


def posiciones_abiertas(llave: str, secreto: str, symbol: str | None = None) -> list[dict[str, Any]]:
    params = {"symbol": symbol} if symbol else None
    data = get_privado("/api/v1/private/position/open_positions", llave, secreto, params=params)
    if data is None:
        return []
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    raise MexcRechazo("MEXC no mostró las posiciones de futuros")
