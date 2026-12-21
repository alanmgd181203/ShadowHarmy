"""Beru de papel. Copia del oficio apagado. El campamento no se enciende.

La limpia no habla. La normal suelta lo que queda en todo el tramo,
de la última Oz al suelo, de a décima. La difícil usa la mitad del tramo.
Cuatro por ciento y cuatrocientos dólares son diez dólares cada décima.
La difícil, el doble de ritmo.

La clase se sella al tocar la masacre. Una mecha más chica que el
peldaño no es un retroceso. En la cinta diaria ese camino no se ve,
así que la pantalla elige el perfil y no se finge un sello.
"""

from __future__ import annotations

import math

_EPS = 1e-12
_DECIMA = 0.001

# Sala del campamento apagado. El peldaño del tonto es la distancia
# (roja menos Oz): 0,7 en el largo y 0,8 en el corto, menos el callback.
# No es el lado de la oreja. La oreja larga va debajo y la sangre arriba;
# eso lo camina la caza, doctrina del Monarca.
_SALAS = {
    "verde": (0.002, 0.007, 0.008),
    "amarillo": (0.002, 0.010, 0.011),
    "rojo": (0.002, 0.014, 0.016),
}
_COLORES = {
    "verde": "verde",
    "v": "verde",
    "amarillo": "amarillo",
    "a": "amarillo",
    "rojo": "rojo",
    "r": "rojo",
}


def paso_del_tonto(color: str, lado: str) -> float:
    nombre = _COLORES.get(str(color or "").strip().lower(), "amarillo")
    oz, larga, _corta = _SALAS[nombre]
    # Simétrico con el largo (0,5 % en verde): la décima extra del corto (0,8 vs 0,7)
    # es solo distancia de la 1ª Red, no cambia el umbral de retroceso ni el engorde.
    paso = larga - oz
    if paso <= 1e-12 or paso >= 1:
        raise ValueError(f"paso inutil {paso}")
    return paso


class Descarga:
    def __init__(self, lado: str, clase: str, oz: float, meta: float) -> None:
        self.lado = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
        self.clase = str(clase or "").strip().lower().replace("í", "i")
        self.oz = float(oz or 0)
        self.meta = float(meta or 0)
        self.habla = self.clase in ("normal", "dificil") and self._tramo_valido()

    def al_pie(self, masa: float) -> float | None:
        if not self.habla:
            return None
        m = _masa(masa)
        if m <= 0:
            return 0.0
        tope = self._tope()
        if tope <= _EPS:
            return None
        return m * (_DECIMA / tope)

    def soltar(self, desde: float, hasta: float, masa: float) -> float | None:
        if not self.habla:
            return None
        m = _masa(masa)
        if m <= 0:
            return 0.0
        tope = self._tope()
        if tope <= _EPS:
            return None
        a = self._adelante(desde)
        b = self._adelante(hasta)
        if b < -_EPS and a <= _EPS:
            return None
        if b <= a + _EPS:
            if a >= tope - _EPS and b >= tope - _EPS and a > _EPS:
                return m
            return 0.0
        a_c = min(max(a, 0.0), tope)
        b_c = min(max(b, 0.0), tope)
        cruzadas = b_c - a_c
        if cruzadas <= _EPS:
            if a >= tope - _EPS or b_c >= tope - _EPS:
                return m
            return 0.0
        quedan = tope - a_c
        if quedan <= _EPS:
            return m
        return min(m, m * cruzadas / quedan)

    def fin(self) -> float | None:
        if not self.habla or self.oz <= 0:
            return None
        tope = self._tope()
        if self.lado == "LONG":
            return self.oz * (1.0 + tope)
        return self.oz * (1.0 - tope)

    def _tramo_valido(self) -> bool:
        if self.oz <= 0 or self.meta <= 0:
            return False
        if self.lado == "LONG":
            return self.meta > self.oz + self.oz * 1e-9
        return self.oz > self.meta + self.oz * 1e-9

    def _adelante(self, precio: float) -> float:
        px = float(precio or 0)
        if self.lado == "LONG":
            return (px - self.oz) / self.oz
        return (self.oz - px) / self.oz

    def _tope(self) -> float:
        span = self._adelante(self.meta)
        if self.clase == "dificil":
            return span / 2.0
        return span


