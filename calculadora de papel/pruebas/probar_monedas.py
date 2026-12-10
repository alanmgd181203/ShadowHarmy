"""La lista de monedas sale de la bóveda, y la pantalla la llama margen."""

from __future__ import annotations

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _falla(mensaje: str) -> None:
    raise SystemExit("FALLA " + mensaje)


def main() -> None:
    lista = json.loads((RAIZ / "casa" / "monedas.json").read_text(encoding="utf-8"))
    if lista.get("tomado") != "2026-11-29":
        _falla("la lista no está fechada")
    for casa in ("bybit", "okx", "mexc"):
        monedas = lista.get(casa) or []
        if len(monedas) < 100 or "BTC" not in monedas or "ETH" not in monedas or "LTC" not in monedas:
            _falla(f"{casa} no trae las monedas de siempre: {len(monedas)}")
    if len(lista["okx"]) < 400:
        _falla("OKX no se puso al día")
    pagina = (RAIZ / "pantalla" / "index.html").read_text(encoding="utf-8")
    if "Margen" not in pagina or 'id="lista-santos"' not in pagina or 'id="santos"' not in pagina:
        _falla("la pantalla no abre Santos como buscador")
    if "Buscar monedas" in pagina or 'id="busca"' in pagina:
        _falla("sigue el bloque viejo de buscar monedas")
    if ">Aire<" in pagina:
        _falla("la casilla sigue diciendo aire")
    print(f"OK  monedas: bybit {len(lista['bybit'])}, okx {len(lista['okx'])}, mexc {len(lista['mexc'])}")


if __name__ == "__main__":
    main()
