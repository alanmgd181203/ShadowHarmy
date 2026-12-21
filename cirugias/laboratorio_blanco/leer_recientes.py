"""Solo lee. No despierta a nadie."""
import json
import sys
from collections import Counter
from pathlib import Path

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Users\lenovo\ShadowHarmy\data\beru\rango")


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


def resumir(activo: Path) -> dict | None:
    archivos = sorted(activo.glob("manos*.jsonl")) + sorted(activo.glob("*eventos*.jsonl"))
    vistos = set()
    eventos = []
    for path in archivos:
        clave = str(path.resolve()).lower()
        if clave in vistos:
            continue
        vistos.add(clave)
        for row in lineas(path):
            row["_archivo"] = path.name
            eventos.append(row)
    if not eventos:
        return None
    eventos.sort(key=lambda r: float(r.get("ts") or 0))
    tipos = Counter(str(r.get("evento") or "") for r in eventos)
    masa = {"LONG": 0.0, "SHORT": 0.0}
    n_masa = {"LONG": 0, "SHORT": 0}
    uids = []
    for r in eventos:
        det = r.get("detalle") or {}
        if not isinstance(det, dict):
            det = {}
        uid = det.get("uid") or (r.get("snapshot") or {}).get("vivo", {}).get("uid") if False else det.get("uid")
        if isinstance(r.get("detalle"), dict) and r["detalle"].get("uid"):
            uids.append(str(r["detalle"]["uid"]))
        if r.get("evento") == "OZ_COSECHA":
            lado = str(det.get("dir") or "").upper()
            m = float(det.get("masa_hecha") or 0)
            if lado in masa and m > 0:
                masa[lado] += m
                n_masa[lado] += 1
    informe = activo / "manos_piedra_informe.json"
    saco_l = saco_s = cero = last = None
    estado = ""
    if informe.exists():
        try:
            inf = json.loads(informe.read_text(encoding="utf-8"))
            vivo = (inf.get("snapshot") or {}).get("vivo") or {}
            saco_l = vivo.get("saco_long")
            saco_s = vivo.get("saco_short")
            cero = vivo.get("cero")
            last = inf.get("last")
            estado = vivo.get("estado") or ""
        except json.JSONDecodeError:
            pass
    return {
        "activo": activo.name,
        "n": len(eventos),
        "primero": eventos[0].get("ts"),
        "ultimo": eventos[-1].get("ts"),
        "tipos": dict(tipos),
        "masa_cosecha_long": round(masa["LONG"], 4),
        "masa_cosecha_short": round(masa["SHORT"], 4),
        "n_long": n_masa["LONG"],
        "n_short": n_masa["SHORT"],
        "archivos": sorted(vistos_nombres(archivos)),
        "saco_long": saco_l,
        "saco_short": saco_s,
        "cero": cero,
        "last": last,
        "estado": estado,
        "uids": len(set(uids)),
    }


def vistos_nombres(paths):
    return {p.name for p in paths}


def main() -> None:
    filas = []
    if not BASE.exists():
        print("NO_BASE")
        return
    for activo in BASE.iterdir():
        if not activo.is_dir():
            continue
        row = resumir(activo)
        if row:
            filas.append(row)
    filas.sort(key=lambda r: float(r["ultimo"] or 0), reverse=True)
    por_despertar = sorted(filas, key=lambda r: float(r["primero"] or 0), reverse=True)
    print(json.dumps({"activos": len(filas), "recien_despertados": por_despertar[:12]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
