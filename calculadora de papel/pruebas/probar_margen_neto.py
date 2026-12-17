"""Pruebas del punto #11: margen real (aire, flotante, realizado y liquidación) en largo y corto neto."""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


def _cerca(a: float, b: float, tol: float, etiqueta: str) -> None:
    if abs(float(a) - float(b)) > tol:
        raise SystemExit(f"FALLA {etiqueta}: esperado {b}, salio {a}")


def _cifra(salida: dict, nombre: str) -> str:
    for linea in salida["lineas"]:
        if linea["nombre"] == nombre:
            return str(linea["valor"])
    raise SystemExit(f"FALLA no esta linea '{nombre}'")


def libro_corto_en_las_tres_casas() -> None:
    from casa.puerta import _libro

    e = {
        "aire": 100.0,
        "santos": 1,
        "orden": 1.0,
        "paso": 0.01,
        "ordenes": 10,
        "precio": 100.0,
        "santo": "LTC",
        "apalancamiento": 10.0,
        "apalancamientos": {"LTC": 10.0},
        "tasa": 0.005,
    }
    lotes_corto = [[1.0, 100.0]]  # 1 LTC corto en 100 $
    for casa in ("bybit", "okx", "mexc"):
        aire_up, herida_up, muerto_up, _ = _libro(
            casa, e, [], 120.0, "cross", bolsa=100.0, lotes=[], lotes_corto=lotes_corto
        )
        _cerca(aire_up, 80.0, 1e-6, f"{casa} corto pierde al subir (equity)")
        _cerca(herida_up, 20.0, 1e-6, f"{casa} corto pierde al subir (herida)")
        if muerto_up:
            raise SystemExit(f"FALLA {casa} no debio liquidar con 80 de aire")

        aire_dn, herida_dn, muerto_dn, _ = _libro(
            casa, e, [], 80.0, "cross", bolsa=100.0, lotes=[], lotes_corto=lotes_corto
        )
        _cerca(aire_dn, 120.0, 1e-6, f"{casa} corto gana al bajar (equity)")
        _cerca(herida_dn, -20.0, 1e-6, f"{casa} corto gana al bajar (herida)")
        if muerto_dn:
            raise SystemExit(f"FALLA {casa} liquido ganando")

        # Con solo 10 $ de aire y 1 LTC corto en 100 $, subir a 115 $ debe liquidar.
        _, _, muerto_liq, _ = _libro(
            casa, e, [], 115.0, "cross", bolsa=10.0, lotes=[], lotes_corto=lotes_corto
        )
        if not muerto_liq:
            raise SystemExit(f"FALLA {casa} no liquido corto al subir +15 con 10 de aire")
    print("OK  libro corto mide equity, herida y liquidacion en bybit, okx y mexc")


def racha_caza_corto_vigila_high_y_foto() -> None:
    from casa.puerta import _escala, _racha_caza

    t0 = 1_765_000_000_000
    # Wake = 100.0; campana arriba = 101.20; Oz short = 101.20 * 0.998 = 100.9976
    velas = [
        {"t": t0, "o": 100.0, "h": 100.2, "l": 99.8, "c": 100.0},
        # Toca campana arriba (101.50), cierra en 101.50 (arma SHORT, Oz ~ 101.297)
        {"t": t0 + 60_000, "o": 100.0, "h": 101.5, "l": 100.0, "c": 101.5},
        # Baja y llena la Oz SHORT (~101.297), cierra en 101.10 (sin tocar sangre)
        {"t": t0 + 120_000, "o": 101.5, "h": 101.5, "l": 101.0, "c": 101.1},
        # Sube un poco (sin tocar Red 0,8 % ~ 102.1) y cierra arriba en 101.8 -> flotante negativo
        {"t": t0 + 180_000, "o": 101.1, "h": 101.9, "l": 101.1, "c": 101.8},
        # Baja a 100.5 -> flotante positivo
        {"t": t0 + 240_000, "o": 101.8, "h": 101.8, "l": 100.5, "c": 100.5},
    ]
    cinta = {"velas": velas, "fuente": "sintetica", "n": len(velas)}
    pedido = {
        "casa": "bybit",
        "camino": "racha",
        "aire": 100.0,
        "caza": True,
        "beru": "normal",
        "iron": False,
        "igris": False,
    }
    e = _escala(pedido)
    salida = _racha_caza("bybit", pedido, e, cinta, "normal", False, False, False, False)
    dias = salida["dibujo"]["dias"]

    # Vela 2 (después del fill): debe tener monedas negativas (corto) y quiebre/promedio poblados
    f2 = dias[2]["foto"]
    m2 = f2["margen"]
    if m2["monedas"] is None or m2["monedas"] >= 0:
        raise SystemExit(f"FALLA esperaba corto abierto en vela 2: {m2}")
    if f2["beru"]["promedio"] is None or f2["beru"]["quiebre"] is None:
        raise SystemExit(f"FALLA beru no mostro promedio/quiebre del corto: {f2['beru']}")

    # Vela 3 (cierre 101.8 > entrada ~101.297): flotante debe ser negativo y aire < 100
    m3 = dias[3]["foto"]["margen"]
    if m3["flotante"] >= 0 or m3["aire"] >= 100.0:
        raise SystemExit(f"FALLA corto no reflejo perdida al subir: {m3}")
    _cerca(m3["aire"], 100.0 + m3["realizado"] + m3["flotante"], 1e-3, "identidad aire=inicio+real+flot")

    # Vela 4 (cierre 100.5 < entrada ~101.297): flotante positivo y aire > 100
    m4 = dias[4]["foto"]["margen"]
    if m4["flotante"] <= 0 or m4["aire"] <= 100.0:
        raise SystemExit(f"FALLA corto no reflejo ganancia al bajar: {m4}")

    # Resumen debe traer Realizado y Flotante, y peor aire debe ser < m3["aire"] (porque vio el high=101.9)
    _cifra(salida, "Realizado")
    _cifra(salida, "Flotante")
    peor_txt = _cifra(salida, "Peor aire").replace(".", "").replace(",", ".")
    if float(peor_txt) > m3["aire"] + 1e-4:
        raise SystemExit(f"FALLA peor aire ({peor_txt}) no vio el pico high=101.9 (cierre={m3['aire']})")

    # Ahora probamos liquidación de un corto en vela con pico high gigante (aunque cierre recupere)
    velas_liq = velas[:3] + [
        {"t": t0 + 180_000, "o": 101.1, "h": 250.0, "l": 100.0, "c": 100.5},
    ]
    pedido_liq = dict(pedido, aire=0.05)
    e_liq = _escala(pedido_liq)
    salida_liq = _racha_caza(
        "bybit", pedido_liq, e_liq, {"velas": velas_liq, "fuente": "sintetica", "n": 4},
        "normal", False, False, False, False,
    )
    if not salida_liq["vacia"]:
        raise SystemExit(f"FALLA corto con 0.05 de aire no se vacio con high=250: {salida_liq['texto']}")
    print("OK  racha caza corto vigila high, liquida y mantiene aire = inicio + realizado + flotante")


