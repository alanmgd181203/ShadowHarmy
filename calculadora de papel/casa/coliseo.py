"""Coliseo ligero de la casa de papel — evaluación rápida sin gráfica.

Usa exactamente la misma lógica de ``Cazador``, ``Libro``, ``LegionIron``,
``Reloj`` e ``Igris`` que ``casa.puerta._racha_caza`` (y la misma fórmula de
equity/MM de Bybit UTA cruzado), pero omite la construcción de fotos, vistas,
registros de eventos y objetos ``AccountState`` por vela para correr cientos de
monedas de 1 minuto en paralelo.

El campamento vivo no se toca.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import statistics
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from casa.beru import suelo_de_lo_abierto
from casa.caza import Cazador
from casa.igris import Igris
from casa.iron import LegionIron, factor_de_ganancia, ganancia_fraccion
from casa.marea import serie_fr_local
from casa.puerta import (
    _aplicar_orden_neta,
    _cerrar_lotes_promedio,
    _gaps_iron,
    _masa_mental_caza,
    _mirar_reloj,
    _paso_reloj,
    _tramo_iron,
    _vaciar_lotes,
    _vaciar_lotes_corto,
    _vars_beru,
    _vars_igris,
)
from casa.viaje import Libro

_MS_DIA = 86_400_000
_MS_7D = 7 * _MS_DIA
_TRADFI_CONOCIDOS = frozenset(
    {
        "XAU",
        "XAUT",
        "PAXG",
        "XAG",
        "XCU",
        "ZINC",
        "WTI",
        "BRENT",
        "CL",
        "NG",
        "QQQ",
        "TQQQ",
        "SPY",
        "SPX",
        "US30",
        "US500",
        "US100",
        "NAS100",
        "DXY",
        "COIN",
        "MSTR",
        "NVDA",
        "TSLA",
        "AAPL",
        "MSFT",
        "AMZN",
        "GOOGL",
        "META",
        "USDC",
        "USDT",
        "DAI",
        "FDUSD",
        "USDE",
        "TUSD",
    }
)

_RAIZ_PAPEL = Path(__file__).resolve().parent.parent
_DIR_DATOS = _RAIZ_PAPEL / "velas_1m" / "datos"
_DIR_SALIDA = _RAIZ_PAPEL.parent / "data" / "coliseo"
_DIR_RESULTADOS = _RAIZ_PAPEL / "coliseo_resultados"
_RUTA_TERCIOS = _RAIZ_PAPEL / "coliseo_tercios.json"

PILOTO_DEFAULT = [
    "BTC",
    "ETH",
    "LTC",
    "SOL",
    "XRP",
    "SUI",
    "BCH",
    "FIL",
    "FARTCOIN",
    "DOGE",
    "ADA",
    "AVAX",
    "BNB",
    "DOT",
    "UNI",
    "AAVE",
    "ARB",
    "WIF",
    "TRUMP",
    "MNT",
    "TRX",
    "XLM",
    "HBAR",
    "ZEC",
    "XMR",
    "XAU",
    "XAUT",
    "USDC",
    "COIN",
    "QQQ",
]


def _fecha_utc(t_ms: int | None) -> str:
    if not t_ms:
        return ""
    return dt.datetime.fromtimestamp(t_ms / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m-%d")


def _mes_utc(t_ms: int) -> str:
    return dt.datetime.fromtimestamp(t_ms / 1000.0, tz=dt.timezone.utc).strftime("%Y-%m")


def _eq_mm_bybit(
    bolsa: float,
    lotes: list[list[float]],
    lotes_corto: list[list[float]],
    mark: float,
    igris: Igris | None,
    btc_visto: float,
    mmr_fee: float,
) -> tuple[float, float]:
    upl = 0.0
    mm = 0.0
    for q, ent in lotes:
        if q > 1e-8:
            upl += (mark - ent) * q
            mm += (q * mark) * mmr_fee
    for q, ent in lotes_corto:
        if q > 1e-8:
            upl += (ent - mark) * q
            mm += (q * mark) * mmr_fee
    if igris is not None and igris.lado is not None and igris.cara > 1e-8 and btc_visto > 0.0:
        cara = igris.cara
        ent_b = igris.entrada
        if igris.lado == "long":
            upl += cara * (1.0 / ent_b - 1.0 / btc_visto) * btc_visto
        else:
            upl += cara * (1.0 / btc_visto - 1.0 / ent_b) * btc_visto
        mm += cara * mmr_fee
    return bolsa + upl, mm


def _sumar_monedas(lotes: list[list[float]]) -> float:
    total = 0.0
    for q, _ in lotes:
        if q > 1e-8:
            total += q
    return total


def _fusionar_episodios(episodios: list[dict[str, Any]], gap_ms: int = _MS_7D) -> list[dict[str, Any]]:
    if not episodios:
        return []
    orden = sorted(episodios, key=lambda x: x["t"])
    out: list[dict[str, Any]] = [dict(orden[0])]
    for ep in orden[1:]:
        if ep["t"] - out[-1]["t"] < gap_ms:
            if ep["dd"] > out[-1]["dd"]:
                out[-1] = dict(ep)
        else:
            out.append(dict(ep))
    out.sort(key=lambda x: x["dd"], reverse=True)
    return out


def _pearson(xs: list[float], ys: list[float]) -> tuple[float | None, float | None]:
    n = len(xs)
    if n < 5:
        return None, None
    mx = sum(xs) / n
    my = sum(ys) / n
    vx = 0.0
    vy = 0.0
    cov = 0.0
    for x, y in zip(xs, ys):
        dx = x - mx
        dy = y - my
        vx += dx * dx
        vy += dy * dy
        cov += dx * dy
    if vx <= 1e-18 or vy <= 1e-18:
        return None, None
    return cov / math.sqrt(vx * vy), cov / vx


def calcular_correlacion_btc(
    cierres_dia_santo: dict[int, float],
    cierres_dia_btc: dict[int, float],
) -> dict[str, Any]:
    dias = sorted(set(cierres_dia_santo.keys()) & set(cierres_dia_btc.keys()))
    if len(dias) < 6:
        return {
            "obs": 0,
            "corr_global": None,
            "beta_btc": None,
            "corr_mediana_mes": None,
            "meses_corr_alta": 0,
            "meses_corr_neg": 0,
            "meses_eval": 0,
        }
    rx_all: list[float] = []
    ry_all: list[float] = []
    por_mes: dict[str, tuple[list[float], list[float]]] = {}
    for i in range(1, len(dias)):
        d0, d1 = dias[i - 1], dias[i]
        if d1 - d0 != 1:
            continue
        b0, b1 = cierres_dia_btc[d0], cierres_dia_btc[d1]
        s0, s1 = cierres_dia_santo[d0], cierres_dia_santo[d1]
        if b0 <= 0 or s0 <= 0:
            continue
        rb = (b1 - b0) / b0
        rs = (s1 - s0) / s0
        rx_all.append(rb)
        ry_all.append(rs)
        mes = _mes_utc(d1 * _MS_DIA)
        bx, by = por_mes.setdefault(mes, ([], []))
        bx.append(rb)
        by.append(rs)
    corr_g, beta = _pearson(rx_all, ry_all)
    corrs_m: list[float] = []
    for mes, (bx, by) in por_mes.items():
        if len(bx) >= 12:
            cm, _ = _pearson(bx, by)
            if cm is not None:
                corrs_m.append(cm)
    return {
        "obs": len(rx_all),
        "corr_global": round(corr_g, 4) if corr_g is not None else None,
        "beta_btc": round(beta, 4) if beta is not None else None,
        "corr_mediana_mes": round(statistics.median(corrs_m), 4) if corrs_m else None,
        "meses_corr_alta": sum(1 for c in corrs_m if c >= 0.35),
        "meses_corr_neg": sum(1 for c in corrs_m if c <= 0.0),
        "meses_eval": len(corrs_m),
    }


def _btc_mov_72h(cierres_dia_btc: dict[int, float]) -> dict[int, float]:
    """Máximo cambio absoluto % de BTC en ventana de 3 días hasta cada día UTC."""
    dias = sorted(cierres_dia_btc.keys())
    out: dict[int, float] = {}
    for idx, d in enumerate(dias):
        ventana = [cierres_dia_btc[dias[j]] for j in range(max(0, idx - 3), idx + 1) if cierres_dia_btc[dias[j]] > 0]
        if len(ventana) >= 2:
            lo = min(ventana)
            hi = max(ventana)
            out[d] = (hi - lo) / lo if lo > 0 else 0.0
        else:
            out[d] = 0.0
    return out


def simular_velas(
    velas: list[dict[str, Any]],
    *,
    con_igris: bool = False,
    con_iron: bool = True,
    con_reloj: bool = True,
    bolsa_inicial: float = 10_000.0,
    ref_margen_igris: float = 10.0,
    piso_base_igris: float | None = 1.0,
    mmr: float = 0.005,
    peaje: float = 0.00055,
    btc_closes: dict[int, float] | None = None,
    btc_opens: dict[int, float] | None = None,
    mapa_fr: dict[int, float] | None = None,
    pedido_extra: dict[str, Any] | None = None,
    btc_mov72: dict[int, float] | None = None,
) -> dict[str, Any]:
    """Corre la simulación 1m exacta de ``_racha_caza`` (Bybit, sin fantasma)."""
    if not velas:
        raise ValueError("La cinta de velas está vacía.")

    pedido = dict(pedido_extra or {})
    diales = _vars_beru(pedido)
    sala = str(diales["sala"])
    wake = float(velas[0]["o"])

    caza = Cazador(
        wake,
        vacio=diales["vacio"],
        sangre=diales["sangre"],
        oz_gap=diales["oz_gap"],
        red=diales["red"],
        red_engorde=diales["red_engorde"],
        sala=sala,
        engorde_inicio=diales["engorde_inicio"],
        engorde_incremento=diales["engorde_incremento"],
        engorde_tope=diales["engorde_tope"],
        paso=diales["paso"],
        paso_sangre_aleja=diales["paso_sangre_aleja"],
        paso_sangre_frente=diales["paso_sangre_frente"],
        paso_red_aleja=diales["paso_red_aleja"],
    )
    viaje = Libro(peaje=peaje)
    comisiones_total = 0.0

    ivars = _vars_igris(pedido)
    igris: Igris | None = None
    btc_visto = 0.0
    fr_map = mapa_fr or {}
    fr_dia_cache = -1
    fr_val_cache = float(ivars["fr"])
    if con_igris:
        if not btc_closes:
            raise ValueError("Se pidió Igris sin serie de BTC.")
        t_ini = int(velas[0]["t"])
        if fr_map:
            fr_dia_cache = t_ini // _MS_DIA
            fr_val_cache = float(fr_map.get(fr_dia_cache, ivars["fr"]))
        if btc_opens and t_ini in btc_opens:
            btc_visto = float(btc_opens[t_ini])
        elif t_ini in btc_closes:
            btc_visto = float(btc_closes[t_ini])
        else:
            ts_ord = sorted(btc_closes.keys())
            t_pick = next((tk for tk in ts_ord if tk >= t_ini), ts_ord[0])
            btc_visto = float((btc_opens or btc_closes)[t_pick])
        igris = Igris(
            btc_visto,
            paso=ivars["paso"],
            fr=fr_val_cache,
            usar_mental=ivars["usar_mental"],
            usar_ola=ivars["usar_ola"],
            ola_caida=ivars["ola_caida"],
            sube_1=ivars["sube_1"],
            baja_1=ivars["baja_1"],
            pct_1=ivars["pct_1"],
            sube_2=ivars["sube_2"],
            baja_2=ivars["baja_2"],
            pct_2=ivars["pct_2"],
            sube_3=ivars["sube_3"],
            baja_3=ivars["baja_3"],
            pct_3=ivars["pct_3"],
            min_ajuste_usd=ivars["min_ajuste_usd"],
            peaje=peaje,
            base_margen=ivars["base_margen"],
        )

    bolsa = float(bolsa_inicial)
    lotes: list[list[float]] = []
    lotes_corto: list[list[float]] = []
    mmr_fee = mmr + peaje

    tramo_iron = _tramo_iron(diales)
    gaps_iron = _gaps_iron(diales)
    iron_solo_mega = str(diales.get("iron_modo") or "legion") == "unico"
    legion_largo = (
        LegionIron(tramo_iron, clase="normal", gaps=gaps_iron, lado="LONG", solo_mega=iron_solo_mega)
        if con_iron
        else None
    )
    legion_corto = (
        LegionIron(tramo_iron, clase="normal", gaps=gaps_iron, lado="SHORT", solo_mega=iron_solo_mega)
        if con_iron
        else None
    )

    reloj = None
    reloj_sello = None
    reloj_ahora = None
    visto_sello = None
    visto_ahora = None

    realizado_caza = 0.0
    realizado_beru = 0.0
    ganado_iron = 0.0
    realizado_vida = 0.0
    pnl_igris_neto = 0.0
    igris_ajustes = 0
    compras = 0
    rojas = 0
    sangres = 0
    iron_toques = 0

    peor_aire: float | None = None
    peor_t: int | None = None
    min_libre = bolsa
    pico_eq = bolsa
    max_dd_eq = 0.0

    # Rastreador de episodios independientes de drawdown (incluye MM).
    episodios: list[dict[str, Any]] = []
    ep_activo = False
    ep_pico_dd = 0.0
    ep_pico_t = 0

    # Serie mensual (equity inicial, final y peor DD dentro del mes).
    mes_actual = ""
    mes_eq_ini = bolsa
    mes_eq_fin = bolsa
    mes_pico = bolsa
    mes_max_dd = 0.0
    mes_dias: set[int] = set()
    meses_lista: list[dict[str, Any]] = []
    dia_actual = -1
    cierres_dia: dict[int, float] = {}

    def _cerrar_long(ls, q, px):
        return _cerrar_lotes_promedio(ls, q, px, lado="LONG")

    def _sinc_iron(lado_orden: str, qty_cerrada: float, qty_abierta: float, precio: float, t_ms: int) -> None:
        if not con_iron:
            return
        if lado_orden == "LONG":
            if legion_corto is not None and qty_cerrada > 1e-12:
                legion_corto.descontar(qty_cerrada)
            if legion_largo is not None and qty_abierta > 1e-12:
                if legion_largo.cero is None or legion_largo.toco_mega or not legion_largo.vivos():
                    q0 = viaje.largo.quiebre()
                    ml = _sumar_monedas(lotes)
                    legion_largo.limpiar_si_vacio()
                    if q0 is not None and ml > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, ml, lado="LONG")
                        legion_largo.fijar_cero(s0 if s0 else precio)
                    else:
                        legion_largo.fijar_cero(precio)
                legion_largo.registrar_compra(qty_abierta, precio, t_ms)
        else:
            if legion_largo is not None and qty_cerrada > 1e-12:
                legion_largo.descontar(qty_cerrada)
            if legion_corto is not None and qty_abierta > 1e-12:
                if legion_corto.cero is None or legion_corto.toco_mega or not legion_corto.vivos():
                    q0 = viaje.corto.quiebre()
                    ms = _sumar_monedas(lotes_corto)
                    legion_corto.limpiar_si_vacio()
                    if q0 is not None and ms > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, ms, lado="SHORT")
                        legion_corto.fijar_cero(s0 if s0 else precio)
                    else:
                        legion_corto.fijar_cero(precio)
                legion_corto.registrar_compra(qty_abierta, precio, t_ms)

    def _registrar_dd(eq: float, mm: float, t_ms: int) -> None:
        nonlocal pico_eq, max_dd_eq, min_libre, ep_activo, ep_pico_dd, ep_pico_t, mes_pico, mes_max_dd
        libre = eq - mm
        if libre < min_libre:
            min_libre = libre
        if eq > pico_eq:
            pico_eq = eq
        dd = pico_eq - libre
        if dd < 0.0:
            dd = 0.0
        if dd > max_dd_eq:
            max_dd_eq = dd
        if eq > mes_pico:
            mes_pico = eq
        mdd = mes_pico - libre
        if mdd > mes_max_dd:
            mes_max_dd = mdd
        if not ep_activo:
            if dd >= 0.5:
                ep_activo = True
                ep_pico_dd = dd
                ep_pico_t = t_ms
        else:
            if dd > ep_pico_dd:
                ep_pico_dd = dd
                ep_pico_t = t_ms
            elif dd <= max(0.25, 0.25 * ep_pico_dd) or (pico_eq - eq) <= 1e-6:
                episodios.append({"dd": ep_pico_dd, "t": ep_pico_t})
                ep_activo = False
                ep_pico_dd = 0.0
                ep_pico_t = 0

    for vela in velas:
        t = int(vela["t"])
        open_px = float(vela["o"])
        low = float(vela["l"])
        high = float(vela["h"])
        close = float(vela["c"])
        dia = t // _MS_DIA
        cierres_dia[dia] = close

        if dia != dia_actual:
            dia_actual = dia
            mes = _mes_utc(t)
            if mes != mes_actual:
                if mes_actual:
                    meses_lista.append(
                        {
                            "mes": mes_actual,
                            "dias": len(mes_dias),
                            "pnl": round(mes_eq_fin - mes_eq_ini, 4),
                            "max_dd": round(mes_max_dd, 4),
                        }
                    )
                mes_actual = mes
                mes_eq_ini = mes_eq_fin
                mes_pico = mes_eq_fin
                mes_max_dd = 0.0
                mes_dias = set()
            mes_dias.add(dia)

        # 1) Iron
        if con_iron:
            if legion_largo is not None and legion_largo.nacio and not legion_largo.toco_mega:
                for hecho_i in legion_largo.ver_vela(low, high, t, open_px=open_px):
                    px_oz = float(hecho_i["precio"])
                    cuanto = float(hecho_i["monedas"])
                    pnl, tomado = _cerrar_lotes_promedio(lotes, cuanto, px_oz, lado="LONG")
                    notional = tomado * px_oz
                    fee_i = notional * peaje if peaje > 1e-12 and notional > 1e-12 else 0.0
                    bolsa += pnl - fee_i
                    comisiones_total += fee_i
                    ganado_iron += pnl - fee_i
                    realizado_vida += pnl - fee_i
                    iron_toques += 1
                    if tomado > 1e-12:
                        viaje.reducir_largo(tomado, px_oz)
            if legion_corto is not None and legion_corto.nacio and not legion_corto.toco_mega:
                for hecho_i in legion_corto.ver_vela(low, high, t, open_px=open_px):
                    px_oz = float(hecho_i["precio"])
                    cuanto = float(hecho_i["monedas"])
                    pnl, tomado = _cerrar_lotes_promedio(lotes_corto, cuanto, px_oz, lado="SHORT")
                    notional = tomado * px_oz
                    fee_i = notional * peaje if peaje > 1e-12 and notional > 1e-12 else 0.0
                    bolsa += pnl - fee_i
                    comisiones_total += fee_i
                    ganado_iron += pnl - fee_i
                    realizado_vida += pnl - fee_i
                    iron_toques += 1
                    if tomado > 1e-12:
                        viaje.reducir_corto(tomado, px_oz)

        mon_l_pre = _sumar_monedas(lotes)
        mon_s_pre = _sumar_monedas(lotes_corto)
        hay_pata_pre = mon_l_pre > 1e-8 or mon_s_pre > 1e-8
        solo_corto_pre = mon_s_pre > 1e-8 and mon_l_pre <= 1e-8
        marca_contra = high if solo_corto_pre else low

        # 2) Factor de campo y Caza
        if mon_l_pre <= 1e-8 or close <= 0.0:
            fac = 1.0
        else:
            flot_l = 0.0
            for q, ent in lotes:
                if q > 1e-8:
                    flot_l += q * (close - ent)
            fac = factor_de_ganancia(ganancia_fraccion(realizado_vida, flot_l, mon_l_pre * close))
        hechos = caza.ver(low, high, close, fac)

        # 3) Revisión de margen pre-orden (en marca_contra)
        igris_abierto = igris is not None and igris.lado is not None and igris.cara > 1e-8
        if hay_pata_pre or igris_abierto:
            eq_pre, mm_pre = _eq_mm_bybit(bolsa, lotes, lotes_corto, marca_contra, igris, btc_visto, mmr_fee)
            if peor_aire is None or eq_pre < peor_aire:
                peor_aire = eq_pre
                peor_t = t
            _registrar_dd(eq_pre, mm_pre, t)

        # 4) Órdenes de Caza
        tuvo_toma = False
        tuvo_orden_caza = False
        for hecho in hechos:
            tipo = hecho["tipo"]
            if tipo == "toma" or tipo == "red":
                if tipo == "red":
                    rojas += 1
                else:
                    compras += 1
                    tuvo_toma = True
                tuvo_orden_caza = True
                dolares = float(hecho["dolares"])
                precio = float(hecho["precio"])
                lado_h = str(hecho.get("lado") or "LONG").upper()
                if dolares <= 1e-8 or precio <= 0.0:
                    continue
                pnl, cerrado, resto, _, _, _ = _aplicar_orden_neta(
                    lotes, lotes_corto, viaje, lado_h, dolares, precio, _cerrar_long
                )
                fee_h = dolares * peaje if peaje > 1e-12 and dolares > 1e-12 else 0.0
                bolsa -= fee_h
                comisiones_total += fee_h
                if abs(pnl) > 1e-12 or cerrado > 1e-12:
                    bolsa += pnl
                    realizado_caza += pnl
                _sinc_iron(lado_h, cerrado, resto, precio, t)
            elif tipo == "sangre" and hecho.get("cierra"):
                sangres += 1
                precio = float(hecho["precio"])
                lado_h = str(hecho.get("lado") or "LONG").upper()
                if hecho.get("dolares") is not None:
                    tuvo_orden_caza = True
                    dolares = float(hecho["dolares"])
                    if dolares <= 1e-8 or precio <= 0.0:
                        continue
                    pnl, cerrado, resto, _, _, _ = _aplicar_orden_neta(
                        lotes, lotes_corto, viaje, lado_h, dolares, precio, _cerrar_long
                    )
                    fee_s = dolares * peaje if peaje > 1e-12 and dolares > 1e-12 else 0.0
                    bolsa -= fee_s
                    comisiones_total += fee_s
                    if abs(pnl) > 1e-12 or cerrado > 1e-12:
                        bolsa += pnl
                        realizado_caza += pnl
                    _sinc_iron(lado_h, cerrado, resto, precio, t)
                else:
                    if lado_h == "SHORT":
                        pnl, tomado = _vaciar_lotes_corto(lotes_corto, precio)
                        if tomado > 1e-12:
                            notional = tomado * precio
                            fee_s = notional * peaje if peaje > 1e-12 and notional > 1e-12 else 0.0
                            bolsa += pnl - fee_s
                            comisiones_total += fee_s
                            realizado_caza += pnl
                            viaje.reducir_corto(tomado, precio)
                        if legion_corto is not None:
                            legion_corto.limpiar_si_vacio()
                    else:
                        pnl, tomado = _vaciar_lotes(lotes, precio)
                        if tomado > 1e-12:
                            notional = tomado * precio
                            fee_s = notional * peaje if peaje > 1e-12 and notional > 1e-12 else 0.0
                            bolsa += pnl - fee_s
                            comisiones_total += fee_s
                            realizado_caza += pnl
                            viaje.reducir_largo(tomado, precio)
                        if legion_largo is not None:
                            legion_largo.limpiar_si_vacio()

        # 5) Reloj (largo y corto)
        mon_l = _sumar_monedas(lotes)
        if con_reloj and mon_l > 1e-8:
            q = viaje.largo.quiebre()
            if q is not None:
                suelo = suelo_de_lo_abierto(q, mon_l)
                if tuvo_toma or (reloj is not None and reloj.lado != "LONG"):
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho_r = _paso_reloj(reloj, lotes, low, close, q, suelo, sala)
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                dol_r = float(hecho_r.get("dolares") or 0.0)
                fee_rl = dol_r * peaje if peaje > 1e-12 and dol_r > 1e-12 else 0.0
                bolsa += hecho_r["pnl"] - fee_rl
                comisiones_total += fee_rl
                realizado_beru += hecho_r["pnl"]
                realizado_vida += hecho_r["pnl"] - fee_rl
                if hecho_r["monedas"] > 1e-12 and dol_r > 0.0:
                    viaje.reducir_largo(hecho_r["monedas"], dol_r / hecho_r["monedas"])
                    if legion_largo is not None:
                        legion_largo.descontar(hecho_r["monedas"])
                mon_l = _sumar_monedas(lotes)
                if mon_l <= 1e-8:
                    reloj = None

        mon_s = _sumar_monedas(lotes_corto)
        if con_reloj and mon_l <= 1e-8 and mon_s > 1e-8:
            qc = viaje.corto.quiebre()
            if qc is not None:
                suelo_c = suelo_de_lo_abierto(qc, mon_s, lado="SHORT")
                if tuvo_orden_caza or (reloj is not None and reloj.lado != "SHORT"):
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho_r = _paso_reloj(reloj, lotes_corto, high, close, qc, suelo_c, sala, lado="SHORT")
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                dol_r = float(hecho_r.get("dolares") or 0.0)
                fee_rs = dol_r * peaje if peaje > 1e-12 and dol_r > 1e-12 else 0.0
                bolsa += hecho_r["pnl"] - fee_rs
                comisiones_total += fee_rs
                realizado_beru += hecho_r["pnl"]
                if hecho_r["monedas"] > 1e-12 and dol_r > 0.0:
                    viaje.reducir_corto(hecho_r["monedas"], dol_r / hecho_r["monedas"])
                    if legion_corto is not None:
                        legion_corto.descontar(hecho_r["monedas"])
                mon_s = _sumar_monedas(lotes_corto)

        if mon_l <= 1e-8 and legion_largo is not None and not legion_largo.toco_mega:
            legion_largo.limpiar_si_vacio()
        if mon_s <= 1e-8 and legion_corto is not None and not legion_corto.toco_mega:
            legion_corto.limpiar_si_vacio()
        if mon_l <= 1e-8 and mon_s <= 1e-8:
            realizado_vida = 0.0
            reloj = None
            reloj_sello = None
            reloj_ahora = None

        # 6) Igris al cierre de la vela
        if igris is not None and btc_closes is not None:
            btc_c = btc_closes.get(t)
            if btc_c is not None and btc_c > 0.0:
                btc_visto = btc_c
                fr_hoy: float | None = None
                if fr_map:
                    if dia != fr_dia_cache:
                        fr_dia_cache = dia
                        fr_val_cache = float(fr_map.get(dia, ivars["fr"]))
                    fr_hoy = fr_val_cache
                real_neto = (mon_l - mon_s) * close
                mental_neto = _masa_mental_caza(caza)
                if ivars["base_margen"] == "inicial":
                    m_base = float(ref_margen_igris)
                else:
                    m_base = float(ref_margen_igris) + (bolsa - bolsa_inicial)
                    if piso_base_igris is not None and m_base < piso_base_igris:
                        m_base = piso_base_igris
                pnl_ig, fee_ig, _vol_ig, info_ig = igris.ver_meta(
                    btc_visto,
                    real_neto_usd=real_neto,
                    mental_neto_usd=mental_neto,
                    margen_base_usd=m_base,
                    fr_actual=fr_hoy,
                )
                bolsa += pnl_ig
                pnl_igris_neto += pnl_ig
                if fee_ig > 1e-12:
                    bolsa -= fee_ig
                    comisiones_total += fee_ig
                    pnl_igris_neto -= fee_ig
                if info_ig is not None:
                    igris_ajustes += 1

        # 7) Revisión de margen post-orden (al cierre)
        igris_abierto = igris is not None and igris.lado is not None and igris.cara > 1e-8
        if mon_l > 1e-8 or mon_s > 1e-8 or igris_abierto:
            eq_dia, mm_dia = _eq_mm_bybit(bolsa, lotes, lotes_corto, close, igris, btc_visto, mmr_fee)
            if peor_aire is None or eq_dia < peor_aire:
                peor_aire = eq_dia
                peor_t = t
            _registrar_dd(eq_dia, mm_dia, t)
        else:
            eq_dia = bolsa
            if peor_aire is not None and eq_dia < peor_aire:
                peor_aire = eq_dia
                peor_t = t
            _registrar_dd(eq_dia, 0.0, t)
        mes_eq_fin = eq_dia

    # Cerrar episodio y mes abiertos al final
    if ep_activo and ep_pico_dd > 0.0:
        episodios.append({"dd": ep_pico_dd, "t": ep_pico_t})
    if mes_actual:
        meses_lista.append(
            {
                "mes": mes_actual,
                "dias": len(mes_dias),
                "pnl": round(mes_eq_fin - mes_eq_ini, 4),
                "max_dd": round(mes_max_dd, 4),
            }
        )

    episodios_top = _fusionar_episodios(episodios, gap_ms=_MS_7D)
    ultimo_close = float(velas[-1]["c"])
    eq_cierre, _ = _eq_mm_bybit(bolsa, lotes, lotes_corto, ultimo_close, igris, btc_visto, mmr_fee)
    pnl_total = eq_cierre - bolsa_inicial
    pnl_realizado = bolsa - bolsa_inicial
    flotante_cierre = eq_cierre - bolsa

    if peor_aire is None:
        peor_aire = eq_cierre
        peor_t = int(velas[0]["t"])

    dd1 = episodios_top[0]["dd"] if len(episodios_top) >= 1 else max_dd_eq
    dd1_t = episodios_top[0]["t"] if len(episodios_top) >= 1 else (peor_t or 0)
    dd2 = episodios_top[1]["dd"] if len(episodios_top) >= 2 else 0.0
    dd2_t = episodios_top[1]["t"] if len(episodios_top) >= 2 else 0

    # Crisis (umbral >= 10 $ = 1 bolsa base; grave >= 20 $)
    crisis_total = 0
    crisis_graves = 0
    crisis_con_btc = 0
    crisis_solas = 0
    crisis_graves_solas = 0
    for ep in episodios_top:
        if ep["dd"] >= 10.0:
            crisis_total += 1
            es_grave = ep["dd"] >= 20.0
            if es_grave:
                crisis_graves += 1
            if btc_mov72 is not None:
                d_ep = ep["t"] // _MS_DIA
                mov = max(btc_mov72.get(d_ep, 0.0), btc_mov72.get(d_ep - 1, 0.0), btc_mov72.get(d_ep + 1, 0.0))
                if mov >= 0.04:
                    crisis_con_btc += 1
                else:
                    crisis_solas += 1
                    if es_grave:
                        crisis_graves_solas += 1

    meses_comp = [m for m in meses_lista if m["dias"] >= 20]
    pnls_m = [m["pnl"] for m in meses_comp]
    if pnls_m:
        meses_pos = sum(1 for p in pnls_m if p > 0)
        pnl_mes_prom = sum(pnls_m) / len(pnls_m)
        pnl_mes_med = statistics.median(pnls_m)
        pnl_mes_min = min(pnls_m)
        pnl_mes_max = max(pnls_m)
        pct_meses_pos = meses_pos / len(pnls_m)
    else:
        meses_pos = 0
        pnl_mes_prom = pnl_total
        pnl_mes_med = pnl_total
        pnl_mes_min = pnl_total
        pnl_mes_max = pnl_total
        pct_meses_pos = 1.0 if pnl_total > 0 else 0.0

    suma_meses_pos = sum(p for p in pnls_m if p > 0)
    ratio_conc = (pnl_mes_max / suma_meses_pos) if suma_meses_pos > 1e-6 else 1.0

    margen_req_100 = max(1.0, dd1)
    gan_por_dolar = pnl_total / margen_req_100
    gan_mes_med_por_dolar = pnl_mes_med / margen_req_100

    return {
        "cierre": eq_cierre,
        "bolsa_cierre": bolsa,
        "peor_aire": peor_aire,
        "peor_fecha": _fecha_utc(peor_t),
        "pnl_total": round(pnl_total, 4),
        "pnl_realizado": round(pnl_realizado, 4),
        "flotante_cierre": round(flotante_cierre, 4),
        "pnl_igris": round(pnl_igris_neto, 4),
        "comisiones": round(comisiones_total, 4),
        "realizado_caza": round(realizado_caza, 4),
        "realizado_beru": round(realizado_beru, 4),
        "ganado_iron": round(ganado_iron, 4),
        "compras": compras,
        "rojas": rojas,
        "sangres": sangres,
        "iron_toques": iron_toques,
        "igris_ajustes": igris_ajustes,
        "caida_inicio": round(max(0.0, bolsa_inicial - min_libre), 4),
        "max_dd_1": round(dd1, 4),
        "max_dd_1_fecha": _fecha_utc(dd1_t),
        "max_dd_2": round(dd2, 4),
        "max_dd_2_fecha": _fecha_utc(dd2_t),
        "margen_req_100": round(margen_req_100, 2),
        "gan_por_dolar": round(gan_por_dolar, 4),
        "gan_mes_med_por_dolar": round(gan_mes_med_por_dolar, 4),
        "crisis_total": crisis_total,
        "crisis_graves": crisis_graves,
        "crisis_con_btc": crisis_con_btc,
        "crisis_solas": crisis_solas,
        "crisis_graves_solas": crisis_graves_solas,
        "meses_completos": len(meses_comp),
        "meses_positivos": meses_pos,
        "pct_meses_pos": round(pct_meses_pos, 3),
        "pnl_mes_prom": round(pnl_mes_prom, 4),
        "pnl_mes_mediana": round(pnl_mes_med, 4),
        "pnl_mes_min": round(pnl_mes_min, 4),
        "pnl_mes_max": round(pnl_mes_max, 4),
        "ratio_conc": round(ratio_conc, 3),
        "meses": meses_lista,
        "cierres_dia": cierres_dia,
    }


def _semaforo_historia(dias: float) -> str:
    if dias >= 360.0:
        return "verde"
    if dias >= 180.0:
        return "amarillo"
    return "rojo"


def _color_consistencia(r: dict[str, Any]) -> str:
    if r["pnl_total"] <= 0 or r["pnl_mes_mediana"] <= 0:
        return "rojo"
    if r["meses_completos"] < 3:
        return "amarillo"
    if r["pct_meses_pos"] >= 0.70 and r["ratio_conc"] <= 0.45:
        return "verde"
    if r["pct_meses_pos"] >= 0.45:
        return "amarillo"
    return "rojo"


def _color_riesgo(r: dict[str, Any]) -> str:
    dd1 = float(r.get("max_dd_1") or 0.0)
    solas = int(r.get("crisis_solas") or 0)
    graves = int(r.get("crisis_graves") or 0)
    graves_solas = int(r.get("crisis_graves_solas") or 0)
    if dd1 >= 80.0 or solas >= 4 or graves_solas >= 2 or graves >= 4:
        return "doble_rojo"
    if dd1 >= 50.0 or solas >= 2 or graves >= 2:
        return "amarillo"
    return "verde"


def _veredicto_igris(
    santo: str,
    corr: dict[str, Any],
    sin_i: dict[str, Any],
    con_i: dict[str, Any] | None,
) -> tuple[str, str]:
    if santo == "BTC":
        return "ancla", "es el escudo"
    if con_i is None:
        return "n/a", "sin corrida con Igris"
    cg = corr.get("corr_global")
    cm = corr.get("corr_mediana_mes")
    m_eval = corr.get("meses_eval", 0)
    m_alta = corr.get("meses_corr_alta", 0)
    mejora_dd1 = sin_i["max_dd_1"] - con_i["max_dd_1"]
    mejora_dd2 = sin_i["max_dd_2"] - con_i["max_dd_2"]
    mejora_pnl = con_i["pnl_total"] - sin_i["pnl_total"]

    # Comparar peor DD mensual en meses donde hubo caída relevante (>= 5 $)
    meses_con = {m["mes"]: m for m in con_i.get("meses", []) if m["dias"] >= 20}
    meses_malos = 0
    meses_ayudo = 0
    for ms in sin_i.get("meses", []):
        if ms["dias"] < 20 or ms["max_dd"] < 5.0:
            continue
        mc = meses_con.get(ms["mes"])
        if mc is None:
            continue
        meses_malos += 1
        if mc["max_dd"] < ms["max_dd"]:
            meses_ayudo += 1

    if cg is None or corr.get("obs", 0) < 20:
        return "dudoso", "pocos días comunes con BTC"
    if cg < 0.20 or (cm is not None and cm < 0.15):
        return "no", f"corr baja con BTC ({cg:.2f})"
    if m_eval >= 6 and m_alta <= 1:
        return "no", f"solo {m_alta}/{m_eval} meses sigue a BTC"
    if mejora_dd1 <= -2.0 and mejora_pnl <= -2.0 and (meses_malos == 0 or meses_ayudo / max(1, meses_malos) < 0.4):
        return "no", f"Igris empeoró DD1 ({mejora_dd1:+.1f}$) y PnL ({mejora_pnl:+.1f}$)"
    if cg >= 0.40 and (mejora_dd1 >= 0.5 or mejora_dd2 >= 0.5 or (meses_malos >= 3 and meses_ayudo >= meses_malos * 0.5)):
        return "si", f"corr {cg:.2f}, ayudó en {meses_ayudo}/{meses_malos} meses tensos"
    if cg >= 0.35 and mejora_dd1 >= -1.0:
        return "si", f"corr {cg:.2f}, DD1 estable ({mejora_dd1:+.1f}$)"
    return "dudoso", f"corr {cg:.2f}, DD1 {mejora_dd1:+.1f}$, PnL {mejora_pnl:+.1f}$"


# Estado compartido por worker en ProcessPoolExecutor
_W_BTC_C: dict[int, float] = {}
_W_BTC_O: dict[int, float] = {}
_W_BTC_DIA: dict[int, float] = {}
_W_BTC_MOV72: dict[int, float] = {}
_W_FR: dict[int, float] = {}


def _cargar_btc_y_fr(dir_datos: Path) -> tuple[dict[int, float], dict[int, float], dict[int, float], dict[int, float], dict[int, float]]:
    ruta_btc = dir_datos / "BTC.json"
    with open(ruta_btc, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    btc_c: dict[int, float] = {}
    btc_o: dict[int, float] = {}
    btc_dia: dict[int, float] = {}
    for v in raw["velas"]:
        t = int(v["t"])
        c = float(v["c"])
        btc_c[t] = c
        btc_o[t] = float(v["o"])
        btc_dia[t // _MS_DIA] = c
    mov72 = _btc_mov_72h(btc_dia)
    iv = _vars_igris({})
    fr_map, _ = serie_fr_local(
        ventana_dias=iv["fr_ventana"],
        fr_min=iv["fr_min"],
        fr_max=iv["fr_max"],
        descuento=iv["fr_descuento"],
    )
    return btc_c, btc_o, btc_dia, mov72, fr_map


def _init_worker(dir_datos_str: str) -> None:
    global _W_BTC_C, _W_BTC_O, _W_BTC_DIA, _W_BTC_MOV72, _W_FR
    _W_BTC_C, _W_BTC_O, _W_BTC_DIA, _W_BTC_MOV72, _W_FR = _cargar_btc_y_fr(Path(dir_datos_str))


def evaluar_santo(santo: str, dir_datos: Path = _DIR_DATOS) -> dict[str, Any]:
    t0 = time.perf_counter()
    ruta = dir_datos / f"{santo}.json"
    with open(ruta, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    velas = raw["velas"]
    n_velas = len(velas)
    dias = n_velas / 1440.0
    fuente = str(raw.get("fuente") or "")
    primera = str(raw.get("primera") or _fecha_utc(int(velas[0]["t"])))
    ultima = str(raw.get("ultima") or _fecha_utc(int(velas[-1]["t"])))

    sin_i = simular_velas(
        velas,
        con_igris=False,
        con_iron=True,
        con_reloj=True,
        btc_mov72=_W_BTC_MOV72,
    )
    cierres_dia = sin_i.pop("cierres_dia")
    corr = calcular_correlacion_btc(cierres_dia, _W_BTC_DIA) if santo != "BTC" else {
        "obs": len(cierres_dia),
        "corr_global": 1.0,
        "beta_btc": 1.0,
        "corr_mediana_mes": 1.0,
        "meses_corr_alta": 12,
        "meses_corr_neg": 0,
        "meses_eval": 12,
    }

    con_i = None
    if santo != "BTC":
        con_i = simular_velas(
            velas,
            con_igris=True,
            con_iron=True,
            con_reloj=True,
            btc_closes=_W_BTC_C,
            btc_opens=_W_BTC_O,
            mapa_fr=_W_FR,
            btc_mov72=_W_BTC_MOV72,
        )
        con_i.pop("cierres_dia", None)

    escudo, motivo_escudo = _veredicto_igris(santo, corr, sin_i, con_i)
    # Vista principal para ranking: con Igris si el escudo sirve, si no sin Igris
    activo = con_i if (escudo == "si" and con_i is not None) else sin_i
    es_tradfi = santo.endswith("STOCK") or santo in _TRADFI_CONOCIDOS

    return {
        "santo": santo,
        "fuente": fuente,
        "tradfi": es_tradfi,
        "primera": primera,
        "ultima": ultima,
        "dias": round(dias, 1),
        "semaforo_historia": _semaforo_historia(dias),
        "corr_btc": corr,
        "escudo_igris": escudo,
        "motivo_escudo": motivo_escudo,
        "modo_ranking": "con_igris" if (escudo == "si" and con_i is not None) else "sin_igris",
        "color_consistencia": _color_consistencia(activo),
        "color_riesgo": _color_riesgo(activo),
        "sin_igris": sin_i,
        "con_igris": con_i,
        "segs": round(time.perf_counter() - t0, 2),
    }


def _fila_csv(res: dict[str, Any]) -> dict[str, Any]:
    s = res["sin_igris"]
    c = res["con_igris"] or {}
    a = c if res["modo_ranking"] == "con_igris" and c else s
    cb = res["corr_btc"]
    return {
        "santo": res["santo"],
        "fuente": res["fuente"],
        "tradfi": "si" if res["tradfi"] else "no",
        "dias": res["dias"],
        "historia": res["semaforo_historia"],
        "modo": res["modo_ranking"],
        "consistencia": res["color_consistencia"],
        "riesgo": res["color_riesgo"],
        "escudo_igris": res["escudo_igris"],
        "corr_btc": cb.get("corr_global"),
        "corr_mes_med": cb.get("corr_mediana_mes"),
        "pnl": a["pnl_total"],
        "dd1": a["max_dd_1"],
        "dd1_fecha": a["max_dd_1_fecha"],
        "dd2": a["max_dd_2"],
        "dd2_fecha": a["max_dd_2_fecha"],
        "margen_100": a["margen_req_100"],
        "gan_x_dolar": a["gan_por_dolar"],
        "mes_med": a["pnl_mes_mediana"],
        "mes_prom": a["pnl_mes_prom"],
        "meses_pos": f"{a['meses_positivos']}/{a['meses_completos']}",
        "crisis_tot": a["crisis_total"],
        "crisis_btc": a["crisis_con_btc"],
        "crisis_solas": a["crisis_solas"],
        "crisis_graves": a["crisis_graves"],
        "crisis_graves_solas": a.get("crisis_graves_solas", 0),
        "sin_pnl": s["pnl_total"],
        "sin_dd1": s["max_dd_1"],
        "con_pnl": c.get("pnl_total", ""),
        "con_dd1": c.get("max_dd_1", ""),
        "motivo_escudo": res["motivo_escudo"],
    }


def _orden_ranking(res: dict[str, Any]) -> tuple[Any, ...]:
    hist_ord = {"verde": 0, "amarillo": 1, "rojo": 2}
    cons_ord = {"verde": 0, "amarillo": 1, "rojo": 2}
    ries_ord = {"verde": 0, "amarillo": 1, "doble_rojo": 2}
    a = res["con_igris"] if (res["modo_ranking"] == "con_igris" and res["con_igris"]) else res["sin_igris"]
    return (
        hist_ord.get(res["semaforo_historia"], 9),
        ries_ord.get(res["color_riesgo"], 9),
        cons_ord.get(res["color_consistencia"], 9),
        -a["gan_por_dolar"],
    )


def _escribir_salida(
    ruta_json: Path,
    ruta_csv: Path,
    resultados: list[dict[str, Any]],
    errores: list[tuple[str, str]],
    faltantes: list[str],
    *,
    compacto: bool = True,
    extra_meta: dict[str, Any] | None = None,
) -> None:
    ordenados = sorted(resultados, key=_orden_ranking)
    payload: dict[str, Any] = {
        "generado_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "total": len(ordenados),
        "errores": errores,
        "faltantes": faltantes,
    }
    if extra_meta:
        payload.update(extra_meta)
    payload["resultados"] = ordenados

    tmp_json = ruta_json.with_suffix(".json.tmp")
    with open(tmp_json, "w", encoding="utf-8") as fh:
        if compacto:
            json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    tmp_json.replace(ruta_json)

    if ordenados:
        filas = [_fila_csv(r) for r in ordenados]
        tmp_csv = ruta_csv.with_suffix(".csv.tmp")
        with open(tmp_csv, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
        tmp_csv.replace(ruta_csv)


def correr_lote(
    santos: list[str],
    *,
    workers: int = 12,
    prefijo: str = "ranking_papel_piloto",
    dir_datos: Path = _DIR_DATOS,
    dir_salida: Path = _DIR_SALIDA,
    reanudar: bool = True,
    compacto: bool = True,
    guardar_cada: int = 10,
    extra_meta: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    dir_salida.mkdir(parents=True, exist_ok=True)
    ruta_json = dir_salida / f"{prefijo}.json"
    ruta_csv = dir_salida / f"{prefijo}.csv"

    por_santo: dict[str, dict[str, Any]] = {}
    if reanudar and ruta_json.exists():
        try:
            with open(ruta_json, "r", encoding="utf-8") as fh:
                prev = json.load(fh)
            for r in prev.get("resultados", []):
                sn = str(r.get("santo") or "").upper()
                if sn:
                    por_santo[sn] = r
            if por_santo:
                print(f"Reanudando desde {ruta_json.name}: {len(por_santo)} ya listas.", flush=True)
        except Exception as exc:
            print(f"Aviso: no se pudo leer checkpoint previo ({exc}); arrancando limpio.", flush=True)

    if not (dir_datos / "BTC.json").exists():
        raise FileNotFoundError(f"Falta BTC.json en {dir_datos}. Copia las velas de 1m antes de correr.")

    pendientes: list[str] = []
    faltantes: list[str] = []
    for s in santos:
        if s in por_santo:
            continue
        if (dir_datos / f"{s}.json").exists():
            pendientes.append(s)
        else:
            faltantes.append(s)

    if faltantes:
        print(f"Aviso: {len(faltantes)} monedas sin archivo 1m en esta máquina (ej: {faltantes[:8]}).", flush=True)

    t_inicio = time.perf_counter()
    errores: list[tuple[str, str]] = []
    total_meta = len(santos)
    ya = len(por_santo)
    hechos_sesion = 0

    def _log_ok(r: dict[str, Any]) -> None:
        nonlocal ya, hechos_sesion
        por_santo[r["santo"]] = r
        ya += 1
        hechos_sesion += 1
        a = r["con_igris"] if (r["modo_ranking"] == "con_igris" and r["con_igris"]) else r["sin_igris"]
        print(
            f"[{ya:>4}/{total_meta}] {r['santo']:<12} hist={r['semaforo_historia']:<8} "
            f"cons={r['color_consistencia']:<8} ries={r['color_riesgo']:<10} "
            f"ig={r['escudo_igris']:<6} pnl={a['pnl_total']:+7.2f} dd1={a['max_dd_1']:6.2f} "
            f"g/$={a['gan_por_dolar']:+5.2f} ({r['segs']}s)",
            flush=True,
        )
        if guardar_cada > 0 and hechos_sesion % guardar_cada == 0:
            _escribir_salida(
                ruta_json, ruta_csv, list(por_santo.values()), errores, faltantes,
                compacto=compacto, extra_meta=extra_meta,
            )

    print(
        f"Coliseo ligero: {len(pendientes)} pendientes ({ya} ya listas, {len(faltantes)} sin datos), {workers} workers...",
        flush=True,
    )
    if pendientes:
        if workers <= 1:
            _init_worker(str(dir_datos))
            for s in pendientes:
                try:
                    _log_ok(evaluar_santo(s, dir_datos))
                except Exception as exc:
                    errores.append((s, str(exc)))
                    print(f"[ERR ] {s:<12} {exc}", flush=True)
        else:
            with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(str(dir_datos),)) as ex:
                futs = {ex.submit(evaluar_santo, s, dir_datos): s for s in pendientes}
                for fut in as_completed(futs):
                    s = futs[fut]
                    try:
                        _log_ok(fut.result())
                    except Exception as exc:
                        errores.append((s, str(exc)))
                        print(f"[ERR ] {s:<12} {exc}", flush=True)

    resultados = sorted(por_santo.values(), key=_orden_ranking)
    _escribir_salida(
        ruta_json, ruta_csv, resultados, errores, faltantes,
        compacto=compacto, extra_meta=extra_meta,
    )

    total_s = time.perf_counter() - t_inicio
    print(
        f"\nListo en {total_s:.1f}s ({len(resultados)}/{total_meta} guardadas, "
        f"{len(faltantes)} sin datos, {len(errores)} errores).",
        flush=True,
    )
    print(f"JSON: {ruta_json}", flush=True)
    print(f"CSV:  {ruta_csv}", flush=True)
    return resultados


def generar_tercios(dir_datos: Path = _DIR_DATOS, ruta_out: Path = _RUTA_TERCIOS) -> dict[str, Any]:
    """Divide el catálogo disponible en 3 tercios equilibrados por número de velas."""
    import re

    items: list[tuple[str, int]] = []
    for p in sorted(dir_datos.glob("*.json")):
        if p.name.startswith("_"):
            continue
        with open(p, "rb") as fh:
            h = fh.read(240).decode("utf-8", errors="ignore")
        mn = re.search(r'"n_velas":(\d+)', h)
        n = int(mn.group(1)) if mn else 0
        items.append((p.stem, n))

    items_sorted = sorted(items, key=lambda x: (-x[1], x[0]))
    bins: list[list[str]] = [[], [], []]
    sums = [0, 0, 0]
    for sym, n in items_sorted:
        i = min(range(3), key=lambda k: sums[k])
        bins[i].append(sym)
        sums[i] += n

    for b in bins:
        b.sort()

    pesos = dict(items)
    resumen = {}
    for i in range(3):
        full = sum(1 for s in bins[i] if pesos[s] >= 518_400)
        mid = sum(1 for s in bins[i] if 259_200 <= pesos[s] < 518_400)
        short = len(bins[i]) - full - mid
        resumen[f"tercio_{i+1}"] = {
            "monedas": len(bins[i]),
            "velas_m": round(sums[i] / 1_000_000, 2),
            "anio_o_mas": full,
            "seis_a_doce_m": mid,
            "menos_seis_m": short,
        }

    manifiesto = {
        "generado_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "total_monedas": len(items),
        "resumen": resumen,
        "tercio_1": bins[0],
        "tercio_2": bins[1],
        "tercio_3": bins[2],
    }
    with open(ruta_out, "w", encoding="utf-8") as fh:
        json.dump(manifiesto, fh, ensure_ascii=False, indent=2)
    print(f"Manifiesto guardado en {ruta_out}: {len(items)} monedas.", flush=True)
    for k, v in resumen.items():
        print(f"  {k}: {v['monedas']} monedas | {v['velas_m']}M velas | >=1a:{v['anio_o_mas']} 6-12m:{v['seis_a_doce_m']} <6m:{v['menos_seis_m']}", flush=True)
    return manifiesto


def juntar_tercios(
    dir_resultados: Path = _DIR_RESULTADOS,
    ruta_tercios: Path = _RUTA_TERCIOS,
) -> list[dict[str, Any]]:
    """Une tercio_1, tercio_2 y tercio_3 en ranking_completo.{json,csv}."""
    esperadas: set[str] = set()
    if ruta_tercios.exists():
        with open(ruta_tercios, "r", encoding="utf-8") as fh:
            man = json.load(fh)
        for k in ("tercio_1", "tercio_2", "tercio_3"):
            esperadas.update(man.get(k, []))

    por_santo: dict[str, dict[str, Any]] = {}
    errores: list[tuple[str, str]] = []
    tercios_vistos: list[str] = []
    for i in (1, 2, 3):
        p = dir_resultados / f"tercio_{i}.json"
        if not p.exists():
            continue
        tercios_vistos.append(f"tercio_{i}")
        with open(p, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for r in data.get("resultados", []):
            sn = str(r.get("santo") or "").upper()
            if sn:
                # Re-evaluar colores con las reglas vigentes por consistencia
                a = r["con_igris"] if (r["modo_ranking"] == "con_igris" and r["con_igris"]) else r["sin_igris"]
                r["color_consistencia"] = _color_consistencia(a)
                r["color_riesgo"] = _color_riesgo(a)
                por_santo[sn] = r
        errores.extend(data.get("errores", []))

    faltantes = sorted(esperadas - set(por_santo.keys())) if esperadas else []
    resultados = sorted(por_santo.values(), key=_orden_ranking)
    ruta_json = dir_resultados / "ranking_completo.json"
    ruta_csv = dir_resultados / "ranking_completo.csv"
    _escribir_salida(
        ruta_json, ruta_csv, resultados, errores, faltantes,
        compacto=True, extra_meta={"tercios_incluidos": tercios_vistos},
    )

    from collections import Counter
    ch = Counter(r["semaforo_historia"] for r in resultados)
    cc = Counter(r["color_consistencia"] for r in resultados)
    cr = Counter(r["color_riesgo"] for r in resultados)
    ci = Counter(r["escudo_igris"] for r in resultados)
    print(f"Juntados {tercios_vistos}: {len(resultados)} monedas ({len(faltantes)} faltantes, {len(errores)} errores).", flush=True)
    print(f"  Historia:     {dict(ch)}", flush=True)
    print(f"  Consistencia: {dict(cc)}", flush=True)
    print(f"  Riesgo:       {dict(cr)}", flush=True)
    print(f"  Escudo Igris: {dict(ci)}", flush=True)
    print(f"JSON: {ruta_json}", flush=True)
    print(f"CSV:  {ruta_csv}", flush=True)
    return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description="Coliseo ligero de la casa de papel")
    parser.add_argument("--piloto", action="store_true", help="Corre el piloto de 30 monedas")
    parser.add_argument("--todos", action="store_true", help="Corre todas las monedas disponibles")
    parser.add_argument("--generar-tercios", action="store_true", help="Genera coliseo_tercios.json equilibrado")
    parser.add_argument("--tercio", type=int, choices=[1, 2, 3], help="Corre el tercio 1, 2 o 3 del manifiesto")
    parser.add_argument("--juntar", action="store_true", help="Une los tercios terminados en ranking_completo")
    parser.add_argument("--santos", type=str, default="", help="Lista separada por comas")
    parser.add_argument("--workers", type=int, default=min(16, max(1, (os.cpu_count() or 4) - 4)))
    parser.add_argument("--sin-reanudar", action="store_true", help="Ignora checkpoint previo y corre desde cero")
    parser.add_argument("--prefijo", type=str, default="")
    args = parser.parse_args()

    if args.generar_tercios:
        generar_tercios()
        return

    if args.juntar:
        juntar_tercios()
        return

    if args.tercio is not None:
        if not _RUTA_TERCIOS.exists():
            generar_tercios()
        with open(_RUTA_TERCIOS, "r", encoding="utf-8") as fh:
            man = json.load(fh)
        clave = f"tercio_{args.tercio}"
        santos = list(man[clave])
        correr_lote(
            santos,
            workers=args.workers,
            prefijo=clave,
            dir_salida=_DIR_RESULTADOS,
            reanudar=not args.sin_reanudar,
            compacto=True,
            extra_meta={"tercio": args.tercio},
        )
        return

    if args.santos:
        santos = [s.strip().upper() for s in args.santos.split(",") if s.strip()]
        prefijo = args.prefijo or "ranking_papel_custom"
    elif args.todos:
        santos = sorted(p.stem for p in _DIR_DATOS.glob("*.json") if not p.name.startswith("_"))
        prefijo = args.prefijo or "ranking_papel_todos"
    else:
        santos = list(PILOTO_DEFAULT)
        prefijo = args.prefijo or "ranking_papel_piloto"

    correr_lote(santos, workers=args.workers, prefijo=prefijo, reanudar=not args.sin_reanudar)


if __name__ == "__main__":
    main()
