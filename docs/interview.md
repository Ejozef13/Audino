# Interview guide and portfolio claims

The ML-focused revision adds local Ollama tool orchestration, validation grids,
and personalization with frozen item factors. See `ml-agent.md` for exact status.
The recommender is trained; gpt-oss-20b is a pretrained controller, not fine-tuned
by this project. Desktop agent inference remains pending. Do not describe mocked tool-loop tests as live-model validation.

**Why implicit feedback?** A listen is observed behavior with ambiguous intent.
Counts indicate confidence, not a star rating. We avoid deriving skips or completion
from data that does not provide them.

**What does matrix factorization learn?** Each listener and track gets a short
vector. Similar listening patterns influence these learned vectors; their dot
product ranks candidates. ALS alternately solves for listener vectors while track
vectors are fixed, then the reverse. Factors need not represent named genres.

**Why compare with popularity?** A simple baseline can win. Popularity exposes how
much a trained model adds under the same cutoff and candidate rules. Artist affinity
asks whether merely revisiting a listener's preferred artists already works well.

**Why chronological splits?** Deployment knows the past. Random splits can let
future popularity and user preferences influence predictions. Even metadata or
candidate construction can leak future observations. All current model features
come from rows before the training cutoff.

**Why separate discovery and repeat listening?** Their eligible items differ.
Recommending a familiar favorite can predict a repeat listen but cannot count as
an undiscovered-track success. Neither test proves enjoyment.

**What do Recall and NDCG miss?** Recall measures retrieved relevant targets; NDCG
rewards getting them near the top. Both depend on candidate universe, users,
exclusions, and K. They do not directly measure delight, diversity, fairness, or
causality. Report those denominators alongside metrics.

**What happens at cold start?** Unknown listeners get a labeled popularity fallback.
When their listening history can be explicitly matched to the trained catalog,
we can solve for a new listener vector while keeping the learned item vectors
fixed. The agent reports its match counts, and zero matches remain a fallback.
Unseen items have no collaborative vector and cannot enter the current artifact.
Metadata similarity could address that limitation once an external catalog exists.

**Why did KNN compete with ALS?** The 20-artist slice has substantial shared
history. User neighborhoods can exploit direct overlap. ALS compresses that
signal into 16 coordinates. Inspect the different Recall and NDCG winners
before choosing a retrieval or ordering model. This comparison alone cannot
establish why a model won.

**What tradeoff did the split expose?** A global cutoff preserves time order
but leaves most MovieLens test pairs cold. Bias won overall and factorization
did better on warm pairs. Report both populations.

**Why might BPR lose?** Random unplayed items can be easy negatives and
include future favorites. The pairwise objective weights each unique positive
once. Compare hard negatives on a fresh validation window before drawing
conclusions.

**How would you scale this?** The sparse Gram update avoids dense confidence
matrices. Exact neighbor products can still grow quadratically. Block those
products, retrieve a candidate set using approximate inner-product search,
then measure candidate recall and end-to-end latency before changing serving.

Review [math](mathematics.md), [results](../benchmarks/results.md) and
[resume evidence](resume-bullets.md). Online user satisfaction remains untested.

## Audino 3 follow-ups

**Would you always deploy KNN?** No. Compare the validation objective in both profiles. Narrow user KNN scored 0.2976 while wide artist affinity scored 0.2161. A different catalog and training tail can reverse rankings. Verify test results only after selection.

**What broke during delivery?** The first hosted smoke test surfaced an empty synthetic discovery cohort. The CLI now reports N/A and a regression test exercises the actual table formatter. A zero would misstate relevance.

**What happens during overload?** Body limits, batch caps and a deadline bound the HTTP interface. They do not guarantee cancellation of in-flight native work. Monitor P95 and P99 as concurrency rises and measure in a separate process before setting service objectives.

**What would GPU speedup mean?** Compare matched wall times after warm-up and device synchronization, check validation drift and report hardware versions. The CPU results alone provide no acceleration evidence.

See [the timed walkthroughs](learning-guide.md).
