"""Puente vivo de MEXC: ojos lineales USDT, bóveda de futuros y manos preparadas.

Las manos no disparan mientras MEXC_MANOS siga apagado.
No llama a Bybit. Igris sigue de baja.
"""
from __future__ import annotations

import asyncio
import time
from typing import Any

import core.config as config
from core.bridge import OrdenResultado
from core import apalancamiento_mexc
from core import lote_mexc
from core import mexc_api
from core import mexc_subranking

_UNA_VIA = 2


class _SesionMexc:
    def __init__(self, bridge: "MexcBridge"):
        self._bridge = bridge

    def get_positions(self, category: str = "linear", symbol: str | None = None, settleCoin: str | None = None):
        del settleCoin
        if str(category or "").lower() != "linear":
            return {"retCode": 0, "retMsg": "OK", "result": {"list": []}}
        contrato = mexc_subranking.contrato_de(symbol) if symbol else None
        if symbol and not contrato:
            return {"retCode": 0, "retMsg": "OK", "result": {"list": []}}
        try:
            filas = mexc_api.posiciones_abiertas(self._bridge.api_key, self._bridge.api_secret, contrato or None)
        except mexc_api.MexcRechazo as exc:
            return {"retCode": 1, "retMsg": str(exc), "result": {"list": []}}
        lista = []
        for pos in filas:
            fila = mexc_subranking.fila_de(str(pos.get("symbol") or ""))
            if not fila:
                continue
            tam = float(fila.get("contractSize") or 0)
            escala = float(fila.get("escala") or 1) or 1.0
            hold = float(pos.get("holdVol") or 0)
            if hold <= 0 or tam <= 0:
                continue
            santo = str(fila.get("santo") or "")
            lista.append({
                "symbol": f"{santo}USDT",
                "side": "Buy" if int(pos.get("positionType") or 0) == 1 else "Sell",
                "size": hold * tam / escala,
                "avgPrice": float(pos.get("openAvgPrice") or pos.get("holdAvgPrice") or 0) * escala,
                "markPrice": 0.0,
            })
        return {"retCode": 0, "retMsg": "OK", "result": {"list": lista}}

    def get_wallet_balance(self, accountType: str = "UNIFIED"):
        del accountType
        pack = self._bridge._foto_boveda()
        if pack.get("error"):
            return {"retCode": 1, "retMsg": pack["error"], "result": {"list": []}}
        return {"retCode": 0, "retMsg": "OK", "result": {"list": [pack["account"]]}}


