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
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(riesgo.equity)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "bybit",
        "sentada": True,
        "ley": "Bybit, cruzado. El cien por ciento es la cuenta ya llena de margen.",
        "vacia": riesgo.liquidated,
        "texto": texto,
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(riesgo.equity)},
            {"nombre": "Se vació", "valor": "sí" if riesgo.liquidated else "no"},
            {"nombre": "Borde", "valor": _num(borde.price) if borde.price is not None else "no llega"},
        ],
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
    nota = ""
    if e["escudo"]:
        nota = " En MEXC el escudo inverso no bebe del mismo aire que el lineal, así que no lo mezclo."
    texto = f"Herida de {_num(herida)}. Aire que queda: {_num(aire)}. {cierre} {borde_texto}{nota}"
    return {
        "casa": "mexc",
        "sentada": True,
        "ley": "MEXC. El cien por ciento es el aire que ya no cubre el mantenimiento.",
        "vacia": visto.liquidated,
        "texto": texto,
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire que queda", "valor": _num(aire)},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ],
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
        "lineas": [
            {"nombre": "Herida", "valor": _num(herida)},
            {"nombre": "Aire ajustado", "valor": _num(visto.adjusted)},
            {"nombre": "Razón", "valor": razon},
            {"nombre": "Se vació", "valor": "sí" if visto.liquidated else "no"},
            {"nombre": "Borde", "valor": borde_valor},
        ],
    }


def _racha(casa: str, pedido: dict) -> dict:
    from casa.racha import caminar, cargar, cuando

    e = _escala(pedido)
    if e["santo"] != "LTC":
        raise ValueError("La racha guardada es de LTC.")
    cinta = cargar(casa)
    pasos = caminar(cinta["velas"], e["paso"])
    entradas: list[float] = []
    peor_aire = None
    peor_herida = 0.0
    peor_precio = None
    peor_t = None
    vacio = False
    vacio_t = None
    modo = str(pedido.get("modo", "cross"))
    for paso in pasos:
        entradas.extend(paso["nuevas"])
        if not entradas:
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
    if e["escudo"]:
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
        "lineas": [
            {"nombre": "Órdenes", "valor": str(len(entradas))},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
        ],
    }


def _libro(casa: str, e: dict, entradas: list[float], mark: float, modo: str):
    orden = e["orden"] * e["santos"]
    if casa == "bybit":
        from casa.bybit import calculate_account_risk
        from casa.tipos import AccountState, Collateral, Position

        estado = AccountState(
            collateral=(Collateral("USDT", e["aire"], 1.0),),
            positions=tuple(
                Position("LTC", "linear", "long", orden / entrada, entrada) for entrada in entradas
            ),
            prices={"USDT": 1.0, "LTC": mark},
            mmr=e["tasa"],
            leverage=e["apalancamiento"],
        )
        visto = calculate_account_risk(estado)
        return visto.equity, -visto.unrealized_pnl, visto.liquidated, None
    if casa == "okx":
        from casa.okx import Cuenta, Moneda, Pata, Tramo, riesgo

        cuenta = Cuenta(
            monedas=(Moneda("USDT", e["aire"], 1.0, (Tramo(float("inf"), 1.0),)),),
            patas=tuple(
                Pata("LTC", "USDT", "linear", "long", orden / entrada, entrada, mark, e["tasa"])
                for entrada in entradas
            ),
        )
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
            contracts=orden / entrada,
            contract_size=1.0,
            entry=entrada,
            fair=mark,
            leverage=e["apalancamiento"],
            mode=como,  # type: ignore[arg-type]
            mmr=e["tasa"],
        )
        for entrada in entradas
    )
    visto = calculateAccountRisk(patas, {"USDT": e["aire"]}, como)
    bolsa = next(b for b in visto.purses if b.settle == "USDT")
    herida = -sum(p.unrealized_pnl for p in visto.positions)
    return bolsa.equity, herida, visto.liquidated, None


def _num(n: float | None) -> str:
    if n is None:
        return "—"
    if abs(n - round(n)) < 1e-6:
        crudo = f"{n:,.0f}"
    else:
        crudo = f"{n:,.2f}"
    return crudo.replace(",", "X").replace(".", ",").replace("X", ".")
