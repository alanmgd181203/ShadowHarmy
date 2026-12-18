"""Una sola puerta. La casa que se elige es la única que cuenta.

Bybit no presta sus fórmulas a MEXC ni a OKX.
MEXC no presta las suyas a las otras. OKX cuenta con las suyas:
allí el cien por ciento es el aire que apenas cubre el mínimo.
"""

from __future__ import annotations

import json
from pathlib import Path

_APAL_PATH = Path(__file__).with_name("apalancamientos.json")
_APAL_CACHE: dict | None = None


def _mapa_apal() -> dict:
    global _APAL_CACHE
    if _APAL_CACHE is None:
        if _APAL_PATH.is_file():
            _APAL_CACHE = json.loads(_APAL_PATH.read_text(encoding="utf-8"))
        else:
            _APAL_CACHE = {"defecto": 50, "bybit": {}, "okx": {}, "mexc": {}}
    return _APAL_CACHE


def max_apalancamiento(casa: str, santo: str) -> float:
    """El máximo lineal de esa moneda en esa casa. Si falta, cincuenta."""
    mapa = _mapa_apal()
    casa_n = str(casa or "").strip().lower()
    nombre = str(santo or "").strip().upper()
    por_casa = mapa.get(casa_n) or {}
    if nombre in por_casa:
        return float(por_casa[nombre])
    return float(mapa.get("defecto") or 50)


def _apal_de(e: dict, santo: str) -> float:
    mapa = e.get("apalancamientos") or {}
    nombre = str(santo or "").strip().upper()
    if nombre in mapa:
        return float(mapa[nombre])
    return float(e["apalancamiento"])


def medir(pedido: dict) -> dict:
    casa = str(pedido.get("casa", "")).strip().lower()
    if casa == "bybit":
        modo = str(pedido.get("modo", "cross")).strip().lower()
        if modo not in ("", "cross", "cruzado"):
            raise ValueError("Bybit, en esta casa de papel, solo mide cruzado.")
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("bybit", pedido)
        return _bybit(pedido)
    if casa == "mexc":
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("mexc", pedido)
        if str(pedido.get("caso", "")).strip().lower() == "semilla":
            return _mexc_semilla(pedido)
        return _mexc(pedido)
    if casa == "okx":
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("okx", pedido)
        return _okx(pedido)
    raise ValueError("La casa tiene que ser Bybit, MEXC u OKX.")


def _escala(pedido: dict) -> dict:
    paso = float(pedido.get("paso", 0.01))
    if paso <= 0:
        raise ValueError("El paso tiene que ser positivo.")
    if "ordenes" in pedido:
        ordenes = int(pedido["ordenes"])
    elif "caida" in pedido:
        ordenes = int(round(float(pedido["caida"]) / paso))
    else:
        ordenes = 30
    if ordenes < 1:
        raise ValueError("La caída no alcanza ni para una orden.")
    santos = int(pedido.get("santos", 1))
    if santos < 1:
        raise ValueError("Tiene que haber al menos un Santo.")
    escudo = pedido.get("escudo", False)
    if isinstance(escudo, str):
        escudo = escudo.strip().lower() in ("1", "si", "sí", "on", "true")
    santo = str(pedido.get("santo", "LTC")).upper()
    casa = str(pedido.get("casa", "bybit")).strip().lower()
    apalancamientos: dict[str, float] = {}
    crudo_apal = pedido.get("apalancamientos")
    if isinstance(crudo_apal, dict):
        for nombre, valor in crudo_apal.items():
            clave = str(nombre or "").strip().upper()
            if not clave:
                continue
            apalancamientos[clave] = float(valor)
    if "apalancamiento" in pedido and str(pedido.get("apalancamiento")).strip() != "":
        apal = float(pedido.get("apalancamiento"))
    elif pedido.get("maximo"):
        apal = max_apalancamiento(casa, santo)
    else:
        # Las cifras selladas nacieron con diez. La pantalla manda el máximo.
        apal = 10.0
    if santo not in apalancamientos:
        apalancamientos[santo] = apal
    return {
        "aire": float(pedido.get("aire", 10)),
        "santos": santos,
        "orden": float(pedido.get("orden", 1)),
        "paso": paso,
        "ordenes": ordenes,
        "precio": float(pedido.get("precio", 100)),
        "santo": santo,
        "tasa": float(pedido.get("tasa", 0.005)),
        "apalancamiento": apal,
        "apalancamientos": apalancamientos,
        "escudo": bool(escudo),
        "precio_btc": float(pedido.get("precio_btc", 100)),
        "caida_btc": float(pedido.get("caida_btc", 0)),
    }


def _companeras(pedido: dict) -> list[dict]:
    """Otras monedas en el mismo aire. Si no vienen, la cuenta sigue con una."""
    crudo = pedido.get("companeras")
    if not crudo:
        return []
    if isinstance(crudo, dict):
        crudo = [crudo]
    if not isinstance(crudo, list):
        raise ValueError("Las otras monedas van juntas, cada una con su precio.")
    salida = []
    vistas: set[str] = set()
    for item in crudo:
        if not isinstance(item, dict):
            raise ValueError("Cada moneda trae su nombre y su precio.")
        nombre = str(item.get("santo", "")).strip().upper()
        if not nombre:
            raise ValueError("La otra moneda no tiene nombre.")
        if nombre in vistas:
            raise ValueError(f"{nombre} ya está en la cuenta.")
        vistas.add(nombre)
        es_racha = str(pedido.get("camino") or "").strip().lower() == "racha"
        precio = float(item.get("precio", 1.0 if es_racha else 0))
        if precio <= 0:
            raise ValueError(f"El precio de {nombre} tiene que ser positivo.")
        caida = float(item.get("caida", 0))
        if caida < 0:
            raise ValueError(f"La caída de {nombre} no puede ser negativa.")
        salida.append({"santo": nombre, "precio": precio, "caida": caida})
    return salida


def _tramos(precio: float, paso: float, caida: float, orden_usd: float) -> tuple[list[tuple[float, float]], float]:
    """Entradas de la orden por peldaño, y el precio donde queda el mark.

    Caída cero: una sola compra en su precio, y ese precio no se mueve.
    """
    if precio <= 0 or paso <= 0 or orden_usd <= 0:
        raise ValueError("El precio, el paso y la orden tienen que ser positivos.")
    if caida <= 1e-12:
        return [(precio, orden_usd / precio)], precio
    ordenes = int(round(caida / paso))
    if ordenes < 1:
        raise ValueError("La caída de la otra moneda no alcanza ni para una orden.")
    tramos = []
    for i in range(ordenes):
        entrada = precio * (1.0 - paso * i)
        if entrada <= 0:
            raise ValueError("El precio de la otra moneda se fue a cero.")
        tramos.append((entrada, orden_usd / entrada))
    mark = precio * (1.0 - paso * ordenes)
    if mark <= 0:
        raise ValueError("La caída de la otra moneda se llevó el precio.")
    return tramos, mark


def _revisar_otras(e: dict, otras: list[dict]) -> list[dict]:
    for otra in otras:
        if otra["santo"] == e["santo"]:
            raise ValueError(f"{e['santo']} ya es la primera moneda. La segunda es otra.")
        if e["escudo"] and otra["santo"] == "BTC":
            raise ValueError("BTC ya camina como escudo. La segunda moneda es otra.")
    return otras


def _nota_varias(primera: str, otras: list[dict], borde_sola, borde_quieta, vacia: bool) -> str:
    nombres = " y ".join(otra["santo"] for otra in otras)
    precios = ", ".join(f"{otra['santo']} sale en {_num(otra['precio'])}" for otra in otras)
    queda = "se quedan quietas" if len(otras) > 1 else "se queda quieta"
    quieta = "quietas" if len(otras) > 1 else "quieta"
    if vacia:
        return (
            f" {precios}. Caen en el mismo aire y la cuenta se vacía. "
            f"Si {nombres} {queda}, el borde de {primera} sigue en {_num(borde_quieta)}. "
            f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
        )
    todas_quietas = all(otra["caida"] <= 1e-12 for otra in otras)
    if todas_quietas:
        return (
            f" {precios}, y no cae. Comparte el aire sin sumar herida. "
            f"El borde de {primera}, con {nombres} {quieta}, queda en {_num(borde_quieta)}. "
            f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
        )
    return (
        f" {precios}. Comparte el aire y suma su herida. "
        f"El borde de {primera}, con las demás quietas a la hora de buscarlo, queda en {_num(borde_quieta)}. "
        f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
    )


def _puntos_caida(precio: float, paso: float, ordenes: int) -> list[dict]:
    return [
        {"paso": i, "precio": round(precio * (1.0 - paso * i), 6)}
        for i in range(ordenes + 1)
    ]


def _dibujo_recta(e: dict, otras: list[dict], borde) -> dict:
    """La caída, peldaño a peldaño. El último punto es donde queda el precio."""
    series = [{"nombre": e["santo"], "puntos": _puntos_caida(e["precio"], e["paso"], e["ordenes"])}]
    for otra in otras:
        if otra["caida"] <= 1e-12:
            puntos = [{"paso": i, "precio": round(otra["precio"], 6)} for i in range(e["ordenes"] + 1)]
        else:
            puntos = _puntos_caida(otra["precio"], e["paso"], int(round(otra["caida"] / e["paso"])))
        series.append({"nombre": otra["santo"], "puntos": puntos})
    return {
        "tipo": "recta",
        "titulo": "La caída, peldaño a peldaño",
        "nota": "Cada punto es una orden. La raya es el borde: si el precio de la primera llega ahí, con las demás quietas, el aire se acaba.",
        "borde": None if borde is None else round(float(borde), 6),
        "series": series,
    }


def _hecho(quien: str, que: str, **extra) -> dict:
    """Un paso del registro para la revisión vela a vela."""
    nota = {"quien": str(quien), "que": str(que)}
    for clave, valor in extra.items():
        if valor is None:
            continue
        if isinstance(valor, float):
            nota[clave] = round(valor, 6)
        else:
            nota[clave] = valor
    return nota


def _hechos_desde_marcas(marcas: list[str]) -> list[dict]:
    mapa = {
        "compra": ("caza", "compra"),
        "red": ("caza", "red"),
        "suelta": ("beru", "suelta"),
        "iron": ("iron", "toque"),
        "vacio": ("aire", "vaciado"),
    }
    hechos = []
    for marca in marcas or []:
        par = mapa.get(marca)
        if par:
            hechos.append(_hecho(par[0], par[1]))
    return hechos


def _vela_btc_dibujo(vela_btc: dict | None) -> dict | None:
    if not vela_btc:
        return None
    return {
        "o": round(float(vela_btc["o"]), 4),
        "h": round(float(vela_btc["h"]), 4),
        "l": round(float(vela_btc["l"]), 4),
        "c": round(float(vela_btc["c"]), 4),
    }


def _r(valor, n: int = 6):
    if valor is None:
        return None
    try:
        return round(float(valor), n)
    except (TypeError, ValueError):
        return valor


def _foto_iron(legion) -> dict | None:
    if legion is None or not legion.nacio:
        return {"vivo": False, "texto": "Iron dormido"}
    vivos = legion.vivos()
    tramos = []
    for t in vivos:
        tramos.append(
            {
                "indice": t.indice,
                "monedas": _r(t.monedas, 6),
                "promedio": _r(t.promedio, 4),
                "masacre": _r(t.masacre_base, 4),
                "oz": _r(t.oz, 4),
                "armado": bool(t.armado),
            }
        )
    return {
        "vivo": True,
        "lado": str(getattr(legion, "lado", "LONG") or "LONG").lower(),
        "clase": legion.clase,
        "gap": _r(legion.gap * 100, 3),
        "tramo_pct": _r(legion.tramo * 100, 2),
        "cero": _r(legion.cero, 4),
        "mega_base": _r(getattr(legion, "mega_base", None), 4),
        "mega": _r(legion.mega_oz, 4),
        "mega_armado": bool(getattr(legion, "mega_armado", False)),
        "solo_mega": bool(getattr(legion, "solo_mega", False)),
        "tramos_vivos": len(vivos),
        "tramos": tramos,
        "cerrado": _r(legion.cerrado_monedas, 6),
        "toques": int(getattr(legion, "toques", 0)),
        "toco_mega": bool(legion.toco_mega),
    }


def _foto_caza(caza) -> dict | None:
    if caza is None:
        return None
    compra = float(caza.fill_px or 0)
    espera = bool(getattr(caza, "espera_campanas", False))
    return {
        "armado": bool(caza.armado),
        "lleno": bool(caza.lleno),
        "red_viva": bool(caza.red_viva),
        "extremo": _r(caza.extremo, 4),
        "oz": _r(caza.oz, 4),
        "red": _r(caza.red, 4),
        "wake": _r(getattr(caza, "wake", 0), 4),
        "cero_abs": _r(getattr(caza, "cero_abs", getattr(caza, "wake", 0)), 4),
        "red_mental_px": _r(getattr(caza, "red_mental_px", 0), 4),
        "red_mental_sig": _r(getattr(caza, "red_mental_sig", 0), 4),
        "red_mental_n": int(getattr(caza, "red_mental_n", 0) or 0),
        "vacio_px": _r(getattr(caza, "vacio_px", 0), 4),
        "campana": _r(getattr(caza, "campana", 0), 4),
        "campana_abajo": _r(getattr(caza, "campana_abajo", 0), 4),
        "campana_arriba": _r(getattr(caza, "campana_arriba", 0), 4),
        "espera_campanas": espera,
        "lado": str(getattr(caza, "lado", "") or ""),
        "origen": str(getattr(caza, "origen", "") or ""),
        "compra": _r(compra, 4) if compra > 0 and (caza.lleno or caza.red_viva) else None,
        "sangre_px": _r(getattr(caza, "sangre_px", 0), 4),
        "sangre_pct": _r(caza.sangre * 100, 3),
        "red_gap_pct": _r(caza.red_gap * 100, 3),
        "rastro": str(getattr(caza, "rastro", "") or ""),
        "peldaño": int(caza.siguiente_peldaño),
        "escalones": int(getattr(caza, "escalones_red", 0) or 0),
        "sala": caza.sala,
        "compras": int(caza.compras),
        "redes": int(getattr(caza, "redes", 0) or 0),
        "ventas": int(caza.ventas),
        "matadas": int(caza.matadas),
        "activacion_px": _r(getattr(caza, "activacion_px", 0), 4),
        "engorde_inicio": _r(getattr(caza, "engorde_inicio", 0), 4),
        "engorde_incremento": _r(getattr(caza, "engorde_incremento", 0), 4),
        "engorde_tope": _r(getattr(caza, "engorde_tope", 0), 4),
        "paso_engorde_pct": _r(float(getattr(caza, "paso_engorde", 0) or 0) * 100, 3),
        "ultima_orden": _r(getattr(caza, "ultima", 0), 4),
        "masa": _r(getattr(caza, "masa", 0), 4),
        "nota": "",
    }


def _foto_igris(igris, precio_btc: float | None) -> dict | None:
    if igris is None:
        return {"vivo": False, "texto": "Igris apagado"}
    px = float(precio_btc or 0)
    base = {
        "vivo": True,
        "lado": igris.lado or "plano",
        "cara": _r(igris.cara, 4),
        "entrada": _r(igris.entrada, 4),
        "ancla": _r(igris.ancla, 4),
        "pendiente": _r(igris.pendiente, 4),
        "pasos": int(igris.pasos),
        "realizado": _r(igris.realizado, 4),
        "flotante": _r(igris.marca(px), 4) if px > 0 else 0.0,
    }
    if getattr(igris, "modo_meta", False):
        base.update(
            {
                "modo_meta": True,
                "real_neto": _r(igris.real_neto, 4),
                "masa_mental": _r(igris.masa_mental, 4),
                "exposicion": _r(igris.exposicion, 4),
                "margen_base": _r(igris.margen_base, 4),
                "razon": _r(igris.razon, 4),
                "escalon": int(igris.escalon),
                "pct_escalon": _r(igris.pct_escalon * 100.0, 2),
                "fr": _r(igris.fr, 4),
                "meta_lado": igris.meta_lado or "plano",
                "meta_cara": _r(igris.meta_cara, 4),
                "ola_cortada": bool(igris.ola_cortada),
                "ola_pico": _r(igris.ola_pico, 4),
                "ola_desengordes": int(igris.ola_desengordes),
                "comisiones": _r(igris.comisiones, 4),
                "base_margen": str(igris.base_margen),
            }
        )
    return base


def _foto_fantasma(fantasma, lado: str, cero, corte=None) -> dict | None:
    if fantasma is None:
        return {"vivo": False, "texto": "Fantasma quieto"}
    return {
        "vivo": True,
        "lado": lado or getattr(fantasma, "lado", None),
        "cero": _r(cero if cero is not None else getattr(fantasma, "cero", None), 4),
        "corte": _r(corte if corte is not None else getattr(fantasma, "corte", None), 4),
    }


def _foto_beru(
    perfil: str,
    con_reloj: bool,
    monedas: float,
    quiebre,
    suelo,
    promedio,
    reloj_sello,
    reloj_ahora,
) -> dict:
    if not perfil and not con_reloj:
        return {"vivo": False, "texto": "Beru apagado"}
    return {
        "vivo": True,
        "perfil": perfil or "reloj",
        "monedas": _r(monedas, 6),
        "quiebre": _r(quiebre, 4),
        "suelo": _r(suelo, 4),
        "promedio": _r(promedio, 4),
        "sello": reloj_sello,
        "clase_camino": reloj_ahora,
    }


