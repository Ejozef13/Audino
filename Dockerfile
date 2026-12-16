FROM python:3.12-slim AS base
WORKDIR /app
COPY requirements-ml.txt ./
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && pip install --no-cache-dir -r requirements-ml.txt scipy==1.16.3 fastapi==0.121.3 uvicorn==0.38.0
COPY --chown=65534:65534 music_discovery ./music_discovery
COPY --chown=65534:65534 benchmarks ./benchmarks
FROM base AS trainer
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && pip install --no-cache-dir torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
USER 65534:65534
RUN python -c "from music_discovery.registry import METHODS,train; [train('/tmp/demo','demo',m) for m in METHODS]"
FROM base
COPY --from=trainer --chown=65534:65534 /tmp/demo /app/artifacts
ENV AUDINO_REGISTRY=/app/artifacts OPENBLAS_NUM_THREADS=1
USER 65534:65534
CMD ["uvicorn","music_discovery.api:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log"]
