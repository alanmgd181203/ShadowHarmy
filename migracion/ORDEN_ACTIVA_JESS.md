# ORDEN ACTIVA (única)

**Puerta oficial Jess / Cursor México.**  
Siempre el mismo path: `migracion/ORDEN_ACTIVA_JESS.md`  
Puerta única: este archivo. Sin recetas PEGAR (purgadas).

---

## 1) Arranque (obligatorio)

```
git pull origin master
```

Luego **abre solo este archivo** y ejecuta la misión de abajo.

---

## 2) Misión actual — Encender la casa de papel (auditoría visual)

**Qué es:** el Monarca mandó la **casa de papel** (calculadora aparte del campamento)
con caza engorde continuo, Iron por tramos + Mega, Igris (escudo BTC) y
**registro visual vela a vela** (margen, caza, Beru, Iron, Igris, fantasma).
Jess baja la rama, corre los sellos y abre la casa en su lap para auditar.

**Receta:** ninguna (purgadas 2026-08-20).

### Comandos exactos

```
git pull origin master
git fetch origin
git checkout cursor/casa-papel-plano-14ad
git pull origin cursor/casa-papel-plano-14ad
cd "calculadora de papel"
python pruebas/probar_caza.py
python pruebas/probar_iron.py
python pruebas/probar_reloj.py
python pruebas/probar_fantasma.py
python pantalla/abrir.py
```

Si `pantalla/abrir.py` no abre ventana sola, en otra consola:

```
cd "calculadora de papel"
python pantalla/servir.py
```

y abre el navegador en `http://127.0.0.1:8765/`.

En la pantalla: camino **Racha real**, prende Beru + Iron + Igris (y reloj/fantasma si quieres),
elige LTC (periodo con cinta), mide, y usa la **barra de paso de vela**.
Debajo deben verse los tableros vivos (margen / caza / Beru / Iron / Igris / fantasma)
y la lista de hechos de esa vela.

---

## 3) Qué NO hacer

- No encender el campamento (Beru live, arise, manos, Bridge, Bybit real).
- No tocar `.env`, secretos, pase ni ranking.
- No mezclar esta casa con el oficio vivo de Beru/Iron/Igris del ejército.
- No subir basura de disco ni commits ajenos a esta orden.
- No cambiar de rama a otra cosa salvo la indicada arriba.

---

## 4) Qué mirar al terminar

1. Los cuatro sellos (`probar_caza`, `probar_iron`, `probar_reloj`, `probar_fantasma`) sin FALLA.
2. La casa abre en el lap (ventana o `http://127.0.0.1:8765/`).
3. En una racha con Igris: gráfica LTC + BTC, paso de vela, tableros de estado + hechos.
4. Marcar **HECHO** y avisar al Monarca: sellos OK/FALLO + si los tableros se entienden al avanzar vela.

---

## 5) HECHO (Jess / Cursor marca)

- [ ] `git pull origin master` hecho
- [ ] Rama `cursor/casa-papel-plano-14ad` bajada
- [ ] Sellos caza / Iron / reloj / fantasma OK
- [ ] Casa de papel abierta en el lap
- [ ] Paso de vela + tableros revisados
- [ ] Monarca avisado

**Fecha / notas Jess:** _(vacío)_

---

*Shadow Army · puerta única · casa de papel · sin manos*
