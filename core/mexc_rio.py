"""Río de velas de un minuto de MEXC.

MEXC manda por un canal continuo las velas de un minuto de cada contrato.
Los 197 santos de Beru y BTC_USDT de Igris caben en una sola conexión:
MEXC aceptó esas suscripciones juntas en la prueba de este río.

Un solo proceso sostiene el río, sea el ejército o el panel oficial.
Las velas quedan guardadas para que el otro proceso las lea sin volver a
preguntarle a MEXC.

La consulta directa de velas queda como muleta: se usa para cargar el
historial la primera vez, para recuperar los minutos perdidos cuando el río
se corta y cuando el río no está llegando.

Las velas se guardan con el precio tal como lo da MEXC. La escala de cada
santo se aplica al leerlas, igual que en la consulta directa.
"""
from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from core import mexc_fila

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "data" / "mexc_velas"
ESTADO = CARPETA / "rio.json"
CANDADO_DUENO = CARPETA / "dueno.lock"
URL = "wss://contract.mexc.com/edge"
GUARDAR = 2000
LATIDO_VIVO_S = 8.0
CAMPAMENTO = 8

_arranque = threading.Lock()
_hilo: threading.Thread | None = None
_memoria: dict[str, dict[int, dict[str, Any]]] = {}
_meta: dict[str, dict[str, Any]] = {}
_sucios: set[str] = set()
_candado_memoria = threading.RLock()
_dueno = None


def _contrato_limpio(contrato: str) -> str:
    return "".join(ch for ch in str(contrato or "").upper() if ch.isalnum() or ch in "_-")


def _archivo(contrato: str) -> Path:
    return CARPETA / f"{_contrato_limpio(contrato)}.json"


def _candado_archivo(contrato: str) -> Path:
    return CARPETA / f"{_contrato_limpio(contrato)}.lock"


