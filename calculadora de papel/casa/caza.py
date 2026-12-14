"""Caza de papel. Sala verde, un santo largo. El campamento no se enciende.

El cero absoluto es la apertura de la primera vela. No se mueve con la
Oz ni con el llenado. El vacío suena a 1,2 % por debajo. La Oz queda
0,2 % detrás del extremo. La red normal nace a 0,7 % por encima de la Oz;
la primera de cada vuelta, 0,1 % más lejos.

El engorde es la escalera vieja del semáforo (antes de Soldado/Mariscal):
paso de 0,1 %, +0,01 $ por peldaño, con arranque y tope por color.
En paz (pierna chica): rojo 0,20→tope 0,50; amarillo 0,30→0,80; verde 0,50→1,00.
No hay «arma» aparte: el primer peldaño ya es el arranque.
El registro no se reinicia al tocar Oz ni red: si iba en 0,29, el siguiente
peldaño es 0,30. Solo la sangre del lado contrario lo resetea. Si ya tocó
el tope, cada 0,1 % más engorda solo con el máximo.

Cuando la red se activa, la sangre se aleja un 0,1 % (dial). La cuenta
del engorde de sangre sigue mirando la sangre base.

Una vuelta empieza cuando la caza arma desde el vacío y acaba cuando
una red cobra. La primera compra de esa vuelta nace PRIMERA_RED_EXTRA
(0,1 %) más lejos que el hueco vivo: con los diales de siempre, 0,8 %
en vez de 0,7 %. Si la sangre apaga la red y la misma vuelta vuelve a
comprar, esa roja nace a la distancia normal (el hueco, sin el extra).
El extra no se acumula: la vuelta siguiente lo suma otra vez encima del
hueco de ese momento, y nada más.

Cada vez que una red cobra, el hueco y el engorde crecen 0,1 %. El
engorde nunca cuenta el extra: sigue mirando la distancia normal.
En el corto se puede nacer a 0,8 y asumir 0,7; ese lado sigue pendiente.
"""

from __future__ import annotations

VACIO = 0.012
SANGRE = 0.012
OZ_GAP = 0.002
RED = 0.007
PASO = 0.001
PASO_SANGRE_ALEJA = 0.001
PASO_RED_ALEJA = 0.001
# La primera roja de cada vuelta. No se guarda: se suma al hueco vivo y se olvida.
PRIMERA_RED_EXTRA = 0.001
INCREMENTO_ENGORDE = 0.01

# Sala en paz (pierna < 100 $). Fuente: doctrina semáforo del Monarca (2026-08-31).
SALAS_ENGORDE = {
    "rojo": {"inicio": 0.20, "incremento": 0.01, "tope": 0.50},
    "amarillo": {"inicio": 0.30, "incremento": 0.01, "tope": 0.80},
    "verde": {"inicio": 0.50, "incremento": 0.01, "tope": 1.00},
}


def tabla_sala(sala: str) -> dict:
    nombre = str(sala or "rojo").strip().lower()
    if nombre not in SALAS_ENGORDE:
        nombre = "rojo"
    return dict(SALAS_ENGORDE[nombre])


def mordida(inicio: float, incremento: float, tope: float, indice: int) -> float:
    """Índice 1 = primer peldaño. No pasa del tope del color."""
    if indice < 1:
        return 0.0
    crudo = float(inicio) + float(incremento) * (indice - 1)
    return min(float(tope), crudo)


def masa_de_peldaños(
    pasos: int,
    inicio: float,
    incremento: float,
    tope: float,
) -> float:
    n = max(0, int(pasos))
    return sum(mordida(inicio, incremento, tope, i) for i in range(1, n + 1))


