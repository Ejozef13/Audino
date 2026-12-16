# Protocol and findings

Use global chronological boundaries. Training precedes the first cutoff,
validation includes the first and excludes the second, and test begins at the
second. Music cutoffs are Jan 1 of 2015 and 2017 UTC. MovieLens cutoffs are
Unix seconds 887040000 and 891036000. These approximate a 70/15/15 split.
The catalog, neighborhoods, biases, popularity and factors use training rows
only. Validation selects a configuration per method by mean discovery and
repeat NDCG@10 or negative RMSE. Ties favor grid order. Average initializations
42 and 43 for stochastic models. Refit on the same training window without
validation events. The small grid varies several parameters jointly and
cannot isolate individual effects. A repeat run for added telemetry reproduced
every selected configuration and original quality metric.

### Ranking

The 105 × 3,699 training matrix has 10,392 observed pairs. Rank every
training track eligible for the task. Repeat requires a prior play and discovery
excludes prior plays, both relative to training. Break ties by artist then title.
A discovery target could have appeared during validation. There is no sampling
at evaluation. Each future listener contributes a set of unique eligible tracks
and equal weight if that set is nonempty. One training event establishes a known
user. In test, 927 distinct tracks lack factors. Of 48 unseen listeners, 41
have an in-catalog target and receive identical popularity fallback across
models (NDCG@10 0.0974). Cold repeat has no candidates.

[Results](../benchmarks/results.md) show why the choice of metric matters.
User KNN ranked first on discovery NDCG@10 (0.1041), while ALS retrieved
more relevant tracks on average (Recall@10 0.0862 versus 0.0667).
Affinity ties every track by the same artist. Lexical ordering within these
ties and a narrow artist pool limit its usefulness. BPR trailed popularity on
repeat NDCG@10. Two seeds quantify initialization sensitivity only. Small,
overlapping listener groups and historical exposure preclude causal claims.

Ranking times include masking, scoring and full sorting per eligible listener,
excluding metric computation and HTTP. Mean and P95 are aggregated per seed.
Fit time excludes common preprocessing and serialization. KiB measures a
compressed NumPy archive of numeric inference state, including common CSR
counts, artist codes and popularity plus learned weights. External IDs,
titles and runtime memory are excluded. This differs from the serving NPZ.

### Rating prediction

Score every rating, clipping predictions to [1,5]. Unknown IDs receive zero
for the missing bias and no interaction correction. Only 1,425 of 15,044
test pairs have both IDs in training. Overall bias RMSE was 1.0344 compared
with global mean 1.1282. On warm pairs regularized MF reached 1.0236 compared
with bias 1.0309. The high cold fraction reflects the global time split and
makes comparisons with random splits misleading. Timing divides vectorized
batch scoring time by row count, excluding ID mapping. It cannot predict HTTP
latency. Movie ratings provide no measure of music relevance.
