import json
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
sub = [f for f in tabla["filas"] if not f.get("tradfi") and f.get("mexc_red") == "si"]
acc = [f for f in tabla["filas"] if f.get("tradfi") and f.get("mexc_red") == "si"]
stock = [f for f in acc if str(f["santo"]).endswith("STOCK")]
otras = [f for f in acc if not str(f["santo"]).endswith("STOCK")]
print("sub", len(sub), "tradfi que pasan", len(acc), "STOCK", len(stock), "otras tradfi", len(otras))
print("otras", [(f["santo"], f.get("paso_mexc")) for f in otras])
prev = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
hechos = {f["santo"] for f in prev.get("filas") or []}
nombres = {f["santo"] for f in sub} | {f["santo"] for f in acc}
print("universo", len(nombres), "ya", len(hechos & nombres), "faltan", len(nombres - hechos))
