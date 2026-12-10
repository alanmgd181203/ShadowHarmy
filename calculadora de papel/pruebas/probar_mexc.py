"""Ejemplos oficiales de MEXC. Si 7 720 o 7 540 no salen, no se sigue."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.mexc import (  # noqa: E402
    MexcAccount,
    MexcPosition,
    Tier,
    articulo_inverso_largo,
    calculateAccountRisk,
    calculateLiquidationPrice,
    calculateMaintenanceMargin,
    findLiquidationThreshold,
    simulatePriceShock,
)


def _cerca(valor: float, espera: float, texto: str, tol: float = 1e-6) -> None:
    if abs(valor - espera) > tol:
        raise SystemExit(f"FALLA {texto}: {valor} != {espera}")


def btc_oficial() -> MexcPosition:
    return MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="long",
        contracts=10_000,
        contract_size=0.0001,
        entry=8_000,
        fair=8_000,
        leverage=25,
        mode="isolated",
        mmr=0.005,
    )


def aislado_largo_7720() -> None:
    pos = btc_oficial()
    _cerca(calculateMaintenanceMargin(pos), 40.0, "mantenimiento")
    _cerca(calculateLiquidationPrice(pos, "isolated") or 0, 7_720.0, "aislado largo")
    print("OK  aislado largo 7720")


def aislado_corto() -> None:
    pos = MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="short",
        contracts=10_000,
        contract_size=0.0001,
        entry=8_000,
        fair=8_000,
        leverage=25,
        mode="isolated",
        mmr=0.005,
    )
    # (8000 − 40 + 320) / 1 = 8280
    _cerca(calculateLiquidationPrice(pos, "isolated") or 0, 8_280.0, "aislado corto")
    print("OK  aislado corto 8280")


def margen_de_mano_aleja_el_borde() -> None:
    pos = btc_oficial()
    con_mano = MexcPosition(
        symbol=pos.symbol,
        kind=pos.kind,
        side=pos.side,
        contracts=pos.contracts,
        contract_size=pos.contract_size,
        entry=pos.entry,
        fair=pos.fair,
        leverage=pos.leverage,
        mode=pos.mode,
        mmr=pos.mmr,
        extra_margin=100.0,
    )
    # margen 420. (40 − 420 + 8000) / 1 = 7620
    _cerca(calculateLiquidationPrice(con_mano, "isolated") or 0, 7_620.0, "margen de mano")
    print("OK  margen de mano 7620")


def cruzado_7540() -> None:
    pos = MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="long",
        contracts=10_000,
        contract_size=0.0001,
        entry=8_000,
        fair=8_000,
        leverage=25,
        mode="cross",
        mmr=0.005,
    )
    cuenta = MexcAccount(wallets={"USDT": 500.0}, positions=(pos,))
    precio = calculateLiquidationPrice(pos, "cross", cuenta)
    _cerca(precio or 0, 7_540.0, "cruzado")
    riesgo = simulatePriceShock({"BTC_USDT": 7_540.0}, [pos], account=cuenta)
    bolsa = riesgo.purses[0]
    _cerca(bolsa.equity, 40.0, "aire en el borde", tol=1e-6)
    if not bolsa.liquidated:
        raise SystemExit(f"FALLA el 7540 no vacía: {bolsa}")
    print("OK  cruzado 7540")


def pnl_oficial() -> None:
    et = MexcPosition(
        symbol="ETH_USDT",
        kind="linear",
        side="long",
        contracts=8_000,
        contract_size=0.01,
        entry=2_000,
        fair=2_200,
        leverage=10,
        mode="isolated",
        mmr=0.005,
    )
    riesgo = calculateAccountRisk([et], 0.0, "isolated")
    _cerca(riesgo.positions[0].unrealized_pnl, 16_000.0, "pnl eth")
    print("OK  pnl 16000")


def tramo_sube_con_el_tamano() -> None:
    tramos = (Tier(100_000, 0.005), Tier(200_000, 0.01))
    chica = MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="long",
        contracts=80_000,
        contract_size=0.0001,
        entry=10_000,
        fair=10_000,
        leverage=50,
        mode="isolated",
        tiers=tramos,
    )
    gorda = MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="long",
        contracts=120_000,
        contract_size=0.0001,
        entry=10_000,
        fair=10_000,
        leverage=50,
        mode="isolated",
        tiers=tramos,
    )
    _cerca(calculateMaintenanceMargin(chica) / (10_000 * 80_000 * 0.0001), 0.005, "tramo 1")
    _cerca(calculateMaintenanceMargin(gorda) / (10_000 * 120_000 * 0.0001), 0.01, "tramo 2")
    print("OK  tramos")


def otra_pata_cruzada_mueve_el_borde() -> None:
    btc = MexcPosition(
        symbol="BTC_USDT",
        kind="linear",
        side="long",
        contracts=10_000,
        contract_size=0.0001,
        entry=8_000,
        fair=8_000,
        leverage=25,
        mode="cross",
        mmr=0.005,
    )
    eth = MexcPosition(
        symbol="ETH_USDT",
        kind="linear",
        side="long",
        contracts=10,
        contract_size=0.1,
        entry=2_000,
        fair=1_000,
        leverage=10,
        mode="cross",
        mmr=0.005,
    )
    # ETH ya pierde (1000−2000)×10×0.1 = −1000. Esa herida bebe del mismo aire.
    cuenta = MexcAccount(wallets={"USDT": 2_000.0}, positions=(btc, eth))
    solo = findLiquidationThreshold(
        MexcAccount(wallets={"USDT": 2_000.0}, positions=(btc,)), "BTC_USDT", "down"
    )
    junto = findLiquidationThreshold(cuenta, "BTC_USDT", "down")
    if solo.price is None or junto.price is None or junto.price <= solo.price:
        raise SystemExit(f"FALLA la otra pata no acercó el borde: {solo.price} {junto.price}")
    print(f"OK  otra pata acerca el borde {solo.price:.2f} -> {junto.price:.2f}")


def inverso_condicion_y_expresion_del_articulo() -> None:
    pos = MexcPosition(
        symbol="BTC_USD",
        kind="inverse",
        side="long",
        contracts=1,
        contract_size=65_000,
        entry=65_000,
        fair=65_000,
        leverage=125,
        mode="cross",
        settle="BTC",
        mmr=0.004,
    )
    cuenta = MexcAccount(wallets={"BTC": 0.1}, positions=(pos,))
    _cerca(calculateMaintenanceMargin(pos), 0.004, "mm inverso")
    hallado = findLiquidationThreshold(cuenta, "BTC_USD", "down")
    _cerca(hallado.price or 0, 65_000 / 1.096, "borde por la condicion", tol=1e-2)
    expresion = articulo_inverso_largo(65_000, 0.1, 0.004)
    _cerca(expresion, 59_327.272727, "expresion del articulo", tol=1e-3)
    if abs((hallado.price or 0) - expresion) < 1:
        raise SystemExit("FALLA se mezclaron las dos cifras del artículo")
    print(f"OK  inverso condicion {hallado.price:.2f}  expresion {expresion:.2f}")


def main() -> None:
    aislado_largo_7720()
    aislado_corto()
    margen_de_mano_aleja_el_borde()
    cruzado_7540()
    pnl_oficial()
    tramo_sube_con_el_tamano()
    otra_pata_cruzada_mueve_el_borde()
    inverso_condicion_y_expresion_del_articulo()
    print("MEXC EN PIE")


if __name__ == "__main__":
    main()
