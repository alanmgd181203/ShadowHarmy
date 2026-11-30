"""Una sola puerta. La casa que se elige es la única que cuenta.

Bybit no presta sus fórmulas a MEXC ni a OKX.
MEXC no presta las suyas a las otras. OKX cuenta con las suyas:
allí el cien por ciento es el aire que apenas cubre el mínimo.
"""

from __future__ import annotations


def medir(pedido: dict) -> dict:
    casa = str(pedido.get("casa", "")).strip().lower()
    if casa == "bybit":
        modo = str(pedido.get("modo", "cross")).strip().lower()
        if modo not in ("", "cross", "cruzado"):
            raise ValueError("Bybit, en esta casa de papel, solo mide cruzado.")
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("bybit", pedido)
        return _bybit(pedido)
    if casa == "mexc":
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("mexc", pedido)
        if str(pedido.get("caso", "")).strip().lower() == "semilla":
            return _mexc_semilla(pedido)
        return _mexc(pedido)
    if casa == "okx":
        if str(pedido.get("camino", "")).strip().lower() == "racha":
            return _racha("okx", pedido)
        return _okx(pedido)
    raise ValueError("La casa tiene que ser Bybit, MEXC u OKX.")


def _escala(pedido: dict) -> dict:
    paso = float(pedido.get("paso", 0.01))
    if paso <= 0:
        raise ValueError("El paso tiene que ser positivo.")
    if "ordenes" in pedido:
        ordenes = int(pedido["ordenes"])
    elif "caida" in pedido:
        ordenes = int(round(float(pedido["caida"]) / paso))
    else:
        ordenes = 30
    if ordenes < 1:
        raise ValueError("La caída no alcanza ni para una orden.")
    santos = int(pedido.get("santos", 1))
    if santos < 1:
        raise ValueError("Tiene que haber al menos un Santo.")
    escudo = pedido.get("escudo", False)
    if isinstance(escudo, str):
        escudo = escudo.strip().lower() in ("1", "si", "sí", "on", "true")
    return {
        "aire": float(pedido.get("aire", 10)),
        "santos": santos,
        "orden": float(pedido.get("orden", 1)),
        "paso": paso,
        "ordenes": ordenes,
        "precio": float(pedido.get("precio", 100)),
        "santo": str(pedido.get("santo", "LTC")).upper(),
        "tasa": float(pedido.get("tasa", 0.005)),
        "apalancamiento": float(pedido.get("apalancamiento", 10)),
        "escudo": bool(escudo),
        "precio_btc": float(pedido.get("precio_btc", 100)),
        "caida_btc": float(pedido.get("caida_btc", 0)),
    }


def _companeras(pedido: dict) -> list[dict]:
    """Otras monedas en el mismo aire. Si no vienen, la cuenta sigue con una."""
    crudo = pedido.get("companeras")
    if not crudo:
        return []
    if isinstance(crudo, dict):
        crudo = [crudo]
    if not isinstance(crudo, list):
        raise ValueError("Las otras monedas van juntas, cada una con su precio.")
    salida = []
    vistas: set[str] = set()
    for item in crudo:
        if not isinstance(item, dict):
            raise ValueError("Cada moneda trae su nombre y su precio.")
        nombre = str(item.get("santo", "")).strip().upper()
        if not nombre:
            raise ValueError("La otra moneda no tiene nombre.")
        if nombre in vistas:
            raise ValueError(f"{nombre} ya está en la cuenta.")
        vistas.add(nombre)
        precio = float(item.get("precio", 0))
        if precio <= 0:
            raise ValueError(f"El precio de {nombre} tiene que ser positivo.")
        caida = float(item.get("caida", 0))
        if caida < 0:
            raise ValueError(f"La caída de {nombre} no puede ser negativa.")
        salida.append({"santo": nombre, "precio": precio, "caida": caida})
    return salida


def _tramos(precio: float, paso: float, caida: float, orden_usd: float) -> tuple[list[tuple[float, float]], float]:
    """Entradas de la orden por peldaño, y el precio donde queda el mark.

    Caída cero: una sola compra en su precio, y ese precio no se mueve.
    """
    if precio <= 0 or paso <= 0 or orden_usd <= 0:
        raise ValueError("El precio, el paso y la orden tienen que ser positivos.")
    if caida <= 1e-12:
        return [(precio, orden_usd / precio)], precio
    ordenes = int(round(caida / paso))
    if ordenes < 1:
        raise ValueError("La caída de la otra moneda no alcanza ni para una orden.")
    tramos = []
    for i in range(ordenes):
        entrada = precio * (1.0 - paso * i)
        if entrada <= 0:
            raise ValueError("El precio de la otra moneda se fue a cero.")
        tramos.append((entrada, orden_usd / entrada))
    mark = precio * (1.0 - paso * ordenes)
    if mark <= 0:
        raise ValueError("La caída de la otra moneda se llevó el precio.")
    return tramos, mark


def _revisar_otras(e: dict, otras: list[dict]) -> list[dict]:
    for otra in otras:
        if otra["santo"] == e["santo"]:
            raise ValueError(f"{e['santo']} ya es la primera moneda. La segunda es otra.")
        if e["escudo"] and otra["santo"] == "BTC":
            raise ValueError("BTC ya camina como escudo. La segunda moneda es otra.")
    return otras


def _nota_varias(primera: str, otras: list[dict], borde_sola, borde_quieta, vacia: bool) -> str:
    nombres = " y ".join(otra["santo"] for otra in otras)
    precios = ", ".join(f"{otra['santo']} sale en {_num(otra['precio'])}" for otra in otras)
    queda = "se quedan quietas" if len(otras) > 1 else "se queda quieta"
    quieta = "quietas" if len(otras) > 1 else "quieta"
    if vacia:
        return (
            f" {precios}. Caen en el mismo aire y la cuenta se vacía. "
            f"Si {nombres} {queda}, el borde de {primera} sigue en {_num(borde_quieta)}. "
            f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
        )
    todas_quietas = all(otra["caida"] <= 1e-12 for otra in otras)
    if todas_quietas:
        return (
            f" {precios}, y no cae. Comparte el aire sin sumar herida. "
            f"El borde de {primera}, con {nombres} {quieta}, queda en {_num(borde_quieta)}. "
            f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
        )
    return (
        f" {precios}. Comparte el aire y suma su herida. "
        f"El borde de {primera}, con las demás quietas a la hora de buscarlo, queda en {_num(borde_quieta)}. "
        f"Sin {nombres}, {primera} aguanta hasta {_num(borde_sola)}."
    )


def _puntos_caida(precio: float, paso: float, ordenes: int) -> list[dict]:
    return [
        {"paso": i, "precio": round(precio * (1.0 - paso * i), 6)}
        for i in range(ordenes + 1)
    ]


def _dibujo_recta(e: dict, otras: list[dict], borde) -> dict:
    """La caída, peldaño a peldaño. El último punto es donde queda el precio."""
    series = [{"nombre": e["santo"], "puntos": _puntos_caida(e["precio"], e["paso"], e["ordenes"])}]
    for otra in otras:
        if otra["caida"] <= 1e-12:
            puntos = [{"paso": i, "precio": round(otra["precio"], 6)} for i in range(e["ordenes"] + 1)]
        else:
            puntos = _puntos_caida(otra["precio"], e["paso"], int(round(otra["caida"] / e["paso"])))
        series.append({"nombre": otra["santo"], "puntos": puntos})
    return {
        "tipo": "recta",
        "titulo": "La caída, peldaño a peldaño",
        "nota": "Cada punto es una orden. La raya es el borde: si el precio de la primera llega ahí, con las demás quietas, el aire se acaba.",
        "borde": None if borde is None else round(float(borde), 6),
        "series": series,
    }


def _dia_dibujo(vela: dict, aire, marcas: list[str]) -> dict:
    from casa.racha import etiqueta

    return {
        "etiqueta": etiqueta(int(vela["t"])),
        "o": round(float(vela["o"]), 4),
        "h": round(float(vela["h"]), 4),
        "l": round(float(vela["l"]), 4),
        "c": round(float(vela["c"]), 4),
        "aire": None if aire is None else round(float(aire), 4),
        "marcas": marcas,
    }


def _dibujo_racha(dias: list[dict]) -> dict:
    return {
        "tipo": "racha",
        "titulo": "La racha, día a día",
        "nota": "Arriba, el precio del día. Abajo, el aire al cierre de ese día. El punto de oro es una compra. El punto claro es la red. Si un día se marca vaciado, el rebote de después no lo deshace.",
        "dias": dias,
    }


