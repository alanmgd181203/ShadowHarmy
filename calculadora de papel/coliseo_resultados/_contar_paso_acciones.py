import json
from collections import Counter
from pathlib import Path

tabla = json.loads(Path(__file__).with_name("tabla_viva.json").read_text(encoding="utf-8"))
red = float(tabla["bocado_red"])
oz = float(tabla["bocado_oz"])
acc = [f for f in tabla["filas"] if f.get("tradfi")]
stock = [f for f in acc if str(f.get("santo", "")).endswith("STOCK")]
print("bocado red", red, "oz", oz)
print("tradfi", len(acc), "mexc", Counter(f.get("mexc_red") for f in acc))
print("STOCK", len(stock), "mexc", Counter(f.get("mexc_red") for f in stock))

def pasos(filas):
    vals = [float(f["paso_mexc"]) for f in filas if isinstance(f.get("paso_mexc"), (int, float))]
    if not vals:
        return
    vals.sort()
    print("  con paso", len(vals), "min", round(vals[0], 4), "mediana", round(vals[len(vals)//2], 4), "max", round(vals[-1], 4))
    print("  caben en red", sum(1 for v in vals if v <= red + 1e-9), "no caben", sum(1 for v in vals if v > red + 1e-9))

print("tradfi pasos")
pasos(acc)
print("STOCK pasos")
pasos(stock)

# ejemplos
muestra = []
for nombre in ["AAPLSTOCK", "AAPL", "TSLA", "SPY", "QQQ", "QQQSTOCK", "SPX500", "HLSTOCK", "MSFT", "AMZN"]:
    f = next((x for x in tabla["filas"] if x["santo"] == nombre), None)
    if f:
        muestra.append((nombre, f.get("paso_mexc"), f.get("mexc_red"), f.get("tradfi")))
print("muestra", muestra)

# cripto del subranking para comparar
cripto = [f for f in tabla["filas"] if not f.get("tradfi") and f.get("mexc_red") == "si"]
cp = sorted(float(f["paso_mexc"]) for f in cripto if isinstance(f.get("paso_mexc"), (int, float)))
print("cripto subranking paso mediana", round(cp[len(cp)//2], 4) if cp else None)

# acciones en mexc cuyo paso cabe
caben = [f for f in stock if f.get("mexc_red") == "si"]
print("STOCK que caben", len(caben))
print("ejemplos caben", [(f["santo"], f.get("paso_mexc")) for f in caben[:8]])
no = [f for f in stock if f.get("mexc_red") == "no"]
print("ejemplos no caben", [(f["santo"], f.get("paso_mexc")) for f in no[:8]])
