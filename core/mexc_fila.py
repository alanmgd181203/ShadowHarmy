"""Fila común de las peticiones a MEXC.

El ejército y el panel oficial son procesos distintos y hablan con la misma
casa. Esta fila los pone en un solo turno: sale una petición a la vez,
con espacio entre una y otra, y primero pasa la de mayor importancia.

Orden de importancia:
0. Órdenes y cancelaciones, incluido el cierre del botón de apagado.
1. Consulta del estado de una orden.
2. Dinero y posiciones de la cuenta.
3. Velas que piden Beru e Igris.
4. Precios de los contratos que lee el puente.
5. Gráfica y lecturas de pantalla del panel oficial.

Una petición que lleva mucho tiempo esperando sube de importancia, para que
la gráfica no quede detenida para siempre.

Límites que publica MEXC para futuros:
- velas, dinero de la cuenta, posiciones, estado de órdenes y cancelaciones:
  20 veces cada 2 segundos;
- precios de los contratos: 10 veces cada 2 segundos;
- envío de órdenes, en el camino que MEXC documenta hoy: 4 veces cada 2 segundos;
- detalle de los contratos: 1 vez cada 5 segundos.

La fila deja una separación común por debajo de 20 cada 2 segundos, y además
respeta la separación propia de los precios, de las órdenes y del detalle.
Si MEXC responde que las peticiones son demasiado frecuentes, todos esperan
antes de volver a pedir. Una lectura se puede repetir después de esa espera.
Una orden no se repite sola, porque MEXC podría haberla recibido.
"""
from __future__ import annotations

import contextlib
import contextvars
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

import psutil

RAIZ = Path(__file__).resolve().parents[1]
CARPETA = RAIZ / "data" / "mexc_fila"
CANDADO = CARPETA / "turno.lock"
ESTADO = CARPETA / "estado.json"
BOLETOS = CARPETA / "boletos"

# 0.15 s entre salidas: unas 13 peticiones cada 2 segundos, por debajo de 20.
ESPACIO_S = 0.15
# El detalle de contratos admite 1 consulta cada 5 segundos.
ESPACIO_DETALLE_S = 5.1
# Los precios admiten 10 consultas cada 2 segundos.
ESPACIO_PRECIOS_S = 0.22
# El envío de órdenes admite 4 cada 2 segundos.
ESPACIO_ORDEN_S = 0.55


def _grupo_propio(ruta: str, metodo: str) -> tuple[str, float] | None:
    camino = str(ruta or "")
    if "/contract/detail" in camino:
        return "detalle", ESPACIO_DETALLE_S
    if "/contract/ticker" in camino:
        return "precios", ESPACIO_PRECIOS_S
    if str(metodo).upper() == "POST" and (
        camino.endswith("/private/order/submit") or camino.endswith("/private/order/create")
    ):
        return "orden", ESPACIO_ORDEN_S
    return None
ENVEJECER_S = 8.0

_prioridad_local: contextvars.ContextVar[int | None] = contextvars.ContextVar(
    "prioridad_mexc", default=None,
)


@contextlib.contextmanager
def prioridad(nivel: int) -> Iterator[None]:
    marca = _prioridad_local.set(int(nivel))
    try:
        yield
    finally:
        _prioridad_local.reset(marca)


def prioridad_de(ruta: str, metodo: str) -> int:
    marcada = _prioridad_local.get()
    if marcada is not None:
        return int(marcada)
    camino = str(ruta or "")
    if str(metodo).upper() == "POST":
        return 0
    if "/private/order/get/" in camino or "/private/order/external/" in camino:
        return 1
    if "/private/" in camino:
        if "history_" in camino:
            return 5
        return 2
    if "/contract/kline/" in camino:
        return 3
    if "/contract/ticker" in camino:
        return 4
    return 4


def _preparar() -> None:
    BOLETOS.mkdir(parents=True, exist_ok=True)
    if not CANDADO.exists():
        try:
            with open(CANDADO, "xb") as fh:
                fh.write(b"0")
        except FileExistsError:
            pass


def _bloquear(fh) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _soltar(fh) -> None:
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


