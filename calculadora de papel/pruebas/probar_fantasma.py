"""El fantasma, en seco. Si el estornudo lo despierta, o el cero no es el respiro, está mal.

La puerta de esta casa es 1,2 %, la misma del vacío.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.fantasma import PUERTA, Fantasma  # noqa: E402


def _ok(cond: bool, nombre: str) -> None:
    if not cond:
        raise SystemExit("FALLA " + nombre)
    print("OK  " + nombre)


def estornudo_no_despierta() -> None:
    f = Fantasma(100, PUERTA)
    for px in (100.4, 99.7, 100.2, 100.5, 99.6):
        f.ver(px)
    _ok(not f.despierto(), "estornudo sigue fantasma")
    _ok(f.cero == 0.0, "estornudo sin cero")


def explosion_arriba_espera_el_respiro() -> None:
    f = Fantasma(100, PUERTA)
    f.ver(105)
    f.ver(110)
    _ok(not f.despierto(), "cohete sin respiro")
    nacio = f.ver(110 * (1.0 - PUERTA))
    _ok(nacio and f.lado == "LONG", "respiro compra largo")
    _ok(abs(f.cero - 110 * (1.0 - PUERTA)) < 1e-9, "el cero es el respiro")
    _ok(f.ver(100) is False and abs(f.cero - 110 * (1.0 - PUERTA)) < 1e-9, "el cero no se mueve")


def colapso_espera_el_rebote() -> None:
    f = Fantasma(100, PUERTA)
    f.ver(95)
    f.ver(90)
    _ok(not f.despierto(), "caida sin rebote")
    cero = 90 * (1.0 + PUERTA)
    _ok(f.ver(cero) and f.lado == "SHORT", "rebote pediria corto")
    _ok(abs(f.cero - cero) < 1e-9, "el cero es el rebote")


def un_salto_no_lleva_el_cero_al_fondo() -> None:
    f = Fantasma(100, PUERTA)
    f.ver(110)
    f.ver(100)
    puerta = 110 * (1.0 - PUERTA)
    _ok(f.lado == "LONG" and abs(f.cero - puerta) < 1e-9, "el salto deja el cero en la puerta")


def desplome_de_un_golpe_no_compra() -> None:
    f = Fantasma(100, PUERTA)
    f.ver(110)
    _ok(f.ver(90) is False and not f.despierto(), "el desplome no compra largo")
    cero = 90 * (1.0 + PUERTA)
    _ok(f.ver(cero) and f.lado == "SHORT" and abs(f.cero - cero) < 1e-9, "el rebote del desplome pide corto")


def puerta_mas_lejos_pide_mas() -> None:
    f = Fantasma(100, 0.017)
    f.ver(101.5)
    f.ver(101.5 * (1.0 - 0.012))
    _ok(not f.despierto(), "1,5 no despierta la puerta del medio")
    f.ver(101.7)
    _ok(f.ver(101.7 * (1.0 - 0.017)) and f.lado == "LONG", "1,7 si despierta largo")


def una_sola_punta_no_basta() -> None:
    f = Fantasma(100, PUERTA)
    _ok(f.ver(100 * (1.0 + PUERTA)) is False, "la punta no es el cero")
    _ok(not f.despierto(), "en la punta sigue fantasma")
    _ok(f.ver(100) is False, "el mismo golpe del corte no abre")


def el_santo_no_abre_el_corto() -> None:
    """El respiro corto queda anotado. Esta casa no abre esa bolsa."""
    f = Fantasma(100, PUERTA)
    f.ver(90)
    _ok(f.ver(90 * (1.0 + PUERTA)) and f.lado == "SHORT", "el corto se anota")
    _ok(f.lado != "LONG", "el corto no se disfraza de largo")


def en_la_cinta() -> None:
    from casa.puerta import medir

    def cifra(salida: dict, nombre: str) -> str:
        for linea in salida["lineas"]:
            if linea["nombre"] == nombre:
                return str(linea["valor"])
        raise SystemExit(f"FALLA no esta {nombre}")

    pleno = medir({
        "casa": "bybit", "camino": "racha", "aire": 80,
        "caza": True, "beru": "normal", "iron": True, "igris": True,
        "reloj": True, "fantasma": True,
    })
    if pleno["vacia"] or cifra(pleno, "Al cierre") != "81,90" or cifra(pleno, "Peor aire") != "80,10":
        raise SystemExit(pleno["texto"])
    if cifra(pleno, "Fantasma") != "corto" or cifra(pleno, "Compras") != "10":
        raise SystemExit(pleno["texto"])
    if "118,13" not in pleno["texto"] or "no abre el otro lado" not in pleno["texto"]:
        raise SystemExit(pleno["texto"])
    diez = medir({
        "casa": "bybit", "camino": "racha", "aire": 10,
        "caza": True, "beru": "normal", "iron": True, "igris": True,
        "reloj": True, "fantasma": True,
    })
    if diez["vacia"] or cifra(diez, "Al cierre") != "11,90" or cifra(diez, "Peor aire") != "10,10":
        raise SystemExit(diez["texto"])
    apagado = medir({
        "casa": "bybit", "camino": "racha", "aire": 80,
        "caza": True, "beru": "normal", "iron": True, "igris": True, "reloj": True,
    })
    if cifra(apagado, "Al cierre") != "97,24" or cifra(apagado, "Peor aire") != "80,10":
        raise SystemExit(apagado["texto"])
    if "Fantasma" in {linea["nombre"] for linea in apagado["lineas"]}:
        raise SystemExit("el fantasma hablo estando apagado")
    escalera = medir({
        "casa": "bybit", "camino": "racha", "aire": 10, "fantasma": True,
    })
    if not escalera["vacia"] or cifra(escalera, "Al cierre") != "19,27":
        raise SystemExit(escalera["texto"])
    if "51,35" not in escalera["texto"] or "no respiró una puerta" not in escalera["texto"]:
        raise SystemExit(escalera["texto"])
    print("OK  con fantasma cierra en 81,90  sin fantasma sigue en 97,24  la escalera vaciada sigue en 19,27")


def main() -> None:
    estornudo_no_despierta()
    explosion_arriba_espera_el_respiro()
    colapso_espera_el_rebote()
    un_salto_no_lleva_el_cero_al_fondo()
    desplome_de_un_golpe_no_compra()
    puerta_mas_lejos_pide_mas()
    una_sola_punta_no_basta()
    el_santo_no_abre_el_corto()
    en_la_cinta()
    print("FANTASMA EN PIE")


if __name__ == "__main__":
    main()
