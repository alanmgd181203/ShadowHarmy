"""Aire de MEXC Futuros. Aislado y cruzado.

Fuentes, no inventadas:

- Liquidación: «What Is Liquidation?» de MEXC, sección 6
  (artículo 8123281969561, texto vigente al 2026-11-24).
- PnL no realizado: «MEXC Futures Calculation Guide», sección 4
  (artículo 312060306409668608, 2026-02-25). El precio que mueve la
  herida es el justo (fair), no el último trato.
- Tramo vivo de BTC_USDT: GET público
  ``/api/v1/contract/detail?symbol=BTC_USDT``, leído al armar este
  paso. No se vuelve a pedir en cada cuenta. Si MEXC mueve el tramo,
  esta foto queda vieja y la pantalla tiene que decirlo.

Dos «MMR» distintos, con nombre distinto aquí:

- ``tasa``: el porcentaje del tramo (0,5 % en el ejemplo oficial).
  No depende del apalancamiento. Crece con el tamaño.
- ``llenado``: (mantenimiento + peaje de liquidación) / aire de esa pata
  o de la bolsa cruzada. Se vacía al llegar a 1 (100 %).

El ejemplo oficial de liquidación deja el peaje en cero. El taker
publicado hoy para BTC_USDT es 0,01 %, no 0,04 %. El peaje nace en cero
para poder repetir el ejemplo. Se puede subir a mano.

El spot con préstamo no entra. MEXC no lo mete en estas fórmulas de futuros.

El inverso usa el PnL y el mantenimiento publicados. El número suelto
59 327,27 del ejemplo en moneda no sale de esa pareja de fórmulas: sale
de otra expresión cerrada del mismo artículo. Las dos se pueden mirar.
La que decide si se vacía es la condición del artículo: el aire ya no
cubre el mantenimiento.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal


Lado = Literal["long", "short"]
Clase = Literal["linear", "inverse"]
Modo = Literal["isolated", "cross"]

# Foto pública BTC_USDT, 2026-11-29. Tramo 1 de la lista custom.
FOTO_BTC_USDT_MMR = 0.001
FOTO_BTC_USDT_IMR = 0.002
FOTO_BTC_USDT_MAX_VOL = 120_000.0
FOTO_BTC_USDT_CONTRACT_SIZE = 0.0001
FOTO_BTC_USDT_TAKER = 0.0001


@dataclass(frozen=True)
class Tier:
    """Un peldaño de riesgo. ``max_vol`` es el tope de contratos del peldaño."""

    max_vol: float
    mmr: float
    imr: float = 0.0
    max_leverage: float = 0.0


@dataclass(frozen=True)
class MexcPosition:
    """Una pata.

    Lineal: ``contract_size`` es moneda por contrato (BTC_USDT: 0,0001).
    Inverso: ``contract_size`` es dólares por contrato (el «contract value»).
    ``settle`` es la moneda del aire: USDT en lineal, la moneda en inverso.
    """

    symbol: str
    kind: Clase
    side: Lado
    contracts: float
    contract_size: float
    entry: float
    fair: float
    leverage: float
    mode: Modo
    settle: str = "USDT"
    extra_margin: float = 0.0
    mmr: float | None = None
    tiers: tuple[Tier, ...] = ()


@dataclass(frozen=True)
class MexcAccount:
    """Bolsas separadas por moneda de liquidación. USDT no se mezcla con BTC."""

    wallets: dict[str, float]
    positions: tuple[MexcPosition, ...]
    order_margin: dict[str, float] | None = None
    liquidation_fee_rate: float = 0.0


@dataclass(frozen=True)
class PositionView:
    symbol: str
    settle: str
    mode: Modo
    side: Lado
    tier_mmr: float
    maintenance_margin: float
    position_margin: float
    unrealized_pnl: float
    liquidation_fee: float
    mm_rate: float | None
    liquidation_price: float | None
    liquidated: bool


@dataclass(frozen=True)
class PurseView:
    settle: str
    equity: float
    maintenance: float
    mm_rate: float | None
    liquidated: bool


@dataclass(frozen=True)
class MexcRisk:
    purses: tuple[PurseView, ...]
    positions: tuple[PositionView, ...]
    liquidated: bool


@dataclass(frozen=True)
class LiquidationFind:
    symbol: str
    direction: Literal["down", "up"]
    price: float | None
    fraction: float | None
    liquidated_there: bool
    already: bool = False


def calculateMaintenanceMargin(position: MexcPosition, tier: Tier | None = None) -> float:
    """Mantenimiento de una pata, en su moneda de liquidación.

    Lineal: entrada × contratos × tamaño × tasa.
    Inverso: (tamaño × contratos / entrada) × tasa.
    """
    tasa = tier.mmr if tier is not None else _tasa(position)
    cara = position.contracts * position.contract_size
    if position.kind == "linear":
        return position.entry * cara * tasa
    if position.kind == "inverse":
        return (cara / position.entry) * tasa
    raise ValueError(position.kind)


def calculateLiquidationPrice(position: MexcPosition, marginMode: Modo | None = None, account: MexcAccount | None = None) -> float | None:
    """Precio justo donde el llenado llega a 1.

    Aislado: fórmula cerrada de la sección 6.1.
    Cruzado lineal de un solo símbolo: fórmula cerrada de la sección 6.2.
    Si hay otras patas cruzadas, se busca el precio. El inverso de una
    sola pata sale de la condición aire ≤ mantenimiento, con el PnL oficial.
    """
    modo = marginMode or position.mode
    if modo == "isolated":
        return _liq_aislada(position)
    if account is None:
        account = MexcAccount(wallets={position.settle: 0.0}, positions=(position,))
    return findLiquidationThreshold(account, position.symbol, _lado_busca(position)).price


def calculateAccountRisk(
    positions: list[MexcPosition] | tuple[MexcPosition, ...],
    walletBalance: float | dict[str, float],
    mode: Modo | None = None,
    liquidation_fee_rate: float = 0.0,
) -> MexcRisk:
    """Riesgo de la cuenta. ``walletBalance`` es un número (USDT) o un mapa por moneda."""
    if isinstance(walletBalance, dict):
        wallets = {k.upper(): float(v) for k, v in walletBalance.items()}
    else:
        wallets = {"USDT": float(walletBalance)}
    patas = []
    for pos in positions:
        if mode is not None and pos.mode != mode:
            pos = replace(pos, mode=mode)
        patas.append(pos)
    return _riesgo(MexcAccount(wallets=wallets, positions=tuple(patas), liquidation_fee_rate=float(liquidation_fee_rate or 0.0)))


def simulatePriceShock(prices: dict[str, float], positions: list[MexcPosition] | tuple[MexcPosition, ...], walletBalance: float | dict[str, float] = 0.0, account: MexcAccount | None = None) -> MexcRisk:
    """Pone precios justos nuevos y vuelve a medir. No modifica lo que entra."""
    base = account if account is not None else _cuenta_desde(positions, walletBalance)
    nuevas = []
    for pos in base.positions:
        if pos.symbol in prices:
            nuevas.append(replace(pos, fair=float(prices[pos.symbol])))
        else:
            nuevas.append(pos)
    return _riesgo(replace(base, positions=tuple(nuevas)))


def findLiquidationThreshold(account: MexcAccount, symbol: str, direction: str = "down") -> LiquidationFind:
    """Precio justo del símbolo donde el llenado de su bolsa llega a 1."""
    way = direction.strip().lower()
    if way not in ("down", "up"):
        raise ValueError("direction debe ser down o up")
    patas = [p for p in account.positions if p.symbol == symbol]
    if not patas:
        raise KeyError(symbol)
    ahora = _riesgo(account)
    if _bolsa_vacia(ahora, patas[0].settle):
        return LiquidationFind(symbol, way, patas[0].fair, 0.0, True, already=True)  # type: ignore[arg-type]

    cerrada = _precio_cerrado(account, symbol, way)
    if cerrada is not None:
        return cerrada

    fair0 = patas[0].fair
    sign = -1.0 if way == "down" else 1.0
    hi = 0.999 if way == "down" else 19.0
    if not _al_mover(account, symbol, fair0 * (1.0 + sign * hi)).liquidated and not _bolsa_vacia(
        _al_mover(account, symbol, fair0 * (1.0 + sign * hi)), patas[0].settle
    ):
        borde = _al_mover(account, symbol, max(fair0 * (1.0 + sign * hi), 1e-8))
        if not _bolsa_vacia(borde, patas[0].settle):
            return LiquidationFind(symbol, way, None, None, False)  # type: ignore[arg-type]
    lo = 0.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        precio = max(fair0 * (1.0 + sign * mid), 1e-8)
        got = _al_mover(account, symbol, precio)
        if _bolsa_vacia(got, patas[0].settle):
            hi = mid
        else:
            lo = mid
    precio = max(fair0 * (1.0 + sign * hi), 1e-8)
    return LiquidationFind(
        symbol,
        way,  # type: ignore[arg-type]
        precio,
        hi,
        True,
    )


def articulo_inverso_largo(entry: float, equity_coin: float, mmr: float, fee_rate: float = 0.0) -> float:
    """Expresión cerrada del ejemplo en moneda del artículo, una sola pata larga.

    65 000 × (1 + 0,4 % + 0) / (0,1 + 1) ≈ 59 327,27.
    No es la misma cifra que aire = mantenimiento con el PnL oficial.
    """
    return entry * (1.0 + mmr + fee_rate) / (equity_coin + 1.0)


def _riesgo(account: MexcAccount) -> MexcRisk:
    vistas: list[PositionView] = []
    for pos in account.positions:
        mm = calculateMaintenanceMargin(pos)
        upl = _upl(pos)
        cara_entrada = _nocional_entrada(pos)
        peaje = cara_entrada * account.liquidation_fee_rate
        if pos.mode == "isolated":
            margen = cara_entrada / pos.leverage + pos.extra_margin
            aire = margen + upl
            llenado, vacia = _llenado(mm + peaje, aire)
            precio = _liq_aislada(pos, peaje)
        else:
            margen = cara_entrada / pos.leverage
            llenado = None
            vacia = False
            precio = None
        vistas.append(
            PositionView(
                symbol=pos.symbol,
                settle=pos.settle.upper(),
                mode=pos.mode,
                side=pos.side,
                tier_mmr=_tasa(pos),
                maintenance_margin=mm,
                position_margin=margen,
                unrealized_pnl=upl,
                liquidation_fee=peaje,
                mm_rate=llenado,
                liquidation_price=precio,
                liquidated=vacia,
            )
        )

    bolsas: list[PurseView] = []
    settles = sorted({p.settle.upper() for p in account.positions} | {k.upper() for k in account.wallets})
    for settle in settles:
        cruzadas = [p for p in account.positions if p.mode == "cross" and p.settle.upper() == settle]
        if not cruzadas and settle.upper() not in {k.upper() for k in account.wallets}:
            continue
        aislado = sum(
            _nocional_entrada(p) / p.leverage + p.extra_margin
            for p in account.positions
            if p.mode == "isolated" and p.settle.upper() == settle
        )
        ordenes = 0.0
        if account.order_margin:
            ordenes = float(account.order_margin.get(settle, account.order_margin.get(settle.upper(), 0.0)) or 0.0)
        upl = sum(_upl(p) for p in cruzadas)
        mm = sum(calculateMaintenanceMargin(p) for p in cruzadas)
        peaje = sum(_nocional_entrada(p) * account.liquidation_fee_rate for p in cruzadas)
        equity = float(account.wallets.get(settle, account.wallets.get(settle.upper(), 0.0))) - aislado - ordenes + upl
        llenado, vacia = _llenado(mm + peaje, equity)
        if not cruzadas:
            vacia = False
            llenado = 0.0
        bolsas.append(PurseView(settle, equity, mm + peaje, llenado, vacia))

    alguna_aislada = any(v.liquidated for v in vistas if v.mode == "isolated")
    alguna_bolsa = any(b.liquidated for b in bolsas)
    return MexcRisk(tuple(bolsas), tuple(vistas), alguna_aislada or alguna_bolsa)


def _liq_aislada(position: MexcPosition, peaje: float | None = None) -> float | None:
    cara = position.contracts * position.contract_size
    if cara <= 0 or position.entry <= 0 or position.leverage <= 0:
        raise ValueError("contrato, entrada y apalancamiento tienen que ser positivos")
    mm = calculateMaintenanceMargin(position)
    if position.kind == "linear":
        nocional = position.entry * cara
        margen = nocional / position.leverage + position.extra_margin
        fee = nocional * 0.0 if peaje is None else peaje
        if position.side == "long":
            return (mm + fee - margen + nocional) / cara
        return (nocional - mm - fee + margen) / cara
    # Inverso: aire = saldo de la pata. Sin bolsa alrededor, el margen aislado
    # es la cara en moneda / apalancamiento, más el margen puesto a mano.
    moneda = cara / position.entry
    margen = moneda / position.leverage + position.extra_margin
    fee = mm * 0.0 if peaje is None else peaje
    return _liq_inversa(position.side, position.entry, moneda, margen, mm, fee)


def _liq_inversa(side: Lado, entry: float, moneda: float, margen: float, mm: float, fee: float) -> float | None:
    """Sale de aire = margen + PnL oficial ≤ mantenimiento + peaje."""
    necesidad = mm + fee
    if side == "long":
        # margen + moneda - moneda*entry/mark = necesidad
        # moneda*entry/mark = margen + moneda - necesidad
        den = margen + moneda - necesidad
        if den <= 0:
            return None
        return (moneda * entry) / den
    den = moneda - margen + necesidad
    if den <= 0:
        return None
    return (moneda * entry) / den


def _precio_cerrado(account: MexcAccount, symbol: str, way: str) -> LiquidationFind | None:
    patas = [p for p in account.positions if p.symbol == symbol]
    if not patas:
        return None
    if any(p.mode == "isolated" for p in patas):
        if len(patas) != 1 or patas[0].mode != "isolated":
            return None
        precio = _liq_aislada(patas[0], _nocional_entrada(patas[0]) * account.liquidation_fee_rate)
        if precio is None or precio <= 0:
            return LiquidationFind(symbol, way, None, None, False)  # type: ignore[arg-type]
        fair = patas[0].fair
        frac = abs(precio - fair) / fair if fair else None
        return LiquidationFind(symbol, way, precio, frac, True)  # type: ignore[arg-type]
    if any(p.kind != "linear" for p in patas):
        return None
    otras = [p for p in account.positions if p.symbol != symbol and p.mode == "cross" and p.settle == patas[0].settle]
    if otras:
        return None
    settle = patas[0].settle
    largos = [p for p in patas if p.side == "long"]
    cortos = [p for p in patas if p.side == "short"]
    cara_l = sum(p.contracts * p.contract_size for p in largos)
    cara_s = sum(p.contracts * p.contract_size for p in cortos)
    den = cara_s - cara_l
    if abs(den) < 1e-15:
        return None
    el = _entrada_media(largos)
    es = _entrada_media(cortos)
    mm = sum(calculateMaintenanceMargin(p) for p in patas)
    peaje = sum(_nocional_entrada(p) * account.liquidation_fee_rate for p in patas)
    aislado = sum(
        _nocional_entrada(p) / p.leverage + p.extra_margin
        for p in account.positions
        if p.mode == "isolated" and p.settle == settle
    )
    ordenes = 0.0
    if account.order_margin:
        ordenes = float(account.order_margin.get(settle, 0.0) or 0.0)
    bolsa = float(account.wallets.get(settle, 0.0)) - aislado - ordenes
    # Sección 6.2, más el peaje que el ejemplo deja en cero.
    precio = (es * cara_s - el * cara_l - (mm + peaje) + bolsa) / den
    if precio <= 0:
        return LiquidationFind(symbol, way, None, None, False)  # type: ignore[arg-type]
    fair = patas[0].fair
    frac = abs(precio - fair) / fair if fair else None
    return LiquidationFind(symbol, way, precio, frac, True)  # type: ignore[arg-type]


def _entrada_media(patas: list[MexcPosition]) -> float:
    cara = sum(p.contracts * p.contract_size for p in patas)
    if cara <= 0:
        return 0.0
    return sum(p.entry * p.contracts * p.contract_size for p in patas) / cara


def _upl(pos: MexcPosition) -> float:
    cara = pos.contracts * pos.contract_size
    if pos.kind == "linear":
        if pos.side == "long":
            return (pos.fair - pos.entry) * cara
        return (pos.entry - pos.fair) * cara
    if pos.side == "long":
        return (1.0 / pos.entry - 1.0 / pos.fair) * cara
    return (1.0 / pos.fair - 1.0 / pos.entry) * cara


def _nocional_entrada(pos: MexcPosition) -> float:
    cara = pos.contracts * pos.contract_size
    if pos.kind == "linear":
        return pos.entry * cara
    return cara / pos.entry


def _tasa(pos: MexcPosition) -> float:
    if pos.mmr is not None:
        return float(pos.mmr)
    if not pos.tiers:
        raise ValueError(f"{pos.symbol} no tiene tasa ni tramos")
    elegido = _tramo(pos.contracts, pos.tiers)
    return elegido.mmr


def _tramo(contracts: float, tiers: tuple[Tier, ...]) -> Tier:
    ordered = tuple(sorted(tiers, key=lambda t: t.max_vol))
    for tier in ordered:
        if contracts <= tier.max_vol + 1e-9:
            return tier
    return ordered[-1]


def _llenado(necesidad: float, aire: float) -> tuple[float | None, bool]:
    if aire <= 1e-12:
        return None, necesidad > 0
    rate = necesidad / aire
    return rate, rate >= 1.0 - 1e-9


def _bolsa_vacia(risk: MexcRisk, settle: str) -> bool:
    if any(v.liquidated and v.settle == settle.upper() for v in risk.positions if v.mode == "isolated"):
        return True
    return any(b.liquidated and b.settle == settle.upper() for b in risk.purses)


def _al_mover(account: MexcAccount, symbol: str, fair: float) -> MexcRisk:
    nuevas = tuple(replace(p, fair=fair) if p.symbol == symbol else p for p in account.positions)
    return _riesgo(replace(account, positions=nuevas))


def _lado_busca(pos: MexcPosition) -> str:
    return "down" if pos.side == "long" else "up"


def _cuenta_desde(positions: list[MexcPosition] | tuple[MexcPosition, ...], walletBalance: float | dict[str, float]) -> MexcAccount:
    if isinstance(walletBalance, dict):
        wallets = {k.upper(): float(v) for k, v in walletBalance.items()}
    else:
        wallets = {"USDT": float(walletBalance)}
    return MexcAccount(wallets=wallets, positions=tuple(positions))
