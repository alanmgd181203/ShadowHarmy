"""Panel oficial del ejército en MEXC.

Sirve la pantalla y lee lo que MEXC y los generales ya publicaron.
No cambia la lógica de Beru, Igris, Iron ni Tusk.
El ejército solo se enciende o se apaga cuando el panel recibe esa orden confirmada.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import psutil
from dotenv import load_dotenv

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ))
load_dotenv(RAIZ / ".env")

import core.config as config  # noqa: E402
from core import lienzo_marcas, lienzo_vivo, mexc_api, mexc_fila, mexc_rio, mexc_subranking  # noqa: E402
from core.beru_mexc_capitan import santos_del_cupo  # noqa: E402

PANTALLA = RAIZ / "calculadora de papel" / "pantalla"
ESCUDOS = RAIZ / "calculadora de papel" / "coliseo_resultados" / "subranking_escudos.json"
HISTORIAL = AQUI / "historial_velas.json"
PID_EJERCITO = AQUI / "ejercito.pid"
MINUTO = 60_000

TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".png": "image/png",
    ".ico": "image/x-icon",
}

_candado = threading.Lock()
_cuenta_cache: dict = {"ts": 0.0, "dato": None}
_proceso_panel: subprocess.Popen | None = None


def _json(ruta: Path, defecto):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return defecto


def candidatos() -> list[dict]:
    filas = _json(ESCUDOS, {}).get("filas") or []
    elegidas = [f for f in filas if isinstance(f, dict) and f.get("candidata") == "si" and f.get("santo")]
    elegidas.sort(key=lambda f: int(f.get("puesto_candidata") or 0))
    salida = []
    for i, f in enumerate(elegidas, start=1):
        santo = str(f["santo"]).upper()
        fila = mexc_subranking.fila_de(santo) or {}
        salida.append({
            "id": santo,
            "nivel": int(f.get("puesto_candidata") or i),
            "coliseo": f.get("puesto_coliseo"),
            "escudo": f.get("escudo_candidata") or "sin escudo",
            "historia": f.get("historia") or "",
            "animo": f.get("animo") or "",
            "riesgo": f.get("riesgo") or "",
            "ganancia": f.get("ganancia"),
            "por_dolar": f.get("por_dolar"),
            "meses": f.get("meses"),
            "margen": fila.get("margen"),
            "contrato": bool(fila.get("contrato")),
        })
    return salida


def procesos_ejercito() -> list[int]:
    encontrados = []
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            nombre = (proc.info.get("name") or "").lower()
            if "python" not in nombre:
                continue
            cmd = proc.info.get("cmdline") or []
            if any(Path(str(parte)).name.lower() == "arise.py" for parte in cmd):
                encontrados.append(int(proc.info["pid"]))
        except (psutil.Error, OSError):
            continue
    return encontrados


def ejercito_despierto() -> bool:
    return bool(procesos_ejercito())


def _motivo(exc: Exception) -> str:
    texto = str(exc)
    if "whitelist" in texto.lower():
        return "MEXC no deja leer la cuenta desde esta computadora: su dirección no está autorizada en la llave."
    return "MEXC no dejó leer la cuenta."


def leer_cuenta() -> dict:
    """Lectura de pantalla: pasa por la fila después de las órdenes y de los generales."""
    with mexc_fila.prioridad(5):
        return _leer_cuenta()


def _leer_cuenta() -> dict:
    ahora = time.time()
    if _cuenta_cache["dato"] is not None and ahora - _cuenta_cache["ts"] < 10:
        return _cuenta_cache["dato"]
    llave = config.MEXC_API_KEY or ""
    secreto = config.MEXC_API_SECRET or ""
    dato: dict = {"ok": False}
    if not llave or not secreto:
        dato["motivo"] = "No hay llave de MEXC guardada en esta computadora."
    else:
        try:
            usdt = mexc_api.activo_usdt(llave, secreto)
            posiciones = mexc_api.posiciones_abiertas(llave, secreto)
            flotante = 0.0
            for pos in posiciones:
                flotante += float(pos.get("unrealised") or pos.get("unrealized") or 0)
            dato = {
                "ok": True,
                "equity": float(usdt.get("equity") or 0),
                "disponible": float(usdt.get("availableBalance") or 0),
                "margen_posiciones": float(usdt.get("positionMargin") or 0),
                "flotante": float(usdt.get("unrealized")) if usdt.get("unrealized") is not None else flotante,
                "posiciones": [
                    {
                        "contrato": p.get("symbol"),
                        "lado": "largo" if int(p.get("positionType") or 0) == 1 else "corto",
                        "contratos": float(p.get("holdVol") or 0),
                        "entrada": float(p.get("holdAvgPrice") or p.get("openAvgPrice") or 0),
                        "flotante": float(p.get("unrealised") or p.get("unrealized") or 0),
                        "realizado": float(p.get("realised") or 0),
                    }
                    for p in posiciones
                ],
            }
            dato.update(leer_resultado(llave, secreto))
        except Exception as exc:  # la cuenta no debe tumbar el panel
            dato = {"ok": False, "motivo": _motivo(exc)}
    _cuenta_cache["ts"] = ahora
    _cuenta_cache["dato"] = dato
    return dato


def leer_resultado(llave: str, secreto: str) -> dict:
    """Realizado y comisiones de las posiciones ya cerradas en MEXC."""
    salida: dict = {}

    def paginas(ruta: str) -> list[dict] | None:
        todas: list[dict] = []
        for pagina in range(1, 21):
            data = mexc_api.get_privado(ruta, llave, secreto, {"page_num": pagina, "page_size": 100})
            filas = data if isinstance(data, list) else (data.get("resultList") if isinstance(data, dict) else None)
            if not isinstance(filas, list):
                return None
            todas.extend(f for f in filas if isinstance(f, dict))
            if len(filas) < 100:
                return todas
        return None

    try:
        filas = paginas("/api/v1/private/position/list/history_positions")
        if filas is not None:
            salida["realizado"] = sum(float(f.get("realised") or 0) for f in filas)
            salida["realizado_posiciones"] = len(filas)
        else:
            salida["realizado"] = None
    except Exception:
        salida["realizado"] = None
    try:
        filas = paginas("/api/v1/private/order/list/history_orders")
        if filas is not None:
            salida["comisiones"] = sum(
                float(f.get("takerFee") or 0) + float(f.get("makerFee") or 0) for f in filas
            )
        else:
            salida["comisiones"] = None
    except Exception:
        salida["comisiones"] = None
    return salida


def santos_publicados() -> dict:
    beru = lienzo_marcas._leer("beru")
    iron = lienzo_marcas._leer("iron")
    return {
        "beru": beru.get("santos") if isinstance(beru.get("santos"), dict) else {},
        "iron": iron.get("santos") if isinstance(iron.get("santos"), dict) else {},
        "ts_beru": beru.get("ts"),
        "ts_iron": iron.get("ts"),
        "igris": lienzo_marcas._leer("igris"),
    }


def estado_panel() -> dict:
    despierto = ejercito_despierto()
    cuenta = leer_cuenta()
    lista = candidatos()
    publicado = santos_publicados()
    vivos = set()
    if despierto:
        ts = float(publicado.get("ts_beru") or 0)
        if time.time() - ts < 180:
            for nombre, bloque in publicado["beru"].items():
                foto = (bloque or {}).get("foto") or {}
                if foto.get("vivo"):
                    vivos.add(str(nombre).upper())
    caben = set()
    if cuenta.get("ok"):
        caben = {str(r.get("santo") or "").upper() for r in santos_del_cupo(cuenta.get("equity") or 0)}
    acumulado = 0.0
    for s in lista:
        if s["contrato"] and s["margen"] is not None:
            acumulado += float(s["margen"])
            s["acumulado"] = round(acumulado, 2)
        s["prendida"] = s["id"] in vivos
        s["cabe"] = s["id"] in caben
    usado = sum(float(s["margen"] or 0) for s in lista if s["prendida"])
    fuera = sorted(v for v in vivos if v not in {s["id"] for s in lista} and v != "TEST")
    igris_pack = publicado.get("igris") or {}
    igris = igris_pack.get("foto") or {}
    if not despierto:
        igris = {"vivo": False, "texto": "El ejército está dormido. Igris está dormido."}
    elif not _publicacion_fresca(igris_pack.get("ts")):
        igris = {"vivo": False, "texto": "Igris todavía no ha publicado un estado reciente en MEXC."}
    return {
        "ts": time.time(),
        "casa": "MEXC",
        "ejercito": {"despierto": despierto},
        "manos": bool(getattr(config, "MEXC_MANOS", False)),
        "cuenta": cuenta,
        "flota": lista,
        "usado": usado,
        "vivos_fuera_de_lista": fuera,
        "igris": igris or {"vivo": False, "texto": "Igris todavía no ha publicado su estado en MEXC."},
    }


def _minuto(t: int) -> int:
    t = int(t or 0)
    if 0 < t < 10_000_000_000:
        t *= 1000
    return t - (t % MINUTO)


def _publicacion_fresca(ts) -> bool:
    try:
        return time.time() - float(ts or 0) < 180
    except (TypeError, ValueError):
        return False


def foto_actual(santo: str, publicado: dict, despierto: bool) -> dict | None:
    """Estado que el panel puede afirmar ahora para un santo. None si no se puede saber."""
    nombre = str(santo).upper()
    if not despierto:
        return {
            "beru": {"vivo": False, "texto": "El ejército está dormido. Beru no está despierto en este santo."},
            "caza": None,
            "iron": {"vivo": False, "texto": "El ejército está dormido. Iron está dormido."},
            "ejercito_dormido": True,
        }
    if not _publicacion_fresca(publicado.get("ts_beru")):
        return None
    bloque = publicado["beru"].get(nombre) or {}
    foto = dict(bloque.get("foto") or {})
    if not foto:
        foto = {"vivo": False, "texto": "Beru aún no ha despertado en este santo"}
    if _publicacion_fresca(publicado.get("ts_iron")):
        iron = ((publicado["iron"].get(nombre) or {}).get("foto")) or {"vivo": False, "texto": "Iron dormido"}
    else:
        iron = {"vivo": False, "texto": "Iron todavía no ha publicado su estado."}
    return {"beru": foto, "caza": foto.get("caza"), "iron": iron}


def guardar_historial() -> None:
    """Guarda la foto de cada santo en el minuto en curso, para consultar velas pasadas."""
    publicado = santos_publicados()
    despierto = ejercito_despierto()
    minuto = _minuto(int(time.time() * 1000))
    nombres = {s["id"] for s in candidatos()} | {str(n).upper() for n in publicado["beru"]}
    with _candado:
        hist = _json(HISTORIAL, {})
        cambio = False
        for nombre in nombres:
            foto_min = foto_actual(nombre, publicado, despierto)
            if foto_min is None:
                continue
            por_santo = hist.setdefault(nombre, {})
            clave = str(minuto)
            if por_santo.get(clave) != foto_min:
                por_santo[clave] = foto_min
                cambio = True
            if len(por_santo) > 500:
                for viejo in sorted(por_santo, key=int)[:-500]:
                    por_santo.pop(viejo, None)
                    cambio = True
        if cambio:
            tmp = HISTORIAL.with_suffix(".tmp")
            tmp.write_text(json.dumps(hist, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, HISTORIAL)


def vigilar_historial() -> None:
    while True:
        try:
            guardar_historial()
        except Exception:
            pass
        time.sleep(5)


def lienzo(santo: str) -> dict:
    with mexc_fila.prioridad(5):
        dibujo = lienzo_vivo.armar(santo)
    with _candado:
        hist = _json(HISTORIAL, {}).get(str(santo).upper(), {})
    dias = dibujo.get("dias") or []
    ultimo = len(dias) - 1
    actual = foto_actual(santo, santos_publicados(), ejercito_despierto())
    for i, dia in enumerate(dias):
        guardada = hist.get(str(_minuto(dia.get("t") or 0)))
        if i == ultimo:
            if actual is not None:
                guardada = actual
            else:
                dia["foto_guardada"] = False
                continue
        if isinstance(guardada, dict):
            foto = dict(dia.get("foto") or {})
            beru = guardada.get("beru") or {}
            foto["beru"] = beru
            foto["caza"] = guardada.get("caza")
            foto["iron"] = guardada.get("iron") or {}
            margen = beru.get("margen") if isinstance(beru.get("margen"), dict) else None
            if margen is not None:
                foto["margen"] = dict(margen)
            else:
                foto["margen"] = {"monedas": beru.get("monedas") or 0, "aire": None, "flotante": None}
            dia["foto"] = foto
            dia["foto_guardada"] = True
        else:
            dia["foto_guardada"] = False
    dibujo["historial_desde"] = min((int(k) for k in hist), default=None)
    return dibujo


def encender() -> dict:
    global _proceso_panel
    if ejercito_despierto():
        return {"ok": True, "despierto": True, "mensaje": "El ejército ya estaba despierto."}
    if str(getattr(config, "CASA_OPERACION", "MEXC")).upper() != "MEXC":
        return {"ok": False, "despierto": False, "mensaje": "La casa configurada no es MEXC. No se encendió el ejército."}
    salida = open(AQUI / "ejercito.log", "a", encoding="utf-8")
    flags = 0
    if os.name == "nt":
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    _proceso_panel = subprocess.Popen(
        [sys.executable, str(RAIZ / "arise.py")],
        cwd=str(RAIZ), stdout=salida, stderr=subprocess.STDOUT, creationflags=flags,
    )
    PID_EJERCITO.write_text(str(_proceso_panel.pid), encoding="utf-8")
    return {"ok": True, "despierto": True, "mensaje": "El ejército se está despertando en MEXC."}


def _cancelar_ordenes_abiertas(llave: str, secreto: str) -> tuple[int, list[str]]:
    """Cancela las órdenes que siguen esperando, para que no vuelvan a abrir una posición."""
    canceladas = 0
    fallos: list[str] = []
    try:
        data = mexc_api.get_privado(
            "/api/v1/private/order/list/open_orders", llave, secreto,
            {"page_num": 1, "page_size": 100},
        )
    except Exception as exc:
        return 0, [_motivo(exc)]
    filas = data if isinstance(data, list) else []
    if isinstance(data, dict):
        for clave in ("data", "list", "orders"):
            if isinstance(data.get(clave), list):
                filas = data[clave]
                break
    ids = []
    for orden in filas:
        if isinstance(orden, dict) and orden.get("orderId") is not None:
            ids.append(orden.get("orderId"))
    if not ids:
        return 0, []
    try:
        mexc_api.post_privado("/api/v1/private/order/cancel", llave, secreto, ids)
        canceladas = len(ids)
    except Exception:
        fallos.append("órdenes pendientes")
    return canceladas, fallos


def cerrar_posiciones() -> dict:
    """El botón de apagado cierra todas las posiciones abiertas en MEXC."""
    llave = config.MEXC_API_KEY or ""
    secreto = config.MEXC_API_SECRET or ""
    if not llave or not secreto:
        return {
            "cerradas": 0,
            "fallos": ["llaves"],
            "confirmado_plano": False,
            "mensaje": "Faltan las llaves de MEXC, así que no se pudieron cerrar las posiciones.",
        }
    canceladas, fallos_ordenes = _cancelar_ordenes_abiertas(llave, secreto)
    try:
        posiciones = mexc_api.posiciones_abiertas(llave, secreto)
    except Exception as exc:
        return {
            "cerradas": 0,
            "fallos": ["lectura"] + fallos_ordenes,
            "confirmado_plano": False,
            "mensaje": _motivo(exc) + " No se pudieron cerrar las posiciones.",
        }
    abiertas = [pos for pos in posiciones if float(pos.get("holdVol") or 0) > 0]
    modo = 2
    if abiertas:
        try:
            modo = mexc_api.modo_posicion(llave, secreto)
        except Exception as exc:
            return {
                "cerradas": 0,
                "fallos": ["modo"] + fallos_ordenes,
                "confirmado_plano": False,
                "mensaje": _motivo(exc) + " No se pudo saber el modo de posición de la cuenta, así que no se enviaron los cierres.",
            }
        if modo not in (1, 2):
            return {
                "cerradas": 0,
                "fallos": ["modo"] + fallos_ordenes,
                "confirmado_plano": False,
                "mensaje": "MEXC no mostró el modo de posición de la cuenta, así que no se enviaron los cierres.",
            }
    cerradas = 0
    fallos = []
    for pos in abiertas:
        vol = float(pos.get("holdVol") or 0)
        largo = int(pos.get("positionType") or 0) == 1
        cuerpo = {
            "symbol": pos.get("symbol"),
            "price": 0,
            "vol": vol,
            "side": 4 if largo else 2,
            "type": 5,
            "openType": int(pos.get("openType") or 2),
            "positionId": pos.get("positionId"),
            "positionMode": modo,
        }
        # Solo reducir aplica en una sola vía. En dos vías, el lado de cierre indica qué posición se cierra.
        if modo == 2:
            cuerpo["reduceOnly"] = True
        try:
            mexc_api.enviar_orden(llave, secreto, cuerpo)
            cerradas += 1
        except Exception:
            fallos.append(str(pos.get("symbol")))
    fallos.extend(fallos_ordenes)
    mensaje = f"Cierres enviados a MEXC: {cerradas}."
    if canceladas:
        mensaje += f" Órdenes pendientes canceladas: {canceladas}."
    if fallos:
        mensaje += " No se pudieron enviar: " + ", ".join(fallos) + "."
    if cerradas:
        time.sleep(2)
    confirmado_plano = False
    try:
        quedan = [p for p in mexc_api.posiciones_abiertas(llave, secreto) if float(p.get("holdVol") or 0) > 0]
        if quedan:
            mensaje += " Siguen abiertas: " + ", ".join(str(p.get("symbol")) for p in quedan) + "."
        else:
            mensaje += " MEXC ya no muestra posiciones abiertas."
            confirmado_plano = not fallos
    except Exception:
        mensaje += " No se pudo comprobar si quedaron posiciones abiertas."
    return {
        "cerradas": cerradas,
        "fallos": fallos,
        "confirmado_plano": confirmado_plano,
        "mensaje": mensaje,
    }


def apagar() -> dict:
    pids = procesos_ejercito()
    for pid in pids:
        try:
            proc = psutil.Process(pid)
            hijos = proc.children(recursive=True)
            for hijo in hijos:
                hijo.terminate()
            proc.terminate()
            psutil.wait_procs([proc, *hijos], timeout=10)
        except psutil.Error:
            continue
    cierre = cerrar_posiciones()
    if cierre.get("confirmado_plano"):
        from core import sello_papel
        sello_papel.descartar_al_reiniciar()
    sigue = ejercito_despierto()
    return {
        "ok": not sigue,
        "despierto": sigue,
        "mensaje": ("El ejército se apagó. " if not sigue else "El ejército sigue despierto. ") + cierre["mensaje"],
    }


def estatico(ruta: str):
    if ruta in ("/", "/index.html"):
        return AQUI / "index.html"
    if ruta.startswith("/assets/portales/"):
        nombre = Path(ruta).name
        archivo = RAIZ / "assets" / "portales" / nombre
        return archivo if archivo.is_file() else None
    if ruta.startswith("/panel/"):
        nombre = Path(ruta).name
        if nombre in ("panel.js", "ficha-calculadora.js", "grafica-racha.js"):
            return AQUI / nombre
        return None
    if ruta.startswith("/grafica/"):
        nombre = ruta[len("/grafica/"):]
        permitidos = {
            "lienzo-santo.js": PANTALLA / "lienzo-santo.js",
            "lienzo-santo.css": PANTALLA / "lienzo-santo.css",
            "grafica-racha.js": PANTALLA / "grafica-racha.js",
            "vendor/lightweight-charts.js": PANTALLA / "vendor" / "lightweight-charts.js",
        }
        return permitidos.get(nombre)
    return None


class Puerta(BaseHTTPRequestHandler):
    def _enviar(self, codigo: int, cuerpo: bytes, tipo: str) -> None:
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _json(self, codigo: int, dato) -> None:
        self._enviar(codigo, json.dumps(dato, ensure_ascii=False, allow_nan=False, default=str).encode(), "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        partes = urlparse(self.path)
        ruta = partes.path
        archivo = estatico(ruta)
        if archivo is not None and archivo.is_file():
            self._enviar(200, archivo.read_bytes(), TIPOS.get(archivo.suffix, "application/octet-stream"))
            return
        if ruta == "/api/panel":
            try:
                self._json(200, estado_panel())
            except Exception as exc:
                self._json(500, {"error": "El panel no pudo leer el estado: " + type(exc).__name__})
            return
        if ruta in ("/api/lienzo", "/lienzo-vivo"):
            santo = (parse_qs(partes.query).get("santo") or [""])[0]
            try:
                self._json(200, lienzo(santo))
            except Exception as exc:
                self._json(400, {"error": str(exc) or "MEXC no dio las velas."})
            return
        self.send_error(404)

    def do_POST(self) -> None:  # noqa: N802
        ruta = urlparse(self.path).path
        if ruta != "/api/ejercito":
            self.send_error(404)
            return
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            pedido = json.loads(self.rfile.read(largo).decode() or "{}") if largo else {}
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._json(400, {"ok": False, "mensaje": "Pedido inválido."})
            return
        origen = self.headers.get("Origin")
        if origen and urlparse(origen).netloc != self.headers.get("Host"):
            self._json(403, {"ok": False, "mensaje": "La orden no vino del panel."})
            return
        if pedido.get("confirmado") is not True:
            self._json(400, {"ok": False, "mensaje": "Falta la confirmación."})
            return
        accion = pedido.get("accion")
        if accion == "encender":
            self._json(200, encender())
        elif accion == "apagar":
            self._json(200, apagar())
        else:
            self._json(400, {"ok": False, "mensaje": "Acción desconocida."})

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--puerto", type=int, default=8790)
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()
    threading.Thread(target=vigilar_historial, daemon=True).start()
    mexc_rio.asegurar_rio()
    servidor = ThreadingHTTPServer((args.host, args.puerto), Puerta)
    print(f"Panel oficial en http://127.0.0.1:{args.puerto}", flush=True)
    servidor.serve_forever()


if __name__ == "__main__":
    main()
