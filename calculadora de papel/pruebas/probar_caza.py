"""La caza de papel. Dos campanas, Oz, red, sangre y vacío nuevo tras el cobro."""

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
    if abs(c.wake - 100) > 1e-12 or abs(c.vacio_px - 100) > 1e-12:
        _falla("el wake o el vacío se movieron sin tocar")
    print("OK  0,9 no arma; wake y vacío quietos")


def la_campana_de_abajo_arma_long() -> None:
    c = Cazador(100)
    bajo = 100 * (1 - VACIO)
    hechos = c.ver(bajo, 99, bajo)
    if not any(h.get("tipo") == "vacio" and h.get("lado") == "LONG" for h in hechos):
        _falla(f"no toco la campana de abajo {hechos}")
    if c.lado != "LONG" or not c.armado:
        _falla("no armo el largo")
    _cerca(c.activacion_px, bajo, "activacion = campana abajo")
    _cerca(c.campana_abajo, bajo, "campana abajo")
    if c.espera_campanas:
        _falla("sigue esperando campanas")
    print("OK  campana de abajo arma LONG")


def la_campana_de_arriba_arma_short() -> None:
    c = Cazador(100)
    alto = 100 * (1 + VACIO)
    hechos = c.ver(100.5, alto, alto)
    if not any(h.get("tipo") == "vacio" and h.get("lado") == "SHORT" for h in hechos):
        _falla(f"no toco la campana de arriba {hechos}")
    if c.lado != "SHORT" or not c.armado:
        _falla("no armo el corto")
    _cerca(c.activacion_px, alto, "activacion = campana arriba")
    _cerca(c.campana_arriba, alto, "campana arriba")
    print("OK  campana de arriba arma SHORT")


def _comprar_long(c: Cazador) -> None:
    """Arma en la campana de abajo y vuelve a la Oz. El cierre no toca la sangre."""
    c.ver(98, 98.2, 98.05)
    hechos = c.ver(98, 98.6, 98.5)
    if not any(h["tipo"] == "toma" for h in hechos) or not c.lleno or not c.red_viva:
        _falla(f"no compro en la vuelta {hechos}")
    if c.lado != "LONG":
        _falla("no quedo en largo")


def _vender_short(c: Cazador) -> None:
    """Arma en la campana de arriba y vuelve a la Oz del corto."""
    alto = 100 * (1 + VACIO)
    c.ver(100.2, alto * 1.001, alto)
    hechos = c.ver(c.oz * 0.999, alto * 1.001, c.oz)
    if not any(h["tipo"] == "toma" for h in hechos) or not c.lleno or not c.red_viva:
        _falla(f"no vendio en la vuelta short {hechos}")
    if c.lado != "SHORT":
        _falla("no quedo en corto")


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
    if toma[0].get("lado") != "LONG":
        _falla("la toma no marco LONG")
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
    if abs(c.wake - 100) > 1e-12:
        _falla("el wake se movio")
    if abs(c.campana_abajo - 100 * (1 - VACIO)) > 1e-9:
        _falla("el vacío se movio sin cobro")
    if c.red_base != RED or abs(RED - RED_CORTO) < 1e-12:
        _falla("la primera roja larga no es 0,7")
    print("OK  Oz 0,2  roja 0,7 debajo  sangre 1,2 arriba  wake quieto")


def short_roja_arriba_sangre_abajo() -> None:
    c = Cazador(100)
    _vender_short(c)
    if not (c.red > c.fill_px):
        _falla(f"la roja short no quedo arriba: {c.red} fill {c.fill_px}")
    _cerca(c.red, c.fill_px * (1 + RED_CORTO), "roja short 0,8 arriba")
    if not (c.sangre_px < c.fill_px):
        _falla("la sangre short no quedo abajo")
    _cerca(c.sangre_px, c.fill_px * (1 - SANGRE), "sangre short 1,2 abajo")
    if abs(c.red_para_engorde - RED) > 1e-12:
        _falla("el engorde short no asume 0,7")
    if abs(c.red_gap - RED_CORTO) > 1e-12:
        _falla(f"la oreja short no es 0,8: {c.red_gap}")
    print("OK  short: Red 0,8 arriba · Sangre 1,2 abajo · engorde como 0,7")


