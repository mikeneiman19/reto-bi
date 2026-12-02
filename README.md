# BiblioPrioriza · del ETL al dashboard decisional

Aplicación web de inteligencia de negocios que responde: **¿qué categorías de libros debería priorizar una librería en línea para surtir su catálogo?**
Reutiliza el ETL del «Reto ETL: dos fuentes, una decisión» (web scraping de [books.toscrape.com](https://books.toscrape.com/) + JSON de Open Library, cargado en PostgreSQL).

**Video de demostración:** _PEGAR_ENLACE_

## Problema, audiencia y objetivo
- **Audiencia:** encargado de compras y catálogo de una librería en línea.
- **Objetivo:** priorizar categorías combinando valor percibido (valoración frente a precio) y amplitud de la oferta editorial.
- **Regla:** `priorizada = evaluable AND indice_valor ≥ 0.80 AND work_count ≥ 5000`, con `indice_valor = rating_medio / precio_medio × 10`.

## Tecnologías y justificación
| Capa | Tecnología | Motivo |
|---|---|---|
| Base de datos | PostgreSQL 16 | Requisito; ya la usa el ETL |
| Backend | Python, FastAPI, psycopg2 | Mismo lenguaje del ETL, consultas parametrizadas, poco código |
| Frontend | HTML, CSS y JavaScript | Sin compilación, fácil de mantener y personalizar |
| Gráficos | Apache ECharts 5.5.1 (incluido en `frontend/vendor`) | Interactivo; funciona sin CDN |
| Despliegue | Docker Compose | Un solo comando |

## Arquitectura
```
Navegador (KPI, gráficos, filtros, simulador, tabla)
        │ HTTP / JSON
FastAPI (indicadores y regla de decisión, conexión de solo lectura)
        │ SQL parametrizado
PostgreSQL ← notebook ETL (etl/reto_etl.ipynb)
```
Las credenciales viven solo en el servidor (`.env`); el navegador nunca las recibe.

## Datos
| Tabla | Granularidad |
|---|---|
| `categorias_decision` | una categoría por escenario |
| `libros_limpios` | un libro único (`product_id`) por escenario |
| `bi_cargas` | una carga del ETL por escenario (fecha y duplicados) |

## Instalación con Docker (recomendada)
Requisitos: Docker Desktop e internet la primera vez.
```bash
cp .env.example .env          # Windows: copy .env.example .env   (cambie PGPASSWORD)
docker compose up --build -d  # crea la base, ejecuta el ETL e inicia la web
```
Abrir <http://localhost:8000>. Ver el progreso del ETL: `docker compose logs -f etl`.

Generar validaciones, hallazgos y respaldo SQL con los datos cargados:
```bash
docker compose exec web python generar_informe.py
```

## Instalación sin Docker
Requisitos: Python 3.10+ y PostgreSQL.
1. Crear la base: `CREATE DATABASE etl_reto;`
2. `python -m venv .venv` y activar (`source .venv/bin/activate`; Windows `.venv\Scripts\activate`).
3. `pip install -r etl/requirements.txt -r backend/requirements.txt`
4. Definir las variables para el notebook. PowerShell: `$env:PGPASSWORD="su_clave"; $env:PGDATABASE="etl_reto"` · Linux/macOS: `export PGPASSWORD=su_clave PGDATABASE=etl_reto`
5. Ejecutar el ETL: `cd etl` y `jupyter nbconvert --to notebook --execute --inplace reto_etl.ipynb`, luego `cd ..`
6. Copiar `.env.example` como `.env` y escribir la clave.
7. `python -m uvicorn main:app --app-dir backend --port 8000`
8. Informe y respaldo: `python backend/generar_informe.py`

## Inicializar la base solo con el respaldo
Sin ejecutar el ETL: `psql -U postgres -d etl_reto -f database/datos.sql`

## Funcionalidades
- Seis KPI, ranking, dispersión, comparación de escenarios, tabla de detalle y detalle por libro.
- Filtros por escenario, categoría, estado, precio, valoración y número de libros; restablecimiento.
- Simulador de los dos umbrales, con categorías que entran y salen. No modifica la base.
- Estados de carga, error y sin resultados; fecha de la última carga; botón de actualización (vuelve a consultar PostgreSQL). Para recargar el ETL: `docker compose run --rm etl`.

## Capturas
![Vista general](screenshots/01_general.png)
![Simulador](screenshots/02_simulador.png)
![Comparación de escenarios](screenshots/03_escenarios.png)
![Detalle](screenshots/04_detalle.png)

## Documentación
[Diseño](docs/diseno.md) · [Wireframe](docs/wireframe.png) · [Indicadores](docs/indicadores.md) · [Validaciones](docs/validaciones.md) · [Hallazgos](docs/hallazgos.md) · [Consultas SQL](database/validaciones.sql)

## Limitaciones
Los precios y valoraciones de books.toscrape.com son ficticios; no hay dimensión temporal; el análisis es descriptivo.
