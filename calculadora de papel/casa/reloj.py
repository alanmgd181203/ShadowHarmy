"""Reloj de la descarga, copiado al cuarto de papel. El campamento no se enciende.

Beru suelta mientras el precio todavía camina hacia el suelo.
En cada paso mira la clase que el camino ya tiene. No espera a
sellarla: preguntar recién al llegar vacía el montón de un golpe.

La clase sellada sigue siendo otra cosa. Solo se escribe al
tocar el suelo, y lo de después no la cambia. Iron usa esa.

Si el retroceso que la vuelve difícil cae ya pasada la mitad,
esa mitad ya se caminó en silencio. Lo que queda no sale de un
golpe: se reparte en la mitad del camino que todavía falta.

En la cinta diaria el camino de dentro no se ve. El reloj mira
el mínimo y después el cierre. La mecha de arriba no entra.

Esta suelta no es la oreja de sangre de la caza. La sangre, en el
largo, queda arriba y cierra el vaso; el reloj adelgaza por la clase
del camino. Doctrina del Monarca: si las dos andan, las dos pueden
adelgazar la bolsa.
"""

from __future__ import annotations

from casa.beru import Descarga, Subida

_EPS = 1e-12


class Reloj:
    def __init__(self, color: str, lado: str, oz: float, meta: float) -> None:
        self.lado = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
        self.oz = float(oz or 0)
        self.meta = float(meta or 0)
        self.subida = Subida(color, self.lado)
        self.subida.anclar_oz(self.oz)
        self.subida.anclar_meta(self.meta)
        self._precio = self.oz
        self._tarde_fin: float | None = None

    def ver(self, precio: float, masa: float) -> float | None:
        """Monedas de este paso. None si Beru sigue callado, como en la limpia."""
        px = float(precio or 0)
        if px <= 0 or self.oz <= 0 or self.meta <= 0:
            return None
        desde = self._precio
        self.subida.ver(px)
        self._precio = px
        clase = self.subida.ahora()
        if clase not in ("normal", "dificil"):
            return None
        if clase == "dificil" and self._pasado_el_medio(px):
            return self._soltar_tarde(desde, px, masa)
        return Descarga(self.lado, clase, self.oz, self.meta).soltar(desde, px, masa)

    def clase_sellada(self) -> str | None:
        return self.subida.clase()

    def _pasado_el_medio(self, precio: float) -> bool:
        medio = self._adelante(self.meta) / 2.0
        return self._adelante(precio) >= medio - 1e-9

    def _abrir_tarde(self, precio: float) -> float:
        if self._tarde_fin is not None:
            return self._tarde_fin
        aqui = self._adelante(precio)
        falta = self._adelante(self.meta) - aqui
        if falta <= _EPS:
            self._tarde_fin = self._adelante(self.meta)
        else:
            self._tarde_fin = aqui + falta / 2.0
        return self._tarde_fin

    def _soltar_tarde(self, desde: float, hasta: float, masa: float) -> float | None:
        m = float(masa or 0)
        if m <= _EPS:
            return 0.0
        fin = self._abrir_tarde(hasta)
        a = self._adelante(desde)
        b = self._adelante(hasta)
        if b < -_EPS and a <= _EPS:
            return None
        if b <= a + _EPS:
            return 0.0
        a_c = min(max(a, 0.0), fin)
        b_c = min(max(b, 0.0), fin)
        cruzadas = b_c - a_c
        if cruzadas <= _EPS:
            if a >= fin - _EPS or b >= fin - _EPS:
                return m
            return 0.0
        quedan = fin - a_c
        if quedan <= _EPS:
            return m
        return min(m, m * cruzadas / quedan)

    def _adelante(self, precio: float) -> float:
        px = float(precio or 0)
        if self.lado == "LONG":
            return (px - self.oz) / self.oz
        return (self.oz - px) / self.oz


def cobrar_tramo(
    lotes: list[list[float]], monedas: float, desde: float, hasta: float, lado: str = "LONG"
) -> dict:
    """Reparte esas monedas entre el precio de salida y el de llegada.

    Cada décima se cobra a su precio. No se inventa una mecha más alta (ni más baja en corto).
    """
    vacio = {"pnl": 0.0, "monedas": 0.0, "dolares": 0.0}
    total = _monedas(lotes)
    tomar = min(float(monedas or 0), total)
    if tomar <= 1e-12 or hasta <= 0:
        return vacio
    short = str(lado or "").upper() == "SHORT"
    avanza = (hasta < desde * (1.0 - 1e-9)) if short else (hasta > desde * (1.0 + 1e-9))
    if desde <= 0 or not avanza:
        pnl, tomado, dolares = _vender_en(lotes, tomar, hasta, lado=lado)
        return {"pnl": pnl, "monedas": tomado, "dolares": dolares}
    paso = desde * 0.001
    precios: list[float] = []
    p = desde
    for _ in range(100000):
        if short:
            if p <= hasta + paso * 1e-6:
                break
            p = max(p - paso, hasta)
            precios.append(p)
            if p <= hasta + 1e-12:
                break
        else:
            if p >= hasta - paso * 1e-6:
                break
            p = min(p + paso, hasta)
            precios.append(p)
            if p >= hasta - 1e-12:
                break
    if not precios:
        precios = [hasta]
    pnl = 0.0
    tomado = 0.0
    dolares = 0.0
    queda = tomar
    for i, precio in enumerate(precios):
        pedazo = queda if i == len(precios) - 1 else min(queda, tomar / len(precios))
        if pedazo <= 1e-12:
            continue
        hecho, fue, cobro = _vender_en(lotes, pedazo, precio, lado=lado)
        pnl += hecho
        tomado += fue
        dolares += cobro
        queda -= fue
    return {"pnl": pnl, "monedas": tomado, "dolares": dolares}


def caminar(reloj: Reloj, lotes: list[list[float]], precios: list[float]) -> dict:
    """Un precio de verdad detrás de otro. El extremo contrario va antes que el cierre."""
    pnl = 0.0
    monedas = 0.0
    dolares = 0.0
    for precio in precios:
        px = float(precio or 0)
        if px <= 0:
            continue
        antes = reloj._precio
        queda = _monedas(lotes)
        sol = reloj.ver(px, queda)
        if sol is None or sol <= 1e-12:
            continue
        hecho = cobrar_tramo(lotes, sol, antes, px, lado=reloj.lado)
        pnl += hecho["pnl"]
        monedas += hecho["monedas"]
        dolares += hecho["dolares"]
    return {"pnl": pnl, "monedas": monedas, "dolares": dolares}


def _monedas(lotes: list[list[float]]) -> float:
    return sum(lote[0] for lote in lotes if lote[0] > 1e-12)


def _vender_en(
    lotes: list[list[float]], monedas: float, precio: float, lado: str = "LONG"
) -> tuple[float, float, float]:
    total = _monedas(lotes)
    if total <= 1e-12 or monedas <= 0 or precio <= 0:
        return 0.0, 0.0, 0.0
    short = str(lado or "").upper() == "SHORT"
    tomar = min(total, monedas)
    pnl = 0.0
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        parte = tomar * (lote[0] / total)
        pnl += ((lote[1] - precio) if short else (precio - lote[1])) * parte
        lote[0] -= parte
        if len(lote) > 2 and lote[2] > lote[0]:
            lote[2] = lote[0]
    return pnl, tomar, tomar * precio
