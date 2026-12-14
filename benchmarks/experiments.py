"""Append-only experiment bookkeeping and locked comparison profiles."""

import json
import os
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from . import profiles


def metadata():
    result = (
        subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
        if __import__("shutil").which("git")
        else None
    )
    versions = {}
    for dep in ["numpy", "scipy", "torch", "audino-ml", "duckdb"]:
        try:
            versions[dep] = version(dep)
        except PackageNotFoundError:
            pass
    return {
        "id": uuid.uuid4().hex,
        "time": datetime.now(timezone.utc).isoformat(),
        "git": result.stdout.strip() if result else None,
        "platform": platform.platform(),
        "cpu": next(
            (
                line.split(":", 1)[1].strip()
                for line in Path("/proc/cpuinfo").read_text().splitlines()
                if line.startswith("model name")
            ),
            platform.machine(),
        )
        if Path("/proc/cpuinfo").exists()
        else platform.machine(),
        "python": sys.version.split()[0],
        "dependencies": versions,
        "device": os.getenv("AUDINO_DEVICE", "cpu"),
    }


def record(root, kind, values):
    result = {**metadata(), **values, "kind": kind}
    path = Path(root) / "runs" / f"{kind}-{result['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    return result


def compare(dataset, seed=42):
    from . import evaluate_ranking, evaluate_ratings
    from .tune import objective

    parts = profiles.load(dataset)
    task = "ratings" if dataset == "ratings" else "music"
    evaluate = (
        evaluate_ratings.evaluate if task == "ratings" else evaluate_ranking.evaluate
    )
    params = profiles.DEFAULT[task]["selected"]
    result = {
        "dataset": dataset,
        "version": profiles.VERSIONS[dataset],
        "stats": profiles.validate(dataset, parts),
        "params": params,
        "models": {},
    }
    for name, config in params.items():
        runs = []
        for s in [seed, seed + 1] if name in ("als", "mf", "bpr", "torch") else [seed]:
            valid = evaluate(parts[0], parts[1], name, config, s)[0]
            test = evaluate(parts[0], parts[2], name, config, s)[0]
            runs.append({"seed": s, "validation": objective(task, valid), "test": test})
        result["models"][name] = runs
    return result
