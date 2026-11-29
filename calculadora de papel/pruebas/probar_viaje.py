"""El cero del viaje, en seco. No es el promedio de lo que sigue abierto."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from casa.viaje import Libro  # noqa: E402


def _cerca(a: float | None, b: float, nombre: str) -> None:
    if a is None or abs(a - b) > 1e-9:
        raise SystemExit(f"FALLA {nombre}: salio {a}, debia {b}")
    print(f"OK  {nombre} = {a}")


def _promedio_de_compras(compras: list[tuple[float, float]]) -> float:
    masa = 0.0
    costo = 0.0
    for cantidad, precio in compras:
        masa += cantidad
        costo += cantidad * precio
    return costo / masa


def caso_venta_barata() -> None:
    """Seis compras de 100 a 90. Promedio 95.
    Vende 1 en 91 y 1 en 93. El viaje exige 96.5, no 95.
    """
    libro = Libro()
    for px in (100, 98, 96, 94, 92, 90):
        libro.abrir_largo(1, px)
    _cerca(libro.largo.quiebre(), 95.0, "antes de vender, quiebre 95")
    libro.reducir_largo(1, 91)
    libro.reducir_largo(1, 93)
    mentira = _promedio_de_compras([(1, px) for px in (100, 98, 96, 94, 92, 90)])
    real = libro.largo.quiebre()
    if real is None or abs(real - mentira) < 1e-9:
        raise SystemExit(f"FALLA se quedo en el promedio {mentira}")
    _cerca(real, 96.5, "venta barata sube el quiebre a 96.5")
    _cerca(libro.largo.masa_negociada, 570.0, "la masa negociada no olvida lo vendido")
    if abs(libro.largo.cantidad - 4) > 1e-9:
        raise SystemExit("FALLA cantidad")
    promedio_resto = (100 + 98 + 96 + 94) / 4
    if abs(real - promedio_resto) < 1e-6:
        raise SystemExit("FALLA quiebre = promedio del resto")
    print(f"    la casa diria {mentira}; el resto barato diria {promedio_resto}")


def caso_venta_cara_baja_quiebre() -> None:
    libro = Libro()
    libro.abrir_largo(1, 100)
    libro.reducir_largo(0.5, 150)
    _cerca(libro.largo.quiebre(), 50.0, "venta cara baja el quiebre")
    _cerca(libro.largo.masa_negociada, 100.0, "masa negociada sigue en 100")


def caso_no_voltea() -> None:
    libro = Libro()
    libro.abrir_largo(2, 100)
    tomado = libro.reducir_largo(5, 80)
    if abs(tomado - 2) > 1e-9:
        raise SystemExit(f"FALLA redujo {tomado}, debia 2")
    if libro.largo.vivo() or libro.corto.vivo():
        raise SystemExit("FALLA el sobrante abrio el otro lado")
    if libro.largo.quiebre() is not None:
        raise SystemExit("FALLA sin monedas invento quiebre")
    _cerca(libro.largo.masa_negociada, 200.0, "vaciar no olvida la masa")
    _cerca(libro.largo.entrada(), 100.0, "la entrada sigue en 100")
    libro.abrir_largo(1, 100)
    _cerca(libro.largo.quiebre(), 140.0, "el mismo lado sigue con la perdida")
    print("OK  morir no abre corto")


def caso_voltear_si_reinicia() -> None:
    libro = Libro()
    libro.abrir_largo(1, 100)
    libro.reducir_largo(1, 110)
    libro.abrir_largo(1, 100)
    _cerca(libro.largo.entrada(), 100.0, "las ventas no mueven la entrada")
    _cerca(libro.largo.quiebre(), 90.0, "la venta cara ya bajo el quiebre")
    _cerca(libro.largo.masa_negociada, 200.0, "siguen las dos entradas")
    libro.voltear()
    if libro.largo.entrada() is not None or libro.largo.masa_negociada != 0:
        raise SystemExit("FALLA el volteo dejo memoria")
    libro.abrir_corto(1, 40)
    _cerca(libro.corto.quiebre(), 40.0, "el corto nace en 40")
    _cerca(libro.corto.masa_negociada, 40.0, "el corto no hereda la masa larga")
    if libro.largo.vivo():
        raise SystemExit("FALLA el largo volvio al voltear")
    print("OK  voltear nace de cero")


def caso_dos_viajes() -> None:
    libro = Libro()
    libro.abrir_largo(2, 100)
    libro.abrir_corto(3, 50)
    libro.reducir_largo(1, 90)
    if not libro.corto.vivo():
        raise SystemExit("FALLA reducir el largo mato al corto")
    _cerca(libro.corto.quiebre(), 50.0, "el corto no se entero del largo")
    _cerca(libro.largo.quiebre(), 110.0, "el largo no se entero del corto")


def caso_corto_cobertura_cara() -> None:
    libro = Libro()
    libro.abrir_corto(1, 100)
    libro.reducir_corto(0.5, 120)
    _cerca(libro.corto.quiebre(), 80.0, "cobertura cara baja el quiebre del corto")
    if libro.largo.vivo():
        raise SystemExit("FALLA cubrir el corto abrio un largo")
    print("OK  cubrir no abre largo")


def caso_precios_no_se_promedian_por_orden() -> None:
    libro = Libro()
    libro.abrir_largo(100 / 100, 100)
    libro.abrir_largo(100 / 50, 50)
    _cerca(libro.largo.quiebre(), 200 / 3, "pesa la cantidad, no el numero de ordenes")


def caso_reducir_en_cero_no_hace_nada() -> None:
    libro = Libro()
    tomado = libro.reducir_largo(1, 100)
    if tomado != 0 or libro.largo.vivo() or libro.corto.vivo():
        raise SystemExit("FALLA reducir en vacio invento bolsa")
    print("OK  reducir en vacio no inventa bolsa")


def main() -> None:
    caso_venta_barata()
    caso_venta_cara_baja_quiebre()
    caso_no_voltea()
    caso_voltear_si_reinicia()
    caso_dos_viajes()
    caso_corto_cobertura_cara()
    caso_precios_no_se_promedian_por_orden()
    caso_reducir_en_cero_no_hace_nada()
    print("VIAJE EN PIE")


if __name__ == "__main__":
    main()
