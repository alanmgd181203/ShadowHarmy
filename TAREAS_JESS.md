# Tareas de Jess: ajustes del ejército de papel

**Contexto**

- Repositorio: `alanmgd181203/ShadowHarmy`, rama `cursor/casa-papel-plano-14ad`, carpeta `calculadora de papel/`.
- Candado: NO MOVER Caza, Resto, Sala Roja ni lo de abajo sin permiso explícito del Monarca.
- Cortes ya autorizados por el Monarca:
  1. Enderezar la roja y la sangre (roja abajo compra; sangre arriba cierra).
  2. Auditoría `2026-12-17`: primera Oz suma peldaños (sin Oz fantasma), Oz congelada entre peldaños `0,1 %`, engorde alineado al cruce exacto (sin redondear), Sangre como orden contraria con engorde en modo neto (una sola pata), y ficha cronológica.
  3. Ajuste `2026-12-18`: incremento de engorde por defecto bajado a la mitad (`0,01` → `0,005 $` por peldaño de `0,1 %` en las tres salas; sigue editable en pantalla).
  4. Ajuste `2026-12-18`: engorde por defecto a `+0,003 $` por peldaño (`0,005` → `0,003 $` en las tres salas) y tope de Sala Roja a `0,30 $` (`0,50` → `0,30 $`, manteniendo arranque `0,20 $`; sigue editable en pantalla).
- Fuera de eso, el candado sigue activo.
- Cursor no hace cálculos a mano: los hace la calculadora.
- Trabajar solo en la casa de papel; nunca en el ejército real ni correr `arise.py`.

Son 35 puntos, en orden de prioridad.

## 1. Descargar velas de 1 minuto de todas las monedas hasta hoy, una sola descarga para los 3 exchanges, y subirlas a un Drive

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Tener las velas de 1 minuto de todas las monedas hasta el día de hoy, bajadas con una sola descarga que compartan Bybit, OKX y MEXC (no una por exchange), y ponerlas en un Drive / subirlas. Con ellas se podrá ver que el ejército se mueve bien minuto a minuto.

**Qué hay hoy:**

- La descarga sí existe, en `calculadora de papel/casa/racha.py`: funciones que piden la cinta de precios y la guardan.
- El intervalo está clavado en un día (`1D` en OKX, `Day1` en MEXC). No hay un minuto.
- Las cintas guardadas están en `calculadora de papel/rachas/`: días de agosto a octubre de 2025, más algún tramo suelto de LTC, BTC y ETH.
- Hay listas largas de nombres de monedas, pero no cintas de un minuto. Falta el minuto, falta el resto de monedas y falta llegar hasta hoy.
- OKX baja su cinta y MEXC baja otra. Bybit no baja la suya: reutiliza la de OKX y la pantalla lo dice. Siguen siendo dos descargas, no una.
- No hay código que suba nada a Drive.

**Brecha:** Parcial. La descarga de días existe. No hay velas de 1 minuto, la descarga no es una sola para los tres exchanges y no hay subida a Drive.

**Dudas:**

- «Todas» puede ser la lista entera de `monedas.json` (cientos, y además acciones) o solo los santos que se van a probar. Un minuto de todas, de meses, es un archivo enorme; conviene acotar.
- Si la cinta única es la de OKX, MEXC dejaría de usar su propio precio. El plano de hoy presume que cada casa mide con lo suyo.

## 2. Revisar que «Red nace» y «red para el engorde»

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Comprobar dos diales distintos. Red es el nivel donde, al volver el precio, se cobra o nace el siguiente peldaño. Red para el engorde es la distancia con la que se cuenta el tamaño, que puede no ser la misma. Para trabajar este punto hace falta el permiso del Monarca para abrir el candado (NO MOVER Caza, Resto, Sala Roja y lo de abajo).

**Qué hay hoy:**

- En la pantalla los dos nacen en 0,7 %.
- En `casa/caza.py` la red base es 0,007 y, si no se dice otra cosa, la del engorde copia esa misma.
- El comentario del archivo dice que en el corto se puede nacer a 0,8 y contar 0,7. Eso solo ocurre si alguien pasa los dos números a mano, como hace la prueba `pruebas/probar_caza.py`.
- La pantalla, al medir, manda los dos en 0,7.
- Cada vez que una red se toca, las dos distancias se alejan 0,1 % (`paso_red_aleja`).

