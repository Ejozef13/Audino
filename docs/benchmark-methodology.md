# Benchmark audit

The [original protocol](model-evaluation.md) defines task eligibility, time windows and scores. The [3.0 report](results/index.md) uses the same configurations and seeds. See [mathematics](mathematics.md) for the objectives and [raw aggregate measurements](results/runs.json) for individual seeds.

## What was checked

- Rebuilt maps from training IDs only. Global cutoffs use half-open intervals regardless of file order. Timestamp ties stay together. The 100,000 MovieLens pairs are unique. On the narrow music input, 106 extra rows exactly match another accepted row. They remain in the 2.0 count-weighted benchmark for comparability. Repeated plays carry confidence, and held-out relevance uses sets. There is no stable event ID for adjudicating ties.
- Ranking uses the complete training catalog under a common repeat or discovery mask. Identical scores break by ordered artist/title pair. Unknown users and missing tracks are counted separately. BPR negatives exclude every training positive and can include later positives. Future labels never filter samples.
- The original validation grid selected hyperparameters by mean NDCG@10 over both music tasks or negative rating RMSE. [Trials](../benchmarks/results.json) include seeds 42 and 43 for stochastic models. The wide transfer uses these settings unchanged. The registry scores each submitted seed on validation. Promotion is restricted to the highest validation objective within the same dataset version. A test score is never a promotion input.
- Report SD across initializations for stochastic runs. Deterministic baselines run once. SD does not measure population uncertainty. Test reuse here checks reproducibility. Treat new hypotheses as exploratory until evaluated on fresh data.
- User KNN gained 0.03965 absolute NDCG@10 over popularity on narrow discovery. Dividing the unrounded difference by 0.0644165 gives 61.6% relative. A zero baseline makes the ratio undefined. On wide discovery report the absolute 0.03219 for artist affinity over zero. For error metrics, a reduction is beneficial.

## Why MovieLens has so few warm test pairs

Recounting raw IDs at Unix cutoffs 887040000 and 891036000 independently of the model yields 158 distinct test users absent from training. Of these, 135 first appear in test and 23 in validation. The frozen training map never learns validation identities. No user filtering or ID remapping explains the imbalance.

| Test cohort | Ratings | Lowest RMSE | Method |
|---|---:|---:|---|
| Both known | 1,425 | 1.0236 | Regularized MF |
| Only user unknown | 13,285 | 1.0310 | Bias |
| Only item unknown | 82 | 1.0748 | Bias |
| Both unknown | 252 | 1.2065 | All tie at mean |
| Overall | 15,044 | 1.0344 | Bias |

The interaction term vanishes for a missing ID. Regularization of the remaining bias still matters. Overall RMSE squares every error before averaging. A weighted average of cohort RMSEs would be incorrect.

## Wider listening histories

After [preprocessing](datasets.md), 17,020 distinct test tracks were absent from the training catalog. Of 15 cold test users, six had eligible targets. Discovery and repeat had 68 and 71 eligible known listeners. Only 177 listeners share a 17,616-track training catalog. A popular track for one listener can be irrelevant to nearly everyone else. Artist affinity can transfer evidence across tracks by the same artist. These are plausible mechanisms for the reversal, not identified causes. The time period, source sampling and filtering also changed.

## Performance protocol

- Machine reported an AMD EPYC 9V74 with a four-core CPU quota and 32 GiB memory limit. Set OMP and OpenBLAS threads to one. One Uvicorn worker and one HTTPX asynchronous driver share a process on Linux loopback. This lets us validate every response using existing dependencies. The client also competes for CPU. No proxy, WAN or TLS overhead is included.
- Use TCP_NODELAY, keep-alive and one warm-up request per client. The measured cells have 200 requests each at 1, 10, 25 and 50 concurrent clients. Cycle known training users in sorted order, K=10, discovery, one or eight queries per POST. Batch queries execute sequentially. Timing includes serialization and JSON decoding. RPS counts successful requests. Percentiles exclude failures. See [durations and errors](results/HTTP.csv). These short tests cannot establish sustainable capacity.
- Registry load measures first algorithm resolution and checksum verification in the driver, with OS caches uncontrolled. Direct inference uses 5 warm-ups and 100 measured calls. Server startup loads multiple models separately. Peak RSS includes client, server and runtime high-water memory. Array bytes omit Python objects. Compressed benchmark state excludes labels, while actual registry files include them.
- Hardware runs use FP32, seed 42, one warm-up epoch then reinitialization. Fit includes sampling and export. Per-epoch time divides by epochs. Single and batch-32 latency time only dense score products, 5 warm-ups and 100 samples with device synchronization. Validation uses a same-seed refit. Process high-water memory is cumulative. GPU memory is peak PyTorch allocation. CPU and GPU runs need matching software, host, settings and seeds. There are no measured GPU results yet.