def _bybit(pedido: dict) -> dict:
    from dataclasses import replace

    from casa.bybit import calculate_account_risk, find_liquidation_threshold
    from casa.semilla import escalera_larga
    from casa.tipos import Position

    e = _escala(pedido)
    estado = escalera_larga(
        asset=e["santo"],
        aire=e["aire"],
        orden_usd=e["orden"] * e["santos"],
        paso=e["paso"],
        ordenes=e["ordenes"],
        precio_inicial=e["precio"],
    )
    nota = ""
    posiciones = list(estado.positions)
    precios = dict(estado.prices)
    if e["escudo"]:
        mark = _mark_btc(e)
        cara = e["orden"] * e["santos"] * e["ordenes"]
        posiciones.append(Position("BTC", "inverse", "short", cara, e["precio_btc"]))
        precios["BTC"] = mark
        nota = " El escudo inverso de BTC está puesto."
    estado = replace(
        estado,
        positions=tuple(posiciones),
        prices=precios,
        mmr=e["tasa"],
        leverage=e["apalancamiento"],
    )
    santo = e["santo"]
    otras = _revisar_otras(e, _companeras(pedido))
    borde_sola = find_liquidation_threshold(estado, santo, "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        posiciones = list(estado.positions)
        precios = dict(estado.prices)
        quietas = list(posiciones)
        precios_quietos = dict(precios)
        for otra in otras:
            tramos, mark = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                posiciones.append(Position(otra["santo"], "linear", "long", qty, entrada))
            precios[otra["santo"]] = mark
            quietas.append(Position(otra["santo"], "linear", "long", orden_usd / otra["precio"], otra["precio"]))
            precios_quietos[otra["santo"]] = otra["precio"]
        estado = replace(estado, positions=tuple(posiciones), prices=precios)
        quieto = replace(estado, positions=tuple(quietas), prices=precios_quietos)
        borde_quieta = find_liquidation_threshold(quieto, santo, "down")
    riesgo = calculate_account_risk(estado)
    borde = find_liquidation_threshold(estado, santo, "down")
    herida = -riesgo.unrealized_pnl
    if riesgo.liquidated:
        cierre = "Se vació."
    else:
        cierre = "No se vació."
    if borde.price is None:
        borde_texto = "Esa caída, con las demás quietas, no llega a vaciarla."
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, el borde está en {_num(borde.price)}."
    if otras:
        nota += _nota_varias(santo, otras, borde_sola.price, borde_quieta.price, riesgo.liquidated)
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(riesgo.equity)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "bybit",
        "sentada": True,
        "ley": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "vacia": riesgo.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, borde.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(riesgo.equity)},
            {"nombre": "Se vació", "valor": "sí" if riesgo.liquidated else "no"},
            {"nombre": "Borde", "valor": _num(borde.price) if borde.price is not None else "no llega"},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _mexc(pedido: dict) -> dict:
    from casa.mexc import MexcAccount, MexcPosition, calculateLiquidationPrice, calculateMaintenanceMargin

    modo = str(pedido.get("modo", "isolated")).strip().lower()
    if modo in ("aislado", "isolated"):
        modo = "isolated"
    elif modo in ("cruzado", "cross"):
        modo = "cross"
    else:
        raise ValueError("En MEXC el modo es aislado o cruzado.")
    lado = str(pedido.get("lado", "long")).strip().lower()
    if lado not in ("long", "short"):
        raise ValueError("El lado es largo o corto.")
    pos = MexcPosition(
        symbol=str(pedido.get("santo", "BTC_USDT")).upper(),
        kind="linear",
        side=lado,  # type: ignore[arg-type]
        contracts=float(pedido.get("contratos", 10_000)),
        contract_size=float(pedido.get("tamano", 0.0001)),
        entry=float(pedido.get("entrada", 8_000)),
        fair=float(pedido.get("entrada", 8_000)),
        leverage=float(pedido.get("apalancamiento", 25)),
        mode=modo,  # type: ignore[arg-type]
        mmr=float(pedido.get("tasa", 0.005)),
    )
    mantenimiento = calculateMaintenanceMargin(pos)
    if modo == "cross":
        aire = float(pedido.get("aire", 500))
        cuenta = MexcAccount(wallets={"USDT": aire}, positions=(pos,))
        precio = calculateLiquidationPrice(pos, "cross", cuenta)
        como = "cruzado"
    else:
        precio = calculateLiquidationPrice(pos, "isolated")
        como = "aislado"
    if precio is None:
        donde = "Con estos números no aparece un borde."
        valor = "no aparece"
    else:
        donde = f"se vacía en {_num(precio)}."
        valor = _num(precio)
    texto = f"Con las fórmulas de MEXC, {como}, el mantenimiento es {_num(mantenimiento)} y {donde}"
    return {
        "casa": "mexc",
        "sentada": True,
        "ley": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "vacia": None,
        "texto": texto,
        "lineas": [
            {"nombre": "Modo", "valor": como},
            {"nombre": "Mantenimiento", "valor": _num(mantenimiento)},
            {"nombre": "Se vacía en", "valor": valor},
        ],
    }


def _mexc_semilla(pedido: dict) -> dict:
    from casa.mexc import MexcAccount, MexcPosition, calculateAccountRisk, findLiquidationThreshold

    e = _escala(pedido)
    modo = str(pedido.get("modo", "cross")).strip().lower()
    if modo in ("aislado", "isolated"):
        modo = "isolated"
    elif modo in ("", "cruzado", "cross"):
        modo = "cross"
    else:
        raise ValueError("En MEXC el modo es aislado o cruzado.")
    mark = e["precio"] * (1.0 - e["paso"] * e["ordenes"])
    if mark <= 0:
        raise ValueError("La caída se llevó el precio.")
    patas = []
    for i in range(e["ordenes"]):
        entrada = e["precio"] * (1.0 - e["paso"] * i)
        patas.append(
            MexcPosition(
                symbol=e["santo"],
                kind="linear",
                side="long",
                contracts=(e["orden"] * e["santos"]) / entrada,
                contract_size=1.0,
                entry=entrada,
                fair=mark,
                leverage=e["apalancamiento"],
                mode=modo,  # type: ignore[arg-type]
                mmr=e["tasa"],
            )
        )
    otras = _revisar_otras(e, _companeras(pedido))
    nota_aislada = ""
    if otras and modo == "isolated":
        nombres = " y ".join(otra["santo"] for otra in otras)
        nota_aislada = (
            f" En aislado cada moneda guarda su aire. {nombres} no entra: "
            "la segunda moneda solo comparte el aire en cruzado."
        )
        otras = []
    cuenta_sola = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(patas))
    borde_sola = findLiquidationThreshold(cuenta_sola, e["santo"], "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        quietas = list(patas)
        for otra in otras:
            tramos, mark_otra = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                patas.append(
                    MexcPosition(
                        symbol=otra["santo"],
                        kind="linear",
                        side="long",
                        contracts=qty,
                        contract_size=1.0,
                        entry=entrada,
                        fair=mark_otra,
                        leverage=e["apalancamiento"],
                        mode=modo,  # type: ignore[arg-type]
                        mmr=e["tasa"],
                    )
                )
            quietas.append(
                MexcPosition(
                    symbol=otra["santo"],
                    kind="linear",
                    side="long",
                    contracts=orden_usd / otra["precio"],
                    contract_size=1.0,
                    entry=otra["precio"],
                    fair=otra["precio"],
                    leverage=e["apalancamiento"],
                    mode=modo,  # type: ignore[arg-type]
                    mmr=e["tasa"],
                )
            )
        quieta = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(quietas))
        borde_quieta = findLiquidationThreshold(quieta, e["santo"], "down")
    cuenta = MexcAccount(wallets={"USDT": e["aire"]}, positions=tuple(patas))
    visto = calculateAccountRisk(patas, {"USDT": e["aire"]}, modo)
    herida = -sum(p.unrealized_pnl for p in visto.positions)
    bolsa = next((b for b in visto.purses if b.settle == "USDT"), None)
    aire = 0.0 if bolsa is None else bolsa.equity
    limite = findLiquidationThreshold(cuenta, e["santo"], "down")
    if visto.liquidated:
        cierre = "Se vació."
    else:
        cierre = "No se vació."
    if limite.price is None:
        borde_texto = "Esa caída, con las demás quietas, no llega a vaciarla."
        borde_valor = "no llega"
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, el borde está en {_num(limite.price)}."
        borde_valor = _num(limite.price)
    nota = nota_aislada
    if e["escudo"]:
        nota += " En MEXC el escudo inverso no bebe del mismo aire que el lineal, así que no lo mezclo."
    if otras:
        nota += _nota_varias(e["santo"], otras, borde_sola.price, borde_quieta.price, visto.liquidated)
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(aire)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "mexc",
        "sentada": True,
        "ley": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "vacia": visto.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, limite.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(aire)},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _mark_btc(e: dict) -> float:
    if e["precio_btc"] <= 0:
        raise ValueError("El precio de BTC tiene que ser positivo.")
    mark = e["precio_btc"] * (1.0 - e["caida_btc"])
    if mark <= 0:
        raise ValueError("La caída de BTC se llevó el precio.")
    return mark


