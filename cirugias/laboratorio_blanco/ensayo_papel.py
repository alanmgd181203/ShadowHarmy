"""Ensayo de papel de dos Beru recientes. No manda órdenes."""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from cirugias.hiron.masacre_precio import precio_para_ganar
from cirugias.hiron.papel import Papel

AQUI = Path(__file__).resolve().parent
CANDIDATOS = ("LPT", "ASTER")


def _color(red_long: float) -> str:
    if abs(red_long - 0.007) < 1e-6:
        return "verde"
    if abs(red_long - 0.010) < 1e-6:
        return "amarillo"
    if abs(red_long - 0.014) < 1e-6:
        return "rojo"
    return "amarillo"


def _cosechas(activo: str) -> tuple[dict, list[dict]]:
    d = AQUI / activo
    inf = json.loads((d / "manos_piedra_informe.json").read_text(encoding="utf-8"))
    filas = []
    for line in (d / "manos_piedra_eventos.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("evento") != "OZ_COSECHA":
            continue
        det = row["detalle"]
        filas.append(
            {
                "ts": float(row["ts"]),
                "dir": str(det.get("dir") or "").upper(),
                "fill": float(det.get("fill") or 0),
                "masa": float(det.get("masa_hecha") or 0),
            }
        )
    filas.sort(key=lambda r: r["ts"])
    return inf, filas


def _bolsa(filas: list[dict], lado: str) -> dict:
    pagado = 0.0
    monedas = 0.0
    for r in filas:
        if r["dir"] != lado or r["fill"] <= 0 or r["masa"] <= 0:
            continue
        pagado += r["masa"]
        monedas += r["masa"] / r["fill"]
    quiebre = pagado / monedas if monedas > 0 else None
    return {"masa": pagado, "monedas": monedas, "quiebre": quiebre}


def _velas(inst: str, desde: float, hasta: float) -> list[float]:
    """Cierres de un minuto, del despertar hacia ahora. Casa pública, sin órdenes."""
    cierres: list[tuple[int, float]] = []
    cursor = int(hasta * 1000) + 60_000
    piso = int(desde * 1000)
    for _ in range(80):
        url = (
            "https://www.okx.com/api/v5/market/history-candles"
            f"?instId={inst}&bar=1m&limit=100&after={cursor}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "ShadowHarmy-papel"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        rows = data.get("data") or []
        if not rows:
            break
        viejo = None
        for row in rows:
            ts = int(row[0])
            px = float(row[4])
            viejo = ts if viejo is None else min(viejo, ts)
            if piso <= ts <= int(hasta * 1000) and px > 0:
                cierres.append((ts, px))
        if viejo is None or viejo <= piso:
            break
        cursor = viejo
    cierres.sort()
    out = []
    visto = set()
    for ts, px in cierres:
        if ts in visto:
            continue
        visto.add(ts)
        out.append(px)
    return out


def _papel(color: str, lado: str, precios: list[float], masa: float, marca: float) -> dict:
    libro = Papel(color, lado)
    for px in precios:
        libro.ver_precio(px)
    return libro.cuentas(masa, marca)


def main() -> None:
    for activo in CANDIDATOS:
        inf, filas = _cosechas(activo)
        geo = (inf.get("snapshot") or {}).get("geometria") or {}
        vivo = (inf.get("snapshot") or {}).get("vivo") or {}
        color = _color(float(geo.get("red_activacion_long_pct") or 0))
        cero = float(vivo.get("cero") or 0)
        last = float(inf.get("last") or 0)
        inst = f"{activo}-USDT-SWAP"
        precios = [cero] + _velas(inst, filas[0]["ts"], filas[-1]["ts"])
        if last > 0:
            precios.append(last)
        print(f"\n== {activo} ==")
        print(
            f"color {color}  desperto {filas[0]['ts']:.0f}  "
            f"cosechas {len(filas)}  estado {vivo.get('estado')}  "
            f"pierna {vivo.get('direccion') or 'ninguna'}  masa_abierta {vivo.get('masa')}"
        )
        for lado in ("LONG", "SHORT"):
            bolsa = _bolsa(filas, lado)
            saco = float(vivo.get("saco_long" if lado == "LONG" else "saco_short") or 0)
            print(
                f"  {lado} masa_ordenes {bolsa['masa']:.4f}  saco {saco:.4f}  "
                f"diferencia {bolsa['masa'] - saco:.4f}"
            )
            if bolsa["quiebre"] is None or not precios:
                print("  sin bolsa reconstruida")
                continue
            cuentas = _papel(color, lado, precios, bolsa["masa"], last or precios[-1])
            dolares = float(cuentas["dolares"] or 0)
            masacre = precio_para_ganar(lado, bolsa["quiebre"], bolsa["monedas"], dolares)
            print(
                f"  quiebre {bolsa['quiebre']:.6f}  monedas {bolsa['monedas']:.4f}  "
                f"papel_dolares {dolares:.4f}  masacre {masacre}  "
                f"toques {cuentas['n']}  precio_ultimo {last}"
            )


if __name__ == "__main__":
    main()
