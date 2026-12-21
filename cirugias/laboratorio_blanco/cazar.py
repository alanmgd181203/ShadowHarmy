"""Laboratorio en blanco. El cazador vivo no lee esto.

Camina a Hiron y al permiso del escudo con precios viejos y con
miles de caminos inventados. No manda órdenes. No despierta a nadie.
"""
from __future__ import annotations

import json
import random
from pathlib import Path

from cirugias.escudo_dual.permiso import conceder, mirar
from cirugias.escudo_dual.relaciones import relacion
from cirugias.hiron.guardian import Hiron
from cirugias.hiron.reloj import Reloj

RAIZ = Path(__file__).resolve().parents[2]
KLINES = RAIZ / "data" / "beru" / "klines"


def _cierres(path: Path) -> list[float]:
    data = json.loads(path.read_text(encoding="utf-8"))
    out = []
    for vela in data.get("velas") or []:
        px = float(vela.get("close") or 0)
        if px > 0:
            out.append(px)
    return out


def _caminar_reloj(precios: list[float], lado: str, meta_factor: float) -> dict:
    """Desde el primer precio, la meta es un tanto por ciento más adelante.

    Devuelve cuánto soltó, si una sola impresión se llevó casi todo,
    y si la clase se reescribió después del toque.
    """
    if len(precios) < 5 or precios[0] <= 0:
        return {"valido": False}
    oz = precios[0]
    if lado == "LONG":
        meta = oz * (1.0 + meta_factor)
    else:
        meta = oz * (1.0 - meta_factor)
        if meta <= 0:
            return {"valido": False}
    reloj = Reloj("verde", lado, oz, meta)
    masa0 = 400.0
    masa = masa0
    suelto = 0.0
    peor = 0.0
    pasos = 0
    hablo = 0
    sello = None
    reescribio = False
    toco = False
    for px in precios[1:]:
        sol = reloj.ver(px, masa)
        pasos += 1
        if reloj.clase_sellada() is not None:
            if sello is None:
                sello = reloj.clase_sellada()
                toco = True
            elif reloj.clase_sellada() != sello:
                reescribio = True
        if sol is None:
            continue
        hablo += 1
        if sol < -1e-6 or sol > masa + 1e-6:
            return {
                "valido": True,
                "tumor": f"solto {sol} con masa {masa}",
                "toco": toco,
            }
        peor = max(peor, sol)
        masa -= sol
        suelto += sol
        if masa < -1e-6:
            return {"valido": True, "tumor": "masa negativa", "toco": toco}
    return {
        "valido": True,
        "tumor": None,
        "suelto": suelto,
        "masa": masa,
        "peor": peor,
        "peor_parte": peor / masa0 if masa0 else 0.0,
        "hablo": hablo,
        "pasos": pasos,
        "sello": sello,
        "toco": toco,
        "reescribio": reescribio,
        "vacio_al_toque": toco and masa <= 1e-6,
    }


def _hiron_no_cierra_al_nacer(precios: list[float]) -> str | None:
    if len(precios) < 8:
        return None
    oz = precios[0]
    meta = oz * 1.04
    if max(precios) < meta:
        return None
    reloj = Reloj("verde", "LONG", oz, meta)
    masa = 400.0
    hiron = None
    for px in precios[1:]:
        sol = reloj.ver(px, masa)
        if sol:
            masa -= sol
        clase = reloj.clase_sellada()
        if clase is None:
            continue
        if hiron is None:
            hiron = Hiron("LONG", clase, meta)
        monedas = max(masa, 0.0) / max(px, 1e-9)
        if hiron.ver(px, monedas):
            cierre = hiron.a_cerrar(monedas)
            if masa <= 1e-6 and cierre is not None and cierre > 1e-6:
                return "Hiron cerro monedas de una bolsa ya vacia"
        if hiron.nacido and hiron.oz is not None and hiron.extremo is not None:
            aire = 1.0 - (hiron.oz / hiron.extremo)
            esperado = hiron.gap or 0
            if abs(aire - esperado) > 1e-6:
                return f"el cable no quedo al aire dicho: {aire} vs {esperado}"
    return None


