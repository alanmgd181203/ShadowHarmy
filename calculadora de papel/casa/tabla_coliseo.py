"""Tabla viva del Coliseo. Junta lo ya medido y marca el bocado mínimo.

No despierta el campamento. Lee los tercios que ya estén en disco y,
si hace falta, pide a OKX y a MEXC el paso público de cada contrato.
"""

from __future__ import annotations

import csv
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from casa.caza import SALAS_ENGORDE, mordida

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "coliseo_resultados"
SALIDA = RESULTADOS / "tabla_viva.json"
CACHE_LOTES = RESULTADOS / "lotes_casas.json"
_CACHE_SEG = 6 * 3600

_FUENTES = (
    "ranking_completo.csv",
    "tercio_1.csv",
    "tercio_2.csv",
    "tercio_3.csv",
    "mitad_monarca_avance.csv",
    "mitad_lap_avance.csv",
    "tres_cuartos_monarca_avance.csv",
    "cuarto_lap_avance.csv",
)


def bocado_rojo() -> float:
    """Red de 0,7 % después de la primera Oz de 1 %: peldaños 11 a 17."""
    sala = SALAS_ENGORDE["rojo"]
    return round(
        sum(mordida(sala["inicio"], sala["incremento"], sala["tope"], i) for i in range(11, 18)),
        3,
    )


def bocado_oz() -> float:
    """Primera Oz de 1 %: peldaños 1 a 10."""
    sala = SALAS_ENGORDE["rojo"]
    return round(
        sum(mordida(sala["inicio"], sala["incremento"], sala["tope"], i) for i in range(1, 11)),
        3,
    )


def _pedir(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "ShadowHarmy-papel"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode())


_ALIAS = {
    "BEAM": ("BEAM", "BEAMX"),
    "1000NEIROCTO": ("1000NEIROCTO", "NEIROCTO", "NEIRO"),
}


def _bases_locales(santo: str) -> tuple[str, ...]:
    nombre = str(santo or "").strip().upper()
    if nombre.endswith("STOCK"):
        corto = nombre[: -len("STOCK")]
        return (nombre, corto) if corto else (nombre,)
    if nombre in _ALIAS:
        return _ALIAS[nombre]
    candidatos = [nombre, nombre + "STOCK"]
    for pref in ("1000000", "10000", "1000", "100"):
        if nombre.startswith(pref) and len(nombre) > len(pref):
            candidatos.append(nombre[len(pref) :])
    return tuple(candidatos)


def _lote_de(mapa: dict[str, Any], santo: str) -> dict[str, float] | None:
    for base in _bases_locales(santo):
        fila = mapa.get(base)
        if fila:
            return fila
    return None


def _leer_filas() -> tuple[list[dict[str, str]], list[str]]:
    if (RESULTADOS / "ranking_completo.csv").is_file():
        fuentes = ["ranking_completo.csv"]
    else:
        fuentes = [n for n in _FUENTES[1:] if (RESULTADOS / n).is_file()]
    por_santo: dict[str, dict[str, str]] = {}
    usadas: list[str] = []
    for nombre in fuentes:
        ruta = RESULTADOS / nombre
        with ruta.open(encoding="utf-8", newline="") as fh:
            for fila in csv.DictReader(fh):
                santo = (fila.get("santo") or "").strip()
                if santo:
                    por_santo[santo] = fila
        usadas.append(nombre)
    return list(por_santo.values()), usadas


def _firma_fuentes() -> str:
    partes = []
    for nombre in _FUENTES:
        ruta = RESULTADOS / nombre
        if ruta.is_file():
            partes.append(f"{nombre}:{ruta.stat().st_mtime_ns}:{ruta.stat().st_size}")
    return "|".join(partes)


def _lotes_okx() -> dict[str, dict[str, float]]:
    inst = _pedir("https://www.okx.com/api/v5/public/instruments?instType=SWAP").get("data") or []
    ticks = _pedir("https://www.okx.com/api/v5/market/tickers?instType=SWAP").get("data") or []
    precio = {t.get("instId"): float(t.get("last") or 0) for t in ticks}
    salida: dict[str, dict[str, float]] = {}
    for row in inst:
        inst_id = str(row.get("instId") or "")
        if not inst_id.endswith("-USDT-SWAP"):
            continue
        if str(row.get("state") or "") != "live":
            continue
        base = inst_id[: -len("-USDT-SWAP")]
        px = precio.get(inst_id) or 0.0
        ct = float(row.get("ctVal") or 0) * float(row.get("ctMult") or 1)
        lote = float(row.get("lotSz") or row.get("minSz") or 0)
        if px <= 0 or ct <= 0 or lote <= 0:
            continue
        salida[base] = {"paso": round(ct * lote * px, 6), "precio": px}
    return salida


def _lotes_mexc() -> dict[str, dict[str, float]]:
    detalle = _pedir("https://contract.mexc.com/api/v1/contract/detail").get("data") or []
    ticks = _pedir("https://contract.mexc.com/api/v1/contract/ticker").get("data") or []
    if isinstance(ticks, dict):
        ticks = [ticks]
    precio = {t.get("symbol"): float(t.get("lastPrice") or t.get("fairPrice") or 0) for t in ticks}
    salida: dict[str, dict[str, float]] = {}
    for row in detalle:
        if str(row.get("settleCoin") or "") != "USDT":
            continue
        if int(row.get("state") or 0) != 0:
            continue
        base = str(row.get("baseCoin") or "").upper()
        simbolo = str(row.get("symbol") or "")
        px = precio.get(simbolo) or 0.0
        paso_moneda = float(row.get("contractSize") or 0) * float(row.get("minVol") or 0)
        if not base or px <= 0 or paso_moneda <= 0:
            continue
        salida[base] = {"paso": round(paso_moneda * px, 6), "precio": px}
    return salida


