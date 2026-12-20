"""Igris en MEXC queda de baja.

El inverso no bebe del aire lineal. Este cable no lo abre y no mira Bybit.
"""
from __future__ import annotations


class IgrisDeBaja:
    def __init__(self):
        self.de_baja = True
        self.casa = "MEXC"

    def abrir(self) -> None:
        raise RuntimeError("Igris sigue de baja en MEXC: el inverso no bebe del aire lineal")

    async def vigilar(self) -> None:
        import asyncio
        from core import lienzo_marcas

        lienzo_marcas.publicar_igris({
            "vivo": False,
            "texto": "Igris de baja en MEXC: el inverso no bebe del aire lineal",
        })
        while True:
            await asyncio.sleep(3600)
