# Hallazgos analíticos y recomendaciones

Borrador generado el 2026-12-02 04:50 con los datos cargados. Revíselo en el dashboard y reescríbalo con sus palabras.

## Hallazgo 1 · Solo una parte del catálogo cumple las dos condiciones
- **Situación:** 16 de 48 categorías evaluables (33.3 %) cumplen la regla. Reúnen 444 libros (44.4 % del total).
- **Sustento:** KPI de priorizadas y cumplimiento; gráfico «Ranking por índice de valor».
- **Valores:** Humor (índice 1.015, 28062 obras, 10 libros); Poetry (índice 0.980, 113621 obras, 19 libros); Religion (índice 0.965, 171562 obras, 7 libros); Historical Fiction (índice 0.960, 7859 obras, 26 libros); Spirituality (índice 0.950, 48747 obras, 6 libros).
- **Escenario y filtros:** base, sin filtros; índice ≥ 0.8, obras ≥ 5000.
- **Limitaciones:** categorías con pocos libros producen promedios poco estables.

## Hallazgo 2 · Qué condición deja fuera a las categorías
- **Situación:** 11 categorías tienen oferta editorial suficiente pero índice de valor bajo el umbral; 10 tienen índice suficiente pero pocas obras.
- **Sustento:** gráfico de dispersión «Oferta editorial vs. valor percibido».
- **Valores:** excluidas solo por valor: History, Fantasy, Romance, Health, Philosophy, Travel; solo por obras: Adult Fiction, Erotica, Academic, Historical, Christian Fiction, Young Adult.
- **Escenario y filtros:** base, sin filtros.
- **Limitaciones:** `work_count` es un indicador aproximado de oferta editorial; no mide ventas ni demanda.

## Hallazgo 3 · La decisión es sensible a un solo precio
- **Situación:** en «Cambio que altera la decisión» sale **Childrens**.
- **Sustento:** sección «Comparación de escenarios».
- **Valores:** índice 0.8029 → 0.7992; precio medio £32.64 → £32.79; libro editado «Birdsong: A Story in Pictures»: £54.64 → £59.13.
- **Escenario y filtros:** base frente a cambia_decision, sin filtros.
- **Limitaciones:** es un cambio simulado en una copia de las fuentes, no un cambio real de mercado.

## Acción recomendada
- **Acción:** revisar primero el surtido de Humor, Poetry, Religion y vigilar el precio medio de las categorías priorizadas que estén más cerca del umbral (la más cercana: Childrens, índice 0.803).
- **Responsable:** encargado de compras y catálogo de la librería.
- **Evidencia:** hallazgos anteriores y tabla de entidades priorizadas.

## Limitaciones generales
- books.toscrape.com es un sitio ficticio de práctica: precios y valoraciones no son reales.
- No hay dimensión temporal, por lo que no se analizan tendencias.
- El análisis es descriptivo; no demuestra causalidad.
