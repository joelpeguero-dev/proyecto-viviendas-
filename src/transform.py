import json
import logging
import numpy as np
import pandas as pd
from src.config import AUDIT, CAT, NUM, TARGET

def transform(df):
    df = df.copy()
    audit = {"filas_originales": len(df), "nulos_originales": df.isna().sum().to_dict(),
             "eliminaciones": {}, "imputaciones": {}, "correcciones": {}}

    def remove(mask, reason):
        nonlocal df
        audit["eliminaciones"][reason] = int(mask.sum())
        df = df.loc[~mask].copy()

    remove(df.duplicated(), "duplicados_exactos")
    for c in CAT:
        original = df[c].copy()
        df[c] = df[c].astype("string").str.strip()
        df[c] = df[c].replace("", pd.NA)
        audit["correcciones"][c] = int((original.notna() & original.ne(df[c]).fillna(False)).sum())

    for c in ["id_vivienda", *NUM, TARGET]:
        original = df[c].copy()
        df[c] = pd.to_numeric(df[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
        audit["correcciones"][c] = int((original.notna() & df[c].isna()).sum())

    df["fecha_publicacion"] = pd.to_datetime(df["fecha_publicacion"], format="%Y-%m-%d", errors="coerce")
    remove(df["id_vivienda"].isna() | (df["id_vivienda"] <= 0) |
           (df["id_vivienda"] % 1 != 0), "id_invalido")
    # Conflictos de ID se registran; conservamos la primera aparición.
    remove(df.duplicated(subset="id_vivienda"), "id_repetido")
    remove(df[TARGET].isna() | (df[TARGET] <= 0), "precio_nulo_o_no_positivo")
    remove(df["metros_cuadrados"].notna() & (df["metros_cuadrados"] <= 0), "area_no_positiva")
    for c in ["habitaciones", "banos", "antiguedad_anios", "parqueos"]:
        invalid = df[c].notna() & ((df[c] < 0) | (df[c] % 1 != 0))
        remove(invalid, f"{c}_invalido")
    remove(df[CAT + ["fecha_publicacion"]].isna().any(axis=1), "categoria_o_fecha_faltante")

    # Imputación para el dataset descriptivo, con trazabilidad por identificador.
    for c in NUM:
        mask = df[c].isna()
        if df[c].notna().sum() == 0:
            raise ValueError(f"No hay valores válidos de {c}")
        value = float(df[c].median())
        if c != "metros_cuadrados":
            value = int(round(value))
        audit["imputaciones"][c] = {
            "cantidad": int(mask.sum()), "valor": value,
            "ids": df.loc[mask, "id_vivienda"].astype(int).tolist()}
        df[c] = df[c].fillna(value)
    for c in ["id_vivienda", "habitaciones", "banos", "antiguedad_anios", "parqueos"]:
        df[c] = df[c].astype(int)

    df["fecha_publicacion"] = df["fecha_publicacion"].dt.strftime("%Y-%m-%d")
    df["precio_por_m2"] = (df[TARGET] / df["metros_cuadrados"]).round(2)
    if df.empty or df.isna().any().any() or df["id_vivienda"].duplicated().any():
        raise ValueError("No se cumplen las validaciones finales.")
    if not (df[[TARGET, "metros_cuadrados"]] > 0).all().all():
        raise ValueError("Precio o área no positiva.")
    audit["filas_limpias"] = len(df)
    AUDIT.parent.mkdir(exist_ok=True)
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    logging.info("Transformación: %s", json.dumps(audit, ensure_ascii=False))
    return df.reset_index(drop=True)
