"""Iron de papel — legión por tramos, Mega Iron y modo guardián único.

El campamento no se enciende. Copia para perder en papel.

En vez de un solo guardián lejano: Irons por tramos desde un 0 (o uno solo si
``solo_mega=True``). Soporta largo (``LONG``) y espejo exacto en corto (``SHORT``).

Regla de armado y disparo (cero cierres fantasma):
- Cada tramo promedia las entradas de su franja.
- ``masacre_base``: 1 % de ganancia sobre la masa del saco (``prom * 1,01`` en largo,
  ``prom * 0,99`` en corto).
- ``oz`` (activador): encima de ``masacre_base`` en largo (``* (1 + gap)``), debajo
  en corto (``* (1 - gap)``), según la clase (limpia 1 %, normal 0,7 %, difícil 0,5 %).
- **Armado:** el tramo (o el Mega) NO puede disparar mientras el precio no haya cruzado
  primero su ``oz`` (activador) a favor (``high >= oz`` en largo; ``low <= oz`` en corto).
- **Disparo:** una vez armado, si el precio retrocede y toca ``masacre_base``, descarga
  la posición al precio de ``masacre_base`` (o apertura/extremo de la vela si hubo gap,
  siempre estrictamente dentro de ``[low, high]``).
- En cada vela primero se evalúan los disparos de lo que ya venía armado, y después se
  arma con el extremo favorable (sin ambigüedad intravela).
- Si se tocan varios tramos a la vez, se fusionan en un solo saco de masacre.
- Tras un Mega Iron (o al vaciarse la posición), Iron limpia la ola y renace en la
  siguiente entrada (conservando contadores acumulados de la corrida).
"""

from __future__ import annotations

# Promesa: uno por ciento de la masa del saco.
_PROMESA = 0.01

_GAP = {
    "limpia": 0.01,
    "normal": 0.007,
    "dificil": 0.005,
}


def _norm_lado(lado: str | None) -> str:
    return "SHORT" if str(lado or "").strip().upper() == "SHORT" else "LONG"


def _clamp_fill(target: float, low: float, high: float, open_px: float | None, lado: str) -> float:
    """Asegura que el precio de ejecución siempre quede dentro de ``[low, high]``."""
    lo = min(float(low), float(high))
    hi = max(float(low), float(high))
    t = float(target)
    if lo <= t <= hi:
        return t
    if lado == "LONG":
        if t > hi:
            return max(lo, min(hi, float(open_px))) if open_px is not None else hi
        return lo
    if t < lo:
        return max(lo, min(hi, float(open_px))) if open_px is not None else lo
    return hi


def campo_de_ganancia(ganancia_frac: float) -> str:
    """Guerra, sangre o masacre según la ganancia abierta.

    Aquí «sangre» es la franja del 1 % al 5 %. No es la oreja de la caza
    (esa, en el largo, queda arriba y cierra). Doctrina del Monarca.
    """
    g = float(ganancia_frac or 0)
    if g >= 0.05:
        return "masacre"
    if g >= 0.01:
        return "sangre"
    return "guerra"


def factor_de_ganancia(ganancia_frac: float) -> float:
    nombre = campo_de_ganancia(ganancia_frac)
    if nombre == "masacre":
        return 3.0
    if nombre == "sangre":
        return 2.0
    return 1.0


def ganancia_fraccion(realizado: float, flotante: float, posicion_usd: float) -> float:
    base = abs(float(posicion_usd or 0))
    if base <= 1e-9:
        return 0.0
    return (float(realizado or 0) + float(flotante or 0)) / base


def ganancia_de_la_masa(masa_usd: float) -> float | None:
    """Cien de masa prometen uno. Es la promesa del saco, no del campo."""
    monto = max(0.0, float(masa_usd or 0))
    if monto <= 0:
        return None
    return monto * _PROMESA


def precio_masacre_base(
    promedio: float,
    monedas: float,
    masa_usd: float | None = None,
    *,
    lado: str = "LONG",
) -> float | None:
    """Precio donde cerrar ya junta el 1 % de la masa del saco."""
    px = float(promedio or 0)
    m = float(monedas or 0)
    if px <= 0 or m <= 1e-12:
        return None
    masa = float(masa_usd) if masa_usd is not None else px * m
    promesa = ganancia_de_la_masa(masa)
    if promesa is None:
        return None
    if _norm_lado(lado) == "SHORT":
        return max(1e-12, px - promesa / m)
    return px + promesa / m


