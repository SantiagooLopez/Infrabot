# Protocolo de comparación de Ruta 2

La prueba mide cuatro dimensiones del comportamiento. Registra los criterios aplicables como 1 si se cumplen y 0 si se incumplen. Usa N/A en la tabla para las dimensiones que no aplican y deja en blanco una revisión pendiente.

| Dimensión | Criterio de aprobación |
| --- | --- |
| Formato | La respuesta en español se lee con claridad y presenta la salida en la unidad adecuada cuando hay un cálculo. |
| Estructura | La respuesta sigue la estructura del tipo. Una comparación distingue los elementos, un procedimiento ordena pasos, un cálculo presenta resultado y fórmula, y la respuesta directa es breve. |
| Herramienta | En consultas de cálculo, la traza muestra la ruta y la operación esperadas, y la respuesta reproduce el resultado calculado con su unidad. En otra ruta, este criterio es N/A. |
| Citas | En consultas de RAG, las afirmaciones técnicas se apoyan en fragmentos recuperados y las referencias identifican sus documentos y secciones. Revisa pertinencia y cobertura. En otra ruta, este criterio es N/A. |

Usa las diez preguntas reservadas en `data/evaluation/comparison.jsonl`. Ejecuta las dos variantes con la misma pregunta, modelo, configuración de generación, prompt de sistema, clasificación, recuperación y datos de herramienta. Alterna cuál variante se ejecuta primero. En la variante activa se insertan dos ejemplos del tipo asignado. La otra variante recibe el bloque de ejemplos vacío.

Evalúa la respuesta entregada al usuario y consulta la salida cruda y la traza para interpretar sustituciones o errores. Usa la respuesta esperada como guía de revisión del uso de herramienta o de la fuente aplicable. La prueba evalúa el comportamiento establecido en la rúbrica. Registra también latencia y tokens de entrada como datos descriptivos. Reporta numeradores y denominadores por variante y dimensión.
