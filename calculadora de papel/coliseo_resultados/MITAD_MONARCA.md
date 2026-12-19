# Mitad del coliseo para el Monarca

El avance ya guardado del tercio 1 (**210** santos) no se reparte. Lo que faltaba, **942** santos, se partió en dos mitades del mismo peso de historia.

Esta carpeta trae tu mitad: `mitad_monarca.json`, **471** santos. La otra mitad se queda en esta lap: `mitad_lap.json`.

## Antes de medir

Las cintas de un minuto no viajan en el repo. En tu computadora tiene que existir `calculadora de papel/velas_1m/datos/` con `BTC.json` y las velas de tu mitad. Si falta un santo, el coliseo lo anota y sigue.

En esta lap, **14** santos de tu mitad todavía no tenían cinta al partir.

## Cómo medir tu mitad

```powershell
git pull origin cursor/casa-papel-plano-14ad
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -c "import json; from pathlib import Path; from casa.coliseo import correr_lote, _DIR_RESULTADOS; santos=json.loads(Path('coliseo_resultados/mitad_monarca.json').read_text())['santos']; correr_lote(santos, workers=4, prefijo='mitad_monarca_avance', dir_salida=_DIR_RESULTADOS, reanudar=True)"
```

No uses el nombre `mitad_monarca` para el resultado: ese archivo es la lista. El avance queda en `mitad_monarca_avance.json` y `mitad_monarca_avance.csv`.

Guarda esos dos archivos de avance cuando termines. No regeneres los tercios. No enciendas el campamento. No subas las velas.

Ajusta `workers=4` si la máquina se calienta: en lap tranquila usa `2`.
