"""Lee dos cuarteles. No despierta."""
import json
import sys
from pathlib import Path

BASE = Path(r"C:\Users\lenovo\ShadowHarmy\data\beru\rango")
activos = sys.argv[1:]


def rows(activo: str):
    d = BASE / activo
    out = []
    for path in sorted(d.glob("*eventos*.jsonl")):
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            row["_archivo"] = path.name
            out.append(row)
    out.sort(key=lambda r: float(r.get("ts") or 0))
    return out


def main() -> None:
    for activo in activos:
        ev = rows(activo)
        inf_path = BASE / activo / "manos_piedra_informe.json"
        inf = json.loads(inf_path.read_text(encoding="utf-8")) if inf_path.exists() else {}
        vivo = (inf.get("snapshot") or {}).get("vivo") or {}
        cosechas = []
        for r in ev:
            if r.get("evento") != "OZ_COSECHA":
                continue
            det = r.get("detalle") or {}
            cosechas.append(
                {
                    "ts": r.get("ts"),
                    "dir": det.get("dir"),
                    "fill": det.get("fill"),
                    "cero": det.get("cero"),
                    "masa": det.get("masa_hecha"),
                    "archivo": r.get("_archivo"),
                }
            )
        print(
            json.dumps(
                {
                    "activo": activo,
                    "n": len(ev),
                    "primero": ev[0].get("ts") if ev else None,
                    "ultimo": ev[-1].get("ts") if ev else None,
                    "vivo_claves": sorted(vivo.keys()),
                    "vivo": vivo,
                    "last": inf.get("last"),
                    "n_cosechas": len(cosechas),
                    "cabeza": cosechas[:3],
                    "cola": cosechas[-5:],
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