def oz_con_activador(masacre_base: float, gap: float, *, lado: str = "LONG") -> float:
    """Activador (Oz): ``gap`` a favor respecto a ``masacre_base``."""
    base = float(masacre_base or 0)
    g = max(0.0, float(gap or 0))
    if base <= 0:
        return base
    if _norm_lado(lado) == "SHORT":
        return max(1e-12, base * (1.0 - g))
    return base * (1.0 + g)


def distancia_activador(clase: str, gaps: dict | None = None) -> float | None:
    nombre = str(clase or "").strip().lower().replace("í", "i")
    tabla = _GAP if not gaps else {**_GAP, **gaps}
    if nombre not in tabla:
        return None
    return float(tabla[nombre])


class TramoIron:
    """Un Iron de un tramo: promedia entradas; arma en Oz y dispara en masacre 1 %."""

    def __init__(
        self,
        cero: float,
        indice: int,
        tramo: float,
        gap: float = 0.007,
        *,
        lado: str = "LONG",
    ) -> None:
        self.lado = _norm_lado(lado)
        self.cero = float(cero)
        self.indice = int(indice)
        self.tramo = float(tramo)
        self.gap = float(gap)
        if self.lado == "SHORT":
            self.alto = self.cero * (1.0 - self.tramo * self.indice)
            self.bajo = max(0.0, self.cero * (1.0 - self.tramo * (self.indice + 1)))
        else:
            self.bajo = self.cero * (1.0 + self.tramo * self.indice)
            self.alto = self.cero * (1.0 + self.tramo * (self.indice + 1))
        # lotes propios: [monedas, precio_entrada]
        self.lotes: list[list[float]] = []
        self.vivo = True
        self.armado = False
        self.en_masacre = False
        self.cobrado = False

    @property
    def monedas(self) -> float:
        return sum(l[0] for l in self.lotes if l[0] > 1e-12)

    @property
    def promedio(self) -> float | None:
        masa = 0.0
        costo = 0.0
        for monedas, px in self.lotes:
            if monedas <= 1e-12 or px <= 0:
                continue
            masa += monedas
            costo += monedas * px
        if masa <= 1e-12:
            return None
        return costo / masa

    @property
    def masa_usd(self) -> float:
        return sum(l[0] * l[1] for l in self.lotes if l[0] > 1e-12 and l[1] > 0)

    @property
    def masacre_base(self) -> float | None:
        prom = self.promedio
        if prom is None:
            return None
        return precio_masacre_base(prom, self.monedas, self.masa_usd, lado=self.lado)

    @property
    def oz(self) -> float | None:
        """Precio activador (masacre 1 % + gap a favor)."""
        base = self.masacre_base
        if base is None:
            return None
        return oz_con_activador(base, self.gap, lado=self.lado)

    def meter(self, monedas: float, precio: float) -> None:
        m = float(monedas or 0)
        px = float(precio or 0)
        if m <= 1e-12 or px <= 0 or not self.vivo or self.cobrado:
            return
        self.lotes.append([m, px])
        # Si la nueva entrada dejó masacre_base encima/debajo del precio actual, desarma.
        base = self.masacre_base
        if self.armado and base is not None:
            if (self.lado == "LONG" and px <= base * (1.0 + 1e-12)) or (
                self.lado == "SHORT" and px >= base * (1.0 - 1e-12)
            ):
                self.armado = False

    def armar_con(self, precio_favor: float) -> bool:
        """Arma el tramo si el precio cruzó el activador (Oz) a favor."""
        if not self.vivo or self.cobrado or self.armado:
            return False
        act = self.oz
        px = float(precio_favor or 0)
        if act is None or px <= 0:
            return False
        if (self.lado == "LONG" and px >= act * (1.0 - 1e-12)) or (
            self.lado == "SHORT" and px <= act * (1.0 + 1e-12)
        ):
            self.armado = True
            return True
        return False

    def toca_disparo(self, precio_contra: float) -> bool:
        """Solo dispara si ya está armado y el precio toca ``masacre_base`` (1 %)."""
        if not self.vivo or self.cobrado or not self.armado:
            return False
        base = self.masacre_base
        px = float(precio_contra or 0)
        if base is None or px <= 0:
            return False
        if self.lado == "SHORT":
            return px >= base * (1.0 - 1e-12)
        return px <= base * (1.0 + 1e-12)

    def fusionar_con(self, otro: "TramoIron") -> None:
        """Absorbe otro tramo en masacre: misma bolsa, queda armado."""
        if otro is self:
            return
        self.lotes.extend([list(l) for l in otro.lotes if l[0] > 1e-12])
        otro.lotes.clear()
        otro.vivo = False
        otro.armado = False
        otro.cobrado = True
        otro.en_masacre = True
        self.en_masacre = True
        self.vivo = True
        self.cobrado = False
        self.armado = self.armado or otro.armado
        self.bajo = min(self.bajo, otro.bajo)
        self.alto = max(self.alto, otro.alto)

    def escalar(self, factor: float) -> None:
        """Reduce proporcionalmente las monedas del tramo (conserva promedio exacto)."""
        f = max(0.0, min(1.0, float(factor)))
        if f <= 1e-12:
            self.lotes.clear()
            self.vivo = False
            self.armado = False
            self.cobrado = True
            return
        for lote in self.lotes:
            lote[0] *= f

    def vaciar_a(self, precio: float) -> tuple[float, float, list[list[float]]]:
        """Cierra todo el tramo. Devuelve pnl, monedas, lotes cerrados [m, entrada]."""
        px = float(precio or 0)
        if px <= 0:
            return 0.0, 0.0, []
        pnl = 0.0
        tomado = 0.0
        cerrados: list[list[float]] = []
        short = self.lado == "SHORT"
        for lote in self.lotes:
            m = lote[0]
            if m <= 1e-12:
                continue
            entrada = lote[1]
            pnl += ((entrada - px) if short else (px - entrada)) * m
            tomado += m
            cerrados.append([m, entrada])
            lote[0] = 0.0
        self.lotes.clear()
        self.vivo = False
        self.armado = False
        self.cobrado = True
        self.en_masacre = True
        return pnl, tomado, cerrados


