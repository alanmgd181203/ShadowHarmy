import asyncio
import sys
import os
import signal
import traceback

# === [PARCHE DE POSICIONAMIENTO ANDROID/WINDOWS] ===
ruta_maestra = os.path.dirname(os.path.abspath(__file__))
if ruta_maestra not in sys.path:
    sys.path.insert(0, ruta_maestra)

try:
    import core.config as config
    from generales.tusk import TuskBoveda
    from core.bellion import BellionAuditor
    from generales.tank import TankCluster
    from generales.greed import GreedFrancotirador
    from generales.kaiser import KaiserVocero
    from core.dashboard import PanelDeControl
    from core.casa_puente import abrir_puente, casa_activa
except ImportError as e:
    print(f"\n[!] ERROR DE RUTA: {e}")
    sys.exit(1)


async def refrescar_dashboard(panel):
    while True:
        panel.refrescar()
        await asyncio.sleep(1)


async def publicar_estado_vivo(bellion, tusk, tank, greed=None, kaiser=None):
    await asyncio.sleep(2)
    while True:
        await bellion.publicar_estado_vivo(tusk, None, None, tank, kaiser=kaiser)
        await asyncio.sleep(1)


async def vigilancia_apagado(shutdown_event, bellion, tusk):
    """3.3.1 — muerte digna: sella estado al recibir señal de apagado."""
    await shutdown_event.wait()
    from core import alto
    alto.pedir()
    if casa_activa() == "OKX":
        from core import cierre_casa, manos_casa
        manos_casa.cerrar()
        # Una mano que ya iba en camino puede tardar en confirmar. Después se cierra la casa.
        await asyncio.sleep(8)
        cierre = await asyncio.to_thread(cierre_casa.cerrar_posiciones)
        await bellion.anotar("BELLION", "CIERRE", str(cierre.get("mensaje") or "")[:180])
    await bellion.ley_de_sucesion(tusk.export_for_bellion(), [])
    await bellion.anotar("BELLION", "SUCESION", "Estado sellado — Lilit regresa a las sombras.")
    actual = asyncio.current_task()
    for tarea in asyncio.all_tasks():
        if tarea is not actual:
            tarea.cancel()


def _instalar_senales_apagado(loop, shutdown_event):
    def _handler(sig, frame):
        loop.call_soon_threadsafe(shutdown_event.set)

    signal.signal(signal.SIGINT, _handler)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handler)


async def arise():
    print("\n" + "═" * 45)
    print(f"    {config.SISTEMA_NOMBRE} VIBRANDO    ")
    print(f"      FASE: {config.FASE_ACTUAL}      ")
    print("      IGRIS de baja · BERU protagonista (en camino) · KAISER vocero      ")
    print("═" * 45)

    shutdown_event = asyncio.Event()
    _instalar_senales_apagado(asyncio.get_running_loop(), shutdown_event)

    try:
        bellion = BellionAuditor()
        okx = casa_activa() == "OKX"
        if okx:
            from generales.tusk_mexc import TuskMexc
            tusk = TuskMexc(bellion)
        else:
            tusk = TuskBoveda(bellion)
        tank = TankCluster(tusk, bellion, ticker_base=config.TICKER_BASE)
        bridge = abrir_puente(tank, tusk, bellion)
        binance_ref = None
        if not okx and getattr(config, "BINANCE_REF_ENABLED", True):
            from core.binance_ref import BinanceRefBridge
            binance_ref = BinanceRefBridge(tank, bellion)

        estado_prev = bellion.cargar_estado()
        if estado_prev and not okx:
            tusk.restaurar_desde_bellion(estado_prev.get("boveda", {}))
            print(f"[BELLION] Recovery: bóveda restaurada.")

        from core.validacion import advertir_gates
        advertir_gates()

        if okx:
            from core import manos_casa
            from core.beru_mexc_capitan import CapitanBeruMexc
            from generales.igris_mexc import IgrisMexc
            from generales.iron_mexc import IronMexc

            manos_casa.abrir()
            beru = CapitanBeruMexc(tusk, bellion, tank, bridge)
            iron = IronMexc(tank, bellion, bridge=bridge, capitan=beru)
            igris = IgrisMexc(capitan=beru, bridge=bridge)
            from core import okx_rio
            okx_rio.asegurar_rio()
            panel = PanelDeControl(tusk, None, tank)
            print("\n[⚔️] Igris nuevo de la calculadora | OKX lineal USDT · BTC")
            print("[🌑] Beru de papel lee el dinero y despierta los primeros del subranking que caben.")
            print("[👁️] Tank ojos · Tusk de OKX, dinero de la cuenta de futuros. Manos abiertas.")
            await asyncio.gather(
                tusk.latido_persistencia([]),
                tusk.hilo_reconciliacion(bridge),
                tank.vigilar_aguas(),
                bridge.conectar(),
                bridge.hilo_sentidos_extra(),
                bridge.hilo_sincronizacion_nav(),
                beru.vigilar(),
                iron.vigilar(),
                igris.vigilar(),
                refrescar_dashboard(panel),
                publicar_estado_vivo(bellion, tusk, tank),
                vigilancia_apagado(shutdown_event, bellion, tusk),
            )
            return

        api_key = getattr(config, "API_KEY", None)
        api_secret = getattr(config, "API_SECRET", None)
        del api_key, api_secret
        kaiser = KaiserVocero(tank, bellion)
        greed = GreedFrancotirador(
            tusk, bellion, tank, bridge=bridge, kaiser=kaiser, igris=None,
        )
        panel = PanelDeControl(tusk, None, tank)

        print(f"\n[⚔️] Igris DE BAJA | ref: {config.TICKER_BASE}")
        print("[👁️] Kaiser: Greed + indicadores lineales (sin manto).")
        print("[🌑] Beru: el Monarca reescribe en master — no tocar aquí.")
        print("[🎯] Greed activo · Tusk bóveda · Tank ojos.")

        await asyncio.gather(
            tusk.latido_persistencia([]),
            tusk.hilo_reconciliacion(bridge),
            tank.vigilar_aguas(),
            bridge.conectar(),
            bridge.hilo_sentidos_extra(),
            *([binance_ref.conectar()] if binance_ref else []),
            bridge.hilo_sincronizacion_nav(),
            kaiser.vigilar_indicadores(),
            greed.vigilancia_oportunidades(),
            refrescar_dashboard(panel),
            publicar_estado_vivo(bellion, tusk, tank, greed, kaiser),
            vigilancia_apagado(shutdown_event, bellion, tusk),
        )

    except asyncio.CancelledError:
        print("\n[🌑] El ejército se detuvo.")
    except Exception:
        print(f"\n[!] ERROR CRÍTICO EN EL DESPERTAR:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(arise())
    except KeyboardInterrupt:
        print("\n[🌑] Lilit de Hierro regresa a las sombras. Sesión finalizada.")
