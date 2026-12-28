FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    ACR_DB_PATH=/app/acr_service/storage/acr_ledger.db

WORKDIR /app

COPY requirements.txt /app/acr_service/requirements.txt
RUN pip install --no-cache-dir -r /app/acr_service/requirements.txt

COPY . /app/acr_service

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["uvicorn", "acr_service.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
