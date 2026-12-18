"""Pruebas de Igris en modo meta: escalones con histéresis, ola -10 %, masa mental y comisiones."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.caza import Cazador  # noqa: E402
from casa.igris import Igris  # noqa: E402
from casa.marea import ajustar_fr, fr_para_ts, serie_fr_diaria  # noqa: E402
from casa.puerta import _masa_mental_caza, _vars_igris, medir  # noqa: E402


def _ok(nombre: str, cond: bool, detalle: str = "") -> None:
    if not cond:
        raise SystemExit(f"FALLA {nombre}" + (f": {detalle}" if detalle else ""))
    print(f"OK  {nombre}")


def _cerca(a: float, b: float, tol: float = 1e-6) -> bool:
    return abs(float(a) - float(b)) <= tol


def probar_escalones_histeresis() -> None:
    ig = Igris(100.0, paso=0.01, fr=1.0, usar_ola=False, peaje=0.00055)
    # 99 % -> escalon 0
    ig.ver_meta(99.0, real_neto_usd=9.9, margen_base_usd=10.0)
    _ok("debajo de 100% queda en esc 0", ig.escalon == 0 and ig.cara == 0.0, f"esc={ig.escalon} cara={ig.cara}")

    # 100 % -> esc 1 (50 % de 10 = 5 short)
    pnl, fee, vol, info = ig.ver_meta(98.0, real_neto_usd=10.0, margen_base_usd=10.0)
    _ok("100% activa esc 1 (50% FR)", ig.escalon == 1 and ig.lado == "short" and _cerca(ig.cara, 5.0), f"{ig.escalon} {ig.lado} {ig.cara}")
    _ok("cobra fee 0.055% al abrir", _cerca(fee, 5.0 * 0.00055), f"fee={fee}")

    # 85 % -> sigue en esc 1 (no baja hasta < 80 %)
    ig.ver_meta(97.0, real_neto_usd=8.5, margen_base_usd=10.0)
    _ok("85% mantiene esc 1", ig.escalon == 1 and _cerca(ig.cara, 4.25), f"esc={ig.escalon} cara={ig.cara}")

    # 79 % -> baja a esc 0 y cierra de inmediato (sin esperar paso de BTC)
    pnl2, fee2, vol2, info2 = ig.ver_meta(97.05, real_neto_usd=7.9, margen_base_usd=10.0)
    _ok("79% baja a esc 0 y cierra", ig.escalon == 0 and ig.cara == 0.0 and ig.lado is None, f"esc={ig.escalon} cara={ig.cara}")
    _ok("motivo cierre es baja_cero", info2 is not None and info2["motivo"] == "baja_cero", str(info2))

    # 200 % -> esc 2 (80 % de 20 = 16)
    ig.ver_meta(95.0, real_neto_usd=20.0, margen_base_usd=10.0)
    _ok("200% sube a esc 2 (80% FR)", ig.escalon == 2 and _cerca(ig.cara, 16.0), f"esc={ig.escalon} cara={ig.cara}")

    # 160 % -> mantiene esc 2
    ig.ver_meta(94.0, real_neto_usd=16.0, margen_base_usd=10.0)
    _ok("160% mantiene esc 2", ig.escalon == 2 and _cerca(ig.cara, 12.8), f"esc={ig.escalon} cara={ig.cara}")

    # 149 % -> baja a esc 1 (50 %)
    ig.ver_meta(93.0, real_neto_usd=14.9, margen_base_usd=10.0)
    _ok("149% baja a esc 1", ig.escalon == 1 and _cerca(ig.cara, 7.45), f"esc={ig.escalon} cara={ig.cara}")

    # 400 % -> esc 3 (100 % de 40 = 40)
    ig.ver_meta(92.0, real_neto_usd=40.0, margen_base_usd=10.0)
    _ok("400% sube a esc 3 (100% FR)", ig.escalon == 3 and _cerca(ig.cara, 40.0), f"esc={ig.escalon} cara={ig.cara}")

    # 310 % -> mantiene esc 3
    ig.ver_meta(91.0, real_neto_usd=31.0, margen_base_usd=10.0)
    _ok("310% mantiene esc 3", ig.escalon == 3 and _cerca(ig.cara, 31.0), f"esc={ig.escalon} cara={ig.cara}")

    # 299 % -> baja a esc 2 (80 %)
    ig.ver_meta(90.0, real_neto_usd=29.9, margen_base_usd=10.0)
    _ok("299% baja a esc 2", ig.escalon == 2 and _cerca(ig.cara, 23.92), f"esc={ig.escalon} cara={ig.cara}")


def probar_ola_desengorde() -> None:
    ig = Igris(100.0, paso=0.01, fr=1.0, usar_ola=True, ola_caida=0.10, peaje=0.00055)
    ig.ver_meta(99.0, real_neto_usd=20.0, margen_base_usd=10.0)
    _ok("ola abierta en pico 20", not ig.ola_cortada and _cerca(ig.ola_pico, 20.0) and _cerca(ig.cara, 16.0))

    # Cae 10 % (a 18): cierra de inmediato aunque siga en esc 2 (180 %) y BTC no dé paso
    _, _, _, info = ig.ver_meta(99.1, real_neto_usd=18.0, margen_base_usd=10.0)
    _ok("ola -10% corta escudo a 0", ig.ola_cortada and ig.cara == 0.0 and ig.escalon == 2, f"cortada={ig.ola_cortada} cara={ig.cara}")
    _ok("motivo es ola_corte", info is not None and info["motivo"] == "ola_corte", str(info))
    _ok("cuenta 1 desengorde", ig.ola_desengordes == 1)

    # Rebota a 19.5 (no toca pico 20): sigue apagado aunque BTC dé paso
    ig.ver_meta(97.0, real_neto_usd=19.5, margen_base_usd=10.0)
    _ok("19.5 no reabre ola", ig.ola_cortada and ig.cara == 0.0, f"cortada={ig.ola_cortada} cara={ig.cara}")

    # Toca 20.0 (pico): reabre en paso de BTC
    ig.ver_meta(96.0, real_neto_usd=20.0, margen_base_usd=10.0)
    _ok("tocar pico 20 reabre ola", not ig.ola_cortada and _cerca(ig.cara, 16.0), f"cortada={ig.ola_cortada} cara={ig.cara}")

    # Corta de nuevo y luego voltea a corto (-15): reinicia ola y abre LONG BTC
    ig.ver_meta(96.0, real_neto_usd=18.0, margen_base_usd=10.0)
    _ok("corta de nuevo", ig.ola_cortada and ig.cara == 0.0)
    ig.ver_meta(98.0, real_neto_usd=-15.0, margen_base_usd=10.0)
    # 150 % mantiene esc 2 por histéresis (80 % de 15 = 12)
    _ok("volteo a corto reinicia ola y abre long BTC", (not ig.ola_cortada) and ig.lado == "long" and _cerca(ig.cara, 12.0), f"{ig.ola_cortada} {ig.lado} {ig.cara}")
    ig.ver_meta(99.5, real_neto_usd=-14.0, margen_base_usd=10.0)
    _ok("140% corto baja a esc 1 (50% de 14 = 7)", ig.escalon == 1 and _cerca(ig.cara, 7.0), f"{ig.escalon} {ig.cara}")


def probar_masa_mental_y_sin_doble_conteo() -> None:
    c = Cazador(100.0, vacio=0.012, oz_gap=0.002)
    _ok("antes de campana masa mental es 0", _masa_mental_caza(c) == 0.0)
    # Toca campana abajo (98.8), cierra en 98.8 (aun no toca Oz ~99.0)
    c.ver(98.5, 98.8, 98.5)
    mm = _masa_mental_caza(c)
    _ok("armado largo reporta masa mental > 0", c.armado and mm > 0.0, f"armado={c.armado} mm={mm}")
    esperado_en_caza = c.masa - c.masa_puesta
    _ok("masa mental coincide con masa - masa_puesta", _cerca(mm, esperado_en_caza))

    # Ahora cierra arriba de Oz: llena la orden -> masa mental vuelve a 0
    hechos = c.ver(98.5, 99.5, 99.5)
    tomas = [h for h in hechos if h["tipo"] == "toma"]
    _ok("toca Oz y llena", len(tomas) == 1 and not c.armado)
    _ok("tras llenar masa mental cae a 0 (sin doble conteo)", _masa_mental_caza(c) == 0.0, f"mm={_masa_mental_caza(c)}")
    _ok("dolares llenados igualan la masa mental previa", _cerca(tomas[0]["dolares"], mm), f"{tomas[0]['dolares']} vs {mm}")

    # Con usar_mental=True Igris se anticipa; con usar_mental=False la ignora
    ig_si = Igris(100.0, paso=0.01, usar_mental=True, usar_ola=False)
    ig_no = Igris(100.0, paso=0.01, usar_mental=False, usar_ola=False)
    ig_si.ver_meta(99.0, real_neto_usd=6.0, mental_neto_usd=5.0, margen_base_usd=10.0)
    ig_no.ver_meta(99.0, real_neto_usd=6.0, mental_neto_usd=5.0, margen_base_usd=10.0)
    _ok("usar_mental=True anticipa (6+5=11 >= 10)", ig_si.escalon == 1 and _cerca(ig_si.cara, 5.5))
    _ok("usar_mental=False ignora mental (6 < 10)", ig_no.escalon == 0 and ig_no.cara == 0.0)


def probar_billetera_vs_flotante() -> None:
    # Billetera subio de 10 a 15 por ganancia realizada -> 12 abierto es 80 % (< 100 %) -> no abre
    ig = Igris(100.0, paso=0.01, usar_ola=False, base_margen="billetera")
    ig.ver_meta(99.0, real_neto_usd=12.0, margen_base_usd=15.0)
    _ok("billetera 15 con 12 abierto no activa (80%)", ig.escalon == 0 and ig.cara == 0.0)
    # Billetera bajo a 8 por perdida realizada -> 8 abierto es 100 % -> abre 4
    ig.ver_meta(98.0, real_neto_usd=8.0, margen_base_usd=8.0)
    _ok("billetera 8 con 8 abierto activa (100%)", ig.escalon == 1 and _cerca(ig.cara, 4.0))

    # Despertar inmediato al subir de escalón sin esperar paso de BTC
    ig2 = Igris(100.0, paso=0.005, usar_ola=False, base_margen="billetera")
    # BTC se mueve solo 0.1 % (no cruza 0.5 %), pero exposición sube a 100 % -> despierta!
    _, _, _, info = ig2.ver_meta(99.9, real_neto_usd=10.0, margen_base_usd=10.0)
    _ok("despierta al cruzar esc 1 sin paso BTC", ig2.escalon == 1 and _cerca(ig2.cara, 5.0) and info is not None and info["motivo"] == "sube_escalon", str(info))
    # Dentro del mismo esc 1 sin paso BTC (10 -> 15) NO ajusta hasta que BTC cruce 0.5 %
    _, _, _, info_no = ig2.ver_meta(99.8, real_neto_usd=15.0, margen_base_usd=10.0)
    _ok("dentro del mismo esc no ajusta sin paso BTC", info_no is None and _cerca(ig2.cara, 5.0), str(info_no))
    # Sube a esc 2 (200 %) sin paso BTC -> despierta de inmediato!
    _, _, _, info2 = ig2.ver_meta(99.7, real_neto_usd=20.0, margen_base_usd=10.0)
    _ok("despierta al cruzar esc 2 sin paso BTC", ig2.escalon == 2 and _cerca(ig2.cara, 16.0) and info2 is not None and info2["motivo"] == "sube_escalon", str(info2))


def probar_integracion_1m() -> None:
    btc_path = Path(__file__).resolve().parents[1] / "velas_1m" / "datos" / "BTC.json"
    if not btc_path.is_file():
        print("SKIP integracion 1m (no esta BTC.json)")
        return
    for casa in ("bybit", "okx", "mexc"):
        res = medir({
            "casa": casa,
            "camino": "racha",
            "cinta": "1m",
            "periodo": "semana",
            "santo": "LTC",
            "aire": 10,
            "beru": "puesto",
            "caza": True,
            "iron": False,
            "igris": True,
            "fantasma": False,
        })
        json.dumps(res, allow_nan=False)
        if casa == "mexc":
            _ok("MEXC no mezcla Igris", "no se mezcla" in res["texto"])
        else:
            lineas = {l["nombre"]: l["valor"] for l in res["lineas"]}
            _ok(f"{casa} 1m semana devuelve Igris y Escalón", "Igris" in lineas and "Escalón" in lineas, str(lineas))
            _ok(f"{casa} 1m texto describe modo escalones", "modo escalones" in res["texto"] and "billetera" in res["texto"])

    # Verificar identidad de margen y tramo que empieza antes que BTC (2025-12-10..12)
    res_ini = medir({
        "casa": "bybit",
        "camino": "racha",
        "cinta": "1m",
        "periodo": "personalizado",
        "desde": "2025-12-10",
        "hasta": "2025-12-12",
        "santo": "LTC",
        "aire": 100,
        "beru": "puesto",
        "caza": True,
        "igris": True,
        "fantasma": False,
    })
    json.dumps(res_ini, allow_nan=False)
    _ok("bybit 1m 2025-12-10..12 (antes de BTC) funciona sin error", "modo escalones" in res_ini["texto"])


def probar_marea_fr_dinamico() -> None:
    # Defaults de _vars_igris: paso vuelve a 1 % y FR nace dinámico marea/BTC
    vd = _vars_igris({})
    _ok("default paso BTC es 1%", _cerca(vd["paso"], 0.01), str(vd["paso"]))
    _ok("default fr_modo es dinamico", vd["fr_modo"] == "dinamico", str(vd["fr_modo"]))

    # Pipeline: clamp [1.0, 1.8], redondeo a décima y descuento opcional
    _ok("ajustar_fr 1.63 sin desc -> 1.6", _cerca(ajustar_fr(1.63, fr_min=1.0, fr_max=1.8, descuento=0.0), 1.6))
    _ok("ajustar_fr 1.63 con desc 0.2 -> 1.4", _cerca(ajustar_fr(1.63, fr_min=1.0, fr_max=1.8, descuento=0.2), 1.4))
    _ok("ajustar_fr clamp tope 1.8", _cerca(ajustar_fr(2.7, fr_min=1.0, fr_max=1.8, descuento=0.0), 1.8))
    _ok("ajustar_fr clamp piso 1.0", _cerca(ajustar_fr(0.4, fr_min=1.0, fr_max=1.8, descuento=0.0), 1.0))

    # Serie sintética: alts se mueven ~2x más que BTC -> FR = 1.8 (clamp), sin lookahead
    btc_px = {100: 100.0}
    alts = {"A": {100: 100.0}, "B": {100: 100.0}, "C": {100: 100.0}}
    saltos = [0.01, -0.01, 0.02, -0.02, 0.015, -0.015]
    for i, s in enumerate(saltos, start=1):
        d = 100 + i
        btc_px[d] = btc_px[d - 1] * (1.0 + s)
        for k in alts:
            alts[k][d] = alts[k][d - 1] * (1.0 + 2.0 * s)
    # Con min_obs=5: retornos en días 101..106. El 5º retorno cierra en 105 -> aplica recién al día 106 (no antes).
    mapa = serie_fr_diaria(btc_px, alts, ventana_dias=30, fr_min=1.0, fr_max=1.8, descuento=0.0, min_obs=5)
    _ok("sin lookahead: día 105 aún no tiene FR", 105 not in mapa, str(sorted(mapa.keys())))
    _ok("día 106 toma FR 1.8", _cerca(mapa.get(106, 0.0), 1.8), str(mapa))
    _ok("fr_para_ts fallback antes de historia", _cerca(fr_para_ts(mapa, 104 * 86_400_000, fallback=1.25), 1.25))

    # Cambiar fr_actual actualiza self.fr pero NO dispara orden por sí solo si BTC no cruza paso
    ig = Igris(100.0, paso=0.01, fr=1.0, usar_ola=False)
    ig.ver_meta(99.0, real_neto_usd=10.0, margen_base_usd=10.0, fr_actual=1.0)
    _ok("abre esc 1 con FR 1.0 -> cara 5", _cerca(ig.cara, 5.0))
    _, _, _, info_no = ig.ver_meta(99.1, real_neto_usd=10.0, margen_base_usd=10.0, fr_actual=1.6)
    _ok("cambio de FR sin paso BTC no dispara orden", info_no is None and _cerca(ig.fr, 1.6) and _cerca(ig.cara, 5.0))
    _, _, _, info_si = ig.ver_meta(97.9, real_neto_usd=10.0, margen_base_usd=10.0, fr_actual=1.6)
    _ok("al cruzar paso BTC aplica nuevo FR 1.6 -> cara 8", info_si is not None and _cerca(ig.cara, 8.0) and _cerca(info_si["fr"], 1.6))


def main() -> None:
    probar_escalones_histeresis()
    probar_ola_desengorde()
    probar_masa_mental_y_sin_doble_conteo()
    probar_billetera_vs_flotante()
    probar_marea_fr_dinamico()
    probar_integracion_1m()
    print("IGRIS ESCALONES EN PIE")


if __name__ == "__main__":
    main()
