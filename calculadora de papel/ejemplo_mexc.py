"""Ejemplo del artículo oficial de MEXC. No enciende nada."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from casa.mexc import (  # noqa: E402
    MexcAccount,
    MexcPosition,
    calculateLiquidationPrice,
    calculateMaintenanceMargin,
)


def main() -> None:
    larga = MexcPosition(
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
    print("Mantenimiento", round(calculateMaintenanceMargin(larga), 2), "USDT")
    print("Aislado, largo, se vacía en", round(calculateLiquidationPrice(larga, "isolated") or 0, 2))

    cruzada = MexcPosition(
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
    bolsa = MexcAccount(wallets={"USDT": 500.0}, positions=(cruzada,))
    print("Cruzado, 500 de aire, se vacía en", round(calculateLiquidationPrice(cruzada, "cross", bolsa) or 0, 2))


if __name__ == "__main__":
    main()
