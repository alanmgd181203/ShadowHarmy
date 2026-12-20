"""El reloj, en seco. Si al llegar suelta el montón de un golpe, está mal.

Verde largo: el peldaño es 0,5 %.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.reloj import Reloj  # noqa: E402


def _cerca(a: float | None, b: float, nombre: str) -> None:
    if a is None or abs(float(a) - b) > 1e-6:
        raise SystemExit(f"FALLA {nombre}: salio {a}, debia {b}")
    print(f"OK  {nombre} = {a}")


def _no_es(a: float | None, mentira: float, nombre: str) -> None:
    if a is not None and abs(float(a) - mentira) < 1e-6:
        raise SystemExit(f"FALLA {nombre}: cayo en {mentira}")
    print(f"OK  {nombre} no es {mentira}")


def _calla(a: float | None, nombre: str) -> None:
    if a is not None:
        raise SystemExit(f"FALLA {nombre}: hablo {a}")
    print(f"OK  {nombre} no habla")


def la_recta_no_suelta_al_llegar() -> None:
    r = Reloj("verde", "LONG", 100, 104)
    _calla(r.ver(104, 400), "recta de un salto")
    if r.clase_sellada() != "limpia":
        raise SystemExit(f"FALLA la recta sello {r.clase_sellada()}")
    _calla(r.ver(90, 400), "despues de sellar la limpia")
    print("OK  la limpia quedo sellada y Beru no cambio")


def la_normal_suelta_en_el_camino() -> None:
    r = Reloj("verde", "LONG", 100, 104)
    _calla(r.ver(103.1, 400), "antes del retroceso")
    if r.clase_sellada() is not None:
        raise SystemExit("FALLA sello la normal antes del suelo")
    suelo = r.ver(102, 400)
    _cerca(suelo, 0.0, "el retroceso no suelta")
    if r.subida.ahora() != "normal":
        raise SystemExit(f"FALLA en el suelo salio {r.subida.ahora()}")
    masa = 400.0
    total = 0.0
    ultimo = None
    for i in range(1, 21):
        sol = r.ver(102 + i * 0.1, masa)
        if sol is None:
            raise SystemExit(f"FALLA la normal callo en el paso {i}")
        _no_es(sol, 400.0, f"paso {i}")
        _cerca(sol, 20.0, f"normal paso {i}")
        masa -= sol
        total += sol
        ultimo = sol
    _cerca(total, 400.0, "la normal del camino suma 400")
    _cerca(masa, 0.0, "al tocar ya no queda")
    _cerca(ultimo or 0.0, 20.0, "el toque paga una decima")
    if r.clase_sellada() != "normal":
        raise SystemExit(f"FALLA sello {r.clase_sellada()}")
    print("OK  la normal se sello al toque")


def el_salto_no_es_una_sola_decima() -> None:
    r = Reloj("verde", "LONG", 100, 104)
    r.ver(103.1, 400)
    r.ver(102, 400)
    salto = r.ver(103, 400)
    _cerca(salto, 200.0, "salto de diez decimas")
    _no_es(salto, 20.0, "salto")
    _no_es(salto, 400.0, "salto")


def la_dificil_no_espera_al_final() -> None:
    r = Reloj("verde", "LONG", 100, 110)
    _calla(r.ver(109, 400), "la subida todavia limpia")
    retro = r.ver(108, 400)
    _cerca(retro, 0.0, "el retroceso tardio no suelta")
    if r.subida.ahora() != "dificil":
        raise SystemExit(f"FALLA el suelo tardio salio {r.subida.ahora()}")
    if r.clase_sellada() is not None:
        raise SystemExit("FALLA la dificil se sello en el suelo")
    masa = 400.0
    total = 0.0
    for i in range(1, 11):
        sol = r.ver(108 + i * 0.1, masa)
        if sol is None:
            raise SystemExit(f"FALLA la dificil callo en el paso {i}")
        _cerca(sol, 40.0, f"dificil paso {i}")
        _no_es(sol, 400.0, f"dificil paso {i}")
        masa -= sol
        total += sol
    _cerca(total, 400.0, "la dificil suma 400 antes de la marca")
    _cerca(masa, 0.0, "en 109 ya no queda")
    llegada = r.ver(110, masa)
    _cerca(llegada, 0.0, "llegar no paga otro monton")
    if r.clase_sellada() != "dificil":
        raise SystemExit(f"FALLA sello {r.clase_sellada()}")
    cola = r.ver(111, 25)
    _cerca(cola, 25.0, "lo que nace pasada la ventana sale de una vez")


def el_corto_dificil_igual() -> None:
    r = Reloj("verde", "SHORT", 100, 90)
    _calla(r.ver(91.4, 400), "el corto todavia limpio")
    rebote = r.ver(92, 400)
    _cerca(rebote, 0.0, "el rebote no suelta")
    if r.subida.ahora() != "dificil":
        raise SystemExit(f"FALLA el corto salio {r.subida.ahora()}")
    masa = 400.0
    total = 0.0
    for i in range(1, 11):
        sol = r.ver(92 - i * 0.1, masa)
        if sol is None:
            raise SystemExit(f"FALLA el corto callo en el paso {i}")
        _cerca(sol, 40.0, f"corto paso {i}")
        masa -= sol
        total += sol
    _cerca(total, 400.0, "el corto dificil suma 400")
    llegada = r.ver(90, 0)
    _cerca(llegada, 0.0, "el corto al llegar no paga otro monton")
    if r.clase_sellada() != "dificil":
        raise SystemExit(f"FALLA el corto sello {r.clase_sellada()}")


def el_camino_no_cobra_el_monton_al_final() -> None:
    from casa.reloj import caminar

    lotes = [[400.0, 100.0]]
    r = Reloj("verde", "LONG", 100, 104)
    r.ver(103.1, 400)
    r.ver(102, 400)
    hecho = caminar(r, lotes, [103])
    _cerca(hecho["monedas"], 200.0, "el salto de la cinta suelta doscientas")
    if hecho["pnl"] >= 200.0 * (103.0 - 100.0) - 1.0:
        raise SystemExit(f"FALLA cobro el monton al final: {hecho['pnl']}")
    if hecho["pnl"] <= 200.0 * (102.0 - 100.0):
        raise SystemExit(f"FALLA cobro todo al principio: {hecho['pnl']}")
    print(f"OK  el camino cobra en el tramo, pnl {hecho['pnl']:.4f}")


def el_camino_corto_cobra_y_paso_es_simetrico() -> None:
    from casa.beru import paso_del_tonto, suelo_de_lo_abierto
    from casa.reloj import Reloj, caminar

    for sala in ("verde", "amarillo", "rojo"):
        _cerca(
            paso_del_tonto(sala, "SHORT"),
            paso_del_tonto(sala, "LONG"),
            f"paso_del_tonto simetrico {sala}",
        )
    _cerca(paso_del_tonto("verde", "SHORT"), 0.005, "paso_del_tonto verde short = 0,5 %")
    suelo_s = suelo_de_lo_abierto(100.0, 10.0, lado="SHORT")
    if suelo_s is None or suelo_s >= 100.0:
        raise SystemExit(f"FALLA suelo_de_lo_abierto corto: {suelo_s}")

    r = Reloj("verde", "SHORT", 100.0, 90.0)
    lotes = [[1000.0, 100.0, 400.0]]
    res = caminar(r, lotes, [92.0, 93.0, 92.0, 91.5])
    if res["monedas"] <= 100.0 or res["pnl"] <= 0.0:
        raise SystemExit(f"FALLA corto no cobro con ganancia: {res}")
    print(f"OK  el corto cobra en el tramo, monedas {res['monedas']:.1f} pnl {res['pnl']:.2f}")


def en_la_cinta_el_cierre_sella_limpia() -> None:
    from casa.puerta import medir

    def cifra(salida: dict, nombre: str) -> str:
        for linea in salida["lineas"]:
            if linea["nombre"] == nombre:
                return str(linea["valor"])
        raise SystemExit(f"FALLA no esta {nombre}")

    pleno = medir({
        "casa": "bybit", "camino": "racha", "aire": 80,
        "caza": True, "beru": "normal", "iron": True, "igris": True, "reloj": True,
    })
    if pleno["vacia"]:
        raise SystemExit(pleno["texto"])
    if cifra(pleno, "Reloj") not in ("limpia", "normal", "difícil", "espera"):
        raise SystemExit(pleno["texto"])
    if "manda el camino" not in pleno["texto"]:
        raise SystemExit(pleno["texto"])
    diez = medir({
        "casa": "bybit", "camino": "racha", "aire": 10,
        "caza": True, "beru": "normal", "iron": True, "igris": True, "reloj": True,
    })
    if diez["vacia"]:
        raise SystemExit(diez["texto"])
    apagado = medir({
        "casa": "bybit", "camino": "racha", "aire": 80,
        "caza": True, "beru": "normal", "iron": True, "igris": True,
    })
    if "Reloj" in {linea["nombre"] for linea in apagado["lineas"]}:
        raise SystemExit("el reloj hablo estando apagado")
    print(
        f"OK  cinta con reloj cierre={cifra(pleno, 'Al cierre')} ({cifra(pleno, 'Reloj')})  "
        f"sin reloj={cifra(apagado, 'Al cierre')}  diez={cifra(diez, 'Al cierre')}"
    )


def main() -> None:
    la_recta_no_suelta_al_llegar()
    la_normal_suelta_en_el_camino()
    el_salto_no_es_una_sola_decima()
    la_dificil_no_espera_al_final()
    el_corto_dificil_igual()
    el_camino_no_cobra_el_monton_al_final()
    el_camino_corto_cobra_y_paso_es_simetrico()
    en_la_cinta_el_cierre_sella_limpia()
    print("RELOJ EN PIE")


if __name__ == "__main__":
    main()
