"""Iron de papel — legión por tramos y Mega Iron.

El campamento no se enciende. Copia para perder en papel.

En vez de un solo guardián lejano: Irons por tramos de subida desde un 0.
Cada tramo promedia las compras de Beru (o de la caza) de esa franja.
La Oz de masacre no es el promedio: pide al menos 1 % de ganancia sobre
la masa de ese saco, y encima pone el activador de la clase (limpia 1 %,
normal 0,7 %, difícil 0,5 %). El tamaño del tramo (p. ej. 10 %) es dial.

Si el precio cae y toca Irons, esos entran en masacre y se fusionan entre sí.
El Mega Iron no es un promedio a ciegas de las Oz: junta la masa de los
tramos vivos, pide también el 1 % de ganancia sobre esa masa y encima el
activador de la clase. Si se toca el Mega, se descarga toda la posición. Si se tocan Irons pero no
el Mega y el precio se vuelve a cazar, el Mega se repromedia con lo que
quedó. El Iron nuevo nace con 0 en la Oz que cayó, cuando Beru meta órdenes
otra vez en el nuevo 0→tramo.
"""

from __future__ import annotations

# Promesa: uno por ciento de la masa del saco.
_PROMESA = 0.01

_GAP = {
    "limpia": 0.01,
    "normal": 0.007,
    "dificil": 0.005,
}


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


def precio_masacre_base(promedio: float, monedas: float, masa_usd: float | None = None) -> float | None:
    """Precio (largo) donde cerrar ya junta el 1 % de la masa del saco."""
    px = float(promedio or 0)
    m = float(monedas or 0)
    if px <= 0 or m <= 1e-12:
        return None
    masa = float(masa_usd) if masa_usd is not None else px * m
    promesa = ganancia_de_la_masa(masa)
    if promesa is None:
        return None
    return px + promesa / m


def oz_con_activador(masacre_base: float, gap: float) -> float:
    """La Oz queda el activador (0,5 / 0,7 / 1) encima del precio de masacre."""
    base = float(masacre_base or 0)
    g = max(0.0, float(gap or 0))
    if base <= 0:
        return base
    return base * (1.0 + g)


def distancia_activador(clase: str, gaps: dict | None = None) -> float | None:
    nombre = str(clase or "").strip().lower().replace("í", "i")
    tabla = _GAP if not gaps else {**_GAP, **gaps}
    if nombre not in tabla:
        return None
    return float(tabla[nombre])


class TramoIron:
    """Un Iron de un tramo: promedia compras; Oz = masacre 1 % + activador."""

    def __init__(self, cero: float, indice: int, tramo: float, gap: float = 0.007) -> None:
        self.cero = float(cero)
        self.indice = int(indice)
        self.tramo = float(tramo)
        self.gap = float(gap)
        self.bajo = self.cero * (1.0 + self.tramo * self.indice)
        self.alto = self.cero * (1.0 + self.tramo * (self.indice + 1))
        # lotes propios: [monedas, precio_entrada]
        self.lotes: list[list[float]] = []
        self.vivo = True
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
        return precio_masacre_base(prom, self.monedas, self.masa_usd)

    @property
    def oz(self) -> float | None:
        base = self.masacre_base
        if base is None:
            return None
        return oz_con_activador(base, self.gap)

    def admite(self, precio: float) -> bool:
        px = float(precio or 0)
        if px <= 0:
            return False
        # El último tramo abierto también traga lo que se pase del techo
        # mientras no exista el siguiente.
        return px + 1e-12 >= self.bajo

    def meter(self, monedas: float, precio: float) -> None:
        m = float(monedas or 0)
        px = float(precio or 0)
        if m <= 1e-12 or px <= 0 or not self.vivo or self.cobrado:
            return
        self.lotes.append([m, px])

    def toca(self, precio: float) -> bool:
        oz = self.oz
        if oz is None or not self.vivo or self.cobrado:
            return False
        return float(precio or 0) <= oz * (1.0 + 1e-12)

    def fusionar_con(self, otro: "TramoIron") -> None:
        """Absorbe otro tramo en masacre: misma Oz promedio, misma bolsa."""
        if otro is self:
            return
        self.lotes.extend([list(l) for l in otro.lotes if l[0] > 1e-12])
        otro.lotes.clear()
        otro.vivo = False
        otro.cobrado = True
        otro.en_masacre = True
        self.en_masacre = True
        self.vivo = True
        self.cobrado = False
        # El tramo fusionado cubre desde el más bajo.
        self.bajo = min(self.bajo, otro.bajo)
        self.alto = max(self.alto, otro.alto)

    def vaciar_a(self, precio: float) -> tuple[float, float, list[list[float]]]:
        """Cierra todo el tramo. Devuelve pnl, monedas, lotes cerrados [m, entrada]."""
        px = float(precio or 0)
        if px <= 0:
            return 0.0, 0.0, []
        pnl = 0.0
        tomado = 0.0
        cerrados: list[list[float]] = []
        for lote in self.lotes:
            m = lote[0]
            if m <= 1e-12:
                continue
            entrada = lote[1]
            pnl += (px - entrada) * m
            tomado += m
            cerrados.append([m, entrada])
            lote[0] = 0.0
        self.lotes.clear()
        self.vivo = False
        self.cobrado = True
        self.en_masacre = True
        return pnl, tomado, cerrados


