"""La racha guardada de LTC. Los precios no se inventan y no se vuelven a pedir."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.puerta import medir  # noqa: E402
from casa.racha import caminar, cargar, resolver_periodo  # noqa: E402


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


def otra_moneda_pide_su_cinta() -> None:
    salida = medir({"casa": "bybit", "camino": "racha", "santo": "ETH", "aire": 80})
    if salida.get("casa") != "bybit" or "ETH" not in salida["texto"]:
        _falla(f"la racha de ETH no caminó: {salida.get('texto')}")
    print("OK  la racha pide la cinta de ETH")


def el_periodo_se_entiende() -> None:
    from casa.racha import anclar_periodo_al_archivo, cargar_minutos, recortar_minutos

    d0, d1, etiqueta = resolver_periodo({"periodo": "legado"})
    if etiqueta != "legado" or d0 >= d1:
        _falla("el legado no quedó quieto")
    p0, p1, nombre = resolver_periodo({"periodo": "personalizado", "desde": "2025-09-01", "hasta": "2025-09-10"})
    if nombre != "personalizado" or p0 >= p1:
        _falla("el personalizado no ordenó los días")
    m0, m1, mes = resolver_periodo({"periodo": "mes"})
    if mes != "último mes" or m0 >= m1:
        _falla("el último mes no se armó")
    cinta = cargar_minutos("LTC")
    a0, a1 = anclar_periodo_al_archivo(m0, m1, cinta)
    trozo = recortar_minutos(cinta, a0, a1)
    if trozo["n"] < 2 or trozo["n"] >= cinta["n"]:
        _falla(f"el recorte del mes no quedó sano: {trozo['n']} / {cinta['n']}")
    print("OK  periodo legado / personalizado / mes + recorte 1m")


def main() -> None:
    la_cinta_esta_guardada()
    diez_dolares_mueren_en_la_punalada()
    con_ochenta_sobrevive()
    mexc_usa_su_cinta()
    okx_dice_su_razon()
    otra_moneda_pide_su_cinta()
    el_periodo_se_entiende()
    print("RACHA EN PIE")


if __name__ == "__main__":
    main()
