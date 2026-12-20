"""Al encender, Beru lee el dinero de MEXC y despierta los primeros del subranking que caben.

Cada santo lleva el frente de papel: Cazador, viaje, Reloj e Iron.
No usa el Beru de rango. No manda órdenes mientras las manos estén cerradas.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import core.config as config
from core import lienzo_marcas
from core import mexc_api
from core import mexc_subranking
from core import papel_vivo


def ranking() -> list[dict[str, Any]]:
    return [
        row for row in (mexc_subranking.cargar().get("santos") or [])
        if isinstance(row, dict) and row.get("santo") and row.get("margen") is not None
    ]


def cuantos_caben(dinero: float) -> int:
    restante = max(0.0, float(dinero or 0))
    n = 0
    for row in ranking():
        if not row.get("contrato"):
            continue
        costo = float(row.get("margen") or 0)
        if costo <= 0 or restante + 1e-9 < costo:
            break
        restante -= costo
        n += 1
    return n


def dinero_cuenta() -> float:
    usdt = mexc_api.activo_usdt(config.MEXC_API_KEY or "", config.MEXC_API_SECRET or "")
    return float(usdt.get("equity") or 0)


class CapitanBeruMexc:
    def __init__(self, tusk, bellion, tank, bridge):
        self.tusk = tusk
        self.bel = bellion
        self.tank = tank
        self.bridge = bridge
        self.vivos: dict[str, Any] = {}
        self.bolsa = {"aire": 0.0}
        self._pulso: dict[str, dict[str, float]] = {}

    def _frente_de(self, santo: str) -> str:
        fila = mexc_subranking.fila_de(santo)
        if fila and fila.get("frente"):
            return str(fila["frente"])
        return mexc_api.frente_lineal(santo)

    def _precio(self, santo: str) -> float:
        frente = self._frente_de(santo)
        if hasattr(self.tank, "precio_de"):
            return float(self.tank.precio_de(frente) or 0)
        return 0.0

    def _publicar(self, santo: str, frente: Any, hechos: list[dict[str, Any]] | None = None) -> None:
        foto = papel_vivo.foto_frente(frente)
        lienzo_marcas.publicar_santo("beru", santo, foto, hechos or [])
        legion = None
        if frente.legion_largo is not None and frente.legion_largo.nacio:
            legion = frente.legion_largo
        elif frente.legion_corto is not None and frente.legion_corto.nacio:
            legion = frente.legion_corto
        lienzo_marcas.publicar_santo("iron", santo, lienzo_marcas.foto_iron(legion), [
            h for h in (hechos or []) if h.get("quien") == "iron"
        ])

    def despertar_santo(self, santo: str, px: float) -> Any | None:
        nombre = str(santo or "").upper()
        if not nombre or nombre in self.vivos or px <= 0:
            return None
        frente = papel_vivo.nacer_frente(nombre, px)
        self.vivos[nombre] = frente
        self._pulso[nombre] = {"lo": px, "hi": px, "cl": px}
        self._publicar(nombre, frente, [{"t": int(time.time() * 1000), "quien": "beru", "que": "wake", "precio": px}])
        return frente

    def caminar_santo(self, santo: str, px: float) -> list[dict[str, Any]]:
        nombre = str(santo or "").upper()
        frente = self.vivos.get(nombre)
        if frente is None or px <= 0:
            return []
        pulso = self._pulso.setdefault(nombre, {"lo": px, "hi": px, "cl": px})
        pulso["lo"] = min(float(pulso.get("lo") or px), px)
        pulso["hi"] = max(float(pulso.get("hi") or px), px)
        pulso["cl"] = px
        manos = bool(getattr(config, "MEXC_MANOS", False))
        hechos = papel_vivo.caminar_pulso(
            frente, pulso["lo"], pulso["hi"], pulso["cl"], int(time.time() * 1000), self.bolsa, manos=manos,
        )
        if not manos:
            for hecho in hechos:
                if hecho.get("que") not in ("espera", "wake"):
                    hecho["manos"] = "cerradas"
        self._pulso[nombre] = {"lo": px, "hi": px, "cl": px}
        self._publicar(nombre, frente, hechos)
        return hechos

    async def _despertar(self, row: dict[str, Any]) -> bool:
        santo = str(row.get("santo") or "").upper()
        if not santo or santo in self.vivos:
            return False
        if not row.get("contrato"):
            return False
        px = self._precio(santo)
        if px <= 0:
            return False
        self.despertar_santo(santo, px)
        if self.bel:
            await self.bel.anotar("BERU", "WAKE_MEXC", f"{santo} margen {float(row.get('margen') or 0):.2f}")
        return True

    async def vigilar(self) -> None:
        while True:
            try:
                dinero = await asyncio.to_thread(dinero_cuenta)
            except Exception as exc:
                if self.bel:
                    await self.bel.anotar("BERU", "CUPO_CIEGO", str(exc)[:160])
                await asyncio.sleep(5)
                continue
            self.bolsa["aire"] = float(dinero or 0)
            cabe = cuantos_caben(dinero)
            con_contrato = [row for row in ranking() if row.get("contrato")]
            pendientes = [
                row for row in con_contrato[:cabe]
                if str(row.get("santo") or "").upper() not in self.vivos
                and self._precio(str(row.get("santo") or "")) > 0
            ]
            if pendientes:
                hechos = await asyncio.gather(*(self._despertar(row) for row in pendientes))
                n = sum(1 for ok in hechos if ok)
                if n and self.bel:
                    await self.bel.anotar("BERU", "CUPO", f"despertaron {n} · vivos {len(self.vivos)} · caben {cabe}")
            manos = bool(getattr(config, "MEXC_MANOS", False))
            for santo in list(self.vivos):
                px = self._precio(santo)
                if px <= 0:
                    continue
                hechos = self.caminar_santo(santo, px)
                if hechos and self.bel and not manos:
                    await self.bel.anotar("BERU", "PAPEL", f"{santo} hechos {len(hechos)} manos=no")
            await asyncio.sleep(1.0)
