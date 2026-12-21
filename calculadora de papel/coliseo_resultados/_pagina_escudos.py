import json
from pathlib import Path

aqui = Path(__file__).resolve().parent
dato = json.loads((aqui / "subranking_escudos.json").read_text(encoding="utf-8"))
destino = Path(r"c:\Users\alans\Desktop\ShadowHarmy\panel-muestra\subranking-escudos.html")
payload = json.dumps(dato, ensure_ascii=False).replace("</", "<\\/")

html = r"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Subranking por escudo</title>
  <style>
    :root { color-scheme: dark; --fondo:#14140f; --panel:#1e1e16; --linea:#3a382c; --texto:#f4f0e4; --suave:#b7b09a; --oro:#e2c56a; --ok:#c8d6a3; --mal:#e0a090; }
    * { box-sizing: border-box; }
    body { margin:0; background:var(--fondo); color:var(--texto); font:16px/1.4 Georgia, "Times New Roman", serif; }
    main { width:min(1500px, calc(100% - 28px)); margin:22px auto 48px; }
    h1 { font-size:32px; font-weight:normal; margin:0 0 6px; }
    h2 { font-size:24px; font-weight:normal; margin:30px 0 6px; }
    .bajada { color:var(--suave); margin:0 0 14px; }
    .cifras { display:flex; gap:18px; flex-wrap:wrap; margin:0 0 16px; }
    .cifra strong { display:block; font-size:22px; color:var(--oro); font-weight:normal; }
    .cifra span { color:var(--suave); font-size:14px; }
    .filtros { display:flex; gap:8px; flex-wrap:wrap; margin:0 0 14px; }
    input, select { font:inherit; color:var(--texto); background:var(--panel); border:1px solid var(--linea); padding:6px 10px; }
    table { width:100%; border-collapse:collapse; }
    th, td { text-align:left; padding:6px 8px; border-bottom:1px solid var(--linea); white-space:nowrap; }
    th { color:var(--suave); font-weight:normal; position:sticky; top:0; background:var(--fondo); }
    td.num { text-align:right; }
    .si { color:var(--ok); }
    .no { color:var(--mal); }
    .marco { overflow:auto; max-height:48vh; border-top:1px solid var(--linea); }
  </style>
</head>
<body>
<main>
  <h1>Subranking por escudo</h1>
  <p class="bajada">Subranking de MEXC, con las acciones cuyo paso cabe en la Red. Los escudos son BTC, el SP y el Nasdaq. Si el mismo contrato aparecía dos veces, queda la cinta con más historia. Nada de esto despierta al ejército.</p>
  <div class="cifras" id="cifras"></div>

  <h2>BTC y ETH</h2>
  <p class="bajada">Comparación de los dos escudos de cripto. BTC sigue por delante, así que el escudo de cripto se queda en BTC.</p>
  <div class="filtros"><input id="busca-eth" type="search" placeholder="Buscar santo" /></div>
  <div class="marco"><table>
    <thead><tr><th>En el ranking</th><th>Santo</th><th>BTC</th><th>ETH</th><th>SP</th><th>Q</th><th>Grupo</th></tr></thead>
    <tbody id="cuerpo-eth"></tbody>
  </table></div>

  <h2>Escudo BTC</h2>
  <p class="bajada">Las que BTC cubre. Mismo orden del Coliseo.</p>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>Ganancia</th><th>Por dólar</th><th>BTC</th><th>ETH</th></tr></thead>
    <tbody id="cuerpo-btc"></tbody>
  </table></div>

  <h2>Escudo SP</h2>
  <p class="bajada">Las que BTC no cubre y el SP sí.</p>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>Ganancia</th><th>Por dólar</th><th>SP</th><th>Q</th></tr></thead>
    <tbody id="cuerpo-sp"></tbody>
  </table></div>

  <h2>Escudo Q</h2>
  <p class="bajada">Las que BTC no cubre y el Nasdaq cubre mejor que el SP.</p>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>Ganancia</th><th>Por dólar</th><th>SP</th><th>Q</th></tr></thead>
    <tbody id="cuerpo-q"></tbody>
  </table></div>

  <h2>En observación</h2>
  <p class="bajada">No quedó confirmado que las cubra BTC, el SP o el Nasdaq, o la cinta está quieta. Las que ETH sí cubre siguen aquí, porque ETH no entra como escudo.</p>
  <div class="filtros">
    <input id="busca-obs" type="search" placeholder="Buscar santo" />
    <select id="motivo-obs">
      <option value="todas">Todas</option>
      <option value="sin escudo confirmado">Sin escudo confirmado</option>
      <option value="cinta quieta">Cinta quieta</option>
      <option value="eth">ETH sí cubre</option>
    </select>
  </div>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>BTC</th><th>ETH</th><th>SP</th><th>Q</th><th>Motivo</th></tr></thead>
    <tbody id="cuerpo-obs"></tbody>
  </table></div>

  <h2>Candidatas para despertar</h2>
  <p class="bajada">Filtro final: ningún semáforo en rojo, y como mucho un amarillo. Entra con su escudo. Si está en observación, entra marcada sin escudo. Esto es una lista de papel; el ejército sigue dormido.</p>
  <div class="cifras" id="cifras-cand"></div>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Escudo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>Ganancia</th><th>Por dólar</th><th>Meses</th><th>ETH</th></tr></thead>
    <tbody id="cuerpo-cand"></tbody>
  </table></div>

  <h2>Aparte: dos o tres amarillos</h2>
  <p class="bajada">No tienen ningún rojo, pero acumulan dos o tres amarillos. Quedan fuera de la lista final.</p>
  <div class="cifras" id="cifras-aparte"></div>
  <div class="marco"><table>
    <thead><tr><th>Puesto</th><th>En el ranking</th><th>Santo</th><th>Grupo</th><th>Historia</th><th>Ánimo</th><th>Riesgo</th><th>Amarillos</th><th>Ganancia</th><th>Por dólar</th></tr></thead>
    <tbody id="cuerpo-aparte"></tbody>
  </table></div>
</main>
<script>
const dato = __DATO__;
const filas = dato.filas;
function num(v) { return v == null ? "—" : Number(v).toFixed(2); }
function marca(v) {
  if (v === "si" || v === "ancla") return '<span class="si">sí</span>';
  if (v === "no") return '<span class="no">no</span>';
  if (v === "no_pedido") return "—";
  if (v === "n/a") return "—";
  return v || "—";
}
function grupo(v) {
  return {btc:"BTC", sp:"SP", q:"Q", observacion:"observación"}[v] || v;
}
function pintar(id, lista, fila) {
  document.getElementById(id).innerHTML = lista.map(fila).join("");
}
function cuenta() {
  const c = {};
  for (const f of filas) c[f.grupo] = (c[f.grupo] || 0) + 1;
  const vivos = filas.filter(f => f.cinta === "viva");
  const btc = vivos.filter(f => f.btc === "si" || f.btc === "ancla").length;
  const eth = vivos.filter(f => f.eth === "si" || f.eth === "ancla").length;
  document.getElementById("cifras").innerHTML =
    "<div class='cifra'><strong>" + filas.length + "</strong><span>santos en este subranking</span></div>" +
    "<div class='cifra'><strong>" + (c.btc || 0) + "</strong><span>escudo BTC</span></div>" +
    "<div class='cifra'><strong>" + (c.sp || 0) + "</strong><span>escudo SP</span></div>" +
    "<div class='cifra'><strong>" + (c.q || 0) + "</strong><span>escudo Q</span></div>" +
    "<div class='cifra'><strong>" + (c.observacion || 0) + "</strong><span>en observación</span></div>" +
    "<div class='cifra'><strong>" + btc + "</strong><span>cubiertas por BTC</span></div>" +
    "<div class='cifra'><strong>" + eth + "</strong><span>cubiertas por ETH</span></div>";
  const cand = filas.filter(f => f.candidata === "si");
  const por = {};
  for (const f of cand) por[f.escudo_candidata] = (por[f.escudo_candidata] || 0) + 1;
  document.getElementById("cifras-cand").innerHTML =
    "<div class='cifra'><strong>" + cand.length + "</strong><span>candidatas</span></div>" +
    "<div class='cifra'><strong>" + (por.BTC || 0) + "</strong><span>con escudo BTC</span></div>" +
    "<div class='cifra'><strong>" + (por.SP || 0) + "</strong><span>con escudo SP</span></div>" +
    "<div class='cifra'><strong>" + (por.Q || 0) + "</strong><span>con escudo Q</span></div>" +
    "<div class='cifra'><strong>" + (por["sin escudo"] || 0) + "</strong><span>sin escudo</span></div>" +
    "<div class='cifra'><strong>" + cand.filter(f => f.amarillos === 0).length + "</strong><span>todo verde</span></div>" +
    "<div class='cifra'><strong>" + cand.filter(f => f.amarillos === 1).length + "</strong><span>con un amarillo</span></div>";
  const aparte = filas.filter(f => f.aparte === "si");
  document.getElementById("cifras-aparte").innerHTML =
    "<div class='cifra'><strong>" + aparte.length + "</strong><span>con dos o tres amarillos</span></div>";
}
function pintarEth() {
  const q = document.getElementById("busca-eth").value.trim().toUpperCase();
  const lista = filas.filter(f => f.cinta === "viva" && (!q || f.santo.includes(q)));
  pintar("cuerpo-eth", lista, f => "<tr><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + marca(f.btc) + "</td><td>" + marca(f.eth) + "</td><td>" + marca(f.sp) + "</td><td>" + marca(f.q) + "</td><td>" + grupo(f.grupo) + "</td></tr>");
}
function pintarObs() {
  const q = document.getElementById("busca-obs").value.trim().toUpperCase();
  const m = document.getElementById("motivo-obs").value;
  const lista = filas.filter(f => f.grupo === "observacion" && (!q || f.santo.includes(q)) && (
    m === "todas" || (m === "eth" ? (f.eth === "si" || f.eth === "ancla") : f.motivo === m)
  ));
  pintar("cuerpo-obs", lista, f => "<tr><td class='num'>" + f.puesto_grupo + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td>" + marca(f.btc) + "</td><td>" + marca(f.eth) + "</td><td>" + marca(f.sp) + "</td><td>" + marca(f.q) + "</td><td>" + (f.eth === "si" && f.motivo !== "cinta quieta" ? "sin escudo confirmado; ETH sí" : f.motivo) + "</td></tr>");
}
function pintarGrupos() {
  pintar("cuerpo-btc", filas.filter(f => f.grupo === "btc"), f => "<tr><td class='num'>" + f.puesto_grupo + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td class='num'>" + num(f.ganancia) + "</td><td class='num'>" + num(f.por_dolar) + "</td><td>" + marca(f.btc) + "</td><td>" + marca(f.eth) + "</td></tr>");
  pintar("cuerpo-sp", filas.filter(f => f.grupo === "sp"), f => "<tr><td class='num'>" + f.puesto_grupo + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td class='num'>" + num(f.ganancia) + "</td><td class='num'>" + num(f.por_dolar) + "</td><td>" + marca(f.sp) + "</td><td>" + marca(f.q) + "</td></tr>");
  pintar("cuerpo-q", filas.filter(f => f.grupo === "q"), f => "<tr><td class='num'>" + f.puesto_grupo + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td class='num'>" + num(f.ganancia) + "</td><td class='num'>" + num(f.por_dolar) + "</td><td>" + marca(f.sp) + "</td><td>" + marca(f.q) + "</td></tr>");
  pintar("cuerpo-cand", filas.filter(f => f.candidata === "si"), f => "<tr><td class='num'>" + f.puesto_candidata + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + f.escudo_candidata + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td class='num'>" + num(f.ganancia) + "</td><td class='num'>" + num(f.por_dolar) + "</td><td>" + f.meses + "</td><td>" + marca(f.eth) + "</td></tr>");
  pintar("cuerpo-aparte", filas.filter(f => f.aparte === "si"), f => "<tr><td class='num'>" + f.puesto_aparte + "</td><td class='num'>" + f.puesto_coliseo + "</td><td>" + f.santo + "</td><td>" + grupo(f.grupo) + "</td><td>" + f.historia + "</td><td>" + f.animo + "</td><td>" + f.riesgo + "</td><td class='num'>" + f.amarillos + "</td><td class='num'>" + num(f.ganancia) + "</td><td class='num'>" + num(f.por_dolar) + "</td></tr>");
}
document.getElementById("busca-eth").addEventListener("input", pintarEth);
document.getElementById("busca-obs").addEventListener("input", pintarObs);
document.getElementById("motivo-obs").addEventListener("change", pintarObs);
cuenta(); pintarEth(); pintarGrupos(); pintarObs();
</script>
</body>
</html>
"""
destino.write_text(html.replace("__DATO__", payload), encoding="utf-8")
print(destino)
