"""API del dashboard: consultas, indicadores y regla de decisión sobre las tablas del ETL."""
from pathlib import Path
from typing import List, Optional

import psycopg2
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from db import consultar

ESCENARIOS = {
    "base": "Base",
    "cambia_decision": "Cambio que altera la decisión",
    "duplicado_conserva": "Duplicado que conserva la decisión",
}
ESTADOS = ("todas", "priorizadas", "no_priorizadas", "no_evaluables")

# La regla del ETL, con los umbrales como parámetros:
#   priorizada = evaluable AND indice_valor >= umbral_valor AND work_count >= umbral_obras
SQL_CATEGORIAS = """
WITH regla AS (
    SELECT categoria, tema_ol, n_libros, precio_medio, rating_medio, work_count, indice_valor,
           evaluable, umbral_valor, umbral_obras, seleccionada AS priorizada_original,
           COALESCE(evaluable
                    AND indice_valor >= COALESCE(%(uv)s::float8, umbral_valor)
                    AND work_count  >= COALESCE(%(uo)s::float8, umbral_obras), FALSE) AS priorizada
    FROM categorias_decision
    WHERE escenario = %(escenario)s
),
ordenada AS (
    SELECT *,
           CASE WHEN priorizada THEN ROW_NUMBER() OVER
                (PARTITION BY priorizada ORDER BY indice_valor DESC, categoria) END AS orden,
           CASE WHEN priorizada_original THEN ROW_NUMBER() OVER
                (PARTITION BY priorizada_original ORDER BY indice_valor DESC, categoria) END AS orden_original
    FROM regla
)
SELECT * FROM ordenada
WHERE (%(categorias)s::text[] IS NULL OR categoria = ANY(%(categorias)s::text[]))
  AND (%(precio_max)s::float8 IS NULL OR precio_medio <= %(precio_max)s::float8)
  AND (%(rating_min)s::float8 IS NULL OR rating_medio >= %(rating_min)s::float8)
  AND (%(libros_min)s::int    IS NULL OR n_libros     >= %(libros_min)s::int)
ORDER BY priorizada DESC, orden, evaluable DESC, indice_valor DESC, categoria
"""

app = FastAPI(title="BiblioPrioriza API")


@app.exception_handler(psycopg2.Error)
def error_bd(_: Request, exc: psycopg2.Error):
    if getattr(exc, "pgcode", None) == "42P01":
        msg = "La base de datos aún no tiene las tablas del ETL. Ejecute primero el notebook."
    else:
        msg = "No se pudo consultar PostgreSQL. Revise que esté encendido y la configuración de .env."
    return JSONResponse(status_code=503, content={"detail": msg})


def validar(escenario):
    if escenario not in ESCENARIOS:
        raise HTTPException(404, "Escenario desconocido")


def filas_categorias(escenario, categorias=None, precio_max=None, rating_min=None,
                     libros_min=None, uv=None, uo=None):
    return consultar(SQL_CATEGORIAS, dict(escenario=escenario, categorias=categorias or None,
                     precio_max=precio_max, rating_min=rating_min, libros_min=libros_min, uv=uv, uo=uo))


def por_estado(filas, estado, campo="priorizada"):
    if estado == "priorizadas":
        return [f for f in filas if f[campo]]
    if estado == "no_priorizadas":
        return [f for f in filas if f["evaluable"] and not f[campo]]
    if estado == "no_evaluables":
        return [f for f in filas if not f["evaluable"]]
    return filas


def indicadores(filas, campo="priorizada"):
    evaluables = [f for f in filas if f["evaluable"]]
    sel = [f for f in filas if f[campo]]
    libros = sum(f["n_libros"] for f in filas)
    libros_sel = sum(f["n_libros"] for f in sel)
    return {
        "total": len(filas),
        "evaluadas": len(evaluables),
        "priorizadas": len(sel),
        "cumplimiento": 100 * len(sel) / len(evaluables) if evaluables else None,
        "indice_medio": sum(f["indice_valor"] for f in sel) / len(sel) if sel else None,
        "libros_priorizados": libros_sel,
        "cobertura_libros": 100 * libros_sel / libros if libros else None,
    }


def construir_dashboard(escenario, categorias=None, estado="todas", precio_max=None, rating_min=None,
                        libros_min=None, uv=None, uo=None):
    validar(escenario)
    if estado not in ESTADOS:
        raise HTTPException(422, "Estado desconocido")
    comunes = dict(categorias=categorias, precio_max=precio_max, rating_min=rating_min, libros_min=libros_min)
    universo = filas_categorias(escenario, uv=uv, uo=uo, **comunes)
    filas = por_estado(universo, estado)
    kpis = indicadores(filas)

    # Referencia: escenario base con sus umbrales originales y los mismos filtros.
    ref = indicadores(por_estado(filas_categorias("base", **comunes), estado, "priorizada_original"),
                      "priorizada_original")
    kpis["priorizadas_base"] = ref["priorizadas"]
    kpis["variacion_base"] = kpis["priorizadas"] - ref["priorizadas"]

    # Simulación: umbrales simulados frente a los originales del escenario (sin filtro de estado).
    entran = [f["categoria"] for f in universo if f["priorizada"] and not f["priorizada_original"]]
    salen = [f["categoria"] for f in universo if f["priorizada_original"] and not f["priorizada"]]
    simulacion = {
        "original": sum(f["priorizada_original"] for f in universo),
        "simulada": sum(f["priorizada"] for f in universo),
        "entran": entran, "salen": salen,
    }
    return {"kpis": kpis, "categorias": filas, "simulacion": simulacion}