**Brecha:** Parcial. Los dos diales existen y no están atados al corto.

**Nota del enderezado (doctrina del Monarca):** la roja del largo queda debajo y compra más; la sangre queda arriba y cierra. La roja expansiva nace apagada. El 0,8 del corto no se abre solo, y la primera roja larga no pasa a 0,8.

**Dudas:**

- Si el 0,8 del corto debe salir solo, sin escribirlo. El papel sigue en un solo largo.

## 3. Candado: NO MOVER Caza, Resto, Sala Roja ni lo de abajo

- [x] Acomodado *(candado activo)*

**Estado:** Candado activo — abierto solo para los cortes autorizados por el Monarca

**Qué pide:** Dejar quietas esas piezas salvo orden explícita del Monarca. Ya se cerraron cortes autorizados (roja/sangre; cirugía de caza `2026-12-17`: Oz por peldaños `0,1 %`, Sangre contraria neta y ficha cronológica; y Red expansiva `0,1 %` por defecto: largo `0,7 → 0,8 → 0,9`, corto `0,8 → 0,9 → 1,0` descontando 1 peldaño colchón por Red corta para mantener engorde `0,5 / 0,6 / 0,7`). Cualquier cambio nuevo en Caza o Sala Roja vuelve a requerir permiso del Monarca.

**Qué hay hoy:**

- Caza es el bloque de ese nombre y el oficio en `casa/caza.py`: vacío 1,2 %, sangre 1,2 %, Oz 0,2 % detrás del extremo, red que nace a 0,7 %. El botón nace prendido y se puede apagar. Solo mira el lado largo.
- Sala Roja es el color rojo de la sala del engorde (`casa/caza.py`): arranca en 0,20 dólares, suma 0,01 por cada 0,1 % y el tope del peldaño es 0,50. Amarillo es 0,30 hasta 0,80; verde, 0,50 hasta 1,00. Clasifican el tamaño de la compra, no monedas.
- Resto no existe como pieza con ese nombre. Lo más parecido, en `migracion/23_PLAN_CRECIMIENTO.md`, es «Resto Santos»: las monedas que faltan después de las primeras del pase.
- Lo de abajo, debajo de Caza en la pantalla, son la sala del engorde, Iron, el Reloj, el Fantasma y, más abajo, el escudo inverso.

**Brecha:** Es una orden de Jessica, no una traba dentro del programa. Los diales se pueden cambiar; el código no los protege.

**Dudas:**

- Si «Resto» es un bloque de la hoja o esas otras monedas.
- La hoja 2 pide revisar Caza y el Reloj: choca con el candado.

## 4. Gráfica como la del exchange, para estudiarla junto a las marcas del ejército

- [x] Hecho (corte de líneas, tramo y año de minutos)

**Estado:** Hecho este corte; Sangre y Mega después

**Qué pide:** Gráfica de exchange, con las líneas del ejército siempre visibles, un filtro de periodo simple, y la racha real de LTC sobre el año entero de velas de un minuto.

**Qué cambió:**

- La racha real lee el año de `calculadora de papel/velas_1m/datos/LTC.json` (no se sube al repo) y camina cada vela de un minuto. Si el archivo no está, lo dice y no recorta a un mes.
- La gráfica no dibuja las ~525 mil velas de golpe: el año junta cada hora, el mes junta 15 minutos, la semana y el día se ven al minuto. El estado de una hora es el del último minuto de esa hora.
- Arriba de la gráfica: un menú «Todo el año / Mes / Semana / Día» y, si hace falta, otro para elegir cuál. Al abrir se ve el año. Se quitó la barra deslizante. Siguen « ‹ › ».
- Si Oz, red, hacha o el borde quedan fuera de la escala, su precio se queda clavado en el borde (▲ o ▼). «Ver líneas» mete esos precios en la escala. Las marcas de compra, red, Iron y vaciado salen en la vela del hecho, al precio de gatillo.
- Candado: no se movió la matemática de Caza, ni Resto, ni Sala Roja, ni el fantasma.

**Hallazgo de la red (no se cambió la cuenta):**