def la_sangre_arriba_cierra_el_largo() -> None:
    """Sangre arriba: apaga la roja, arma SHORT contrario con engorde y deja Sangre+Red."""
    c = Cazador(100, sala="rojo")
    _comprar_long(c)
    oz_prev = float(c.fill_px)
    if abs(c.sangre_para_engorde - SANGRE) > 1e-12:
        _falla("el engorde de sangre dejo de mirar la base")
    medio = (c.red + oz_prev) / 2
    hechos_viejos = c.ver(medio, oz_prev, oz_prev)
    if any(h["tipo"] == "sangre" for h in hechos_viejos) or not c.red_viva or not c.lleno:
        _falla(f"el bajo cerro o mato la roja {hechos_viejos}")
    alto = c.sangre_px * 1.0001
    hechos = c.ver(oz_prev, alto, oz_prev)
    if any(h["tipo"] == "red" for h in hechos):
        _falla("la sangre no fue primera: compro la roja")
    cobro = [h for h in hechos if h["tipo"] == "sangre" and h.get("cierra")]
    if not cobro:
        _falla(f"la sangre no lleno la orden contraria {hechos}")
    if c.lado != "SHORT" or not c.lleno or not c.red_viva or c.espera_campanas:
        _falla(f"tras sangre no quedo SHORT con Sangre+Red: lado={c.lado} red_viva={c.red_viva} esp={c.espera_campanas}")
    if c.ventas != 1 or c.matadas != 1 or c.escalones_red != 0:
        _falla(f"contadores mal: ventas={c.ventas} matadas={c.matadas} esc={c.escalones_red}")
    _cerca(float(cobro[0]["dolares"]), masa_de_peldaños(10, 0.20, 0.003, 0.30), "sangre al 1,2 % = 10 peldaños")
    if abs(c.wake - 100) > 1e-12:
        _falla("el wake se movio tras la sangre")
    if abs(c.cero_abs - oz_prev) > 1e-9:
        _falla(f"el Cero absoluto no quedo en la Oz contraria: {c.cero_abs} vs {oz_prev}")
    if any(h.get("tipo") == "vacio" and h.get("fase") == "nace" for h in hechos):
        _falla("no debia plantar vacío dual tras sangre")
    print("OK  la sangre apaga la roja, arma orden contraria con engorde y deja Sangre+Red")


def tras_cobro_no_rearma_hasta_campana_y_primera_es_cero_veinte() -> None:
    """Tras sangre: Oz congelada entre peldaños; solo avanza al cruzar Red 0,1."""
    c = Cazador(100, sala="rojo")
    _comprar_long(c)
    sang = float(c.sangre_px)
    c.ver(c.fill_px, sang, sang)
    if not c.armado or c.lado != "SHORT" or c.origen != "sangre":
        _falla(f"no armo SHORT desde sangre: armado={c.armado} lado={c.lado} orig={c.origen}")
    oz_inicial = float(c.oz)
    _cerca(c.masa, 2.135, "sangre al 1,2 % arma 10 peldaños (2,135)")
    # Sube +0,04 % sin cruzar peldaño 13 → Oz y masa se quedan congeladas.
    c.ver(oz_inicial * 1.001, sang * 1.0004, sang * 1.0004)
    if abs(c.oz - oz_inicial) > 1e-12 or abs(c.masa - 2.135) > 1e-9:
        _falla(f"Oz se movio por centavos sin cruzar peldaño: {oz_inicial} -> {c.oz} masa={c.masa}")
    # Cruza peldaño 13 (+0,1 %) → Oz sube y masa suma peldaño 11 (0,23) a 2,365.
    h13 = c.ver(oz_inicial * 1.001, c.red_mental_sig * 1.0001, c.red_mental_sig * 1.0001)
    if not any(h["tipo"] == "red_mental" and h.get("peldaño") == 13 for h in h13):
        _falla(f"no disparo Red 0,1 #13 en sangre: {h13}")
    if c.oz <= oz_inicial:
        _falla("Oz no avanzo al cruzar peldaño 13")
    _cerca(c.masa, 2.365, "sangre peldaño 13 = 2,365")
    # Rebote cierra la Oz de sangre y la limpia.
    h_fill = c.ver(c.oz * 0.999, c.extremo, c.oz)
    if not any(h["tipo"] == "sangre" and h.get("cierra") for h in h_fill):
        _falla(f"no lleno la Oz de sangre: {h_fill}")
    if c.armado or c.oz != 0.0 or c.extremo != 0.0:
        _falla(f"la Oz no se limpio tras llenar: armado={c.armado} oz={c.oz}")
    print("OK  sangre: Oz congelada entre peldaños, engorda en Red 0,1 y limpia al llenar")


def la_roja_de_abajo_compra_mas() -> None:
    c = Cazador(100)
    _comprar_long(c)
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
    if abs(c.wake - 100) > 1e-12:
        _falla("comprar movio el wake")
    if abs(c.red_gap - (RED + 0.001)) > 1e-12:
        _falla(f"la expansiva no subio a 0,8: {c.red_gap}")
    if abs(c.sangre - (SANGRE + 0.001)) > 1e-9 or abs(c.sangre_para_engorde - SANGRE) > 1e-12:
        _falla(f"el estiron no se portó: sangre={c.sangre}")
    if not (c.sangre_px > c.fill_px):
        _falla("la sangre estirada no quedo arriba")
    print("OK  la roja de abajo arma el rastro y compra mas")


