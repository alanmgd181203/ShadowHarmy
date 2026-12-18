"""El sello del escritorio apunta a esta casa y no abre otra puerta."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pantalla"))

from abrir import (  # noqa: E402
    ICONO,
    URL,
    despierta,
    mandato_ventana,
    navegador_de_ventana,
    plantar,
    texto_del_sello,
)


def _falla(mensaje: str) -> None:
    raise SystemExit("FALLA " + mensaje)


def main() -> None:
    if not ICONO.is_file() or ICONO.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        _falla("el sello no es una imagen")
    texto = texto_del_sello()
    if "Name=Casa de papel" not in texto or "abrir.py" not in texto or str(ICONO) not in texto:
        _falla(texto)
    mesa = Path("/tmp/escritorio-de-prueba")
    mesa.mkdir(exist_ok=True)
    puesto = plantar(mesa)
    if not puesto.is_file() or "Casa de papel" not in puesto.read_text(encoding="utf-8"):
        _falla("no se pudo dejar el sello")
    if not despierta():
        _falla("la casa de esta pantalla no estaba despierta; el sello no debe abrir otra")
    ico = ICONO.with_suffix(".ico")
    crudo = ico.read_bytes()
    if crudo[:4] != b"\x00\x00\x01\x00" or b"PNG" not in crudo[:40]:
        _falla("el sello de Windows no es un icono")
    orden = (ICONO.parent / "poner_sello.ps1").read_text(encoding="utf-8")
    if "Desktop" not in orden or "abrir.py" not in orden or "icono.ico" not in orden:
        _falla("el sello de Windows no apunta a la casa")
    navegador = navegador_de_ventana()
    if navegador is None:
        _falla("no hay ventana propia en esta pantalla")
    orden_ventana = mandato_ventana(navegador)
    if f"--app={URL}" not in orden_ventana:
        _falla("la casa seguiría abriéndose como pestaña")
    print("OK  sello listo")


if __name__ == "__main__":
    main()
