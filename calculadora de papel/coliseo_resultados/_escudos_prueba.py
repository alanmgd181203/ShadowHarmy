"""Prueba de escudos: BTC, ETH, SP500 y Nasdaq 100.

No despierta el campamento. Reusa la caminata sin escudo que el Coliseo
ya guardó, y solo vuelve a caminar cuando el santo sí sigue al escudo.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from pathlib import Path
from typing import Any

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from casa.coliseo import (  # noqa: E402
    _MS_DIA,
    _btc_mov_72h,
    _semaforo_historia,
    _veredicto_igris,
    calcular_correlacion_btc,
    simular_velas,
)
from casa.coliseo import _vars_igris  # noqa: E402
from casa.marea import serie_fr_local  # noqa: E402

DATOS = RAIZ / "velas_1m" / "datos"
SALIDA = AQUI / "escudos_prueba.json"
FUENTES = (
    "tercio_1.json",
    "mitad_monarca_avance.json",
    "mitad_lap_avance.json",
    "tres_cuartos_monarca_avance.json",
    "cuarto_lap_avance.json",
)
ANCLAS = {
    "btc": "BTC",
    "eth": "ETH",
    "sp": "SPY_OKX",
    "q": "QQQ",
}

_W_ANCLA: dict[str, dict[str, dict[int, float]]] = {}
_W_FR: dict[int, float] = {}
_W_SIN: dict[str, dict[str, Any]] = {}
_W_BTC: dict[str, str] = {}


def _dias_calendario(primera: str, ultima: str) -> int:
    if not primera or not ultima:
        return 0
    return (date.fromisoformat(ultima) - date.fromisoformat(primera)).days + 1


def _cargar_guardados() -> dict[str, dict[str, Any]]:
    por: dict[str, dict[str, Any]] = {}
    for nombre in FUENTES:
        raw = json.loads((AQUI / nombre).read_text(encoding="utf-8"))
        for fila in raw.get("resultados") or []:
            santo = str(fila.get("santo") or "").upper()
            if santo:
                por[santo] = fila
    return por


def _mapa_ancla(santo: str) -> dict[str, dict[int, float]]:
    raw = json.loads((DATOS / f"{santo}.json").read_text(encoding="utf-8"))
    cierres: dict[int, float] = {}
    aperturas: dict[int, float] = {}
    dias: dict[int, float] = {}
    for vela in raw["velas"]:
        t = int(vela["t"])
        c = float(vela["c"])
        cierres[t] = c
        aperturas[t] = float(vela["o"])
        dias[t // _MS_DIA] = c
    return {"c": cierres, "o": aperturas, "dia": dias, "mov": _btc_mov_72h(dias)}


def _init(sin_por_santo: dict[str, dict[str, Any]], btc_por_santo: dict[str, str]) -> None:
    global _W_ANCLA, _W_FR, _W_SIN, _W_BTC
    _W_SIN = sin_por_santo
    _W_BTC = btc_por_santo
    _W_ANCLA = {clave: _mapa_ancla(nombre) for clave, nombre in ANCLAS.items()}
    iv = _vars_igris({})
    fr_map, _ = serie_fr_local(
        ventana_dias=iv["fr_ventana"],
        fr_min=iv["fr_min"],
        fr_max=iv["fr_max"],
        descuento=iv["fr_descuento"],
    )
    _W_FR = fr_map


def _cierres_dia(velas: list[dict[str, Any]]) -> dict[int, float]:
    out: dict[int, float] = {}
    for vela in velas:
        out[int(vela["t"]) // _MS_DIA] = float(vela["c"])
    return out


def _corr_ya_dice_no(corr: dict[str, Any]) -> tuple[str, str] | None:
    cg = corr.get("corr_global")
    cm = corr.get("corr_mediana_mes")
    if cg is None or corr.get("obs", 0) < 20:
        return "dudoso", "pocos días comunes"
    if cg < 0.20 or (cm is not None and cm < 0.15):
        return "no", f"corr baja ({cg:.2f})"
    if corr.get("meses_eval", 0) >= 6 and corr.get("meses_corr_alta", 0) <= 1:
        return "no", f"solo {corr.get('meses_corr_alta', 0)}/{corr.get('meses_eval', 0)} meses lo sigue"
    return None


def _compacto_sin(sin_i: dict[str, Any]) -> dict[str, Any]:
    return {
        "max_dd_1": sin_i.get("max_dd_1"),
        "max_dd_2": sin_i.get("max_dd_2"),
        "pnl_total": sin_i.get("pnl_total"),
        "meses": sin_i.get("meses") or [],
    }


def _juzgar(santo: str, clave: str, velas: list[dict[str, Any]], cierres: dict[int, float]) -> dict[str, Any]:
    ancla = ANCLAS[clave]
    if santo == ancla:
        return {"veredicto": "ancla", "motivo": "es el escudo", "corr": 1.0, "camino": False}
    corr = calcular_correlacion_btc(cierres, _W_ANCLA[clave]["dia"])
    temprano = _corr_ya_dice_no(corr)
    if temprano is not None:
        return {
            "veredicto": temprano[0],
            "motivo": temprano[1],
            "corr": corr.get("corr_global"),
            "camino": False,
        }
    ancla_map = _W_ANCLA[clave]
    con_i = simular_velas(
        velas,
        con_igris=True,
        con_iron=True,
        con_reloj=True,
        btc_closes=ancla_map["c"],
        btc_opens=ancla_map["o"],
        mapa_fr=_W_FR,
        btc_mov72=ancla_map["mov"],
    )
    con_i.pop("cierres_dia", None)
    veredicto, motivo = _veredicto_igris(santo, corr, _W_SIN[santo], con_i)
    sin_dd = float(_W_SIN[santo].get("max_dd_1") or 0.0)
    con_dd = float(con_i.get("max_dd_1") or 0.0)
    return {
        "veredicto": veredicto,
        "motivo": motivo,
        "corr": corr.get("corr_global"),
        "camino": True,
        "dd1": con_dd,
        "ayuda_dd1": round(sin_dd - con_dd, 4),
        "pnl": con_i.get("pnl_total"),
    }


def _cinta_viva(velas: list[dict[str, Any]]) -> bool:
    if len(velas) < 3:
        return False
    paso = int(velas[1]["t"]) - int(velas[0]["t"])
    return paso == 60_000


def evaluar(santo: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    raw = json.loads((DATOS / f"{santo}.json").read_text(encoding="utf-8"))
    velas = raw["velas"]
    primera = str(raw.get("primera") or "")
    ultima = str(raw.get("ultima") or "")
    dias_vela = round(len(velas) / 1440.0, 1)
    dias_cal = _dias_calendario(primera, ultima)
    viva = _cinta_viva(velas)
    if not viva:
        muerto = {"veredicto": "n/a", "motivo": "cinta muerta", "corr": None, "camino": False}
        return {
            "santo": santo,
            "primera": primera,
            "ultima": ultima,
            "dias_vela": dias_vela,
            "dias_calendario": dias_cal,
            "historia_vela": _semaforo_historia(dias_vela),
            "historia_calendario": "n/a",
            "cinta": "muerta",
            "eth": muerto,
            "sp": muerto,
            "q": muerto,
            "segs": round(time.perf_counter() - t0, 2),
        }
    cierres = _cierres_dia(velas)
    juicio = {"eth": _juzgar(santo, "eth", velas, cierres)}
    if _W_BTC.get(santo) in ("si", "ancla"):
        salto = {"veredicto": "no_pedido", "motivo": "ya lo cubre BTC", "corr": None, "camino": False}
        juicio["sp"] = salto
        juicio["q"] = salto
    else:
        juicio["sp"] = _juzgar(santo, "sp", velas, cierres)
        juicio["q"] = _juzgar(santo, "q", velas, cierres)
    return {
        "santo": santo,
        "primera": primera,
        "ultima": ultima,
        "dias_vela": dias_vela,
        "dias_calendario": dias_cal,
        "historia_vela": _semaforo_historia(dias_vela),
        "historia_calendario": _semaforo_historia(float(dias_cal)),
        "cinta": "viva",
        "eth": juicio["eth"],
        "sp": juicio["sp"],
        "q": juicio["q"],
        "segs": round(time.perf_counter() - t0, 2),
    }


def _bolsa(fila: dict[str, Any]) -> str:
    if fila.get("cinta") == "muerta":
        return "pendiente"
    if fila["btc"] in ("si", "ancla"):
        cubre_btc = True
    else:
        cubre_btc = False
    sp = fila["sp"]["veredicto"]
    q = fila["q"]["veredicto"]
    cubre_sp = sp in ("si", "ancla")
    cubre_q = q in ("si", "ancla")
    if not cubre_btc and not cubre_sp and not cubre_q:
        return "pendiente"
    if cubre_btc:
        return "btc"
    if cubre_sp and cubre_q:
        ayuda_sp = float(fila["sp"].get("ayuda_dd1") or 0.0)
        ayuda_q = float(fila["q"].get("ayuda_dd1") or 0.0)
        if ayuda_q > ayuda_sp + 0.05:
            return "q"
        if ayuda_sp > ayuda_q + 0.05:
            return "sp"
        corr_sp = float(fila["sp"].get("corr") or 0.0)
        corr_q = float(fila["q"].get("corr") or 0.0)
        return "q" if corr_q > corr_sp else "sp"
    if cubre_sp and not cubre_btc:
        return "sp"
    if cubre_q and not cubre_btc:
        return "q"
    if cubre_btc:
        return "btc"
    if cubre_sp:
        return "sp"
    return "q"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--santos", default="")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--limite", type=int, default=0)
    args = parser.parse_args()

    guardados = _cargar_guardados()
    tabla = json.loads((AQUI / "tabla_viva.json").read_text(encoding="utf-8"))
    acciones_sueltas = {"MSTR", "META", "SPY", "TQQQ", "AAPL", "TSLA", "AMZN", "GOOGL", "MSFT", "QQQ", "NVDA"}
    orden = [
        f["santo"]
        for f in tabla["filas"]
        if f.get("mexc_red") == "si"
        and (
            not f.get("tradfi")
            or str(f["santo"]).endswith("STOCK")
            or f["santo"] in acciones_sueltas
        )
    ]
    if args.santos:
        pedidos = [s.strip().upper() for s in args.santos.split(",") if s.strip()]
    else:
        pedidos = orden
    if args.limite:
        pedidos = pedidos[: args.limite]

    sin_por = {s: _compacto_sin(guardados[s]["sin_igris"]) for s in pedidos if s in guardados}
    btc_por = {s: str(guardados[s].get("escudo_igris") or "") for s in sin_por}
    faltan = [s for s in pedidos if s not in sin_por or not (DATOS / f"{s}.json").exists()]
    pendientes = [s for s in pedidos if s not in faltan]

    hechos: dict[str, dict[str, Any]] = {}
    if SALIDA.exists() and not args.santos:
        prev = json.loads(SALIDA.read_text(encoding="utf-8"))
        for fila in prev.get("filas") or []:
            if fila.get("santo") in sin_por and fila.get("cinta") and fila.get("eth") and fila.get("sp") and fila.get("q"):
                hechos[fila["santo"]] = fila
        if hechos:
            print(f"Reanudo con {len(hechos)} ya juzgados.", flush=True)
    pendientes = [s for s in pendientes if s not in hechos]

    print(f"Escudos: {len(pendientes)} por juzgar, {len(hechos)} listos, {len(faltan)} sin cinta.", flush=True)
    t0 = time.perf_counter()
    if pendientes:
        with ProcessPoolExecutor(
            max_workers=max(1, args.workers),
            initializer=_init,
            initargs=(sin_por, btc_por),
        ) as pool:
            futuros = {pool.submit(evaluar, s): s for s in pendientes}
            n = 0
            for fut in as_completed(futuros):
                santo = futuros[fut]
                n += 1
                try:
                    fila = fut.result()
                except Exception as exc:
                    print(f"[ERR] {santo} {exc}", flush=True)
                    continue
                base = guardados[santo]
                fila["tradfi"] = bool(base.get("tradfi"))
                fila["btc"] = base.get("escudo_igris") or ""
                fila["bolsa"] = _bolsa(fila)
                hechos[santo] = fila
                print(
                    f"[{len(hechos):>4}/{len(pedidos)}] {santo:<14} "
                    f"cinta={fila.get('cinta', '?'):<6} cal={fila['historia_calendario']:<8} btc={fila['btc']:<6} "
                    f"eth={fila['eth']['veredicto']:<6} sp={fila['sp']['veredicto']:<6} "
                    f"q={fila['q']['veredicto']:<6} bolsa={fila['bolsa']:<10} "
                    f"({fila['segs']}s)",
                    flush=True,
                )
                if n % 20 == 0:
                    _guardar(hechos, orden, faltan, time.perf_counter() - t0)

    _guardar(hechos, orden, faltan, time.perf_counter() - t0)
    print(f"Listo en {time.perf_counter() - t0:.1f}s. {SALIDA.name}", flush=True)
    return 0


def _guardar(hechos: dict[str, dict[str, Any]], orden: list[str], faltan: list[str], segs: float) -> None:
    filas = [hechos[s] for s in orden if s in hechos]
    extra = [hechos[s] for s in hechos if s not in orden]
    filas.extend(extra)
    for fila in filas:
        fila["bolsa"] = _bolsa(fila)
    SALIDA.write_text(
        json.dumps(
            {
                "anclas": ANCLAS,
                "faltan": faltan,
                "segs": round(segs, 1),
                "filas": filas,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    raise SystemExit(main())