En la captura (vela con precio ~43,6), la pantalla redondea a dos decimales: extremo 41,17, Oz 41,25, red 42,07, hueco 1,80 %. 41,25 × 1,018 no da 42,07 porque esa Oz ya no es el precio de la compra. La red se clava en la compra del momento (compra × (1 + hueco)). Si después el suelo baja, la Oz sigue al extremo y la red no se mueve. Con los números de esa vela: compra 41,3251, red 41,3251 × 1,018 = 42,0690 (se ve 42,07), Oz nueva 41,17 × 1,002 = 41,2523 (se ve 41,25). El hueco 1,80 % cuadra con 11 ventas (nace 0,7 y cada toque suma 0,1). La sangre 3,50 % cuadra con 23 compras (nace 1,2 y cada activación suma 0,1).
Además, si el fantasma está sentado —sobre todo si en el hacha la cuenta se marcó vacía— la caza no recibe las velas de después y sigue diciendo «lleno · red viva» aunque el precio ya pasó la red. No se tocó esa regla. La tarjeta ahora muestra la compra y una nota cuando los números son de antes o cuando la Oz ya no es esa compra.

**Archivos:** `casa/racha.py`, `casa/vista.py`, `casa/puerta.py`, `pantalla/index.html`, `pantalla/grafica-racha.js`, `pantalla/servir.py`, `pruebas/probar_caza.py`, `pruebas/probar_minutos.py`.

**Brecha:** Sangre y Mega como líneas quedan para otro corte. El volumen sigue en cero si la cinta no trae ese campo.

**Dudas:**

- Ninguna abierta en este corte.

## 5. «Beru debe estar ya»

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Abrir y encontrar a Beru prendido, sin un paso extra.

**Qué hay hoy:**

- El valor interno nace en «puesto», pero el bloque está oculto porque el camino inicial es la caída recta.
- Beru solo se muestra si se elige racha. Ahí el botón ya dice «Beru puesto», con caza, Iron, Reloj y fantasma prendidos.
- Igris de la racha también nace prendido. El escudo inverso de la caída recta nace apagado. Son dos interruptores distintos.

**Brecha:** Parcial.

**Dudas:**

- Si «ya» significa que la casa abra directo en racha, con Beru visible.

## 6. Red en short 0,8 (en long 0,7); el movimiento se cuenta en 0,7

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** La red del corto (apostar a que el precio baja) es 0,8 % y la del largo (apostar a que sube) es 0,7 %. El movimiento se cuenta en 0,7; solo la primera queda 0,1 arriba. La cantidad del engorde tiene que cuadrar.

**Qué hay hoy:**

- El cazador de papel no abre cortos. La red de la pantalla es 0,7 para todo.
- La prueba del corto, si se le pasan los números, nace a 0,8 y cuenta el engorde en 0,7. Después del primer toque, las dos se alejan otro 0,1, así que la segunda ya no conserva ese desfase.
- En `casa/beru.py` hay otra tabla, la del «paso del tonto», que sí distingue lados: con Oz 0,2, largo 0,7 y corto 0,8. El paso que sale de restar la Oz es 0,5 en largo y 0,6 en corto. Esa tabla clasifica la subida; no arma la orden del cazador.

**Nota del enderezado (doctrina del Monarca):** el papel sigue sin abrir el corto. La roja del largo queda en 0,7 por debajo y compra más. La expansiva nace apagada: el toque ya no aleja sola la siguiente. El 0,8 de la primera roja larga sigue en espera.

**Brecha:** Parcial, y solo en una prueba. El camino normal no lo hace.

**Dudas:**

- El 0,7 que «se contabiliza»: ¿es la distancia del engorde, o el paso 0,5 de la hoja siguiente?
- ¿El desfase de 0,1 es solo en la primera red de cada vida?

## 7. Segundo Beru de short a 0,8 del 0,6 de la última Oz; engorde 0,5, no 0,6

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Un segundo cazador corto, colocado a 0,8 % desde un nivel que está a 0,6 % de la Oz anterior, y que el tamaño use 0,5 % como paso, no 0,6 %.

**Qué hay hoy:**

