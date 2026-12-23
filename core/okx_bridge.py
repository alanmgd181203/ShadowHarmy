"""Puente vivo de OKX: ojos de perpetuos USDT, bóveda y manos.

Las manos no disparan mientras OKX_MANOS siga apagado.
"""
from __future__ import annotations

import asyncio
from typing import Any

import core.config as config
from core import apalancamiento_okx
from core import lote_okx
from core import okx_api
from core import okx_subranking
from core.bridge import OrdenResultado


class _SesionOkx:
    def __init__(self, bridge: "OkxBridge"):
        self._bridge = bridge

    def get_positions(self, category: str = "linear", symbol: str | None = None, settleCoin: str | None = None):
        del settleCoin
        if str(category or "").lower() != "linear":
            return {"retCode": 0, "retMsg": "OK", "result": {"list": []}}
        contrato = okx_subranking.contrato_de(symbol) if symbol else None
        if symbol and not contrato:
            return {"retCode": 0, "retMsg": "OK", "result": {"list": []}}
        try:
            filas = okx_api.posiciones_abiertas(self._bridge.api_key, self._bridge.api_secret, contrato)
        except okx_api.OkxRechazo as exc:
            return {"retCode": 1, "retMsg": str(exc), "result": {"list": []}}
        lista = []
        for pos in filas:
            fila = okx_subranking.fila_de(str(pos.get("symbol") or ""))
            if not fila and str(pos.get("symbol") or "") != "BTC-USDT-SWAP":
                continue
            tam = float((fila or {}).get("contractSize") or (0.01 if pos.get("symbol") == "BTC-USDT-SWAP" else 0))
            escala = float((fila or {}).get("escala") or 1) or 1.0
            hold = float(pos.get("holdVol") or 0)
            if hold <= 0 or tam <= 0:
                continue
            santo = str((fila or {}).get("santo") or okx_api.santo_de_contrato(str(pos.get("symbol") or "")))
            lista.append({
                "symbol": f"{santo}USDT",
                "side": "Buy" if int(pos.get("positionType") or 0) == 1 else "Sell",
                "size": hold * tam / escala,
                "avgPrice": float(pos.get("holdAvgPrice") or 0) * escala,
                "markPrice": 0.0,
            })
        return {"retCode": 0, "retMsg": "OK", "result": {"list": lista}}


