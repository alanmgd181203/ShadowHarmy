"""Velas de un minuto de OKX, guardadas para que el ejército y el panel las lean."""
from __future__ import annotations

from typing import Any

from core import okx_api


def asegurar_rio() -> None:
    return None


def rio_vivo() -> bool:
    return False


def historial_util(contrato: str, cuantas: int, desde_ms: int | None) -> list[dict[str, Any]] | None:
    del contrato, cuantas, desde_ms
    return None


def guardar_historial(contrato: str, velas: list[dict[str, Any]], desde_ms: int | None = None,
                      pedido_en: float | None = None, historia_corta: bool = False) -> None:
    del contrato, velas, desde_ms, pedido_en, historia_corta


def velas(contrato: str, cuantas: int) -> list[dict[str, Any]]:
    return okx_api.velas_1m(contrato, cuantas)
