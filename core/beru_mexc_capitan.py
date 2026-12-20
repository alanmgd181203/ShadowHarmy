"""Al encender, Beru lee el dinero de MEXC y despierta los primeros del ranking que caben.

Si la cuenta crece por ganancia o depósito, despierta al siguiente.
No manda órdenes.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import core.config as config
from core import lienzo_marcas
from core import mexc_api
from core import mexc_subranking


def ranking() -> list[dict[str, Any]]:
    return [
        row for row in (mexc_subranking.cargar().get("santos") or [])
        if isinstance(row, dict) and row.get("santo") and row.get("margen") is not None
    ]


def cuantos_caben(dinero: float) -> int:
    restante = max(0.0, float(dinero or 0))
    n = 0
    for row in ranking():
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
        self._pulsos: dict[str, asyncio.Task] = {}

    def _precio(self, santo: str) -> float:
        precios = getattr(self.tank, "precios", None) or {}
        try:
            return float(precios.get(f"{santo}USDT_LINEAL") or 0)
        except (TypeError, ValueError):
            return 0.0

    def _publicar(self, santo: str, general: Any, evento: dict[str, Any] | None = None) -> None:
        snap = general.snapshot() if hasattr(general, "snapshot") else {}
        foto = lienzo_marcas.foto_beru(snap)
        hechos = []
        if evento and evento.get("evento") and evento.get("evento") not in ("ACECHO", "CAZA"):
            vivo = (snap.get("vivo") or {}) if isinstance(snap, dict) else {}
            nombre = str(evento.get("evento") or "")
            quien, que, fase = "beru", "suelta", ""
            if nombre == "wake":
                quien, que = "beru", "suelta"
            elif nombre.startswith("ARMAR_RED"):
                quien, que = "caza", "red_arma"
            elif nombre.startswith("ARMAR_SANGRE"):
                quien, que = "caza", "sangre"
            elif nombre.startswith("ARMAR_"):
                quien, que, fase = "caza", "vacio", "nace"
            elif nombre == "OZ_COSECHA":
                quien, que = "caza", "toma"
            precio = evento.get("cero") or vivo.get("oz") or vivo.get("cero")
            hechos.append({
                "t": int(time.time() * 1000),
                "quien": quien,
                "que": que,
                "fase": fase,
                "precio": precio,
                "lado": evento.get("dir") or vivo.get("direccion") or "",
                "cero": vivo.get("cero"),
            })
        lienzo_marcas.publicar_santo("beru", santo, foto, hechos)

    async def _pulso(self, general: Any) -> None:
        santo = str(getattr(general, "_activo", "") or "").upper()
        while True:
            try:
                evento = await general.pulso()
                if santo:
                    self._publicar(santo, general, evento if isinstance(evento, dict) else None)
            except Exception as exc:
                if self.bel:
                    await self.bel.anotar("BERU", "PULSO", str(exc)[:160])
            await asyncio.sleep(1.0)

    async def _despertar(self, row: dict[str, Any]) -> bool:
        from generales.beru_rango import BeruRango

        santo = str(row.get("santo") or "").upper()
        if not santo or santo in self.vivos:
            return False
        px = self._precio(santo)
        if px <= 0:
            return False
        general = BeruRango(self.tusk, self.bel, self.tank, bridge=self.bridge)
        await general.despertar(px, activo=santo)
        self.vivos[santo] = general
        self._publicar(santo, general, {"evento": "wake", "dir": ""})
        self._pulsos[santo] = asyncio.create_task(self._pulso(general))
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
            cabe = cuantos_caben(dinero)
            pendientes = [
                row for row in ranking()[:cabe]
                if str(row.get("santo") or "").upper() not in self.vivos
                and self._precio(str(row.get("santo") or "")) > 0
            ]
            if pendientes:
                hechos = await asyncio.gather(*(self._despertar(row) for row in pendientes))
                n = sum(1 for ok in hechos if ok)
                if n and self.bel:
                    await self.bel.anotar("BERU", "CUPO", f"despertaron {n} · vivos {len(self.vivos)} · caben {cabe}")
            await asyncio.sleep(5)
