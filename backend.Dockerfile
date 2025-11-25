# backend.Dockerfile
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential git curl && \
    rm -rf /var/lib/apt/lists/*

# Use the smaller backend requirements
COPY backend-requirements.txt .
RUN pip install -r backend-requirements.txt

# (Optional) Pre-download sentence-transformers model to avoid cold start
RUN python - <<'PY'
from sentence_transformers import SentenceTransformer
try:
    SentenceTransformer("all-MiniLM-L6-v2")
except Exception as e:
    print("Model pre-download skipped:", e)
PY

COPY app ./app
#COPY data/samples ./data/samples
RUN mkdir -p /app/data/chroma
VOLUME ["/app/data"]

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]