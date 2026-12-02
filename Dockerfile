FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PORT=8080

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY backend/ ./
COPY data/processed/nodos_establecimientos_lima.csv ./data/processed/
COPY data/processed/aristas_rutas_modeladas.csv ./data/processed/
COPY data/processed/establecimientos_contraste_vial.csv ./data/processed/
COPY data/processed/red_vial_lima_compact.pkl.gz ./data/processed/

CMD exec gunicorn wsgi:app \
    --bind 0.0.0.0:$PORT \
    --workers 1 \
    --timeout 600