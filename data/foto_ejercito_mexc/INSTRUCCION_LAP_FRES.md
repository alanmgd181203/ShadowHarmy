# Instrucción para continuar el ejército en la lap de Fres

## Contexto

En la otra laptop, MEXC dejó de aceptar la conexión porque su dirección dejó de estar autorizada. El ejército de esa laptop se apagó sin cerrar las posiciones que estaban en MEXC.

Antes de apagarlo se guardó una foto del estado de Beru, Iron e Igris, de los santos y de las órdenes. Esa foto está en GitHub, en la rama `shadow-army-3.0`, dentro de la carpeta `data/foto_ejercito_mexc/`.

La lap de Fres tiene su dirección registrada en MEXC. Ahí el ejército debe continuar desde el estado guardado, con los 12 santos que ya estaban despiertos: USTC, DIA, MAVIA, WCT, EDU, MAV, SONIC, MOCA, AVNT, ZKC, XVG y BMNR.

El sello corresponde a las 06:39 del 22 de diciembre de 2026. Beru había caminado hasta el minuto de las 06:38. Guardó 75 órdenes: 7 marcadas como enviadas a MEXC, 45 marcadas como no enviadas y 23 sin esa marca. Quedaron 3 cierres de tramo de ZKC pendientes de envío. Igris estaba en marcha, en el escalón 0.

Desde la otra laptop no se pudieron consultar las posiciones reales de MEXC al tomar la foto, porque la cuenta rechazó esa dirección. La foto conserva el estado guardado por el ejército.

## Archivos de la foto

- `data/foto_ejercito_mexc/sello_papel_mexc.pkl`: el sello de continuación. Guarda los santos de Beru, Iron, las órdenes y el estado de Igris. Es el archivo que permite continuar donde se quedó el ejército.
- `data/foto_ejercito_mexc/FOTO.md`: el resumen legible de los santos, las órdenes y el estado de Igris.
- `data/foto_ejercito_mexc/estado.json`: el detalle de ese mismo estado, incluidas las órdenes guardadas.
- `data/foto_ejercito_mexc/lienzo_beru.json`: lo que el panel muestra de Beru y de sus santos.
- `data/foto_ejercito_mexc/lienzo_iron.json`: lo que el panel muestra de Iron.
- `data/foto_ejercito_mexc/lienzo_igris.json`: lo que el panel muestra de Igris.
- `data/foto_ejercito_mexc/antes_de_apagar/`: una copia de respaldo del sello y de los lienzos, tomada antes de apagar el ejército.

## Dónde colocarlos antes de despertar

Bajar los cambios de la rama `shadow-army-3.0`.

Colocar el sello de la foto en el lugar donde el ejército lo lee al despertar:

- Copiar `data/foto_ejercito_mexc/sello_papel_mexc.pkl` como `data/sello_papel_mexc.pkl`.

Para que el panel conserve lo que ya mostraban los generales, colocar también sus lienzos:

- Copiar `data/foto_ejercito_mexc/lienzo_beru.json` como `data/lienzo_beru.json`.
- Copiar `data/foto_ejercito_mexc/lienzo_iron.json` como `data/lienzo_iron.json`.
- Copiar `data/foto_ejercito_mexc/lienzo_igris.json` como `data/lienzo_igris.json`.

Si existe `data/sello_papel_mexc.descartar`, apartarlo antes de despertar. Esa marca hace que el ejército borre el sello y empiece desde cero.

Conservar el `.env` que ya tiene la lap de Fres, con las llaves de MEXC, `CASA_OPERACION=MEXC` y `MEXC_MANOS=true`. Ese archivo no está en GitHub.

Si en la lap de Fres todavía corre un ejército, detenerlo antes de colocar el sello, sin cerrar las posiciones de MEXC. Después despertar el ejército con el sello restaurado.

Al continuar, Beru recorre los minutos cerrados posteriores a las 06:38. Con las manos abiertas, puede enviar a MEXC los hechos de esos minutos y los 3 cierres pendientes de ZKC.

No cerrar las posiciones de MEXC. No usar el apagado que cierra posiciones, porque puede descartar el sello de continuación. No despertar dos ejércitos a la vez sobre la misma cuenta.