def _leer_json(ruta: Path) -> dict[str, Any]:
    try:
        data = json.loads(ruta.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _escribir_json(ruta: Path, dato: dict[str, Any]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name(f"{ruta.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(dato, separators=(",", ":")), encoding="utf-8")
    for _ in range(5):
        try:
            os.replace(tmp, ruta)
            return
        except PermissionError:
            time.sleep(0.05)
    try:
        tmp.unlink()
    except OSError:
        pass


def estado_rio() -> dict[str, Any]:
    return _leer_json(ESTADO)


def rio_vivo() -> bool:
    estado = estado_rio()
    if not estado.get("conectado"):
        return False
    return time.time() - float(estado.get("latido") or 0) <= LATIDO_VIVO_S


def _suscrito(contrato: str) -> bool:
    estado = estado_rio()
    return _contrato_limpio(contrato) in set(estado.get("suscritos") or [])


def _cargar_disco(contrato: str) -> dict[str, Any]:
    return _leer_json(_archivo(contrato))


def _vela_de_disco(fila: Any) -> dict[str, Any] | None:
    if not isinstance(fila, dict):
        return None
    try:
        t = int(fila.get("t") or 0)
    except (TypeError, ValueError):
        return None
    if t <= 0:
        return None
    if t < 10_000_000_000:
        t *= 1000
    return {
        "t": t,
        "o": float(fila.get("o") or 0),
        "h": float(fila.get("h") or 0),
        "l": float(fila.get("l") or 0),
        "c": float(fila.get("c") or 0),
        "v": float(fila.get("v") or 0),
    }


def leer_guardadas(contrato: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    dato = _cargar_disco(contrato)
    velas = []
    for fila in dato.get("velas") or []:
        vela = _vela_de_disco(fila)
        if vela is not None:
            velas.append(vela)
    velas.sort(key=lambda v: v["t"])
    meta = {
        "historial": bool(dato.get("historial")),
        "generacion": int(dato.get("generacion") or 0),
        "desde": int(dato.get("desde") or 0),
        "historia_corta": bool(dato.get("historia_corta")),
    }
    return velas, meta


def _fusionar_en_disco(contrato: str, velas: list[dict[str, Any]], *, historial: bool | None = None,
                       generacion: int | None = None, desde: int | None = None,
                       pedido_en: float | None = None, historia_corta: bool = False) -> None:
    nombre = _contrato_limpio(contrato)
    if not nombre:
        return
    candado_ruta = _candado_archivo(nombre)
    fh = None
    for _ in range(100):
        fh = mexc_fila.tomar_candado(candado_ruta)
        if fh is not None:
            break
        time.sleep(0.02)
    if fh is None:
        return
    try:
        dato = _cargar_disco(nombre)
        por_t: dict[int, dict[str, Any]] = {}
        for fila in dato.get("velas") or []:
            vela = _vela_de_disco(fila)
            if vela is not None:
                por_t[vela["t"]] = vela
        rio_despues = pedido_en is not None and float(dato.get("rio_escrito") or 0) > float(pedido_en)
        ultima_guardada = max(por_t) if por_t else 0
        for fila in velas:
            vela = _vela_de_disco(fila)
            if vela is None:
                continue
            # Si el río actualizó la vela mientras la consulta directa venía en camino,
            # se conserva lo que mandó el río.
            if rio_despues and vela["t"] >= ultima_guardada and vela["t"] in por_t:
                continue
            por_t[vela["t"]] = vela
        orden = [por_t[t] for t in sorted(por_t)][-GUARDAR:]
        salida = {
            "contrato": nombre,
            "historial": bool(dato.get("historial")) if historial is None else bool(historial),
            "generacion": int(dato.get("generacion") or 0) if generacion is None else int(generacion),
            "desde": int(dato.get("desde") or 0) if desde is None else int(desde),
            "actualizado": time.time(),
            "rio_escrito": time.time() if pedido_en is None else float(dato.get("rio_escrito") or 0),
            "historia_corta": bool(dato.get("historia_corta")) or bool(historia_corta),
            "velas": orden,
        }
        if orden and salida["desde"] <= 0:
            salida["desde"] = orden[0]["t"]
        _escribir_json(_archivo(nombre), salida)
    finally:
        mexc_fila.soltar_candado(fh)


def guardar_historial(contrato: str, velas: list[dict[str, Any]], desde_ms: int | None = None,
                      pedido_en: float | None = None, historia_corta: bool = False) -> None:
    """Guarda las velas que trajo la consulta directa, para no repetirla."""
    estado = estado_rio()
    generacion = int(estado.get("generacion") or 0)
    inicio = None
    if velas:
        inicio = min(int(v.get("t") or 0) for v in velas)
        if 0 < inicio < 10_000_000_000:
            inicio *= 1000
    if desde_ms is not None:
        pedido = int(desde_ms)
        if 0 < pedido < 10_000_000_000:
            pedido *= 1000
        inicio = pedido if inicio is None else min(inicio, pedido)
    previo = _cargar_disco(contrato)
    previo_desde = int(previo.get("desde") or 0)
    if previo_desde > 0 and inicio is not None:
        inicio = min(inicio, previo_desde)
    _fusionar_en_disco(
        contrato, velas, historial=True, generacion=generacion, desde=inicio,
        pedido_en=pedido_en if pedido_en is not None else time.time(),
        historia_corta=historia_corta,
    )


def historial_util(contrato: str, cuantas: int, desde_ms: int | None) -> list[dict[str, Any]] | None:
    """Velas guardadas si el río está vivo y el historial cubre lo pedido.

    Devuelve None cuando hace falta la muleta de la consulta directa.
    """
    if not rio_vivo() or not _suscrito(contrato):
        return None
    velas, meta = leer_guardadas(contrato)
    if not velas or not meta["historial"]:
        return None
    if meta["generacion"] != int(estado_rio().get("generacion") or 0):
        return None
    if desde_ms is not None:
        pedido = int(desde_ms)
        if 0 < pedido < 10_000_000_000:
            pedido *= 1000
        if meta["desde"] <= 0 or meta["desde"] > pedido + 60_000:
            return None
    elif len(velas) < max(1, int(cuantas)) and not meta["historia_corta"]:
        return None
    if desde_ms is None:
        return velas[-max(1, int(cuantas)):]
    return velas


def contratos_del_ejercito() -> list[str]:
    """BTC_USDT de Igris primero, y después los santos en el orden del ranking final."""
    contratos = ["BTC_USDT"]
    try:
        from core.beru_mexc_capitan import ranking
        for fila in ranking():
            contrato = str(fila.get("contrato") or "").upper()
            if contrato and contrato not in contratos:
                contratos.append(contrato)
    except Exception:
        pass
    return contratos


def _tomar_dueno() -> bool:
    global _dueno
    if _dueno is not None:
        return True
    fh = mexc_fila.tomar_candado(CANDADO_DUENO)
    if fh is None:
        return False
    _dueno = fh
    return True


def _publicar_estado(**cambios: Any) -> None:
    estado = estado_rio()
    estado.update(cambios)
    estado["pid"] = os.getpid()
    estado["latido"] = time.time()
    try:
        _escribir_json(ESTADO, estado)
    except OSError:
        pass


def _recibir(msg: dict[str, Any]) -> None:
    if str(msg.get("channel") or "") != "push.kline":
        return
    data = msg.get("data")
    if not isinstance(data, dict):
        return
    if str(data.get("interval") or "Min1") != "Min1":
        return
    contrato = _contrato_limpio(str(msg.get("symbol") or data.get("symbol") or ""))
    if not contrato:
        return
    try:
        t = int(data.get("t") or 0)
        vela = {
            "t": t * 1000 if t < 10_000_000_000 else t,
            "o": float(data.get("o") or 0),
            "h": float(data.get("h") or 0),
            "l": float(data.get("l") or 0),
            "c": float(data.get("c") or 0),
            "v": float(data.get("q") or data.get("v") or 0),
        }
    except (TypeError, ValueError):
        return
    if vela["t"] <= 0:
        return
    with _candado_memoria:
        _memoria.setdefault(contrato, {})[vela["t"]] = vela
        _sucios.add(contrato)


def _volcar() -> None:
    with _candado_memoria:
        pendientes = list(_sucios)
        _sucios.clear()
        copia = {c: list(_memoria.get(c, {}).values()) for c in pendientes}
        for c in pendientes:
            _memoria[c] = {}
    for contrato, velas in copia.items():
        if velas:
            _fusionar_en_disco(contrato, velas)


async def _ping(ws) -> None:
    while True:
        await asyncio.sleep(15)
        await ws.send(json.dumps({"method": "ping"}))


async def _latido(suscritos: list[str]) -> None:
    while True:
        _publicar_estado(conectado=True, suscritos=suscritos)
        await asyncio.to_thread(_volcar)
        await asyncio.sleep(1)


async def _conexion(contratos: list[str]) -> None:
    import websockets

    espera = 3.0
    while True:
        suscritos: list[str] = []
        tareas: list[asyncio.Task] = []
        try:
            async with websockets.connect(URL, open_timeout=20, ping_interval=None, max_size=2**22) as ws:
                estado = estado_rio()
                generacion = int(estado.get("generacion") or 0) + 1
                _publicar_estado(conectado=True, generacion=generacion, suscritos=[])
                for i, contrato in enumerate(contratos):
                    await ws.send(json.dumps({
                        "method": "sub.kline",
                        "param": {"symbol": contrato, "interval": "Min1"},
                    }))
                    suscritos.append(contrato)
                    # Las suscripciones salen por campamentos de 8, con una pausa entre campamentos.
                    if (i + 1) % CAMPAMENTO == 0:
                        await asyncio.sleep(0.25)
                        _publicar_estado(conectado=True, suscritos=list(suscritos))
                _publicar_estado(conectado=True, suscritos=list(suscritos))
                tareas = [
                    asyncio.create_task(_ping(ws)),
                    asyncio.create_task(_latido(list(suscritos))),
                ]
                espera = 3.0
                async for raw in ws:
                    if isinstance(raw, bytes):
                        raw = raw.decode("utf-8", "replace")
                    try:
                        msg = json.loads(raw)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(msg, dict):
                        _recibir(msg)
        except Exception:
            pass
        finally:
            for tarea in tareas:
                tarea.cancel()
            _volcar()
            _publicar_estado(conectado=False, suscritos=[])
        await asyncio.sleep(espera)
        espera = min(30.0, espera * 1.5)


def _correr(contratos: list[str]) -> None:
    try:
        asyncio.run(_conexion(contratos))
    finally:
        global _dueno
        mexc_fila.soltar_candado(_dueno)
        _dueno = None


def _vigilar_dueno(contratos: list[str]) -> None:
    """Si el proceso que sostenía el río se apaga, este proceso lo toma."""
    global _hilo
    while True:
        if _hilo is not None and _hilo.is_alive():
            return
        if _tomar_dueno():
            _hilo = threading.Thread(target=_correr, args=(contratos,), name="rio-velas-mexc", daemon=True)
            _hilo.start()
            return
        time.sleep(5)


def asegurar_rio() -> None:
    """Abre el río de velas si nadie lo sostiene. No despierta generales ni manda órdenes."""
    with _arranque:
        if getattr(asegurar_rio, "_iniciado", False):
            return
        asegurar_rio._iniciado = True  # type: ignore[attr-defined]
        contratos = contratos_del_ejercito()
        threading.Thread(
            target=_vigilar_dueno, args=(contratos,), name="dueno-rio-mexc", daemon=True,
        ).start()
