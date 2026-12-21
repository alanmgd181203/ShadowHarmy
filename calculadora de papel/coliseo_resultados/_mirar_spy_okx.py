import json
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "velas_1m" / "datos" / "SPY_OKX.json"
raw = json.loads(p.read_text(encoding="utf-8"))
v = raw["velas"]
dt = v[1]["t"] - v[0]["t"]
print(raw.get("fuente"), raw.get("primera"), raw.get("ultima"), len(v), "dt", dt, "c0", v[0]["c"], "c1", v[-1]["c"], "min", min(x["c"] for x in v), "max", max(x["c"] for x in v))