def _foto_margen(
    aire, herida, monedas: float, vacio: bool, borde=None, caja=None, realizado=None, comisiones=None
) -> dict:
    flotante = None if herida is None else _r(-float(herida), 4)
    return {
        "aire": _r(aire, 4),
        "caja": _r(caja, 4) if caja is not None else None,
        "realizado": _r(realizado, 4) if realizado is not None else None,
        "comisiones": _r(comisiones, 4) if comisiones is not None else None,
        "flotante": flotante,
        "herida": _r(herida, 4) if herida is not None else None,
        "monedas": _r(monedas, 6),
        "vacio": bool(vacio),
        "borde": _r(borde, 4) if borde else None,
    }


def _vacio_armado_en_vela(caza, antes_armado: bool, antes_lleno: bool, hechos: list) -> bool:
    """La campana del vacío se tocó en esta vela. No mueve la caza: solo lo dice."""
    for h in hechos or []:
        if str(h.get("tipo") or "") == "vacio" and str(h.get("fase") or "") == "campana":
            return True
    if caza is None or antes_armado or antes_lleno:
        return False
    if str(getattr(caza, "origen", "") or "") != "vacio":
        return False
    if bool(getattr(caza, "armado", False)) and not bool(getattr(caza, "lleno", False)):
        return True
    return any(str(h.get("tipo") or "") == "toma" for h in hechos or [])


def _dec(n: float, digitos: int = 4) -> str:
    return f"{float(n):.{digitos}f}".replace(".", ",")


def _nota_caza(caza, oye: bool, lado: str, cuenta_vacia: bool) -> str:
    """Texto de la foto. No mueve la caza: solo dice de dónde sale cada número."""
    partes: list[str] = []
    if not oye:
        if cuenta_vacia and str(lado or "") == "LONG":
            partes.append(
                "El fantasma ya encontró la puerta en largo, pero la cuenta se marcó vacía "
                "en el hacha y por eso la caza no vuelve a nacer. Estos números son de antes: "
                "el precio de esta vela no los movió."
            )
        else:
            partes.append(
                "El fantasma está sentado: esta vela no pasó por la caza. "
                "Estos números son el último estado, no el precio de ahora."
            )
    compra = float(getattr(caza, "fill_px", 0) or 0)
    if (
        caza.armado
        and caza.lleno
        and caza.red_viva
        and compra > 0
        and float(caza.red or 0) > 0
        and float(caza.oz or 0) > 0
        and abs(float(caza.oz) - compra) > max(1e-4, compra * 1e-4)
    ):
        partes.append(
            f"La roja {_dec(caza.red)} queda debajo: compra {_dec(compra)} × (1 − {_dec(caza.red_gap * 100, 3)} %). "
            f"La Oz {_dec(caza.oz)} sigue al extremo de ahora ({_dec(caza.extremo)}); no es esa compra."
        )
    return " ".join(partes)


def _armar_foto(
    *,
    aire,
    herida,
    monedas: float,
    vacio: bool,
    caza=None,
    perfil: str = "",
    con_reloj: bool = False,
    quiebre=None,
    suelo=None,
    promedio=None,
    reloj_sello=None,
    reloj_ahora=None,
    legion=None,
    igris=None,
    precio_btc=None,
    fantasma=None,
    lado_fantasma: str = "",
    cero_fantasma=None,
    corte_fantasma=None,
    oye_caza: bool = True,
    borde=None,
    cuenta_vacia: bool = False,
    caja=None,
    realizado=None,
    comisiones=None,
) -> dict:
    caza_foto = _foto_caza(caza)
    if caza_foto is not None and caza is not None:
        caza_foto["nota"] = _nota_caza(caza, oye_caza, lado_fantasma, cuenta_vacia)
        caza_foto["oye"] = bool(oye_caza)
        caza_foto["cuenta_vacia"] = bool(cuenta_vacia)
    return {
        "margen": _foto_margen(
            aire, herida, monedas, vacio, borde, caja=caja, realizado=realizado, comisiones=comisiones
        ),
        "caza": caza_foto,
        "beru": _foto_beru(
            perfil, con_reloj, monedas, quiebre, suelo, promedio, reloj_sello, reloj_ahora
        ),
        "iron": _foto_iron(legion),
        "igris": _foto_igris(igris, precio_btc),
        "fantasma": _foto_fantasma(fantasma, lado_fantasma, cero_fantasma, corte_fantasma),
    }


def _dia_dibujo(
    vela: dict,
    aire,
    marcas: list[str],
    hechos: list[dict] | None = None,
    btc: dict | None = None,
    foto: dict | None = None,
) -> dict:
    from casa.racha import etiqueta

    lista = list(hechos) if hechos else _hechos_desde_marcas(marcas)
    return {
        "etiqueta": etiqueta(int(vela["t"])),
        "t": int(vela["t"]),
        "o": round(float(vela["o"]), 4),
        "h": round(float(vela["h"]), 4),
        "l": round(float(vela["l"]), 4),
        "c": round(float(vela["c"]), 4),
        "aire": None if aire is None else round(float(aire), 4),
        "marcas": marcas,
        "hechos": lista,
        "btc": _vela_btc_dibujo(btc),
        "foto": foto or {},
    }


def _corrida_nueva(e: dict):
    if not e.get("flaco"):
        return None
    from casa.vista import Corrida

    return Corrida()


def _dibujo_final(dias: list[dict], corrida) -> dict:
    if corrida is None:
        return _dibujo_racha(dias)
    from casa.vista import publicar

    return publicar(corrida)


def _cerrar_racha(salida: dict, cinta: dict, e: dict) -> dict:
    if e.get("flaco"):
        n = int(cinta.get("n") or len(cinta.get("velas") or []))
        fuente = cinta.get("fuente") or "velas de un minuto"
        periodo = e.get("periodo") or "periodo"
        salida["texto"] += (
            f" Se caminaron {n} velas de un minuto del periodo «{periodo}» ({fuente}). "
            "El wake es la apertura de la primera vela de ese tramo: Beru y la caza nacen ahí. "
            "«Mirar» solo acerca dentro de lo ya medido (si el periodo trae más de un día)."
        )
    return salida


def _btc_de(e: dict, con_igris: bool) -> dict:
    if not con_igris:
        return {}
    if e.get("cinta") == "1m":
        from casa.racha import cargar_minutos, recortar_minutos

        data = cargar_minutos("BTC")
        data = recortar_minutos(data, int(e["desde"]), int(e["hasta"]))
        return {int(v["t"]): v for v in data["velas"]}
    from casa.racha import cargar_btc

    return cargar_btc(e.get("desde"), e.get("hasta"))


def _dibujo_racha(dias: list[dict]) -> dict:
    return {
        "tipo": "racha",
        "titulo": "La racha, día a día",
        "nota": (
            "Gráfica estilo exchange: velas, volumen, zoom y arrastre. "
            "Líneas de Oz, extremo (mín/máx mientras rastrea), roja, sangre, hacha y borde; "
            "marcas en la vela solo con nombre (Vacío, Campana L/S, Red, Sangre, Oz L/S); "
            "toque del nivel = Red; el llenado al regresar = Oz. "
            "al poner el cursor el margen muestra el mapa vivo (Oz, Red, Sangre, Extremo, orejas en espera). "
            "Si un precio no cabe en la escala, su etiqueta queda en el borde; "
            "«Ver líneas» mete esos precios en la escala. "
            "El periodo elige qué se mide; «Mirar» acerca dentro de ese tramo si hay más de un día. "
            "« ‹ › » camina vela a vela. "
            "Abajo, el estado vivo y los hechos de la vela. "
            "BTC aparece debajo si Igris caminó."
        ),
        "dias": dias,
        "revision": True,
    }


def _bybit(pedido: dict) -> dict:
    from dataclasses import replace

    from casa.bybit import calculate_account_risk, find_liquidation_threshold
    from casa.semilla import escalera_larga
    from casa.tipos import Position

    e = _escala(pedido)
    estado = escalera_larga(
        asset=e["santo"],
        aire=e["aire"],
        orden_usd=e["orden"] * e["santos"],
        paso=e["paso"],
        ordenes=e["ordenes"],
        precio_inicial=e["precio"],
    )
    nota = ""
    posiciones = list(estado.positions)
    precios = dict(estado.prices)
    if e["escudo"]:
        mark = _mark_btc(e)
        cara = e["orden"] * e["santos"] * e["ordenes"]
        posiciones.append(Position("BTC", "inverse", "short", cara, e["precio_btc"]))
        precios["BTC"] = mark
        nota = " El escudo inverso de BTC está puesto."
    estado = replace(
        estado,
        positions=tuple(posiciones),
        prices=precios,
        mmr=e["tasa"],
        leverage=e["apalancamiento"],
    )
    santo = e["santo"]
    otras = _revisar_otras(e, _companeras(pedido))
    borde_sola = find_liquidation_threshold(estado, santo, "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        posiciones = list(estado.positions)
        precios = dict(estado.prices)
        quietas = list(posiciones)
        precios_quietos = dict(precios)
        for otra in otras:
            tramos, mark = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                posiciones.append(Position(otra["santo"], "linear", "long", qty, entrada))
            precios[otra["santo"]] = mark
            quietas.append(Position(otra["santo"], "linear", "long", orden_usd / otra["precio"], otra["precio"]))
            precios_quietos[otra["santo"]] = otra["precio"]
        estado = replace(estado, positions=tuple(posiciones), prices=precios)
        quieto = replace(estado, positions=tuple(quietas), prices=precios_quietos)
        borde_quieta = find_liquidation_threshold(quieto, santo, "down")
    riesgo = calculate_account_risk(estado)
    borde = find_liquidation_threshold(estado, santo, "down")
    herida = -riesgo.unrealized_pnl
    if riesgo.liquidated:
        cierre = "Se vació."
    else:
        cierre = "No se vació."
    if borde.price is None:
        borde_texto = "Esa caída, con las demás quietas, no llega a vaciarla."
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, el borde está en {_num(borde.price)}."
    if otras:
        nota += _nota_varias(santo, otras, borde_sola.price, borde_quieta.price, riesgo.liquidated)
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(riesgo.equity)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "bybit",
        "sentada": True,
        "ley": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "vacia": riesgo.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, borde.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(riesgo.equity)},
            {"nombre": "Se vació", "valor": "sí" if riesgo.liquidated else "no"},
            {"nombre": "Borde", "valor": _num(borde.price) if borde.price is not None else "no llega"},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _mexc(pedido: dict) -> dict:
    from casa.mexc import MexcAccount, MexcPosition, calculateLiquidationPrice, calculateMaintenanceMargin

    modo = str(pedido.get("modo", "isolated")).strip().lower()
    if modo in ("aislado", "isolated"):
        modo = "isolated"
    elif modo in ("cruzado", "cross"):
        modo = "cross"
    else:
        raise ValueError("En MEXC el modo es aislado o cruzado.")
    lado = str(pedido.get("lado", "long")).strip().lower()
    if lado not in ("long", "short"):
        raise ValueError("El lado es largo o corto.")
    pos = MexcPosition(
        symbol=str(pedido.get("santo", "BTC_USDT")).upper(),
        kind="linear",
        side=lado,  # type: ignore[arg-type]
        contracts=float(pedido.get("contratos", 10_000)),
        contract_size=float(pedido.get("tamano", 0.0001)),
        entry=float(pedido.get("entrada", 8_000)),
        fair=float(pedido.get("entrada", 8_000)),
        leverage=float(pedido.get("apalancamiento", 25)),
        mode=modo,  # type: ignore[arg-type]
        mmr=float(pedido.get("tasa", 0.005)),
    )
    mantenimiento = calculateMaintenanceMargin(pos)
    if modo == "cross":
        aire = float(pedido.get("aire", 500))
        cuenta = MexcAccount(wallets={"USDT": aire}, positions=(pos,))
        precio = calculateLiquidationPrice(pos, "cross", cuenta)
        como = "cruzado"
    else:
        precio = calculateLiquidationPrice(pos, "isolated")
        como = "aislado"
    if precio is None:
        donde = "Con estos números no aparece un borde."
        valor = "no aparece"
    else:
        donde = f"se vacía en {_num(precio)}."
        valor = _num(precio)
    texto = f"Con las fórmulas de MEXC, {como}, el mantenimiento es {_num(mantenimiento)} y {donde}"
    return {
        "casa": "mexc",
        "sentada": True,
        "ley": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "vacia": None,
        "texto": texto,
        "lineas": [
            {"nombre": "Modo", "valor": como},
            {"nombre": "Mantenimiento", "valor": _num(mantenimiento)},
            {"nombre": "Se vacía en", "valor": valor},
        ],
    }


def _mexc_semilla(pedido: dict) -> dict:
    from casa.mexc import MexcAccount, MexcPosition, calculateAccountRisk, findLiquidationThreshold

    e = _escala(pedido)
    modo = str(pedido.get("modo", "cross")).strip().lower()
    if modo in ("aislado", "isolated"):
        modo = "isolated"
    elif modo in ("", "cruzado", "cross"):
        modo = "cross"
    else:
        raise ValueError("En MEXC el modo es aislado o cruzado.")
    mark = e["precio"] * (1.0 - e["paso"] * e["ordenes"])
    if mark <= 0:
        raise ValueError("La caída se llevó el precio.")
    patas = []
    for i in range(e["ordenes"]):
        entrada = e["precio"] * (1.0 - e["paso"] * i)
        patas.append(
            MexcPosition(
                symbol=e["santo"],
                kind="linear",
                side="long",
                contracts=(e["orden"] * e["santos"]) / entrada,
                contract_size=1.0,
                entry=entrada,
                fair=mark,
                leverage=e["apalancamiento"],
                mode=modo,  # type: ignore[arg-type]
                mmr=e["tasa"],
            )
        )
    otras = _revisar_otras(e, _companeras(pedido))
    nota_aislada = ""
    if otras and modo == "isolated":
        nombres = " y ".join(otra["santo"] for otra in otras)
        nota_aislada = (
            f" En aislado cada moneda guarda su aire. {nombres} no entra: "
            "la segunda moneda solo comparte el aire en cruzado."
        )
        otras = []
    cuenta_sola = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(patas))
    borde_sola = findLiquidationThreshold(cuenta_sola, e["santo"], "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        quietas = list(patas)
        for otra in otras:
            tramos, mark_otra = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                patas.append(
                    MexcPosition(
                        symbol=otra["santo"],
                        kind="linear",
                        side="long",
                        contracts=qty,
                        contract_size=1.0,
                        entry=entrada,
                        fair=mark_otra,
                        leverage=e["apalancamiento"],
                        mode=modo,  # type: ignore[arg-type]
                        mmr=e["tasa"],
                    )
                )
            quietas.append(
                MexcPosition(
                    symbol=otra["santo"],
                    kind="linear",
                    side="long",
                    contracts=orden_usd / otra["precio"],
                    contract_size=1.0,
                    entry=otra["precio"],
                    fair=otra["precio"],
                    leverage=e["apalancamiento"],
                    mode=modo,  # type: ignore[arg-type]
                    mmr=e["tasa"],
                )
            )
        quieta = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(quietas))
        borde_quieta = findLiquidationThreshold(quieta, e["santo"], "down")
    cuenta = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(patas))
    visto = calculateAccountRisk(patas, {"USDT": e["aire"]}, modo)
    herida = -sum(p.unrealized_pnl for p in visto.positions)
    bolsa = next((b for b in visto.purses if b.settle == "USDT"), None)
    aire = 0.0 if bolsa is None else bolsa.equity
    limite = findLiquidationThreshold(cuenta, e["santo"], "down")
    if visto.liquidated:
        cierre = "Se vació."
    else:
        cierre = "No se vació."
    if limite.price is None:
        borde_texto = "Esa caída, con las demás quietas, no llega a vaciarla."
        borde_valor = "no llega"
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, el borde está en {_num(limite.price)}."
        borde_valor = _num(limite.price)
    nota = nota_aislada
    if e["escudo"]:
        nota += " En MEXC el escudo inverso no bebe del mismo aire que el lineal, así que no lo mezclo."
    if otras:
        nota += _nota_varias(e["santo"], otras, borde_sola.price, borde_quieta.price, visto.liquidated)
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(aire)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "mexc",
        "sentada": True,
        "ley": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "vacia": visto.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, limite.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(aire)},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _mark_btc(e: dict) -> float:
    if e["precio_btc"] <= 0:
        raise ValueError("El precio de BTC tiene que ser positivo.")
    mark = e["precio_btc"] * (1.0 - e["caida_btc"])
    if mark <= 0:
        raise ValueError("La caída de BTC se llevó el precio.")
    return mark


