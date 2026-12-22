"""Fila común de las peticiones a OKX.

El ejército y el panel son procesos distintos. Esta fila deja salir
una petición a la vez, con un espacio corto entre una y otra.
"""
from __future__ import annotations

import contextlib
import json
import os
import time
from pathlib import Path
from typing import Any, Iterator

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "data" / "okx_fila"
CANDADO = CARPETA / "turno.lock"
ESTADO = CARPETA / "estado.json"
ESPACIO_S = 0.12


def tomar_candado(ruta: Path):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if not ruta.exists():
        try:
            with open(ruta, "xb") as fh:
                fh.write(b"0")
        except FileExistsError:
            pass
    fh = open(ruta, "r+b")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except OSError:
        fh.close()
        return None


def soltar_candado(fh) -> None:
    if fh is None:
        return
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass
    try:
        fh.close()
    except OSError:
        pass


def _estado() -> dict[str, Any]:
    try:
        data = json.loads(ESTADO.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _guardar(estado: dict[str, Any]) -> None:
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_suffix(f".{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(estado), encoding="utf-8")
        os.replace(tmp, ESTADO)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass


@contextlib.contextmanager
def prioridad(_nivel: int) -> Iterator[None]:
    yield


def es_frecuencia(exc: BaseException) -> bool:
    texto = str(exc).lower()
    codigo = str(getattr(exc, "codigo", "") or "")
    return codigo in {"50011", "50061", "429"} or "too many requests" in texto or "rate limit" in texto


def ejecutar(ruta: str, metodo: str, llamada):
    del ruta, metodo
    ultimo: BaseException | None = None
    for intento in range(3):
        while True:
            fh = tomar_candado(CANDADO)
            if fh is None:
                time.sleep(0.03)
                continue
            estado = _estado()
            espera = float(estado.get("ultima") or 0) + ESPACIO_S - time.time()
            if espera > 0:
                soltar_candado(fh)
                time.sleep(min(espera, 0.4))
                continue
            estado["ultima"] = time.time()
            _guardar(estado)
            try:
                return llamada()
            except Exception as exc:
                ultimo = exc
                if es_frecuencia(exc) and intento < 2:
                    time.sleep(0.4 * (intento + 1))
                    break
                raise
            finally:
                soltar_candado(fh)
    if ultimo is not None:
        raise ultimo
    raise RuntimeError("OKX no respondió")
