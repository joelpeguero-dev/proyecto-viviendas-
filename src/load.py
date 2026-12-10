import sqlite3
import logging
import pandas as pd
from contextlib import closing
from src.config import CLEAN, DB

def load(df):
    df.to_csv(CLEAN, index=False, encoding="utf-8-sig")
    with closing(sqlite3.connect(DB)) as conn:
        with conn:
            df.to_sql("viviendas_procesadas", conn, if_exists="replace", index=False)
            conn.execute("CREATE UNIQUE INDEX idx_vivienda ON viviendas_procesadas(id_vivienda)")
        summary = pd.read_sql_query("""
            SELECT COUNT(*) AS registros, ROUND(AVG(precio_dop), 2) AS precio_promedio
            FROM viviendas_procesadas
        """, conn)
    logging.info("Carga SQLite y CSV: %s", summary.to_dict("records"))
    return summary

def query():
    with closing(sqlite3.connect(DB)) as conn:
        return pd.read_sql_query("SELECT zona, COUNT(*) AS viviendas, ROUND(AVG(precio_dop), 2) AS precio_promedio FROM viviendas_procesadas GROUP BY zona ORDER BY precio_promedio DESC", conn)
