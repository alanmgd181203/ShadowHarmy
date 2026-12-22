/* Ficha de la vela, tomada de la calculadora de papel. */
function coma(n, dec = 3) {
  if (n === null || n === undefined || n === "" || Number.isNaN(Number(n))) return "—";
  const v = Number(n);
  if (dec <= 0) return String(Math.round(v));
  return v.toFixed(dec).replace(/\.?0+$/, "").replace(".", ",");
}
    function decirRed(texto) {
      return String(texto)
        .replaceAll("Rojas", "Red")
        .replaceAll("rojas", "Red")
        .replaceAll("Roja", "Red")
        .replaceAll("roja", "Red");
    }

    function mordidaSala(inicio, incremento, tope, indice) {
      if (indice < 1) return 0;
      return Math.min(Number(tope), Number(inicio) + Number(incremento) * (indice - 1));
    }

    function pctTxt(v) {
      const n = Number(v);
      if (!Number.isFinite(n)) return "";
      const s = n >= 0 ? "+" : "";
      return s + n.toFixed(1).replace(".", ",") + " %";
    }

    function estimarMasaPuesta(lista, indice, caza, inicio, inc, tope, hechas) {
      if (!caza.lleno) return 0;
      if (Array.isArray(lista) && Number.isInteger(indice)) {
        for (let i = indice - 1; i >= 0; i -= 1) {
          const c = lista[i] && lista[i].foto && lista[i].foto.caza;
          if (!c) continue;
          if (!c.lleno) return 0;
          if (!c.armado && Number(c.masa) > 0) return Number(c.masa);
        }
      }
      if (inicio > 0 && hechas >= 1) {
        let s = 0;
        for (let k = 1; k <= hechas; k += 1) s += mordidaSala(inicio, inc, tope, k);
        return s;
      }
      return 0;
    }

    function textoMordidas(inicio, inc, tope, pDesde, pHasta, total) {
      if (!(inicio > 0)) return "";
      const cant = Math.max(1, pHasta - pDesde + 1);
      if (cant <= 8) {
        const partes = [];
        for (let i = pDesde; i <= pHasta; i += 1) {
          partes.push(coma(mordidaSala(inicio, inc, tope, i)));
        }
        return partes.join(" + ") + " = " + coma(total) + " $";
      }
      return coma(mordidaSala(inicio, inc, tope, pDesde))
        + " + … + " + coma(mordidaSala(inicio, inc, tope, pHasta))
        + " (" + cant + " peldaños = " + coma(total) + " $)";
    }

    function pctDesde(fraccion, respaldo) {
      const v = (fraccion != null && Number.isFinite(Number(fraccion)) && Number(fraccion) > 0)
        ? Number(fraccion) * 100
        : respaldo;
      return String(Math.round(v * 100) / 100).replace(".", ",") + " %";
    }

    function letraLado(valor) {
      const s = String(valor || "").toUpperCase();
      if (s === "SHORT" || s === "S") return "S";
      if (s === "LONG" || s === "L") return "L";
      return "";
    }

    function armarFilasFicha(dia, prevDia, lista, indice) {
      const hechos = (dia && Array.isArray(dia.hechos)) ? dia.hechos : [];
      const caza = (dia.foto && dia.foto.caza) || {};
      if (!hechos.length && !Object.keys(caza).length) return [];
      const prevCaza = (prevDia && prevDia.foto && prevDia.foto.caza) || null;
      const ladoFoto = letraLado(caza.lado);
      const shortFoto = ladoFoto === "S";
      const vacioPct = 1.2;
      const ozGapPct = 0.2;
      const redPct = Number.isFinite(Number(caza.red_gap_pct)) && Number(caza.red_gap_pct) > 0
        ? Number(caza.red_gap_pct)
        : 0.7;
      const sangrePct = Number.isFinite(Number(caza.sangre_pct)) && Number(caza.sangre_pct) > 0
        ? Number(caza.sangre_pct)
        : 1.2;
      const inicio = Number(caza.engorde_inicio) || 0;
      const inc = Number(caza.engorde_incremento) || 0;
      const tope = Number(caza.engorde_tope) || 0;
      const peldañoSig = Number(caza.peldaño) || 0;
      const hechas = Math.max(0, peldañoSig - 1);
      const mentalN = Number(caza.red_mental_n) || 0;
      const mentalSig = Number(caza.red_mental_sig) > 0 ? Number(caza.red_mental_sig) : null;

      const filas = [];
      const seccion = (texto, primera) => {
        filas.push({ tipo: "seccion", texto: String(texto || ""), primera: Boolean(primera) });
      };
      const fila = (etiqueta, valor, nota) => {
        if (valor == null || valor === "") return;
        filas.push({
          tipo: "fila",
          etiqueta: String(etiqueta || ""),
          valor: String(valor),
          nota: nota ? String(nota) : "",
        });
      };
      const notaSola = (texto) => {
        if (texto) filas.push({ tipo: "extra", texto: String(texto) });
      };
      const sep = () => {
        filas.push({ tipo: "sep" });
      };

      const prevMasa = (prevCaza && Number(prevCaza.masa) > 0) ? Number(prevCaza.masa) : null;
      const masaActual = Number(caza.masa) > 0 ? Number(caza.masa) : 0;
      const origenSangre = String(caza.origen || "").toLowerCase() === "sangre";
      const esRastroSangre = Boolean(caza.armado && caza.lleno && !(Number(caza.sangre_px) > 0) && !origenSangre);
      let engordeMostrado = false;

      // 1) Qué pasó en esta vela, en orden exacto de activación
      seccion("Qué pasó", true);
      let eventosPintados = 0;
      for (const h of hechos) {
        if (eventosPintados > 0) sep();
        eventosPintados += 1;

        const quien = String(h.quien || "").toLowerCase();
        const que = String(h.que || "").toLowerCase();
        const fase = String(h.fase || "").toLowerCase();
        const letH = letraLado(h.lado) || ladoFoto;
        const esShort = letH === "S";

        if (quien === "caza") {
          if ((que === "vacio" || que === "vacío") && fase === "nace") {
            fila("Nuevo Vacío", h.precio != null ? coma(h.precio) : "—", "Cero reiniciado");
          } else if (que === "vacio" || que === "vacío") {
            const signo = esShort ? "+" : "−";
            fila(
              "Campana" + (letH ? " " + letH : ""),
              h.precio != null ? coma(h.precio) : "—",
              signo + String(vacioPct).replace(".", ",") + " % desde Cero"
            );
          } else if (que === "red_mental") {
            const pel = h.peldaño != null ? Number(h.peldaño) : (mentalN || null);
            const pasosM = (h.pasos != null && Number(h.pasos) > 0) ? Number(h.pasos) : 1;
            const pasoPctM = (h.paso_pct != null && Number(h.paso_pct) > 0) ? Number(h.paso_pct) : 0.1;
            const saltoTxt = (Math.round(pasosM * pasoPctM * 100) / 100).toFixed(1).replace(".", ",");
            const pDesdeM = (h.peldaño_desde != null && Number(h.peldaño_desde) > 0)
              ? Number(h.peldaño_desde)
              : (pel != null ? Math.max(1, pel - pasosM + 1) : null);
            const notaPel = (pasosM > 1 && pel != null && pDesdeM != null)
              ? "peldaños " + pDesdeM + "…" + pel + " desde Cero"
              : "peldaño " + (pel != null ? pel : "—") + " desde Cero";
            fila(
              "Red " + saltoTxt,
              h.precio != null ? coma(h.precio) : "—",
              notaPel
            );
            if (!engordeMostrado && caza.armado && !esRastroSangre && prevMasa != null && prevCaza.armado) {
              const delta = masaActual - prevMasa;
              if (delta > 0.005) {
                fila("Engordó", "+" + coma(delta) + " $", "en esta vela");
                engordeMostrado = true;
              }
            }
          } else if (que === "red_arma") {
            const signo = esShort ? "+" : "−";
            const num = (h.numero != null && Number(h.numero) > 0) ? (" #" + Number(h.numero)) : "";
            const pD = h.peldaño_desde != null ? Number(h.peldaño_desde) : null;
            const pH = h.peldaño_hasta != null ? Number(h.peldaño_hasta) : null;
            const rangoTxt = (pD != null && pH != null)
              ? (" · peldaños " + (pD === pH ? pD : (pD + "…" + pH)))
              : "";
            fila(
              "Red" + num + " activada",
              h.precio != null ? coma(h.precio) : "—",
              signo + pctDesde(h.distancia, redPct) + " desde Oz" + rangoTxt
            );
          } else if (que === "toma" || que === "compra" || que === "red") {
            const trasRed = que === "red";
            fila(
              "Oz" + (letH ? " " + letH : ""),
              h.precio != null ? coma(h.precio) : "—",
              trasRed
                ? "llenó tras Red · rebote " + String(ozGapPct).replace(".", ",") + " %"
                : "llenó · rebote " + String(ozGapPct).replace(".", ",") + " %"
            );
            const ord = h.dolares != null ? Number(h.dolares) : null;
            if (ord != null) {
              const pDesde = Number(h.peldaño_desde) || 1;
              const pHasta = Number(h.peldaño_hasta) || Math.max(pDesde, hechas || 1);
              const cant = Math.max(1, pHasta - pDesde + 1);
              const etiqPel = cant > 1
                ? "peldaños " + pDesde + "…" + pHasta + " (" + cant + ")"
                : "peldaño " + pDesde;
              fila("Orden Oz", coma(ord) + " $", etiqPel);
              notaSola(textoMordidas(inicio, inc, tope, pDesde, pHasta, ord));
              if (trasRed && masaActual > 0 && Math.abs(masaActual - ord) > 0.005) {
                fila("Acumulado", coma(masaActual) + " $");
              }
            }
            const agregarMargenOrden = (h) => {
              const acc = String(h.accion || "").toLowerCase();
              const nl = String(h.neto_lado || "").toUpperCase();
              const ladoTxt = (x) => String(x || "").toUpperCase() === "SHORT" ? "corto" : "largo";
              const fmtPnl = (v) => (v > 1e-9 ? ("+" + coma(v)) : (v < -1e-9 ? ("−" + coma(Math.abs(v))) : "0")) + " $";
              const pA = h.prom_antes != null ? Number(h.prom_antes) : null;
              const pD = h.prom_despues != null ? Number(h.prom_despues) : null;
              const px = h.precio != null ? Number(h.precio) : null;
              const pnl = h.pnl != null && Number.isFinite(Number(h.pnl)) ? Number(h.pnl) : 0;
              const cer = h.cerrado != null ? Number(h.cerrado) : 0;
              if (acc === "abre") {
                fila("Margen", "Abre " + ladoTxt(h.lado), "sin ganancia/pérdida realizada · entrada " + coma(pD != null ? pD : px));
              } else if (acc === "suma") {
                let cal = "mantiene entrada";
                if (pA != null && pD != null && Math.abs(pD - pA) > 1e-6) {
                  const mejoro = String(h.lado || "").toUpperCase() === "SHORT" ? (pD > pA) : (pD < pA);
                  cal = mejoro ? "mejora entrada" : "empeora entrada";
                }
                fila(
                  "Margen",
                  "Suma a " + ladoTxt(h.lado),
                  (pA != null && pD != null ? ("prom. " + coma(pA) + " → " + coma(pD) + " · ") : "") + cal + " (sin PnL realizado)"
                );
              } else if (acc === "reduce") {
                const verbo = pnl >= 0 ? "ganó " : "perdió ";
                const cerUsd = px != null ? cer * px : 0;
                fila(
                  "Margen",
                  verbo + fmtPnl(pnl),
                  "cierre parcial (" + coma(cerUsd) + " $) vs prom. " + coma(pA) + " · resto sigue en " + coma(pD)
                );
              } else if (acc === "cierra") {
                const verbo = pnl >= 0 ? "ganó " : "perdió ";
                fila(
                  "Margen",
                  verbo + fmtPnl(pnl),
                  "cerró todo el " + ladoTxt(h.lado_antes) + " vs prom. " + coma(pA)
                );
              } else if (acc === "voltea") {
                const verbo = pnl >= 0 ? "ganó " : "perdió ";
                fila(
                  "Margen",
                  verbo + fmtPnl(pnl),
                  "cerró " + ladoTxt(h.lado_antes) + " vs prom. " + coma(pA) + " · voltea a " + ladoTxt(nl) + " en " + coma(pD != null ? pD : px)
                );
              } else if (cer > 1e-8) {
                fila("Resultado", fmtPnl(pnl));
              }
              if (h.comision != null && Number(h.comision) > 1e-9) {
                fila("Comisión", "−" + coma(Number(h.comision), 4) + " $", "taker");
              }
              if (nl) {
                const promTxt = pD != null ? (" · prom. " + coma(pD)) : "";
                const txtN = nl === "PLANO" ? "Plano (0 $)" : (nl + " " + coma(Number(h.neto_usd) || 0) + " $");
                fila("Posición neta", txtN, nl === "PLANO" ? "" : (coma(Number(h.neto_monedas) || 0, 4) + " mon." + promTxt));
              }
            };
            agregarMargenOrden(h);
          } else if (que === "sangre" && (h.cierra === true || fase === "cierra")) {
            const signo = esShort ? "+" : "−";
            fila(
              "Sangre · Oz" + (letH ? " " + letH : ""),
              h.precio != null ? coma(h.precio) : "—",
              signo + pctDesde(h.distancia, sangrePct) + " · rebote " + String(ozGapPct).replace(".", ",") + " %"
            );
            const ordS = h.dolares != null ? Number(h.dolares) : null;
            if (ordS != null) {
              const pDesde = Number(h.peldaño_desde) || 1;
              const pHasta = Number(h.peldaño_hasta) || Math.max(pDesde, hechas || 1);
              const cant = Math.max(1, pHasta - pDesde + 1);
              const etiqPel = cant > 1
                ? "peldaños " + pDesde + "…" + pHasta + " (" + cant + ")"
                : "peldaño " + pDesde;
              fila("Orden Oz", coma(ordS) + " $", etiqPel);
              notaSola(textoMordidas(inicio, inc, tope, pDesde, pHasta, ordS));
            }
            {
              const acc = String(h.accion || "").toLowerCase();
              const nl = String(h.neto_lado || "").toUpperCase();
              const ladoTxt = (x) => String(x || "").toUpperCase() === "SHORT" ? "corto" : "largo";
              const fmtPnl = (v) => (v > 1e-9 ? ("+" + coma(v)) : (v < -1e-9 ? ("−" + coma(Math.abs(v))) : "0")) + " $";
              const pA = h.prom_antes != null ? Number(h.prom_antes) : null;
              const pD = h.prom_despues != null ? Number(h.prom_despues) : null;
              const px = h.precio != null ? Number(h.precio) : null;
              const pnl = h.pnl != null && Number.isFinite(Number(h.pnl)) ? Number(h.pnl) : 0;
              const cer = h.cerrado != null ? Number(h.cerrado) : 0;
              if (acc === "reduce" || acc === "cierra" || acc === "voltea") {
                const verbo = pnl >= 0 ? "ganó " : "perdió ";
                let nota = "";
                if (acc === "reduce") {
                  const cerUsd = px != null ? cer * px : 0;
                  nota = "cierre parcial (" + coma(cerUsd) + " $) vs prom. " + coma(pA) + " · resto sigue en " + coma(pD);
                } else if (acc === "cierra") {
                  nota = "cerró todo el " + ladoTxt(h.lado_antes) + " vs prom. " + coma(pA);
                } else {
                  nota = "cerró " + ladoTxt(h.lado_antes) + " vs prom. " + coma(pA) + " · voltea a " + ladoTxt(nl) + " en " + coma(pD != null ? pD : px);
                }
                fila("Margen", verbo + fmtPnl(pnl), nota);
              } else if (acc === "abre") {
                fila("Margen", "Abre " + ladoTxt(h.lado), "sin ganancia/pérdida realizada · entrada " + coma(pD != null ? pD : px));
              } else if (acc === "suma") {
                let cal = "mantiene entrada";
                if (pA != null && pD != null && Math.abs(pD - pA) > 1e-6) {
                  const mejoro = String(h.lado || "").toUpperCase() === "SHORT" ? (pD > pA) : (pD < pA);
                  cal = mejoro ? "mejora entrada" : "empeora entrada";
                }
                fila(
                  "Margen",
                  "Suma a " + ladoTxt(h.lado),
                  (pA != null && pD != null ? ("prom. " + coma(pA) + " → " + coma(pD) + " · ") : "") + cal + " (sin PnL realizado)"
                );
              } else if (cer > 1e-8) {
                fila("Resultado", fmtPnl(pnl));
              }
              if (h.comision != null && Number(h.comision) > 1e-9) {
                fila("Comisión", "−" + coma(Number(h.comision), 4) + " $", "taker");
              }
              if (nl) {
                const promTxt = pD != null ? (" · prom. " + coma(pD)) : "";
                const txtN = nl === "PLANO" ? "Plano (0 $)" : (nl + " " + coma(Number(h.neto_usd) || 0) + " $");
                fila("Posición neta", txtN, nl === "PLANO" ? "" : (coma(Number(h.neto_monedas) || 0, 4) + " mon." + promTxt));
              }
            }
          } else if (que === "sangre") {
            const signo = esShort ? "+" : "−";
            fila(
              "Sangre tocada",
              h.precio != null ? coma(h.precio) : "—",
              signo + pctDesde(h.distancia, sangrePct) + " · arma " + (letH === "S" ? "SHORT" : "LONG")
            );
          } else {
            fila(nombreQue(h.que), h.precio != null ? coma(h.precio) : textoHecho(h));
          }
        } else {
          const cap = quien ? (quien.charAt(0).toUpperCase() + quien.slice(1)) : "Evento";
          const val = h.precio != null
            ? coma(h.precio)
            : (h.dolares != null ? coma(h.dolares) + " $" : (h.cero != null ? coma(h.cero) : "—"));
          const extra = [];
          if (h.precio != null && h.dolares != null) extra.push(coma(h.dolares) + " $");
          if (h.pnl != null) extra.push("pnl " + coma(h.pnl) + " $");
          if (h.lado) extra.push(String(h.lado));
          if (h.clase) extra.push(String(h.clase));
          fila(cap + " · " + nombreQue(h.que), val, extra.join(" · "));
        }
      }

      // 2) Qué quedó armado al cierre de esta vela (solo lo que está vivo)
      const armadoFilas = [];
      const addArm = (etiqueta, valor, nota) => {
        if (valor == null || valor === "") return;
        armadoFilas.push({
          tipo: "fila",
          etiqueta: String(etiqueta),
          valor: String(valor),
          nota: nota ? String(nota) : "",
        });
      };

      const ozVivo = caza.armado && Number(caza.oz) > 0;
      const extVivo = Number(caza.extremo) > 0 ? Number(caza.extremo) : null;
      const redViva = Number(caza.red) > 0 ? Number(caza.red) : null;
      const sangViva = Number(caza.sangre_px) > 0 ? Number(caza.sangre_px) : null;
      const signoRed = shortFoto ? "+" : "−";
      const signoSang = shortFoto ? "−" : "+";

      if (ozVivo && esRastroSangre) {
        addArm(
          "Oz cierre",
          coma(caza.oz),
          extVivo != null
            ? "rebote " + String(ozGapPct).replace(".", ",") + " % desde extremo " + coma(extVivo)
            : "rebote " + String(ozGapPct).replace(".", ",") + " %"
        );
      } else if (ozVivo) {
        addArm(
          "Oz" + (ladoFoto ? " " + ladoFoto : ""),
          coma(caza.oz),
          extVivo != null
            ? "rebote " + String(ozGapPct).replace(".", ",") + " % desde extremo " + coma(extVivo)
            : "rebote " + String(ozGapPct).replace(".", ",") + " %"
        );
        if (!caza.lleno || origenSangre) {
          if (masaActual > 0) {
            addArm("Orden Oz", coma(masaActual) + " $", "estimada si llena aquí");
          }
        } else {
          const puesta = estimarMasaPuesta(lista, indice, caza, inicio, inc, tope, hechas);
          const nueva = masaActual - puesta;
          if (puesta > 0.005 && nueva > 0.005) {
            addArm("Orden Oz", coma(nueva) + " $", "estimada · total " + coma(masaActual) + " $");
          } else if (masaActual > 0) {
            addArm("Total Oz", coma(masaActual) + " $", "estimado si llena aquí");
          }
        }
        if (sangViva != null) {
          addArm("Sangre", coma(sangViva), signoSang + String(sangrePct).replace(".", ",") + " % desde Oz");
        }
        if (mentalSig != null) {
          addArm(
            "Siguiente 0,1",
            coma(mentalSig),
            mentalN > 0 ? "peldaño " + (mentalN + 1) + " desde Cero" : "desde Cero"
          );
        }
      } else if (caza.lleno) {
        if (sangViva != null) {
          addArm("Sangre", coma(sangViva), signoSang + String(sangrePct).replace(".", ",") + " % desde Oz");
        }
        if (redViva != null) {
          addArm("Siguiente Red", coma(redViva), signoRed + String(redPct).replace(".", ",") + " % desde Oz");
        }
      } else {
        if (Number(caza.campana_abajo) > 0) {
          addArm("Campana L", coma(caza.campana_abajo), "−" + String(vacioPct).replace(".", ",") + " %");
        }
        if (Number(caza.campana_arriba) > 0) {
          addArm("Campana S", coma(caza.campana_arriba), "+" + String(vacioPct).replace(".", ",") + " %");
        }
      }

      if (armadoFilas.length) {
        seccion("Quedó armado", false);
        for (const f of armadoFilas) filas.push(f);
      }

      const mf = (dia.foto && dia.foto.margen) ? dia.foto.margen : null;
      if (mf && mf.aire != null) {
        const flotF = mf.flotante != null ? Number(mf.flotante) : (mf.herida != null ? -Number(mf.herida) : 0);
        const fmtS = (v) => (v > 1e-9 ? ("+" + coma(v)) : (v < -1e-9 ? ("−" + coma(Math.abs(v))) : "0")) + " $";
        const partes = ["flot. " + fmtS(flotF)];
        if (mf.realizado != null) partes.unshift("real. " + fmtS(Number(mf.realizado)));
        seccion("Margen al cierre", false);
        const mF = Number(mf.monedas || 0);
        const pxF = Number(dia.c) > 0 ? Number(dia.c) : null;
        if (Math.abs(mF) <= 1e-8) {
          fila("Posición", "PLANO (0 $)", "sin posición abierta");
        } else {
          const tagF = mF > 0 ? "LONG" : "SHORT";
          const usdF = pxF != null ? (coma(Math.abs(mF) * pxF) + " $") : "—";
          fila("Posición", tagF + " · " + usdF, coma(Math.abs(mF), 4) + " mon.");
        }
        fila("Aire (equity)", coma(mf.aire) + " $", partes.join(" · "));
      }

      return filas;
    }

    function nombreQue(que) {
      const q = String(que || "");
      if (q === "red_arma") return "Red";
      if (q === "red_mental") return "Red mental";
      if (q === "red") return "Oz";
      if (q === "toma" || q === "compra") return "Oz";
      if (q === "vacio" || q === "vacío") return "Vacío";
      return q;
    }

    function textoHecho(h) {
      const quien = h.quien || "?";
      const que = nombreQue(h.que);
      const partes = [];
      if (h.precio != null) partes.push("precio " + coma(h.precio));
      if (h.dolares != null) partes.push("$" + coma(h.dolares));
      if (h.monedas != null) partes.push("monedas " + coma(h.monedas));
      if (h.pnl != null) partes.push("pnl " + coma(h.pnl));
      if (h.clase) partes.push("clase " + h.clase);
      if (h.lado) partes.push("lado " + h.lado);
      if (h.motivo) partes.push(
        h.motivo === "ola_corte" ? "corte ola" : (
          h.motivo === "baja_cero" ? "baja a 0" : (
            h.motivo === "sube_escalon" ? "sube esc." : "paso BTC"
          )
        )
      );
      if (h.escalon != null) partes.push("esc. " + h.escalon);
      if (h.fr != null) partes.push("FR " + coma(h.fr, 2));
      if (h.comision != null) partes.push("com. " + coma(h.comision, 4));
      if (h.cero != null) partes.push("cero " + coma(h.cero));
      if (h.distancia != null) partes.push("dist " + coma(h.distancia));
      return quien + " · " + que + (partes.length ? " — " + partes.join(", ") : "");
    }
