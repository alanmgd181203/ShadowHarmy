"""Cuenta si el tonto olvida las bolsas que ya vació. No toca al cazador vivo."""
from __future__ import annotations

import json
from pathlib import Path

from cirugias.hiron.papel import Papel
from cirugias.hiron.viaje import Viaje

AQUI = Path(__file__).resolve().parent


def recordar(lado: str, precios: list[float], masa: float, marca: float) -> None:
    libro = Papel("verde", lado)
    for px in precios:
        libro.ver_precio(px)
    trozo = masa / len(libro.toques)
    viaje = Viaje(lado)
    pagado = 0.0
    cobrado = 0.0
    cerrado = 0.0
    muertes = 0
    for accion, px in libro.toques:
        coins = trozo / px
        if accion == "abrir":
            viaje.abrir(coins, px)
            pagado += trozo
            continue
        estaba = viaje.vivo()
        tomado = viaje.reducir(coins, px)
        cobrado += tomado * px
        if estaba and not viaje.vivo():
            cerrado += cobrado - pagado
            muertes += 1
            pagado = 0.0
            cobrado = 0.0
    if viaje.vivo() and viaje.quiebre() is not None:
        if lado == "LONG":
            abierto = (marca - viaje.quiebre()) * viaje.cantidad
        else:
            abierto = (viaje.quiebre() - marca) * viaje.cantidad
    else:
        abierto = cobrado - pagado
    print(
        f"  {lado} muertes {muertes}  ganado_y_olvidado {cerrado:.2f}  "
        f"lo_que_aun_reporta {abierto:.2f}  toques {len(libro.toques)}"
    )


def main() -> None:
    casos = {
        "SUI": (0.7255, 1.2274, 558.95, 718.47),
        "CP": (0.02, 0.0131, 2013.59, 2449.49),
    }
    for activo, (cero, last, largo, corto) in casos.items():
        velas = list((AQUI / "_velas").glob(f"{activo}-USDT-SWAP_*.json"))
        precios = [cero] + json.loads(velas[0].read_text(encoding="utf-8")) + [last]
        print(activo)
        recordar("LONG", precios, largo, last)
        recordar("SHORT", precios, corto, last)


if __name__ == "__main__":
    main()
