# Audino 3.0

[![Audino CI](https://github.com/Ejozef13/Audino/actions/workflows/check.yml/badge.svg?branch=audino-3-ml)](https://github.com/Ejozef13/Audino/actions/workflows/check.yml?query=branch%3Aaudino-3-ml)

**Train, compare and serve music recommendations on Linux.** Audino pairs a private listening dashboard with reproducible public-data experiments. Compare six rankers, choose a model on validation, and ask for new tracks, familiar favorites or similar artists from a terminal or local API.

[Benchmark report](docs/results/index.md) · [CLI reference](docs/cli.md) · [Terminal recording](docs/demo.cast) · [Architecture](docs/architecture.md) · [Release notes](docs/release-3.md)

## Quick start

Use Python 3.12. Install the CPU wheel first to avoid pulling accelerator packages. The demo uses only fictional listeners.

```bash
git clone --branch audino-3-ml https://github.com/Ejozef13/Audino.git
cd Audino
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.8.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e . -r requirements-bench.txt
audino doctor
audino demo
audino recommend --listener demo --model user -k 3
audino serve
```

In another terminal try a BPR recommendation and a cold listener.

```bash
curl -fsS http://127.0.0.1:8000/v1/batch -H 'Content-Type: application/json' \
  -d '{"queries":[{"listener":"demo","method":"bpr","k":3},{"listener":"new","method":"als","k":3}]}'
```

For Docker, run `docker compose up --build -d` and check `curl -fsS http://127.0.0.1:18765/ready`. The non-root image includes six synthetic models. Keep the unauthenticated service on loopback. See [deployment and ROCm instructions](docs/deployment.md).

### Terminal walkthrough

Run `bash scripts/demo.sh` to train, compare, generate a report, start the API and verify readiness. Replay the captured session with `asciinema play docs/demo.cast`.

```bash
audino --format json models list
audino recommend --mode repeat --model als
audino recommend --mode similar --track-id 1
audino recommend --listener new --mode artist
audino benchmark compare --dataset demo
audino report
audino dashboard
```

The synthetic test has no eligible discovery targets. Audino displays N/A for that cohort. The dashboard runs separately on port 8765. [Navidrome import and Obsidian export](docs/debian.md), [yearly recaps](docs/walkthrough.md), [original application commands](docs/companion.md) and [Ollama tools](docs/ml-agent.md) remain available.

## What changed when the catalog grew?

| Held-out task | Eligible sample | Leader | Baseline |
|---|---:|---:|---:|
| Narrow discovery NDCG@10 ↑ | 71 listeners | User KNN **0.1041** | Popularity 0.0644 |
| Narrow repeat NDCG@10 ↑ | 61 listeners | User KNN **0.3397** | Popularity 0.3037 |
| Wide discovery NDCG@10 ↑ | 68 listeners | Artist affinity **0.0322** | Popularity 0.0000 |
| Wide repeat NDCG@10 ↑ | 71 listeners | Artist affinity **0.3417** | Popularity 0.3136 |
| MovieLens overall RMSE ↓ | 15,044 ratings | Bias **1.0344** | Mean 1.1282 |
| MovieLens warm RMSE ↓ | 1,425 ratings | Regularized MF **1.0236** | Mean 1.1931 |

User KNN gained 61.6% relative discovery NDCG on the narrow profile. ALS led its discovery Recall@10 at 0.0862. The wider training catalog had 5,974 artists, and user KNN fell to 0.0033 discovery NDCG. Artist affinity led both tasks there. The profiles differ in sampling and time, so the comparison cannot isolate the effect of catalog size.

| Profile | Retained rows | Listeners or users | Items | Artists |
|---|---:|---:|---:|---:|
| music · ListenBrainz | 77,281 | 155 | 5,117 | 20 |
| wide · ListenBrainz | 210,414 | 196 | 51,891 | 15,964 |
| ratings · MovieLens 100K | 100,000 | 943 | 1,682 | — |

![Narrow ListenBrainz and MovieLens test scores](benchmarks/scores.svg)

[Full results](docs/results/index.md) · [JSON](docs/results/runs.json) · [Training, tuning and PCA](benchmarks/training.svg) · [Cohort audit](docs/benchmark-methodology.md) · [Mathematics](docs/mathematics.md)

## Serving performance

One local Uvicorn worker handled 3,200 measured HTTP requests across two algorithms, two batch sizes and four concurrency levels without errors. With one client and one query per request, user KNN reached 371 requests/s at 3.61 ms P95. At 50 clients P95 rose to 546 ms. These short shared-process tests measure loopback behavior. [Workload and limits](docs/benchmark-methodology.md) · [CSV](docs/results/HTTP.csv)

![HTTP latency percentiles and successful requests per second](docs/results/http.svg)

## System design

```mermaid
flowchart LR
  N[Navidrome or JSON] --> S[(Private SQLite)]
  S --> D[Dashboard and recaps]
  S --> A[ALS and Ollama tools]
  CLI[Typer and Rich] --> R[Local model registry]
  R --> F[FastAPI]
  R --> CLI
  CLI --> H[Opt-in local history]
```

```mermaid
flowchart LR
  P[Pinned research data] --> T[Global time split]
  T --> X[Training CSR]
  X --> M[NumPy, SciPy and PyTorch]
  M --> V[Validation selection]
  V --> C[Champion]
  V --> E[Frozen holdout evaluation]
  E --> O[JSON, CSV, Markdown and HTML]
```

Use discovery for unseen products or articles and repeat ranking for replenishment or favorite content. Redefine eligibility for stock, recency and consent. Historical clicks, purchases or plays alone cannot measure user satisfaction.

## Reproduce

Review [dataset terms](docs/datasets.md) before downloading. Run these on a research machine from the repository root.

```bash
python -m unittest discover -s tests -v
audino data download --dataset music
audino data inspect --dataset music
audino tune --dataset music --config benchmarks/grid.json
bash scripts/reproduce.sh
```

The script writes fresh comparisons to artifacts/research, including CPU timing and HTTP tests. The report command selects the latest run per workload. Registry models and histories remain private. Run [lightweight checks](.github/workflows/check.yml) on pushes and pull requests. The full research workflow is opt-in through workflow_dispatch once the workflow is on the default branch.

## Limits and roadmap

- MovieLens is a separate explicit-rating study. Only 9.5% of test pairs were warm.
- No personal history is needed. Navidrome access and local Ollama inference depend on your own services. The hosted CI uses synthetic data.
- GPU acceleration, sustained external traffic and online satisfaction remain unverified. Next steps include matched ROCm measurements, isolated load generators and a fresh prospective time window before testing a new ranker.
- No repository-wide source license has been granted. The public ListenBrainz fields are CC0. MovieLens is research-only under GroupLens terms. See [attribution and usage](docs/datasets.md) and [release notes](docs/release-3.md).

[Learning guide](docs/learning-guide.md) · [Interview questions](docs/interview.md) · [Resume evidence](docs/resume-bullets.md)
