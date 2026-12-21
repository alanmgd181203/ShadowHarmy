import json
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
sub = [f for f in tabla["filas"] if not f.get("tradfi") and f.get("mexc_red") == "si"]
print("subranking cripto mexc red", len(sub))
prev = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
hechos = {f["santo"] for f in prev.get("filas") or []}
nombres = {f["santo"] for f in sub}
print("ya juzgados del subranking", len(hechos & nombres), "faltan", len(nombres - hechos))