def _okx(pedido: dict) -> dict:
    from dataclasses import replace

    from casa.okx import Moneda, Pata, borde, escalera, riesgo

    e = _escala(pedido)
    santo = e["santo"]
    cuenta = escalera(
        asset=santo,
        aire=e["aire"],
        orden_usd=e["orden"] * e["santos"],
        paso=e["paso"],
        ordenes=e["ordenes"],
        precio_inicial=e["precio"],
        mmr=e["tasa"],
    )
    nota = ""
    if e["escudo"]:
        mark = _mark_btc(e)
        cara = e["orden"] * e["santos"] * e["ordenes"]
        cuenta = replace(
            cuenta,
            patas=cuenta.patas + (Pata("BTC", "BTC", "inverse", "short", cara, e["precio_btc"], mark, e["tasa"]),),
            monedas=cuenta.monedas + (Moneda("BTC", 0.0, mark),),
        )
        nota = " El escudo inverso de BTC está puesto."
    otras = _revisar_otras(e, _companeras(pedido))
    borde_sola = borde(cuenta, santo, "down")
    borde_quieta = borde_sola
    if otras:
        orden_usd = e["orden"] * e["santos"]
        extra: list[Pata] = []
        quietas: list[Pata] = []
        for otra in otras:
            tramos, mark_otra = _tramos(otra["precio"], e["paso"], otra["caida"], orden_usd)
            for entrada, qty in tramos:
                extra.append(Pata(otra["santo"], "USDT", "linear", "long", qty, entrada, mark_otra, e["tasa"]))
            quietas.append(
                Pata(otra["santo"], "USDT", "linear", "long", orden_usd / otra["precio"], otra["precio"], otra["precio"], e["tasa"])
            )
        borde_quieta = borde(replace(cuenta, patas=cuenta.patas + tuple(quietas)), santo, "down")
        cuenta = replace(cuenta, patas=cuenta.patas + tuple(extra))
    visto = riesgo(cuenta)
    limite = borde(cuenta, santo, "down")
    herida = -visto.upl_usd
    if visto.liquidated:
        cierre = "Se vació: la razón bajó a uno o menos."
    else:
        cierre = "No se vació: la razón sigue por encima de uno."
    if limite.price is None:
        borde_texto = "Esa caída, con las demás quietas, no la baja hasta uno."
        borde_valor = "no llega"
    else:
        borde_texto = f"Si el precio sigue cayendo, sin órdenes nuevas, la razón baja a uno en {_num(limite.price)}."
        borde_valor = _num(limite.price)
    razon = "sin piso" if visto.ratio is None else _num(visto.ratio)
    if otras:
        nota += _nota_varias(santo, otras, borde_sola.price, borde_quieta.price, visto.liquidated)
    texto = (
        f"Herida de {_num(herida)}. Aire ajustado: {_num(visto.adjusted)}. "
        f"Razón de OKX: {razon}. {cierre} {borde_texto}{nota}"
    )
    return {
        "casa": "okx",
        "sentada": True,
        "ley": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
        "vacia": visto.liquidated,
        "texto": texto,
        "dibujo": _dibujo_recta(e, otras, limite.price),
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire ajustado", "valor": _num(visto.adjusted)},
            {"nombre": "Razón", "valor": razon},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ] + ([{"nombre": "Otra moneda", "valor": " y ".join(otra["santo"] for otra in otras)}] if otras else []),
    }


def _perfil_beru(pedido: dict) -> str:
    nombre = str(pedido.get("beru", "")).strip().lower().replace("í", "i")
    if nombre in ("", "apagado", "off", "no", "0"):
        return ""
    if nombre not in ("limpia", "normal", "dificil"):
        raise ValueError("Beru, en esta cinta, es limpia, normal o difícil.")
    return nombre