class LegionIron:
    """Legión de Irons por tramo + Mega Iron promedio de los vivos."""

    def __init__(
        self,
        tramo: float = 0.10,
        *,
        clase: str = "normal",
        gaps: dict | None = None,
    ) -> None:
        t = float(tramo or 0)
        if t <= 0 or t >= 1:
            raise ValueError("El tramo de Iron tiene que ser un porcentaje vivo.")
        self.tramo = t
        self.gaps = None if not gaps else {str(k): float(v) for k, v in gaps.items()}
        self.cero: float | None = None
        self.tramos: list[TramoIron] = []
        self.mega_oz: float | None = None
        self.en_ola_masacre = False
        self.hubo_toque_sin_mega = False
        self.nuevo_despertado = False
        self.ultima_oz_caida: float | None = None
        self.nacio = False
        self.toco_mega = False
        self.toques = 0
        self.cerrado_monedas = 0.0
        self.ganado = 0.0
        self.nacio_t = None
        self.toque_t = None
        self.clase = "normal"
        self.gap = float(_GAP["normal"])
        self.poner_clase(clase)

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

    def _recalcular_mega(self) -> None:
        """Mega = 1 % de ganancia sobre la masa viva + el mismo activador."""
        vivos = self.vivos()
        if not vivos:
            self.mega_oz = None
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
            self.mega_oz = None
            return
        promedio = costo / monedas
        base = precio_masacre_base(promedio, monedas, costo)
        if base is None:
            self.mega_oz = None
            return
        self.mega_oz = oz_con_activador(base, self.gap)

    def fijar_cero(self, precio: float) -> None:
        px = float(precio or 0)
        if px <= 0:
            return
        self.cero = px
        self.nuevo_despertado = False

    def _indice_de(self, precio: float) -> int:
        assert self.cero is not None and self.cero > 0
        px = float(precio)
        if px <= self.cero:
            return 0
        extra = (px - self.cero) / self.cero
        return int(extra / self.tramo + 1e-12)

    def _tramo_para(self, precio: float) -> TramoIron:
        assert self.cero is not None
        indice = self._indice_de(precio)
        # Solo reutiliza tramos de ESTA ola (mismo cero). Los vivos de una
        # ola anterior guardan su Oz hasta tocarse, pero no tragan compras nuevas.
        for t in self.tramos:
            if (
                t.vivo
                and not t.cobrado
                and t.indice == indice
                and abs(t.cero - self.cero) <= 1e-9 * max(1.0, abs(self.cero))
            ):
                return t
        nuevo = TramoIron(self.cero, indice, self.tramo, gap=self.gap)
        self.tramos.append(nuevo)
        self.nacio = True
        if self.en_ola_masacre or self.hubo_toque_sin_mega:
            # Despertó uno nuevo arriba / en la ola nueva: el Mega no se
            # reescribe a ciegas hasta el próximo ciclo de caza limpio.
            self.nuevo_despertado = True
        return nuevo

    def registrar_compra(self, monedas: float, precio: float, t: int | None = None) -> None:
        m = float(monedas or 0)
        px = float(precio or 0)
        if m <= 1e-12 or px <= 0:
            return
        # Si venimos de masacre sin tocar Mega y Beru vuelve a meter: cierra la ola.
        if self.hubo_toque_sin_mega and not self.toco_mega:
            self._al_volver_a_cazar(px)
        if self.cero is None:
            # Primer 0 de la ola: el suelo / precio de la primera orden.
            self.cero = px
        tramo = self._tramo_para(px)
        tramo.meter(m, px)
        if self.nacio_t is None and t is not None:
            self.nacio_t = t
        if not self.nuevo_despertado:
            self._recalcular_mega()

    def _al_volver_a_cazar(self, precio_referencia: float) -> None:
        """Precio se volvió a cazar sin tocar Mega: Mega se repromedia; nuevo 0 = Oz caída."""
        if not self.nuevo_despertado:
            self._recalcular_mega()
        # Nuevo 0 = donde cayó la Oz de masacre (o el precio actual si no hubo).
        nuevo_cero = self.ultima_oz_caida if self.ultima_oz_caida and self.ultima_oz_caida > 0 else precio_referencia
        self.cero = float(nuevo_cero)
        self.en_ola_masacre = False
        self.hubo_toque_sin_mega = False
        self.nuevo_despertado = False
        # Los tramos cobrados quedan como historia; los vivos se reindexan
        # solo de cara a compras nuevas (siguen con su Oz hasta tocar).
        # Las compras nuevas usarán el nuevo cero.

    def ver_caida(self, precio: float, t: int | None = None) -> list[dict]:
        """Precio cae (mínimo del día). Puede tocar tramos y/o Mega."""
        px = float(precio or 0)
        if px <= 0:
            return []
        hechos: list[dict] = []
        # Primero tramos vivos cuya Oz se toca (de arriba hacia abajo).
        tocados = [tr for tr in self.vivos() if tr.toca(px)]
        if tocados:
            self.en_ola_masacre = True
            # Fusionar todos los tocados en esta caída en un solo saco de masacre.
            tocados.sort(key=lambda tr: float(tr.oz or 0), reverse=True)
            lider = tocados[0]
            lider.en_masacre = True
            for otro in tocados[1:]:
                lider.fusionar_con(otro)
            oz = lider.oz
            assert oz is not None
            pnl, tomado, _cerrados = lider.vaciar_a(oz)
            self.ganado += pnl
            self.cerrado_monedas += tomado
            self.toques += 1
            self.ultima_oz_caida = oz
            self.hubo_toque_sin_mega = True
            if t is not None:
                self.toque_t = t
            hechos.append(
                {
                    "tipo": "tramo",
                    "precio": oz,
                    "monedas": tomado,
                    "pnl": pnl,
                    "indice": lider.indice,
                }
            )
            if not self.nuevo_despertado:
                self._recalcular_mega()

        # Mega: descarga total de lo que sigue vivo.
        if self.mega_oz is not None and px <= self.mega_oz * (1.0 + 1e-12):
            total_pnl = 0.0
            total_m = 0.0
            for tr in list(self.vivos()):
                p, m, _ = tr.vaciar_a(self.mega_oz)
                total_pnl += p
                total_m += m
            if total_m > 1e-12:
                self.ganado += total_pnl
                self.cerrado_monedas += total_m
                self.toques += 1
                self.toco_mega = True
                self.hubo_toque_sin_mega = False
                self.en_ola_masacre = False
                self.ultima_oz_caida = self.mega_oz
                if t is not None:
                    self.toque_t = t
                hechos.append(
                    {
                        "tipo": "mega",
                        "precio": self.mega_oz,
                        "monedas": total_m,
                        "pnl": total_pnl,
                    }
                )
                self.mega_oz = None
        return hechos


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
        self.lado = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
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
