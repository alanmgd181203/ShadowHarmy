import json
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
prev = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
hechos = {f["santo"] for f in prev.get("filas") or []}
print("universo", len(orden), "acciones", sum(1 for s in orden if s.endswith("STOCK") or s in sueltas))
print("ya", len(set(orden) & hechos), "faltan", len(set(orden) - hechos))
