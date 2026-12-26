FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY mcp_server/ ./mcp_server/
COPY agent/ ./agent/
COPY scripts/ ./scripts/
COPY dataset/ ./dataset/
COPY alembic.ini .

EXPOSE 8000

CMD ["sh", "-c", "python scripts/import_dataset.py && uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
