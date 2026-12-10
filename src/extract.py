import logging
import pandas as pd
from src.config import RAW, CAT, NUM, TARGET

def extract(path=RAW):
    df = pd.read_csv(path, encoding="utf-8-sig")
    required = ["id_vivienda", *CAT, *NUM, TARGET, "fecha_publicacion"]
    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"Faltan columnas: {sorted(missing)}")
    logging.info("Extracción: %s filas; nulos: %s; duplicados exactos: %s",
                 len(df), df.isna().sum().to_dict(), df.duplicated().sum())
    return df[required].copy()