def _cargar_lotes(forzar: bool = False) -> dict[str, Any]:
    if not forzar and CACHE_LOTES.is_file():
        try:
            cache = json.loads(CACHE_LOTES.read_text(encoding="utf-8"))
            edad = time.time() - float(cache.get("tomado_unix") or 0)
            if edad < _CACHE_SEG and cache.get("okx") and cache.get("mexc"):
                return cache
        except (OSError, ValueError, TypeError):
            pass
    cache = {
        "tomado_unix": time.time(),
        "tomado_utc": datetime.now(timezone.utc).isoformat(),
        "okx": _lotes_okx(),
        "mexc": _lotes_mexc(),
    }
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    CACHE_LOTES.write_text(json.dumps(cache), encoding="utf-8")
    return cache


def _orden_fila(fila: dict[str, Any]) -> tuple[Any, ...]:
    """Mismo orden del Coliseo: historia, riesgo, constancia y ganancia por dólar."""
    hist = {"verde": 0, "amarillo": 1, "rojo": 2}
    ries = {"verde": 0, "amarillo": 1, "doble_rojo": 2}
    cons = {"verde": 0, "amarillo": 1, "rojo": 2}
    gan = fila.get("gan_x_dolar")
    return (
        hist.get(str(fila.get("historia") or ""), 9),
        ries.get(str(fila.get("riesgo") or ""), 9),
        cons.get(str(fila.get("consistencia") or ""), 9),
        -(gan if isinstance(gan, (int, float)) else -1e18),
    )


def _lado(paso: float | None, bocado: float) -> str:
    if paso is None:
        return "no_esta"
    if paso <= bocado + 1e-9:
        return "si"
    return "no"


def _num(valor: str | None) -> float | None:
    if valor is None or valor == "":
        return None
    try:
        return float(valor)
    except ValueError:
        return None


def armar(forzar_lotes: bool = False) -> dict[str, Any]:
    filas, fuentes = _leer_filas()
    red = bocado_rojo()
    oz = bocado_oz()
    lotes = _cargar_lotes(forzar=forzar_lotes)
    okx = lotes.get("okx") or {}
    mexc = lotes.get("mexc") or {}
    salida_filas = []
    for fila in filas:
        santo = fila["santo"]
        paso_okx = (_lote_de(okx, santo) or {}).get("paso")
        paso_mexc = (_lote_de(mexc, santo) or {}).get("paso")
        okx_red = _lado(paso_okx, red)
        mexc_red = _lado(paso_mexc, red)
        alguna = okx_red == "si" or mexc_red == "si"
        salida_filas.append(
            {
                "santo": santo,
                "tradfi": fila.get("tradfi") == "si",
                "historia": fila.get("historia") or "",
                "consistencia": fila.get("consistencia") or "",
                "riesgo": fila.get("riesgo") or "",
                "escudo": fila.get("escudo_igris") or "",
                "modo": fila.get("modo") or "",
                "pnl": _num(fila.get("pnl")),
                "margen": _num(fila.get("margen_100")),
                "gan_x_dolar": _num(fila.get("gan_x_dolar")),
                "meses": fila.get("meses_pos") or "",
                "dd1": _num(fila.get("dd1")),
                "paso_okx": paso_okx,
                "paso_mexc": paso_mexc,
                "okx_red": okx_red,
                "mexc_red": mexc_red,
                "okx_oz": _lado(paso_okx, oz),
                "mexc_oz": _lado(paso_mexc, oz),
                "bocado": "si" if alguna else "no",
            }
        )
    salida_filas.sort(key=_orden_fila)
    for puesto, fila in enumerate(salida_filas, start=1):
        fila["puesto"] = puesto
    payload = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "firma": _firma_fuentes(),
        "orden": "coliseo",
        "fuentes": fuentes,
        "total": len(salida_filas),
        "bocado_red": red,
        "bocado_oz": oz,
        "lotes_utc": lotes.get("tomado_utc"),
        "filas": salida_filas,
    }
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return payload


def tabla_al_dia() -> dict[str, Any]:
    firma = _firma_fuentes()
    if SALIDA.is_file():
        try:
            actual = json.loads(SALIDA.read_text(encoding="utf-8"))
            if (
                actual.get("firma") == firma
                and actual.get("filas") is not None
                and actual.get("orden") == "coliseo"
            ):
                return actual
        except (OSError, ValueError, TypeError):
            pass
    return armar()


if __name__ == "__main__":
    dato = armar(forzar_lotes=True)
    filas = dato["filas"]
    cripto = [f for f in filas if not f["tradfi"]]
    print(f"filas {dato['total']} cripto {len(cripto)} red {dato['bocado_red']} oz {dato['bocado_oz']}")
    print("bocado alguna", sum(1 for f in cripto if f["bocado"] == "si"))
    print("okx si", sum(1 for f in cripto if f["okx_red"] == "si"), "mexc si", sum(1 for f in cripto if f["mexc_red"] == "si"))
    print("ninguna", sum(1 for f in cripto if f["bocado"] == "no"))
