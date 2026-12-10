from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "viviendas_proyecto_ciencia_datos.csv"
CLEAN = DATA / "viviendas_limpias.csv"
DB = DATA / "viviendas.db"
AUDIT = ROOT / "logs" / "calidad.json"
MODEL = ROOT / "models" / "modelo_viviendas.pkl"
METRICS = ROOT / "models" / "metricas.json"
CAT = ["zona", "tipo_propiedad", "estado_propiedad"]
NUM = ["habitaciones", "banos", "metros_cuadrados", "antiguedad_anios", "parqueos"]
FEATURES = CAT + NUM
TARGET = "precio_dop"
