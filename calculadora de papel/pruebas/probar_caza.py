"""La caza de papel. Vacío, Oz, red, y el cero del viaje. No es la escalera."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.caza import OZ_GAP, RED, VACIO, Cazador, masa_de_peldaños  # noqa: E402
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
    c.ver(98, 120, 110)
    if c.ventas != 1 or abs(c.red_gap - 0.008) > 1e-9:
        _falla(f"tras el toque la red no paso a 0,8: gap={c.red_gap}")
    if abs(c.red_para_engorde - 0.008) > 1e-9:
        _falla(f"el engorde no siguio la red: {c.red_para_engorde}")
    c.ver(98, 98.2, 98.05)
    c.ver(98, 98.6, 98.5)
    _cerca(c.red, c.fill_px * (1 + 0.008), "la segunda red nace a 0,8")
    print("OK  la siguiente red nace a 0,8 y el engorde la sigue")


def el_corto_asume_engorde_mas_cerca() -> None:
    c = Cazador(100, red=0.008, red_engorde=0.007)
    c.ver(98, 98.6, 98.5)
    _cerca(c.red, c.fill_px * (1 + 0.008), "nace a 0,8")
    if abs(c.red_para_engorde - 0.007) > 1e-9:
        _falla("el engorde no asumio 0,7")
    c.ver(98.2, c.red + 0.2, 99)
    if abs(c.red_gap - 0.009) > 1e-9 or abs(c.red_para_engorde - 0.008) > 1e-9:
        _falla(f"tras el toque corto: gap={c.red_gap} engorde={c.red_para_engorde}")
    print("OK  corto nace a 0,8 y engorda como 0,7")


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
    _exige(solo, "Peor aire", "79,13")
    _exige(solo, "Al cierre", "219,87")
    _exige(solo, "Compras", "33")
    _exige(solo, "Red", "30")
    _exige(solo, "Quiebre", "duerme")
    if "51,35" not in solo["texto"] or "no tenía la bolsa abierta" not in solo["texto"]:
        _falla(solo["texto"])
    if "ganancia de 139,87" not in solo["texto"] or "le multiplicó el dólar" not in solo["texto"]:
        _falla(solo["texto"])
    if "escalera de un dólar" not in solo["texto"] or "la otra bolsa" not in solo["texto"]:
        _falla(solo["texto"])
    if "Sala rojo" not in solo["texto"]:
        _falla(solo["texto"])
    diez = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if diez["vacia"]:
        _falla(diez["texto"])
    _exige(diez, "Peor aire", "9,13")
    _exige(diez, "Al cierre", "149,87")
    pleno = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pleno["vacia"]:
        _falla(pleno["texto"])
    _exige(pleno, "Peor aire", "80,04")
    _exige(pleno, "Al cierre", "135,44")
    _exige(pleno, "Cara", "54,89")
    _exige(pleno, "Igris", "largo")
    if "ganancia de 82,58" not in pleno["texto"] or "herida de 33,14" not in pleno["texto"]:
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
    _exige(pantalla, "Peor aire", "10,04")
    _exige(pantalla, "Al cierre", "65,44")
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "modo": "cruzado"})
    _exige(mexc, "Peor aire", "74,19")
    _exige(mexc, "Al cierre", "297,88")
    if "cinta de MEXC" not in mexc["texto"] or "52,29" not in mexc["texto"] or "no tenía la bolsa abierta" not in mexc["texto"]:
        _falla(mexc["texto"])
    okx = medir({"casa": "okx", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    _exige(okx, "Al cierre", "219,87")
    if "razón de OKX no se pide" not in okx["texto"]:
        _falla(okx["texto"])
    print("OK  caza con sala roja, engorde continuo y legión Iron; Igris en 135,44")


def la_foto_separa_la_compra_de_la_oz() -> None:
    """La red sale de la compra. Si el extremo baja después, la Oz de la foto ya no es esa compra.
    El fantasma sentado no mueve esos números: la foto lo dice. La caza no se reescribe."""
    from casa.puerta import _armar_foto

    c = Cazador(42, red=0.018)
    c.ver(41.24266, 41.30, 41.25)
    c.ver(41.24266, 41.40, 41.33)
    if not c.lleno or not c.red_viva:
        _falla(f"no quedo llena {c.lleno} {c.red_viva}")
    compra = c.fill_px
    red = c.red
    c.ver(41.17, 41.20, 41.18)
    if not c.lleno or not c.red_viva:
        _falla("el suelo nuevo cobro la red o solto la vida")
    if abs(c.red - red) > 1e-9:
        _falla(f"la red se movio con el extremo: {c.red}")
    if abs(c.red - compra * (1.0 + c.red_gap)) > 1e-6:
        _falla(f"la red no es la compra por el hueco: red={c.red} compra={compra} gap={c.red_gap}")
    if abs(c.oz - 41.17 * (1.0 + c.oz_gap)) > 1e-6:
        _falla(f"la Oz no siguio al extremo: {c.oz}")
    if abs(c.oz - compra) < 1e-4:
        _falla("la Oz no se aparto de la compra")
    foto = _armar_foto(
        aire=11.16,
        herida=-0.91,
        monedas=4.08,
        vacio=False,
        caza=c,
        oye_caza=False,
        cuenta_vacia=True,
        lado_fantasma="LONG",
        fantasma=object(),
        corte_fantasma=41.17,
        borde=41.17,
    )
    nota = foto["caza"]["nota"]
    if "compra" not in nota or "fantasma" not in nota.lower():
        _falla(nota)
    if foto["caza"]["compra"] is None:
        _falla("falta la compra en la foto")
    if abs(foto["caza"]["compra"] - round(compra, 4)) > 1e-9:
        _falla(f"compra {foto['caza']['compra']}")
    if foto["margen"]["borde"] != round(41.17, 4):
        _falla(f"borde {foto['margen']}")
    print("OK  la foto separa compra y Oz, y avisa si el fantasma sienta la caza")
    print("    ", nota)


def main() -> None:
    un_cero_coma_nueve_no_arma()
    la_oz_queda_detras_y_la_red_delante()
    la_sangre_apaga_la_red()
    la_red_siguiente_nace_mas_lejos()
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
    la_foto_separa_la_compra_de_la_oz()
    print("CAZA EN PIE")


if __name__ == "__main__":
    main()
