"""Iron de papel: legión por tramos, fusión en masacre, Mega promedio."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.iron import (  # noqa: E402
    LegionIron,
    campo_de_ganancia,
    factor_de_ganancia,
    ganancia_fraccion,
)
from casa.puerta import medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float | None, b: float, nombre: str, tol: float = 1e-9) -> None:
    if a is None or abs(float(a) - b) > tol:
        _falla(f"{nombre}: salio {a}, debia {b}")


def el_tramo_promedia_y_libera() -> None:
    # Clase normal: gap 0,7 %. Promedio 103 → masacre 103*1,01 → Oz = eso * 1,007
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(1, 101)
    leg.registrar_compra(1, 105)
    base = 103.0 * 1.01
    oz = base * 1.007
    _cerca(leg.tramos[0].masacre_base, base, "masacre 1% de masa")
    _cerca(leg.tramos[0].oz, oz, "oz = masacre + activador normal")
    if leg.mega_oz is None:
        _falla("el Mega no nacio con un tramo")
    _cerca(leg.mega_oz, oz, "mega = unico tramo")
    hechos = leg.ver_caida(oz)
    if not hechos or hechos[0]["tipo"] != "tramo":
        _falla(f"no toco el tramo: {hechos}")
    _cerca(hechos[0]["monedas"], 2.0, "libero las dos monedas")
    if leg.vivos():
        _falla("tras el toque el tramo sigue vivo")
    print("OK  el tramo pide 1% + activador y libera al tocar su Oz")


def dos_tramos_y_mega() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(2, 105)   # tramo 0: 0→10
    leg.registrar_compra(2, 115)   # tramo 1: 10→20
    vivos = leg.vivos()
    if len(vivos) != 2:
        _falla(f"debia haber dos tramos, hay {len(vivos)}")
    oz0 = 105.0 * 1.01 * 1.007
    oz1 = 115.0 * 1.01 * 1.007
    mega = (2 * oz0 + 2 * oz1) / 4
    _cerca(leg.mega_oz, mega, "mega ponderado con 1%+activador")
    # Baja a oz1: toca solo el de arriba
    hechos = leg.ver_caida(oz1)
    if not hechos or hechos[0]["tipo"] != "tramo":
        _falla("no libero el tramo de arriba")
    _cerca(hechos[0]["monedas"], 2.0, "solo el de arriba")
    _cerca(leg.mega_oz, oz0, "mega tras liberar el de arriba")
    print("OK  dos tramos: toca el de arriba y el Mega se repromedia")


def fusion_en_caida_profunda() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(1, 105)
    leg.registrar_compra(1, 115)
    hechos = leg.ver_caida(100)
    if len(hechos) < 1:
        _falla("no hubo toque")
    liberado = sum(h["monedas"] for h in hechos)
    if liberado < 2.0 - 1e-9:
        _falla(f"debia liberar al menos 2, libero {liberado}")
    print("OK  caida profunda fusiona/libera tramos juntos")


def al_volver_a_cazar_nuevo_cero() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(1, 105)
    leg.registrar_compra(1, 115)
    oz1 = 115.0 * 1.01 * 1.007
    leg.ver_caida(oz1)  # toca arriba; mega queda en el de abajo
    if not leg.hubo_toque_sin_mega:
        _falla("no marco toque sin mega")
    leg.registrar_compra(1, oz1 * 1.01)
    _cerca(leg.cero, oz1, "nuevo 0 = oz caida", tol=1e-6)
    oz_nuevo = (oz1 * 1.01) * 1.01 * 1.007
    if not any(t.vivo and not t.cobrado and abs((t.oz or 0) - oz_nuevo) < 1e-6 for t in leg.tramos):
        _falla("el iron nuevo no nacio en el tramo fresco")
    print("OK  al volver a cazar el 0 es la Oz caida y nace tramo nuevo")


def el_mega_pide_uno_por_ciento_de_la_masa_viva() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(1, 100)
    leg.registrar_compra(3, 120)
    # Masa viva: 1@100 + 3@120 → promedio 115 → masacre 115*1,01 → Oz *1,007
    esperado = 115.0 * 1.01 * 1.007
    _cerca(leg.mega_oz, esperado, "mega con 1% de la masa viva")
    print("OK  el Mega pide 1% de la masa viva + activador")


def limpia_pone_activador_mas_alto() -> None:
    n = LegionIron(0.10, clase="normal")
    n.fijar_cero(100)
    n.registrar_compra(1, 100)
    l = LegionIron(0.10, clase="limpia")
    l.fijar_cero(100)
    l.registrar_compra(1, 100)
    if not (l.tramos[0].oz > n.tramos[0].oz):
        _falla("limpia debia quedar mas arriba que normal")
    _cerca(n.tramos[0].oz, 100 * 1.01 * 1.007, "normal")
    _cerca(l.tramos[0].oz, 100 * 1.01 * 1.01, "limpia")
    print("OK  limpia pone el activador 1% encima del 1% de masa")


def mega_descarga_todo() -> None:
    leg = LegionIron(0.50)  # tramos gordos: 0→50 y 50→100
    leg.fijar_cero(100)
    leg.registrar_compra(1, 120)  # tramo 0
    leg.registrar_compra(1, 160)  # tramo 1
    if leg.mega_oz is None:
        _falla("sin mega")
    # Caída bajo ambas Oz y bajo el Mega → descarga lo que quede (mega o fusión)
    hechos = leg.ver_caida(100)
    liberado = sum(h["monedas"] for h in hechos)
    if liberado < 1.9:
        _falla(f"debia descargar casi todo, libero {liberado}: {hechos}")
    if leg.vivos():
        _falla("tras la caida profunda aun quedan tramos vivos")
    print("OK  el Mega / la caida profunda descarga la posicion")


def el_campo_mira_lo_que_queda() -> None:
    if campo_de_ganancia(0.005) != "guerra" or factor_de_ganancia(0.005) != 1:
        _falla("guerra")
    if campo_de_ganancia(0.02) != "sangre" or factor_de_ganancia(0.02) != 2:
        _falla("sangre")
    if campo_de_ganancia(0.05) != "masacre" or factor_de_ganancia(0.05) != 3:
        _falla("masacre")
    if ganancia_fraccion(0, 2, 100) != 0.02:
        _falla("la ganancia no miro la bolsa de ahora")
    print("OK  guerra 1, sangre 2, masacre 3, sobre lo que queda")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return linea["valor"]
    _falla(f"falta {nombre}")
    return ""


def en_la_cinta() -> None:
    normal = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal", "iron": True})
    if normal["vacia"]:
        _falla(normal["texto"])
    if "legión por tramos" not in normal["texto"] and "tramos de" not in normal["texto"]:
        _falla(normal["texto"])
    if "Beru no se apaga" not in normal["texto"] or "Iron no camina" in normal["texto"]:
        _falla("apago a Beru o nego a Iron")
    if _cifra(normal, "Iron") not in ("nació", "tocó", "mega", "no nació"):
        _falla(normal["lineas"])
    # Dial de tramo llega a la puerta
    gordo = medir({
        "casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal", "iron": True,
        "beru_vars": {"iron_tramo": 0.25},
    })
    if gordo["vacia"]:
        _falla(gordo["texto"])
    if "25" not in gordo["texto"] and "tramos de 25" not in gordo["texto"]:
        # el _num puede dar 25 o 25,00
        if "tramos de" not in gordo["texto"]:
            _falla(gordo["texto"])
    print("OK  legión Iron en la cinta; el tramo es dial")


def main() -> None:
    el_tramo_promedia_y_libera()
    dos_tramos_y_mega()
    fusion_en_caida_profunda()
    al_volver_a_cazar_nuevo_cero()
    el_mega_pide_uno_por_ciento_de_la_masa_viva()
    limpia_pone_activador_mas_alto()
    mega_descarga_todo()
    el_campo_mira_lo_que_queda()
    en_la_cinta()
    print("IRON EN PIE")


if __name__ == "__main__":
    main()