def la_roja_expansiva_sigue_apagada_y_el_dial_aleja_abajo() -> None:
    quieta = Cazador(100, paso_red_aleja=0)
    _comprar_long(quieta)
    bajo = quieta.red * 0.999
    quieta.ver(bajo, quieta.red, bajo)
    quieta.ver(bajo, quieta.oz * 1.001, quieta.oz)
    if abs(quieta.red_gap - RED) > 1e-12:
        _falla("con dial en 0 la siguiente roja se alejo")
    c = Cazador(100)
    _comprar_long(c)
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    if abs(c.red_gap - 0.008) > 1e-9 or not (c.red < c.fill_px):
        _falla(f"la expansiva no alejo hacia abajo gap={c.red_gap} red={c.red}")
    _cerca(c.red, c.fill_px * (1 - 0.008), "la segunda roja nace a 0,8")
    bajo2 = c.red * 0.999
    c.ver(bajo2, c.red, bajo2)
    c.ver(bajo2, c.oz * 1.001, c.oz)
    _cerca(c.red_gap, 0.009, "la tercera roja nace a 0,9")
    print("OK  expansiva 0,1 por defecto (0,7 → 0,8 → 0,9); en 0 queda fija en 0,7")


def el_dial_largo_0_8_solo_achica_masa() -> None:
    """En largo, el dial 0,8/0,7 achica masa; no abre corto por sí solo."""
    if abs(RED_CORTO - 0.008) > 1e-12 or abs(RED - 0.007) > 1e-12:
        _falla("los numeros de la roja no son los del vivo")
    base = Cazador(100)
    _comprar_long(base)
    fino = Cazador(100, red=0.008, red_engorde=0.007)
    _comprar_long(fino)
    _cerca(fino.red, fino.fill_px * (1 - 0.008), "el dial de la oreja queda debajo")
    if abs(fino.red_para_engorde - 0.007) > 1e-12:
        _falla("el engorde no asumio 0,7")
    if fino.lado != "LONG" or fino.redes:
        _falla("el dial abrio un corto")
    if not (fino.ultima < base.ultima):
        _falla(f"el engorde no se encogio: {fino.ultima} contra {base.ultima}")
    print("OK  dial 0,8/0,7 en largo solo achica la masa")


def la_misma_vela_la_sangre_va_primero() -> None:
    # El alto también pasa por la campana de arriba: el cierre decide el lado.
    espera = Cazador(100)
    hechos = espera.ver(98, 120, 98.5)
    if any(h["tipo"] in ("red", "sangre") for h in hechos) or not espera.lleno:
        _falla(f"la mecha de la misma vela disparo una oreja {hechos}")
    if espera.lado != "LONG":
        _falla("con cierre cerca de abajo debia ganar el largo")
    if not (espera.red < espera.fill_px < espera.sangre_px):
        _falla("las orejas quedaron del lado viejo")
    # Cierre por encima de la sangre pero aún más cerca de la campana de abajo:
    # entra LONG y en esa misma vela la sangre arma el rastro contrario (SHORT).
    sangre = Cazador(100)
    hechos = sangre.ver(98, 120, 99.5)
    if not any(h.get("tipo") == "toma" and h.get("lado") == "LONG" for h in hechos):
        _falla(f"el desempate no eligio el largo: {hechos}")
    if any(h["tipo"] == "red" for h in hechos):
        _falla("con el cierre arriba compro la roja")
    if not any(h["tipo"] == "sangre" for h in hechos) or sangre.red_viva:
        _falla(f"el cierre no armo la sangre {hechos}")
    if not sangre.lleno or sangre.lado != "SHORT" or sangre.rastro != "corto":
        _falla(f"no armo el rastro contrario SHORT: lado={sangre.lado} rastro={sangre.rastro}")
    print("OK  misma vela: la mecha no dispara; el cierre arriba arma la sangre")


def la_sala_roja_suma_dos_coma_cuarenta_y_cinco() -> None:
    saco = masa_de_peldaños(10, 0.20, 0.003, 0.30)
    _cerca(saco, 2.135, "rojo en 1 %: 0,20+…+0,227")
    print("OK  sala roja en 1 % suma 2,135")


