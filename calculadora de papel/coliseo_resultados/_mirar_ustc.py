import json
from pathlib import Path

datos = Path(__file__).resolve().parents[1] / "velas_1m" / "datos"
for santo in ("USTC", "XCN", "LTC", "BTC"):
    raw = json.loads((datos / f"{santo}.json").read_text(encoding="utf-8"))
    v = raw["velas"]
    dt = int(v[1]["t"]) - int(v[0]["t"])
    muestra = [float(x["c"]) for x in v[:: max(1, len(v) // 40)]]
    print(santo, raw.get("fuente"), "n", len(v), "dt", dt, "rango", round(max(muestra) - min(muestra), 6), "c0", v[0]["c"], "c1", v[-1]["c"])
