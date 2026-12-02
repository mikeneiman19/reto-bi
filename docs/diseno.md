# Diseño del dashboard

| Elemento | Definición |
|---|---|
| Audiencia | Encargado de compras y catálogo de una librería en línea |
| Decisión | Qué categorías priorizar para surtir el catálogo |
| Alcance | Táctico |
| Frecuencia | Antes de cada ciclo de reposición y cada vez que se actualice el ETL |

## Preguntas de negocio
1. ¿Qué categorías cumplen la regla y en qué orden conviene atenderlas?
2. ¿Qué condición (valor percibido u oferta editorial) deja fuera a las demás?
3. ¿Qué tan sensible es la decisión a cambios en los datos o en los umbrales?

## Componentes y justificación
| Componente | Pregunta | Por qué esta forma |
|---|---|---|
| Barras ordenadas (ranking) | 1 | Compara entidades y muestra la distancia al umbral |
| Dispersión obras vs. índice (escala logarítmica) | 2 | Relaciona las dos variables de la regla; los cuadrantes muestran qué falla |
| Barras agrupadas base vs. variante | 3 | Comparación directa categoría por categoría, sin sumar escenarios |
| Barras de valoraciones (detalle) | 1 | Distribución dentro de la categoría elegida |
| Tabla | 1 y 2 | Valores exactos y prioridad |
| Simulador | 3 | Sensibilidad a los umbrales |

No hay gráficos de tendencia porque los datos no tienen una dimensión temporal.

## Operaciones OLAP
| Operación | Interacción |
|---|---|
| Slice | Elegir un escenario |
| Dice | Combinar categoría, estado, precio, valoración y número de libros |
| Drill-down | Clic en una categoría (barra, punto o fila) para ver sus libros |
| Roll-up | «Volver a la vista general» o «Restablecer»: los KPI agregan todas las categorías |

## Colores
Azul = priorizada o variante; gris = no priorizada o base; verde = entra; rojo = sale. Los estados llevan además texto, símbolo o forma.
