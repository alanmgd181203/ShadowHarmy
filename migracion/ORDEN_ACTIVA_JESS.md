# ORDEN ACTIVA (única)

**Puerta oficial Jess / Cursor México.**  
Siempre el mismo path: `migracion/ORDEN_ACTIVA_JESS.md`  
Puerta única: este archivo. Sin recetas PEGAR (purgadas).

---

## 1) Arranque (obligatorio)

```powershell
git pull origin master
git fetch origin
git checkout cursor/casa-papel-plano-14ad
git pull origin cursor/casa-papel-plano-14ad
```

Luego **abre solo este archivo** y ejecuta la misión de abajo.

---

## 2) Misión actual — Completar el Coliseo ligero (los 3 tercios)

**Qué es:** el Monarca pausó la corrida en su lap por ruido del ventilador y subió su avance (**30 monedas** ya guardadas en `calculadora de papel/coliseo_resultados/tercio_1.json` y `tercio_1.csv`) para que tú termines todo el procesamiento de las **1,152 monedas** y generes la tabla final.

El reparto exacto está en `calculadora de papel/coliseo_tercios.json` (`384` monedas por tercio):
- **Tercio 1:** `30` listas, **`354` pendientes** (el script las salta solo).
- **Tercio 2:** **`384` pendientes**.
- **Tercio 3:** **`384` pendientes**.
- **Total restante:** **`1,122` monedas**.

Cada moneda corre su historia completa **dos veces** (sin Igris y con Igris), con Sala Roja en `0,20 $` arranque, `+0,003 $` por peldaño, tope `0,30 $`, Iron en legión normal, Reloj encendido y margen al **100 %**.

El script **guarda progreso automático cada 10 monedas**. Si pausas o se apaga la PC, vuelve a correr el mismo comando y retoma donde se quedó.

### Requisito previo (velas de 1 minuto)

Verifica que tengas la carpeta `calculadora de papel/velas_1m/datos/` con `BTC.json` y las velas de 1m. Si falta alguna moneda suelta, el script la registra como faltante sin detenerse (**`BTC.json` sí es obligatorio**).

### Comandos exactos — uno por uno (recomendado, sube avance tras cada tercio)

*(Ajusta `--workers 8` según tu equipo: en lap tranquila usa `4` o `6`; en PC potente puedes usar `12` o `16`.)*

**1. Terminar Tercio 1 (retoma desde las 30 guardadas):**
```powershell
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --tercio 1 --workers 8
cd ..
git add "calculadora de papel/coliseo_resultados/tercio_1.json" "calculadora de papel/coliseo_resultados/tercio_1.csv"
git commit -m "papel: coliseo tercio 1 completo (384 monedas)"
git push origin cursor/casa-papel-plano-14ad
```

**2. Correr Tercio 2:**
```powershell
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --tercio 2 --workers 8
cd ..
git add "calculadora de papel/coliseo_resultados/tercio_2.json" "calculadora de papel/coliseo_resultados/tercio_2.csv"
git commit -m "papel: coliseo tercio 2 completo (384 monedas)"
git push origin cursor/casa-papel-plano-14ad
```

**3. Correr Tercio 3:**
```powershell
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --tercio 3 --workers 8
cd ..
git add "calculadora de papel/coliseo_resultados/tercio_3.json" "calculadora de papel/coliseo_resultados/tercio_3.csv"
git commit -m "papel: coliseo tercio 3 completo (384 monedas)"
git push origin cursor/casa-papel-plano-14ad
```

**4. Juntar los 3 tercios y subir la tabla completa:**
```powershell
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --juntar
cd ..
git add "calculadora de papel/coliseo_resultados/ranking_completo.json" "calculadora de papel/coliseo_resultados/ranking_completo.csv"
git commit -m "papel: coliseo ranking completo (1152 monedas)"
git push origin cursor/casa-papel-plano-14ad
```

*(Si prefieres dejarlo todo de corrido en la noche, corre en `calculadora de papel`: `python -u -m casa.coliseo --tercio 1 --workers 8; python -u -m casa.coliseo --tercio 2 --workers 8; python -u -m casa.coliseo --tercio 3 --workers 8; python -u -m casa.coliseo --juntar` y al despertar haz el `git add` de toda la carpeta `calculadora de papel/coliseo_resultados/`, commit y push.)*

---

## 3) Qué NO hacer

- **NO** encender el campamento (Beru live, `arise.py`, manos, Bridge, Bybit real).
- **NO** correr `--generar-tercios` ni usar `--sin-reanudar` (para no borrar las 30 monedas ya guardadas ni mover el reparto).
- **NO** tocar `.env`, secretos, código de `casa/` ni los archivos del pase o ranking viejo.
- **NO** subir las velas de `velas_1m/datos/` ni basura de disco.
- **NO** cambiar de rama (`cursor/casa-papel-plano-14ad` es la rama de trabajo).

---

## 4) Qué mirar al terminar

1. Que cada tercio cierre con `384/384 guardadas` (o avisar cuántas faltaron si alguna vela no estaba en tu disco).
2. Que `--juntar` cree `calculadora de papel/coliseo_resultados/ranking_completo.csv` y `ranking_completo.json` con las `1,152` monedas (o el total disponible).
3. Que el `git push` suba limpio a `cursor/casa-papel-plano-14ad`.
4. Marcar **HECHO** abajo y avisar al Monarca: cuántas quedaron guardadas, si faltó alguna y el resumen de colores que imprime `--juntar`.

---

## 5) HECHO (Jess / Cursor marca)

- [ ] `git pull origin master` y rama `cursor/casa-papel-plano-14ad` bajada
- [ ] Carpeta `velas_1m/datos/` con `BTC.json` verificada
- [ ] Tercio 1 terminado y subido (`384/384`)
- [ ] Tercio 2 terminado y subido (`384/384`)
- [ ] Tercio 3 terminado y subido (`384/384`)
- [ ] `--juntar` ejecutado y `ranking_completo.{csv,json}` subidos
- [ ] Monarca avisado

**Fecha / notas Jess:** _(vacío)_

---

*Shadow Army · puerta única · casa de papel · Coliseo · sin manos*
