# Tres cuartos de lo que le quedaba a la lap

La mitad del Monarca ya se midió en su computadora. De la mitad de la lap, **10** santos ya quedaron medidos aquí y no se reparten.

Lo que faltaba de esa mitad se partió por peso de historia: **tres cuartos** para el Monarca y **un cuarto** para la lap.

Tu parte está en `tres_cuartos_monarca.json`. No es un resultado: es la lista de santos que te toca medir.

## Antes de medir

Las cintas de un minuto no viajan en el repo. En tu computadora tiene que existir `calculadora de papel/velas_1m/datos/` con `BTC.json` y las velas de esta lista. Si falta un santo, el coliseo lo anota y sigue.

## Cómo medir estos tres cuartos

```powershell
git pull origin cursor/casa-papel-plano-14ad
cd "calculadora de papel"
$env:PYTHONPATH = (Get-Location).Path
python -u -c "import json; from pathlib import Path; from casa.coliseo import correr_lote, _DIR_RESULTADOS; santos=json.loads(Path('coliseo_resultados/tres_cuartos_monarca.json').read_text())['santos']; correr_lote(santos, workers=4, prefijo='tres_cuartos_monarca_avance', dir_salida=_DIR_RESULTADOS, reanudar=True)"
```

No uses el nombre `tres_cuartos_monarca` para el resultado: ese archivo es la lista. El avance queda en `tres_cuartos_monarca_avance.json` y `tres_cuartos_monarca_avance.csv`.

Cuando termines, sube esos dos archivos de avance. No regeneres los tercios. No enciendas el campamento. No subas las velas. No midas `cuarto_lap.json`: ese cuarto se queda en la lap.

Si la máquina se calienta, baja a `workers=2`.
