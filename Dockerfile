FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libstdc++6 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r requirements.txt vosk==0.3.45
# Bundle the English recognizer for browsers without reliable Web Speech.
ADD --checksum=sha256:30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498 https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip /tmp/en.zip
RUN python -m zipfile -e /tmp/en.zip /opt && rm /tmp/en.zip && python -c "import vosk"
ENV VOSK_PATH=/opt/vosk-model-small-en-us-0.15 OPENBLAS_NUM_THREADS=1
COPY backend/ backend/
COPY data/sources.json data/report.json data/
COPY --from=web /web/dist frontend/dist
RUN useradd --create-home campus && mkdir /storage && chown campus /storage
ENV DATABASE_PATH=/storage/campus.sqlite PYTHONDONTWRITEBYTECODE=1
USER campus
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
