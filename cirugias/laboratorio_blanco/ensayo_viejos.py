"""Papel sobre tres cazadores que sí caminaron. No manda órdenes.

SUI: subió mucho y el saco es toda la vida.
CP: bajó y el saco es toda la vida.
JTO: más viejo, el saco ya no es toda la vida; solo entra la cola que cuadra.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from cirugias.hiron.masacre_precio import precio_para_ganar
from cirugias.hiron.papel import Papel

AQUI = Path(__file__).resolve().parent
_EPS = 0.05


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
        det = row.get("detalle") or {}
        lado = str(det.get("dir") or "").upper()
        masa = float(det.get("masa_hecha") or 0)
        if lado not in ("LONG", "SHORT") or masa <= 0:
            continue
        filas.append(
            {
                "ts": float(row["ts"]),
                "dir": lado,
                "fill": float(det.get("fill") or 0),
                "masa": masa,
                "cero": float(det.get("cero") or 0),
            }
        )
    filas.sort(key=lambda r: r["ts"])
    return inf, filas


def _cola(filas: list[dict], saco: float) -> list[dict]:
    if saco <= _EPS:
        return []
    acc = 0.0
    tomados: list[dict] = []
    for row in reversed(filas):
        if acc + row["masa"] > saco + _EPS:
            break
        tomados.append(row)
        acc += row["masa"]
        if abs(acc - saco) <= _EPS:
            return list(reversed(tomados))
    if abs(acc - saco) <= _EPS:
        return list(reversed(tomados))
    return []


def _vida(filas: list[dict], saco: float, cero_vivo: float) -> tuple[list[dict], str]:
    mismas = [r for r in filas if abs(r["cero"] - cero_vivo) <= max(1e-8, abs(cero_vivo) * 1e-6)]
    if abs(sum(r["masa"] for r in mismas) - saco) <= _EPS:
        return mismas, "este cero"
    cola = _cola(filas, saco)
    if cola and abs(sum(r["masa"] for r in cola) - saco) <= _EPS:
        return cola, "cola del saco"
    if abs(sum(r["masa"] for r in filas) - saco) <= _EPS:
        return filas, "toda la vida"
    return [], "no cuadra"


def _velas(inst: str, desde: float, hasta: float) -> list[float]:
    cache = AQUI / "_velas" / f"{inst}_{int(desde)}_{int(hasta)}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    cierres: list[tuple[int, float]] = []
    cursor = int(hasta * 1000) + 60_000
    piso = int(desde * 1000)
    for _ in range(400):
        url = (
            "https://www.okx.com/api/v5/market/history-candles"
            f"?instId={inst}&bar=1m&limit=100&after={cursor}"
        )
        data = None
        for intento in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ShadowHarmy-papel"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                break
            except (urllib.error.URLError, TimeoutError):
                time.sleep(0.4 * (intento + 1))
        rows = (data or {}).get("data") or []
        if not rows:
            break
        viejo = min(int(row[0]) for row in rows)
        for row in rows:
            ts = int(row[0])
            px = float(row[4])
            if piso <= ts <= int(hasta * 1000) and px > 0:
                cierres.append((ts, px))
        if viejo <= piso:
            break
        if viejo >= cursor:
            break
        cursor = viejo
        time.sleep(0.05)
    cierres.sort()
    out: list[float] = []
    visto = set()
    for ts, px in cierres:
        if ts in visto:
            continue
        visto.add(ts)
        out.append(px)
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps(out), encoding="utf-8")
    return out


def _bolsa(filas: list[dict]) -> dict:
    pagado = 0.0
    monedas = 0.0
    for r in filas:
        if r["fill"] <= 0:
            continue
        pagado += r["masa"]
        monedas += r["masa"] / r["fill"]
    return {
        "masa": pagado,
        "monedas": monedas,
        "quiebre": (pagado / monedas) if monedas > 0 else None,
    }


def main() -> None:
    for activo in ("SUI", "CP", "JTO"):
        inf, filas = _cosechas(activo)
        vivo = (inf.get("snapshot") or {}).get("vivo") or {}
        geo = (inf.get("snapshot") or {}).get("geometria") or {}
        color = _color(float(geo.get("red_activacion_long_pct") or 0))
        cero = float(vivo.get("cero") or 0)
        last = float(inf.get("last") or 0)
        print(f"\n== {activo} ==")
        print(
            f"color {color}  cero {cero}  ahora {last}  "
            f"mueve {((last - cero) / cero * 100) if cero else 0:.1f}%  "
            f"estado {vivo.get('estado')}  pierna {vivo.get('direccion') or 'ninguna'}"
        )
        usadas: list[dict] = []
        for lado, clave in (("LONG", "saco_long"), ("SHORT", "saco_short")):
            saco = float(vivo.get(clave) or 0)
            propias = [r for r in filas if r["dir"] == lado]
            vida, como = _vida(propias, saco, cero)
            usadas.extend(vida)
            print(
                f"  {lado} libro {sum(r['masa'] for r in propias):.2f}  "
                f"saco {saco:.2f}  esta_vida {sum(r['masa'] for r in vida):.2f}  "
                f"ordenes {len(vida)}  corte {como}"
            )
        if not usadas:
            print("  sin vida que cuadre")
            continue
        desde = min(r["ts"] for r in usadas)
        hasta = max(r["ts"] for r in usadas)
        inst = f"{activo}-USDT-SWAP"
        precios = [cero] + _velas(inst, desde, hasta)
        if last > 0:
            precios.append(last)
        print(f"  cinta {len(precios)} pasos de un minuto")
        for lado, clave in (("LONG", "saco_long"), ("SHORT", "saco_short")):
            saco = float(vivo.get(clave) or 0)
            propias = [r for r in filas if r["dir"] == lado]
            vida, _como = _vida(propias, saco, cero)
            bolsa = _bolsa(vida)
            if bolsa["quiebre"] is None or saco <= _EPS:
                continue
            libro = Papel(color, lado)
            try:
                for px in precios:
                    libro.ver_precio(px)
            except RuntimeError as exc:
                print(f"  {lado} {exc}")
                continue
            cuentas = libro.cuentas(bolsa["masa"], last or precios[-1])
            dolares = float(cuentas["dolares"] or 0)
            masacre = precio_para_ganar(lado, bolsa["quiebre"], bolsa["monedas"], dolares)
            print(
                f"  {lado} papel {dolares:.2f} dolares  toques {cuentas['n']}  "
                f"sigue {'abierta' if cuentas['vivo'] else 'vacia'}  "
                f"masacre_si_el_saco_siguiera_abierto {masacre}"
            )


if __name__ == "__main__":
    main()