- No hay un segundo Beru. Hay un solo cazador, siempre largo.
- El 0,6 sí existe, escondido: es el paso corto de la tabla del tonto (0,8 − 0,2). Nadie lo cambia a 0,5.
- El engorde en dólares de la sala roja no es 0,5 % ni 0,6 %: es 0,20 dólares de arranque y tope 0,50.

**Brecha:** No existe el segundo Beru. El 0,6 está en la tabla del tonto y contradice el 0,5 que se pide.

**Dudas:**

- «0,6 de la última Oz» puede ser «a 0,6 % de esa Oz» o «el paso viejo de 0,6, que hay que tirar». Son obras distintas.

## 8. Que Iron use los parámetros de Beru

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Que Iron no tenga sus propias distancias, sino las de Beru.

**Qué hay hoy:**

- Iron lee la clase que selló el Reloj de Beru (limpia, normal o difícil) y con eso elige su activador: 1 %, 0,7 % o 0,5 %. Esos tres diales son de Iron, en la pantalla y en `casa/iron.py`.
- No copia la red 0,7 / 0,8 ni la Oz 0,2 de Beru.
- El 1 % de ganancia sobre la masa es fijo (`_PROMESA = 0.01`).

**Brecha:** Parcial. Comparte la clase. No comparte la red ni la Oz.

**Dudas:**

- «Los parámetros»: ¿son la clase, o también red, Oz y el paso 0,5?

## 9. Revisar Caza y Beru Reloj

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Una auditoría de esos dos, no un número nuevo.

**Qué hay hoy:**

- Caza y Reloj están cableados en la racha cuando Beru va puesto.
- El Reloj no tiene botón: la nota dice que no se apaga a mano.
- La clase usa el paso del tonto, que en corto es 0,6. La caza no mira ese paso.

**Brecha:** Parcial. Existen y no están revisados contra la hoja 2.

**Dudas:**

- El candado (punto 3) dice no moverlos. Esta hoja dice revisarlos. Hay que elegir.

## 10. Beru sin Iron ni Igris al nacer (se prenden después)

- [x] Hecho (nacimiento en pantalla)

**Estado:** Hecho el nacimiento; revisar Beru con este corte

**Qué pide:** Primero revisar que Beru sirva sin legión ni inverso. Iron e Igris nacen apagados y se prenden a mano, poco a poco. Caza, Reloj y fantasma pueden ir con Beru. No es «apagar todo el paquete».

**Qué hay hoy:**

- En la pantalla, un solo mapa `NACIMIENTO_RACHA`: caza y fantasma prendidos, Reloj siempre con Beru, Iron e Igris apagados.
- Los botones de Iron e Igris siguen vivos: se prenden cuando toque el siguiente corte.
- Al apagar a Beru, el pedido sigue mandando el oficio entero apagado (caza, Iron, Igris, Reloj, fantasma).

**Brecha:** Ninguna en el nacimiento. Falta la pasada de revisión de Beru con este corte (punto 11 y auditoría).

## 11. El margen debe basarse en Beru: cuánto se pierde y gana de verdad

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Que el margen (el colchón de la cuenta) se calcule a partir de Beru y diga la ganancia y pérdida reales.

**Qué hay hoy:**

- El margen lo calculan las fórmulas de cada exchange, en `casa/bybit.py`, `casa/okx.py` y `casa/mexc.py`, sobre las posiciones que la simulación fue armando, Beru incluido, con apalancamiento y tramos de mantenimiento.
- También entra Igris si va prendido, y una segunda moneda en la caída recta.

**Brecha:** Parcial. Beru entra en la bolsa. La bolsa no es solo Beru.

**Dudas:**

- Si Igris y la segunda moneda deben salir de esa cuenta mientras se prueba.

## 12. 0,5 por cada 0,1 en rojo

- [ ] Pendiente

**Estado:** Mixto

**Qué pide:** Puede querer decir dos cosas. Tamaño: 0,50 dólares en cada paso de 0,1 % mientras la sala es roja. Distancia: el paso del engorde es 0,5 %, no el 0,6 % del corto.

**Qué hay hoy:**

- Si es tamaño: hoy el rojo arranca en 0,20, suma 0,01 y solo llega a 0,50 como tope del peldaño.
- Si es distancia: ese 0,5 % es el paso largo de la tabla del tonto. El cazador no lo usa para el dólar.

