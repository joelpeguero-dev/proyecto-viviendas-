"""DAG para Airflow 2.x. Requiere el repositorio accesible en PROJECT_ROOT."""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from airflow import DAG
from airflow.operators.python import PythonOperator

ROOT = Path(os.environ.get("PROJECT_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT))

def extract_task():
    from src.extract import extract
    extract().to_pickle(ROOT / "data" / "extraccion_temporal.pkl")

def transform_task():
    import pandas as pd
    from src.transform import transform
    transform(pd.read_pickle(ROOT / "data" / "extraccion_temporal.pkl")).to_pickle(ROOT / "data" / "transformacion_temporal.pkl")

def load_task():
    import pandas as pd
    from src.load import load
    load(pd.read_pickle(ROOT / "data" / "transformacion_temporal.pkl"))

with DAG("etl_viviendas", start_date=datetime(2026, 1, 1, tzinfo=timezone.utc),
         schedule=None, catchup=False, max_active_runs=1, tags=["viviendas"]) as dag:
    extraer = PythonOperator(task_id="extraer", python_callable=extract_task)
    transformar = PythonOperator(task_id="transformar", python_callable=transform_task)
    cargar = PythonOperator(task_id="cargar", python_callable=load_task)
    extraer >> transformar >> cargar
