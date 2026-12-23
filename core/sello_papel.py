"""Sello del ejército de papel en OKX, para continuar después de un reinicio.

Guarda el frente de cada santo de Beru, su Iron, la ollita de los cierres,
los cierres que faltan por mandar y el estado de Igris.
Si el botón de apagado cerró todas las posiciones, el sello se descarta
para que el siguiente encendido empiece limpio.
"""
from __future__ import annotations

import os
import pickle
import threading
import time
from pathlib import Path
from typing import Any

CARPETA = Path(__file__).resolve().parents[1] / "data"
SELLO = CARPETA / "sello_papel_okx.pkl"
DESCARTE = CARPETA / "sello_papel_okx.descartar"
_CANDADO = threading.RLock()


def _leer() -> dict[str, Any]:
    if DESCARTE.exists():
        borrar()
        return {}
    try:
        with open(SELLO, "rb") as fh:
            dato = pickle.load(fh)
    except (OSError, pickle.UnpicklingError, EOFError, AttributeError, ImportError, ValueError):
        return {}
    return dato if isinstance(dato, dict) else {}


def _escribir(dato: dict[str, Any]) -> None:
    ultimo: Exception | None = None
    for _ in range(3):
        try:
            CARPETA.mkdir(parents=True, exist_ok=True)
            tmp = SELLO.with_suffix(".tmp")
            with open(tmp, "wb") as fh:
                pickle.dump(dato, fh, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, SELLO)
            return
        except (OSError, pickle.PicklingError) as exc:
            ultimo = exc
            time.sleep(0.05)
    del ultimo


def _sellado_cerrado() -> bool:
    from core import alto
    return alto.pedido() or DESCARTE.exists()


def guardar_beru(capitan: Any) -> None:
    with _CANDADO:
        _guardar_beru(capitan)


def _guardar_beru(capitan: Any) -> None:
    if _sellado_cerrado():
        return
    dato = _leer()
    dato["ts"] = time.time()
    dato["beru"] = {
        "vivos": dict(capitan.vivos),
        "minuto": dict(capitan._minuto),
        "bolsa": dict(capitan.bolsa),
        "ollita_cierre": dict(capitan._ollita_cierre),
        "pendiente_plano": set(capitan._pendiente_plano),
        "por_enviar": {k: list(v) for k, v in capitan._por_enviar.items()},
        "ordenes_preparadas": list(capitan.ordenes_preparadas),
        "espera_hasta": dict(getattr(capitan, "_espera_hasta", {}) or {}),
        "manos_trabadas": sorted(getattr(capitan, "_manos_trabadas", set()) or []),
        "sello_alinear": dict(getattr(capitan, "_sello_alinear", {}) or {}),
        "sello_resto": dict(getattr(capitan, "_sello_resto", {}) or {}),
    }
    _escribir(dato)


def cargar_beru(capitan: Any) -> int:
    with _CANDADO:
        return _cargar_beru(capitan)


def _cargar_beru(capitan: Any) -> int:
    beru = _leer().get("beru")
    if not isinstance(beru, dict):
        return 0
    vivos = beru.get("vivos")
    if isinstance(vivos, dict):
        capitan.vivos = dict(vivos)
    if isinstance(beru.get("minuto"), dict):
        capitan._minuto = dict(beru["minuto"])
    if isinstance(beru.get("bolsa"), dict):
        capitan.bolsa = dict(beru["bolsa"])
    if isinstance(beru.get("ollita_cierre"), dict):
        capitan._ollita_cierre = dict(beru["ollita_cierre"])
    if isinstance(beru.get("pendiente_plano"), (set, list)):
        capitan._pendiente_plano = set(beru["pendiente_plano"])
    if isinstance(beru.get("por_enviar"), dict):
        capitan._por_enviar = {k: list(v) for k, v in beru["por_enviar"].items()}
    if isinstance(beru.get("ordenes_preparadas"), list):
        capitan.ordenes_preparadas = list(beru["ordenes_preparadas"])
    if isinstance(beru.get("espera_hasta"), dict):
        capitan._espera_hasta = {str(k): float(v or 0) for k, v in beru["espera_hasta"].items()}
    if isinstance(beru.get("manos_trabadas"), (list, set)):
        capitan._manos_trabadas = {str(s).upper() for s in beru["manos_trabadas"]}
    if isinstance(beru.get("sello_alinear"), dict):
        capitan._sello_alinear = {str(k).upper(): str(v) for k, v in beru["sello_alinear"].items() if v}
    if isinstance(beru.get("sello_resto"), dict):
        capitan._sello_resto = {str(k): str(v) for k, v in beru["sello_resto"].items() if v}
    return len(capitan.vivos)


def guardar_igris(igris: Any) -> None:
    with _CANDADO:
        _guardar_igris(igris)


def _guardar_igris(igris: Any) -> None:
    if _sellado_cerrado():
        return
    if getattr(igris, "oficio", None) is None:
        return
    dato = _leer()
    dato["ts"] = time.time()
    dato["igris"] = {
        "oficio": igris.oficio,
        "ultimo_minuto": igris.ultimo_minuto,
        "precio_btc": igris.precio_btc,
        "inicial": igris.inicial,
        "ordenes_preparadas": list(igris.ordenes_preparadas),
        "objetivo_contratos": getattr(igris, "objetivo_contratos", None),
        "envio_pendiente": getattr(igris, "envio_pendiente", None),
        "espera_hasta": float(getattr(igris, "_espera_hasta", 0) or 0),
        "sello_ajuste": str(getattr(igris, "_sello_ajuste", "") or ""),
    }
    _escribir(dato)


def cargar_igris(igris: Any) -> bool:
    with _CANDADO:
        return _cargar_igris(igris)


def _cargar_igris(igris: Any) -> bool:
    dato = _leer().get("igris")
    if not isinstance(dato, dict) or dato.get("oficio") is None:
        return False
    igris.oficio = dato["oficio"]
    igris.ultimo_minuto = int(dato.get("ultimo_minuto") or 0)
    igris.precio_btc = float(dato.get("precio_btc") or 0)
    igris.inicial = dato.get("inicial")
    if isinstance(dato.get("ordenes_preparadas"), list):
        igris.ordenes_preparadas = list(dato["ordenes_preparadas"])
    if dato.get("objetivo_contratos") is not None:
        igris.objetivo_contratos = int(dato["objetivo_contratos"])
    if isinstance(dato.get("envio_pendiente"), dict):
        igris.envio_pendiente = dict(dato["envio_pendiente"])
    if dato.get("espera_hasta") is not None:
        igris._espera_hasta = float(dato.get("espera_hasta") or 0)
    if dato.get("sello_ajuste"):
        igris._sello_ajuste = str(dato.get("sello_ajuste") or "")
    return True


def descartar_al_reiniciar() -> None:
    """El apagado cerró las posiciones: el próximo encendido no retoma el sello."""
    with _CANDADO:
        try:
            CARPETA.mkdir(parents=True, exist_ok=True)
            DESCARTE.write_text(str(time.time()), encoding="utf-8")
        except OSError:
            pass


def borrar() -> None:
    with _CANDADO:
        for ruta in (SELLO, DESCARTE):
            try:
                ruta.unlink()
            except OSError:
                pass
