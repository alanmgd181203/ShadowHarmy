"""Alto del ejército. Al apagar, los generales dejan de caminar y el sello no se reescribe."""
from __future__ import annotations

_pedido = False


def pedir() -> None:
    global _pedido
    _pedido = True


def pedido() -> bool:
    return _pedido
