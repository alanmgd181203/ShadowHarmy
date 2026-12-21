import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
sueltas = {"MSTR", "META", "SPY", "TQQQ", "AAPL", "TSLA", "AMZN", "GOOGL", "MSFT", "QQQ", "NVDA"}
orden = [
    f["santo"]
    for f in tabla["filas"]
    if f.get("mexc_red") == "si"
    and (not f.get("tradfi") or str(f["santo"]).endswith("STOCK") or f["santo"] in sueltas)
]
universo = set(orden)
dato = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
todas = dato.get("filas") or []
filas = [f for f in todas if f["santo"] in universo]
print("archivo", len(todas), "universo pedido", len(universo), "dentro", len(filas))
print("faltan del universo", sorted(universo - {f["santo"] for f in filas})[:20])
print("fuera del universo guardados", len(todas) - len(filas))
print("cinta", Counter(f.get("cinta") for f in filas))
print("bolsa", Counter(f.get("bolsa") for f in filas))

vivas = [f for f in filas if f.get("cinta") == "viva"]
print("btc", Counter(f.get("btc") for f in vivas))
print("eth", Counter((f.get("eth") or {}).get("veredicto") for f in vivas))
print("sp", Counter((f.get("sp") or {}).get("veredicto") for f in vivas))
print("q", Counter((f.get("q") or {}).get("veredicto") for f in vivas))

btc_si = {f["santo"] for f in vivas if f.get("btc") in ("si", "ancla")}
eth_si = {f["santo"] for f in vivas if (f.get("eth") or {}).get("veredicto") in ("si", "ancla")}
print("btc cubre", len(btc_si), "eth cubre", len(eth_si))
print("ambos", len(btc_si & eth_si))
print("btc si eth no", len(btc_si - eth_si), sorted(btc_si - eth_si))
print("eth si btc no", len(eth_si - btc_si), sorted(eth_si - btc_si))

def es_accion(f):
    s = str(f["santo"])
    return s.endswith("STOCK") or bool(f.get("tradfi")) or s in sueltas

acc = [f for f in filas if es_accion(f)]
cri = [f for f in filas if not es_accion(f)]
print("acciones", len(acc), "cinta", Counter(f.get("cinta") for f in acc), "bolsa", Counter(f.get("bolsa") for f in acc))
print("cripto", len(cri), "cinta", Counter(f.get("cinta") for f in cri), "bolsa", Counter(f.get("bolsa") for f in cri))

acc_vivas = [f for f in acc if f.get("cinta") == "viva"]
print("acciones vivas calendario", Counter(f.get("historia_calendario") for f in acc_vivas))
print("acciones muertas", sum(1 for f in acc if f.get("cinta") == "muerta"))

for bolsa in ("sp", "q"):
    nombres = [f["santo"] for f in filas if f.get("bolsa") == bolsa]
    print("bolsa", bolsa, len(nombres))
    print(nombres)

pend = [f for f in filas if f.get("bolsa") == "pendiente"]
print("pendientes", len(pend), "muertas", sum(1 for f in pend if f.get("cinta") == "muerta"))
print("pendientes vivos", [f["santo"] for f in pend if f.get("cinta") == "viva"])

sp_si = [f["santo"] for f in vivas if (f.get("sp") or {}).get("veredicto") in ("si", "ancla")]
q_si = [f["santo"] for f in vivas if (f.get("q") or {}).get("veredicto") in ("si", "ancla")]
print("sp cubre aunque btc cubra", len(sp_si))
print("q cubre aunque btc cubra", len(q_si))
print("eth caminó", sum(1 for f in vivas if (f.get("eth") or {}).get("camino")))
print("sp caminó", sum(1 for f in vivas if (f.get("sp") or {}).get("camino")))
print("q caminó", sum(1 for f in vivas if (f.get("q") or {}).get("camino")))

# history
print("calendario vivas", Counter(f.get("historia_calendario") for f in vivas))
print("velas original vivas", Counter(f.get("historia_vela") for f in vivas))
print("acciones vivas calendario detalle", Counter(f.get("historia_calendario") for f in acc_vivas))
print("acciones bolsa vivas", Counter(f.get("bolsa") for f in acc_vivas))
print("acciones muertas bolsa", Counter(f.get("bolsa") for f in acc if f.get("cinta") == "muerta"))
print("acciones muertas btc guardado", Counter(f.get("btc") for f in acc if f.get("cinta") == "muerta"))
