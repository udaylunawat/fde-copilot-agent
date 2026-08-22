FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080

# Create non-root user for Zero-Trust container security
RUN useradd -m -u 1000 appuser

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ backend/
COPY data/ data/
COPY frontend/ frontend/

RUN chown -R appuser:appuser /app
USER appuser

ENV PYTHONPATH=/app
EXPOSE 8080

CMD ["uvicorn", "backend.src.main:app", "--host", "0.0.0.0", "--port", "8080"]
