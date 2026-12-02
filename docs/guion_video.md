# Guion del video (4 a 5 minutos)

1. **Problema (30 s).** «Soy ___. BiblioPrioriza ayuda a decidir qué categorías de libros surtir. Los datos vienen de mi ETL: scraping de books.toscrape y JSON de Open Library, en PostgreSQL.»
2. **Arquitectura (30 s).** Mostrar el diagrama del README: navegador → FastAPI → PostgreSQL. Las credenciales quedan en el servidor.
3. **Vista general (45 s).** Leer los KPI y la señal. Explicar la regla: índice ≥ 0.80 y obras ≥ 5000.
4. **Gráficos y filtros (60 s).** Ranking y dispersión. Aplicar dos filtros, mostrar los chips activos, clic en una categoría (drill-down), volver (roll-up), restablecer.
5. **Sin resultados (15 s).** Precio máximo 0 y luego restablecer.
6. **Escenarios (60 s).** Cambio: nombrar la categoría que sale, su índice antes y después y el libro editado. Duplicado: una fila extra, un duplicado retirado, cero diferencias.
7. **Simulador (45 s).** Subir y bajar cada umbral, decir quién entra o sale, volver a los originales.
8. **Validación y cierre (30 s).** Mostrar docs/validaciones.md, leer dos hallazgos, la acción recomendada y una limitación.
