"""Pantalla local de la casa de papel. No habla con ninguna casa viva."""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from casa.puerta import medir  # noqa: E402

PAGINA_PATH = Path(__file__).with_name("index.html")
ICONO_PATH = Path(__file__).with_name("icono.png")
MONEDAS_PATH = Path(__file__).resolve().parents[1] / "casa" / "monedas.json"
APAL_PATH = Path(__file__).resolve().parents[1] / "casa" / "apalancamientos.json"


class Puerta(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        ruta = self.path.split("?", 1)[0]
        if ruta in ("/", "/index.html"):
            cuerpo = PAGINA_PATH.read_bytes()
            tipo = "text/html; charset=utf-8"
        elif ruta == "/icono.png":
            cuerpo = ICONO_PATH.read_bytes()
            tipo = "image/png"
        elif ruta == "/monedas":
            cuerpo = MONEDAS_PATH.read_bytes()
            tipo = "application/json; charset=utf-8"
        elif ruta == "/apalancamientos":
            cuerpo = APAL_PATH.read_bytes() if APAL_PATH.is_file() else b'{"defecto":50}'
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
        if self.path.split("?", 1)[0] != "/medir":
            self.send_error(404)
            return
        largo = int(self.headers.get("Content-Length", "0") or 0)
        crudo = self.rfile.read(largo) if largo else b""
        try:
            pedido = json.loads(crudo.decode() or "{}")
            if not isinstance(pedido, dict):
                raise ValueError("El pedido tiene que ser un objeto.")
            salida = medir(pedido)
            cuerpo = json.dumps(salida).encode()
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
