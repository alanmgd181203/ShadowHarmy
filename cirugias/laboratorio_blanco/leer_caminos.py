"""Solo lee. Busca cazadores que sí caminaron, y si el saco es de esta vida."""
from __future__ import annotations

import json
import sys
from pathlib import Path

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Users\lenovo\ShadowHarmy\data\beru\rango")
_EPS = 0.05


def lineas(path: Path):
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def cola_que_cuadra(filas: list[dict], saco: float) -> dict:
    """La masa de esta vida es la cola de cosechas que suma el saco."""
    if saco <= _EPS:
        return {"cuadra": True, "n": 0, "masa": 0.0, "desde": None}
    acc = 0.0
    n = 0
    desde = None
    for row in reversed(filas):
        m = float(row["masa"])
        if acc + m > saco + _EPS:
            break
        acc += m
        n += 1
        desde = row["ts"]
        if abs(acc - saco) <= _EPS:
            return {"cuadra": True, "n": n, "masa": round(acc, 4), "desde": desde}
    return {"cuadra": abs(acc - saco) <= _EPS, "n": n, "masa": round(acc, 4), "desde": desde}


def resumir(activo: Path) -> dict | None:
    archivos = list(activo.glob("*eventos*.jsonl")) + list(activo.glob("manos*.jsonl"))
    vistos = set()
    cosechas = []
    primero = None
    for path in archivos:
        clave = str(path.resolve()).lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        for row in lineas(path):
            ts = float(row.get("ts") or 0)
            if primero is None or ts < primero:
                primero = ts
            if row.get("evento") != "OZ_COSECHA":
                continue
            det = row.get("detalle") or {}
            if not isinstance(det, dict):
                continue
            lado = str(det.get("dir") or "").upper()
            masa = float(det.get("masa_hecha") or 0)
            if lado not in ("LONG", "SHORT") or masa <= 0:
                continue
            cosechas.append(
                {
                    "ts": ts,
                    "dir": lado,
                    "masa": masa,
                    "cero": det.get("cero"),
                    "fill": det.get("fill"),
                }
            )
    if not cosechas:
        return None
    cosechas.sort(key=lambda r: r["ts"])
    informe = activo / "manos_piedra_informe.json"
    if not informe.exists():
        return None
    try:
        inf = json.loads(informe.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    vivo = (inf.get("snapshot") or {}).get("vivo") or {}
    geo = (inf.get("snapshot") or {}).get("geometria") or {}
    cero = float(vivo.get("cero") or 0)
    last = float(inf.get("last") or 0)
    if cero <= 0 or last <= 0:
        return None
    ceros = sorted({round(float(r["cero"]), 8) for r in cosechas if r.get("cero")})
    out = {
        "activo": activo.name,
        "primero": primero,
        "cosechas": len(cosechas),
        "ceros": len(ceros),
        "cero": cero,
        "last": last,
        "mueve_pct": round((last - cero) / cero * 100, 2),
        "estado": vivo.get("estado") or "",
        "masa_abierta": vivo.get("masa") or 0,
        "color_red": geo.get("red_activacion_long_pct"),
    }
    for lado, clave in (("LONG", "saco_long"), ("SHORT", "saco_short")):
        propias = [r for r in cosechas if r["dir"] == lado]
        saco = float(vivo.get(clave) or 0)
        vida = sum(r["masa"] for r in propias)
        cola = cola_que_cuadra(propias, saco)
        out[lado] = {
            "vida": round(vida, 2),
            "saco": round(saco, 2),
            "cuadra_todo": abs(vida - saco) <= _EPS,
            "cola_cuadra": cola["cuadra"],
            "cola_n": cola["n"],
            "cola_desde": cola["desde"],
        }
    return out


def main() -> None:
    filas = []
    for activo in BASE.iterdir():
        if not activo.is_dir():
            continue
        row = resumir(activo)
        if row:
            filas.append(row)
    filas.sort(key=lambda r: abs(float(r["mueve_pct"])), reverse=True)
    caminaron = [
        r
        for r in filas
        if abs(r["mueve_pct"]) >= 3
        and (r["LONG"]["cuadra_todo"] or r["LONG"]["cola_cuadra"])
        and (r["SHORT"]["cuadra_todo"] or r["SHORT"]["cola_cuadra"])
        and (r["LONG"]["saco"] + r["SHORT"]["saco"]) >= 20
    ]
    rotos = [
        r
        for r in filas
        if abs(r["mueve_pct"]) >= 3
        and (
            (not r["LONG"]["cuadra_todo"] and r["LONG"]["cola_cuadra"] and r["LONG"]["saco"] >= 20)
            or (not r["SHORT"]["cuadra_todo"] and r["SHORT"]["cola_cuadra"] and r["SHORT"]["saco"] >= 20)
        )
    ]
    print(
        json.dumps(
            {
                "con_cosecha": len(filas),
                "caminaron": len(caminaron),
                "rotos": len(rotos),
                "muestra_rotos": rotos[:8],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
