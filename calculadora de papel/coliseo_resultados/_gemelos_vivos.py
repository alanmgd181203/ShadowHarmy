import json
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = {f["santo"]: f for f in json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))["filas"]}
esc = {f["santo"]: f for f in json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))["filas"]}
for s in sorted(esc):
    if s.endswith("STOCK") and s[:-5] in esc and esc[s]["cinta"] == "viva" and esc[s[:-5]]["cinta"] == "viva":
        a = s[:-5]
        for n in (a, s):
            e = esc[n]
            t = tabla[n]
            print(n, e.get("primera"), e.get("ultima"), "dias", e.get("dias_calendario"), "bolsa", e.get("bolsa"),
                  "btc", e.get("btc"), "hist", t.get("historia"), "pnl", t.get("pnl"), "paso", t.get("paso_mexc"))
        print()
