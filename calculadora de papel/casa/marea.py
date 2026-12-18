"""Indicador local de marea (TOTAL3-proxy contra BTC) para el FR dinámico de Igris.

Rescatado de ``regalo:core/factor_relacion_r.py`` y ``regalo:cirugias/escudo_dual/ojo.py``,
alimentado únicamente con las velas locales de 1 minuto (sin internet).

Pipeline (sin mirar el futuro: en el día UTC ``D`` solo entran días cerrados ``< D``):
  1. Se calcula el retorno diario igual-peso de la cesta de altcoins (ex-BTC, ex-ETH)
     y el retorno diario de BTC.
  2. En la ventana de los últimos ``ventana_dias`` retornos alineados (mínimo ``min_obs``):
     ``R_crudo = std(marea) / std(BTC)`` (desviación muestral ``n - 1``).
  3. ``R_vol = clamp(R_crudo, fr_min, fr_max)``.
  4. Si ``redondear`` es cierto: ``R_red = round(R_vol, 1)`` (décima, mata fricción).
  5. ``R_final = max(fr_min, R_red - descuento)``.

Los cierres diarios extraídos de cada archivo 1m se guardan en una caché ligera dentro
de ``velas_1m/datos/_cache_marea_diaria.json`` (ignorada por git) y se refrescan solo
si cambia el tamaño o la fecha de modificación del archivo fuente.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Sequence

MS_DIA = 86_400_000
_EPS = 1e-12

# Cesta TOTAL3-proxy (ex-BTC, ex-ETH) — mismas 15 alts líquidas de factor_relacion_r.py.
CESTA_TOTAL3: tuple[str, ...] = (
    "SOL",
    "XRP",
    "BNB",
    "ADA",
    "DOGE",
    "AVAX",
    "DOT",
    "LINK",
    "LTC",
    "ATOM",
    "NEAR",
    "UNI",
    "APT",
    "SUI",
    "AAVE",
)

VENTANA_DEFECTO = 30
FR_MIN_DEFECTO = 1.0
FR_MAX_DEFECTO = 1.8
DESCUENTO_DEFECTO = 0.0

_DATOS_DIR = Path(__file__).resolve().parents[1] / "velas_1m" / "datos"
_CACHE_PATH = _DATOS_DIR / "_cache_marea_diaria.json"
_CACHE_DISCO_CARGADA = False
# sym -> (mtime_ns, size, {dia_utc: cierre})
_MEM_CIERRES: dict[str, tuple[int, int, dict[int, float]]] = {}


def _desviacion(xs: Sequence[float]) -> float:
    """Desviación estándar muestral (n - 1)."""
    n = len(xs)
    if n < 2:
        return 0.0
    mu = sum(xs) / n
    var = sum((x - mu) ** 2 for x in xs) / (n - 1)
    return math.sqrt(max(0.0, var))


def _cargar_cache_disco() -> None:
    global _CACHE_DISCO_CARGADA
    if _CACHE_DISCO_CARGADA:
        return
    _CACHE_DISCO_CARGADA = True
    if not _CACHE_PATH.is_file():
        return
    try:
        crudo = json.loads(_CACHE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return
    if not isinstance(crudo, dict):
        return
    for sym, ent in crudo.items():
        if not isinstance(ent, dict):
            continue
        try:
            mt = int(ent["m"])
            sz = int(ent["s"])
            c_map = {int(k): float(v) for k, v in (ent.get("c") or {}).items()}
        except (KeyError, TypeError, ValueError):
            continue
        _MEM_CIERRES[str(sym).upper()] = (mt, sz, c_map)


def _guardar_cache_disco() -> None:
    try:
        if not _DATOS_DIR.is_dir():
            return
        payload = {
            sym: {"m": mt, "s": sz, "c": {str(d): c for d, c in c_map.items()}}
            for sym, (mt, sz, c_map) in _MEM_CIERRES.items()
        }
        tmp = _CACHE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
        tmp.replace(_CACHE_PATH)
    except OSError:
        pass


def _cierres_diarios_archivo(sym: str) -> tuple[dict[int, float], bool]:
    """Lee cierres diarios UTC de ``velas_1m/datos/<SYM>.json`` usando caché."""
    _cargar_cache_disco()
    clave = str(sym or "").strip().upper()
    if not clave:
        return {}, False
    path = _DATOS_DIR / f"{clave}.json"
    if not path.is_file():
        return {}, False
    try:
        st = path.stat()
    except OSError:
        return {}, False
    cached = _MEM_CIERRES.get(clave)
    if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
        return cached[2], False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError):
        return {}, False
    velas = data.get("velas") or []
    out: dict[int, float] = {}
    ultimo_t_por_dia: dict[int, int] = {}
    for v in velas:
        try:
            ts = int(v["t"])
            if ts < 10**11:
                ts *= 1000
            c = float(v["c"])
        except (KeyError, TypeError, ValueError):
            continue
        if c <= 0:
            continue
        dia = ts // MS_DIA
        prev_t = ultimo_t_por_dia.get(dia)
        if prev_t is None or ts >= prev_t:
            ultimo_t_por_dia[dia] = ts
            out[dia] = c
    _MEM_CIERRES[clave] = (st.st_mtime_ns, st.st_size, out)
    return out, True


def construir_retornos(
    btc_diario: dict[int, float],
    alts_diario: dict[str, dict[int, float]],
    *,
    min_alts: int = 3,
) -> tuple[list[int], list[float], list[float]]:
    """Construye series alineadas ``(dias_utc, ret_btc, ret_marea)`` de días consecutivos."""
    if not btc_diario or len(alts_diario) < min_alts:
        return [], [], []
    dias_btc = sorted(btc_diario.keys())
    dias_out: list[int] = []
    r_btc_out: list[float] = []
    r_marea_out: list[float] = []
    alt_maps = list(alts_diario.values())
    for i in range(1, len(dias_btc)):
        d0 = dias_btc[i - 1]
        d1 = dias_btc[i]
        if d1 - d0 != 1:
            continue
        b0 = float(btc_diario[d0])
        b1 = float(btc_diario[d1])
        if b0 <= 0 or b1 <= 0:
            continue
        retornos_alts: list[float] = []
        for am in alt_maps:
            a0 = am.get(d0)
            a1 = am.get(d1)
            if a0 is not None and a1 is not None and a0 > 0 and a1 > 0:
                retornos_alts.append((float(a1) / float(a0)) - 1.0)
        if len(retornos_alts) < min_alts:
            continue
        dias_out.append(d1)
        r_btc_out.append((b1 / b0) - 1.0)
        r_marea_out.append(sum(retornos_alts) / len(retornos_alts))
    return dias_out, r_btc_out, r_marea_out


def ajustar_fr(
    r_crudo: float,
    *,
    fr_min: float = FR_MIN_DEFECTO,
    fr_max: float = FR_MAX_DEFECTO,
    descuento: float = DESCUENTO_DEFECTO,
    redondear: bool = True,
) -> float:
    """Aplica cinturón ``[fr_min, fr_max]``, redondeo a décima opcional y descuento."""
    lo = max(0.0, float(fr_min))
    hi = max(lo, float(fr_max))
    r_vol = max(lo, min(hi, float(r_crudo)))
    r_val = round(r_vol + 1e-12, 1) if redondear else r_vol
    desc = max(0.0, min(1.0, float(descuento)))
    return round(max(lo, r_val - desc), 6)


def serie_fr_diaria(
    btc_diario: dict[int, float],
    alts_diario: dict[str, dict[int, float]],
    *,
    ventana_dias: int = VENTANA_DEFECTO,
    fr_min: float = FR_MIN_DEFECTO,
    fr_max: float = FR_MAX_DEFECTO,
    descuento: float = DESCUENTO_DEFECTO,
    redondear: bool = True,
    min_obs: int = 5,
    min_alts: int = 3,
) -> dict[int, float]:
    """Devuelve ``{dia_utc: fr}`` usando únicamente retornos cerrados estrictamente ``< dia_utc``."""
    ventana = max(2, int(ventana_dias))
    minimo = max(2, int(min_obs))
    dias, r_btc, r_marea = construir_retornos(btc_diario, alts_diario, min_alts=min_alts)
    n = len(dias)
    if n < minimo:
        return {}
    out: dict[int, float] = {}
    for idx in range(minimo - 1, n):
        ini = max(0, idx - ventana + 1)
        sb = _desviacion(r_btc[ini : idx + 1])
        if sb <= _EPS:
            continue
        sm = _desviacion(r_marea[ini : idx + 1])
        fr = ajustar_fr(
            sm / sb,
            fr_min=fr_min,
            fr_max=fr_max,
            descuento=descuento,
            redondear=redondear,
        )
        # El retorno de dias[idx] cierra al final de dias[idx] -> aplica al día siguiente y siguientes hasta el próximo cierre.
        d_vigente = dias[idx] + 1
        d_hasta = dias[idx + 1] if (idx + 1) < n else d_vigente
        for d in range(d_vigente, d_hasta + 1):
            out[d] = fr
    return out


def serie_fr_local(
    *,
    ventana_dias: int = VENTANA_DEFECTO,
    fr_min: float = FR_MIN_DEFECTO,
    fr_max: float = FR_MAX_DEFECTO,
    descuento: float = DESCUENTO_DEFECTO,
    redondear: bool = True,
    min_obs: int = 5,
    cesta: Sequence[str] | None = None,
) -> tuple[dict[int, float], dict]:
    """Construye la serie diaria de FR dinámico desde ``velas_1m/datos/``."""
    syms = tuple(str(s).strip().upper() for s in (cesta or CESTA_TOTAL3) if str(s).strip())
    btc, sucio = _cierres_diarios_archivo("BTC")
    alts: dict[str, dict[int, float]] = {}
    for sym in syms:
        if sym in ("BTC", "ETH"):
            continue
        dc, chg = _cierres_diarios_archivo(sym)
        if chg:
            sucio = True
        if len(dc) >= 2:
            alts[sym] = dc
    if sucio:
        _guardar_cache_disco()
    mapa = serie_fr_diaria(
        btc,
        alts,
        ventana_dias=ventana_dias,
        fr_min=fr_min,
        fr_max=fr_max,
        descuento=descuento,
        redondear=redondear,
        min_obs=min_obs,
    )
    meta = {
        "ok": bool(mapa),
        "alts_usadas": len(alts),
        "alts": sorted(alts.keys()),
        "dias": len(mapa),
        "ventana": int(ventana_dias),
        "fr_min": float(fr_min),
        "fr_max": float(max(fr_min, fr_max)),
        "descuento": float(descuento),
    }
    return mapa, meta


def fr_para_ts(mapa: dict[int, float], t_ms: int, fallback: float = 1.0) -> float:
    """Devuelve el FR vigente para ``t_ms`` (ms UTC), o ``fallback`` si no hay historia suficiente."""
    if not mapa:
        return float(fallback)
    dia = int(t_ms) // MS_DIA
    val = mapa.get(dia)
    return float(val) if val is not None else float(fallback)
