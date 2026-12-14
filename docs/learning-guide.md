# Learning guide

Follow one recommendation through the code before studying aggregate scores.

1. Run `audino demo`. Inspect music_discovery/demo.py. Each fictional listener plays one track per day. Before Jan 15 each has 14 known tracks. The training matrix is 6 × 18. Predict how many discovery candidates remain when K is 10.
2. Read benchmarks/data.py and profiles.py. Trace how repeated user/track pairs become CSR counts. A future-only ID cannot affect those maps. Prove that moving a held-out row between future periods cannot affect the Gram matrix.
3. In benchmarks/models.py draw two users as vectors, compute their cosine and remove the self-edge. In ranker.py follow the user-neighbor row into the count matrix. The item method instead starts from the listener history and multiplies by transposed item neighbors. Explain why truncating neighborhoods destroys symmetry.
4. Derive the normal equation in [mathematics](mathematics.md). In music_discovery/model.py find the shared Gram term. For BPR, raising an observed score relative to a sampled negative lowers softplus loss. Inspect how sampling rejects positives. Think about exposure bias before labeling a missing listen a dislike.
5. Compare `audino recommend --mode repeat` with discovery. In the synthetic final window all targets are repeats. No eligible discovery users means N/A. A zero would incorrectly count an impossible prediction as a failure. Read the corresponding regression test in tests/test_platform.py.
6. Read music_discovery/registry.py and api.py. Check why metadata alone cannot rank items, why ordered maps matter and why corrupted factors must never be loaded silently. Try two algorithms with the same listener. Use --save and feedback only in a private workspace.
7. Inspect [the measured report](results/index.md). Explain the narrow versus wide reversal, then contrast model latency with HTTP P95. Reproduce with scripts/reproduce.sh. Use a fresh validation period for subsequent research.

## 30-second pitch

I built a local music recommendation system that trains and serves six algorithms. I measured what listeners played next on two public samples. User KNN beat popularity on the small sample, but artist affinity won on the broader one. I added a versioned model registry, repeatable CLI experiments and a FastAPI service to make those comparisons useful outside a notebook.

## 90-second technical explanation

Listeners rarely supply ratings, so I represented play counts in a sparse matrix and kept explicit MovieLens prediction separate. I split events globally by time and built all candidate maps from training. My ALS solver increases confidence logarithmically with repeat listens. I checked its updates against a library solver. I also trained PyTorch BPR on observed and unobserved pairs. The validation objective balances discovery and repeat ranking.

On the 20-artist sample, user KNN improved discovery NDCG@10 from 0.0644 to 0.1041. ALS led recall. On the broader profile, many future tracks had no training representation and artist affinity led both NDCG tasks. On MovieLens I found that most test users were unseen, which helped explain why regularized biases won overall. I now report separate cold cohorts. The same scorers run behind a local API. I tested loading failures, measured latency under concurrency and kept raw histories out of the repository.

## Five-minute walkthrough

- **Minute 1 — inputs.** Draw the two paths in [architecture](architecture.md). Explain why local Navidrome events remain separate from public comparisons. Show the source digest, timestamp cutoffs and training shape.
- **Minute 2 — optimization.** Work through one ALS update and one BPR triple. Contrast the implicit objective with observed rating residuals. Explain how regularization controls variance and memory grows with factor count.
- **Minute 3 — measurement.** Demonstrate KNN discovery versus ALS recall. Explain the 71-user denominator, the 68 eligible users on wide discovery, absolute versus relative changes and why the 252 entirely cold ratings tie.
- **Minute 4 — serving.** Run models list, inspect a manifest, explain promotion and restart. Show one known and one new listener in a batch. Contrast fallback with an explicitly unavailable method. Explain why the container can serve BPR from exported NumPy factors.
- **Minute 5 — operations.** Open the HTTP table, contrast single-client latency with 50-client latency and identify shared-process contention as a hypothesis. Discuss investigation with isolated workers and sustained load. Close with GPU validation and opt-in feedback as remaining work.

Practice explaining each claim without the README. Identify which code you verified, which parts used AI assistance and which tests would catch a wrong assumption.
