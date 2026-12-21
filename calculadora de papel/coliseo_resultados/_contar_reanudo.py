import json
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
en = {f["santo"] for f in tabla["filas"] if f.get("mexc_red") in ("si", "no")}
prev = json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))
hechos = [f["santo"] for f in prev.get("filas") or []]
print("guardados", len(hechos), "de ellos en mexc", sum(1 for s in hechos if s in en), "fuera", sum(1 for s in hechos if s not in en))
print("mexc total", len(en), "faltan", len(en) - sum(1 for s in hechos if s in en))
