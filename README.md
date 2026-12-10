# Sistema inteligente de análisis y predicción de precios de viviendas

Proyecto final de Programación IV | Ciencia de los Datos

Solución de principio a fin para estimar precios de viviendas en pesos dominicanos (DOP), basada en el CSV entregado por el docente.

## Flujo del proyecto

```mermaid
flowchart TD
    A[CSV original] --> B[ETL: extracción, transformación y carga]
    B --> C[SQLite y CSV limpio]
    C --> D[Notebook y visualizaciones]
    C --> E[Entrenamiento de modelos]
    E --> F[Modelo Joblib]
    F --> G[API Flask]
    C --> G
    G --> H[Docker]
```

## Estructura

| Ruta | Contenido |
|---|---|
| data/ | CSV original, CSV limpio y base SQLite |
| src/ | ETL modular, entrenamiento y API |
| dags/ | Representación del ETL en Airflow |
| notebooks/ | Exploración, gráficos e interpretaciones |
| models/ | Modelo, métricas y comparación de modelos |
| visualizations/ | Cinco gráficos PNG y un HTML interactivo |
| logs/ | Registro ETL y auditoría de calidad |
| tests/ | Pruebas automatizadas y JSON de ejemplo |
| Dockerfile, docker-compose.yml | Configuración para ejecución en contenedor |

## 1. Ejecución local (Windows y PowerShell)

Abrir la carpeta del proyecto en VS Code y ejecutar desde su terminal PowerShell (en la raíz, donde está README.md).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.main
.\.venv\Scripts\python.exe -m src.train_model
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

No es necesario activar el entorno virtual; usamos directamente su ejecutable. Para el notebook, elegir el kernel de Python ubicado en `.venv/Scripts/python.exe` y pulsar Run All. El notebook ya incluye resultados obtenidos a partir del dataset entregado; el gráfico interactivo se puede abrir también en el navegador desde `visualizations/06_interactivo.html`.

## 2. Resultados de limpieza

- 281 registros originales, 11 columnas.
- Se eliminó un duplicado exacto (ID 24) y una vivienda sin precio objetivo (ID 18). No se inventó el precio faltante.
- Se imputó una habitación faltante (ID 97) con la mediana de 2 habitaciones.
- Se imputó una superficie faltante (ID 59) con la mediana de 179.5 m².
- Quedaron **279 registros**, sin nulos ni identificadores repetidos, con precios y áreas positivos.
- Se creó la variable precio_por_m2. El detalle se guarda en logs/calidad.json y logs/etl.log.
- La tabla SQLite se llama viviendas_procesadas.

Consulta de lectura ejecutada por el ETL:

```sql
SELECT zona, COUNT(*) AS viviendas, ROUND(AVG(precio_dop), 2) AS precio_promedio
FROM viviendas_procesadas
GROUP BY zona
ORDER BY precio_promedio DESC;
```

## 3. Análisis exploratorio

Seis visualizaciones con interpretaciones en el notebook. La mediana global es RD$12.33 millones y la correlación entre superficie y precio es 0.80. Piantini tiene la mediana de precio más alta de las zonas incluidas.

## 4. Modelo predictivo

Predictores: zona, tipo_propiedad, estado_propiedad, habitaciones, banos, metros_cuadrados, antiguedad_anios y parqueos. Se excluyen ID, fecha de publicación y precio_por_m2; esta última variable depende del precio objetivo y causaría fuga de información.

Se aplicó OneHotEncoder a categorías y una imputación numérica por mediana dentro del pipeline de entrenamiento. Los nulos originalmente imputados en el ETL se restauran para que la imputación del modelo se ajuste únicamente con datos de entrenamiento.

División reproducible 80/20 (223 entrenamiento, 56 prueba; semilla 42). La selección se hizo por menor MAE en validación cruzada de 5 pliegues sobre entrenamiento; la prueba se reservó para estimar el rendimiento.

| Modelo | MAE CV (DOP) | MAE prueba (DOP) | RMSE prueba (DOP) | R² prueba |
|---|---:|---:|---:|---:|
| Regresión Lineal | 1,950,117 | 1,809,379 | 2,369,040 | 0.9144 |
| Random Forest | 2,027,174 | 1,617,612 | 2,111,963 | 0.9320 |

Se seleccionó **Regresión Lineal** por el menor MAE promedio de validación cruzada y su simplicidad. Random Forest obtuvo mejores métricas en el conjunto de prueba concreto, pero ese resultado no se utilizó para cambiar la selección previamente definida. Las predicciones son estimaciones y el tamaño reducido de la muestra limita su generalización.

## 5. API Flask local

```powershell
.\.venv\Scripts\python.exe -m src.app
```

Mantener esa terminal abierta y abrir otra en la raíz para probar:

```powershell
Invoke-RestMethod http://localhost:5000/health
Invoke-RestMethod http://localhost:5000/summary
Invoke-RestMethod -Method Post -Uri http://localhost:5000/predict -ContentType "application/json" -InFile ".\tests\prediccion_ejemplo.json"
```

El JSON de ejemplo contiene los ocho predictores y la respuesta esperada incluye precio_estimado y moneda. Las solicitudes incompletas, áreas no positivas, categorías desconocidas y tipos incorrectos devuelven HTTP 400. La API está pensada para una demostración local, no para producción.

## 6. Docker

Primero detener la API local con Ctrl+C para liberar el puerto 5000. Mantener Docker Desktop iniciado.

Alternativa A (Docker Compose, recomendada):

```powershell
docker compose up --build -d
docker compose ps
docker compose logs api
```

Alternativa B (Docker directamente, sin Compose):

```powershell
docker build -t proyecto-viviendas .
docker run -d --name api-viviendas -p 127.0.0.1:5000:5000 proyecto-viviendas
```

Elegir solo una alternativa. Durante la construcción se ejecutan el ETL y el entrenamiento dentro de la imagen, de manera que el modelo y la base de datos queden disponibles sin depender del sistema local. Repetir las tres consultas PowerShell de la sección anterior. Para detener:

```powershell
docker compose down
# Si usaste docker run en lugar de Compose:
# docker rm -f api-viviendas
```

## 7. Automatización Airflow

dags/etl_viviendas_dag.py representa tres tareas dependientes: extraer → transformar → cargar. Es un DAG de Airflow 2.x con activación manual. Requiere que un entorno Airflow tenga acceso al repositorio y a sus dependencias Python; configurar PROJECT_ROOT con la raíz del proyecto. Los archivos intermedios se guardan en data/ y no se incluyen en Git. Para la ejecución local no hace falta instalar Airflow: src/main.py ejecuta el mismo flujo. El DAG se entrega como representación del proceso, no como instancia Airflow desplegada.

## 8. Reproducibilidad y limitaciones

- Python 3.11 para el usuario y Docker; las pruebas iniciales del código se realizaron en Python 3.12.
- Versiones de dependencias fijadas en requirements.txt y requirements-api.txt.
- Pruebas verificadas localmente mediante el cliente de pruebas Flask (cinco pruebas).
- La comprobación del contenedor debe hacerse con Docker Desktop en el equipo de ejecución.
- El análisis se limita al dataset entregado; no se incorporaron fuentes externas.
