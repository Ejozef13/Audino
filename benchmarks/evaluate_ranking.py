"""Full-catalog scoring for distinct future targets."""

import io
import time
from collections import defaultdict

import numpy as np

from .data import matrix
from .ranker import Ranker


def fit(x, artists, name, params, seed):
    start = time.perf_counter()
    scorer, loss = Ranker.train(x, artists, name, params, seed)
    duration = time.perf_counter() - start
    buf = io.BytesIO()
    arrays = scorer.arrays()
    np.savez_compressed(buf, **arrays, pop=scorer.pop)
    return (
        scorer,
        {
            "seconds": duration,
            "bytes": buf.tell(),
            "resident_array_bytes": sum(v.nbytes for v in arrays.values())
            + scorer.pop.nbytes,
            "loss": loss,
        },
        scorer.factors,
    )


def metrics(order, truth, k):
    hits = np.array([i in truth for i in order[:k]])
    weights = 1 / np.log2(np.arange(2, k + 2))
    ranks = np.flatnonzero(hits)
    return {
        "precision": hits.sum() / k,
        "recall": hits.sum() / len(truth),
        "ndcg": hits @ weights[: len(hits)] / weights[: len(truth)].sum(),
        "hit": float(hits.any()),
        "mrr": 1 / (1 + ranks[0]) if len(ranks) else 0.0,
    }


def evaluate(train, future, name, params, seed):
    users, items, x = matrix(train)
    artists = np.unique([a for a, t in items], return_inverse=True)[1]
    score, report, factors = fit(x, artists, name, params, seed)
    return measure(users, items, x, artists, score, future, report), factors


def measure(users, items, x, artists, score, future, report):
    targets = defaultdict(set)
    missing = set()
    for u, i, _ in future:
        if i in items:
            targets[u].add(items[i])
        else:
            missing.add(i)
    report["absent_tracks"] = len(missing)
    report["unknown_users"] = len({u for u, _, _ in future} - users.keys())
    for mode in ("discovery", "repeat", "cold"):
        rows = []
        times = []
        covered = {k: set() for k in (5, 10, 20)}
        for user, truth in targets.items():
            u = users.get(user)
            if (u is None) != (mode == "cold"):
                continue
            started = time.perf_counter()
            seen = np.zeros(len(items), bool)
            if u is not None:
                seen[x.getrow(u).indices] = True
            ids = np.flatnonzero(seen if mode == "repeat" else ~seen)
            order = ids[np.argsort(-score(u)[ids], kind="stable")]
            elapsed = (time.perf_counter() - started) * 1000
            relevant = {i for i in truth if seen[i] == (mode == "repeat")}
            if not relevant:
                continue
            times.append(elapsed)
            row = {"mrr": next(1 / j for j, i in enumerate(order, 1) if i in relevant)}
            for k, exposure in covered.items():
                top = order[:k]
                exposure.update(top)
                row.update(
                    {f"{key}@{k}": v for key, v in metrics(order, relevant, k).items()}
                )
                pairs = np.triu_indices(len(top), 1)
                aa = artists[top]
                row[f"diversity@{k}"] = (
                    np.mean(aa[pairs[0]] != aa[pairs[1]]) if len(top) > 1 else 0.0
                )
            rows.append(row)
        summary = {"users": len(rows)}
        if rows:
            summary.update({key: np.mean([r[key] for r in rows]) for key in rows[0]})
            summary.update(
                {f"coverage@{k}": len(v) / len(items) for k, v in covered.items()}
            )
            summary.update(mean_ms=np.mean(times), p95_ms=np.percentile(times, 95))
        report[mode] = summary
    return report
