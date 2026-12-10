FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt
COPY src/ src/
COPY data/viviendas_proyecto_ciencia_datos.csv data/
RUN python -m src.main && python -m src.train_model
EXPOSE 5000
CMD ["python", "-m", "src.app"]