def el_engorde_sigue_tras_la_roja_y_la_sangre_resetea() -> None:
    c = Cazador(100, sala="rojo", paso_red_aleja=0)
    profundo = 100 * (1 - 0.022)
    c.ver(profundo, profundo, profundo)
    c.ver(profundo, c.oz * 1.01, c.oz)
    # Extremo a −2,2 % (Oz a −2,0 % doctrinal) = 20 peldaños sumados (0,20..0,257 = 4,57 $).
    _cerca(c.ultima, masa_de_peldaños(20, 0.20, 0.003, 0.30), "primera Oz a 2 % = 20 peldaños")
    if c.siguiente_peldaño != 21 or not c.red_viva or c.ventas:
        _falla(f"la primera compra no anclo el cursor al Cero: {c.siguiente_peldaño}")
    cursor = c.siguiente_peldaño
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    if c.siguiente_peldaño <= cursor or not c.lleno or c.redes != 1:
        _falla(f"la roja no siguio el engorde: {c.siguiente_peldaño}")
    sang = float(c.sangre_px)
    hechos = c.ver(sang * 0.996, sang, sang * 0.996)
    cobro = next((h for h in hechos if h["tipo"] == "sangre" and h.get("cierra")), None)
    if not cobro:
        _falla("la sangre no lleno la orden contraria")
    if cobro.get("peldaño_desde") != 1 or cobro.get("peldaño_hasta") != 10 or c.escalones_red != 0:
        _falla(f"la sangre no reseteo el engorde: {cobro} esc={c.escalones_red}")
    if c.siguiente_peldaño != 11 or not c.lleno or c.lado != "SHORT":
        _falla(f"estado tras sangre mal: pel={c.siguiente_peldaño} lado={c.lado}")
    print("OK  engorde sigue tras la roja y la sangre lo resetea")


def el_tope_congela_el_peldaño() -> None:
    c = Cazador(100, sala="rojo", engorde_inicio=0.48, engorde_incremento=0.01, engorde_tope=0.50, paso_red_aleja=0)
    profundo = 100 * (1 - VACIO) * (1 - 0.003)
    c.ver(profundo, profundo, profundo)
    c.ver(profundo, c.oz * 1.01, c.oz)
    # Primera Oz: suma los peldaños hasta el precio de la Oz (13 peldaños: 0,48, 0,49, 0,50×11).
    n0 = c.siguiente_peldaño - 1
    _cerca(c.ultima, masa_de_peldaños(n0, 0.48, 0.01, 0.50), "primera Oz = serie con tope")
    if n0 < 10:
        _falla(f"cursor tras primera Oz: {c.siguiente_peldaño}")
    antes = c.siguiente_peldaño
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    nuevos = c.siguiente_peldaño - antes
    if nuevos < 1:
        _falla("la roja no sumo peldaños en el tope")
    _cerca(c.ultima, 0.50 * nuevos, "pasado el tope cada peldaño vale el máximo")
    sang = float(c.sangre_px)
    hechos = c.ver(sang * 0.996, sang, sang * 0.996)
    cobro = next(h for h in hechos if h.get("cierra"))
    if cobro.get("peldaño_desde") != 1:
        _falla(f"la sangre no devolvio el arranque: {cobro}")
    n1 = c.siguiente_peldaño - 1
    _cerca(c.ultima, masa_de_peldaños(n1, 0.48, 0.01, 0.50), "tras la sangre reinicia serie desde 0,48")
    print("OK  al tope cada 0,1 engorda solo con el máximo")


def el_campo_multiplica_la_escalera() -> None:
    justo = Cazador(100, sala="rojo")
    justo.ver(100 * (1 - VACIO), 100, 90, factor=3)
    # Vista armada: 10 peldaños (Oz a 1 %) × campo; aún no compra.
    diez = masa_de_peldaños(10, 0.20, 0.003, 0.30)
    _cerca(justo.masa, diez * 3, "en el vacío 10 peldaños × campo")
    if justo.uso_campo or justo.lleno:
        _falla("marco campo sin comprar")
    extremo = 100 * (1 - VACIO) * (1 - 0.002)
    c = Cazador(100, sala="rojo")
    c.ver(extremo, extremo, extremo, factor=3)
    if c.lleno:
        _falla("lleno sin volver a la Oz")
    if not (c.masa > diez * 3 - 1e-9):
        _falla(f"el campo no hincho la vista: {c.masa}")
    c.ver(extremo, c.oz * 1.01, c.oz, factor=3)
    if not c.uso_campo or not c.lleno:
        _falla("no compro el engorde con campo")
    n = c.siguiente_peldaño - 1
    _cerca(c.ultima, masa_de_peldaños(n, 0.20, 0.003, 0.30) * 3, "la primera Oz con campo multiplica la serie")
    print("OK  el campo multiplica la escalera de la sala")


def la_venta_cara_baja_el_quiebre_y_la_roja_compra() -> None:
    """Una suelta por encima de la entrada baja el cero. La cinta toca abajo y engorda."""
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
    print(f"OK  quiebre {libro.largo.quiebre()} bajo el cien; la roja compro")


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
    if _cifra(solo, "Compras") == "0" or _cifra(solo, "Sangre") == "0":
        _falla(f"la cinta no camino: {solo['lineas']}")
    diez = medir({"casa": "bybit", "camino": "racha", "caza": True, "beru": "apagado", "iron": False, "igris": False})
    if diez["vacia"]:
        _falla(diez["texto"])
    pleno = medir({"casa": "bybit", "camino": "racha", "aire": 80, "caza": True, "beru": "normal", "iron": True, "igris": True})
    if pleno["vacia"]:
        _falla(pleno["texto"])
    _sello_cinta(pleno, ("quiebre del viaje, no desde el promedio", "suelo del uno por ciento"))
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


