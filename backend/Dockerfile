# Backend image for Azure Container Apps.
# Built on the developer's machine for linux/amd64, then pushed to the registry.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# config.py resolves backend paths from its own location, so the layout under
# /app must mirror backend/ (app/ and data/ side by side).
WORKDIR /app

# Install dependencies first so this layer is cached when only code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only what the service needs. Secrets stay out of the image: .env is
# never copied, and LLM_* values are injected as Container App settings.
COPY app ./app
COPY data ./data

# Run as a non-root user. Chroma writes chroma_db/ and caches its embedding
# model under the home directory, so both must be writable.
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8080
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
