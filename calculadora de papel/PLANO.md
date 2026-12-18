# Casa de papel — plano sellado antes de construir

Estado: **la pantalla ya dibuja la caída y la racha. El escritorio de este campamento tiene el sello. En la computadora del Monarca se clava abriéndolo una vez.**
Prendido, no abre el otro lado en el golpe del corte. El cero
nuevo nace solo cuando la punta respira una puerta entera.
Desde un alto, largo. Desde un bajo, este santo no abre el
corto. Apagado, la caza sigue como si el corte no lo sentara.
El reloj, si se prende, sella la clase del camino.
El campamento sigue apagado.
No hay manos, no hay Arise, no hay órdenes a la casa viva.

Este plano es el contrato de la herramienta. Si algo de aquí cambia, se cambia
aquí primero.

## Para qué es

Un Bybit de papel, con la otra casa (OKX) dentro, para perder aquí antes de
perder de verdad. El Monarca mueve los números en una pantalla. Puede lanzar
muchas simulaciones. Beru e Iron entran con el oficio del campamento que se
apagó. Igris entra con el oficio nuevo: solo el inverso de BTC, al paso de
BTC, del tamaño de lo que ya cambió de mano.

## Qué no es

- No es el ejército encendido.
- No es el escudo viejo (el que ponía BTC al revés de la bolsa abierta y la
  multiplicaba por la relación).
- No es el manto de largo y corto a la vez.
- El préstamo de spot existe en la herramienta para mirar la herida vieja.
  El ejército tres no lo usa. En la primera pantalla nace apagado.
- No promete el último centavo de la casa real. La fila de las órdenes, el
  peaje de la noche y el tramo exacto del descuento se aproximan, y la
  pantalla lo dice.

## Primera pantalla

Casillas, con este caso ya escrito para poder verlo al abrir:

| Casilla | Semilla |
|---|---|
| Aire | 10 dólares |
| Santos | 1 |
| Orden | 1 dólar |
| Paso | 1 % |
| Golpe | caída recta del 30 % |
| Escudo inverso | apagado, y un interruptor para prenderlo |

Abajo, en claro: cuánto sangra, cuánto aire queda, y en qué caída el borde
llega a vaciarse.

El Monarca puede cambiar cada casilla. Cada moneda puede caminar aparte:
un golpe fijo, o un periodo real del pasado. BTC puede ir por su propio camino.

## Oficio de Beru (el que se apagó)

Perfil de partida: **normal**. La pantalla puede cambiar los números.

- Vacío y sangre: 1,2 %
- Oz (callback): 0,2 %
- Red desde la Oz: 0,7 %
- Masa al armar: 5 dólares
- Engorde: 1 dólar cada 0,2 %
- Un vivo
- Roja, en el largo: 0,7 % por debajo de la Oz. Al tocarla compra más
- Sangre, en el largo: 1,2 % por encima de la Oz. Al tocarla apaga la roja y cierra el largo. No abre un corto
- Estirón: +0,1 % de sangre por cada 0,5 % que el frente camina desde la primera Oz. Al sonar la sangre, vuelve a cero
- Roja expansiva: apagada, como en el vivo. La primera roja del largo sigue en 0,7
- Misma vela: la sangre gana y apaga la roja que esperaba
- Subida limpia: no suelta. Sigue la caza y puede engordar
- Subida normal: suelta lo que queda a lo largo de todo el tramo hasta la
  masacre, de a décima
- Subida difícil: la misma masa, en la mitad del tramo
- La clase se sella al tocar la masacre. Lo de después no la cambia

La semilla de la pantalla (1 dólar cada 1 %) es un caso para medir el aire.
No sustituye este oficio. Las dos cosas conviven: la escalera simple, y Beru
de verdad.

## Oficio de Iron (el que se apagó)

- No abre redes y no suelta por tramos
- Mide la ganancia contra la posición abierta de ahora, no contra la pierna
  vieja ya adelgazada
- Menos de 1 %: guerra, el paso de Beru va por 1
- De 1 % a 5 %: sangre, el paso va por 2
- De 5 % en adelante: masacre, el paso va por 3
- Nace cuando el precio ya se alejó del suelo quieto: 1 % si la subida fue
  limpia, 0,7 % si fue normal, 0,5 % si fue difícil
- Desde ahí persigue. Si el precio regresa y lo toca, cierra solo lo que ya
  estaba condenado al nacer. Lo que Beru metió después se queda
- Beru no se apaga

