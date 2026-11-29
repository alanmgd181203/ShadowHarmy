"""Prueba del paso 1. Si la herida no cae cerca de cinco dólares, no se sigue."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.bybit import (  # noqa: E402
    calculate_account_risk,
    find_liquidation_threshold,
    simulate_price_shock,
)
from casa.semilla import escalera_larga  # noqa: E402
from casa.tipos import AccountState, Collateral, Position, SpotBorrow  # noqa: E402


def _cerca(valor: float, espera: float, texto: str, tol: float = 1e-9) -> None:
    if abs(valor - espera) > tol:
        raise SystemExit(f"FALLA {texto}: {valor} != {espera}")


def herida_de_precio() -> None:
    estado = escalera_larga()
    riesgo = calculate_account_risk(estado)
    herida = -riesgo.unrealized_pnl
    if not (4.9 <= herida <= 5.4):
        raise SystemExit(f"FALLA la herida no está cerca de cinco: {herida}")
    _cerca(riesgo.equity, 10.0 + riesgo.unrealized_pnl, "equity")
    if riesgo.liquidated:
        raise SystemExit("FALLA el treinta por ciento ya vació los diez dólares")
    if riesgo.account_mm_rate >= 1:
        raise SystemExit("FALLA el MM de la cuenta ya está en el borde")
    print(f"OK  herida {herida:.4f}  aire {riesgo.equity:.4f}  MM {riesgo.account_mm_rate:.4f}")


def la_herida_es_la_suma_de_las_ordenes() -> None:
    estado = escalera_larga()
    mark = estado.prices["LTC"]
    a_mano = 0.0
    for pata in estado.positions:
        a_mano += (pata.entry - mark) * pata.qty
    riesgo = calculate_account_risk(estado)
    _cerca(-riesgo.unrealized_pnl, a_mano, "suma de órdenes", tol=1e-9)
    print(f"OK  suma manual {a_mano:.4f}")


def un_largo_y_un_corto_lineal() -> None:
    estado = AccountState(
        collateral=(Collateral("USDT", 100.0),),
        positions=(
            Position("LTC", "linear", "long", qty=2.0, entry=50.0),
            Position("ETH", "linear", "short", qty=1.0, entry=80.0),
        ),
        prices={"USDT": 1.0, "LTC": 40.0, "ETH": 100.0},
    )
    riesgo = calculate_account_risk(estado)
    # largo: (40-50)*2 = -20. corto: (80-100)*1 = -20.
    _cerca(riesgo.unrealized_pnl, -40.0, "dos patas")
    print("OK  lineal largo y corto")


def inverso_largo_en_dolares() -> None:
    # Cara 100 USD, entrada 100, mark 110.
    # Moneda ganada × mark = 100 * (110/100 - 1) = 10.
    estado = AccountState(
        collateral=(Collateral("USDT", 50.0),),
        positions=(Position("BTC", "inverse", "long", qty=100.0, entry=100.0),),
        prices={"USDT": 1.0, "BTC": 110.0},
    )
    riesgo = calculate_account_risk(estado)
    _cerca(riesgo.unrealized_pnl, 10.0, "inverso largo", tol=1e-9)
    print("OK  inverso largo")


def golpe_no_pisa_el_estado() -> None:
    estado = escalera_larga()
    antes = estado.prices["LTC"]
    golpe = simulate_price_shock(estado, {"LTC": -0.10})
    if estado.prices["LTC"] != antes:
        raise SystemExit("FALLA el golpe modificó la cuenta original")
    if golpe.risk.unrealized_pnl >= calculate_account_risk(estado).unrealized_pnl:
        raise SystemExit("FALLA caer más no aumentó la herida del largo")
    print("OK  golpe")


def el_borde_esta_mas_abajo_del_treinta() -> None:
    estado = escalera_larga()
    borde = find_liquidation_threshold(estado, "LTC", "down")
    if borde.fraction is None or borde.fraction <= 0:
        raise SystemExit(f"FALLA no encontró caída que vacíe: {borde}")
    if not borde.risk.liquidated:
        raise SystemExit("FALLA el precio del borde no vacía")
    justo_antes = simulate_price_shock(estado, {"LTC": -(borde.fraction * 0.999)})
    if justo_antes.risk.liquidated:
        raise SystemExit("FALLA se vació antes del borde")
    print(f"OK  borde a {borde.fraction * 100:.2f}% más de caída  precio {borde.price:.4f}")


def prestamo_resta_aire_y_el_descuento_no_toca_la_equity() -> None:
    base = AccountState(
        collateral=(Collateral("USDT", 20.0, 1.0),),
        positions=(),
        prices={"USDT": 1.0, "ETH": 10.0},
        borrows=(),
    )
    con_descuento = AccountState(
        collateral=(Collateral("ETH", 2.0, 0.5),),
        positions=(),
        prices={"USDT": 1.0, "ETH": 10.0},
    )
    con_prestamo = AccountState(
        collateral=(Collateral("USDT", 20.0, 1.0),),
        positions=(),
        prices={"USDT": 1.0, "ETH": 10.0},
        borrows=(SpotBorrow("ETH", 1.0),),
    )
    limpio = calculate_account_risk(base)
    pelo = calculate_account_risk(con_descuento)
    deuda = calculate_account_risk(con_prestamo)
    _cerca(limpio.equity, 20.0, "aire limpio")
    _cerca(pelo.equity, 20.0, "equity sin descuento")
    _cerca(pelo.margin_balance, 10.0, "aire usable con descuento")
    _cerca(deuda.equity, 10.0, "préstamo resta")
    if deuda.total_maintenance_margin <= 0:
        raise SystemExit("FALLA el préstamo no pidió mantenimiento")
    print("OK  descuento y préstamo")


def prestamo_apagado_no_cambia_la_semilla() -> None:
    limpia = calculate_account_risk(escalera_larga())
    if limpia.equity <= 0:
        raise SystemExit("FALLA semilla sin aire")
    print("OK  semilla sin préstamo")


def main() -> None:
    herida_de_precio()
    la_herida_es_la_suma_de_las_ordenes()
    un_largo_y_un_corto_lineal()
    inverso_largo_en_dolares()
    golpe_no_pisa_el_estado()
    el_borde_esta_mas_abajo_del_treinta()
    prestamo_resta_aire_y_el_descuento_no_toca_la_equity()
    prestamo_apagado_no_cambia_la_semilla()
    print("PASO 1 EN PIE")


if __name__ == "__main__":
    main()
