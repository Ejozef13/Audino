# Serving and hardware

## Local registry API

Run `audino demo` and `audino serve`. The server binds loopback port 8000. Select a dataset and optionally a default algorithm with --dataset and --model. The registry loads one validation leader per algorithm plus the champion on startup. POST /v1/recommend accepts listener, optional method, mode and k (1–50). POST /v1/batch accepts up to 32 queries. Similar mode requires an integer track index. For example, with the demo server running:

```bash
curl -fsS http://127.0.0.1:8000/ready
curl -fsS http://127.0.0.1:8000/v1/recommend -H 'Content-Type: application/json' -d '{"listener":"demo","method":"user","mode":"discovery","k":3}'
curl -fsS http://127.0.0.1:8000/v1/batch -H 'Content-Type: application/json' -d '{"queries":[{"listener":"demo","method":"bpr"},{"listener":"new","method":"als"}]}'
curl -fsS http://127.0.0.1:8000/metrics
```

GET /health is liveness. GET /ready returns 503 without a usable default. A broken champion can fall back to a loaded popularity model. Explicit requests for unavailable models return 503. Malformed requests return 422, bodies over 16 KiB return 413 and the request-processing deadline is 10 seconds. A timeout cannot preempt a computation already running in a thread. Per-process counters reset on restart. Structured inference logs omit listener IDs. The load test suppresses informational logs. There is no authentication, TLS or multi-tenant isolation. Do not expose these endpoints publicly.

A trusted original application NPZ still works through `AUDINO_MODEL=artifacts/fixture-model.npz uvicorn music_discovery.api:create_app --factory --no-access-log` when AUDINO_REGISTRY is unset. This legacy mode supports the original three algorithms. Registry NPZ files are different. An adjacent checksum detects accidental corruption and does not authenticate untrusted artifacts.

## Docker Compose

```bash
docker compose up --build -d
curl -fsS http://127.0.0.1:18765/ready
docker compose down
```

Use AUDINO_PORT for an alternate local port. The multi-stage build trains all six models on fictional data and discards the PyTorch trainer. The non-root inference image needs only NumPy, SciPy, FastAPI and Uvicorn and their dependencies. It never mounts personal files. On managed proxy hosts build with a temporary trusted CA mount:

```bash
docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t audino-api .
docker compose up -d --no-build
```

## Ryzen and Radeon comparison

The cloud benchmark used CPU. Check [AMD's Linux matrix](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/) for the RX 9070 XT and supported drivers. CachyOS support is unverified. Use a clean Python 3.12 environment with an AMD-supported ROCm PyTorch build installed first. A CPU-only PyTorch wheel cannot detect the GPU. Run both tests with the same ROCm wheel.

```bash
python -m pip install -e .
python -c 'import torch; assert torch.version.hip and torch.cuda.is_available(); print(torch.cuda.get_device_name())'
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 AUDINO_HOME=artifacts/radeon
audino doctor
audino --device cpu benchmark hardware --seed 42
audino --device gpu benchmark hardware --seed 42
audino report
```

PyTorch exposes HIP through its cuda interface. Explicit gpu fails when unavailable. Auto chooses a supported accelerator or CPU. Only embedding training and tensor scoring use the accelerator. The report calculates CPU time divided by GPU time for matched runs. Inspect validation deltas before interpreting speedups. Small matrices can favor CPU.
