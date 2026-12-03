# Pruebas del verificador de RPO

El verificador compara el objetivo de punto de recuperación con el intervalo entre el incidente y el punto validado más reciente que puede utilizarse. El reloj se compara en UTC y la decisión usa segundos sin redondear.

| Caso | Objetivo | Datos respecto al incidente | Resultado |
| --- | --- | --- | --- |
| Punto utilizable | 30 min | Puntos a 50 y 20 min antes | Seleccionó el de 20 min y cumplió el objetivo. |
| Incumplimiento | 15 min | Punto a 20 min antes | Informó un exceso de 5 min. |
| Sin punto utilizable | 30 min | Solo un punto a 10 min después | Informó que todos los puntos son posteriores. |
| Punto simultáneo con el límite | 30 min | Punto exactamente a 30 min antes | Cumplió. Un segundo adicional dio incumplimiento. |
| Zona y orden | 30 min | Horas en dos zonas, puntos desordenados y un punto posterior | Convirtió las horas a UTC, omitió el punto posterior y eligió el de 21 min antes. |

En la primera prueba con Gemini, el agente seleccionó la ruta de herramienta y Gemini presentó el veredicto, el punto elegido, el intervalo y el objetivo. Las demás pruebas se realizan con Python y se pueden reproducir con `python -X utf8 -m unittest discover -s tests -v`.

## Prueba en AWS y Telegram

El 2 de diciembre de 2026 a las 23:09, hora de Colombia, la revisión `b8e5a92` procesó el comando en Telegram desde el contenedor de AWS EC2.

```text
/rpo 30 | 2026-12-02T10:00-05:00 | 2026-12-02T09:10-05:00, 2026-12-02T09:40-05:00
```

La traza `8f5b78188fb4` registró la ruta `herramienta`, el tipo `recuperacion` y los ejemplos `recuperacion-04` y `recuperacion-03`. La operación `verificacion_rpo` eligió el punto de las 14:40 UTC para un incidente a las 15:00 UTC. El intervalo fue de 20 minutos, el objetivo de 30 y el exceso de 0. Gemini respondió desde el contenedor y la traza del chat quedó en el volumen persistente.

La comparación de diez preguntas de la entrega original corresponde al banco inicial y se conserva como evidencia experimental. Este verificador se añadió en una revisión posterior y se verificó con los casos de esta página.
