"""Piezas de la cuenta de papel.

Las tres preguntas del motor viven en la casa (Bybit ahora, OKX después).
Esta hoja solo nombra el estado. No calcula.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


Lado = Literal["long", "short"]
Clase = Literal["linear", "inverse"]


@dataclass(frozen=True)
class Collateral:
    """Moneda en la bolsa.

    ``ratio`` es el descuento de colateral ya aplanado a un número.
    Los tramos reales (más moneda, menos descuento) todavía no caminan
    solos: hasta la foto pública se usa el número que ponga el estado.
    Saldo negativo cuenta al 100 %, como dice Bybit.
    """

    asset: str
    amount: float
    ratio: float = 1.0


@dataclass(frozen=True)
class Position:
    """Una pata abierta.

    Lineal: ``qty`` es moneda (LTC, no dólares).
    Inverso: ``qty`` es la cara en dólares (contrato de 1 USD).
    El precio vivo no vive aquí: sale del mapa de precios.
    """

    asset: str
    kind: Clase
    side: Lado
    qty: float
    entry: float
    leverage: float | None = None


@dataclass(frozen=True)
class SpotBorrow:
    """Préstamo de spot. El ejército tres no lo usa. La herramienta sí lo sabe.

    Las tasas son del tramo bajo hasta que haya foto pública de esa moneda.
    """

    asset: str
    amount: float
    mm_rate: float = 0.04
    im_rate: float = 0.1


@dataclass(frozen=True)
class AccountState:
    """Una cuenta cruzada. Un solo aire."""

    collateral: tuple[Collateral, ...]
    positions: tuple[Position, ...]
    prices: dict[str, float]
    borrows: tuple[SpotBorrow, ...] = ()
    # Tramo bajo de mantenimiento. No es la foto viva de Bybit.
    mmr: float = 0.005
    mm_deduction: float = 0.0
    taker_fee: float = 0.00055
    leverage: float = 10.0
    haircut_loss: float = 0.0
    order_loss: float = 0.0
    option_value: float = 0.0


@dataclass(frozen=True)
class AccountRisk:
    """Respuesta de la cuenta. Las tasas son fracción: 1.0 = borde."""

    equity: float
    margin_balance: float
    unrealized_pnl: float
    total_initial_margin: float
    total_maintenance_margin: float
    account_im_rate: float
    account_mm_rate: float
    liquidated: bool

    def as_dict(self) -> dict[str, float | bool]:
        return {
            "equity": self.equity,
            "margin_balance": self.margin_balance,
            "unrealized_pnl": self.unrealized_pnl,
            "total_initial_margin": self.total_initial_margin,
            "total_maintenance_margin": self.total_maintenance_margin,
            "account_im_rate": self.account_im_rate,
            "account_mm_rate": self.account_mm_rate,
            "liquidated": self.liquidated,
        }


@dataclass(frozen=True)
class ShockResult:
    state: AccountState
    risk: AccountRisk


@dataclass(frozen=True)
class LiquidationThreshold:
    """Hasta dónde se mueve una moneda antes de vaciar el aire.

    ``fraction`` es 0.30 para un treinta por ciento. None si ese camino
    no vacía la cuenta dentro del recorrido buscado.
    """

    asset: str
    direction: Literal["down", "up"]
    fraction: float | None
    price: float | None
    risk: AccountRisk
    already: bool = False
