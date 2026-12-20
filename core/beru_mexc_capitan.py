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
from core import apalancamiento_mexc
from core import lienzo_marcas
from core import lienzo_vivo
from core import lote_mexc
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
        frente.solo_cuidado = False
        self.vivos[nombre] = frente
        self._minuto.pop(nombre, None)
        self._publicar(nombre, frente, [{"t": int(time.time() * 1000), "quien": "beru", "que": "wake", "precio": apertura}])
        return frente

    def _tiene_monedas(self, santo: str) -> bool:
        frente = self.vivos.get(str(santo or "").upper())
        if frente is None:
            return False
        return frente.monedas_largo() > 1e-8 or frente.monedas_corto() > 1e-8

    def dormir_santo(self, santo: str) -> None:
        nombre = str(santo or "").upper()
        self.vivos.pop(nombre, None)
        self._minuto.pop(nombre, None)

    def cuidar_cupo(self, caben: set[str]) -> None:
        """Tras leer el dinero: el que ya no cabe y está plano se duerme. El que tiene monedas solo cuida."""
        for santo in list(self.vivos):
            frente = self.vivos[santo]
            if santo in caben:
                frente.solo_cuidado = False
                continue
            if self._tiene_monedas(santo):
                frente.solo_cuidado = True
                continue
            self.dormir_santo(santo)

    def caminar_minutos(self, santo: str, velas: list[dict[str, Any]], *, solo_ultimo: bool = False) -> list[dict[str, Any]]:
        """Camina los minutos cerrados que falten, del más viejo al más nuevo. El abierto no entra."""
        nombre = str(santo or "").upper()
        if nombre not in self.vivos or not velas:
            return []
        ahora = int(time.time() * 1000)
        orden = sorted(
            (
                v for v in velas
                if isinstance(v, dict) and int(v.get("t") or 0) > 0 and int(v.get("t") or 0) + 60_000 <= ahora
            ),
            key=lambda v: int(v.get("t") or 0),
        )
        if solo_ultimo:
            orden = orden[-1:]
        hechos: list[dict[str, Any]] = []
        ultimo = int(self._minuto.get(nombre) or 0)
        for vela in orden:
            t = int(vela.get("t") or 0)
            if t <= ultimo:
                continue
            if t + 60_000 > int(time.time() * 1000):
                break
            antes = int(self._minuto.get(nombre) or 0)
            hechos.extend(self.caminar_minuto(nombre, vela))
            ultimo = int(self._minuto.get(nombre) or 0)
            if ultimo <= antes:
                break
        return hechos

    def caminar_minuto(self, santo: str, vela: dict[str, Any]) -> list[dict[str, Any]]:
        """Un frente camina una sola vez el minuto cerrado: mínimo, máximo y cierre."""
        nombre = str(santo or "").upper()
        frente = self.vivos.get(nombre)
        if frente is None or not isinstance(vela, dict):
            return []
        t = int(vela.get("t") or 0)
        ahora = int(time.time() * 1000)
        ultimo = int(self._minuto.get(nombre) or 0)
        if t <= 0 or t <= ultimo or t + 60_000 > ahora:
            return []
        lo, hi, cl = float(vela.get("l") or 0), float(vela.get("h") or 0), float(vela.get("c") or 0)
        if min(lo, hi, cl) <= 0:
            return []
        manos = bool(getattr(config, "MEXC_MANOS", False))
        hechos = papel_vivo.caminar_pulso(
            frente, lo, hi, cl, t, self.bolsa, manos=manos,
            solo_cuidado=bool(getattr(frente, "solo_cuidado", False)),
        )
        if not manos:
            for hecho in hechos:
                if hecho.get("que") not in ("espera", "wake"):
                    hecho["manos"] = "cerradas"
        self._minuto[nombre] = t
        self._publicar(nombre, frente, hechos)
        return hechos

    def orden_de_hecho(self, santo: str, hecho: dict[str, Any]) -> dict[str, Any] | None:
        """Prepara la mano de un hecho. No dispara. La sangre sale por el lado nuevo y no es solo cierre."""
        if not isinstance(hecho, dict):
            return None
        que = str(hecho.get("que") or "")
        if que in ("espera", "wake", ""):
            return None
        precio = float(hecho.get("precio") or 0)
        lado = str(hecho.get("lado") or "LONG").upper()
        monedas = float(hecho.get("monedas") or 0)
        if monedas <= 1e-12 and hecho.get("dolares") and precio > 0:
            monedas = float(hecho["dolares"]) / precio
        if monedas <= 1e-12 or precio <= 0:
            return None
        cierre = que in ("suelta", "toque", "mega", "tramo")
        if que in ("toma", "red", "sangre"):
            # El lado del hecho ya es el lado nuevo. En MEXC la pata es una: descuenta y, si sobra, voltea.
            side = "Buy" if lado == "LONG" else "Sell"
            reduce = False
        elif cierre:
            # Tramo y mega de Iron, y suelta del Reloj: cierran el lado que ya está abierto.
            side = "Sell" if lado == "LONG" else "Buy"
            reduce = True
        else:
            return None
        if cierre:
            # El cierre lleva solo las monedas que de verdad se cerraron. La espera del lote es de la caza.
            qty = monedas
        else:
            lote = lote_mexc.contratos_desde_qty(monedas, santo)
            if not lote.get("ok"):
                return {"que": que, "lado": lado, "espera": True, "monedas": 0.0, "side": "", "reduce_only": False}
            qty = float(lote.get("qty_moneda") or 0)
        leva = 0.0 if reduce else apalancamiento_mexc.maximo(santo)
        if not reduce and leva <= 0:
            return {"que": que, "lado": lado, "espera": True, "monedas": 0.0, "side": "", "reduce_only": False}
        return {
            "que": que,
            "lado": lado,
            "side": side,
            "reduce_only": reduce,
            "monedas": qty,
            "precio": precio,
            "espera": False,
            "positionMode": 2,
            "via": "una",
            "leverage": leva,
        }

    async def _mandar_manos(self, santo: str, hechos: list[dict[str, Any]]) -> None:
        """Cuando las manos se abran, cada hecho sale por el puente con contratos enteros."""
        if not bool(getattr(config, "MEXC_MANOS", False)):
            return
        if self.bridge is None or not mexc_subranking.contrato_de(santo):
            return
        for hecho in hechos or []:
            orden = self.orden_de_hecho(santo, hecho)
            if not orden or orden.get("espera"):
                continue
            await self.bridge.place_order(
                santo,
                orden["side"],
                orden["monedas"],
                order_type="Market",
                price=orden["precio"],
                reduce_only=orden["reduce_only"],
                leverage=orden.get("leverage"),
                position_mode=orden.get("positionMode"),
            )

    async def _pedir_minutos(self, santos: list[str], tope: int = 4) -> dict[str, list[dict[str, Any]] | None]:
        """Pide velas de varios santos a la vez, con un tope chico. Si MEXC no da, ese santo queda en None."""
        sem = asyncio.Semaphore(max(1, int(tope)))
        salida: dict[str, list[dict[str, Any]] | None] = {}

        async def _uno(santo: str) -> None:
            async with sem:
                try:
                    salida[santo] = await asyncio.to_thread(lienzo_vivo.minutos_cerrados, santo)
                except Exception:
                    salida[santo] = None

        await asyncio.gather(*(_uno(s) for s in santos))
        return salida

    def _espera_al_minuto(self) -> float:
        ahora = time.time()
        cierre = (int(ahora) // 60 + 1) * 60 + 2
        return max(1.0, cierre - ahora)

    async def vigilar(self) -> None:
        visto_cierre = 0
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
            caben = {str(row.get("santo") or "").upper() for row in cupo if row.get("santo")}
            self.cuidar_cupo(caben)
            ahora = int(time.time() * 1000)
            cierre_actual = ahora - (ahora % 60_000) - 60_000
            nombres = []
            vistos = set()
            for row in cupo:
                santo = str(row.get("santo") or "").upper()
                fila = mexc_subranking.fila_de(santo) or {}
                if santo and fila.get("contrato") and santo not in vistos:
                    nombres.append(santo)
                    vistos.add(santo)
            for santo in list(self.vivos):
                if santo not in vistos:
                    nombres.append(santo)
                    vistos.add(santo)
            hay_atraso = any(int(self._minuto.get(s) or 0) < cierre_actual for s in self.vivos)
            if cierre_actual <= visto_cierre and not hay_atraso and visto_cierre > 0:
                await asyncio.sleep(self._espera_al_minuto())
                continue
            pedidos = await self._pedir_minutos(nombres, tope=4)
            manos = bool(getattr(config, "MEXC_MANOS", False))
            despertaron = 0
            fallo = False
            for santo in nombres:
                velas = pedidos.get(santo)
                if not velas:
                    fallo = True
                    continue
                recien = santo not in self.vivos
                if recien:
                    if santo not in caben:
                        continue
                    ultima = velas[-1]
                    apertura = float(ultima.get("o") or 0)
                    if apertura <= 0:
                        continue
                    self.despertar_santo(santo, apertura)
                    despertaron += 1
                    if self.bel:
                        fila = mexc_subranking.fila_de(santo) or {}
                        await self.bel.anotar("BERU", "WAKE_MEXC", f"{santo} margen {float(fila.get('margen') or 0):.2f}")
                    hechos = self.caminar_minutos(santo, velas, solo_ultimo=True)
                else:
                    hechos = self.caminar_minutos(santo, velas, solo_ultimo=False)
                    if santo not in caben and not self._tiene_monedas(santo):
                        self.dormir_santo(santo)
                if hechos and manos:
                    await self._mandar_manos(santo, hechos)
                elif hechos and self.bel and not manos:
                    await self.bel.anotar("BERU", "PAPEL", f"{santo} hechos {len(hechos)} manos=no")
            if despertaron and self.bel:
                await self.bel.anotar("BERU", "CUPO", f"despertaron {despertaron} · vivos {len(self.vivos)} · caben {len(cupo)}")
            if not fallo:
                visto_cierre = cierre_actual
                await asyncio.sleep(self._espera_al_minuto())
            else:
                await asyncio.sleep(5)
