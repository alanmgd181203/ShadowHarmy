# Instrucción para continuar el ejército en la lap de Fres

El ejército de la otra laptop quedó apagado sin cerrar las posiciones de MEXC.
La foto de sus santos, sus órdenes y su sello de continuación ya está en GitHub,
en la rama `shadow-army-3.0`, dentro de `data/foto_ejercito_mexc/`.

Objetivo: despertar el ejército en la lap de Fres desde ese sello, con los 12 santos
que ya estaban despiertos: USTC, DIA, MAVIA, WCT, EDU, MAV, SONIC, MOCA, AVNT, ZKC, XVG y BMNR.

## 1. Bajar la foto

Abrir una terminal en la carpeta del ejército de la lap de Fres y ejecutar:

```bash
git fetch origin
git checkout shadow-army-3.0
git pull origin shadow-army-3.0
```

Comprobar que llegó la foto:

```bash
ls data/foto_ejercito_mexc
```

Deben aparecer `sello_papel_mexc.pkl`, `FOTO.md`, `estado.json` y los lienzos de Beru, Iron e Igris.

Si al cambiar de rama Git avisa que hay cambios locales que se perderían, detenerse
y conservar esos cambios antes de continuar. No borrar el archivo `.env` de esta laptop:
ahí están las llaves de MEXC y no viaja por GitHub.

## 2. Confirmar que aquí no hay otro ejército despierto

Antes de restaurar el sello, revisar si en la lap de Fres sigue corriendo el ejército.
Si sigue corriendo, podría sobrescribir el sello recuperado.

En Mac:

```bash
ps aux | grep arise.py | grep -v grep
```

En Windows, con PowerShell:

```powershell
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*arise.py*" } | Select-Object ProcessId, CommandLine
```

Si aparece un proceso del ejército, detener solo ese proceso. No usar el apagado
que cierra posiciones: ese apagado envía cierres a MEXC y puede marcar el sello
para descartarlo en el siguiente encendido.

En Mac, sustituir PID por el número del proceso encontrado:

```bash
kill -TERM PID
```

En Windows:

```powershell
Stop-Process -Id PID
```

No cancelar órdenes ni cerrar posiciones en MEXC.

## 3. Preparar Python y las llaves

Usar el entorno de Python de esta laptop si ya existe.

En Mac:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -c "import psutil; print('dependencias listas')"
```

En Windows:

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -c "import psutil; print('dependencias listas')"
```

Si la carpeta `.venv` no existe, crearla primero con `python -m venv .venv`
y después instalar las dependencias.

Comprobar, sin mostrar las llaves, que `.env` tiene la casa y las manos:

En Mac:

```bash
grep -E '^(CASA_OPERACION|MEXC_MANOS)=' .env
```

En Windows:

```powershell
Select-String -Path .env -Pattern '^(CASA_OPERACION|MEXC_MANOS)='
```

Debe verse `CASA_OPERACION=MEXC` y `MEXC_MANOS=true`.
Si `MEXC_MANOS` está en `false`, cambiar solo esa línea a `MEXC_MANOS=true`,
porque el Monarca pidió que el ejército pueda enviar órdenes.
No subir `.env` a GitHub.

## 4. Restaurar el sello antes de despertar

Si en la lap de Fres ya existe un sello local, guardar una copia antes de reemplazarlo.

En Mac:

```bash
mkdir -p data/respaldo_sello_fres
if [ -f data/sello_papel_mexc.pkl ]; then cp -p data/sello_papel_mexc.pkl data/respaldo_sello_fres/sello_papel_mexc.pkl; fi
cp -p data/foto_ejercito_mexc/sello_papel_mexc.pkl data/sello_papel_mexc.pkl
cp -p data/foto_ejercito_mexc/lienzo_beru.json data/lienzo_beru.json
cp -p data/foto_ejercito_mexc/lienzo_iron.json data/lienzo_iron.json
cp -p data/foto_ejercito_mexc/lienzo_igris.json data/lienzo_igris.json
if [ -f data/sello_papel_mexc.descartar ]; then mv data/sello_papel_mexc.descartar data/respaldo_sello_fres/sello_papel_mexc.descartar; fi
cmp data/foto_ejercito_mexc/sello_papel_mexc.pkl data/sello_papel_mexc.pkl && echo "sello restaurado"
test ! -e data/sello_papel_mexc.descartar && echo "sin marca de descarte"
```

En Windows:

