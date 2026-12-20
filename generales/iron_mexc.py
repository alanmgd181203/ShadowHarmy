"""Iron vivo sobre MEXC. La legión nace cuando la caza abre monedas.

Usa la Iron de la casa de papel. El capitán le pasa el frente.
Las manos no disparan mientras sigan cerradas.
"""
from __future__ import annotations

import asyncio
from typing import Any

import core.config as config
from core import lienzo_marcas


class IronMexc:
    def __init__(self, tank, bellion, bridge=None, capitan=None):
        self.tank = tank
        self.bel = bellion
        self.bridge = bridge
        self.capitan = capitan

    def legion(self, santo: str, lado: str = "LONG"):
        frente = None
        if self.capitan is not None:
            frente = (getattr(self.capitan, "vivos", None) or {}).get(str(santo or "").upper())
        if frente is None:
            return None
        if str(lado or "").upper() == "SHORT":
            return frente.legion_corto
        return frente.legion_largo

    def nacio(self, santo: str, lado: str = "LONG") -> bool:
        legion = self.legion(santo, lado)
        return bool(legion is not None and getattr(legion, "nacio", False))

    async def vigilar(self) -> None:
        """Publica la legión que el capitán ya hizo nacer. No manda órdenes."""
        while True:
            manos = bool(getattr(config, "MEXC_MANOS", False))
            vivos = getattr(self.capitan, "vivos", None) or {}
            for santo, frente in list(vivos.items()):
                legion = None
                if frente.legion_largo is not None and frente.legion_largo.nacio:
                    legion = frente.legion_largo
                elif frente.legion_corto is not None and frente.legion_corto.nacio:
                    legion = frente.legion_corto
                if legion is None:
                    continue
                lienzo_marcas.publicar_santo("iron", santo, lienzo_marcas.foto_iron(legion), [])
                if self.bel and not manos and getattr(legion, "toques", 0):
                    await self.bel.anotar("IRON", "TOQUE_MEXC", f"{santo} manos=no")
            await asyncio.sleep(1.0)