def short_primera_roja_0_8_segunda_0_7() -> None:
    """(a) Misma vuelta: short arranca en 0,8 y con expansiva 0,1 sigue 0,9 → 1,0."""
    c = Cazador(100)
    _vender_short(c)
    _cerca(c.red, c.fill_px * (1 + RED_CORTO), "primera roja short 0,8")
    if abs(c.red_para_engorde - RED) > 1e-12:
        _falla("la primera ya no engorda como 0,7")
    alto = c.red * 1.001
    c.ver(c.red, alto, alto)
    hechos = c.ver(c.oz * 0.999, alto, c.oz)
    if not any(h["tipo"] == "red" for h in hechos) or c.redes != 1:
        _falla(f"la primera roja short no compro {hechos}")
    _cerca(c.red_gap, 0.009, "segunda roja short 0,9")
    _cerca(c.red, c.fill_px * (1 + 0.009), "segunda roja short precio 0,9")
    alto2 = c.red * 1.001
    c.ver(c.red, alto2, alto2)
    c.ver(c.oz * 0.999, alto2, c.oz)
    _cerca(c.red_gap, 0.010, "tercera roja short 1,0")
    if abs(c.red_para_engorde - RED) > 1e-12:
        _falla("la segunda no engorda como 0,7")
    print("OK  short misma vuelta: 0,8 → 0,9 → 1,0")


def short_tras_cobro_primera_roja_vuelve_a_0_8() -> None:
    """(b) Tras cobro, la 1ª Red short de la vuelta nueva vuelve a 0,8."""
    c = Cazador(100)
    _vender_short(c)
    alto = c.red * 1.001
    c.ver(c.red, alto, alto)
    c.ver(c.oz * 0.999, alto, c.oz)
    if abs(c.red_gap - 0.009) > 1e-12:
        _falla(f"no subio a 0,9 tras la primera roja: {c.red_gap}")
    bajo = c.sangre_px * 0.99
    hechos = c.ver(bajo, bajo * 1.004, bajo * 1.004)
    if not any(h.get("cierra") for h in hechos if h["tipo"] == "sangre"):
        _falla(f"no cobro el short {hechos}")
    if c.escalones_red != 0 or c.lado != "LONG" or not c.lleno:
        _falla(f"tras sangre no volteo a LONG limpio: esc={c.escalones_red} lado={c.lado}")
    # Otra sangre arriba vuelve a voltear a SHORT con primera Red a 0,8.
    alto = c.sangre_px * 1.0001
    h_s = c.ver(alto * 0.996, alto, alto * 0.996)
    if not any(h.get("cierra") for h in h_s if h["tipo"] == "sangre") or c.lado != "SHORT":
        _falla(f"no rearmo short en la sangre contraria: {h_s}")
    _cerca(c.red, c.fill_px * (1 + RED_CORTO), "tras sangre la primera roja short vuelve a 0,8")
    print("OK  tras cobro la primera Red short vuelve a 0,8")


def long_roja_siempre_0_7() -> None:
    """(c) Long: la Red siempre a 0,7 (primera y segunda)."""
    c = Cazador(100)
    _comprar_long(c)
    _cerca(c.red, c.fill_px * (1 - RED), "primera roja long 0,7")
    bajo = c.red * 0.999
    c.ver(bajo, c.red, bajo)
    c.ver(bajo, c.oz * 1.001, c.oz)
    if c.redes != 1:
        _falla("la segunda compra long no fue roja")
    _cerca(c.red, c.fill_px * (1 - 0.008), "segunda roja long 0,8")
    if abs(c.red_gap - 0.008) > 1e-12:
        _falla(f"el long no movio la oreja a 0,8: {c.red_gap}")
    print("OK  long: Red 0,7 → 0,8")


