# Comparación de Ruta 2

Modelo: `gemini-3.5-flash-lite`.

La columna de evaluación muestra — cuando la revisión manual sigue pendiente y N/A cuando el criterio no aplica.

| Caso | Ruta | Modo | Formato | Estructura | Herramienta | Citas | Latencia | Tokens de entrada |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | rag | sin | 1 | 1 | N/A | 1 | 899 ms | 661 |
| C01 | rag | con | 1 | 1 | N/A | 1 | 704 ms | 787 |
| C02 | rag | sin | 1 | 1 | N/A | 1 | 951 ms | 532 |
| C02 | rag | con | 1 | 1 | N/A | 1 | 1060 ms | 669 |
| C03 | rag | sin | 1 | 1 | N/A | 1 | 860 ms | 647 |
| C03 | rag | con | 1 | 1 | N/A | 1 | 989 ms | 764 |
| C04 | rag | sin | 1 | 1 | N/A | 1 | 1240 ms | 696 |
| C04 | rag | con | 1 | 1 | N/A | 1 | 1003 ms | 829 |
| C05 | rag | sin | 1 | 1 | N/A | 0 | 1219 ms | 659 |
| C05 | rag | con | 1 | 1 | N/A | 1 | 1364 ms | 791 |
| C06 | herramienta | sin | 1 | 0 | 1 | N/A | 646 ms | 360 |
| C06 | herramienta | con | 1 | 1 | 1 | N/A | 665 ms | 459 |
| C07 | herramienta | sin | 1 | 1 | 1 | N/A | 785 ms | 365 |
| C07 | herramienta | con | 1 | 1 | 1 | N/A | 1202 ms | 473 |
| C08 | herramienta | sin | 1 | 0 | 1 | N/A | 716 ms | 344 |
| C08 | herramienta | con | 1 | 1 | 1 | N/A | 1071 ms | 457 |
| C09 | herramienta | sin | 1 | 1 | 1 | N/A | 699 ms | 344 |
| C09 | herramienta | con | 1 | 1 | 1 | N/A | 797 ms | 476 |
| C10 | directa | sin | 1 | 1 | N/A | N/A | 879 ms | 265 |
| C10 | directa | con | 1 | 1 | N/A | N/A | 1123 ms | 339 |

## Totales

| Modo | Criterio | Aprobados / revisados | Aplicables |
| --- | --- | --- | --- |
| sin | formato | 10 / 10 | 10 |
| sin | estructura | 8 / 10 | 10 |
| sin | herramienta | 4 / 4 | 4 |
| sin | citas | 4 / 5 | 5 |
| con | formato | 10 / 10 | 10 |
| con | estructura | 10 / 10 | 10 |
| con | herramienta | 4 / 4 | 4 |
| con | citas | 5 / 5 | 5 |

## Observaciones

Se evaluó la salida con el validador de citas corregido. En C01, la salida original de ambas variantes contenía dos IDs válidos en un mismo corchete. Se volvió a construir la presentación desde el texto del modelo, sin llamadas nuevas. La salida original del modelo y la traza permanecen en el registro.

- C06 y C08 sin ejemplos omiten los valores de entrada en la explicación.
- C05 sin ejemplos afirma como seguro un efecto que la fuente describe como posible.

| Modo | Tokens de entrada promedio | Latencia promedio |
| --- | --- | --- |
| sin | 487.3 | 889 ms |
| con | 604.4 | 998 ms |
