import math
import sqlite3
from contextlib import closing
from functools import lru_cache
import joblib
import pandas as pd
from flask import Flask, jsonify, request
from src.config import DB, MODEL, CAT, NUM, FEATURES

app = Flask(__name__)

@lru_cache(maxsize=1)
def get_model():
    return joblib.load(MODEL)

@app.get("/health")
def health():
    try:
        get_model()
        with closing(sqlite3.connect(DB)) as conn:
            conn.execute("SELECT 1 FROM viviendas_procesadas LIMIT 1").fetchone()
        return jsonify(status="ok")
    except Exception:
        return jsonify(status="error", mensaje="Modelo o base de datos no disponible"), 503

@app.get("/summary")
def summary():
    with closing(sqlite3.connect(DB)) as conn:
        row = conn.execute("""
            SELECT COUNT(*), AVG(precio_dop), MIN(precio_dop), MAX(precio_dop),
                   AVG(metros_cuadrados), AVG(precio_por_m2)
            FROM viviendas_procesadas
        """).fetchone()
    return jsonify(registros=row[0], precio_promedio=round(row[1], 2),
                   precio_minimo=row[2], precio_maximo=row[3],
                   area_promedio=round(row[4], 2), precio_m2_promedio=round(row[5], 2))

@app.post("/predict")
def predict():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Se requiere un objeto JSON"), 400
    faltantes = [c for c in FEATURES if c not in data]
    if faltantes:
        return jsonify(error="Faltan características", campos=faltantes), 400
    model = get_model()
    categories = model.named_steps["preprocesamiento"].named_transformers_["categoricas"].categories_
    values = {}
    for c, allowed in zip(CAT, categories):
        v = data[c]
        if not isinstance(v, str) or v.strip() not in allowed:
            return jsonify(error=f"{c} inválida", opciones=allowed.tolist()), 400
        values[c] = v.strip()
    for c in NUM:
        v = data[c]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            return jsonify(error=f"{c} debe ser numérico"), 400
        if v < 0 or (c == "metros_cuadrados" and v <= 0) or (c != "metros_cuadrados" and v % 1 != 0):
            return jsonify(error=f"{c} fuera de rango válido"), 400
        values[c] = v
    price = float(model.predict(pd.DataFrame([values], columns=FEATURES))[0])
    if not math.isfinite(price) or price <= 0:
        return jsonify(error="Predicción fuera del rango válido; revise las características"), 422
    return jsonify(precio_estimado=round(price, 2), moneda="DOP")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