class Subida:
    """La clase del camino. Se sella al tocar la masacre."""

    def __init__(self, color: str, lado: str) -> None:
        self.lado = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
        self.paso = paso_del_tonto(color, self.lado)
        self.oz: float | None = None
        self.meta: float | None = None
        self._precios: list[float] = []
        self._inicio: float | None = None
        self._pico: float | None = None
        self._toco_meta: bool = False
        self._clase: str | None = None
        self.arranque: float | None = None

    def _es_toque(self, px: float) -> bool:
        if self.meta is None:
            return False
        tol = self.meta * 1e-9
        if self.lado == "LONG":
            return px >= self.meta - tol
        return px <= self.meta + tol

    def _avanzar_estado(self, px: float) -> None:
        if self._inicio is None or self._pico is None:
            self._inicio = px
            self._pico = px
            return
        pico = self._pico
        if self.lado == "LONG":
            if px > pico:
                pico = px
            if px <= pico * (1.0 - self.paso) + pico * 1e-12:
                self._inicio = px
                pico = px
        else:
            if px < pico:
                pico = px
            if px >= pico * (1.0 + self.paso) - pico * 1e-12:
                self._inicio = px
                pico = px
        self._pico = pico

    def _clasificar(self, inicio: float | None) -> tuple[str | None, float | None]:
        if inicio is None:
            return None, None
        frac = self._fraccion(inicio)
        if frac is None:
            return None, None
        if frac <= 0.25 + 1e-12:
            return "limpia", frac
        if frac <= 0.75 + 1e-12:
            return "normal", frac
        return "dificil", frac

    def anclar_oz(self, precio: float) -> None:
        if self._clase is not None:
            return
        px = float(precio or 0)
        if px <= 0:
            return
        self.oz = px
        self._precios = [px]
        self._inicio = px
        self._pico = px
        self._toco_meta = self._es_toque(px)

    def anclar_meta(self, precio: float) -> None:
        if self._clase is not None or self.meta is not None:
            return
        px = float(precio or 0)
        if px <= 0:
            return
        self.meta = px
        self._toco_meta = any(self._es_toque(p) for p in self._precios)
        if self._toco_meta:
            nombre, arranque = self._leer(self._hasta_la_meta())
            if nombre is not None and self._tramo_valido():
                self._clase = nombre
                self.arranque = arranque
            return
        self._intentar()

    def ver(self, precio: float) -> str | None:
        if self._clase is not None:
            return self._clase
        px = float(precio or 0)
        if px <= 0 or self.oz is None:
            return None
        self._precios.append(px)
        if not self._toco_meta:
            self._avanzar_estado(px)
            if self._es_toque(px):
                self._toco_meta = True
        return self._intentar()

    def clase(self) -> str | None:
        return self._clase

    def ahora(self) -> str | None:
        if self._clase is not None:
            return self._clase
        if self.oz is None or self.meta is None or not self._precios:
            return None
        if not self._tramo_valido():
            return None
        nombre, _arranque = self._clasificar(self._inicio)
        return nombre

    def _intentar(self) -> str | None:
        if self._clase is not None:
            return self._clase
        if self.oz is None or self.meta is None or not self._precios:
            return None
        if not self._tramo_valido():
            return None
        if not self._toco_meta:
            return None
        nombre, arranque = self._clasificar(self._inicio)
        if nombre is None:
            return None
        self._clase = nombre
        self.arranque = arranque
        return nombre

    def _tramo_valido(self) -> bool:
        assert self.oz is not None and self.meta is not None
        if self.lado == "LONG":
            return self.meta > self.oz + 1e-9
        return self.oz > self.meta + 1e-9

    def _ya_toco(self) -> bool:
        assert self.meta is not None
        tol = self.meta * 1e-9
        for px in self._precios:
            if self.lado == "LONG" and px >= self.meta - tol:
                return True
            if self.lado == "SHORT" and px <= self.meta + tol:
                return True
        return False

    def _hasta_la_meta(self) -> list[float]:
        assert self.meta is not None
        tol = self.meta * 1e-9
        out: list[float] = []
        for px in self._precios:
            out.append(px)
            if self.lado == "LONG" and px >= self.meta - tol:
                break
            if self.lado == "SHORT" and px <= self.meta + tol:
                break
        return out

    def _leer(self, tramo: list[float]) -> tuple[str | None, float | None]:
        if len(tramo) < 1:
            return None, None
        inicio = tramo[0]
        pico = tramo[0]
        for px in tramo[1:]:
            if self.lado == "LONG":
                if px > pico:
                    pico = px
                if px <= pico * (1.0 - self.paso) + pico * 1e-12:
                    inicio = px
                    pico = px
            else:
                if px < pico:
                    pico = px
                if px >= pico * (1.0 + self.paso) - pico * 1e-12:
                    inicio = px
                    pico = px
        frac = self._fraccion(inicio)
        if frac is None:
            return None, None
        if frac <= 0.25 + 1e-12:
            return "limpia", frac
        if frac <= 0.75 + 1e-12:
            return "normal", frac
        return "dificil", frac

    def _fraccion(self, inicio: float) -> float | None:
        assert self.oz is not None and self.meta is not None
        if self.lado == "LONG":
            span = self.meta - self.oz
            if span <= 1e-9:
                return None
            frac = (inicio - self.oz) / span
        else:
            span = self.oz - self.meta
            if span <= 1e-9:
                return None
            frac = (self.oz - inicio) / span
        if frac < 0:
            return 0.0
        if frac > 1:
            return 1.0
        return frac


def _masa(masa: float) -> float:
    m = float(masa or 0)
    if m <= _EPS:
        return 0.0
    return m