**Brecha:** Contradice la sala roja de hoy, si se habla de dólares. Parcial, si se habla del paso 0,5 %.

**Dudas:**

- ¿Dólares o por ciento?
- ¿Esto rompe el candado de la Sala Roja? Jessica misma dijo no moverla.

## 13. Verificar que la calculadora sea autónoma en los cálculos

- [ ] Pendiente

**Estado:** Sin verificar

**Qué pide:** Comprobar que la calculadora haga sola todos los cálculos (el botón Medir llama a `medir` en `casa/puerta.py`) y que Cursor, el agente que programa, no esté calculando resultados por su cuenta. Si salen errores, Jessica le pide a Cursor que corrija el código; Cursor no debe hacer los cálculos, para eso está la calculadora.

**Qué hay hoy:**

- El cálculo de la pantalla existe: el botón Medir llama a `medir` en `casa/puerta.py`.
- La revisión no abrió la ventana, así que no se comprobó si la calculadora entrega todos los resultados por sí misma.

**Brecha:** Sin verificar. El camino de cálculo de la calculadora existe; falta confirmar que todo resultado sale de ahí.

## 14. (1) Beru, (2) Igris

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Ese orden de trabajo y de encendido.

**Qué hay hoy:**

- En la racha los dos pueden ir juntos.
- Igris escucha lo que Beru ya cambió de mano y solo se mueve cuando Bitcoin da su paso.
- No hay un modo «solo Beru y Igris dormido del todo» distinto de apagar el interruptor. El escudo viejo de la caída recta es otro botón y nace apagado.

**Brecha:** Parcial. El orden de escucha ya es Beru y luego el paso de BTC. No hay una cola de trabajo dentro del programa.

## 15. Igris: factor de relación (FR) y umbrales, p. ej. ±10 dólares

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Verificar que Igris sirva con un factor de relación. Desequilibrio sería la diferencia, en dólares, entre lo que Beru tiene y lo que el escudo cubre. Factor de relación, cuánto escudo toca por cada dólar de esa diferencia. Un umbral es la zona muerta: por debajo, no se mueve.

**Qué hay hoy:**

- El Igris de papel, `casa/igris.py`, no tiene factor, ni umbral, ni una zona de 10 dólares.
- Mueve el neto entero cuando BTC cruza un paso. El paso nace en 1 %. Por debajo de ese paso no hace nada, aunque el desequilibrio sea grande.

**Brecha:** No existe el factor. El paso de 1 % es otra regla.

**Dudas:**

- Los ±10 dólares: ¿son de la posición de Beru, del inverso, o de la herida del margen?

## 16. TOTAL3 contra Bitcoin: si BTC es más lento que TOTAL3, el FR es más grande

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Que el factor de relación de Igris crezca cuando BTC va más lento que TOTAL3. TOTAL3 es el índice de TradingView (`CRYPTOCAP:TOTAL3`) con la capitalización de mercado combinada de todas las criptomonedas menos Bitcoin y Ethereum: muestra cómo se mueve en conjunto el resto del mercado.

**Qué hay hoy:**

- No hay ningún indicador del mercado completo ni ninguna pieza llamada TOTAL3 en la calculadora.
- Igris de papel, en `casa/igris.py`, solo mira el paso de precio de BTC (semilla 1 %). No compara BTC con un índice de monedas.

**Brecha:** No existe.

**Dudas:**

- ¿Cómo se mide «más lento»: por el cambio porcentual de cada uno en el mismo tramo de velas?

## 17. Igris anterior: 1) rango de desequilibrio, 2) ±5, 3) 50 % del FR

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Tres variables del escudo viejo: un rango de desequilibrio, un ±5 y un 50 % del factor.

**Qué hay hoy:**

- Igris anterior sí está descrito, como lo que esta casa no es: el plano (`calculadora de papel/PLANO.md`) dice que el escudo viejo ponía BTC al revés de la bolsa abierta y lo multiplicaba por la relación. El de ahora solo mueve el neto que ya cambió de mano.
- Esas tres variables no están en `casa/igris.py` ni en el Igris del campamento de esta rama. Se buscó «desequilibrio» y «factor de relación» en el código, en `regalo` y en `master`: no salió esta receta.

