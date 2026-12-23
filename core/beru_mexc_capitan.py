"""Al encender, Beru lee el dinero de OKX y despierta los santos del ranking final oficial que caben.

Cada santo lleva el frente de papel: Cazador, viaje, Reloj e Iron.
Camina el minuto cerrado. No usa el Beru de rango.
Al despertar, las manos de OKX quedan abiertas y el papel se acerca a la cuenta.
"""
from __future__ import annotations

import asyncio
import json
import math
import time
from pathlib import Path
from typing import Any

import core.config as config
from core import apalancamiento_okx
from core import lienzo_marcas
from core import lienzo_vivo
from core import lote_okx
from core import okx_api
from core import okx_subranking
from core import papel_vivo
from core import sello_papel


RANKING_FINAL = (
    Path(__file__).resolve().parents[1]
    / "calculadora de papel"
    / "coliseo_resultados"
    / "subranking_escudos.json"
)


def _niveles_finales() -> list[str]:
    """Los santos del ranking final oficial, en el orden de sus niveles."""
    try:
        data = json.loads(RANKING_FINAL.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    filas = [
        f for f in (data.get("filas") or [])
        if isinstance(f, dict) and f.get("candidata") == "si" and f.get("santo")
    ]
    filas.sort(key=lambda f: int(f.get("puesto_candidata") or 0))
    return [str(f["santo"]).upper() for f in filas]


def ranking() -> list[dict[str, Any]]:
    """Solo los del ranking final. El contrato y el margen salen del subranking de OKX."""
    por_santo = {
        str(row.get("santo") or "").upper(): row
        for row in (okx_subranking.cargar().get("santos") or [])
        if isinstance(row, dict) and row.get("santo") and row.get("margen") is not None
    }
    return [por_santo[santo] for santo in _niveles_finales() if santo in por_santo]


def santos_del_cupo(dinero: float) -> list[dict[str, Any]]:
    """Recorre los niveles finales. Si uno no cabe, sigue con el siguiente que sí quepa."""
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
    usdt = okx_api.activo_usdt(config.OKX_API_KEY or "", config.OKX_API_SECRET or "")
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
        # Fracción de cada cierre que no alcanzó el lote de OKX.
        self._ollita_cierre: dict[tuple[str, str], float] = {}
        self.ordenes_preparadas: list[dict[str, Any]] = []
        self._pendiente_plano: set[str] = set()
        self._por_enviar: dict[str, list[dict[str, Any]]] = {}
        # Tras un rechazo, ese santo espera antes de volver a pedir.
        self._espera_hasta: dict[str, float] = {}
        # Si el papel y OKX no cuadran, ese santo no vuelve a mandar manos.
        self._manos_trabadas: set[str] = set()
        self.santos_retomados = sello_papel.cargar_beru(self)
        self._papel_alineado = False

    def _frente_de(self, santo: str) -> str:
        fila = okx_subranking.fila_de(santo)
        if fila and fila.get("frente"):
            return str(fila["frente"])
        return okx_api.frente_lineal(santo)

    def _precio(self, santo: str) -> float:
        frente = self._frente_de(santo)
        if hasattr(self.tank, "precio_de"):
            return float(self.tank.precio_de(frente) or 0)
        return 0.0

    def _publicar(self, santo: str, frente: Any, hechos: list[dict[str, Any]] | None = None) -> None:
        foto = papel_vivo.foto_frente(frente)
        precio = float(getattr(frente, "ultimo_cierre", 0) or 0)
        flotante = float(frente.flotante_en(precio)) if precio > 0 else 0.0
        cuenta = float(self.bolsa.get("aire") or 0)
        foto["margen"] = {
            "monedas": frente.monedas_largo() - frente.monedas_corto(),
            "aire": cuenta if cuenta > 0 else None,
            "flotante": flotante,
            "realizado": float(getattr(frente, "realizado_caza", 0) or 0)
            + float(getattr(frente, "realizado_beru", 0) or 0)
            + float(getattr(frente, "realizado_iron", 0) or 0),
            "comisiones": float(getattr(frente, "comisiones", 0) or 0),
            "precio": precio,
        }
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
        apertura = float(vela.get("o") or 0)
        manos = bool(getattr(config, "OKX_MANOS", False))
        hechos = papel_vivo.caminar_pulso(
            frente, lo, hi, cl, t, self.bolsa, manos=manos,
            solo_cuidado=bool(getattr(frente, "solo_cuidado", False)),
            apertura=apertura if apertura > 0 else None,
        )
        if not manos:
            for hecho in hechos:
                if hecho.get("que") not in ("espera", "wake"):
                    hecho["manos"] = "cerradas"
        plano = frente.monedas_largo() <= 1e-8 and frente.monedas_corto() <= 1e-8
        for hecho in hechos:
            hecho["papel_plano"] = plano
            hecho["minuto"] = t
        if plano:
            self._pendiente_plano.add(nombre)
        self._minuto[nombre] = t
        self._publicar(nombre, frente, hechos)
        return hechos

    def _guardar_preparada(self, orden: dict[str, Any]) -> None:
        self.ordenes_preparadas.append(orden)
        self.ordenes_preparadas = self.ordenes_preparadas[-200:]

    def cierre_con_ollita(self, santo: str, orden: dict[str, Any]) -> dict[str, Any]:
        """Junta el cierre con la fracción guardada y deja salir solo contratos enteros."""
        nombre = str(santo or "").upper()
        lado = str(orden.get("lado") or "LONG").upper()
        clave = (nombre, lado)
        pedido = float(orden.get("monedas") or 0) + float(self._ollita_cierre.get(clave) or 0)
        lote = lote_okx.contratos_desde_qty(pedido, nombre)
        salida = dict(orden)
        salida["monedas_papel"] = float(orden.get("monedas") or 0)
        if lote.get("ok"):
            entero = float(lote.get("qty_moneda") or 0)
            self._ollita_cierre[clave] = max(0.0, pedido - entero)
            salida["monedas"] = entero
            salida["contratos"] = lote.get("vol")
            salida["espera"] = False
        else:
            self._ollita_cierre[clave] = max(0.0, pedido)
            salida["monedas"] = 0.0
            salida["contratos"] = 0.0
            salida["espera"] = True
        salida["ollita"] = self._ollita_cierre[clave]
        salida["santo"] = nombre
        return salida

    def cierre_mega(self, santo: str, orden: dict[str, Any], hecho: dict[str, Any]) -> dict[str, Any]:
        """Mega Iron: cierre completo, lo más preciso que permitan los contratos enteros."""
        nombre = str(santo or "").upper()
        lado = str(orden.get("lado") or "LONG").upper()
        clave = (nombre, lado)
        papel = float(orden.get("monedas") or 0)
        queda = hecho.get("queda_lado")
        salida = dict(orden)
        salida["monedas_papel"] = papel
        salida["santo"] = nombre
        if queda is not None and float(queda) <= 1e-8:
            # El Mega dejó ese lado del papel en cero: se cierra todo lo que siga abierto de ese lado en OKX.
            salida["cierre_completo"] = True
            salida["espera"] = False
            salida["ollita"] = float(self._ollita_cierre.get(clave) or 0)
            return salida
        pedido = papel + float(self._ollita_cierre.get(clave) or 0)
        filt = lote_okx.filtros_lote(nombre)
        paso = float(filt.get("qtyStep") or 0)
        minimo = float(filt.get("minOrderQty") or 0)
        if not filt.get("ok") or paso <= 0:
            return self.cierre_con_ollita(nombre, orden)
        contratos = math.floor(pedido / paso + 0.5)
        entero = contratos * paso
        if entero + 1e-12 < minimo or contratos <= 0:
            self._ollita_cierre[clave] = max(0.0, pedido)
            salida["monedas"] = 0.0
            salida["contratos"] = 0.0
            salida["espera"] = True
        else:
            if queda is not None:
                # No cerrar más de lo que el papel conserva más lo que el Mega cerró.
                tope = papel + float(queda)
                while entero > tope + 1e-9 and contratos > 0:
                    contratos -= 1
                    entero = contratos * paso
            if contratos <= 0 or entero + 1e-12 < minimo:
                self._ollita_cierre[clave] = max(0.0, pedido)
                salida["monedas"] = 0.0
                salida["contratos"] = 0.0
                salida["espera"] = True
            else:
                self._ollita_cierre[clave] = pedido - entero
                salida["monedas"] = entero
                salida["contratos"] = contratos
                salida["espera"] = False
        salida["cierre_completo"] = False
        salida["ollita"] = self._ollita_cierre.get(clave, 0.0)
        return salida

    async def _cerrar_lado_completo(self, santo: str, orden: dict[str, Any]) -> bool:
        """Cierra en OKX toda la posición abierta del lado del Mega. Devuelve si quedó resuelto."""
        nombre = str(santo or "").upper()
        lado = str(orden.get("lado") or "LONG").upper()
        if not bool(getattr(config, "OKX_MANOS", False)):
            orden["espera"] = True
            orden["motivo"] = "Mega Iron: cierre completo del lado. Con las manos cerradas no se consulta ni se cierra la posición en OKX."
            return True
        posiciones = await asyncio.to_thread(self._posicion_mexc, nombre)
        if posiciones is None:
            return False
        fila = okx_subranking.fila_de(nombre) or {}
        tam = float(fila.get("contractSize") or 0)
        escala = float(fila.get("escala") or 1) or 1.0
        quiere_largo = lado == "LONG"
        enviado = 0.0
        for pos in posiciones:
            largo = int(pos.get("positionType") or 0) == 1
            if largo != quiere_largo:
                continue
            vol = float(pos.get("holdVol") or 0)
            monedas = vol * tam / escala if tam > 0 else 0.0
            if monedas <= 0 or self.bridge is None:
                continue
            if not orden.get("sello"):
                import uuid
                orden["sello"] = ("B" + uuid.uuid4().hex)[:32]
                sello_papel.guardar_beru(self)
            if await self._orden_ya_llena(nombre, orden):
                orden["enviada"] = True
                enviado += monedas
                continue
            resultado = await self.bridge.place_order(
                nombre,
                "Sell" if largo else "Buy",
                monedas,
                order_type="Market",
                price=orden.get("precio") or 0,
                reduce_only=True,
                position_mode=2,
                link_id=orden.get("sello"),
            )
            orden["enviada"] = bool(getattr(resultado, "exito", False))
            orden["sello"] = str(getattr(resultado, "link_id", "") or orden.get("sello") or "")
            orden["monedas"] = monedas
            orden["contratos"] = vol
            if not orden["enviada"]:
                self._trabar(nombre, "OKX no confirmó el cierre completo del Mega.")
                return False
            enviado += monedas
        if enviado <= 0:
            orden["enviada"] = False
            orden["monedas"] = 0.0
            orden["motivo"] = "OKX no mostraba posición abierta de ese lado."
        self._ollita_cierre.pop((nombre, lado), None)
        return True

    def preparar_hechos(self, santo: str, hechos: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Prepara las órdenes de los hechos. Los cierres pasan por la ollita. No manda nada."""
        nombre = str(santo or "").upper()
        preparadas: list[dict[str, Any]] = []
        for hecho in hechos or []:
            orden = self.orden_de_hecho(nombre, hecho)
            if not orden:
                continue
            if orden.get("reduce_only") and not orden.get("espera"):
                if orden.get("que") == "mega":
                    orden = self.cierre_mega(nombre, orden, hecho)
                else:
                    orden = self.cierre_con_ollita(nombre, orden)
            orden["santo"] = nombre
            orden["minuto"] = hecho.get("minuto")
            preparadas.append(orden)
            self._guardar_preparada(orden)
        return preparadas

    def _posicion_mexc(self, santo: str) -> list[dict[str, Any]] | None:
        contrato = okx_subranking.contrato_de(santo)
        if not contrato:
            return None
        try:
            filas = okx_api.posiciones_abiertas(config.OKX_API_KEY or "", config.OKX_API_SECRET or "", contrato)
        except Exception:
            return None
        return [
            p for p in filas
            if str(p.get("symbol") or "").upper() == contrato.upper() and float(p.get("holdVol") or 0) > 0
        ]

    async def _cerrar_resto_si_plano(self, santo: str) -> None:
        """Si el papel quedó en cero y había fracción guardada, cierra lo que siga abierto de ese santo."""
        nombre = str(santo or "").upper()
        if nombre not in self._pendiente_plano:
            return
        frente = self.vivos.get(nombre)
        if frente is not None and (frente.monedas_largo() > 1e-8 or frente.monedas_corto() > 1e-8):
            self._pendiente_plano.discard(nombre)
            return
        guardado = sum(v for (s, _), v in self._ollita_cierre.items() if s == nombre)
        if guardado <= 1e-12:
            self._pendiente_plano.discard(nombre)
            return
        manos = bool(getattr(config, "OKX_MANOS", False))
        if not manos:
            if not any(o.get("santo") == nombre and o.get("que") == "resto_plano" for o in self.ordenes_preparadas):
                self._guardar_preparada({
                    "santo": nombre,
                    "que": "resto_plano",
                    "reduce_only": True,
                    "ollita": guardado,
                    "espera": True,
                    "motivo": "El papel quedó en cero. Con las manos cerradas no se consulta ni se cierra el resto en OKX.",
                })
            return
        posiciones = await asyncio.to_thread(self._posicion_mexc, nombre)
        if posiciones is None:
            return
        fila = okx_subranking.fila_de(nombre) or {}
        tam = float(fila.get("contractSize") or 0)
        escala = float(fila.get("escala") or 1) or 1.0
        for pos in posiciones:
            vol = float(pos.get("holdVol") or 0)
            largo = int(pos.get("positionType") or 0) == 1
            monedas = vol * tam / escala if tam > 0 else 0.0
            if monedas <= 0 or self.bridge is None:
                continue
            import uuid
            sello = ("B" + uuid.uuid4().hex)[:32]
            resultado = await self.bridge.place_order(
                nombre,
                "Sell" if largo else "Buy",
                monedas,
                order_type="Market",
                price=0,
                reduce_only=True,
                position_mode=2,
                link_id=sello,
            )
            self._guardar_preparada({
                "santo": nombre,
                "que": "resto_plano",
                "reduce_only": True,
                "monedas": monedas,
                "contratos": vol,
                "lado": "LONG" if largo else "SHORT",
                "sello": str(getattr(resultado, "link_id", "") or sello),
                "enviada": bool(getattr(resultado, "exito", False)),
            })
            if not getattr(resultado, "exito", False):
                self._trabar(nombre, "OKX no confirmó el cierre del resto.")
                return
        for clave in [c for c in self._ollita_cierre if c[0] == nombre]:
            self._ollita_cierre.pop(clave, None)
        self._pendiente_plano.discard(nombre)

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
        # La orden de la caza es completa: lo que descuenta del lado contrario y lo que abre del lado nuevo.
        # En toma y red, "monedas" solo guarda lo que quedó abierto, así que la orden sale de los dólares.
        if que in ("toma", "red") and hecho.get("dolares") and precio > 0:
            monedas = float(hecho["dolares"]) / precio
        elif monedas <= 1e-12 and hecho.get("dolares") and precio > 0:
            monedas = float(hecho["dolares"]) / precio
        if monedas <= 1e-12 or precio <= 0:
            return None
        cierre = que in ("suelta", "toque", "mega", "tramo")
        if que in ("toma", "red", "sangre"):
            # El lado del hecho ya es el lado nuevo. En OKX la pata es una: descuenta y, si sobra, voltea.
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
            lote = lote_okx.contratos_desde_qty(monedas, santo)
            if not lote.get("ok"):
                return {"que": que, "lado": lado, "espera": True, "monedas": 0.0, "side": "", "reduce_only": False}
            qty = float(lote.get("qty_moneda") or 0)
        leva = 0.0 if reduce else apalancamiento_okx.maximo(santo)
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

    def _trabar(self, santo: str, motivo: str) -> None:
        nombre = str(santo or "").upper()
        self._manos_trabadas.add(nombre)
        self._espera_hasta[nombre] = time.time() + 5.0
        if self.bel:
            asyncio.get_event_loop().create_task(
                self.bel.anotar("BERU", "CASA_DESCUADRE", f"{nombre}: {motivo}"[:180])
            )

    def _en_espera(self, santo: str) -> bool:
        return time.time() < float(self._espera_hasta.get(str(santo or "").upper()) or 0)

    async def _orden_ya_llena(self, santo: str, orden: dict[str, Any]) -> bool:
        sello = str(orden.get("sello") or "")
        if not sello or self.bridge is None:
            return False
        vista = await self.bridge.get_order_status(santo, link_id=sello)
        return bool(getattr(vista, "exito", False))

    def _monedas_casa(self, santo: str) -> tuple[float, float] | None:
        """Long y short que OKX muestra de ese santo. None si la casa no dejó leer."""
        filas = self._posicion_mexc(santo)
        if filas is None:
            return None
        fila = okx_subranking.fila_de(santo) or {}
        tam = float(fila.get("contractSize") or 0)
        escala = float(fila.get("escala") or 1) or 1.0
        largo = corto = 0.0
        for pos in filas:
            monedas = float(pos.get("holdVol") or 0) * tam / escala if tam > 0 else 0.0
            if int(pos.get("positionType") or 0) == 1:
                largo += monedas
            else:
                corto += monedas
        return largo, corto

    async def cuadrar_santo(self, santo: str) -> bool:
        """Compara el papel con OKX. Si no cuadran, traba las manos de ese santo."""
        nombre = str(santo or "").upper()
        if not bool(getattr(config, "OKX_MANOS", False)):
            return True
        frente = self.vivos.get(nombre)
        if frente is None:
            return True
        casa = await asyncio.to_thread(self._monedas_casa, nombre)
        if casa is None:
            # No se inventa un cero. Si ya estaba trabado, sigue trabado.
            return nombre not in self._manos_trabadas
        paso = float(lote_okx.paso_moneda(nombre) or 0) or 1e-8
        # OKX está en una sola vía: la casa muestra el neto, no las dos legiones a la vez.
        papel_neto = float(frente.monedas_largo() or 0) - float(frente.monedas_corto() or 0)
        casa_neto = float(casa[0] or 0) - float(casa[1] or 0)
        if abs(casa_neto - papel_neto) > paso + 1e-8:
            self._trabar(
                nombre,
                f"papel neto {papel_neto:.8f} · casa neto {casa_neto:.8f}",
            )
            return False
        self._manos_trabadas.discard(nombre)
        return True

    async def _mandar_manos(self, santo: str, hechos: list[dict[str, Any]]) -> None:
        """Cuando las manos se abran, cada hecho sale por el puente y se confirma en OKX."""
        if self.bridge is None or not okx_subranking.contrato_de(santo):
            return
        if not bool(getattr(config, "OKX_MANOS", False)):
            self.preparar_hechos(santo, hechos)
            await self._cerrar_resto_si_plano(santo)
            return
        if santo in self._manos_trabadas and not await self.cuadrar_santo(santo):
            self.preparar_hechos(santo, hechos)
            return
        if await asyncio.to_thread(self._monedas_casa, santo) is None:
            pendientes = list(self._por_enviar.get(santo) or [])
            pendientes.extend(self.preparar_hechos(santo, hechos))
            self._por_enviar[santo] = [o for o in pendientes if not o.get("espera")]
            return
        if self._en_espera(santo):
            pendientes = list(self._por_enviar.get(santo) or [])
            pendientes.extend(self.preparar_hechos(santo, hechos))
            self._por_enviar[santo] = [o for o in pendientes if not o.get("espera")]
            return
        pendientes = list(self._por_enviar.pop(santo, []))
        pendientes.extend(self.preparar_hechos(santo, hechos))
        for i, orden in enumerate(pendientes):
            if orden.get("cierre_completo"):
                resuelto = await self._cerrar_lado_completo(santo, orden)
                if not resuelto:
                    self._por_enviar.setdefault(santo, []).extend(
                        o for o in pendientes[i:] if not o.get("espera")
                    )
                    return
                continue
            if orden.get("espera"):
                continue
            if not orden.get("sello"):
                import uuid
                orden["sello"] = ("B" + uuid.uuid4().hex)[:32]
                sello_papel.guardar_beru(self)
            if await self._orden_ya_llena(santo, orden):
                orden["enviada"] = True
                continue
            resultado = await self.bridge.place_order(
                santo,
                orden["side"],
                orden["monedas"],
                order_type="Market",
                price=orden["precio"],
                reduce_only=orden["reduce_only"],
                leverage=orden.get("leverage"),
                position_mode=orden.get("positionMode"),
                link_id=orden.get("sello"),
            )
            orden["sello"] = str(getattr(resultado, "link_id", "") or orden.get("sello") or "")
            orden["enviada"] = bool(getattr(resultado, "exito", False))
            if not orden["enviada"]:
                # Apertura o cierre: se guarda esta y las que venían detrás.
                # Antes de reenviar se pregunta por el nombre propio de la orden.
                self._espera_hasta[santo] = time.time() + 5.0
                self._por_enviar.setdefault(santo, []).extend(
                    o for o in pendientes[i:] if not o.get("espera")
                )
                return
        await self._cerrar_resto_si_plano(santo)
        await self.cuadrar_santo(santo)

    async def _pedir_minutos(self, santos: list[str], tope: int = 4) -> dict[str, list[dict[str, Any]] | None]:
        """Lee las velas por campamentos de 8 santos, en el orden del ranking.

        Dentro de cada campamento hay un tope chico de lecturas a la vez.
        El campamento siguiente empieza cuando termina el anterior.
        Si OKX no da las velas, ese santo queda en None.
        Todos los campamentos se juntan antes de caminar el minuto, así que
        cada santo camina el mismo minuto cerrado.
        """
        sem = asyncio.Semaphore(max(1, int(tope)))
        salida: dict[str, list[dict[str, Any]] | None] = {}

        async def _uno(santo: str) -> None:
            async with sem:
                try:
                    salida[santo] = await asyncio.to_thread(lienzo_vivo.minutos_cerrados, santo)
                except Exception:
                    salida[santo] = None

        campamento = 8
        for inicio in range(0, len(santos), campamento):
            grupo = santos[inicio:inicio + campamento]
            await asyncio.gather(*(_uno(s) for s in grupo))
        return salida

    def _espera_al_minuto(self) -> float:
        ahora = time.time()
        cierre = (int(ahora) // 60 + 1) * 60 + 2
        return max(1.0, cierre - ahora)

    async def alinear_papel_con_okx(self) -> bool:
        """Si las manos ya están abiertas, OKX queda con las mismas monedas que el papel."""
        if self._papel_alineado or self.bridge is None or not bool(getattr(config, "OKX_MANOS", False)):
            return True
        modo = await self.bridge.asegurar_una_via()
        if not modo.get("disparar"):
            return False
        nombres = list(self.vivos)
        for inicio in range(0, len(nombres), 8):
            for santo in nombres[inicio:inicio + 8]:
                frente = self.vivos.get(santo)
                if frente is None:
                    continue
                papel = float(frente.monedas_largo() or 0) - float(frente.monedas_corto() or 0)
                posiciones = await asyncio.to_thread(self._posicion_mexc, santo)
                if posiciones is None:
                    return False
                fila = okx_subranking.fila_de(santo) or {}
                tam = float(fila.get("contractSize") or 0)
                escala = float(fila.get("escala") or 1) or 1.0
                real = 0.0
                for pos in posiciones:
                    vol = float(pos.get("holdVol") or 0)
                    monedas = vol * tam / escala if tam > 0 else 0.0
                    real += monedas if int(pos.get("positionType") or 0) == 1 else -monedas
                diff = papel - real
                paso = float(lote_okx.paso_moneda(santo) or 0)
                if paso <= 0 or abs(diff) + 1e-9 < paso:
                    continue
                lote = lote_okx.contratos_desde_qty(abs(diff), santo)
                if not lote.get("ok"):
                    continue
                qty = float(lote.get("qty_moneda") or 0)
                reduce = (real > 0 and diff < 0 and papel >= -1e-9) or (real < 0 and diff > 0 and papel <= 1e-9)
                resultado = await self.bridge.place_order(
                    santo,
                    "Buy" if diff > 0 else "Sell",
                    qty,
                    order_type="Market",
                    price=0,
                    reduce_only=reduce,
                    position_mode=2,
                )
                if not getattr(resultado, "exito", False):
                    if self.bel:
                        await self.bel.anotar("BERU", "MANOS", f"{santo} no alineó: {getattr(resultado, 'mensaje', '')}"[:160])
                    return False
                if self.bel:
                    await self.bel.anotar("BERU", "MANOS", f"{santo} alineó {qty:.4f} monedas hacia el papel")
        self._papel_alineado = True
        return True

    async def vigilar(self) -> None:
        visto_cierre = 0
        while True:
            if bool(getattr(config, "OKX_MANOS", False)) and not self._papel_alineado:
                try:
                    await self.alinear_papel_con_okx()
                except Exception as exc:
                    if self.bel:
                        await self.bel.anotar("BERU", "MANOS", str(exc)[:160])
                if not self._papel_alineado:
                    await asyncio.sleep(5)
                    continue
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
                fila = okx_subranking.fila_de(santo) or {}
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
            manos = bool(getattr(config, "OKX_MANOS", False))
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
                        fila = okx_subranking.fila_de(santo) or {}
                        await self.bel.anotar("BERU", "WAKE_MEXC", f"{santo} margen {float(fila.get('margen') or 0):.2f}")
                    hechos = self.caminar_minutos(santo, velas, solo_ultimo=True)
                else:
                    hechos = self.caminar_minutos(santo, velas, solo_ultimo=False)
                    if santo not in caben and not self._tiene_monedas(santo):
                        self.dormir_santo(santo)
                if hechos or santo in self._pendiente_plano or santo in self._por_enviar:
                    await self._mandar_manos(santo, hechos)
                # Guardar después de cada santo: si el despertar se interrumpe,
                # el siguiente arranque no vuelve a recorrer minutos ya enviados.
                sello_papel.guardar_beru(self)
                if hechos and self.bel and not manos:
                    await self.bel.anotar("BERU", "PAPEL", f"{santo} hechos {len(hechos)} manos=no")
            if despertaron and self.bel:
                await self.bel.anotar("BERU", "CUPO", f"despertaron {despertaron} · vivos {len(self.vivos)} · caben {len(cupo)}")
            if manos:
                vivos = list(self.vivos)
                sem = asyncio.Semaphore(4)

                async def _cuadrar(santo: str) -> None:
                    async with sem:
                        await self.cuadrar_santo(santo)

                for inicio in range(0, len(vivos), 8):
                    campamento = vivos[inicio:inicio + 8]
                    await asyncio.gather(*(_cuadrar(s) for s in campamento))
            sello_papel.guardar_beru(self)
            if not fallo:
                visto_cierre = cierre_actual
                await asyncio.sleep(self._espera_al_minuto())
            else:
                await asyncio.sleep(5)
