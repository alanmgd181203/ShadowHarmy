import json
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
dato = json.loads((AQUI / "escudos_prueba.json").read_text(encoding="utf-8"))
filas = dato.get("filas") or []
print("juzgados", len(filas), "faltan", dato.get("faltan"))
print("cinta", Counter(f.get("cinta") for f in filas))
vivas = [f for f in filas if f.get("cinta") == "viva"]
print("historia calendario vivas", Counter(f.get("historia_calendario") for f in vivas))
stock = [f for f in filas if str(f.get("santo", "")).endswith("STOCK") or f.get("tradfi")]
print("tradfi", len(stock), "cinta", Counter(f.get("cinta") for f in stock))
print("bolsa", Counter(f.get("bolsa") for f in filas))
print("btc", Counter(f.get("btc") for f in vivas))
print("eth", Counter((f.get("eth") or {}).get("veredicto") for f in vivas))
print("sp", Counter((f.get("sp") or {}).get("veredicto") for f in vivas))
print("q", Counter((f.get("q") or {}).get("veredicto") for f in vivas))

btc_si = {f["santo"] for f in vivas if f.get("btc") in ("si", "ancla")}
eth_si = {f["santo"] for f in vivas if (f.get("eth") or {}).get("veredicto") in ("si", "ancla")}
print("btc cubre", len(btc_si), "eth cubre", len(eth_si))
print("eth si y btc no", len(eth_si - btc_si))
print("btc si y eth no", len(btc_si - eth_si))
print("los dos", len(btc_si & eth_si))

sp_si = [f for f in vivas if (f.get("sp") or {}).get("veredicto") in ("si", "ancla")]
q_si = [f for f in vivas if (f.get("q") or {}).get("veredicto") in ("si", "ancla")]
print("sp cubre", len(sp_si), "q cubre", len(q_si))
print("bolsa sp", [f["santo"] for f in filas if f.get("bolsa") == "sp"][:30])
print("bolsa q", [f["santo"] for f in filas if f.get("bolsa") == "q"][:30])
pend = [f["santo"] for f in filas if f.get("bolsa") == "pendiente"]
print("pendientes", len(pend))
print("pendientes muestra", pend[:25])

# acciones vivas cuya historia de calendario ya no es roja
acc = [f for f in vivas if str(f.get("santo", "")).endswith("STOCK")]
print("STOCK vivas", len(acc), Counter(f.get("historia_calendario") for f in acc))
print("STOCK vivas bolsa", Counter(f.get("bolsa") for f in acc))
