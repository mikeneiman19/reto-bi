"""Genera, a partir de los datos REALES cargados en PostgreSQL:
   docs/validaciones.md, docs/hallazgos.md y database/datos.sql
Uso:  python backend/generar_informe.py
"""
from datetime import datetime
from pathlib import Path

import psycopg2.extensions

from db import conexion, consultar
from main import construir_comparacion, construir_dashboard

RAIZ = Path(__file__).resolve().parent.parent


def uno(sql, **p):
    return list(consultar(sql, p)[0].values())[0]


def num(x, d=3):
    return "sin datos" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def igual(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) < 1e-9


def validaciones():
    filas, bloques = [], []

    def probar(condicion, sql, esperado, observado):
        ok = igual(esperado, observado) if not isinstance(esperado, (list, str)) else esperado == observado
        n = len(filas) + 1
        filas.append(f"| V{n} | {condicion} | {num(esperado) if not isinstance(esperado, list) else ', '.join(esperado) or '(ninguna)'} "
                     f"| {num(observado) if not isinstance(observado, list) else ', '.join(observado) or '(ninguna)'} "
                     f"| {'✅ Cumple' if ok else '❌ No cumple'} |")
        bloques.append(f"### V{n}. {condicion}\n```sql\n{sql.strip()}\n```")
        return ok

    k = construir_dashboard("base")["kpis"]
    q = "SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND evaluable"
    probar("KPI 1 · Categorías evaluadas (base)", q, uno(q), k["evaluadas"])
    q = "SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND seleccionada"
    probar("KPI 2 · Categorías priorizadas (base)", q, uno(q), k["priorizadas"])
    q = """SELECT (100.0 * COUNT(*) FILTER (WHERE seleccionada) / NULLIF(COUNT(*) FILTER (WHERE evaluable),0))::float8
FROM categorias_decision WHERE escenario='base'"""
    probar("KPI 3 · % de cumplimiento (base)", q, uno(q), k["cumplimiento"])
    q = "SELECT AVG(indice_valor)::float8 FROM categorias_decision WHERE escenario='base' AND seleccionada"
    probar("KPI 4 · Índice de valor medio de las priorizadas (base)", q, uno(q), k["indice_medio"])
    q = """SELECT COUNT(*) FROM libros_limpios l JOIN categorias_decision c USING (escenario, categoria)
WHERE l.escenario='base' AND c.seleccionada"""
    probar("KPI 5 · Libros en categorías priorizadas (base)", q, uno(q), k["libros_priorizados"])
    q = """SELECT COUNT(*) FILTER (WHERE escenario='cambia_decision' AND seleccionada)
     - COUNT(*) FILTER (WHERE escenario='base' AND seleccionada) FROM categorias_decision"""
    probar("KPI 6 · Variación de priorizadas vs. base (cambia_decision)", q, uno(q),
           construir_dashboard("cambia_decision")["kpis"]["variacion_base"])

    for e in ("base", "cambia_decision", "duplicado_conserva"):
        q = f"""SELECT categoria FROM categorias_decision WHERE escenario='{e}' AND evaluable
AND indice_valor >= umbral_valor AND work_count >= umbral_obras ORDER BY indice_valor DESC, categoria"""
        probar(f"Escenario {e}: lista y orden iguales a la regla del ETL", q,
               [f["categoria"] for f in consultar(q)],
               [f["categoria"] for f in construir_dashboard(e, estado="priorizadas")["categorias"]])

    cambia = construir_comparacion("cambia_decision")["filas"]
    q = """SELECT categoria FROM categorias_decision b WHERE escenario='base' AND seleccionada AND NOT EXISTS
 (SELECT 1 FROM categorias_decision v WHERE v.escenario='cambia_decision' AND v.categoria=b.categoria AND v.seleccionada)
ORDER BY categoria"""
    probar("Cambio de precio: categorías que salen", q, [f["categoria"] for f in consultar(q)],
           [f["categoria"] for f in cambia if f["efecto"] == "sale"])
    dup = construir_comparacion("duplicado_conserva")
    q = """SELECT COUNT(*) FROM (
 (SELECT categoria,n_libros,precio_medio,rating_medio,indice_valor,seleccionada FROM categorias_decision WHERE escenario='base'
  EXCEPT SELECT categoria,n_libros,precio_medio,rating_medio,indice_valor,seleccionada FROM categorias_decision WHERE escenario='duplicado_conserva')) d"""
    probar("Duplicado: categorías con valores distintos al base (se esperan 0)", q, uno(q),
           sum(f["efecto"] != "sin_cambios" for f in dup["filas"]))
    q = """SELECT (SELECT duplicados FROM bi_cargas WHERE escenario='duplicado_conserva')
     - (SELECT duplicados FROM bi_cargas WHERE escenario='base')"""
    r = {x["escenario"]: x for x in dup["resumen"]}
    probar("Duplicado: registros repetidos adicionales detectados por la limpieza", q, uno(q),
           r["duplicado_conserva"]["duplicados"] - r["base"]["duplicados"])

    meta = consultar("SELECT MIN(umbral_valor) v, MIN(umbral_obras) o FROM categorias_decision WHERE escenario='base'")[0]
    for fv, fo in ((0.9, 1.0), (1.0, 2.0), (1.25, 0.5)):
        uv, uo = round(meta["v"] * fv, 4), round(meta["o"] * fo)
        q = f"""SELECT COUNT(*) FROM categorias_decision
WHERE escenario='base' AND evaluable AND indice_valor >= {uv} AND work_count >= {uo}"""
        probar(f"Simulador: índice ≥ {uv} y obras ≥ {uo}", q, uno(q),
               construir_dashboard("base", uv=uv, uo=uo)["kpis"]["priorizadas"])

    q = "SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND precio_medio <= 40 AND rating_medio >= 3"
    probar("Filtros combinados: precio medio ≤ £40 y valoración ≥ 3", q, uno(q),
           construir_dashboard("base", precio_max=40, rating_min=3)["kpis"]["total"])
    q = "SELECT COUNT(*) FROM categorias_decision WHERE escenario='base' AND precio_medio <= 0"
    probar("Selección sin resultados: precio medio ≤ £0", q, uno(q),
           construir_dashboard("base", precio_max=0)["kpis"]["total"])

    texto = (f"# Validación de resultados\n\nGenerado el {datetime.now():%Y-%m-%d %H:%M} con `backend/generar_informe.py`. "
             "El valor esperado sale de una consulta SQL independiente; el observado, de la misma función que alimenta el dashboard.\n\n"
             "| ID | Condición evaluada | Esperado (SQL) | Observado (dashboard) | Resultado |\n|---|---|---|---|---|\n"
             + "\n".join(filas)
             + "\n\n## Evidencia visual\nAgregue aquí capturas del dashboard en `screenshots/` (vista general, simulador y selección sin resultados).\n\n"
             "## Consultas utilizadas\n\n" + "\n\n".join(bloques) + "\n")
    (RAIZ / "docs" / "validaciones.md").write_text(texto, encoding="utf-8")
    fallos = sum("❌" in f for f in filas)
    print(f"docs/validaciones.md: {len(filas)} pruebas, {fallos} fallidas")


