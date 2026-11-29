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
    if perfil or con_iron or con_igris:
        return _racha_beru(casa, pedido, e, cinta, perfil, con_iron, con_igris)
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
        "lineas": [
            {"nombre": "Órdenes", "valor": str(len(entradas))},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
        ],
    }


def _racha_beru(casa: str, pedido: dict, e: dict, cinta: dict, perfil: str, con_iron: bool = False, con_igris: bool = False) -> dict:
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

    def cerrar_dia(vela_btc: dict | None) -> None:
        nonlocal bolsa, btc_visto
        if igris is None or vela_btc is None:
            return
        bolsa += igris.ver(float(vela_btc["c"]))
        btc_visto = float(vela_btc["c"])

    for paso in pasos:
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
        for entrada in paso["nuevas"]:
            lote = [orden / entrada, entrada]
            if con_iron:
                lote.append(0.0)
            lotes.append(lote)
            ordenes += 1
            if igris is not None:
                igris.tomo(orden)
        if not _monedas(lotes):
            cerrar_dia(vela_btc)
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
        monedas = _monedas(lotes)
        suelo = None
        if monedas > 1e-8:
            promedio = _costo(lotes) / monedas
            suelo = suelo_de_lo_abierto(promedio, monedas)
            if perfil in ("normal", "dificil") and paso["close"] > promedio and suelo is not None:
                # La caza todavía no deja su Oz en la cinta. El cero de lo que
                # queda es el promedio de esas compras. Debajo de ahí, Beru no suelta.
                hecho = soltar_en_recta(perfil, promedio, suelo, lotes, paso["close"])
                bolsa += hecho["pnl"]
                realizado += hecho["pnl"]
                sueltas += hecho["monedas"]
                if igris is not None:
                    igris.solto(float(hecho.get("dolares") or 0))
        if not con_iron or paso["close"] <= 0 or (hierro is not None and hierro.tocada):
            cerrar_dia(vela_btc)
            continue
        monedas = _monedas(lotes)
        if hierro is None or not hierro.nacido:
            if suelo is not None:
                candidato = Iron("LONG", clase_iron, suelo)
                candidato.ver(paso["close"], monedas)
                if candidato.nacido:
                    hierro = candidato
                    if monedas > 1e-8:
                        marcar_condena(lotes)
                    nacio_t = paso["t"]
            cerrar_dia(vela_btc)
            continue
        hierro.ver(paso["close"], monedas)
        cerrar_dia(vela_btc)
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
    return _texto_beru(
        casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
        vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado, queda, cuando, nota_iron,
        _linea_iron(hierro, cerrado) if con_iron else None,
        _nota_igris(igris, casa, _quiere_igris(pedido)),
        _linea_igris(igris) if con_igris else None,
    )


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


def _nota_iron(hierro, clase, perfil, nacio_t, toque_t, cerrado, ganado, queda, realizado_beru, cierre, lotes, cuando) -> str:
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


def _texto_beru(
    casa, cinta, e, perfil, ordenes, peor_aire, peor_herida, peor_precio, peor_t,
    vacio, vacio_t, aire_cierre, razon_cierre, sueltas, realizado,     queda, cuando,
    nota_iron: str = "",
    lineas_iron: list[dict] | None = None,
    nota_igris: str = "",
    lineas_igris: list[dict] | None = None,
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
    texto = (
        f"Racha real de LTC, del {de} al {a}. {de_quien} "
        f"Se llenaron {ordenes} órdenes. "
        f"En el peor mínimo, {cuando(peor_t)}, el precio tocó {_num(peor_precio)}, "
        f"la herida fue {_num(peor_herida)} y el aire quedó en {_num(peor_aire)}. "
        f"{cierre} {oficio} "
        f"Después de eso el aire queda en {_num(aire_cierre)}.{razon_txt}{nota} "
        f"{nota_iron or 'Iron no camina en esta cinta.'}"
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
            {"nombre": "Órdenes", "valor": str(ordenes)},
            {"nombre": "Peor aire", "valor": _num(peor_aire)},
            {"nombre": "Se vació", "valor": "sí" if vacio else "no"},
            {"nombre": "Al cierre", "valor": _num(aire_cierre)},
            {"nombre": "Peor precio", "valor": _num(peor_precio)},
            {"nombre": "Beru", "valor": nombres[perfil]},
            {"nombre": "Soltó", "valor": solto},
        ] + (lineas_iron or []) + (lineas_igris or []),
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
