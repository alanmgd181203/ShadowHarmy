"""Caso semilla del plano.

Un Santo, un dólar cada uno por ciento, treinta órdenes, caída recta del
treinta por ciento, diez dólares de aire, sin escudo y sin préstamo.
La herida de precio tiene que quedar cerca de cinco dólares.
"""

from __future__ import annotations

from casa.tipos import AccountState, Collateral, Position


def escalera_larga(
    *,
    asset: str = "LTC",
    aire: float = 10.0,
    orden_usd: float = 1.0,
    paso: float = 0.01,
    ordenes: int = 30,
    precio_inicial: float = 100.0,
) -> AccountState:
    """Compras de ``orden_usd`` cada ``paso``, y el mark ya en el fondo.

    La orden 0 entra en el precio inicial. La última entra un paso antes
    del mark. Treinta órdenes y un treinta por ciento dejan el mark en 70
    si se partió de 100.
    """
    if ordenes < 1 or paso <= 0 or orden_usd <= 0 or precio_inicial <= 0:
        raise ValueError("la escalera pide órdenes, paso y precios positivos")
    posiciones: list[Position] = []
    for i in range(ordenes):
        entrada = precio_inicial * (1.0 - paso * i)
        if entrada <= 0:
            raise ValueError("el precio de la orden se fue a cero")
        posiciones.append(
            Position(
                asset=asset.upper(),
                kind="linear",
                side="long",
                qty=orden_usd / entrada,
                entry=entrada,
            )
        )
    caida = paso * ordenes
    mark = precio_inicial * (1.0 - caida)
    if mark <= 0:
        raise ValueError("la caída se llevó el precio")
    return AccountState(
        collateral=(Collateral("USDT", aire, 1.0),),
        positions=tuple(posiciones),
        prices={"USDT": 1.0, asset.upper(): mark},
    )
