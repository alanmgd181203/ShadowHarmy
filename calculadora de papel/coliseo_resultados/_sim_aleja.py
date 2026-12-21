"""Prueba de papel: la Oz y la Red se alejan desde un viaje de 3 %.

No toca la calculadora viva. Compara LTC, un año, caza de ahora contra
la caza abierta. El alejamiento es un décimo del viaje desde el cero.
El .04 del 4 % se lee como 0,4 %.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))

import casa.coliseo as coliseo
from casa.caza import Cazador


class CazaAbierta(Cazador):
    def _viaje(self, precio: float) -> float:
        cero = float(self.cero_abs or 0) or float(self.activacion_px or 0)
        if cero <= 0 or precio <= 0:
            return 0.0
        return abs(cero - precio) / cero

    def _lejos(self, precio: float) -> float:
        viaje = self._viaje(precio)
        if viaje + 1e-12 < 0.03:
            return 0.0
        return viaje / 10.0

    def _abrir_oz(self, extremo: float) -> None:
        lejos = self._lejos(extremo)
        self.oz_gap = 0.002 if lejos <= 0 else lejos

    def _sentar_largo(self, bajo: float, factor: float) -> None:
        self._abrir_oz(bajo)
        super()._sentar_largo(bajo, factor)

    def _sentar_corto(self, alto: float, factor: float) -> None:
        self._abrir_oz(alto)
        super()._sentar_corto(alto, factor)

    def _plantar_orejas(self, ancla: float) -> None:
        lejos = self._lejos(ancla)
        super()._plantar_orejas(ancla)
        if lejos > self.red_gap:
            self.red_gap = lejos
            if self.lado == "LONG":
                self.red = ancla * (1.0 - self.red_gap)
            else:
                self.red = ancla * (1.0 + self.red_gap)
            self.red_viva = self.red > 0


def _correr(velas, abierta: bool) -> dict:
    coliseo.Cazador = CazaAbierta if abierta else Cazador
    res = coliseo.simular_velas(velas, con_igris=False, con_iron=True, con_reloj=True)
    return {
        "pnl": res.get("pnl_total"),
        "dd1": res.get("max_dd_1"),
        "compras": res.get("compras"),
        "rojas": res.get("rojas"),
        "sangres": res.get("sangres"),
        "gan_x_dolar": res.get("gan_por_dolar"),
    }


def main() -> None:
    santo = sys.argv[1] if len(sys.argv) > 1 else "LTC"
    raw = json.loads((RAIZ / "velas_1m" / "datos" / f"{santo}.json").read_text(encoding="utf-8"))
    velas = raw["velas"]
    base = _correr(velas, False)
    abierta = _correr(velas, True)
    print(santo, "ahora", base)
    print(santo, "abierta", abierta)


if __name__ == "__main__":
    main()
