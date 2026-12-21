"""Multi-Beru de papel — varios santos corriendo en la misma bolsa compartida.

El campamento vivo no se enciende.

Cada moneda tiene su propio ``Cazador``, su propio ``Libro`` (viaje), su propia
legión ``Iron`` (largo + corto, fija en clase ``normal`` 0,7 % por defecto) y su
propio ``Reloj`` / ``Fantasma`` si están encendidos.

Todas comparten:
- Una sola ``bolsa`` (margen cruzado real de Bybit, OKX o MEXC vía ``_libro``).
- Un solo reloj maestro de timestamps (unión ordenada de velas del periodo).
- Un solo ``Igris`` (inverso de BTC) que lee el **neto global**
  (``sum(real_neto) + sum(masa_mental)``) contra la billetera compartida.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from casa.beru import soltar_en_recta, suelo_de_lo_abierto
from casa.caza import Cazador
from casa.igris import Igris
from casa.iron import LegionIron, factor_de_ganancia, ganancia_fraccion
from casa.viaje import Libro


@dataclass
class BeruFrente:
    santo: str
    por_t: dict[int, dict]
    wake: float
    ultimo_cierre: float
    caza: Cazador
    viaje: Libro
    legion_largo: LegionIron | None = None
    legion_corto: LegionIron | None = None
    lotes: list[list[float]] = field(default_factory=list)
    lotes_corto: list[list[float]] = field(default_factory=list)
    reloj: Any = None
    reloj_sello: str | None = None
    reloj_ahora: str | None = None
    fantasma: Any = None
    corte_fantasma: float | None = None
    lado_fantasma: str = ""
    cero_fantasma: float | None = None
    ordenes: int = 0
    rojas: int = 0
    sangres: int = 0
    sueltas: float = 0.0
    iron_toques: int = 0
    iron_megas: int = 0
    iron_cerrado: float = 0.0
    realizado_caza: float = 0.0
    realizado_beru: float = 0.0
    realizado_iron: float = 0.0
    realizado_vida: float = 0.0
    comisiones: float = 0.0

    def monedas_largo(self) -> float:
        return sum(float(l[0]) for l in self.lotes if float(l[0]) > 1e-8)

    def monedas_corto(self) -> float:
        return sum(float(l[0]) for l in self.lotes_corto if float(l[0]) > 1e-8)

    def factor_de_ahora(self, precio: float) -> float:
        monedas = self.monedas_largo()
        if monedas <= 1e-8 or precio <= 0:
            return 1.0
        flotante = sum(float(l[0]) * (precio - float(l[1])) for l in self.lotes if float(l[0]) > 1e-8)
        return factor_de_ganancia(ganancia_fraccion(self.realizado_vida, flotante, monedas * precio))

    def sincronizar_iron_orden(self, lado_orden: str, qty_cerrada: float, qty_abierta: float, precio: float, t_ms: int) -> None:
        if self.legion_largo is None and self.legion_corto is None:
            return
        if lado_orden == "LONG":
            if self.legion_corto is not None and qty_cerrada > 1e-12:
                self.legion_corto.descontar(qty_cerrada)
            if self.legion_largo is not None and qty_abierta > 1e-12:
                if self.legion_largo.cero is None or self.legion_largo.toco_mega or not self.legion_largo.vivos():
                    q0 = self.viaje.largo.quiebre()
                    ml = self.monedas_largo()
                    self.legion_largo.limpiar_si_vacio()
                    if q0 is not None and ml > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, ml, lado="LONG")
                        self.legion_largo.fijar_cero(s0 if s0 else precio)
                    else:
                        self.legion_largo.fijar_cero(precio)
                self.legion_largo.registrar_compra(qty_abierta, precio, t_ms)
        else:
            if self.legion_largo is not None and qty_cerrada > 1e-12:
                self.legion_largo.descontar(qty_cerrada)
            if self.legion_corto is not None and qty_abierta > 1e-12:
                if self.legion_corto.cero is None or self.legion_corto.toco_mega or not self.legion_corto.vivos():
                    q0 = self.viaje.corto.quiebre()
                    ms = self.monedas_corto()
                    self.legion_corto.limpiar_si_vacio()
                    if q0 is not None and ms > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, ms, lado="SHORT")
                        self.legion_corto.fijar_cero(s0 if s0 else precio)
                    else:
                        self.legion_corto.fijar_cero(precio)
                self.legion_corto.registrar_compra(qty_abierta, precio, t_ms)

    def limpiar_iron_vacio(self) -> None:
        if self.legion_largo is not None and self.monedas_largo() <= 1e-8 and not self.legion_largo.toco_mega:
            self.legion_largo.limpiar_si_vacio()
        if self.legion_corto is not None and self.monedas_corto() <= 1e-8 and not self.legion_corto.toco_mega:
            self.legion_corto.limpiar_si_vacio()

    def flotante_en(self, precio: float) -> float:
        fl = sum(float(l[0]) * (precio - float(l[1])) for l in self.lotes if float(l[0]) > 1e-8)
        fs = sum(float(l[0]) * (float(l[1]) - precio) for l in self.lotes_corto if float(l[0]) > 1e-8)
        return fl + fs

    def resumen(self, masa_mental: float) -> dict:
        ml = self.monedas_largo()
        ms = self.monedas_corto()
        px = self.ultimo_cierre
        if ml > 1e-8:
            lado = "largo"
            mon = ml
            exp = ml * px
        elif ms > 1e-8:
            lado = "corto"
            mon = -ms
            exp = -ms * px
        else:
            lado = "plano"
            mon = 0.0
            exp = 0.0
        real_neto = self.realizado_caza + self.realizado_beru + self.realizado_iron - self.comisiones
        flot = self.flotante_en(px)
        pct_px = ((px - self.wake) / self.wake * 100.0) if self.wake > 0 else 0.0
        return {
            "santo": self.santo,
            "lado": lado,
            "monedas": round(mon, 6),
            "exposicion_usd": round(exp, 4),
            "masa_mental_usd": round(masa_mental, 4),
            "ordenes": int(self.ordenes),
            "rojas": int(self.rojas),
            "sangres": int(self.sangres),
            "iron_toques": int(self.iron_toques),
            "iron_megas": int(self.iron_megas),
            "realizado_caza": round(self.realizado_caza, 4),
            "realizado_beru": round(self.realizado_beru, 4),
            "realizado_iron": round(self.realizado_iron, 4),
            "comisiones": round(self.comisiones, 4),
            "realizado_neto": round(real_neto, 4),
            "flotante": round(flot, 4),
            "total": round(real_neto + flot, 4),
            "precio_inicio": round(self.wake, 6),
            "precio_cierre": round(px, 6),
            "pct_precio": round(pct_px, 2),
            "esperas_lote": int(getattr(self.caza, "esperas_lote", 0) or 0),
        }


def _cargar_cinta_frente(casa: str, santo: str, e: dict) -> list[dict]:
    desde = e.get("desde")
    hasta = e.get("hasta")
    if e.get("cinta") == "1m":
        from casa.racha import cargar_minutos, recortar_minutos
        return list(recortar_minutos(cargar_minutos(santo), int(desde), int(hasta))["velas"])
    from casa.racha import cargar
    return list(cargar(casa, santo, desde, hasta)["velas"])


def racha_multi(
    casa: str,
    pedido: dict,
    e: dict,
    cinta_primaria: dict,
    perfil: str,
    con_iron: bool = False,
    con_igris: bool = False,
    con_reloj: bool = False,
    con_fantasma: bool = False,
) -> dict:
    """Corre N Berus en la misma bolsa compartida con un solo Igris global."""
    from casa.puerta import (
        _aplicar_orden_neta,
        _armar_foto,
        _btc_de,
        _cerrar_lotes_promedio,
        _companeras,
        _corrida_nueva,
        _costo,
        _dia_dibujo,
        _dibujo_final,
        _gaps_iron,
        _hecho,
        _info_liquidacion,
        _libro,
        _linea_igris,
        _linea_iron_legion,
        _masa_mental_caza,
        _nota_igris,
        _num,
        _num_signo,
        _pata_igris,
        _paso_reloj,
        _peaje_de,
        _sentar_fantasma,
        _tramo_iron,
        _vaciar_lotes,
        _vaciar_lotes_corto,
        _vars_beru,
        _vars_igris,
    )
    from casa.racha import cuando

    diales = _vars_beru(pedido)
    e["beru_vars"] = diales
    puerta_f = float(diales["puerta"])
    sala = str(diales["sala"])
    peaje = _peaje_de(pedido, 0.00055)
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    iron_solo_mega = str(diales.get("iron_modo") or "legion") == "unico"

    # Armar lista de santos (primaria + compañeras) sin duplicados.
    nombres: list[str] = [str(e["santo"]).upper()]
    for otra in _companeras(pedido):
        nom = str(otra["santo"]).upper()
        if nom in nombres:
            raise ValueError(f"{nom} está repetida en la lista de monedas.")
        nombres.append(nom)

    frentes: list[BeruFrente] = []
    todos_ts: set[int] = set()
    for idx, nom in enumerate(nombres):
        velas_f = list(cinta_primaria["velas"]) if idx == 0 else _cargar_cinta_frente(casa, nom, e)
        if not velas_f:
            raise ValueError(f"La cinta de {nom} está vacía en ese periodo.")
        wake_f = float(velas_f[0]["o"])
        if wake_f <= 0:
            raise ValueError(f"La apertura de {nom} no sirve.")
        por_t = {int(v["t"]): v for v in velas_f}
        todos_ts.update(por_t.keys())
        lotes_moneda = pedido.get("lotes_moneda") if isinstance(pedido.get("lotes_moneda"), dict) else {}
        paso_lote = float(lotes_moneda.get(nom) or 0) or None
        caza_f = Cazador(
            wake_f,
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
            paso_moneda=paso_lote,
        )
        ll = (
            LegionIron(_tramo_iron(diales), clase=clase_iron, gaps=_gaps_iron(diales), lado="LONG", solo_mega=iron_solo_mega)
            if con_iron
            else None
        )
        ls = (
            LegionIron(_tramo_iron(diales), clase=clase_iron, gaps=_gaps_iron(diales), lado="SHORT", solo_mega=iron_solo_mega)
            if con_iron
            else None
        )
        frentes.append(
            BeruFrente(
                santo=nom,
                por_t=por_t,
                wake=wake_f,
                ultimo_cierre=wake_f,
                caza=caza_f,
                viaje=Libro(peaje=peaje),
                legion_largo=ll,
                legion_corto=ls,
            )
        )

    reloj_ts = sorted(todos_ts)
    if not reloj_ts:
        raise ValueError("No hay velas en el periodo pedido.")

    # Igris único global + FR dinámico marea/BTC.
    btc = _btc_de(e, con_igris)
    ivars = _vars_igris(pedido)
    e["igris_vars"] = ivars
    igris = None
    btc_visto = 0.0
    mapa_fr: dict[int, float] = {}
    meta_fr: dict | None = None
    fr_dia_cache = -1
    fr_val_cache = float(ivars["fr"])
    if con_igris:
        if ivars.get("fr_modo") == "dinamico":
            from casa.marea import serie_fr_local
            mapa_fr, meta_fr = serie_fr_local(
                ventana_dias=ivars["fr_ventana"],
                fr_min=ivars["fr_min"],
                fr_max=ivars["fr_max"],
                descuento=ivars["fr_descuento"],
            )
            e["marea_meta"] = meta_fr
        t_ini = reloj_ts[0]
        if mapa_fr:
            fr_dia_cache = t_ini // 86_400_000
            fr_val_cache = float(mapa_fr.get(fr_dia_cache, ivars["fr"]))
        primera_btc = btc.get(t_ini)
        if primera_btc is None and btc:
            ts_ord = sorted(btc.keys())
            t_pick = next((tk for tk in ts_ord if tk >= t_ini), ts_ord[0])
            primera_btc = btc[t_pick]
        if primera_btc is None:
            raise ValueError("La cinta de BTC no cubre el tramo pedido.")
        btc_visto = float(primera_btc["o"])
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

    modo = str(pedido.get("modo", "cross"))
    bolsa = float(e["aire"])
    comisiones_total = 0.0
    peor_aire: float | None = None
    peor_herida = 0.0
    peor_precio: float | None = None
    peor_t: int | None = None
    vacio = False
    vacio_t: int | None = None
    borde_px: float | None = None
    vacio_causa: str = ""

    def _patas_globales(velas_t: dict[str, dict], contra: bool) -> list[tuple[str, float, float, float, str]]:
        patas: list[tuple[str, float, float, float, str]] = []
        for f in frentes:
            vf = velas_t.get(f.santo)
            for l in f.lotes:
                q = float(l[0])
                if q <= 1e-8:
                    continue
                mk = (float(vf["l"]) if contra else float(vf["c"])) if vf is not None else f.ultimo_cierre
                patas.append((f.santo, q, float(l[1]), mk, "long"))
            for l in f.lotes_corto:
                q = float(l[0])
                if q <= 1e-8:
                    continue
                mk = (float(vf["h"]) if contra else float(vf["c"])) if vf is not None else f.ultimo_cierre
                patas.append((f.santo, q, float(l[1]), mk, "short"))
        return patas

    def _cobrar_fee_frente(f: BeruFrente, notional: float) -> float:
        nonlocal bolsa, comisiones_total
        if peaje <= 1e-12 or notional <= 1e-12:
            return 0.0
        fee = float(notional) * peaje
        bolsa -= fee
        comisiones_total += fee
        f.comisiones += fee
        return fee

    prim = frentes[0]
    corrida = _corrida_nueva(e)
    dias: list[dict] = []
    # Desactivar _otras_marks legado dentro de _libro porque pasamos todas las patas explícitas.
    e_libro = dict(e)
    e_libro["otras_armadas"] = []

    for t in reloj_ts:
        velas_t: dict[str, dict] = {}
        for f in frentes:
            vf = f.por_t.get(t)
            if vf is not None:
                velas_t[f.santo] = vf
        vela_btc = btc.get(t) if con_igris else None
        registro: list[dict] = []

        # 1) Iron de cada frente (antes de caza, solo si ya venía armado).
        if con_iron:
            for f in frentes:
                vf = velas_t.get(f.santo)
                if vf is None:
                    continue
                op, lo, hi = float(vf["o"]), float(vf["l"]), float(vf["h"])
                if f.legion_largo is not None and f.legion_largo.nacio and not f.legion_largo.toco_mega:
                    for hi_ev in f.legion_largo.ver_vela(lo, hi, t, open_px=op):
                        px_oz = float(hi_ev["precio"])
                        cuanto = float(hi_ev["monedas"])
                        pnl, tomado = _cerrar_lotes_promedio(f.lotes, cuanto, px_oz, lado="LONG")
                        fee_i = _cobrar_fee_frente(f, tomado * px_oz)
                        bolsa += pnl
                        f.realizado_iron += pnl
                        f.realizado_vida += pnl - fee_i
                        f.iron_cerrado += tomado
                        f.iron_toques += 1
                        if hi_ev.get("tipo") == "mega":
                            f.iron_megas += 1
                        if tomado > 1e-12:
                            f.viaje.reducir_largo(tomado, px_oz)
                        if f is prim:
                            registro.append(_hecho("iron", hi_ev["tipo"], lado="LONG", precio=px_oz, monedas=tomado, pnl=pnl))
                if f.legion_corto is not None and f.legion_corto.nacio and not f.legion_corto.toco_mega:
                    for hi_ev in f.legion_corto.ver_vela(lo, hi, t, open_px=op):
                        px_oz = float(hi_ev["precio"])
                        cuanto = float(hi_ev["monedas"])
                        pnl, tomado = _cerrar_lotes_promedio(f.lotes_corto, cuanto, px_oz, lado="SHORT")
                        fee_i = _cobrar_fee_frente(f, tomado * px_oz)
                        bolsa += pnl
                        f.realizado_iron += pnl
                        f.realizado_vida += pnl - fee_i
                        f.iron_cerrado += tomado
                        f.iron_toques += 1
                        if hi_ev.get("tipo") == "mega":
                            f.iron_megas += 1
                        if tomado > 1e-12:
                            f.viaje.reducir_corto(tomado, px_oz)
                        if f is prim:
                            registro.append(_hecho("iron", hi_ev["tipo"], lado="SHORT", precio=px_oz, monedas=tomado, pnl=pnl))

        # 2) Caza de cada frente + chequeo de margen adverso intravela (pre-caza).
        pata_ig = _pata_igris(igris)
        patas_pre = _patas_globales(velas_t, contra=True)
        if patas_pre or pata_ig is not None:
            aire_pre, herida_pre, muerto_pre, _ = _libro(
                casa, e_libro, [], 0.0, modo, bolsa, lotes=[], inverso=pata_ig,
                precio_btc=btc_visto, otras=patas_pre, peaje=peaje,
            )
            if peor_aire is None or aire_pre < peor_aire:
                peor_aire = aire_pre
                peor_herida = herida_pre
                peor_precio = float(velas_t[prim.santo]["l"]) if prim.santo in velas_t else prim.ultimo_cierre
                peor_t = t
            if muerto_pre and not vacio:
                vacio = True
                vacio_t = t
                borde_px = float(velas_t[prim.santo]["c"]) if prim.santo in velas_t else prim.ultimo_cierre
                peor_f = min(frentes, key=lambda fr: fr.flotante_en(
                    float(velas_t[fr.santo]["l"]) if fr.santo in velas_t else fr.ultimo_cierre
                ))
                vacio_causa = peor_f.santo
                registro.append(_hecho("aire", "vaciado", precio=borde_px, herida=herida_pre))

        # 3) Ejecutar Caza + Reloj/Beru en cada frente con vela en t.
        for f in frentes:
            vf = velas_t.get(f.santo)
            if vf is None:
                continue
            lo, hi, cl = float(vf["l"]), float(vf["h"]), float(vf["c"])
            hechos = f.caza.ver(lo, hi, cl, f.factor_de_ahora(cl)) if f.fantasma is None else []
            for hecho in hechos:
                tipo = hecho["tipo"]
                if tipo in ("toma", "red"):
                    dolares = float(hecho["dolares"])
                    precio = float(hecho["precio"])
                    lado_h = str(hecho.get("lado") or "LONG").upper()
                    if dolares <= 1e-8 or precio <= 0:
                        continue
                    pnl, qty_cer, qty_ab, _, _, _ = _aplicar_orden_neta(
                        f.lotes, f.lotes_corto, f.viaje, lado_h, dolares, precio,
                        lambda ls, q, px: _cerrar_lotes_promedio(ls, q, px, lado="LONG"),
                    )
                    _cobrar_fee_frente(f, dolares)
                    if abs(pnl) > 1e-12 or qty_cer > 1e-12:
                        bolsa += pnl
                        f.realizado_caza += pnl
                    f.ordenes += 1
                    if tipo == "red":
                        f.rojas += 1
                    f.sincronizar_iron_orden(lado_h, qty_cer, qty_ab, precio, t)
                elif tipo == "sangre" and hecho.get("cierra"):
                    precio = float(hecho["precio"])
                    lado_h = str(hecho.get("lado") or "LONG").upper()
                    f.sangres += 1
                    if hecho.get("dolares") is not None:
                        dolares = float(hecho["dolares"])
                        if dolares <= 1e-8 or precio <= 0:
                            continue
                        pnl, qty_cer, qty_ab, _, _, _ = _aplicar_orden_neta(
                            f.lotes, f.lotes_corto, f.viaje, lado_h, dolares, precio,
                            lambda ls, q, px: _cerrar_lotes_promedio(ls, q, px, lado="LONG"),
                        )
                        _cobrar_fee_frente(f, dolares)
                        if abs(pnl) > 1e-12 or qty_cer > 1e-12:
                            bolsa += pnl
                            f.realizado_caza += pnl
                        f.sincronizar_iron_orden(lado_h, qty_cer, qty_ab, precio, t)
                    else:
                        if lado_h == "SHORT":
                            pnl, tomado = _vaciar_lotes_corto(f.lotes_corto, precio)
                            if tomado > 1e-12:
                                _cobrar_fee_frente(f, tomado * precio)
                                bolsa += pnl
                                f.realizado_caza += pnl
                                f.viaje.reducir_corto(tomado, precio)
                            if f.legion_corto is not None:
                                f.legion_corto.limpiar_si_vacio()
                        else:
                            pnl, tomado = _vaciar_lotes(f.lotes, precio)
                            if tomado > 1e-12:
                                _cobrar_fee_frente(f, tomado * precio)
                                bolsa += pnl
                                f.realizado_caza += pnl
                                f.viaje.reducir_largo(tomado, precio)
                            if f.legion_largo is not None:
                                f.legion_largo.limpiar_si_vacio()

            # Reloj / Beru descarga por frente.
            ml = f.monedas_largo()
            ms = f.monedas_corto()
            hubo_orden_dol = any(h["tipo"] in ("toma", "red", "sangre") and h.get("dolares") for h in hechos)
            if ml > 1e-8 and ms <= 1e-8:
                q = f.viaje.largo.quiebre()
                if q is not None:
                    suelo = suelo_de_lo_abierto(q, ml, lado="LONG")
                    if con_reloj:
                        if hubo_orden_dol or (f.reloj is not None and f.reloj.lado != "LONG"):
                            f.reloj = None
                        f.reloj, hr = _paso_reloj(f.reloj, f.lotes, lo, cl, q, suelo, sala, lado="LONG")
                        fee_r = _cobrar_fee_frente(f, float(hr.get("dolares") or 0))
                        bolsa += hr["pnl"]
                        f.realizado_beru += hr["pnl"]
                        f.realizado_vida += hr["pnl"] - fee_r
                        f.sueltas += hr["monedas"]
                        if hr["monedas"] > 1e-12 and hr["dolares"] > 0:
                            f.viaje.reducir_largo(hr["monedas"], hr["dolares"] / hr["monedas"])
                            if f.legion_largo is not None:
                                f.legion_largo.descontar(hr["monedas"])
                    elif perfil in ("normal", "dificil") and cl > q and suelo is not None:
                        hb = soltar_en_recta(perfil, q, suelo, f.lotes, cl)
                        fee_b = _cobrar_fee_frente(f, float(hb.get("dolares") or 0))
                        bolsa += hb["pnl"]
                        f.realizado_beru += hb["pnl"]
                        f.realizado_vida += hb["pnl"] - fee_b
                        f.sueltas += hb["monedas"]
                        if hb["monedas"] > 1e-12 and hb["dolares"] > 0:
                            f.viaje.reducir_largo(hb["monedas"], hb["dolares"] / hb["monedas"])
                            if f.legion_largo is not None:
                                f.legion_largo.descontar(hb["monedas"])
            elif con_reloj and ms > 1e-8 and ml <= 1e-8:
                qc = f.viaje.corto.quiebre()
                if qc is not None:
                    suelo_c = suelo_de_lo_abierto(qc, ms, lado="SHORT")
                    if hubo_orden_dol or (f.reloj is not None and f.reloj.lado != "SHORT"):
                        f.reloj = None
                    f.reloj, hr = _paso_reloj(f.reloj, f.lotes_corto, hi, cl, qc, suelo_c, sala, lado="SHORT")
                    _cobrar_fee_frente(f, float(hr.get("dolares") or 0))
                    bolsa += hr["pnl"]
                    f.realizado_beru += hr["pnl"]
                    f.sueltas += hr["monedas"]
                    if hr["monedas"] > 1e-12 and hr["dolares"] > 0:
                        f.viaje.reducir_corto(hr["monedas"], hr["dolares"] / hr["monedas"])
                        if f.legion_corto is not None:
                            f.legion_corto.descontar(hr["monedas"])

            f.limpiar_iron_vacio()
            if f.monedas_largo() <= 1e-8 and f.monedas_corto() <= 1e-8:
                f.realizado_vida = 0.0
                f.reloj = None
            f.ultimo_cierre = cl

            if con_fantasma and f.fantasma is not None and f.fantasma.ver(cl):
                f.fantasma = None

        # 4) Igris único sobre el neto global (real + masa mental de todos los frentes).
        if igris is not None and vela_btc is not None:
            px_btc = float(vela_btc["c"])
            if px_btc > 0:
                btc_visto = px_btc
                fr_hoy: float | None = None
                if mapa_fr:
                    dia_act = t // 86_400_000
                    if dia_act != fr_dia_cache:
                        fr_dia_cache = dia_act
                        fr_val_cache = float(mapa_fr.get(dia_act, ivars["fr"]))
                    fr_hoy = fr_val_cache
                real_neto = sum((f.monedas_largo() - f.monedas_corto()) * f.ultimo_cierre for f in frentes)
                mental_neto = sum(_masa_mental_caza(f.caza) for f in frentes)
                if ivars["base_margen"] == "inicial":
                    m_base = float(e["aire"])
                elif ivars["base_margen"] == "vivo":
                    patas_v = _patas_globales(velas_t, contra=False)
                    if patas_v or _pata_igris(igris) is not None:
                        m_base, _, _, _ = _libro(
                            casa, e_libro, [], 0.0, modo, bolsa, lotes=[],
                            inverso=_pata_igris(igris), precio_btc=btc_visto,
                            otras=patas_v, peaje=peaje,
                        )
                    else:
                        m_base = bolsa
                else:
                    m_base = bolsa
                pnl_ig, fee_ig, _, info_ig = igris.ver_meta(
                    btc_visto,
                    real_neto_usd=real_neto,
                    mental_neto_usd=mental_neto,
                    margen_base_usd=m_base,
                    fr_actual=fr_hoy,
                )
                bolsa += pnl_ig
                if fee_ig > 1e-12:
                    bolsa -= fee_ig
                    comisiones_total += fee_ig
                if info_ig is not None:
                    registro.append(_hecho("igris", "ajuste", **info_ig))

        # 5) Cierre de minuto: margen global + foto en corrida (primaria + Igris global).
        patas_cierre = _patas_globales(velas_t, contra=False)
        pata_ig_c = _pata_igris(igris)
        if patas_cierre or pata_ig_c is not None:
            aire_dia, herida_dia, muerto_dia, _ = _libro(
                casa, e_libro, [], 0.0, modo, bolsa, lotes=[], inverso=pata_ig_c,
                precio_btc=btc_visto, otras=patas_cierre, peaje=peaje,
            )
            if peor_aire is None or aire_dia < peor_aire:
                peor_aire = aire_dia
                peor_herida = herida_dia
                peor_precio = prim.ultimo_cierre
                peor_t = t
            if muerto_dia and not vacio:
                vacio = True
                vacio_t = t
                borde_px = prim.ultimo_cierre
                peor_f = min(frentes, key=lambda fr: fr.flotante_en(fr.ultimo_cierre))
                vacio_causa = peor_f.santo
                registro.append(_hecho("aire", "vaciado", precio=borde_px, herida=herida_dia))
        else:
            aire_dia = bolsa
            herida_dia = 0.0

        vp = velas_t.get(prim.santo)
        if vp is not None:
            ml_p = prim.monedas_largo()
            ms_p = prim.monedas_corto()
            q_p = prim.viaje.largo.quiebre() if ml_p > 1e-8 else (prim.viaje.corto.quiebre() if ms_p > 1e-8 else None)
            prom_p = (_costo(prim.lotes) / ml_p) if ml_p > 1e-8 else ((_costo(prim.lotes_corto) / ms_p) if ms_p > 1e-8 else None)
            leg_p = prim.legion_largo if (prim.legion_largo and prim.legion_largo.nacio) else prim.legion_corto
            foto = _armar_foto(
                aire=aire_dia,
                herida=herida_dia,
                monedas=ml_p - ms_p,
                vacio=bool(vacio and vacio_t == t),
                caza=prim.caza,
                perfil=perfil,
                con_reloj=con_reloj,
                quiebre=q_p,
                suelo=None,
                promedio=prom_p,
                reloj_sello=prim.reloj_sello,
                reloj_ahora=prim.reloj_ahora,
                legion=leg_p,
                igris=igris,
                precio_btc=float(vela_btc["c"]) if vela_btc else btc_visto,
                fantasma=prim.fantasma,
                oye_caza=prim.fantasma is None,
                borde=borde_px,
                cuenta_vacia=bool(vacio),
                caja=bolsa,
                realizado=bolsa - float(e["aire"]),
                comisiones=comisiones_total,
            )
            if corrida is not None:
                corrida.anotar(vp, foto, registro, vela_btc)
            else:
                dias.append(_dia_dibujo(vp, aire_dia, [], hechos=registro, btc=vela_btc, foto=foto))

    # Cierre final
    patas_fin = _patas_globales({}, contra=False)
    aire_cierre, herida_cierre, muerto_cierre, _ = _libro(
        casa, e_libro, [], 0.0, modo, bolsa, lotes=[], inverso=_pata_igris(igris),
        precio_btc=btc_visto, otras=patas_fin, peaje=peaje,
    )
    if peor_aire is None:
        peor_aire = aire_cierre
        peor_herida = herida_cierre
        peor_precio = prim.ultimo_cierre
        peor_t = reloj_ts[-1]
    if muerto_cierre and not vacio:
        vacio = True
        vacio_t = reloj_ts[-1]
        borde_px = prim.ultimo_cierre

    # Verificar invariante viaje == lotes en cada frente.
    for f in frentes:
        if abs(f.viaje.largo.cantidad - f.monedas_largo()) > 1e-4 or abs(f.viaje.corto.cantidad - f.monedas_corto()) > 1e-4:
            raise ValueError(f"El viaje y la bolsa de monedas no coinciden en {f.santo}.")

    desglose = [f.resumen(_masa_mental_caza(f.caza)) for f in frentes]
    igris_res = None
    if igris is not None:
        ig_fl = igris.marca(btc_visto) if btc_visto > 0 else 0.0
        ig_rn = igris.realizado - igris.comisiones
        igris_res = {
            "lado": igris.lado or "plano",
            "cara": round(igris.cara, 4),
            "pasos": int(igris.pasos),
            "fr": round(igris.fr, 2),
            "escalon": int(igris.escalon),
            "realizado": round(igris.realizado, 4),
            "comisiones": round(igris.comisiones, 4),
            "realizado_neto": round(ig_rn, 4),
            "flotante": round(ig_fl, 4),
            "total": round(ig_rn + ig_fl, 4),
        }

    real_total = bolsa - float(e["aire"])
    flot_total = -float(herida_cierre)
    tot_ord = sum(f.ordenes for f in frentes)
    tot_roj = sum(f.rojas for f in frentes)
    tot_san = sum(f.sangres for f in frentes)
    tot_iron_cer = sum(f.iron_cerrado for f in frentes)
    tot_iron_toq = sum(f.iron_toques for f in frentes)
    tot_iron_meg = sum(f.iron_megas for f in frentes)

    lineas = [
        {"nombre": "Santos", "valor": str(len(frentes))},
        {"nombre": "Al cierre", "valor": _num(aire_cierre, 3)},
        {"nombre": "Peor aire", "valor": _num(peor_aire, 3)},
        {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
        {"nombre": "Realizado", "valor": _num_signo(real_total, 3)},
        {"nombre": "Flotante", "valor": _num_signo(flot_total, 3)},
        {"nombre": "Comisiones", "valor": f"−{_num(comisiones_total, 3)}"},
        {"nombre": "Órdenes", "valor": str(tot_ord)},
        {"nombre": "Rojas", "valor": str(tot_roj)},
        {"nombre": "Sangre", "valor": str(tot_san)},
    ]
    if con_iron:
        lineas.append({"nombre": "Iron", "valor": f"{tot_iron_toq} toques ({tot_iron_meg} mega)" if tot_iron_toq else "0 toques"})
        lineas.append({"nombre": "Iron cerró", "valor": _num(tot_iron_cer, 3)})
    if con_igris and igris is not None:
        lineas.extend(_linea_igris(igris, meta_fr=meta_fr))

    lista_santos = ", ".join(nombres)
    estado_txt = (
        f"La bolsa se vació el {cuando(vacio_t)}" + (f" (mayor herida en {vacio_causa})" if vacio_causa else "") + "."
        if vacio and vacio_t is not None
        else f"La bolsa aguantó toda la racha sin vaciarse (peor margen {_num(peor_aire, 3)} $)."
    )
    nota_ig = (" " + _nota_igris(igris, casa, con_igris, meta_fr=meta_fr)) if con_igris else ""
    texto = (
        f"Multi-Beru ({len(frentes)} santos: {lista_santos}) en {casa.upper()} "
        f"con {_num(e['aire'], 2)} $ de margen compartido. "
        f"Al cierre: {_num(aire_cierre, 3)} $ (realizado {_num_signo(real_total, 3)}, "
        f"flotante {_num_signo(flot_total, 3)}, comisiones −{_num(comisiones_total, 3)}). "
        f"{estado_txt}{nota_ig}"
    )

    salida = {
        "casa": casa,
        "modo": modo,
        "vacia": bool(vacio),
        "texto": texto,
        "lineas": lineas,
        "dibujo": _dibujo_final(dias, corrida),
        "liquidacion": _info_liquidacion(vacio, vacio_t, borde_px, prim.wake, cuando),
        "multi_beru": desglose,
        "igris_resumen": igris_res,
    }
    return salida