```powershell
New-Item -ItemType Directory -Force data\respaldo_sello_fres | Out-Null
if (Test-Path data\sello_papel_mexc.pkl) { Copy-Item data\sello_papel_mexc.pkl data\respaldo_sello_fres\sello_papel_mexc.pkl }
Copy-Item data\foto_ejercito_mexc\sello_papel_mexc.pkl data\sello_papel_mexc.pkl -Force
Copy-Item data\foto_ejercito_mexc\lienzo_beru.json data\lienzo_beru.json -Force
Copy-Item data\foto_ejercito_mexc\lienzo_iron.json data\lienzo_iron.json -Force
Copy-Item data\foto_ejercito_mexc\lienzo_igris.json data\lienzo_igris.json -Force
if (Test-Path data\sello_papel_mexc.descartar) { Move-Item data\sello_papel_mexc.descartar data\respaldo_sello_fres\sello_papel_mexc.descartar -Force }
if ((Get-FileHash data\foto_ejercito_mexc\sello_papel_mexc.pkl).Hash -eq (Get-FileHash data\sello_papel_mexc.pkl).Hash) { "sello restaurado" }
if (-not (Test-Path data\sello_papel_mexc.descartar)) { "sin marca de descarte" }
```

La marca `data/sello_papel_mexc.descartar` hace que el ejército borre el sello al leerlo
y empiece de cero. Por eso se aparta antes del encendido.

## 5. Comprobar el sello sin despertar al ejército

En Mac:

```bash
.venv/bin/python - <<'PY'
import pickle, sys
from pathlib import Path
sys.path.insert(0, "calculadora de papel")
sello = pickle.loads(Path("data/sello_papel_mexc.pkl").read_bytes())
santos = list(sello["beru"]["vivos"])
print("santos en el sello:", len(santos))
print(", ".join(santos))
print("órdenes guardadas:", len(sello["beru"]["ordenes_preparadas"]))
print("cierres pendientes:", sum(len(v) for v in sello["beru"]["por_enviar"].values()))
print("Igris guardado:", "igris" in sello)
PY
```

En Windows, con PowerShell:

```powershell
@'
import pickle, sys
from pathlib import Path
sys.path.insert(0, "calculadora de papel")
sello = pickle.loads(Path("data/sello_papel_mexc.pkl").read_bytes())
santos = list(sello["beru"]["vivos"])
print("santos en el sello:", len(santos))
print(", ".join(santos))
print("órdenes guardadas:", len(sello["beru"]["ordenes_preparadas"]))
print("cierres pendientes:", sum(len(v) for v in sello["beru"]["por_enviar"].values()))
print("Igris guardado:", "igris" in sello)
'@ | .venv\Scripts\python -
```

El resultado esperado es: 12 santos, USTC, DIA, MAVIA, WCT, EDU, MAV, SONIC,
MOCA, AVNT, ZKC, XVG y BMNR; 75 órdenes guardadas; 3 cierres pendientes de ZKC;
Igris guardado.

Si la lectura falla o muestra 0 santos, no despertar el ejército. Volver a copiar
el sello de la foto.

## 6. Despertar el ejército

Desde la carpeta del ejército, en Mac:

```bash
.venv/bin/python -u arise.py
```

En Windows:

```powershell
.venv\Scripts\python -u arise.py
```

Dejar esa terminal abierta. Al despertar, Beru carga el sello y continúa con los
santos guardados. También recorre los minutos cerrados que pasaron desde las 06:38
del 22 de diciembre, último minuto caminado en la foto. Con las manos abiertas,
los hechos de esos minutos y los 3 cierres pendientes de ZKC pueden enviarse a MEXC.
Eso forma parte de continuar desde donde se quedó.

Para ver el panel oficial, abrir otra terminal en la misma carpeta:

En Mac:

```bash
.venv/bin/python panel-oficial/servir.py
```

En Windows:

```powershell
.venv\Scripts\python panel-oficial\servir.py
```

El panel se abre en `http://127.0.0.1:8790`.

## 7. Qué revisar después del despertar

Confirmar que MEXC permite leer la cuenta desde la lap de Fres y que no aparece
el rechazo de dirección no autorizada.

Confirmar que el panel muestra los 12 santos de la foto y que Beru sigue avanzando
desde el último minuto guardado.

Revisar en MEXC las posiciones y las órdenes abiertas. La foto guarda el estado
del ejército a las 06:39; desde la otra laptop MEXC rechazó la lectura de la cuenta,
así que esa foto no confirma por sí sola las posiciones reales actuales.

La laptop debe permanecer encendida, sin suspenderse, para que el ejército siga corriendo.

## Qué no hacer

No cerrar las posiciones de MEXC para reiniciar.

No usar el apagado del panel que cierra posiciones, porque además puede descartar
el sello de continuación.

No borrar `data/sello_papel_mexc.pkl` después de restaurarlo.

No subir `.env` ni las llaves a GitHub.

No despertar dos ejércitos a la vez sobre la misma cuenta.