def _permiso_invariantes(marea: list[float], metal: list[float]) -> str | None:
    mirada = mirar(marea, metal)
    junto = float(mirada["junto"])
    contra = float(mirada["contra"])
    if junto < -1e-12 or contra < -1e-12:
        return "peso negativo"
    if junto + contra > 1.0 + 1e-9:
        return f"los pesos suman {junto + contra}"
    veredicto = conceder(mirada)
    if veredicto is True and not (junto > contra):
        return "concedio sin que los si ganaran"
    if veredicto is False and not (contra > junto):
        return "nego sin que los no ganaran"
    if abs(junto - contra) <= 1e-12 and veredicto is not None and mirada["habla"]:
        return "el empate hablo"
    if len(marea) < 4 and veredicto is not None:
        return "menos de 3 minutos ya decidio"
    # La hora vieja no cambia el veredicto de los últimos 15 minutos.
    if len(marea) >= 16 and len(metal) >= 16:
        cola_m = marea[-16:]
        cola_x = metal[-16:]
        otro = conceder(mirar(cola_m, cola_x))
        if otro != veredicto and conceder(mirar(marea[-16:], metal[-16:])) != veredicto:
            return "cortar a 15 minutos cambio el veredicto"
        # lo de antes, invertido, no debe entrar
        viejo_m = [marea[-16] * (0.5 if i % 2 == 0 else 1.5) for i in range(30)]
        viejo_x = list(reversed(viejo_m))
        con_hora = conceder(mirar(viejo_m + cola_m, viejo_x + cola_x))
        if con_hora != conceder(mirar(cola_m, cola_x)):
            return "hace una hora cambio el permiso"
    return None


def _puntas_mienten(marea: list[float], metal: list[float]) -> bool:
    """La parte dice sí por las puntas, pero adentro el metal bajó un 0,5 % o más."""
    if len(marea) < 4 or len(metal) < 4:
        return False
    n = min(len(marea), len(metal))
    marea = marea[-n:]
    metal = metal[-n:]
    mirada = mirar(marea, metal)
    if conceder(mirada) is not True:
        return False
    inicio = metal[-4]
    if inicio <= 0:
        return False
    peor = min(metal[-4:])
    caida = (inicio - peor) / inicio
    subida_marea = (marea[-1] / marea[-4]) - 1.0
    return subida_marea > 0 and caida >= 0.005 and metal[-1] >= inicio


def _minutos_desde_15(cierres: list[float]) -> list[float]:
    """Parte cada vela de 15 minutos en 15 pasos, en línea. Es papel, no la cinta."""
    if len(cierres) < 2:
        return cierres
    out = [cierres[0]]
    for antes, ahora in zip(cierres, cierres[1:]):
        for k in range(1, 16):
            out.append(antes + (ahora - antes) * (k / 15.0))
    return out


def _azar(rng: random.Random, n: int, vol: float, inicio: float = 100.0) -> list[float]:
    px = inicio
    out = [px]
    for _ in range(n):
        px *= 1.0 + rng.uniform(-vol, vol)
        if px <= 0.01:
            px = 0.01
        out.append(px)
    return out


