"""Lectura y manos hacia perpetuos de OKX. No imprime llaves."""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

import core.config as config

BASE = "https://www.okx.com"
_UA = {"User-Agent": "ShadowHarmy-OKX/1.0", "Content-Type": "application/json"}


class OkxRechazo(Exception):
    def __init__(self, mensaje: str, *, codigo: Any = None):
        super().__init__(mensaje)
        self.codigo = codigo


# El ejército ya habla de rechazos con este nombre.
MexcRechazo = OkxRechazo


def contrato_de_santo(santo: str) -> str:
    s = str(santo or "").upper().strip()
    if not s:
        return ""
    if s.endswith("-USDT-SWAP"):
        return s
    if s.endswith("_USDT"):
        s = s[: -len("_USDT")]
    elif s.endswith("USDT") and "-" not in s and "_" not in s:
        s = s[: -len("USDT")]
    if s.endswith("_LINEAL"):
        s = s[: -len("_LINEAL")]
        if s.endswith("USDT"):
            s = s[: -len("USDT")]
    return f"{s}-USDT-SWAP" if s else ""


def santo_de_contrato(symbol: str) -> str:
    s = str(symbol or "").upper().strip()
    if s.endswith("-USDT-SWAP"):
        return s[: -len("-USDT-SWAP")]
    if s.endswith("_USDT"):
        return s[: -len("_USDT")]
    return s


def frente_lineal(santo: str) -> str:
    base = santo_de_contrato(contrato_de_santo(santo))
    return f"{base}USDT_LINEAL" if base else ""


def _query(params: dict[str, Any] | None) -> str:
    if not params:
        return ""
    partes = []
    for clave, valor in params.items():
        if valor is None:
            continue
        partes.append(f"{clave}={urllib.parse.quote(str(valor), safe='')}")
    return "&".join(partes)


_desfase_s = 0.0
_reloj_listo = False
_reloj_visto = 0.0


def _asegurar_reloj() -> None:
    """Mantiene el reloj cerca de OKX. Si la primera lectura falla, se vuelve a intentar."""
    global _reloj_listo, _reloj_visto
    ahora = time.time()
    if _reloj_listo and ahora - _reloj_visto < 300:
        return
    _sincronizar_reloj()
    _reloj_listo = True
    _reloj_visto = ahora


def ahora_ms() -> int:
    """Hora de OKX, en milisegundos. El minuto cerrado se mide con el reloj de la casa."""
    _asegurar_reloj()
    return int((time.time() + _desfase_s) * 1000)


