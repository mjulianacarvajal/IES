# Calidad de datos

Revisiones sobre el CSV crudo, antes de imputar o transformar.

| Revisión | Estado | Hallazgo | Decisión |
|---|---|---|---|
| Dimensiones | INFO | 907 filas × 12 columnas | Sin acción |
| Columnas esperadas | OK | Las 12 columnas esperadas están presentes | Sin acción |
| Valores nulos | OK | 0 nulos en datos crudos | Sin acción: la imputación de clean_data no modifica nada |
| Duplicados | INFO | 0 filas idénticas; 13 combinaciones país-ciudad-universidad-programa-nivel repetidas, 13 de ellas con valores distintos en matrícula, arriendo u otras columnas | Se conservan: no son copias (difieren en costos), probablemente distintas fuentes o años; promediarlas antes de comparar universidades |
| Tipos de dato | OK | Las 7 columnas numéricas son numéricas | Sin acción |
| Rangos válidos | OK | Sin negativos; arriendo, seguro, visa e índices > 0; duración positiva, con 4 programas de 1,5 o 2,5 años (válidos) | Sin acción |
| Matrícula = 0 | INFO | 103 filas (11.4%) en 10 países; principales: Germany, Greece, Denmark, Finland, Norway | Se conservan: son ceros válidos (universidades públicas sin matrícula), no datos faltantes |
| Valores atípicos (Costo_Total) | ATENCIÓN | 29 filas sobre 278,829 USD (IQR×1,5 global); por nivel: {'PhD': 18, 'Bachelor': 11}. Con IQR dentro de cada nivel: {'Bachelor': 0, 'Master': 25, 'PhD': 0} | Se marcan, no se eliminan; reportar métricas con y sin ellos. Los atípicos no son solo de PhD |
| Escala de Exchange_Rate | ATENCIÓN | Va de 0.15 a 42,150.00 (mediana 1.35): moneda local por USD, magnitudes no comparables entre países | No entra en Costo_Total; se estandariza en los modelos y no debe interpretarse como magnitud |
| Consistencia de categorías | OK | 0 valores con espacios sobrantes; variantes de mayúsculas: ninguna | Sin acción |
| Representatividad | ATENCIÓN | Los 5 países más frecuentes suman 40% de las filas (UK, Australia, USA, Canada, Germany); niveles: {'Master': 0.497, 'Bachelor': 0.327, 'PhD': 0.175}; 71 países, 622 universidades | Los promedios por país con pocas filas son poco fiables; no generalizar a toda la educación superior |
| Cobertura geográfica | OK | 563 de 563 pares país-ciudad tienen coordenadas | 19 'ciudades' que son campus o regiones se fijaron a mano |
| Definición de Costo_Total | INFO | Costo_Total = Matrícula × Años + Arriendo × 12 × Años + Seguro × Años + Visa | Es una variable derivada: modelos que usan esos mismos insumos reproducen la fórmula; su R² alto no es evidencia de patrón descubierto |

## Valores atípicos (Costo_Total > 278,829 USD)

| Country | City | University | Program | Level | Duration_Years | Costo_Total |
|---|---|---|---|---|---|---|
| USA | Stanford | Stanford University | Computer Science | PhD | 5 | 416,660 |
| USA | MIT | Massachusetts | Robotics | PhD | 5 | 413,660 |
| USA | Boston | MIT | Electrical Engineering | PhD | 5 | 408,660 |
| USA | Stanford | Stanford University | Physics | PhD | 5 | 405,660 |
| USA | Stanford | Stanford University | Computer Science | PhD | 5 | 405,660 |
| USA | Los Angeles | UCLA | Computer Engineering | PhD | 5 | 399,660 |
| USA | Baltimore | Johns Hopkins | Artificial Intelligence | PhD | 5 | 377,660 |
| USA | Seattle | University of Washington | Computer Science | PhD | 5 | 377,660 |
| USA | Seattle | University of Washington | Software Development | PhD | 5 | 377,660 |
| USA | San Diego | UC San Diego | Chemistry | PhD | 5 | 366,660 |
| USA | Ithaca | Cornell University | Computer Science | PhD | 5 | 352,660 |
| USA | Atlanta | Georgia Tech | Engineering | PhD | 5 | 349,660 |
| USA | Atlanta | Georgia Tech | Machine Learning | PhD | 5 | 349,660 |
| USA | Stanford | Stanford University | Computer Science | Bachelor | 4 | 349,360 |
| USA | Austin | UT Austin | Robotics | PhD | 5 | 343,660 |
