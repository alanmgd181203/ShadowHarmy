"""La puerta no mezcla casas. Cada una cuenta con lo suyo."""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.puerta import _bybit, _mexc, medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def las_funciones_no_se_citan() -> None:
    if "mexc" in inspect.getsource(_bybit).lower():
        _falla("Bybit cita a MEXC")
    if "bybit" in inspect.getsource(_mexc).lower():
        _falla("MEXC cita a Bybit")
    print("OK  cada casa no cita a la otra")


def bybit_es_la_semilla() -> None:
    salida = medir({"casa": "bybit"})
    if salida["casa"] != "bybit" or not salida["sentada"]:
        _falla(f"bybit no contestó como bybit: {salida}")
    if "5,18" not in salida["texto"] or "4,82" not in salida["texto"]:
        _falla(f"la semilla no salió: {salida['texto']}")
    if "7.720" in salida["texto"] or salida["vacia"]:
        _falla("bybit se contaminó")
    print("OK ", salida["texto"])


def bybit_no_hace_de_aislado() -> None:
    try:
        medir({"casa": "bybit", "modo": "isolated"})
    except ValueError as exc:
        if "solo mide cruzado" not in str(exc):
            _falla(str(exc))
        print("OK  bybit rechaza el aislado")
        return
    _falla("bybit aceptó el aislado")


def mexc_aislado_y_cruzado() -> None:
    aislado = medir({"casa": "mexc"})
    cruzado = medir({"casa": "mexc", "modo": "cruzado"})
    if aislado["casa"] != "mexc" or "7.720" not in aislado["texto"]:
        _falla(f"aislado: {aislado['texto']}")
    if "7.540" not in cruzado["texto"]:
        _falla(f"cruzado: {cruzado['texto']}")
    if "5,18" in aislado["texto"] or "5,18" in cruzado["texto"]:
        _falla("mexc usó la herida de bybit")
    print("OK ", aislado["texto"])
    print("OK ", cruzado["texto"])


def okx_no_pide_prestado() -> None:
    salida = medir({"casa": "okx", "aire": 10, "contratos": 10000})
    if salida["sentada"] or salida["lineas"] or salida["vacia"] is not None:
        _falla(f"okx midió: {salida}")
    if any(cifra in salida["texto"] for cifra in ("5,18", "7.720", "7.540")):
        _falla("okx inventó una cifra")
    print("OK ", salida["texto"])


def main() -> None:
    las_funciones_no_se_citan()
    bybit_es_la_semilla()
    bybit_no_hace_de_aislado()
    mexc_aislado_y_cruzado()
    okx_no_pide_prestado()
    print("PUERTA EN PIE")


if __name__ == "__main__":
    main()
