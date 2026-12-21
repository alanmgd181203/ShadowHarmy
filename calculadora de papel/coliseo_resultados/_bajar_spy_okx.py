import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "velas_1m"))
from descargar import guardar, velas_okx, _ahora_ms, _hace_un_anio_ms

desde, hasta = _hace_un_anio_ms(), _ahora_ms()
for santo in ("SPY", "US500", "QQQ"):
    velas = velas_okx(santo, desde, hasta)
    if not velas:
        print(santo, "OKX vacio")
        continue
    # no pisar si ya hay cinta viva; SPY local es MEXC congelada
    path = guardar(santo + "_OKX", velas, "okx", desde, hasta)
    dt = velas[1]["t"] - velas[0]["t"] if len(velas) > 1 else None
    print(
        santo,
        "n", len(velas),
        "dt", dt,
        "primera", datetime.fromtimestamp(velas[0]["t"] / 1000, timezone.utc).date(),
        "ultima", datetime.fromtimestamp(velas[-1]["t"] / 1000, timezone.utc).date(),
        "c0", velas[0]["c"],
        "c1", velas[-1]["c"],
        "min", min(v["c"] for v in velas),
        "max", max(v["c"] for v in velas),
        "->", path.name,
    )
