"""Marcas del lienzo: lo que Beru, Iron e Igris ya hicieron en cada santo.

El ejército escribe aquí cuando actúa. El lienzo solo lee. No manda órdenes.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ruta(quien: str) -> str:
    return os.path.join(_RAIZ, "data", f"lienzo_{quien}.json")


def _leer(quien: str) -> dict[str, Any]:
    ruta = _ruta(quien)
    if not os.path.exists(ruta):
        return {}
    try:
        with open(ruta, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _escribir(quien: str, data: dict[str, Any]) -> None:
    ruta = _ruta(quien)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, ruta)


def publicar_santo(quien: str, santo: str, foto: dict[str, Any], hechos: list[dict[str, Any]] | None = None) -> None:
    """Guarda la foto viva de un santo y suma hechos nuevos, sin repetir."""
    nombre = str(santo or "").upper().strip()
    if not nombre:
        return
    pack = _leer(quien)
    santos = pack.get("santos") if isinstance(pack.get("santos"), dict) else {}
    prev = santos.get(nombre) if isinstance(santos.get(nombre), dict) else {}
    lista = list(prev.get("hechos") or [])
    vistos = {
        (int(h.get("t") or 0), str(h.get("que") or ""), str(h.get("precio") or ""), str(h.get("lado") or ""))
        for h in lista
        if isinstance(h, dict)
    }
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
    if len(lista) > 4000:
        lista = lista[-4000:]
    santos[nombre] = {"foto": foto or {}, "hechos": lista}
    pack["ts"] = time.time()
    pack["santos"] = santos
    _escribir(quien, pack)


def publicar_igris(foto: dict[str, Any]) -> None:
    _escribir("igris", {"ts": time.time(), "foto": foto or {}})


def foto_beru(snapshot: dict[str, Any] | None) -> dict[str, Any]:
    """Pasa el parte de Beru rango a la foto que el lienzo ya sabe pintar."""
    from core import beru_rango

    snap = snapshot or {}
    vivo = snap.get("vivo") if isinstance(snap.get("vivo"), dict) else None
    if not vivo:
        return {"vivo": False, "texto": "Beru aún no ha despertado en este santo"}
    cero = float(vivo.get("cero") or 0)
    vac = float(beru_rango.vacio_adan_pct() or 0.012)
    estado = str(vivo.get("estado") or "")
    lado = str(vivo.get("direccion") or "")
    cazando = estado == "CAZANDO"
    caza = {
        "armado": cazando,
        "lleno": False,
        "red_viva": bool(vivo.get("red")),
        "extremo": float(vivo.get("trail_extremo") or 0) or None,
        "oz": float(vivo.get("oz") or 0) or None,
        "red": float(vivo.get("red") or 0) or None,
        "wake": cero or None,
        "cero_abs": cero or None,
        "vacio_px": cero or None,
        "campana_abajo": (cero * (1.0 - vac)) if cero > 0 else None,
        "campana_arriba": (cero * (1.0 + vac)) if cero > 0 else None,
        "espera_campanas": estado == "ACECHANDO",
        "lado": lado,
        "origen": "vacio" if cazando else "",
        "sangre_px": None,
        "peldaño": int(vivo.get("escalones_red") or 0),
        "sala": "",
        "compras": int(vivo.get("cosechas") or 0),
        "redes": int(vivo.get("escalones_red") or 0),
        "ventas": 0,
    }
    return {
        "vivo": True,
        "perfil": "rango",
        "estado": estado,
        "monedas": float(vivo.get("masa") or 0),
        "quiebre": caza["campana_arriba"] if lado != "SHORT" else caza["campana_abajo"],
        "suelo": caza["campana_abajo"] if lado != "SHORT" else caza["campana_arriba"],
        "promedio": cero or None,
        "sello": estado,
        "clase_camino": estado,
        "cero": cero or None,
        "oz": caza["oz"],
        "red": caza["red"],
        "caza": caza,
    }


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
    for bloque in (beru, iron):
        for hecho in bloque.get("hechos") or []:
            if isinstance(hecho, dict):
                hechos.append(hecho)
    hechos.sort(key=lambda h: int(h.get("t") or 0))
    return {
        "beru": foto_beru or {"vivo": False, "texto": "Beru aún no ha despertado en este santo"},
        "iron": foto_iron or {"vivo": False, "texto": "Iron dormido"},
        "igris": foto_igris or {"vivo": False, "texto": "Igris de baja en MEXC"},
        "caza": foto_beru.get("caza") if isinstance(foto_beru.get("caza"), dict) else None,
        "hechos": hechos,
        "ts_beru": _leer("beru").get("ts"),
        "ts_iron": _leer("iron").get("ts"),
        "ts_igris": igris_pack.get("ts"),
    }
