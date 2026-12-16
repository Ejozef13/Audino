"""Select on validation, then evaluate frozen models on a disjoint window."""

import json
import os
import platform
from pathlib import Path

import numpy as np
import scipy
import torch

from . import data, evaluate_ranking, evaluate_ratings

ROOT = Path(__file__).parent


def objective(task, r):
    return (
        -r["rmse"]
        if task == "ratings"
        else np.mean([r[m]["ndcg@10"] for m in ["discovery", "repeat"]])
    )


def select(task, train, valid, evaluate, grid, seeds):
    trials = {}
    for name, configs in grid.items():
        trials[name] = []
        for config in configs:
            runs = [
                evaluate(train, valid, name, config, s)[0]
                for s in seeds
                if s == seeds[0] or name in ("als", "bpr", "mf", "torch")
            ]
            trials[name].append(
                {
                    "params": config,
                    "validation": [objective(task, r) for r in runs],
                    "loss": [r["loss"] for r in runs],
                }
            )
    return {
        name: max(options, key=lambda t: np.mean(t["validation"]))["params"]
        for name, options in trials.items()
    }, trials


def main():
    torch.set_num_threads(1)
    grid = json.loads((ROOT / "grid.json").read_text())
    output = {
        "grid": grid,
        "platform": platform.platform(),
        "device": os.getenv("AUDINO_DEVICE", "cpu"),
        "numpy": np.__version__,
        "torch": torch.__version__,
        "scipy": scipy.__version__,
    }
    for task, parts, evaluate in [
        ("music", data.music(), evaluate_ranking.evaluate),
        ("ratings", data.ratings(), evaluate_ratings.evaluate),
    ]:
        train, valid, test = parts
        chosen, trials = select(task, train, valid, evaluate, grid[task], grid["seeds"])
        print(task, chosen, flush=True)
        result = output[task] = {
            "stats": data.stats(parts),
            "selected": chosen,
            "trials": trials,
            "test": {},
        }
        for name, config in chosen.items():
            runs = []
            for seed in grid["seeds"]:
                report, factors = evaluate(train, test, name, config, seed)
                runs.append(dict(seed=seed, **report))
                if name == "als" and seed == grid["seeds"][0]:
                    Path("artifacts").mkdir(exist_ok=True)
                    np.savez_compressed(
                        "artifacts/benchmark-als-v1.npz",
                        users=factors[0],
                        items=factors[1],
                        version=1,
                    )
                if name not in ("als", "bpr", "mf", "torch"):
                    break
            result["test"][name] = runs
    (ROOT / "results.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