class Cazador:
    def __init__(
        self,
        wake: float,
        *,
        vacio: float | None = None,
        sangre: float | None = None,
        oz_gap: float | None = None,
        red: float | None = None,
        red_engorde: float | None = None,
        sala: str | None = None,
        engorde_inicio: float | None = None,
        engorde_incremento: float | None = None,
        engorde_tope: float | None = None,
        paso: float | None = None,
        paso_sangre_aleja: float | None = None,
        paso_red_aleja: float | None = None,
        primera_red_extra: float | None = None,
        # Compat: diales viejos ignorados (ya no hay arma fija).
        masa: float | None = None,
        engorde: float | None = None,
    ) -> None:
        del masa, engorde
        self.wake = float(wake or 0)
        if self.wake <= 0:
            raise ValueError("La apertura de la caza no sirve.")
        self.vacio = VACIO if vacio is None else float(vacio)
        self.sangre_base = SANGRE if sangre is None else float(sangre)
        self.oz_gap = OZ_GAP if oz_gap is None else float(oz_gap)
        self.red_base = RED if red is None else float(red)
        self.red_engorde_base = self.red_base if red_engorde is None else float(red_engorde)
        self.sala = str(sala or "rojo").strip().lower()
        if self.sala not in SALAS_ENGORDE:
            self.sala = "rojo"
        base = tabla_sala(self.sala)
        self.engorde_inicio = base["inicio"] if engorde_inicio is None else float(engorde_inicio)
        self.engorde_incremento = (
            base["incremento"] if engorde_incremento is None else float(engorde_incremento)
        )
        self.engorde_tope = base["tope"] if engorde_tope is None else float(engorde_tope)
        self.paso_engorde = PASO if paso is None else float(paso)
        self.paso_sangre_aleja = (
            PASO_SANGRE_ALEJA if paso_sangre_aleja is None else float(paso_sangre_aleja)
        )
        self.paso_red_aleja = PASO_RED_ALEJA if paso_red_aleja is None else float(paso_red_aleja)
        self.primera_red_extra = (
            PRIMERA_RED_EXTRA if primera_red_extra is None else float(primera_red_extra)
        )
        if self.vacio <= 0 or self.vacio >= 1:
            raise ValueError("El vacío de la caza no sirve.")
        if self.sangre_base <= 0 or self.sangre_base >= 1:
            raise ValueError("La sangre de la caza no sirve.")
        if self.oz_gap < 0 or self.oz_gap >= 1:
            raise ValueError("La Oz de la caza no sirve.")
        if self.red_base <= 0 or self.red_base >= 1:
            raise ValueError("La red de la caza no sirve.")
        if self.red_engorde_base <= 0 or self.red_engorde_base >= 1:
            raise ValueError("La red del engorde no sirve.")
        if self.engorde_inicio <= 0:
            raise ValueError("El arranque del engorde tiene que ser positivo.")
        if self.engorde_incremento < 0:
            raise ValueError("El incremento del engorde no puede ser negativo.")
        if self.engorde_tope < self.engorde_inicio:
            raise ValueError("El tope del engorde no puede ser menor que el arranque.")
        if self.paso_engorde <= 0 or self.paso_engorde >= 1:
            raise ValueError("El paso del engorde no sirve.")
        if self.paso_sangre_aleja < 0 or self.paso_sangre_aleja >= 1:
            raise ValueError("El paso de la sangre que se aleja no sirve.")
        if self.paso_red_aleja < 0 or self.paso_red_aleja >= 1:
            raise ValueError("El paso de la red que se aleja no sirve.")
        if self.primera_red_extra < 0 or self.primera_red_extra >= 1:
            raise ValueError("El extra de la primera red no sirve.")
        self.campana = self.wake * (1.0 - self.vacio)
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
        self.sangre = self.sangre_base
        self.red_gap = self.red_base
        self.red_engorde = self.red_engorde_base
        # Distancia real de la roja que está (o estuvo) puesta. El hecho la cuenta así.
        self.red_distancia = 0.0
        # True solo desde que arma el vacío hasta la primera compra de esa vuelta.
        self._primera_de_vuelta = False
        self.escalones_red = 0
        # Índice del próximo peldaño de engorde (1 = arranque). Sigue tras Oz/red.
        self.siguiente_peldaño = 1

    @property
    def sangre_para_engorde(self) -> float:
        return self.sangre_base

    @property
    def red_para_engorde(self) -> float:
        return self.red_engorde

    def mismos_diales(self) -> dict:
        return {
            "vacio": self.vacio,
            "sangre": self.sangre_base,
            "oz_gap": self.oz_gap,
            "red": self.red_base,
            "red_engorde": self.red_engorde_base,
            "sala": self.sala,
            "engorde_inicio": self.engorde_inicio,
            "engorde_incremento": self.engorde_incremento,
            "engorde_tope": self.engorde_tope,
            "paso": self.paso_engorde,
            "paso_sangre_aleja": self.paso_sangre_aleja,
            "paso_red_aleja": self.paso_red_aleja,
            "primera_red_extra": self.primera_red_extra,
        }

    def _reset_engorde(self) -> None:
        """Solo la sangre del lado contrario reinicia la escalera."""
        self.siguiente_peldaño = 1

    def _mordida_en(self, indice: int) -> float:
        return mordida(self.engorde_inicio, self.engorde_incremento, self.engorde_tope, indice)

    def _saco_desde_cursor(self, pasos: int) -> float:
        n = max(0, int(pasos))
        inicio = int(self.siguiente_peldaño)
        return sum(self._mordida_en(inicio + i) for i in range(n))

    def _avanzar_engorde(self, pasos: int) -> None:
        n = max(0, int(pasos))
        if n:
            self.siguiente_peldaño = int(self.siguiente_peldaño) + n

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
                self._primera_de_vuelta = True
        elif self.armado and self.extremo > 0 and bajo < self.extremo - self.extremo * 1e-12:
            self._sentar(bajo, f)

        hechos: list[dict] = []
        if self.lleno and self.red_viva and self._es_sangre(bajo, self.fill_px):
            self.red_viva = False
            self.matadas += 1
            self._reset_engorde()
            hechos.append({"tipo": "sangre", "distancia": self.sangre, "engorde": self.sangre_para_engorde})

        if self.lleno and self.red_viva and alto >= self.red * (1.0 - 1e-12):
            hechos.append(self._hecho_red())
            self._cobrar()
            return hechos

        if self.armado and not self.red_viva and cierre >= self.oz * (1.0 - 1e-12):
            pasos = self._pasos_de_masa(self.extremo)
            self.masa = self._masa(self.extremo, f)
            falta = self.masa - self.masa_puesta
            if falta > 1e-8:
                precio = self.oz
                self.masa_puesta = self.masa
                self.ultima = falta
                self.compras += 1
                self.lleno = True
                self.fill_px = precio
                self._poner_red(precio)
                self._avanzar_engorde(pasos)
                if f > 1.0 + 1e-12 and self._pasos(self.extremo) > 0:
                    self.uso_campo = True
                if self._es_sangre(bajo, precio):
                    self.red_viva = False
                    self.matadas += 1
                    self._reset_engorde()
                    hechos.append(
                        {"tipo": "sangre", "distancia": self.sangre, "engorde": self.sangre_para_engorde}
                    )
                else:
                    self._activar_red()
                hechos.append({"tipo": "toma", "dolares": falta, "precio": precio})
                if self.red_viva and cierre >= self.red * (1.0 - 1e-12):
                    hechos.append(self._hecho_red())
                    self._cobrar()
        return hechos

    def _distancia_de_red(self) -> float:
        """Hueco vivo, más el extra si esta compra abre la vuelta. El extra no se guarda."""
        extra = self.primera_red_extra if self._primera_de_vuelta else 0.0
        return min(0.99, self.red_gap + extra)

    def _poner_red(self, precio: float) -> None:
        self.red_distancia = self._distancia_de_red()
        self._primera_de_vuelta = False
        self.red = precio * (1.0 + self.red_distancia)

    def _hecho_red(self) -> dict:
        return {
            "tipo": "red",
            "precio": self.red,
            "distancia": self.red_distancia,
            "engorde": self.red_para_engorde,
        }

    def _activar_red(self) -> None:
        self.red_viva = True
        if self.paso_sangre_aleja > 0:
            self.sangre = min(0.99, self.sangre + self.paso_sangre_aleja)

    def _es_sangre(self, bajo: float, llenado: float) -> bool:
        if llenado <= 0:
            return False
        return bajo <= llenado * (1.0 - self.sangre) * (1.0 + 1e-12)

    def _sentar(self, bajo: float, factor: float) -> None:
        self.extremo = bajo
        self.oz = bajo * (1.0 + self.oz_gap)
        self.masa = self._masa(bajo, factor)

    def _pasos(self, extremo: float) -> int:
        if self.campana <= 0 or extremo <= 0:
            return 0
        extra = (self.campana - extremo) / self.campana
        if extra <= 1e-12:
            return 0
        return int(extra / self.paso_engorde + 1e-9)

    def _pasos_de_masa(self, extremo: float) -> int:
        """Al armar, el primer peldaño ya cuenta. No avanza el registro."""
        pasos = self._pasos(extremo)
        if pasos < 1:
            return 1
        return pasos

    def _factor_red_engorde(self) -> float:
        base = self.red_engorde_base
        if base <= 1e-12:
            return 1.0
        return self.red_engorde / base

    def _masa(self, extremo: float, factor: float) -> float:
        pasos = self._pasos_de_masa(extremo)
        f = factor if self._pasos(extremo) > 0 else 1.0
        # Desde el cursor vivo: si iba en 0,29, el siguiente es 0,30.
        base = self._saco_desde_cursor(pasos)
        return base * f * self._factor_red_engorde()

    def _cobrar(self) -> None:
        """La red cobró. El registro de engorde sigue; la sangre es quien lo apaga."""
        self.lleno = False
        self.armado = False
        self.red_viva = False
        self._primera_de_vuelta = False
        self.masa_puesta = 0.0
        self.ventas += 1
        self.escalones_red += 1
        if self.paso_red_aleja > 0:
            self.red_gap = min(0.99, self.red_gap + self.paso_red_aleja)
            self.red_engorde = min(0.99, self.red_engorde + self.paso_red_aleja)
