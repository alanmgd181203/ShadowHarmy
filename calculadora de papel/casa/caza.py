"""Caza de papel. Dos campanas desde el vacío. El campamento no se enciende.

Doctrina del Monarca (rango · 2026-08-20/22 · papel con permiso 2026-12-14):

Wake = semilla de la gráfica (no se mueve).

Cero absoluto = referencia del metro 0,1 % para Redes y llamados de sangre.
Empieza en el wake. Solo cambia con el cobro de sangre (última orden
contraria). No se toma del último precio de la Red ni del precio actual.

Vacío = centro de DOS campanas (±1,2 %). La primera que toca el precio
elige el lado; la otra se apaga.
  · Abajo → LONG: rastrea el mínimo; Oz compra al rebote 0,2 %.
  · Arriba → SHORT: rastrea el máximo; Oz vende al retroceso 0,2 %.

Tras la Oz:
  · LONG: Red siempre 0,7 % abajo (compra más) · Sangre 1,2 % arriba.
  · SHORT: 1ª Red de la vuelta 0,8 % arriba (solo distancia); desde la 2ª, 0,7 %.
    Engorde siempre como 0,7. Sangre 1,2 % abajo.
Estirón de sangre: +0,1 % por cada 0,5 % de frente desde el Cero absoluto.

Sangre → cancela Red, cierra con callback 0,2 %. El cobro es el NUEVO vacío
(±1,2 % otra vez), el NUEVO Cero absoluto, y borra la memoria de campaña.
No rearma hasta tocar una campana nueva.

Engorde (sala rojo/amarillo/verde): peldaños de 0,1 % desde el Cero
absoluto (no desde la última Red ni desde el spot).

Red mental: si el precio sigue a favor, cada 0,1 % desde el Cero dispara
un aviso (la Oz ya camina al 0,2 % del extremo). No se mide desde la
última Red ni desde el spot.
"""

from __future__ import annotations