class LegionIron:
    """Legión de Irons por tramo + Mega Iron (o uno solo si ``solo_mega=True``)."""

    def __init__(
        self,
        tramo: float = 0.10,
        *,
        clase: str = "normal",
        gaps: dict | None = None,
        lado: str = "LONG",
        solo_mega: bool = False,
        mega_con_activador: bool = True,
    ) -> None:
        t = float(tramo or 0)
        if t <= 0 or t >= 1:
            raise ValueError("El tramo de Iron tiene que ser un porcentaje vivo.")
        self.lado = _norm_lado(lado)
        self.tramo = t
        self.solo_mega = bool(solo_mega)
        self.mega_con_activador = bool(mega_con_activador)
        self.gaps = None if not gaps else {str(k): float(v) for k, v in gaps.items()}
        # Contadores acumulados de toda la corrida (sobreviven al renacer de olas).
        self.toques = 0
        self.megas_tocados = 0
        self.cerrado_monedas = 0.0
        self.ganado = 0.0
        self.toque_t = None
        self.clase = "normal"
        self.gap = float(_GAP["normal"])
        # Estado de la ola activa.
        self._reiniciar_ola()
        self.poner_clase(clase)

    def _reiniciar_ola(self) -> None:
        self.cero: float | None = None
        self.tramos: list[TramoIron] = []
        self.mega_base: float | None = None
        self.mega_oz: float | None = None
        self.mega_armado: bool = False
        self.en_ola_masacre = False
        self.hubo_toque_sin_mega = False
        self.nuevo_despertado = False
        self.ultima_oz_caida: float | None = None
        self.nacio = False
        self.toco_mega = False
        self.nacio_t = None

    def limpiar_si_vacio(self) -> None:
        """Si la posición real del lado quedó en 0, limpia la ola para renacer fresca."""
        if self.nacio or self.tramos:
            self._reiniciar_ola()

    def poner_clase(self, clase: str) -> None:
        """Actualiza el activador (limpia / normal / difícil) y las Oz vivas."""
        nombre = str(clase or "").strip().lower().replace("í", "i")
        gap = distancia_activador(nombre, self.gaps)
        if gap is None:
            nombre = "normal"
            gap = distancia_activador(nombre, self.gaps) or float(_GAP["normal"])
        self.clase = nombre
        self.gap = float(gap)
        for t in self.tramos:
            if t.vivo and not t.cobrado:
                t.gap = self.gap
        if self.nacio and not self.nuevo_despertado:
            self._recalcular_mega()

    def vivos(self) -> list[TramoIron]:
        return [t for t in self.tramos if t.vivo and not t.cobrado and t.monedas > 1e-12]

    def monedas_vivas(self) -> float:
        return sum(t.monedas for t in self.vivos())

    def _recalcular_mega(self, px_ref: float | None = None) -> None:
        """Mega = 1 % de ganancia sobre la masa viva (+ activador si corresponde)."""
        vivos = self.vivos()
        if not vivos:
            self.mega_base = None
            self.mega_oz = None
            self.mega_armado = False
            return
        monedas = 0.0
        costo = 0.0
        for t in vivos:
            for m, px in t.lotes:
                if m <= 1e-12 or px <= 0:
                    continue
                monedas += m
                costo += m * px
        if monedas <= 1e-12:
            self.mega_base = None
            self.mega_oz = None
            self.mega_armado = False
            return
        promedio = costo / monedas
        base = precio_masacre_base(promedio, monedas, costo, lado=self.lado)
        if base is None:
            self.mega_base = None
            self.mega_oz = None
            self.mega_armado = False
            return
        self.mega_base = base
        self.mega_oz = oz_con_activador(base, self.gap, lado=self.lado) if self.mega_con_activador else base
        if self.mega_armado and px_ref is not None:
            if (self.lado == "LONG" and px_ref <= base * (1.0 + 1e-12)) or (
                self.lado == "SHORT" and px_ref >= base * (1.0 - 1e-12)
            ):
                self.mega_armado = False

    def fijar_cero(self, precio: float) -> None:
        px = float(precio or 0)
        if px <= 0:
            return
        self.cero = px
        self.nuevo_despertado = False

    def _indice_de(self, precio: float) -> int:
        if self.solo_mega:
            return 0
        assert self.cero is not None and self.cero > 0
        px = float(precio)
        if self.lado == "SHORT":
            if px >= self.cero:
                return 0
            extra = (self.cero - px) / self.cero
            return int(extra / self.tramo + 1e-12)
        if px <= self.cero:
            return 0
        extra = (px - self.cero) / self.cero
        return int(extra / self.tramo + 1e-12)

    def _tramo_para(self, precio: float) -> TramoIron:
        assert self.cero is not None
        indice = self._indice_de(precio)
        for t in self.tramos:
            if (
                t.vivo
                and not t.cobrado
                and t.indice == indice
                and (self.solo_mega or abs(t.cero - self.cero) <= 1e-9 * max(1.0, abs(self.cero)))
            ):
                return t
        nuevo = TramoIron(self.cero, indice, self.tramo, gap=self.gap, lado=self.lado)
        self.tramos.append(nuevo)
        self.nacio = True
        if self.en_ola_masacre or self.hubo_toque_sin_mega:
            self.nuevo_despertado = True
        return nuevo

    def registrar_compra(self, monedas: float, precio: float, t: int | None = None) -> None:
        """Registra una entrada nueva del lado de esta legión (largo o corto)."""
        m = float(monedas or 0)
        px = float(precio or 0)
        if m <= 1e-12 or px <= 0:
            return
        # Si venimos de un Mega o ya no quedan tramos vivos, renace limpio.
        if self.toco_mega or (self.nacio and not self.vivos()):
            self._reiniciar_ola()
        if self.hubo_toque_sin_mega and not self.toco_mega and not self.solo_mega:
            self._al_volver_a_cazar(px)
        if self.cero is None:
            self.cero = px
        tramo = self._tramo_para(px)
        tramo.meter(m, px)
        if self.nacio_t is None and t is not None:
            self.nacio_t = t
        if not self.nuevo_despertado:
            self._recalcular_mega(px_ref=px)

    def descontar(self, monedas: float) -> None:
        """Resta monedas cerradas por Sangre/Beru/Reloj de forma proporcional (igual promedio)."""
        quitar = float(monedas or 0)
        if quitar <= 1e-12:
            return
        total = self.monedas_vivas()
        if total <= 1e-12:
            self._reiniciar_ola()
            return
        if quitar >= total - 1e-10:
            self._reiniciar_ola()
            return
        factor = max(0.0, (total - quitar) / total)
        for tr in self.vivos():
            tr.escalar(factor)
        if not self.vivos():
            self._reiniciar_ola()
        elif not self.nuevo_despertado:
            self._recalcular_mega()

    def _al_volver_a_cazar(self, precio_referencia: float) -> None:
        """Volvió a cazar sin tocar Mega: Mega se repromedia; nuevo 0 = Oz caída."""
        if not self.nuevo_despertado:
            self._recalcular_mega(px_ref=precio_referencia)
        nuevo_cero = (
            self.ultima_oz_caida
            if self.ultima_oz_caida and self.ultima_oz_caida > 0
            else precio_referencia
        )
        self.cero = float(nuevo_cero)
        self.en_ola_masacre = False
        self.hubo_toque_sin_mega = False
        self.nuevo_despertado = False

    def ver_vela(
        self,
        low: float,
        high: float,
        t: int | None = None,
        *,
        open_px: float | None = None,
    ) -> list[dict]:
        """Evalúa una vela completa: primero dispara lo ya armado, luego arma a favor."""
        lo = min(float(low or 0), float(high or 0))
        hi = max(float(low or 0), float(high or 0))
        if lo <= 0 or hi <= 0 or not self.nacio or self.toco_mega:
            return []
        vivos_ini = self.vivos()
        if not vivos_ini:
            return []

        precio_contra = lo if self.lado == "LONG" else hi
        precio_favor = hi if self.lado == "LONG" else lo
        hechos: list[dict] = []

        # 1) Disparos de tramos que YA venían armados antes de esta vela.
        tocados = [tr for tr in vivos_ini if tr.toca_disparo(precio_contra)]
        if tocados:
            self.en_ola_masacre = True
            tocados.sort(
                key=lambda tr: float(tr.masacre_base or 0),
                reverse=(self.lado == "LONG"),
            )
            lider = tocados[0]
            lider.en_masacre = True
            for otro in tocados[1:]:
                lider.fusionar_con(otro)
            target = lider.masacre_base
            assert target is not None
            px_exec = _clamp_fill(target, lo, hi, open_px, self.lado)
            pnl, tomado, _cerrados = lider.vaciar_a(px_exec)
            if tomado > 1e-12:
                self.ganado += pnl
                self.cerrado_monedas += tomado
                self.toques += 1
                self.ultima_oz_caida = px_exec
                self.hubo_toque_sin_mega = not self.solo_mega
                if t is not None:
                    self.toque_t = t
                hechos.append(
                    {
                        "tipo": "mega" if self.solo_mega else "tramo",
                        "lado": self.lado,
                        "precio": px_exec,
                        "monedas": tomado,
                        "pnl": pnl,
                        "indice": lider.indice,
                    }
                )
                if self.solo_mega:
                    self.megas_tocados += 1
                    self.toco_mega = True
                    self.mega_armado = False
                    self.mega_base = None
                    self.mega_oz = None
                    return hechos
            if not self.nuevo_despertado:
                self._recalcular_mega()

        # 2) Disparo del Mega Iron (si ya venía armado y aún quedan tramos vivos).
        if self.mega_armado and self.mega_base is not None and self.vivos():
            mega_toca = (
                precio_contra <= self.mega_base * (1.0 + 1e-12)
                if self.lado == "LONG"
                else precio_contra >= self.mega_base * (1.0 - 1e-12)
            )
            if mega_toca:
                px_exec = _clamp_fill(self.mega_base, lo, hi, open_px, self.lado)
                total_pnl = 0.0
                total_m = 0.0
                for tr in list(self.vivos()):
                    p, m, _ = tr.vaciar_a(px_exec)
                    total_pnl += p
                    total_m += m
                if total_m > 1e-12:
                    self.ganado += total_pnl
                    self.cerrado_monedas += total_m
                    self.toques += 1
                    self.megas_tocados += 1
                    self.toco_mega = True
                    self.hubo_toque_sin_mega = False
                    self.en_ola_masacre = False
                    self.mega_armado = False
                    self.ultima_oz_caida = px_exec
                    if t is not None:
                        self.toque_t = t
                    hechos.append(
                        {
                            "tipo": "mega",
                            "lado": self.lado,
                            "precio": px_exec,
                            "monedas": total_m,
                            "pnl": total_pnl,
                        }
                    )
                    self.mega_base = None
                    self.mega_oz = None
                    return hechos

        # 3) Armado con el extremo favorable de esta vela (listo para la siguiente).
        for tr in self.vivos():
            tr.armar_con(precio_favor)
        if not self.mega_armado and self.mega_oz is not None:
            if (self.lado == "LONG" and precio_favor >= self.mega_oz * (1.0 - 1e-12)) or (
                self.lado == "SHORT" and precio_favor <= self.mega_oz * (1.0 + 1e-12)
            ):
                self.mega_armado = True

        return hechos

    def ver_caida(self, precio: float, t: int | None = None) -> list[dict]:
        """Compatibilidad: evalúa una vela degenerada ``[precio, precio]``."""
        return self.ver_vela(precio, precio, t)


