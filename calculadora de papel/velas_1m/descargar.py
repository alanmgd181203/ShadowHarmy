#!/usr/bin/env python3
"""Descarga velas de 1 minuto (1 año → hoy) en 6 tantos.

Una sola cinta por moneda (MEXC → OKX → Bybit). Las tres casas pueden leerla.
No sube a Drive ni al repo: solo disco local.

Uso:
  python descargar.py --parte 2
  python descargar.py --parte 2 --dry-run
  python descargar.py --parte 1 --hilos 2
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LISTA = AQUI / "lista_1385.txt"
DATOS = AQUI / "datos"
UA = {"User-Agent": "CasaDePapel-Velas1m/1.0"}
PARTES_DEFAULT = 6
HILOS_DEFAULT = 2
MAX_REINTENTOS = 12
# pausa base entre peticiones: 0 = lo más rápido; si la IP frena, se espera solo entonces
CFG = {"pausa": 0.0}
_IO = threading.Lock()
# Un solo reloj de castigo: si un hilo ve 429, todos esperan.
_FRENADO = {"hasta": 0.0, "avisos": 0}
_FRENADO_LOCK = threading.Lock()


def _ahora_ms() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


def _hace_un_anio_ms() -> int:
    return int((datetime.now(timezone.utc) - timedelta(days=365)).timestamp() * 1000)


def _dia_utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")


def cargar_lista() -> list[str]:
    if not LISTA.is_file():
        raise SystemExit(f"Falta la lista: {LISTA}")
    monedas = []
    vistos: set[str] = set()
    for linea in LISTA.read_text(encoding="utf-8").splitlines():
        nombre = linea.strip()
        if not nombre or nombre.startswith("#"):
            continue
        clave = nombre.upper()
        if clave in vistos:
            continue
        vistos.add(clave)
        monedas.append(nombre)
    return monedas


def trozo(monedas: list[str], parte: int, partes: int) -> list[str]:
    if parte < 1 or parte > partes:
        raise SystemExit(f"--parte debe ser 1..{partes}")
    n = len(monedas)
    base, resto = divmod(n, partes)
    # partes 1..resto tienen un ítem extra
    inicio = 0
    for p in range(1, parte):
        inicio += base + (1 if p <= resto else 0)
    largo = base + (1 if parte <= resto else 0)
    return monedas[inicio : inicio + largo]


def progreso_path(parte: int) -> Path:
    return AQUI / f"tanto{parte}.txt"


def leer_hechas(parte: int) -> dict[str, str]:
    path = progreso_path(parte)
    hechas: dict[str, str] = {}
    if not path.is_file():
        return hechas
    for linea in path.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        partes = linea.split()
        if len(partes) >= 2:
            hechas[partes[0].upper()] = partes[1]
        elif len(partes) == 1:
            hechas[partes[0].upper()] = ""
    return hechas


def anotar_hecha(parte: int, moneda: str, dia: str) -> None:
    path = progreso_path(parte)
    with _IO:
        with path.open("a", encoding="utf-8") as f:
            f.write(f"{moneda} {dia}\n")


def anotar_error(parte: int, moneda: str, motivo: str) -> None:
    path = AQUI / f"tanto{parte}_errores.txt"
    with _IO:
        with path.open("a", encoding="utf-8") as f:
            f.write(f"{moneda}\t{_dia_utc(_ahora_ms())}\t{motivo}\n")


def _log(msg: str) -> None:
    with _IO:
        print(msg, flush=True)


def _sleep_jitter(seg: float | None = None) -> None:
    """Si seg es None, usa la pausa base (0 = sin espera). Con bloqueo IP se pasa la espera real."""
    if seg is None:
        base = float(CFG["pausa"])
        if base <= 0:
            return
        time.sleep(base)
        return
    time.sleep(max(0.0, float(seg)) + random.uniform(0.0, 0.05))


def _es_limite_api(msg: str, codigo=None) -> bool:
    """Freno de IP aunque venga en el JSON (HTTP 200)."""
    texto = str(msg or "").lower()
    if any(
        t in texto
        for t in (
            "rate limit",
            "too many",
            "exceeded",
            "too frequent",
            "frequency",
            "ratelimit",
            "429",
        )
    ):
        return True
    try:
        c = int(codigo)
    except (TypeError, ValueError):
        c = None
    # Bybit 10006; OKX 50011 / 50013
    return c in (10006, 10018, 429, 50011, 50013)


def _respetar_freno() -> None:
    """Si la IP está castigada, todos los hilos miran el mismo reloj."""
    while True:
        with _FRENADO_LOCK:
            falta = float(_FRENADO["hasta"]) - time.time()
        if falta <= 0:
            return
        time.sleep(min(falta, 1.0) + random.uniform(0.0, 0.05))


def _castigar_ip(segundos: float, detalle: str) -> None:
    """Alarga el castigo global y espera. Poco ruido en el log."""
    segundos = max(3.0, float(segundos))
    with _FRENADO_LOCK:
        nuevo = time.time() + segundos
        alarga = nuevo > float(_FRENADO["hasta"])
        if alarga:
            _FRENADO["hasta"] = nuevo
        _FRENADO["avisos"] = int(_FRENADO["avisos"]) + 1
        avisos = int(_FRENADO["avisos"])
        if alarga and (avisos <= 2 or avisos % 15 == 0):
            _log(f"  … freno IP ({detalle}); pausa global {segundos:.1f}s")
    _respetar_freno()


def _esperar_limite(intento: int, detalle: str) -> None:
    # Empieza en ~5s y sube; todos los hilos comparten el castigo.
    espera = min(180.0, 5.0 * (2 ** max(0, intento - 1)) + random.uniform(0.5, 2.0))
    _castigar_ip(espera, detalle)


def http_json(url: str) -> tuple[object, dict[str, str]]:
    """GET JSON. Respeta 429 / Retry-After. No tumba el script."""
    ultimo_err = ""
    for intento in range(1, MAX_REINTENTOS + 1):
        _respetar_freno()
        req = urllib.request.Request(url, headers=UA)
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                headers = {k.lower(): v for k, v in resp.headers.items()}
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw), headers
        except urllib.error.HTTPError as e:
            ultimo_err = f"HTTP {e.code}"
            # 403 desde este entorno (p. ej. Bybit) suele ser bloqueo fijo: no quemar minutos.
            if e.code == 403:
                raise RuntimeError(ultimo_err)
            if e.code in (418, 429) or e.code >= 500:
                ra = e.headers.get("Retry-After") if e.headers else None
                if ra:
                    try:
                        espera = float(ra)
                    except ValueError:
                        espera = 30.0
                else:
                    espera = min(180.0, 5.0 * (2 ** max(0, intento - 1)) + random.uniform(0.5, 2.0))
                _castigar_ip(espera, ultimo_err)
                continue
            raise
        except urllib.error.URLError as e:
            ultimo_err = f"red: {e.reason}"
            espera = min(60.0, (2 ** intento) + random.uniform(0.5, 2.0))
            _castigar_ip(espera, ultimo_err)
            continue
    raise RuntimeError(f"Agoté reintentos ({ultimo_err})")


def _ordenar_unicas(velas: list[dict]) -> list[dict]:
    por_t: dict[int, dict] = {}
    for v in velas:
        t = int(v["t"])
        por_t[t] = {
            "t": t,
            "o": float(v["o"]),
            "h": float(v["h"]),
            "l": float(v["l"]),
            "c": float(v["c"]),
        }
    return [por_t[t] for t in sorted(por_t)]


# --- Fuentes ---


def velas_mexc(santo: str, desde: int, hasta: int) -> list[dict]:
    """Min1 en contract USDT. Símbolos: BTC_USDT o AAPLSTOCK_USDT."""
    simbolo = f"{santo}_USDT"
    # MEXC devuelve como máximo ~2000 velas por llamada → bloques de 1 día (1440 Min1).
    bloque = 1 * 24 * 60 * 60 * 1000
    todas: list[dict] = []
    cursor = desde
    def _bloque(inicio_ms: int, fin_ms: int) -> list[dict]:
        params = urllib.parse.urlencode(
            {
                "symbol": simbolo,
                "interval": "Min1",
                # MEXC contract/kline pide start/end en segundos (no ms).
                "start": str(inicio_ms // 1000),
                "end": str(fin_ms // 1000),
            }
        )
        url = f"https://contract.mexc.com/api/v1/contract/kline/{simbolo}?{params}"
        cuerpo = None
        for intento in range(1, MAX_REINTENTOS + 1):
            cuerpo, _ = http_json(url)
            _sleep_jitter()
            if isinstance(cuerpo, dict) and cuerpo.get("success") is False:
                msg = str(cuerpo.get("message") or cuerpo.get("msg") or "MEXC falló")
                if _es_limite_api(msg, cuerpo.get("code")):
                    _esperar_limite(intento, f"mexc {msg}")
                    continue
                if "not exist" in msg.lower() or "invalid" in msg.lower() or "symbol" in msg.lower():
                    return []
                raise RuntimeError(msg)
            break
        else:
            raise RuntimeError("Agoté reintentos (mexc límite API)")
        data = cuerpo.get("data") if isinstance(cuerpo, dict) else cuerpo
        lote: list[dict] = []
        if isinstance(data, dict) and "time" in data:
            tiempos = data.get("time") or []
            for i, t_raw in enumerate(tiempos):
                t = int(t_raw)
                if t < 10_000_000_000:
                    t *= 1000
                if t < desde or t > hasta:
                    continue
                lote.append(
                    {
                        "t": t,
                        "o": float(data["open"][i]),
                        "h": float(data["high"][i]),
                        "l": float(data["low"][i]),
                        "c": float(data["close"][i]),
                    }
                )
        elif isinstance(data, list):
            for fila in data:
                if not isinstance(fila, (list, dict)):
                    continue
                if isinstance(fila, dict):
                    t = int(fila.get("time") or fila.get("t") or 0)
                    if t < 10_000_000_000:
                        t *= 1000
                    lote.append(
                        {
                            "t": t,
                            "o": float(fila.get("open") or fila["o"]),
                            "h": float(fila.get("high") or fila["h"]),
                            "l": float(fila.get("low") or fila["l"]),
                            "c": float(fila.get("close") or fila["c"]),
                        }
                    )
                else:
                    t = int(fila[0])
                    if t < 10_000_000_000:
                        t *= 1000
                    lote.append(
                        {
                            "t": t,
                            "o": float(fila[1]),
                            "h": float(fila[2]),
                            "l": float(fila[3]),
                            "c": float(fila[4]),
                        }
                    )
        return lote

    # Sonda: si el primer día y un día reciente están vacíos, el símbolo no existe.
    primer_fin = min(desde + bloque - 1, hasta)
    primero = _bloque(desde, primer_fin)
    if not primero:
        reciente_ini = max(desde, hasta - bloque + 1)
        if reciente_ini > desde and not _bloque(reciente_ini, hasta):
            return []

    if primero:
        todas.extend(primero)
    cursor = primer_fin + 1
    while cursor <= hasta:
        fin = min(cursor + bloque - 1, hasta)
        lote = _bloque(cursor, fin)
        if lote:
            todas.extend(lote)
        cursor = fin + 1
    return _ordenar_unicas(todas)


def velas_okx(santo: str, desde: int, hasta: int) -> list[dict]:
    """history-candles 1m del SWAP USDT."""
    inst = f"{santo}-USDT-SWAP"
    por_t: dict[int, dict] = {}
    after = hasta + 60_000
    vacios = 0
    for _ in range(20_000):
        params = urllib.parse.urlencode(
            {"instId": inst, "bar": "1m", "after": str(after), "limit": "100"}
        )
        url = "https://www.okx.com/api/v5/market/history-candles?" + params
        cuerpo = None
        for intento in range(1, MAX_REINTENTOS + 1):
            cuerpo, _ = http_json(url)
            _sleep_jitter()
            if not isinstance(cuerpo, dict):
                cuerpo = None
                break
            if str(cuerpo.get("code", "0")) not in ("0", "0.0"):
                msg = str(cuerpo.get("msg") or "OKX error")
                codigo = cuerpo.get("code")
                if _es_limite_api(msg, codigo):
                    _esperar_limite(intento, f"okx {msg}")
                    continue
                if "doesn't exist" in msg.lower() or "not exist" in msg.lower() or "51001" in msg:
                    return []
                raise RuntimeError(msg)
            break
        else:
            raise RuntimeError("Agoté reintentos (okx límite API)")
        if not isinstance(cuerpo, dict):
            break
        filas = cuerpo.get("data") or []
        if not filas:
            vacios += 1
            if vacios >= 2:
                break
            continue
        vacios = 0
        for fila in filas:
            t = int(fila[0])
            if t < desde or t > hasta:
                continue
            por_t[t] = {
                "t": t,
                "o": float(fila[1]),
                "h": float(fila[2]),
                "l": float(fila[3]),
                "c": float(fila[4]),
            }
        after = int(filas[-1][0])
        if after <= desde:
            break
    return [por_t[t] for t in sorted(por_t)]


def velas_bybit(santo: str, desde: int, hasta: int) -> list[dict]:
    """kline linear interval=1 (minuto), hasta 1000 por página."""
    simbolo = f"{santo}USDT"
    por_t: dict[int, dict] = {}
    end = hasta
    vacios = 0
    for _ in range(20_000):
        params = urllib.parse.urlencode(
            {
                "category": "linear",
                "symbol": simbolo,
                "interval": "1",
                "start": str(desde),
                "end": str(end),
                "limit": "1000",
            }
        )
        url = "https://api.bybit.com/v5/market/kline?" + params
        cuerpo = None
        for intento in range(1, MAX_REINTENTOS + 1):
            cuerpo, _ = http_json(url)
            _sleep_jitter()
            if not isinstance(cuerpo, dict):
                cuerpo = None
                break
            rc = cuerpo.get("retCode")
            try:
                rc_i = int(rc)
            except (TypeError, ValueError):
                rc_i = -1
            if rc_i != 0:
                msg = str(cuerpo.get("retMsg") or "Bybit error")
                if _es_limite_api(msg, rc_i):
                    _esperar_limite(intento, f"bybit {msg}")
                    continue
                if "not found" in msg.lower() or "invalid symbol" in msg.lower() or "10001" in msg:
                    return []
                raise RuntimeError(msg)
            break
        else:
            raise RuntimeError("Agoté reintentos (bybit límite API)")
        if not isinstance(cuerpo, dict):
            break
        filas = ((cuerpo.get("result") or {}).get("list")) or []
        if not filas:
            vacios += 1
            if vacios >= 2:
                break
            continue
        vacios = 0
        ts_min = None
        for fila in filas:
            t = int(fila[0])
            if t < desde or t > hasta:
                continue
            por_t[t] = {
                "t": t,
                "o": float(fila[1]),
                "h": float(fila[2]),
                "l": float(fila[3]),
                "c": float(fila[4]),
            }
            ts_min = t if ts_min is None else min(ts_min, t)
        if ts_min is None or ts_min <= desde:
            break
        end = ts_min - 1
    return [por_t[t] for t in sorted(por_t)]


def descargar_moneda(santo: str, desde: int, hasta: int) -> tuple[list[dict], str]:
    errores: list[str] = []
    for nombre, fn in (
        ("mexc", velas_mexc),
        ("okx", velas_okx),
        ("bybit", velas_bybit),
    ):
        try:
            velas = fn(santo, desde, hasta)
        except Exception as e:
            errores.append(f"{nombre}: {e}")
            continue
        if velas:
            return velas, nombre
        errores.append(f"{nombre}: vacío")
    raise RuntimeError(" | ".join(errores) if errores else "sin fuente")


def guardar(santo: str, velas: list[dict], fuente: str, desde: int, hasta: int) -> Path:
    DATOS.mkdir(parents=True, exist_ok=True)
    final = DATOS / f"{santo.upper()}.json"
    parcial = DATOS / f"{santo.upper()}.json.parcial"
    meta = {
        "santo": santo.upper(),
        "intervalo": "1m",
        "fuente": fuente,
        "desde_ms": desde,
        "hasta_ms": hasta,
        "n_velas": len(velas),
        "primera": _dia_utc(velas[0]["t"]) if velas else None,
        "ultima": _dia_utc(velas[-1]["t"]) if velas else None,
        "completo": True,
        "ts_guardado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "nota": "Cinta única para Bybit/OKX/MEXC en la casa de papel.",
        "velas": velas,
    }
    parcial.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    parcial.replace(final)
    return final


def _una_moneda(
    parte: int,
    i: int,
    total: int,
    moneda: str,
    desde: int,
    hasta: int,
) -> str:
    """ok | fail — una moneda, sin carrera entre casas."""
    _log(f"[{i}/{total}] {moneda} — descargando…")
    try:
        velas, fuente = descargar_moneda(moneda, desde, hasta)
        if not velas:
            raise RuntimeError("sin velas")
        path = guardar(moneda, velas, fuente, desde, hasta)
        dia = _dia_utc(velas[-1]["t"])
        anotar_hecha(parte, moneda, dia)
        _log(f"  OK {moneda} fuente={fuente} velas={len(velas)} última={dia} → {path.name}")
        return "ok"
    except Exception as e:
        _log(f"  FALLA {moneda}: {e}")
        anotar_error(parte, moneda, str(e))
        return "fail"


def main() -> int:
    ap = argparse.ArgumentParser(description="Descarga velas 1m en 6 tantos (casa de papel).")
    ap.add_argument("--parte", type=int, required=True, help="Número de tanto (1..6)")
    ap.add_argument("--partes", type=int, default=PARTES_DEFAULT, help="Total de tantos (default 6)")
    ap.add_argument("--dry-run", action="store_true", help="Solo lista monedas del tanto")
    ap.add_argument(
        "--hilos",
        type=int,
        default=HILOS_DEFAULT,
        help=f"Monedas en paralelo (default {HILOS_DEFAULT}; cada una sigue MEXC→OKX→Bybit)",
    )
    ap.add_argument(
        "--pausa",
        type=float,
        default=0.0,
        help="Pausa base entre peticiones (0 = máximo; el script igual espera si la IP lo pide)",
    )
    args = ap.parse_args()

    CFG["pausa"] = max(0.0, float(args.pausa))
    hilos = max(1, int(args.hilos))

    monedas = cargar_lista()
    lote = trozo(monedas, args.parte, args.partes)
    hechas = leer_hechas(args.parte)
    desde = _hace_un_anio_ms()
    hasta = _ahora_ms()

    print(f"Lista total: {len(monedas)}")
    print(f"Parte {args.parte}/{args.partes}: {len(lote)} monedas")
    print(f"Rango UTC: {_dia_utc(desde)} → {_dia_utc(hasta)}")
    print(f"Hilos: {hilos} (varias monedas; sin carrera entre casas)")
    print(f"Pausa base: {CFG['pausa']}s (0 = a tope; si la IP frena, espera y sigue)")
    print(f"Progreso: {progreso_path(args.parte)}")
    print(f"Datos: {DATOS}")

    if args.dry_run:
        for i, m in enumerate(lote, 1):
            marca = "HECHA" if m.upper() in hechas else "PENDIENTE"
            print(f"{i:4d}  {m}  [{marca}]")
        return 0

    DATOS.mkdir(parents=True, exist_ok=True)
    pendientes: list[tuple[int, str]] = []
    skip = 0
    for i, moneda in enumerate(lote, 1):
        clave = moneda.upper()
        if clave in hechas and (DATOS / f"{clave}.json").is_file():
            _log(f"[{i}/{len(lote)}] {moneda} — ya en tanto{args.parte}.txt, salto")
            skip += 1
            continue
        pendientes.append((i, moneda))

    ok = 0
    fail = 0
    with ThreadPoolExecutor(max_workers=hilos) as pool:
        futuros = [
            pool.submit(_una_moneda, args.parte, i, len(lote), moneda, desde, hasta)
            for i, moneda in pendientes
        ]
        for fut in as_completed(futuros):
            if fut.result() == "ok":
                ok += 1
            else:
                fail += 1

    print(f"\nListo parte {args.parte}: ok={ok} saltadas={skip} fallas={fail}")
    return 0 if fail == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
