"""Immutable training runs. Only explicit validation promotion changes serving."""

import hashlib
import json
import re
import uuid
from pathlib import Path

import numpy as np

from benchmarks import profiles
from benchmarks.data import matrix
from benchmarks.experiments import metadata
from benchmarks.ranker import METHODS, Ranker


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def entries(root):
    for path in sorted(Path(root).glob("models/*/metadata.json")):
        try:
            meta = json.loads(path.read_text())
            if (
                meta["id"] == path.parent.name
                and meta["algorithm"] in METHODS
                and meta["version"] == profiles.VERSIONS[meta["dataset"]]
                and np.isfinite(meta["score"])
            ):
                yield meta
        except (KeyError, TypeError, ValueError, OSError):
            continue


def directory(root, identifier):
    if not re.fullmatch("[a-f0-9]{32}", identifier):
        raise ValueError("Invalid registry ID")
    return Path(root) / "models" / identifier


def train(root, dataset, name, seed=42, params=None, parts=None):
    from benchmarks.evaluate_ranking import fit, measure

    if dataset == "ratings" or name not in METHODS:
        raise ValueError("Choose a music profile and one of " + ", ".join(METHODS))
    train_rows, valid, _ = parts or profiles.load(dataset)
    users, items, x = matrix(train_rows)
    artists = np.unique([i[0] for i in items], return_inverse=True)[1]
    if params is None:
        params = profiles.DEFAULT["music"]["selected"][name]
    scorer, summary, _ = fit(x, artists, name, params, seed)
    metrics = measure(users, items, x, artists, scorer, valid, {})
    score = float(np.mean([metrics[m]["ndcg@10"] for m in ("discovery", "repeat")]))
    meta = {
        **metadata(),
        "algorithm": name,
        "schema": 3,
        "dataset": dataset,
        "version": profiles.VERSIONS[dataset],
        "seed": seed,
        "params": params,
        "training": summary,
        "validation": metrics,
        "score": score,
    }
    if name != "bpr":
        meta["device"] = "cpu"
    path = directory(root, meta["id"])
    path.mkdir(parents=True)
    model = path / "model.npz"
    np.savez_compressed(
        model,
        **scorer.arrays(),
        users=np.array(list(users)),
        items=np.array(list(items)),
        schema=3,
        algorithm=name,
    )
    meta.update(checksum=digest(model), size=model.stat().st_size)
    with (path / "metadata.json").open("x") as f:
        json.dump(meta, f, indent=2, allow_nan=False)
    return meta


class Model:
    def __init__(self, root, identifier):
        path = directory(root, identifier)
        self.meta = json.loads((path / "metadata.json").read_text())
        model = path / "model.npz"
        if (
            self.meta["schema"] != 3
            or self.meta["version"] != profiles.VERSIONS.get(self.meta["dataset"])
            or self.meta["id"] != identifier
            or self.meta["checksum"] != digest(model)
        ):
            raise ValueError("Artifact integrity or schema mismatch")
        with np.load(model, allow_pickle=False) as z:
            if int(z["schema"]) != 3 or str(z["algorithm"]) != self.meta["algorithm"]:
                raise ValueError("Incompatible model")
            self.scorer = Ranker.restore(self.meta["algorithm"], z)
            self.users = {v: i for i, v in enumerate(z["users"].tolist())}
            self.items = [tuple(item) for item in z["items"].tolist()]
        if self.scorer.x.shape != (len(self.users), len(self.items)) or len(
            set(self.items)
        ) != len(self.items):
            raise ValueError("Catalog mismatch")

    def recommend(self, listener, k=10, mode="discovery", track=None):
        if not 1 <= k <= 50 or mode not in ("discovery", "repeat", "artist", "similar"):
            raise ValueError("Invalid ranking options")
        x = self.scorer.x
        u = self.users.get(listener)
        seen = np.zeros(len(self.items), bool)
        if u is not None:
            seen[x.getrow(u).indices] = True
        eligible = seen if mode == "repeat" else ~seen
        values = self.scorer(u)
        label = (
            {
                "als": "ALS factor dot product",
                "bpr": "BPR factor dot product",
                "artist": "plays of this artist",
                "popularity": "total plays",
                "user": "cosine-weighted neighbor plays",
                "item": "cosine-weighted similar track plays",
            }[self.scorer.name]
            if u is not None
            else "popularity fallback: unknown listener"
        )
        if mode == "artist":
            eligible &= ~np.isin(self.scorer.artists, self.scorer.artists[seen])
        if mode == "similar":
            if track is None or not 0 <= track < x.shape[1]:
                raise ValueError("Supply a valid track index")
            norms = np.sqrt(x.multiply(x).sum(axis=0).A1)
            values = (x[:, track].T @ x).toarray().ravel() / np.maximum(
                norms * norms[track], 1e-12
            )
            eligible = values > 0
            eligible[track] = False
            label = "track cosine similarity"
        result = []
        artists = set()
        for j in np.argsort(-values, kind="stable"):
            if not eligible[j]:
                continue
            artist, title = self.items[j]
            if mode == "artist" and artist in artists:
                continue
            artists.add(artist)
            result.append(
                {
                    "source": self.meta["dataset"],
                    "track_id": str(j),
                    "artist": artist,
                    "title": title,
                    "method": label,
                    "score": float(values[j]),
                    "availability": "unverified catalog suggestion",
                }
            )
            if len(result) == k:
                break
        return result


def resolve(root, dataset, method=None):
    if dataset not in profiles.VERSIONS:
        raise ValueError("Unknown dataset")
    if method and method not in METHODS:
        model = Model(root, method)
        if model.meta["dataset"] != dataset:
            raise ValueError("Dataset mismatch")
        return model
    if not method:
        pointer = Path(root) / f"{dataset}.champion"
        if pointer.exists():
            selected = pointer.read_text().strip()
            directory(root, selected)
            return resolve(root, dataset, selected)
    candidates = [
        m
        for m in entries(root)
        if m["dataset"] == dataset
        and m["version"] == profiles.VERSIONS[dataset]
        and (not method or m["algorithm"] == method)
    ]
    if not candidates:
        raise ValueError("No trained model. Run audino train or audino demo.")
    return Model(root, max(candidates, key=lambda m: m["score"])["id"])


def promote(root, identifier):
    model = Model(root, identifier)
    meta = model.meta
    dataset = meta["dataset"]
    best = resolve(root, dataset, meta["algorithm"])
    if best.meta["score"] > meta["score"] or any(
        m["dataset"] == dataset
        and m["version"] == meta["version"]
        and m["score"] > meta["score"]
        for m in entries(root)
    ):
        raise ValueError("Challenger trails validation leader")
    pointer = Path(root) / f"{dataset}.champion"
    temp = pointer.with_suffix("." + uuid.uuid4().hex)
    temp.write_text(identifier)
    temp.replace(pointer)
    return {"champion": identifier, "validation": meta["score"]}
