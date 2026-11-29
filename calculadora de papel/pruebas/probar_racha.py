"""La racha guardada de LTC. Los precios no se inventan y no se vuelven a pedir."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.puerta import medir  # noqa: E402
from casa.racha import caminar, cargar  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def la_cinta_esta_guardada() -> None:
    okx = cargar("okx")
    mexc = cargar("mexc")
    if len(okx["velas"]) != 60 or len(mexc["velas"]) != 60:
        _falla("la cinta no trae las sesenta velas")
    if okx["velas"][0]["o"] != 124.36 or min(v["l"] for v in okx["velas"]) != 51.35:
        _falla("la cinta de OKX no es la guardada")
    if min(v["l"] for v in mexc["velas"]) != 52.29:
        _falla("la cinta de MEXC no es la guardada")
    tocados = []
    for paso in caminar(okx["velas"], 0.01):
        tocados.extend(paso["nuevas"])
    if len(tocados) != 59:
        _falla(f"peldaños {len(tocados)}")
    print("OK  cinta guardada 59 peldaños  mínimo 51.35")


def diez_dolares_mueren_en_la_punalada() -> None:
    salida = medir({"casa": "bybit", "camino": "racha"})
    if not salida["vacia"] or "51,35" not in salida["texto"] or "-12,48" not in salida["texto"]:
        _falla(salida["texto"])
    if "cinta de OKX" not in salida["texto"] or "cuenta es la de Bybit" not in salida["texto"]:
        _falla("bybit no dijo de quién es la cinta")
    if "no deshace" not in salida["texto"] or "19,27" not in salida["texto"]:
        _falla("el cierre no quedó separado del vaciado")
    print("OK ", salida["lineas"])


def con_ochenta_sobrevive() -> None:
    salida = medir({"casa": "bybit", "camino": "racha", "aire": 80})
    if salida["vacia"] or "57,52" not in salida["texto"]:
        _falla(salida["texto"])
    print("OK  con 80 no se vacía")


def mexc_usa_su_cinta() -> None:
    salida = medir({"casa": "mexc", "camino": "racha", "modo": "cruzado"})
    if "cinta de MEXC" not in salida["texto"] or "52,29" not in salida["texto"]:
        _falla(salida["texto"])
    if "51,35" in salida["texto"]:
        _falla("mexc usó el mínimo de OKX")
    print("OK  mexc 52,29")


def okx_dice_su_razon() -> None:
    salida = medir({"casa": "okx", "camino": "racha"})
    if "razón de OKX" not in salida["texto"] or "56,46" not in salida["texto"]:
        _falla(salida["texto"])
    print("OK  okx razón al cierre")


def otra_moneda_no_hereda_la_cinta() -> None:
    try:
        medir({"casa": "bybit", "camino": "racha", "santo": "ETH"})
    except ValueError as exc:
        if "LTC" not in str(exc):
            _falla(str(exc))
        print("OK  la racha no se presta a otra moneda")
        return
    _falla("aceptó otra moneda")


def main() -> None:
    la_cinta_esta_guardada()
    diez_dolares_mueren_en_la_punalada()
    con_ochenta_sobrevive()
    mexc_usa_su_cinta()
    okx_dice_su_razon()
    otra_moneda_no_hereda_la_cinta()
    print("RACHA EN PIE")


if __name__ == "__main__":
    main()