**Brecha:** No existe en el código. El plano solo guarda la idea del escudo viejo, sin estos números.

**Dudas:**

- ±5: ¿dólares o por ciento?
- ¿50 % del factor es la cobertura máxima?
- ¿El rango es el ancho de la zona muerta?

## 18. Que el escudo funcione y sirva para cuantificar el margen

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Que el escudo de Igris funcione y se use para medir el margen.

**Qué hay hoy:**

- El escudo nuevo sí entra en la misma bolsa en Bybit y OKX, cuando Igris va prendido en la racha.
- En MEXC el inverso no bebe del lineal, y la pantalla lo dice.
- El botón «Escudo inverso» de la caída recta es el escudo viejo y nace apagado.
- El margen que se muestra es el de la casa, no un número armado solo con el escudo.

**Brecha:** Parcial.

**Dudas:**

- Cuál de los dos escudos debe cuantificar el margen.

## 19. Desactivación del escudo cuando el precio se estabiliza

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Que el escudo se desactive cuando el precio ya está estabilizado, al tocar los extremos del desequilibrio.

**Qué hay hoy:**

- No hay apagado por estabilidad ni por extremos. Igris sigue hasta que se apaga a mano, o hasta que Beru va apagado.

**Brecha:** No existe.

**Dudas:**

- Qué cuenta como «estable» (cuántas velas, qué ancho) y qué precio es el extremo.

## 20. Luego revisar el margen

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** El paso siguiente, después del escudo.

**Qué hay hoy:**

- El margen ya se calcula en cada medición, con o sin escudo.
- No hay una revisión posterior atada a los umbrales, porque esos umbrales no están.

**Brecha:** Parcial.

## 21. Promediar las órdenes en el 10 % y agregar 1 % de ganancia (variable)

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Revisar que cada tramo (franja de subida del 10 %, por ejemplo de 0 a 10, luego de 10 a 20) promedie sus órdenes y sume 1 % de ganancia, que debe ser variable.

**Qué hay hoy:**

- Está en `casa/iron.py`, clase de la legión, y el dial «Tramo de la legión» nace en 10. Cada tramo promedia las compras que caen en su franja.
- Encima del promedio pide 1 % de la masa de ese saco. Ese 1 % está fijo.
- Lo variable es el activador de la clase, sumado después: 1, 0,7 o 0,5 puntos extra, y esos sí son diales.

**Brecha:** Parcial. El promedio y el 1 % están. El 1 % no es dial.

**Dudas:**

- Si «variable» es ese 1 %, el activador, o los dos.

## 22. La hacha es el precio promedio del 10 %; la masacre es otra cosa

- [ ] Pendiente

**Estado:** Contradice

**Qué pide:** Que la hacha sea el precio de promedio en el 10 %, como la Oz de Beru, y que solo cierre lo que ese promedio juntó. El precio de masacre es otra cosa.

**Qué hay hoy:**

- Hoy la palabra hacha no es el promedio: es el corte del fantasma, Iron vació las manos o la casa se vació (`casa/fantasma.py` y `puerta.py`).
- En Iron, el promedio es una cosa. El precio de masacre es el promedio más el 1 % de la masa. La Oz de Iron es ese precio más el activador de la clase. El comentario del código dice que la Oz no es el promedio.
- Al tocar esa Oz, el tramo se cierra entero.

**Brecha:** Contradice el vocabulario. Las piezas existen con otros nombres.

**Dudas:**

- ¿La hacha nueva es el promedio pelado, la Oz de Iron, o se queda como el corte del fantasma?
- Si cambia el nombre, el fantasma de la hoja 6 (punto 35) hay que reescribirlo con cuidado.

## 23. Mega Iron: promediar todos los Irons + 1 %; si se toca, se cierra

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Implementar un Mega Iron que promedie todos los Irons y sume 1 % de ganancia; si el precio lo toca, se cierra todo.

**Qué hay hoy:**

- El Mega está. Junta la masa de los tramos vivos.
- Pide el 1 % sobre esa masa y encima el activador, no el 1 % solo.
- Si el precio toca esa Oz, descarga todo.

**Brecha:** Parcial. Cierra todo. El más 1 % lleva el activador de la clase pegado.

