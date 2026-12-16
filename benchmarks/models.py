"""Shared sparse neighborhoods and PyTorch embedding optimization."""

import os

import numpy as np
import torch
from scipy.sparse import diags


def neighbors(x, k):
    lengths = np.sqrt(x.multiply(x).sum(axis=1).A1)
    unit = diags(1 / np.maximum(lengths, 1e-12)) @ x
    sim = (unit @ unit.T).tocsr()
    sim.setdiag(0)
    sim.eliminate_zeros()
    sim.sort_indices()
    for a, b in zip(sim.indptr, sim.indptr[1:]):
        row = sim.data[a:b]
        row[np.argsort(-row, kind="stable")[k:]] = 0
    sim.eliminate_zeros()
    return sim


def embeddings(x, seed, factors, epochs, lr, batch, negatives=0, reg=0.001):
    device = os.getenv("AUDINO_DEVICE", "cpu")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = torch.nn.ModuleList(
        [torch.nn.Embedding(n, factors, device=device) for n in x.shape]
    )
    for layer in model:
        torch.nn.init.normal_(layer.weight, std=0.05)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    users, items = np.repeat(np.arange(x.shape[0]), np.diff(x.indptr)), x.indices
    targets = x.data
    if negatives:
        valid = np.diff(x.indptr)[users] < x.shape[1]
        users, items = users[valid], items[valid]
        if not len(users):
            raise ValueError("No unseen negatives")
    losses = []
    for _ in range(epochs):
        order = rng.permutation(len(users))
        total = 0.0
        for j in range(0, len(order), batch):
            idx = order[j : j + batch]
            u, i = users[idx], items[idx]
            a, b = (
                model[0](torch.as_tensor(u, device=device)),
                model[1](torch.as_tensor(i, device=device)),
            )
            pred = (a * b).sum(1)
            penalty = (a.square() + b.square()).sum(1).mean()
            if negatives:
                owners = np.repeat(u, negatives)
                n = rng.integers(x.shape[1], size=len(owners))
                while (mask := np.asarray(x[owners, n]).ravel() > 0).any():
                    n[mask] = rng.integers(x.shape[1], size=mask.sum())
                c = model[1](torch.as_tensor(n, device=device)).reshape(
                    len(u), negatives, factors
                )
                penalty += c.square().sum(2).mean()
                loss = torch.nn.functional.softplus(
                    (a[:, None] * c).sum(2) - pred[:, None]
                ).mean()
            else:
                loss = (
                    (
                        pred
                        - torch.as_tensor(targets[idx], device=device, dtype=pred.dtype)
                    )
                    .square()
                    .mean()
                )
            loss += reg * penalty
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item() * len(idx)
        losses.append(total / len(order))
    return *(layer.weight.detach().cpu().numpy() for layer in model), losses
