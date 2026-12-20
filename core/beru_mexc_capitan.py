"""Al encender, Beru lee el dinero de MEXC y despierta los santos del subranking que caben.

Cada santo lleva el frente de papel: Cazador, viaje, Reloj e Iron.
Camina el minuto cerrado. No usa el Beru de rango.
Las manos siguen cerradas: el paso hacia MEXC queda preparado y no dispara.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import core.config as config
from core import lienzo_marcas
from core import lienzo_vivo
from core import mexc_api
from core import mexc_subranking
from core import papel_vivo


def ranking() -> list[dict[str, Any]]:
    return [
        row for row in (mexc_subranking.cargar().get("santos") or [])
        if isinstance(row, dict) and row.get("santo") and row.get("margen") is not None
    ]


def santos_del_cupo(dinero: float) -> list[dict[str, Any]]:
    """Recorre el subranking. Si uno no cabe, sigue con el siguiente que sí quepa."""
    restante = max(0.0, float(dinero or 0))
    elegidos: list[dict[str, Any]] = []
    for row in ranking():
        if not row.get("contrato"):
            continue
        costo = float(row.get("margen") or 0)
        if costo <= 0 or restante + 1e-9 < costo:
            continue
        restante -= costo
        elegidos.append(row)
    return elegidos


def cuantos_caben(dinero: float) -> int:
    return len(santos_del_cupo(dinero))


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
        self._minuto: dict[str, int] = {}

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

    def despertar_santo(self, santo: str, apertura: float) -> Any | None:
        nombre = str(santo or "").upper()
        if not nombre or nombre in self.vivos or apertura <= 0:
            return None
        frente = papel_vivo.nacer_frente(nombre, apertura)
        self.vivos[nombre] = frente
        self._publicar(nombre, frente, [{"t": int(time.time() * 1000), "quien": "beru", "que": "wake", "precio": apertura}])
        return frente

    def caminar_minuto(self, santo: str, vela: dict[str, Any]) -> list[dict[str, Any]]:
        """Un frente camina una sola vez el minuto cerrado: mínimo, máximo y cierre."""
        nombre = str(santo or "").upper()
        frente = self.vivos.get(nombre)
        if frente is None or not isinstance(vela, dict):
            return []
        t = int(vela.get("t") or 0)
        if t <= 0 or self._minuto.get(nombre) == t:
            return []
        lo, hi, cl = float(vela.get("l") or 0), float(vela.get("h") or 0), float(vela.get("c") or 0)
        if min(lo, hi, cl) <= 0:
            return []
        manos = bool(getattr(config, "MEXC_MANOS", False))
        hechos = papel_vivo.caminar_pulso(frente, lo, hi, cl, t, self.bolsa, manos=manos)
        if not manos:
            for hecho in hechos:
                if hecho.get("que") not in ("espera", "wake"):
                    hecho["manos"] = "cerradas"
        self._minuto[nombre] = t
        self._publicar(nombre, frente, hechos)
        return hechos

    async def _mandar_manos(self, santo: str, hechos: list[dict[str, Any]]) -> None:
        """Cuando las manos se abran, cada hecho sale por el puente con contratos enteros."""
        if not bool(getattr(config, "MEXC_MANOS", False)):
            return
        if self.bridge is None or not mexc_subranking.contrato_de(santo):
            return
        for hecho in hechos or []:
            que = str(hecho.get("que") or "")
            if que in ("espera", "wake"):
                continue
            precio = float(hecho.get("precio") or 0)
            lado = str(hecho.get("lado") or "LONG").upper()
            monedas = float(hecho.get("monedas") or 0)
            if monedas <= 1e-12 and hecho.get("dolares") and precio > 0:
                monedas = float(hecho["dolares"]) / precio
            if monedas <= 1e-12:
                continue
            if que in ("toma", "red"):
                side = "Buy" if lado == "LONG" else "Sell"
                reduce = False
            elif que in ("suelta", "toque", "mega", "sangre"):
                side = "Sell" if lado == "LONG" else "Buy"
                reduce = True
            else:
                continue
            await self.bridge.place_order(
                santo, side, monedas, order_type="Market", price=precio, reduce_only=reduce,
            )

    async def _despertar_minuto(self, santo: str, vela: dict[str, Any]) -> list[dict[str, Any]]:
        nombre = str(santo or "").upper()
        if not nombre:
            return []
        if nombre not in self.vivos:
            apertura = float(vela.get("o") or 0)
            if apertura <= 0:
                return []
            self.despertar_santo(nombre, apertura)
            if self.bel:
                fila = mexc_subranking.fila_de(nombre) or {}
                await self.bel.anotar("BERU", "WAKE_MEXC", f"{nombre} margen {float(fila.get('margen') or 0):.2f}")
        return self.caminar_minuto(nombre, vela)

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
            cupo = santos_del_cupo(dinero)
            nombres = []
            vistos = set()
            for row in cupo:
                santo = str(row.get("santo") or "").upper()
                if santo and santo not in vistos:
                    nombres.append(santo)
                    vistos.add(santo)
            for santo in list(self.vivos):
                if santo not in vistos:
                    nombres.append(santo)
                    vistos.add(santo)
            manos = bool(getattr(config, "MEXC_MANOS", False))
            despertaron = 0
            for santo in nombres:
                fila = mexc_subranking.fila_de(santo) or {}
                if not fila.get("contrato"):
                    continue
                vela = await asyncio.to_thread(lienzo_vivo.minuto_cerrado, santo)
                if not vela:
                    continue
                antes = santo in self.vivos
                hechos = await self._despertar_minuto(santo, vela)
                if not antes and santo in self.vivos:
                    despertaron += 1
                if hechos and manos:
                    await self._mandar_manos(santo, hechos)
                elif hechos and self.bel and not manos:
                    await self.bel.anotar("BERU", "PAPEL", f"{santo} hechos {len(hechos)} manos=no")
            if despertaron and self.bel:
                await self.bel.anotar("BERU", "CUPO", f"despertaron {despertaron} · vivos {len(self.vivos)} · caben {len(cupo)}")
            await asyncio.sleep(1.0)
