FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    PORT=8080

WORKDIR /app

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn

COPY backend/ ./
COPY data/processed/ /data/processed/

ARG DATA_URL
RUN mkdir -p /data/processed && curl -L --fail "$DATA_URL" -o /data/processed/red_vial_lima.graphml

CMD exec gunicorn wsgi:app \
    --bind 0.0.0.0:$PORT \
    --workers 1 \
    --timeout 600