class MexcBridge:
    def __init__(self, tank_cluster, tusk, bellion, api_key=None, api_secret=None):
        self.tank = tank_cluster
        self.tusk = tusk
        self.bel = bellion
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.session = _SesionMexc(self) if self.api_key and self.api_secret else None
        self.peaje_llave: dict[str, float] = {}
        self._nav_errores = 0

    def _manos_abiertas(self) -> bool:
        return bool(getattr(config, "MEXC_MANOS", False))

    def _foto_boveda(self) -> dict[str, Any]:
        try:
            usdt = mexc_api.activo_usdt(self.api_key, self.api_secret)
        except mexc_api.MexcRechazo as exc:
            return {"error": str(exc)}
        equity = float(usdt.get("equity") or 0)
        disponible = float(usdt.get("availableBalance") or 0)
        account = {
            "totalEquity": equity,
            "totalAvailableBalance": disponible,
            "totalInitialMargin": float(usdt.get("positionMargin") or 0),
            "coin": [{
                "coin": "USDT",
                "equity": equity,
                "walletBalance": float(usdt.get("cashBalance") or equity),
                "usdValue": equity,
            }],
        }
        posiciones = []
        pos_err = None
        if self.session:
            resp = self.session.get_positions(category="linear")
            if resp.get("retCode") == 0:
                posiciones = resp.get("result", {}).get("list") or []
            else:
                pos_err = str(resp.get("retMsg") or "")[:160]
        return {"account": account, "posiciones": posiciones, "pos_err": pos_err}

    async def conectar(self):
        while True:
            try:
                tickers = await asyncio.to_thread(mexc_api.get_publico, "/api/v1/contract/ticker")
            except Exception as exc:
                if self.bel:
                    await self.bel.anotar("TANK", "MEXC_OJOS", str(exc)[:160])
                await asyncio.sleep(3)
                continue
            por_contrato = {str(t.get("symbol") or ""): t for t in (tickers or []) if isinstance(t, dict)}
            latencia = 1.0
            nodos = list(getattr(self.tank, "nodos", None) or [])
            for row in mexc_subranking.cargar().get("santos") or []:
                contrato = str((row or {}).get("contrato") or "")
                tick = por_contrato.get(contrato)
                if not tick or not nodos:
                    continue
                px_mercado = float(tick.get("lastPrice") or 0)
                if px_mercado <= 0:
                    continue
                frente = str(row.get("frente") or "")
                if not frente:
                    continue
                escala = float(row.get("escala") or 1) or 1.0
                px = px_mercado * escala
                if px <= 0:
                    continue
                bid = float(tick.get("bid1") or 0)
                ask = float(tick.get("ask1") or 0)
                for nodo in nodos:
                    nodo.inyectar_verdad_real(frente, px, latencia)
                    if bid > 0 or ask > 0:
                        nodo.inyectar_muro(
                            frente,
                            bid * float(row.get("escala") or 1),
                            ask * float(row.get("escala") or 1),
                        )
            await asyncio.sleep(1.0)

    async def hilo_sentidos_extra(self):
        while True:
            await asyncio.sleep(3600)

    async def hilo_sincronizacion_nav(self):
        if not self.session:
            return
        while True:
            pack = await asyncio.to_thread(self._foto_boveda)
            if pack.get("error"):
                self._nav_errores += 1
                if self.bel:
                    await self.bel.anotar("TUSK", "MEXC_AIRE", str(pack["error"])[:160])
            else:
                data = pack["account"]
                nav = float(data.get("totalEquity") or 0)
                disponible = float(data.get("totalAvailableBalance") or 0)
                margen = ((nav - disponible) / nav * 100) if nav > 0 else 0.0
                await self.tusk.actualizar_nav_real(
                    nav, margen, disponible_uta=disponible, wallet_account=data, posiciones=pack.get("posiciones"),
                )
                self._nav_errores = 0
            await asyncio.sleep(30 if self._nav_errores == 0 else min(30 * (2 ** self._nav_errores), 300))

    def _lado(self, side: str, reduce_only: bool | None) -> int:
        compra = str(side or "").lower() in ("buy", "long")
        # En una sola vía, MEXC rechaza los lados de cierre 2 y 4 con "Order direction error".
        # La compra (1) reduce un corto y la venta (3) reduce un largo; reduceOnly impide voltear.
        return 1 if compra else 3

    def preparar_orden(self, symbol, side, qty, order_type="Market", price=None, link_id=None,
                       reduce_only=None) -> dict[str, Any]:
        """Arma la orden de una sola vía. No la manda y no toca la cuenta."""
        lote = lote_mexc.contratos_desde_qty(float(qty or 0), symbol)
        if not lote.get("ok"):
            return {"ok": False, "espera": True, "motivo": str(lote.get("motivo") or "lote")}
        cierre = bool(reduce_only)
        cuerpo = {
            "symbol": mexc_subranking.contrato_de(symbol),
            "price": float(price or 0),
            "vol": lote["vol"],
            "side": self._lado(side, cierre),
            "type": 5 if str(order_type or "Market").lower() == "market" else 1,
            "openType": 2,
            "positionMode": _UNA_VIA,
            "reduceOnly": cierre,
        }
        if not cierre:
            leva = apalancamiento_mexc.maximo(symbol)
            if leva <= 0:
                return {"ok": False, "espera": True, "motivo": "sin_apalancamiento_mexc"}
            cuerpo["leverage"] = int(leva) if float(leva).is_integer() else leva
        if link_id:
            cuerpo["externalOid"] = str(link_id)[:32]
        return {"ok": True, "espera": False, "cuerpo": cuerpo, "vol": lote["vol"]}

    def preparar_modo_una_via(self) -> dict[str, Any]:
        """Deja listo el paso a una sola vía. Con las manos cerradas no cambia la cuenta."""
        return {
            "positionMode": _UNA_VIA,
            "ejecutar": False,
            "disparo": False,
            "motivo": "manos cerradas" if not self._manos_abiertas() else "queda para cuando se abran las manos",
        }

    def ordenes_de_pagina(self, data: Any) -> list[dict[str, Any]] | None:
        """Una lista, aunque esté vacía, es la página. Un envoltorio raro no cuenta como órdenes."""
        if isinstance(data, list):
            return [row for row in data if isinstance(row, dict)]
        if isinstance(data, dict):
            for clave in ("data", "list", "orders"):
                if isinstance(data.get(clave), list):
                    return [row for row in data[clave] if isinstance(row, dict)]
        return None

    def decidir_modo(self, *, manos: bool, modo_actual: int | None, plana: bool | None, pudo_mirar: bool) -> dict[str, Any]:
        """Cambiar el modo es una cosa. Mandar la orden es otra. Con manos cerradas no se mira la cuenta."""
        if not manos:
            return {"disparar": False, "cambiar": False, "preparado": True, "motivo": "manos cerradas"}
        if not pudo_mirar or modo_actual is None:
            return {"disparar": False, "cambiar": False, "motivo": "no se pudo mirar el modo de la cuenta"}
        if int(modo_actual) == _UNA_VIA:
            return {"disparar": True, "cambiar": False, "motivo": "ya está en una sola vía"}
        if plana is None or not pudo_mirar:
            return {"disparar": False, "cambiar": False, "motivo": "no se pudo mirar si la cuenta está plana"}
        if not plana:
            return {"disparar": False, "cambiar": False, "motivo": "hay órdenes o posiciones abiertas"}
        return {"disparar": True, "cambiar": True, "motivo": "cuenta plana: se puede pasar a una sola vía"}

    async def _ordenes_abiertas(self) -> list[dict[str, Any]] | None:
        salida: list[dict[str, Any]] = []
        pagina = 1
        while pagina <= 50:
            data = await asyncio.to_thread(
                mexc_api.get_privado,
                "/api/v1/private/order/list/open_orders",
                self.api_key,
                self.api_secret,
                {"page_num": pagina, "page_size": 100},
            )
            filas = self.ordenes_de_pagina(data)
            if filas is None:
                return None
            salida.extend(filas)
            if len(filas) < 100:
                return salida
            pagina += 1
        return None

    async def asegurar_una_via(self) -> dict[str, Any]:
        """Si ya está en una vía, la orden puede salir. El cambio de modo solo se hace con la cuenta plana."""
        if not self._manos_abiertas():
            return self.preparar_modo_una_via()
        try:
            modo = await asyncio.to_thread(
                mexc_api.get_privado, "/api/v1/private/position/position_mode",
                self.api_key, self.api_secret,
            )
            if isinstance(modo, dict):
                actual = int(modo.get("positionMode") or 0)
            else:
                actual = int(modo or 0)
        except mexc_api.MexcRechazo as exc:
            if self.bel:
                await self.bel.anotar("BRIDGE", "MODO_CIEGO", str(exc)[:160])
            return {"ok": False, "ejecutar": False, "disparar": False, "motivo": "no se pudo mirar el modo de la cuenta"}
        plana = None
        pudo = True
        if actual != _UNA_VIA:
            try:
                posiciones = await asyncio.to_thread(
                    mexc_api.posiciones_abiertas, self.api_key, self.api_secret,
                )
                abiertas = await self._ordenes_abiertas()
            except mexc_api.MexcRechazo as exc:
                if self.bel:
                    await self.bel.anotar("BRIDGE", "MODO_CIEGO", str(exc)[:160])
                pudo = False
                posiciones, abiertas = [], None
            if abiertas is None:
                pudo = False
            else:
                hay_pos = any(float((p or {}).get("holdVol") or 0) > 0 for p in (posiciones or []) if isinstance(p, dict))
                plana = (not hay_pos) and (len(abiertas) == 0)
        decision = self.decidir_modo(manos=True, modo_actual=actual, plana=plana, pudo_mirar=pudo)
        if not decision.get("disparar"):
            if self.bel:
                await self.bel.anotar("BRIDGE", "MODO_QUIETO", str(decision.get("motivo") or "")[:160])
            return {"ok": False, "ejecutar": False, "disparar": False, "motivo": decision.get("motivo")}
        if decision.get("cambiar"):
            try:
                await asyncio.to_thread(
                    mexc_api.post_privado, "/api/v1/private/position/change_position_mode",
                    self.api_key, self.api_secret, {"positionMode": _UNA_VIA},
                )
            except mexc_api.MexcRechazo as exc:
                if self.bel:
                    await self.bel.anotar("BRIDGE", "MODO_NO", str(exc)[:160])
                return {"ok": False, "ejecutar": False, "disparar": False, "motivo": "MEXC no dejó pasar a una sola vía"}
        return {"ok": True, "ejecutar": bool(decision.get("cambiar")), "disparar": True, "positionMode": _UNA_VIA}

    async def place_order(self, symbol, side, qty, order_type="Market", price=None, link_id=None,
                          category="linear", reduce_only=None, trigger_price=None, **_extra):
        if str(category or "linear").lower() != "linear":
            return OrdenResultado(False, mensaje="MEXC de esta caza solo abre lineal USDT")
        if not mexc_subranking.reconoce(symbol):
            return OrdenResultado(False, mensaje="santo fuera del subranking de MEXC")
        preparada = self.preparar_orden(symbol, side, qty, order_type, price, link_id, reduce_only)
        if not preparada.get("ok"):
            return OrdenResultado(False, link_id=link_id or "", mensaje=str(preparada.get("motivo") or "lote"), datos={"espera": True})
        if not self._manos_abiertas():
            return OrdenResultado(False, link_id=link_id or "", mensaje="manos de MEXC preparadas y en espera",
                                  datos={"preparada": True, "disparo": False, "orden": preparada.get("cuerpo")})
        if trigger_price is not None:
            return OrdenResultado(False, mensaje="esta caza aún no planta gatillo en MEXC")
        modo = await self.asegurar_una_via()
        if not modo.get("disparar"):
            return OrdenResultado(False, link_id=link_id or "", mensaje=str(modo.get("motivo") or "modo"), datos={"disparo": False})
        cuerpo = preparada["cuerpo"]
        try:
            data = await asyncio.to_thread(mexc_api.enviar_orden, self.api_key, self.api_secret, cuerpo)
        except mexc_api.MexcRechazo as exc:
            return OrdenResultado(False, link_id=link_id or "", mensaje=str(exc))
        oid = mexc_api.id_de_orden(data)
        return OrdenResultado(True, order_id=oid, link_id=link_id or "", datos={"vol": preparada.get("vol")})

    async def cancel_order(self, symbol, order_id=None, link_id=None, category="linear", order_filter=None):
        del category, order_filter
        if not mexc_subranking.reconoce(symbol):
            return OrdenResultado(False, mensaje="santo fuera del subranking de MEXC")
        if not self._manos_abiertas():
            return OrdenResultado(False, order_id=order_id or "", link_id=link_id or "",
                                  mensaje="manos de MEXC preparadas y en espera", datos={"disparo": False})
        oid = order_id
        if not oid and link_id:
            vista = await self.get_order_status(symbol, link_id=link_id)
            oid = getattr(vista, "order_id", "") or ""
        if not oid:
            return OrdenResultado(False, mensaje="Se requiere orderId o linkId")
        try:
            await asyncio.to_thread(mexc_api.post_privado, "/api/v1/private/order/cancel",
                                    self.api_key, self.api_secret, [int(oid) if str(oid).isdigit() else oid])
        except mexc_api.MexcRechazo as exc:
            return OrdenResultado(False, mensaje=str(exc))
        return OrdenResultado(True, order_id=str(oid), link_id=link_id or "")

    async def get_order_status(self, symbol, *, link_id, category="linear", order_filter=None):
        del category, order_filter
        if not link_id:
            return OrdenResultado(False, mensaje="Se requiere linkId")
        contrato = mexc_subranking.contrato_de(symbol)
        try:
            data = await asyncio.to_thread(
                mexc_api.get_privado, f"/api/v1/private/order/external/{contrato}/{link_id}",
                self.api_key, self.api_secret,
            )
        except mexc_api.MexcRechazo as exc:
            return OrdenResultado(False, link_id=link_id, mensaje=str(exc), datos={"not_found": True})
        if not isinstance(data, dict):
            return OrdenResultado(False, link_id=link_id, mensaje="orden_no_encontrada", datos={"not_found": True})
        estado = int(data.get("state") or 0)
        nombre = {1: "Untriggered", 2: "New", 3: "Filled", 4: "Cancelled", 5: "Rejected"}.get(estado, str(estado))
        fee = float(data.get("takerFee") or 0) + float(data.get("makerFee") or 0)
        return OrdenResultado(True, order_id=str(data.get("orderId") or ""), link_id=link_id, mensaje=nombre, datos={
            "orderStatus": nombre,
            "avgPrice": float(data.get("dealAvgPrice") or 0),
            "cumExecQty": float(data.get("dealVol") or 0),
            "cumExecFee": fee,
            "peaje": self.peaje_llave,
        })

    async def esperar_fill(self, symbol, order_id=None, link_id=None, timeout_s=60, intervalo_s=1.0, category="linear"):
        del category
        if not self._manos_abiertas():
            return OrdenResultado(False, order_id=order_id or "", link_id=link_id or "",
                                  mensaje="manos de MEXC preparadas y en espera", datos={"disparo": False})
        inicio = time.time()
        while (time.time() - inicio) < timeout_s:
            try:
                if order_id:
                    data = await asyncio.to_thread(
                        mexc_api.get_privado, f"/api/v1/private/order/get/{order_id}",
                        self.api_key, self.api_secret,
                    )
                elif link_id:
                    vista = await self.get_order_status(symbol, link_id=link_id)
                    if getattr(vista, "exito", False) and (vista.datos or {}).get("orderStatus") == "Filled":
                        return vista
                    await asyncio.sleep(intervalo_s)
                    continue
                else:
                    return OrdenResultado(False, mensaje="Se requiere orderId o linkId")
            except mexc_api.MexcRechazo:
                await asyncio.sleep(intervalo_s)
                continue
            if isinstance(data, dict) and int(data.get("state") or 0) == 3:
                fee = float(data.get("takerFee") or 0) + float(data.get("makerFee") or 0)
                if self.bel:
                    await self.bel.anotar("BRIDGE", "FILL_CONFIRMADO",
                                          f"{symbol} fee={fee} peaje_llave={self.peaje_llave.get('taker')}")
                return OrdenResultado(True, order_id=str(data.get("orderId") or order_id or ""), link_id=link_id or "", datos={
                    "avgPrice": float(data.get("dealAvgPrice") or 0),
                    "cumExecQty": float(data.get("dealVol") or 0),
                    "cumExecFee": fee,
                    "orderStatus": "Filled",
                    "peaje": self.peaje_llave,
                })
            await asyncio.sleep(intervalo_s)
        return OrdenResultado(False, mensaje=f"Timeout {timeout_s}s sin fill")

    async def amend_order(self, *args, **kwargs):
        del args, kwargs
        return OrdenResultado(False, mensaje="manos de MEXC preparadas y en espera")

    async def asegurar_peaje(self) -> dict[str, float]:
        self.peaje_llave = await asyncio.to_thread(mexc_api.peaje_de_llave, self.api_key, self.api_secret, "BTC_USDT")
        return self.peaje_llave
