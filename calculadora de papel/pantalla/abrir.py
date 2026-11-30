"""Sello del escritorio. Un doble clic despierta la casa y abre la ventana.

Si la casa ya está despierta, no abre otra: solo muestra la que ya mide.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SERVIDOR = AQUI / "servir.py"
ICONO = AQUI / "icono.png"
URL = "http://127.0.0.1:8765/"
NOMBRE = "Casa de papel.desktop"


def despierta() -> bool:
    with socket.socket() as sonda:
        sonda.settimeout(0.3)
        return sonda.connect_ex(("127.0.0.1", 8765)) == 0


def escritorio() -> Path:
    casa = Path.home()
    for nombre in ("Desktop", "Escritorio"):
        candidato = casa / nombre
        if candidato.is_dir():
            return candidato
    destino = casa / "Desktop"
    destino.mkdir(parents=True, exist_ok=True)
    return destino


def texto_del_sello() -> str:
    python = Path(sys.executable)
    return (
        "[Desktop Entry]\n"
        "Version=1.0\n"
        "Type=Application\n"
        "Name=Casa de papel\n"
        "Comment=Abre la calculadora de papel\n"
        f"Exec={python} \"{AQUI / 'abrir.py'}\"\n"
        f"Icon={ICONO}\n"
        "Terminal=false\n"
        "Categories=Utility;\n"
        "StartupNotify=true\n"
    )


def plantar(donde: Path | None = None) -> Path:
    """Deja el sello en el escritorio, con la ruta de esta casa."""
    mesa = donde if donde is not None else escritorio()
    mesa.mkdir(parents=True, exist_ok=True)
    destino = mesa / NOMBRE
    destino.write_text(texto_del_sello(), encoding="utf-8")
    destino.chmod(0o755)
    return destino


def navegador_de_ventana() -> Path | None:
    """El navegador que sabe abrir la casa como ventana, sin pestañas."""
    candidatos: list[Path] = []
    if sys.platform == "win32":
        bases = [
            os.environ.get("PROGRAMFILES", ""),
            os.environ.get("PROGRAMFILES(X86)", ""),
            os.environ.get("LOCALAPPDATA", ""),
        ]
        for base in bases:
            if not base:
                continue
            raiz = Path(base)
            candidatos.append(raiz / "Google" / "Chrome" / "Application" / "chrome.exe")
            candidatos.append(raiz / "Microsoft" / "Edge" / "Application" / "msedge.exe")
    else:
        candidatos.extend(
            Path(ruta)
            for ruta in (
                "/usr/bin/google-chrome",
                "/usr/bin/google-chrome-stable",
                "/usr/bin/chromium",
                "/usr/bin/chromium-browser",
                "/usr/bin/microsoft-edge",
            )
        )
    for candidato in candidatos:
        if candidato.is_file():
            return candidato
    for nombre in ("google-chrome", "google-chrome-stable", "chromium", "msedge", "microsoft-edge"):
        hallado = shutil.which(nombre)
        if hallado:
            return Path(hallado)
    return None


def mandato_ventana(navegador: Path) -> list[str]:
    return [str(navegador), f"--app={URL}", "--window-size=1100,820", "--new-window"]


def abrir() -> None:
    if not despierta():
        subprocess.Popen(
            [sys.executable, str(SERVIDOR)],
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(40):
            if despierta():
                break
            time.sleep(0.1)
    navegador = navegador_de_ventana()
    if navegador is not None:
        subprocess.Popen(
            mandato_ventana(navegador),
            start_new_session=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return
    webbrowser.open(URL)


def main() -> None:
    if "--poner" in sys.argv:
        print(plantar())
        return
    abrir()


if __name__ == "__main__":
    main()