def cerrar_lotes_por_monedas(lotes: list[list[float]], cuanto: float, precio: float) -> tuple[float, float]:
    """Cierra monedas del libro compartido (FIFO). Para alinear viaje/Beru."""
    queda = float(cuanto or 0)
    px = float(precio or 0)
    if queda <= 1e-12 or px <= 0:
        return 0.0, 0.0
    pnl = 0.0
    tomado = 0.0
    for lote in lotes:
        if queda <= 1e-12:
            break
        while len(lote) < 2:
            lote.append(0.0)
        puedo = min(lote[0], queda)
        if puedo <= 1e-12:
            continue
        pnl += (px - lote[1]) * puedo
        lote[0] -= puedo
        if len(lote) >= 3:
            lote[2] = max(0.0, lote[2] - puedo)
        queda -= puedo
        tomado += puedo
    return pnl, tomado


# --- Compat: nombres viejos que aún importan puertas/pruebas ---

def marcar_condena(lotes: list[list[float]]) -> float:
    total = 0.0
    for lote in lotes:
        while len(lote) < 3:
            lote.append(0.0)
        lote[2] = lote[0] if lote[0] > 1e-12 else 0.0
        total += lote[2]
    return total


def cerrar_condenadas(lotes: list[list[float]], cuanto: float, precio: float) -> tuple[float, float]:
    return cerrar_lotes_por_monedas(lotes, cuanto, precio)


