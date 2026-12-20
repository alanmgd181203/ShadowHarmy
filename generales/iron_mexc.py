"""Iron vivo sobre MEXC. Usa la legión de la casa de papel. No reescribe su oficio.

En este paso mira el precio lineal de MEXC. Las manos no disparan.
"""
from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from typing import Any

import time

import core.config as config
from core import lienzo_marcas
from core import mexc_subranking

_IRON = None


def _legion_cls():
    global _IRON
    if _IRON is not None:
        return _IRON
    raiz = Path(__file__).resolve().parents[1] / "calculadora de papel"
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    ruta = raiz / "casa" / "iron.py"
    spec = importlib.util.spec_from_file_location("casa_iron_papel", ruta)
    if spec is None or spec.loader is None:
        raise RuntimeError("No está la Iron de la casa de papel")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    _IRON = mod.LegionIron
    return _IRON


class IronMexc:
    def __init__(self, tank, bellion, bridge=None):
        self.tank = tank
        self.bel = bellion
        self.bridge = bridge
        self.legiones: dict[str, Any] = {}

    def _precio(self, santo: str) -> float:
        precios = getattr(self.tank, "precios", None) or {}
        try:
            return float(precios.get(f"{santo}USDT_LINEAL") or 0)
        except (TypeError, ValueError):
            return 0.0

    def legion(self, santo: str, lado: str = "LONG"):
        clave = f"{santo}:{lado}"
        if clave not in self.legiones:
            self.legiones[clave] = _legion_cls()(lado=lado)
        return self.legiones[clave]

    async def vigilar(self) -> None:
        """Mira precios de MEXC. No manda órdenes mientras las manos estén apagadas."""
        while True:
            manos = bool(getattr(config, "MEXC_MANOS", False))
            for row in mexc_subranking.cargar().get("santos") or []:
                santo = str((row or {}).get("santo") or "").upper()
                px = self._precio(santo)
                if not santo or px <= 0:
                    continue
                foto_lado = None
                hechos_lienzo = []
                for lado in ("LONG", "SHORT"):
                    legion = self.legion(santo, lado)
                    if not getattr(legion, "nacio", False):
                        continue
                    hechos = legion.ver_vela(px, px)
                    foto_lado = lienzo_marcas.foto_iron(legion)
                    ahora = int(time.time() * 1000)
                    for hecho in hechos or []:
                        if isinstance(hecho, dict):
                            hechos_lienzo.append({
                                "t": int(hecho.get("t") or ahora),
                                "quien": "iron",
                                "que": str(hecho.get("que") or hecho.get("tipo") or "toque"),
                                "precio": hecho.get("precio") or px,
                                "lado": lado,
                            })
                        else:
                            hechos_lienzo.append({
                                "t": ahora,
                                "quien": "iron",
                                "que": "toque",
                                "precio": px,
                                "lado": lado,
                            })
                    if hechos and self.bel:
                        await self.bel.anotar(
                            "IRON", "TOQUE_MEXC",
                            f"{santo} {lado} toques {len(hechos)} manos={'si' if manos else 'no'}",
                        )
                if foto_lado:
                    lienzo_marcas.publicar_santo("iron", santo, foto_lado, hechos_lienzo)
            await asyncio.sleep(1.0)
