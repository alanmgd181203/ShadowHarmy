import json
from collections import Counter
from pathlib import Path

aqui = Path(__file__).resolve().parent
dato = json.loads((aqui / "subranking_escudos.json").read_text(encoding="utf-8"))
filas = dato["filas"]

def colores(f):
    return (f["historia"], f["animo"], f["riesgo"])

def tiene_rojo(f):
    return f["historia"] == "rojo" or f["animo"] == "rojo" or f["riesgo"] in ("doble_rojo", "rojo")

def amarillos(f):
    n = 0
    if f["historia"] == "amarillo":
        n += 1
    if f["animo"] == "amarillo":
        n += 1
    if f["riesgo"] == "amarillo":
        n += 1
    return n

print("total", len(filas))
print("combinaciones", Counter(colores(f) for f in filas).most_common())
verdes = [f for f in filas if colores(f) == ("verde", "verde", "verde")]
print("todo verde", len(verdes))

sin_rojo = [f for f in filas if not tiene_rojo(f)]
print("sin ningun rojo", len(sin_rojo), "amarillos", Counter(amarillos(f) for f in sin_rojo))
print("sin rojo por grupo", Counter(f["grupo"] for f in sin_rojo))
print("sin rojo por combo", Counter(colores(f) for f in sin_rojo))

amar = [f for f in sin_rojo if amarillos(f) > 0]
print("con amarillo y sin rojo", len(amar))
print("escudo", Counter(f["grupo"] for f in amar))
print("accion", Counter(f["accion"] for f in amar))

# ganancia
def resumen(nombre, lista):
    g = [float(f["ganancia"]) for f in lista if isinstance(f["ganancia"], (int, float))]
    x = [float(f["por_dolar"]) for f in lista if isinstance(f["por_dolar"], (int, float))]
    if not g:
        print(nombre, 0)
        return
    g.sort(); x.sort()
    print(nombre, "n", len(lista), "gan mediana", round(g[len(g)//2], 2), "gan negativas", sum(1 for v in g if v <= 0),
          "xd mediana", round(x[len(x)//2], 2))

resumen("verde", verdes)
resumen("amarillo sin rojo", amar)
for n in (1, 2, 3):
    resumen(f"{n} amarillos", [f for f in amar if amarillos(f) == n])

print("--- amarillos sin rojo, orden coliseo ---")
for f in sorted(amar, key=lambda f: f["orden"]):
    print(f["puesto_coliseo"], f["santo"], colores(f), f["grupo"], "gan", round(f["ganancia"] or 0, 2),
          "xd", round(f["por_dolar"] or 0, 2), "meses", f["meses"], "eth", f["eth"], "acc" if f["accion"] else "cri", f["cinta"])

con_rojo = [f for f in filas if tiene_rojo(f)]
print("con algun rojo", len(con_rojo))
print("un rojo", sum(1 for f in filas if sum([
    f["historia"] == "rojo",
    f["animo"] == "rojo",
    f["riesgo"] in ("doble_rojo", "rojo"),
]) == 1))
