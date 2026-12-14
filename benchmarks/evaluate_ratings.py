"""Explicit 1–5 ratings. All predictions use training-only parameters."""

import time

import numpy as np

from .data import matrix
from .models import embeddings, neighbors


def biases(x, reg):
    mean = x.data.mean()
    u, i = x.nonzero()
    a, b = [np.zeros(n) for n in x.shape]
    for _ in range(8):
        a = np.bincount(u, x.data - mean - b[i]) / (reg + np.bincount(u))
        b = np.bincount(i, x.data - mean - a[u]) / (reg + np.bincount(i))
    return mean, a, b


def factorize(x, seed, factors, reg, iterations):
    rng = np.random.default_rng(seed)
    a, b = [rng.normal(0, 0.1, (n, factors)) for n in x.shape]
    loss = []

    def update(rows, left, right):
        for j, (start, end) in enumerate(zip(rows.indptr, rows.indptr[1:])):
            v = right[rows.indices[start:end]]
            left[j] = np.linalg.solve(
                v.T @ v + reg * np.eye(factors), v.T @ rows.data[start:end]
            )

    u, i = np.repeat(np.arange(x.shape[0]), np.diff(x.indptr)), x.indices
    for _ in range(iterations):
        update(x, a, b)
        update(x.T.tocsr(), b, a)
        loss.append((((a[u] * b[i]).sum(1) - x.data) ** 2).mean())
    return a, b, loss


def evaluate(train, future, name, params, seed):
    users, items, x = matrix(train)
    start = time.perf_counter()
    mean = x.data.mean()
    a, b = [np.zeros(n) for n in x.shape]
    loss = []
    if name != "mean":
        mean, a, b = biases(x, params.get("bias_reg", 10))
        u, i = x.nonzero()
        residual = x.copy()
        residual.data -= mean + a[u] + b[i]
    if name == "knn":
        sim = neighbors(x, **params)
        indicator = x.copy()
        indicator.data.fill(1)
    elif name in ("mf", "torch"):
        left, right, loss = (factorize if name == "mf" else embeddings)(
            residual, seed, **params
        )
    elif name not in ("mean", "bias"):
        raise ValueError(name)
    seconds = time.perf_counter() - start
    u = np.array([users.get(user, -1) for user, _, _ in future])
    i = np.array([items.get(item, -1) for _, item, _ in future])
    actual = np.array([r for _, _, r in future])
    warm = (u >= 0) & (i >= 0)
    p, q = u[warm], i[warm]
    start = time.perf_counter()
    pred = mean + np.where(u >= 0, a[u], 0) + np.where(i >= 0, b[i], 0)
    if name == "knn" and len(p):
        w = sim[p]
        den = w.multiply(indicator.T.tocsr()[q]).sum(axis=1).A1
        num = w.multiply(residual.T.tocsr()[q]).sum(axis=1).A1
        pred[warm] += num / np.maximum(den, 1e-12)
    elif name in ("mf", "torch"):
        pred[warm] += (left[p] * right[q]).sum(1)
    pred = pred.clip(1, 5)
    latency = 1000 * (time.perf_counter() - start) / len(pred)
    errors = pred - actual
    masks = {
        "overall": np.ones(len(u), bool),
        "warm": warm,
        "unknown_user": (u < 0) & (i >= 0),
        "unknown_item": (i < 0) & (u >= 0),
        "both_unknown": (u < 0) & (i < 0),
    }
    cohorts = {}
    for key, mask in masks.items():
        residuals = errors[mask]
        cohorts[key] = {
            "count": len(residuals),
            "rmse": float(np.sqrt(np.mean(residuals**2))) if len(residuals) else None,
            "mae": float(np.mean(abs(residuals))) if len(residuals) else None,
        }
    return {
        "cohorts": cohorts,
        "seconds": seconds,
        "loss": loss,
        "mean_ms": latency,
        "rmse": np.sqrt(np.mean(errors**2)),
        "mse": np.mean(errors**2),
        "mae": np.mean(abs(errors)),
        "warm": int(warm.sum()),
        "warm_rmse": np.sqrt(np.mean(errors[warm] ** 2)) if warm.any() else None,
    }, None
