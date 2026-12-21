import json
import re
from pathlib import Path

datos = Path(__file__).resolve().parents[1] / "velas_1m" / "datos"
tabla = json.loads((Path(__file__).resolve().parent / "tabla_viva.json").read_text(encoding="utf-8"))


def head(santo: str):
    p = datos / f"{santo}.json"
    if not p.exists():
        return None
    with p.open("r", encoding="utf-8") as fh:
        txt = fh.read(1800)
    def grab(k):
        m = re.search(rf'"{k}":("[^"]*"|[0-9.]+)', txt)
        return m.group(1).strip('"') if m else None
    ts = re.findall(r'"t":(\d+)', txt)
    dt = int(ts[1]) - int(ts[0]) if len(ts) > 1 else None
    return grab("fuente"), grab("primera"), grab("ultima"), grab("n_velas"), dt


for s in ["AAPL", "TSLA", "AMZN", "GOOGL", "META", "MSFT", "QQQ", "US500", "US100", "COIN", "MSTR", "SPY", "AAPLSTOCK"]:
    print(s, head(s))

stock = [f["santo"] for f in tabla["filas"] if str(f["santo"]).endswith("STOCK")]
congel = 0
vivas = 0
gemelo_vivo = 0
gemelo_falta = 0
for s in stock:
    h = head(s)
    if h and h[4] == 60:
        congel += 1
    else:
        vivas += 1
    corto = s[: -len("STOCK")]
    hg = head(corto)
    if hg and hg[4] == 60000:
        gemelo_vivo += 1
    else:
        gemelo_falta += 1
print("STOCK", len(stock), "congeladas", congel, "otras", vivas)
print("gemelo OKX vivo", gemelo_vivo, "sin gemelo vivo", gemelo_falta)

# tradfi sin STOCK
print("--- tradfi sin STOCK ---")
for f in tabla["filas"]:
    if f.get("tradfi") and not str(f["santo"]).endswith("STOCK"):
        print(f["santo"], head(f["santo"]), "hist", f.get("historia"), "pnl", f.get("pnl"), "btc", f.get("escudo"))
