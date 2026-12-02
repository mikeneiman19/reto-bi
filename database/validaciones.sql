-- Consultas independientes para contrastar el dashboard (escenario base, umbrales originales).
-- Ejecutar: docker compose exec -T db psql -U postgres -d etl_reto -f /database/validaciones.sql

-- KPI 1 a 4
SELECT escenario,
       COUNT(*) FILTER (WHERE evaluable)    AS evaluadas,
       COUNT(*) FILTER (WHERE seleccionada) AS priorizadas,
       ROUND((100.0 * COUNT(*) FILTER (WHERE seleccionada) / NULLIF(COUNT(*) FILTER (WHERE evaluable),0))::numeric, 2) AS cumplimiento_pct,
       ROUND((AVG(indice_valor) FILTER (WHERE seleccionada))::numeric, 3) AS indice_medio_priorizadas
FROM categorias_decision GROUP BY escenario ORDER BY escenario;

-- KPI 5: libros en categorías priorizadas
SELECT l.escenario, COUNT(*) AS libros_priorizados
FROM libros_limpios l JOIN categorias_decision c USING (escenario, categoria)
WHERE c.seleccionada GROUP BY l.escenario ORDER BY l.escenario;

-- Lista ordenada por escenario
SELECT escenario, ROW_NUMBER() OVER (PARTITION BY escenario ORDER BY indice_valor DESC, categoria) AS orden,
       categoria, ROUND(indice_valor::numeric, 4) AS indice, work_count
FROM categorias_decision WHERE seleccionada ORDER BY escenario, orden;

-- Simulador: cambie los dos valores y compare con la pantalla
SELECT COUNT(*) AS priorizadas_simuladas FROM categorias_decision
WHERE escenario = 'base' AND evaluable AND indice_valor >= 0.90 AND work_count >= 5000;

-- Control de duplicados por escenario
SELECT * FROM bi_cargas ORDER BY escenario;
