# Validación de resultados

Generado el 2026-12-02 04:50 con `backend/generar_informe.py`. El valor esperado sale de una consulta SQL independiente; el observado, de la misma función que alimenta el dashboard.

| ID | Condición evaluada | Esperado (SQL) | Observado (dashboard) | Resultado |
|---|---|---|---|---|
| V1 | KPI 1 · Categorías evaluadas (base) | 48 | 48 | ✅ Cumple |
| V2 | KPI 2 · Categorías priorizadas (base) | 16 | 16 | ✅ Cumple |
| V3 | KPI 3 · % de cumplimiento (base) | 33.333 | 33.333 | ✅ Cumple |
| V4 | KPI 4 · Índice de valor medio de las priorizadas (base) | 0.910 | 0.910 | ✅ Cumple |
| V5 | KPI 5 · Libros en categorías priorizadas (base) | 444 | 444 | ✅ Cumple |
| V6 | KPI 6 · Variación de priorizadas vs. base (cambia_decision) | -1 | -1 | ✅ Cumple |
| V7 | Escenario base: lista y orden iguales a la regla del ETL | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction, Childrens | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction, Childrens | ✅ Cumple |
| V8 | Escenario cambia_decision: lista y orden iguales a la regla del ETL | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction | ✅ Cumple |
| V9 | Escenario duplicado_conserva: lista y orden iguales a la regla del ETL | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction, Childrens | Humor, Poetry, Religion, Historical Fiction, Spirituality, Art, Mystery, Crime, Business, Science, Music, Fiction, Sequential Art, Womens Fiction, Nonfiction, Childrens | ✅ Cumple |
| V10 | Cambio de precio: categorías que salen | Childrens | Childrens | ✅ Cumple |
| V11 | Duplicado: categorías con valores distintos al base (se esperan 0) | 0 | 0 | ✅ Cumple |
| V12 | Duplicado: registros repetidos adicionales detectados por la limpieza | 1 | 1 | ✅ Cumple |
| V13 | Simulador: índice ≥ 0.72 y obras ≥ 5000 | 20 | 20 | ✅ Cumple |
| V14 | Simulador: índice ≥ 0.8 y obras ≥ 10000 | 14 | 14 | ✅ Cumple |
| V15 | Simulador: índice ≥ 1.0 y obras ≥ 2500 | 2 | 2 | ✅ Cumple |
| V16 | Filtros combinados: precio medio ≤ £40 y valoración ≥ 3 | 16 | 16 | ✅ Cumple |
| V17 | Selección sin resultados: precio medio ≤ £0 | 0 | 0 | ✅ Cumple |

## Evidencia visual
Agregue aquí capturas del dashboard en `screenshots/` (vista general, simulador y selección sin resultados).

## Consultas utilizadas

### V1. KPI 1 · Categorías evaluadas (base)
```sql
SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND evaluable
```

### V2. KPI 2 · Categorías priorizadas (base)
```sql
SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND seleccionada
```

### V3. KPI 3 · % de cumplimiento (base)
```sql
SELECT (100.0 * COUNT(*) FILTER (WHERE seleccionada) / NULLIF(COUNT(*) FILTER (WHERE evaluable),0))::float8
FROM categorias_decision WHERE escenario='base'
```

### V4. KPI 4 · Índice de valor medio de las priorizadas (base)
```sql
SELECT AVG(indice_valor)::float8 FROM categorias_decision WHERE escenario='base' AND seleccionada
```

### V5. KPI 5 · Libros en categorías priorizadas (base)
```sql
SELECT COUNT(*) FROM libros_limpios l JOIN categorias_decision c USING (escenario, categoria)
WHERE l.escenario='base' AND c.seleccionada
```

### V6. KPI 6 · Variación de priorizadas vs. base (cambia_decision)
```sql
SELECT COUNT(*) FILTER (WHERE escenario='cambia_decision' AND seleccionada)
     - COUNT(*) FILTER (WHERE escenario='base' AND seleccionada) FROM categorias_decision
```

### V7. Escenario base: lista y orden iguales a la regla del ETL
```sql
SELECT categoria FROM categorias_decision WHERE escenario='base' AND evaluable
AND indice_valor >= umbral_valor AND work_count >= umbral_obras ORDER BY indice_valor DESC, categoria
```

### V8. Escenario cambia_decision: lista y orden iguales a la regla del ETL
```sql
SELECT categoria FROM categorias_decision WHERE escenario='cambia_decision' AND evaluable
AND indice_valor >= umbral_valor AND work_count >= umbral_obras ORDER BY indice_valor DESC, categoria
```

### V9. Escenario duplicado_conserva: lista y orden iguales a la regla del ETL
```sql
SELECT categoria FROM categorias_decision WHERE escenario='duplicado_conserva' AND evaluable
AND indice_valor >= umbral_valor AND work_count >= umbral_obras ORDER BY indice_valor DESC, categoria
```

### V10. Cambio de precio: categorías que salen
```sql
SELECT categoria FROM categorias_decision b WHERE escenario='base' AND seleccionada AND NOT EXISTS
 (SELECT 1 FROM categorias_decision v WHERE v.escenario='cambia_decision' AND v.categoria=b.categoria AND v.seleccionada)
ORDER BY categoria
```

### V11. Duplicado: categorías con valores distintos al base (se esperan 0)
```sql
SELECT COUNT(*) FROM (
 (SELECT categoria,n_libros,precio_medio,rating_medio,indice_valor,seleccionada FROM categorias_decision WHERE escenario='base'
  EXCEPT SELECT categoria,n_libros,precio_medio,rating_medio,indice_valor,seleccionada FROM categorias_decision WHERE escenario='duplicado_conserva')) d
```

### V12. Duplicado: registros repetidos adicionales detectados por la limpieza
```sql
SELECT (SELECT duplicados FROM bi_cargas WHERE escenario='duplicado_conserva')
     - (SELECT duplicados FROM bi_cargas WHERE escenario='base')
```

### V13. Simulador: índice ≥ 0.72 y obras ≥ 5000
```sql
SELECT COUNT(*) FROM categorias_decision
WHERE escenario='base' AND evaluable AND indice_valor >= 0.72 AND work_count >= 5000
```

### V14. Simulador: índice ≥ 0.8 y obras ≥ 10000
```sql
SELECT COUNT(*) FROM categorias_decision
WHERE escenario='base' AND evaluable AND indice_valor >= 0.8 AND work_count >= 10000
```

### V15. Simulador: índice ≥ 1.0 y obras ≥ 2500
```sql
SELECT COUNT(*) FROM categorias_decision
WHERE escenario='base' AND evaluable AND indice_valor >= 1.0 AND work_count >= 2500
```

### V16. Filtros combinados: precio medio ≤ £40 y valoración ≥ 3
```sql
SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND precio_medio <= 40 AND rating_medio >= 3
```

### V17. Selección sin resultados: precio medio ≤ £0
```sql
SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND precio_medio <= 0
```