**Dudas:**

- Si el Mega debe ignorar el activador y quedarse en el 1 % pelado.

## 24. Dos Irons en precio de masacre se fusionan, solo en el mismo sentido de Beru

- [ ] Pendiente

**Estado:** Mixto

**Qué pide:** Que dos Irons que coinciden en el precio de masacre se fusionen, y que la fusión solo pase mientras Beru siga ordenando en ese mismo sentido.

**Qué hay hoy:**

- Si en la misma caída varios tramos tocan su Oz, el código los fusiona y enseguida cierra el saco fusionado.
- No espera a que Beru siga comprando y no mira si la orden nueva va en el mismo sentido.
- El cazador, además, solo compra largo.

**Brecha:** Parcial la fusión. Contradice la condición del sentido.

**Dudas:**

- ¿Fusionar y seguir vivos, o fusionar y cerrar, como hace hoy?

## 25. ¿? Dólares de reducción

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** La nota trae un signo de interrogación; no queda claro qué reducción es.

**Qué hay hoy:**

- No hay un dial con ese nombre. Lo más cercano es el tamaño que Iron cierra, en monedas del tramo, y el pnl (ganancia o pérdida) de ese cierre.

**Brecha:** No existe, y la nota ya dudaba.

**Dudas:**

- Cuántos dólares se recortan, de qué bolsa y cuándo.

## 26. No puede haber fusión en grado difícil

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Que en grado difícil no haya fusión, porque al hacer una orden contraria nace un nuevo Iron.

**Qué hay hoy:**

- La fusión no pregunta la clase. Difícil solo cambia el activador (0,5 %) y, en Beru, la velocidad de la suelta.
- No hay una orden contraria que, por ser difícil, prohíba la fusión y abra un Iron nuevo.
- Un Iron nuevo nace cuando el precio cae en otra franja del 10 %, o cuando, tras un toque que no fue el Mega, Beru vuelve a comprar y el cero se corre a la Oz caída.

**Brecha:** No existe esa prohibición.

**Dudas:**

- «Orden contraria»: ¿es un corto, o una venta de Beru en la subida difícil?

## 27. Si nace un Iron nuevo, ¿qué hacer con el Mega Iron?

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Decidir si el Mega se resetea, se promedia o se deja fijo cuando nace un Iron nuevo.

**Qué hay hoy:**

- El código ya eligió una, sin interruptor: si hubo toque de tramo y no del Mega, y Beru vuelve a comprar, el Mega se vuelve a promediar con lo que sigue vivo y el cero nuevo es la Oz que cayó.
- No se pone a cero ni se queda congelado.

**Brecha:** Parcial. Hay una conducta. No hay la decisión abierta que se pide.

**Dudas:**

- Las otras dos opciones (resetear o dejar fijo) no están en el código.

## 28. Revisar el % de ganancia variable: ¿cómo hallar el ideal?

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Encontrar el por ciento de ganancia ideal para poder cerrar los Irons.

**Qué hay hoy:**

- Los activadores se pueden escribir (1, 0,7 y 0,5).
- No hay una búsqueda del «ideal». Nadie prueba varios por cientos y se queda con el que más cierra sin vaciar la cuenta.

**Brecha:** Parcial. Hay diales. No hay el estudio.

**Dudas:**

- Ideal: ¿para no liquidar, para ganar más, o para cerrar más veces?

## 29. Pedir el Mega Beru para reutilizarlo

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Reutilizar el Mega Beru.

**Qué hay hoy:**

- Mega Beru es del campamento, no de esta casa. En `migracion/22_DOCTRINA_BERU.md`, de esta rama, está en la lista de lo que se quitó.
- En la rama `regalo` queda el archivo viejo `core/beru_mega_reset.py`. La calculadora no lo importa.
- Aquí el Mega que sí camina es el Mega Iron.

**Brecha:** No existe dentro de la casa de papel. El nombre sí existe, y la doctrina dice que se sacó.

**Dudas:**

- ¿Se rescata el archivo viejo de `regalo`, o «Mega Beru» en la nota es solo el Mega Iron con otro nombre?

## 30. Otra vez el margen: ¿con qué parámetros no se liquida?

- [ ] Pendiente

**Estado:** Parcial

