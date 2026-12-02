# Diccionario de KPI

Granularidad base: categoría por escenario. Todos responden a escenario, categoría, estado, precio medio, valoración, número de libros y umbrales simulados.
Responsable de todos: encargado de compras y catálogo.

| KPI | Significado | Fórmula | Unidad | Referencia | Dirección | Interpretación y acción |
|---|---|---|---|---|---|---|
| Categorías evaluadas | Con tema equivalente en Open Library | COUNT donde `evaluable` | categorías | total de la selección | Mayor es mejor | Si es baja, revisar las correspondencias entre fuentes |
| Categorías priorizadas | Cumplen las dos condiciones | COUNT donde la regla es verdadera | categorías | base original | Contextual: suficientes para surtir | Define la lista a surtir |
| Cumplimiento | Proporción que cumple | priorizadas / evaluadas × 100 | % | umbrales originales | Contextual | Muy alto: regla poco exigente; muy bajo: demasiado estricta |
| Índice de valor medio | Valor percibido de lo priorizado | promedio simple de `rating_medio / precio_medio × 10` | estrellas por £10 | umbral 0.80 | Mayor es mejor | Si se acerca al umbral, vigilar precios |
| Libros priorizados | Amplitud del surtido priorizado | SUM(`n_libros`) priorizadas; % sobre libros de la selección | libros | total de libros | Mayor cobertura | Dimensiona el esfuerzo de reposición |
| Variación vs. base | Cambio frente al escenario base original | priorizadas actuales − priorizadas base (mismos filtros) | categorías | base | Cercana a 0 indica estabilidad | Si cambia, revisar qué categorías entran o salen |
