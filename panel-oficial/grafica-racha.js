/* Gráfica de la racha estilo exchange (Lightweight Charts v4.2.3, offline).
   No toca Caza / diales: solo dibuja lo que ya viene en el dibujo.
   La cinta se pone una vez; caminar vela a vela solo mueve las líneas. */
(function (global) {
  "use strict";

  const FONDO = "#0b0e11";
  const TEXTO = "#d1d4dc";
  const REJILLA = "#1e222d";
  const SUBE = "#0ecb81";
  const BAJA = "#f6465d";
  const COLORES = {
    oz: "#f0b90b",
    vacio: "#2dd4bf",
    campana: "#5eead4",
    cero: "#e8e6df",
    red: "#0ecb81",
    red_tocada: "#34d399",
    red_mental: "#86efac",
    sangre: "#fb7185",
    sangre_tocada: "#f9a8d4",
    sangre_cierra: "#fb7185",
    extremo: "#94a3b8",
    hacha: "#c084fc",
    borde: "#f6465d",
    compra: "#f0b90b",
    toma: "#0ecb81",
    iron: "#60a5fa",
    vaciado: "#f6465d",
    suelta: "#a78bfa",
    hachaMarca: "#c084fc"
  };

  let estado = {
    ltc: null,
    btc: null
  };
  let incluirNiveles = false;
  let callarCruz = false;

  function LWC() {
    return global.LightweightCharts;
  }

  function indiceDeTiempo(dias, t) {
    let lo = 0;
    let hi = dias.length - 1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      const tm = tiempoDe(dias[mid]);
      if (tm === t) return mid;
      if (tm < t) lo = mid + 1;
      else hi = mid - 1;
    }
    return -1;
  }

  function horaMexico(tiempo, tipo, conFecha) {
    let seg = typeof tiempo === "number" ? tiempo : null;
    if (seg == null && tiempo && typeof tiempo === "object") {
      seg = Date.UTC(tiempo.year, tiempo.month - 1, tiempo.day) / 1000;
    }
    if (seg == null) return String(tiempo || "");
    const d = new Date((seg - 6 * 3600) * 1000);
    const p = (n) => String(n).padStart(2, "0");
    const meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
    const hora = p(d.getUTCHours()) + ":" + p(d.getUTCMinutes());
    const fecha = d.getUTCDate() + " " + meses[d.getUTCMonth()] + " " + String(d.getUTCFullYear()).slice(2);
    if (conFecha) return fecha + "  " + hora;
    if (tipo === 0) return String(d.getUTCFullYear());
    if (tipo === 1) return meses[d.getUTCMonth()] + " " + d.getUTCFullYear();
    if (tipo === 2) return d.getUTCDate() + " " + meses[d.getUTCMonth()] + " " + String(d.getUTCFullYear()).slice(2);
    return hora;
  }

  function tiempoDe(dia) {
    const et = String(dia.etiqueta || "");
    if (/^\d{4}-\d{2}-\d{2}/.test(et)) return et.slice(0, 10);
    const t = Number(dia.t);
    if (t > 1e12) return Math.floor(t / 1000);
    if (t > 1e9) return Math.floor(t);
    return et || "1970-01-01";
  }

  function coma(n) {
    const v = Number(n);
    if (!Number.isFinite(v)) return "—";
    const texto = v.toFixed(4).replace(/\.?0+$/, "");
    return texto.replace(".", ",");
  }

  function destruir() {
    if (estado.ltc && estado.ltc.chart) estado.ltc.chart.remove();
    if (estado.btc && estado.btc.chart) estado.btc.chart.remove();
    estado.ltc = null;
    estado.btc = null;
  }

  function escalaConNiveles(pack) {
    return function (original) {
      const base = original ? original() : null;
      if (!incluirNiveles || !base || !base.priceRange) return base;
      let min = base.priceRange.minValue;
      let max = base.priceRange.maxValue;
      for (const n of pack.niveles || []) {
        if (n.precio < min) min = n.precio;
        if (n.precio > max) max = n.precio;
      }
      const pad = (max - min) * 0.06 || Math.abs(max) * 0.02 || 1;
      base.priceRange.minValue = min - pad;
      base.priceRange.maxValue = max + pad;
      return base;
    };
  }

  function crearChart(el, alto, conNiveles) {
    const tv = LWC();
    const chart = tv.createChart(el, {
      width: el.clientWidth || 900,
      height: alto,
      layout: {
        background: { color: FONDO },
        textColor: TEXTO
      },
      grid: {
        vertLines: { color: REJILLA },
        horzLines: { color: REJILLA }
      },
      rightPriceScale: {
        borderColor: REJILLA,
        scaleMargins: { top: 0.08, bottom: 0.22 }
      },
      leftPriceScale: { visible: false },
      timeScale: {
        borderColor: REJILLA,
        timeVisible: true,
        secondsVisible: false,
        rightOffset: 4,
        tickMarkFormatter: function (tiempo, tipo) {
          return horaMexico(tiempo, tipo);
        }
      },
      localization: {
        timeFormatter: function (tiempo) {
          return horaMexico(tiempo, 3, true);
        }
      },
      crosshair: {
        mode: tv.CrosshairMode.Normal,
        vertLine: { color: "#848e9c", labelBackgroundColor: "#2a2e39" },
        horzLine: { color: "#848e9c", labelBackgroundColor: "#2a2e39" }
      },
      handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true },
      handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true }
    });
    const velas = chart.addCandlestickSeries({
      upColor: SUBE,
      downColor: BAJA,
      borderVisible: false,
      wickUpColor: SUBE,
      wickDownColor: BAJA,
      lastValueVisible: true,
      priceLineVisible: true,
      priceLineColor: "#848e9c",
      priceLineWidth: 1,
      priceLineStyle: 2,
      priceFormat: { type: "price", precision: 3, minMove: 0.001 }
    });
    const volumen = chart.addHistogramSeries({
      priceFormat: { type: "volume" },
      priceScaleId: "vol",
      lastValueVisible: false,
      priceLineVisible: false
    });
    chart.priceScale("vol").applyOptions({
      scaleMargins: { top: 0.82, bottom: 0 }
    });
    const pack = {
      chart: chart,
      velas: velas,
      volumen: volumen,
      lineas: [],
      marcas: {},
      el: el,
      niveles: [],
      datos: [],
      chipsArriba: null,
      chipsAbajo: null
    };
    if (conNiveles) {
      velas.applyOptions({ autoscaleInfoProvider: escalaConNiveles(pack) });
      el.style.position = "relative";
      const arriba = document.createElement("div");
      arriba.className = "niveles-fuera arriba";
      const abajo = document.createElement("div");
      abajo.className = "niveles-fuera abajo";
      el.appendChild(arriba);
      el.appendChild(abajo);
      pack.chipsArriba = arriba;
      pack.chipsAbajo = abajo;
      chart.timeScale().subscribeVisibleLogicalRangeChange(function () {
        pintarChips(pack);
      });
      el.addEventListener("pointerup", function () {
        pintarChips(pack);
      });
    }
    return pack;
  }

  function precisionDe(dias, campo) {
    let px = 0;
    for (const dia of dias || []) {
      const v = campo === "btc" ? dia.btc : dia;
      const c = Math.abs(Number(v && v.c) || 0);
      if (c > px) px = c;
    }
    if (px >= 100) return { precision: 2, minMove: 0.01 };
    if (px >= 1) return { precision: 4, minMove: 0.0001 };
    if (px >= 0.01) return { precision: 6, minMove: 0.000001 };
    return { precision: 8, minMove: 0.00000001 };
  }

  function velasData(dias, campo) {
    const out = [];
    for (const dia of dias) {
      const v = campo === "btc" ? dia.btc : dia;
      if (!v || v.o == null) continue;
      out.push({
        time: tiempoDe(dia),
        open: Number(v.o),
        high: Number(v.h),
        low: Number(v.l),
        close: Number(v.c)
      });
    }
    return out;
  }

  function volumenData(dias, campo) {
    const out = [];
    for (const dia of dias) {
      const v = campo === "btc" ? dia.btc : dia;
      if (!v) continue;
      const vol = v.v != null ? Number(v.v) : (v.volumen != null ? Number(v.volumen) : 0);
      const sube = Number(v.c) >= Number(v.o);
      out.push({
        time: tiempoDe(dia),
        value: vol,
        color: sube ? "rgba(14,203,129,0.35)" : "rgba(246,70,93,0.35)"
      });
    }
    return out;
  }

  function precioGatillo(h) {
    if (h == null) return null;
    if (h.precio != null && Number(h.precio) > 0) return Number(h.precio);
    return null;
  }

  function ladoDe(h) {
    const lado = String((h && h.lado) || "").toUpperCase();
    if (lado === "SHORT" || lado === "S") return "S";
    if (lado === "LONG" || lado === "L") return "L";
    return "";
  }

  function tipoMarca(h) {
    const quien = String(h.quien || "").toLowerCase();
    const que = String(h.que || "").toLowerCase();
    const fase = String(h.fase || "").toLowerCase();
    // La Oz se prende cuando la caza compra: el hecho dice «toma» o «compra».
    if (que === "toma" || que === "compra") return "oz";
    // Vacío solo cuando nace tras el cierre de sangre. La campana es otra marca.
    if ((que === "vacio" || que === "vacío") && quien === "caza") {
      if (fase === "nace") return "vacio";
      if (fase === "campana" || fase === "arma" || !fase) return "campana";
    }
    // Toque del nivel Red → marca «Red». El llenado al regresar es Oz (mismo 0,2 %).
    if (que === "red_arma") return "red_tocada";
    // Red mental: peldaño 0,1 % desde el Cero absoluto.
    if (que === "red_mental") return "red_mental";
    // Sangre que cierra el lote = «Sangre» (nunca «Cobro» en la gráfica).
    if (que === "sangre" && (h.cierra === true || fase === "cierra")) return "sangre_cierra";
    if (que === "sangre" && (fase === "arma" || h.cierra === false)) return "sangre_tocada";
    // Engorde tras Red: en la gráfica es Oz (no otra «Red»).
    if (que === "red" || (quien === "caza" && que === "red")) return "oz";
    if (quien === "iron" || que === "toque" || que === "mega" || que === "tramo") return "iron";
    if (que === "vaciado" || quien === "aire") return "vaciado";
    if (que === "suelta" || quien === "beru" || quien === "reloj") return "suelta";
    if (que === "hacha" || quien === "fantasma") return "hacha";
    return null;
  }

  function precioOzRespaldo(dia) {
    const caza = (dia && dia.foto && dia.foto.caza) || {};
    const compra = Number(caza.compra);
    if (compra > 0) return compra;
    const cierre = Number(dia && dia.c);
    return cierre > 0 ? cierre : null;
  }

  /* Vacío: solo el que nace tras el cobro. */
  function puntosVacio(dias) {
    return puntosPorTipo(dias, "vacio");
  }

  function puntosCampana(dias) {
    return puntosPorTipo(dias, "campana");
  }

  function puntosPorTipo(dias, tipoBuscado) {
    const puntos = [];
    for (const dia of dias || []) {
      const t = tiempoDe(dia);
      let elegido = null;
      let lado = "";
      let pasos = 0;
      let pasoPct = 0;
      for (const h of dia.hechos || []) {
        if (tipoMarca(h) !== tipoBuscado) continue;
        const px = precioGatillo(h);
        if (px != null) {
          elegido = px;
          lado = ladoDe(h);
          if (h.pasos != null && Number(h.pasos) > 0) pasos = Number(h.pasos);
          if (h.paso_pct != null && Number(h.paso_pct) > 0) pasoPct = Number(h.paso_pct);
          break;
        }
      }
      if (elegido != null) {
        const pt = { time: t, value: elegido, lado: lado };
        if (pasos > 0) pt.pasos = pasos;
        if (pasoPct > 0) pt.pasoPct = pasoPct;
        puntos.push(pt);
      }
    }
    return primeroPorTiempo(puntos);
  }

  /* Oz con lado L/S. Una sola por barra: la primera con precio. */
  function puntosOz(dias) {
    const puntos = [];
    for (const dia of dias || []) {
      const t = tiempoDe(dia);
      let elegido = null;
      let lado = "";
      let vio = false;
      for (const h of dia.hechos || []) {
        if (tipoMarca(h) !== "oz") continue;
        vio = true;
        const px = precioGatillo(h);
        if (px != null) {
          elegido = px;
          lado = ladoDe(h);
          break;
        }
      }
      if (!vio) continue;
      if (elegido == null) {
        elegido = precioOzRespaldo(dia);
        const caza = (dia && dia.foto && dia.foto.caza) || {};
        if (!lado) lado = ladoDe(caza);
      }
      if (elegido != null) puntos.push({ time: t, value: elegido, lado: lado });
    }
    return primeroPorTiempo(puntos);
  }

  function esperaCampanas(caza) {
    if (!caza) return false;
    if (caza.espera_campanas) return true;
    if (caza.lleno || caza.armado) return false;
    const abajo = Number(caza.campana_abajo || caza.campana || 0);
    const arriba = Number(caza.campana_arriba || 0);
    return abajo > 0 && arriba > 0;
  }

  function tituloCampana(lado) {
    const letra = String(lado || "").toUpperCase();
    if (letra === "SHORT" || letra === "S") return "Campana S";
    if (letra === "LONG" || letra === "L") return "Campana L";
    return "Campana";
  }

  /* Mientras espera campanas: línea del vacío + las dos orejas (L abajo / S arriba). */
  function nivelesCazaEspera(caza) {
    const lista = [];
    if (!caza) return lista;
    if (esperaCampanas(caza)) {
      const vacioPx = Number(caza.vacio_px || 0);
      const abajo = Number(caza.campana_abajo || 0);
      const arriba = Number(caza.campana_arriba || 0);
      if (vacioPx > 0) lista.push({ id: "vacio", titulo: "Vacío", precio: vacioPx, color: COLORES.vacio });
      if (abajo > 0) lista.push({ id: "campana_abajo", titulo: "Campana L", precio: abajo, color: COLORES.campana });
      if (arriba > 0) lista.push({ id: "campana_arriba", titulo: "Campana S", precio: arriba, color: COLORES.campana });
      return lista;
    }
    if (caza.armado && !caza.lleno && String(caza.origen || "") === "vacio") {
      const lado = String(caza.lado || "").toUpperCase();
      const campana = lado === "SHORT"
        ? Number(caza.campana_arriba || 0)
        : Number(caza.campana_abajo || caza.campana || 0);
      if (campana > 0) {
        lista.push({ id: "campana", titulo: tituloCampana(lado), precio: campana, color: COLORES.campana });
      }
    }
    return lista;
  }

  /* Mientras rastrea (armado sin llenar): el mínimo o máximo que sigue la Oz. */
  function nivelExtremo(caza) {
    if (!caza || !caza.armado || caza.lleno) return null;
    const px = Number(caza.extremo);
    if (!(px > 0)) return null;
    const lado = String(caza.lado || "").toUpperCase();
    const titulo = lado === "SHORT" ? "Extremo máx" : "Extremo mín";
    return { id: "extremo", titulo: titulo, precio: px, color: COLORES.extremo };
  }

  function recolectarMarcas(dias) {
    const porTipo = {
      red: [],
      iron: [],
      vaciado: [],
      suelta: [],
      hacha: []
    };
    for (const dia of dias) {
      const t = tiempoDe(dia);
      for (const h of dia.hechos || []) {
        const tipo = tipoMarca(h);
        const px = precioGatillo(h);
        if (!tipo || px == null || !porTipo[tipo]) continue;
        porTipo[tipo].push({ time: t, value: px });
      }
    }
    return porTipo;
  }

  /* Lado de campana: del hecho, o por cuál oreja tocaba el precio. */
  function ladoCampanaDe(h, dia) {
    const letra = ladoDe(h);
    if (letra) return letra;
    const px = precioGatillo(h);
    const caza = (dia && dia.foto && dia.foto.caza) || {};
    const abajo = Number(caza.campana_abajo || 0);
    const arriba = Number(caza.campana_arriba || 0);
    if (px != null && abajo > 0 && Math.abs(px - abajo) <= Math.abs(px - (arriba || px)) + 1e-9) return "L";
    if (px != null && arriba > 0) return "S";
    return "";
  }

  function ordenarTiempos(lista) {
    return lista.sort(function (a, b) {
      return a.time < b.time ? -1 : a.time > b.time ? 1 : 0;
    });
  }

  function unicosPorTiempo(puntos) {
    const vistos = new Map();
    for (const p of puntos) vistos.set(p.time, p);
    return ordenarTiempos(Array.from(vistos.values()));
  }

  function primeroPorTiempo(puntos) {
    const vistos = new Map();
    for (const p of puntos) {
      if (!vistos.has(p.time)) vistos.set(p.time, p);
    }
    return ordenarTiempos(Array.from(vistos.values()));
  }

  /* Margen derecho: solo el mapa vivo de la caza (no repite lo que ya dice la marca). */
  function nivelesDeDia(dia, dias) {
    const f = (dia && dia.foto) || {};
    const lista = [];
    const caza = f.caza;
    // Cero absoluto: metro 0,1 % de Red/Sangre (cambia solo con cobro de sangre).
    if (caza) {
      const cero = Number(caza.cero_abs || 0);
      if (cero > 0) {
        lista.push({ id: "cero", titulo: "Cero", precio: cero, color: COLORES.cero });
      }
    }
    for (const n of nivelesCazaEspera(caza)) lista.push(n);
    const ext = nivelExtremo(caza);
    if (ext) lista.push(ext);
    if (caza && caza.armado && caza.oz != null && Number(caza.oz) > 0) {
      const letra = ladoDe(caza);
      lista.push({
        id: "oz",
        titulo: letra ? ("Oz " + letra) : "Oz",
        precio: Number(caza.oz),
        color: COLORES.oz
      });
    }
    if (caza && caza.red != null && Number(caza.red) > 0) {
      lista.push({ id: "red", titulo: "Red", precio: Number(caza.red), color: COLORES.red });
    }
    // Siguiente peldaño 0,1 % desde Cero (solo mientras hay una Oz armada).
    if (caza && caza.armado && caza.red_mental_sig != null && Number(caza.red_mental_sig) > 0) {
      lista.push({
        id: "red_mental",
        titulo: "Red 0,1",
        precio: Number(caza.red_mental_sig),
        color: COLORES.red_mental
      });
    }
    if (caza && caza.sangre_px != null && Number(caza.sangre_px) > 0) {
      lista.push({ id: "sangre", titulo: "Sangre", precio: Number(caza.sangre_px), color: COLORES.sangre });
    }
    const fant = f.fantasma || {};
    if (fant.corte != null) lista.push({ id: "hacha", titulo: "Hacha", precio: Number(fant.corte), color: COLORES.hacha });
    let borde = f.margen && f.margen.borde != null ? Number(f.margen.borde) : null;
    if (borde == null) {
      for (const h of dia.hechos || []) {
        if (String(h.que || "") === "vaciado" && h.precio != null) {
          borde = Number(h.precio);
          break;
        }
      }
    }
    if (borde != null && borde > 0) {
      lista.push({ id: "borde", titulo: "Borde", precio: borde, color: COLORES.borde });
    }
    return lista.filter(function (n) { return n.precio > 0 && Number.isFinite(n.precio); });
  }

  function limpiarLineas(pack) {
    for (const linea of pack.lineas || []) {
      try {
        pack.velas.removePriceLine(linea);
      } catch (e) { /* ya no está */ }
    }
    pack.lineas = [];
  }

  function pintarNiveles(pack, dia) {
    limpiarLineas(pack);
    pack.niveles = nivelesDeDia(dia, pack.dias);
    for (const n of pack.niveles) {
      const linea = pack.velas.createPriceLine({
        price: n.precio,
        color: n.color,
        lineWidth: 1,
        lineStyle: 2,
        axisLabelVisible: true,
        title: n.titulo
      });
      pack.lineas.push(linea);
    }
  }

  function llenarChips(caja, lista, flecha) {
    if (!caja) return;
    caja.replaceChildren();
    for (const n of lista) {
      const chip = document.createElement("span");
      chip.className = "chip-nivel";
      chip.style.background = n.color;
      chip.textContent = flecha + " " + n.titulo + " " + coma(n.precio);
      caja.appendChild(chip);
    }
  }

  function rangoVisible(pack) {
    const datos = pack.datos || [];
    if (!datos.length) return null;
    const rango = pack.chart.timeScale().getVisibleLogicalRange();
    let desde = 0;
    let hasta = datos.length - 1;
    if (rango) {
      desde = Math.max(0, Math.floor(rango.from));
      hasta = Math.min(datos.length - 1, Math.ceil(rango.to));
    }
    let min = Infinity;
    let max = -Infinity;
    for (let i = desde; i <= hasta; i += 1) {
      const b = datos[i];
      if (!b) continue;
      if (b.low < min) min = b.low;
      if (b.high > max) max = b.high;
    }
    if (!Number.isFinite(min) || !Number.isFinite(max)) return null;
    const pad = (max - min) * 0.1 || Math.abs(max) * 0.02 || 0.01;
    return { min: min - pad, max: max + pad };
  }

  function pintarChips(pack) {
    if (!pack || !pack.chipsArriba) return;
    if (incluirNiveles) {
      llenarChips(pack.chipsArriba, [], "▲");
      llenarChips(pack.chipsAbajo, [], "▼");
      return;
    }
    const caja = rangoVisible(pack);
    const arriba = [];
    const abajo = [];
    if (caja) {
      for (const n of pack.niveles || []) {
        if (n.precio > caja.max) arriba.push(n);
        else if (n.precio < caja.min) abajo.push(n);
      }
    }
    llenarChips(pack.chipsArriba, arriba, "▲");
    llenarChips(pack.chipsAbajo, abajo, "▼");
  }

  /* Marcas con nombre en la vela (historia). Título de serie vacío: no ensucia el margen. */
  const MARCAS_CON_TEXTO = {
    oz: true,
    vacio: true,
    campana: true,
    red_tocada: true,
    red_mental: true,
    sangre_tocada: true,
    sangre_cierra: true
  };

  function asegurarMarcas(pack, tipos) {
    const tv = LWC();
    for (const tipo of Object.keys(tipos)) {
      if (pack.marcas[tipo]) continue;
      const color = COLORES[tipo] || "#fff";
      const conTexto = !!MARCAS_CON_TEXTO[tipo];
      pack.marcas[tipo] = pack.chart.addLineSeries({
        color: color,
        lineVisible: false,
        lastValueVisible: false,
        priceLineVisible: false,
        crosshairMarkerVisible: false,
        pointMarkersVisible: !conTexto,
        pointMarkersRadius: 4,
        autoscaleInfoProvider: function () { return null; },
        title: ""
      });
      if (tv && tv.LineStyle) {
        pack.marcas[tipo].applyOptions({ lineStyle: tv.LineStyle.Solid });
      }
    }
  }

  /* Solo el nombre en la vela (sin precio: el número vive en la ficha / líneas). */
  function textoMarca(tipo, p) {
    const letra = p && (p.lado === "S" || p.lado === "L") ? p.lado : "";
    if (tipo === "oz") return letra ? ("Oz " + letra) : "Oz";
    if (tipo === "vacio") return "Vacío";
    if (tipo === "campana") return letra ? ("Campana " + letra) : "Campana";
    if (tipo === "red_tocada") return "Red";
    if (tipo === "red_mental") {
      const pasos = (p && Number(p.pasos) > 0) ? Number(p.pasos) : 1;
      const pct = (p && Number(p.pasoPct) > 0) ? Number(p.pasoPct) : 0.1;
      const total = Math.round(pasos * pct * 100) / 100;
      return total.toFixed(1).replace(".", ",");
    }
    if (tipo === "sangre_tocada") return "Sangre tocada";
    if (tipo === "sangre_cierra") return letra ? ("Oz " + letra + " · Sangre") : "Oz · Sangre";
    return tipo;
  }

  function markersDeTipo(puntos, tipo) {
    return puntos.map(function (p) {
      const short = p.lado === "S";
      let position = "aboveBar";
      let shape = "circle";
      if (tipo === "oz") {
        position = short ? "belowBar" : "aboveBar";
      } else if (tipo === "red_tocada") {
        position = short ? "aboveBar" : "belowBar";
        shape = short ? "arrowDown" : "arrowUp";
      } else if (tipo === "red_mental") {
        // Icono chico: peldaño 0,1 % desde Cero.
        position = short ? "aboveBar" : "belowBar";
        shape = "circle";
      } else if (tipo === "sangre_tocada") {
        position = short ? "belowBar" : "aboveBar";
        shape = short ? "arrowUp" : "arrowDown";
      } else if (tipo === "sangre_cierra") {
        position = short ? "belowBar" : "aboveBar";
        shape = "circle";
      } else if (tipo === "campana") {
        position = short ? "belowBar" : "aboveBar";
      } else if (tipo === "vacio") {
        position = "aboveBar";
      }
      const size = tipo === "red_mental" ? 1 : 2;
      return {
        time: p.time,
        position: position,
        color: COLORES[tipo] || "#fff",
        shape: shape,
        size: size,
        text: textoMarca(tipo, p)
      };
    });
  }

  function puntosCampanaConLado(dias) {
    const puntos = [];
    for (const dia of dias || []) {
      const t = tiempoDe(dia);
      let elegido = null;
      let lado = "";
      for (const h of dia.hechos || []) {
        if (tipoMarca(h) !== "campana") continue;
        const px = precioGatillo(h);
        if (px != null) {
          elegido = px;
          lado = ladoCampanaDe(h, dia);
          break;
        }
      }
      if (elegido != null) puntos.push({ time: t, value: elegido, lado: lado });
    }
    return primeroPorTiempo(puntos);
  }

  function pintarMarcas(pack, dias) {
    const porTipo = recolectarMarcas(dias);
    porTipo.oz = puntosOz(dias);
    porTipo.vacio = puntosVacio(dias);
    porTipo.campana = puntosCampanaConLado(dias);
    porTipo.red_tocada = puntosPorTipo(dias, "red_tocada");
    porTipo.red_mental = puntosPorTipo(dias, "red_mental");
    porTipo.sangre_tocada = puntosPorTipo(dias, "sangre_tocada");
    porTipo.sangre_cierra = puntosPorTipo(dias, "sangre_cierra");
    asegurarMarcas(pack, porTipo);
    for (const tipo of Object.keys(porTipo)) {
      const serie = pack.marcas[tipo];
      if (!serie) continue;
      const conTexto = !!MARCAS_CON_TEXTO[tipo];
      const datos = conTexto ? porTipo[tipo] : unicosPorTiempo(porTipo[tipo]);
      serie.setData(datos);
      if (conTexto && typeof serie.setMarkers === "function") {
        serie.setMarkers(markersDeTipo(datos, tipo));
      }
    }
  }

  function markersBarra(dias) {
    const markers = [];
    const letraDe = { red: "Red", iron: "I", vaciado: "V", suelta: "B", hacha: "H" };
    for (const dia of dias) {
      const t = tiempoDe(dia);
      const juntos = (dia.n || 1) > 1;
      const vistos = new Set();
      for (const h of dia.hechos || []) {
        const tipo = tipoMarca(h);
        const px = precioGatillo(h);
        // Historia con texto propio (Oz, Vacío, Campana, Red/Sangre tocada, Sangre) va aparte.
        if (!tipo || MARCAS_CON_TEXTO[tipo] || px == null) continue;
        if (juntos) {
          if (vistos.has(tipo)) continue;
          vistos.add(tipo);
        }
        const letra = letraDe[tipo] || "·";
        const lado = ladoDe(h);
        let abajo = tipo === "red";
        if (lado === "S" && tipo === "red") abajo = false;
        markers.push({
          time: t,
          position: abajo ? "belowBar" : "aboveBar",
          color: COLORES[tipo] || "#fff",
          shape: abajo ? "arrowUp" : "circle",
          text: letra
        });
      }
    }
    markers.sort(function (a, b) { return a.time < b.time ? -1 : a.time > b.time ? 1 : 0; });
    return markers;
  }

  function ponerDatos(pack, dias, campo, conMarcas) {
    const data = velasData(dias, campo);
    pack.datos = data;
    pack.dias = dias || [];
    const fmt = precisionDe(dias, campo);
    pack.velas.applyOptions({ priceFormat: { type: "price", precision: fmt.precision, minMove: fmt.minMove } });
    pack.velas.setData(data);
    pack.volumen.setData(volumenData(dias, campo));
    if (conMarcas) {
      pintarMarcas(pack, dias);
      pack.marcasBarra = markersBarra(dias);
      if (typeof pack.velas.setMarkers === "function") {
        pack.velas.setMarkers(pack.marcasBarra);
      }
    }
  }

  function refrescarEscala(pack) {
    if (!pack || !pack.datos) return;
    const rango = pack.chart.timeScale().getVisibleLogicalRange();
    pack.velas.setData(pack.datos);
    if (pack.marcasBarra && typeof pack.velas.setMarkers === "function") {
      pack.velas.setMarkers(pack.marcasBarra);
    }
    if (rango) pack.chart.timeScale().setVisibleLogicalRange(rango);
    requestAnimationFrame(function () { pintarChips(pack); });
  }

  function desplazarA(pack, indice) {
    const ts = pack.chart.timeScale();
    const rango = ts.getVisibleLogicalRange();
    if (!rango) {
      ts.setVisibleLogicalRange({ from: indice - 40, to: indice + 12 });
      return;
    }
    if (indice >= rango.from && indice <= rango.to) return;
    const span = Math.min(Math.max(30, rango.to - rango.from), 160);
    const from = Math.max(-1, indice - span * 0.35);
    ts.setVisibleLogicalRange({ from: from, to: from + span });
  }

  function ponerCruz(pack, dia) {
    const t = tiempoDe(dia);
    const precio = Number(dia.c);
    if (!Number.isFinite(precio)) return;
    callarCruz = true;
    try {
      pack.chart.setCrosshairPosition(precio, t, pack.velas);
    } catch (e) { /* la vela todavía no está */ }
    callarCruz = false;
  }

  function enfocarPack(pack, dia, indice, desplazar) {
    if (!pack || !dia) return;
    pintarNiveles(pack, dia);
    requestAnimationFrame(function () {
      pintarChips(pack);
      if (desplazar) {
        desplazarA(pack, indice);
        ponerCruz(pack, dia);
      }
    });
  }

  function montar(opts) {
    const tv = LWC();
    if (!tv) {
      console.error("LightweightCharts no cargó (vendor offline).");
      return null;
    }
    destruir();
    const elLtc = opts.elLtc;
    const elBtc = opts.elBtc;
    const altoLtc = opts.altoLtc || 560;
    const altoBtc = opts.altoBtc || 280;
    elLtc.replaceChildren();
    if (elBtc) elBtc.replaceChildren();

    const ltc = crearChart(elLtc, altoLtc, true);
    estado.ltc = ltc;
    let btc = null;
    if (opts.conBtc && elBtc) {
      btc = crearChart(elBtc, altoBtc, false);
      estado.btc = btc;
    }

    const onPaso = typeof opts.onPaso === "function" ? opts.onPaso : null;
    if (onPaso) {
      ltc.chart.subscribeCrosshairMove(function (param) {
        if (callarCruz || !param || param.time == null) return;
        const dias = opts.diasRef();
        const mejor = indiceDeTiempo(dias, param.time);
        if (mejor >= 0) onPaso(mejor, param);
      });
    }
    const onClick = typeof opts.onClick === "function" ? opts.onClick : null;
    if (onClick) {
      ltc.chart.subscribeClick(function (param) {
        if (!param || param.time == null) {
          onClick(-1, param || {});
          return;
        }
        const dias = opts.diasRef();
        const mejor = indiceDeTiempo(dias, param.time);
        onClick(mejor, param);
      });
    }

    /* Medidor %: clic derecho punto A, otro clic derecho punto B. */
    let medidorA = null;
    let medidorLineas = [];
    const onMedidor = typeof opts.onMedidor === "function" ? opts.onMedidor : null;
    const COLOR_MEDIDOR = "#fb7185";
    function limpiarLineasMedidor() {
      for (const linea of medidorLineas) {
        try {
          ltc.velas.removePriceLine(linea);
        } catch (e) { /* ya no está */ }
      }
      medidorLineas = [];
    }
    function lineaMedidor(precio, titulo) {
      if (!(precio > 0) || !ltc.velas) return;
      const linea = ltc.velas.createPriceLine({
        price: precio,
        color: COLOR_MEDIDOR,
        lineWidth: 2,
        lineStyle: 0,
        axisLabelVisible: true,
        title: titulo || "",
      });
      medidorLineas.push(linea);
    }
    function precioEnPunto(ev) {
      const rect = elLtc.getBoundingClientRect();
      const y = ev.clientY - rect.top;
      const x = ev.clientX - rect.left;
      let precio = null;
      let tiempo = null;
      try {
        if (ltc.velas && typeof ltc.velas.coordinateToPrice === "function") {
          precio = ltc.velas.coordinateToPrice(y);
        }
      } catch (e) { /* sin escala aún */ }
      try {
        tiempo = ltc.chart.timeScale().coordinateToTime(x);
      } catch (e2) { /* sin tiempo */ }
      if (!(precio > 0) || !Number.isFinite(precio)) return null;
      return { precio: precio, time: tiempo, x: x, y: y };
    }
    if (elLtc._medidorCtx) {
      elLtc.removeEventListener("contextmenu", elLtc._medidorCtx);
    }
    elLtc._medidorCtx = function (ev) {
      ev.preventDefault();
      const punto = precioEnPunto(ev);
      if (!punto || !onMedidor) return;
      if (!medidorA) {
        limpiarLineasMedidor();
        medidorA = punto;
        lineaMedidor(punto.precio, "A");
        onMedidor({ fase: "a", a: medidorA, b: null, pct: null });
        return;
      }
      const a = medidorA;
      const b = punto;
      medidorA = null;
      lineaMedidor(b.precio, "B");
      const pct = ((b.precio - a.precio) / a.precio) * 100;
      onMedidor({ fase: "par", a: a, b: b, pct: pct });
    };
    elLtc.addEventListener("contextmenu", elLtc._medidorCtx);

    function resize() {
      if (estado.ltc) estado.ltc.chart.applyOptions({ width: elLtc.clientWidth });
      if (estado.btc && elBtc) estado.btc.chart.applyOptions({ width: elBtc.clientWidth });
      if (estado.ltc) pintarChips(estado.ltc);
    }
    global.addEventListener("resize", resize);

    return {
      poner(dias, conBtc) {
        const lista = dias || [];
        ponerDatos(ltc, lista, "ltc", true);
        if (btc && conBtc) ponerDatos(btc, lista, "btc", false);
        ltc.chart.timeScale().fitContent();
        if (btc && conBtc) btc.chart.timeScale().fitContent();
        if (lista.length) enfocarPack(ltc, lista[lista.length - 1], lista.length - 1, false);
      },
      enfocar(dia, indice, desplazar) {
        enfocarPack(ltc, dia, indice, !!desplazar);
      },
      incluirNiveles(on) {
        incluirNiveles = !!on;
        refrescarEscala(ltc);
      },
      actualizar(dias, hasta, conBtc) {
        const lim = Math.max(0, Math.min(hasta, dias.length - 1));
        this.poner(dias.slice(0, lim + 1), conBtc);
      },
      limpiarMedidor() {
        medidorA = null;
        limpiarLineasMedidor();
      },
      grafica() {
        return ltc.chart;
      },
      serie() {
        return ltc.velas;
      },
      destruir: destruir,
      resize: resize
    };
  }

  global.GraficaRacha = {
    montar: montar,
    destruir: destruir,
    tiempoDe: tiempoDe,
    coma: coma,
    COLORES: COLORES,
    tipoMarca: tipoMarca,
    nivelesDeDia: nivelesDeDia,
    puntosOz: puntosOz,
    puntosVacio: puntosVacio,
    markersBarra: markersBarra
  };
})(window);
