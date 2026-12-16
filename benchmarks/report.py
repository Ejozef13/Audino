"""Render aggregate evidence only. Never export event rows or listener labels."""

import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .data import matrix, music
from .tune import ROOT


def render():
    d = json.loads((ROOT / "results.json").read_text())
    ranking = d["music"]["test"]
    ratings = d["ratings"]["test"]
    lines = [
        "# Held-out results",
        "",
        "Seed means. Δ and relative change use the first row. SD is the population spread across two initializations where applicable. See [protocol](../docs/model-evaluation.md).",
        "",
    ]

    def avg(rs, key):
        return np.mean([r[key] for r in rs])

    for mode in ("discovery", "repeat", "cold"):
        base = ranking["popularity"][0][mode]["ndcg@10"]
        lines.extend(
            [
                f"## ListenBrainz · {mode} · {ranking['popularity'][0][mode]['users']} eligible users",
                "",
                "|Model|P@10|R@10|NDCG@10|SD|Δ NDCG|Relative|MRR|Hit@10|Coverage@10|Diversity@10|Mean ms|P95 ms|Fit s|KiB|",
                "|---|" + "---:|" * 14,
            ]
        )
        for name, runs in ranking.items():
            rs = [r[mode] for r in runs]
            delta = avg(rs, "ndcg@10") - base
            vals = [avg(rs, key) for key in ("precision@10", "recall@10", "ndcg@10")]
            vals.extend(
                [
                    np.std([r["ndcg@10"] for r in rs]) if len(rs) > 1 else "—",
                    delta,
                    f"{delta / base:+.1%}",
                ]
            )
            vals.extend(
                avg(rs, key)
                for key in (
                    "mrr",
                    "hit@10",
                    "coverage@10",
                    "diversity@10",
                    "mean_ms",
                    "p95_ms",
                )
            )
            vals.extend([avg(runs, "seconds"), avg(runs, "bytes") / 1024])
            lines.append(
                "|"
                + name
                + "|"
                + "|".join(v if isinstance(v, str) else f"{v:.4f}" for v in vals)
                + "|"
            )
        lines.append("")
    lines.extend(
        [
            "## MovieLens 100K · ratings",
            "",
            "|Model|RMSE|SD|Δ RMSE|Relative|MAE|MSE|Warm RMSE|Fit s|Batch µs/rating|",
            "|---|" + "---:|" * 9,
        ]
    )
    for name, rs in ratings.items():
        base = ratings["mean"][0]["rmse"]
        delta = avg(rs, "rmse") - base
        sd = f"{np.std([r['rmse'] for r in rs]):.4f}" if len(rs) > 1 else "—"
        lines.append(
            f"|{name}|{avg(rs, 'rmse'):.4f}|{sd}|{delta:+.4f}|{delta / base:+.1%}|"
            + "".join(
                f"{avg(rs, k):.4f}|" for k in ("mae", "mse", "warm_rmse", "seconds")
            )
            + f"{1000 * avg(rs, 'mean_ms'):.4f}|"
        )
    lines.extend(
        [
            "",
            "![Held-out comparison](scores.svg)",
            "",
            "![Training and selection](training.svg)",
            "",
            "PCA shows training geometry only. It cannot establish ranking quality. Full cutoffs and loss traces are in [JSON](results.json).",
        ]
    )
    (ROOT / "results.md").write_text("\n".join(lines) + "\n")
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.fonttype": "none",
            "svg.hashsalt": "audino",
            "axes.titleweight": "bold",
        }
    )
    colors = ["#096960", "#c35626", "#384c91"]

    def save(fig, file):
        fig.savefig(ROOT / file, metadata={"Date": None}, facecolor="white")
        path = ROOT / file
        path.write_text(
            "".join(line.rstrip() + "\n" for line in path.read_text().splitlines())
        )
        plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(12, 7), layout="constrained")
    for ax, key in zip(axes.flat, ["recall@10", "ndcg@10", "coverage@10", "ratings"]):
        movie = key == "ratings"
        source = ratings if movie else ranking
        labels = ["RMSE", "MAE"] if movie else ["Discovery", "Repeat"]
        for j, label in enumerate(labels):
            values = [
                avg(rs, label.lower())
                if movie
                else avg([r[label.lower()] for r in rs], key)
                for rs in source.values()
            ]
            ax.bar(
                np.arange(len(source)) + (j - 0.5) * 0.36,
                values,
                0.35,
                label=label,
                color=colors[j],
            )
        ax.set_xticks(range(len(source)), source.keys())
        ax.set_title(
            "MovieLens · rating error ↓"
            if movie
            else "ListenBrainz · " + key.upper() + " ↑",
            loc="left",
        )
        ax.set_ylim(0, ax.get_ylim()[1] * 1.3)
        ax.legend(frameon=False, ncol=2)
    fig.suptitle("Held-out test  /  Chronological split", size=16)
    save(fig, "scores.svg")
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    x = matrix(music()[0])[2]
    u, i = x.nonzero()
    ax = axes[0, 0]
    ax.hist2d(i, u, bins=(60, 24), cmap="BuGn", rasterized=True)
    ax.set(
        title=f"Train · {1 - x.nnz / np.prod(x.shape):.1%} empty",
        xlabel="Track index (binned)",
        ylabel="Listener index (binned)",
    )
    for ax, name in zip(axes[0, 1:], ["als", "bpr"]):
        for r in ranking[name]:
            ax.plot(range(1, len(r["loss"]) + 1), r["loss"], label=str(r["seed"]))
        ax.set(title=name.upper() + " · train objective", xlabel="Epoch")
        ax.legend(frameon=False)
    ax = axes[1, 0]
    for j, name in enumerate(["als", "bpr", "user", "item"]):
        values = [np.mean(t["validation"]) for t in d["music"]["trials"][name]]
        ax.plot(range(1, len(values) + 1), values, "o-", label=name)
    ax.set(
        title="Validation · mean NDCG@10",
        xlabel="Configuration in grid order",
        xticks=[1, 2, 3],
    )
    ax.legend(frameon=False, ncol=2, fontsize=8)
    with np.load("artifacts/benchmark-als-v1.npz") as f:
        for ax, key in zip(axes[1, 1:], ["users", "items"]):
            z = f[key] - f[key].mean(0)
            pc = z @ np.linalg.svd(z, full_matrices=False)[2][:2].T
            ax.scatter(*pc.T, s=6, alpha=0.5, c=colors[0], rasterized=True)
            ax.set(title="Train · ALS " + key, xlabel="PC 1", ylabel="PC 2")
    fig.suptitle("ListenBrainz  /  Training and validation", size=16)
    save(fig, "training.svg")


if __name__ == "__main__":
    render()
