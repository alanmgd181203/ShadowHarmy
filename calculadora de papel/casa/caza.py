"""Caza de papel. Sala verde, un santo largo. El campamento no se enciende.

El cero absoluto es la apertura de la primera vela. No se mueve con la
Oz ni con el llenado. El vacío suena a 1,2 % por debajo. La Oz queda
0,2 % detrás del extremo. La red queda 0,7 % por encima de la Oz.
Al armar son cinco dólares. Cada 0,2 % que el extremo corre más allá
del vacío, entra un dólar más. El campo de Iron, si ya hay bolsa y
está en sangre o masacre, multiplica ese dólar. No multiplica los cinco.

Un vivo. Este santo no abre la otra bolsa: la red corta de la sala
verde (0,8 %) no se sienta. La sangre, 1,2 % contra el llenado, se
mira antes que la red y la apaga.

La vela diaria no muestra el camino de dentro. El cierre es el último
precio: si volvió a la Oz, la compra se llena ahí. Si ese mismo cierre
ya pasó la red, la red se cobra, porque estaba en el camino hasta el
cierre. La mecha de arriba, con el cierre todavía debajo de la red,
no se cobra: pudo imprimirse antes del mínimo. Una red que ya esperaba
desde una vela anterior sí la puede tocar la mecha siguiente, salvo
que el mínimo de esa vela sea sangre.
"""

from __future__ import annotations

VACIO = 0.012
SANGRE = 0.012
OZ_GAP = 0.002
RED = 0.007
MASA = 5.0
ENGORDE = 1.0
PASO = 0.002


class Cazador:
    def __init__(self, wake: float) -> None:
        self.wake = float(wake or 0)
        if self.wake <= 0:
            raise ValueError("La apertura de la caza no sirve.")
        self.campana = self.wake * (1.0 - VACIO)
        self.lado = "LONG"
        self.armado = False
        self.lleno = False
        self.extremo = 0.0
        self.oz = 0.0
        self.red = 0.0
        self.red_viva = False
        self.fill_px = 0.0
        self.masa = 0.0
        self.masa_puesta = 0.0
        self.ultima = 0.0
        self.compras = 0
        self.ventas = 0
        self.matadas = 0
        self.uso_campo = False

    def ver(self, low: float, high: float, close: float, factor: float = 1.0) -> list[dict]:
        """Hechos de esta vela, en orden. La sangre va antes que la red."""
        bajo = float(low or 0)
        alto = float(high or 0)
        cierre = float(close or 0)
        if bajo <= 0 or alto <= 0 or cierre <= 0:
            return []
        f = float(factor or 1.0)
        if f < 1.0:
            f = 1.0
        if not self.armado and not self.lleno:
            if bajo <= self.campana * (1.0 + 1e-12):
                self._sentar(bajo, f)
                self.armado = True
        elif self.armado and self.extremo > 0 and bajo < self.extremo - self.extremo * 1e-12:
            self._sentar(bajo, f)

        hechos: list[dict] = []
        if self.lleno and self.red_viva and self._es_sangre(bajo, self.fill_px):
            self.red_viva = False
            self.matadas += 1
            hechos.append({"tipo": "sangre"})

        if self.lleno and self.red_viva and alto >= self.red * (1.0 - 1e-12):
            hechos.append({"tipo": "red", "precio": self.red})
            self._cobrar()
            return hechos

        if self.armado and not self.red_viva and cierre >= self.oz * (1.0 - 1e-12):
            self.masa = self._masa(self.extremo, f)
            falta = self.masa - self.masa_puesta
            if falta > 1e-8:
                precio = self.oz
                self.masa_puesta = self.masa
                self.ultima = falta
                self.compras += 1
                self.lleno = True
                self.fill_px = precio
                self.red = precio * (1.0 + RED)
                if f > 1.0 + 1e-12 and self._pasos(self.extremo) > 0:
                    self.uso_campo = True
                if self._es_sangre(bajo, precio):
                    self.red_viva = False
                    self.matadas += 1
                    hechos.append({"tipo": "sangre"})
                else:
                    self.red_viva = True
                hechos.append({"tipo": "toma", "dolares": falta, "precio": precio})
                if self.red_viva and cierre >= self.red * (1.0 - 1e-12):
                    hechos.append({"tipo": "red", "precio": self.red})
                    self._cobrar()
        return hechos

    def _es_sangre(self, bajo: float, llenado: float) -> bool:
        if llenado <= 0:
            return False
        return bajo <= llenado * (1.0 - SANGRE) * (1.0 + 1e-12)

    def _sentar(self, bajo: float, factor: float) -> None:
        self.extremo = bajo
        self.oz = bajo * (1.0 + OZ_GAP)
        self.masa = self._masa(bajo, factor)

    def _pasos(self, extremo: float) -> int:
        if self.campana <= 0 or extremo <= 0:
            return 0
        extra = (self.campana - extremo) / self.campana
        if extra <= 1e-12:
            return 0
        return int(extra / PASO + 1e-9)

    def _masa(self, extremo: float, factor: float) -> float:
        pasos = self._pasos(extremo)
        f = factor if pasos > 0 else 1.0
        return MASA + pasos * ENGORDE * f

    def _cobrar(self) -> None:
        """La red cerró esta vida. El cero absoluto se queda."""
        self.lleno = False
        self.armado = False
        self.red_viva = False
        self.masa_puesta = 0.0
        self.ventas += 1
