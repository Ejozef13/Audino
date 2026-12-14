# Pre-change audit · 7107749

Python 3.12.14 and NumPy 2.3.5 passed all 28 original unittest cases. The demo
import inserted 168 plays for six listeners and 18 tracks. The dashboard served
its comparison form. On the Jan 15–22 2026 UTC fixture validation window the
original 16-factor, seed 42, ten-step model produced these **synthetic** results.

| Repeat | Recall@10 | NDCG@10 |
|---|---:|---:|
|Popularity|.6667|.4282|
|Artist|.8889|.5615|
|ALS|.4444|.1846|

Discovery was saturated (four unseen tracks per listener, K=10). The separate
examples/fixture-experiment.json validation completed four runs at K=5 and left
its final interval untouched. Reproduce with the original README demo steps,
then run validate-experiment with that config and a fresh output directory.

- store.py validates internal JSON, converts timestamps to UTC and deduplicates
  SQLite events by source/event ID. Feedback is separate. navidrome.py maps
  read-only history. Track keys use source and ID.
- model.py builds pre-cutoff dense counts (two million cell cap), solves weighted
  implicit ALS and saves counts, factors and metadata in pickle-free NPZ.
  Popularity sums columns, affinity sums a listener's counts by artist.
  Unknown listeners fall back to popularity. New items cannot be scored.
- evaluate.py intersects unique future targets with seen or unseen candidates,
  averages per-user recall and ideal-normalized discounted gain. experiment.py
  freezes validation settings. The agent can fold a profile into fixed factors.
- CLI, local HTTP dashboard, SVG recap, notes export and systemd templates
  remain independent of the new benchmark dependencies. Original tests cover
  imports, ranking, validation, agent tools, Navidrome and year summaries.
