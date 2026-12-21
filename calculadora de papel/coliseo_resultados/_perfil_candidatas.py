import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
por = {f["santo"]: f for f in tabla["filas"]}
esc = {f["santo"]: f for f in json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))["filas"]}

def rojos(t):
    n = 0
    for k in ("historia", "consistencia"):
        if t.get(k) == "rojo":
            n += 1
    if t.get("riesgo") in ("doble_rojo", "rojo"):
        n += 1
    return n

filas = []
for s, e in esc.items():
    t = por[s]
    filas.append((s, e, t))

print("n", len(filas))
print("rojos", Counter(rojos(t) for _, _, t in filas))
print("historia", Counter(t.get("historia") for _, _, t in filas))
print("riesgo", Counter(t.get("riesgo") for _, _, t in filas))
print("animo", Counter(t.get("consistencia") for _, _, t in filas))

verdes = [x for x in filas if x[2].get("historia") == "verde" and x[2].get("consistencia") == "verde" and x[2].get("riesgo") == "verde"]
print("todo verde", len(verdes), "bolsa", Counter(e.get("bolsa") for _, e, _ in verdes))
print("todo verde cinta", Counter(e.get("cinta") for _, e, _ in verdes))
print("todo verde tipo", Counter("accion" if t.get("tradfi") or s.endswith("STOCK") else "cripto" for s, _, t in verdes))

sin = [x for x in verdes if x[1].get("bolsa") == "pendiente"]
print("todo verde sin escudo btc/sp/q", len(sin))
for s, e, t in sin:
    print(s, "eth", e["eth"].get("veredicto"), "cinta", e.get("cinta"), "pnl", t.get("pnl"), "puesto", t.get("puesto"), "btc", e.get("btc"))

# duplicates
nombres = {s for s, _, _ in filas}
pares = []
for s in sorted(nombres):
    if s.endswith("STOCK") and s[:-5] in nombres:
        pares.append((s[:-5], s))
print("gemelos", len(pares), pares[:40])