def main() -> None:
    tumores: list[str] = []
    golpes = 0
    toques = 0
    vaciados = 0
    sellos: dict[str, int] = {}
    archivos = sorted(KLINES.glob("*.json"))
    series = []
    for path in archivos:
        cierres = _cierres(path)
        if len(cierres) < 30:
            continue
        series.append((path.name, cierres))

    for nombre, cierres in series:
        for lado in ("LONG", "SHORT"):
            for factor in (0.02, 0.04, 0.08):
                r = _caminar_reloj(cierres, lado, factor)
                if not r.get("valido"):
                    continue
                if r.get("tumor"):
                    tumores.append(f"{nombre} {lado} {factor}: {r['tumor']}")
                if r.get("reescribio"):
                    tumores.append(f"{nombre} {lado} {factor}: la clase se reescribio")
                if r.get("toco"):
                    toques += 1
                    sellos[str(r.get("sello"))] = sellos.get(str(r.get("sello")), 0) + 1
                    if r.get("peor_parte", 0) >= 0.9:
                        golpes += 1
                    if r.get("vacio_al_toque"):
                        vaciados += 1
            nota = _hiron_no_cierra_al_nacer(cierres)
            if nota:
                tumores.append(f"{nombre}: {nota}")

    rng = random.Random(26)
    micro_si = 0
    micro_n = 0
    puntas = 0
    permisos_n = 0
    for i in range(4000):
        vol = rng.choice((0.002, 0.005, 0.01, 0.02))
        camino = _azar(rng, rng.randint(20, 80), vol)
        # Meta un 4 % arriba del arranque, aunque el azar no llegue.
        r = _caminar_reloj(camino, "LONG", 0.04)
        if r.get("tumor"):
            tumores.append(f"azar {i}: {r['tumor']}")
        if r.get("reescribio"):
            tumores.append(f"azar {i}: la clase se reescribio")
        marea = _azar(rng, 40, 0.004)
        metal = _azar(rng, 40, 0.004)
        malo = _permiso_invariantes(marea, metal)
        if malo:
            tumores.append(f"permiso {i}: {malo}")
        permisos_n += 1
        if _puntas_mienten(marea, metal):
            puntas += 1
        # Un temblor a favor, más chico que el 0,5, ¿ya dice sí?
        base = [100.0] * 4
        marea3 = base[:-1] + [100.0 * 1.01]
        metal3 = base[:-1] + [100.0 * 1.0002]
        micro_n += 1
        if conceder(mirar(marea3, metal3)) is True:
            micro_si += 1
        if relacion(marea[:5], metal[:5]) is not None and len(marea[:5]) < 3:
            tumores.append("relacion hablo con muy poco")

    # Cinta vieja, partida a minutos de papel: rey contra reina.
    btc = next((c for n, c in series if n.startswith("BTCUSDT_15")), None)
    eth = next((c for n, c in series if n.startswith("ETHUSDT_15")), None)
    reales = None
    if btc and eth:
        n = min(len(btc), len(eth))
        btc_m = _minutos_desde_15(btc[-n:])
        eth_m = _minutos_desde_15(eth[-n:])
        # Marea de papel: el resto de las altcoins de 15 minutos que alcancen.
        alt_min = []
        for nombre, cierres in series:
            if nombre.startswith("BTC") or nombre.startswith("ETH"):
                continue
            if "15" not in nombre:
                continue
            if len(cierres) < n:
                continue
            alt_min.append(_minutos_desde_15(cierres[-n:]))
        if alt_min:
            largo = min(len(s) for s in alt_min + [btc_m, eth_m])
            marea = []
            for i in range(largo):
                vals = [s[i] / s[0] for s in alt_min]
                marea.append(sum(vals) / len(vals) * 100.0)
            btc_m = btc_m[:largo]
            eth_m = eth_m[:largo]
            rb = conceder(mirar(marea, btc_m))
            re = conceder(mirar(marea, eth_m))
            rel_b = relacion(marea, btc_m)
            rel_e = relacion(marea, eth_m)
            reales = {
                "rey": rb,
                "reina": re,
                "relacion_rey": rel_b,
                "relacion_reina": rel_e,
                "minutos": largo,
                "alts": len(alt_min),
            }
            malo = _permiso_invariantes(marea, btc_m)
            if malo:
                tumores.append(f"cinta rey: {malo}")
            if _puntas_mienten(marea, btc_m):
                puntas += 1
            if _puntas_mienten(marea, eth_m):
                puntas += 1

    # Una bajada real adentro de los 3 minutos, y al final recupera.
    punta_m = [100.0, 100.4, 100.8, 101.2]
    punta_x = [100.0, 99.0, 99.5, 100.6]
    puntas_demo = conceder(mirar(punta_m, punta_x))

    print("TUMORES", len(tumores))
    for t in tumores[:40]:
        print(" -", t)
    print("TOQUES", toques, "SELLOS", sellos, "GOLPES_90", golpes, "VACIADOS", vaciados)
    print("MICRO_SI", micro_si, "DE", micro_n)
    print("PUNTAS_MIENTEN", puntas, "DEMO", puntas_demo, "PERMISOS", permisos_n)
    print("REALES", reales)
    print("SERIES", len(series))


if __name__ == "__main__":
    main()
