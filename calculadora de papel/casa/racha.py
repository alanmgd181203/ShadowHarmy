"""Una racha real. La cinta se pide por el periodo elegido y sirve a todas las monedas.

- OKX: cinta diaria del swap en USDT. Bybit usa esos precios y lo dice.
- MEXC: su propia cinta diaria del perpetual en USDT.

El periodo (último día, semana, mes, año o personalizado) manda para la
primera moneda y para las compañeras. El legado sin periodo sigue siendo
la cinta de agosto a octubre de 2025, para no romper las cifras selladas.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path


_MX = timezone(timedelta(hours=-6))
_MESES = (
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
)
_DIR = Path(__file__).resolve().parents[1] / "rachas"
_DESDE_LEGADO = 1755014400000  # 12 ago 2025, UTC
_HASTA_LEGADO = 1760112000000  # 10 oct 2025, UTC
_UA = {"User-Agent": "CasaDePapel/1.0"}


def _ms(dia: datetime) -> int:
    return int(dia.astimezone(timezone.utc).timestamp() * 1000)


def _parse_dia(texto: str) -> datetime:
    crudo = str(texto or "").strip()
    if not crudo:
        raise ValueError("Falta el día del periodo.")
    try:
        partido = datetime.fromisoformat(crudo[:10])
    except ValueError as exc:
        raise ValueError("El día del periodo no se entiende.") from exc
    return datetime(partido.year, partido.month, partido.day, tzinfo=_MX)


def resolver_periodo(pedido: dict) -> tuple[int, int, str]:
    """Devuelve desde, hasta (ms) y una etiqueta corta."""
    clave = str(pedido.get("periodo") or "legado").strip().lower().replace(" ", "")
    if clave in ("", "legado", "legacy"):
        return _DESDE_LEGADO, _HASTA_LEGADO, "legado"
    if clave in ("personalizado", "custom"):
        desde = _parse_dia(pedido.get("desde"))
        hasta = _parse_dia(pedido.get("hasta"))
        if hasta < desde:
            desde, hasta = hasta, desde
        return _ms(desde), _ms(hasta), "personalizado"
    hoy = datetime.now(_MX).replace(hour=0, minute=0, second=0, microsecond=0)
    fin = hoy - timedelta(days=1)
    dias = {
        "dia": 1,
        "ultimodia": 1,
        "3dias": 3,
        "ultimos3dias": 3,
        "semana": 7,
        "ultimasemana": 7,
        "mes": 30,
        "ultimomes": 30,
        "anio": 365,
        "año": 365,
        "ultimoanio": 365,
        "ultimoaño": 365,
    }.get(clave)
    if dias is None:
        raise ValueError("El periodo de la racha no se reconoce.")
    inicio = fin - timedelta(days=dias - 1)
    nombres = {
        1: "último día",
        3: "últimos 3 días",
        7: "última semana",
        30: "último mes",
        365: "último año",
    }
    return _ms(inicio), _ms(fin), nombres[dias]


def _archivo(casa: str, santo: str, desde: int, hasta: int) -> Path:
    nombre = santo.lower()
    tag = "mexc" if casa == "mexc" else "okx"
    if desde == _DESDE_LEGADO and hasta == _HASTA_LEGADO:
        return _DIR / (f"{nombre}-mexc-2025-08.json" if casa == "mexc" else f"{nombre}-okx-2025-08.json")
    return _DIR / f"{nombre}-{tag}-{desde}-{hasta}.json"


def ruta_minutos(santo: str) -> Path:
    """Año de velas de un minuto, en disco. No se sube al repo."""
    return Path(__file__).resolve().parents[1] / "velas_1m" / "datos" / f"{str(santo or '').strip().upper()}.json"


def cargar_minutos(santo: str = "LTC") -> dict:
    """La cinta entera de un minuto. No recorta el mes: es el año del archivo."""
    santo = str(santo or "LTC").strip().upper() or "LTC"
    path = ruta_minutos(santo)
    if not path.is_file():
        raise ValueError(
            f"No está el año de velas de un minuto de {santo}. "
            "La racha lo lee del archivo local de velas de un minuto; desde aquí no se descarga."
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    velas = list(data.get("velas") or [])
    if len(velas) < 2:
        raise ValueError(f"La cinta de un minuto de {santo} no trae velas.")
    if int(velas[0]["t"]) > int(velas[-1]["t"]):
        velas.sort(key=lambda v: int(v["t"]))
    return {
        "velas": velas,
        "intervalo": "1m",
        "fuente": data.get("fuente") or "velas de un minuto",
        "n": len(velas),
        "nota": data.get("nota") or "",
    }


def _medianoche_mx(ms: int) -> datetime:
    momento = datetime.fromtimestamp(int(ms) / 1000.0, tz=_MX)
    return datetime(momento.year, momento.month, momento.day, tzinfo=_MX)


def anclar_periodo_al_archivo(desde: int, hasta: int, cinta: dict) -> tuple[int, int]:
    """Último día / semana / mes relativos al final del archivo 1m (no al reloj de pared).

    Si el periodo del menú cae después de la última vela, se desliza para terminar
    en el último día MX presente en la cinta.
    """
    velas = list(cinta.get("velas") or [])
    if len(velas) < 2:
        raise ValueError("La cinta de un minuto no trae velas.")
    t_pri = int(velas[0]["t"])
    t_ult = int(velas[-1]["t"])
    span = max(0, int(hasta) - int(desde))
    fin_archivo = _medianoche_mx(t_ult)
    pri_archivo = _medianoche_mx(t_pri)
    nuevo_hasta = _ms(fin_archivo)
    nuevo_desde = nuevo_hasta - span
    piso = _ms(pri_archivo)
    if nuevo_desde < piso:
        nuevo_desde = piso
    if nuevo_hasta < nuevo_desde:
        nuevo_hasta = nuevo_desde
    return int(nuevo_desde), int(nuevo_hasta)


def recortar_minutos(cinta: dict, desde: int, hasta: int) -> dict:
    """Recorta la cinta 1m al periodo. desde/hasta son medianoche MX del primer y último día;
    el último día entra entero (hasta + 24 h, exclusive)."""
    d0 = int(desde)
    d1 = int(hasta)
    if d1 < d0:
        d0, d1 = d1, d0
    fin_excl = d1 + 24 * 60 * 60 * 1000
    velas = [v for v in (cinta.get("velas") or []) if d0 <= int(v["t"]) < fin_excl]
    if len(velas) < 2:
        raise ValueError(
            "Ese periodo no trae velas de un minuto suficientes. "
            "Elige otro tramo o revisa que el archivo cubra esas fechas."
        )
    out = dict(cinta)
    out["velas"] = velas
    out["n"] = len(velas)
    out["nota"] = (cinta.get("nota") or "") + f" Recorte: {len(velas)} velas del periodo."
    return out


def cargar(casa: str, santo: str = "LTC", desde: int | None = None, hasta: int | None = None) -> dict:
    santo = str(santo or "LTC").strip().upper() or "LTC"
    d0 = _DESDE_LEGADO if desde is None else int(desde)
    d1 = _HASTA_LEGADO if hasta is None else int(hasta)
    if d1 < d0:
        d0, d1 = d1, d0
    path = _archivo(casa, santo, d0, d1)
    if not path.is_file():
        pedir(casa, santo, d0, d1)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("velas"):
        raise ValueError(f"La racha guardada de {santo} está vacía.")
    return data


def cargar_btc(desde: int | None = None, hasta: int | None = None) -> dict[int, dict]:
    """BTC de los mismos días que la cinta principal. MEXC no la usa."""
    d0 = _DESDE_LEGADO if desde is None else int(desde)
    d1 = _HASTA_LEGADO if hasta is None else int(hasta)
    data = cargar("okx", "BTC", d0, d1)
    velas = data.get("velas") or []
    if not velas:
        raise ValueError("La cinta de BTC está vacía.")
    return {int(v["t"]): v for v in velas}


def _get_json(url: str) -> dict | list:
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=60) as respuesta:
        return json.loads(respuesta.read().decode())


def _velas_okx(santo: str, desde: int, hasta: int) -> list[dict]:
    inst = f"{santo}-USDT-SWAP"
    por_t: dict[int, dict] = {}
    after = hasta + 86_400_000
    for _ in range(50):
        params = urllib.parse.urlencode(
            {"instId": inst, "bar": "1D", "after": str(after), "limit": "100"}
        )
        cuerpo = _get_json("https://www.okx.com/api/v5/market/history-candles?" + params)
        filas = cuerpo.get("data") or []
        if not filas:
            break
        for fila in filas:
            t = int(fila[0])
            if t < desde or t > hasta:
                continue
            por_t[t] = {
                "t": t,
                "o": float(fila[1]),
                "h": float(fila[2]),
                "l": float(fila[3]),
                "c": float(fila[4]),
            }
        after = int(filas[-1][0])
        if after <= desde:
            break
    return [por_t[t] for t in sorted(por_t)]


def _velas_mexc(santo: str, desde: int, hasta: int) -> list[dict]:
    simbolo = f"{santo}_USDT"
    params = urllib.parse.urlencode(
        {
            "symbol": simbolo,
            "interval": "Day1",
            "start": str(desde),
            "end": str(hasta + 86_400_000),
        }
    )
    cuerpo = _get_json("https://contract.mexc.com/api/v1/contract/kline/" + simbolo + "?" + params)
    if isinstance(cuerpo, dict) and cuerpo.get("success") is False:
        raise ValueError(cuerpo.get("message") or f"MEXC no dio la cinta de {santo}.")
    data = cuerpo.get("data") if isinstance(cuerpo, dict) else cuerpo
    por_t: dict[int, dict] = {}
    if isinstance(data, dict) and "time" in data:
        tiempos = data.get("time") or []
        for i, t_raw in enumerate(tiempos):
            t = int(t_raw)
            if t < 10_000_000_000:
                t *= 1000
            if t < desde or t > hasta:
                continue
            por_t[t] = {
                "t": t,
                "o": float(data["open"][i]),
                "h": float(data["high"][i]),
                "l": float(data["low"][i]),
                "c": float(data["close"][i]),
            }
    elif isinstance(data, list):
        for fila in data:
            if isinstance(fila, dict):
                t = int(fila.get("time") or fila.get("t") or 0)
                if t < 10_000_000_000:
                    t *= 1000
                if t < desde or t > hasta:
                    continue
                por_t[t] = {
                    "t": t,
                    "o": float(fila.get("open") or fila["o"]),
                    "h": float(fila.get("high") or fila["h"]),
                    "l": float(fila.get("low") or fila["l"]),
                    "c": float(fila.get("close") or fila["c"]),
                }
    return [por_t[t] for t in sorted(por_t)]


def pedir(casa: str, santo: str, desde: int | None = None, hasta: int | None = None) -> Path:
    """Pide la cinta pública del periodo y la guarda."""
    santo = str(santo or "LTC").strip().upper() or "LTC"
    d0 = _DESDE_LEGADO if desde is None else int(desde)
    d1 = _HASTA_LEGADO if hasta is None else int(hasta)
    if d1 < d0:
        d0, d1 = d1, d0
    _DIR.mkdir(parents=True, exist_ok=True)
    try:
        if casa == "mexc":
            velas = _velas_mexc(santo, d0, d1)
            simbolo = f"{santo}_USDT"
            fuente = "https://contract.mexc.com/api/v1/contract/kline/"
        else:
            velas = _velas_okx(santo, d0, d1)
            simbolo = f"{santo}-USDT-SWAP"
            fuente = "https://www.okx.com/api/v5/market/history-candles"
    except urllib.error.HTTPError as exc:
        raise ValueError(f"No se pudo pedir la cinta de {santo}: {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise ValueError(f"No se pudo pedir la cinta de {santo}.") from exc
    if not velas:
        raise ValueError(f"La cinta de {santo} no trae días en ese periodo.")
    salida = {
        "casa": "mexc" if casa == "mexc" else "okx",
        "simbolo": simbolo,
        "moneda": santo,
        "intervalo": "1D",
        "fuente": fuente,
        "desde": d0,
        "hasta": d1,
        "nota": f"Cinta diaria pública. {len(velas)} días en el periodo pedido.",
        "velas": velas,
    }
    path = _archivo(casa, santo, d0, d1)
    path.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def caminar(velas: list[dict], paso: float) -> list[dict]:
    """Peldaños tocados por el mínimo de cada vela, en orden."""
    if paso <= 0:
        raise ValueError("El paso tiene que ser positivo.")
    if not velas:
        raise ValueError("La racha no tiene velas.")
    salida = float(velas[0]["o"])
    if salida <= 0:
        raise ValueError("La apertura de la racha no sirve.")
    niveles: list[float] = []
    for i in range(5000):
        nivel = salida * (1.0 - paso * i)
        if nivel <= salida * 0.05:
            break
        niveles.append(nivel)
    cursor = 0
    pasos: list[dict] = []
    for vela in velas:
        bajo = float(vela["l"])
        nuevas: list[float] = []
        while cursor < len(niveles) and bajo <= niveles[cursor] * (1.0 + 1e-12):
            nuevas.append(niveles[cursor])
            cursor += 1
        pasos.append(
            {
                "t": int(vela["t"]),
                "low": bajo,
                "close": float(vela["c"]),
                "nuevas": nuevas,
            }
        )
    return pasos


def etiqueta(ms: int) -> str:
    """Día corto para el dibujo. La hora larga sigue en ``cuando``."""
    momento = datetime.fromtimestamp(ms / 1000, _MX)
    corto = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
    return f"{momento.day} {corto[momento.month - 1]}"


def cuando(ms: int) -> str:
    momento = datetime.fromtimestamp(ms / 1000, _MX)
    mes = _MESES[momento.month - 1]
    return f"{momento.day} de {mes} de {momento.year}, {momento:%H:%M}, hora de Ciudad de México"
