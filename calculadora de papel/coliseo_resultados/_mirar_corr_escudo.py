import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
from casa.coliseo import _MS_DIA, calcular_correlacion_btc

datos = AQUI.parent / "velas_1m" / "datos"


def dias(nombre):
    raw = json.loads((datos / f"{nombre}.json").read_text(encoding="utf-8"))
    out = {}
    for v in raw["velas"]:
        out[int(v["t"]) // _MS_DIA] = float(v["c"])
    return out

anclas = {n: dias(n) for n in ("BTC", "ETH", "SPY_OKX", "QQQ")}
for santo in ("LTC", "AAPL", "TSLA", "HLSTOCK"):
    c = dias(santo)
    print("==", santo, "dias", len(c))
    for nombre, d in anclas.items():
        corr = calcular_correlacion_btc(c, d)
        print(" ", nombre, corr)
