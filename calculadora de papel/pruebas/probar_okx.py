"""Ejemplos públicos de OKX. La razón baja hacia uno. No sube hacia uno."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.okx import (  # noqa: E402
    Cuenta,
    Moneda,
    Pata,
    Tramo,
    borde,
    descontar,
    escalera,
    pnl,
    riesgo,
)


def _cerca(valor: float, espera: float, texto: str, tol: float = 1e-6) -> None:
    if abs(valor - espera) > tol:
        raise SystemExit(f"FALLA {texto}: {valor} != {espera}")


TRAMOS_BTC = (
    Tramo(20, 0.98),
    Tramo(25, 0.975),
    Tramo(30, 0.97),
    Tramo(50, 0.965),
    Tramo(70, 0.96),
    Tramo(90, 0.955),
    Tramo(110, 0.95),
)


def cien_btc() -> None:
    reconocido = descontar(100, TRAMOS_BTC)
    _cerca(reconocido * 60_000, 5_785_500, "descuento de 100 BTC")
    print("OK  100 BTC descontados 5785500")


def la_deuda_no_se_recorta() -> None:
    _cerca(descontar(-2, (Tramo(20, 0.5),)), -2, "deuda")
    print("OK  la deuda no se recorta")


def ejemplo_de_la_cuenta() -> None:
    cuenta = Cuenta(
        monedas=(
            Moneda("BTC", 2, 100_000, (Tramo(20, 0.98),)),
            Moneda("SOL", 6_000, 200, (Tramo(4_000, 0.95), Tramo(6_500, 0.9475))),
            Moneda("USDT", 110_000, 1, (Tramo(float("inf"), 1.0),)),
        ),
        patas=(),
        congelado_aislado_usd=400_000,
    )
    visto = riesgo(cuenta)
    _cerca(visto.adjusted + 400_000, 1_445_000, "aire descontado")
    _cerca(visto.adjusted, 1_045_000, "aire ajustado")
    print("OK  cuenta 1445000 y ajustado 1045000")


def pnl_del_ejemplo() -> None:
    larga = Pata("BTC-USDT", "USDT", "linear", "long", 0.5, 80_000, 100_000, 0.004)
    _cerca(pnl(larga), 10_000, "pnl largo")
    corta = Pata("BTC-USDT", "USDT", "linear", "short", 0.5, 80_000, 100_000, 0.004)
    _cerca(pnl(corta), -10_000, "pnl corto")
    print("OK  pnl 10000")


def inverso_oficial() -> None:
    pata = Pata("BTC-USD", "BTC", "inverse", "long", 100, 30_000, 33_000, 0.004)
    _cerca(pnl(pata), 100 * (1 / 30_000 - 1 / 33_000), "pnl inverso")
    cuenta = Cuenta(
        monedas=(Moneda("BTC", 0, 33_000),),
        patas=(pata,),
    )
    visto = riesgo(cuenta)
    _cerca(visto.maintenance, 100 * 0.004, "mantenimiento inverso en dólares")
    print("OK  inverso")


def la_razon_baja_hacia_uno() -> None:
    sana = Cuenta(
        monedas=(Moneda("USDT", 100, 1, (Tramo(float("inf"), 1),)),),
        patas=(Pata("LTC", "USDT", "linear", "long", 1, 100, 100, 0.5),),
    )
    # valor 100, mantenimiento 50, aire 100. Razón 2.
    visto = riesgo(sana)
    _cerca(visto.ratio or 0, 2, "razon sana")
    if visto.liquidated:
        raise SystemExit("FALLA razón 2 no debe vaciar")
    justa = Cuenta(
        monedas=(Moneda("USDT", 50, 1, (Tramo(float("inf"), 1),)),),
        patas=(Pata("LTC", "USDT", "linear", "long", 1, 100, 100, 0.5),),
    )
    al_borde = riesgo(justa)
    _cerca(al_borde.ratio or 0, 1, "razon uno")
    if not al_borde.liquidated:
        raise SystemExit("FALLA razón 1 tiene que vaciar")
    con_peaje = Cuenta(
        monedas=(Moneda("USDT", 100, 1, (Tramo(float("inf"), 1),)),),
        patas=(Pata("LTC", "USDT", "linear", "long", 1, 100, 100, 0.4),),
        taker=0.1,
    )
    # mantenimiento 40, peaje 10, razón 100/50 = 2.
    _cerca(riesgo(con_peaje).ratio or 0, 2, "peaje")
    print("OK  la razón se vacía al bajar a uno")


def semilla_no_es_el_llenado_de_bybit() -> None:
    cuenta = escalera()
    visto = riesgo(cuenta)
    if visto.liquidated or visto.ratio is None or visto.ratio <= 1:
        raise SystemExit(f"FALLA la semilla en OKX: {visto}")
    if abs(visto.upl_usd + 5.1821) > 1e-3:
        raise SystemExit(f"FALLA la herida lineal: {visto.upl_usd}")
    limite = borde(cuenta, "LTC", "down")
    if limite.price is None or not (40 < limite.price < 70):
        raise SystemExit(f"FALLA el borde: {limite}")
    print(f"OK  semilla razón {visto.ratio:.2f}  borde {limite.price:.2f}")


def main() -> None:
    cien_btc()
    la_deuda_no_se_recorta()
    ejemplo_de_la_cuenta()
    pnl_del_ejemplo()
    inverso_oficial()
    la_razon_baja_hacia_uno()
    semilla_no_es_el_llenado_de_bybit()
    print("OKX EN PIE")


if __name__ == "__main__":
    main()
