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
    from casa.puerta import _okx

    for nombre, fuente in (("bybit", _bybit), ("mexc", _mexc), ("okx", _okx)):
        texto = inspect.getsource(fuente)
        for otra in ("bybit", "mexc", "okx"):
            if otra == nombre:
                continue
            if f"casa.{otra}" in texto:
                _falla(f"{nombre} importa a {otra}")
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
    salida = medir({"casa": "okx"})
    if salida["casa"] != "okx" or not salida["sentada"]:
        _falla(f"okx no contestó como okx: {salida}")
    if "Razón de OKX" not in salida["texto"] or salida["vacia"]:
        _falla(f"okx no midió su razón: {salida['texto']}")
    if any(cifra in salida["texto"] for cifra in ("7.720", "7.540", "0,03")):
        _falla("okx usó el número de otra casa")
    razon = next(linea["valor"] for linea in salida["lineas"] if linea["nombre"] == "Razón")
    if float(razon.replace(".", "").replace(",", ".")) <= 1:
        _falla(f"la semilla no debería vaciar OKX: {razon}")
    print("OK ", salida["texto"])


def dos_santos_vacian_bybit() -> None:
    salida = medir({"casa": "bybit", "santos": 2})
    if not salida["vacia"]:
        _falla(f"dos Santos no vaciaron: {salida['texto']}")
    print("OK  dos Santos vacían Bybit")


def el_escudo_amortigua() -> None:
    sin = medir({"casa": "bybit"})
    con = medir({"casa": "bybit", "escudo": True, "precio_btc": 100, "caida_btc": 0.2})
    aire_sin = _numero(sin, "Aire que queda")
    aire_con = _numero(con, "Aire que queda")
    if aire_con <= aire_sin or "escudo inverso" not in con["texto"]:
        _falla(f"el escudo no amortiguó: {aire_sin} {aire_con} {con['texto']}")
    print(f"OK  escudo {aire_sin} -> {aire_con}")


def mexc_tambien_mide_la_semilla() -> None:
    salida = medir({"casa": "mexc", "caso": "semilla", "modo": "cruzado"})
    if "5,18" not in salida["texto"] or "7.720" in salida["texto"]:
        _falla(salida["texto"])
    if salida["vacia"]:
        _falla("la semilla cruzada de MEXC no debería vaciarse")
    print("OK ", salida["texto"])


def _numero(salida: dict, nombre: str) -> float:
    crudo = next(linea["valor"] for linea in salida["lineas"] if linea["nombre"] == nombre)
    return float(crudo.replace(".", "").replace(",", "."))


def main() -> None:
    las_funciones_no_se_citan()
    bybit_es_la_semilla()
    bybit_no_hace_de_aislado()
    mexc_aislado_y_cruzado()
    okx_no_pide_prestado()
    dos_santos_vacian_bybit()
    el_escudo_amortigua()
    mexc_tambien_mide_la_semilla()
    print("PUERTA EN PIE")


if __name__ == "__main__":
    main()
