"""La caza de papel. Vacío, Oz, red, y el cero del viaje. No es la escalera."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.caza import (  # noqa: E402
    OZ_GAP,
    PASO_RED_ALEJA,
    PRIMERA_RED_EXTRA,
    RED,
    VACIO,
    Cazador,
    masa_de_peldaños,
)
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
    _cerca(c.red, c.fill_px * (1 + RED + PRIMERA_RED_EXTRA), "la primera red es 0,8 desde la Oz")
    _cerca(c.red_distancia, RED + PRIMERA_RED_EXTRA, "la distancia de esa roja")
    if abs(c.red_gap - RED) > 1e-12 or abs(c.red_engorde - RED) > 1e-12:
        _falla("el extra de la primera se guardo en el hueco o en el engorde")
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la misma vela cobro la red con el cierre debajo")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("el cero se movio")
    print("OK  Oz 0,2  primera red 0,8  el engorde sigue en 0,7  el cero no se mueve")


def la_sangre_apaga_la_red() -> None:
    c = Cazador(100)
    c.ver(98, 98.6, 98.5)
    # Al activar la red, la sangre ya se alejó 0,1: mira 1,3, no 1,2.
    if abs(c.sangre - 0.013) > 1e-9:
        _falla(f"la sangre no se alejo al activar: {c.sangre}")
    if abs(c.sangre_para_engorde - 0.012) > 1e-9:
        _falla("el engorde de sangre dejo de mirar la base")
    vieja = c.fill_px * (1 - 0.012)
    hechos_viejos = c.ver(vieja - 0.01, c.red - 0.01, vieja - 0.05)
    if any(h["tipo"] == "sangre" for h in hechos_viejos):
        _falla("todavia mato con la sangre base")
    sangre = c.fill_px * (1 - 0.013)
    hechos = c.ver(sangre - 0.01, c.red + 1, sangre - 0.05)
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la sangre no apago la red")
    if c.matadas != 1 or not c.lleno or c.ventas:
        _falla(f"la vida no siguio {hechos} matadas={c.matadas}")
    print("OK  la sangre apaga la red que esperaba")


def la_red_siguiente_nace_mas_lejos() -> None:
    c = Cazador(100)
    hechos = c.ver(98, 120, 110)
    rojas = [h for h in hechos if h["tipo"] == "red"]
    if len(rojas) != 1:
        _falla(f"la primera vuelta no cobro: {hechos}")
    _cerca(rojas[0]["distancia"], RED + PRIMERA_RED_EXTRA, "el hecho de la primera es el 0,8 real")
    if abs(rojas[0]["engorde"] - RED) > 1e-12:
        _falla("el hecho de engorde conto el extra")
    hueco = RED + PASO_RED_ALEJA
    if c.ventas != 1 or abs(c.red_gap - hueco) > 1e-9:
        _falla(f"tras el toque la red no paso a 0,8: gap={c.red_gap}")
    if abs(c.red_para_engorde - hueco) > 1e-9:
        _falla(f"el engorde no siguio la red: {c.red_para_engorde}")
    c.ver(98, 98.2, 98.05)
    c.ver(98, 98.6, 98.5)
    esperada = hueco + PRIMERA_RED_EXTRA
    _cerca(c.red_distancia, esperada, "la vuelta nueva suma el extra al hueco")
    _cerca(c.red, c.fill_px * (1 + esperada), "el precio de la vuelta nueva")
    if abs(c.red_gap - hueco) > 1e-12:
        _falla("el extra de la vuelta nueva se guardo en el hueco")
    print("OK  tras cobrar, la vuelta nueva nace en el hueco mas el extra")


def el_corto_asume_engorde_mas_cerca() -> None:
    # El corto de verdad sigue pendiente. Este dial nace a 0,8 y el engorde asume 0,7.
    # La primera de la vuelta suma el extra encima; el engorde no lo usa.
    dial = 0.008
    engorde = 0.007
    c = Cazador(100, red=dial, red_engorde=engorde)
    c.ver(98, 98.6, 98.5)
    _cerca(c.red_distancia, dial + PRIMERA_RED_EXTRA, "el extra se suma al dial")
    _cerca(c.red, c.fill_px * (1 + c.red_distancia), "el precio usa esa distancia")
    if abs(c.red_para_engorde - engorde) > 1e-9 or abs(c.red_gap - dial) > 1e-9:
        _falla("el extra se metio en el hueco o en el engorde")
    c.ver(98.2, c.red + 0.2, c.red + 0.05)
    if abs(c.red_gap - (dial + PASO_RED_ALEJA)) > 1e-9 or abs(c.red_para_engorde - (engorde + PASO_RED_ALEJA)) > 1e-9:
        _falla(f"tras el toque: gap={c.red_gap} engorde={c.red_para_engorde}")
    print("OK  el extra no entra en el engorde; al cobrar el hueco crece como siempre")


def _una_roja(hechos: list[dict]) -> dict:
    rojas = [h for h in hechos if h["tipo"] == "red"]
    if len(rojas) != 1:
        _falla(f"debia una sola roja: {hechos}")
    return rojas[0]


def la_vuelta_separa_la_primera_roja_del_engorde() -> None:
    """Arma, compra, roja a hueco+extra. Sangre y engorde, roja al hueco.
    Tras el cobro, la vuelta nueva vuelve a sumar el extra sobre el hueco crecido.
    """
    a = Cazador(100)
    a.ver(98, 98.2, 98.05)
    if not a.armado or a.lleno:
        _falla("no armo desde el vacio")
    a.ver(98, 98.6, 98.5)
    if not a.lleno or not a.red_viva or a.compras != 1:
        _falla("no compro la primera de la vuelta")
    primera = RED + PRIMERA_RED_EXTRA
    _cerca(a.red_distancia, primera, "primera de la vuelta")
    _cerca(a.red, a.fill_px * (1.0 + primera), "precio de la primera")
    if abs(a.red_gap - RED) > 1e-12 or abs(a.red_engorde - RED) > 1e-12:
        _falla("el extra se guardo en el dial")
    roja = _una_roja(a.ver(a.fill_px, a.red * 1.01, a.red * 1.001))
    _cerca(roja["distancia"], primera, "el hecho de la primera dice la distancia real")
    if abs(roja["engorde"] - RED) > 1e-12:
        _falla("el hecho de engorde no miro la distancia normal")
    hueco = RED + PASO_RED_ALEJA
    if abs(a.red_gap - hueco) > 1e-12 or abs(a.red_engorde - hueco) > 1e-12:
        _falla(f"al cobrar no crecio solo el paso: gap={a.red_gap} engorde={a.red_engorde}")

    b = Cazador(100)
    b.ver(98, 98.2, 98.05)
    b.ver(98, 98.6, 98.5)
    umbral = b.fill_px * (1.0 - b.sangre)
    sangre = b.ver(umbral - 0.01, b.red - 0.01, umbral - 0.05)
    if not any(h["tipo"] == "sangre" for h in sangre) or any(h["tipo"] == "red" for h in sangre):
        _falla(f"la sangre no apago sin cobrar: {sangre}")
    if b.ventas or not b.lleno or b.red_viva:
        _falla("la sangre cerro la vuelta")
    piso = b.extremo * (1.0 - 0.002)
    b.ver(piso, piso, piso)
    if b.compras != 1:
        _falla("compro al bajar, antes de volver a la Oz")
    engorde = b.ver(piso, b.oz, b.oz)
    if len([h for h in engorde if h["tipo"] == "toma"]) != 1 or b.compras != 2:
        _falla(f"el engorde no compro: {engorde}")
    _cerca(b.red_distancia, RED, "tras la sangre la roja es la normal")
    _cerca(b.red, b.fill_px * (1.0 + RED), "precio del engorde")
    if abs(b.red_gap - RED) > 1e-12 or abs(b.red_engorde - RED) > 1e-12:
        _falla("el engorde movio el dial")
    sin = Cazador(100, primera_red_extra=0)
    sin.ver(98, 98.2, 98.05)
    sin.ver(98, 98.6, 98.5)
    umbral_sin = sin.fill_px * (1.0 - sin.sangre)
    sin.ver(umbral_sin - 0.01, sin.red - 0.01, umbral_sin - 0.05)
    sin.ver(piso, piso, piso)
    sin.ver(piso, sin.oz, sin.oz)
    _cerca(b.ultima, sin.ultima, "el dolar del engorde ignora el extra")
    roja = _una_roja(b.ver(b.fill_px, b.red * 1.01, b.red * 1.001))
    _cerca(roja["distancia"], RED, "el hecho del engorde dice 0,7")
    if abs(b.red_gap - hueco) > 1e-12 or abs(b.red_engorde - hueco) > 1e-12:
        _falla(f"el cobro del engorde no dejo el hueco crecido: gap={b.red_gap}")

    b.ver(98, 98.2, 98.05)
    if not b.armado or b.lleno:
        _falla("no abrio la vuelta nueva desde el vacio")
    b.ver(98, 98.6, 98.5)
    esperada = hueco + PRIMERA_RED_EXTRA
    _cerca(b.red_distancia, esperada, "la vuelta nueva suma el extra al hueco crecido")
    _cerca(b.red, b.fill_px * (1.0 + esperada), "precio de la vuelta nueva")
    if abs(b.red_gap - hueco) > 1e-12 or abs(b.red_engorde - hueco) > 1e-12:
        _falla("el extra de la vuelta nueva se guardo")
    print("OK  primera +0,8; tras sangre +0,7; vuelta nueva hueco+0,1; el engorde no lo cuenta")


def la_pantalla_cuenta_la_distancia_de_esa_roja() -> None:
    """El relato de la vela trae la distancia real, no el hueco pelado."""
    pedido = {
        "casa": "bybit",
        "camino": "racha",
        "aire": 80,
        "beru": "apagado",
        "caza": True,
        "santo": "LTC",
        "caida": 0.3,
        "paso": 0.01,
    }
    e = _escala(pedido)
    cinta = {
        "velas": [
            {"t": 1754954400000, "o": 100, "h": 100, "l": 98, "c": 98.5},
            {"t": 1755040800000, "o": 98.5, "h": 110, "l": 98.3, "c": 105},
        ]
    }
    salida = _racha_caza("bybit", pedido, e, cinta, "", False, False)
    dias = salida["dibujo"]["dias"]
    if len(dias) != 2:
        _falla(f"la cinta corta no trajo dos velas: {len(dias)}")
    foto = (dias[0].get("foto") or {}).get("caza") or {}
    _cerca(foto.get("red_distancia_pct"), (RED + PRIMERA_RED_EXTRA) * 100, "la ficha viva dice 0,8")
    if abs(float(foto.get("red_gap_pct")) - RED * 100) > 1e-6:
        _falla(f"la ficha confundio el hueco con el extra: {foto}")
    rojas = [
        h
        for dia in dias
        for h in (dia.get("hechos") or [])
        if h.get("quien") == "caza" and h.get("que") == "red"
    ]
    if len(rojas) != 1:
        _falla(f"la pantalla no conto una roja: {rojas}")
    _cerca(rojas[0]["distancia"], RED + PRIMERA_RED_EXTRA, "el hecho de la pantalla es 0,8")
    if "más lejos" not in salida["texto"] or "no cuenta ese extra" not in salida["texto"]:
        _falla(salida["texto"])
    print("OK  la pantalla y el relato cuentan la distancia real de la roja")


def la_misma_vela_cobra_solo_si_el_cierre_pasa() -> None:
    espera = Cazador(100)
    hechos = espera.ver(98, 120, 98.5)
    if any(h["tipo"] == "red" for h in hechos) or not espera.lleno:
        _falla("cobro la red con el cierre todavía debajo")
    cobra = Cazador(100)
    hechos = cobra.ver(98, 120, 110)
    if not any(h["tipo"] == "red" for h in hechos) or cobra.lleno:
        _falla("el cierre pasó la red y no cobro")
    _cerca(_una_roja(hechos)["distancia"], RED + PRIMERA_RED_EXTRA, "la misma vela cuenta el 0,8")
    print("OK  el cierre que pasa la red la cobra; la mecha sola, no")


def la_red_que_ya_esperaba_si_la_toca_la_mecha() -> None:
    c = Cazador(100)
    c.ver(98, 98.6, 98.5)
    hechos = c.ver(98.2, c.red + 0.2, c.red + 0.05)
    if not any(h["tipo"] == "red" for h in hechos) or c.lleno or c.ventas != 1:
        _falla("la red que ya esperaba no cobro")
    _cerca(_una_roja(hechos)["distancia"], RED + PRIMERA_RED_EXTRA, "la roja que esperaba mide el 0,8")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("cobrar movio el cero")
    print("OK  la red que ya esperaba cobra, y el cero sigue")


def la_sala_roja_suma_dos_coma_cuarenta_y_cinco() -> None:
    saco = masa_de_peldaños(10, 0.20, 0.01, 0.50)
    _cerca(saco, 2.45, "rojo en 1 %: 0,20+…+0,29")
    print("OK  sala roja en 1 % suma 2,45")


def el_engorde_sigue_tras_la_red_y_sangre_resetea() -> None:
    # Sin alejamiento de red, para mirar solo el cursor de engorde.
    c = Cazador(100, sala="rojo", paso_red_aleja=0)
    # Diez peldaños: 0,20…0,29 → cursor queda en 11 (siguiente 0,30)
    profundo = 100 * (1 - VACIO) * (1 - 0.010)
    c.ver(profundo, 120, 110)
    if c.ventas != 1 or c.siguiente_peldaño != 11:
        _falla(f"tras la red el cursor no siguio: {c.siguiente_peldaño}")
    # Nueva vida: armar sin tomar, luego un peldaño (0,30) sin cobrar la red
    camp = 100 * (1 - VACIO)
    c.ver(camp, camp, camp)
    c.ver(camp, c.oz * 1.01, c.oz)
    _cerca(c.ultima, 0.30, "tras la red el primer peldaño es 0,30")
    if c.siguiente_peldaño != 12 or not c.red_viva:
        _falla(f"cursor/red tras segunda toma: {c.siguiente_peldaño} viva={c.red_viva}")
    # Sangre del lado contrario apaga la red y reinicia la escalera
    umbral = c.fill_px * (1 - c.sangre)
    hechos = c.ver(umbral - 0.01, c.red + 1, umbral - 0.05)
    if not any(h["tipo"] == "sangre" for h in hechos):
        _falla("la sangre no sonó")
    if c.siguiente_peldaño != 1:
        _falla(f"la sangre no reseteo el engorde: {c.siguiente_peldaño}")
    print("OK  engorde sigue tras la red (.29→.30) y sangre lo resetea")


def el_tope_congela_el_peldaño() -> None:
    c = Cazador(100, sala="rojo", engorde_inicio=0.48, engorde_incremento=0.01, engorde_tope=0.50, paso_red_aleja=0)
    # Tres peldaños: 0,48 + 0,49 + 0,50 → cursor en 4 (ya en tope 0,50)
    profundo = 100 * (1 - VACIO) * (1 - 0.003)
    c.ver(profundo, profundo, profundo)
    c.ver(profundo, c.oz * 1.01, c.oz)
    _cerca(c.ultima, 0.48 + 0.49 + 0.50, "antes del tope suma creciente")
    if c.siguiente_peldaño != 4:
        _falla(f"cursor tras tres peldaños: {c.siguiente_peldaño}")
    # Cobra la red sin sumar más peldaños
    c.ver(c.fill_px, c.red + 1, c.red + 0.5)
    # Siguiente vida, dos peldaños ya en tope: 0,50 + 0,50
    mas = 100 * (1 - VACIO) * (1 - 0.002)
    c.ver(mas, mas, mas)
    c.ver(mas, c.oz * 1.01, c.oz)
    _cerca(c.ultima, 1.00, "pasado el tope cada peldaño vale el máximo")
    print("OK  al tope cada 0,1 engorda solo con el máximo")


def el_campo_multiplica_la_escalera() -> None:
    justo = Cazador(100, sala="rojo")
    justo.ver(100 * (1 - VACIO), 100, 90, factor=3)
    # En el vacío exacto solo cuenta el primer peldaño; el campo no multiplica sin profundidad.
    _cerca(justo.masa, 0.20, "en el vacío solo el arranque")
    if justo.uso_campo or justo.lleno:
        _falla("marco campo sin comprar")
    # Dos peldaños de 0,1 % bajo el vacío: 0,20 + 0,21
    extremo = 100 * (1 - VACIO) * (1 - 0.002)
    c = Cazador(100, sala="rojo")
    c.ver(extremo, extremo, extremo, factor=3)
    _cerca(c.masa, 0.41 * 3, "dos peldaños valen tres si el campo es masacre")
    if c.lleno:
        _falla("lleno sin volver a la Oz")
    c.ver(extremo, c.oz * 1.01, c.oz, factor=3)
    if not c.uso_campo or not c.lleno:
        _falla("no compro el engorde con campo")
    _cerca(c.ultima, 0.41 * 3, "la compra trae la escalera multiplicada")
    print("OK  el campo multiplica la escalera de la sala")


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
    _exige(solo, "Peor aire", "79,39")
    _exige(solo, "Al cierre", "209,34")
    _exige(solo, "Compras", "32")
    _exige(solo, "Red", "29")
    _exige(solo, "Quiebre", "duerme")
    if "51,35" not in solo["texto"] or "no tenía la bolsa abierta" not in solo["texto"]:
        _falla(solo["texto"])
    if "ganancia de 129,34" not in solo["texto"] or "le multiplicó el dólar" not in solo["texto"]:
        _falla(solo["texto"])
    if "escalera de un dólar" not in solo["texto"] or "la otra bolsa" not in solo["texto"]:
        _falla(solo["texto"])
    if "Sala rojo" not in solo["texto"]:
        _falla(solo["texto"])
    diez = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if diez["vacia"]:
        _falla(diez["texto"])
    _exige(diez, "Peor aire", "9,39")
    _exige(diez, "Al cierre", "139,34")
    pleno = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pleno["vacia"]:
        _falla(pleno["texto"])
    _exige(pleno, "Peor aire", "80,05")
    _exige(pleno, "Al cierre", "133,90")
    _exige(pleno, "Cara", "53,37")
    _exige(pleno, "Igris", "largo")
    if "ganancia de 81,33" not in pleno["texto"] or "herida de 33,22" not in pleno["texto"]:
        _falla(pleno["texto"])
    if "legión por tramos" not in pleno["texto"] and "tramos de 10" not in pleno["texto"]:
        _falla(pleno["texto"])
    if "1 % de la masa" not in pleno["texto"]:
        _falla(pleno["texto"])
    if "quiebre del viaje, no desde el promedio" not in pleno["texto"]:
        _falla(pleno["texto"])
    pantalla = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pantalla["vacia"]:
        _falla(pantalla["texto"])
    _exige(pantalla, "Peor aire", "10,05")
    _exige(pantalla, "Al cierre", "63,90")
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "modo": "cruzado"})
    _exige(mexc, "Peor aire", "74,58")
    _exige(mexc, "Al cierre", "267,34")
    if "cinta de MEXC" not in mexc["texto"] or "52,29" not in mexc["texto"] or "no tenía la bolsa abierta" not in mexc["texto"]:
        _falla(mexc["texto"])
    okx = medir({"casa": "okx", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    _exige(okx, "Al cierre", "209,34")
    if "razón de OKX no se pide" not in okx["texto"]:
        _falla(okx["texto"])
    print("OK  caza con sala roja, engorde continuo y legión Iron; Igris en 133,90")


def main() -> None:
    un_cero_coma_nueve_no_arma()
    la_oz_queda_detras_y_la_red_delante()
    la_sangre_apaga_la_red()
    la_red_siguiente_nace_mas_lejos()
    la_vuelta_separa_la_primera_roja_del_engorde()
    la_pantalla_cuenta_la_distancia_de_esa_roja()
    el_corto_asume_engorde_mas_cerca()
    la_misma_vela_cobra_solo_si_el_cierre_pasa()
    la_red_que_ya_esperaba_si_la_toca_la_mecha()
    la_sala_roja_suma_dos_coma_cuarenta_y_cinco()
    el_engorde_sigue_tras_la_red_y_sangre_resetea()
    el_tope_congela_el_peldaño()
    el_campo_multiplica_la_escalera()
    la_venta_deja_el_quiebre_lejos_del_promedio()
    la_escalera_no_se_mueve_si_la_caza_esta_apagada()
    en_la_cinta()
    print("CAZA EN PIE")


if __name__ == "__main__":
    main()