def tomar_candado(ruta: Path):
    """Toma un candado exclusivo y devuelve el archivo abierto, o None si otro lo tiene."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if not ruta.exists():
        try:
            with open(ruta, "xb") as fh:
                fh.write(b"0")
        except FileExistsError:
            pass
    fh = open(ruta, "r+b")
    if _bloquear(fh):
        return fh
    fh.close()
    return None


def soltar_candado(fh) -> None:
    if fh is None:
        return
    _soltar(fh)
    try:
        fh.close()
    except OSError:
        pass


def _leer_estado() -> dict[str, Any]:
    try:
        data = json.loads(ESTADO.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _escribir_estado(estado: dict[str, Any]) -> None:
    tmp = ESTADO.with_suffix(f".{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(estado), encoding="utf-8")
        os.replace(tmp, ESTADO)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass


def _vivo(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        return psutil.pid_exists(pid)
    except Exception:
        return True


def _boletos() -> list[dict[str, Any]]:
    salida = []
    try:
        archivos = list(BOLETOS.glob("*.json"))
    except OSError:
        return salida
    for archivo in archivos:
        try:
            dato = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(dato, dict):
            continue
        if not _vivo(int(dato.get("pid") or 0)):
            try:
                archivo.unlink()
            except OSError:
                pass
            continue
        dato["archivo"] = archivo.name
        salida.append(dato)
    return salida


def _clave(boleto: dict[str, Any], ahora: float) -> tuple[float, float]:
    espera = max(0.0, ahora - float(boleto.get("creado") or ahora))
    efectiva = float(boleto.get("prioridad") or 0) - espera / ENVEJECER_S
    return efectiva, float(boleto.get("creado") or ahora)


def _puede_salir(boleto: dict[str, Any], estado: dict[str, Any], ahora: float) -> bool:
    propio = _grupo_propio(str(boleto.get("ruta") or ""), str(boleto.get("metodo") or "GET"))
    if propio is not None:
        clave, espacio = propio
        if float(estado.get(clave) or 0) + espacio > ahora:
            return False
    return True


def _es_mi_turno(nombre: str) -> bool:
    ahora = time.time()
    estado = _leer_estado()
    boletos = [b for b in _boletos() if b.get("archivo") == nombre or _puede_salir(b, estado, ahora)]
    if not boletos:
        return True
    primero = min(boletos, key=lambda b: _clave(b, ahora))
    return primero.get("archivo") == nombre


def es_frecuencia(exc: BaseException) -> bool:
    codigo = getattr(exc, "codigo", None)
    texto = str(exc).lower()
    if str(codigo) in ("510", "429", "501"):
        return True
    return "too frequent" in texto or "http 429" in texto or "system busy" in texto


class Turno:
    def __init__(self, ruta: str, metodo: str):
        self.ruta = str(ruta or "")
        self.metodo = str(metodo or "GET").upper()
        self.prioridad = prioridad_de(self.ruta, self.metodo)
        self.nombre = f"{time.time():.6f}_{os.getpid()}_{uuid.uuid4().hex[:8]}.json"
        self.fh = None

    def __enter__(self) -> "Turno":
        _preparar()
        boleto = BOLETOS / self.nombre
        boleto.write_text(json.dumps({
            "pid": os.getpid(),
            "prioridad": self.prioridad,
            "creado": time.time(),
            "ruta": self.ruta[:120],
            "metodo": self.metodo,
        }), encoding="utf-8")
        try:
            while True:
                fh = tomar_candado(CANDADO)
                if fh is None:
                    time.sleep(0.03)
                    continue
                if not _es_mi_turno(self.nombre):
                    soltar_candado(fh)
                    time.sleep(0.03)
                    continue
                estado = _leer_estado()
                ahora = time.time()
                espera = float(estado.get("pausa_hasta") or 0) - ahora
                espera = max(espera, float(estado.get("ultima") or 0) + ESPACIO_S - ahora)
                propio = _grupo_propio(self.ruta, self.metodo)
                if propio is not None:
                    clave, espacio = propio
                    espera = max(espera, float(estado.get(clave) or 0) + espacio - ahora)
                if espera > 0:
                    soltar_candado(fh)
                    time.sleep(min(espera, 0.5))
                    continue
                self.fh = fh
                return self
        except BaseException:
            self._quitar_boleto()
            raise

    def anotar_salida(self) -> None:
        estado = _leer_estado()
        ahora = time.time()
        estado["ultima"] = ahora
        propio = _grupo_propio(self.ruta, self.metodo)
        if propio is not None:
            estado[propio[0]] = ahora
        _escribir_estado(estado)

    def anotar_frecuencia(self) -> float:
        estado = _leer_estado()
        golpes = int(estado.get("golpes") or 0) + 1
        pausa = min(30.0, 2.0 * (2 ** (golpes - 1)))
        estado["golpes"] = golpes
        estado["pausa_hasta"] = time.time() + pausa
        _escribir_estado(estado)
        return pausa

    def anotar_bien(self) -> None:
        estado = _leer_estado()
        if estado.get("golpes"):
            estado["golpes"] = 0
            _escribir_estado(estado)

    def _quitar_boleto(self) -> None:
        try:
            (BOLETOS / self.nombre).unlink()
        except OSError:
            pass

    def __exit__(self, *exc) -> None:
        soltar_candado(self.fh)
        self.fh = None
        self._quitar_boleto()


def ejecutar(ruta: str, metodo: str, llamada):
    """Pasa la llamada por la fila. Repite solo lecturas si MEXC pidió bajar la frecuencia."""
    lectura = str(metodo).upper() == "GET"
    intentos = 3 if lectura else 1
    ultimo: BaseException | None = None
    for intento in range(intentos):
        with Turno(ruta, metodo) as turno:
            turno.anotar_salida()
            try:
                resultado = llamada()
            except Exception as exc:
                ultimo = exc
                if es_frecuencia(exc):
                    turno.anotar_frecuencia()
                    if lectura and intento + 1 < intentos:
                        continue
                raise
            turno.anotar_bien()
            return resultado
    if ultimo is not None:
        raise ultimo
    raise RuntimeError("MEXC no respondió")