def hallazgos():
    d = construir_dashboard("base")
    k = d["kpis"]
    sel = [f for f in d["categorias"] if f["priorizada"]]
    top = sel[:5]
    c = construir_comparacion("cambia_decision")
    sale = [f for f in c["filas"] if f["efecto"] == "sale"]
    uv = sel[0]["umbral_valor"] if sel else d["categorias"][0]["umbral_valor"]
    uo = sel[0]["umbral_obras"] if sel else d["categorias"][0]["umbral_obras"]
    bajo_valor = [f for f in d["categorias"] if f["evaluable"] and not f["priorizada"] and f["work_count"] >= uo and f["indice_valor"] < uv]
    bajo_obras = [f for f in d["categorias"] if f["evaluable"] and not f["priorizada"] and f["work_count"] < uo and f["indice_valor"] >= uv]
    t = [f"# Hallazgos analíticos y recomendaciones\n\nBorrador generado el {datetime.now():%Y-%m-%d %H:%M} con los datos cargados. "
         "Revíselo en el dashboard y reescríbalo con sus palabras.",
         f"## Hallazgo 1 · Solo una parte del catálogo cumple las dos condiciones\n"
         f"- **Situación:** {k['priorizadas']} de {k['evaluadas']} categorías evaluables ({num(k['cumplimiento'],1)} %) cumplen la regla. "
         f"Reúnen {k['libros_priorizados']} libros ({num(k['cobertura_libros'],1)} % del total).\n"
         "- **Sustento:** KPI de priorizadas y cumplimiento; gráfico «Ranking por índice de valor».\n"
         "- **Valores:** " + ("; ".join(f"{f['categoria']} (índice {f['indice_valor']:.3f}, {int(f['work_count'])} obras, {f['n_libros']} libros)" for f in top) or "ninguna categoría") + ".\n"
         f"- **Escenario y filtros:** base, sin filtros; índice ≥ {uv}, obras ≥ {uo:.0f}.\n"
         "- **Limitaciones:** categorías con pocos libros producen promedios poco estables.",
         f"## Hallazgo 2 · Qué condición deja fuera a las categorías\n"
         f"- **Situación:** {len(bajo_valor)} categorías tienen oferta editorial suficiente pero índice de valor bajo el umbral; "
         f"{len(bajo_obras)} tienen índice suficiente pero pocas obras.\n"
         "- **Sustento:** gráfico de dispersión «Oferta editorial vs. valor percibido».\n"
         f"- **Valores:** excluidas solo por valor: {', '.join(f['categoria'] for f in bajo_valor[:6]) or 'ninguna'}; "
         f"solo por obras: {', '.join(f['categoria'] for f in bajo_obras[:6]) or 'ninguna'}.\n"
         "- **Escenario y filtros:** base, sin filtros.\n"
         "- **Limitaciones:** `work_count` es un indicador aproximado de oferta editorial; no mide ventas ni demanda."]
    if sale:
        f = sale[0]
        libro = next((x for x in c["libros_distintos"] if x["categoria"] == f["categoria"]), None)
        t.append(f"## Hallazgo 3 · La decisión es sensible a un solo precio\n"
                 f"- **Situación:** en «Cambio que altera la decisión» sale **{f['categoria']}**.\n"
                 "- **Sustento:** sección «Comparación de escenarios».\n"
                 f"- **Valores:** índice {f['base']['indice_valor']:.4f} → {f['variante']['indice_valor']:.4f}; "
                 f"precio medio £{f['base']['precio_medio']:.2f} → £{f['variante']['precio_medio']:.2f}"
                 + (f"; libro editado «{libro['titulo']}»: £{libro['precio_base']:.2f} → £{libro['precio_variante']:.2f}" if libro else "") + ".\n"
                 "- **Escenario y filtros:** base frente a cambia_decision, sin filtros.\n"
                 "- **Limitaciones:** es un cambio simulado en una copia de las fuentes, no un cambio real de mercado.")
    t.append("## Acción recomendada\n"
             f"- **Acción:** revisar primero el surtido de {', '.join(f['categoria'] for f in top[:3]) or '(ninguna: revisar umbrales)'} "
             "y vigilar el precio medio de las categorías priorizadas que estén más cerca del umbral"
             + (f" (la más cercana: {sel[-1]['categoria']}, índice {sel[-1]['indice_valor']:.3f})" if sel else "") + ".\n"
             "- **Responsable:** encargado de compras y catálogo de la librería.\n"
             "- **Evidencia:** hallazgos anteriores y tabla de entidades priorizadas.\n\n"
             "## Limitaciones generales\n- books.toscrape.com es un sitio ficticio de práctica: precios y valoraciones no son reales.\n"
             "- No hay dimensión temporal, por lo que no se analizan tendencias.\n"
             "- El análisis es descriptivo; no demuestra causalidad.")
    (RAIZ / "docs" / "hallazgos.md").write_text("\n\n".join(t) + "\n", encoding="utf-8")
    print("docs/hallazgos.md generado")


