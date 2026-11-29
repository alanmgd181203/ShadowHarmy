"""La caza de papel. Vacío, Oz, red, y el cero del viaje. No es la escalera."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.caza import ENGORDE, MASA, OZ_GAP, RED, VACIO, Cazador  # noqa: E402
from casa.puerta import _escala, _racha_caza, medir  # noqa: E402
from casa.viaje import Libro  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float, b: float, nombre: str) -> None:
    if abs(float(a) - b) > 1e-6:
        _falla(f"{nombre}: salio {a}, debia {b}")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return linea["valor"]
    _falla(f"falta {nombre}")
    return ""


def _leido(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def un_cero_coma_nueve_no_arma() -> None:
    c = Cazador(100)
    hechos = c.ver(99.1, 101, 100)
    if hechos or c.armado or c.lleno or c.compras:
        _falla("un 0,9 ya armo la caza")
    subida = Cazador(100)
    if subida.ver(99, 130, 120) or subida.armado:
        _falla("la subida abrio la otra bolsa")
    print("OK  0,9 no arma y la subida no abre el otro lado")


def la_oz_queda_detras_y_la_red_delante() -> None:
    c = Cazador(100)
    c.ver(98, 98.2, 98.05)
    if not c.armado or c.lleno:
        _falla("no quedo armada sin llenar")
    _cerca(c.oz, 98 * (1 + OZ_GAP), "la Oz es 0,2 detras del extremo")
    hechos = c.ver(98, 98.6, 98.5)
    toma = [h for h in hechos if h["tipo"] == "toma"]
    if len(toma) != 1 or not c.lleno or not c.red_viva:
        _falla(f"no lleno en la vuelta {hechos}")
    _cerca(c.red, c.fill_px * (1 + RED), "la red es 0,7 desde la Oz")
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la misma vela cobro la red con el cierre debajo")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("el cero se movio")
    print("OK  Oz 0,2  red 0,7  el cero no se mueve")


def la_sangre_apaga_la_red() -> None:
    c = Cazador(100)
    c.ver(98, 98.6, 98.5)
    sangre = c.fill_px * (1 - 0.012)
    hechos = c.ver(sangre - 0.01, c.red + 1, sangre - 0.05)
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la sangre no apago la red")
    if c.matadas != 1 or not c.lleno or c.ventas:
        _falla(f"la vida no siguio {hechos} matadas={c.matadas}")
    print("OK  la sangre apaga la red que esperaba")


def la_misma_vela_cobra_solo_si_el_cierre_pasa() -> None:
    espera = Cazador(100)
    hechos = espera.ver(98, 120, 98.5)
    if any(h["tipo"] == "red" for h in hechos) or not espera.lleno:
        _falla("cobro la red con el cierre todavía debajo")
    cobra = Cazador(100)
    hechos = cobra.ver(98, 120, 110)
    if not any(h["tipo"] == "red" for h in hechos) or cobra.lleno:
        _falla("el cierre pasó la red y no cobro")
    print("OK  el cierre que pasa la red la cobra; la mecha sola, no")


def la_red_que_ya_esperaba_si_la_toca_la_mecha() -> None:
    c = Cazador(100)
    c.ver(98, 98.6, 98.5)
    hechos = c.ver(98.2, c.red + 0.2, 99)
    if not any(h["tipo"] == "red" for h in hechos) or c.lleno or c.ventas != 1:
        _falla("la red que ya esperaba no cobro")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("cobrar movio el cero")
    print("OK  la red que ya esperaba cobra, y el cero sigue")


def el_campo_multiplica_el_dolar_y_no_los_cinco() -> None:
    justo = Cazador(100)
    justo.ver(100 * (1 - VACIO), 100, 90, factor=3)
    _cerca(justo.masa, MASA, "en el vacío los cinco no se multiplican")
    if justo.uso_campo or justo.lleno:
        _falla("marco campo sin comprar")
    extremo = 100 * (1 - VACIO) * (1 - 0.002)
    c = Cazador(100)
    c.ver(extremo, extremo, extremo, factor=3)
    _cerca(c.masa, MASA + 3 * ENGORDE, "un paso de mas vale tres si el campo es masacre")
    if c.lleno:
        _falla("lleno sin volver a la Oz")
    c.ver(extremo, c.oz * 1.01, c.oz, factor=3)
    if not c.uso_campo or not c.lleno:
        _falla("no compro el engorde con campo")
    _cerca(c.ultima, MASA + 3 * ENGORDE, "la compra trae el dolar multiplicado")
    print("OK  el campo multiplica el engorde, no los cinco")


def la_venta_deja_el_quiebre_lejos_del_promedio() -> None:
    """Una suelta por encima de la entrada baja el cero. El promedio de lo abierto no."""
    pedido = {
        "casa": "bybit",
        "camino": "racha",
        "aire": 80,
        "beru": "normal",
        "caza": True,
        "santo": "LTC",
        "caida": 0.3,
        "paso": 0.01,
    }
    e = _escala(pedido)
    cinta = {
        "velas": [
            {"t": 1754954400000, "o": 100, "h": 100, "l": 98, "c": 98.5},
            {"t": 1755040800000, "o": 98.5, "h": 98.7, "l": 98.4, "c": 98.6},
        ]
    }
    salida = _racha_caza("bybit", pedido, e, cinta, "normal", False, False)
    if "quiebre" not in salida["texto"] or "todavía no deja su Oz" in salida["texto"]:
        _falla(salida["texto"])
    if "Promedio" not in {linea["nombre"] for linea in salida["lineas"]}:
        _falla(salida["texto"])
    q = _leido(_cifra(salida, "Quiebre"))
    p = _leido(_cifra(salida, "Promedio"))
    if not q < p:
        _falla(f"el quiebre {q} no bajo del promedio {p}")
    libro = Libro()
    libro.abrir_largo(1, 100)
    libro.reducir_largo(0.5, 150)
    if libro.largo.quiebre() is None or libro.largo.quiebre() >= 100:
        _falla("la venta cara no bajo el cero")
    print(f"OK  quiebre {q} bajo el promedio {p}")


def la_escalera_no_se_mueve_si_la_caza_esta_apagada() -> None:
    sola = medir({"casa": "bybit", "camino": "racha", "aire": 80})
    if "57,52" not in sola["texto"] or "caza" in sola["texto"].lower() and "no camina la escalera" in sola["texto"]:
        _falla(sola["texto"])
    if "59" not in sola["texto"]:
        _falla("la escalera perdio sus ordenes")
    print("OK  sin caza la escalera sigue en 57,52")


def _exige(salida: dict, nombre: str, valor: str) -> None:
    if _cifra(salida, nombre) != valor:
        _falla(f"{nombre} salio {_cifra(salida, nombre)}, debia {valor}. {salida['texto']}")


def en_la_cinta() -> None:
    solo = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if solo["vacia"]:
        _falla(solo["texto"])
    _exige(solo, "Peor aire", "80,03")
    _exige(solo, "Al cierre", "96,03")
    _exige(solo, "Compras", "50")
    _exige(solo, "Red", "46")
    _exige(solo, "Quiebre", "duerme")
    if "51,35" not in solo["texto"] or "no tenía la bolsa abierta" not in solo["texto"]:
        _falla(solo["texto"])
    if "ganancia de 16,03" not in solo["texto"] or "le multiplicó el dólar" not in solo["texto"]:
        _falla(solo["texto"])
    if "escalera de un dólar" not in solo["texto"] or "la otra bolsa" not in solo["texto"]:
        _falla(solo["texto"])
    diez = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if diez["vacia"]:
        _falla(diez["texto"])
    _exige(diez, "Peor aire", "10,03")
    _exige(diez, "Al cierre", "26,03")
    pleno = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pleno["vacia"]:
        _falla(pleno["texto"])
    _exige(pleno, "Peor aire", "79,81")
    _exige(pleno, "Al cierre", "83,85")
    _exige(pleno, "Cara", "3,49")
    _exige(pleno, "Igris", "largo")
    if "ganancia de 15,50" not in pleno["texto"] or "herida de 12,01" not in pleno["texto"]:
        _falla(pleno["texto"])
    if "no condenó moneda" not in pleno["texto"] or "siguió a un dólar" not in pleno["texto"]:
        _falla(pleno["texto"])
    if "quiebre del viaje, no desde el promedio" not in pleno["texto"]:
        _falla(pleno["texto"])
    pantalla = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pantalla["vacia"]:
        _falla(pantalla["texto"])
    _exige(pantalla, "Peor aire", "9,81")
    _exige(pantalla, "Al cierre", "13,85")
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "modo": "cruzado"})
    _exige(mexc, "Peor aire", "79,48")
    _exige(mexc, "Al cierre", "99,63")
    if "cinta de MEXC" not in mexc["texto"] or "52,29" not in mexc["texto"] or "no tenía la bolsa abierta" not in mexc["texto"]:
        _falla(mexc["texto"])
    okx = medir({"casa": "okx", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    _exige(okx, "Al cierre", "96,03")
    if "razón de OKX no se pide" not in okx["texto"]:
        _falla(okx["texto"])
    print("OK  caza sola cierra en 96,03  diez sigue en pie  normal con Igris en 83,85")


def main() -> None:
    un_cero_coma_nueve_no_arma()
    la_oz_queda_detras_y_la_red_delante()
    la_sangre_apaga_la_red()
    la_misma_vela_cobra_solo_si_el_cierre_pasa()
    la_red_que_ya_esperaba_si_la_toca_la_mecha()
    el_campo_multiplica_el_dolar_y_no_los_cinco()
    la_venta_deja_el_quiebre_lejos_del_promedio()
    la_escalera_no_se_mueve_si_la_caza_esta_apagada()
    en_la_cinta()
    print("CAZA EN PIE")


if __name__ == "__main__":
    main()
