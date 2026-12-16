FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY frontend/ ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 HF_HOME=/app/data/hf RAGFORGE_DATA_DIR=/app/data/chroma RAGFORGE_AUTH_DB=/app/data/users.sqlite3
COPY requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY --from=frontend /build/dist ./frontend/dist
RUN useradd --create-home --uid 10001 ragforge && mkdir -p /app/data && chown -R ragforge:ragforge /app/data
USER ragforge
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=3)"
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
