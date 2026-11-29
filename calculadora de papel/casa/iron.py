"""Iron de papel. Copia del guardián apagado. El campamento no se enciende.

No abre redes y no suelta por tramos. Nace cuando el precio ya se alejó
del suelo quieto: uno por ciento si la subida fue limpia, 0,7 si fue
normal, 0,5 si fue difícil. Desde ahí persigue. Si el precio regresa y
lo toca, cierra solo lo que estaba condenado al nacer. Lo que Beru mete
después se queda. Beru no se apaga.

El campo se mide contra lo que todavía está, no contra la pierna vieja.
Menos de uno por ciento es guerra. De uno a cinco, sangre. De cinco para
arriba, masacre. La escalera de la cinta no cambia de paso: la caza no está.
"""

from __future__ import annotations

_GAP = {
    "limpia": 0.01,
    "normal": 0.007,
    "dificil": 0.005,
}


def distancia_activador(clase: str) -> float | None:
    nombre = str(clase or "").strip().lower().replace("í", "i")
    return _GAP.get(nombre)


class Iron:
    def __init__(self, lado: str, clase: str, meta: float) -> None:
        self.lado = "SHORT" if str(lado or "").upper() == "SHORT" else "LONG"
        self.clase = str(clase or "").strip().lower().replace("í", "i")
        self.meta = float(meta or 0)
        self.gap = distancia_activador(self.clase)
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


def marcar_condena(lotes: list[list[float]]) -> float:
    """Lo que está ahora queda condenado. Lo que entre después, no."""
    total = 0.0
    for lote in lotes:
        while len(lote) < 3:
            lote.append(0.0)
        lote[2] = lote[0] if lote[0] > 1e-12 else 0.0
        total += lote[2]
    return total


def cerrar_condenadas(lotes: list[list[float]], cuanto: float, precio: float) -> tuple[float, float]:
    """Cierra solo la marca. Devuelve la ganancia y las monedas cerradas."""
    queda = float(cuanto or 0)
    if queda <= 1e-12 or precio <= 0:
        return 0.0, 0.0
    pnl = 0.0
    tomado = 0.0
    for lote in lotes:
        if queda <= 1e-12:
            break
        while len(lote) < 3:
            lote.append(0.0)
        puedo = min(lote[0], lote[2], queda)
        if puedo <= 1e-12:
            continue
        pnl += (precio - lote[1]) * puedo
        lote[0] -= puedo
        lote[2] -= puedo
        queda -= puedo
        tomado += puedo
    return pnl, tomado


def ganancia_fraccion(realizado: float, flotante: float, posicion_usd: float) -> float:
    base = abs(float(posicion_usd or 0))
    if base <= 1e-9:
        return 0.0
    return (float(realizado or 0) + float(flotante or 0)) / base


def campo_de_ganancia(ganancia_frac: float) -> str:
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
