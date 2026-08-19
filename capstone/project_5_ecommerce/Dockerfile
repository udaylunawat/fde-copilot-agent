FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY data/ data/
COPY frontend/ frontend/

ENV PYTHONPATH=/app
EXPOSE 8080

CMD ["uvicorn", "backend.src.main:app", "--host", "0.0.0.0", "--port", "8080"]