class OkxBridge:
    def __init__(self, tank_cluster, tusk, bellion, api_key=None, api_secret=None):
        self.tank = tank_cluster
        self.tusk = tusk
        self.bel = bellion
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.session = _SesionOkx(self) if self.api_key and self.api_secret else None
        self.peaje_llave: dict[str, float] = {}
        self._nav_errores = 0

    def _manos_abiertas(self) -> bool:
        return bool(getattr(config, "OKX_MANOS", False))

    def _foto_boveda(self) -> dict[str, Any]:
        try:
            usdt = okx_api.activo_usdt(self.api_key, self.api_secret)
        except okx_api.OkxRechazo as exc:
            return {"error": str(exc)}
        equity = float(usdt.get("equity") or 0)
        disponible = float(usdt.get("availableBalance") or 0)
        account = {
            "totalEquity": equity,
            "totalAvailableBalance": disponible,
            "totalInitialMargin": float(usdt.get("positionMargin") or 0),
            "unrealized": float(usdt.get("unrealized") or 0),
            "positionMargin": float(usdt.get("positionMargin") or 0),
            "coin": [{"coin": "USDT", "equity": equity, "walletBalance": float(usdt.get("cashBalance") or equity), "usdValue": equity}],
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
                tickers = await asyncio.to_thread(okx_api.get_publico, "/api/v5/market/tickers", {"instType": "SWAP"})
            except Exception as exc:
                if self.bel:
                    await self.bel.anotar("TANK", "OKX_OJOS", str(exc)[:160])
                await asyncio.sleep(3)
                continue
            por_contrato = {str(t.get("instId") or ""): t for t in (tickers or []) if isinstance(t, dict)}
            nodos = list(getattr(self.tank, "nodos", None) or [])
            filas = list(okx_subranking.cargar().get("santos") or [])
            filas.append({"contrato": "BTC-USDT-SWAP", "frente": "BTCUSDT_LINEAL", "escala": 1})
            for row in filas:
                contrato = str((row or {}).get("contrato") or "")
                tick = por_contrato.get(contrato)
                if not tick or not nodos:
                    continue
                px_mercado = float(tick.get("last") or 0)
                frente = str(row.get("frente") or "")
                if px_mercado <= 0 or not frente:
                    continue
                escala = float(row.get("escala") or 1) or 1.0
                px = px_mercado * escala
                bid = float(tick.get("bidPx") or 0)
                ask = float(tick.get("askPx") or 0)
                for nodo in nodos:
                    nodo.inyectar_verdad_real(frente, px, 1.0)
                    if bid > 0 or ask > 0:
                        nodo.inyectar_muro(frente, bid * escala, ask * escala)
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
                    await self.bel.anotar("TUSK", "OKX_AIRE", str(pack["error"])[:160])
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

    def preparar_orden(self, symbol, side, qty, order_type="Market", price=None, link_id=None, reduce_only=None) -> dict[str, Any]:
        del order_type, price
        lote = lote_okx.contratos_desde_qty(float(qty or 0), symbol)
        if not lote.get("ok"):
            return {"ok": False, "espera": True, "motivo": str(lote.get("motivo") or "lote")}
        cierre = bool(reduce_only)
        cuerpo = {
            "symbol": okx_subranking.contrato_de(symbol),
            "vol": lote["vol"],
            "side": "buy" if str(side or "").lower() in ("buy", "long") else "sell",
            "reduceOnly": cierre,
        }
        if not cierre:
            leva = apalancamiento_okx.maximo(symbol)
            if leva <= 0:
                return {"ok": False, "espera": True, "motivo": "sin_apalancamiento_okx"}
            cuerpo["leverage"] = int(leva)
        sello = "".join(ch for ch in str(link_id or "") if ch.isalnum())[:32]
        if not sello:
            import uuid
            sello = ("B" + uuid.uuid4().hex)[:32]
        cuerpo["externalOid"] = sello
        return {"ok": True, "espera": False, "cuerpo": cuerpo, "vol": lote["vol"], "sello": sello}

    async def asegurar_una_via(self) -> dict[str, Any]:
        if not self._manos_abiertas():
            return {"disparar": False, "ejecutar": False, "motivo": "manos cerradas"}
        try:
            modo = await asyncio.to_thread(okx_api.modo_posicion, self.api_key, self.api_secret)
        except okx_api.OkxRechazo as exc:
            return {"ok": False, "disparar": False, "motivo": str(exc)[:160]}
        if modo != 2:
            return {"ok": False, "disparar": False, "motivo": "OKX no está en una sola vía"}
        return {"ok": True, "disparar": True, "ejecutar": False, "positionMode": 2}

    async def place_order(self, symbol, side, qty, order_type="Market", price=None, link_id=None,
                          category="linear", reduce_only=None, trigger_price=None, **_extra):
        if str(category or "linear").lower() != "linear":
            return OrdenResultado(False, mensaje="OKX de esta caza solo abre lineal USDT")
        if not okx_subranking.reconoce(symbol):
            return OrdenResultado(False, mensaje="santo fuera del subranking de OKX")
        preparada = self.preparar_orden(symbol, side, qty, order_type, price, link_id, reduce_only)
        if not preparada.get("ok"):
            return OrdenResultado(False, link_id=link_id or "", mensaje=str(preparada.get("motivo") or "lote"), datos={"espera": True})
        if not self._manos_abiertas():
            return OrdenResultado(False, link_id=link_id or "", mensaje="manos de OKX preparadas y en espera",
                                  datos={"preparada": True, "disparo": False, "orden": preparada.get("cuerpo")})
        if trigger_price is not None:
            return OrdenResultado(False, mensaje="esta caza aún no planta gatillo en OKX")
        modo = await self.asegurar_una_via()
        if not modo.get("disparar"):
            return OrdenResultado(False, link_id=link_id or "", mensaje=str(modo.get("motivo") or "modo"), datos={"disparo": False})
        sello = str(preparada.get("sello") or link_id or "")
        try:
            data = await asyncio.to_thread(okx_api.enviar_orden, self.api_key, self.api_secret, preparada["cuerpo"])
        except okx_api.OkxRechazo as exc:
            # Si el nombre ya existía, la orden pudo haber salido en el intento anterior.
            previa = await self._orden_por_sello(symbol, sello)
            if previa is not None and int(previa.get("state") or 0) == 3:
                return OrdenResultado(True, order_id=str(previa.get("orderId") or ""), link_id=sello, datos={"vol": preparada.get("vol"), "confirmada": True})
            return OrdenResultado(False, link_id=sello, mensaje=str(exc), datos={"order_id": (previa or {}).get("orderId")})
        oid = okx_api.id_de_orden(data)
        fill = await self.esperar_fill(symbol, order_id=oid, link_id=sello, timeout_s=8, intervalo_s=0.4)
        if not fill.exito:
            return OrdenResultado(False, order_id=oid, link_id=sello, mensaje=str(fill.mensaje or "OKX no confirmó el llenado"), datos={"vol": preparada.get("vol"), "confirmada": False})
        return OrdenResultado(True, order_id=oid, link_id=sello, datos={"vol": preparada.get("vol"), "confirmada": True, "avgPrice": (fill.datos or {}).get("avgPrice")})

    async def _orden_por_sello(self, symbol, sello: str) -> dict[str, Any] | None:
        if not sello:
            return None
        try:
            fila = await asyncio.to_thread(
                okx_api.orden_por_cliente,
                self.api_key,
                self.api_secret,
                okx_subranking.contrato_de(symbol),
                sello,
            )
        except Exception:
            return None
        if not fila:
            return None
        estado = str(fila.get("state") or "")
        codigo = {"filled": 3, "canceled": 4, "cancelled": 4}.get(estado, 2)
        return {"state": codigo, "orderId": fila.get("ordId") or ""}

    async def cancel_order(self, symbol, order_id=None, link_id=None, category="linear", order_filter=None):
        del category, order_filter, link_id
        if not self._manos_abiertas():
            return OrdenResultado(False, mensaje="manos de OKX preparadas y en espera")
        if not order_id:
            return OrdenResultado(False, mensaje="Se requiere orderId")
        try:
            await asyncio.to_thread(
                okx_api.post_privado, "/api/v5/trade/cancel-order", self.api_key, self.api_secret,
                {"instId": okx_subranking.contrato_de(symbol), "ordId": str(order_id)},
            )
        except okx_api.OkxRechazo as exc:
            return OrdenResultado(False, mensaje=str(exc))
        return OrdenResultado(True, order_id=str(order_id))

    async def get_order_status(self, symbol, *, link_id, category="linear", order_filter=None):
        del category, order_filter
        if not link_id:
            return OrdenResultado(False, mensaje="Se requiere linkId")
        try:
            data = await asyncio.to_thread(
                okx_api.get_privado, "/api/v5/trade/order", self.api_key, self.api_secret,
                {"instId": okx_subranking.contrato_de(symbol), "clOrdId": link_id},
            )
        except okx_api.OkxRechazo as exc:
            return OrdenResultado(False, link_id=link_id, mensaje=str(exc), datos={"not_found": True})
        fila = data[0] if isinstance(data, list) and data else {}
        estado = str((fila or {}).get("state") or "")
        nombre = {"filled": "Filled", "canceled": "Cancelled", "live": "New"}.get(estado, estado or "orden_no_encontrada")
        return OrdenResultado(nombre == "Filled", order_id=str((fila or {}).get("ordId") or ""), link_id=link_id, mensaje=nombre, datos={
            "orderStatus": nombre,
            "avgPrice": float((fila or {}).get("avgPx") or 0),
            "cumExecQty": float((fila or {}).get("accFillSz") or 0),
        })

    async def esperar_fill(self, symbol, order_id=None, link_id=None, timeout_s=60, intervalo_s=1.0, category="linear"):
        del category
        if not self._manos_abiertas():
            return OrdenResultado(False, mensaje="manos de OKX preparadas y en espera")
        inicio = asyncio.get_event_loop().time()
        while asyncio.get_event_loop().time() - inicio < timeout_s:
            try:
                if order_id:
                    vista = await asyncio.to_thread(okx_api.orden_por_id, self.api_key, self.api_secret, okx_subranking.contrato_de(symbol), str(order_id))
                    if int(vista.get("state") or 0) == 3:
                        return OrdenResultado(True, order_id=str(order_id), datos={"orderStatus": "Filled", "avgPrice": float(vista.get("dealAvgPrice") or 0)})
                elif link_id:
                    vista = await self.get_order_status(symbol, link_id=link_id)
                    if (vista.datos or {}).get("orderStatus") == "Filled":
                        return vista
            except okx_api.OkxRechazo:
                pass
            await asyncio.sleep(intervalo_s)
        return OrdenResultado(False, mensaje=f"Timeout {timeout_s}s sin fill")

    async def amend_order(self, *args, **kwargs):
        del args, kwargs
        return OrdenResultado(False, mensaje="manos de OKX preparadas y en espera")

    async def asegurar_peaje(self) -> dict[str, float]:
        self.peaje_llave = await asyncio.to_thread(okx_api.peaje_de_llave, self.api_key, self.api_secret, "BTC-USDT-SWAP")
        return self.peaje_llave
