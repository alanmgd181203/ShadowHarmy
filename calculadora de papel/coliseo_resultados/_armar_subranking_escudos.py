"""Arma el subranking por escudo y la lista final de candidatas.

Un santo, una fila: si el mismo contrato aparece con y sin STOCK,
se queda el que tiene más historia.
"""
import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
tabla = json.loads((aqui / "tabla_viva.json").read_text(encoding="utf-8"))
por = {f["santo"]: f for f in tabla["filas"]}
orden = {f["santo"]: i for i, f in enumerate(tabla["filas"])}
esc = {f["santo"]: f for f in json.loads((aqui / "escudos_prueba.json").read_text(encoding="utf-8"))["filas"]}

descartados = set()
for s in list(esc):
    if not s.endswith("STOCK"):
        continue
    corto = s[:-5]
    if corto not in esc:
        continue
    dias_corto = int(esc[corto].get("dias_calendario") or 0)
    dias_stock = int(esc[s].get("dias_calendario") or 0)
    if esc[corto].get("cinta") == "muerta" and esc[s].get("cinta") == "viva":
        descartados.add(corto)
    elif esc[s].get("cinta") == "muerta" and esc[corto].get("cinta") == "viva":
        descartados.add(s)
    elif dias_stock > dias_corto:
        descartados.add(corto)
    else:
        descartados.add(s)

filas = []
for s, e in esc.items():
    if s in descartados:
        continue
    t = por[s]
    eth = (e.get("eth") or {}).get("veredicto") or ""
    btc = e.get("btc") or ""
    bolsa = e.get("bolsa") or "pendiente"
    if e.get("cinta") == "muerta":
        grupo = "observacion"
        motivo = "cinta quieta"
    elif bolsa in ("btc", "sp", "q"):
        grupo = bolsa
        motivo = ""
    else:
        grupo = "observacion"
        motivo = "sin escudo confirmado"
    colores = (t.get("historia"), t.get("consistencia"), t.get("riesgo"))
    hay_rojo = colores[0] == "rojo" or colores[1] == "rojo" or colores[2] in ("rojo", "doble_rojo")
    n_amarillo = sum(1 for c in colores if c == "amarillo")
    elegible = (not hay_rojo) and n_amarillo <= 1 and e.get("cinta") == "viva"
    aparte = (not hay_rojo) and n_amarillo >= 2 and e.get("cinta") == "viva"
    if elegible and grupo in ("btc", "sp", "q"):
        candidata = "si"
        escudo_candidata = {"btc": "BTC", "sp": "SP", "q": "Q"}[grupo]
    elif elegible and grupo == "observacion":
        candidata = "si"
        escudo_candidata = "sin escudo"
    else:
        candidata = "no"
        escudo_candidata = ""
    filas.append({
        "santo": s,
        "puesto_coliseo": t.get("puesto"),
        "orden": orden[s],
        "historia": t.get("historia"),
        "animo": t.get("consistencia"),
        "riesgo": t.get("riesgo"),
        "ganancia": t.get("pnl"),
        "por_dolar": t.get("gan_x_dolar"),
        "meses": t.get("meses"),
        "paso_mexc": t.get("paso_mexc"),
        "btc": btc,
        "eth": eth,
        "sp": (e.get("sp") or {}).get("veredicto"),
        "q": (e.get("q") or {}).get("veredicto"),
        "grupo": grupo,
        "motivo": motivo,
        "cinta": e.get("cinta"),
        "candidata": candidata,
        "escudo_candidata": escudo_candidata,
        "amarillos": n_amarillo,
        "aparte": "si" if aparte else "no",
        "accion": bool(t.get("tradfi")) or s.endswith("STOCK"),
    })

filas.sort(key=lambda f: f["orden"])
for grupo in ("btc", "sp", "q", "observacion"):
    n = 0
    for f in filas:
        if f["grupo"] == grupo:
            n += 1
            f["puesto_grupo"] = n
candidatas = [f for f in filas if f["candidata"] == "si"]
for i, f in enumerate(candidatas, 1):
    f["puesto_candidata"] = i

salida = {
    "descartados_por_gemelo": sorted(descartados),
    "filas": filas,
}
destino = aqui / "subranking_escudos.json"
destino.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")

print("filas", len(filas), "gemelos apartados", len(descartados))
print("grupos", Counter(f["grupo"] for f in filas))
print("candidatas", len(candidatas), Counter(f["escudo_candidata"] for f in candidatas))
print("candidatas amarillos", Counter(f["amarillos"] for f in candidatas))
aparte_filas = [f for f in filas if f["aparte"] == "si"]
for i, f in enumerate(aparte_filas, 1):
    f["puesto_aparte"] = i
print("aparte dos o tres amarillos", len(aparte_filas), Counter(f["amarillos"] for f in aparte_filas))
destino.write_text(json.dumps(salida, ensure_ascii=False), encoding="utf-8")
print("sin escudo", [f["santo"] for f in candidatas if f["escudo_candidata"] == "sin escudo"])
vivos = [f for f in filas if f["cinta"] == "viva"]
print("vivos btc si", sum(1 for f in vivos if f["btc"] in ("si", "ancla")))
print("vivos eth si", sum(1 for f in vivos if f["eth"] in ("si", "ancla")))
print("observacion", Counter(f["motivo"] for f in filas if f["grupo"] == "observacion"))
print("observacion eth si", [f["santo"] for f in filas if f["grupo"] == "observacion" and f["eth"] in ("si", "ancla")])
print("candidatas")
for f in candidatas:
    print(f["puesto_candidata"], f["santo"], f["escudo_candidata"], "coliseo", f["puesto_coliseo"], "gan", f["ganancia"], "xd", f["por_dolar"])
