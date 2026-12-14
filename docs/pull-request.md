# Audino 3.0 · Reproducible recommendation experiments and local serving

## Summary

Bring the preserved 2.0 baseline and 3.0 engineering changes into main for review. Share six scorers between evaluation and serving, add a Typer CLI, validation-selected registry, reproducible experiment tracking, HTTP load tests and a multi-stage synthetic container. Keep the original local companion and private SQLite workflow.

## Evidence

- Reproduced narrow discovery NDCG@10 of 0.1041 for user KNN versus 0.0644 for popularity. On the wider 210,414-event profile, affinity led at 0.0322.
- Investigated all 15,044 MovieLens test rows. Bias led overall at 1.0344 RMSE. Regularized MF led the 1,425 warm pairs at 1.0236.
- Ran 43 tests and a bounded 3,200-request loopback workload with zero HTTP errors. The [hosted check](https://github.com/Ejozef13/Audino/actions/runs/49412076866) includes installation, tests, static checks, smoke comparison and Docker build.

## Review and reproduction

Follow the README installation steps. Run `python -m unittest discover -s tests -v`, `bash scripts/demo.sh` and, after reviewing dataset terms, `bash scripts/reproduce.sh`. Inspect docs/results/index.md and docs/benchmark-methodology.md. Large or identifying inputs stay outside Git.

The API is unauthenticated and local. Measured CPU results do not predict GPU acceleration. Offline metrics do not establish satisfaction. The optional advanced model remains deferred. No merge or release is requested automatically.
