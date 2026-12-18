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

## 2) Misión actual — Coliseo ligero (correr tu tercio y completar la tabla)

**Qué es:** el Monarca mandó dividir las **1,152 monedas** de 1 minuto en **3 tercios exactos y equilibrados** (`384` monedas y `113,7 M` de velas cada uno, definidos en `calculadora de papel/coliseo_tercios.json`).
- **USA (Monarca)** está corriendo el **Tercio 1** y el **Tercio 2**.
- **Jess (México)** corre el **Tercio 3** (`384` monedas: `117` de año completo, `36` de 6–12 meses, `231` menores a 6 meses).

Cada moneda corre su historia entera **dos veces** (sin Igris y con Igris), con el engorde nuevo de Sala Roja (`0,20 $` arranque, `+0,003 $` por peldaño, tope `0,30 $`), Iron en legión normal, Reloj encendido y margen al **100 %**.

El script **guarda progreso automático cada 10 monedas**. Si se apaga la lap, se duerme o la pausas, solo vuelve a correr el mismo comando y retoma donde se quedó.

### Requisito previo (velas de 1 minuto)

Verifica que tengas la carpeta `calculadora de papel/velas_1m/datos/` con `BTC.json` y las velas de 1m de las monedas. Si falta alguna moneda suelta, el script la reporta como faltante sin detenerse (pero **`BTC.json` sí es obligatorio**).

### Comandos exactos (PowerShell)

```powershell
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --tercio 3
```

*(Si tu lap tiene poca RAM o se siente lenta, puedes bajar hilos agregando `--workers 4` al final. Si es rápida, puedes dejarlo sin flag o subir a `--workers 8` o `--workers 12`.)*

### Al terminar el Tercio 3 — subir tu resultado

```powershell
cd ..
git pull origin cursor/casa-papel-plano-14ad
git add "calculadora de papel/coliseo_resultados/tercio_3.json" "calculadora de papel/coliseo_resultados/tercio_3.csv"
git commit -m "papel: coliseo tercio 3 completo (384 monedas)"
git push origin cursor/casa-papel-plano-14ad
```

### Cuando ya estén subidos también Tercio 1 y Tercio 2 — completar la tabla

```powershell
git pull origin cursor/casa-papel-plano-14ad
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -m casa.coliseo --juntar
cd ..
git add "calculadora de papel/coliseo_resultados/ranking_completo.json" "calculadora de papel/coliseo_resultados/ranking_completo.csv"
git commit -m "papel: coliseo ranking completo (3 tercios)"
git push origin cursor/casa-papel-plano-14ad
```

*(Puedes correr `--juntar` también antes para ver la tabla parcial con los tercios que ya estén listos; luego la vuelves a correr cuando llegue el resto.)*

---

## 3) Qué NO hacer

- **NO** encender el campamento (Beru live, `arise.py`, manos, Bridge, Bybit real).
- **NO** correr `--tercio 1`, `--tercio 2` ni `--generar-tercios` (esos dos los corre USA y el manifiesto no se cambia).
- **NO** tocar `.env`, secretos, código de `casa/` ni los archivos del pase o ranking viejo.
- **NO** subir las velas de `velas_1m/datos/` ni basura de disco.
- **NO** cambiar de rama (`cursor/casa-papel-plano-14ad` es la rama de trabajo).

---

## 4) Qué mirar al terminar

1. Que la consola diga `Listo en ... (384/384 guardadas, 0 sin datos, 0 errores)` (o avisar cuántas faltaron si alguna vela no estaba en tu disco).
2. Que existan `calculadora de papel/coliseo_resultados/tercio_3.json` y `tercio_3.csv` (si ya corriste `--juntar`, también `ranking_completo.csv` y `ranking_completo.json`).
3. Que el `git push` suba limpio a `cursor/casa-papel-plano-14ad`.
4. Marcar **HECHO** abajo y avisar al Monarca: cuántas quedaron guardadas, si faltó alguna y el resumen de colores que imprime `--juntar`.

---

## 5) HECHO (Jess / Cursor marca)

- [ ] `git pull origin master` y rama `cursor/casa-papel-plano-14ad` bajada
- [ ] Carpeta `velas_1m/datos/` con `BTC.json` verificada
- [ ] `python -u -m casa.coliseo --tercio 3` terminado
- [ ] `tercio_3.json` y `tercio_3.csv` subidos a la rama
- [ ] `python -u -m casa.coliseo --juntar` ejecutado (cuando estén los 3 tercios) y `ranking_completo` subido
- [ ] Monarca avisado

**Fecha / notas Jess:** _(vacío)_

---

*Shadow Army · puerta única · casa de papel · Coliseo · sin manos*
