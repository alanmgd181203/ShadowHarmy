"""Tusk de MEXC para el ejército de la casa de papel.

Guarda el dinero de la cuenta de futuros de MEXC: el total, lo disponible,
el margen de las posiciones y lo flotante. No manda órdenes, no reconcilia
posiciones con Bybit y no lleva el manto anterior de Igris.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any


RUTA = Path(__file__).resolve().parents[1] / "data" / "tusk_mexc.json"


class TuskMexc:
    def __init__(self, bellion=None):
        self.bel = bellion
        self.casa = "MEXC"
        self.pesos: dict[str, dict[str, float]] = {}
        self.masa_bruta = 0.0
        self.masa_bruta_real = 0.0
        self.margen_ocupado = 0.0
        self.disponible_uta_usd = 0.0
        self.masa_autorizada = 0.0
        self.flotante = 0.0
        self.margen_posiciones = 0.0
        self.posiciones: list[dict[str, Any]] = []
        self.reservas_activas: dict[str, Any] = {}
        self.masa_reservada_ltc = 0.0
        self.total_ciclos_consumados = 0
        self.total_maintenance_margin_usd = None
        self.account_mm_rate = None
        self.leido = False
        self.actualizado = 0.0

    async def actualizar_nav_real(
        self,
        balance_total: float,
        margen_real: float,
        *,
        total_maintenance_margin: float | None = None,
        account_mm_rate: float | None = None,
        disponible_uta: float | None = None,
        wallet_account: dict | None = None,
        posiciones: list | None = None,
    ):
        """Recibe el dinero que el puente leyó en la cuenta de MEXC."""
        self.masa_bruta = float(balance_total or 0)
        self.masa_bruta_real = self.masa_bruta
        self.margen_ocupado = float(margen_real or 0)
        if disponible_uta is not None:
            self.disponible_uta_usd = float(disponible_uta)
            self.masa_autorizada = self.disponible_uta_usd
        cuenta = wallet_account if isinstance(wallet_account, dict) else {}
        if cuenta.get("unrealized") is not None:
            self.flotante = float(cuenta.get("unrealized") or 0)
        if cuenta.get("positionMargin") is not None:
            self.margen_posiciones = float(cuenta.get("positionMargin") or 0)
        if posiciones is not None:
            self.posiciones = [dict(p) for p in posiciones if isinstance(p, dict)]
            if cuenta.get("unrealized") is None:
                self.flotante = sum(
                    float(p.get("unrealised") or p.get("unrealized") or 0) for p in self.posiciones
                )
        if total_maintenance_margin is not None:
            self.total_maintenance_margin_usd = total_maintenance_margin
        if account_mm_rate is not None:
            self.account_mm_rate = account_mm_rate
        self.leido = True
        self.actualizado = time.time()
        self.guardar()

    def foto(self) -> dict[str, Any]:
        return {
            "casa": "MEXC",
            "leido": self.leido,
            "actualizado": self.actualizado,
            "equity": self.masa_bruta_real,
            "disponible": self.disponible_uta_usd,
            "margen_posiciones": self.margen_posiciones,
            "margen_ocupado_pct": self.margen_ocupado,
            "flotante": self.flotante,
            "posiciones": len(self.posiciones),
        }

    def guardar(self) -> None:
        try:
            RUTA.parent.mkdir(parents=True, exist_ok=True)
            tmp = RUTA.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.foto(), ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, RUTA)
        except OSError:
            pass

    async def latido_persistencia(self, _lista=None):
        while True:
            if self.leido:
                self.guardar()
            await asyncio.sleep(30)

    async def hilo_reconciliacion(self, bridge=None):
        """Tusk de MEXC no corrige posiciones. El dinero llega por el puente de MEXC."""
        while True:
            await asyncio.sleep(3600)

    async def actualizar_precios(self, *_precios):
        return None

    def export_for_bellion(self) -> dict[str, Any]:
        return {"boveda": self.foto()}

    def restaurar_desde_bellion(self, _boveda=None) -> None:
        return None

    def snapshot_telemetria_posiciones(self) -> list:
        return list(self.posiciones)

    def snapshot_tesoreria(self) -> dict[str, Any]:
        return self.foto()
