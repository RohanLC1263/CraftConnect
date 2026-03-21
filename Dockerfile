FROM python:3.11-slim

# System dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    libsqlite3-dev \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd -m -u 1000 appuser

WORKDIR /app

# Install Python dependencies
COPY requirements_prod.txt .
RUN pip install --no-cache-dir -r requirements_prod.txt

# Copy project files
COPY --chown=appuser:appuser . .

# Copy fonts into container
COPY fonts/ /usr/share/fonts/truetype/google-fonts/

# Create all runtime writable dirs, fix SQLite, fix permissions
# This MUST run after all COPY commands
RUN mkdir -p \
    /app/data/temp \
    /app/data/temp_audio \
    /app/data/missions \
    /app/data/audio_cache \
    /app/data/audio_outputs \
    /app/data/market_cache \
    /app/data/telemetry \
    /app/data/models/whisper \
    /app/data/audio/answers \
    /app/logs \
    && rm -f /app/data/craftconnect.db \
    && rm -f /app/data/craftconnect_storage.db \
    && touch /app/data/craftconnect.db \
    && touch /app/data/craftconnect_storage.db \
    && chown -R appuser:appuser /app/data /app/logs \
    && chmod -R 755 /app/data /app/logs \
    && chmod 664 /app/data/craftconnect.db \
    && chmod 664 /app/data/craftconnect_storage.db

USER appuser

ENV CRAFT_MODEL_DIR=/app/models/vit_paintings_v1
ENV CRAFTCONNECT_DATA_DIR=/app/data
ENV ALLOW_DEGRADED_STARTUP=true
ENV USE_LOCAL_MODEL=false
ENV DEMO_MODE=false
ENV WHISPER_MODEL_SIZE=tiny
ENV PORT=8080
ENV CRAFTCONNECT_EMBEDDING_MODE=hash

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/api/health')"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
