"""Lo que la pantalla ve de una racha de un minuto.

La cuenta camina cada vela. Aquí no se vuelve a calcular: solo se guarda
el estado, flaco, y se arma el tramo que ella pide.
Doctrina del Monarca: la gráfica siempre muestra velas de un minuto.
«Mirar» solo filtra qué tramo se ve; nunca junta horas ni cuartos.
"""

from __future__ import annotations

import math
import threading
from array import array
from datetime import datetime, timedelta, timezone

_MX = timezone(timedelta(hours=-6))
_MX_MS = 6 * 3600 * 1000
_DIA_MS = 86_400_000

_MESES = (
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
)
_MESES_LARGO = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)

_LOCK = threading.Lock()
_CORRIDA: Corrida | None = None


def _nan(v) -> float:
    if v is None:
        return float("nan")
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _json(v):
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def _r4(v):
    n = _json(v)
    if n is None:
        return None
    return round(float(n), 4)


def civil_from_days(z: int) -> tuple[int, int, int]:
    """Día juliano unix → año, mes, día. Algoritmo de Hinnant."""
    z += 719468
    era = (z if z >= 0 else z - 146096) // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    if m <= 2:
        y += 1
    return int(y), int(m), int(d)


def days_from_civil(y: int, m: int, d: int) -> int:
    y -= 1 if m <= 2 else 0
    era = (y if y >= 0 else y - 399) // 400
    yoe = y - era * 400
    doy = (153 * (m - 3 if m > 2 else m + 9) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return int(era * 146097 + doe - 719468)


def dia_mexico(ms: int) -> int:
    return (int(ms) - _MX_MS) // _DIA_MS


def etiqueta_dia(y: int, m: int, d: int) -> str:
    return f"{d} {_MESES[m - 1]} {y}"


class Corrida:
    """Una pasada ya hecha, vela por vela. No vuelve a cazar."""

    def __init__(self) -> None:
        self.t = array("q")
        self.o = array("d")
        self.h = array("d")
        self.l = array("d")
        self.c = array("d")
        self.aire = array("d")
        self.herida = array("d")
        self.monedas = array("d")
        self.borde = array("d")
        self.extremo = array("d")
        self.oz = array("d")
        self.campana = array("d")
        self.wake = array("d")
        self.cero_abs = array("d")
        self.red_mental_px = array("d")
        self.red_mental_sig = array("d")
        self.red_mental_n = array("i")
        self.vacio_px = array("d")
        self.sangre_px = array("d")
        self.campana_abajo = array("d")
        self.campana_arriba = array("d")
        self.activacion = array("d")
        self.engorde_inicio = array("d")
        self.engorde_incremento = array("d")
        self.engorde_tope = array("d")
        self.paso_engorde = array("d")
        self.ultima_orden = array("d")
        self.masa = array("d")
        self.redes = array("i")
        self.red = array("d")
        self.compra = array("d")
        self.sangre = array("d")
        self.gap = array("d")
        self.quiebre = array("d")
        self.suelo = array("d")
        self.promedio = array("d")
        self.corte = array("d")
        self.cero = array("d")
        self.peldaño = array("i")
        self.compras = array("i")
        self.ventas = array("i")
        self.bits = array("I")
        self.dia = array("i")
        self.mes = array("i")
        self.semana = array("i")
        self.notas: list[str] = []
        self.sala: list[str] = []
        self.sello: list[str] = []
        self.clase: list[str] = []
        self.lado: list[str] = []
        self.lado_caza: list[str] = []
        self.origen: list[str] = []
        self.perfil: list[str] = []
        self.hechos: dict[int, list] = {}
        self._iron: list[tuple | None] | None = None
        self._igris: list[tuple | None] | None = None
        self._cal: dict | None = None

    def __len__(self) -> int:
        return len(self.t)

    def anotar(self, vela: dict, foto: dict | None, hechos: list | None, btc: dict | None = None) -> None:
        del btc  # el dibujo de BTC, si Igris camina, no cabe en el año flaco
        f = foto or {}
        margen = f.get("margen") or {}
        caza = f.get("caza") or {}
        beru = f.get("beru") or {}
        fant = f.get("fantasma") or {}
        t = int(vela["t"])
        dnum = dia_mexico(t)
        y, m, _d = civil_from_days(dnum)
        # 1970-01-01 es jueves. Lunes = día - (día + 3) % 7.
        lunes = dnum - (dnum + 3) % 7
        bits = 0
        if caza:
            bits |= 1
        if caza.get("armado"):
            bits |= 2
        if caza.get("lleno"):
            bits |= 4
        if caza.get("red_viva"):
            bits |= 8
        if margen.get("vacio"):
            bits |= 16
        if caza.get("cuenta_vacia"):
            bits |= 32
        if caza.get("oye", True):
            bits |= 64
        if beru.get("vivo"):
            bits |= 128
        if fant.get("vivo"):
            bits |= 256
        self.t.append(t)
        self.o.append(float(vela["o"]))
        self.h.append(float(vela["h"]))
        self.l.append(float(vela["l"]))
        self.c.append(float(vela["c"]))
        self.aire.append(_nan(margen.get("aire", f.get("aire"))))
        self.herida.append(_nan(margen.get("herida")))
        self.monedas.append(_nan(margen.get("monedas")))
        self.borde.append(_nan(margen.get("borde")))
        self.extremo.append(_nan(caza.get("extremo")))
        self.oz.append(_nan(caza.get("oz")))
        self.campana.append(_nan(caza.get("campana")))
        self.wake.append(_nan(caza.get("wake")))
        self.cero_abs.append(_nan(caza.get("cero_abs")))
        self.red_mental_px.append(_nan(caza.get("red_mental_px")))
        self.red_mental_sig.append(_nan(caza.get("red_mental_sig")))
        self.red_mental_n.append(int(caza.get("red_mental_n") or 0))
        self.vacio_px.append(_nan(caza.get("vacio_px")))
        self.sangre_px.append(_nan(caza.get("sangre_px")))
        self.campana_abajo.append(_nan(caza.get("campana_abajo")))
        self.campana_arriba.append(_nan(caza.get("campana_arriba")))
        self.activacion.append(_nan(caza.get("activacion_px")))
        self.engorde_inicio.append(_nan(caza.get("engorde_inicio")))
        self.engorde_incremento.append(_nan(caza.get("engorde_incremento")))
        self.engorde_tope.append(_nan(caza.get("engorde_tope")))
        self.paso_engorde.append(_nan(caza.get("paso_engorde_pct")))
        self.ultima_orden.append(_nan(caza.get("ultima_orden")))
        self.masa.append(_nan(caza.get("masa")))
        self.redes.append(int(caza.get("redes") or 0))
        self.red.append(_nan(caza.get("red")))
        self.compra.append(_nan(caza.get("compra")))
        self.sangre.append(_nan(caza.get("sangre_pct")))
        self.gap.append(_nan(caza.get("red_gap_pct")))
        self.quiebre.append(_nan(beru.get("quiebre")))
        self.suelo.append(_nan(beru.get("suelo")))
        self.promedio.append(_nan(beru.get("promedio")))
        self.corte.append(_nan(fant.get("corte")))
        self.cero.append(_nan(fant.get("cero")))
        self.peldaño.append(int(caza.get("peldaño") or 0))
        self.compras.append(int(caza.get("compras") or 0))
        self.ventas.append(int(caza.get("ventas") or 0))
        self.bits.append(bits)
        self.dia.append(dnum)
        self.mes.append(y * 12 + m)
        self.semana.append(lunes)
        self.notas.append(sys_intern(caza.get("nota") or ""))
        self.sala.append(sys_intern(str(caza.get("sala") or "")))
        self.sello.append(sys_intern(str(beru.get("sello") or "")))
        self.clase.append(sys_intern(str(beru.get("clase_camino") or "")))
        self.lado.append(sys_intern(str(fant.get("lado") or "")))
        self.lado_caza.append(sys_intern(str(caza.get("lado") or "")))
        self.origen.append(sys_intern(str(caza.get("origen") or "")))
        self.perfil.append(sys_intern(str(beru.get("perfil") or "")))
        iron = f.get("iron") or {}
        if iron.get("vivo"):
            if self._iron is None:
                self._iron = [None] * (len(self.t) - 1)
            tramos_t = tuple(
                (
                    t.get("indice"),
                    t.get("monedas"),
                    t.get("promedio"),
                    t.get("masacre"),
                    t.get("oz"),
                    bool(t.get("armado")),
                )
                for t in (iron.get("tramos") or ())
            )
            self._iron.append(
                (
                    sys_intern(str(iron.get("lado") or "long")),
                    sys_intern(str(iron.get("clase") or "normal")),
                    iron.get("gap"),
                    iron.get("tramo_pct"),
                    iron.get("cero"),
                    iron.get("mega_base"),
                    iron.get("mega"),
                    bool(iron.get("mega_armado")),
                    bool(iron.get("solo_mega")),
                    int(iron.get("tramos_vivos") or 0),
                    iron.get("cerrado"),
                    int(iron.get("toques") or 0),
                    bool(iron.get("toco_mega")),
                    tramos_t,
                )
            )
        elif self._iron is not None:
            self._iron.append(None)
        igris = f.get("igris") or {}
        if igris.get("vivo"):
            if self._igris is None:
                self._igris = [None] * (len(self.t) - 1)
            self._igris.append(
                (
                    sys_intern(str(igris.get("lado") or "plano")),
                    igris.get("cara"),
                    igris.get("entrada"),
                    igris.get("ancla"),
                    igris.get("pasos"),
                    igris.get("realizado"),
                    igris.get("flotante"),
                    bool(igris.get("modo_meta")),
                    igris.get("real_neto"),
                    igris.get("masa_mental"),
                    igris.get("exposicion"),
                    igris.get("margen_base"),
                    igris.get("razon"),
                    igris.get("escalon"),
                    igris.get("pct_escalon"),
                    igris.get("fr"),
                    sys_intern(str(igris.get("meta_lado") or "plano")),
                    igris.get("meta_cara"),
                    bool(igris.get("ola_cortada")),
                    igris.get("ola_pico"),
                    igris.get("ola_desengordes"),
                    igris.get("comisiones"),
                )
            )
        elif self._igris is not None:
            self._igris.append(None)
        if hechos:
            self.hechos[len(self.t) - 1] = list(hechos)
        if margen.get("aire") is None and "aire" not in margen:
            # el margen a veces viene suelto: la llamada ya pasó aire dentro de foto
            pass

    def anotar_simple(self, vela: dict, aire, hechos: list | None = None) -> None:
        """Camino sin foto (la escalera tonta). Igual guarda cada minuto."""
        self.anotar(
            vela,
            {"margen": {"aire": aire, "herida": None, "monedas": None, "vacio": False}},
            hechos,
        )

    def calendario(self) -> dict:
        if self._cal is not None:
            return self._cal
        meses: list[dict] = []
        semanas: list[dict] = []
        dias: list[dict] = []
        visto_m: set[int] = set()
        visto_s: set[int] = set()
        prev = None
        for i, dnum in enumerate(self.dia):
            if dnum == prev:
                continue
            prev = dnum
            y, m, d = civil_from_days(int(dnum))
            dias.append({"id": f"{y:04d}-{m:02d}-{d:02d}", "etiqueta": etiqueta_dia(y, m, d)})
            mes = y * 12 + m
            if mes not in visto_m:
                visto_m.add(mes)
                meses.append({
                    "id": f"{y:04d}-{m:02d}",
                    "etiqueta": f"{_MESES_LARGO[m - 1]} {y}",
                })
            sem = int(self.semana[i])
            if sem not in visto_s:
                visto_s.add(sem)
                y1, m1, d1 = civil_from_days(sem)
                y2, m2, d2 = civil_from_days(sem + 6)
                semanas.append({
                    "id": f"{y1:04d}-{m1:02d}-{d1:02d}",
                    "etiqueta": f"{d1} {_MESES[m1 - 1]} – {d2} {_MESES[m2 - 1]} {y2}",
                })
        self._cal = {"meses": meses, "semanas": semanas, "dias": dias}
        return self._cal

    def vista(self, modo: str, ancla: str = "") -> dict:
        """Siempre velas de 1 minuto. El modo solo elige qué minutos se muestran."""
        clave = str(modo or "anio").strip().lower()
        if clave in ("anio", "año", "todo", "year"):
            idxs = list(range(len(self)))
            nota = (
                f"Todo el tramo medido: {len(idxs)} velas de un minuto. "
                "La gráfica no junta horas ni cuartos: cada barra es un minuto."
            )
        elif clave == "mes":
            cual = ancla or self._ultima("mes")
            idxs = self._donde_mes(cual)
            nota = (
                f"Mes {self._etiqueta_ancla('mes', cual)}: {len(idxs)} velas de un minuto. "
                "Solo filtra el tramo; cada barra sigue siendo un minuto."
            )
        elif clave == "semana":
            cual = ancla or self._ultima("semana")
            idxs = self._donde_semana(cual)
            nota = (
                f"Semana {self._etiqueta_ancla('semana', cual)}: {len(idxs)} velas de un minuto."
            )
        elif clave == "dia":
            cual = ancla or self._ultima("dia")
            idxs = self._donde_dia(cual)
            nota = (
                f"Día {self._etiqueta_ancla('dia', cual)}: {len(idxs)} velas de un minuto. "
                "Solo filtra la vista: el wake y la caza ya caminaron desde la primera vela del periodo."
            )
        else:
            raise ValueError("El tramo tiene que ser el año, un mes, una semana o un día.")
        dias = self._barras(idxs, 0)
        if not dias:
            raise ValueError("Ese tramo no tiene velas.")
        return {
            "tipo": "racha",
            "titulo": "La racha, minuto a minuto",
            "nota": nota,
            "dias": dias,
            "calendario": self.calendario(),
            "modo": "anio" if clave in ("anio", "año", "todo", "year") else clave,
            "paso_nombre": "Vela",
            "n_minutos": len(self),
            "revision": True,
        }

    def _ultima(self, cual: str) -> str:
        cal = self.calendario()
        mapa = {"mes": "meses", "semana": "semanas", "dia": "dias"}
        lista = cal.get(mapa[cual]) or []
        if not lista:
            raise ValueError("La cinta no trae fechas.")
        return str(lista[-1]["id"])

    def _etiqueta_ancla(self, cual: str, ancla: str) -> str:
        cal = self.calendario()
        mapa = {"mes": "meses", "semana": "semanas", "dia": "dias"}
        for item in cal.get(mapa[cual]) or []:
            if item["id"] == ancla:
                return str(item["etiqueta"])
        return ancla

    def _donde_mes(self, ancla: str) -> list[int]:
        try:
            y_s, m_s = ancla.split("-", 1)
            clave = int(y_s) * 12 + int(m_s)
        except (ValueError, AttributeError) as exc:
            raise ValueError("Ese mes no se entiende.") from exc
        return [i for i, m in enumerate(self.mes) if int(m) == clave]

    def _donde_semana(self, ancla: str) -> list[int]:
        lunes = _ancla_dia(ancla)
        return [i for i, s in enumerate(self.semana) if int(s) == lunes]

    def _donde_dia(self, ancla: str) -> list[int]:
        dnum = _ancla_dia(ancla)
        return [i for i, d in enumerate(self.dia) if int(d) == dnum]

    def _barras(self, indices, paso_ms: int) -> list[dict]:
        if paso_ms <= 0:
            return [self._una(i) for i in indices]
        barras: list[dict] = []
        cur_key = None
        acc: dict | None = None
        for i in indices:
            key = (int(self.t[i]) - _MX_MS) // paso_ms
            if acc is None or key != cur_key:
                if acc is not None:
                    barras.append(self._cerrar(acc))
                acc = {
                    "i0": i,
                    "i1": i,
                    "o": float(self.o[i]),
                    "h": float(self.h[i]),
                    "l": float(self.l[i]),
                    "n": 1,
                    "hechos": list(self.hechos.get(i) or ()),
                }
                cur_key = key
            else:
                acc["i1"] = i
                acc["n"] += 1
                alto = float(self.h[i])
                bajo = float(self.l[i])
                if alto > acc["h"]:
                    acc["h"] = alto
                if bajo < acc["l"]:
                    acc["l"] = bajo
                extra = self.hechos.get(i)
                if extra:
                    acc["hechos"].extend(extra)
        if acc is not None:
            barras.append(self._cerrar(acc))
        return barras

    def _cerrar(self, acc: dict) -> dict:
        i = int(acc["i1"])
        dia = self._una(i)
        dia["o"] = round(float(acc["o"]), 4)
        dia["h"] = round(float(acc["h"]), 4)
        dia["l"] = round(float(acc["l"]), 4)
        dia["n"] = int(acc["n"])
        dia["hechos"] = acc["hechos"]
        return dia

    def _una(self, i: int) -> dict:
        bits = int(self.bits[i])
        caza = None
        if bits & 1:
            caza = {
                "armado": bool(bits & 2),
                "lleno": bool(bits & 4),
                "red_viva": bool(bits & 8),
                "oye": bool(bits & 64),
                "cuenta_vacia": bool(bits & 32),
                "extremo": _r4(self.extremo[i]),
                "oz": _r4(self.oz[i]),
                "campana": _r4(self.campana[i]),
                "campana_abajo": _r4(self.campana_abajo[i]),
                "campana_arriba": _r4(self.campana_arriba[i]),
                "wake": _r4(self.wake[i]),
                "cero_abs": _r4(self.cero_abs[i]),
                "red_mental_px": _r4(self.red_mental_px[i]),
                "red_mental_sig": _r4(self.red_mental_sig[i]),
                "red_mental_n": int(self.red_mental_n[i]),
                "vacio_px": _r4(self.vacio_px[i]),
                "red": _r4(self.red[i]),
                "compra": (_r4(self.compra[i]) or None),
                "sangre_px": _r4(self.sangre_px[i]),
                "sangre_pct": _r4(self.sangre[i]),
                "red_gap_pct": _r4(self.gap[i]),
                "activacion_px": _r4(self.activacion[i]),
                "engorde_inicio": _r4(self.engorde_inicio[i]),
                "engorde_incremento": _r4(self.engorde_incremento[i]),
                "engorde_tope": _r4(self.engorde_tope[i]),
                "paso_engorde_pct": _r4(self.paso_engorde[i]),
                "ultima_orden": _r4(self.ultima_orden[i]),
                "masa": _r4(self.masa[i]),
                "peldaño": int(self.peldaño[i]),
                "sala": self.sala[i] or None,
                "compras": int(self.compras[i]),
                "redes": int(self.redes[i]),
                "ventas": int(self.ventas[i]),
                "lado": self.lado_caza[i] or None,
                "origen": self.origen[i] or None,
                "nota": self.notas[i],
            }
        beru_vivo = bool(bits & 128)
        fant_vivo = bool(bits & 256)
        foto = {
            "margen": {
                "aire": _r4(self.aire[i]),
                "herida": _r4(self.herida[i]),
                "monedas": _r4(self.monedas[i]),
                "vacio": bool(bits & 16),
                "borde": _r4(self.borde[i]),
            },
            "caza": caza,
            "beru": {
                "vivo": beru_vivo,
                "perfil": self.perfil[i] or "reloj",
                "monedas": _r4(self.monedas[i]),
                "quiebre": _r4(self.quiebre[i]),
                "suelo": _r4(self.suelo[i]),
                "promedio": _r4(self.promedio[i]),
                "sello": self.sello[i] or "—",
                "clase_camino": self.clase[i] or "—",
                "texto": "" if beru_vivo else "Beru apagado",
            },
            "iron": self._foto_iron(i),
            "igris": self._foto_igris(i),
            "fantasma": {
                "vivo": fant_vivo,
                "lado": self.lado[i] or None,
                "cero": _r4(self.cero[i]),
                "corte": _r4(self.corte[i]),
                "texto": "" if fant_vivo else "Fantasma quieto",
            },
        }
        momento = datetime.fromtimestamp(int(self.t[i]) / 1000, _MX)
        return {
            "t": int(self.t[i]),
            "etiqueta": f"{momento.day} {_MESES[momento.month - 1]}",
            "o": round(float(self.o[i]), 4),
            "h": round(float(self.h[i]), 4),
            "l": round(float(self.l[i]), 4),
            "c": round(float(self.c[i]), 4),
            "aire": _r4(self.aire[i]),
            "hechos": list(self.hechos.get(i) or ()),
            "foto": foto,
            "n": 1,
        }

    def _foto_iron(self, i: int) -> dict:
        if self._iron is None or i >= len(self._iron) or self._iron[i] is None:
            return {"vivo": False, "texto": "Iron dormido"}
        (
            lado, clase, gap, tramo_pct, cero, mega_base, mega,
            mega_armado, solo_mega, tramos_vivos, cerrado, toques,
            toco_mega, tramos_t,
        ) = self._iron[i]
        return {
            "vivo": True,
            "lado": lado,
            "clase": clase,
            "gap": gap,
            "tramo_pct": tramo_pct,
            "cero": cero,
            "mega_base": mega_base,
            "mega": mega,
            "mega_armado": mega_armado,
            "solo_mega": solo_mega,
            "tramos_vivos": tramos_vivos,
            "cerrado": cerrado,
            "toques": toques,
            "toco_mega": toco_mega,
            "tramos": [
                {
                    "indice": t[0],
                    "monedas": t[1],
                    "promedio": t[2],
                    "masacre": t[3],
                    "oz": t[4],
                    "armado": t[5],
                }
                for t in tramos_t
            ],
        }

    def _foto_igris(self, i: int) -> dict:
        if self._igris is None or i >= len(self._igris) or self._igris[i] is None:
            return {"vivo": False, "texto": "Igris apagado"}
        (
            lado, cara, entrada, ancla, pasos, realizado, flotante,
            modo_meta, real_neto, masa_mental, exposicion, margen_base,
            razon, escalon, pct_escalon, fr, meta_lado, meta_cara,
            ola_cortada, ola_pico, ola_desengordes, comisiones,
        ) = self._igris[i]
        out = {
            "vivo": True,
            "lado": lado,
            "cara": cara,
            "entrada": entrada,
            "ancla": ancla,
            "pasos": pasos,
            "realizado": realizado,
            "flotante": flotante,
        }
        if modo_meta:
            out.update(
                {
                    "modo_meta": True,
                    "real_neto": real_neto,
                    "masa_mental": masa_mental,
                    "exposicion": exposicion,
                    "margen_base": margen_base,
                    "razon": razon,
                    "escalon": escalon,
                    "pct_escalon": pct_escalon,
                    "fr": fr,
                    "meta_lado": meta_lado,
                    "meta_cara": meta_cara,
                    "ola_cortada": ola_cortada,
                    "ola_pico": ola_pico,
                    "ola_desengordes": ola_desengordes,
                    "comisiones": comisiones,
                }
            )
        return out


def sys_intern(texto: str) -> str:
    return sys_intern_cache(texto)


def sys_intern_cache(texto: str) -> str:
    import sys
    return sys.intern(texto)


def _ancla_dia(ancla: str) -> int:
    try:
        y_s, m_s, d_s = str(ancla).split("-")
        return days_from_civil(int(y_s), int(m_s), int(d_s))
    except (ValueError, AttributeError) as exc:
        raise ValueError("Esa fecha no se entiende.") from exc


def publicar(corrida: Corrida) -> dict:
    global _CORRIDA
    with _LOCK:
        _CORRIDA = corrida
    return corrida.vista("anio", "")


def tramo(pedido: dict) -> dict:
    with _LOCK:
        corrida = _CORRIDA
    if corrida is None:
        raise ValueError("Primero mide la racha. El año se camina una vez; después el tramo solo elige qué mirar.")
    return corrida.vista(str(pedido.get("modo") or "anio"), str(pedido.get("ancla") or ""))
