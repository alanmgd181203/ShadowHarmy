"""Camina a Iron en papel y deja solo lo que la gráfica necesita. No manda órdenes."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "calculadora de papel"))
sys.path.insert(0, str(RAIZ))

from casa.puerta import medir  # noqa: E402

MX = timezone(timedelta(hours=-6))
SALIDA = Path(__file__).with_name("iron-revision.json")


def hora(ms: int) -> str:
    return datetime.fromtimestamp(int(ms) / 1000, MX).strftime("%d %b %H:%M")


def main() -> None:
    pedido = {
        "casa": "mexc",
        "camino": "racha",
        "cinta": "1m",
        "santo": "LTC",
        "periodo": "personalizado",
        "desde": "2026-12-03",
        "hasta": "2026-12-10",
        "aire": 10,
        "beru": "puesto",
        "caza": True,
        "iron": True,
        "reloj": True,
        "igris": False,
        "fantasma": False,
        "beru_vars": {
            "sala": "rojo",
            "engorde_inicio": 0.20,
            "engorde_incremento": 0.003,
            "engorde_tope": 0.30,
        },
    }
    salida = medir(pedido)
    dias = ((salida.get("dibujo") or {}).get("dias")) or []
    velas = []
    acciones = []
    for i, dia in enumerate(dias):
        foto = dia.get("foto") or {}
        iron = foto.get("iron") or {}
        hechos = [
            h for h in (dia.get("hechos") or [])
            if str(h.get("quien") or "") == "iron"
        ]
        velas.append({
            "t": dia.get("t"),
            "hora": hora(int(dia.get("t") or 0)),
            "o": dia.get("o"),
            "h": dia.get("h"),
            "l": dia.get("l"),
            "c": dia.get("c"),
            "iron": iron,
            "hechos": hechos,
        })
        if hechos:
            acciones.append(i)
    SALIDA.write_text(
        json.dumps({
            "santo": "LTC",
            "casa": "MEXC",
            "desde": "2026-12-03",
            "hasta": "2026-12-10",
            "velas": velas,
            "acciones": acciones,
            "nota_iron": next((ln for ln in (salida.get("lineas") or []) if "Iron" in str(ln.get("nombre") or "")), None),
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    print("velas", len(velas), "acciones", len(acciones))
    for i in acciones[:12]:
        v = velas[i]
        print(v["hora"], [(h.get("que"), h.get("lado"), h.get("precio")) for h in v["hechos"]])


if __name__ == "__main__":
    main()
