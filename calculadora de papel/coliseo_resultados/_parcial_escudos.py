import re
from collections import Counter
from pathlib import Path

log = Path(r"C:\Users\alans\.grok\agent-host-daemon\projects\c-Users-alans-Desktop-ShadowHarmy\terminals\529827.txt")
texto = log.read_text(encoding="utf-8", errors="replace")
pat = re.compile(
    r"\[\s*(\d+)/1152\]\s+(\S+)\s+cinta=(\S+)\s+cal=(\S+)\s+btc=(\S+)\s+eth=(\S+)\s+sp=(\S+)\s+q=(\S+)\s+bolsa=(\S+)"
)
filas = pat.findall(texto)
print("n", len(filas))
print("cinta", Counter(f[2] for f in filas))
print("btc", Counter(f[4] for f in filas))
print("eth", Counter(f[5] for f in filas))
print("sp", Counter(f[6] for f in filas))
print("q", Counter(f[7] for f in filas))
print("bolsa", Counter(f[8] for f in filas))

btc_si = [f for f in filas if f[4] in ("si", "ancla")]
eth_si = [f for f in filas if f[5] in ("si", "ancla")]
print("btc cubre", len(btc_si), "eth cubre", len(eth_si))
print("ambos", sum(1 for f in filas if f[4] in ("si", "ancla") and f[5] in ("si", "ancla")))
print("btc si eth no", [f[1] for f in filas if f[4] in ("si", "ancla") and f[5] not in ("si", "ancla")])
print("eth si btc no", [f[1] for f in filas if f[5] in ("si", "ancla") and f[4] not in ("si", "ancla")])
print("btc no cubre", [(f[1], f[4], f[5], f[6], f[7], f[8]) for f in filas if f[4] not in ("si", "ancla")])
print("sp o q si", [(f[1], f[6], f[7], f[8]) for f in filas if f[6] in ("si", "ancla") or f[7] in ("si", "ancla")])
print("stock", [(f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[8]) for f in filas if f[1].endswith("STOCK") or f[1] in {"AAPL","TSLA","SPY","QQQ","AMZN","META","MSFT","GOOGL"}])
print("pendientes", [f[1] for f in filas if f[8] == "pendiente"])