def exportar_sql():
    tipos = {16: "BOOLEAN", 20: "BIGINT", 23: "INTEGER", 25: "TEXT", 701: "DOUBLE PRECISION", 1184: "TIMESTAMPTZ"}
    out = ["-- Respaldo de datos y escenarios del ETL. Restaurar: psql -d etl_reto -f database/datos.sql", "BEGIN;"]
    with conexion() as con, con.cursor() as cur:
        psycopg2.extensions.register_type(psycopg2.extensions.UNICODE, cur)
        for tabla in ("categorias_decision", "libros_limpios", "bi_cargas"):
            cur.execute(f"SELECT * FROM {tabla} ORDER BY 1, 2")
            cols = [(c.name, tipos.get(c.type_code, "TEXT")) for c in cur.description]
            filas = cur.fetchall()
            extra = ", PRIMARY KEY (escenario)" if tabla == "bi_cargas" else ""
            out.append(f"DROP TABLE IF EXISTS {tabla};")
            out.append(f"CREATE TABLE {tabla} (" + ", ".join(f'"{n}" {t}' for n, t in cols) + extra + ");")
            marca = "(" + ",".join(["%s"] * len(cols)) + ")"
            out += [f"INSERT INTO {tabla} VALUES " + cur.mogrify(marca, f).decode("utf-8") + ";" for f in filas]
    out.append("COMMIT;")
    (RAIZ / "database" / "datos.sql").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("database/datos.sql exportado")


if __name__ == "__main__":
    validaciones()
    hallazgos()
    exportar_sql()