def cierre_parcial_usa_precio_promedio() -> None:
    from casa.puerta import _cerrar_lotes_promedio, _costo, _monedas

    # LONG: compra 1 @ 100 y 1 @ 90 -> promedio = 95. Cierra 1 @ 96 -> +1 $ (NO -4 $ de FIFO)
    lotes_l = [[1.0, 100.0], [1.0, 90.0]]
    pnl, tomado = _cerrar_lotes_promedio(lotes_l, 1.0, 96.0, lado="LONG")
    _cerca(tomado, 1.0, 1e-9, "long partial tomado")
    _cerca(pnl, 1.0, 1e-9, "long partial pnl vs promedio 95")
    _cerca(_costo(lotes_l) / _monedas(lotes_l), 95.0, 1e-9, "long resto conserva promedio 95")

    # SHORT: vende 1 @ 100 y 1 @ 110 -> promedio = 105. Cierra 1 @ 104 -> +1 $ (NO -4 $ de FIFO)
    lotes_s = [[1.0, 100.0], [1.0, 110.0]]
    pnl_s, tomado_s = _cerrar_lotes_promedio(lotes_s, 1.0, 104.0, lado="SHORT")
    _cerca(tomado_s, 1.0, 1e-9, "short partial tomado")
    _cerca(pnl_s, 1.0, 1e-9, "short partial pnl vs promedio 105")
    _cerca(_costo(lotes_s) / _monedas(lotes_s), 105.0, 1e-9, "short resto conserva promedio 105")
    print("OK  cierre parcial usa promedio ponderado y conserva entrada del resto (L y S)")


def comisiones_taker_por_defecto() -> None:
    from casa.puerta import _escala, _racha_caza

    t0 = 1_765_000_000_000
    velas = [
        {"t": t0, "o": 100.0, "h": 100.1, "l": 99.9, "c": 100.0},
        {"t": t0 + 60_000, "o": 100.0, "h": 101.5, "l": 100.0, "c": 101.5},
        {"t": t0 + 120_000, "o": 101.5, "h": 101.5, "l": 101.0, "c": 101.1},
    ]
    cinta = {"velas": velas, "fuente": "sintetica", "n": len(velas)}
    for casa in ("bybit", "okx", "mexc"):
        base = {"casa": casa, "camino": "racha", "aire": 100.0, "caza": True, "beru": "normal"}
        s_fee = _racha_caza(casa, base, _escala(base), cinta, "normal")
        p0 = dict(base, comision=0.0)
        s_sin = _racha_caza(casa, p0, _escala(p0), cinta, "normal")
        m_fee = s_fee["dibujo"]["dias"][2]["foto"]["margen"]
        m_sin = s_sin["dibujo"]["dias"][2]["foto"]["margen"]
        # Buscar monto de la orden llenada en vela 2
        fills = [h for h in s_fee["dibujo"]["dias"][2]["hechos"] if h.get("dolares")]
        if not fills:
            raise SystemExit(f"FALLA {casa} no lleno orden en vela 2")
        esperado_fee = sum(float(h["dolares"]) * 0.00055 for h in fills)
        _cerca(m_fee["comisiones"], esperado_fee, 1e-4, f"{casa} comision 0,055 % exacta")
        _cerca(m_sin["caja"] - m_fee["caja"], esperado_fee, 1e-4, f"{casa} caja descuento exacto")
        _cerca(m_fee["aire"], 100.0 + m_fee["realizado"] + m_fee["flotante"], 1e-3, f"{casa} identidad con fee")
        _cifra(s_fee, "Comisiones")
    print("OK  comision taker 0,055 % se descuenta en bybit, okx y mexc (y 0 la apaga)")


def main() -> None:
    libro_corto_en_las_tres_casas()
    cierre_parcial_usa_precio_promedio()
    racha_caza_corto_vigila_high_y_foto()
    comisiones_taker_por_defecto()
    print("MARGEN NETO EN PIE")


if __name__ == "__main__":
    main()
