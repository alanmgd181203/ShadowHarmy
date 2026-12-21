import json
from collections import Counter
from pathlib import Path

tabla = json.loads(Path(__file__).with_name("tabla_viva.json").read_text(encoding="utf-8"))
filas = tabla["filas"]
print("total", len(filas))
print("mexc", Counter(f.get("mexc_red") for f in filas))
en = [f for f in filas if f.get("mexc_red") in ("si", "no")]
print("en mexc", len(en), "cripto", sum(1 for f in en if not f.get("tradfi")), "tradfi", sum(1 for f in en if f.get("tradfi")))
print("fuera", sum(1 for f in filas if f.get("mexc_red") == "no_esta"))
