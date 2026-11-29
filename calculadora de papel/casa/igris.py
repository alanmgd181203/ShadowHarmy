"""Igris de papel. El oficio nuevo. El campamento no se enciende.

Solo el inverso de BTC. No toca a los Santos y no vende la moneda
en spot. Espera el paso de BTC. Cuando suena, mueve solo el neto de
lo que cambió de mano desde el paso anterior: si se tomó moneda, se
pone corto; si se soltó, se pone largo. No se pone más grande que
ese neto. Un salto de varios pasos no multiplica el neto.

Mientras el paso no ha sonado, se queda como estaba. Esa herida, si
la hay, bebe del mismo aire.
"""

from __future__ import annotations


class Igris:
    def __init__(self, ancla: float, paso: float = 0.01) -> None:
        self.ancla = float(ancla or 0)
        self.paso = float(paso or 0)
        self.lado: str | None = None
        self.cara = 0.0
        self.entrada = 0.0
        self.realizado = 0.0
        self.pasos = 0
        self.pendiente = 0.0
        self.beru_sigue = True

    def tomo(self, dolares: float) -> None:
        """Beru tomó moneda. El paso de BTC todavía no lo mueve."""
        self.pendiente += float(dolares or 0)

    def solto(self, dolares: float) -> None:
        """Beru soltó moneda. Tampoco se mueve hasta que suene el paso."""
        self.pendiente -= float(dolares or 0)

    def ver(self, precio: float) -> float:
        """Si el cierre de BTC cruzó un paso, mueve el neto una sola vez.

        Devuelve lo realizado en este latido. Cero si el paso no sonó
        o si no había nada que cerrar.
        """
        nivel = self._nivel(precio)
        if nivel is None:
            return 0.0
        self.pasos += 1
        self.ancla = nivel
        neto = self.pendiente
        self.pendiente = 0.0
        if abs(neto) <= 1e-9:
            return 0.0
        if neto > 0:
            return self._ajustar("short", neto, nivel)
        return self._ajustar("long", -neto, nivel)

    def marca(self, precio: float) -> float:
        """Ganancia abierta del inverso, en dólares, a este precio de BTC."""
        if self.lado is None or self.cara <= 1e-12 or precio <= 0:
            return 0.0
        return pnl_inverso(self.lado, self.cara, self.entrada, precio)

    def _nivel(self, precio: float) -> float | None:
        px = float(precio or 0)
        if px <= 0 or self.ancla <= 0 or self.paso <= 0 or self.paso >= 1:
            return None
        nivel = self.ancla
        ultimo = None
        if px < self.ancla:
            for _ in range(500):
                siguiente = nivel * (1.0 - self.paso)
                if px <= siguiente * (1.0 + 1e-12):
                    ultimo = siguiente
                    nivel = siguiente
                else:
                    break
            return ultimo
        for _ in range(500):
            siguiente = nivel * (1.0 + self.paso)
            if px >= siguiente * (1.0 - 1e-12):
                ultimo = siguiente
                nivel = siguiente
            else:
                break
        return ultimo

    def _ajustar(self, lado: str, cara: float, precio: float) -> float:
        """Mueve exactamente esa cara. No abre una segunda pata."""
        if cara <= 1e-12 or precio <= 0:
            return 0.0
        if self.lado is None or self.cara <= 1e-12:
            self.lado = lado
            self.cara = cara
            self.entrada = precio
            return 0.0
        if self.lado == lado:
            self.entrada = (self.cara + cara) / (self.cara / self.entrada + cara / precio)
            self.cara += cara
            return 0.0
        cerrar = min(self.cara, cara)
        hecho = pnl_inverso(self.lado, cerrar, self.entrada, precio)
        self.realizado += hecho
        self.cara -= cerrar
        sobra = cara - cerrar
        if self.cara <= 1e-12:
            self.cara = 0.0
            self.lado = None
            self.entrada = 0.0
        if sobra > 1e-12:
            self.lado = lado
            self.cara = sobra
            self.entrada = precio
        return hecho


def pnl_inverso(lado: str, cara: float, entrada: float, mark: float) -> float:
    """Dólares. La cara ya es dólares. No hay moneda vendida en spot."""
    if cara <= 0 or entrada <= 0 or mark <= 0:
        return 0.0
    if lado == "long":
        return cara * (mark - entrada) / entrada
    return cara * (entrada - mark) / entrada
