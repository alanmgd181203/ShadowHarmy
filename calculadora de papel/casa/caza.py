"""Caza de papel. Sala del semáforo, un santo largo. El campamento no se enciende.

Doctrina del Monarca (sellada 2026-08-20/22, el vivo en el rango):
todo es rastro de activación. El cero absoluto es la apertura de la
primera vela y no se mueve con la Oz ni con el llenado.

Vacío: 1,2 % por debajo del cero. Al tocarlo arma un rastro cuyo
callback (Oz) queda 0,2 % detrás del extremo. Cuando el precio vuelve
a la Oz, compra largo.

Roja, en el largo: activación 0,7 % del MISMO lado, o sea por debajo
de la Oz. Al tocarla arma otro rastro (callback 0,2 %) que COMPRA MÁS.
Se puede repetir. No es una venta.

Sangre, en el largo: activación 1,2 % del lado CONTRARIO, o sea por
encima de la Oz. Al tocarla apaga la roja que esperaba, pone a cero
la memoria del engorde y los escalones de la roja, y arma el rastro
contrario. En modo neto ese rastro CIERRA el largo. No abre un corto.

Misma vela: la sangre va primero. La oreja recién plantada en esa vela
solo mira el cierre; la que ya esperaba, la mecha.

Estirón de la sangre: +0,1 % por cada 0,5 % que el frente camina desde
la primera Oz de la campaña. La escalera de dólares sigue contando la
sangre base (sorda al estirón). Al sonar la sangre, el estirón vuelve
a cero.

La roja expansiva nace apagada, como en el vivo. La primera roja del
largo sigue en 0,7. El 0,8 del corto (engorda como 0,7) no se abre:
este papel es un solo largo. Ese 0,8 de la primera roja larga queda
en espera.

El engorde es la escalera vieja del semáforo (antes de Soldado/Mariscal):
paso de 0,1 %, +0,01 $ por peldaño, con arranque y tope por color.
En paz: rojo 0,20→tope 0,50; amarillo 0,30→0,80; verde 0,50→1,00.
No hay «arma» aparte: el primer peldaño ya es el arranque.
El registro no se reinicia al tocar Oz ni roja: si iba en 0,29, el
siguiente peldaño es 0,30. Solo la sangre lo resetea. Si ya tocó el
tope, cada 0,1 % más engorda solo con el máximo.
"""

from __future__ import annotations