def red_short_y_long_mismo_monto_con_misma_profundidad() -> None:
    """(d) Red short/long: misma profundidad desde el Cero absoluto → mismo monto."""
    # 2,0 % desde Cero (wake 100) = 20 peldaños de 0,1 %. La oreja 0,8 vs 0,7
    # solo cambia dónde se toca la Red; el metro del engorde es el Cero.
    profundo_cero = 0.020

    diez = masa_de_peldaños(10, 0.20, 0.003, 0.30)
    largo = Cazador(100, sala="rojo")
    camp_l = 100 * (1 - VACIO)
    largo.ver(camp_l, camp_l * 1.001, camp_l)
    largo.ver(camp_l, largo.oz * 1.001, largo.oz)
    if largo.compras != 1 or abs(largo.ultima - diez) > 1e-9:
        _falla(f"long no arranco en 2,45: {largo.ultima}")
    if abs(largo.cero_abs - 100) > 1e-12:
        _falla("el Cero absoluto no nacio en el wake")
    act_l = float(largo.red)
    extremo_l = 100.0 * (1.0 - profundo_cero)
    if not (extremo_l < act_l):
        _falla("el extremo long no paso la Red")
    largo.ver(extremo_l, act_l, extremo_l)
    hechos_l = largo.ver(extremo_l, largo.oz * 1.001, largo.oz)
    if not any(h["tipo"] == "red" for h in hechos_l):
        _falla(f"long no compro la roja {hechos_l}")
    monto_l = float(largo.ultima)

    corto = Cazador(100, sala="rojo")
    camp_c = 100 * (1 + VACIO)
    corto.ver(camp_c * 0.999, camp_c, camp_c)
    corto.ver(corto.oz * 0.999, camp_c, corto.oz)
    if corto.compras != 1 or abs(corto.ultima - diez) > 1e-9:
        _falla(f"short no arranco en 2,45: {corto.ultima}")
    if abs(corto.red_gap - RED_CORTO) > 1e-12:
        _falla("la oreja short de prueba no nacio en 0,8")
    act_c = float(corto.red)
    # Con el peldaño colchón de la 1ª Red short (0,8 vs 0,7), +2,1 % en corto
    # equivale en engorde a -2,0 % en largo (mismo monto exacto).
    extremo_c = 100.0 * (1.0 + profundo_cero + 0.001)
    if not (extremo_c > act_c):
        _falla("el extremo short no paso la Red")
    corto.ver(act_c, extremo_c, extremo_c)
    hechos_c = corto.ver(corto.oz * 0.999, extremo_c, corto.oz)
    if not any(h["tipo"] == "red" for h in hechos_c):
        _falla(f"short no compro la roja {hechos_c}")
    monto_c = float(corto.ultima)

    if abs(monto_l - monto_c) > 1e-9:
        _falla(f"montos distintos long={monto_l} short={monto_c}")
    print(f"OK  colchon 0,1 en short: -2,0 % long = +2,1 % short → mismo monto {monto_l}")


def el_wake_del_dia_es_el_de_toda_la_cinta() -> None:
    """(e) Pedir solo un día da el mismo wake que la cinta completa."""
    import json
    from datetime import datetime, timedelta, timezone

    from casa.racha import ruta_minutos
    from casa.vista import tramo

    mx = timezone(timedelta(hours=-6))
    base = datetime(2025, 11, 27, 22, 0, tzinfo=mx)
    velas = []
    for i in range(180):
        t = int((base + timedelta(minutes=i)).timestamp() * 1000)
        px = 80 + (i % 40) * 0.05
        velas.append({"t": t, "o": px, "h": px + 0.2, "l": px - 0.3, "c": px + 0.05})
    wake_cinta = float(velas[0]["o"])
    path = ruta_minutos("ZZWAKE")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fuente": "prueba", "velas": velas}), encoding="utf-8")
    try:
        salida = medir({
            "casa": "bybit",
            "camino": "racha",
            "cinta": "1m",
            "santo": "ZZWAKE",
            "aire": 10,
            "beru": "apagado",
            "caza": True,
            "iron": False,
            "igris": False,
            "caida": 0.3,
            "paso": 0.01,
        })
        if "wake es eterno" not in salida["texto"].lower() and "wake es la apertura" not in salida["texto"]:
            _falla(salida["texto"][-300:])
        anio = salida["dibujo"]
        wake_anio = None
        for dia in anio.get("dias") or []:
            caza = ((dia.get("foto") or {}).get("caza")) or {}
            if caza.get("wake"):
                wake_anio = float(caza["wake"])
                break
        if wake_anio is None:
            _falla("el año no trajo wake en la foto")
        _cerca(wake_anio, wake_cinta, "wake del año")
        dia = tramo({"modo": "dia", "ancla": "2025-11-28"})
        wake_dia = None
        for barra in dia.get("dias") or []:
            caza = ((barra.get("foto") or {}).get("caza")) or {}
            if caza.get("wake"):
                wake_dia = float(caza["wake"])
                break
        if wake_dia is None:
            _falla("el día no trajo wake en la foto")
        _cerca(wake_dia, wake_cinta, "wake del día filtrado")
        print("OK  filtrar un día conserva el wake del periodo medido")
    finally:
        path.unlink(missing_ok=True)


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
    if foto["caza"].get("cero_abs") in (None, 0):
        _falla("falta el Cero absoluto en la foto")
    if foto["caza"].get("campana_arriba") in (None, 0):
        _falla("falta la campana de arriba en la foto")
    if foto["margen"]["borde"] != round(41.17, 4):
        _falla(f"borde {foto['margen']}")
    print("OK  la foto guarda compra, sangre y dos campanas; el fantasma avisa")
    print("    ", nota)


