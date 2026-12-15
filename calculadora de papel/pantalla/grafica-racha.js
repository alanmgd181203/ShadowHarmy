/* Gráfica de la racha estilo exchange (Lightweight Charts v4.2.3, offline).
   No toca Caza / diales: solo dibuja lo que ya viene en el dibujo. */
(function (global) {
  "use strict";

  const FONDO = "#0b0e11";
  const TEXTO = "#d1d4dc";
  const REJILLA = "#1e222d";
  const SUBE = "#0ecb81";
  const BAJA = "#f6465d";
  const COLORES = {
    oz: "#f0b90b",
    red: "#0ecb81",
    sangre: "#fb7185",
    hacha: "#c084fc",
    borde: "#f6465d",
    compra: "#f0b90b",
    toma: "#0ecb81",
    iron: "#60a5fa",
    vaciado: "#f6465d",
    suelta: "#a78bfa"
  };

  let estado = {
    ltc: null,
    btc: null,
    sync: false
  };

  function LWC() {
    return global.LightweightCharts;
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
    if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
    return String(Number(n)).replace(".", ",");
  }

  function destruir() {
    if (estado.ltc && estado.ltc.chart) {
      estado.ltc.chart.remove();
    }
    if (estado.btc && estado.btc.chart) {
      estado.btc.chart.remove();
    }
    estado.ltc = null;
    estado.btc = null;
  }

  function crearChart(el, alto) {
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
        rightOffset: 4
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
      priceLineStyle: 2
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
    return { chart, velas, volumen, lineas: [], marcas: {} };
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

  function tipoMarca(h) {
    const quien = String(h.quien || "").toLowerCase();
    const que = String(h.que || "").toLowerCase();
    if (que === "compra" || (quien === "caza" && que === "compra")) return "compra";
    if (que === "sangre" && (h.cierra === true || h.fase === "cierra")) return "sangre";
    if (que === "red" || (quien === "caza" && que === "red")) return "red";
    if (que === "toma" || (quien === "caza" && que === "toma")) return "toma";
    if (quien === "iron" || que === "toque" || que === "mega") return "iron";
    if (que === "vaciado" || quien === "aire") return "vaciado";
    if (que === "suelta" || quien === "beru") return "suelta";
    if (que === "hacha" || quien === "fantasma") return "hacha";
    return null;
  }

  function recolectarMarcas(dias) {
    const porTipo = { compra: [], toma: [], red: [], sangre: [], iron: [], vaciado: [], suelta: [], hacha: [] };
    for (const dia of dias) {
      const t = tiempoDe(dia);
      const hechos = dia.hechos || [];
      for (const h of hechos) {
        const tipo = tipoMarca(h);
        const px = precioGatillo(h);
        if (!tipo || px == null || !porTipo[tipo]) continue;
        porTipo[tipo].push({ time: t, value: px });
      }
      // Marcas viejas sin precio: no inventar OHLC (regla del punto 4).
    }
    return porTipo;
  }

  function nivelesDeDia(dia) {
    const f = (dia && dia.foto) || {};
    const lista = [];
    const caza = f.caza;
    if (caza && caza.oz != null) lista.push({ id: "oz", titulo: "Oz", precio: Number(caza.oz), color: COLORES.oz });
    if (caza && caza.red != null) lista.push({ id: "red", titulo: "Roja", precio: Number(caza.red), color: COLORES.red });
    if (caza && caza.sangre_px != null) lista.push({ id: "sangre", titulo: "Sangre", precio: Number(caza.sangre_px), color: COLORES.sangre });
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
    return lista.filter((n) => n.precio > 0 && Number.isFinite(n.precio));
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
    for (const n of nivelesDeDia(dia)) {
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

  function asegurarMarcas(pack, tipos) {
    const tv = LWC();
    for (const tipo of Object.keys(tipos)) {
      if (pack.marcas[tipo]) continue;
      const color = COLORES[tipo] || "#fff";
      pack.marcas[tipo] = pack.chart.addLineSeries({
        color,
        lineWidth: 1,
        lineStyle: tv.LineStyle.SparseDotted,
        lastValueVisible: false,
        priceLineVisible: false,
        crosshairMarkerVisible: true,
        crosshairMarkerRadius: 5,
        crosshairMarkerBorderColor: FONDO,
        crosshairMarkerBackgroundColor: color,
        title: tipo
      });
    }
  }

  function pintarMarcas(pack, dias) {
    const porTipo = recolectarMarcas(dias);
    asegurarMarcas(pack, porTipo);
    for (const tipo of Object.keys(porTipo)) {
      const serie = pack.marcas[tipo];
      if (!serie) continue;
      const puntos = porTipo[tipo];
      // Un solo punto no se ve bien: duplicamos el tiempo lógico no se puede.
      // Con 1+ puntos la línea une gatillos del mismo tipo a su precio exacto.
      serie.setData(puntos);
    }
  }

  function markersBarra(dias) {
    const markers = [];
    for (const dia of dias) {
      const t = tiempoDe(dia);
      for (const h of dia.hechos || []) {
        const tipo = tipoMarca(h);
        const px = precioGatillo(h);
        if (!tipo || px == null) continue;
        const letra = ({ compra: "C", toma: "O", red: "R", sangre: "S", iron: "I", vaciado: "V", suelta: "B", hacha: "H" })[tipo] || "·";
        const compra = tipo === "compra" || tipo === "toma" || tipo === "red";
        const cierra = tipo === "sangre" || tipo === "vaciado";
        markers.push({
          time: t,
          position: compra ? "belowBar" : "aboveBar",
          color: COLORES[tipo] || "#fff",
          shape: cierra ? "arrowDown" : (compra ? "arrowUp" : "circle"),
          text: letra + " " + coma(px)
        });
      }
    }
    markers.sort((a, b) => (a.time < b.time ? -1 : a.time > b.time ? 1 : 0));
    return markers;
  }

  function rellenar(pack, dias, campo, conMarcas, encajar) {
    const data = velasData(dias, campo);
    pack.velas.setData(data);
    pack.volumen.setData(volumenData(dias, campo));
    if (conMarcas) {
      pintarMarcas(pack, dias);
      if (typeof pack.velas.setMarkers === "function") {
        pack.velas.setMarkers(markersBarra(dias));
      }
      if (dias.length) pintarNiveles(pack, dias[dias.length - 1]);
    }
    if (encajar) pack.chart.timeScale().fitContent();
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
    const altoLtc = opts.altoLtc || 380;
    const altoBtc = opts.altoBtc || 240;
    elLtc.replaceChildren();
    if (elBtc) elBtc.replaceChildren();

    const ltc = crearChart(elLtc, altoLtc);
    estado.ltc = ltc;
    let btc = null;
    if (opts.conBtc && elBtc) {
      btc = crearChart(elBtc, altoBtc);
      estado.btc = btc;
    }

    const onPaso = typeof opts.onPaso === "function" ? opts.onPaso : null;
    if (onPaso) {
      ltc.chart.subscribeCrosshairMove((param) => {
        if (!param || !param.time || estado.sync) return;
        const dias = opts.diasRef();
        const t = param.time;
        let mejor = -1;
        for (let i = 0; i < dias.length; i += 1) {
          if (tiempoDe(dias[i]) === t) {
            mejor = i;
            break;
          }
        }
        if (mejor >= 0) onPaso(mejor, param);
      });
    }

    function resize() {
      if (estado.ltc) estado.ltc.chart.applyOptions({ width: elLtc.clientWidth });
      if (estado.btc && elBtc) estado.btc.chart.applyOptions({ width: elBtc.clientWidth });
    }
    global.addEventListener("resize", resize);

    let yaEncajo = false;
    return {
      actualizar(dias, hasta, conBtc) {
        const lim = Math.max(0, Math.min(hasta, dias.length - 1));
        const slice = dias.slice(0, lim + 1);
        const encajar = !yaEncajo;
        rellenar(ltc, slice, "ltc", true, encajar);
        if (btc && conBtc) {
          rellenar(btc, slice, "btc", false, encajar);
        }
        yaEncajo = true;
      },
      enfocar(dia) {
        if (ltc && dia) pintarNiveles(ltc, dia);
      },
      destruir,
      resize
    };
  }

  global.GraficaRacha = { montar, destruir, tiempoDe, coma, COLORES };
})(window);
