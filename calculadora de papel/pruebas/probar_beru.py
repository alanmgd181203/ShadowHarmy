"""Beru de papel. La limpia calla. La normal da diez por décima. La difícil, veinte."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.beru import Descarga, Subida  # noqa: E402
from casa.puerta import medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float | None, b: float, nombre: str) -> None:
    if a is None or abs(float(a) - b) > 1e-6:
        _falla(f"{nombre}: salio {a}, debia {b}")


def _calla(a: float | None, nombre: str) -> None:
    if a is not None:
        _falla(f"{nombre}: hablo {a}")


def el_oficio_de_la_suelta() -> None:
    limpia = Descarga("LONG", "limpia", 100, 104)
    _calla(limpia.al_pie(400), "limpia")
    _calla(limpia.soltar(100, 100.1, 400), "limpia en el camino")
    if limpia.fin() is not None:
        _falla("la limpia anoto un fin")
    normal = Descarga("LONG", "normal", 100, 104)
    _cerca(normal.al_pie(400), 10.0, "normal al pie")
    if normal.fin() is None or abs(normal.fin() - 104) > 1e-9:
        _falla(f"fin normal {normal.fin()}")
    _cerca(normal.soltar(100, 100.4, 400), 40.0, "cuatro decimas")
    _cerca(normal.soltar(102, 102.1, 200), 10.0, "a mitad no reparte sobre las cuarenta")
    dificil = Descarga("LONG", "dificil", 100, 104)
    _cerca(dificil.al_pie(400), 20.0, "dificil al pie")
    if dificil.fin() is None or abs(dificil.fin() - 102) > 1e-9:
        _falla(f"fin dificil {dificil.fin()}")
    masa = 400.0
    precio = 100.0
    total = 0.0
    for i in range(1, 41):
        sig = 100.0 + i * 0.1
        sol = normal.soltar(precio, sig, masa)
        if sol is None:
            _falla(f"callo en el paso {i}")
        masa -= sol
        total += sol
        precio = sig
    _cerca(total, 400.0, "el recorrido suma 400")
    _cerca(masa, 0.0, "al llegar no queda bolsa")
    print("OK  limpia calla, normal 10, dificil 20, el recorrido vacia")


def la_clase_se_sella() -> None:
    recta = Subida("verde", "LONG")
    recta.anclar_oz(100)
    recta.anclar_meta(104)
    recta.ver(102)
    if recta.clase() is not None:
        _falla("clasifico antes de la masacre")
    if recta.ver(104) != "limpia":
        _falla("la recta no salio limpia")
    recta.ver(90)
    if recta.clase() != "limpia":
        _falla("despues de sellar se reescribio")
    chica = Subida("verde", "LONG")
    chica.anclar_oz(100)
    chica.anclar_meta(104)
    chica.ver(103)
    chica.ver(102.9)
    if chica.ver(104) != "limpia":
        _falla("una mecha chica conto como tropiezo")
    tarde = Subida("verde", "LONG")
    tarde.anclar_oz(100)
    tarde.anclar_meta(104)
    tarde.ver(103.8)
    suelo = 103.8 * (1 - 0.005)
    if tarde.ver(suelo) is not None:
        _falla("sello antes de la masacre")
    if tarde.ver(104) != "dificil":
        _falla("el retroceso tardio no salio dificil")
    print("OK  la clase se sella y la mecha chica no cuenta")


def la_limpia_en_la_cinta_no_suelta() -> None:
    salida = medir({"casa": "bybit", "camino": "racha", "beru": "limpia"})
    if not salida["vacia"] or "-12,48" not in salida["texto"] or "19,27" not in salida["texto"]:
        _falla(salida["texto"])
    if "no suelta" not in salida["texto"] or "Iron no camina" not in salida["texto"]:
        _falla("la limpia no se nombro")
    print("OK  limpia en la cinta, mismos numeros")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return linea["valor"]
    _falla(f"falta {nombre}")
    return ""


def _exige(salida: dict, nombre: str, valor: str) -> None:
    if _cifra(salida, nombre) != valor:
        _falla(f"{nombre}: salio {_cifra(salida, nombre)}, debia {valor}. {salida['texto']}")


def normal_y_dificil_en_la_cinta() -> None:
    normal = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal"})
    dificil = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "dificil"})
    if normal["vacia"] or dificil["vacia"]:
        _falla("con 80 y Beru se vació")
    if "no se ve el camino" not in normal["texto"] or "Iron no camina" not in normal["texto"]:
        _falla("fingio un sello o sento a Iron")
    if "ganancia de 0,60" not in normal["texto"] or "ganancia de 0,32" not in dificil["texto"]:
        _falla("la ganancia no es la del uno por ciento")
    _exige(normal, "Peor aire", "68,54")
    _exige(normal, "Al cierre", "80,60")
    _exige(normal, "Soltó", "0,71")
    _exige(dificil, "Peor aire", "68,46")
    _exige(dificil, "Al cierre", "80,32")
    if "libro quedó vacío" not in normal["texto"] or "libro quedó vacío" not in dificil["texto"]:
        _falla("no vació el libro")
    diez = medir({"casa": "bybit", "camino": "racha", "beru": "normal"})
    if not diez["vacia"] or "no deshace" not in diez["texto"] or "-1,46" not in diez["texto"]:
        _falla(diez["texto"])
    if "10,60" not in diez["texto"]:
        _falla("el cierre de los diez no quedó aparte")
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "beru": "normal", "modo": "cruzado"})
    if "52,29" not in mexc["texto"] or "51,35" in mexc["texto"] or "80,61" not in mexc["texto"]:
        _falla(mexc["texto"])
    print("OK  normal 80,60  difícil 80,32  diez se vacía  mexc 52,29")


def main() -> None:
    el_oficio_de_la_suelta()
    la_clase_se_sella()
    la_limpia_en_la_cinta_no_suelta()
    normal_y_dificil_en_la_cinta()
    print("BERU EN PIE")


if __name__ == "__main__":
    main()