**Qué pide:** Saber con qué parámetros la cuenta aguanta sin liquidarse (sin que el colchón se acabe y la casa cierre la posición).

**Qué hay hoy:**

- La caída recta sabe buscar el precio donde la bolsa se vacía (`find_liquidation_threshold` en `casa/bybit.py`).
- La racha cuenta el peor aire y si en esa cinta se vació.
- No recorre sola las combinaciones de diales. El plano dejó ejemplos sueltos (10 y 80 dólares en una cinta vieja).

**Brecha:** Parcial.

**Dudas:**

- Qué diales entran en esa prueba y qué cuenta como aguantar (no vaciarse en el periodo de la prueba, o en una caída del 30 %).

## 31. Varias monedas; masa mental del Igris anterior para Beru e Igris

- [ ] Pendiente

**Estado:** Mixto

**Qué pide:** Hacer lo mismo con más de una moneda, y darle a Beru y a Igris la masa mental del Igris anterior: la costumbre vieja de mirar toda la bolsa y poner el inverso de BTC al revés, multiplicado por una relación.

**Qué hay hoy:**

- En la caída recta, una segunda moneda puede compartir el aire.
- En la racha, el plano dice que sigue siendo una moneda, más BTC si Igris camina.
- Beru no recibe esa masa mental. Igris nuevo no multiplica la bolsa por una relación.

**Brecha:** Parcial en la caída recta. No existe en la racha ni como facultad de Beru.

**Dudas:**

- Cuántas monedas, y si la relación vieja vuelve o solo se reparte el mismo margen.

## 32. Pruebas de margen moviendo variables: ¿cuántos dólares aguanta?

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Probar el margen moviendo variables para ver con cuántos dólares aguanta sin liquidar.

**Qué hay hoy:**

- No hay un barrido automático de dólares. Cada medición usa el margen que se escribe; el de la pantalla nace en 10.

**Brecha:** No existe como prueba. Se puede hacer a mano, una cifra cada vez.

**Dudas:**

- El rango de dólares y qué se considera el caso (un santo, sala roja, Igris prendido).

## 33. Filtrar qué monedas convienen: verde, amarillo, rojo, morado, negro

- [ ] Pendiente

**Estado:** No existe

**Qué pide:** Volver a filtrar las monedas por rangos y parámetros y clasificarlas en cinco colores.

**Qué hay hoy:**

- Los tres primeros colores existen, pero son la sala del engorde, elegida a mano, no una nota de la moneda.
- No hay morado ni negro. No hay un filtro que diga «esta moneda conviene».
- La lista de `monedas.json` es el catálogo de la casa, sin semáforo.

**Brecha:** No existe.

**Dudas:**

- Conviene: ¿por no liquidar, por el apalancamiento, por el spread?
- Quién asigna el color: ¿una regla fija o una corrida?

## 34. ¿Iron promedia? Tramo de legión

- [ ] Pendiente

**Estado:** Ya está

**Qué pide:** Confirmar si Iron promedia, y qué es el «tramo de legión».

**Qué hay hoy:**

- Sí promedia, por tramo.
- El dial se llama «Tramo de la legión» y nace en 10 %. Cada franja guarda las compras de Beru o de la caza que cayeron ahí y su promedio.
- La primera compra fija el cero. Las siguientes entran en la franja que les toque por el precio.

**Brecha:** Ya está, con la regla de hoy.

**Dudas:**

- Si el promedio debe ser solo de esa franja (como ahora) o de todo lo abierto.

## 35. El modo fantasma es para que Beru no haga nada

- [ ] Pendiente

**Estado:** Contradice

**Qué pide:** Un modo fantasma que deje quieto a Beru.

**Qué hay hoy:**

- Choca con el fantasma que está cableado. Hoy el fantasma no apaga a Beru desde el principio: Beru caza.
- Solo después del hacha, y mientras el fantasma espera la puerta, la caza de esa vela no corre. Luego puede renacer en largo.
- No es un «Beru quieto».

**Brecha:** Contradice.

**Dudas:**

- Hoy el fantasma espera una puerta de 1,2 % después del hacha y luego la caza puede renacer. Falta que Jessica confirme si este modo debe dejar quieto a Beru del todo.