VACIO = 0.012
SANGRE = 0.012
OZ_GAP = 0.002
RED = 0.007
RED_CORTO = 0.008
PASO = 0.001
PASO_SANGRE_FRENTE = 0.005
PASO_SANGRE_ALEJA = 0.001
PASO_RED_ALEJA = 0.0
INCREMENTO_ENGORDE = 0.01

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

        # Wake fijo (semilla). Cero absoluto = metro de Red/Sangre (cambia con sangre).
        self.vacio_px = self.wake
        self.cero_abs = self.wake
        self.campana_abajo = 0.0
        self.campana_arriba = 0.0
        self._plantar_vacío(self.wake, nacer_marca=False)
        self.lado = ""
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
        self.activacion_px = 0.0
        self.siguiente_peldaño = 1
        self.red_mental_n = 0
        self.red_mental_px = 0.0
        self.red_mental_sig = 0.0
        self._orejas_frescas = False
        self._quieto = False
        self.espera_campanas = True

    @property
    def campana(self) -> float:
        """Compat: campana del lado largo (abajo)."""
        return self.campana_abajo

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
            "paso_sangre_frente": self.paso_sangre_frente,
            "paso_red_aleja": self.paso_red_aleja,
        }

    def _plantar_vacío(self, centro: float, *, nacer_marca: bool) -> list[dict]:
        self.vacio_px = float(centro)
        self.campana_abajo = self.vacio_px * (1.0 - self.vacio)
        self.campana_arriba = self.vacio_px * (1.0 + self.vacio)
        self.espera_campanas = True
        self.lado = ""
        if not nacer_marca:
            return []
        return [
            {
                "tipo": "vacio",
                "fase": "nace",
                "precio": self.vacio_px,
                "campana_abajo": self.campana_abajo,
                "campana_arriba": self.campana_arriba,
            }
        ]

    def _reset_campaña(self) -> None:
        self.siguiente_peldaño = 1
        self.escalones_red = 0
        self.campana_oz0 = 0.0
        self.sangre = self.sangre_base
        self.activacion_px = 0.0
        self.masa_puesta = 0.0
        self.masa = 0.0
        self.fill_px = 0.0
        self.red_mental_n = 0
        self.red_mental_px = 0.0
        self.red_mental_sig = 0.0

    def _precio_peldaño_cero(self, n: int) -> float:
        """Precio del peldaño N de 0,1 % medido desde el Cero absoluto."""
        cero = float(self.cero_abs or 0)
        if cero <= 0 or n < 1:
            return 0.0
        d = float(n) * float(self.paso_engorde)
        if self.lado == "SHORT":
            return cero * (1.0 + d)
        return cero * (1.0 - d)

    def _sincronizar_red_mental(self, extremo: float) -> None:
        n = self._pasos(extremo) if extremo > 0 else int(self.red_mental_n or 0)
        if n < 1:
            self.red_mental_px = 0.0
            self.red_mental_sig = self._precio_peldaño_cero(1)
            return
        self.red_mental_px = self._precio_peldaño_cero(n)
        self.red_mental_sig = self._precio_peldaño_cero(n + 1)

    def _avisar_red_mental(self, extremo: float) -> list[dict]:
        """Si el precio sigue a favor, cada 0,1 % desde Cero = Red mental."""
        if not (self.armado or self.lleno):
            return []
        if self.rastro in ("cierre_long", "cierre_short"):
            return []
        cero = float(self.cero_abs or 0)
        if cero <= 0 or extremo <= 0:
            return []
        n = self._pasos(extremo)
        ya = int(self.red_mental_n or 0)
        if n < 1:
            if ya < 1:
                self.red_mental_sig = self._precio_peldaño_cero(1)
            return []
        if n <= ya:
            # No retrocede el peldaño si el precio vuelve; solo refresca el siguiente.
            self.red_mental_sig = self._precio_peldaño_cero(ya + 1)
            return []
        self.red_mental_n = n
        self._sincronizar_red_mental(extremo)
        px = float(self.red_mental_px or 0)
        if px <= 0:
            return []
        return [
            {
                "tipo": "red_mental",
                "lado": self.lado or "LONG",
                "precio": px,
                "peldaño": n,
                "cero_abs": cero,
                "paso_pct": float(self.paso_engorde) * 100.0,
            }
        ]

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
                hechos.extend(self._avisar_red_mental(self.extremo))
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._llenar(f))
        elif self.armado and self.rastro == "corto" and self.extremo > 0:
            if alto > self.extremo * (1.0 + 1e-12):
                self._sentar_corto(alto, f)
                hechos.extend(self._avisar_red_mental(self.extremo))
            if cierre <= self.oz * (1.0 + 1e-12):
                hechos.extend(self._llenar(f))
        elif self.armado and self.rastro == "cierre_long" and self.extremo > 0:
            if alto > self.extremo * (1.0 + 1e-12):
                self._sentar_cierre_long(alto)
            if cierre <= self.oz * (1.0 + 1e-12):
                hechos.extend(self._cobrar())
                return hechos
        elif self.armado and self.rastro == "cierre_short" and self.extremo > 0:
            if bajo < self.extremo * (1.0 - 1e-12):
                self._sentar_cierre_short(bajo)
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._cobrar())
                return hechos

        if self.lleno and self.red_viva and not self.armado:
            if self.lado == "LONG" and bajo > 0:
                hechos.extend(self._avisar_red_mental(bajo))
            elif self.lado == "SHORT" and alto > 0:
                hechos.extend(self._avisar_red_mental(alto))
            hechos.extend(self._mirar_orejas(bajo, alto, cierre, f))

        if (
            not self._quieto
            and self.espera_campanas
            and not self.armado
            and not self.lleno
        ):
            hechos.extend(self._oir_campanas(bajo, alto, cierre, f))
        return hechos

    def _oir_campanas(self, bajo: float, alto: float, cierre: float, factor: float) -> list[dict]:
        toca_abajo = bajo <= self.campana_abajo * (1.0 + 1e-12)
        toca_arriba = alto >= self.campana_arriba * (1.0 - 1e-12)
        if not toca_abajo and not toca_arriba:
            return []
        # Misma vela: si toca las dos, gana la que esté más cerca del cierre
        # por distancia relativa; empate → abajo (largo) como desempate estable.
        if toca_abajo and toca_arriba:
            d_abajo = abs(cierre - self.campana_abajo) / self.campana_abajo
            d_arriba = abs(cierre - self.campana_arriba) / self.campana_arriba
            toca_abajo = d_abajo <= d_arriba
            toca_arriba = not toca_abajo
        hechos: list[dict] = []
        if toca_abajo:
            hechos.append(
                {
                    "tipo": "vacio",
                    "fase": "campana",
                    "lado": "LONG",
                    "precio": self.campana_abajo,
                }
            )
            self.espera_campanas = False
            self.lado = "LONG"
            self.origen = "vacio"
            self.activacion_px = self.campana_abajo
            self._sentar_largo(min(bajo, self.campana_abajo), factor)
            self.armado = True
            self.rastro = "largo"
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._llenar(factor))
                if self.lleno and self.red_viva and not self.armado:
                    hechos.extend(self._mirar_orejas(bajo, alto, cierre, factor))
            return hechos
        hechos.append(
            {
                "tipo": "vacio",
                "fase": "campana",
                "lado": "SHORT",
                "precio": self.campana_arriba,
            }
        )
        self.espera_campanas = False
        self.lado = "SHORT"
        self.origen = "vacio"
        self.activacion_px = self.campana_arriba
        self._sentar_corto(max(alto, self.campana_arriba), factor)
        self.armado = True
        self.rastro = "corto"
        if cierre <= self.oz * (1.0 + 1e-12):
            hechos.extend(self._llenar(factor))
            if self.lleno and self.red_viva and not self.armado:
                hechos.extend(self._mirar_orejas(bajo, alto, cierre, factor))
        return hechos

    def _mirar_orejas(self, bajo: float, alto: float, cierre: float, factor: float) -> list[dict]:
        if not (self.lleno and self.red_viva and not self.armado):
            return []
        frescas = self._orejas_frescas
        self._orejas_frescas = False
        long = self.lado == "LONG"
        if frescas:
            if long:
                toca_sangre = cierre >= self.sangre_px * (1.0 - 1e-12)
                toca_roja = self.red > 0 and cierre <= self.red * (1.0 + 1e-12)
            else:
                toca_sangre = self.sangre_px > 0 and cierre <= self.sangre_px * (1.0 + 1e-12)
                toca_roja = self.red > 0 and cierre >= self.red * (1.0 - 1e-12)
            px_sangre = cierre
            px_roja = cierre
        else:
            if long:
                toca_sangre = self.sangre_px > 0 and alto >= self.sangre_px * (1.0 - 1e-12)
                toca_roja = self.red > 0 and bajo <= self.red * (1.0 + 1e-12)
                px_sangre = alto
                px_roja = bajo
            else:
                toca_sangre = self.sangre_px > 0 and bajo <= self.sangre_px * (1.0 + 1e-12)
                toca_roja = self.red > 0 and alto >= self.red * (1.0 - 1e-12)
                px_sangre = bajo
                px_roja = alto
        if toca_sangre:
            return self._disparar_sangre(px_sangre, cierre)
        if toca_roja:
            return self._disparar_roja(px_roja, factor, cierre)
        return []

    def _disparar_sangre(self, activacion: float, cierre: float) -> list[dict]:
        if self.red_viva:
            self.matadas += 1
        self.red_viva = False
        self.red = 0.0
        self.sangre_px = 0.0
        self.origen = "sangre"
        self.armado = True
        if self.lado == "LONG":
            self._sentar_cierre_long(activacion)
            self.rastro = "cierre_long"
            hechos = [
                {
                    "tipo": "sangre",
                    "fase": "arma",
                    "cierra": False,
                    "lado": "LONG",
                    "distancia": self.sangre_base,
                    "precio": activacion,
                    "engorde": self.sangre_para_engorde,
                }
            ]
            if cierre <= self.oz * (1.0 + 1e-12):
                hechos.extend(self._cobrar())
            return hechos
        self._sentar_cierre_short(activacion)
        self.rastro = "cierre_short"
        hechos = [
            {
                "tipo": "sangre",
                "fase": "arma",
                "cierra": False,
                "lado": "SHORT",
                "distancia": self.sangre_base,
                "precio": activacion,
                "engorde": self.sangre_para_engorde,
            }
        ]
        if cierre >= self.oz * (1.0 - 1e-12):
            hechos.extend(self._cobrar())
        return hechos

    def _disparar_roja(self, activacion: float, factor: float, cierre: float) -> list[dict]:
        self.escalones_red += 1
        self.red_viva = False
        self.red = 0.0
        self.origen = "red"
        self.activacion_px = float(activacion)
        self.armado = True
        if self.lado == "LONG":
            self._sentar_largo(activacion, factor)
            self.rastro = "largo"
            hechos = [
                {
                    "tipo": "red_arma",
                    "lado": "LONG",
                    "precio": activacion,
                    "distancia": self.red_gap,
                    "engorde": self.red_para_engorde,
                }
            ]
            if cierre >= self.oz * (1.0 - 1e-12):
                hechos.extend(self._llenar(factor))
            return hechos
        self._sentar_corto(activacion, factor)
        self.rastro = "corto"
        hechos = [
            {
                "tipo": "red_arma",
                "lado": "SHORT",
                "precio": activacion,
                "distancia": self.red_gap,
                "engorde": self.red_para_engorde,
            }
        ]
        if cierre <= self.oz * (1.0 + 1e-12):
            hechos.extend(self._llenar(factor))
        return hechos

    def _plantar_orejas(self, ancla: float) -> None:
        extra_roja = 0.0
        if self.paso_red_aleja > 0 and self.escalones_red > 0:
            extra_roja = self.escalones_red * self.paso_red_aleja
        extra = self._estiron(ancla)
        self.sangre = min(0.99, self.sangre_base + extra)
        if self.lado == "LONG":
            # Long: oreja siempre 0,7 % (más expansiva si el dial está prendido).
            self.red_gap = min(0.99, self.red_base + extra_roja)
            self.red_engorde = self.red_engorde_base
            self.red = ancla * (1.0 - self.red_gap)
            self.sangre_px = ancla * (1.0 + self.sangre)
        else:
            # Short: 1ª Red de la vuelta a 0,8 % (solo distancia); desde la 2ª, 0,7 %.
            # El engorde siempre asume 0,7: la décima extra no es dinero.
            base_oreja = RED_CORTO if int(self.escalones_red) <= 0 else self.red_base
            self.red_gap = min(0.99, base_oreja + extra_roja)
            self.red_engorde = self.red_base
            self.red = ancla * (1.0 + self.red_gap)
            self.sangre_px = ancla * (1.0 - self.sangre)
        self.red_viva = self.red > 0
        self._orejas_frescas = True

    def _estiron(self, ancla: float) -> float:
        if self.paso_sangre_aleja <= 0 or self.paso_sangre_frente <= 0:
            return 0.0
        # Frente caminado desde la primera Oz; el % se mide con el Cero absoluto
        # (no con el último precio de la Red ni con el spot).
        cero = float(self.cero_abs or 0)
        base = float(self.campana_oz0 or 0)
        if cero <= 0 or ancla <= 0 or base <= 0:
            return 0.0
        dist = abs(ancla - base) / cero
        n = int(dist / self.paso_sangre_frente + 1e-12)
        if n <= 0:
            return 0.0
        return float(n) * self.paso_sangre_aleja

    def _llenar(self, factor: float) -> list[dict]:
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
        # Tras la primera Oz, el cursor del engorde queda en el metro 0,1 % desde Cero.
        if origen == "vacio":
            obj = self._pasos(self.extremo if self.extremo > 0 else precio)
            if obj < 1:
                obj = 1
            if int(self.siguiente_peldaño) < obj + 1:
                self.siguiente_peldaño = obj + 1
        if f > 1.0 + 1e-12 and self._pasos(self.extremo) > 0:
            self.uso_campo = True
        if origen == "red":
            self.redes += 1
        self._plantar_orejas(precio)
        tipo = "red" if origen == "red" else "toma"
        hechos = [
            {
                "tipo": tipo,
                "lado": self.lado or "LONG",
                "dolares": falta,
                "precio": precio,
                "distancia": self.red_gap if origen == "red" else self.vacio,
                "engorde": self.red_para_engorde,
            }
        ]
        # Ancla el metro mental al Cero tras la Oz (y avisa si subió de peldaño).
        hechos.extend(self._avisar_red_mental(self.extremo if self.extremo > 0 else precio))
        return hechos

    def _cobrar(self) -> list[dict]:
        """Cierra la pierna. El cobro es el nuevo vacío y el nuevo Cero absoluto."""
        precio = self.oz
        lado = self.lado or "LONG"
        self.lleno = False
        self.armado = False
        self.rastro = ""
        self.red_viva = False
        self.red = 0.0
        self.sangre_px = 0.0
        self.oz = 0.0
        self.extremo = 0.0
        self.ventas += 1
        self._quieto = True
        self._reset_campaña()
        # Última orden contraria: el cobro de sangre planta el Cero absoluto.
        self.cero_abs = float(precio)
        hechos = [
            {
                "tipo": "sangre",
                "fase": "cierra",
                "cierra": True,
                "lado": lado,
                "precio": precio,
                "distancia": self.sangre_base,
                "engorde": self.sangre_para_engorde,
                "cero_abs": self.cero_abs,
            }
        ]
        hechos.extend(self._plantar_vacío(precio, nacer_marca=True))
        return hechos

    def _sentar_largo(self, bajo: float, factor: float) -> None:
        self.extremo = bajo
        self.oz = bajo * (1.0 + self.oz_gap)
        self.masa = self._vista_masa(bajo, factor)

    def _sentar_corto(self, alto: float, factor: float) -> None:
        self.extremo = alto
        if self.oz_gap >= 1:
            self.oz = alto
        else:
            self.oz = alto * (1.0 - self.oz_gap)
        self.masa = self._vista_masa(alto, factor)

    def _sentar_cierre_long(self, alto: float) -> None:
        self.extremo = alto
        if self.oz_gap >= 1:
            self.oz = alto
        else:
            self.oz = alto * (1.0 - self.oz_gap)

    def _sentar_cierre_short(self, bajo: float) -> None:
        self.extremo = bajo
        self.oz = bajo * (1.0 + self.oz_gap)

    def _pasos(self, extremo: float) -> int:
        # Peldaños 0,1 % desde el Cero absoluto (Redes / engorde mental).
        # No desde la última Red ni desde el spot.
        ref = float(self.cero_abs or 0)
        if ref <= 0:
            ref = float(self.activacion_px or 0)
        if ref <= 0 or extremo <= 0:
            return 0
        extra = abs(ref - extremo) / ref
        if extra <= 1e-12:
            return 0
        return int(extra / self.paso_engorde + 1e-9)

    def _pasos_de_esta_compra(self, extremo: float) -> int:
        objetivo = self._pasos(extremo)
        if objetivo < 1:
            objetivo = 1
        ya = int(self.siguiente_peldaño) - 1
        # Primera Oz (desde vacío): una mordida; el cursor luego se ancla al metro del Cero.
        if ya == 0 and str(self.origen or "") == "vacio":
            return 1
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
        return self.red_engorde / base

    def _vista_masa(self, extremo: float, factor: float) -> float:
        pasos = self._pasos_de_esta_compra(extremo)
        if pasos < 1:
            return self.masa_puesta
        f = factor if self._pasos(extremo) > 0 else 1.0
        return self.masa_puesta + self._saco_desde_cursor(pasos) * f * self._factor_red_engorde()

    def _masa(self, extremo: float, factor: float) -> float:
        return max(0.0, self._vista_masa(extremo, factor) - self.masa_puesta)
