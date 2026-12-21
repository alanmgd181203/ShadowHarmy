"""Elige la casa. Esta caza mira solo MEXC."""
from __future__ import annotations

import core.config as config


def casa_activa() -> str:
    return str(getattr(config, "CASA_OPERACION", "MEXC") or "MEXC").upper()


def abrir_puente(tank, tusk, bellion):
    if casa_activa() == "MEXC":
        from core.mexc_bridge import MexcBridge
        llave = getattr(config, "MEXC_API_KEY", None) or ""
        secreto = getattr(config, "MEXC_API_SECRET", None) or ""
        if not llave or not secreto:
            raise RuntimeError("Faltan MEXC_API_KEY o MEXC_API_SECRET en el sobre")
        return MexcBridge(tank, tusk, bellion, llave, secreto)
    from core.bridge import BybitBridge
    return BybitBridge(tank, tusk, bellion, getattr(config, "API_KEY", None), getattr(config, "API_SECRET", None))