def _quiere_iron(pedido: dict) -> bool:
    valor = pedido.get("iron", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto")
    return bool(valor)


def _quiere_fantasma(pedido: dict) -> bool:
    """El fantasma es un interruptor. Apagado, el corte no lo sienta."""
    valor = pedido.get("fantasma", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto", "puesta")
    return bool(valor)


def _quiere_reloj(pedido: dict) -> bool:
    """El reloj es un interruptor. Apagado, la clase la elige la pantalla."""
    valor = pedido.get("reloj", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto", "puesta")
    return bool(valor)


def _quiere_caza(pedido: dict) -> bool:
    """La caza es un interruptor. Apagada, la escalera de un dólar no se mueve."""
    valor = pedido.get("caza", False)
    if isinstance(valor, str):
        return valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesta", "puesto")
    return bool(valor)


def _quiere_igris(pedido: dict) -> bool:
    """En la racha, el escudo viejo ya no se pone: camina Igris."""
    for clave in ("igris", "escudo"):
        valor = pedido.get(clave, False)
        if isinstance(valor, str):
            if valor.strip().lower() in ("1", "si", "sí", "on", "true", "puesto"):
                return True
        elif valor:
            return True
    return False


def _racha(casa: str, pedido: dict) -> dict:
    from casa.racha import caminar, cargar, cuando

    perfil = _perfil_beru(pedido)
    con_iron = _quiere_iron(pedido)
    con_igris = _quiere_igris(pedido) and casa != "mexc"
    e = _escala(pedido)
    if e["santo"] != "LTC":
        raise ValueError("La racha guardada es de LTC.")
    cinta = cargar(casa)
    con_reloj = _quiere_reloj(pedido)
    con_fantasma = _quiere_fantasma(pedido)
    if _quiere_caza(pedido):
        return _racha_caza(casa, pedido, e, cinta, perfil, con_iron, con_igris, con_reloj, con_fantasma)
    if perfil or con_iron or con_igris or con_reloj or con_fantasma:
        return _racha_beru(casa, pedido, e, cinta, perfil, con_iron, con_igris, con_reloj, con_fantasma)
    pasos = caminar(cinta["velas"], e["paso"])
    entradas: list[float] = []
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    modo = str(pedido.get("modo", "cross"))
    dias = []
    for vela, paso in zip(cinta["velas"], pasos):
        entradas.extend(paso["nuevas"])
        marcas = ["compra"] if paso["nuevas"] else []
        if not entradas:
            dias.append(_dia_dibujo(vela, e["aire"], marcas))
            continue
        aire, herida, muerto, _razon = _libro(casa, e, entradas, paso["low"], modo)
        if peor_aire is None or aire < peor_aire:
            peor_aire = aire
            peor_herida = herida
            peor_precio = paso["low"]
            peor_t = paso["t"]
        if muerto and not vacio:
            vacio = True
            vacio_t = paso["t"]
            marcas.append("vacio")
        aire_dia, _, _, _ = _libro(casa, e, entradas, paso["close"], modo)
        dias.append(_dia_dibujo(vela, aire_dia, marcas))
    if peor_aire is None:
        raise ValueError("La racha no llegó a llenar una orden.")
    ultimo = pasos[-1]
    aire_cierre, _herida_cierre, muerto_cierre, razon_cierre = _libro(
        casa, e, entradas, ultimo["close"], modo
    )
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nota = ""
    if casa == "mexc" and _quiere_igris(pedido):
        nota = " En MEXC el inverso no bebe del mismo aire que el lineal, así que Igris no se mezcla."
    elif e["escudo"]:
        nota = " El escudo no caminó: esta racha no trae cinta de BTC."
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    texto = (
        f"Racha real de LTC, del {de} al {a}. {de_quien} "
        f"Se llenaron {len(entradas)} órdenes. "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{cierre} Al cierre de la cinta, con el libro todavía abierto en papel, "
        f"el aire queda en {_num(aire_cierre)}.{razon_txt}{nota}"
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    return {
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": _dibujo_racha(dias),
        "lineas": [
            {"nombre": "Órdenes", "valor": str(len(entradas))},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
        ],
    }


def _racha_beru(casa: str, pedido: dict, e: dict, cinta: dict, perfil: str, con_iron: bool = False, con_igris: bool = False, con_reloj: bool = False, con_fantasma: bool = False) -> dict:
    """La misma cinta. Beru, si el perfil habla, suelta en la subida.

    Primero el mínimo, con el libro de ese momento. Después, si el cierre
    queda por encima del promedio, suelta hacia el suelo. Iron, si camina,
    mira la vuelta antes de las compras nuevas y el cierre después.
    """
    from casa.beru import soltar_en_recta, suelo_de_lo_abierto
    from casa.igris import Igris
    from casa.iron import Iron, campo_de_ganancia, cerrar_condenadas, ganancia_fraccion, marcar_condena
    from casa.racha import caminar, cargar_btc, cuando

    pasos = caminar(cinta["velas"], e["paso"])
    btc = cargar_btc() if con_igris else {}
    igris = None
    btc_visto = 0.0
    if con_igris:
        primera = btc.get(pasos[0]["t"])
        if primera is None:
            raise ValueError("La cinta de BTC no cubre el primer día de LTC.")
        igris = Igris(float(primera["o"]))
        btc_visto = float(primera["o"])
    orden = e["orden"] * e["santos"]
    modo = str(pedido.get("modo", "cross"))
    bolsa = e["aire"]
    lotes: list[list[float]] = []
    ordenes = 0
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    sueltas = 0.0
    realizado = 0.0
    hierro = None
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    nacio_t = None
    toque_t = None
    cerrado = 0.0
    ganado_iron = 0.0
    reloj = None
    reloj_sello = None
    reloj_ahora = None
    visto_sello = None
    visto_ahora = None
    fantasma = None
    corte_fantasma = None
    lado_fantasma = ""
    cero_fantasma = None

    def cerrar_dia(vela_btc: dict | None) -> None:
        nonlocal bolsa, btc_visto
        if igris is None or vela_btc is None:
            return
        bolsa += igris.ver(float(vela_btc["c"]))
        btc_visto = float(vela_btc["c"])

    dias: list[dict] = []
    velas_cinta = cinta["velas"]

    def anotar(indice: int, paso: dict, compro: bool, sueltas_antes: float) -> None:
        marcas = []
        if compro:
            marcas.append("compra")
        if sueltas > sueltas_antes + 1e-8:
            marcas.append("suelta")
        if toque_t == paso["t"]:
            marcas.append("iron")
        if vacio and vacio_t == paso["t"]:
            marcas.append("vacio")
        if _monedas(lotes) > 1e-8 or _pata_igris(igris) is not None:
            aire_dia, _, _, _ = _libro(
                casa, e, [], paso["close"], modo, bolsa, lotes, _pata_igris(igris), btc_visto
            )
        else:
            aire_dia = bolsa
        dias.append(_dia_dibujo(velas_cinta[indice], aire_dia, marcas))

    for indice, paso in enumerate(pasos):
        sellado_ahora = False
        compro = False
        sueltas_antes = sueltas
        vela_btc = btc.get(paso["t"]) if con_igris else None
        if con_igris and vela_btc is None:
            raise ValueError("La cinta de BTC no cubre un día de LTC.")
        if con_iron and hierro is not None and hierro.nacido and not hierro.tocada:
            monedas_antes = _monedas(lotes)
            if hierro.ver(paso["low"], monedas_antes):
                cuanto = hierro.a_cerrar(monedas_antes) or 0.0
                precio_oz = float(hierro.oz or paso["low"])
                pnl, tomado = cerrar_condenadas(lotes, cuanto, precio_oz)
                bolsa += pnl
                ganado_iron += pnl
                cerrado += tomado
                toque_t = paso["t"]
                if igris is not None and tomado > 0:
                    igris.solto(tomado * precio_oz)
                if con_fantasma and fantasma is None and monedas_antes > 1e-8 and _monedas(lotes) <= 1e-8:
                    fantasma = _sentar_fantasma(precio_oz)
                    corte_fantasma = precio_oz
                    sellado_ahora = True
        if fantasma is None:
            for entrada in paso["nuevas"]:
                compro = True
                lote = [orden / entrada, entrada]
                if con_iron:
                    lote.append(0.0)
                lotes.append(lote)
                ordenes += 1
                if igris is not None:
                    igris.tomo(orden)
        if not _monedas(lotes):
            if con_fantasma and fantasma is not None:
                fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                    fantasma, [paso["close"]] if sellado_ahora else [paso["low"], paso["close"]],
                    lado_fantasma, cero_fantasma,
                )
            reloj = None
            reloj_sello = None
            reloj_ahora = None
            cerrar_dia(vela_btc)
            anotar(indice, paso, compro, sueltas_antes)
            continue
        aire, herida, muerto, _razon = _libro(
            casa, e, [], paso["low"], modo, bolsa, lotes, _pata_igris(igris), btc_visto
        )
        if peor_aire is None or aire < peor_aire:
            peor_aire = aire
            peor_herida = herida
            peor_precio = paso["low"]
            peor_t = paso["t"]
        if muerto and not vacio:
            vacio = True
            vacio_t = paso["t"]
            if con_fantasma and fantasma is None:
                fantasma = _sentar_fantasma(paso["low"])
                corte_fantasma = paso["low"]
                sellado_ahora = True
        if con_fantasma and fantasma is not None:
            fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                fantasma, [paso["close"]] if sellado_ahora else [paso["low"], paso["close"]],
                lado_fantasma, cero_fantasma,
            )
        monedas = _monedas(lotes)
        suelo = None
        if monedas > 1e-8:
            promedio = _costo(lotes) / monedas
            suelo = suelo_de_lo_abierto(promedio, monedas)
            if con_reloj:
                if paso["nuevas"]:
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho = _paso_reloj(reloj, lotes, paso["low"], paso["close"], promedio, suelo)
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                bolsa += hecho["pnl"]
                realizado += hecho["pnl"]
                sueltas += hecho["monedas"]
                if igris is not None and hecho["dolares"] > 0:
                    igris.solto(hecho["dolares"])
                if _monedas(lotes) <= 1e-8:
                    reloj = None
            elif perfil in ("normal", "dificil") and paso["close"] > promedio and suelo is not None:
                # Sin reloj, el cero es el promedio. La clase la elige la pantalla.
                hecho = soltar_en_recta(perfil, promedio, suelo, lotes, paso["close"])
                bolsa += hecho["pnl"]
                realizado += hecho["pnl"]
                sueltas += hecho["monedas"]
                if igris is not None:
                    igris.solto(float(hecho.get("dolares") or 0))
        if not con_iron or paso["close"] <= 0 or (hierro is not None and hierro.tocada):
            cerrar_dia(vela_btc)
            anotar(indice, paso, compro, sueltas_antes)
            continue
        monedas = _monedas(lotes)
        if hierro is None or not hierro.nacido:
            if suelo is not None and _clase_para_iron(con_reloj, clase_iron, reloj_sello, reloj_ahora) is not None:
                clase_iron = _clase_para_iron(con_reloj, clase_iron, reloj_sello, reloj_ahora)
                candidato = Iron("LONG", clase_iron, suelo)
                candidato.ver(paso["close"], monedas)
                if candidato.nacido:
                    hierro = candidato
                    if monedas > 1e-8:
                        marcar_condena(lotes)
                    nacio_t = paso["t"]
            cerrar_dia(vela_btc)
            anotar(indice, paso, compro, sueltas_antes)
            continue
        hierro.ver(paso["close"], monedas)
        cerrar_dia(vela_btc)
        anotar(indice, paso, compro, sueltas_antes)
    if peor_aire is None:
        raise ValueError("La racha no llegó a llenar una orden.")
    ultimo = pasos[-1]
    aire_cierre, _herida_cierre, _muerto_cierre, razon_cierre = _libro(
        casa, e, [], ultimo["close"], modo, bolsa, lotes, _pata_igris(igris), btc_visto
    )
    queda = _monedas(lotes)
    nota_iron = ""
    if con_iron:
        nota_iron = _nota_iron(
            hierro, clase_iron, perfil, nacio_t, toque_t, cerrado, ganado_iron, queda, realizado, ultimo["close"], lotes, cuando
        )
    frase, valor = ("", "")
    if con_reloj:
        frase, valor = _frase_reloj(visto_sello, visto_ahora, sueltas, con_fantasma)
    frase_fantasma, valor_fantasma = ("", "")
    if con_fantasma:
        frase_fantasma, valor_fantasma = _frase_fantasma(corte_fantasma, lado_fantasma, cero_fantasma)
    return _texto_beru(
        casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
        vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado, queda, cuando, nota_iron,
        _linea_iron(hierro, cerrado) if con_iron else None,
        _nota_igris(igris, casa, _quiere_igris(pedido)),
        _linea_igris(igris) if con_igris else None,
        frase,
        valor,
        frase_fantasma,
        valor_fantasma,
        _dibujo_racha(dias),
    )


def _racha_caza(casa: str, pedido: dict, e: dict, cinta: dict, perfil: str, con_iron: bool = False, con_igris: bool = False, con_reloj: bool = False, con_fantasma: bool = False) -> dict:
    """La cinta con la caza de verdad. El cero es el quiebre del viaje, no el promedio.

    Primero el mínimo, con lo que ya estaba abierto. La compra de la Oz
    se cobra al cierre, porque la vela no dice si el precio volvió.
    La sangre, si suena, apaga la red antes de que esa mecha la cobre.
    """
    from casa.beru import soltar_en_recta, suelo_de_lo_abierto
    from casa.caza import Cazador
    from casa.igris import Igris
    from casa.iron import Iron, cerrar_condenadas, factor_de_ganancia, ganancia_fraccion, marcar_condena
    from casa.racha import cargar_btc, cuando
    from casa.viaje import Libro

    velas = cinta["velas"]
    wake = float(velas[0]["o"])
    caza = Cazador(wake)
    viaje = Libro()
    btc = cargar_btc() if con_igris else {}
    igris = None
    btc_visto = 0.0
    if con_igris:
        primera = btc.get(int(velas[0]["t"]))
        if primera is None:
            raise ValueError("La cinta de BTC no cubre el primer día de LTC.")
        igris = Igris(float(primera["o"]))
        btc_visto = float(primera["o"])
    modo = str(pedido.get("modo", "cross"))
    bolsa = e["aire"]
    lotes: list[list[float]] = []
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    sueltas = 0.0
    realizado_beru = 0.0
    realizado_caza = 0.0
    realizado_vida = 0.0
    mecha = None
    mecha_t = None
    mecha_abierta = False
    hierro = None
    clase_iron = perfil if perfil in ("limpia", "normal", "dificil") else "normal"
    nacio_t = None
    toque_t = None
    cerrado = 0.0
    ganado_iron = 0.0
    reloj = None
    reloj_sello = None
    reloj_ahora = None
    visto_sello = None
    visto_ahora = None
    fantasma = None
    corte_fantasma = None
    lado_fantasma = ""
    cero_fantasma = None

    def cerrar_dia(vela_btc: dict | None) -> None:
        nonlocal bolsa, btc_visto
        if igris is None or vela_btc is None:
            return
        bolsa += igris.ver(float(vela_btc["c"]))
        btc_visto = float(vela_btc["c"])

    def factor_de_ahora(precio: float) -> float:
        monedas = _monedas(lotes)
        if monedas <= 1e-8 or precio <= 0:
            return 1.0
        flotante = sum(lote[0] * (precio - lote[1]) for lote in lotes if lote[0] > 1e-8)
        return factor_de_ganancia(ganancia_fraccion(realizado_vida, flotante, monedas * precio))

    dias: list[dict] = []
    for vela in velas:
        sellado_ahora = False
        compro = False
        cobro = False
        t = int(vela["t"])
        low = float(vela["l"])
        high = float(vela["h"])
        close = float(vela["c"])
        if mecha is None or low < mecha:
            mecha = low
            mecha_t = t
            mecha_abierta = _monedas(lotes) > 1e-8
        vela_btc = btc.get(t) if con_igris else None
        if con_igris and vela_btc is None:
            raise ValueError("La cinta de BTC no cubre un día de LTC.")
        if con_iron and hierro is not None and hierro.nacido and not hierro.tocada:
            monedas_antes = _monedas(lotes)
            if hierro.ver(low, monedas_antes):
                cuanto = hierro.a_cerrar(monedas_antes) or 0.0
                precio_oz = float(hierro.oz or low)
                pnl, tomado = cerrar_condenadas(lotes, cuanto, precio_oz)
                bolsa += pnl
                ganado_iron += pnl
                realizado_vida += pnl
                cerrado += tomado
                toque_t = t
                if tomado > 1e-12:
                    viaje.reducir_largo(tomado, precio_oz)
                if igris is not None and tomado > 0:
                    igris.solto(tomado * precio_oz)
                if con_fantasma and fantasma is None and monedas_antes > 1e-8 and _monedas(lotes) <= 1e-8:
                    fantasma = _sentar_fantasma(precio_oz)
                    corte_fantasma = precio_oz
                    sellado_ahora = True
        if (
            con_fantasma
            and fantasma is None
            and not vacio
            and (_monedas(lotes) > 1e-8 or _pata_igris(igris) is not None)
        ):
            _aire, _herida, pre_muerto, _razon = _libro(
                casa, e, [], low, modo, bolsa, lotes, _pata_igris(igris), btc_visto
            )
            if pre_muerto:
                fantasma = _sentar_fantasma(low)
                corte_fantasma = low
                sellado_ahora = True
        if fantasma is None:
            hechos = caza.ver(low, high, close, factor_de_ahora(close))
        else:
            hechos = []
        if _monedas(lotes) > 1e-8 or _pata_igris(igris) is not None:
            aire, herida, muerto, _razon = _libro(
                casa, e, [], low, modo, bolsa, lotes, _pata_igris(igris), btc_visto
            )
            if peor_aire is None or aire < peor_aire:
                peor_aire = aire
                peor_herida = herida
                peor_precio = low
                peor_t = t
            if muerto and not vacio:
                vacio = True
                vacio_t = t
        for hecho in hechos:
            if hecho["tipo"] == "toma":
                compro = True
                dolares = float(hecho["dolares"])
                precio = float(hecho["precio"])
                if dolares <= 1e-8 or precio <= 0:
                    continue
                lote = [dolares / precio, precio]
                if con_iron:
                    lote.append(0.0)
                lotes.append(lote)
                viaje.abrir_largo(lote[0], precio)
                if igris is not None:
                    igris.tomo(dolares)
            elif hecho["tipo"] == "red":
                cobro = True
                precio = float(hecho["precio"])
                pnl, tomado = _vaciar_lotes(lotes, precio)
                if tomado > 1e-12:
                    bolsa += pnl
                    realizado_caza += pnl
                    viaje.reducir_largo(tomado, precio)
                    if igris is not None:
                        igris.solto(tomado * precio)
        if con_fantasma and fantasma is not None:
            fantasma, lado_fantasma, cero_fantasma = _oir_fantasma(
                fantasma, [close] if sellado_ahora else [low, close],
                lado_fantasma, cero_fantasma,
            )
            if fantasma is not None and fantasma.lado == "LONG" and not vacio:
                caza = _renacer_caza(caza, fantasma.cero)
                fantasma = None
        q = viaje.largo.quiebre()
        suelo = None
        if q is not None and _monedas(lotes) > 1e-8:
            suelo = suelo_de_lo_abierto(q, _monedas(lotes))
            if con_reloj:
                if any(h["tipo"] == "toma" for h in hechos):
                    reloj = None
                    reloj_sello = None
                    reloj_ahora = None
                reloj, hecho = _paso_reloj(reloj, lotes, low, close, q, suelo)
                reloj_sello, reloj_ahora, visto_sello, visto_ahora = _mirar_reloj(
                    reloj, reloj_sello, reloj_ahora, visto_sello, visto_ahora
                )
                bolsa += hecho["pnl"]
                realizado_beru += hecho["pnl"]
                realizado_vida += hecho["pnl"]
                sueltas += hecho["monedas"]
                if hecho["monedas"] > 1e-12 and hecho["dolares"] > 0:
                    viaje.reducir_largo(hecho["monedas"], hecho["dolares"] / hecho["monedas"])
                if igris is not None and hecho["dolares"] > 0:
                    igris.solto(hecho["dolares"])
                if _monedas(lotes) <= 1e-8:
                    reloj = None
            elif perfil in ("normal", "dificil") and close > q and suelo is not None:
                hecho = soltar_en_recta(perfil, q, suelo, lotes, close)
                bolsa += hecho["pnl"]
                realizado_beru += hecho["pnl"]
                realizado_vida += hecho["pnl"]
                sueltas += hecho["monedas"]
                if hecho["monedas"] > 1e-12 and hecho["dolares"] > 0:
                    viaje.reducir_largo(hecho["monedas"], hecho["dolares"] / hecho["monedas"])
                if igris is not None:
                    igris.solto(float(hecho.get("dolares") or 0))
        if con_iron and close > 0 and (hierro is None or not hierro.tocada):
            monedas = _monedas(lotes)
            if hierro is None or not hierro.nacido:
                if suelo is not None and _clase_para_iron(con_reloj, clase_iron, reloj_sello, reloj_ahora) is not None:
                    clase_iron = _clase_para_iron(con_reloj, clase_iron, reloj_sello, reloj_ahora)
                    candidato = Iron("LONG", clase_iron, suelo)
                    candidato.ver(close, monedas)
                    if candidato.nacido:
                        hierro = candidato
                        if monedas > 1e-8:
                            marcar_condena(lotes)
                        nacio_t = t
            else:
                hierro.ver(close, monedas)
        if _monedas(lotes) <= 1e-8:
            realizado_vida = 0.0
            reloj = None
            reloj_sello = None
            reloj_ahora = None
        cerrar_dia(vela_btc)
        marcas = []
        if compro:
            marcas.append("compra")
        if cobro:
            marcas.append("red")
        if toque_t == t:
            marcas.append("iron")
        if vacio and vacio_t == t:
            marcas.append("vacio")
        if _monedas(lotes) > 1e-8 or _pata_igris(igris) is not None:
            aire_dia, _, _, _ = _libro(
                casa, e, [], close, modo, bolsa, lotes, _pata_igris(igris), btc_visto
            )
        else:
            aire_dia = bolsa
        dias.append(_dia_dibujo(vela, aire_dia, marcas))
        if abs(viaje.largo.cantidad - _monedas(lotes)) > 1e-4:
            raise ValueError("El viaje y la bolsa de monedas no coinciden.")
    ultimo = velas[-1]
    queda = _monedas(lotes)
    aire_cierre, herida_cierre, muerto_cierre, razon_cierre = _libro(
        casa, e, [], float(ultimo["c"]), modo, bolsa, lotes, _pata_igris(igris), btc_visto
    )
    if peor_aire is None:
        peor_aire = aire_cierre
        peor_herida = herida_cierre
        peor_precio = float(ultimo["c"])
        peor_t = int(ultimo["t"])
    if muerto_cierre and not vacio:
        vacio = True
        vacio_t = int(ultimo["t"])
    q_fin = viaje.largo.quiebre()
    promedio = (_costo(lotes) / queda) if queda > 1e-8 else None
    nota_iron = ""
    if con_iron:
        nota_iron = _nota_iron(
            hierro, clase_iron, perfil, nacio_t, toque_t, cerrado, ganado_iron, queda,
            realizado_beru + realizado_caza, float(ultimo["c"]), lotes, cuando, caza=True,
        )
    frase, valor = ("", "")
    if con_reloj:
        frase, valor = _frase_reloj(visto_sello, visto_ahora, sueltas, con_fantasma)
    frase_fantasma, valor_fantasma = ("", "")
    if con_fantasma:
        frase_fantasma, valor_fantasma = _frase_fantasma(corte_fantasma, lado_fantasma, cero_fantasma)
    return _texto_caza(
        casa, cinta, perfil, caza, peor_aire, peor_herida, peor_precio, peor_t,
        vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado_beru, realizado_caza,
        queda, q_fin, promedio, viaje.largo.masa_negociada, mecha, mecha_t, mecha_abierta, cuando, nota_iron,
        _linea_iron(hierro, cerrado) if con_iron else None,
        _nota_igris(igris, casa, _quiere_igris(pedido)),
        _linea_igris(igris) if con_igris else None,
        frase,
        valor,
        frase_fantasma,
        valor_fantasma,
        _dibujo_racha(dias),
    )


def _vaciar_lotes(lotes: list[list[float]], precio: float) -> tuple[float, float]:
    """Cierra lo que queda, a un solo precio. La otra bolsa no se abre."""
    if precio <= 0:
        return 0.0, 0.0
    pnl = 0.0
    tomado = 0.0
    for lote in lotes:
        if lote[0] <= 1e-12:
            continue
        pnl += (precio - lote[1]) * lote[0]
        tomado += lote[0]
        lote[0] = 0.0
        if len(lote) > 2:
            lote[2] = 0.0
    return pnl, tomado


def _pata_igris(igris):
    if igris is None or igris.lado is None or igris.cara <= 1e-8:
        return None
    return (igris.lado, igris.cara, igris.entrada)


def _nota_igris(igris, casa: str, pedido: bool) -> str:
    if casa == "mexc" and pedido:
        return "En MEXC el inverso no bebe del mismo aire que el lineal, así que Igris no se mezcla."
    if igris is None:
        return ""
    if igris.pasos <= 0:
        return "Igris esperó el paso de BTC y no sonó. No siguió a LTC. Beru no se apaga."
    if igris.lado is None or igris.cara <= 1e-8:
        puesto = "al cierre no tiene inverso abierto"
    elif igris.lado == "short":
        puesto = f"al cierre está corto {_num(igris.cara)} dólares del inverso"
    else:
        puesto = f"al cierre está largo {_num(igris.cara)} dólares del inverso"
    if igris.realizado > 1e-9:
        dejado = f"Dejó una ganancia de {_num(igris.realizado)}"
    elif igris.realizado < -1e-9:
        dejado = f"Dejó una herida de {_num(-igris.realizado)}"
    else:
        dejado = "Todavía no ha cerrado inverso"
    return (
        f"Igris, inverso de BTC, esperó su paso de uno por ciento. Sonó {igris.pasos} veces y {puesto}. "
        f"{dejado}. En cada paso movió solo lo que había cambiado de mano desde el anterior, y un salto no lo multiplicó. "
        f"La moneda del inverso no se vendió. Beru no se apaga."
    )


def _linea_igris(igris) -> list[dict]:
    if igris is None or igris.lado is None or igris.cara <= 1e-8:
        lado = "plano"
        cara = "cero"
    else:
        lado = "corto" if igris.lado == "short" else "largo"
        cara = _num(igris.cara)
    return [
        {"nombre": "Igris", "valor": lado},
        {"nombre": "Cara", "valor": cara},
    ]


def _linea_iron(hierro, cerrado: float) -> list[dict]:
    if hierro is None or not hierro.nacido:
        estado = "no nació"
    elif hierro.tocada:
        estado = "tocó"
    else:
        estado = "nació"
    return [
        {"nombre": "Iron", "valor": estado},
        {"nombre": "Cerró", "valor": _num(cerrado) if cerrado > 1e-8 else "cero"},
    ]


def _monedas(lotes: list[list[float]]) -> float:
    return sum(lote[0] for lote in lotes if lote[0] > 1e-8)


def _costo(lotes: list[list[float]]) -> float:
    return sum(lote[0] * lote[1] for lote in lotes if lote[0] > 1e-8)


def _nota_iron(hierro, clase, perfil, nacio_t, toque_t, cerrado, ganado, queda, realizado_beru, cierre, lotes, cuando, caza: bool = False) -> str:
    from casa.iron import campo_de_ganancia, ganancia_fraccion

    if hierro is None or not hierro.nacido:
        return "Iron caminó y no nació: el precio no se alejó del suelo. Beru no se apaga."
    cuando_nacio = cuando(nacio_t) if nacio_t is not None else "la cinta"
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil"}
    clase = nombres.get(clase, clase)
    condena = float(hierro.condenadas or 0)
    if condena <= 1e-8:
        condena_txt = "no condenó moneda, porque Beru ya había vaciado"
    else:
        condena_txt = f"condenó {_num(condena)} monedas"
    if hierro.tocada:
        cuando_toque = cuando(toque_t) if toque_t is not None else "después"
        if condena <= 1e-8:
            cierre_txt = (
                f"El {cuando_toque} el precio volvió a su Oz y no había nada que cerrar. "
                f"Lo que se compró después se quedó."
            )
        elif ganado < -1e-9:
            cierre_txt = (
                f"El {cuando_toque} el precio volvió a su Oz y cerró solo eso: dejó una herida de {_num(-ganado)}. "
                f"Lo comprado después se quedó."
            )
        else:
            cierre_txt = (
                f"El {cuando_toque} el precio volvió a su Oz y cerró solo eso: dejó una ganancia de {_num(ganado)}. "
                f"Lo comprado después se quedó."
            )
    else:
        cierre_txt = "La cinta acabó sin volver a su Oz. No cerró."
    campo_txt = ""
    if queda > 1e-8 and cierre > 0:
        flotante = sum(lote[0] * (cierre - lote[1]) for lote in lotes if lote[0] > 1e-8)
        valor = queda * cierre
        campo = campo_de_ganancia(ganancia_fraccion(realizado_beru + ganado, flotante, valor))
        if caza:
            campo_txt = (
                f" Sobre lo que todavía está, el campo es {campo}. "
                f"Ese campo multiplica el dólar del engorde. La escalera no camina."
            )
        else:
            campo_txt = f" Sobre lo que todavía está, el campo es {campo}. La escalera no cambia de paso: la caza no está."
    else:
        campo_txt = " El libro vacío no tiene campo: el campo se pide sobre lo que todavía está."
    perfil_txt = ""
    if not perfil:
        perfil_txt = " Sin perfil de Beru, Iron usa la distancia normal."
    return (
        f"Iron, con la distancia {clase}, nació el {cuando_nacio} y {condena_txt}. "
        f"{cierre_txt} Beru no se apaga.{campo_txt}{perfil_txt}"
    )


def _sentar_fantasma(corte: float):
    from casa.fantasma import PUERTA, Fantasma

    return Fantasma(float(corte), PUERTA)


def _oir_fantasma(fantasma, precios: list[float], lado: str, cero):
    from casa.fantasma import oir

    if fantasma is None:
        return fantasma, lado, cero
    oir(fantasma, precios)
    if fantasma.despierto():
        return fantasma, fantasma.lado, fantasma.cero
    return fantasma, lado, cero


def _renacer_caza(viejo, cero: float):
    from casa.caza import Cazador

    nuevo = Cazador(float(cero))
    nuevo.compras = viejo.compras
    nuevo.ventas = viejo.ventas
    nuevo.matadas = viejo.matadas
    nuevo.uso_campo = viejo.uso_campo
    nuevo.ultima = viejo.ultima
    return nuevo


def _frase_fantasma(corte, lado: str, cero) -> tuple[str, str]:
    if corte is None:
        return (
            "El hacha no vació las manos. El fantasma esperó: después del corte no se abre "
            "el otro lado en el mismo golpe, y el cero nuevo espera una puerta entera desde la punta.",
            "esperó",
        )
    if lado == "LONG" and cero:
        return (
            f"El hacha cortó en {_num(corte)}. El respiro desde la punta alta compró largo, "
            f"y el cero nuevo es {_num(cero)}. El otro lado no se abrió en el golpe del corte.",
            "largo",
        )
    if lado == "SHORT":
        return (
            f"El hacha cortó en {_num(corte)}. El respiro pedía corto. Este santo no abre el otro lado.",
            "corto",
        )
    return (
        f"El hacha cortó en {_num(corte)}. La punta no respiró una puerta entera. "
        "El fantasma no despertó, y en ese silencio no se abrió el otro lado.",
        "calla",
    )


def _paso_reloj(reloj, lotes, low, close, oz, meta):
    """El reloj nace en el cero de ahora. Después mira el mínimo y luego el cierre.

    Una compra nueva lo tira antes de llamar. La mecha de arriba no entra.
    """
    from casa.reloj import Reloj, caminar

    vacio = {"pnl": 0.0, "monedas": 0.0, "dolares": 0.0}
    if _monedas(lotes) <= 1e-8:
        return None, vacio
    if oz is None or meta is None or meta <= oz or close <= 0:
        return reloj, vacio
    nacio = reloj is None
    if nacio:
        if close <= oz:
            return None, vacio
        reloj = Reloj("verde", "LONG", float(oz), float(meta))
    precios = [close] if nacio else [low, close]
    return reloj, caminar(reloj, lotes, precios)


def _mirar_reloj(reloj, sello, ahora, visto_sello, visto_ahora):
    if reloj is None:
        return sello, ahora, visto_sello, visto_ahora
    nuevo_sello = reloj.clase_sellada()
    nuevo_ahora = reloj.subida.ahora()
    if nuevo_sello:
        sello = nuevo_sello
        visto_sello = nuevo_sello
    if nuevo_ahora:
        ahora = nuevo_ahora
        visto_ahora = nuevo_ahora
    return sello, ahora, visto_sello, visto_ahora


def _clase_para_iron(con_reloj: bool, clase_pantalla: str, sello, ahora) -> str | None:
    if not con_reloj:
        return clase_pantalla
    clase = sello or ahora
    if clase in ("limpia", "normal", "dificil"):
        return clase
    return None


def _frase_reloj(sello, ahora, sueltas: float, con_fantasma: bool = False) -> tuple[str, str]:
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil"}
    vista = nombres.get(sello or ahora or "", "")
    if sello == "limpia":
        estado = (
            "Se selló limpia: el cierre del día ya iba por delante del suelo, en un solo paso. "
            "En esa recta Beru no suelta, y lo de después no la cambia."
        )
    elif sello:
        estado = f"Se selló {nombres.get(sello, sello)} al tocar el suelo, y lo de después no la cambia."
    elif vista:
        estado = f"La clase que el camino ya muestra es {vista}. Todavía no se sella: el suelo no se ha tocado."
    else:
        estado = "El camino todavía no mostró clase."
    if sueltas > 1e-8:
        solto = f"Soltó {_num(sueltas)} monedas en el camino, no de un golpe al llegar."
    elif sello == "limpia":
        solto = "No soltó. En la limpia Beru calla."
    else:
        solto = "No soltó: el precio no caminó por encima del cero."
    frase = (
        "El reloj mira el mínimo y después el cierre. La mecha de arriba no entra. "
        f"{estado} {solto} "
        "El botón de la clase espera: manda el camino. "
        "Si el giro difícil cae pasada la mitad, esa mitad queda en silencio."
        + ("" if con_fantasma else " El fantasma todavía no.")
    )
    valor = nombres.get(sello or ahora or "", "mira")
    return frase, valor


def _texto_beru(
    casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
    vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado,     queda, cuando,
    nota_iron: str = "",
    lineas_iron: list[dict] | None = None,
    nota_igris: str = "",
    lineas_igris: list[dict] | None = None,
    reloj_txt: str = "",
    reloj_valor: str = "",
    fantasma_txt: str = "",
    fantasma_valor: str = "",
    dibujo: dict | None = None,
) -> dict:
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nota = f" {nota_igris}" if nota_igris else ""
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil", "": "apagado"}
    if perfil == "limpia":
        oficio = "Beru está en limpia: no suelta. El libro sigue abierto."
        solto = "no habla"
    elif perfil not in ("normal", "dificil"):
        oficio = "Beru está apagado: la escalera solo compra."
        solto = "apagado"
    else:
        if realizado < -1e-9:
            dejado = f"una herida de {_num(-realizado)}"
        elif realizado > 1e-9:
            dejado = f"una ganancia de {_num(realizado)}"
        else:
            dejado = "nada"
        if queda <= 1e-6:
            resto = "Al cierre el libro quedó vacío."
        else:
            resto = "Al cierre el libro todavía tiene moneda."
        oficio = (
            f"Beru, perfil {nombres[perfil]}, suelta parejo lo que queda desde el promedio de esas compras "
            f"hasta el suelo del uno por ciento. La caza todavía no deja su Oz en la cinta, y la clase no se sella: "
            f"no se ve el camino de dentro de la vela. Soltó {_num(sueltas)} monedas y dejó {dejado}. {resto}"
        )
        solto = _num(sueltas)
    if reloj_txt:
        oficio = reloj_txt
        solto = _num(sueltas) if sueltas > 1e-8 else "no habla"
    texto = (
        f"Racha real de LTC, del {de} al {a}. {de_quien} "
        f"Se llenaron {ordenes} órdenes. "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{cierre} {oficio} "
        f"Después de eso el aire queda en {_num(aire_cierre)}.{razon_txt}{nota} "
        f"{nota_iron or 'Iron no camina en esta cinta.'}"
        + (f" {fantasma_txt}" if fantasma_txt else "")
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    return {
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": dibujo,
        "lineas": [
            {"nombre": "Órdenes", "valor": str(ordenes)},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
            {"nombre": "Beru", "valor": nombres[perfil]},
            {"nombre": "Soltó", "valor": solto},
        ] + ([{"nombre": "Reloj", "valor": reloj_valor}] if reloj_valor else [])
        + ([{"nombre": "Fantasma", "valor": fantasma_valor}] if fantasma_valor else [])
        + (lineas_iron or []) + (lineas_igris or []),
    }


def _texto_caza(
    casa, cinta, perfil, caza, peor_aire, peor_herida, peor_precio, peor_t,
    vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado_beru, realizado_caza,
    queda, quiebre, promedio, masa, mecha, mecha_t, mecha_abierta, cuando,
    nota_iron: str = "",
    lineas_iron: list[dict] | None = None,
    nota_igris: str = "",
    lineas_igris: list[dict] | None = None,
    reloj_txt: str = "",
    reloj_valor: str = "",
    fantasma_txt: str = "",
    fantasma_valor: str = "",
    dibujo: dict | None = None,
) -> dict:
    de = cuando(int(cinta["velas"][0]["t"]))
    a = cuando(int(cinta["velas"][-1]["t"]))
    if casa == "mexc":
        de_quien = "Los precios son la cinta de MEXC."
    elif casa == "okx":
        de_quien = "Los precios son la cinta de OKX."
    else:
        de_quien = "Los precios son la cinta de OKX. Bybit no abrió la suya desde aquí. La cuenta es la de Bybit."
    if vacio:
        cierre = f"Se vació en la vela del {cuando(vacio_t)}. El cierre de después no deshace ese vaciado."
    else:
        cierre = "No se vació en ningún mínimo."
    nombres = {"limpia": "limpia", "normal": "normal", "dificil": "difícil", "": "apagado"}
    if realizado_beru < -1e-9:
        dejado = f"una herida de {_num(-realizado_beru)}"
    elif realizado_beru > 1e-9:
        dejado = f"una ganancia de {_num(realizado_beru)}"
    else:
        dejado = "nada"
    if perfil == "limpia":
        oficio = "Beru está en limpia: no suelta por tramos. La caza sigue y puede engordar. La red, si el precio la toca, sí cierra."
        solto = "no habla"
    elif perfil not in ("normal", "dificil"):
        oficio = "Beru está apagado: no suelta por tramos. La caza igual compra en la Oz, y la red cierra si la toca."
        solto = "apagado"
    else:
        if queda <= 1e-6:
            resto = "Al cierre el libro quedó vacío."
        else:
            resto = "Al cierre el libro todavía tiene moneda."
        oficio = (
            f"Beru, perfil {nombres[perfil]}, suelta desde el quiebre del viaje, no desde el promedio de las compras, "
            f"hasta el suelo del uno por ciento. Soltó {_num(sueltas)} monedas y dejó {dejado}. {resto}"
        )
        solto = _num(sueltas)
    if reloj_txt:
        oficio = reloj_txt
        solto = _num(sueltas) if sueltas > 1e-8 else "no habla"
    if quiebre is not None and promedio is not None and abs(quiebre - promedio) > 0.01:
        cero = (
            f"El cero del viaje queda en {_num(quiebre)} y el promedio de lo que sigue abierto en {_num(promedio)}. "
            f"No son el mismo número."
        )
    elif quiebre is not None:
        cero = f"El cero del viaje queda en {_num(quiebre)}, junto al promedio de lo que sigue abierto."
    else:
        cero = "Al cierre no queda moneda, así que el quiebre duerme. La masa negociada no se olvida."
    if realizado_caza < -1e-9:
        red_dejo = f"dejó una herida de {_num(-realizado_caza)}"
    elif realizado_caza > 1e-9:
        red_dejo = f"dejó una ganancia de {_num(realizado_caza)}"
    else:
        red_dejo = "todavía no ha cobrado"
    if caza.uso_campo:
        campo = "El campo le multiplicó el dólar del engorde."
    else:
        campo = "El campo se midió sobre lo que seguía abierto, y el engorde siguió a un dólar."
    if mecha is not None and peor_precio is not None and abs(float(mecha) - float(peor_precio)) > 0.05:
        if mecha_abierta:
            mecha_txt = f"La mecha más baja de la cinta fue {_num(mecha)} el {cuando(mecha_t)}, con la bolsa abierta. "
        else:
            mecha_txt = (
                f"La mecha más baja de la cinta fue {_num(mecha)} el {cuando(mecha_t)}. "
                f"Ese día la caza no tenía la bolsa abierta. "
            )
    else:
        mecha_txt = ""
    if nota_iron:
        pie = nota_iron
    elif nota_igris:
        pie = "Iron no camina en esta cinta."
    else:
        pie = "Beru no se apaga. Iron no camina en esta cinta."
    nota = f" {nota_igris}" if nota_igris else ""
    razon_txt = ""
    if casa == "okx" and razon_cierre is not None:
        razon_txt = f" Al cierre la razón de OKX es {_num(razon_cierre)}."
    elif casa == "okx":
        razon_txt = " Al cierre no queda bolsa abierta, así que la razón de OKX no se pide."
    texto = (
        f"Racha real de LTC, del {de} al {a}. {de_quien} "
        f"Esta vez no camina la escalera de un dólar: camina la caza. "
        f"El vacío es 1,2 % bajo la apertura, y ese cero no se mueve. "
        f"La Oz queda 0,2 % detrás del extremo y la red, 0,7 % desde esa Oz. "
        f"Arma con cinco dólares y engorda un dólar cada 0,2 %. Un solo lado: la subida no abre la otra bolsa. "
        f"Si el cierre de la compra ya pasó la red, la red se cobra: el cierre es el último precio. La mecha de arriba, sola, no. "
        f"Compró {caza.compras} veces. La última compra fue de {_num(caza.ultima)} dólares. "
        f"La red cerró {caza.ventas} veces y {red_dejo}. La sangre apagó {caza.matadas} redes. "
        f"La masa negociada queda en {_num(masa)}. {campo} "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{mecha_txt}{cierre} {oficio} {cero} "
        f"Después de eso el aire queda en {_num(aire_cierre)}.{razon_txt}{nota} "
        f"{pie}"
        + (f" {fantasma_txt}" if fantasma_txt else "")
    )
    ley = {
        "bybit": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "mexc": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "okx": "OKX, cruzado, varias monedas. El cien por ciento es el aire que apenas cubre el mínimo. Por encima hay colchón. No es el llenado de Bybit.",
    }[casa]
    lineas = [
        {"nombre": "Compras", "valor": str(caza.compras)},
        {"nombre": "Peor aire", "valor": _num(peor_aire)},
        {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
        {"nombre": "Al cierre", "valor": _num(aire_cierre)},
        {"nombre": "Peor precio", "valor": _num(peor_precio)},
        {"nombre": "Quiebre", "valor": _num(quiebre) if quiebre is not None else "duerme"},
        {"nombre": "Beru", "valor": nombres[perfil]},
        {"nombre": "Soltó", "valor": solto},
        {"nombre": "Red", "valor": str(caza.ventas)},
    ]
    if reloj_valor:
        lineas.append({"nombre": "Reloj", "valor": reloj_valor})
    if fantasma_valor:
        lineas.append({"nombre": "Fantasma", "valor": fantasma_valor})
    if quiebre is not None and promedio is not None and abs(quiebre - promedio) > 0.01:
        lineas.insert(6, {"nombre": "Promedio", "valor": _num(promedio)})
    return {
        "casa": casa,
        "sentada": True,
        "ley": ley,
        "vacia": vacio,
        "texto": texto,
        "dibujo": dibujo,
        "lineas": lineas + (lineas_iron or []) + (lineas_igris or []),
    }


def _libro(casa: str, e: dict, entradas: list[float], mark: float, modo: str, bolsa: float | None = None, lotes=None, inverso=None, precio_btc: float = 0.0):
    aire_caja = float(e["aire"] if bolsa is None else bolsa)
    if lotes is None:
        orden = e["orden"] * e["santos"]
        pares = [(orden / entrada, entrada) for entrada in entradas]
    else:
        pares = [(float(lote[0]), float(lote[1])) for lote in lotes if float(lote[0]) > 1e-8]
    if not pares and inverso is None:
        return aire_caja, 0.0, False, None
    if casa == "bybit":
        from casa.bybit import calculate_account_risk
        from casa.tipos import AccountState, Collateral, Position

        posiciones = [
            Position("LTC", "linear", "long", qty, entrada) for qty, entrada in pares
        ]
        precios = {"USDT": 1.0, "LTC": mark}
        if inverso is not None and precio_btc > 0:
            lado, cara, entrada = inverso
            posiciones.append(Position("BTC", "inverse", lado, cara, entrada))
            precios["BTC"] = precio_btc
        estado = AccountState(
            collateral=(Collateral("USDT", aire_caja, 1.0),),
            positions=tuple(posiciones),
            prices=precios,
            mmr=e["tasa"],
            leverage=e["apalancamiento"],
        )
        visto = calculate_account_risk(estado)
        return visto.equity, -visto.unrealized_pnl, visto.liquidated, None
    if casa == "okx":
        from casa.okx import Cuenta, Moneda, Pata, Tramo, riesgo

        patas = [
            Pata("LTC", "USDT", "linear", "long", qty, entrada, mark, e["tasa"])
            for qty, entrada in pares
        ]
        monedas = [Moneda("USDT", aire_caja, 1.0, (Tramo(float("inf"), 1.0),))]
        if inverso is not None and precio_btc > 0:
            lado, cara, entrada = inverso
            patas.append(Pata("BTC", "BTC", "inverse", lado, cara, entrada, precio_btc, e["tasa"]))
            monedas.append(Moneda("BTC", 0.0, precio_btc))
        cuenta = Cuenta(monedas=tuple(monedas), patas=tuple(patas))
        visto = riesgo(cuenta)
        return visto.adjusted, -visto.upl_usd, visto.liquidated, visto.ratio
    from casa.mexc import MexcAccount, MexcPosition, calculateAccountRisk

    como = str(modo).strip().lower()
    como = "isolated" if como in ("aislado", "isolated") else "cross"
    patas = tuple(
        MexcPosition(
            symbol="LTC",
            kind="linear",
            side="long",
            contracts=qty,
            contract_size=1.0,
            entry=entrada,
            fair=mark,
            leverage=e["apalancamiento"],
            mode=como,  # type: ignore[arg-type]
            mmr=e["tasa"],
        )
        for qty, entrada in pares
    )
    visto = calculateAccountRisk(patas, {"USDT": aire_caja}, como)
    bolsa_vista = next(b for b in visto.purses if b.settle == "USDT")
    herida = -sum(p.unrealized_pnl for p in visto.positions)
    return bolsa_vista.equity, herida, visto.liquidated, None


def _num(n: float | None) -> str:
    if n is None:
        return "—"
    if abs(n - round(n)) < 1e-6:
        crudo = f"{n:,.0f}"
    else:
        crudo = f"{n:,.2f}"
    return crudo.replace(",", "X").replace(".", ",").replace("X", ".")
