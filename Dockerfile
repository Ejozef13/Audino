FROM python:3.12-slim
WORKDIR /app
COPY requirements-ml.txt ./
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && pip install --no-cache-dir -r requirements-ml.txt fastapi==0.121.3 uvicorn==0.38.0
COPY --chown=65534:65534 music_discovery ./music_discovery
RUN mkdir artifacts private && chown 65534:65534 artifacts private
USER 65534:65534
RUN python -m music_discovery.demo && python -m music_discovery import-events private/demo-events.json && python -m music_discovery train --cutoff 2026-01-15T00:00:00Z --output artifacts/fixture-model.npz
CMD ["uvicorn","music_discovery.api:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log"]