def golpe_de_un_golpe(lado: str, quiebre: float | None, cantidad: float, dolares: float) -> float | None:
    q = float(quiebre) if quiebre is not None else 0.0
    c = float(cantidad or 0)
    d = float(dolares or 0)
    if quiebre is None or c <= 1e-9 or d <= 1e-9:
        return None
    if str(lado or "").upper() == "SHORT":
        return q - d / c
    return q + d / c


def _raiz_larga(golpe_sobre_cero: float) -> float:
    objetivo = float(golpe_sobre_cero)
    lo = 1.0
    hi = max(objetivo, 1.0 + 1e-6)
    for _ in range(80):
        if (hi - 1.0) / math.log(hi) >= objetivo:
            break
        hi *= 2.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if mid <= 1.0:
            lo = mid
            continue
        if (mid - 1.0) / math.log(mid) >= objetivo:
            hi = mid
        else:
            lo = mid
    return hi


def _raiz_corta(golpe_sobre_cero: float) -> float:
    objetivo = float(golpe_sobre_cero)
    lo = 1.0
    hi = 2.0
    for _ in range(80):
        if (1.0 - 1.0 / hi) / math.log(hi) <= objetivo:
            break
        hi *= 2.0
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if mid <= 1.0:
            lo = mid
            continue
        if (1.0 - 1.0 / mid) / math.log(mid) <= objetivo:
            hi = mid
        else:
            lo = mid
    return hi


def precio_para_ganar(
    lado: str,
    quiebre: float | None,
    cantidad: float,
    dolares: float,
    paso: float | None = None,
) -> float | None:
    """Último precio de la mecha recta donde ya se juntaron esos dólares."""
    golpe = golpe_de_un_golpe(lado, quiebre, cantidad, dolares)
    if golpe is None or quiebre is None:
        return None
    q = float(quiebre)
    lado_u = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
    if q <= 0 or golpe <= 0:
        return golpe
    if paso is None:
        paso = paso_del_tonto("verde", lado_u)
    paso_f = float(paso)
    if paso_f <= 0:
        return golpe
    if lado_u == "LONG":
        if golpe <= q:
            return golpe
        ultimo = q * _raiz_larga(golpe / q)
        if ultimo <= q * (1.0 + paso_f):
            return golpe
        return ultimo
    if golpe >= q:
        return golpe
    ultimo = q / _raiz_corta(golpe / q)
    if ultimo <= 0 or ultimo >= q * (1.0 - paso_f):
        return golpe
    return ultimo


def suelo_de_lo_abierto(promedio: float, cantidad: float, lado: str = "LONG") -> float | None:
    """El uno por ciento de las monedas que todavía están, en mecha recta."""
    q = float(promedio or 0)
    c = float(cantidad or 0)
    if q <= 0 or c <= 1e-12:
        return None
    lado_u = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
    return precio_para_ganar(lado_u, q, c, q * c * 0.01, paso_del_tonto("verde", lado_u))


def soltar_en_recta(clase: str, oz: float, meta: float, lotes: list[list[float]], hasta: float) -> dict:
    """Suelta parejo lo que queda, de la Oz hacia el suelo, hasta el cierre.

    Cada lote es [monedas, entrada] y se adelgaza parejo. La venta de cada
    décima se toma al precio donde esa décima se completa.
    """
    vacio = {"pnl": 0.0, "monedas": 0.0, "dolares": 0.0, "habló": False}
    descarga = Descarga("LONG", clase, oz, meta)
    if not descarga.habla:
        return vacio
    fin = descarga.fin()
    if fin is None or oz <= 0:
        return vacio
    techo = min(float(hasta), fin)
    if techo <= oz + oz * 1e-12:
        return {"pnl": 0.0, "monedas": 0.0, "dolares": 0.0, "habló": True}
    pnl = 0.0
    monedas = 0.0
    dolares = 0.0
    precio = oz
    paso = oz * _DECIMA
    for _ in range(100000):
        if precio >= techo - oz * 1e-12:
            break
        sig = min(precio + paso, techo)
        queda = _monedas(lotes)
        sol = descarga.soltar(precio, sig, queda)
        if sol:
            hecho, tomado = _vender(lotes, sol, sig)
            pnl += hecho
            monedas += tomado
            dolares += tomado * sig
        precio = sig
    return {"pnl": pnl, "monedas": monedas, "dolares": dolares, "habló": True}


def _monedas(lotes: list[list[float]]) -> float:
    return sum(lote[0] for lote in lotes if lote[0] > 1e-12)


def _vender(lotes: list[list[float]], monedas: float, precio: float) -> tuple[float, float]:
    total = _monedas(lotes)
    if total <= 1e-12 or monedas <= 0 or precio <= 0:
        return 0.0, 0.0
    tomar = min(total, monedas)
    pnl = 0.0
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        parte = tomar * (lote[0] / total)
        pnl += (precio - lote[1]) * parte
        lote[0] -= parte
    return pnl, tomar
