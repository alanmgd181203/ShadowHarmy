"""Igris de papel en MEXC. El inverso no se mezcla con el lineal.

Usa la clase de la casa de papel y no la abre.
"""
from __future__ import annotations

import sys
from pathlib import Path

NOTA_MEXC = "En MEXC el inverso no bebe del mismo aire que el lineal, así que Igris no se mezcla."


def _igris_papel():
    raiz = Path(__file__).resolve().parents[1] / "calculadora de papel"
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    from casa.igris import Igris
    return Igris


class IgrisMexc:
    def __init__(self):
        self.de_baja = True
        self.casa = "MEXC"
        self.nota = NOTA_MEXC
        self.clase = _igris_papel()
        self.oficio = None

    def abrir(self) -> None:
        raise RuntimeError(self.nota)

    def camina(self) -> bool:
        return False

    async def vigilar(self) -> None:
        import asyncio
        from core import lienzo_marcas

        lienzo_marcas.publicar_igris({
            "vivo": False,
            "texto": self.nota,
            "clase": "papel",
        })
        while True:
            await asyncio.sleep(3600)
