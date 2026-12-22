"""Cable vivo del ejército de papel. No reescribe la caza, la suelta, Iron ni Igris.

Cada santo lleva el mismo frente que la simulación de varios:
Cazador, libro de viaje, Reloj, Iron largo e Iron corto. Fantasma apagado.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

from core import lote_mexc

_CASA = None


def _casa():
    global _CASA
    if _CASA is not None:
        return _CASA
    raiz = Path(__file__).resolve().parents[1] / "calculadora de papel"
    if str(raiz) not in sys.path:
        sys.path.insert(0, str(raiz))
    from casa.caza import Cazador
    from casa.iron import LegionIron
    from casa.multi import BeruFrente
    from casa.viaje import Libro
    from casa import puerta

    _CASA = {
        "Cazador": Cazador,
        "LegionIron": LegionIron,
        "BeruFrente": BeruFrente,
        "Libro": Libro,
        "puerta": puerta,
    }
    return _CASA


def pedido_de_los_20() -> dict[str, Any]:
    """Los mismos diales de la simulación de los 20. Vacío, sangre, Oz y Red quedan los de la calculadora."""
    return {
        "beru": "puesto",
        "iron": "si",
        "reloj": "si",
        "fantasma": "no",
        "beru_vars": {
            "sala": "rojo",
            "engorde_inicio": 0.20,
            "engorde_incremento": 0.003,
            "engorde_tope": 0.30,
        },
    }


def nacer_frente(santo: str, wake: float):
    casa = _casa()
    puerta = casa["puerta"]
    pedido = pedido_de_los_20()
    diales = puerta._vars_beru(pedido)
    perfil = puerta._perfil_beru(pedido)
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    peaje = puerta._peaje_de(pedido, 0.00055)
    caza = casa["Cazador"](
        wake,
        vacio=diales["vacio"],
        sangre=diales["sangre"],
        oz_gap=diales["oz_gap"],
        red=diales["red"],
        red_engorde=diales["red_engorde"],
        sala=diales["sala"],
        engorde_inicio=diales["engorde_inicio"],
        engorde_incremento=diales["engorde_incremento"],
        engorde_tope=diales["engorde_tope"],
        paso=diales["paso"],
        paso_sangre_aleja=diales["paso_sangre_aleja"],
        paso_sangre_frente=diales["paso_sangre_frente"],
        paso_red_aleja=diales["paso_red_aleja"],
    )
    frente = casa["BeruFrente"](
        santo=str(santo).upper(),
        por_t={},
        wake=float(wake),
        ultimo_cierre=float(wake),
        caza=caza,
        viaje=casa["Libro"](peaje=peaje),
        legion_largo=casa["LegionIron"](
            puerta._tramo_iron(diales),
            clase=clase_iron,
            gaps=puerta._gaps_iron(diales),
            lado="LONG",
            solo_mega=str(diales.get("iron_modo") or "legion") == "unico",
        ),
        legion_corto=casa["LegionIron"](
            puerta._tramo_iron(diales),
            clase=clase_iron,
            gaps=puerta._gaps_iron(diales),
            lado="SHORT",
            solo_mega=str(diales.get("iron_modo") or "legion") == "unico",
        ),
    )
    frente.fantasma = None
    frente.diales = diales
    frente.peaje = peaje
    frente.sala = str(diales["sala"])
    frente.paso_moneda = lote_mexc.paso_moneda(str(santo).upper())
    caza.paso_moneda = float(frente.paso_moneda or 0)
    caza.remanente_monedas = 0.0
    caza._bocado_en_olla = False
    caza._bocado_espera = 0.0
    caza.solo_cuidado = False
    frente.solo_cuidado = False
    return frente


def _cobrar(frente, bolsa: dict[str, float], notional: float) -> float:
    peaje = float(getattr(frente, "peaje", 0) or 0)
    if peaje <= 1e-12 or notional <= 1e-12:
        return 0.0
    fee = float(notional) * peaje
    bolsa["aire"] = float(bolsa.get("aire") or 0) - fee
    frente.comisiones += fee
    return fee


def caminar_pulso(frente, lo: float, hi: float, cl: float, t_ms: int, bolsa: dict[str, float], *, manos: bool, solo_cuidado: bool = False, apertura: float | None = None) -> list[dict[str, Any]]:
    """Un pulso: Iron, caza, Reloj y suelta, en la misma secuencia de multi.py."""
    casa = _casa()
    puerta = casa["puerta"]
    hechos: list[dict[str, Any]] = []
    lo_f, hi_f, cl_f = float(lo), float(hi), float(cl)
    if min(lo_f, hi_f, cl_f) <= 0:
        return hechos
    santo = str(frente.santo)
    ahora = int(t_ms or time.time() * 1000)
    if frente.caza is not None:
        frente.caza.solo_cuidado = bool(solo_cuidado)

    # Iron de esta moneda recibe la apertura de la vela actual, como en la calculadora.
    apertura_iron = float(apertura) if apertura is not None and float(apertura) > 0 else frente.ultimo_cierre

    if frente.legion_largo is not None and frente.legion_largo.nacio and not frente.legion_largo.toco_mega:
        for hi_ev in frente.legion_largo.ver_vela(lo_f, hi_f, ahora, open_px=apertura_iron):
            px_oz = float(hi_ev["precio"])
            cuanto = float(hi_ev["monedas"])
            pnl, tomado = puerta._cerrar_lotes_promedio(frente.lotes, cuanto, px_oz, lado="LONG")
            fee_i = _cobrar(frente, bolsa, tomado * px_oz)
            bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
            frente.realizado_iron += pnl
            frente.realizado_vida += pnl - fee_i
            frente.iron_cerrado += tomado
            frente.iron_toques += 1
            if hi_ev.get("tipo") == "mega":
                frente.iron_megas += 1
            if tomado > 1e-12:
                frente.viaje.reducir_largo(tomado, px_oz)
            hechos.append({
                "t": ahora, "quien": "iron", "que": str(hi_ev.get("tipo") or "toque"),
                "precio": px_oz, "lado": "LONG", "monedas": tomado, "pnl": pnl,
                "manos": "abiertas" if manos else "cerradas",
                "queda_lado": frente.monedas_largo(),
            })
    if frente.legion_corto is not None and frente.legion_corto.nacio and not frente.legion_corto.toco_mega:
        for hi_ev in frente.legion_corto.ver_vela(lo_f, hi_f, ahora, open_px=apertura_iron):
            px_oz = float(hi_ev["precio"])
            cuanto = float(hi_ev["monedas"])
            pnl, tomado = puerta._cerrar_lotes_promedio(frente.lotes_corto, cuanto, px_oz, lado="SHORT")
            fee_i = _cobrar(frente, bolsa, tomado * px_oz)
            bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
            frente.realizado_iron += pnl
            frente.realizado_vida += pnl - fee_i
            frente.iron_cerrado += tomado
            frente.iron_toques += 1
            if hi_ev.get("tipo") == "mega":
                frente.iron_megas += 1
            if tomado > 1e-12:
                frente.viaje.reducir_corto(tomado, px_oz)
            hechos.append({
                "t": ahora, "quien": "iron", "que": str(hi_ev.get("tipo") or "toque"),
                "precio": px_oz, "lado": "SHORT", "monedas": tomado, "pnl": pnl,
                "manos": "abiertas" if manos else "cerradas",
                "queda_lado": frente.monedas_corto(),
            })

    vistos = frente.caza.ver(lo_f, hi_f, cl_f, frente.factor_de_ahora(cl_f)) if frente.fantasma is None else []
    for hecho in vistos:
        tipo = hecho["tipo"]
        if tipo == "espera":
            hechos.append({
                "t": ahora, "quien": "caza", "que": "espera",
                "precio": hecho.get("precio"), "lado": hecho.get("lado") or "",
            })
            continue
        if tipo in ("vacio", "red_arma", "red_mental") or (tipo == "sangre" and not hecho.get("cierra")):
            # Solo para la ficha de la vela: lo que se armó, igual que lo anota la calculadora.
            anotado = {
                "t": ahora, "quien": "caza", "que": tipo,
                "precio": hecho.get("precio"), "lado": hecho.get("lado") or "",
            }
            for clave in (
                "fase", "distancia", "numero", "peldaño", "peldaño_desde", "peldaño_hasta",
                "pasos", "cero_abs", "paso_pct", "campana_abajo", "campana_arriba",
            ):
                if hecho.get(clave) is not None:
                    anotado[clave] = hecho.get(clave)
            if tipo == "sangre":
                anotado["fase"] = "arma"
            elif tipo == "vacio" and not anotado.get("fase"):
                anotado["fase"] = "arma"
            hechos.append(anotado)
            continue
        if tipo in ("toma", "red"):
            dolares = float(hecho["dolares"])
            precio = float(hecho["precio"])
            lado_h = str(hecho.get("lado") or "LONG").upper()
            if dolares <= 1e-8 or precio <= 0:
                continue
            lado_antes, _mon_a, prom_antes = puerta._estado_posicion_neta(frente.lotes, frente.lotes_corto)
            pnl, qty_cer, qty_ab, neto_lado, neto_mon, neto_usd = puerta._aplicar_orden_neta(
                frente.lotes, frente.lotes_corto, frente.viaje, lado_h, dolares, precio,
                lambda ls, q, px: puerta._cerrar_lotes_promedio(ls, q, px, lado="LONG"),
            )
            lado_desp, _mon_d, prom_desp = puerta._estado_posicion_neta(frente.lotes, frente.lotes_corto)
            detalle = {
                "neto_lado": neto_lado,
                "neto_monedas": neto_mon,
                "neto_usd": neto_usd,
                **puerta._meta_accion_neta(lado_antes, prom_antes, lado_h, lado_desp, prom_desp),
            }
            if qty_cer > 1e-12:
                detalle["pnl"] = pnl
                detalle["cerrado"] = qty_cer
                detalle["abierto"] = qty_ab
            for clave in ("peldaño_desde", "peldaño_hasta"):
                if hecho.get(clave) is not None:
                    detalle[clave] = hecho.get(clave)
            fee_h = _cobrar(frente, bolsa, dolares)
            if fee_h > 1e-12:
                detalle["comision"] = fee_h
            if abs(pnl) > 1e-12 or qty_cer > 1e-12:
                bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
                frente.realizado_caza += pnl
            frente.ordenes += 1
            if tipo == "red":
                frente.rojas += 1
            frente.sincronizar_iron_orden(lado_h, qty_cer, qty_ab, precio, ahora)
            hechos.append({
                "t": ahora, "quien": "caza", "que": tipo, "precio": precio, "lado": lado_h,
                "dolares": dolares, "monedas": qty_ab, "manos": "abiertas" if manos else "cerradas",
                **detalle,
            })
        elif tipo == "sangre" and hecho.get("cierra"):
            precio = float(hecho["precio"])
            lado_h = str(hecho.get("lado") or "LONG").upper()
            frente.sangres += 1
            tomado = 0.0
            detalle_s: dict[str, Any] = {"cierra": True}
            if hecho.get("distancia") is not None:
                detalle_s["distancia"] = hecho.get("distancia")
            for clave in ("peldaño_desde", "peldaño_hasta"):
                if hecho.get(clave) is not None:
                    detalle_s[clave] = hecho.get(clave)
            if hecho.get("dolares") is not None:
                dolares = float(hecho["dolares"])
                if dolares <= 1e-8 or precio <= 0:
                    continue
                lado_antes, _mon_a, prom_antes = puerta._estado_posicion_neta(frente.lotes, frente.lotes_corto)
                pnl, qty_cer, qty_ab, neto_lado, neto_mon, neto_usd = puerta._aplicar_orden_neta(
                    frente.lotes, frente.lotes_corto, frente.viaje, lado_h, dolares, precio,
                    lambda ls, q, px: puerta._cerrar_lotes_promedio(ls, q, px, lado="LONG"),
                )
                lado_desp, _mon_d, prom_desp = puerta._estado_posicion_neta(frente.lotes, frente.lotes_corto)
                detalle_s.update({
                    "dolares": dolares,
                    "pnl": pnl,
                    "cerrado": qty_cer,
                    "abierto": qty_ab,
                    "neto_lado": neto_lado,
                    "neto_monedas": neto_mon,
                    "neto_usd": neto_usd,
                    **puerta._meta_accion_neta(lado_antes, prom_antes, lado_h, lado_desp, prom_desp),
                })
                fee_s = _cobrar(frente, bolsa, dolares)
                if fee_s > 1e-12:
                    detalle_s["comision"] = fee_s
                if abs(pnl) > 1e-12 or qty_cer > 1e-12:
                    bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
                    frente.realizado_caza += pnl
                frente.sincronizar_iron_orden(lado_h, qty_cer, qty_ab, precio, ahora)
            else:
                tomado = 0.0
                if lado_h == "SHORT":
                    pnl, tomado = puerta._vaciar_lotes_corto(frente.lotes_corto, precio)
                    if tomado > 1e-12:
                        _cobrar(frente, bolsa, tomado * precio)
                        bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
                        frente.realizado_caza += pnl
                        frente.viaje.reducir_corto(tomado, precio)
                    if frente.legion_corto is not None:
                        frente.legion_corto.limpiar_si_vacio()
                else:
                    pnl, tomado = puerta._vaciar_lotes(frente.lotes, precio)
                    if tomado > 1e-12:
                        _cobrar(frente, bolsa, tomado * precio)
                        bolsa["aire"] = float(bolsa.get("aire") or 0) + pnl
                        frente.realizado_caza += pnl
                        frente.viaje.reducir_largo(tomado, precio)
                    if frente.legion_largo is not None:
                        frente.legion_largo.limpiar_si_vacio()
            hechos.append({
                "t": ahora, "quien": "caza", "que": "sangre", "precio": precio, "lado": lado_h,
                "monedas": float(hecho.get("dolares") or 0) / precio if hecho.get("dolares") and precio > 0 else tomado,
                "manos": "abiertas" if manos else "cerradas",
                **detalle_s,
            })

    ml = frente.monedas_largo()
    ms = frente.monedas_corto()
    hubo_orden_dol = any(h["tipo"] in ("toma", "red", "sangre") and h.get("dolares") for h in vistos)
    if ml > 1e-8 and ms <= 1e-8:
        q = frente.viaje.largo.quiebre()
        if q is not None:
            from casa.beru import suelo_de_lo_abierto
            suelo = suelo_de_lo_abierto(q, ml, lado="LONG")
            if hubo_orden_dol or (frente.reloj is not None and frente.reloj.lado != "LONG"):
                frente.reloj = None
            frente.reloj, hr = puerta._paso_reloj(frente.reloj, frente.lotes, lo_f, cl_f, q, suelo, frente.sala, lado="LONG")
            fee_r = _cobrar(frente, bolsa, float(hr.get("dolares") or 0))
            bolsa["aire"] = float(bolsa.get("aire") or 0) + hr["pnl"]
            frente.realizado_beru += hr["pnl"]
            frente.realizado_vida += hr["pnl"] - fee_r
            frente.sueltas += hr["monedas"]
            if hr["monedas"] > 1e-12 and hr["dolares"] > 0:
                frente.viaje.reducir_largo(hr["monedas"], hr["dolares"] / hr["monedas"])
                if frente.legion_largo is not None:
                    frente.legion_largo.descontar(hr["monedas"])
                hechos.append({
                    "t": ahora, "quien": "beru", "que": "suelta", "precio": cl_f, "lado": "LONG",
                    "monedas": hr["monedas"], "manos": "abiertas" if manos else "cerradas",
                })
            frente.reloj_sello, frente.reloj_ahora, _, _ = puerta._mirar_reloj(
                frente.reloj, frente.reloj_sello, frente.reloj_ahora, None, None,
            )
    elif ms > 1e-8 and ml <= 1e-8:
        qc = frente.viaje.corto.quiebre()
        if qc is not None:
            from casa.beru import suelo_de_lo_abierto
            suelo_c = suelo_de_lo_abierto(qc, ms, lado="SHORT")
            if hubo_orden_dol or (frente.reloj is not None and frente.reloj.lado != "SHORT"):
                frente.reloj = None
            frente.reloj, hr = puerta._paso_reloj(frente.reloj, frente.lotes_corto, hi_f, cl_f, qc, suelo_c, frente.sala, lado="SHORT")
            _cobrar(frente, bolsa, float(hr.get("dolares") or 0))
            bolsa["aire"] = float(bolsa.get("aire") or 0) + hr["pnl"]
            frente.realizado_beru += hr["pnl"]
            frente.sueltas += hr["monedas"]
            if hr["monedas"] > 1e-12 and hr["dolares"] > 0:
                frente.viaje.reducir_corto(hr["monedas"], hr["dolares"] / hr["monedas"])
                if frente.legion_corto is not None:
                    frente.legion_corto.descontar(hr["monedas"])
                hechos.append({
                    "t": ahora, "quien": "beru", "que": "suelta", "precio": cl_f, "lado": "SHORT",
                    "monedas": hr["monedas"], "manos": "abiertas" if manos else "cerradas",
                })
            frente.reloj_sello, frente.reloj_ahora, _, _ = puerta._mirar_reloj(
                frente.reloj, frente.reloj_sello, frente.reloj_ahora, None, None,
            )

    frente.limpiar_iron_vacio()
    if frente.monedas_largo() <= 1e-8 and frente.monedas_corto() <= 1e-8:
        frente.realizado_vida = 0.0
        frente.reloj = None
    frente.ultimo_cierre = cl_f
    return hechos


def foto_frente(frente) -> dict[str, Any]:
    if frente is None:
        return {"vivo": False, "texto": "Beru aún no ha despertado en este santo"}
    casa = _casa()
    puerta = casa["puerta"]
    ml = frente.monedas_largo()
    ms = frente.monedas_corto()
    q = frente.viaje.largo.quiebre() if ml > 1e-8 else (frente.viaje.corto.quiebre() if ms > 1e-8 else None)
    foto = puerta._foto_beru(
        "",
        True,
        ml - ms,
        q,
        None,
        None,
        frente.reloj_sello,
        frente.reloj_ahora,
    )
    foto["caza"] = puerta._foto_caza(frente.caza)
    foto["cero"] = getattr(frente.caza, "cero_abs", frente.wake)
    foto["oz"] = getattr(frente.caza, "oz", None)
    foto["red"] = getattr(frente.caza, "red", None)
    foto["fantasma"] = False
    return foto
