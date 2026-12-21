/* Panel oficial: pantalla del prototipo conectada a MEXC y a lo que publican los generales. */
(function () {
  "use strict";

  let FLOTA = [];
  let estado = null;
  let filtro = "todos";
  let busqueda = "";
  let santoAbierto = null;
  let ejercitoDespierto = false;
  let dias = [];
  let apiGrafica = null;
  let fichaIndice = -1;
  let timerLienzo = null;
  let primeraCarga = true;
  let suprimirClick = false;
  const plegablesAbiertos = new Set();

  const $ = (id) => document.getElementById(id);
  const MX_MS = 6 * 3600 * 1000;

  function dinero(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    return Number(n).toLocaleString("es-MX", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " $";
  }
  function dineroSigno(n) {
    if (n == null || Number.isNaN(Number(n))) return "—";
    const v = Number(n);
    return (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(2).replace(".", ",") + " $";
  }
  function textoMexico(t) {
    let ms = Number(t);
    if (!(ms > 0)) return "";
    if (ms < 1e12) ms *= 1000;
    const s = new Date(ms - MX_MS);
    const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    const p = (n) => String(n).padStart(2, "0");
    return s.getUTCDate() + " " + meses[s.getUTCMonth()] + " " + s.getUTCFullYear() + ", " + p(s.getUTCHours()) + ":" + p(s.getUTCMinutes());
  }
  function luz(nombre, color) {
    return "<span title='" + nombre + " " + color + "'><i class='" + color + "'></i>" + nombre + "</span>";
  }
  function fila(dl, nombre, valor) {
    if (valor == null || valor === "") return;
    const dt = document.createElement("dt");
    dt.textContent = nombre;
    const dd = document.createElement("dd");
    dd.textContent = String(valor);
    dl.appendChild(dt);
    dl.appendChild(dd);
  }
  function bloque(titulo, clase, resumen) {
    const art = document.createElement("details");
    art.className = "bloque plegable" + (clase ? " " + clase : "");
    if (plegablesAbiertos.has(titulo)) art.open = true;
    const h = document.createElement("summary");
    const nombre = document.createElement("span");
    nombre.textContent = titulo;
    h.appendChild(nombre);
    if (resumen) {
      const r = document.createElement("span");
      r.className = "resumen-plegable";
      r.textContent = resumen;
      h.appendChild(r);
    }
    art.appendChild(h);
    const cuerpo = document.createElement("div");
    cuerpo.className = "cuerpo";
    art.appendChild(cuerpo);
    art.addEventListener("toggle", () => {
      if (!art.isConnected) return;
      if (art.open) plegablesAbiertos.add(titulo);
      else plegablesAbiertos.delete(titulo);
    });
    return { art, cuerpo };
  }

  /* ---------- Estado general ---------- */
  async function cargarEstado() {
    try {
      const r = await fetch("/api/panel", { cache: "no-store" });
      const dato = await r.json();
      if (!r.ok) throw new Error(dato.error || "sin estado");
      estado = dato;
      FLOTA = dato.flota || [];
      ejercitoDespierto = !!(dato.ejercito && dato.ejercito.despierto);
      pintarTodo();
    } catch (e) {
      $("aviso").textContent = "Panel oficial · no se pudo leer el estado del ejército. " + (e && e.message ? e.message : "");
      console.error(e);
    }
  }

  function pintarTodo() {
    const cuenta = estado.cuenta || {};
    let aviso = "Panel oficial · MEXC en tiempo real";
    if (!estado.manos) aviso += " · las manos de MEXC siguen cerradas";
    if (!cuenta.ok && cuenta.motivo) aviso += " · " + cuenta.motivo;
    $("aviso").textContent = aviso;
    pintarMando();
    pintarResumenFlota();
    pintarDinero();
    pintarFlota();
    pintarIgris();
  }

  function cuantasPrendidas() {
    return FLOTA.filter((s) => s.prendida).length;
  }

  function pintarResumenFlota() {
    const cuenta = estado.cuenta || {};
    let texto = FLOTA.length + " niveles, en el orden del ranking final.";
    if (!ejercitoDespierto) texto += " El ejército está dormido.";
    else texto += " " + cuantasPrendidas() + " prendidos.";
    if (cuenta.ok) texto += " Dinero de la cuenta: " + dinero(cuenta.equity) + ".";
    const fuera = estado.vivos_fuera_de_lista || [];
    if (fuera.length) texto += " Beru también tiene despiertos santos fuera de estos niveles: " + fuera.join(", ") + ".";
    $("resumen-flota").textContent = texto;
  }

  function pintarDinero() {
    const cuenta = (estado && estado.cuenta) || {};
    const prendidos = cuantasPrendidas();
    const usado = Number((estado && estado.usado) || 0);
    if (cuenta.ok) {
      $("dinero-flota").innerHTML = "Dinero de la cuenta: <strong>" + dinero(cuenta.equity) + "</strong> · disponible " + dinero(cuenta.disponible);
      $("tusk-cuenta").textContent = dinero(cuenta.equity);
      $("tusk-estado").textContent = "MEXC · futuros USDT";
      $("tusk-disponible").textContent = dinero(cuenta.disponible);
      $("tusk-flotante").textContent = dineroSigno(cuenta.flotante);
      $("tusk-flotante").className = Number(cuenta.flotante) < 0 ? "perdida" : Number(cuenta.flotante) > 0 ? "ganancia" : "";
      $("tusk-realizado").textContent = cuenta.realizado == null ? "—" : dineroSigno(cuenta.realizado);
      $("tusk-realizado").className = Number(cuenta.realizado) < 0 ? "perdida" : Number(cuenta.realizado) > 0 ? "ganancia" : "";
      $("tusk-comisiones").textContent = cuenta.comisiones == null ? "—" : "−" + Math.abs(Number(cuenta.comisiones)).toFixed(4).replace(".", ",") + " $";
      $("tusk-comisiones").className = Number(cuenta.comisiones) > 0 ? "perdida" : "";
    } else {
      $("dinero-flota").textContent = cuenta.motivo || "No se pudo leer el dinero de la cuenta.";
      $("tusk-cuenta").textContent = "—";
      $("tusk-estado").textContent = cuenta.motivo || "No se pudo leer la cuenta de MEXC.";
      ["tusk-disponible", "tusk-flotante", "tusk-realizado", "tusk-comisiones"].forEach((id) => {
        $(id).textContent = "—";
        $(id).className = "";
      });
    }
    $("tusk-usado").textContent = dinero(usado);
    $("tusk-santos").textContent = prendidos + " de " + FLOTA.length;
  }

  const NOMBRE_ESCUDO = { BTC: "Escudo BTC", SP: "Escudo SP", Q: "Escudo Nasdaq", "sin escudo": "Sin escudo" };
  const FILTROS = [["todos", "Todos"], ["prendidas", "Prendidas"], ["apagadas", "Apagadas"],
    ["BTC", "Escudo BTC"], ["SP", "Escudo SP"], ["Q", "Escudo Nasdaq"], ["sin escudo", "Sin escudo"]];

  function pintarFiltros() {
    const cont = $("filtros");
    if (!cont.children.length) {
      FILTROS.forEach(([clave, nombre]) => {
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.filtro = clave;
        b.dataset.nombre = nombre;
        b.addEventListener("click", () => { filtro = clave; pintarFlota(); });
        cont.appendChild(b);
      });
    }
    cont.querySelectorAll("button").forEach((b) => {
      const clave = b.dataset.filtro;
      const n = clave === "todos" ? FLOTA.length
        : clave === "prendidas" ? cuantasPrendidas()
        : clave === "apagadas" ? FLOTA.length - cuantasPrendidas()
        : FLOTA.filter((s) => s.escudo === clave).length;
      b.textContent = b.dataset.nombre + " · " + n;
      b.classList.toggle("on", clave === filtro);
    });
  }

  function pintarFlota() {
    pintarFiltros();
    const lista = $("lista");
    const abiertos = new Set();
    lista.replaceChildren();
    FLOTA.filter((s) => {
      if (filtro === "prendidas" && !s.prendida) return false;
      if (filtro === "apagadas" && s.prendida) return false;
      if (filtro in NOMBRE_ESCUDO && s.escudo !== filtro) return false;
      return !busqueda || s.id.includes(busqueda);
    }).forEach((s) => {
      abiertos.add(s.id);
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "santo" + (s.prendida ? "" : " apagada");
      btn.dataset.santo = s.id;
      btn.innerHTML = "<div class='cabeza'><strong><span class='num'>" + s.nivel + "</span>" + s.id + "</strong><span class='escudo'>" + (NOMBRE_ESCUDO[s.escudo] || s.escudo) + "</span></div>"
        + (s.contrato ? "" : "<div class='aviso-contrato'>Sin contrato anotado en MEXC.</div>");
      btn.addEventListener("click", () => abrirCampo(s.id));
      lista.appendChild(btn);
    });
    if (!lista.children.length) {
      const p = document.createElement("p");
      p.className = "nota";
      p.textContent = FLOTA.length ? "Ningún santo coincide." : "Cargando la flota…";
      lista.appendChild(p);
    }
  }

  function pintarIgris() {
    const g = (estado && estado.igris) || {};
    const vivo = !!g.vivo;
    $("igris-estado").textContent = vivo ? "Igris despierto en MEXC." : (g.texto || "Igris todavía no ha publicado su estado en MEXC.");
    const lado = vivo && g.lado ? String(g.lado).toUpperCase() : "";
    const ladoEl = $("igris-lado");
    ladoEl.textContent = !vivo ? "SIN POSICIÓN" : (lado === "SHORT" || lado === "CORTO" ? "CORTO" : lado === "LONG" || lado === "LARGO" ? "LARGO" : "PLANO");
    ladoEl.className = "lado-unico" + (ladoEl.textContent === "CORTO" ? " corto" : ladoEl.textContent === "LARGO" ? " largo" : "");
    const usd = (v) => (vivo && v != null ? dinero(v) : "—");
    const num = (v, d) => (vivo && v != null ? coma(v, d) : "—");
    $("igris-cara").textContent = usd(g.cara);

    const llenar = (id, filas) => {
      const dl = $(id);
      dl.replaceChildren();
      filas.forEach(([k, v]) => {
        const dt = document.createElement("dt");
        dt.textContent = k;
        const dd = document.createElement("dd");
        dd.textContent = v;
        dl.appendChild(dt);
        dl.appendChild(dd);
      });
    };
    const metaLado = vivo && g.meta_lado ? String(g.meta_lado) + " · " : "";
    llenar("igris-meta", [
      ["Meta $", vivo && g.meta_cara != null ? metaLado + dinero(g.meta_cara) : "—"],
      ["Real $", usd(g.real_neto)],
      ["Masa mental $", usd(g.masa_mental)],
      ["Exposición $", usd(g.exposicion)],
      ["Margen base $", usd(g.margen_base)],
      ["Razón", vivo && g.razon != null ? coma(Number(g.razon) * 100, 1) + " %" : "—"],
    ]);
    const ola = [["Escalón", vivo && g.escalon != null ? String(g.escalon) + " (" + coma(g.pct_escalon, 0) + " % FR)" : "—"],
      ["FR", num(g.fr, 2)],
      ["Ola", vivo ? (g.ola_cortada ? "cortada (0)" : "abierta") : "—"],
      ["Pico ola $", usd(g.ola_pico)]];
    if (vivo && g.ola_desengordes) ola.push(["Desengordes", String(g.ola_desengordes)]);
    ola.push(["Comisiones", vivo && g.comisiones != null ? coma(g.comisiones, 4) + " $" : "—"]);
    llenar("igris-ola", ola);
    llenar("igris-entrada", [
      ["Entrada", num(g.entrada, 2)],
      ["Ancla", num(g.ancla, 2)],
      ["Pasos", vivo && g.pasos != null ? String(g.pasos) : "—"],
      ["Realizado", vivo && g.realizado != null ? dineroSigno(g.realizado) : "—"],
      ["Flotante", vivo && g.flotante != null ? dineroSigno(g.flotante) : "—"],
    ]);
    $("igris-resumen-meta").textContent = vivo && g.meta_cara != null ? metaLado + dinero(g.meta_cara) : "";
    $("igris-resumen-ola").textContent = vivo && g.escalon != null ? "escalón " + g.escalon : "";
    $("igris-resumen-entrada").textContent = vivo && g.entrada != null ? "entrada " + coma(g.entrada, 2) : "";
  }

  /* ---------- Navegación ---------- */
  function abrir(id) {
    const marco = document.querySelector(".marco");
    marco.scrollLeft = 0;
    marco.scrollTop = 0;
    $(id).classList.add("abierta");
    $(id).scrollTop = 0;
  }
  function cerrar(id) { $(id).classList.remove("abierta"); }

  document.querySelector("[data-abrir='flota']").addEventListener("click", () => { pintarFlota(); abrir("flota"); });
  document.querySelector("[data-cerrar='flota']").addEventListener("click", () => cerrar("flota"));
  document.querySelector("[data-cerrar='campo']").addEventListener("click", () => { cerrar("campo"); detenerLienzo(); });
  document.querySelector("[data-igris]").addEventListener("click", () => abrir("igris"));
  document.querySelector("[data-cerrar='igris']").addEventListener("click", () => cerrar("igris"));
  document.querySelector("[data-tusk]").addEventListener("click", () => abrir("tusk"));
  document.querySelector("[data-cerrar='tusk']").addEventListener("click", () => cerrar("tusk"));
  document.querySelectorAll("[data-sello]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const nombre = btn.dataset.sello;
      $("velo-titulo").textContent = nombre.charAt(0).toUpperCase() + nombre.slice(1);
      $("velo-texto").textContent = "Este sello se queda en la cascada. Ahora trabajan Beru, Igris, Iron y Tusk.";
      $("velo").classList.add("abierto");
    });
  });
  $("velo-cerrar").addEventListener("click", () => $("velo").classList.remove("abierto"));
  $("buscar").addEventListener("input", (ev) => {
    busqueda = ev.target.value.trim().toUpperCase();
    pintarFlota();
  });

  /* ---------- Encender y apagar ---------- */
  const dialogo = $("confirmar-ejercito");
  let accionPendiente = null;
  let ocupado = false;
  function pintarMando() {
    const mando = $("mando-ejercito");
    const boton = $("boton-ejercito");
    mando.classList.toggle("despierto", ejercitoDespierto);
    mando.classList.toggle("dormido", !ejercitoDespierto);
    $("estado-ejercito").textContent = ejercitoDespierto ? "despierto" : "dormido";
    boton.textContent = ejercitoDespierto ? "Apagar" : "Encender";
    boton.classList.toggle("apagar", ejercitoDespierto);
    boton.disabled = ocupado;
  }
  $("boton-ejercito").addEventListener("click", () => {
    const aceptar = $("confirmar-aceptar");
    if (ejercitoDespierto) {
      accionPendiente = "apagar";
      $("confirmar-titulo").textContent = "Apagar el ejército";
      $("confirmar-texto").textContent = "Al apagar el ejército se cierran todas las posiciones abiertas en MEXC."
        + (estado && !estado.manos ? " Las manos de MEXC siguen cerradas, así que el panel no podrá mandar esos cierres." : "");
      aceptar.textContent = "Apagar y cerrar todas";
      aceptar.className = "confirmar-apagar";
    } else {
      accionPendiente = "encender";
      $("confirmar-titulo").textContent = "Encender el ejército";
      $("confirmar-texto").textContent = "El ejército despierta en MEXC y Beru prende los santos que caben en el dinero de la cuenta."
        + (estado && !estado.manos ? " Las manos de MEXC siguen cerradas: los generales caminan en papel y no mandan órdenes." : "");
      aceptar.textContent = "Encender";
      aceptar.className = "confirmar-encender";
    }
    dialogo.classList.add("abierto");
  });
  $("confirmar-cancelar").addEventListener("click", () => dialogo.classList.remove("abierto"));
  $("confirmar-aceptar").addEventListener("click", async () => {
    dialogo.classList.remove("abierto");
    if (!accionPendiente || ocupado) return;
    ocupado = true;
    pintarMando();
    try {
      const r = await fetch("/api/ejercito", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ accion: accionPendiente, confirmado: true }),
      });
      const dato = await r.json();
      $("aviso").textContent = dato.mensaje || "Listo.";
    } catch (e) {
      $("aviso").textContent = "No se pudo enviar la orden al ejército.";
    }
    ocupado = false;
    accionPendiente = null;
    await cargarEstado();
  });

  /* ---------- Santo y gráfica ---------- */
  function abrirCampo(id) {
    detenerLienzo();
    santoAbierto = id;
    plegablesAbiertos.clear();
    fichaIndice = -1;
    $("ficha-vela").classList.add("oculto");
    $("nombre-santo").textContent = id;
    abrir("campo");
    montarGrafica();
    refrescarLienzo();
    timerLienzo = setInterval(refrescarLienzo, 2000);
  }

  function detenerLienzo() {
    if (timerLienzo) clearInterval(timerLienzo);
    timerLienzo = null;
    if (apiGrafica) {
      try { apiGrafica.destruir(); } catch (e) { /* ya cerrada */ }
    }
    apiGrafica = null;
    dias = [];
    primeraCarga = true;
  }

  function montarGrafica() {
    const el = $("grafica");
    if (!window.GraficaRacha || !window.LightweightCharts) {
      el.textContent = "No cargó la gráfica.";
      return;
    }
    apiGrafica = window.GraficaRacha.montar({
      elLtc: el,
      elBtc: null,
      conBtc: false,
      altoLtc: 360,
      diasRef: () => dias,
      onClick: (indice) => {
        if (suprimirClick) { suprimirClick = false; return; }
        if (indice < 0) { cerrarFicha(); return; }
        fichaIndice = indice;
        pintarFicha(indice);
      },
      onMedidor: pintarMedidor,
    });
    prepararPulsacionLarga(el);
  }

  async function refrescarLienzo() {
    if (!santoAbierto) return;
    const pedido = santoAbierto;
    try {
      const r = await fetch("/api/lienzo?santo=" + encodeURIComponent(pedido), { cache: "no-store" });
      const dibujo = await r.json();
      if (pedido !== santoAbierto) return;
      if (!r.ok) throw new Error(dibujo.error || "MEXC no contestó.");
      const diasAntes = dias;
      const tiempoFicha = fichaIndice >= 0 && diasAntes[fichaIndice] ? Number(diasAntes[fichaIndice].t) : null;
      dias = dibujo.dias || [];
      if (tiempoFicha != null) {
        const nuevo = dias.findIndex((d) => Number(d.t) === tiempoFicha);
        fichaIndice = nuevo;
        if (nuevo < 0) cerrarFicha();
      }
      if (!dias.length) {
        $("lectura-grafica").textContent = "MEXC aún no trajo velas.";
        return;
      }
      const chart = apiGrafica && apiGrafica.grafica ? apiGrafica.grafica() : null;
      let rango = null;
      let rangoTiempo = null;
      let seguiaAlFinal = false;
      const ultimaAntes = diasAntes.length ? Number(diasAntes[diasAntes.length - 1].t) : 0;
      if (!primeraCarga && chart) {
        try {
          rango = chart.timeScale().getVisibleLogicalRange();
          rangoTiempo = chart.timeScale().getVisibleRange();
          const ultimaSeg = ultimaAntes > 1e12 ? Math.floor(ultimaAntes / 1000) : Math.floor(ultimaAntes);
          seguiaAlFinal = !!rango && rango.to >= diasAntes.length - 1;
          if (rangoTiempo && Number(rangoTiempo.to) >= ultimaSeg) seguiaAlFinal = true;
        } catch (e) { rango = null; rangoTiempo = null; }
      }
      if (apiGrafica) apiGrafica.poner(dias, false);
      if (rango && chart && rangoTiempo && !seguiaAlFinal) {
        try { chart.timeScale().setVisibleRange(rangoTiempo); } catch (e) { /* vista */ }
      } else if (rango && chart && seguiaAlFinal) {
        const ancho = rango.to - rango.from;
        const n = dias.length;
        const derecha = n - 1 + Math.max(0, rango.to - (diasAntes.length - 1));
        try { chart.timeScale().setVisibleLogicalRange({ from: derecha - ancho, to: derecha }); } catch (e) { /* vista */ }
      } else if (primeraCarga && chart) {
        const n = dias.length;
        try { chart.timeScale().setVisibleLogicalRange({ from: Math.max(0, n - 90), to: n + 3 }); } catch (e) { /* vista */ }
      }
      primeraCarga = false;
      const ultima = dias[dias.length - 1];
      $("cuando").textContent = "Última vela · " + textoMexico(ultima.t);
      $("lectura-grafica").textContent = "Arrastra para recorrer las velas. Junta o separa dos dedos para acercar o alejar. Toca una vela para ver qué pasó. Mantén pulsado para medir el porcentaje.";
      pintarAbajo();
      if (fichaIndice >= 0 && fichaIndice < dias.length && !$("ficha-vela").classList.contains("oculto")) pintarFicha(fichaIndice);
    } catch (e) {
      $("lectura-grafica").textContent = e.message || "MEXC no contestó.";
    }
  }

  function pintarAbajo() {
    const fotos = $("fotos");
    if (!dias.length) return;
    const dia = dias[dias.length - 1];
    const f = dia.foto_guardada ? (dia.foto || {}) : {
      caza: null,
      beru: { vivo: false, texto: "El ejército está despierto, pero Beru todavía no publica un estado reciente de este santo." },
      iron: { vivo: false, texto: "Todavía no hay un estado reciente de Iron." },
    };
    fotos.replaceChildren();
    const nivelSanto = FLOTA.find((s) => s.id === santoAbierto);
    if (nivelSanto && !nivelSanto.contrato) {
      const aviso = document.createElement("p");
      aviso.className = "aviso-contrato";
      aviso.textContent = "MEXC no tiene contrato anotado para este santo. El capitán lo salta al recorrer la lista.";
      fotos.appendChild(aviso);
    }
    fotos.appendChild(bloqueCaza(f, dia).art);
    fotos.appendChild(bloqueBeru(f).art);
    fotos.appendChild(bloqueIron(f).art);
  }

  function estadoCaza(c) {
    if (!c) return "";
    if (c.rastro) return String(c.rastro);
    if (c.espera_campanas) return "espera campana";
    if (c.armado && !c.lleno) return "armado · espera Oz" + (c.lado ? " (" + String(c.lado).toLowerCase() + ")" : "");
    if (c.lleno) return (c.lado ? String(c.lado).toLowerCase() : "") + (c.red_viva ? " · Red viva" : "");
    return "en mapa";
  }

  function filasCaza(dl, c, dia) {
    fila(dl, "estado", estadoCaza(c));
    fila(dl, "lado", c.lado ? String(c.lado).toLowerCase() : null);
    fila(dl, "origen", c.origen || null);
    fila(dl, "wake", Number(c.wake) > 0 ? coma(c.wake) : null);
    fila(dl, "Cero", Number(c.cero_abs) > 0 ? coma(c.cero_abs) : null);
    fila(dl, "Vacío abajo", Number(c.campana_abajo) > 0 ? coma(c.campana_abajo) : null);
    fila(dl, "Vacío arriba", Number(c.campana_arriba) > 0 ? coma(c.campana_arriba) : null);
    fila(dl, "extremo", Number(c.extremo) > 0 ? coma(c.extremo) : null);
    fila(dl, "Oz", Number(c.oz) > 0 ? coma(c.oz) : null);
    fila(dl, "compra", c.compra != null && Number(c.compra) > 0 ? coma(c.compra) : null);
    fila(dl, "Red", Number(c.red) > 0 ? coma(c.red) : null);
    fila(dl, "sangre", Number(c.sangre_px) > 0 ? coma(c.sangre_px) : null);
    fila(dl, "Red mental", c.red_mental_n != null ? String(c.red_mental_n) : null);
    fila(dl, "peldaño", c.peldaño != null ? String(c.peldaño) : null);
    if (Number(c.engorde_inicio) > 0 && c.peldaño != null) {
      const p = Math.max(1, Number(c.peldaño) || 1);
      fila(dl, "engorde de este peldaño", coma(mordidaSala(c.engorde_inicio, c.engorde_incremento, c.engorde_tope, p)) + " $");
    }
    fila(dl, "última orden", Number(c.ultima_orden) > 0 ? coma(c.ultima_orden) + " $" : null);
    fila(dl, "masa", c.masa != null ? coma(c.masa) + " $" : null);
    if (c.compras != null) fila(dl, "tomas / Red / sangre", (c.compras || 0) + " / " + (c.redes || 0) + " / " + (c.ventas || 0));
    if (dia) fila(dl, "cierre de la vela", coma(dia.c));
  }

  function bloqueCaza(f, dia) {
    const c = f.caza;
    const b = bloque("Caza de Beru", c && !c.espera_campanas ? "vivo" : "", c ? estadoCaza(c) : "");
    if (!c) {
      const p = document.createElement("p");
      p.className = "nota";
      p.textContent = "Beru todavía no ha publicado la caza de este santo.";
      b.cuerpo.appendChild(p);
    } else {
      const dl = document.createElement("dl");
      filasCaza(dl, c, dia);
      b.cuerpo.appendChild(dl);
    }
    return b;
  }

  function bloqueBeru(f) {
    const beru = f.beru || {};
    const vivo = !!beru.vivo && Math.abs(Number(beru.monedas || 0)) > 1e-8;
    const b = bloque("Beru y Reloj", vivo ? "vivo" : "", beru.vivo ? "monedas " + coma(beru.monedas || 0) : "sin posición");
    if (!beru.vivo) {
      const p = document.createElement("p");
      p.className = "nota";
      p.textContent = beru.texto || "Beru aún no ha despertado en este santo.";
      b.cuerpo.appendChild(p);
    } else {
      const dl = document.createElement("dl");
      fila(dl, "monedas", coma(beru.monedas || 0));
      fila(dl, "quiebre", beru.quiebre != null ? coma(beru.quiebre) : null);
      fila(dl, "suelo", beru.suelo != null ? coma(beru.suelo) : null);
      fila(dl, "promedio", beru.promedio != null ? coma(beru.promedio) : null);
      fila(dl, "sello", beru.sello || null);
      fila(dl, "clase del camino", beru.clase_camino || null);
      b.cuerpo.appendChild(dl);
    }
    return b;
  }

  function bloqueIron(f) {
    const iron = f.iron || {};
    const b = bloque("Iron", iron.vivo ? "vivo" : "", iron.vivo ? "legión " + iron.lado : "dormido");
    if (!iron.vivo) {
      const p = document.createElement("p");
      p.className = "nota";
      p.textContent = iron.texto || "Iron dormido en esta vela.";
      b.cuerpo.appendChild(p);
    } else {
      const dl = document.createElement("dl");
      filasIron(dl, iron);
      b.cuerpo.appendChild(dl);
      const ul = document.createElement("ul");
      ul.className = "tramos";
      (iron.tramos || []).forEach((t) => {
        const li = document.createElement("li");
        li.textContent = "#" + t.indice + " · monedas " + coma(t.monedas) + " · promedio " + coma(t.promedio)
          + " · 1 % " + coma(t.masacre) + " · activador " + coma(t.oz) + (t.armado ? " · armado" : "");
        ul.appendChild(li);
      });
      b.cuerpo.appendChild(ul);
    }
    return b;
  }

  function filasIron(dl, iron) {
    fila(dl, "lado", iron.lado);
    fila(dl, "cero", iron.cero != null ? coma(iron.cero) : null);
    fila(dl, "Mega", iron.mega != null ? coma(iron.mega) + (iron.mega_armado ? " · armado" : "") : null);
    fila(dl, "tramos vivos", String(iron.tramos_vivos ?? (iron.tramos || []).length));
    fila(dl, "cerrado", iron.cerrado != null ? coma(iron.cerrado) : null);
    fila(dl, "toques", String(iron.toques || 0));
    fila(dl, "tocó Mega", iron.toco_mega ? "sí" : "no");
  }

  /* ---------- Ficha de la vela ---------- */
  function cerrarFicha() {
    fichaIndice = -1;
    const caja = $("ficha-vela");
    caja.classList.add("oculto");
    caja.replaceChildren();
  }

  function seccion(dl, texto) {
    const s = document.createElement("div");
    s.className = "ficha-seccion";
    s.textContent = texto;
    dl.appendChild(s);
  }

  function pintarFicha(indice) {
    const dia = dias[indice];
    const caja = $("ficha-vela");
    if (!dia) { cerrarFicha(); return; }
    const prev = indice > 0 ? dias[indice - 1] : null;
    let filas = [];
    try { filas = armarFilasFicha(dia, prev, dias, indice); } catch (e) { filas = []; }

    caja.replaceChildren();
    const cerrarBtn = document.createElement("button");
    cerrarBtn.type = "button";
    cerrarBtn.className = "ficha-cerrar";
    cerrarBtn.setAttribute("aria-label", "Cerrar");
    cerrarBtn.textContent = "×";
    cerrarBtn.addEventListener("click", cerrarFicha);
    const titulo = document.createElement("h4");
    titulo.appendChild(cerrarBtn);
    titulo.appendChild(document.createTextNode("Vela  " + textoMexico(dia.t)));
    caja.appendChild(titulo);

    const dl = document.createElement("dl");
    dl.className = "ficha-grid";
    if (!filas.length) {
      const s = document.createElement("div");
      s.className = "ficha-seccion primera";
      s.textContent = "Qué pasó";
      dl.appendChild(s);
      const v = document.createElement("div");
      v.className = "ficha-vacio";
      v.textContent = "Sin hechos de los generales en esta vela.";
      dl.appendChild(v);
    }
    for (const item of filas) {
      if (item.tipo === "seccion") {
        const s = document.createElement("div");
        s.className = "ficha-seccion" + (item.primera ? " primera" : "");
        s.textContent = item.texto;
        dl.appendChild(s);
      } else if (item.tipo === "sep") {
        const hr = document.createElement("div");
        hr.className = "ficha-sep";
        dl.appendChild(hr);
      } else if (item.tipo === "extra") {
        const ex = document.createElement("div");
        ex.className = "ficha-extra";
        ex.textContent = item.texto;
        dl.appendChild(ex);
      } else {
        const dt = document.createElement("dt");
        dt.textContent = item.etiqueta;
        const dd = document.createElement("dd");
        dd.appendChild(document.createTextNode(decirRed(item.valor)));
        if (item.nota) {
          const n = document.createElement("span");
          n.className = "ficha-nota";
          n.textContent = decirRed(item.nota);
          dd.appendChild(n);
        }
        dl.appendChild(dt);
        dl.appendChild(dd);
      }
    }

    const f = dia.foto || {};
    if (!dia.foto_guardada) {
      seccion(dl, "Estado al cierre de esta vela");
      const v = document.createElement("div");
      v.className = "ficha-vacio";
      v.textContent = "El panel no tiene guardado el estado de esta vela. Lo guarda desde que el panel está abierto y el ejército publica a este santo.";
      dl.appendChild(v);
    } else {
      const c = f.caza;
      seccion(dl, "Caza de Beru");
      if (c) filasCaza(dl, c, dia);
      else fila(dl, "estado", "Beru todavía no ha publicado la caza de este santo.");

      const beru = f.beru || {};
      seccion(dl, "Beru y Reloj");
      if (!beru.vivo) fila(dl, "estado", beru.texto || "Beru aún no ha despertado en este santo.");
      else {
        fila(dl, "monedas", coma(beru.monedas || 0));
        fila(dl, "quiebre", beru.quiebre != null ? coma(beru.quiebre) : null);
        fila(dl, "suelo", beru.suelo != null ? coma(beru.suelo) : null);
        fila(dl, "promedio", beru.promedio != null ? coma(beru.promedio) : null);
        fila(dl, "sello", beru.sello || null);
        fila(dl, "clase del camino", beru.clase_camino || null);
      }

      const iron = f.iron || {};
      seccion(dl, "Iron");
      if (!iron.vivo) fila(dl, "estado", iron.texto || "Iron dormido en esta vela.");
      else {
        filasIron(dl, iron);
        (iron.tramos || []).forEach((t) => {
          fila(dl, "tramo #" + t.indice, "monedas " + coma(t.monedas) + " · promedio " + coma(t.promedio), );
        });
      }
      const tieneMargen = filas.some((x) => x.tipo === "seccion" && x.texto === "Margen al cierre");
      if (!tieneMargen) {
        seccion(dl, "Margen al cierre");
        const mon = Number((f.margen && f.margen.monedas) || beru.monedas || 0);
        if (Math.abs(mon) <= 1e-8) fila(dl, "Posición", "PLANO (0 $)");
        else fila(dl, "Posición", (mon > 0 ? "LONG" : "SHORT") + " · " + coma(Math.abs(mon) * Number(dia.c), 2) + " $");
      }
    }
    caja.appendChild(dl);
    caja.classList.remove("oculto");
  }

  /* ---------- Medidor de porcentaje ---------- */
  function cerrarMedidor() {
    const caja = $("medidor-pct");
    caja.classList.add("oculto");
    caja.replaceChildren();
    if (apiGrafica && apiGrafica.limpiarMedidor) apiGrafica.limpiarMedidor();
  }

  function pintarMedidor(dato) {
    const caja = $("medidor-pct");
    if (!dato) return;
    const cerrarBtn = document.createElement("button");
    cerrarBtn.type = "button";
    cerrarBtn.className = "ficha-cerrar";
    cerrarBtn.setAttribute("aria-label", "Cerrar medidor");
    cerrarBtn.textContent = "×";
    cerrarBtn.onclick = cerrarMedidor;
    const cuerpo = document.createElement("div");
    if (dato.fase === "a" && dato.a) {
      cuerpo.innerHTML = "Punto A: <strong>" + coma(dato.a.precio) + "</strong><br>Mantén pulsado en el segundo precio…";
    } else if (dato.fase === "par" && dato.a && dato.b && dato.pct != null) {
      const signo = dato.pct >= 0 ? "+" : "";
      cuerpo.innerHTML = "A <strong>" + coma(dato.a.precio) + "</strong> → B <strong>" + coma(dato.b.precio)
        + "</strong><span class=\"medidor-pct-val\">" + signo + dato.pct.toFixed(3).replace(".", ",") + " %</span>";
    } else {
      return;
    }
    caja.replaceChildren(cerrarBtn, cuerpo);
    caja.classList.remove("oculto");
  }

  function prepararPulsacionLarga(el) {
    if (el._pulsacion) return;
    el._pulsacion = true;
    let timer = null;
    let inicio = null;
    const cancelar = () => { if (timer) clearTimeout(timer); timer = null; };
    el.addEventListener("touchstart", (ev) => {
      cancelar();
      if (ev.touches.length !== 1) return;
      const t = ev.touches[0];
      inicio = { x: t.clientX, y: t.clientY };
      timer = setTimeout(() => {
        timer = null;
        suprimirClick = true;
        el.dispatchEvent(new MouseEvent("contextmenu", { clientX: inicio.x, clientY: inicio.y, bubbles: true, cancelable: true }));
        if (navigator.vibrate) navigator.vibrate(20);
      }, 600);
    }, { passive: true });
    el.addEventListener("touchmove", (ev) => {
      if (!inicio || !timer) return;
      const t = ev.touches[0];
      if (!t || Math.hypot(t.clientX - inicio.x, t.clientY - inicio.y) > 10 || ev.touches.length !== 1) cancelar();
    }, { passive: true });
    el.addEventListener("touchend", cancelar);
    el.addEventListener("touchcancel", cancelar);
    el.addEventListener("contextmenu", (ev) => ev.preventDefault());
  }

  cargarEstado();
  setInterval(cargarEstado, 5000);
})();