## Oficio de Igris (el nuevo, no el viejo)

- Solo inverso de BTC. No spot
- No toca a los Santos
- Espera el paso propio de BTC (semilla: 1 %)
- Mueve solo el neto de lo que ya cambió de mano desde el paso anterior
- Subiendo, si Beru soltó moneda: largo en el inverso
- Bajando, si Beru tomó moneda: corto en el inverso
- No se pone más corto ni más largo que ese neto
- La moneda del inverso no se vende en spot. Ahí nacía el negativo invisible
- En la subida limpia el alivio es incompleto a propósito: la moneda corre más
  que BTC
- Mientras el paso de BTC no ha sonado, el inverso puede estar todavía del
  lado que pierde, y esa herida bebe del mismo aire

## Motor

Una sola bolsa de aire. El borde es de la cuenta, no de una posición sola.

Piezas que la herramienta sabe cargar, aunque la primera pantalla no las use
todas:

- Posiciones lineales (USDT o USDC)
- Posiciones inversas
- Préstamo de spot
- Descuento del colateral, por tramos
- Precios distintos por moneda

Tres preguntas que el motor contesta:

1. Estado de la cuenta: equity, aire usable, margen de mantenimiento, y el
   llenado del margen.
2. Un golpe de precios: se mueven las monedas que se pidan y se vuelve a medir.
3. Hasta dónde puede caer o subir una moneda antes de que el borde se vacíe,
   con las demás quietas o siguiéndola por una relación.

Muchas simulaciones: el mismo oficio, muchos tramos. Al final, el tramo que
más aire se llevó.

## Fórmulas — Bybit, margen unificado, cruzado

Fuente: glosario UTA de Bybit, revisión pública 2026-08-25.
Modo de la herramienta: **cross**. El portfolio margin y el aislado no entran
en la primera construcción.

- Equity = saldo + PnL de perpetuos + valor de opciones − préstamo spot
- Margin balance (cross) = saldo cruzado + PnL de perpetuos − préstamo spot,
  después del descuento de colateral
- IM de la cuenta = IM total / (margin balance − haircut loss + order loss)
- MM de la cuenta = MM total / (margin balance − haircut loss + order loss)
- Se vacía cuando el MM de la cuenta llega a 1 (100 %)

PnL lineal: largo `(mark − entrada) × tamaño`. Corto, al revés.
PnL inverso, en moneda: largo `tamaño × (1/entrada − 1/mark)`. Corto, al revés.
Valor de posición lineal: `tamaño × mark`. Inverso: `tamaño / mark`.
MM de posición: `(valor × MMR) − deducción del tramo + peaje estimado de cierre`.
El MMR sube por tramos de riesgo. No se inventa un MMR fijo para siempre:
se guarda una foto pública de los tramos y la simulación la cita. Hasta esa
foto, se usa el primer tramo y la pantalla dice que es el tramo bajo.

El descuento del colateral solo aplica a saldo positivo. El saldo negativo
cuenta al 100 %. USDT, en la práctica de estas cuentas, va sin recorte.

## Fórmulas — OKX, margen multi-moneda, cruzado

Fuente: ayuda de OKX «Multi-currency margin mode: cross margin trading»,
actualizada 2026-08-27.

- Equity de la moneda = saldo + PnL flotante + opciones − interés
- Equity ajustada = equity descontada por tramos − congelado que ya no sirve
  de margen
- Margen de mantenimiento = suma del valor de posición × MMR del tramo
- Razón de mantenimiento = equity ajustada / (MM + peaje de liquidación)
- Se vacía cuando esa razón baja a 1 (100 %) o menos

Ojo de construcción: en Bybit el 100 % es la cuenta llena de margen. En OKX
el 100 % es el aire que apenas cubre el mínimo. La pantalla no mezcla los
dos números. Dice «se vacía» y, aparte, el número de esa casa.

El PnL inverso de OKX se confirma contra la ficha del instrumento al construir
(valor de cara y multiplicador). No se asume que un contrato es un dólar.

## Caminos de precio

- Golpe fijo: la moneda cae o sube un tanto, recto, de a paso, sin rebote.
- Periodo real: velas públicas de la casa. Bybit y OKX publican las velas sin
  llave. Se guardan, para que la misma simulación se pueda repetir.
- Cada Santo puede llevar su camino. BTC el suyo.
- Dentro de una vela, para Beru, la sangre se mira antes que la Red.

## Aproximaciones que la pantalla debe mostrar