def la_red_mental_avanza_desde_el_cero() -> None:
    """Precio a favor → peldaños 0,1 % desde Cero (no desde la última Red)."""
    c = Cazador(100)
    _comprar_long(c)
    if c.red_mental_n < 1:
        _falla(f"tras Oz no anclo Red mental: n={c.red_mental_n}")
    if abs(c.cero_abs - 100) > 1e-12:
        _falla("Cero no es el wake")
    n0 = int(c.red_mental_n)
    px0 = float(c.red_mental_px)
    _cerca(px0, 100.0 * (1.0 - n0 * 0.001), "Red mental = Cero − N×0,1 %")
    # Más a favor: baja otro 0,2 % desde Cero → debe subir el peldaño y avisar.
    objetivo = 100.0 * (1.0 - (n0 + 2) * 0.001)
    if not (objetivo < c.red):
        # Si aún no alcanza la Red de activación, forzar bajo la Red.
        objetivo = min(objetivo, c.red * 0.999)
    hechos = c.ver(objetivo, c.fill_px, c.fill_px * 0.999)
    mentales = [h for h in hechos if h.get("tipo") == "red_mental"]
    if c.red_mental_n <= n0 and not mentales:
        # Puede haber tocado Red y llenado; el mental igual debe haber avanzado.
        if c.red_mental_n <= n0:
            _falla(f"Red mental no avanzo: {n0} → {c.red_mental_n} hechos={hechos}")
    if c.red_mental_n > n0:
        _cerca(
            c.red_mental_px,
            100.0 * (1.0 - c.red_mental_n * 0.001),
            "nuevo peldaño mental desde Cero",
        )
    if c.red_mental_sig <= 0:
        _falla("falta el siguiente peldaño mental")
    # Tras la campana (1,2 %), un toque mínimo (1,23 %) NO debe disparar un 0,1 repetido del peldaño 12.
    cs = Cazador(100, sala="rojo")
    cs.ver(100.5, 101.21, 101.15)
    falso = cs.ver(101.18, 101.24, 101.22)
    if any(h.get("tipo") == "red_mental" for h in falso):
        _falla(f"disparo red_mental fantasma tras campana: {falso}")
    real = cs.ver(101.20, 101.32, 101.30)
    if not any(h.get("tipo") == "red_mental" and h.get("peldaño") == 13 for h in real):
        _falla(f"no disparo peldaño 13 real: {real}")
    print(f"OK  Red mental desde Cero: peldaño {c.red_mental_n} px={c.red_mental_px}")


