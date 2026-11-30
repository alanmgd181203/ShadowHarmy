"""Una racha real, guardada. No se vuelve a pedir la cinta en cada medida.

Las velas se leyeron el 29 de noviembre de 2026.

- OKX: cinta diaria de LTC-USDT-SWAP. Bybit no abrió la suya desde aquí,
  así que cuando se elige Bybit se usan estos precios y se dice.
- MEXC: su propia cinta diaria de LTC_USDT. El día no abre a la misma hora.

Dentro de cada vela, para un libro largo, el peligro es el mínimo.
Una orden se llena si ese mínimo toca el siguiente peldaño, contado desde
la apertura de la primera vela. Esta caminata solo compra. La suelta
de Beru, el cierre de Iron y el paso de Igris los aplica la puerta,
después de mirar el mínimo. Igris no usa el mínimo de LTC: usa el cierre de BTC.
"""

from __future__ import annotations

import json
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


def cargar(casa: str) -> dict:
    nombre = "ltc-mexc-2025-08.json" if casa == "mexc" else "ltc-okx-2025-08.json"
    path = _DIR / nombre
    data = json.loads(path.read_text())
    if not data.get("velas"):
        raise ValueError("La racha guardada está vacía.")
    return data


def cargar_btc() -> dict[int, dict]:
    """BTC de los mismos días que la cinta de LTC en OKX. MEXC no la usa."""
    path = _DIR / "btc-okx-2025-08.json"
    data = json.loads(path.read_text())
    velas = data.get("velas") or []
    if not velas:
        raise ValueError("La cinta de BTC está vacía.")
    return {int(v["t"]): v for v in velas}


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
    for i in range(500):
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
