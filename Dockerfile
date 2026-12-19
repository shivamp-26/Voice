FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ backend/
COPY data/sources.json data/report.json data/
COPY --from=web /web/dist frontend/dist
RUN useradd --create-home campus && mkdir /storage && chown campus /storage
ENV DATABASE_PATH=/storage/campus.sqlite PYTHONDONTWRITEBYTECODE=1
USER campus
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
