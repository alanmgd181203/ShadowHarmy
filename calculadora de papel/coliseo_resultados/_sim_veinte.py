"""Simulación de papel de las 20 primeras del subranking MEXC. No despierta el campamento."""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from casa.puerta import medir  # noqa: E402
from casa.racha import cargar_minutos  # noqa: E402
from casa.tabla_coliseo import tabla_al_dia  # noqa: E402

SALIDA = Path(__file__).resolve().parent / "sim_veinte_mexc.json"
PREFIJOS = (("1000000", 1_000_000), ("10000", 10_000), ("1000", 1_000), ("100", 100))


def _contratos() -> dict[str, dict]:
    crudo = json.loads(
        urllib.request.urlopen("https://contract.mexc.com/api/v1/contract/detail", timeout=40).read().decode()
    )
    salida = {}
    for row in crudo.get("data") or []:
        if str(row.get("settleCoin") or "") != "USDT":
            continue
        if int(row.get("state") or 0) != 0:
            continue
        base = str(row.get("baseCoin") or "").upper()
        paso = float(row.get("contractSize") or 0) * float(row.get("minVol") or 0)
        if base and paso > 0:
            salida[base] = {"symbol": row.get("symbol"), "paso_contrato": paso}
    return salida


def _paso_en_cinta(santo: str, contratos: dict[str, dict]) -> float:
    if santo in contratos:
        return float(contratos[santo]["paso_contrato"])
    for pref, escala in PREFIJOS:
        if santo.startswith(pref) and santo[len(pref) :] in contratos:
            return float(contratos[santo[len(pref) :]]["paso_contrato"]) / float(escala)
    raise ValueError(f"MEXC no trae contrato para {santo}.")


def main() -> None:
    tabla = tabla_al_dia()
    veinte = [f for f in tabla["filas"] if not f["tradfi"] and f.get("mexc_red") == "si"][:20]
    if len(veinte) < 20:
        raise SystemExit(f"Solo hay {len(veinte)} en el subranking MEXC.")
    contratos = _contratos()
    lotes = {}
    margen = 0.0
    ficha = []
    t_min = None
    t_max = None
    for fila in veinte:
        santo = fila["santo"]
        cinta = cargar_minutos(santo)
        velas = cinta["velas"]
        t0 = int(velas[0]["t"])
        t1 = int(velas[-1]["t"])
        t_min = t0 if t_min is None else min(t_min, t0)
        t_max = t1 if t_max is None else max(t_max, t1)
        paso = _paso_en_cinta(santo, contratos)
        lotes[santo] = paso
        margen += float(fila.get("margen") or 0)
        ficha.append(
            {
                "santo": santo,
                "margen": fila.get("margen"),
                "paso_moneda": paso,
                "paso_usd_ultima": round(paso * float(velas[-1]["c"]), 6),
                "primera": datetime.fromtimestamp(t0 / 1000, timezone.utc).isoformat(),
                "ultima": datetime.fromtimestamp(t1 / 1000, timezone.utc).isoformat(),
                "fuente": cinta.get("fuente"),
                "modo_coliseo": fila.get("modo"),
            }
        )
    desde = datetime.fromtimestamp(t_min / 1000, timezone.utc).strftime("%Y-%m-%d")
    hasta = datetime.fromtimestamp(t_max / 1000, timezone.utc).strftime("%Y-%m-%d")
    # El recorte es por día de México; un día de colchón cubre el borde UTC.
    pedido = {
        "casa": "mexc",
        "camino": "racha",
        "cinta": "1m",
        "periodo": "personalizado",
        "desde": desde,
        "hasta": hasta,
        "santo": veinte[0]["santo"],
        "companeras": [{"santo": f["santo"]} for f in veinte[1:]],
        "aire": round(margen, 2),
        "modo": "cross",
        "caza": True,
        "iron": True,
        "reloj": True,
        "igris": True,
        "fantasma": False,
        "beru": "puesto",
        "perfil": "normal",
        "lotes_moneda": lotes,
        "beru_vars": {
            "sala": "rojo",
            "engorde_inicio": 0.20,
            "engorde_incremento": 0.003,
            "engorde_tope": 0.30,
        },
    }
    print(f"Arranca: {len(veinte)} santos, margen {pedido['aire']} $, {desde} a {hasta}", flush=True)
    t0 = time.perf_counter()
    salida = medir(pedido)
    salida["ficha"] = ficha
    salida["pedido_aire"] = pedido["aire"]
    salida["desde"] = desde
    salida["hasta"] = hasta
    salida["segundos"] = round(time.perf_counter() - t0, 1)
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")
    print(salida.get("texto") or "", flush=True)
    print(f"Guardado en {SALIDA.name} en {salida['segundos']} s", flush=True)


if __name__ == "__main__":
    main()
