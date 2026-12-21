"""Igris de papel. El oficio nuevo. El campamento no se enciende.

Solo el inverso de BTC. No toca a los Santos y no vende la moneda
en spot.

Dos modos:
- Legado (``ver(precio)``): espera el paso de BTC y mueve el neto que
  cambió de mano desde el paso anterior (``tomo`` / ``solto``).
- Meta por escalones + ola + masa mental (``ver_meta(...)``): lee la
  exposición total (``real + masa_mental``), decide el escalón según la
  razón contra el margen base (con histéresis de subida/bajada), aplica
  la ola / desinflador (corte a 0 al caer X % desde el pico; reapertura
  al volver a tocar el pico), y ajusta solo la diferencia hacia la meta.
  Un salto de varios pasos de BTC no multiplica la posición.
"""

from __future__ import annotations

_EPS = 1e-9
_RAZON_TOPE = 999.0


class Igris:
    def __init__(
        self,
        ancla: float,
        paso: float = 0.01,
        *,
        fr: float = 1.0,
        usar_mental: bool = True,
        usar_ola: bool = True,
        ola_caida: float = 0.10,
        sube_1: float = 1.00,
        baja_1: float = 0.80,
        pct_1: float = 0.50,
        sube_2: float = 2.00,
        baja_2: float = 1.50,
        pct_2: float = 0.80,
        sube_3: float = 4.00,
        baja_3: float = 3.00,
        pct_3: float = 1.00,
        min_ajuste_usd: float = 0.0,
        peaje: float = 0.0,
        base_margen: str = "billetera",
    ) -> None:
        self.ancla = float(ancla or 0)
        self.paso = max(0.0, float(paso or 0))
        self.fr = max(0.0, float(fr if fr is not None else 1.0))
        self.usar_mental = bool(usar_mental)
        self.usar_ola = bool(usar_ola)
        self.ola_caida = max(1e-6, min(0.99, float(ola_caida if ola_caida is not None else 0.10)))

        # Escalones ordenados y con histéresis segura (baja <= sube).
        s1 = max(0.0, float(sube_1))
        s2 = max(s1, float(sube_2))
        s3 = max(s2, float(sube_3))
        self.sube_1, self.baja_1, self.pct_1 = s1, max(0.0, min(s1, float(baja_1))), max(0.0, float(pct_1))
        self.sube_2, self.baja_2, self.pct_2 = s2, max(0.0, min(s2, float(baja_2))), max(0.0, float(pct_2))
        self.sube_3, self.baja_3, self.pct_3 = s3, max(0.0, min(s3, float(baja_3))), max(0.0, float(pct_3))

        self.min_ajuste_usd = max(0.0, float(min_ajuste_usd or 0.0))
        self.peaje = max(0.0, float(peaje or 0.0))
        self.base_margen = str(base_margen or "billetera").strip().lower()

        self.lado: str | None = None
        self.cara = 0.0
        self.entrada = 0.0
        self.realizado = 0.0
        self.comisiones = 0.0
        self.pasos = 0
        self.pendiente = 0.0
        self.beru_sigue = True

        # Estado vivo del modo meta (escalones + ola + masa mental).
        self.modo_meta = False
        self.escalon = 0
        self.pct_escalon = 0.0
        self.razon = 0.0
        self.margen_base = 0.0
        self.real_neto = 0.0
        self.masa_mental = 0.0
        self.exposicion = 0.0
        self.meta_lado: str | None = None
        self.meta_cara = 0.0

        # Ola / desinflador (rescatado de escudo_dual/desinflar.py).
        self.ola_pico = 0.0
        self.ola_valle = 0.0
        self.ola_cresta = 0.0
        self.ola_alza = 0.0
        self.ola_lado = 0
        self.ola_cortada = False
        self.ola_engordes = 0
        self.ola_desengordes = 0

    def tomo(self, dolares: float) -> None:
        """Beru tomó moneda. El paso de BTC todavía no lo mueve."""
        self.pendiente += float(dolares or 0)

    def solto(self, dolares: float) -> None:
        """Beru soltó moneda. Tampoco se mueve hasta que suene el paso."""
        self.pendiente -= float(dolares or 0)

    def ver(self, precio: float) -> float:
        """Modo legado: si BTC cruzó un paso, mueve el neto una sola vez.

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
        if abs(neto) <= _EPS:
            return 0.0
        if neto > 0:
            hecho, _ = self._ajustar("short", neto, nivel)
            return hecho
        hecho, _ = self._ajustar("long", -neto, nivel)
        return hecho

    def _actualizar_escalon(self, razon: float) -> tuple[int, float]:
        while True:
            if self.escalon == 0 and razon >= self.sube_1:
                self.escalon = 1
            elif self.escalon == 1 and razon >= self.sube_2:
                self.escalon = 2
            elif self.escalon == 2 and razon >= self.sube_3:
                self.escalon = 3
            else:
                break
        while True:
            if self.escalon == 3 and razon < self.baja_3:
                self.escalon = 2
            elif self.escalon == 2 and razon < self.baja_2:
                self.escalon = 1
            elif self.escalon == 1 and razon < self.baja_1:
                self.escalon = 0
            else:
                break
        pct = (0.0, self.pct_1, self.pct_2, self.pct_3)[self.escalon]
        self.pct_escalon = pct
        return self.escalon, pct

    def _actualizar_ola(self, cruzado: float) -> tuple[float, bool]:
        """Actualiza la ola. Devuelve ``(fraccion, corto_ahora)``."""
        if not self.usar_ola:
            self.ola_cortada = False
            masa = abs(float(cruzado or 0.0))
            self.ola_pico = max(self.ola_pico, masa) if masa > _EPS else 0.0
            self.ola_lado = 1 if cruzado > _EPS else (-1 if cruzado < -_EPS else 0)
            return 1.0, False

        masa = abs(float(cruzado or 0.0))
        signo = 1 if cruzado > _EPS else (-1 if cruzado < -_EPS else 0)
        umbral = self.ola_caida
        corto_ahora = False

        if signo == 0 or (self.ola_lado and signo != self.ola_lado):
            self.ola_cortada = False
            self.ola_pico = masa
            self.ola_valle = masa
            self.ola_cresta = 0.0
            self.ola_alza = 0.0
            self.ola_lado = signo
            self.ola_engordes = 0
            self.ola_desengordes = 0
            return 1.0, False

        if not self.ola_cortada:
            self.ola_lado = signo
            if masa >= self.ola_pico:
                self.ola_pico = masa
            if self.ola_pico > _EPS and masa <= self.ola_pico * (1.0 - umbral) + 1e-12:
                self.ola_cortada = True
                self.ola_valle = masa
                self.ola_cresta = 0.0
                self.ola_alza = 0.0
                self.ola_desengordes += 1
                corto_ahora = True
                return 0.0, True
            return 1.0, False

        # Estaba cortada: solo vuelve al 100 % al tocar otra vez el pico.
        if masa >= self.ola_pico * (1.0 - 1e-12):
            self.ola_cortada = False
            self.ola_pico = masa
            self.ola_valle = masa
            self.ola_cresta = 0.0
            self.ola_alza = 0.0
            return 1.0, False

        if self.ola_cresta > _EPS and masa <= self.ola_cresta * (1.0 - umbral) + 1e-12:
            self.ola_desengordes += 1
            self.ola_valle = masa
            self.ola_cresta = 0.0
            self.ola_alza = 0.0
        elif masa < self.ola_valle:
            self.ola_valle = masa
            self.ola_cresta = 0.0
            self.ola_alza = 0.0
        else:
            base_alza = self.ola_alza if self.ola_alza > _EPS else self.ola_valle
            if base_alza > _EPS and masa >= base_alza * (1.0 + umbral) - 1e-12:
                self.ola_engordes += 1
                self.ola_alza = masa
                self.ola_cresta = masa
            elif self.ola_cresta > _EPS:
                self.ola_cresta = max(self.ola_cresta, masa)
        return 0.0, corto_ahora

    def _firmado_actual(self) -> float:
        if self.lado is None or self.cara <= _EPS:
            return 0.0
        return self.cara if self.lado == "long" else -self.cara

    def ver_meta(
        self,
        precio: float,
        *,
        real_neto_usd: float,
        mental_neto_usd: float = 0.0,
        margen_base_usd: float = 0.0,
        fr_actual: float | None = None,
    ) -> tuple[float, float, float, dict | None]:
        """Modo meta: escalones + histéresis + ola + masa mental.

        Devuelve ``(pnl, comision, volumen_usd, info_ajuste)``.
        Ajusta cuando BTC cruza un paso (``self.paso``), al subir de escalón, o de
        inmediato si la meta cayó a 0 por corte de la ola o por bajar al escalón 0.
        """
        self.modo_meta = True
        if fr_actual is not None:
            self.fr = max(0.0, float(fr_actual))
        px = float(precio or 0.0)
        if px <= 0:
            return 0.0, 0.0, 0.0, None

        real = float(real_neto_usd or 0.0)
        mental = float(mental_neto_usd or 0.0)
        exp = real + (mental if self.usar_mental else 0.0)
        base = float(margen_base_usd or 0.0)
        if base > _EPS:
            razon = min(_RAZON_TOPE, abs(exp) / base)
        else:
            razon = _RAZON_TOPE if abs(exp) > _EPS else 0.0

        self.real_neto = real
        self.masa_mental = mental
        self.exposicion = exp
        self.margen_base = base
        self.razon = razon

        escalon_antes = self.escalon
        escalon, pct_esc = self._actualizar_escalon(razon)
        subio_escalon = escalon > escalon_antes
        frac_ola, corto_ahora = self._actualizar_ola(exp)

        objetivo_abs = abs(exp) * self.fr * pct_esc * frac_ola
        if objetivo_abs <= _EPS or abs(exp) <= _EPS:
            self.meta_lado = None
            self.meta_cara = 0.0
            meta_firmada = 0.0
        elif exp > 0:
            # Beru neto largo → Igris cubre corto.
            self.meta_lado = "short"
            self.meta_cara = objetivo_abs
            meta_firmada = -objetivo_abs
        else:
            # Beru neto corto → Igris cubre largo.
            self.meta_lado = "long"
            self.meta_cara = objetivo_abs
            meta_firmada = objetivo_abs

        nivel = self._nivel(px)
        disparo_paso = nivel is not None
        if disparo_paso:
            self.pasos += 1
            self.ancla = float(nivel)

        cierre_emergencia = (
            meta_firmada == 0.0
            and self.cara > _EPS
            and (corto_ahora or escalon == 0 or self.ola_cortada)
        )
        disparo_escalon = subio_escalon and meta_firmada != 0.0 and not self.ola_cortada
        if not disparo_paso and not cierre_emergencia and not disparo_escalon:
            return 0.0, 0.0, 0.0, None

        px_exec = float(nivel) if disparo_paso else px
        actual_firmada = self._firmado_actual()
        delta = meta_firmada - actual_firmada
        vol = abs(delta)
        if vol <= _EPS:
            return 0.0, 0.0, 0.0, None
        if meta_firmada != 0.0 and vol < self.min_ajuste_usd:
            return 0.0, 0.0, 0.0, None

        lado_ord = "long" if delta > 0 else "short"
        pnl, operado = self._ajustar(lado_ord, vol, px_exec)
        fee = operado * self.peaje if self.peaje > 1e-12 else 0.0
        self.comisiones += fee
        if cierre_emergencia and self.ola_cortada:
            motivo = "ola_corte"
        elif cierre_emergencia:
            motivo = "baja_cero"
        elif disparo_paso:
            motivo = "paso_btc"
        else:
            motivo = "sube_escalon"
        info = {
            "motivo": motivo,
            "precio": px_exec,
            "orden_lado": lado_ord,
            "dolares": operado,
            "lado": self.lado or "plano",
            "cara": self.cara,
            "meta": self.meta_cara,
            "pnl": pnl,
            "comision": fee,
            "escalon": self.escalon,
            "razon": self.razon,
            "fr": round(self.fr, 4),
            "ola_cortada": self.ola_cortada,
            "ola_pico": self.ola_pico,
            "masa_mental": self.masa_mental,
            "real_neto": self.real_neto,
        }
        return pnl, fee, operado, info

    def marca(self, precio: float) -> float:
        """Ganancia abierta del inverso, en dólares, a este precio de BTC."""
        if self.lado is None or self.cara <= 1e-12 or precio <= 0:
            return 0.0
        return pnl_inverso(self.lado, self.cara, self.entrada, precio)

    def _nivel(self, precio: float) -> float | None:
        px = float(precio or 0)
        if px <= 0 or self.ancla <= 0 or self.paso >= 1:
            return None
        if self.paso <= 0:
            return px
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

    def _ajustar(self, lado: str, cara: float, precio: float) -> tuple[float, float]:
        """Mueve exactamente esa cara. No abre una segunda pata.

        Devuelve ``(realizado_usd, volumen_operado_usd)``.
        """
        if cara <= 1e-12 or precio <= 0:
            return 0.0, 0.0
        if self.lado is None or self.cara <= 1e-12:
            self.lado = lado
            self.cara = cara
            self.entrada = precio
            return 0.0, cara
        if self.lado == lado:
            self.entrada = (self.cara + cara) / (self.cara / self.entrada + cara / precio)
            self.cara += cara
            return 0.0, cara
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
        return hecho, cara


def pnl_inverso(lado: str, cara: float, entrada: float, mark: float) -> float:
    """Dólares. La cara ya es dólares. No hay moneda vendida en spot."""
    if cara <= 0 or entrada <= 0 or mark <= 0:
        return 0.0
    if lado == "long":
        return cara * (mark - entrada) / entrada
    return cara * (entrada - mark) / entrada
