# Architecture and current boundaries

```mermaid
flowchart LR
  E[Internal JSON events] --> V[Validate batch and source IDs]
  V --> S[(Private SQLite)]
  S --> A[Deterministic analytics]
  A --> W[Loopback dashboard]
  A --> R[Shareable SVG recap]
  S --> T[Cutoff-filtered feature preparation]
  T --> M[Implicit ALS artifact]
  T --> B[Popularity and artist baselines]
  M --> Q[Eligible candidate ranking]
  B --> Q
  Q --> W
  W --> F[Save or dismiss feedback]
  F --> S
  M --> X[Chronological evaluation]
  B --> X
```

`store.py`: ingestion, atomic validation, source identity preservation.
`analytics.py`: exact event counts, reported-duration coverage, offset-aware ranges.
`model.py`: training-only feature preparation, reference ALS, persistence, ranking.
`evaluate.py`: full training-catalog metrics and eligibility rules.
`recap.py`: escaped, deterministic SVG rendering. `web.py`: presentation/feedback.

A read-only native history adapter for Navidrome 0.64.2 is implemented; it uses
interactive authentication, stable scrobble IDs, and song metadata, without
importing track runtime as listening time. Real-server validation is pending.
No external catalog ingestion, local-library matching, or audio access yet.
No model is loaded unless explicitly provided. Save/dismiss is stored separately
from implicit plays; it does not silently retrain the model. A dismissal filters
the dashboard's top candidates; backfilling beyond the initial top ten is pending.
There is no automatic model retraining or external network call in the app.

This server is a local development server with no account authentication. Bind is
loopback-only. Keep it local; authenticated self-hosted deployment is a later task.
Private artifact files may contain listener IDs and interaction matrices. Do not
publish them. An ignored path prevents accidental Git additions, not all exposure.

## Navidrome verification

Read primary sources on 2026-11-03:

- https://github.com/navidrome/navidrome/blob/master/README.md
- https://github.com/opensubsonic/open-subsonic-api/blob/main/content/en/docs/Endpoints/ping.md

OpenSubsonic `ping` is a connectivity/authentication request, and its response can
include protocol `version`, server `type`, `serverVersion`, and `openSubsonic`.
Protocol version is not the Navidrome application version. A concrete server has
not been contacted. Capabilities must be probed on that server; do not assume the
documentation's example version is installed. Before implementation, inspect the
authentication and library-browsing endpoint documentation and relevant extensions.
Use HTTPS and read-only requests; never update Navidrome's database directly.
The library catalog is not automatically an exact listening-event archive.

## Audino 2.0 research and serving paths

```mermaid
flowchart TD
  D[Pinned research snapshots] --> H[Verify SHA-256]
  H --> C[Chronological windows]
  C --> T[Training CSR and ID maps]
  T --> R[Music ranking]
  T --> E[Movie rating regression]
  R --> V[Validation selection]
  E --> V
  V --> X[Held-out evaluation]
  X --> J[Aggregate JSON and charts]
  S[(Local SQLite)] --> A[Shared ALS solver]
  R --> A
  A --> P[Application NPZ with metadata]
  P --> F[FastAPI single and batch ranking]
  P --> W[Existing local dashboard]
```

The application invokes fit to serialize version 1 counts, factors, catalog,
training hash and cutoff. Legacy files without version load as v1. Benchmark
ALS calls the same numerical solver and saves anonymous factor arrays only
for PCA. These arrays lack the serving catalog. Public data never enters
the personal database. In version 2, KNN and BPR were offline experiments.

FastAPI loads one trusted application model at startup. Restart to switch
artifacts. POST /v1/recommend accepts a listener, method, mode and K from
1 through 50. POST /v1/batch accepts up to 32 queries under queries. Response
models check finite scores. Logs record duration, cold status, method, mode
and count without identities. No authentication is provided. Use loopback
only. The container builds its own synthetic model as an unprivileged user.
Tagged CI builds package that demo image for download without publishing
a service or including personal artifacts.

## Audino 3 serving

The 2.0 diagram above describes the original SQLite workflow. The registry adds a separate path for all six experiments.

```mermaid
flowchart LR
    A[Checksummed data or demo] --> B[Global split]
    B --> C[Training CSR]
    C --> D[Ranker.train]
    D --> E[Validation]
    E --> F[Immutable registry]
    F --> G[Champion pointer]
    G --> H[Startup snapshot]
    H --> I[CLI and FastAPI]
    I --> J[Opt-in history]
    J --> K[Local feedback]
    B --> L[Holdout]
    F --> M[Evaluation]
    L --> M
    M --> N[Aggregate reports]
```

Ranker stores counts, artist codes and either a sparse neighbor matrix or two factor matrices. Baselines need only counts and artist codes. The same scoring method backs full-catalog evaluation and interactive recommendations. The registry stores ordered identities privately. Schema 3 uses pickle-free NPZ and a JSON manifest with software versions, revision, device, dataset digest, creation time, parameters, seed, training trace, validation metrics and checksum. Commit IDs refer to the checkout at execution time when available.

Promotion atomically replaces one dataset pointer. Registering another run never changes a running API snapshot. Reload via restart. Each comparison, hardware test and load test gets a unique JSON file. Reports select the latest compatible key per workload and export aggregates only. The terminal feedback store and original dashboard database are independent. Neither retrains a model automatically.
