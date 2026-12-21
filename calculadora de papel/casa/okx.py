"""Aire de OKX, margen de varias monedas, cruzado.

Fuentes, no inventadas. Revisión pública del 27 de agosto de 2026:

- «Multi-currency margin mode: cross margin trading».
  Aire ajustado = suma del aire de cada moneda ya descontado, en dólares,
  menos lo congelado del aislado y el peaje estimado de órdenes abiertas.
  Razón = aire ajustado / (mantenimiento + peaje de liquidación).
  Se vacía cuando esa razón baja a 1 (100 %) o menos.
  En esta casa, más alto es más colchón. No es el llenado de Bybit.
- «Futures PnL calculation rules», margen de varias monedas.
  Lineal, largo: cara × contratos × multiplicador × (justo − entrada).
  Inverso, largo: cara × contratos × multiplicador × (1/entrada − 1/justo).
  El corto va al revés. El mantenimiento lineal es esa cara × tasa × justo.
  El inverso divide entre el justo.
- El peaje de liquidación, en la ficha de liquidación, es el valor de la
  posición × la tasa taker. Aquí nace en cero. La pantalla puede subirlo.
  No se inventa un 0,05 %.

El descuento solo pisa aire positivo, por tramos, como el ejemplo de
100 BTC. El aire negativo cuenta entero: es deuda, no colateral.

El spot con préstamo y el aislado de verdad no se miden. El congelado
aislado es un número que se resta, como en el ejemplo de 400 000.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal


Lado = Literal["long", "short"]
Clase = Literal["linear", "inverse"]


@dataclass(frozen=True)
class Tramo:
    """Tope del tramo, en cantidad de esa moneda, y la tasa que se reconoce."""

    hasta: float
    tasa: float


@dataclass(frozen=True)
class Moneda:
    asset: str
    balance: float
    usd: float = 1.0
    tiers: tuple[Tramo, ...] = ()


@dataclass(frozen=True)
class Pata:
    """``qty`` es cara × contratos × multiplicador.

    En lineal es cantidad de moneda. En inverso es la cara en dólares.
    """

    symbol: str
    settle: str
    kind: Clase
    side: Lado
    qty: float
    entry: float
    mark: float
    mmr: float


@dataclass(frozen=True)
class Cuenta:
    monedas: tuple[Moneda, ...]
    patas: tuple[Pata, ...]
    congelado_aislado_usd: float = 0.0
    peaje_ordenes_usd: float = 0.0
    taker: float = 0.0


@dataclass(frozen=True)
class Riesgo:
    adjusted: float
    upl_usd: float
    maintenance: float
    liquidation_fee: float
    ratio: float | None
    liquidated: bool


@dataclass(frozen=True)
class Borde:
    symbol: str
    price: float | None
    ratio: float | None
    liquidated: bool
    already: bool = False


def descontar(cantidad: float, tiers: tuple[Tramo, ...]) -> float:
    """Cantidad de moneda que el colateral reconoce. La deuda no se recorta."""
    if cantidad <= 0 or not tiers:
        return cantidad
    ordered = tuple(sorted(tiers, key=lambda t: t.hasta))
    resto = cantidad
    previo = 0.0
    reconocido = 0.0
    for tramo in ordered:
        if tramo.hasta <= previo:
            continue
        toma = min(resto, tramo.hasta - previo)
        reconocido += toma * tramo.tasa
        resto -= toma
        previo = tramo.hasta
        if resto <= 1e-12:
            return reconocido
    reconocido += resto * ordered[-1].tasa
    return reconocido


def pnl(pata: Pata) -> float:
    """PnL en la moneda de liquidación. Justo, no último trato."""
    if pata.qty < 0 or pata.entry <= 0 or pata.mark <= 0:
        raise ValueError("cantidad, entrada y justo tienen que ser válidos")
    if pata.kind == "linear":
        salto = pata.mark - pata.entry
        return pata.qty * salto if pata.side == "long" else pata.qty * -salto
    salto = (1.0 / pata.entry) - (1.0 / pata.mark)
    return pata.qty * salto if pata.side == "long" else pata.qty * -salto


def valor_usd(pata: Pata, usd_settle: float) -> float:
    """Valor de la posición en dólares, como lo escribe el artículo."""
    if pata.kind == "linear":
        return pata.qty * pata.mark * usd_settle
    return pata.qty


def mantenimiento_usd(pata: Pata, usd_settle: float) -> float:
    if pata.kind == "linear":
        return pata.qty * pata.mmr * pata.mark * usd_settle
    return (pata.qty * pata.mmr / pata.mark) * usd_settle


def riesgo(cuenta: Cuenta) -> Riesgo:
    precios = {m.asset.upper(): m.usd for m in cuenta.monedas}
    upl_por: dict[str, float] = {}
    upl_usd = 0.0
    mm = 0.0
    peaje = 0.0
    for pata in cuenta.patas:
        settle = pata.settle.upper()
        if settle not in precios and settle != "USD":
            raise KeyError(settle)
        usd = 1.0 if settle == "USD" else precios[settle]
        herida = pnl(pata)
        upl_por[settle] = upl_por.get(settle, 0.0) + herida
        upl_usd += herida * usd
        mm += mantenimiento_usd(pata, usd)
        peaje += valor_usd(pata, usd) * cuenta.taker

    ajustado = 0.0
    for moneda in cuenta.monedas:
        clave = moneda.asset.upper()
        equity = moneda.balance + upl_por.get(clave, 0.0)
        ajustado += descontar(equity, moneda.tiers) * moneda.usd
    ajustado -= cuenta.congelado_aislado_usd + cuenta.peaje_ordenes_usd
    necesidad = mm + peaje
    razon, vacia = _razon(ajustado, necesidad)
    return Riesgo(ajustado, upl_usd, mm, peaje, razon, vacia)


def borde(cuenta: Cuenta, symbol: str, direction: str = "down") -> Borde:
    """Mueve el justo de un símbolo hasta que la razón baja a 1."""
    way = direction.strip().lower()
    if way not in ("down", "up"):
        raise ValueError("direction debe ser down o up")
    patas = [p for p in cuenta.patas if p.symbol.upper() == symbol.upper()]
    if not patas:
        raise KeyError(symbol)
    ahora = riesgo(cuenta)
    if ahora.liquidated:
        return Borde(symbol.upper(), patas[0].mark, ahora.ratio, True, already=True)
    fair0 = patas[0].mark
    sign = -1.0 if way == "down" else 1.0
    hi = 0.999 if way == "down" else 19.0
    if not _al(cuenta, symbol, max(fair0 * (1.0 + sign * hi), 1e-8)).liquidated:
        return Borde(symbol.upper(), None, ahora.ratio, False)
    lo = 0.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        got = _al(cuenta, symbol, max(fair0 * (1.0 + sign * mid), 1e-8))
        if got.liquidated:
            hi = mid
        else:
            lo = mid
    precio = max(fair0 * (1.0 + sign * hi), 1e-8)
    final = _al(cuenta, symbol, precio)
    return Borde(symbol.upper(), precio, final.ratio, True)


def escalera(
    *,
    asset: str = "LTC",
    aire: float = 10.0,
    orden_usd: float = 1.0,
    paso: float = 0.01,
    ordenes: int = 30,
    precio_inicial: float = 100.0,
    mmr: float = 0.005,
) -> Cuenta:
    """La misma escalera de la semilla, medida con las fórmulas de OKX."""
    if ordenes < 1 or paso <= 0 or orden_usd <= 0 or precio_inicial <= 0 or mmr < 0:
        raise ValueError("la escalera pide números positivos")
    patas: list[Pata] = []
    for i in range(ordenes):
        entrada = precio_inicial * (1.0 - paso * i)
        if entrada <= 0:
            raise ValueError("el precio de la orden se fue a cero")
        patas.append(
            Pata(
                symbol=asset.upper(),
                settle="USDT",
                kind="linear",
                side="long",
                qty=orden_usd / entrada,
                entry=entrada,
                mark=precio_inicial * (1.0 - paso * ordenes),
                mmr=mmr,
            )
        )
    if patas[0].mark <= 0:
        raise ValueError("la caída se llevó el precio")
    return Cuenta(
        monedas=(Moneda("USDT", aire, 1.0, (Tramo(float("inf"), 1.0),)),),
        patas=tuple(patas),
    )


def _razon(aire: float, necesidad: float) -> tuple[float | None, bool]:
    if necesidad <= 1e-12:
        return None, aire <= 0
    razon = aire / necesidad
    return razon, razon <= 1.0 + 1e-9


def _al(cuenta: Cuenta, symbol: str, mark: float) -> Riesgo:
    nuevas = tuple(
        replace(p, mark=mark) if p.symbol.upper() == symbol.upper() else p
        for p in cuenta.patas
    )
    return riesgo(replace(cuenta, patas=nuevas))
