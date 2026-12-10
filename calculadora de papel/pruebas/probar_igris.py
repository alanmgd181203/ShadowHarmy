"""Igris de papel. Espera el paso de BTC. No sigue a la moneda vela por vela."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.igris import Igris  # noqa: E402
from casa.puerta import medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float, b: float, nombre: str) -> None:
    if abs(float(a) - b) > 1e-6:
        _falla(f"{nombre}: salio {a}, debia {b}")


def el_paso_no_es_el_de_la_moneda() -> None:
    h = Igris(100)
    h.tomo(30)
    if h.ver(99.1) != 0 or h.cara != 0 or h.pasos != 0:
        _falla("un 0,9 ya lo movio")
    if abs(h.pendiente - 30) > 1e-9:
        _falla("olvido lo tomado")
    h.ver(99)
    if h.lado != "short" or h.pasos != 1:
        _falla("no se puso corto al uno")
    _cerca(h.cara, 30, "la cara es el neto, no otra bolsa")
    _cerca(h.entrada, 99, "entra en el paso, no en el cierre de la moneda")
    if not h.beru_sigue:
        _falla("apago a Beru")
    salto = Igris(100)
    salto.tomo(10)
    salto.ver(97)
    if salto.pasos != 1 or abs(salto.cara - 10) > 1e-6:
        _falla(f"el salto multiplico el neto: {salto.cara} pasos {salto.pasos}")
    salto.ver(salto.ancla * 0.99)
    if abs(salto.cara - 10) > 1e-6:
        _falla("un paso sin nada que cambiar lo agrando")
    junto = Igris(100)
    junto.tomo(4)
    junto.ver(99)
    junto.tomo(4)
    junto.ver(99 * 0.99)
    _cerca(junto.cara, 8, "suma los dos netos")
    if junto.entrada < 90 or junto.entrada > 99:
        _falla(f"el promedio se hundio a {junto.entrada}")
    print("OK  espera el uno por ciento y no multiplica el salto")


def suelta_y_no_abre_dos_patas() -> None:
    h = Igris(100)
    h.tomo(10)
    h.ver(99)
    h.solto(4)
    h.ver(99 * 1.01)
    if h.lado != "short" or abs(h.cara - 6) > 1e-6:
        _falla(f"no redujo el corto: {h.lado} {h.cara}")
    h.solto(10)
    h.ver(h.ancla * 1.01)
    if h.lado != "long" or abs(h.cara - 4) > 1e-6:
        _falla(f"abrio dos patas: {h.lado} {h.cara}")
    print("OK  suelta reduce el corto y lo que sobra queda en un solo largo")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return linea["valor"]
    _falla(f"falta {nombre}")
    return ""


def en_la_cinta() -> None:
    solo = medir({"casa": "bybit", "camino": "racha", "aire": 80, "igris": True})
    if solo["vacia"] or _cifra(solo, "Peor aire") != "56,76" or _cifra(solo, "Al cierre") != "90,07":
        _falla(solo["texto"])
    if _cifra(solo, "Igris") != "corto" or _cifra(solo, "Cara") != "59":
        _falla(str(solo["lineas"]))
    if "no se vendió" not in solo["texto"] or "Beru no se apaga" not in solo["texto"]:
        _falla(solo["texto"])
    diez = medir({"casa": "bybit", "camino": "racha", "igris": True})
    if not diez["vacia"] or "-13,24" not in diez["texto"] or "no deshace" not in diez["texto"]:
        _falla(diez["texto"])
    normal = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal", "iron": True, "igris": True})
    if _cifra(normal, "Al cierre") != "80,71" or _cifra(normal, "Cara") != "0,60":
        _falla(normal["texto"])
    if "ganancia de 0,12" not in normal["texto"] or "no condenó moneda" not in normal["texto"]:
        _falla(normal["texto"])
    sin = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal"})
    if _cifra(sin, "Al cierre") != "80,60":
        _falla("sin Igris se movio el aire de Beru")
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "igris": True, "modo": "cruzado"})
    quieto = medir({"casa": "mexc", "camino": "racha", "aire": 80, "modo": "cruzado"})
    if _cifra(mexc, "Peor aire") != _cifra(quieto, "Peor aire") or "no se mezcla" not in mexc["texto"]:
        _falla(mexc["texto"])
    okx = medir({"casa": "okx", "camino": "racha", "aire": 80, "igris": True})
    if _cifra(okx, "Peor aire") != "56,76" or "razón" not in okx["texto"]:
        _falla(okx["texto"])
    print("OK  con ochenta el peor aire es 56,76 y al cierre 90,07  diez se vacía  MEXC no mezcla")


def main() -> None:
    el_paso_no_es_el_de_la_moneda()
    suelta_y_no_abre_dos_patas()
    en_la_cinta()
    print("IGRIS EN PIE")


if __name__ == "__main__":
    main()