- Tramos de MMR y de descuento: foto pública, no el libro vivo de esa hora.
- Peaje de la noche: se puede prender, no nace prendido.
- No hay fila real ni llenado parcial. Una orden a mercado en la vela se toma
  al peor precio de esa vela si el oficio la dispara ahí.
- Beru, en la racha: cada décima se cobra al precio donde esa décima se
  completa. La recta se supone, porque la vela diaria no muestra el camino.
- Opciones, margen aislado y portfolio margin: fuera hasta que el plano los
  abra.
- La herida de «unos cinco dólares» en el caso semilla (un Santo, un dólar
  cada 1 %, caída recta del 30 %, sin escudo) es la cuenta lineal de las
  órdenes, no el borde de la casa. El motor tiene que volver a medirla con
  estas fórmulas. Si no da cerca de cinco, el motor está mal antes de seguir.

## Orden cuando se construya

1. Motor de Bybit en cruzado, con el caso semilla y la prueba de los cinco dólares. **Hecho.** La herida dio 5,18 y el aire quedó en 4,82. No se vació.

## Casa MEXC

Se puede. Las fórmulas están publicadas y el ejemplo oficial cierra:
aislado largo se vacía en 7 720, cruzado con 500 de aire se vacía en 7 540.

- Lineal USDT, aislado y cruzado: hecho, con tramos y con margen puesto a mano.
- Inverso: el PnL y el mantenimiento publicados ya miden el aire. La expresión
  suelta del artículo (59 327) no es la misma cifra que la condición
  aire = mantenimiento (59 307 en ese ejemplo). No se mezclan.
- El peaje del ejemplo oficial es cero. El taker vivo de BTC_USDT, leído de
  la casa, es 0,01 %, no 0,04 %.
- Spot con préstamo: fuera. Esas fórmulas no lo traen.
- Varias patas cruzadas beben del mismo aire. Una herida en una acerca el
  borde de la otra.
2. La pantalla de las casillas. **Hecho el caso:** aire, Santos, orden,
   paso, caída recta, el escudo inverso, la racha y el perfil de Beru.
3. El golpe fijo y el «hasta dónde se vacía».
4. OKX con las mismas preguntas, sin mezclar el 100 %. **Hecho en cruzado.**
   La semilla da razón 38,83. El borde, 56,69. No es el 0,03 de Bybit.
   El ejemplo público de 100 BTC y el de la cuenta de 1 445 000 cierran.
5. Velas reales, una moneda. **Hecho en LTC, cinta diaria guardada,
   de agosto a octubre de 2025.** Sin Beru, con diez dólares la puñalada
   vacía y con ochenta no. Bybit no abrió su cinta: usa los precios de OKX
   y lo dice. MEXC usa la suya.
6. Beru e Iron, primero en un Santo y un tramo. **Hecho el soltar de Beru
   y el cierre de Iron.** Con la caza apagada, la Oz de la caza no entra:
   Beru suelta desde el promedio de lo que queda. Con ochenta dólares y
   perfil normal, la puñalada deja el aire en 68,54 y al vaciar el libro
   queda en 80,60. Iron, en ese perfil, nace con la bolsa ya vacía y cierra
   cero. En limpia, con los mismos ochenta, condena la primera compra
   (0,01 monedas), la cierra al día siguiente con 0,04 de ganancia, y lo
   comprado después se queda: el peor aire queda en 58,14 y al cierre en
   89,54. Con diez dólares la puñalada igual vacía. El campo se anota
   (guerra, sangre, masacre) y la escalera no cambia de paso.
7. Igris nuevo, inverso, paso de BTC, mismo aire. **Hecho en la racha.**
   Espera el uno por ciento de BTC. En cada paso mueve solo lo que
   cambió de mano desde el anterior. Con ochenta dólares y la escalera
   sola, queda corto 59 dólares del inverso: el peor aire es 56,76
   (en la puñalada el paso todavía no había sonado, y esa herida bebe
   del mismo aire) y al cierre 90,07. Con diez dólares la puñalada
   igual vacía. Si Beru ya soltó, Igris no se queda con el corto de
   toda la bolsa: con perfil normal acaba largo 0,60 y el aire en
   80,71. En MEXC no se mezcla, porque el inverso no bebe del lineal.
   La caída recta sigue con el escudo viejo, y lo dice.