def _okx(pedido: dict) -> dict:
    from dataclasses import replace

    from casa.okx import Moneda, Pata, borde, escalera, riesgo

    e = _escala(pedido)
    santo = e["santo"]
    cuenta = escalera(
        asset=santo,
        aire=e["aire"],
        orden_usd=e["orden"] * e["santos"],
        paso=e["paso"],
        ordenes=e["ordenes"],
        precio_inicial=e["precio"],
        mmr=e["tasa"],
    )
    nota = ""
    if e["escudo"]:
        mark = _mark_btc(e)
        cara = e["orden"] * e["santos"] * e["ordenes"]
        cuenta = replace(
            cuenta,
            patas=cuenta.patas + (Pata("BTC", "BTC", "inverse", "short", cara, e["precio_btc"], mark, e["tasa"]),),
            monedas=cuenta.monedas + (Moneda("BTC", 0.0, mark),),
        )
        nota = " El escudo inverso de BTC está puesto."
    otras = _revisar_otras(e, _companeras(pedido))
    borde_sola = borde(cuenta, santo, "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        extra: list[Pata] = []
        quietas: list[Pata] = []
        for otra in otras:
            tramos, mark_otra = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                extra.append(Pata(otra["santo"], "USDT", "linear", "long", qty, entrada, mark_otra, e["tasa"]))
            quietas.append(
                Pata(otra["santo"], "USDT", "linear", "long", orden_usd / otra["precio"], otra["precio"], otra["precio"], e["tasa"])
            )
        borde_quieta = borde(replace(cuenta, patas=cuenta.patas + tuple(quietas)), santo, "down")
        cuenta = replace(cuenta, patas=cuenta.patas + tuple(extra))
    visto = riesgo(cuenta)
    limite = borde(cuenta, santo, "down")
    herida = -visto.upl_usd
    if visto.liquidated:
        cierre = "Se vació: la razón bajó a uno o menos."
    else:
        cierre = "No se vació: la razón sigue por encima de uno."
    if limite.price is None:
        borde_texto = "Esa caída, con las demás quietas, no la baja hasta uno."
        borde_valor = "no llega"
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, la razón baja a uno en {_num(limite.price)}."
        borde_valor = _num(limite.price)
    razon = "sin piso" if visto.ratio is None else _num(visto.ratio)
    if otras:
        nota += _nota_varias(santo, otras, borde_sola.price, borde_quieta.price, visto.liquidated)
    texto = (
        f"Herida de {_num(herida)}. Aire ajustado: {_num(visto.adjusted)}. "
        f"Razón de OKX: {razon}. {cierre} {borde_texto}{nota}"
    )
    return {
        "casa": "okx",
        "sentada": True,
        "ley": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
        "vacia": visto.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, limite.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire ajustado", "valor": _num(visto.adjusted)},
            {"nombre": "Razón", "valor": razon},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _vars_beru(pedido: dict) -> dict:
    """Diales del oficio. Si no vienen, quedan los de siempre."""
    crudo = pedido.get("beru_vars") if isinstance(pedido.get("beru_vars"), dict) else {}
    def _pct(clave: str, defecto: float) -> float:
        if clave not in crudo or crudo.get(clave) in ("", None):
            return defecto
        return float(crudo[clave])

    def _usd(clave: str, defecto: float) -> float:
        if clave not in crudo or crudo.get(clave) in ("", None):
            return defecto
        return float(crudo[clave])

    sala = str(crudo.get("sala") or "rojo").strip().lower()
    if sala not in ("verde", "amarillo", "rojo"):
        sala = "rojo"
    from casa.caza import tabla_sala

    red = _pct("red", 0.007)
    base_sala = tabla_sala(sala)
    return {
        "vacio": _pct("vacio", 0.012),
        "sangre": _pct("sangre", 0.012),
        "oz_gap": _pct("oz_gap", 0.002),
        "red": red,
        # El largo usa la misma roja para la oreja. Si el Monarca baja el engorde, la masa lo oye.
        "red_engorde": _pct("red_engorde", red),
        "sala": sala,
        "engorde_inicio": _usd("engorde_inicio", base_sala["inicio"]),
        "engorde_incremento": _usd("engorde_incremento", base_sala["incremento"]),
        "engorde_tope": _usd("engorde_tope", base_sala["tope"]),
        "paso": _pct("paso", 0.001),
        "paso_sangre_aleja": _pct("paso_sangre_aleja", 0.001),
        "paso_sangre_frente": _pct("paso_sangre_frente", 0.005),
        # Expansiva prendida por defecto (+0,1 % por Red tocada). Se puede poner en 0.
        "paso_red_aleja": _pct("paso_red_aleja", 0.001),
        "iron_limpia": _pct("iron_limpia", 0.01),
        "iron_normal": _pct("iron_normal", 0.007),
        "iron_dificil": _pct("iron_dificil", 0.005),
        # Tramo de la legión Iron (0→10 % por defecto). Dial editable.
        "iron_tramo": _pct("iron_tramo", 0.10),
        "iron_modo": (
            "unico"
            if str(crudo.get("iron_modo") or "legion").strip().lower() in ("unico", "único", "solo", "uno", "mega")
            else "legion"
        ),
        "puerta": _pct("puerta", 0.012),
    }


def _masa_mental_caza(caza) -> float:
    """Dólares que Beru lleva engordados rastreando la Oz sin tocarla.

    Positivo si rastrea largo; negativo si rastrea corto; 0 si no está armado.
    Al llenarse la Oz, ``masa_puesta`` iguala a ``masa`` → cae a 0 (sin doble conteo).
    """
    if caza is None or not getattr(caza, "armado", False):
        return 0.0
    pendiente = max(
        0.0,
        float(getattr(caza, "masa", 0.0) or 0.0) - float(getattr(caza, "masa_puesta", 0.0) or 0.0),
    )
    if pendiente <= 1e-12:
        return 0.0
    rastro = str(getattr(caza, "rastro", "") or "").strip().lower()
    if rastro == "corto":
        return -pendiente
    if rastro == "largo":
        return pendiente
    return 0.0


def _vars_igris(pedido: dict) -> dict:
    """Diales de Igris (escalones + histéresis + ola + masa mental)."""
    crudo = pedido.get("igris_vars") if isinstance(pedido.get("igris_vars"), dict) else {}

    def _num_v(clave: str, defecto: float) -> float:
        if clave not in crudo or crudo.get(clave) in ("", None):
            return defecto
        return float(crudo[clave])

    def _bool_v(clave: str, defecto: bool) -> bool:
        if clave not in crudo or crudo.get(clave) in ("", None):
            return defecto
        val = crudo.get(clave)
        if isinstance(val, str):
            return val.strip().lower() in ("1", "si", "sí", "true", "on", "puesto")
        return bool(val)

    base = str(crudo.get("base_margen") or "billetera").strip().lower()
    if base not in ("billetera", "inicial", "vivo"):
        base = "billetera"
    fr_modo = str(crudo.get("fr_modo") or "dinamico").strip().lower()
    if fr_modo in ("auto", "total3", "marea", "dinámico"):
        fr_modo = "dinamico"
    elif fr_modo not in ("dinamico", "fijo"):
        fr_modo = "dinamico"
    fr_min = max(0.0, _num_v("fr_min", 1.0))
    fr_max = max(fr_min, _num_v("fr_max", 1.8))
    return {
        "paso": max(0.0, min(0.99, _num_v("paso", 0.01))),
        "fr": max(0.0, _num_v("fr", 1.0)),
        "fr_modo": fr_modo,
        "fr_ventana": max(2, int(round(_num_v("fr_ventana", 30)))),
        "fr_min": fr_min,
        "fr_max": fr_max,
        "fr_descuento": max(0.0, min(1.0, _num_v("fr_descuento", 0.0))),
        "usar_mental": _bool_v("usar_mental", True),
        "usar_ola": _bool_v("usar_ola", True),
        "ola_caida": max(0.001, min(0.99, _num_v("ola_caida", 0.10))),
        "sube_1": _num_v("sube_1", 1.00),
        "baja_1": _num_v("baja_1", 0.80),
        "pct_1": _num_v("pct_1", 0.50),
        "sube_2": _num_v("sube_2", 2.00),
        "baja_2": _num_v("baja_2", 1.50),
        "pct_2": _num_v("pct_2", 0.80),
        "sube_3": _num_v("sube_3", 4.00),
        "baja_3": _num_v("baja_3", 3.00),
        "pct_3": _num_v("pct_3", 1.00),
        "min_ajuste_usd": max(0.0, _num_v("min_ajuste_usd", 0.0)),
        "base_margen": base,
    }


def _gaps_iron(vars_beru: dict) -> dict:
    return {
        "limpia": float(vars_beru["iron_limpia"]),
        "normal": float(vars_beru["iron_normal"]),
        "dificil": float(vars_beru["iron_dificil"]),
    }


def _tramo_iron(vars_beru: dict) -> float:
    return float(vars_beru.get("iron_tramo") or 0.10)


def _perfil_beru(pedido: dict) -> str:
    nombre = str(pedido.get("beru", "")).strip().lower().replace("í", "i")
    if nombre in ("", "apagado", "off", "no", "0"):
        return ""
    # "puesto": Beru prende el oficio; la clase la sella el reloj / la gráfica.
    if nombre in ("puesto", "on", "si", "sí", "true", "1"):
        return ""
    if nombre not in ("limpia", "normal", "dificil"):
        raise ValueError("Beru, en esta cinta, es puesto (clase del camino) o limpia/normal/difícil.")
    return nombre


def _quiere_iron(pedido: dict) -> bool:
    valor = pedido.get("iron", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto")
    return bool(valor)


def _quiere_fantasma(pedido: dict) -> bool:
    """El fantasma es un interruptor. Apagado, el corte no lo sienta."""
    valor = pedido.get("fantasma", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto", "puesta")
    return bool(valor)


def _quiere_reloj(pedido: dict) -> bool:
    """El reloj es un interruptor. Apagado, la clase la elige la pantalla."""
    valor = pedido.get("reloj", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto", "puesta")
    return bool(valor)


def _quiere_caza(pedido: dict) -> bool:
    """La caza es un interruptor. Apagada, la escalera de un dólar no se mueve."""
    valor = pedido.get("caza", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesta", "puesto")
    return bool(valor)


def _quiere_igris(pedido: dict) -> bool:
    """En la racha, el escudo viejo ya no se pone: camina Igris."""
    for clave in ("igris", "escudo"):
        valor = pedido.get(clave, False)
        if isinstance(valor, str):
            if valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto"):
                return True
        elif valor:
            return True
    return False


def _peaje_de(pedido: dict, defecto: float = 0.00055) -> float:
    """Comisión por lado (decimal). Por defecto 0,055 % taker en todas las casas."""
    raw = pedido.get("comision")
    if raw is None or raw == "":
        raw = pedido.get("peaje")
    if raw is None or raw == "":
        return float(defecto)
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return float(defecto)


def _racha(casa: str, pedido: dict) -> dict:
    from casa.racha import caminar, cargar, cuando, resolver_periodo

    perfil = _perfil_beru(pedido)
    con_iron = _quiere_iron(pedido)
    con_igris = _quiere_igris(pedido) and casa != "mexc"
    e = _escala(pedido)
    desde, hasta, etiqueta_periodo = resolver_periodo(pedido)
    e["desde"] = desde
    e["hasta"] = hasta
    e["periodo"] = etiqueta_periodo
    for otra in _companeras(pedido):
        nombre = otra["santo"]
        if nombre not in e["apalancamientos"]:
            e["apalancamientos"][nombre] = max_apalancamiento(casa, nombre)
    if "BTC" not in e["apalancamientos"]:
        e["apalancamientos"]["BTC"] = max_apalancamiento(casa if casa != "mexc" else "okx", "BTC")
    if str(pedido.get("cinta") or "").strip().lower() in ("1m", "minuto", "minutos"):
        from casa.racha import anclar_periodo_al_archivo, cargar_minutos, recortar_minutos

        clave_periodo = str(pedido.get("periodo") or "").strip().lower().replace(" ", "")
        # Sin periodo en el pedido: último mes (mismo default del menú).
        if clave_periodo in ("", "legado", "legacy", "minuto"):
            desde, hasta, etiqueta_periodo = resolver_periodo({**pedido, "periodo": "mes"})
            e["desde"] = desde
            e["hasta"] = hasta
            e["periodo"] = etiqueta_periodo
            clave_periodo = "mes"
        cinta_full = cargar_minutos(e["santo"])
        # Menús relativos (día/semana/mes…): anclar al final del archivo 1m.
        # Personalizado: fechas exactas del calendario (error claro si no hay velas).
        if clave_periodo != "personalizado":
            desde, hasta = anclar_periodo_al_archivo(int(e["desde"]), int(e["hasta"]), cinta_full)
            e["desde"] = desde
            e["hasta"] = hasta
        cinta = recortar_minutos(cinta_full, int(e["desde"]), int(e["hasta"]))
        e["cinta"] = "1m"
        e["flaco"] = True
        # desde/hasta del periodo se conservan para BTC y compañeras (mismo recorte).
    else:
        cinta = cargar(casa, e["santo"], desde, hasta)
    con_reloj = _quiere_reloj(pedido)
    con_fantasma = _quiere_fantasma(pedido)
    if _quiere_caza(pedido) and _companeras(pedido):
        from casa.multi import racha_multi

        return _cerrar_racha(
            racha_multi(casa, pedido, e, cinta, perfil, con_iron, con_igris, con_reloj, con_fantasma),
            cinta,
            e,
        )
    otras_armadas = _armar_otras_racha(casa, pedido, e)
    e["otras_armadas"] = otras_armadas
    if _quiere_caza(pedido):
        return _cerrar_racha(_racha_caza(casa, pedido, e, cinta, perfil, con_iron, con_igris, con_reloj, con_fantasma), cinta, e)
    if perfil or con_iron or con_igris or con_reloj or con_fantasma:
        return _cerrar_racha(_racha_beru(casa, pedido, e, cinta, perfil, con_iron, con_igris, con_reloj, con_fantasma), cinta, e)
    pasos = caminar(cinta["velas"], e["paso"])
    entradas: list[float] = []
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    modo = str(pedido.get("modo", "cross"))
    dias = []
    corrida = _corrida_nueva(e)
    for vela, paso in zip(cinta["velas"], pasos):
        entradas.extend(paso["nuevas"])
        marcas = ["compra"] if paso["nuevas"] else []
        if not entradas and not otras_armadas:
            if corrida is not None:
                corrida.anotar_simple(vela, e["aire"])
            else:
                dias.append(_dia_dibujo(vela, e["aire"], marcas))
            continue
        t = int(paso["t"])
        aire, herida, muerto, _razon = _libro(
            casa, e, entradas, paso["low"], modo, otras=_otras_marks(otras_armadas, t)
        )
        if peor_aire is None or aire < peor_aire:
            peor_aire = aire
            peor_herida = herida
            peor_precio = paso["low"]
            peor_t = paso["t"]
        if muerto and not vacio:
            vacio = True
            vacio_t = paso["t"]
            marcas.append("vacio")
        aire_dia, _, _, _ = _libro(
            casa, e, entradas, paso["close"], modo, otras=_otras_marks(otras_armadas, t, "cierre")
        )
        if corrida is not None:
            corrida.anotar_simple(vela, aire_dia)
        else:
            dias.append(_dia_dibujo(vela, aire_dia, marcas))
    if peor_aire is None:
        raise ValueError("La racha no llegó a llenar una orden.")
    ultimo = pasos[-1]
    t_fin = int(ultimo["t"])
    aire_cierre, _herida_cierre, muerto_cierre, razon_cierre = _libro(
        casa, e, entradas, ultimo["close"], modo, otras=_otras_marks(otras_armadas, t_fin, "cierre")
    )
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nota = ""
    if casa == "mexc" and _quiere_igris(pedido):
        nota = " En MEXC el inverso no bebe del mismo aire que el lineal, así que Igris no se mezcla."
    elif e["escudo"]:
        nota = " El escudo no caminó: esta racha no trae cinta de BTC."
    if otras_armadas:
        nombres = " y ".join(otra["santo"] for otra in otras_armadas)
        nota += f" {nombres} entra al mismo aire con una orden al primer precio de su cinta."
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    texto = (
        f"Racha real de {e['santo']}, del {de} al {a}. {de_quien} "
        f"Se llenaron {len(entradas)} órdenes. "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{cierre} Al cierre de la cinta, con el libro todavía abierto en papel, "
        f"el aire queda en {_num(aire_cierre)}.{razon_txt}{nota}"
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    return _cerrar_racha({
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": _dibujo_final(dias, corrida),
        "lineas": [
            {"nombre": "Órdenes", "valor": str(len(entradas))},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
        ],
    }, cinta, e)


def _racha_beru(casa: str, pedido: dict, e: dict, cinta: dict, perfil: str, con_iron: bool = False, con_igris: bool = False, con_reloj: bool = False, con_fantasma: bool = False) -> dict:
    """La misma cinta. Beru, si el perfil habla, suelta en la subida.

    Primero el mínimo, con el libro de ese momento. Después, si el cierre
    queda por encima del promedio, suelta hacia el suelo. Iron, si camina,
    mira la vuelta antes de las compras nuevas y el cierre después.
    """
    from casa.beru import soltar_en_recta, suelo_de_lo_abierto
    from casa.igris import Igris
    from casa.iron import LegionIron, cerrar_lotes_por_monedas
    from casa.racha import caminar, cargar_btc, cuando

    diales = _vars_beru(pedido)
    e["beru_vars"] = diales
    puerta_f = float(diales["puerta"])
    sala = str(diales["sala"])
    pasos = caminar(cinta["velas"], e["paso"])
    btc = _btc_de(e, con_igris)
    igris = None
    btc_visto = 0.0
    if con_igris:
        primera = btc.get(pasos[0]["t"])
        if primera is None:
            raise ValueError("La cinta de BTC no cubre el primer día de LTC.")
        igris = Igris(float(primera["o"]))
        btc_visto = float(primera["o"])
    orden = e["orden"] * e["santos"]
    modo = str(pedido.get("modo", "cross"))
    bolsa = e["aire"]
    lotes: list[list[float]] = []
    ordenes = 0
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    borde_px = None
    sueltas = 0.0
    realizado = 0.0
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    legion = (
        LegionIron(_tramo_iron(diales), clase=clase_iron, gaps=_gaps_iron(diales))
        if con_iron
        else None
    )
    toque_t = None
    cerrado = 0.0
    ganado_iron = 0.0
    reloj = None
    reloj_sello = None
    reloj_ahora = None
    visto_sello = None
    visto_ahora = None
    fantasma = None
    corte_fantasma = None
    lado_fantasma = ""
    cero_fantasma = None

    def cerrar_dia(vela_btc: dict | None) -> None:
        nonlocal bolsa, btc_visto
        if igris is None or vela_btc is None:
            return
        bolsa += igris.ver(float(vela_btc["c"]))
        btc_visto = float(vela_btc["c"])

    def _actualizar_clase_iron() -> None:
        nonlocal clase_iron
        if legion is None:
            return
        nueva = _clase_para_iron(con_reloj, clase_iron, reloj_sello, reloj_ahora)
        if nueva is None:
            return
        clase_iron = nueva
        legion.poner_clase(clase_iron)

    dias: list[dict] = []
    corrida = _corrida_nueva(e)
    velas_cinta = cinta["velas"]

    def anotar(indice: int, paso: dict, compro: bool, sueltas_antes: float, registro: list[dict] | None = None, vela_btc: dict | None = None) -> None:
        marcas = []
        if compro:
            marcas.append("compra")
        if sueltas > sueltas_antes + 1e-8:
            marcas.append("suelta")
        if toque_t == paso["t"]:
            marcas.append("iron")
        if vacio and vacio_t == paso["t"]:
            marcas.append("vacio")
        herida_dia = None
        if _monedas(lotes) > 1e-8 or _pata_igris(igris) is not None or e.get("otras_armadas"):
            aire_dia, herida_dia, _, _ = _libro(
                casa, e, [], paso["close"], modo, bolsa, lotes, _pata_igris(igris), btc_visto,
                t=int(paso["t"]), otras_campo="cierre",
            )
        else:
            aire_dia = bolsa
        monedas_ahora = _monedas(lotes)
        prom_ahora = (_costo(lotes) / monedas_ahora) if monedas_ahora > 1e-8 else None
        suelo_ahora = None
        if prom_ahora is not None and monedas_ahora > 1e-8:
            suelo_ahora = suelo_de_lo_abierto(prom_ahora, monedas_ahora)
        foto = _armar_foto(
            aire=aire_dia,
            herida=herida_dia,
            monedas=monedas_ahora,
            vacio=bool(vacio and vacio_t == paso["t"]),
            perfil=perfil,
            con_reloj=con_reloj,
            quiebre=prom_ahora,
            suelo=suelo_ahora,
            promedio=prom_ahora,
            reloj_sello=reloj_sello,
            reloj_ahora=reloj_ahora,
            legion=legion,
            igris=igris,
            precio_btc=float(vela_btc["c"]) if vela_btc else btc_visto,
            fantasma=fantasma,
            lado_fantasma=lado_fantasma,
            cero_fantasma=cero_fantasma,
            corte_fantasma=corte_fantasma,
            borde=borde_px,
        )
        if corrida is not None:
            corrida.anotar(velas_cinta[indice], foto, registro, vela_btc)
        else:
            dias.append(
                _dia_dibujo(
                    velas_cinta[indice],
                    aire_dia,
                    marcas,
                    hechos=registro,
                    btc=vela_btc,
                    foto=foto,
                )
            )

    for indice, paso in enumerate(pasos):
        sellado_ahora = False
        compro = False
        sueltas_antes = sueltas
        vela_btc = btc.get(paso["t"]) if con_igris else None
        if con_igris and vela_btc is None:
            raise ValueError("La cinta de BTC no cubre un día de la racha.")
        if con_iron and legion is not None and legion.nacio:
            monedas_antes = _monedas(lotes)
            for hecho_i in legion.ver_vela(paso["low"], max(paso["low"], paso["close"]), paso["t"]):
                precio_oz = float(hecho_i["precio"])
                cuanto = float(hecho_i["monedas"])
                pnl, tomado = cerrar_lotes_por_monedas(lotes, cuanto, precio_oz)
                bolsa += pnl
                ganado_iron += pnl
                cerrado += tomado
                toque_t = paso["t"]
                if igris is not None and tomado > 0:
                    igris.solto(tomado * precio_oz)
                if con_fantasma and fantasma is None and monedas_antes > 1e-8 and _monedas(lotes) <= 1e-8:
                    fantasma = _sentar_fantasma(precio_oz, puerta_f)
                    corte_fantasma = precio_oz
                    sellado_ahora = True
        if fantasma is None:
            for entrada in paso["nuevas"]:
                compro = True
                lote = [orden / entrada, entrada]
                lotes.append(lote)
                ordenes += 1
                if legion is not None:
                    if legion.cero is None and _monedas(lotes) > 1e-8:
                        # 0 de la ola = suelo del libro si ya hay masa; si no, la entrada.
                        monedas_lib = _monedas(lotes)
                        prom = _costo(lotes) / monedas_lib if monedas_lib > 1e-8 else entrada
                        suelo0 = suelo_de_lo_abierto(prom, monedas_lib)
                        legion.fijar_cero(suelo0 if suelo0 else entrada)
                    legion.registrar_compra(orden / entrada, entrada, paso["t"])
                if igris is not None:
                    igris.tomo(orden)
        if not _monedas(lotes):
            if con_fantasma and fantasma is not None:
                fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                    fantasma, [paso["close"]] if sellado_ahora else [paso["low"], paso["close"]],
                    lado_fantasma, cero_fantasma,
                )
            reloj = None
            reloj_sello = None
            reloj_ahora = None
            cerrar_dia(vela_btc)
            anotar(indice, paso, compro, sueltas_antes, vela_btc=vela_btc)
            continue
        aire, herida, muerto, _razon = _libro(
            casa, e, [], paso["low"], modo, bolsa, lotes, _pata_igris(igris), btc_visto,
            t=int(paso["t"]),
        )
        if peor_aire is None or aire < peor_aire:
            peor_aire = aire
            peor_herida = herida
            peor_precio = paso["low"]
            peor_t = paso["t"]
        if muerto and not vacio:
            vacio = True
            vacio_t = paso["t"]
            borde_px = float(paso["low"])
            if con_fantasma and fantasma is None:
                fantasma = _sentar_fantasma(paso["low"], puerta_f)
                corte_fantasma = paso["low"]
                sellado_ahora = True
        if con_fantasma and fantasma is not None:
            fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                fantasma, [paso["close"]] if sellado_ahora else [paso["low"], paso["close"]],
                lado_fantasma, cero_fantasma,
            )
        monedas = _monedas(lotes)
        suelo = None
        if monedas > 1e-8:
            promedio = _costo(lotes) / monedas
            suelo = suelo_de_lo_abierto(promedio, monedas)
            if con_reloj:
                if paso["nuevas"]:
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho = _paso_reloj(reloj, lotes, paso["low"], paso["close"], promedio, suelo, sala)
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                _actualizar_clase_iron()
                bolsa += hecho["pnl"]
                realizado += hecho["pnl"]
                sueltas += hecho["monedas"]
                if igris is not None and hecho["dolares"] > 0:
                    igris.solto(hecho["dolares"])
                if _monedas(lotes) <= 1e-8:
                    reloj = None
            elif perfil in ("normal", "dificil") and paso["close"] > promedio and suelo is not None:
                # Sin reloj, el cero es el promedio. La clase la elige la pantalla.
                hecho = soltar_en_recta(perfil, promedio, suelo, lotes, paso["close"])
                bolsa += hecho["pnl"]
                realizado += hecho["pnl"]
                sueltas += hecho["monedas"]
                if igris is not None:
                    igris.solto(float(hecho.get("dolares") or 0))
        _actualizar_clase_iron()
        cerrar_dia(vela_btc)
        anotar(indice, paso, compro, sueltas_antes, vela_btc=vela_btc)
    if peor_aire is None:
        raise ValueError("La racha no llegó a llenar una orden.")
    ultimo = pasos[-1]
    aire_cierre, _herida_cierre, _muerto_cierre, razon_cierre = _libro(
        casa, e, [], ultimo["close"], modo, bolsa, lotes, _pata_igris(igris), btc_visto,
        t=int(ultimo["t"]), otras_campo="cierre",
    )
    queda = _monedas(lotes)
    nota_iron = ""
    if con_iron:
        nota_iron = _nota_iron_legion(
            legion, diales, perfil, toque_t, cerrado, ganado_iron, queda, realizado, ultimo["close"], lotes, cuando
        )
    frase, valor = ("", "")
    if con_reloj:
        frase, valor = _frase_reloj(visto_sello, visto_ahora, sueltas, con_fantasma)
    frase_fantasma, valor_fantasma = ("", "")
    if con_fantasma:
        frase_fantasma, valor_fantasma = _frase_fantasma(corte_fantasma, lado_fantasma, cero_fantasma)
    salida = _texto_beru(
        casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
        vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado, queda, cuando, nota_iron,
        _linea_iron_legion(legion, cerrado) if con_iron else None,
        _nota_igris(igris, casa, _quiere_igris(pedido)),
        _linea_igris(igris) if con_igris else None,
        frase,
        valor,
        frase_fantasma,
        valor_fantasma,
        _dibujo_final(dias, corrida),
    )
    wake_b = float((cinta.get("velas") or [{}])[0].get("o") or 0.0)
    salida["liquidacion"] = _info_liquidacion(vacio, vacio_t, borde_px, wake_b, cuando)
    return salida


def _racha_caza(casa: str, pedido: dict, e: dict, cinta: dict, perfil: str, con_iron: bool = False, con_igris: bool = False, con_reloj: bool = False, con_fantasma: bool = False) -> dict:
    """La cinta con la caza de verdad. El cero es el quiebre del viaje, no el promedio.

    Doctrina del Monarca: dos campanas desde el vacío. Abajo → largo;
    arriba → corto. En el largo la roja queda debajo y compra más; la sangre
    queda arriba, apaga la roja y cierra. En el corto, espejo. La sangre se
    mira antes que la roja. La Oz se confirma con el cierre.
    """
    from casa.beru import soltar_en_recta, suelo_de_lo_abierto
    from casa.caza import Cazador
    from casa.igris import Igris
    from casa.iron import LegionIron, cerrar_lotes_por_monedas, factor_de_ganancia, ganancia_fraccion
    from casa.racha import cargar_btc, cuando
    from casa.viaje import Libro

    velas = cinta["velas"]
    wake = float(velas[0]["o"])
    diales = _vars_beru(pedido)
    e["beru_vars"] = diales
    puerta_f = float(diales["puerta"])
    sala = str(diales["sala"])
    caza = Cazador(
        wake,
        vacio=diales["vacio"],
        sangre=diales["sangre"],
        oz_gap=diales["oz_gap"],
        red=diales["red"],
        red_engorde=diales["red_engorde"],
        sala=diales["sala"],
        engorde_inicio=diales["engorde_inicio"],
        engorde_incremento=diales["engorde_incremento"],
        engorde_tope=diales["engorde_tope"],
        paso=diales["paso"],
        paso_sangre_aleja=diales["paso_sangre_aleja"],
        paso_sangre_frente=diales["paso_sangre_frente"],
        paso_red_aleja=diales["paso_red_aleja"],
    )
    peaje = _peaje_de(pedido, 0.00055)
    viaje = Libro(peaje=peaje)
    comisiones_total = 0.0
    btc = _btc_de(e, con_igris)
    ivars = _vars_igris(pedido)
    e["igris_vars"] = ivars
    igris = None
    btc_visto = 0.0
    mapa_fr: dict[int, float] = {}
    meta_fr: dict | None = None
    fr_dia_cache = -1
    fr_val_cache = float(ivars["fr"])
    if con_igris:
        if ivars.get("fr_modo") == "dinamico":
            from casa.marea import serie_fr_local
            mapa_fr, meta_fr = serie_fr_local(
                ventana_dias=ivars["fr_ventana"],
                fr_min=ivars["fr_min"],
                fr_max=ivars["fr_max"],
                descuento=ivars["fr_descuento"],
            )
            e["marea_meta"] = meta_fr
        t_ini = int(velas[0]["t"])
        if mapa_fr:
            fr_dia_cache = t_ini // 86_400_000
            fr_val_cache = float(mapa_fr.get(fr_dia_cache, ivars["fr"]))
        primera = btc.get(t_ini)
        if primera is None and btc:
            ts_ord = sorted(btc.keys())
            t_pick = next((tk for tk in ts_ord if tk >= t_ini), ts_ord[0])
            primera = btc[t_pick]
        if primera is None:
            raise ValueError(f"La cinta de BTC no cubre el tramo de {e['santo']}.")
        btc_visto = float(primera["o"])
        igris = Igris(
            btc_visto,
            paso=ivars["paso"],
            fr=fr_val_cache,
            usar_mental=ivars["usar_mental"],
            usar_ola=ivars["usar_ola"],
            ola_caida=ivars["ola_caida"],
            sube_1=ivars["sube_1"],
            baja_1=ivars["baja_1"],
            pct_1=ivars["pct_1"],
            sube_2=ivars["sube_2"],
            baja_2=ivars["baja_2"],
            pct_2=ivars["pct_2"],
            sube_3=ivars["sube_3"],
            baja_3=ivars["baja_3"],
            pct_3=ivars["pct_3"],
            min_ajuste_usd=ivars["min_ajuste_usd"],
            peaje=peaje,
            base_margen=ivars["base_margen"],
        )
    modo = str(pedido.get("modo", "cross"))
    bolsa = e["aire"]
    lotes: list[list[float]] = []
    lotes_corto: list[list[float]] = []
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    borde_px = None
    sueltas = 0.0
    realizado_beru = 0.0
    realizado_caza = 0.0
    realizado_vida = 0.0
    mecha = None
    mecha_t = None
    mecha_abierta = False
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    iron_solo_mega = str(diales.get("iron_modo") or "legion") == "unico"
    legion_largo = (
        LegionIron(
            _tramo_iron(diales),
            clase=clase_iron,
            gaps=_gaps_iron(diales),
            lado="LONG",
            solo_mega=iron_solo_mega,
        )
        if con_iron
        else None
    )
    legion_corto = (
        LegionIron(
            _tramo_iron(diales),
            clase=clase_iron,
            gaps=_gaps_iron(diales),
            lado="SHORT",
            solo_mega=iron_solo_mega,
        )
        if con_iron
        else None
    )
    toque_t = None
    cerrado_iron = 0.0
    ganado_iron = 0.0
    reloj = None
    reloj_sello = None
    reloj_ahora = None
    visto_sello = None
    visto_ahora = None
    fantasma = None
    corte_fantasma = None
    lado_fantasma = ""
    cero_fantasma = None

    def cerrar_dia(vela_btc: dict | None, close_px: float, t_ms: int, registro_vela: list[dict]) -> None:
        nonlocal bolsa, btc_visto, comisiones_total, fr_dia_cache, fr_val_cache
        if igris is None or vela_btc is None:
            return
        btc_visto = float(vela_btc["c"])
        if btc_visto <= 0:
            return
        fr_hoy: float | None = None
        if mapa_fr:
            dia_act = int(t_ms) // 86_400_000
            if dia_act != fr_dia_cache:
                fr_dia_cache = dia_act
                fr_val_cache = float(mapa_fr.get(dia_act, ivars["fr"]))
            fr_hoy = fr_val_cache
        real_neto = (_monedas(lotes) - _monedas(lotes_corto)) * float(close_px)
        mental_neto = _masa_mental_caza(caza)
        if ivars["base_margen"] == "inicial":
            m_base = float(e["aire"])
        elif ivars["base_margen"] == "vivo":
            if _monedas(lotes) > 1e-8 or _monedas(lotes_corto) > 1e-8 or _pata_igris(igris) is not None or e.get("otras_armadas"):
                m_base, _, _, _ = _libro(
                    casa, e, [], float(close_px), modo, bolsa, lotes, _pata_igris(igris), btc_visto,
                    t=int(t_ms), otras_campo="cierre", lotes_corto=lotes_corto, peaje=peaje,
                )
            else:
                m_base = float(bolsa)
        else:
            # "billetera": margen inicial + ganancias/pérdidas realizadas − comisiones (sin flotantes).
            m_base = float(bolsa)
        pnl_ig, fee_ig, _vol_ig, info_ig = igris.ver_meta(
            btc_visto,
            real_neto_usd=real_neto,
            mental_neto_usd=mental_neto,
            margen_base_usd=m_base,
            fr_actual=fr_hoy,
        )
        bolsa += pnl_ig
        if fee_ig > 1e-12:
            bolsa -= fee_ig
            comisiones_total += fee_ig
        if info_ig is not None:
            registro_vela.append(_hecho("igris", "ajuste", **info_ig))

    def _cobrar_fee(notional: float) -> float:
        nonlocal bolsa, comisiones_total
        if peaje <= 1e-12 or notional <= 1e-12:
            return 0.0
        fee = float(notional) * peaje
        bolsa -= fee
        comisiones_total += fee
        return fee

    def _actualizar_clase_iron_caza() -> None:
        # Por ahora Iron queda fijo en la clase base (normal, 0,7 %) con multi-Irons;
        # no se sobreescribe desde el Reloj para evitar que quede clavado en limpia al minuto.
        return

    def _legion_activa():
        if legion_largo is None and legion_corto is None:
            return None
        if legion_largo is not None and legion_largo.nacio and legion_largo.vivos():
            return legion_largo
        if legion_corto is not None and legion_corto.nacio and legion_corto.vivos():
            return legion_corto
        if legion_largo is not None and legion_largo.toco_mega:
            return legion_largo
        if legion_corto is not None and legion_corto.toco_mega:
            return legion_corto
        return legion_largo

    def _sincronizar_iron_orden(lado_orden: str, qty_cerrada: float, qty_abierta: float, precio: float, t_ms: int) -> None:
        if not con_iron:
            return
        if lado_orden == "LONG":
            if legion_corto is not None and qty_cerrada > 1e-12:
                legion_corto.descontar(qty_cerrada)
            if legion_largo is not None and qty_abierta > 1e-12:
                if legion_largo.cero is None or legion_largo.toco_mega or not legion_largo.vivos():
                    q0 = viaje.largo.quiebre()
                    if q0 is not None and _monedas(lotes) > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, _monedas(lotes), lado="LONG")
                        legion_largo.limpiar_si_vacio()
                        legion_largo.fijar_cero(s0 if s0 else precio)
                    else:
                        legion_largo.limpiar_si_vacio()
                        legion_largo.fijar_cero(precio)
                legion_largo.registrar_compra(qty_abierta, precio, t_ms)
        else:
            if legion_largo is not None and qty_cerrada > 1e-12:
                legion_largo.descontar(qty_cerrada)
            if legion_corto is not None and qty_abierta > 1e-12:
                if legion_corto.cero is None or legion_corto.toco_mega or not legion_corto.vivos():
                    q0 = viaje.corto.quiebre()
                    if q0 is not None and _monedas(lotes_corto) > 1e-8:
                        s0 = suelo_de_lo_abierto(q0, _monedas(lotes_corto), lado="SHORT")
                        legion_corto.limpiar_si_vacio()
                        legion_corto.fijar_cero(s0 if s0 else precio)
                    else:
                        legion_corto.limpiar_si_vacio()
                        legion_corto.fijar_cero(precio)
                legion_corto.registrar_compra(qty_abierta, precio, t_ms)

    def factor_de_ahora(precio: float) -> float:
        monedas = _monedas(lotes)
        if monedas <= 1e-8 or precio <= 0:
            return 1.0
        flotante = sum(lote[0] * (precio - lote[1]) for lote in lotes if lote[0] > 1e-8)
        return factor_de_ganancia(ganancia_fraccion(realizado_vida, flotante, monedas * precio))

    dias: list[dict] = []
    corrida = _corrida_nueva(e)
    for vela in velas:
        sellado_ahora = False
        compro = False
        engordo = False
        cerro = False
        registro: list[dict] = []
        t = int(vela["t"])
        open_px = float(vela["o"])
        low = float(vela["l"])
        high = float(vela["h"])
        close = float(vela["c"])
        if mecha is None or low < mecha:
            mecha = low
            mecha_t = t
            mecha_abierta = _monedas(lotes) > 1e-8 or _monedas(lotes_corto) > 1e-8
        vela_btc = btc.get(t) if con_igris else None
        if con_igris and vela_btc is None and e.get("cinta") != "1m":
            raise ValueError(f"La cinta de BTC no cubre un día de {e['santo']}.")
        if con_iron:
            if legion_largo is not None and legion_largo.nacio and not legion_largo.toco_mega:
                monedas_antes = _monedas(lotes)
                for hecho_i in legion_largo.ver_vela(low, high, t, open_px=open_px):
                    precio_oz = float(hecho_i["precio"])
                    cuanto = float(hecho_i["monedas"])
                    pnl, tomado = _cerrar_lotes_promedio(lotes, cuanto, precio_oz, lado="LONG")
                    fee_i = _cobrar_fee(tomado * precio_oz)
                    bolsa += pnl
                    ganado_iron += pnl - fee_i
                    realizado_vida += pnl - fee_i
                    cerrado_iron += tomado
                    toque_t = t
                    registro.append(
                        _hecho(
                            "iron",
                            "mega" if hecho_i.get("tipo") == "mega" else "tramo",
                            lado="LONG",
                            precio=precio_oz,
                            monedas=tomado,
                            pnl=pnl,
                            **({"comision": fee_i} if fee_i > 1e-12 else {}),
                        )
                    )
                    if tomado > 1e-12:
                        viaje.reducir_largo(tomado, precio_oz)
                    if con_fantasma and fantasma is None and monedas_antes > 1e-8 and _monedas(lotes) <= 1e-8:
                        fantasma = _sentar_fantasma(precio_oz, puerta_f)
                        corte_fantasma = precio_oz
                        sellado_ahora = True
                        registro.append(_hecho("fantasma", "hacha", precio=precio_oz))
            if legion_corto is not None and legion_corto.nacio and not legion_corto.toco_mega:
                monedas_antes_s = _monedas(lotes_corto)
                for hecho_i in legion_corto.ver_vela(low, high, t, open_px=open_px):
                    precio_oz = float(hecho_i["precio"])
                    cuanto = float(hecho_i["monedas"])
                    pnl, tomado = _cerrar_lotes_promedio(lotes_corto, cuanto, precio_oz, lado="SHORT")
                    fee_i = _cobrar_fee(tomado * precio_oz)
                    bolsa += pnl
                    ganado_iron += pnl - fee_i
                    realizado_vida += pnl - fee_i
                    cerrado_iron += tomado
                    toque_t = t
                    registro.append(
                        _hecho(
                            "iron",
                            "mega" if hecho_i.get("tipo") == "mega" else "tramo",
                            lado="SHORT",
                            precio=precio_oz,
                            monedas=tomado,
                            pnl=pnl,
                            **({"comision": fee_i} if fee_i > 1e-12 else {}),
                        )
                    )
                    if tomado > 1e-12:
                        viaje.reducir_corto(tomado, precio_oz)
                    if con_fantasma and fantasma is None and monedas_antes_s > 1e-8 and _monedas(lotes_corto) <= 1e-8:
                        fantasma = _sentar_fantasma(precio_oz, puerta_f)
                        corte_fantasma = precio_oz
                        sellado_ahora = True
                        registro.append(_hecho("fantasma", "hacha", precio=precio_oz))
        hay_pata_pre = _monedas(lotes) > 1e-8 or _monedas(lotes_corto) > 1e-8
        solo_corto_pre = _monedas(lotes_corto) > 1e-8 and _monedas(lotes) <= 1e-8
        marca_contra = high if solo_corto_pre else low
        if (
            con_fantasma
            and fantasma is None
            and not vacio
            and (hay_pata_pre or _pata_igris(igris) is not None)
        ):
            _aire, _herida, pre_muerto, _razon = _libro(
                casa, e, [], marca_contra, modo, bolsa, lotes, _pata_igris(igris), btc_visto,
                t=int(t), lotes_corto=lotes_corto, peaje=peaje,
            )
            if pre_muerto:
                fantasma = _sentar_fantasma(marca_contra, puerta_f)
                corte_fantasma = marca_contra
                sellado_ahora = True
                registro.append(_hecho("fantasma", "hacha", precio=marca_contra))
        if fantasma is None:
            antes_armado = bool(caza.armado)
            antes_lleno = bool(caza.lleno)
            hechos = caza.ver(low, high, close, factor_de_ahora(close))
            if _vacio_armado_en_vela(caza, antes_armado, antes_lleno, hechos):
                if not any(str(h.get("tipo") or "") == "vacio" for h in hechos):
                    lado_c = str(getattr(caza, "lado", "") or "LONG")
                    campana = (
                        float(getattr(caza, "campana_arriba", 0) or 0)
                        if lado_c == "SHORT"
                        else float(getattr(caza, "campana_abajo", 0) or getattr(caza, "campana", 0) or 0)
                    )
                    if campana > 0:
                        registro.append(
                            _hecho("caza", "vacio", precio=campana, fase="campana", lado=lado_c)
                        )
        else:
            hechos = []
        if hay_pata_pre or _pata_igris(igris) is not None or e.get("otras_armadas"):
            aire, herida, muerto, _razon = _libro(
                casa, e, [], marca_contra, modo, bolsa, lotes, _pata_igris(igris), btc_visto,
                t=int(t), lotes_corto=lotes_corto, peaje=peaje,
            )
            if peor_aire is None or aire < peor_aire:
                peor_aire = aire
                peor_herida = herida
                peor_precio = marca_contra
                peor_t = t
            if muerto and not vacio:
                vacio = True
                vacio_t = t
                borde_px = float(marca_contra)
                registro.append(_hecho("aire", "vaciado", precio=marca_contra, herida=herida))
        for hecho in hechos:
            if hecho["tipo"] in ("toma", "red"):
                if hecho["tipo"] == "red":
                    engordo = True
                else:
                    compro = True
                dolares = float(hecho["dolares"])
                precio = float(hecho["precio"])
                lado_h = str(hecho.get("lado") or "LONG").upper()
                if dolares <= 1e-8 or precio <= 0:
                    continue
                qty = dolares / precio
                lado_antes, _mon_a, prom_antes = _estado_posicion_neta(lotes, lotes_corto)
                pnl, cerrado, resto, neto_lado, neto_mon, neto_usd = _aplicar_orden_neta(
                    lotes, lotes_corto, viaje, lado_h, dolares, precio,
                    lambda ls, q, px: _cerrar_lotes_promedio(ls, q, px, lado="LONG"),
                )
                lado_desp, _mon_d, prom_desp = _estado_posicion_neta(lotes, lotes_corto)
                fee_h = _cobrar_fee(dolares)
                if abs(pnl) > 1e-12 or cerrado > 1e-12:
                    bolsa += pnl
                    realizado_caza += pnl
                extra_neto = {
                    "neto_lado": neto_lado,
                    "neto_monedas": neto_mon,
                    "neto_usd": neto_usd,
                    **_meta_accion_neta(lado_antes, prom_antes, lado_h, lado_desp, prom_desp),
                }
                if fee_h > 1e-12:
                    extra_neto["comision"] = fee_h
                if cerrado > 1e-12:
                    extra_neto["pnl"] = pnl
                    extra_neto["cerrado"] = cerrado
                    extra_neto["abierto"] = resto
                registro.append(
                    _hecho(
                        "caza",
                        hecho["tipo"],
                        precio=precio,
                        dolares=dolares,
                        monedas=qty,
                        lado=lado_h,
                        peldaño_desde=hecho.get("peldaño_desde"),
                        peldaño_hasta=hecho.get("peldaño_hasta"),
                        **extra_neto,
                    )
                )
                _sincronizar_iron_orden(lado_h, cerrado, resto, precio, t)
            elif hecho["tipo"] == "sangre" and hecho.get("cierra"):
                cerro = True
                precio = float(hecho["precio"])
                lado_h = str(hecho.get("lado") or "LONG").upper()
                if hecho.get("dolares") is not None:
                    dolares = float(hecho["dolares"])
                    if dolares <= 1e-8 or precio <= 0:
                        continue
                    qty = dolares / precio
                    lado_antes, _mon_a, prom_antes = _estado_posicion_neta(lotes, lotes_corto)
                    pnl, cerrado, resto, neto_lado, neto_mon, neto_usd = _aplicar_orden_neta(
                        lotes, lotes_corto, viaje, lado_h, dolares, precio,
                        lambda ls, q, px: _cerrar_lotes_promedio(ls, q, px, lado="LONG"),
                    )
                    lado_desp, _mon_d, prom_desp = _estado_posicion_neta(lotes, lotes_corto)
                    fee_s = _cobrar_fee(dolares)
                    if abs(pnl) > 1e-12 or cerrado > 1e-12:
                        bolsa += pnl
                        realizado_caza += pnl
                    _sincronizar_iron_orden(lado_h, cerrado, resto, precio, t)
                    meta_s = _meta_accion_neta(lado_antes, prom_antes, lado_h, lado_desp, prom_desp)
                    if fee_s > 1e-12:
                        meta_s["comision"] = fee_s
                    registro.append(
                        _hecho(
                            "caza",
                            "sangre",
                            precio=precio,
                            dolares=dolares,
                            monedas=qty,
                            pnl=pnl,
                            cerrado=cerrado,
                            abierto=resto,
                            cierra=True,
                            distancia=hecho.get("distancia"),
                            lado=lado_h,
                            peldaño_desde=hecho.get("peldaño_desde"),
                            peldaño_hasta=hecho.get("peldaño_hasta"),
                            neto_lado=neto_lado,
                            neto_monedas=neto_mon,
                            neto_usd=neto_usd,
                            **meta_s,
                        )
                    )
                else:
                    if lado_h == "SHORT":
                        pnl, tomado = _vaciar_lotes_corto(lotes_corto, precio)
                        if tomado > 1e-12:
                            _cobrar_fee(tomado * precio)
                            bolsa += pnl
                            realizado_caza += pnl
                            viaje.reducir_corto(tomado, precio)
                        if legion_corto is not None:
                            legion_corto.limpiar_si_vacio()
                    else:
                        pnl, tomado = _vaciar_lotes(lotes, precio)
                        if tomado > 1e-12:
                            _cobrar_fee(tomado * precio)
                            bolsa += pnl
                            realizado_caza += pnl
                            viaje.reducir_largo(tomado, precio)
                        if legion_largo is not None:
                            legion_largo.limpiar_si_vacio()
                    registro.append(
                        _hecho(
                            "caza",
                            "sangre",
                            precio=precio,
                            monedas=tomado,
                            pnl=pnl,
                            cierra=True,
                            distancia=hecho.get("distancia"),
                            lado=lado_h,
                        )
                    )
            elif hecho["tipo"] == "sangre":
                registro.append(
                    _hecho(
                        "caza",
                        "sangre",
                        fase="arma",
                        precio=hecho.get("precio"),
                        distancia=hecho.get("distancia"),
                        lado=hecho.get("lado"),
                    )
                )
            elif hecho["tipo"] == "red_arma":
                registro.append(
                    _hecho(
                        "caza",
                        "red_arma",
                        precio=hecho.get("precio"),
                        distancia=hecho.get("distancia"),
                        lado=hecho.get("lado"),
                        numero=hecho.get("numero"),
                        peldaño_desde=hecho.get("peldaño_desde"),
                        peldaño_hasta=hecho.get("peldaño_hasta"),
                    )
                )
            elif hecho["tipo"] == "red_mental":
                registro.append(
                    _hecho(
                        "caza",
                        "red_mental",
                        precio=hecho.get("precio"),
                        peldaño=hecho.get("peldaño"),
                        peldaño_desde=hecho.get("peldaño_desde"),
                        pasos=hecho.get("pasos"),
                        cero_abs=hecho.get("cero_abs"),
                        paso_pct=hecho.get("paso_pct"),
                        lado=hecho.get("lado"),
                    )
                )
            elif hecho["tipo"] == "vacio":
                registro.append(
                    _hecho(
                        "caza",
                        "vacio",
                        precio=hecho.get("precio"),
                        fase=hecho.get("fase") or "arma",
                        lado=hecho.get("lado"),
                        campana_abajo=hecho.get("campana_abajo"),
                        campana_arriba=hecho.get("campana_arriba"),
                    )
                )
        if con_fantasma and fantasma is not None:
            antes_lado = lado_fantasma
            fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                fantasma, [close] if sellado_ahora else [low, close],
                lado_fantasma, cero_fantasma,
            )
            if lado_fantasma and lado_fantasma != antes_lado:
                registro.append(_hecho("fantasma", "respiro", lado=lado_fantasma, cero=cero_fantasma))
            if fantasma is not None and fantasma.lado == "LONG" and not vacio:
                registro.append(_hecho("fantasma", "renace", cero=fantasma.cero))
                caza = _renacer_caza(caza, fantasma.cero)
                fantasma = None
        q = viaje.largo.quiebre()
        suelo = None
        if q is not None and _monedas(lotes) > 1e-8:
            suelo = suelo_de_lo_abierto(q, _monedas(lotes))
            if con_reloj:
                if any(h["tipo"] == "toma" for h in hechos) or (
                    reloj is not None and reloj.lado != "LONG"
                ):
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho = _paso_reloj(reloj, lotes, low, close, q, suelo, sala)
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                _actualizar_clase_iron_caza()
                fee_rl = _cobrar_fee(float(hecho.get("dolares") or 0))
                bolsa += hecho["pnl"]
                realizado_beru += hecho["pnl"]
                realizado_vida += hecho["pnl"] - fee_rl
                sueltas += hecho["monedas"]
                if hecho["monedas"] > 1e-12:
                    registro.append(
                        _hecho(
                            "reloj",
                            "suelta",
                            monedas=hecho["monedas"],
                            pnl=hecho["pnl"],
                            clase=reloj_sello or reloj_ahora,
                            **({"comision": fee_rl} if fee_rl > 1e-12 else {}),
                        )
                    )
                if hecho["monedas"] > 1e-12 and hecho["dolares"] > 0:
                    viaje.reducir_largo(hecho["monedas"], hecho["dolares"] / hecho["monedas"])
                    if legion_largo is not None:
                        legion_largo.descontar(hecho["monedas"])
                if _monedas(lotes) <= 1e-8:
                    reloj = None
            elif perfil in ("normal", "dificil") and close > q and suelo is not None:
                hecho = soltar_en_recta(perfil, q, suelo, lotes, close)
                fee_b = _cobrar_fee(float(hecho.get("dolares") or 0))
                bolsa += hecho["pnl"]
                realizado_beru += hecho["pnl"]
                realizado_vida += hecho["pnl"] - fee_b
                sueltas += hecho["monedas"]
                if hecho["monedas"] > 1e-12:
                    registro.append(
                        _hecho(
                            "beru",
                            "suelta",
                            monedas=hecho["monedas"],
                            pnl=hecho["pnl"],
                            clase=perfil,
                            **({"comision": fee_b} if fee_b > 1e-12 else {}),
                        )
                    )
                if hecho["monedas"] > 1e-12 and hecho["dolares"] > 0:
                    viaje.reducir_largo(hecho["monedas"], hecho["dolares"] / hecho["monedas"])
                    if legion_largo is not None:
                        legion_largo.descontar(hecho["monedas"])
        if con_reloj and _monedas(lotes) <= 1e-8 and _monedas(lotes_corto) > 1e-8:
            qc = viaje.corto.quiebre()
            if qc is not None:
                suelo_c = suelo_de_lo_abierto(qc, _monedas(lotes_corto), lado="SHORT")
                if any(h["tipo"] in ("toma", "red", "sangre") and h.get("dolares") for h in hechos) or (
                    reloj is not None and reloj.lado != "SHORT"
                ):
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho = _paso_reloj(reloj, lotes_corto, high, close, qc, suelo_c, sala, lado="SHORT")
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                _actualizar_clase_iron_caza()
                fee_rs = _cobrar_fee(float(hecho.get("dolares") or 0))
                bolsa += hecho["pnl"]
                realizado_beru += hecho["pnl"]
                sueltas += hecho["monedas"]
                if hecho["monedas"] > 1e-12:
                    registro.append(
                        _hecho(
                            "reloj",
                            "suelta",
                            lado="SHORT",
                            monedas=hecho["monedas"],
                            pnl=hecho["pnl"],
                            clase=reloj_sello or reloj_ahora,
                            **({"comision": fee_rs} if fee_rs > 1e-12 else {}),
                        )
                    )
                if hecho["monedas"] > 1e-12 and hecho["dolares"] > 0:
                    viaje.reducir_corto(hecho["monedas"], hecho["dolares"] / hecho["monedas"])
                    if legion_corto is not None:
                        legion_corto.descontar(hecho["monedas"])
        _actualizar_clase_iron_caza()
        if _monedas(lotes) <= 1e-8 and legion_largo is not None and not legion_largo.toco_mega:
            legion_largo.limpiar_si_vacio()
        if _monedas(lotes_corto) <= 1e-8 and legion_corto is not None and not legion_corto.toco_mega:
            legion_corto.limpiar_si_vacio()
        if _monedas(lotes) <= 1e-8 and _monedas(lotes_corto) <= 1e-8:
            realizado_vida = 0.0
            reloj = None
            reloj_sello = None
            reloj_ahora = None
        if con_igris and vela_btc is not None and igris is not None and corrida is None:
            registro.append(
                _hecho(
                    "igris",
                    "cierre_btc",
                    precio=float(vela_btc["c"]),
                    dolares=float(getattr(igris, "cara", 0) or 0),
                    lado=getattr(igris, "lado", None),
                )
            )
        cerrar_dia(vela_btc, close, int(t), registro)
        marcas = []
        if compro:
            marcas.append("compra")
        if engordo:
            marcas.append("red")
        if cerro:
            marcas.append("sangre")
        if toque_t == t:
            marcas.append("iron")
        if vacio and vacio_t == t:
            marcas.append("vacio")
        if any(h["quien"] == "beru" or h["quien"] == "reloj" for h in registro):
            if "suelta" not in marcas:
                marcas.append("suelta")
        monedas_ahora = _monedas(lotes)
        monedas_corto = _monedas(lotes_corto)
        herida_dia = 0.0
        if monedas_ahora > 1e-8 or monedas_corto > 1e-8 or _pata_igris(igris) is not None or e.get("otras_armadas"):
            aire_dia, herida_dia, muerto_dia, _ = _libro(
                casa, e, [], close, modo, bolsa, lotes, _pata_igris(igris), btc_visto,
                t=int(t), otras_campo="cierre", lotes_corto=lotes_corto, peaje=peaje,
            )
            if peor_aire is None or aire_dia < peor_aire:
                peor_aire = aire_dia
                peor_herida = herida_dia
                peor_precio = close
                peor_t = t
            if muerto_dia and not vacio:
                vacio = True
                vacio_t = t
                borde_px = float(close)
                registro.append(_hecho("aire", "vaciado", precio=close, herida=herida_dia))
                if "vacio" not in marcas:
                    marcas.append("vacio")
        else:
            aire_dia = bolsa
            if peor_aire is not None and aire_dia < peor_aire:
                peor_aire = aire_dia
                peor_herida = 0.0
                peor_precio = close
                peor_t = t
        monedas_netas = monedas_ahora - monedas_corto
        if monedas_ahora > 1e-8:
            q_ahora = viaje.largo.quiebre()
            prom_ahora = _costo(lotes) / monedas_ahora
            suelo_ahora = suelo_de_lo_abierto(q_ahora, monedas_ahora, lado="LONG") if q_ahora is not None else None
        elif monedas_corto > 1e-8:
            q_ahora = viaje.corto.quiebre()
            prom_ahora = _costo(lotes_corto) / monedas_corto
            suelo_ahora = suelo_de_lo_abierto(q_ahora, monedas_corto, lado="SHORT") if q_ahora is not None else None
        else:
            q_ahora = None
            prom_ahora = None
            suelo_ahora = None
        foto = _armar_foto(
            aire=aire_dia,
            herida=herida_dia,
            monedas=monedas_netas,
            vacio=bool(vacio and vacio_t == t),
            caza=caza,
            perfil=perfil,
            con_reloj=con_reloj,
            quiebre=q_ahora,
            suelo=suelo_ahora,
            promedio=prom_ahora,
            reloj_sello=reloj_sello,
            reloj_ahora=reloj_ahora,
            legion=_legion_activa(),
            igris=igris,
            precio_btc=float(vela_btc["c"]) if vela_btc else btc_visto,
            fantasma=fantasma,
            lado_fantasma=lado_fantasma,
            cero_fantasma=cero_fantasma,
            corte_fantasma=corte_fantasma,
            oye_caza=fantasma is None,
            borde=borde_px,
            cuenta_vacia=bool(vacio),
            caja=bolsa,
            realizado=bolsa - float(e["aire"]),
            comisiones=comisiones_total,
        )
        if corrida is not None:
            corrida.anotar(vela, foto, registro, vela_btc)
        else:
            dias.append(_dia_dibujo(vela, aire_dia, marcas, hechos=registro, btc=vela_btc, foto=foto))
        if abs(viaje.largo.cantidad - monedas_ahora) > 1e-4 or abs(viaje.corto.cantidad - monedas_corto) > 1e-4:
            raise ValueError("El viaje y la bolsa de monedas no coinciden.")
    ultimo = velas[-1]
    queda_l = _monedas(lotes)
    queda_s = _monedas(lotes_corto)
    queda = queda_l - queda_s
    aire_cierre, herida_cierre, muerto_cierre, razon_cierre = _libro(
        casa, e, [], float(ultimo["c"]), modo, bolsa, lotes, _pata_igris(igris), btc_visto,
        t=int(ultimo["t"]), otras_campo="cierre", lotes_corto=lotes_corto, peaje=peaje,
    )
    if peor_aire is None:
        peor_aire = aire_cierre
        peor_herida = herida_cierre
        peor_precio = float(ultimo["c"])
        peor_t = int(ultimo["t"])
    if muerto_cierre and not vacio:
        vacio = True
        vacio_t = int(ultimo["t"])
        borde_px = float(ultimo["c"])
    if queda_l > 1e-8:
        q_fin = viaje.largo.quiebre()
        promedio = _costo(lotes) / queda_l
    elif queda_s > 1e-8:
        q_fin = viaje.corto.quiebre()
        promedio = _costo(lotes_corto) / queda_s
    else:
        q_fin = None
        promedio = None
    nota_iron = ""
    legion_fin = _legion_activa()
    megas_total = (
        (legion_largo.megas_tocados if legion_largo is not None else 0)
        + (legion_corto.megas_tocados if legion_corto is not None else 0)
    )
    toques_total = (
        (legion_largo.toques if legion_largo is not None else 0)
        + (legion_corto.toques if legion_corto is not None else 0)
    )
    if con_iron:
        nota_iron = _nota_iron_legion(
            legion_fin, diales, perfil, toque_t, cerrado_iron, ganado_iron, queda_l,
            realizado_beru + realizado_caza, float(ultimo["c"]), lotes, cuando, caza=True,
        )
    frase, valor = ("", "")
    if con_reloj:
        frase, valor = _frase_reloj(visto_sello, visto_ahora, sueltas, con_fantasma)
    frase_fantasma, valor_fantasma = ("", "")
    if con_fantasma:
        frase_fantasma, valor_fantasma = _frase_fantasma(corte_fantasma, lado_fantasma, cero_fantasma)
    salida = _texto_caza(
        casa, cinta, perfil, caza, peor_aire, peor_herida, peor_precio, peor_t,
        vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado_beru, realizado_caza,
        queda, q_fin, promedio, viaje.largo.masa_negociada, mecha, mecha_t, mecha_abierta, cuando, nota_iron,
        _linea_iron_legion(legion_fin, cerrado_iron, toques=toques_total, megas=megas_total) if con_iron else None,
        _nota_igris(igris, casa, _quiere_igris(pedido), meta_fr=meta_fr),
        _linea_igris(igris, meta_fr=meta_fr) if con_igris else None,
        frase,
        valor,
        frase_fantasma,
        valor_fantasma,
        _dibujo_final(dias, corrida),
        santo=e["santo"],
        otras_armadas=e.get("otras_armadas") or [],
        herida_cierre=herida_cierre,
        realizado_total=bolsa - float(e["aire"]),
        comisiones_total=comisiones_total,
    )
    salida["liquidacion"] = _info_liquidacion(vacio, vacio_t, borde_px, wake, cuando)
    return salida


def _info_liquidacion(vacio: bool, vacio_t, borde_px, wake: float, cuando) -> dict:
    w = float(wake or 0.0)
    if not vacio:
        return {"liquidado": False, "precio_inicio": _r(w, 4) if w > 0 else None}
    px = float(borde_px) if borde_px is not None else None
    pct = ((px - w) / w * 100.0) if (px is not None and w > 1e-12) else None
    return {
        "liquidado": True,
        "precio": _r(px, 4) if px is not None else None,
        "t": int(vacio_t) if vacio_t is not None else None,
        "fecha": cuando(vacio_t) if vacio_t is not None else "",
        "precio_inicio": _r(w, 4) if w > 0 else None,
        "pct_desde_inicio": _r(pct, 2) if pct is not None else None,
    }


def _vaciar_lotes(lotes: list[list[float]], precio: float) -> tuple[float, float]:
    """Cierra lo que queda del largo, a un solo precio."""
    if precio <= 0:
        return 0.0, 0.0
    pnl = 0.0
    tomado = 0.0
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        pnl += (precio - lote[1]) * lote[0]
        tomado += lote[0]
        lote[0] = 0.0
        if len(lote) > 2:
            lote[2] = 0.0
    return pnl, tomado


def _cerrar_lotes_promedio(
    lotes: list[list[float]], cuanto: float, precio: float, lado: str = "LONG"
) -> tuple[float, float]:
    """Cierra monedas al precio promedio ponderado (como Bybit/OKX/MEXC en modo neto).

    El PnL realizado se calcula contra el promedio de entrada de la posición abierta,
    y las monedas que quedan abiertas conservan exactamente ese mismo promedio.
    """
    total = _monedas(lotes)
    px = float(precio or 0)
    tomar = min(float(cuanto or 0), total)
    if tomar <= 1e-12 or px <= 0:
        return 0.0, 0.0
    prom = _costo(lotes) / total
    short = str(lado or "").upper() == "SHORT"
    pnl = ((prom - px) if short else (px - prom)) * tomar
    queda_frac = max(0.0, (total - tomar) / total)
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        if queda_frac <= 1e-12:
            lote[0] = 0.0
            if len(lote) > 2:
                lote[2] = 0.0
        else:
            lote[0] *= queda_frac
            if len(lote) > 2:
                lote[2] *= queda_frac
    return pnl, tomar


def _estado_posicion_neta(
    lotes: list[list[float]], lotes_corto: list[list[float]]
) -> tuple[str, float, float | None]:
    ml = _monedas(lotes)
    ms = _monedas(lotes_corto)
    if ml > 1e-8:
        return "LONG", ml, _costo(lotes) / ml
    if ms > 1e-8:
        return "SHORT", ms, _costo(lotes_corto) / ms
    return "PLANO", 0.0, None


def _meta_accion_neta(
    lado_antes: str,
    prom_antes: float | None,
    lado_orden: str,
    lado_despues: str,
    prom_despues: float | None,
) -> dict:
    if lado_antes == "PLANO":
        accion = "abre"
    elif lado_antes == lado_orden:
        accion = "suma"
    elif lado_despues == "PLANO":
        accion = "cierra"
    elif lado_despues == lado_antes:
        accion = "reduce"
    else:
        accion = "voltea"
    return {
        "accion": accion,
        "lado_antes": lado_antes,
        "prom_antes": prom_antes,
        "prom_despues": prom_despues,
    }


def _cerrar_lotes_corto_por_monedas(
    lotes: list[list[float]], cuanto: float, precio: float
) -> tuple[float, float]:
    """Cierra monedas del corto al precio promedio ponderado. Gana si el precio baja."""
    return _cerrar_lotes_promedio(lotes, cuanto, precio, lado="SHORT")


def _aplicar_orden_neta(
    lotes: list[list[float]],
    lotes_corto: list[list[float]],
    viaje,
    lado_orden: str,
    dolares: float,
    precio: float,
    cerrar_largo_fn,
) -> tuple[float, float, float, str, float, float]:
    """Aplica una orden en modo neto (una sola pata): primero descuenta lo contrario."""
    qty = float(dolares) / float(precio)
    if lado_orden == "LONG":
        pnl, cerrado = _cerrar_lotes_corto_por_monedas(lotes_corto, qty, precio)
        if cerrado > 1e-12:
            viaje.reducir_corto(cerrado, precio)
        resto = max(0.0, qty - cerrado)
        if resto > 1e-12:
            lotes.append([resto, precio])
            viaje.abrir_largo(resto, precio)
    else:
        pnl, cerrado = cerrar_largo_fn(lotes, qty, precio)
        if cerrado > 1e-12:
            viaje.reducir_largo(cerrado, precio)
        resto = max(0.0, qty - cerrado)
        if resto > 1e-12:
            lotes_corto.append([resto, precio])
            viaje.abrir_corto(resto, precio)
    ml = _monedas(lotes)
    ms = _monedas(lotes_corto)
    if ml > 1e-8:
        return pnl, cerrado, resto, "LONG", ml, ml * precio
    if ms > 1e-8:
        return pnl, cerrado, resto, "SHORT", ms, ms * precio
    return pnl, cerrado, resto, "PLANO", 0.0, 0.0


def _vaciar_lotes_corto(lotes: list[list[float]], precio: float) -> tuple[float, float]:
    """Cierra lo que queda del corto. Gana si el precio baja."""
    if precio <= 0:
        return 0.0, 0.0
    pnl = 0.0
    tomado = 0.0
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        pnl += (lote[1] - precio) * lote[0]
        tomado += lote[0]
        lote[0] = 0.0
        if len(lote) > 2:
            lote[2] = 0.0
    return pnl, tomado


def _pata_igris(igris):
    if igris is None or igris.lado is None or igris.cara <= 1e-8:
        return None
    return (igris.lado, igris.cara, igris.entrada)


def _nota_igris(igris, casa: str, pedido: bool, *, meta_fr: dict | None = None) -> str:
    if casa == "mexc" and pedido:
        return "En MEXC el inverso no bebe del mismo aire que el lineal, así que Igris no se mezcla."
    if igris is None:
        return ""
    if getattr(igris, "modo_meta", False):
        if igris.lado is None or igris.cara <= 1e-8:
            puesto = "al cierre no tiene inverso abierto"
        elif igris.lado == "short":
            puesto = f"al cierre está corto {_num(igris.cara, 3)} dólares del inverso"
        else:
            puesto = f"al cierre está largo {_num(igris.cara, 3)} dólares del inverso"
        if igris.realizado > 1e-9:
            dejado = f"Dejó una ganancia de {_num(igris.realizado, 3)}"
        elif igris.realizado < -1e-9:
            dejado = f"Dejó una herida de {_num(-igris.realizado, 3)}"
        else:
            dejado = "Todavía no ha cerrado inverso"
        ola_txt = (
            f"La ola está cortada (pico {_num(igris.ola_pico, 3)} $, {igris.ola_desengordes} desengorde(s))."
            if igris.ola_cortada
            else (
                f"La ola sigue abierta ({igris.ola_desengordes} desengorde(s) en el tramo)."
                if igris.usar_ola
                else "La ola está apagada."
            )
        )
        mental_txt = "real + masa mental" if igris.usar_mental else "solo posición real"
        base_lbl = {
            "billetera": "billetera (inicial + realizado)",
            "inicial": "margen inicial",
            "vivo": "margen vivo (con flotantes)",
        }.get(igris.base_margen, igris.base_margen)
        if meta_fr and meta_fr.get("ok"):
            fr_desc = (
                f"FR dinámico marea/BTC ({meta_fr.get('alts_usadas', 0)} alts, "
                f"ventana {meta_fr.get('ventana', 30)} d, "
                f"rango {_num(meta_fr.get('fr_min', 1.0), 2)}–{_num(meta_fr.get('fr_max', 1.8), 2)}"
                + (f", desc. −{_num(meta_fr.get('descuento', 0.0), 2)}" if float(meta_fr.get("descuento") or 0) > 1e-9 else "")
                + f", al cierre {_num(igris.fr, 2)})"
            )
        else:
            fr_desc = f"FR {_num(igris.fr, 2)}"
        return (
            f"Igris, inverso de BTC, en modo escalones ({mental_txt}, base {base_lbl}, "
            f"{fr_desc}, paso {_num(igris.paso * 100, 2)} %). "
            f"Sonó {igris.pasos} veces y {puesto}. {dejado} (comisiones {_num(igris.comisiones, 4)} $). "
            f"Escalón al cierre: {igris.escalon} ({_num(igris.pct_escalon * 100, 0)} % del FR, "
            f"razón {_num(igris.razon * 100, 1)} %). {ola_txt} Beru no se apaga."
        )
    if igris.pasos <= 0:
        return "Igris esperó el paso de BTC y no sonó. No siguió a LTC. Beru no se apaga."
    if igris.lado is None or igris.cara <= 1e-8:
        puesto = "al cierre no tiene inverso abierto"
    elif igris.lado == "short":
        puesto = f"al cierre está corto {_num(igris.cara)} dólares del inverso"
    else:
        puesto = f"al cierre está largo {_num(igris.cara)} dólares del inverso"
    if igris.realizado > 1e-9:
        dejado = f"Dejó una ganancia de {_num(igris.realizado)}"
    elif igris.realizado < -1e-9:
        dejado = f"Dejó una herida de {_num(-igris.realizado)}"
    else:
        dejado = "Todavía no ha cerrado inverso"
    return (
        f"Igris, inverso de BTC, esperó su paso de uno por ciento. Sonó {igris.pasos} veces y {puesto}. "
        f"{dejado}. En cada paso movió solo lo que había cambiado de mano desde el anterior, y un salto no lo multiplicó. "
        f"La moneda del inverso no se vendió. Beru no se apaga."
    )


def _linea_igris(igris, *, meta_fr: dict | None = None) -> list[dict]:
    if igris is None or igris.lado is None or igris.cara <= 1e-8:
        lado = "plano"
        cara = "cero"
    else:
        lado = "corto" if igris.lado == "short" else "largo"
        cara = _num(igris.cara, 3) if getattr(igris, "modo_meta", False) else _num(igris.cara)
    out = [
        {"nombre": "Igris", "valor": lado},
        {"nombre": "Cara", "valor": cara},
    ]
    if getattr(igris, "modo_meta", False):
        out.append({"nombre": "Escalón", "valor": f"{igris.escalon} ({_num(igris.pct_escalon * 100, 0)} %)"})
        etq_fr = f"{_num(igris.fr, 2)} (marea)" if (meta_fr and meta_fr.get("ok")) else _num(igris.fr, 2)
        out.append({"nombre": "FR", "valor": etq_fr})
    return out


def _linea_iron(hierro, cerrado: float) -> list[dict]:
    if hierro is None or not hierro.nacido:
        estado = "no nació"
    elif hierro.tocada:
        estado = "tocó"
    else:
        estado = "nació"
    return [
        {"nombre": "Iron", "valor": estado},
        {"nombre": "Cerró", "valor": _num(cerrado) if cerrado > 1e-8 else "cero"},
    ]


def _linea_iron_legion(
    legion,
    cerrado: float,
    *,
    toques: int | None = None,
    megas: int | None = None,
) -> list[dict]:
    n_megas = int(megas) if megas is not None else (1 if (legion is not None and legion.toco_mega) else 0)
    n_toques = int(toques) if toques is not None else (int(getattr(legion, "toques", 0)) if legion is not None else 0)
    if n_megas > 0:
        estado = f"mega ({n_megas})" if n_megas > 1 else "mega"
    elif cerrado > 1e-8 or n_toques > 0:
        estado = f"tocó ({n_toques})" if n_toques > 1 else "tocó"
    elif legion is None or not legion.nacio:
        estado = "no nació"
    else:
        estado = "nació"
    vivos = len(legion.vivos()) if legion is not None else 0
    mega = "—"
    if legion is not None and legion.mega_oz is not None:
        base = getattr(legion, "mega_base", None)
        arm = " · armado" if getattr(legion, "mega_armado", False) else ""
        mega = f"{_num(base)} (act. {_num(legion.mega_oz)}){arm}" if base is not None else _num(legion.mega_oz)
    return [
        {"nombre": "Iron", "valor": estado},
        {"nombre": "Tramos", "valor": str(vivos)},
        {"nombre": "Mega", "valor": mega},
        {"nombre": "Cerró", "valor": _num(cerrado) if cerrado > 1e-8 else "cero"},
    ]


def _monedas(lotes: list[list[float]]) -> float:
    return sum(lote[0] for lote in lotes if lote[0] > 1e-8)


def _costo(lotes: list[list[float]]) -> float:
    return sum(lote[0] * lote[1] for lote in lotes if lote[0] > 1e-8)


def _nota_iron(hierro, clase, perfil, nacio_t, toque_t, cerrado, ganado, queda, realizado_beru, cierre, lotes, cuando, caza: bool = False) -> str:
    """Compat del guardián único (ya no camina la racha)."""
    del hierro, clase, perfil, nacio_t, toque_t, cerrado, ganado, queda, realizado_beru, cierre, lotes, cuando, caza
    return "Iron no camina en esta cinta."


def _nota_iron_legion(
    legion,
    diales: dict,
    perfil: str,
    toque_t,
    cerrado: float,
    ganado: float,
    queda: float,
    realizado_beru: float,
    cierre: float,
    lotes: list,
    cuando,
    caza: bool = False,
) -> str:
    from casa.iron import campo_de_ganancia, ganancia_fraccion

    tramo_pct = float(diales.get("iron_tramo") or 0.10) * 100.0
    es_unico = str(diales.get("iron_modo") or "legion") == "unico"
    modo_txt = "guardián único" if es_unico else f"legión por tramos de {_num(tramo_pct)} %"
    if (legion is None or not legion.nacio) and cerrado <= 1e-8:
        return (
            f"Iron caminó como {modo_txt} y no nació: "
            f"Beru no metió órdenes bajo la legión. Beru no se apaga."
        )
    cuando_nacio = cuando(legion.nacio_t) if (legion is not None and legion.nacio_t is not None) else "la cinta"
    vivos = legion.vivos() if legion is not None else []
    n_vivos = len(vivos)
    mega_txt = "sin Mega"
    if legion is not None and legion.mega_oz is not None:
        base_m = getattr(legion, "mega_base", None)
        arm_m = " (armado)" if getattr(legion, "mega_armado", False) else ""
        mega_txt = (
            f"Mega en {_num(base_m)} (activador {_num(legion.mega_oz)}){arm_m}"
            if base_m is not None
            else f"Mega en {_num(legion.mega_oz)}"
        )
    if legion is not None and legion.toco_mega:
        cuando_toque = cuando(toque_t) if toque_t is not None else "después"
        if ganado < -1e-9:
            cierre_txt = (
                f"El {cuando_toque} tocó el Mega Iron y descargó toda la posición: "
                f"dejó una herida de {_num(-ganado)}."
            )
        else:
            cierre_txt = (
                f"El {cuando_toque} tocó el Mega Iron y descargó toda la posición: "
                f"dejó una ganancia de {_num(ganado)}."
            )
    elif cerrado > 1e-8:
        cuando_toque = cuando(toque_t) if toque_t is not None else "después"
        if ganado < -1e-9:
            cierre_txt = (
                f"El {cuando_toque} tocó tramo(s) de masacre y liberó {_num(cerrado)} monedas: "
                f"herida de {_num(-ganado)}. Lo de otros tramos se quedó. {mega_txt}."
            )
        else:
            cierre_txt = (
                f"El {cuando_toque} tocó tramo(s) de masacre y liberó {_num(cerrado)} monedas: "
                f"ganancia de {_num(ganado)}. Lo de otros tramos se quedó. {mega_txt}."
            )
    else:
        cierre_txt = f"La cinta acabó sin tocar Oz de tramo ni Mega. Quedan {n_vivos} tramos vivos. {mega_txt}."
    campo_txt = ""
    if queda > 1e-8 and cierre > 0:
        flotante = sum(lote[0] * (cierre - lote[1]) for lote in lotes if lote[0] > 1e-8)
        valor = queda * cierre
        campo = campo_de_ganancia(ganancia_fraccion(realizado_beru + ganado, flotante, valor))
        if caza:
            campo_txt = (
                f" Sobre lo que todavía está, el campo es {campo}. "
                f"Ese campo multiplica el dólar del engorde. La escalera no camina."
            )
        else:
            campo_txt = (
                f" Sobre lo que todavía está, el campo es {campo}. "
                f"La escalera no cambia de paso: la caza no está."
            )
    else:
        campo_txt = " El libro vacío no tiene campo: el campo se pide sobre lo que todavía está."
    perfil_txt = ""
    if not perfil:
        perfil_txt = " Sin perfil de Beru, la legión igual camina por tramos."
    clase_txt = ""
    if legion is not None:
        nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil"}
        clase_txt = f" Activador {nombres.get(legion.clase, legion.clase)} (+{_num(legion.gap * 100)} % sobre el 1 % de masa)."
    return (
        f"Iron, {modo_txt}, nació el {cuando_nacio}. "
        f"Cada Oz se arma en 1 % + activador y dispara al volver al 1 %.{clase_txt} "
        f"{cierre_txt} Beru no se apaga.{campo_txt}{perfil_txt}"
    )


def _sentar_fantasma(corte: float, puerta: float | None = None):
    from casa.fantasma import PUERTA, Fantasma

    hueco = PUERTA if puerta is None else float(puerta)
    return Fantasma(float(corte), hueco)


def _oir_fantasma(fantasma, precios: list[float], lado: str, cero):
    from casa.fantasma import oir

    if fantasma is None:
        return fantasma, lado, cero
    oir(fantasma, precios)
    if fantasma.despierto():
        return fantasma, fantasma.lado, fantasma.cero
    return fantasma, lado, cero


def _renacer_caza(viejo, cero: float):
    from casa.caza import Cazador

    diales = viejo.mismos_diales() if hasattr(viejo, "mismos_diales") else {}
    nuevo = Cazador(float(cero), **diales)
    nuevo.compras = viejo.compras
    nuevo.ventas = viejo.ventas
    nuevo.matadas = viejo.matadas
    nuevo.uso_campo = viejo.uso_campo
    nuevo.ultima = viejo.ultima
    return nuevo


def _frase_fantasma(corte, lado: str, cero) -> tuple[str, str]:
    if corte is None:
        return (
            "El hacha no vació las manos. El fantasma esperó: después del corte no se abre "
            "el otro lado en el mismo golpe, y el cero nuevo espera una puerta entera desde la punta.",
            "esperó",
        )
    if lado == "LONG" and cero:
        return (
            f"El hacha cortó en {_num(corte)}. El respiro desde la punta alta compró largo, "
            f"y el cero nuevo es {_num(cero)}. El otro lado no se abrió en el golpe del corte.",
            "largo",
        )
    if lado == "SHORT":
        return (
            f"El hacha cortó en {_num(corte)}. El respiro pedía corto. Este santo no abre el otro lado.",
            "corto",
        )
    return (
        f"El hacha cortó en {_num(corte)}. La punta no respiró una puerta entera. "
        "El fantasma no despertó, y en ese silencio no se abrió el otro lado.",
        "calla",
    )


def _paso_reloj(
    reloj, lotes, extremo_contra, close, oz, meta, sala: str = "verde", lado: str = "LONG"
):
    """El reloj nace en el cero de ahora. Mira el extremo contrario (low en L, high en S) y el cierre."""
    from casa.reloj import Reloj, caminar

    vacio = {"pnl": 0.0, "monedas": 0.0, "dolares": 0.0}
    if _monedas(lotes) <= 1e-8:
        return None, vacio
    short = str(lado or "").upper() == "SHORT"
    if oz is None or meta is None or close <= 0:
        return reloj, vacio
    if (meta >= oz) if short else (meta <= oz):
        return reloj, vacio
    nacio = reloj is None or reloj.lado != ("SHORT" if short else "LONG")
    if nacio:
        if (close >= oz) if short else (close <= oz):
            return None, vacio
        color = str(sala or "verde").strip().lower() or "verde"
        reloj = Reloj(color, "SHORT" if short else "LONG", float(oz), float(meta))
    precios = [close] if nacio else [extremo_contra, close]
    return reloj, caminar(reloj, lotes, precios)


def _mirar_reloj(reloj, sello, ahora, visto_sello, visto_ahora):
    if reloj is None:
        return sello, ahora, visto_sello, visto_ahora
    nuevo_sello = reloj.clase_sellada()
    nuevo_ahora = reloj.subida.ahora()
    if nuevo_sello:
        sello = nuevo_sello
        visto_sello = nuevo_sello
    if nuevo_ahora:
        ahora = nuevo_ahora
        visto_ahora = nuevo_ahora
    return sello, ahora, visto_sello, visto_ahora


def _clase_para_iron(con_reloj: bool, clase_pantalla: str, sello, ahora) -> str | None:
    if not con_reloj:
        return clase_pantalla
    clase = sello or ahora
    if clase in ("limpia", "normal", "dificil"):
        return clase
    return None


def _frase_reloj(sello, ahora, sueltas: float, con_fantasma: bool = False) -> tuple[str, str]:
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil"}
    vista = nombres.get(sello or ahora or "", "")
    if sello == "limpia":
        estado = (
            "Se selló limpia: el cierre del día ya iba por delante del suelo, en un solo paso. "
            "En esa recta Beru no suelta, y lo de después no la cambia."
        )
    elif sello:
        estado = f"Se selló {nombres.get(sello, sello)} al tocar el suelo, y lo de después no la cambia."
    elif vista:
        estado = f"La clase que el camino ya muestra es {vista}. Todavía no se sella: el suelo no se ha tocado."
    else:
        estado = "El camino todavía no mostró clase."
    if sueltas > 1e-8:
        solto = f"Soltó {_num(sueltas)} monedas en el camino, no de un golpe al llegar."
    elif sello == "limpia":
        solto = "No soltó. En la limpia Beru calla."
    else:
        solto = "No soltó: el precio no caminó por encima del cero."
    frase = (
        "El reloj mira el mínimo y después el cierre. La mecha de arriba no entra. "
        f"{estado} {solto} "
        "El botón de la clase espera: manda el camino. "
        "Si el giro difícil cae pasada la mitad, esa mitad queda en silencio."
        + ("" if con_fantasma else " El fantasma todavía no.")
    )
    valor = nombres.get(sello or ahora or "", "mira")
    return frase, valor


def _texto_beru(
    casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
    vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado,     queda, cuando,
    nota_iron: str = "",
    lineas_iron: list[dict] | None = None,
    nota_igris: str = "",
    lineas_igris: list[dict] | None = None,
    reloj_txt: str = "",
    reloj_valor: str = "",
    fantasma_txt: str = "",
    fantasma_valor: str = "",
    dibujo: dict | None = None,
) -> dict:
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nota = f" {nota_igris}" if nota_igris else ""
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil", "": "apagado"}
    if perfil == "limpia":
        oficio = "Beru está en limpia: no suelta. El libro sigue abierto."
        solto = "no habla"
    elif perfil not in ("normal", "dificil"):
        oficio = "Beru está apagado: la escalera solo compra."
        solto = "apagado"
    else:
        if realizado < -1e-9:
            dejado = f"una herida de {_num(-realizado)}"
        elif realizado > 1e-9:
            dejado = f"una ganancia de {_num(realizado)}"
        else:
            dejado = "nada"
        if queda <= 1e-6:
            resto = "Al cierre el libro quedó vacío."
        else:
            resto = "Al cierre el libro todavía tiene moneda."
        oficio = (
            f"Beru, perfil {nombres[perfil]}, suelta parejo lo que queda desde el promedio de esas compras "
            f"hasta el suelo del uno por ciento. La caza todavía no deja su Oz en la cinta, y la clase no se sella: "
            f"no se ve el camino de dentro de la vela. Soltó {_num(sueltas)} monedas y dejó {dejado}. {resto}"
        )
        solto = _num(sueltas)
    if reloj_txt:
        oficio = reloj_txt
        solto = _num(sueltas) if sueltas > 1e-8 else "no habla"
    otras = e.get("otras_armadas") or []
    nota_otras = ""
    if otras:
        nota_otras = " " + " y ".join(otra["santo"] for otra in otras) + " entra al mismo aire con una orden al primer precio de su cinta."
    texto = (
        f"Racha real de {e['santo']}, del {de} al {a}. {de_quien} "
        f"Se llenaron {ordenes} órdenes. "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{cierre} {oficio} "
        f"Después de eso el aire queda en {_num(aire_cierre)}.{razon_txt}{nota}{nota_otras} "
        f"{nota_iron or 'Iron no camina en esta cinta.'}"
        + (f" {fantasma_txt}" if fantasma_txt else "")
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    return {
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": dibujo,
        "lineas": [
            {"nombre": "Órdenes", "valor": str(ordenes)},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
            {"nombre": "Beru", "valor": nombres[perfil]},
            {"nombre": "Soltó", "valor": solto},
        ] + ([{"nombre": "Reloj", "valor": reloj_valor}] if reloj_valor else [])
        + ([{"nombre": "Fantasma", "valor": fantasma_valor}] if fantasma_valor else [])
        + (lineas_iron or []) + (lineas_igris or []),
    }


def _texto_caza(
    casa, cinta, perfil, caza, peor_aire, peor_herida, peor_precio, peor_t,
    vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado_beru, realizado_caza,
    queda, quiebre, promedio, masa, mecha, mecha_t, mecha_abierta, cuando,
    nota_iron: str = "",
    lineas_iron: list[dict] | None = None,
    nota_igris: str = "",
    lineas_igris: list[dict] | None = None,
    reloj_txt: str = "",
    reloj_valor: str = "",
    fantasma_txt: str = "",
    fantasma_valor: str = "",
    dibujo: dict | None = None,
    santo: str = "LTC",
    otras_armadas: list[dict] | None = None,
    herida_cierre: float | None = None,
    realizado_total: float | None = None,
    comisiones_total: float | None = None,
) -> dict:
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil", "": "apagado"}
    if realizado_beru < -1e-9:
        dejado = f"una herida de {_num(-realizado_beru)}"
    elif realizado_beru > 1e-9:
        dejado = f"una ganancia de {_num(realizado_beru)}"
    else:
        dejado = "nada"
    if perfil == "limpia":
        oficio = "Beru está en limpia: no suelta por tramos. La caza sigue y puede engordar. La roja, si el precio la toca, compra más. La sangre cierra el largo."
        solto = "no habla"
    elif perfil not in ("normal", "dificil"):
        oficio = "Beru está apagado: no suelta por tramos. La caza igual compra en la Oz, la roja compra más y la sangre cierra el largo."
        solto = "apagado"
    else:
        if abs(queda) <= 1e-6:
            resto = "Al cierre el libro quedó vacío."
        else:
            resto = "Al cierre el libro todavía tiene moneda."
        oficio = (
            f"Beru, perfil {nombres[perfil]}, suelta desde el quiebre del viaje, no desde el promedio de las compras, "
            f"hasta el suelo del uno por ciento. Soltó {_num(sueltas)} monedas y dejó {dejado}. {resto}"
        )
        solto = _num(sueltas)
    if reloj_txt:
        oficio = reloj_txt
        solto = _num(sueltas) if sueltas > 1e-8 else "no habla"
    if quiebre is not None and promedio is not None and abs(quiebre - promedio) > 0.01:
        cero = (
            f"El cero del viaje queda en {_num(quiebre)} y el promedio de lo que sigue abierto en {_num(promedio)}. "
            f"No son el mismo número."
        )
    elif quiebre is not None:
        cero = f"El cero del viaje queda en {_num(quiebre)}, junto al promedio de lo que sigue abierto."
    else:
        cero = "Al cierre no queda moneda, así que el quiebre duerme. La masa negociada no se olvida."
    if realizado_caza < -1e-9:
        red_dejo = f"dejó una herida de {_num(-realizado_caza)}"
    elif realizado_caza > 1e-9:
        red_dejo = f"dejó una ganancia de {_num(realizado_caza)}"
    else:
        red_dejo = "todavía no ha cerrado el largo"
    if caza.uso_campo:
        campo = "El campo le multiplicó el dólar del engorde."
    else:
        campo = "El campo se midió sobre lo que seguía abierto, y el engorde siguió a un dólar."
    if mecha is not None and peor_precio is not None and abs(float(mecha) - float(peor_precio)) > 0.05:
        if mecha_abierta:
            mecha_txt = f"La mecha más baja de la cinta fue {_num(mecha)} el {cuando(mecha_t)}, con la bolsa abierta. "
        else:
            mecha_txt = (
                f"La mecha más baja de la cinta fue {_num(mecha)} el {cuando(mecha_t)}. "
                f"Ese día la caza no tenía la bolsa abierta. "
            )
    else:
        mecha_txt = ""
    if nota_iron:
        pie = nota_iron
    elif nota_igris:
        pie = "Iron no camina en esta cinta."
    else:
        pie = "Beru no se apaga. Iron no camina en esta cinta."
    nota = f" {nota_igris}" if nota_igris else ""
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    elif casa == "okx":
        razon_txt = " Al cierre no queda bolsa abierta, así que la razón de OKX no se pide."
    otras = otras_armadas or []
    nota_otras = ""
    if otras:
        nota_otras = " " + " y ".join(otra["santo"] for otra in otras) + " entra al mismo aire con una orden al primer precio de su cinta."
    texto = (
        f"Racha real de {santo}, del {de} al {a}. {de_quien} "
        f"Esta vez no camina la escalera de un dólar: camina la caza. "
        f"El wake (apertura) siembra el Cero absoluto; ese Cero solo salta con el cobro de sangre (última orden contraria). "
        f"El vacío planta dos campanas a {_num(caza.vacio * 100)} %: abajo abre el largo; arriba abre la otra bolsa (corto). "
        f"La Oz queda {_num(caza.oz_gap * 100)} % detrás del extremo. "
        f"En el largo la roja nace a {_num(caza.red_base * 100)} % por debajo de esa Oz y al tocarla compra más"
        f"{'' if abs(caza.red_engorde_base - caza.red_base) < 1e-12 else f' (el engorde asume {_num(caza.red_engorde_base * 100)} %)'}; "
        f"la sangre nace a {_num(caza.sangre_base * 100)} % por encima y cierra el largo. "
        f"En el corto, espejo: la primera roja de la vuelta nace {_num(0.8)} % arriba "
        f"(y suma {_num(caza.paso_red_aleja * 100)} % por escalón, descontando ese 0,1 % colchón del engorde); "
        f"la sangre {_num(caza.sangre_base * 100)} % abajo. "
        f"El cobro planta un vacío nuevo y un Cero nuevo; no rearma hasta tocar ±{_num(caza.vacio * 100)} % desde ahí. "
        f"El wake es la apertura de la primera vela del periodo medido. "
        f"El estirón aleja la sangre {_num(caza.paso_sangre_aleja * 100)} % por cada {_num(caza.paso_sangre_frente * 100)} % que el frente camina desde la primera Oz, midiendo ese % con el Cero absoluto. "
        f"La roja expansiva suma {_num(caza.paso_red_aleja * 100)} % por escalón ya tocado. "
        f"Sala {caza.sala}: engorde arranca en {_num(caza.engorde_inicio)}, suma {_num(caza.engorde_incremento, 3)} cada {_num(caza.paso_engorde * 100)} %, tope {_num(caza.engorde_tope)}. "
        f"Los peldaños de 0,1 % se cuentan desde el Cero absoluto, no desde la última Red ni desde el spot. "
        f"En la misma vela la sangre va primero. La oreja recién plantada solo mira el cierre; la que ya esperaba, la mecha. "
        f"Compró {caza.compras} veces. La última compra fue de {_num(caza.ultima)} dólares. "
        f"La roja compró más {caza.redes} veces. La sangre cerró {caza.ventas} veces y {red_dejo}. Apagó {caza.matadas} rojas. "
        f"La masa negociada queda en {_num(masa)}. {campo} "
        f"En el peor momento, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{mecha_txt}{cierre} {oficio} {cero} "
        f"Después de eso el aire queda en {_num(aire_cierre)}.{razon_txt}{nota}{nota_otras} "
        f"{pie}"
        + (f" {fantasma_txt}" if fantasma_txt else "")
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    lineas = [
        {"nombre": "Compras", "valor": str(caza.compras)},
        {"nombre": "Peor aire", "valor": _num(peor_aire, 3)},
        {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
        {"nombre": "Al cierre", "valor": _num(aire_cierre, 3)},
        {"nombre": "Peor precio", "valor": _num(peor_precio, 3)},
        {"nombre": "Quiebre", "valor": _num(quiebre, 3) if quiebre is not None else "duerme"},
        {"nombre": "Beru", "valor": nombres[perfil]},
        {"nombre": "Soltó", "valor": solto},
        {"nombre": "Rojas", "valor": str(caza.redes)},
        {"nombre": "Sangre", "valor": str(caza.ventas)},
    ]
    if reloj_valor:
        lineas.append({"nombre": "Reloj", "valor": reloj_valor})
    if fantasma_valor:
        lineas.append({"nombre": "Fantasma", "valor": fantasma_valor})
    if quiebre is not None and promedio is not None and abs(quiebre - promedio) > 0.0005:
        lineas.insert(6, {"nombre": "Promedio", "valor": _num(promedio, 3)})
    if realizado_total is not None:
        lineas.append({"nombre": "Realizado", "valor": _num_signo(realizado_total, 3)})
    if herida_cierre is not None:
        lineas.append({"nombre": "Flotante", "valor": _num_signo(-float(herida_cierre), 3)})
    if comisiones_total is not None and float(comisiones_total) > 1e-9:
        lineas.append({"nombre": "Comisiones", "valor": _num_signo(-float(comisiones_total), 3)})
    return {
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": dibujo,
        "lineas": lineas + (lineas_iron or []) + (lineas_igris or []),
    }


def _armar_otras_racha(casa: str, pedido: dict, e: dict) -> list[dict]:
    """Las otras monedas de la racha. Cada una abre con la orden al primer precio de su cinta."""
    from casa.racha import cargar

    armadas: list[dict] = []
    desde = e.get("desde")
    hasta = e.get("hasta")
    for otra in _companeras(pedido):
        if otra["santo"] == e["santo"]:
            raise ValueError(f"{e['santo']} ya es la primera moneda. La segunda es otra.")
        if e.get("cinta") == "1m":
            from casa.racha import cargar_minutos, recortar_minutos

            cinta = recortar_minutos(cargar_minutos(otra["santo"]), int(desde), int(hasta))
        else:
            cinta = cargar(casa, otra["santo"], desde, hasta)
        velas = cinta["velas"]
        entrada = float(velas[0]["o"])
        if entrada <= 0:
            raise ValueError(f"La apertura de {otra['santo']} no sirve.")
        armadas.append(
            {
                "santo": otra["santo"],
                "qty": e["orden"] / entrada,
                "entry": entrada,
                "por_t": {int(v["t"]): float(v["l"]) for v in velas},
                "cierre": {int(v["t"]): float(v["c"]) for v in velas},
            }
        )
    return armadas


def _otras_marks(armadas: list[dict], t: int, campo: str = "por_t") -> list[tuple[str, float, float, float]]:
    salida: list[tuple[str, float, float, float]] = []
    for otra in armadas:
        mapa = otra[campo]
        if t not in mapa:
            continue
        salida.append((otra["santo"], otra["qty"], otra["entry"], mapa[t]))
    return salida


def _libro(
    casa: str,
    e: dict,
    entradas: list[float],
    mark: float,
    modo: str,
    bolsa: float | None = None,
    lotes=None,
    inverso=None,
    precio_btc: float = 0.0,
    otras=None,
    t: int | None = None,
    otras_campo: str = "por_t",
    lotes_corto=None,
    peaje: float | None = None,
):
    aire_caja = float(e["aire"] if bolsa is None else bolsa)
    santo = str(e.get("santo") or "LTC").upper()
    if lotes is None:
        orden = e["orden"] * e["santos"]
        pares = [(orden / entrada, entrada) for entrada in entradas]
    else:
        pares = [(float(lote[0]), float(lote[1])) for lote in lotes if float(lote[0]) > 1e-8]
    pares_corto = [
        (float(lote[0]), float(lote[1])) for lote in (lotes_corto or ()) if float(lote[0]) > 1e-8
    ]
    if otras is None and t is not None:
        otras = _otras_marks(e.get("otras_armadas") or [], int(t), otras_campo)
    extras = list(otras or [])
    if not pares and not pares_corto and inverso is None and not extras:
        return aire_caja, 0.0, False, None
    if casa == "bybit":
        from casa.bybit import calculate_account_risk
        from casa.tipos import AccountState, Collateral, Position

        posiciones = [
            Position(santo, "linear", "long", qty, entrada, _apal_de(e, santo))
            for qty, entrada in pares
        ]
        for qty, entrada in pares_corto:
            posiciones.append(
                Position(santo, "linear", "short", qty, entrada, _apal_de(e, santo))
            )
        precios = {"USDT": 1.0}
        if pares or pares_corto:
            precios[santo] = mark
        for item in extras:
            nombre, qty, entrada, mark_otra = item[0], item[1], item[2], item[3]
            lado_otra = "short" if (len(item) >= 5 and str(item[4]).lower() == "short") else "long"
            posiciones.append(
                Position(nombre, "linear", lado_otra, qty, entrada, _apal_de(e, nombre))
            )
            precios[nombre] = mark_otra
        if inverso is not None and precio_btc > 0:
            lado, cara, entrada = inverso
            posiciones.append(
                Position("BTC", "inverse", lado, cara, entrada, _apal_de(e, "BTC"))
            )
            precios["BTC"] = precio_btc
        estado = AccountState(
            collateral=(Collateral("USDT", aire_caja, 1.0),),
            positions=tuple(posiciones),
            prices=precios,
            mmr=e["tasa"],
            leverage=e["apalancamiento"],
            taker_fee=0.00055 if peaje is None else float(peaje),
        )
        visto = calculate_account_risk(estado)
        return visto.equity, -visto.unrealized_pnl, visto.liquidated, None
    if casa == "okx":
        from casa.okx import Cuenta, Moneda, Pata, Tramo, riesgo

        patas = [
            Pata(santo, "USDT", "linear", "long", qty, entrada, mark, e["tasa"])
            for qty, entrada in pares
        ]
        for qty, entrada in pares_corto:
            patas.append(Pata(santo, "USDT", "linear", "short", qty, entrada, mark, e["tasa"]))
        monedas = [Moneda("USDT", aire_caja, 1.0, (Tramo(float("inf"), 1.0),))]
        for item in extras:
            nombre, qty, entrada, mark_otra = item[0], item[1], item[2], item[3]
            lado_otra = "short" if (len(item) >= 5 and str(item[4]).lower() == "short") else "long"
            patas.append(Pata(nombre, "USDT", "linear", lado_otra, qty, entrada, mark_otra, e["tasa"]))
        if inverso is not None and precio_btc > 0:
            lado, cara, entrada = inverso
            patas.append(Pata("BTC", "BTC", "inverse", lado, cara, entrada, precio_btc, e["tasa"]))
            monedas.append(Moneda("BTC", 0.0, precio_btc))
        cuenta = Cuenta(
            monedas=tuple(monedas),
            patas=tuple(patas),
            taker=0.0 if peaje is None else float(peaje),
        )
        visto = riesgo(cuenta)
        return visto.adjusted, -visto.upl_usd, visto.liquidated, visto.ratio
    from casa.mexc import MexcPosition, calculateAccountRisk

    como = str(modo).strip().lower()
    como = "isolated" if como in ("aislado", "isolated") else "cross"
    patas = [
        MexcPosition(
            symbol=santo,
            kind="linear",
            side="long",
            contracts=qty,
            contract_size=1.0,
            entry=entrada,
            fair=mark,
            leverage=_apal_de(e, santo),
            mode=como,  # type: ignore[arg-type]
            mmr=e["tasa"],
        )
        for qty, entrada in pares
    ]
    for qty, entrada in pares_corto:
        patas.append(
            MexcPosition(
                symbol=santo,
                kind="linear",
                side="short",
                contracts=qty,
                contract_size=1.0,
                entry=entrada,
                fair=mark,
                leverage=_apal_de(e, santo),
                mode=como,  # type: ignore[arg-type]
                mmr=e["tasa"],
            )
        )
    for item in extras:
        nombre, qty, entrada, mark_otra = item[0], item[1], item[2], item[3]
        lado_otra = "short" if (len(item) >= 5 and str(item[4]).lower() == "short") else "long"
        patas.append(
            MexcPosition(
                symbol=nombre,
                kind="linear",
                side=lado_otra,
                contracts=qty,
                contract_size=1.0,
                entry=entrada,
                fair=mark_otra,
                leverage=_apal_de(e, nombre),
                mode=como,  # type: ignore[arg-type]
                mmr=e["tasa"],
            )
        )
    visto = calculateAccountRisk(
        tuple(patas), {"USDT": aire_caja}, como,
        liquidation_fee_rate=0.0 if peaje is None else float(peaje),
    )
    bolsa_vista = next(b for b in visto.purses if b.settle == "USDT")
    herida = -sum(p.unrealized_pnl for p in visto.positions)
    return bolsa_vista.equity, herida, visto.liquidated, None


def _num(n: float | None, dec: int = 2) -> str:
    if n is None:
        return "—"
    v = float(n)
    if dec <= 0 or (dec == 2 and abs(v - round(v)) < 1e-6):
        crudo = f"{v:,.0f}"
    else:
        crudo = f"{v:,.{dec}f}"
    return crudo.replace(",", "X").replace(".", ",").replace("X", ".")


def _num_signo(n: float | None, dec: int = 2) -> str:
    if n is None:
        return "—"
    v = float(n)
    if abs(v) < 1e-9:
        return "0"
    pref = "+" if v > 0 else "−"
    return f"{pref}{_num(abs(v), dec)}"