def primera_oz_suma_peldanos_y_se_apaga_al_llenar() -> None:
    """±1 % → 10 peldaños (2,45 $); ±2 % → 20 (5,90 $); tras llenar la Oz se limpia."""
    for signo, nombre in ((-1.0, "long"), (1.0, "short")):
        # 1) Campana ±1,2 % → Oz ±1,0 % = 10 peldaños (2,45 $).
        c = Cazador(100, sala="rojo")
        camp = 100.0 * (1.0 + signo * VACIO)
        if signo < 0:
            c.ver(camp, camp, camp)
            hechos = c.ver(camp, c.oz * 1.001, c.oz)
        else:
            c.ver(camp, camp, camp)
            hechos = c.ver(c.oz * 0.999, camp, c.oz)
        toma = next(h for h in hechos if h["tipo"] == "toma")
        _cerca(toma["dolares"], 2.135, f"{nombre} Oz ±1 % = 2,135")
        if toma["peldaño_desde"] != 1 or toma["peldaño_hasta"] != 10 or c.siguiente_peldaño != 11:
            _falla(f"{nombre} peldaños mal: {toma} sig={c.siguiente_peldaño}")
        if c.armado or c.oz != 0.0 or c.extremo != 0.0:
            _falla(f"{nombre} dejo Oz fantasma tras llenar: armado={c.armado} oz={c.oz}")

        # 2) Extremo a ±2,2 % (Oz a ±2,0 % doctrinal) = 20 peldaños (4,57 $).
        c2 = Cazador(100, sala="rojo")
        ext2 = 100.0 * (1.0 + signo * 0.022)
        c2.ver(ext2, ext2, ext2)
        if signo < 0:
            h2 = c2.ver(ext2, c2.oz * 1.001, c2.oz)
        else:
            h2 = c2.ver(c2.oz * 0.999, ext2, c2.oz)
        toma2 = next(h for h in h2 if h["tipo"] == "toma")
        _cerca(toma2["dolares"], 4.57, f"{nombre} Oz ±2 % = 4,57")
        if toma2["peldaño_desde"] != 1 or toma2["peldaño_hasta"] != 20 or c2.siguiente_peldaño != 21:
            _falla(f"{nombre} 2 % peldaños mal: {toma2} sig={c2.siguiente_peldaño}")
        if c2.armado or c2.oz != 0.0:
            _falla(f"{nombre} 2 % dejo Oz fantasma: oz={c2.oz}")
    # 3) El engorde no se adelanta antes de cruzar Red 0,1 ni salta en silencio.
    c3 = Cazador(100, sala="rojo")
    c3.ver(101.68, 101.68, 101.68)  # peldaño 16 → 14 de engorde (3,073)
    _cerca(c3.masa, 3.073, "1,68 % = 14 peldaños (no adelanta a 15)")
    h_cross = c3.ver(101.68, 101.71, 101.71)  # cruza peldaño 17 → 15 (3,315)
    if not any(h["tipo"] == "red_mental" and h.get("peldaño") == 17 for h in h_cross):
        _falla(f"1,71 % debia avisar peldaño 17: {h_cross}")
    _cerca(c3.masa, 3.315, "1,71 % = 15 peldaños junto con Red 0,1 #17")
    c3.ver(101.71, 101.79, 101.79)  # aún no cruza 1,80 % → sigue 3,315
    _cerca(c3.masa, 3.315, "1,79 % no adelanta a 16 sin Red 0,1")
    h_doble = c3.ver(101.79, 101.92, 101.92)  # salta de peldaño 17 a 19 (2 pasos)
    rm_doble = next((h for h in h_doble if h["tipo"] == "red_mental"), None)
    if not rm_doble or rm_doble.get("pasos") != 2 or rm_doble.get("peldaño_desde") != 18 or rm_doble.get("peldaño") != 19:
        _falla(f"salto doble mal reportado: {rm_doble}")
    # 4) Modo neto: nunca dos patas a la vez (descuenta y voltea).
    from casa.puerta import _aplicar_orden_neta
    from casa.iron import cerrar_lotes_por_monedas
    from casa.viaje import Libro
    ll, ls, vj = [], [], Libro()
    _aplicar_orden_neta(ll, ls, vj, "SHORT", 4.0, 100.0, cerrar_lotes_por_monedas)
    pnl, cerr, resto, nl, nm, nu = _aplicar_orden_neta(ll, ls, vj, "LONG", 2.0, 90.0, cerrar_lotes_por_monedas)
    if nl != "SHORT" or ll or abs(cerr - 2.0 / 90.0) > 1e-9 or abs(pnl - (10.0 * 2.0 / 90.0)) > 1e-9:
        _falla(f"neto parcial mal: pnl={pnl} cerr={cerr} resto={resto} nl={nl} ll={ll}")
    pnl2, cerr2, resto2, nl2, nm2, nu2 = _aplicar_orden_neta(ll, ls, vj, "LONG", 10.0, 90.0, cerrar_lotes_por_monedas)
    if nl2 != "LONG" or sum(x[0] for x in ls) > 1e-9 or resto2 <= 0:
        _falla(f"neto volteo mal: nl2={nl2} ls={ls} resto2={resto2}")
    print("OK  primera Oz: ±1 % = 2,135 (10), ±2 % = 4,57 (20), sin Oz fantasma")


def main() -> None:
    un_cero_coma_nueve_no_arma()
    la_campana_de_abajo_arma_long()
    la_campana_de_arriba_arma_short()
    la_oz_queda_detras_y_la_roja_debajo()
    short_roja_arriba_sangre_abajo()
    short_primera_roja_0_8_segunda_0_7()
    short_tras_cobro_primera_roja_vuelve_a_0_8()
    long_roja_siempre_0_7()
    red_short_y_long_mismo_monto_con_misma_profundidad()
    el_wake_del_dia_es_el_de_toda_la_cinta()
    la_sangre_arriba_cierra_el_largo()
    tras_cobro_no_rearma_hasta_campana_y_primera_es_cero_veinte()
    primera_oz_suma_peldanos_y_se_apaga_al_llenar()
    la_roja_de_abajo_compra_mas()
    la_roja_expansiva_sigue_apagada_y_el_dial_aleja_abajo()
    la_red_mental_avanza_desde_el_cero()
    el_dial_largo_0_8_solo_achica_masa()
    la_misma_vela_la_sangre_va_primero()
    la_sala_roja_suma_dos_coma_cuarenta_y_cinco()
    el_engorde_sigue_tras_la_roja_y_la_sangre_resetea()
    el_tope_congela_el_peldaño()
    el_campo_multiplica_la_escalera()
    la_venta_cara_baja_el_quiebre_y_la_roja_compra()
    la_escalera_no_se_mueve_si_la_caza_esta_apagada()
    en_la_cinta()
    la_foto_separa_la_compra_de_la_oz()
    print("CAZA EN PIE")


if __name__ == "__main__":
    main()