8. La caza de verdad, con el cero del viaje. **Hecho en la racha, como
   interruptor.** Apagada, la escalera no se mueve. Prendida, el santo
   de LTC caza solo hacia abajo: vacío 1,2 % bajo la apertura, Oz 0,2 %
   detrás del extremo, roja 0,7 % por debajo de esa Oz (compra más),
   sangre 1,2 % por encima (cierra el largo). La sala del engorde es la
   del semáforo, no un dólar fijo. La subida no abre la otra bolsa. El cero del
   viaje no es el promedio: una venta barata lo sube (de 95 a 96,5 en
   la prueba) y una venta cara lo baja. En la cinta, con la caza sola
   y ochenta dólares, la red deja 16,03, el peor aire queda en 80,03
   y al cierre en 96,03. La mecha de 51,35 encuentra la bolsa cerrada.
   Con diez dólares esa caza no vacía: el peor aire es 10,03 y al
   cierre 26,03. Con perfil normal, Iron e Igris, el cierre queda en
   83,85: la red gana 15,50 y la suelta de Beru deja una herida de
   12,01, porque suelta desde el quiebre y no desde el promedio.
   Igris acaba largo 3,49. El campo multiplica el dólar del engorde
   solo sobre lo que sigue abierto; con Beru apagado lo multiplicó,
   con el perfil normal el dólar siguió en uno. La oreja recién plantada
   solo mira el cierre; la que ya esperaba, la mecha. Las cifras de
   dólares de este paso nacieron con la roja invertida (arriba, vendiendo).
   Ya no miden: las vuelve a sellar la calculadora, no la mano.
9. El reloj. **Hecho, como interruptor.** Apagado, la clase la elige
   la pantalla y Beru suelta de un tramo, como en el paso 8. Prendido,
   el botón espera: la clase es la que el camino ya muestra. En la
   vela diaria mira el mínimo y después el cierre. La mecha de arriba
   no entra. Si el cierre ya pasó el suelo en un solo paso, se sella
   limpia y Beru no suelta. En esta cinta eso es lo que pasa: con la
   caza, perfil normal, Iron, Igris y el reloj, y ochenta dólares, el
   peor aire queda en 80,10 y al cierre en 97,24. La red deja 17,39.
   Iron nace con la distancia limpia, condena 0,19 y al volver cierra
   solo eso. Con diez dólares no vacía: el peor aire es 10,10 y al
   cierre 27,24. Igris acaba largo 17,31. Si se apaga el reloj, vuelven
   el 83,85 y el 79,81.
10. El fantasma, después del hacha. **Hecho, como interruptor.**
    Apagado, el corte no lo sienta. Prendido, el hacha es el cierre
    de Iron que vacía las manos, o la casa que se vacía. En ese
    golpe no se abre el otro lado. El cero nuevo espera una puerta
    de 1,2 % desde la punta. Desde un alto compra largo y, si la
    casa sigue en pie, ese cero es el nuevo despertar de la caza.
    Desde un bajo pediría corto, y este santo no lo abre.
    Con el reloj, la caza, Iron e Igris, y ochenta dólares, el hacha
    corta en 118,13, el respiro pide corto, y la caza se queda en
    10 compras: el peor aire es 80,10 y al cierre 81,90. Con diez
    dólares no vacía: 10,10 y 11,90. Si se apaga el fantasma, con
    el reloj puesto vuelven el 97,24 y el 80,10. En la escalera de
    diez dólares la casa se vacía en 51,35 y el cierre sigue en
    19,27: la cinta acaba en la punta y no hay respiro.
11. Varias monedas en el mismo aire. **Hecho en la caída recta.**
    Apagada, la cuenta sigue con una moneda: herida 5,18, aire 4,82,
    borde 56,73. Prendida, la otra trae su precio y su caída, y la
    orden es la misma. ETH quieta en 100 no suma herida y el borde de
    LTC apenas se mueve a 56,74. ETH con la misma caída del 30 % suma
    la herida: 10,36, el aire queda en -0,36 y la cuenta se vacía.
    Bybit, OKX y MEXC cruzado la aceptan. En aislado no entra: cada
    moneda guarda su aire. La racha sigue siendo de una moneda.
12. Muchos tramos y el peor.

Hasta aquí la pantalla no miente el oficio que está sentado. Con la
caza apagada, la escalera sigue siendo la escalera. Con la caza
prendida, el cero es el del viaje. La caída recta no es el Igris nuevo.
El reloj sella la clase del camino. El fantasma, si se prende, no
abre el otro lado después del hacha. La segunda moneda, si se prende
en la caída recta, comparte el aire con su propio precio.