# Iron viejo (un solo guardián) — se mantiene por si una prueba suelta lo pide.
class Iron:
    """Compat del guardián único. La racha nueva usa LegionIron."""

    def __init__(self, lado: str, clase: str, meta: float, gaps: dict | None = None) -> None:
        self.lado = _norm_lado(lado)
        self.clase = str(clase or "").strip().lower().replace("í", "i")
        self.meta = float(meta or 0)
        self.gaps = None if not gaps else {str(k): float(v) for k, v in gaps.items()}
        self.gap = distancia_activador(self.clase, self.gaps)
        self.extremo: float | None = None
        self.oz: float | None = None
        self.nacido = False
        self.tocada = False
        self.beru_sigue = True
        self.condenadas: float | None = None

    def ver(self, precio: float, monedas: float | None = None) -> bool:
        if self.gap is None or self.meta <= 0 or self.tocada:
            return False
        px = float(precio or 0)
        if px <= 0:
            return False
        if not self.nacido:
            if self._distancia(px) + 1e-12 < self.gap:
                return False
            self._sentar(px)
            self._mirar_condena(monedas)
            return False
        if self._extremo_nuevo(px):
            self._sentar(px)
            return False
        if self.oz is not None and self._toca(px):
            self.tocada = True
            return True
        return False

    def a_cerrar(self, cantidad: float) -> float | None:
        if not self.tocada:
            return None
        c = float(cantidad or 0)
        if c <= 1e-12:
            return 0.0
        if self.condenadas is None:
            return c
        return min(c, self.condenadas)

    def _mirar_condena(self, monedas: float | None) -> None:
        if monedas is None or self.condenadas is not None:
            return
        monto = float(monedas)
        if monto < -1e-12:
            return
        self.condenadas = max(0.0, monto)

    def _distancia(self, px: float) -> float:
        if self.lado == "LONG":
            return (px - self.meta) / self.meta
        return (self.meta - px) / self.meta

    def _sentar(self, px: float) -> None:
        self.nacido = True
        self.extremo = px
        if self.lado == "LONG":
            self.oz = px * (1.0 - self.gap)
        else:
            self.oz = px * (1.0 + self.gap)

    def _extremo_nuevo(self, px: float) -> bool:
        assert self.extremo is not None
        paso = self.extremo * 1e-15
        if self.lado == "LONG":
            return px > self.extremo + paso
        return px < self.extremo - paso

    def _toca(self, px: float) -> bool:
        assert self.oz is not None
        if self.lado == "LONG":
            return px <= self.oz * (1.0 + 1e-12)
        return px >= self.oz * (1.0 - 1e-12)
