# Audino 3.0 release candidate

Audino 3 adds a Linux terminal application, shared model inference, model promotion and reproducible reports. The Audino 2 baseline is commit 96fd861. The existing SQLite schema and application artifact reader remain available. No data migration is required.

## Upgrade

Install the [CLI](../README.md) and run audino demo. For personal events continue using the [original commands](companion.md). Use an empty output directory for public experiments. The old NPZ contains dense counts and application metadata. Registry models require the adjacent versioned manifest and ordered catalog. Do not rename one format into the other.

## Validation

43 local tests passed. The [hosted run](https://github.com/Ejozef13/Audino/actions/runs/49412076866) checked the package install, formatting, linting, scoped types, coverage, synthetic comparison, report generation and container build. The first smoke run found an empty discovery cohort in the terminal comparison. Version 3 reports N/A and tests that case.

The [results](results/index.md) preserve the original narrow ranking and MovieLens comparisons. On the larger sample, affinity led both NDCG tasks. The HTTP report covers 3,200 measured requests against one local worker. No GPU measurements, public deployment, remote release upload or online user outcomes are claimed.

## Distribution

The demo image packages fictional data only. The Python dependencies have separate licenses. Direct runtime dependencies include NumPy and SciPy (BSD), PyTorch (BSD-style with additional bundled notices), Matplotlib (PSF-derived), FastAPI, Typer, Rich, markdown-it-py and DuckDB (MIT), HTTPX and Uvicorn (BSD). Retain the upstream notices and review bundled native libraries before distributing binaries. There is no project-wide license file. A maintainer must choose license terms before offering general reuse. [Data permissions](datasets.md) remain separate.

The optional graph-model comparison was deferred. The high rate of cold targets and the model-ranking reversal make broader validation the immediate priority.
