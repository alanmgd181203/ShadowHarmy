"""Iron de papel. No nace en el suelo. Cierra solo lo condenado. Beru sigue."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.iron import Iron, campo_de_ganancia, factor_de_ganancia, ganancia_fraccion  # noqa: E402
from casa.puerta import medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float | None, b: float, nombre: str) -> None:
    if a is None or abs(float(a) - b) > 1e-9:
        _falla(f"{nombre}: salio {a}, debia {b}")


def _callado(h: Iron, nombre: str) -> None:
    if h.nacido or h.oz is not None or h.tocada or h.a_cerrar(4) is not None:
        _falla(nombre)


def el_oficio() -> None:
    h = Iron("LONG", "limpia", 100)
    if h.ver(100) or h.ver(100.9) or h.ver(100.2):
        _falla("nacio o cerro antes del uno")
    _callado(h, "antes del uno sigue dormido")
    if h.ver(101):
        _falla("la impresion en que nace ya cierra")
    if not h.nacido or not h.beru_sigue:
        _falla("no nacio, o apago a Beru")
    _cerca(h.oz, 99.99, "oz al nacer")
    h.ver(110)
    _cerca(h.oz, 108.9, "oz en 110")
    if h.ver(109.5) or h.extremo != 110 or h.meta != 100:
        _falla("el retroceso arrastro la oz o la masacre")
    if not h.ver(108.9):
        _falla("no toco en 108,9")
    _cerca(h.a_cerrar(3), 3.0, "cierra lo que queda")
    if h.ver(120):
        _falla("despues de tocar siguio")
    g = Iron("LONG", "limpia", 100)
    if g.ver(101, 40):
        _falla("nacer ya cerro las cuarenta")
    g.ver(110, 50)
    if g.condenadas != 40:
        _falla("la grasa subio el techo")
    if not g.ver(108.9):
        _falla("no toco la grasa")
    _cerca(g.a_cerrar(50), 40.0, "deja la grasa")
    _cerca(g.a_cerrar(3), 3.0, "si queda menos, cierra menos")
    n = Iron("LONG", "normal", 100)
    if n.ver(100.69):
        _falla("normal cerro antes")
    _callado(n, "normal a 0,69")
    if n.ver(100.7):
        _falla("normal cerro al nacer")
    _cerca(n.oz, 100.7 * 0.993, "normal al 0,7")
    d = Iron("LONG", "dificil", 100)
    if d.ver(100.5):
        _falla("dificil cerro al nacer")
    _cerca(d.oz, 100.5 * 0.995, "dificil al 0,5")
    if not d.beru_sigue:
        _falla("la dificil apago a Beru")
    rara = Iron("LONG", "agresiva", 100)
    if rara.ver(120) or rara.gap is not None or rara.nacido:
        _falla("una clase desconocida invento distancia")
    print("OK  no nace en el suelo, persigue, y no se come la grasa")


def el_campo_mira_lo_que_queda() -> None:
    if campo_de_ganancia(0.005) != "guerra" or factor_de_ganancia(0.005) != 1:
        _falla("guerra")
    if campo_de_ganancia(0.02) != "sangre" or factor_de_ganancia(0.02) != 2:
        _falla("sangre")
    if campo_de_ganancia(0.05) != "masacre" or factor_de_ganancia(0.05) != 3:
        _falla("masacre")
    # Dos dólares sobre cien de ahora es sangre. Sobre la pierna vieja de mil, no.
    if ganancia_fraccion(0, 2, 100) != 0.02:
        _falla("la ganancia no miro la bolsa de ahora")
    if campo_de_ganancia(ganancia_fraccion(0, 2, 1000)) != "guerra":
        _falla("una pierna vieja no debe pedir sangre")
    print("OK  guerra 1, sangre 2, masacre 3, sobre lo que queda")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return linea["valor"]
    _falla(f"falta {nombre}")
    return ""


def en_la_cinta() -> None:
    normal = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal", "iron": True})
    if normal["vacia"] or _cifra(normal, "Al cierre") != "80,60" or _cifra(normal, "Peor aire") != "68,54":
        _falla(normal["texto"])
    if "no condenó moneda" not in normal["texto"] or "13 de agosto" not in normal["texto"]:
        _falla(normal["texto"])
    if "Beru no se apaga" not in normal["texto"] or "Iron no camina" in normal["texto"]:
        _falla("apago a Beru o nego a Iron")
    if _cifra(normal, "Cerró") != "cero":
        _falla(normal["lineas"])
    limpia = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "limpia", "iron": True})
    if limpia["vacia"] or _cifra(limpia, "Peor aire") != "58,14" or _cifra(limpia, "Al cierre") != "89,54":
        _falla(limpia["texto"])
    if "condenó 0,01" not in limpia["texto"] or "ganancia de 0,04" not in limpia["texto"]:
        _falla(limpia["texto"])
    if "después se quedó" not in limpia["texto"] or "no cambia de paso" not in limpia["texto"]:
        _falla(limpia["texto"])
    if "campo es masacre" not in limpia["texto"]:
        _falla(limpia["texto"])
    diez = medir({"casa": "bybit", "camino": "racha", "beru": "limpia", "iron": True})
    if not diez["vacia"] or "no deshace" not in diez["texto"] or "-11,86" not in diez["texto"]:
        _falla(diez["texto"])
    print("OK  normal no condena  limpia cierra 0,01 y deja el resto  diez se vacía")


def main() -> None:
    el_oficio()
    el_campo_mira_lo_que_queda()
    en_la_cinta()
    print("IRON EN PIE")


if __name__ == "__main__":
    main()
