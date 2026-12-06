"""Aire de Bybit, margen unificado, cruzado.

Fórmulas públicas del glosario UTA (revisión 2026-08-25):

- Equity = saldo (sin descuento) + PnL de perpetuos + opciones − préstamo spot
- Margin balance = saldo ya descontado + PnL de perpetuos − préstamo spot
- IM de la cuenta = IM total / (margin balance − haircut loss + order loss)
- MM de la cuenta = MM total / (margin balance − haircut loss + order loss)
- Se vacía cuando el MM de la cuenta llega a 1, o cuando el aire usable
  ya no es positivo.

PnL lineal: largo (mark − entrada) × qty. Corto, al revés.
PnL inverso, en moneda: largo qty × (1/entrada − 1/mark). Corto, al revés.
Ese PnL se pasa a dólares con el mark.
Valor lineal en dólares: qty × mark.
Valor inverso en dólares: qty (la cara ya es en dólares).

MM ≈ max(0, valor × MMR − deducción) + valor × peaje de cierre.
IM ≈ valor / apalancamiento + valor × peaje de cierre.

Aproximaciones, a propósito:

- Un solo MMR, el tramo bajo (0,5 %), para todas las patas. Bybit sube el
  tramo con el tamaño. Aquí no. La pantalla tiene que decirlo.
- No se netean largo y corto del mismo activo. El modo cobertura de Bybit
  pide menos margen; esta casa, no. Dos patas enfrentadas sangran las dos.
- No hay órdenes vivas: haircut loss y order loss nacen en cero y se pueden
  poner a mano.
- El descuento del colateral es un número por moneda, no los tramos.
- Sin portfolio margin, sin aislado, sin opciones de verdad (el valor de
  opciones es un número que se suma, no un libro).
"""

from __future__ import annotations

from dataclasses import replace

from casa.tipos import (
    AccountRisk,
    AccountState,
    LiquidationThreshold,
    Position,
    ShockResult,
)


_EPS = 1e-12


def calculate_account_risk(state: AccountState) -> AccountRisk:
    """Riesgo de la cuenta entera, no de una pata sola."""
    _exigir(state)
    upl = 0.0
    im = 0.0
    mm = 0.0
    for pos in state.positions:
        mark = _mark(state, pos.asset)
        value, pnl = _pata(pos, mark)
        upl += pnl
        apal = float(pos.leverage) if pos.leverage and pos.leverage > 0 else state.leverage
        im += value / apal + value * state.taker_fee
        mm += max(0.0, value * state.mmr - state.mm_deduction) + value * state.taker_fee

    borrow_usd = 0.0
    for loan in state.borrows:
        usd = loan.amount * _mark(state, loan.asset)
        borrow_usd += usd
        im += usd * loan.im_rate
        mm += usd * loan.mm_rate

    raw_wallet, discounted = _bolsa(state)
    equity = raw_wallet + upl + state.option_value - borrow_usd
    margin_balance = discounted + upl + state.option_value - borrow_usd
    base = margin_balance - state.haircut_loss + state.order_loss
    im_rate, mm_rate, liquidated = _tasas(im, mm, base)
    return AccountRisk(
        equity=equity,
        margin_balance=margin_balance,
        unrealized_pnl=upl,
        total_initial_margin=im,
        total_maintenance_margin=mm,
        account_im_rate=im_rate,
        account_mm_rate=mm_rate,
        liquidated=liquidated,
    )


def simulate_price_shock(state: AccountState, shocks: dict[str, float]) -> ShockResult:
    """Mueve precios y vuelve a medir.

    ``shocks`` es fracción por moneda: -0.30 es una caída del treinta por ciento.
    No modifica el estado que entra.
    """
    prices = dict(state.prices)
    for asset, frac in shocks.items():
        key = asset.upper()
        if key not in prices:
            raise KeyError(key)
        prices[key] = prices[key] * (1.0 + float(frac))
    new_state = replace(state, prices=prices)
    return ShockResult(state=new_state, risk=calculate_account_risk(new_state))


def find_liquidation_threshold(
    state: AccountState,
    asset: str,
    direction: str,
) -> LiquidationThreshold:
    """Fracción mínima en la que el MM de la cuenta llega al borde.

    ``direction`` es ``down`` (cae) o ``up`` (sube). Las demás monedas
    se quedan quietas.
    """
    way = direction.strip().lower()
    if way not in ("down", "up"):
        raise ValueError("direction debe ser down o up")
    key = asset.upper()
    if key not in state.prices:
        raise KeyError(key)
    start = calculate_account_risk(state)
    if start.liquidated:
        return LiquidationThreshold(
            asset=key,
            direction=way,  # type: ignore[arg-type]
            fraction=0.0,
            price=state.prices[key],
            risk=start,
            already=True,
        )

    sign = -1.0 if way == "down" else 1.0
    # Una caída no pasa de perder el precio. Una subida se busca hasta ×20.
    hi = 0.999 if way == "down" else 19.0
    edge = _en(state, key, sign * hi)
    if not edge.risk.liquidated:
        return LiquidationThreshold(
            asset=key,
            direction=way,  # type: ignore[arg-type]
            fraction=None,
            price=None,
            risk=edge.risk,
        )

    lo = 0.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        got = _en(state, key, sign * mid)
        if got.risk.liquidated:
            hi = mid
        else:
            lo = mid
    found = _en(state, key, sign * hi)
    return LiquidationThreshold(
        asset=key,
        direction=way,  # type: ignore[arg-type]
        fraction=hi,
        price=found.state.prices[key],
        risk=found.risk,
    )


def _en(state: AccountState, asset: str, frac: float) -> ShockResult:
    return simulate_price_shock(state, {asset: frac})


def _pata(pos: Position, mark: float) -> tuple[float, float]:
    if mark <= 0 or pos.entry <= 0 or pos.qty < 0:
        raise ValueError("precio, entrada y cantidad tienen que ser válidos")
    if pos.kind == "linear":
        value = pos.qty * mark
        if pos.side == "long":
            pnl = (mark - pos.entry) * pos.qty
        else:
            pnl = (pos.entry - mark) * pos.qty
        return value, pnl
    if pos.kind == "inverse":
        value = pos.qty
        if pos.side == "long":
            coin = pos.qty * (1.0 / pos.entry - 1.0 / mark)
        else:
            coin = pos.qty * (1.0 / mark - 1.0 / pos.entry)
        return value, coin * mark
    raise ValueError(pos.kind)


def _bolsa(state: AccountState) -> tuple[float, float]:
    raw = 0.0
    discounted = 0.0
    for coin in state.collateral:
        px = _mark(state, coin.asset)
        nominal = coin.amount * px
        raw += nominal
        if coin.amount >= 0:
            discounted += nominal * coin.ratio
        else:
            discounted += nominal
    return raw, discounted


def _tasas(im: float, mm: float, base: float) -> tuple[float, float, bool]:
    if base <= _EPS:
        liquidated = mm > _EPS or im > _EPS or base < -_EPS
        rate = float("inf") if liquidated else 0.0
        return rate, rate, liquidated
    im_rate = im / base
    mm_rate = mm / base
    return im_rate, mm_rate, mm_rate >= 1.0 - 1e-9


def _mark(state: AccountState, asset: str) -> float:
    key = asset.upper()
    if key not in state.prices:
        raise KeyError(key)
    return float(state.prices[key])


def _exigir(state: AccountState) -> None:
    if state.leverage <= 0:
        raise ValueError("el apalancamiento tiene que ser positivo")
    if state.mmr < 0 or state.taker_fee < 0:
        raise ValueError("MMR y peaje no pueden ser negativos")