def _momento() -> str:
    ahora = datetime.now(timezone.utc).timestamp() + _desfase_s
    return datetime.fromtimestamp(ahora, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _sincronizar_reloj() -> None:
    """Ajusta el reloj de la firma con la hora pública de OKX. No pasa por la fila."""
    global _desfase_s
    req = urllib.request.Request(BASE + "/api/v5/public/time", headers=dict(_UA))
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        fila = (data.get("data") or [{}])[0]
        servidor = float(fila.get("ts") or 0) / 1000.0
    except Exception:
        return
    if servidor > 0:
        _desfase_s = servidor - datetime.now(timezone.utc).timestamp()


def _firmar(secreto: str, momento: str, metodo: str, camino: str, cuerpo: str) -> str:
    mensaje = f"{momento}{metodo}{camino}{cuerpo}".encode("utf-8")
    firma = hmac.new(secreto.encode("utf-8"), mensaje, hashlib.sha256).digest()
    return base64.b64encode(firma).decode("ascii")


def _leer(req: urllib.request.Request) -> dict[str, Any]:
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            crudo = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        crudo = exc.read().decode("utf-8", "replace")
        try:
            data = json.loads(crudo)
        except json.JSONDecodeError:
            raise OkxRechazo(f"OKX rechazó la lectura (http {exc.code})", codigo=exc.code) from None
        raise OkxRechazo(
            f"OKX rechazó la llave o la cuenta: {data.get('msg') or data.get('code') or exc.code}",
            codigo=data.get("code") or exc.code,
        ) from None
    except urllib.error.URLError as exc:
        raise OkxRechazo(f"OKX no respondió: {exc.reason}") from None
    try:
        data = json.loads(crudo)
    except json.JSONDecodeError:
        raise OkxRechazo("OKX devolvió una respuesta que no se puede leer") from None
    if not isinstance(data, dict):
        raise OkxRechazo("OKX devolvió una respuesta sin forma de cuenta")
    if str(data.get("code") or "0") != "0":
        raise OkxRechazo(
            f"OKX rechazó la llave o la cuenta: {data.get('msg') or data.get('code')}",
            codigo=data.get("code"),
        )
    return data


def get_publico(ruta: str, params: dict[str, Any] | None = None) -> Any:
    query = _query(params)
    url = BASE + ruta + (("?" + query) if query else "")
    req = urllib.request.Request(url, headers=dict(_UA))

    def llamada():
        return _leer(req).get("data")

    from core import okx_fila
    return okx_fila.ejecutar(ruta, "GET", llamada)


def _privado(metodo: str, ruta: str, llave: str, secreto: str, *, params=None, cuerpo=None) -> Any:
    frase = getattr(config, "OKX_API_PASSPHRASE", "") or ""
    if not llave or not secreto or not frase:
        raise OkxRechazo("Faltan la llave, el secreto o la frase de OKX en el sobre")
    query = _query(params) if metodo == "GET" else ""
    camino = ruta + (("?" + query) if query else "")
    cuerpo_txt = "" if cuerpo is None else json.dumps(cuerpo, separators=(",", ":"), ensure_ascii=False)

    def _armar() -> urllib.request.Request:
        momento = _momento()
        headers = {
            **_UA,
            "OK-ACCESS-KEY": llave,
            "OK-ACCESS-SIGN": _firmar(secreto, momento, metodo, camino, cuerpo_txt),
            "OK-ACCESS-TIMESTAMP": momento,
            "OK-ACCESS-PASSPHRASE": frase,
        }
        data = None if metodo == "GET" else cuerpo_txt.encode("utf-8")
        return urllib.request.Request(BASE + camino, data=data, headers=headers, method=metodo)

    _asegurar_reloj()

    def llamada():
        try:
            return _leer(_armar()).get("data")
        except OkxRechazo as exc:
            # 50102: el reloj de la firma se desfasó. Se corrige y se pide una sola vez.
            if str(getattr(exc, "codigo", "") or "") != "50102":
                raise
            global _reloj_visto
            _sincronizar_reloj()
            _reloj_visto = time.time()
            return _leer(_armar()).get("data")

    from core import okx_fila
    return okx_fila.ejecutar(ruta, metodo, llamada)


def get_privado(ruta: str, llave: str, secreto: str, params: dict[str, Any] | None = None) -> Any:
    return _privado("GET", ruta, llave, secreto, params=params)


def post_privado(ruta: str, llave: str, secreto: str, cuerpo: Any) -> Any:
    camino = str(ruta or "")
    cambia = "/api/v5/trade/" in camino or "set-leverage" in camino or "set-position-mode" in camino
    try:
        return _privado("POST", ruta, llave, secreto, cuerpo=cuerpo)
    finally:
        if cambia:
            olvidar_cuenta()


# Una lectura de dinero y una de posiciones sirven a Beru, Igris y Tusk
# mientras la casa no haya cambiado por una orden.
_CUENTA_S = 4.0
_candado_cuenta = threading.Lock()
_cuenta_gen = 0
_balance_visto: dict[str, Any] = {"ts": 0.0, "llave": "", "dato": None}
_posiciones_vistas: dict[str, Any] = {"ts": 0.0, "llave": "", "filas": None}


def olvidar_cuenta() -> None:
    """Olvida la foto. Una lectura que empezó antes no puede volver a guardarla."""
    global _cuenta_gen
    with _candado_cuenta:
        _cuenta_gen += 1
        _balance_visto["dato"] = None
        _posiciones_vistas["filas"] = None


def _detalle_usdt(llave: str, secreto: str) -> dict[str, Any]:
    data = get_privado("/api/v5/account/balance", llave, secreto, {"ccy": "USDT"})
    filas = data if isinstance(data, list) else []
    cuenta = filas[0] if filas and isinstance(filas[0], dict) else {}
    detalles = cuenta.get("details") if isinstance(cuenta.get("details"), list) else []
    for row in detalles:
        if isinstance(row, dict) and str(row.get("ccy") or "").upper() == "USDT":
            return {"cuenta": cuenta, "usdt": row}
    return {"cuenta": cuenta, "usdt": {}}


def activo_usdt(llave: str, secreto: str) -> dict[str, Any]:
    while True:
        ahora = time.time()
        with _candado_cuenta:
            visto = _balance_visto
            if visto["dato"] is not None and visto["llave"] == llave and ahora - float(visto["ts"] or 0) < _CUENTA_S:
                return dict(visto["dato"])
            gen = _cuenta_gen
        pack = _detalle_usdt(llave, secreto)
        usdt = pack["usdt"]
        cuenta = pack["cuenta"]
        equity = float(usdt.get("eq") or cuenta.get("totalEq") or 0)
        disponible = float(usdt.get("availBal") or usdt.get("availEq") or 0)
        dato = {
            "equity": equity,
            "availableBalance": disponible,
            "cashBalance": float(usdt.get("cashBal") or equity),
            "positionMargin": float(usdt.get("imr") or 0),
            "unrealized": float(usdt.get("upl") or 0),
        }
        with _candado_cuenta:
            if gen != _cuenta_gen:
                continue
            _balance_visto["ts"] = time.time()
            _balance_visto["llave"] = llave
            _balance_visto["dato"] = dict(dato)
        return dato


def modo_posicion(llave: str, secreto: str) -> int:
    """2 si la cuenta está en una sola vía."""
    data = get_privado("/api/v5/account/config", llave, secreto)
    fila = data[0] if isinstance(data, list) and data else {}
    modo = str((fila or {}).get("posMode") or "")
    if modo == "net_mode":
        return 2
    if modo == "long_short_mode":
        return 1
    return 0


def asegurar_modo_neto(llave: str, secreto: str) -> int:
    """Deja la cuenta en una sola vía. Si no puede, devuelve el modo que vio."""
    modo = modo_posicion(llave, secreto)
    if modo == 2:
        return 2
    try:
        post_privado("/api/v5/account/set-position-mode", llave, secreto, {"posMode": "net_mode"})
    except OkxRechazo:
        return modo_posicion(llave, secreto)
    return modo_posicion(llave, secreto)


def _posiciones_todas(llave: str, secreto: str) -> list[dict[str, Any]]:
    while True:
        ahora = time.time()
        with _candado_cuenta:
            visto = _posiciones_vistas
            if visto["filas"] is not None and visto["llave"] == llave and ahora - float(visto["ts"] or 0) < _CUENTA_S:
                return [dict(fila) for fila in visto["filas"]]
            gen = _cuenta_gen
        data = get_privado("/api/v5/account/positions", llave, secreto, {"instType": "SWAP"})
        salida = _armar_posiciones(data)
        with _candado_cuenta:
            if gen != _cuenta_gen:
                continue
            _posiciones_vistas["ts"] = time.time()
            _posiciones_vistas["llave"] = llave
            _posiciones_vistas["filas"] = [dict(fila) for fila in salida]
        return salida


def _armar_posiciones(data: Any) -> list[dict[str, Any]]:
    filas = data if isinstance(data, list) else []
    salida = []
    for row in filas:
        if not isinstance(row, dict):
            continue
        pos = float(row.get("pos") or 0)
        if pos == 0:
            continue
        salida.append({
            "symbol": str(row.get("instId") or ""),
            "positionType": 1 if pos > 0 else 2,
            "holdVol": abs(pos),
            "holdAvgPrice": float(row.get("avgPx") or 0),
            "openAvgPrice": float(row.get("avgPx") or 0),
            "unrealised": float(row.get("upl") or 0),
            "unrealized": float(row.get("upl") or 0),
            "realised": float(row.get("realizedPnl") or row.get("pnl") or 0),
            "openType": 2,
            "positionId": row.get("posId"),
            "leverage": row.get("lever"),
        })
    return salida


def posiciones_abiertas(llave: str, secreto: str, symbol: str | None = None) -> list[dict[str, Any]]:
    """Una lectura de la cuenta. Si piden un contrato, se recorta de esa misma foto."""
    filas = _posiciones_todas(llave, secreto)
    if not symbol:
        return filas
    pedido = str(symbol).upper()
    return [fila for fila in filas if str(fila.get("symbol") or "").upper() == pedido]


def peaje_de_llave(llave: str, secreto: str, symbol: str = "BTC-USDT-SWAP") -> dict[str, float]:
    data = get_privado(
        "/api/v5/account/trade-fee",
        llave,
        secreto,
        {"instType": "SWAP", "instId": contrato_de_santo(symbol) or symbol},
    )
    fila = data[0] if isinstance(data, list) and data else {}
    return {"maker": abs(float((fila or {}).get("maker") or 0)), "taker": abs(float((fila or {}).get("taker") or 0))}


def id_de_orden(data: Any) -> str:
    fila = data[0] if isinstance(data, list) and data else data
    if isinstance(fila, dict):
        return str(fila.get("ordId") or fila.get("orderId") or "")
    return "" if data is None else str(data)


def _lado_okx(cuerpo: dict[str, Any]) -> str:
    if cuerpo.get("side") in ("buy", "sell"):
        return str(cuerpo["side"])
    lado = int(cuerpo.get("side") or 0)
    return "buy" if lado in (1, 2) else "sell"


def enviar_orden(llave: str, secreto: str, cuerpo: dict[str, Any]) -> Any:
    """Manda una orden de mercado en una sola vía. Acepta el cuerpo que ya arma el ejército."""
    inst = str(cuerpo.get("instId") or cuerpo.get("symbol") or "")
    sz = cuerpo.get("sz", cuerpo.get("vol"))
    orden = {
        "instId": inst,
        "tdMode": "cross",
        "side": _lado_okx(cuerpo),
        "ordType": "market",
        "sz": str(sz),
    }
    if cuerpo.get("reduceOnly"):
        orden["reduceOnly"] = True
    orden["posSide"] = "net"
    sello = str(cuerpo.get("clOrdId") or cuerpo.get("externalOid") or "")
    if sello:
        limpio = "".join(ch for ch in sello if ch.isalnum())[:32]
        if limpio:
            orden["clOrdId"] = limpio
    leva = cuerpo.get("leverage") or cuerpo.get("lever")
    if leva and not orden.get("reduceOnly"):
        _poner_palanca(llave, secreto, inst, int(float(leva)))
    data = post_privado("/api/v5/trade/order", llave, secreto, orden)
    fila = data[0] if isinstance(data, list) and data else {}
    if str((fila or {}).get("sCode") or "0") != "0":
        raise OkxRechazo(
            f"OKX rechazó la llave o la cuenta: {(fila or {}).get('sMsg') or (fila or {}).get('sCode')}",
            codigo=(fila or {}).get("sCode"),
        )
    return fila


def _palanca_ya_puesta(exc: OkxRechazo) -> bool:
    texto = str(exc).lower()
    return "same" in texto or "already" in texto or "not modified" in texto


def _hay_que_bajar_palanca(exc: OkxRechazo) -> bool:
    texto = str(exc).lower()
    codigo = str(getattr(exc, "codigo", "") or "")
    if codigo in {"50011", "50061", "50102", "429"} or "too many" in texto or "timestamp" in texto:
        return False
    return any(frase in texto for frase in (
        "maximum position", "max position", "exceeds the maximum", "exceed the maximum",
        "leverage is too high", "leverage exceeds", "not within", "position tier",
    ))


_palanca_puesta: dict[str, int] = {}


def _probar_palanca(llave: str, secreto: str, inst: str, lev: int) -> bool:
    """True si OKX dejó esa palanca. False si hay que buscar una menor."""
    try:
        post_privado(
            "/api/v5/account/set-leverage",
            llave,
            secreto,
            {"instId": inst, "lever": str(lev), "mgnMode": "cross"},
        )
    except OkxRechazo as exc:
        if _palanca_ya_puesta(exc):
            return True
        if _hay_que_bajar_palanca(exc):
            return False
        raise
    return True


def _poner_palanca(llave: str, secreto: str, inst: str, pedida: int) -> None:
    """Pone la palanca máxima que quepa. Si no cabe, busca la mayor aceptada sin bajar de uno en uno."""
    lev = max(1, int(pedida))
    if _palanca_puesta.get(inst) == lev:
        return
    recordada = int(_palanca_puesta.get(inst) or 0)
    if _probar_palanca(llave, secreto, inst, lev):
        _palanca_puesta[inst] = lev
        return
    if recordada and recordada < lev and _probar_palanca(llave, secreto, inst, recordada):
        _palanca_puesta[inst] = recordada
        return
    piso, techo = 1, lev - 1
    mejor = 0
    while piso <= techo:
        medio = (piso + techo) // 2
        if _probar_palanca(llave, secreto, inst, medio):
            mejor = medio
            piso = medio + 1
        else:
            techo = medio - 1
    if mejor <= 0:
        raise OkxRechazo("OKX no aceptó ninguna palanca para este contrato.")
    _palanca_puesta[inst] = mejor


def orden_por_cliente(llave: str, secreto: str, inst_id: str, cl_ord_id: str) -> dict[str, Any] | None:
    """Busca una orden por su nombre propio. None si OKX no la tiene."""
    try:
        data = get_privado(
            "/api/v5/trade/order",
            llave,
            secreto,
            {"instId": inst_id, "clOrdId": cl_ord_id},
        )
    except OkxRechazo as exc:
        texto = str(exc).lower()
        if "51603" in str(getattr(exc, "codigo", "") or "") or "does not exist" in texto or "not exist" in texto:
            return None
        raise
    fila = data[0] if isinstance(data, list) and data else None
    if not isinstance(fila, dict) or not fila:
        return None
    return fila


def orden_por_id(llave: str, secreto: str, inst_id: str, order_id: str) -> dict[str, Any]:
    data = get_privado(
        "/api/v5/trade/order",
        llave,
        secreto,
        {"instId": inst_id, "ordId": order_id},
    )
    fila = data[0] if isinstance(data, list) and data else {}
    estado = str((fila or {}).get("state") or "")
    # El ejército reconoce 3 como ejecutada y 4 como cancelada.
    codigo = {"filled": 3, "canceled": 4, "cancelled": 4}.get(estado, 2)
    lleno = float((fila or {}).get("accFillSz") or 0)
    return {
        "state": codigo,
        "orderId": (fila or {}).get("ordId") or order_id,
        "dealAvgPrice": (fila or {}).get("avgPx") or 0,
        "dealVol": lleno,
        "parcial": codigo == 4 and lleno > 0,
        "takerFee": abs(float((fila or {}).get("fee") or 0)),
        "makerFee": 0,
    }


def velas_1m(contrato: str, cuantas: int = 300) -> list[dict[str, Any]]:
    """Velas de un minuto ya cerradas, de la más vieja a la más nueva."""
    faltan = max(1, int(cuantas))
    salida: list[dict[str, Any]] = []
    after = None
    while faltan > 0 and len(salida) < cuantas:
        limite = min(100, faltan)
        params: dict[str, Any] = {"instId": contrato, "bar": "1m", "limit": str(limite)}
        if after is not None:
            params["after"] = str(after)
        data = get_publico("/api/v5/market/history-candles", params)
        filas = data if isinstance(data, list) else []
        if not filas:
            break
        for fila in filas:
            if not isinstance(fila, list) or len(fila) < 5:
                continue
            # confirm 0: el minuto todavía corre. El papel solo camina el minuto cerrado.
            if len(fila) > 8 and str(fila[8]) == "0":
                continue
            salida.append({
                "t": int(fila[0]),
                "o": float(fila[1]),
                "h": float(fila[2]),
                "l": float(fila[3]),
                "c": float(fila[4]),
                "v": float(fila[5]) if len(fila) > 5 else 0.0,
            })
        after = filas[-1][0]
        faltan = cuantas - len(salida)
        if len(filas) < limite:
            break
    unicas = {int(v["t"]): v for v in salida}
    return [unicas[t] for t in sorted(unicas)]
