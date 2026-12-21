import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
por = {f["santo"]: f for f in tabla["filas"]}
dato = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
filas = dato["filas"]
pend = [f for f in filas if f.get("bolsa") == "pendiente"]

def accion(f):
    return str(f["santo"]).endswith("STOCK") or bool(f.get("tradfi"))

print("pendientes", len(pend))
print("cinta", Counter(f.get("cinta") for f in pend))
print("tipo", Counter("accion" if accion(f) else "cripto" for f in pend))

vivos = [f for f in pend if f.get("cinta") == "viva"]
muertos = [f for f in pend if f.get("cinta") == "muerta"]
print("vivos", len(vivos), "tipo", Counter("accion" if accion(f) else "cripto" for f in vivos))
print("muertos", len(muertos), "tipo", Counter("accion" if accion(f) else "cripto" for f in muertos))

print("vivos btc", Counter(f.get("btc") for f in vivos))
print("vivos eth", Counter((f.get("eth") or {}).get("veredicto") for f in vivos))
print("vivos sp", Counter((f.get("sp") or {}).get("veredicto") for f in vivos))
print("vivos q", Counter((f.get("q") or {}).get("veredicto") for f in vivos))
print("vivos calendario", Counter(f.get("historia_calendario") for f in vivos))

eth_si = [f for f in vivos if (f.get("eth") or {}).get("veredicto") in ("si", "ancla")]
print("pendientes vivos que ETH si cubre", len(eth_si))
for f in eth_si:
    print(" ", f["santo"], "btc", f.get("btc"), "eth", f["eth"].get("motivo"), "sp", f["sp"].get("veredicto"), "q", f["q"].get("veredicto"), "hist", f.get("historia_calendario"), "puesto", por.get(f["santo"], {}).get("puesto"), "pnl", por.get(f["santo"], {}).get("pnl"))

dudosos = [f for f in vivos if "dudoso" in {
    f.get("btc"),
    (f.get("eth") or {}).get("veredicto"),
    (f.get("sp") or {}).get("veredicto"),
    (f.get("q") or {}).get("veredicto"),
}]
print("vivos con algun dudoso", len(dudosos))

nadie = []
for f in vivos:
    vals = [f.get("btc"), (f.get("eth") or {}).get("veredicto"), (f.get("sp") or {}).get("veredicto"), (f.get("q") or {}).get("veredicto")]
    if all(v in ("no", "n/a") for v in vals):
        nadie.append(f)
print("vivos donde todos dicen no", len(nadie))

print("--- ranking colors pendientes vivos ---")
print("historia tabla", Counter(por[f["santo"]].get("historia") for f in vivos if f["santo"] in por))
print("riesgo", Counter(por[f["santo"]].get("riesgo") for f in vivos if f["santo"] in por))
print("animo", Counter(por[f["santo"]].get("consistencia") for f in vivos if f["santo"] in por))

limpios = []
for f in vivos:
    t = por.get(f["santo"])
    if t and t.get("historia") == "verde" and t.get("consistencia") == "verde" and t.get("riesgo") == "verde":
        limpios.append(f)
print("pendientes vivos limpios", len(limpios), [f["santo"] for f in limpios])

print("--- acciones pendientes vivas ---")
for f in vivos:
    if accion(f):
        t = por.get(f["santo"], {})
        print(f["santo"], "cal", f.get("historia_calendario"), f.get("primera"), f.get("ultima"),
              "btc", f.get("btc"), "eth", f["eth"].get("veredicto"),
              "sp", f["sp"].get("veredicto"), f["sp"].get("motivo"),
              "q", f["q"].get("veredicto"), f["q"].get("motivo"),
              "pnl", t.get("pnl"), "puesto", t.get("puesto"))

print("--- muertos muestra ---")
print(Counter("accion" if accion(f) else "cripto" for f in muertos))
print([f["santo"] for f in muertos if not accion(f)])
