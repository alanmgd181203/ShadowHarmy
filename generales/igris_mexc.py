"""Igris nuevo de la calculadora, conectado a OKX.

Un solo Igris para toda la flota de Beru. Usa los escalones, la histéresis,
la ola, la masa mental y el factor de relación de la calculadora.
Tiene una sola posición en BTC_USDT, el contrato lineal de BTC en OKX, larga o corta.
BTC_USDT tiene el tramo más pequeño de los contratos de BTC: 0,0001 BTC por contrato.
Puede quedarse en el escalón cero, sin posición, hasta alcanzar su umbral.
Las manos de OKX siguen la misma regla que el resto: si están cerradas,
Igris camina en papel y no manda órdenes.
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path
from typing import Any

import core.config as config
from core import igris_manos_okx, lienzo_marcas, lienzo_vivo, okx_api, sello_papel

_CASA = Path(__file__).resolve().parents[1] / "calculadora de papel"
if str(_CASA) not in sys.path:
    sys.path.insert(0, str(_CASA))

from casa.igris import Igris  # noqa: E402
from casa.puerta import _foto_igris, _masa_mental_caza, _peaje_de, _vars_igris  # noqa: E402

MINUTO = 60_000


def _billetera() -> float:
    usdt = okx_api.activo_usdt(config.OKX_API_KEY or "", config.OKX_API_SECRET or "")
    if usdt.get("cashBalance") is not None:
        return float(usdt.get("cashBalance") or 0)
    return float(usdt.get("equity") or 0)


class IgrisMexc:
    def __init__(self, capitan=None, bridge=None):
        self.de_baja = False
        self.casa = "OKX"
        self.capitan = capitan
        self.bridge = bridge
        self.oficio: Igris | None = None
        self.ivars = _vars_igris({})
        self.peaje = _peaje_de({})
        self.ultimo_minuto = 0
        self.precio_btc = 0.0
        self.inicial: float | None = None
        self.mapa_fr: dict[int, float] = {}
        self.ordenes_preparadas: list[dict[str, Any]] = []
        self.aviso = ""
        self.objetivo_contratos: int | None = None
        self.tam_contrato = igris_manos_okx.TAM_CONTRATO
        self.apalancamiento = 0
        self.envio_pendiente: dict[str, Any] | None = None
        self._espera_hasta = 0.0
        self._sello_ajuste = ""
        self.ultimo_envio = ""
        self.retomado = sello_papel.cargar_igris(self)

    def _cargar_fr(self) -> None:
        if self.ivars.get("fr_modo") != "dinamico":
            return
        try:
            from casa.marea import serie_fr_local

            mapa, _meta = serie_fr_local(
                ventana_dias=self.ivars["fr_ventana"],
                fr_min=self.ivars["fr_min"],
                fr_max=self.ivars["fr_max"],
                descuento=self.ivars["fr_descuento"],
            )
            self.mapa_fr = dict(mapa or {})
        except Exception:
            self.mapa_fr = {}

    def _fr_del_dia(self, t: int) -> float | None:
        if not self.mapa_fr:
            return None
        return float(self.mapa_fr.get(int(t) // 86_400_000, self.ivars["fr"]))

    def _nacer(self, apertura: float) -> None:
        v = self.ivars
        self.oficio = Igris(
            apertura,
            paso=v["paso"],
            fr=float(v["fr"]),
            usar_mental=v["usar_mental"],
            usar_ola=v["usar_ola"],
            ola_caida=v["ola_caida"],
            sube_1=v["sube_1"],
            baja_1=v["baja_1"],
            pct_1=v["pct_1"],
            sube_2=v["sube_2"],
            baja_2=v["baja_2"],
            pct_2=v["pct_2"],
            sube_3=v["sube_3"],
            baja_3=v["baja_3"],
            pct_3=v["pct_3"],
            min_ajuste_usd=v["min_ajuste_usd"],
            peaje=self.peaje,
            base_margen=v["base_margen"],
        )

    def _frentes(self) -> dict[str, Any]:
        return dict(getattr(self.capitan, "vivos", None) or {})

    def _beru_al_dia(self, minuto: int) -> bool:
        minutos = getattr(self.capitan, "_minuto", None) or {}
        mudos = getattr(self.capitan, "_sin_velas", None) or set()
        for santo in self._frentes():
            if santo in mudos:
                continue
            if int(minutos.get(santo) or 0) < minuto:
                return False
        return True

    def exposicion(self) -> tuple[float, float]:
        real = 0.0
        mental = 0.0
        for frente in self._frentes().values():
            largo = float(frente.monedas_largo())
            corto = float(frente.monedas_corto())
            real += (largo - corto) * float(getattr(frente, "ultimo_cierre", 0) or 0)
            mental += float(_masa_mental_caza(getattr(frente, "caza", None)))
        return real, mental

    def _base(self, billetera: float) -> float:
        modo = self.ivars.get("base_margen")
        if modo == "inicial":
            if self.inicial is None:
                self.inicial = billetera
            return float(self.inicial)
        return billetera

    def caminar(self, vela: dict[str, Any], billetera: float) -> dict[str, Any] | None:
        t = int(vela.get("t") or 0)
        cierre = float(vela.get("c") or 0)
        if self.oficio is None or t <= self.ultimo_minuto or cierre <= 0:
            return None
        real, mental = self.exposicion()
        antes = self.oficio._firmado_actual()
        _pnl, _fee, _vol, info = self.oficio.ver_meta(
            cierre,
            real_neto_usd=real,
            mental_neto_usd=mental,
            margen_base_usd=self._base(billetera),
            fr_actual=self._fr_del_dia(t),
        )
        self.ultimo_minuto = t
        self.precio_btc = cierre
        if info is not None:
            despues = self.oficio._firmado_actual()
            self.ordenes_preparadas.append(self.preparar_orden(info, antes, despues, cierre))
            self.ordenes_preparadas = self.ordenes_preparadas[-50:]
        return info

    def preparar_orden(self, info: dict[str, Any], antes: float, despues: float, precio: float) -> dict[str, Any]:
        """Prepara el ajuste de BTC_USDT y fija la posición que Igris quiere en OKX."""
        cambio = despues - antes
        dolares = abs(cambio)
        manos = bool(getattr(config, "OKX_MANOS", False))
        precio_ajuste = float(info.get("precio") or precio or 0)
        if abs(despues) <= 1e-9:
            self.objetivo_contratos = 0
        elif precio_ajuste > 0 and self.tam_contrato > 0:
            self.objetivo_contratos = igris_manos_okx.contratos_objetivo(
                despues, precio_ajuste, self.tam_contrato,
            )
        return {
            "contrato": igris_manos_okx.CONTRATO,
            "lado": "Buy" if cambio > 0 else "Sell",
            "dolares": round(dolares, 4),
            "monedas_btc": round(dolares / precio, 8) if precio > 0 else 0.0,
            "precio": precio,
            "motivo": info.get("motivo"),
            "positionMode": 2,
            "manos": "abiertas" if manos else "cerradas",
            "enviada": False,
            "objetivo_contratos": self.objetivo_contratos,
            "posicion_papel_usd": round(despues, 6),
        }

    def foto(self) -> dict[str, Any]:
        if self.oficio is None:
            return {
                "vivo": False,
                "texto": self.aviso or "Igris nuevo está esperando la primera vela cerrada de BTC en OKX.",
                "clase": "papel",
            }
        foto = dict(_foto_igris(self.oficio, self.precio_btc) or {})
        foto["vivo"] = True
        foto["clase"] = "papel"
        foto["contrato"] = igris_manos_okx.CONTRATO
        foto["objetivo_contratos"] = self.objetivo_contratos
        if self.ultimo_envio:
            foto["envio"] = self.ultimo_envio
        foto["minuto"] = self.ultimo_minuto
        if self.oficio.lado is None or self.oficio.cara <= 1e-8:
            if int(self.oficio.escalon) == 0:
                foto["texto"] = "Igris nuevo está en marcha en OKX y espera en el escalón 0, por debajo de su umbral de despertar."
            elif self.oficio.ola_cortada:
                foto["texto"] = "Igris nuevo está en marcha en OKX, sin posición porque la ola está cortada."
            else:
                foto["texto"] = "Igris nuevo está en marcha en OKX, sin posición."
        else:
            lado = "corta" if self.oficio.lado == "short" else "larga"
            foto["texto"] = f"Igris nuevo está en marcha en OKX, con una posición {lado} en BTC."
        if self.aviso:
            foto["texto"] += " " + self.aviso
        if self.ordenes_preparadas:
            foto["ultima_orden_preparada"] = self.ordenes_preparadas[-1]
        foto["manos"] = bool(getattr(config, "OKX_MANOS", False))
        return foto

    def publicar(self) -> None:
        lienzo_marcas.publicar_igris(self.foto())

    def abrir(self) -> None:
        self.de_baja = False

    def camina(self) -> bool:
        return self.oficio is not None

    def _leer_contrato(self) -> None:
        try:
            detalle = igris_manos_okx.detalle_contrato()
        except Exception:
            return
        tam = float(detalle.get("contractSize") or 0)
        if tam > 0:
            self.tam_contrato = tam
        leva = float(detalle.get("maxLeverage") or 0)
        if leva > 0:
            self.apalancamiento = int(leva)

    def _objetivo_actual(self) -> int:
        if self.objetivo_contratos is not None:
            return int(self.objetivo_contratos)
        if self.oficio is None:
            return 0
        firmado = float(self.oficio._firmado_actual())
        if abs(firmado) <= 1e-9 or self.precio_btc <= 0:
            self.objetivo_contratos = 0
        else:
            precio = float(getattr(self.oficio, "entrada", 0) or 0) or self.precio_btc
            self.objetivo_contratos = igris_manos_okx.contratos_objetivo(firmado, precio, self.tam_contrato)
        return int(self.objetivo_contratos)

    async def _orden_anterior_terminada(self) -> bool:
        pendiente = self.envio_pendiente
        if not pendiente:
            return True
        oid = str(pendiente.get("order_id") or "")
        sello = str(pendiente.get("sello") or "")
        if not oid and sello:
            try:
                fila = await asyncio.to_thread(
                    okx_api.orden_por_cliente,
                    config.OKX_API_KEY or "",
                    config.OKX_API_SECRET or "",
                    "BTC-USDT-SWAP",
                    sello,
                )
            except Exception:
                return False
            if not fila:
                self.envio_pendiente = None
                return True
            oid = str(fila.get("ordId") or "")
            pendiente["order_id"] = oid
            if str(fila.get("state") or "") == "filled":
                self.envio_pendiente = None
                return True
            return False
        if not oid:
            return False
        try:
            data = await asyncio.to_thread(
                okx_api.orden_por_id,
                config.OKX_API_KEY or "",
                config.OKX_API_SECRET or "",
                "BTC-USDT-SWAP",
                oid,
            )
        except Exception:
            # Lectura incierta: no se da la orden por terminada.
            return False
        estado = int(data.get("state") or 0) if isinstance(data, dict) else 0
        if isinstance(data, dict) and data.get("parcial"):
            # La parte llenada ya está en la casa. El siguiente ajuste mide lo que falta.
            self.ultimo_envio = "OKX llenó solo una parte del ajuste de BTC_USDT de Igris."
            self.envio_pendiente = None
            self._sello_ajuste = ""
            return True
        if estado in (3, 4, 5):
            self.envio_pendiente = None
            return True
        if time.time() - float(pendiente.get("ts") or 0) > 30 and oid:
            try:
                await asyncio.to_thread(
                    okx_api.post_privado,
                    "/api/v5/trade/cancel-order",
                    config.OKX_API_KEY or "",
                    config.OKX_API_SECRET or "",
                    {"instId": "BTC-USDT-SWAP", "ordId": oid},
                )
            except Exception:
                return False
            pendiente["ts"] = time.time()
        return False

    async def ajustar_mexc(self) -> None:
        """Acerca BTC_USDT en OKX a la posición de Igris. Con las manos cerradas solo la prepara."""
        if self.oficio is None:
            return
        from core import alto
        if alto.pedido():
            return
        objetivo = self._objetivo_actual()
        manos = bool(getattr(config, "OKX_MANOS", False))
        if not manos:
            posiciones: list[dict[str, Any]] = []
            actual_conocido = False
        else:
            if time.time() < float(self._espera_hasta or 0):
                return
            if not await self._orden_anterior_terminada():
                return
            leidas = await asyncio.to_thread(igris_manos_okx.posiciones_btc)
            if leidas is None:
                self.ultimo_envio = "OKX no dejó leer la posición de BTC_USDT de Igris."
                return
            posiciones = leidas
            actual_conocido = True
            if self.bridge is not None:
                modo = await self.bridge.asegurar_una_via()
                if not modo.get("disparar"):
                    self.ultimo_envio = str(modo.get("motivo") or "OKX no está en una sola vía.")
                    return
        if not actual_conocido:
            self.ultimo_envio = (
                f"Igris prepara BTC_USDT hacia {objetivo} contratos. "
                "Con las manos cerradas no lo manda."
            )
            return
        ordenes = igris_manos_okx.plan_ajuste(objetivo, posiciones, self.tam_contrato)
        if not ordenes:
            self.ultimo_envio = f"BTC_USDT en OKX coincide con Igris: {objetivo} contratos."
            return
        for cuerpo in ordenes:
            import uuid
            sello = str(getattr(self, "_sello_ajuste", "") or "") or ("I" + uuid.uuid4().hex)[:32]
            self._sello_ajuste = sello
            resultado = await asyncio.to_thread(
                igris_manos_okx.enviar, cuerpo, self.apalancamiento or None, sello,
            )
            sello = str(getattr(resultado, "link_id", "") or sello)
            self._sello_ajuste = sello
            if not getattr(resultado, "exito", False):
                self.ultimo_envio = "OKX no confirmó el ajuste de BTC_USDT de Igris: " + str(
                    getattr(resultado, "mensaje", "") or ""
                )[:160]
                self._espera_hasta = time.time() + 5.0
                oid = str(getattr(resultado, "order_id", "") or "")
                self.envio_pendiente = {"order_id": oid, "sello": sello, "ts": time.time()}
                if (getattr(resultado, "datos", None) or {}).get("parcial"):
                    self.ultimo_envio = "OKX llenó solo una parte del ajuste de BTC_USDT."
                return
            self._sello_ajuste = ""
            self.envio_pendiente = {
                "order_id": str(getattr(resultado, "order_id", "") or ""),
                "sello": sello,
                "ts": time.time(),
            }
            self.ultimo_envio = f"Igris mandó el ajuste de BTC_USDT: {int(cuerpo.get('vol') or 0)} contratos."
            # Una orden a la vez: la siguiente sale cuando OKX confirme esta.
            return

    async def vigilar(self) -> None:
        await asyncio.to_thread(self._cargar_fr)
        await asyncio.to_thread(self._leer_contrato)
        await asyncio.to_thread(self.publicar)
        from core import alto
        velas_guardadas: list[dict[str, Any]] = []
        while True:
            if alto.pedido():
                return
            ahora = okx_api.ahora_ms()
            cierre = ahora - (ahora % MINUTO) - MINUTO
            if self.ultimo_minuto >= cierre and not self.envio_pendiente:
                espera = ((ahora // MINUTO) + 1) * MINUTO / 1000 + 2 - (okx_api.ahora_ms() / 1000.0)
                await asyncio.sleep(max(1.0, espera))
                continue
            if not velas_guardadas or int(velas_guardadas[-1].get("t") or 0) < cierre:
                try:
                    velas_guardadas = await asyncio.to_thread(lienzo_vivo.minutos_cerrados, "BTC", None, 30)
                except Exception:
                    self.aviso = "OKX no dio las velas de BTC."
                    await asyncio.to_thread(self.publicar)
                    await asyncio.sleep(5)
                    continue
            velas = velas_guardadas
            if not velas:
                await asyncio.sleep(5)
                continue
            try:
                billetera = await asyncio.to_thread(_billetera)
                self.aviso = ""
            except Exception:
                self.aviso = "OKX no dejó leer el dinero de la cuenta, así que Igris espera para medir su umbral."
                await asyncio.to_thread(self.publicar)
                await asyncio.sleep(5)
                continue

            if self.oficio is None:
                ultima = velas[-1]
                apertura = float(ultima.get("o") or ultima.get("c") or 0)
                if apertura > 0:
                    self._nacer(apertura)
                    self.ultimo_minuto = int(ultima.get("t") or 0) - MINUTO

            pendientes = [v for v in velas if int(v.get("t") or 0) > self.ultimo_minuto]
            for vela in pendientes:
                t = int(vela.get("t") or 0)
                if t + MINUTO > okx_api.ahora_ms():
                    break
                if not self._beru_al_dia(t):
                    break
                self.caminar(vela, billetera)
            try:
                await self.ajustar_mexc()
            except Exception as exc:
                self.ultimo_envio = "No se pudo ajustar BTC_USDT de Igris: " + str(exc)[:160]
            await asyncio.to_thread(sello_papel.guardar_igris, self)
            await asyncio.to_thread(self.publicar)
            await asyncio.sleep(3)
