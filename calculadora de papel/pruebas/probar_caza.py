"""La caza de papel. Vacío, Oz, red, y el cero del viaje. No es la escalera."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.caza import OZ_GAP, RED, RED_CORTO, SANGRE, VACIO, Cazador, masa_de_peldaños  # noqa: E402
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


def _comprar(c: Cazador) -> None:
    """Arma en el vacío y vuelve a la Oz. El cierre no toca la sangre."""
    c.ver(98, 98.2, 98.05)
    hechos = c.ver(98, 98.6, 98.5)
    if not any(h["tipo"] == "toma" for h in hechos) or not c.lleno or not c.red_viva:
        _falla(f"no compro en la vuelta {hechos}")


def la_oz_queda_detras_y_la_roja_debajo() -> None:
    c = Cazador(100)
    c.ver(98, 98.2, 98.05)
    if not c.armado or c.lleno:
        _falla("no quedo armada sin llenar")
    _cerca(c.oz, 98 * (1 + OZ_GAP), "la Oz es 0,2 detras del extremo")
    hechos = c.ver(98, 98.6, 98.5)
    toma = [h for h in hechos if h["tipo"] == "toma"]
    if len(toma) != 1 or not c.lleno or not c.red_viva:
        _falla(f"no lleno en la vuelta {hechos}")
    if not (c.red < c.fill_px):
        _falla(f"la roja no quedo debajo: {c.red} fill {c.fill_px}")
    _cerca(c.red, c.fill_px * (1 - RED), "la roja es 0,7 debajo de la Oz")
    if not (c.sangre_px > c.fill_px):
        _falla("la sangre no quedo arriba")
    _cerca(c.sangre_px, c.fill_px * (1 + SANGRE), "la sangre es 1,2 encima")
    if abs(c.sangre - SANGRE) > 1e-12:
        _falla(f"el estiron salto sin caminar el frente: {c.sangre}")
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la misma vela compro la roja")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("el cero se movio")
    if c.red_base != RED or abs(RED - RED_CORTO) < 1e-12:
        _falla("la primera roja larga no es 0,7")
    print("OK  Oz 0,2  roja 0,7 debajo  sangre 1,2 arriba  el cero no se mueve")


def la_sangre_arriba_cierra_el_largo() -> None:
    c = Cazador(100)
    _comprar(c)
    if abs(c.sangre_para_engorde - SANGRE) > 1e-12:
        _falla("el engorde de sangre dejo de mirar la base")
    # Bajar sin tocar la roja no es sangre: la sangre quedó arriba.
    medio = (c.red + c.fill_px) / 2
    hechos_viejos = c.ver(medio, c.fill_px, c.fill_px)
    if any(h["tipo"] == "sangre" for h in hechos_viejos) or not c.red_viva or not c.lleno:
        _falla(f"el bajo cerro o mato la roja {hechos_viejos}")
    alto = c.sangre_px * 1.01
    hechos = c.ver(c.fill_px, alto, c.fill_px)
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la sangre no fue primera: compro la roja")
    if not any(h.get("cierra") for h in hechos if h["tipo"] == "sangre"):
        _falla(f"la sangre no cerro el largo {hechos}")
    if c.lleno or c.red_viva or c.ventas != 1 or c.matadas != 1:
        _falla(f"el largo siguio vivo {hechos} ventas={c.ventas}")
    if c.siguiente_peldaño != 1 or c.escalones_red != 0 or c.campana_oz0 != 0:
        _falla(f"la sangre no olvido la campaña peldaño={c.siguiente_peldaño}")
    if c.lado != "LONG" or c.compras != 1:
        _falla("abro un corto o compre en la subida")
    print("OK  la sangre de arriba apaga la roja y cierra el largo")


def la_roja_de_abajo_compra_mas() -> None:
    c = Cazador(100)
    _comprar(c)
    cursor = c.siguiente_peldaño
    compras = c.compras
    roja = c.red
    if not (roja < c.fill_px):
        _falla("la roja no estaba debajo")
    bajo = roja * 0.999
    espera = c.ver(bajo, roja, bajo)
    if any(h["tipo"] == "red" for h in espera) or c.compras != compras or c.rastro != "largo":
        _falla(f"la mecha sola compro {espera}")
    hechos = c.ver(bajo, c.oz * 1.001, c.oz)
    if not any(h["tipo"] == "red" for h in hechos) or c.compras != compras + 1:
        _falla(f"el rastro no compro mas {hechos}")
    if not c.lleno or not c.red_viva or not (c.red < c.fill_px) or c.ventas:
        _falla("la roja vendio o no replanto debajo")
    if c.siguiente_peldaño <= cursor or c.escalones_red < 1 or c.redes != 1:
        _falla(f"el engorde no siguio cursor={c.siguiente_peldaño} escalones={c.escalones_red}")
    if abs(c.campana - 100 * (1 - VACIO)) > 1e-9:
        _falla("comprar movio el cero")
    if abs(c.red_gap - RED) > 1e-12:
        _falla(f"la expansiva se encendio sola: {c.red_gap}")
    # El frente caminó más de 0,5 %: el estirón suma 0,1 y la masa sigue en 1,2.
    if abs(c.sangre - (SANGRE + 0.001)) > 1e-9 or abs(c.sangre_para_engorde - SANGRE) > 1e-12:
        _falla(f"el estiron no se portó: sangre={c.sangre}")
    if not (c.sangre_px > c.fill_px):
        _falla("la sangre estirada no quedo arriba")
    print("OK  la roja de abajo arma el rastro y compra mas")


def la_roja_expansiva_sigue_apagada_y_el_dial_aleja_abajo() -> None:
    quieta = Cazador(100)
    _comprar(quieta)
    bajo = quieta.red * 0.999
    quieta.ver(bajo, quieta.red, bajo)
    quieta.ver(bajo, quieta.oz * 1.001, quieta.oz)
    if abs(quieta.red_gap - RED) > 1e-12:
        _falla("sin dial la siguiente roja se alejo")
    c = Cazador(100, paso_red_aleja=0.001)
    _comprar(c)
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    if abs(c.red_gap - 0.008) > 1e-9 or not (c.red < c.fill_px):
        _falla(f"la expansiva no alejo hacia abajo gap={c.red_gap} red={c.red}")
    _cerca(c.red, c.fill_px * (1 - 0.008), "la segunda roja nace mas abajo")
    print("OK  expansiva apagada; si se prende, la roja se aleja por debajo")


def el_largo_no_abre_el_corto_de_cero_coma_ocho() -> None:
    """El 0,8 del corto existe en el vivo. Aquí no abre bolsa. La primera roja sigue en 0,7."""
    if abs(RED_CORTO - 0.008) > 1e-12 or abs(RED - 0.007) > 1e-12:
        _falla("los numeros de la roja no son los del vivo")
    base = Cazador(100)
    _comprar(base)
    fino = Cazador(100, red=0.008, red_engorde=0.007)
    _comprar(fino)
    _cerca(fino.red, fino.fill_px * (1 - 0.008), "el dial de la oreja queda debajo")
    if abs(fino.red_para_engorde - 0.007) > 1e-12:
        _falla("el engorde no asumio 0,7")
    if fino.lado != "LONG" or fino.redes:
        _falla("el dial abrio un corto")
    # La masa de la primera compra oye el 0,7 contra la oreja de 0,8.
    if not (fino.ultima < base.ultima):
        _falla(f"el engorde no se encogio: {fino.ultima} contra {base.ultima}")
    print("OK  el largo no abre el corto; el dial 0,8/0,7 solo achica la masa")


def la_misma_vela_la_sangre_va_primero() -> None:
    espera = Cazador(100)
    hechos = espera.ver(98, 120, 98.5)
    if any(h["tipo"] in ("red", "sangre") for h in hechos) or not espera.lleno:
        _falla(f"la mecha de la misma vela disparo una oreja {hechos}")
    if not (espera.red < espera.fill_px < espera.sangre_px):
        _falla("las orejas quedaron del lado viejo")
    sangre = Cazador(100)
    hechos = sangre.ver(98, 120, 110)
    if any(h["tipo"] == "red" for h in hechos):
        _falla("con el cierre arriba compro la roja")
    if not any(h["tipo"] == "sangre" for h in hechos) or sangre.red_viva:
        _falla(f"el cierre no armo la sangre {hechos}")
    # El cierre se quedó en la punta: el callback de cierre todavía no volvió.
    if not sangre.lleno or sangre.rastro != "cierre":
        _falla("cerro sin que el precio volviera el 0,2")
    print("OK  misma vela: la mecha no dispara; el cierre arriba arma la sangre")


def la_sala_roja_suma_dos_coma_cuarenta_y_cinco() -> None:
    saco = masa_de_peldaños(10, 0.20, 0.01, 0.50)
    _cerca(saco, 2.45, "rojo en 1 %: 0,20+…+0,29")
    print("OK  sala roja en 1 % suma 2,45")


def el_engorde_sigue_tras_la_roja_y_la_sangre_resetea() -> None:
    c = Cazador(100, sala="rojo", paso_red_aleja=0)
    profundo = 100 * (1 - VACIO) * (1 - 0.010)
    c.ver(profundo, profundo, profundo)
    c.ver(profundo, c.oz * 1.01, c.oz)
    if c.siguiente_peldaño != 11 or not c.red_viva or c.ventas:
        _falla(f"la primera compra no dejo el cursor en 11: {c.siguiente_peldaño}")
    cursor = c.siguiente_peldaño
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    if c.siguiente_peldaño <= cursor or not c.lleno or c.redes != 1:
        _falla(f"la roja no siguio el engorde: {c.siguiente_peldaño}")
    alto = c.sangre_px * 1.01
    hechos = c.ver(c.fill_px, alto, c.fill_px * 0.99)
    if not any(h.get("cierra") for h in hechos if h["tipo"] == "sangre"):
        _falla("la sangre no cerro")
    if c.siguiente_peldaño != 1 or c.escalones_red != 0 or c.lleno:
        _falla(f"la sangre no reseteo el engorde: {c.siguiente_peldaño}")
    print("OK  engorde sigue tras la roja y la sangre lo resetea")


def el_tope_congela_el_peldaño() -> None:
    c = Cazador(100, sala="rojo", engorde_inicio=0.48, engorde_incremento=0.01, engorde_tope=0.50, paso_red_aleja=0)
    profundo = 100 * (1 - VACIO) * (1 - 0.003)
    c.ver(profundo, profundo, profundo)
    c.ver(profundo, c.oz * 1.01, c.oz)
    _cerca(c.ultima, 0.48 + 0.49 + 0.50, "antes del tope suma creciente")
    if c.siguiente_peldaño != 4:
        _falla(f"cursor tras tres peldaños: {c.siguiente_peldaño}")
    antes = c.siguiente_peldaño
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    nuevos = c.siguiente_peldaño - antes
    if nuevos < 1:
        _falla("la roja no sumo peldaños en el tope")
    _cerca(c.ultima, 0.50 * nuevos, "pasado el tope cada peldaño vale el máximo")
    alto = c.sangre_px * 1.01
    c.ver(c.fill_px, alto, c.fill_px * 0.99)
    if c.siguiente_peldaño != 1:
        _falla("la sangre no devolvio el arranque")
    mas = 100 * (1 - VACIO) * (1 - 0.002)
    c.ver(mas, mas, mas)
    c.ver(mas, c.oz * 1.01, c.oz)
    _cerca(c.ultima, 0.48 + 0.49, "tras la sangre la escalera nace de nuevo")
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


def la_venta_cara_baja_el_quiebre_y_la_caza_no_abre_corto() -> None:
    """Una suelta por encima de la entrada baja el cero. La caza no abre la otra bolsa."""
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
            {"t": 1755040800000, "o": 98.5, "h": 98.7, "l": 97.2, "c": 97.6},
        ]
    }
    salida = _racha_caza("bybit", pedido, e, cinta, "", False, False)
    if "por debajo" not in salida["texto"] or "otra bolsa" not in salida["texto"]:
        _falla(salida["texto"])
    if _cifra(salida, "Compras") == "0" or _cifra(salida, "Rojas") == "0":
        _falla(f"no compro la roja: {salida['lineas']}")
    libro = Libro()
    libro.abrir_largo(1, 100)
    libro.reducir_largo(0.5, 150)
    if libro.largo.quiebre() is None or libro.largo.quiebre() >= 100:
        _falla("la venta cara no bajo el cero")
    if libro.corto.cantidad > 1e-9:
        _falla("la venta abrio un corto")
    print(f"OK  quiebre {libro.largo.quiebre()} bajo el cien; la roja compro y no abrio corto")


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


def _sello_cinta(salida: dict, frases: tuple[str, ...]) -> None:
    for frase in frases:
        if frase not in salida["texto"]:
            _falla(salida["texto"])
    if "por debajo" not in salida["texto"] or "por encima" not in salida["texto"]:
        _falla("el relato no dijo el lado de la roja y de la sangre")


def en_la_cinta() -> None:
    solo = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if solo["vacia"]:
        _falla(solo["texto"])
    _sello_cinta(solo, ("Sala rojo", "escalera de un dólar", "la otra bolsa", "compra más"))
    # En la vela diaria el alto y el bajo suelen tocar sangre y roja a la vez.
    # La sangre va primero, así que la roja casi no llega a comprar. El caso
    # sintético de arriba es el que muestra la compra de la roja.
    if _cifra(solo, "Compras") == "0" or _cifra(solo, "Sangre") == "0":
        _falla(f"la cinta no camino: {solo['lineas']}")
    diez = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if diez["vacia"]:
        _falla(diez["texto"])
    pleno = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pleno["vacia"]:
        _falla(pleno["texto"])
    _sello_cinta(pleno, ("quiebre del viaje, no desde el promedio", "1 % de la masa"))
    if "legión por tramos" not in pleno["texto"] and "tramos de 10" not in pleno["texto"]:
        _falla(pleno["texto"])
    mexc = medir({"casa": "mexc", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "modo": "cruzado"})
    if "cinta de MEXC" not in mexc["texto"]:
        _falla(mexc["texto"])
    okx = medir({"casa": "okx", "camino": "racha", "aire": 80, "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if "razón de OKX" not in okx["texto"]:
        _falla(okx["texto"])
    print(
        "OK  cinta "
        f"aire80={_cifra(solo, 'Al cierre')} peor={_cifra(solo, 'Peor aire')} "
        f"compras={_cifra(solo, 'Compras')} rojas={_cifra(solo, 'Rojas')} sangre={_cifra(solo, 'Sangre')} "
        f"pleno={_cifra(pleno, 'Al cierre')} diez={_cifra(diez, 'Al cierre')} "
        f"mexc={_cifra(mexc, 'Al cierre')}"
    )


def la_foto_separa_la_compra_de_la_oz() -> None:
    """Doctrina #6: la roja nace debajo de la compra. La foto (#4) muestra esa compra
    y avisa si el fantasma sienta la caza. Un suelo nuevo que no toca la roja no la mueve."""
    from casa.puerta import _armar_foto

    c = Cazador(42, red=0.018)
    c.ver(41.24266, 41.30, 41.25)
    c.ver(41.24266, 41.40, 41.33)
    if not c.lleno or not c.red_viva:
        _falla(f"no quedo llena {c.lleno} {c.red_viva}")
    compra = c.fill_px
    red = c.red
    sangre = c.sangre_px
    if not (c.red < compra < c.sangre_px):
        _falla(f"roja/compra/sangre mal ordenados: {c.red} {compra} {c.sangre_px}")
    if abs(c.red - compra * (1.0 - c.red_gap)) > 1e-6:
        _falla(f"la roja no es la compra por el hueco abajo: red={c.red} compra={compra} gap={c.red_gap}")
    c.ver(41.17, 41.20, 41.18)
    if not c.lleno or not c.red_viva:
        _falla("el suelo nuevo cobro la red o solto la vida")
    if abs(c.red - red) > 1e-9:
        _falla(f"la roja se movio con el extremo: {c.red}")
    if abs(c.sangre_px - sangre) > 1e-9:
        _falla(f"la sangre se movio sola: {c.sangre_px}")
    if abs(c.fill_px - compra) > 1e-9:
        _falla(f"la compra se reescribio: {c.fill_px}")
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
    if "fantasma" not in nota.lower():
        _falla(nota)
    if foto["caza"]["compra"] is None:
        _falla("falta la compra en la foto")
    if abs(foto["caza"]["compra"] - round(compra, 4)) > 1e-9:
        _falla(f"compra {foto['caza']['compra']}")
    if foto["caza"].get("sangre_px") in (None, 0):
        _falla("falta la sangre en la foto")
    if foto["margen"]["borde"] != round(41.17, 4):
        _falla(f"borde {foto['margen']}")
    print("OK  la foto guarda compra y sangre; la roja queda debajo; el fantasma avisa")
    print("    ", nota)


def main() -> None:
    un_cero_coma_nueve_no_arma()
    la_oz_queda_detras_y_la_roja_debajo()
    la_sangre_arriba_cierra_el_largo()
    la_roja_de_abajo_compra_mas()
    la_roja_expansiva_sigue_apagada_y_el_dial_aleja_abajo()
    el_largo_no_abre_el_corto_de_cero_coma_ocho()
    la_misma_vela_la_sangre_va_primero()
    la_sala_roja_suma_dos_coma_cuarenta_y_cinco()
    el_engorde_sigue_tras_la_roja_y_la_sangre_resetea()
    el_tope_congela_el_peldaño()
    el_campo_multiplica_la_escalera()
    la_venta_cara_baja_el_quiebre_y_la_caza_no_abre_corto()
    la_escalera_no_se_mueve_si_la_caza_esta_apagada()
    en_la_cinta()
    la_foto_separa_la_compra_de_la_oz()
    print("CAZA EN PIE")


if __name__ == "__main__":
    main()
