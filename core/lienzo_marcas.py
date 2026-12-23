"""Marcas del lienzo: lo que Beru, Iron e Igris ya hicieron en cada santo.

El ejército escribe aquí cuando actúa. El lienzo solo lee. No manda órdenes.
"""
from __future__ import annotations

import json
import os
import threading
import time
from typing import Any

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CANDADO = threading.Lock()
_MEMORIA: dict[str, dict[str, Any]] = {}
_MTIME: dict[str, float] = {}


def _ruta(quien: str) -> str:
    return os.path.join(_RAIZ, "data", f"lienzo_{quien}.json")


def _mtime(quien: str) -> float:
    try:
        return os.path.getmtime(_ruta(quien))
    except OSError:
        return 0.0


def _leer(quien: str) -> dict[str, Any]:
    mtime = _mtime(quien)
    visto = _MEMORIA.get(quien)
    if isinstance(visto, dict) and _MTIME.get(quien) == mtime:
        return visto
    ruta = _ruta(quien)
    if not os.path.exists(ruta):
        return {}
    try:
        with open(ruta, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    _MEMORIA[quien] = data
    _MTIME[quien] = mtime
    return data


def _escribir(quien: str, data: dict[str, Any]) -> None:
    """Guarda el lienzo. Si Windows niega el reemplazo porque el panel lo está leyendo,
    reintenta. Si aun así no puede, deja el lienzo anterior y el ejército sigue despierto.
    """
    ruta = _ruta(quien)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = f"{ruta}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
            fh.write("\n")
    except OSError:
        return
    for intento in range(20):
        try:
            os.replace(tmp, ruta)
            _MEMORIA[quien] = data
            _MTIME[quien] = _mtime(quien)
            return
        except PermissionError:
            time.sleep(0.05 * (intento + 1))
        except OSError:
            break
    try:
        os.unlink(tmp)
    except OSError:
        pass
    # Si el disco no dejó escribir, el ejército sigue con la foto en memoria y reintenta después.
    _MEMORIA[quien] = data


def publicar_santo(quien: str, santo: str, foto: dict[str, Any], hechos: list[dict[str, Any]] | None = None) -> None:
    """Guarda la foto viva de un santo y suma hechos nuevos, sin repetir."""
    nombre = str(santo or "").upper().strip()
    if not nombre:
        return
    with _CANDADO:
        _publicar_santo(quien, nombre, foto, hechos)


def _publicar_santo(quien: str, nombre: str, foto: dict[str, Any], hechos: list[dict[str, Any]] | None) -> None:
    pack = _leer(quien)
    santos = pack.get("santos") if isinstance(pack.get("santos"), dict) else {}
    prev = santos.get(nombre) if isinstance(santos.get(nombre), dict) else {}
    lista = list(prev.get("hechos") or [])
    vistos = {
        (int(h.get("t") or 0), str(h.get("que") or ""), str(h.get("precio") or ""), str(h.get("lado") or ""))
        for h in lista
        if isinstance(h, dict)
    }
    nuevos = False
    for hecho in hechos or []:
        if not isinstance(hecho, dict):
            continue
        clave = (
            int(hecho.get("t") or 0),
            str(hecho.get("que") or ""),
            str(hecho.get("precio") or ""),
            str(hecho.get("lado") or ""),
        )
        if clave in vistos:
            continue
        vistos.add(clave)
        lista.append(hecho)
        nuevos = True
    if len(lista) > 4000:
        lista = lista[-4000:]
    foto_nueva = foto or {}
    # Si la foto no cambió y no hay hecho nuevo, basta con refrescar el latido de vez en cuando.
    if not nuevos and prev.get("foto") == foto_nueva and time.time() - float(pack.get("ts") or 0) < 20:
        return
    santos[nombre] = {"foto": foto_nueva, "hechos": lista}
    pack["ts"] = time.time()
    pack["santos"] = santos
    _escribir(quien, pack)


def publicar_igris(foto: dict[str, Any]) -> None:
    with _CANDADO:
        _escribir("igris", {"ts": time.time(), "foto": foto or {}})


def foto_beru(frente: Any) -> dict[str, Any]:
    """Foto del Beru de papel. El lienzo ya sabe pintarla."""
    from core import papel_vivo

    if isinstance(frente, dict):
        return frente
    return papel_vivo.foto_frente(frente)


def foto_iron(legion: Any) -> dict[str, Any]:
    if legion is None or not getattr(legion, "nacio", False):
        return {"vivo": False, "texto": "Iron dormido"}
    vivos = legion.vivos() if hasattr(legion, "vivos") else []
    tramos = []
    for t in vivos:
        tramos.append({
            "indice": getattr(t, "indice", 0),
            "monedas": getattr(t, "monedas", 0),
            "promedio": getattr(t, "promedio", 0),
            "masacre": getattr(t, "masacre_base", 0),
            "oz": getattr(t, "oz", 0),
            "armado": bool(getattr(t, "armado", False)),
        })
    return {
        "vivo": True,
        "lado": str(getattr(legion, "lado", "LONG") or "LONG").lower(),
        "clase": getattr(legion, "clase", ""),
        "gap": float(getattr(legion, "gap", 0) or 0) * 100,
        "tramo_pct": float(getattr(legion, "tramo", 0) or 0) * 100,
        "cero": getattr(legion, "cero", None),
        "mega_base": getattr(legion, "mega_base", None),
        "mega": getattr(legion, "mega_oz", None),
        "mega_armado": bool(getattr(legion, "mega_armado", False)),
        "solo_mega": bool(getattr(legion, "solo_mega", False)),
        "tramos_vivos": len(vivos),
        "tramos": tramos,
        "cerrado": getattr(legion, "cerrado_monedas", 0),
        "toques": int(getattr(legion, "toques", 0) or 0),
        "toco_mega": bool(getattr(legion, "toco_mega", False)),
    }


def leer_santo(santo: str) -> dict[str, Any]:
    """Junta Beru, Iron e Igris de ese santo. Si nadie actuó, las fotos vienen apagadas."""
    nombre = str(santo or "").upper().strip()
    beru = ((_leer("beru").get("santos") or {}).get(nombre) or {}) if nombre else {}
    iron = ((_leer("iron").get("santos") or {}).get(nombre) or {}) if nombre else {}
    igris_pack = _leer("igris")
    foto_beru = beru.get("foto") if isinstance(beru.get("foto"), dict) else {}
    foto_iron = iron.get("foto") if isinstance(iron.get("foto"), dict) else {}
    foto_igris = igris_pack.get("foto") if isinstance(igris_pack.get("foto"), dict) else {}
    hechos: list[dict[str, Any]] = []
    # Beru ya publica los hechos de Iron. Iron vuelve a publicar esos mismos hechos.
    # Se conserva cada hecho tantas veces como aparece dentro de una sola publicación.
    def _clave(h: dict[str, Any]) -> str:
        return json.dumps(h, sort_keys=True, ensure_ascii=False, default=str)

    cuentas_beru: dict[str, int] = {}
    for hecho in beru.get("hechos") or []:
        if isinstance(hecho, dict):
            hechos.append(hecho)
            k = _clave(hecho)
            cuentas_beru[k] = cuentas_beru.get(k, 0) + 1
    cuentas_iron: dict[str, int] = {}
    for hecho in iron.get("hechos") or []:
        if not isinstance(hecho, dict):
            continue
        k = _clave(hecho)
        cuentas_iron[k] = cuentas_iron.get(k, 0) + 1
        if cuentas_iron[k] > cuentas_beru.get(k, 0):
            hechos.append(hecho)
    hechos.sort(key=lambda h: int(h.get("t") or 0))
    return {
        "beru": foto_beru or {"vivo": False, "texto": "Beru aún no ha despertado en este santo"},
        "iron": foto_iron or {"vivo": False, "texto": "Iron dormido"},
        "igris": foto_igris or {"vivo": False, "texto": "Igris todavía no ha publicado su estado en MEXC."},
        "caza": foto_beru.get("caza") if isinstance(foto_beru.get("caza"), dict) else None,
        "hechos": hechos,
        "ts_beru": _leer("beru").get("ts"),
        "ts_iron": _leer("iron").get("ts"),
        "ts_igris": igris_pack.get("ts"),
    }
