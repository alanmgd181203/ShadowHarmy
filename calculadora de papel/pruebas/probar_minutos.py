"""La racha de un minuto camina cada vela y la gráfica junta el año."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.puerta import medir  # noqa: E402
from casa.racha import ruta_minutos  # noqa: E402
from casa.vista import tramo  # noqa: E402

_MX = timezone(timedelta(hours=-6))


def _falla(texto: str) -> None:
    raise SystemExit(f"FALLA {texto}")


def el_anio_junta_horas_y_el_dia_es_el_minuto() -> None:
    base = datetime(2025, 11, 27, 22, 0, tzinfo=_MX)
    velas = []
    for i in range(180):
        t = int((base + timedelta(minutes=i)).timestamp() * 1000)
        px = 80 + (i % 40) * 0.05
        velas.append({"t": t, "o": px, "h": px + 0.2, "l": px - 0.3, "c": px + 0.05})
    path = ruta_minutos("ZZT")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"fuente": "prueba", "velas": velas}), encoding="utf-8")
    try:
        salida = medir({
            "casa": "bybit",
            "camino": "racha",
            "cinta": "1m",
            "santo": "ZZT",
            "aire": 10,
            "beru": "puesto",
            "caza": True,
            "reloj": True,
            "fantasma": True,
            "iron": False,
            "igris": False,
            "caida": 0.3,
            "paso": 0.01,
        })
        json.dumps(salida, allow_nan=False)
        dibujo = salida["dibujo"]
        if dibujo.get("modo") != "anio" or dibujo.get("n_minutos") != 180:
            _falla(f"no caminó el archivo: {dibujo.get('modo')} {dibujo.get('n_minutos')}")
        if sum(d.get("n") or 1 for d in dibujo["dias"]) != 180:
            _falla("una hora se comió minutos")
        if len(dibujo["dias"]) >= 180:
            _falla("el año dibujó cada minuto")
        if "180 velas de un minuto" not in salida["texto"]:
            _falla(salida["texto"][-240:])
        dia = tramo({"modo": "dia", "ancla": "2025-11-28"})
        json.dumps(dia, allow_nan=False)
        if dia.get("paso_nombre") != "Vela" or len(dia["dias"]) != 60:
            _falla(f"el día no salió al minuto: {len(dia['dias'])} {dia.get('paso_nombre')}")
        if any(d.get("n", 1) != 1 for d in dia["dias"]):
            _falla("el día juntó minutos")
        semanas = dibujo["calendario"]["semanas"]
        if not any(s["id"] == "2025-11-24" for s in semanas):
            _falla(str(semanas))
        print("OK  180 minutos, el año en horas, el 28 nov al minuto")
    finally:
        path.unlink(missing_ok=True)


def sin_archivo_lo_dice() -> None:
    try:
        medir({
            "casa": "bybit",
            "camino": "racha",
            "cinta": "1m",
            "santo": "NOEXISTE",
            "aire": 10,
            "caza": True,
            "caida": 0.3,
            "paso": 0.01,
        })
    except ValueError as exc:
        if "un minuto" not in str(exc):
            _falla(str(exc))
        print("OK  sin el archivo, lo dice")
        return
    _falla("midió una cinta que no está")


def main() -> None:
    el_anio_junta_horas_y_el_dia_es_el_minuto()
    sin_archivo_lo_dice()
    print("MINUTOS EN PIE")


if __name__ == "__main__":
    main()
