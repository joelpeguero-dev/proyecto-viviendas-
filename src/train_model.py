import json
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from src.config import CLEAN, AUDIT, MODEL, METRICS, CAT, NUM, FEATURES, TARGET

def build_pipeline(estimator):
    prep = ColumnTransformer([
        ("categoricas", OneHotEncoder(handle_unknown="ignore"), CAT),
        ("numericas", SimpleImputer(strategy="median"), NUM)
    ])
    return Pipeline([("preprocesamiento", prep), ("regresor", estimator)])

def main():
    df = pd.read_csv(CLEAN)
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    # Restauramos los nulos originales para ajustar las medianas solamente con entrenamiento.
    # precio_por_m2 no se usa: contiene el precio que pretendemos predecir.
    for c, info in audit["imputaciones"].items():
        df.loc[df["id_vivienda"].isin(info["ids"]), c] = np.nan
    X, y = df[FEATURES], df[TARGET]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=.2, random_state=42)
    candidates = {
        "Regresión Lineal": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=1)
    }
    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    pipelines, results = {}, {}
    for name, estimator in candidates.items():
        pipe = build_pipeline(estimator)
        scores = -cross_val_score(pipe, X_train, y_train, cv=cv, scoring="neg_mean_absolute_error")
        pipe.fit(X_train, y_train)
        pred = pipe.predict(X_test)
        results[name] = {
            "MAE_CV": float(scores.mean()),
            "MAE": float(mean_absolute_error(y_test, pred)),
            "RMSE": float(root_mean_squared_error(y_test, pred)),
            "R2": float(r2_score(y_test, pred))
        }
        pipelines[name] = pipe
    winner = min(results, key=lambda name: results[name]["MAE_CV"])
    MODEL.parent.mkdir(exist_ok=True)
    joblib.dump(pipelines[winner], MODEL, compress=3)
    info = {"modelo_final": winner, "criterio": "Menor MAE promedio en validación cruzada de 5 pliegues sobre entrenamiento",
            "entrenamiento": len(X_train), "prueba": len(X_test), "sklearn": sklearn.__version__, "modelos": results}
    METRICS.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    pd.DataFrame(results).T.to_csv(MODEL.parent / "comparacion_modelos.csv")
    print(pd.DataFrame(results).T.round(2).to_string())
    print("\nModelo seleccionado:", winner)
    return info

if __name__ == "__main__":
    main()
