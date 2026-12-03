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

La comparación de diez preguntas de la entrega original corresponde al banco inicial y se conserva como evidencia experimental. Este verificador se añadió en una revisión posterior y se verificó con los casos de esta página.