VACIO = 0.012
SANGRE = 0.012
OZ_GAP = 0.002
RED = 0.007
# El vivo planta la roja corta a 0,8 y la engorda como 0,7.
# El papel no abre esa bolsa. La primera roja larga no pasa a 0,8.
RED_CORTO = 0.008
PASO = 0.001
PASO_SANGRE_FRENTE = 0.005
PASO_SANGRE_ALEJA = 0.001
# Expansiva apagada: el vivo solo la enciende con orden explícita.
PASO_RED_ALEJA = 0.0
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
        paso_sangre_frente: float | None = None,
        paso_red_aleja: float | None = None,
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
        self.paso_sangre_frente = (
            PASO_SANGRE_FRENTE if paso_sangre_frente is None else float(paso_sangre_frente)
        )
        self.paso_red_aleja = PASO_RED_ALEJA if paso_red_aleja is None else float(paso_red_aleja)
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
        if self.paso_sangre_frente < 0 or self.paso_sangre_frente >= 1:
            raise ValueError("El paso del frente de la sangre no sirve.")
        if self.paso_red_aleja < 0 or self.paso_red_aleja >= 1:
            raise ValueError("El paso de la red que se aleja no sirve.")
        self.campana = self.wake * (1.0 - self.vacio)
        self.lado = "LONG"
        self.armado = False
        self.lleno = False
        self.rastro = ""
        self.origen = ""
        self.extremo = 0.0
        self.oz = 0.0
        self.red = 0.0
        self.red_viva = False
        self.fill_px = 0.0
        self.sangre_px = 0.0
        self.masa = 0.0
        self.masa_puesta = 0.0
        self.ultima = 0.0
        self.compras = 0
        self.ventas = 0
        self.redes = 0
        self.matadas = 0
        self.uso_campo = False
        self.sangre = self.sangre_base
        self.red_gap = self.red_base
        self.red_engorde = self.red_engorde_base
        self.escalones_red = 0
        self.campana_oz0 = 0.0
        # Índice del próximo peldaño de engorde (1 = arranque). Sigue tras Oz/roja.
        self.siguiente_peldaño = 1
        self._orejas_frescas = False
        self._quieto = False

    @property
    def sangre_para_engorde(self) -> float:
        """La escalera no oye el estirón: sigue en la sangre base."""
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
            "paso_sangre_frente": self.paso_sangre_frente,
            "paso_red_aleja": self.paso_red_aleja,
        }

    def _reset_engorde(self) -> None:
        """La sangre del lado contrario reinicia la escalera y la campaña."""
        self.siguiente_peldaño = 1
        self.escalones_red = 0
        self.campana_oz0 = 0.0
        self.sangre = self.sangre_base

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
        """Hechos de esta vela. La sangre va antes que la roja."""
        try:
            return self._ver_vela(low, high, close, factor)
        finally:
            self._orejas_frescas = False
            self._quieto = False

    def _ver_vela(self, low: float, high: float, close: float, factor: float) -> list[dict]:
        bajo = float(low or 0)
        alto = float(high or 0)
        cierre = float(close or 0)
        if bajo <= 0 or alto <= 0 or cierre <= 0:
            return []
        f = float(factor or 1.0)
        if f < 1.0:
            f = 1.0
        hechos: list[dict] = []

        if self.armado and self.rastro == "largo" and self.extremo > 0:
            if bajo < self.extremo * (1.0 - 1e-12):
                self._sentar_largo(bajo, f)
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._llenar(f))
        elif self.armado and self.rastro == "cierre" and self.extremo > 0:
            if alto > self.extremo * (1.0 + 1e-12):
                self._sentar_cierre(alto)
            if cierre <= self.oz * (1.0 + 1e-12):
                hechos.extend(self._cerrar())
                return hechos

        if self.lleno and self.red_viva and not self.armado:
            hechos.extend(self._mirar_orejas(bajo, alto, cierre, f))

        if not self._quieto and not self.armado and not self.lleno and bajo <= self.campana * (1.0 + 1e-12):
            self._sentar_largo(bajo, f)
            self.armado = True
            self.rastro = "largo"
            self.origen = "vacio"
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._llenar(f))
                if self.lleno and self.red_viva and not self.armado:
                    hechos.extend(self._mirar_orejas(bajo, alto, cierre, f))
        return hechos

    def _mirar_orejas(self, bajo: float, alto: float, cierre: float, factor: float) -> list[dict]:
        """Oreja recién plantada: solo el cierre. La que ya esperaba: la mecha."""
        if not (self.lleno and self.red_viva and not self.armado):
            return []
        frescas = self._orejas_frescas
        self._orejas_frescas = False
        if frescas:
            toca_sangre = cierre >= self.sangre_px * (1.0 - 1e-12)
            toca_roja = self.red > 0 and cierre <= self.red * (1.0 + 1e-12)
            px_sangre = cierre
            px_roja = cierre
        else:
            toca_sangre = self.sangre_px > 0 and alto >= self.sangre_px * (1.0 - 1e-12)
            toca_roja = self.red > 0 and bajo <= self.red * (1.0 + 1e-12)
            px_sangre = alto
            px_roja = bajo
        if toca_sangre:
            return self._disparar_sangre(px_sangre, cierre)
        if toca_roja:
            return self._disparar_roja(px_roja, factor, cierre)
        return []

    def _disparar_sangre(self, activacion: float, cierre: float) -> list[dict]:
        """Sangre gana: apaga la roja, olvida la campaña y arma el cierre."""
        if self.red_viva:
            self.matadas += 1
        self.red_viva = False
        self.red = 0.0
        self._reset_engorde()
        self._sentar_cierre(activacion)
        self.armado = True
        self.rastro = "cierre"
        self.origen = "sangre"
        self.sangre_px = 0.0
        hechos = [
            {
                "tipo": "sangre",
                "fase": "arma",
                "cierra": False,
                "distancia": self.sangre_base,
                "precio": activacion,
                "engorde": self.sangre_para_engorde,
            }
        ]
        if cierre <= self.oz * (1.0 + 1e-12):
            hechos.extend(self._cerrar())
        return hechos

    def _disparar_roja(self, activacion: float, factor: float, cierre: float) -> list[dict]:
        """La roja se tocó: otro rastro del mismo lado, para comprar más."""
        self.escalones_red += 1
        self.red_viva = False
        self.red = 0.0
        self.origen = "red"
        self._sentar_largo(activacion, factor)
        self.armado = True
        self.rastro = "largo"
        hechos = [
            {
                "tipo": "red_arma",
                "precio": activacion,
                "distancia": self.red_gap,
                "engorde": self.red_para_engorde,
            }
        ]
        if cierre >= self.oz * (1.0 - 1e-12):
            hechos.extend(self._llenar(factor))
        return hechos

    def _plantar_orejas(self, ancla: float) -> None:
        """Tras la Oz larga: sangre arriba (1,2 % + estirón) y roja abajo."""
        extra_roja = 0.0
        if self.paso_red_aleja > 0 and self.escalones_red > 0:
            extra_roja = self.escalones_red * self.paso_red_aleja
        self.red_gap = min(0.99, self.red_base + extra_roja)
        self.red_engorde = self.red_engorde_base
        self.red = ancla * (1.0 - self.red_gap)
        extra = self._estiron(ancla)
        self.sangre = min(0.99, self.sangre_base + extra)
        self.sangre_px = ancla * (1.0 + self.sangre)
        self.red_viva = self.red > 0
        self._orejas_frescas = True

    def _estiron(self, ancla: float) -> float:
        """+tick por cada paso de frente desde la primera Oz de la campaña."""
        if self.paso_sangre_aleja <= 0 or self.paso_sangre_frente <= 0:
            return 0.0
        cero = self.campana_oz0
        if cero <= 0 or ancla <= 0:
            return 0.0
        dist = abs(ancla - cero) / cero
        n = int(dist / self.paso_sangre_frente + 1e-12)
        if n <= 0:
            return 0.0
        return float(n) * self.paso_sangre_aleja

    def _llenar(self, factor: float) -> list[dict]:
        """El callback compró. El largo sigue; se plantan sangre y roja."""
        pasos = self._pasos_de_esta_compra(self.extremo)
        if pasos < 1:
            return []
        f = factor if self._pasos(self.extremo) > 0 else 1.0
        falta = self._saco_desde_cursor(pasos) * f * self._factor_red_engorde()
        if falta <= 1e-8:
            return []
        precio = self.oz
        origen = self.origen or "vacio"
        self.masa_puesta += falta
        self.masa = self.masa_puesta
        self.ultima = falta
        self.compras += 1
        self.lleno = True
        self.fill_px = precio
        self.armado = False
        self.rastro = ""
        if self.campana_oz0 <= 0:
            self.campana_oz0 = precio
        self._avanzar_engorde(pasos)
        if f > 1.0 + 1e-12 and self._pasos(self.extremo) > 0:
            self.uso_campo = True
        if origen == "red":
            self.redes += 1
        self._plantar_orejas(precio)
        return [
            {
                "tipo": "red" if origen == "red" else "toma",
                "dolares": falta,
                "precio": precio,
                "distancia": self.red_gap if origen == "red" else self.vacio,
                "engorde": self.red_para_engorde,
            }
        ]

    def _cerrar(self) -> list[dict]:
        """El rastro contrario llenó: se cobra el largo. No nace un corto."""
        precio = self.oz
        self.lleno = False
        self.armado = False
        self.rastro = ""
        self.red_viva = False
        self.red = 0.0
        self.sangre_px = 0.0
        self.masa_puesta = 0.0
        self.masa = 0.0
        self.ventas += 1
        self.lado = "LONG"
        self._quieto = True
        return [
            {
                "tipo": "sangre",
                "fase": "cierra",
                "cierra": True,
                "precio": precio,
                "distancia": self.sangre_base,
                "engorde": self.sangre_para_engorde,
            }
        ]

    def _sentar_largo(self, bajo: float, factor: float) -> None:
        self.extremo = bajo
        self.oz = bajo * (1.0 + self.oz_gap)
        self.masa = self._vista_masa(bajo, factor)

    def _sentar_cierre(self, alto: float) -> None:
        self.extremo = alto
        if self.oz_gap >= 1:
            self.oz = alto
        else:
            self.oz = alto * (1.0 - self.oz_gap)

    def _pasos(self, extremo: float) -> int:
        if self.campana <= 0 or extremo <= 0:
            return 0
        extra = (self.campana - extremo) / self.campana
        if extra <= 1e-12:
            return 0
        return int(extra / self.paso_engorde + 1e-9)

    def _pasos_de_esta_compra(self, extremo: float) -> int:
        """Solo los peldaños nuevos. La roja, si no hay profundidad nueva, compra uno."""
        objetivo = self._pasos(extremo)
        if objetivo < 1:
            objetivo = 1
        ya = int(self.siguiente_peldaño) - 1
        delta = objetivo - ya
        if delta < 1 and self.origen == "red":
            return 1
        if delta < 1:
            return 0
        return delta

    def _factor_red_engorde(self) -> float:
        base = self.red_base
        if base <= 1e-12:
            return 1.0
        return self.red_engorde_base / base

    def _vista_masa(self, extremo: float, factor: float) -> float:
        pasos = self._pasos_de_esta_compra(extremo)
        if pasos < 1:
            return self.masa_puesta
        f = factor if self._pasos(extremo) > 0 else 1.0
        return self.masa_puesta + self._saco_desde_cursor(pasos) * f * self._factor_red_engorde()

    def _masa(self, extremo: float, factor: float) -> float:
        """Compat: lo que esta compra añadiría, sin la masa ya puesta."""
        return max(0.0, self._vista_masa(extremo, factor) - self.masa_puesta)
