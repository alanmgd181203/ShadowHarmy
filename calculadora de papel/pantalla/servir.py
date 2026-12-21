"""Pantalla local de la casa de papel.

La medida sigue siendo de papel. El lienzo vivo solo lee velas públicas de MEXC
y las marcas de lo que ya hicieron los generales. No manda órdenes.
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
EJERCITO = RAIZ.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(EJERCITO))

from casa.puerta import medir  # noqa: E402

PAGINA_PATH = Path(__file__).with_name("index.html")
TABLA_PATH = Path(__file__).with_name("tabla.html")
ICONO_PATH = Path(__file__).with_name("icono.png")
VENDOR = Path(__file__).with_name("vendor")
ESTATICOS = Path(__file__).resolve().parent
MONEDAS_PATH = Path(__file__).resolve().parents[1] / "casa" / "monedas.json"
APAL_PATH = Path(__file__).resolve().parents[1] / "casa" / "apalancamientos.json"

_TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}


def _archivo_local(ruta: str) -> tuple[Path, str] | None:
    """Sirve solo archivos de la carpeta pantalla (y vendor/), sin salir."""
    limpia = ruta.split("?", 1)[0]
    if limpia in ("/", "/index.html"):
        return PAGINA_PATH, _TIPOS[".html"]
    if limpia in ("/tabla", "/tabla.html"):
        return TABLA_PATH, _TIPOS[".html"]
    if limpia == "/icono.png":
        return ICONO_PATH, _TIPOS[".png"]
    if limpia.startswith("/vendor/"):
        nombre = Path(limpia).name
        if not nombre or nombre != Path(limpia).name:
            return None
        archivo = VENDOR / nombre
        if archivo.is_file():
            return archivo, _TIPOS.get(archivo.suffix, "application/octet-stream")
        return None
    if limpia.startswith("/") and limpia.count("/") == 1:
        nombre = limpia.lstrip("/")
        if nombre in ("grafica-racha.js", "lienzo-santo.js", "lienzo-santo.css"):
            archivo = ESTATICOS / nombre
            if archivo.is_file():
                return archivo, _TIPOS.get(archivo.suffix, "application/octet-stream")
    return None


class Puerta(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        ruta = self.path.split("?", 1)[0]
        local = _archivo_local(ruta)
        if local is not None:
            archivo, tipo = local
            cuerpo = archivo.read_bytes()
        elif ruta == "/monedas":
            cuerpo = MONEDAS_PATH.read_bytes()
            tipo = "application/json; charset=utf-8"
        elif ruta == "/apalancamientos":
            cuerpo = APAL_PATH.read_bytes() if APAL_PATH.is_file() else b'{"defecto":50}'
            tipo = "application/json; charset=utf-8"
        elif ruta == "/lienzo-vivo":
            from urllib.parse import parse_qs, urlparse
            from core.lienzo_vivo import armar

            santo = (parse_qs(urlparse(self.path).query).get("santo") or [""])[0]
            try:
                cuerpo = json.dumps(armar(santo), ensure_ascii=False, allow_nan=False).encode()
                tipo = "application/json; charset=utf-8"
            except (ValueError, KeyError, TypeError) as exc:
                cuerpo = json.dumps({"error": str(exc)}).encode()
                self.send_response(400)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
                return
        elif ruta == "/tabla-coliseo":
            from casa.tabla_coliseo import tabla_al_dia

            cuerpo = json.dumps(tabla_al_dia(), ensure_ascii=False).encode()
            tipo = "application/json; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_POST(self) -> None:  # noqa: N802
        ruta = self.path.split("?", 1)[0]
        if ruta not in ("/medir", "/tramo"):
            self.send_error(404)
            return
        largo = int(self.headers.get("Content-Length", "0") or 0)
        crudo = self.rfile.read(largo) if largo else b""
        try:
            pedido = json.loads(crudo.decode() or "{}")
            if not isinstance(pedido, dict):
                raise ValueError("El pedido tiene que ser un objeto.")
            if ruta == "/tramo":
                from casa.vista import tramo

                salida = tramo(pedido)
            else:
                salida = medir(pedido)
            cuerpo = json.dumps(salida, allow_nan=False).encode()
            codigo = 200
        except (ValueError, KeyError, TypeError) as exc:
            cuerpo = json.dumps({"error": str(exc)}).encode()
            codigo = 400
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", 8765), Puerta)
    print("casa de papel en http://127.0.0.1:8765", flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
