"""The numerical scorer used by both evaluation and inference."""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix

from music_discovery.model import alternating

METHODS = ("popularity", "artist", "user", "item", "als", "bpr")


@dataclass
class Ranker:
    name: str
    x: csr_matrix
    artists: np.ndarray
    factors: tuple | None = None
    weights: csr_matrix | None = None

    def __post_init__(self):
        if self.name not in METHODS or self.artists.shape != (self.x.shape[1],):
            raise ValueError("Invalid model")
        self.pop = self.x.sum(axis=0).A1
        if self.name in ("als", "bpr"):
            if (
                self.factors is None
                or any(
                    v.ndim != 2 or len(v) != n or not np.isfinite(v).all()
                    for v, n in zip(self.factors, self.x.shape)
                )
                or self.factors[0].shape[1] != self.factors[1].shape[1]
            ):
                raise ValueError("Invalid factors")
        if self.name in ("item", "user"):
            n = self.x.shape[int(self.name == "item")]
            if self.weights is None or self.weights.shape != (n, n):
                raise ValueError("Invalid neighbors")

    @classmethod
    def train(cls, x, artists, name, params, seed):
        from .models import embeddings, neighbors

        if name in ("als", "bpr"):
            a, b, loss = (
                alternating(x, seed=seed, track=True, **params)
                if name == "als"
                else embeddings(x, seed, **params)
            )
            return cls(name, x, artists, (a, b)), loss
        weights = (
            neighbors(x if name == "user" else x.T, **params)
            if name in ("user", "item")
            else None
        )
        return cls(name, x, artists, weights=weights), []

    def __call__(self, u):
        if u is None or self.name == "popularity":
            return self.pop
        if self.factors is not None:
            return self.factors[0][u] @ self.factors[1].T
        if self.name == "user":
            return (self.weights.getrow(u) @ self.x).toarray().ravel()
        row = self.x.getrow(u)
        if self.name == "item":
            return (row @ self.weights.T).toarray().ravel()
        return np.bincount(
            self.artists[row.indices], row.data, minlength=self.artists.max() + 1
        )[self.artists]

    def arrays(self):
        arrays = {"artists": self.artists}
        for key, m in [("x", self.x), ("w", self.weights)]:
            if m is not None:
                for attr in ("data", "indices", "indptr", "shape"):
                    arrays[key + attr] = np.asarray(getattr(m, attr))
        if self.factors is not None:
            arrays.update(a=self.factors[0], b=self.factors[1])
        return arrays

    @classmethod
    def restore(cls, name, z):
        def sparse(k):
            m = csr_matrix(
                tuple(z[k + a] for a in ("data", "indices", "indptr")),
                shape=tuple(z[k + "shape"]),
            )
            m.check_format(full_check=True)
            if not np.isfinite(m.data).all() or (m.data < 0).any():
                raise ValueError("Invalid sparse data")
            return m

        return cls(
            name,
            sparse("x"),
            z["artists"],
            (z["a"], z["b"]) if "a" in z else None,
            sparse("w") if "wdata" in z else None,
        )
