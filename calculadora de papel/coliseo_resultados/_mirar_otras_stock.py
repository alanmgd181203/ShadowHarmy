import json
import re
from pathlib import Path

datos = Path(__file__).resolve().parents[1] / "velas_1m" / "datos"
tabla = json.loads((Path(__file__).resolve().parent / "tabla_viva.json").read_text(encoding="utf-8"))
stock = [f["santo"] for f in tabla["filas"] if str(f["santo"]).endswith("STOCK")]
otras = []
for s in stock:
    p = datos / f"{s}.json"
    with p.open("r", encoding="utf-8") as fh:
        txt = fh.read(1800)
    ts = re.findall(r'"t":(\d+)', txt)
    dt = int(ts[1]) - int(ts[0]) if len(ts) > 1 else None
    fuente = re.search(r'"fuente":"([^"]*)"', txt)
    if dt != 60:
        otras.append((s, fuente.group(1) if fuente else None, dt, ts[:2]))
print("otras", len(otras))
for row in otras[:20]:
    print(row)
