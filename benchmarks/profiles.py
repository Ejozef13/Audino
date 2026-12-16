"""Research profiles and isolated synthetic examples."""

import hashlib
import json
import urllib.request
from collections import Counter
from pathlib import Path

from music_discovery.demo import events

from . import data

WIDE = "https://raw.githubusercontent.com/BSRV1987/Duckdb_DataAnalysis_ListenBrainz/c0ef535a16e45050b8055bc3bdd67114383f2a7e/DataIngestion/ListenBrainz.db"
DIGEST = "8882a71a8f8e7cf1f651297534eab40fd02ff5d01708efb74edda494f430f62e"
VERSIONS = {
    "demo": "demo-2026-v1",
    "music": data.SOURCES["music.csv"][1],
    "wide": DIGEST,
    "ratings": data.SOURCES["ratings.tsv"][1],
}
ROOT = Path(__file__).parent
DEFAULT = json.loads((ROOT / "results.json").read_text())


def wide():
    import duckdb

    path = Path("private/bench/wide.db")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with urllib.request.urlopen(WIDE, timeout=90) as response:
            raw = response.read(33_000_000)
        if hashlib.sha256(raw).hexdigest() != DIGEST:
            raise ValueError("Invalid wide download")
        with path.open("xb") as f:
            f.write(raw)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Invalid wide checksum")
    with duckdb.connect(
        str(path),
        read_only=True,
        config={"enable_external_access": False, "threads": 2, "memory_limit": "1GB"},
    ) as db:
        rows = db.execute("""select distinct artist_name,track_name,user_name,listened_at from Tracks
   where length(trim(artist_name))>0 and length(trim(track_name))>0 and length(trim(user_name))>0 and listened_at is not null order by 4,3,1,2""").fetchall()
    parts = data.split(
        ((u, (a, t), 1, date) for a, t, u, date in rows), 1552285669, 1553635827
    )
    # Bound the quadratic neighbor search using training frequencies only.
    counts = Counter(i for _, i, _ in parts[0])
    parts[0] = [r for r in parts[0] if counts[r[1]] >= 3]
    return parts


def load(name):
    if name == "demo":
        return data.split(
            (
                (e["listener"], (e["artist"], e["title"]), 1, e["timestamp"])
                for e in events()
            ),
            "2026-01-15",
            "2026-01-22",
        )
    if name not in VERSIONS:
        raise ValueError("Choose demo, music, wide or ratings")
    return {"music": data.music, "ratings": data.ratings, "wide": wide}[name]()


def validate(name, parts):
    if len(parts) != 3 or not all(parts):
        raise ValueError("Empty split")
    for part in parts:
        if any(
            u is None or not i or not (1 <= v <= 5 if name == "ratings" else v == 1)
            for u, i, v in part
        ):
            raise ValueError("Malformed input")
    stats = data.stats(parts)
    if name == "ratings" and stats["all"]["nonzero"] != stats["all"]["interactions"]:
        raise ValueError("Duplicate ratings")
    if name != "ratings":
        for key, rows in [("all", sum(parts, [])), ("train", parts[0])]:
            stats[key]["artists"] = len({i[0] for u, i, v in rows})
    return stats
