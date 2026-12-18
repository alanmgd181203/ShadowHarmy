"""Pruebas de Multi-Beru: varios santos en bolsa compartida, cortos/largos, Iron e Igris único."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.puerta import medir  # noqa: E402


def _ok(nombre: str, cond: bool, detalle: str = "") -> None:
    if not cond:
        raise SystemExit(f"FALLA {nombre}" + (f": {detalle}" if detalle else ""))
    print(f"OK  {nombre}")


def _pnum(s: str) -> float:
    return float(str(s).replace("−", "-").replace(".", "").replace(",", ".").replace("+", "").strip())


def probar_duplicada() -> None:
    try:
        medir({
            "casa": "bybit",
            "camino": "racha",
            "cinta": "1m",
            "periodo": "semana",
            "santo": "LTC",
            "companeras": [{"santo": "LTC"}],
            "aire": 20,
            "beru": "puesto",
            "caza": True,
        })
    except ValueError as exc:
        _ok("rechaza moneda duplicada", "repetida" in str(exc).lower(), str(exc))
        return
    _ok("rechaza moneda duplicada", False, "no lanzó ValueError")


def probar_identidad_y_casas() -> None:
    datos = Path(__file__).resolve().parents[1] / "velas_1m" / "datos"
    if not (datos / "LTC.json").is_file() or not (datos / "ETH.json").is_file() or not (datos / "BTC.json").is_file():
        print("SKIP 1m (faltan velas locales)")
        return
    for casa in ("bybit", "okx", "mexc"):
        res = medir({
            "casa": casa,
            "camino": "racha",
            "cinta": "1m",
            "periodo": "semana",
            "santo": "LTC",
            "companeras": [{"santo": "ETH"}],
            "aire": 20,
            "beru": "puesto",
            "caza": True,
            "reloj": True,
            "iron": True,
            "igris": True,
            "fantasma": False,
        })
        json.dumps(res, allow_nan=False)
        mb = res.get("multi_beru") or []
        _ok(f"{casa}: devuelve 2 santos en multi_beru", len(mb) == 2 and {m["santo"] for m in mb} == {"LTC", "ETH"}, str(mb))
        ig = res.get("igris_resumen")
        if casa == "mexc":
            _ok("mexc: igris_resumen es None", ig is None)
        else:
            _ok(f"{casa}: igris_resumen presente", ig is not None)
        ls = {l["nombre"]: l["valor"] for l in res["lineas"]}
        cierre = _pnum(ls["Al cierre"])
        real = _pnum(ls["Realizado"])
        flot = _pnum(ls["Flotante"])
        _ok(f"{casa}: Al cierre == 20 + Realizado + Flotante", abs(cierre - (20.0 + real + flot)) <= 0.01, f"{cierre} vs {20+real+flot}")
        suma_tot = sum(float(m["total"]) for m in mb) + (float(ig["total"]) if ig else 0.0)
        _ok(f"{casa}: Al cierre == 20 + sum(frentes) + igris", abs(cierre - (20.0 + suma_tot)) <= 0.05, f"{cierre} vs {20+suma_tot:.4f}")


def main() -> None:
    probar_duplicada()
    probar_identidad_y_casas()
    print("MULTI BERU EN PIE")


if __name__ == "__main__":
    main()