def construir_comparacion(variante):
    validar(variante)
    base = {f["categoria"]: f for f in filas_categorias("base")}
    otra = {f["categoria"]: f for f in filas_categorias(variante)}
    campos = ("n_libros", "precio_medio", "rating_medio", "work_count", "indice_valor")
    filas = []
    for nombre in sorted(set(base) | set(otra)):
        b, v = base.get(nombre), otra.get(nombre)
        difiere = [c for c in campos if (b or {}).get(c) != (v or {}).get(c)]
        sb, sv = bool(b and b["priorizada_original"]), bool(v and v["priorizada_original"])
        if sv and not sb:
            efecto = "entra"
        elif sb and not sv:
            efecto = "sale"
        elif sb and sv and b["orden_original"] != v["orden_original"]:
            efecto = "cambia_posicion"
        elif difiere:
            efecto = "cambian_valores"
        else:
            efecto = "sin_cambios"
        filas.append({"categoria": nombre, "efecto": efecto, "campos_distintos": difiere, "base": b, "variante": v})

    libros = consultar("""
        SELECT COALESCE(b.product_id, v.product_id) AS product_id, COALESCE(v.titulo, b.titulo) AS titulo,
               COALESCE(v.categoria, b.categoria) AS categoria,
               b.precio_gbp AS precio_base, v.precio_gbp AS precio_variante,
               b.rating AS rating_base, v.rating AS rating_variante
        FROM (SELECT * FROM libros_limpios WHERE escenario = 'base') b
        FULL JOIN (SELECT * FROM libros_limpios WHERE escenario = %(v)s) v USING (product_id)
        WHERE b.precio_gbp IS DISTINCT FROM v.precio_gbp OR b.rating IS DISTINCT FROM v.rating
        ORDER BY 1""", {"v": variante})

    resumen = []
    for e, etiqueta in ESCENARIOS.items():
        k = indicadores(filas_categorias(e), "priorizada_original")
        carga = consultar("SELECT filas_crudas, duplicados, libros_unicos FROM bi_cargas WHERE escenario = %(e)s", {"e": e})
        resumen.append({"escenario": e, "nombre": etiqueta, **k, **(carga[0] if carga else {})})
    return {"filas": filas, "libros_distintos": libros, "resumen": resumen}


@app.get("/api/meta")
def meta():
    escenarios = consultar("""
        SELECT c.escenario, MIN(c.umbral_valor) AS umbral_valor, MIN(c.umbral_obras) AS umbral_obras,
               COUNT(*) AS categorias, MAX(c.indice_valor) AS indice_max, MAX(c.work_count) AS obras_max,
               MAX(c.precio_medio) AS precio_max, MAX(c.n_libros) AS libros_max
        FROM categorias_decision c GROUP BY c.escenario""")
    if not escenarios:
        raise HTTPException(503, "No hay datos cargados. Ejecute primero el notebook del ETL.")
    cargas = {f["escenario"]: f["cargado_en"] for f in consultar("SELECT escenario, cargado_en FROM bi_cargas")}
    for e in escenarios:
        e["nombre"] = ESCENARIOS.get(e["escenario"], e["escenario"])
        e["cargado_en"] = cargas.get(e["escenario"])
    escenarios.sort(key=lambda e: list(ESCENARIOS).index(e["escenario"]))
    categorias = [f["categoria"] for f in consultar("SELECT DISTINCT categoria FROM categorias_decision ORDER BY 1")]
    return {"escenarios": escenarios, "categorias": categorias}


@app.get("/api/dashboard")
def dashboard(escenario: str = "base", categoria: Optional[List[str]] = Query(None), estado: str = "todas",
              precio_max: Optional[float] = None, rating_min: Optional[float] = None,
              libros_min: Optional[int] = None, umbral_valor: Optional[float] = Query(None, ge=0),
              umbral_obras: Optional[float] = Query(None, ge=0)):
    return construir_dashboard(escenario, categoria, estado, precio_max, rating_min, libros_min,
                               umbral_valor, umbral_obras)


@app.get("/api/comparacion")
def comparacion(variante: str = "cambia_decision"):
    return construir_comparacion(variante)


@app.get("/api/libros")
def libros(categoria: str, escenario: str = "base"):
    validar(escenario)
    return consultar("""
        SELECT l.product_id, l.titulo, l.precio_gbp, l.rating, l.url_ficha, b.precio_gbp AS precio_base
        FROM libros_limpios l
        LEFT JOIN libros_limpios b ON b.product_id = l.product_id AND b.escenario = 'base'
        WHERE l.escenario = %(e)s AND l.categoria = %(c)s
        ORDER BY l.rating DESC, l.precio_gbp, l.titulo""", {"e": escenario, "c": categoria})


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True), name="web")
