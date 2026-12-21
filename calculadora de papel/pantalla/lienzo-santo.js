/* Lienzo del santo: gráfica, etiquetas y tablas de debajo.
   Se puede montar en la calculadora o en un panel. En vivo lee MEXC. */
(function (global) {
  "use strict";

  const MX_MS = 6 * 3600 * 1000;
  let sesion = null;

  function coma(n, dec) {
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    const v = Number(n);
    const d = dec == null ? (Math.abs(v) > 0 && Math.abs(v) < 1 ? 6 : 4) : dec;
    const texto = v.toFixed(d).replace(/\.?0+$/, "");
    return texto.replace(".", ",");
  }

  function epochMs(dia) {
    const t = Number(dia && dia.t);
    if (t > 1e12) return t;
    if (t > 1e9) return t * 1000;
    return NaN;
  }

  function textoMexico(ms) {
    if (!Number.isFinite(ms)) return "";
    const s = new Date(ms - MX_MS);
    const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    const p = function (n) { return String(n).padStart(2, "0"); };
    return s.getUTCDate() + " " + meses[s.getUTCMonth()] + " " + s.getUTCFullYear()
      + ", " + p(s.getUTCHours()) + ":" + p(s.getUTCMinutes());
  }

  function nombreQue(que) {
    const q = String(que || "");
    if (q === "red_arma") return "Red";
    if (q === "red_mental") return "Red mental";
    if (q === "red" || q === "toma" || q === "compra") return "Oz";
    if (q === "vacio" || q === "vacío") return "Vacío";
    if (q === "wake") return "despertar";
    return q;
  }

  function textoHecho(h) {
    const partes = [];
    if (h.precio != null) partes.push("precio " + coma(h.precio));
    if (h.lado) partes.push("lado " + h.lado);
    if (h.cero != null) partes.push("cero " + coma(h.cero));
    return (h.quien || "?") + " · " + nombreQue(h.que) + (partes.length ? " — " + partes.join(", ") : "");
  }

  function plantilla() {
    return (
      '<section class="lienzo lienzo-santo" data-lienzo-santo="1">'
      + '<h2 data-ls="titulo">El camino</h2>'
      + '<p class="bajada" data-ls="nota"></p>'
      + '<div class="paso-barra" data-ls="barra">'
      + '<span class="vista-hora">Ciudad de México · MEXC en vivo</span>'
      + '<button type="button" data-ls="inicio" title="Primera vela">«</button>'
      + '<button type="button" data-ls="atras" title="Vela anterior">‹</button>'
      + '<button type="button" data-ls="adelante" title="Siguiente vela">›</button>'
      + '<button type="button" data-ls="fin" title="Última vela">»</button>'
      + '<button type="button" data-ls="lineas" aria-pressed="false">Ver líneas</button>'
      + '<span class="paso-etiqueta" data-ls="paso">Vela 0</span>'
      + "</div>"
      + '<div class="doble-lienzo">'
      + '<div class="panel-graf" data-ls="panel">'
      + '<h3 data-ls="santo">Santo</h3>'
      + '<div class="ficha-vela oculto" data-ls="ficha"></div>'
      + '<div class="graf-exchange" data-ls="grafica"><p class="leyenda-graf" style="padding:12px;margin:0">Cargando gráfica…</p></div>'
      + '<p class="leyenda-graf">'
      + '<span><i style="background:#e8e6df"></i>Cero</span>'
      + '<span><i style="background:#2dd4bf"></i>Vacío</span>'
      + '<span><i style="background:#f0b90b"></i>Oz</span>'
      + '<span><i style="background:#0ecb81"></i>Red</span>'
      + '<span><i style="background:#86efac"></i>Red 0,1</span>'
      + '<span><i style="background:#60a5fa"></i>Iron</span>'
      + '<span><i style="background:#c084fc"></i>Hacha</span>'
      + '<span><i style="background:#f6465d"></i>Borde / vaciado</span>'
      + "<span>Rueda = zoom · arrastre = desplazar · cruz = precio y hora</span>"
      + "</p></div></div>"
      + '<div class="registro" data-ls="registro">'
      + "<h3>Estado vivo de esta vela</h3>"
      + '<div class="fotos" data-ls="fotos"></div>'
      + "<h3>Hechos de esta vela</h3>"
      + '<ul data-ls="hechos"></ul>'
      + "</div>"
      + '<p class="lectura" data-ls="lectura">La gráfica mira MEXC. Las etiquetas salen de lo que ya hicieron Beru, Iron e Igris.</p>'
      + "</section>"
    );
  }

  function nodo(raiz, nombre) {
    return raiz.querySelector('[data-ls="' + nombre + '"]');
  }

  function fila(dl, clave, valor) {
    if (valor == null || valor === "") return;
    const dt = document.createElement("dt");
    dt.textContent = clave;
    const dd = document.createElement("dd");
    dd.textContent = typeof valor === "number" ? coma(valor) : String(valor);
    dl.appendChild(dt);
    dl.appendChild(dd);
  }

  function tarjeta(titulo, cuerpo, claseExtra) {
    const art = document.createElement("article");
    art.className = "foto" + (claseExtra ? " " + claseExtra : "");
    const h = document.createElement("h4");
    h.textContent = titulo;
    art.appendChild(h);
    art.appendChild(cuerpo);
    return art;
  }

  function apagado(msg) {
    const p = document.createElement("p");
    p.className = "apagado";
    p.textContent = msg || "Quietos";
    return p;
  }

  function pintarFotos(raiz, foto, dia, santo) {
    const caja = nodo(raiz, "fotos");
    caja.replaceChildren();
    const f = foto || {};
    const margen = f.margen || {};
    const beru = f.beru || {};
    const iron = f.iron || {};
    const igris = f.igris || {};
    const caza = f.caza;
    const monNum = Number(margen.monedas || beru.monedas || 0);
    const monAbs = Math.abs(monNum);
    const px = dia && Number(dia.c) > 0 ? Number(dia.c) : null;
    const ladoPos = monAbs <= 1e-8 ? "plano" : (monNum > 0 ? "long" : "short");

    const wrapM = document.createElement("div");
    const chip = document.createElement("div");
    chip.className = "pos-chip " + ladoPos;
    const chipLbl = document.createElement("strong");
    chipLbl.textContent = ladoPos === "plano"
      ? "PLANO · 0 $"
      : ((ladoPos === "long" ? "LONG" : "SHORT") + " · " + (px != null ? coma(monAbs * px) : "—") + " $");
    const chipSub = document.createElement("span");
    chipSub.textContent = ladoPos === "plano" ? "sin posición abierta" : (coma(monAbs) + " " + (santo || ""));
    chip.appendChild(chipLbl);
    chip.appendChild(chipSub);
    wrapM.appendChild(chip);
    const dlM = document.createElement("dl");
    fila(dlM, "cierre MEXC", px);
    fila(dlM, "mínimo", dia && dia.l);
    fila(dlM, "máximo", dia && dia.h);
    wrapM.appendChild(dlM);
    caja.appendChild(tarjeta("Margen", wrapM, ladoPos !== "plano" ? "vivo" : ""));

    if (!caza) {
      caja.appendChild(tarjeta("Caza", apagado("Sin mapa de caza todavía")));
    } else {
      const dl = document.createElement("dl");
      fila(dl, "estado", caza.armado ? "cazando" : (caza.espera_campanas ? "acecho" : "en mapa"));
      fila(dl, "cero", caza.cero_abs);
      fila(dl, "Vacío abajo", caza.campana_abajo);
      fila(dl, "Vacío arriba", caza.campana_arriba);
      fila(dl, "Oz", caza.oz);
      fila(dl, "Red", caza.red);
      fila(dl, "extremo", caza.extremo);
      caja.appendChild(tarjeta("Caza", dl, caza.armado ? "vivo" : ""));
    }

    if (!beru.vivo) {
      caja.appendChild(tarjeta("Beru", apagado(beru.texto || "Beru aún no ha hecho nada en este santo")));
    } else {
      const dl = document.createElement("dl");
      fila(dl, "estado", beru.estado || beru.clase_camino);
      fila(dl, "cero", beru.cero || beru.promedio);
      fila(dl, "Oz", beru.oz);
      fila(dl, "Red", beru.red);
      fila(dl, "masa", beru.monedas);
      caja.appendChild(tarjeta("Beru", dl, "vivo"));
    }

    if (!iron.vivo) {
      caja.appendChild(tarjeta("Iron", apagado(iron.texto || "Iron dormido")));
    } else {
      const wrap = document.createElement("div");
      const dl = document.createElement("dl");
      fila(dl, "lado", iron.lado);
      fila(dl, "clase", iron.clase);
      fila(dl, "cero", iron.cero);
      fila(dl, "Mega", iron.mega);
      fila(dl, "vivos", String(iron.tramos_vivos ?? 0));
      wrap.appendChild(dl);
      if ((iron.tramos || []).length) {
        const ul = document.createElement("ul");
        ul.className = "tramos";
        for (const t of iron.tramos) {
          const li = document.createElement("li");
          li.textContent = "#" + t.indice + " · prom " + coma(t.promedio) + " · Oz " + coma(t.oz);
          ul.appendChild(li);
        }
        wrap.appendChild(ul);
      }
      caja.appendChild(tarjeta("Iron", wrap, iron.toco_mega ? "alerta" : "vivo"));
    }

    caja.appendChild(tarjeta(
      "Igris",
      igris.vivo ? (function () {
        const dl = document.createElement("dl");
        fila(dl, "lado", igris.lado);
        fila(dl, "cara $", igris.cara);
        return dl;
      })() : apagado(igris.texto || "Igris de baja en MEXC"),
      igris.vivo ? "vivo" : ""
    ));
  }

  function pintarRegistro(raiz, dia, santo) {
    pintarFotos(raiz, (dia && dia.foto) || {}, dia, santo);
    const lista = nodo(raiz, "hechos");
    lista.replaceChildren();
    const hechos = (dia && dia.hechos) || [];
    if (!hechos.length) {
      const li = document.createElement("li");
      li.textContent = "Sin hechos de los generales en esta vela.";
      lista.appendChild(li);
      return;
    }
    for (const h of hechos) {
      const li = document.createElement("li");
      const q = document.createElement("span");
      q.className = "quien";
      q.textContent = (h.quien || "?") + ": ";
      li.appendChild(q);
      li.appendChild(document.createTextNode(textoHecho(h).replace(/^[^·]+·\s*/, "")));
      lista.appendChild(li);
    }
  }

  function irPaso(i, quieto) {
    if (!sesion || !sesion.dias.length) return;
    const destino = Math.max(0, Math.min(sesion.dias.length - 1, i));
    sesion.paso = destino;
    const dia = sesion.dias[destino];
    nodo(sesion.raiz, "paso").textContent =
      "Vela " + (destino + 1) + " / " + sesion.dias.length + " · " + textoMexico(epochMs(dia));
    pintarRegistro(sesion.raiz, dia, sesion.santo);
    nodo(sesion.raiz, "lectura").textContent =
      textoMexico(epochMs(dia))
      + ". Mín " + coma(dia.l)
      + ", cierre " + coma(dia.c)
      + ((dia.hechos || []).length ? ". " + dia.hechos.length + " hecho(s)." : ".");
    if (sesion.api) sesion.api.enfocar(dia, destino, !quieto);
  }

  function montarGrafica(raiz) {
    const avisoHost = nodo(raiz, "grafica");
    if (!global.GraficaRacha || !global.LightweightCharts) {
      avisoHost.textContent = "No cargó la gráfica.";
      return null;
    }
    avisoHost.replaceChildren();
    return global.GraficaRacha.montar({
      elLtc: avisoHost,
      elBtc: null,
      conBtc: false,
      altoLtc: 560,
      diasRef: function () { return sesion ? sesion.dias : []; },
      onPaso: function (indice) { irPaso(indice, true); },
      onClick: function (indice) {
        if (indice < 0) {
          nodo(raiz, "ficha").classList.add("oculto");
          return;
        }
        irPaso(indice, true);
        const dia = sesion.dias[indice];
        const ficha = nodo(raiz, "ficha");
        ficha.replaceChildren();
        const t = document.createElement("h4");
        t.textContent = "Vela  " + textoMexico(epochMs(dia));
        const dl = document.createElement("dl");
        fila(dl, "apertura", dia.o);
        fila(dl, "máximo", dia.h);
        fila(dl, "mínimo", dia.l);
        fila(dl, "cierre", dia.c);
        ficha.appendChild(t);
        ficha.appendChild(dl);
        ficha.classList.remove("oculto");
      }
    });
  }

  function pintarDibujo(dibujo, conservarVista) {
    if (!sesion) return;
    const dias = (dibujo && dibujo.dias) || [];
    const rango = conservarVista && sesion.api && sesion.api._chartRange
      ? null
      : null;
    sesion.dias = dias;
    sesion.dibujo = dibujo;
    nodo(sesion.raiz, "titulo").textContent = (dibujo && dibujo.titulo) || (sesion.santo + " en MEXC");
    nodo(sesion.raiz, "nota").textContent = (dibujo && dibujo.nota) || "";
    nodo(sesion.raiz, "santo").textContent = (dibujo && dibujo.santo) || sesion.santo || "Santo";
    if (!sesion.api) sesion.api = montarGrafica(sesion.raiz);
    if (!dias.length) {
      nodo(sesion.raiz, "lectura").textContent = "MEXC aún no trajo velas.";
      return;
    }
    const seguirVivo = sesion.vivo && sesion.paso >= sesion.dias.length - 2;
    if (sesion.api) sesion.api.poner(dias, false);
    const destino = seguirVivo || sesion.paso < 0 ? dias.length - 1 : Math.min(sesion.paso, dias.length - 1);
    irPaso(destino, true);
    void rango;
  }

  async function pedir(santo, fuente) {
    const url = (fuente || "/lienzo-vivo") + "?santo=" + encodeURIComponent(santo);
    const respuesta = await fetch(url, { cache: "no-store" });
    const dato = await respuesta.json();
    if (!respuesta.ok) throw new Error(dato.error || "No se pudo leer el lienzo.");
    return dato;
  }

  async function refrescar() {
    if (!sesion || !sesion.vivo) return;
    try {
      const dibujo = await pedir(sesion.santo, sesion.fuente);
      if (!sesion || !sesion.vivo) return;
      pintarDibujo(dibujo, true);
    } catch (error) {
      if (sesion) nodo(sesion.raiz, "lectura").textContent = error.message || "MEXC no contestó.";
    }
  }

  function detener() {
    if (!sesion) return;
    if (sesion.timer) clearInterval(sesion.timer);
    if (sesion.api) {
      try { sesion.api.destruir(); } catch (e) { /* ya cerrada */ }
    }
    if (sesion.host && sesion.host.parentNode) sesion.host.parentNode.removeChild(sesion.host);
    if (sesion.destino) {
      const hijos = sesion.ocultos || [];
      for (const hijo of hijos) {
        hijo.hidden = false;
        hijo.style.display = "";
      }
    }
    sesion = null;
  }

  function mostrar(destino, opts) {
    const opciones = opts || {};
    const caja = typeof destino === "string" ? document.querySelector(destino) : destino;
    if (!caja) throw new Error("Falta el lugar del lienzo.");
    detener();
    const ocultos = [];
    if (caja.id === "lienzo") {
      for (const hijo of Array.from(caja.children)) {
        ocultos.push(hijo);
        hijo.hidden = true;
        hijo.style.display = "none";
      }
      caja.classList.remove("oculto");
    } else {
      caja.replaceChildren();
    }
    const host = document.createElement("div");
    host.innerHTML = plantilla();
    const raiz = host.firstElementChild;
    caja.appendChild(host);
    sesion = {
      destino: caja,
      host: host,
      raiz: raiz,
      ocultos: ocultos,
      santo: String(opciones.santo || "").toUpperCase(),
      fuente: opciones.fuente || "/lienzo-vivo",
      vivo: opciones.vivo !== false && !!opciones.santo,
      dias: [],
      paso: -1,
      api: null,
      timer: null,
      dibujo: null
    };
    nodo(raiz, "inicio").onclick = function () { irPaso(0); };
    nodo(raiz, "atras").onclick = function () { irPaso(sesion.paso - 1); };
    nodo(raiz, "adelante").onclick = function () { irPaso(sesion.paso + 1); };
    nodo(raiz, "fin").onclick = function () { irPaso(sesion.dias.length - 1); };
    nodo(raiz, "lineas").onclick = function () {
      const btn = nodo(raiz, "lineas");
      const on = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", on ? "true" : "false");
      btn.textContent = on ? "Líneas en la escala" : "Ver líneas";
      if (sesion.api && sesion.api.incluirNiveles) sesion.api.incluirNiveles(on);
    };
    if (opciones.dibujo) pintarDibujo(opciones.dibujo, false);
    if (sesion.vivo) {
      refrescar();
      sesion.timer = setInterval(refrescar, Math.max(1000, Number(opciones.cadaMs) || 2000));
    }
    return {
      detener: detener,
      santo: sesion.santo,
      refrescar: refrescar
    };
  }

  global.LienzoSanto = {
    mostrar: mostrar,
    detener: detener,
    pintar: function (dibujo) { pintarDibujo(dibujo, false); }
  };
})(window);
