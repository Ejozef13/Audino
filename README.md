# Audino 2.0

Audino pairs a local music dashboard with two reproducible ML experiments.
The music experiment predicts future listens. A separate MovieLens study
predicts explicit star ratings.

| Held-out task | Data | Result |
|---|---|---|
| Discovery | 71 eligible listeners | User KNN NDCG@10 **0.1041** vs popularity 0.0644 |
| Repeat | 61 eligible listeners | User KNN NDCG@10 **0.3397** vs popularity 0.3037 |
| Movie ratings | 15,044 ratings | Bias RMSE **1.0344** vs mean 1.1282 |

The ListenBrainz slice has **77,281 plays**, 155 listeners, 5,117 tracks
and 98.06% empty cells. Its 20 artists limit generalization. MovieLens 100K
has 943 users and 1,682 movies. Only 9.5% of test ratings have both IDs
in training. These are offline outcomes. User enjoyment remains unmeasured.

![Held-out comparison of six music rankers and five rating predictors](benchmarks/scores.svg)

[Run the benchmarks](benchmarks/README.md) · [Results](benchmarks/results.md) ·
[Protocol](docs/model-evaluation.md) · [Datasets](docs/datasets.md) ·
[Math](docs/mathematics.md) · [Audit](docs/audit.md)

```mermaid
flowchart LR
  JSON[Local events] --> DB[(SQLite)] --> ALS[Implicit ALS] --> API[FastAPI]
  DB --> UI[Dashboard and recaps]
  ALS --> UI
  Public[Public data] --> Split[Time split] --> Models[Ranking or rating models]
  Models --> Validation --> Test --> Report[Metrics and PCA]
```

The same user–item representation can rank articles from read histories or
products from purchases. Define a domain-specific repeat policy, restrict
candidates to available items and validate against future behavior. Purchases
and clicks reflect exposure as well as preference.

## Local listening companion

An ML recommendation workbench and Navidrome listening companion. The model you
train is implicit-feedback matrix factorization; a local **gpt-oss-20b through
Ollama** agent can call its ranking and analytics tools. Desktop agent inference remains pending. Start with the
[ML training and agent guide](docs/ml-agent.md) for experiments, explicit track
identity mapping, and Ollama commands. Current
offline integration format is internal JSON. A version-specific read-only
Navidrome 0.64.2 history adapter is implemented and fixture-tested; its real-server
connection check is pending. Personal Spotify and ListenBrainz import adapters remain pending.

To check your server from its local network (password is prompted, not saved):

```sh
.venv/bin/python -m music_discovery navidrome-check --url http://YOUR_NAVIDROME_ADDRESS:4533
```

Follow [the connection and import guide](docs/debian.md) before importing personal
history. This does not enable automatic background collection or exact duration.

The dashboard now defaults to the current year through the time of each request,
with top-five artists/tracks and reported-duration coverage. New trained artifacts
support labeled YouTube search links. Obsidian-compatible year summaries can be
exported without running Obsidian on the server:

```sh
python -m music_discovery export-year --listener demo --timezone America/New_York --output-directory private/notes-demo --demo
```

See [Debian deployment and desktop Obsidian handoff](docs/debian.md) for startup
templates, sync boundaries, and the remaining Navidrome version/collection checks.
These changes do not yet connect to a running Navidrome instance or collect plays.

Python 3.12+. Analytics, web UI, SQLite, and SVG exports use the standard library.
Training/evaluation additionally require `pip install -r requirements-ml.txt`.
The cloud instance already has NumPy 2.3.5; this is not Enrique's desktop or NAS.

```sh
cd /workspace/Audino
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-ml.txt
python -m unittest discover -s tests -v
python -m music_discovery.demo
python -m music_discovery import-events private/demo-events.json
python -m music_discovery serve --demo
```

The development server binds loopback port 8765. It is not a public deployment.
The synthetic dashboard is marked prominently. Import again safely; source event
IDs make identical reimports idempotent. The generator refuses to overwrite files.
To inspect private imports, use a separate database and omit `--demo`.

```sh
mkdir -p artifacts
python -m music_discovery train --cutoff 2026-01-15T00:00:00Z --output artifacts/fixture-model.npz
python -m music_discovery evaluate --model artifacts/fixture-model.npz --start 2026-01-15T00:00:00Z --end 2026-01-22T00:00:00Z --output artifacts/fixture-validation.json
python -m music_discovery serve --demo --model artifacts/fixture-model.npz
python -m music_discovery recap --listener demo --start 2026-01-01T00:00:00Z --end 2026-02-01T00:00:00Z --demo --output artifacts/fixture-recap.svg
```

Stop the previous server before starting another on the same port. Models and
reports refuse overwrite through the CLI. Fixture evaluation is a plumbing check,
not evidence of recommendation quality.

## Internal event contract

JSON array of objects with nonempty string fields `source`, `event_id`, `listener`,
`timestamp` (ISO 8601 with offset), `track_id`, `artist`, `title`; optional `album`
and `duration_ms` (reported listening milliseconds, **not track runtime**).
Do not populate duration from runtime when only a play event is known.
IDs must be stable upstream event IDs or source-adapter occurrence IDs. Never
deduplicate by track and timestamp alone: legitimate repeated plays can share them.
Conflicting event IDs reject the entire batch. The internal format deliberately
does not claim compatibility with a vendor export.

Track identity is `(source, track_id)`; cross-source joins are not automatic.
Unicode-normalized artist/title hints are retained for future match review only.
Metadata aliases are currently not reconciled, so top-artist counts may split
spelling variants. Source IDs remain intact. Privacy: raw files, databases, model
artifacts, reports, and credentials belong in ignored `private/` or `artifacts/`.
Exports include listening metadata; inspect before sharing. No audio is downloaded
and no server/database outside this application is accessed.


## Local API and delivery

After the fixture training above and installation of requirements-bench.txt,
run these in separate terminals from the checkout with the virtualenv active.

```bash
uvicorn music_discovery.api:create_app --factory --no-access-log
curl -fsS http://127.0.0.1:8000/v1/recommend -H 'Content-Type: application/json' -d '{"listener":"demo","k":3}'
curl -fsS http://127.0.0.1:8000/v1/batch -H 'Content-Type: application/json' -d '{"queries":[{"listener":"demo"},{"listener":"new"}]}'
```

Set AUDINO_MODEL to a trusted application NPZ to change the model. The API
serves ALS, popularity and artist affinity. Keep this unauthenticated service
local. Docker Compose builds an isolated synthetic demo on port 18765.

```bash
docker compose up --build -d
curl -fsS http://127.0.0.1:18765/health
docker compose down
```

On cloud hosts with a managed TLS proxy, build with the host trust bundle
mounted for pip, then run the built image.

```bash
docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t audino-api .
docker compose up -d --no-build
```

See [architecture](docs/architecture.md), [interview preparation](docs/interview.md)
and [resume bullets](docs/resume-bullets.md).
