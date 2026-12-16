"""Pinned public research inputs. Never scan the user's event database."""

import csv
import hashlib
import io
import urllib.request
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

SOURCES = {
    "music.csv": (
        "Aidan-Price/Listenbrainz_Dashboard/28483ad3096750b2f64b0c60f7c8e04f5da8c2f3/listenbrainz_dataset.csv",
        "6c9f7b2e47e1eab4e0395d5dc7dab7e3521dc42d0eb032c5c03659bcbf44c063",
    ),
    "ratings.tsv": (
        "ChristianGWalsh/ml-100k/e49256c12c465d88e5ca5c49a97719035f8bcea1/u.data",
        "06416e597f82b7342361e41163890c81036900f418ad91315590814211dca490",
    ),
}


def read(name):
    path = Path("private/bench") / name
    path.parent.mkdir(parents=True, exist_ok=True)
    url, digest = SOURCES[name]
    if path.exists():
        raw = path.read_bytes()
    else:
        with urllib.request.urlopen(
            "https://raw.githubusercontent.com/" + url, timeout=60
        ) as response:
            raw = response.read(10_000_000)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch for {path}")
    if not path.exists():
        with path.open("xb") as f:
            f.write(raw)
    return io.StringIO(raw.decode())


def split(rows, start, end):
    if start >= end:
        raise ValueError("Invalid boundaries")
    parts = [[], [], []]
    for u, i, v, t in rows:
        parts[int(t >= start) + int(t >= end)].append((u, i, v))
    return parts


def music():
    rows = [
        (u, (a, t), 1, date)
        for a, t, date, u, _ in list(csv.reader(read("music.csv")))[1:]
        if date >= "2000" and a and t and u
    ]
    return split(rows, "2015", "2017")


def ratings():
    return split(
        np.loadtxt(read("ratings.tsv"), dtype=int).tolist(), 887040000, 891036000
    )


def matrix(train):
    users = {v: j for j, v in enumerate(sorted({r[0] for r in train}))}
    items = {v: j for j, v in enumerate(sorted({r[1] for r in train}))}
    return (
        users,
        items,
        csr_matrix(
            (
                [v for _, _, v in train],
                ([users[u] for u, _, _ in train], [items[i] for _, i, _ in train]),
            ),
            shape=(len(users), len(items)),
            dtype=float,
        ),
    )


def stats(parts):
    def describe(rows):
        _users, _items, x = matrix(rows)

        def dist(col):
            return np.percentile(
                list(Counter(r[col] for r in rows).values()), [0, 25, 50, 75, 95, 100]
            ).tolist()

        return {
            "shape": list(x.shape),
            "interactions": len(rows),
            "nonzero": x.nnz,
            "sparsity": 1 - x.nnz / np.prod(x.shape),
            "user_activity": dist(0),
            "item_popularity": dist(1),
        }

    return {
        "all": describe([row for part in parts for row in part]),
        "train": describe(parts[0]),
        "split_sizes": list(map(len, parts)),
    }


if __name__ == "__main__":
    for fn in (music, ratings):
        print(fn.__name__, stats(fn()))
