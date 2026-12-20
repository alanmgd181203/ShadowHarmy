"""Prueba de paridad exacta del Coliseo ligero contra _racha_caza."""

from __future__ import annotations

import json
from pathlib import Path

from casa.coliseo import simular_velas
from casa.marea import serie_fr_local
from casa.puerta import _escala, _racha_caza, _vars_igris

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "velas_1m" / "datos"


def _cerca(a: float, b: float, msg: str, tol: float = 1e-4) -> None:
    if abs(a - b) > tol:
        raise AssertionError(f"FALLO {msg}: coliseo={a!r} vs puerta={b!r} (diff={abs(a - b):.6g})")
    print(f"OK  {msg}: {a:.4f}")


def _leer_valor(res: dict, nombre: str) -> float:
    for linea in res.get("lineas", []):
        if linea.get("nombre") == nombre:
            txt = str(linea.get("valor", ""))
            # Formato español: "12,34 dólares" o "-3,21 $"
            tok = txt.strip().split()[0].replace(".", "").replace(",", ".").replace("−", "-")
            return float(tok)
    raise AssertionError(f"No apareció la línea {nombre!r} en {[l.get('nombre') for l in res.get('lineas', [])]}")


def main() -> None:
    with open(DATOS / "LTC.json", "r", encoding="utf-8") as fh:
        ltc = json.load(fh)["velas"][:30_000]  # ~3 semanas
    with open(DATOS / "BTC.json", "r", encoding="utf-8") as fh:
        btc_raw = json.load(fh)["velas"]
    btc_c = {int(v["t"]): float(v["c"]) for v in btc_raw}
    btc_o = {int(v["t"]): float(v["o"]) for v in btc_raw}
    # Recortar LTC al primer timestamp común con BTC
    t0_btc = min(btc_c.keys())
    ltc = [v for v in ltc if int(v["t"]) >= t0_btc][:15_000]
    assert len(ltc) >= 1_000, f"Pocas velas comunes: {len(ltc)}"

    cinta = {"santo": "LTC", "intervalo": "1m", "velas": ltc, "primera": "test", "ultima": "test"}

    # 1) Sin Igris (Iron + Reloj ON)
    pedido_sin = {
        "camino": "racha",
        "casa": "bybit",
        "santo": "LTC",
        "aire": 100.0,
        "modo": "cross",
        "cinta": "1m",
        "caza": True,
        "iron": True,
        "reloj": True,
        "igris": False,
        "fantasma": False,
    }
    e_sin = _escala(pedido_sin)
    e_sin["cinta"] = "1m"
    ref_sin = _racha_caza("bybit", pedido_sin, e_sin, cinta, "normal", con_iron=True, con_igris=False, con_reloj=True, con_fantasma=False)
    col_sin = simular_velas(ltc, con_igris=False, con_iron=True, con_reloj=True, bolsa_inicial=100.0, ref_margen_igris=100.0, piso_base_igris=None)

    _cerca(col_sin["cierre"], _leer_valor(ref_sin, "Al cierre"), "sin Igris cierre", tol=0.02)
    _cerca(col_sin["peor_aire"], _leer_valor(ref_sin, "Peor aire"), "sin Igris peor momento", tol=0.02)

    # 2) Con Igris (Iron + Reloj + Igris ON)
    pedido_con = dict(pedido_sin, igris=True)
    e_con = _escala(pedido_con)
    e_con["cinta"] = "1m"
    e_con["desde"] = int(ltc[0]["t"])
    e_con["hasta"] = int(ltc[-1]["t"])
    ref_con = _racha_caza("bybit", pedido_con, e_con, cinta, "normal", con_iron=True, con_igris=True, con_reloj=True, con_fantasma=False)
    iv = _vars_igris({})
    fr_map, _ = serie_fr_local(
        ventana_dias=iv["fr_ventana"],
        fr_min=iv["fr_min"],
        fr_max=iv["fr_max"],
        descuento=iv["fr_descuento"],
    )
    col_con = simular_velas(
        ltc,
        con_igris=True,
        con_iron=True,
        con_reloj=True,
        bolsa_inicial=100.0,
        ref_margen_igris=100.0,
        piso_base_igris=None,
        btc_closes=btc_c,
        btc_opens=btc_o,
        mapa_fr=fr_map,
    )
    _cerca(col_con["cierre"], _leer_valor(ref_con, "Al cierre"), "con Igris cierre", tol=0.02)
    _cerca(col_con["peor_aire"], _leer_valor(ref_con, "Peor aire"), "con Igris peor momento", tol=0.02)

    # 3) Con Igris activado (bolsa 10 $)
    pedido_10 = dict(pedido_con, aire=10.0)
    e_10 = _escala(pedido_10)
    e_10["cinta"] = "1m"
    e_10["desde"] = int(ltc[0]["t"])
    e_10["hasta"] = int(ltc[-1]["t"])
    ref_10 = _racha_caza("bybit", pedido_10, e_10, cinta, "normal", con_iron=True, con_igris=True, con_reloj=True, con_fantasma=False)
    col_10 = simular_velas(
        ltc,
        con_igris=True,
        con_iron=True,
        con_reloj=True,
        bolsa_inicial=10.0,
        ref_margen_igris=10.0,
        piso_base_igris=None,
        btc_closes=btc_c,
        btc_opens=btc_o,
        mapa_fr=fr_map,
    )
    _cerca(col_10["cierre"], _leer_valor(ref_10, "Al cierre"), "con Igris 10$ cierre", tol=0.02)
    _cerca(col_10["peor_aire"], _leer_valor(ref_10, "Peor aire"), "con Igris 10$ peor momento", tol=0.02)
    print(f"OK  Igris ajustes en 10$: {col_10['igris_ajustes']}")
    print("COLISEO PARIDAD OK")


if __name__ == "__main__":
    main()
