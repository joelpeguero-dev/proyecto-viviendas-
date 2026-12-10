import unittest
import sqlite3
import pandas as pd
from contextlib import closing
from src.app import app
from src.config import DB, CLEAN, FEATURES

class TestProyecto(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.payload = {"zona": "Naco", "tipo_propiedad": "Apartamento",
                        "estado_propiedad": "Bueno", "habitaciones": 3,
                        "banos": 2, "metros_cuadrados": 150,
                        "antiguedad_anios": 10, "parqueos": 1}

    def test_datos(self):
        df = pd.read_csv(CLEAN)
        self.assertEqual(len(df), 279)
        self.assertFalse(df.isna().any().any())
        self.assertTrue(df.id_vivienda.is_unique)
        self.assertTrue((df[["precio_dop", "metros_cuadrados"]] > 0).all().all())
        with closing(sqlite3.connect(DB)) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM viviendas_procesadas").fetchone()[0], len(df))

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["status"], "ok")

    def test_summary(self):
        response = self.client.get("/summary")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["registros"], 279)

    def test_predict(self):
        response = self.client.post("/predict", json=self.payload)
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json["precio_estimado"], 0)

    def test_predict_invalido(self):
        for data in [{}, {**self.payload, "metros_cuadrados": 0},
                     {**self.payload, "zona": "Desconocida"}, {**self.payload, "habitaciones": "tres"}]:
            with self.subTest(data=data):
                self.assertEqual(self.client.post("/predict", json=data).status_code, 400)

if __name__ == "__main__":
    unittest.main()
