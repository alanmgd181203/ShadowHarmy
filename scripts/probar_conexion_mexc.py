#!/usr/bin/env python3
"""Prueba de lectura: la llave de MEXC ve la cuenta de futuros.

No abre posiciones, no cancela y no despierta al ejército.
No imprime llaves ni saldos.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import core.config as config  # noqa: E402
from core import mexc_api  # noqa: E402


def main() -> int:
    llave = getattr(config, "MEXC_API_KEY", None) or ""
    secreto = getattr(config, "MEXC_API_SECRET", None) or ""
    if not llave or not secreto:
        print("DETENIDO: el sobre no tiene la llave de MEXC")
        return 2
    try:
        filas = mexc_api.activos_futuros(llave, secreto)
    except mexc_api.MexcRechazo as exc:
        print(f"DETENIDO: {exc}")
        return 2
    monedas = {str(row.get("currency") or "").upper() for row in filas}
    if "USDT" not in monedas:
        print("DETENIDO: la llave habló, pero la cuenta de futuros no mostró USDT")
        return 2
    try:
        peaje = mexc_api.peaje_de_llave(llave, secreto, "BTC_USDT")
    except mexc_api.MexcRechazo as exc:
        print(f"DETENIDO: la cuenta respondió, pero el peaje de la llave no: {exc}")
        return 2
    print("CONECTO: la llave de MEXC ve la cuenta de futuros")
    print("USDT: si")
    print(f"peaje_taker_llave: {peaje.get('taker')}")
    print("ordenes: ninguna")
    print("ejercito: dormido")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
