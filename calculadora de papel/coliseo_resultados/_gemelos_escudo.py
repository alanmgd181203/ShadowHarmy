import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
por = {f["santo"]: f for f in tabla["filas"]}
esc = {f["santo"]: f for f in json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))["filas"]}

pares = []
for s, e in esc.items():
    if s.endswith("STOCK") and s[:-5] in esc:
        pares.append((s[:-5], s, esc[s[:-5]].get("cinta"), e.get("cinta"), esc[s[:-5]].get("bolsa"), e.get("bolsa")))
print(len(pares))
print(Counter((a, b) for _, _, a, b, _, _ in pares))
for row in pares:
    if row[2] == "viva" and row[3] == "viva":
        print("ambos vivos", row)
print("bolsas distintas", sum(1 for r in pares if r[4] != r[5]))
for r in pares:
    if r[4] != r[5]:
        print(r)
