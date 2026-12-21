"""Iron de papel: armado en activador, disparo en 1 %, espejo corto, fusión, modo único y renacer."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa import vista  # noqa: E402
from casa.iron import (  # noqa: E402
    LegionIron,
    campo_de_ganancia,
    factor_de_ganancia,
    ganancia_fraccion,
)
from casa.puerta import medir  # noqa: E402


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def _cerca(a: float | None, b: float, nombre: str, tol: float = 1e-6) -> None:
    if a is None or abs(float(a) - b) > tol:
        _falla(f"{nombre}: salio {a}, debia {b}")


def no_dispara_sin_armarse() -> None:
    # Clase normal: gap 0,7 %. Promedio 100 → masacre 101 → activador 101*1,007 = 101,707
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(1, 100)
    # Vela cae a 95 sin haber tocado jamás el activador -> NO debe disparar (cero cierre fantasma)
    h1 = leg.ver_vela(95, 100.5, 1)
    if h1 or leg.tramos[0].armado:
        _falla(f"disparo o armo antes de tiempo: {h1}")
    # Vela sube a 101.707 (toca activador) -> se arma, pero no dispara en la misma vela
    act = 100.0 * 1.01 * 1.007
    h2 = leg.ver_vela(100.5, act, 2)
    if h2 or not leg.tramos[0].armado:
        _falla(f"debia armarse sin disparar en la misma vela: h2={h2} armado={leg.tramos[0].armado}")
    # Siguiente vela baja a 101.0 (masacre_base) -> dispara exactamente en 101.0
    h3 = leg.ver_vela(100.8, 101.9, 3)
    if not h3 or h3[0]["tipo"] != "tramo":
        _falla(f"no disparo al volver a 1%: {h3}")
    _cerca(h3[0]["precio"], 101.0, "precio de disparo = 1% exacto")
    _cerca(h3[0]["monedas"], 1.0, "libero 1 moneda")
    _cerca(h3[0]["pnl"], 1.0, "pnl exacto +1")
    print("OK  no dispara sin armarse; arma en activador y libera al volver al 1%")


def espejo_corto_completo() -> None:
    leg = LegionIron(0.10, clase="normal", lado="SHORT")
    leg.fijar_cero(100)
    leg.registrar_compra(2, 100)
    base = 100.0 * 0.99  # 99.0
    act = base * (1.0 - 0.007)  # 98.307
    _cerca(leg.tramos[0].masacre_base, base, "short masacre 99")
    _cerca(leg.tramos[0].oz, act, "short activador 98.307")
    # Sube a 105 sin haber tocado act -> NO dispara
    if leg.ver_vela(99.5, 105, 1):
        _falla("short disparo sin armarse")
    # Baja a act -> se arma
    if leg.ver_vela(act, 99.5, 2) or not leg.tramos[0].armado:
        _falla("short no se armo")
    # Rebota a 99.0 -> dispara en 99.0 con ganancia +2
    h = leg.ver_vela(98.5, 99.2, 3)
    if not h or h[0]["lado"] != "SHORT":
        _falla(f"short no disparo: {h}")
    _cerca(h[0]["precio"], 99.0, "short disparo en 99")
    _cerca(h[0]["pnl"], 2.0, "short pnl +2")
    print("OK  espejo corto exacto (arma abajo, dispara al volver al -1%)")


def gap_siempre_dentro_de_la_vela() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.registrar_compra(1, 100)
    leg.ver_vela(101, 102, 1)  # arma
    # Gap down: vela abre en 98, rango [97, 99], muy debajo de masacre 101 -> llena en open=98 (NO 101)
    h = leg.ver_vela(97, 99, 2, open_px=98)
    if not h:
        _falla("no disparo en gap down")
    _cerca(h[0]["precio"], 98.0, "en gap down llena dentro de la vela (open=98)")
    print("OK  en gap down llena en apertura (nunca fuera de [low, high])")


def dos_tramos_fusion_y_nuevo_cero() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.fijar_cero(100)
    leg.registrar_compra(2, 105)   # tramo 0: base 106.05, act 106.79235
    leg.registrar_compra(2, 115)   # tramo 1: base 116.15, act 116.96305
    if len(leg.vivos()) != 2:
        _falla("debia haber dos tramos")
    # Sube a 120 -> arma ambos tramos y el Mega
    leg.ver_vela(115, 120, 1)
    if not all(t.armado for t in leg.vivos()) or not leg.mega_armado:
        _falla("no armo ambos tramos y mega")
    # Baja a 116 -> toca solo tramo 1 (base 116.15); Mega sigue vivo (~111.10)
    h = leg.ver_vela(116.0, 118.0, 2)
    if not h or len(h) != 1 or h[0]["tipo"] != "tramo":
        _falla(f"debia liberar solo tramo 1: {h}")
    _cerca(h[0]["monedas"], 2.0, "solo tramo 1")
    _cerca(h[0]["precio"], 116.15, "tramo 1 en su masacre 1%")
    if not leg.hubo_toque_sin_mega:
        _falla("no marco toque sin mega")
    # Vuelve a comprar -> nuevo cero es la Oz caída (116.15)
    leg.registrar_compra(1, 118.0, 3)
    _cerca(leg.cero, 116.15, "nuevo cero = oz caida", tol=1e-4)
    print("OK  dos tramos, toque parcial y nuevo cero al volver a cazar")


def modo_unico_y_renacer_tras_mega() -> None:
    leg = LegionIron(0.10, clase="normal", solo_mega=True)
    leg.fijar_cero(100)
    leg.registrar_compra(1, 100)
    leg.registrar_compra(1, 140)  # aunque suba 40%, en modo único va al mismo saco (prom 120)
    if len(leg.vivos()) != 1:
        _falla(f"en modo unico debia haber 1 tramo, hay {len(leg.vivos())}")
    _cerca(leg.tramos[0].promedio, 120.0, "promedio combinado 120")
    leg.ver_vela(120, 125, 1)  # arma
    h = leg.ver_vela(120, 124, 2)  # dispara en 121.2
    if not h or h[0]["tipo"] != "mega" or not leg.toco_mega:
        _falla(f"modo unico no disparo mega: {h}")
    _cerca(h[0]["monedas"], 2.0, "descargo las 2 monedas")
    # Renace limpio en la siguiente compra (conserva contadores)
    leg.registrar_compra(1, 200, 3)
    if leg.toco_mega or not leg.nacio or len(leg.vivos()) != 1:
        _falla("no renacio limpio tras mega")
    if leg.megas_tocados != 1 or leg.toques != 1:
        _falla("perdio contadores acumulados")
    print("OK  modo unico agrupa todo y renace limpio tras Mega")


def descontar_proporcional_y_vacio() -> None:
    leg = LegionIron(0.10, clase="normal")
    leg.registrar_compra(2, 100)
    leg.registrar_compra(2, 120)
    leg.descontar(2)  # queda la mitad exacta (1@100 + 1@120, mismo promedio 110)
    _cerca(leg.monedas_vivas(), 2.0, "quedan 2 monedas")
    _cerca(leg.mega_base, 110.0 * 1.01, "mantiene promedio 110")
    leg.descontar(2)  # queda vacio -> limpia ola
    if leg.nacio or leg.vivos():
        _falla("no limpio ola al descontar todo")
    print("OK  descontar conserva promedio y limpia al vaciarse")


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


def en_la_cinta_diaria_y_1m() -> None:
    normal = medir({"casa": "bybit", "camino": "racha", "aire": 80, "beru": "normal", "iron": True})
    if normal["vacia"] or "Beru no se apaga" not in normal["texto"]:
        _falla(normal["texto"])
    btc_path = Path(__file__).resolve().parents[1] / "velas_1m" / "datos" / "LTC.json"
    if not btc_path.is_file():
        print("SKIP 1m (no esta LTC.json)")
        return
    for modo in ("legion", "unico"):
        res = medir({
            "casa": "bybit",
            "camino": "racha",
            "cinta": "1m",
            "periodo": "semana",
            "santo": "LTC",
            "aire": 10,
            "beru": "puesto",
            "caza": True,
            "iron": True,
            "igris": False,
            "fantasma": False,
            "beru_vars": {"iron_modo": modo},
        })
        json.dumps(res, allow_nan=False)
        c = vista._CORRIDA
        assert c is not None
        fuera = 0
        total_iron = 0
        for i, hs in c.hechos.items():
            for h in hs:
                if h.get("quien") == "iron":
                    total_iron += 1
                    px = float(h["precio"])
                    if px < float(c.l[i]) - 1e-6 or px > float(c.h[i]) + 1e-6:
                        fuera += 1
        if fuera > 0:
            _falla(f"modo={modo}: {fuera}/{total_iron} fills de Iron fuera de [low, high]")
        # Verificar que la tarjeta 1m en vista.py ya reporta Iron vivo en al menos alguna vela
        vivos_card = sum(1 for i in range(len(c)) if c._iron and c._iron[i] is not None)
        if vivos_card == 0:
            _falla(f"modo={modo}: tarjeta 1m nunca reporto Iron vivo")
        print(f"OK  1m LTC semana modo={modo}: {total_iron} toques (0 fuera de vela), {vivos_card} velas con tarjeta viva")


def main() -> None:
    no_dispara_sin_armarse()
    espejo_corto_completo()
    gap_siempre_dentro_de_la_vela()
    dos_tramos_fusion_y_nuevo_cero()
    modo_unico_y_renacer_tras_mega()
    descontar_proporcional_y_vacio()
    el_campo_mira_lo_que_queda()
    en_la_cinta_diaria_y_1m()
    print("IRON EN PIE")


if __name__ == "__main__":
    main()
