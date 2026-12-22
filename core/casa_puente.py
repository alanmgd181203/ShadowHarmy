"""Elige la casa. Esta caza mira solo OKX."""
from __future__ import annotations

import core.config as config


def casa_activa() -> str:
    return str(getattr(config, "CASA_OPERACION", "OKX") or "OKX").upper()


def abrir_puente(tank, tusk, bellion):
    if casa_activa() == "OKX":
        from core.okx_bridge import OkxBridge
        llave = getattr(config, "OKX_API_KEY", None) or ""
        secreto = getattr(config, "OKX_API_SECRET", None) or ""
        frase = getattr(config, "OKX_API_PASSPHRASE", None) or ""
        if not llave or not secreto or not frase:
            raise RuntimeError("Faltan la llave, el secreto o la frase de OKX en el sobre")
        return OkxBridge(tank, tusk, bellion, llave, secreto)
    raise RuntimeError("Esta caza solo opera en OKX")
