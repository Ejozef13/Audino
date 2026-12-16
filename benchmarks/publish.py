"""Build a self-contained, aggregate-only report from immutable run logs."""

import csv
import json
import uuid
from pathlib import Path
from statistics import mean, pstdev

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from markdown_it import MarkdownIt


def generate(root):
    runs = {}
    for path in sorted((Path(root) / "runs").glob("*.json")):
        if path.name.split("-")[0] not in ("compare", "latency", "hardware"):
            continue
        run = json.loads(path.read_text())
        key = (run["kind"], run.get("dataset", ""), run.get("model", ""), run["device"])
        if key not in runs or runs[key]["time"] < run["time"]:
            runs[key] = run
    if not runs:
        raise ValueError("Run audino benchmark compare first")
    out = Path(root) / "reports" / uuid.uuid4().hex
    out.mkdir(parents=True)
    lines = ["# Audino 3 · Evaluation report", "", "## Executive summary", ""]
    summaries = []
    body = [
        "## Method",
        "",
        "Frozen training catalog and global time splits. Discovery excludes prior plays. Repeat requires them. Ranking uses all eligible items and unique targets. Validation uses equal weights for discovery and repeat NDCG@10. Ratings use negative RMSE for selection. Seed SD measures initialization variability only. Synthetic demo runs are functional checks.",
        "",
        "Popularity sums plays. Affinity groups them by artist. KNN uses sparse cosine neighborhoods. ALS alternates confidence-weighted ridge solves. BPR learns pairwise preferences. Rating predictors use the training mean, regularized biases, weighted residuals or learned residual factors.",
        "",
    ]

    def table(title, rows):
        if not rows:
            return
        columns = list(rows[0])
        body.extend(
            [
                "### " + title,
                "",
                "|" + "|".join(columns) + "|",
                "|" + "---|" * len(columns),
            ]
        )
        for row in rows:
            body.append(
                "|"
                + "|".join(
                    f"{v:.5g}" if isinstance(v, float) else str(v) for v in row.values()
                )
                + "|"
            )
        body.append("")
        with (out / (title.replace(" ", "-") + ".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)

    http = []
    hardware = []
    for (kind, dataset, model, device), r in sorted(runs.items()):
        if kind == "compare":
            stats = r["stats"]
            body.extend(
                [
                    f"## {dataset} · {device}",
                    "",
                    f"Rows by split {stats['split_sizes']}. Training shape {stats['train']['shape']}. Training sparsity {stats['train']['sparsity']:.2%}.",
                    "",
                ]
            )
            modes = (
                ["overall", "warm", "unknown_user", "unknown_item", "both_unknown"]
                if dataset == "ratings"
                else ["discovery", "repeat", "cold"]
            )
            for mode in modes:
                rows = []
                for name, values in r["models"].items():
                    tests = [v["test"] for v in values]
                    score = [
                        t["cohorts"][mode] if dataset == "ratings" else t[mode]
                        for t in tests
                    ]

                    def avg(k):
                        return mean(s[k] for s in score)

                    if not score[0].get("count", score[0].get("users")):
                        continue
                    row = {
                        "model": name,
                        "n": score[0].get("count", score[0].get("users")),
                    }
                    key = "rmse" if dataset == "ratings" else "ndcg@10"
                    row[key] = avg(key)
                    row["SD"] = pstdev(s[key] for s in score) if len(score) > 1 else "–"
                    if dataset == "ratings":
                        row["mae"] = avg("mae")
                    else:
                        row.update(
                            {k: avg(k) for k in ["recall@10", "coverage@10", "p95_ms"]}
                        )
                    row["fit_s"] = mean(t["seconds"] for t in tests)
                    if dataset != "ratings":
                        row["arrays_KiB"] = (
                            mean(t["resident_array_bytes"] for t in tests) / 1024
                        )
                        row["npz_KiB"] = mean(t["bytes"] for t in tests) / 1024
                    rows.append(row)
                if rows and mode in ("overall", "discovery", "repeat"):
                    best = (min if dataset == "ratings" else max)(
                        rows, key=lambda v: v[key]
                    )
                    summaries.append(
                        f"- {dataset} {mode} · {best['model']} achieved {key} {best[key]:.4f} across {best['n']} eligible observations."
                    )
                table(f"{dataset} {device} {mode}", rows)
            table(
                f"{dataset} {device} frozen parameters",
                [
                    {
                        "model": n,
                        "settings": json.dumps(p),
                        "validation objective": mean(
                            v["validation"] for v in r["models"][n]
                        ),
                    }
                    for n, p in r["params"].items()
                ],
            )
        elif kind == "latency":
            body.extend(
                [
                    f"**{dataset} {model}** · registry load {r['load_seconds'] * 1000:.2f} ms, isolated inference P95 {r['inference']['p95_ms']:.2f} ms, artifact {r['artifact_bytes']} bytes, combined process peak {r['peak_process_mib']:.1f} MiB.",
                    "",
                ]
            )
            http.extend({"dataset": dataset, "model": model, **h} for h in r["http"])
        else:
            for name, m in r["measurements"].items():
                hardware.append(
                    {
                        "device": device,
                        "model": name,
                        "fit_s": m["training_s"],
                        "epoch_s": m["seconds_per_epoch"],
                        "single_ms": m["single"]["mean_ms"],
                        "batch32_rows_s": m["batch32"]["rows_per_second"],
                        "RSS_MiB": m["peak_process_mib"],
                        "GPU_MiB": m["peak_gpu_mib"],
                        "validation": m["validation"],
                    }
                )
    table("Hardware", hardware)
    cpu = runs.get(("hardware", "", "", "cpu"))
    gpu = runs.get(("hardware", "", "", "cuda"))
    if (
        cpu
        and gpu
        and gpu.get("hip")
        and cpu["seed"] == gpu["seed"]
        and cpu["cpu"] == gpu["cpu"]
        and cpu["dependencies"] == gpu["dependencies"]
    ):
        table(
            "ROCm matched comparison",
            [
                {
                    "model": name,
                    "fit speedup": m["training_s"]
                    / gpu["measurements"][name]["training_s"],
                    "validation delta": gpu["measurements"][name]["validation"]
                    - m["validation"],
                }
                for name, m in cpu["measurements"].items()
                if gpu["measurements"][name]["params"] == m["params"]
            ],
        )
    table("HTTP", http)
    if http:
        fig, axes = plt.subplots(2, 1, figsize=(12, 7), layout="constrained")
        for key, color in zip(
            ("p50_ms", "p95_ms", "p99_ms"), ("#107763", "#bf602f", "#43458b")
        ):
            axes[0].plot([v[key] for v in http], marker="o", label=key, color=color)
        axes[0].legend()
        axes[0].set_ylabel("HTTP latency (ms)")
        axes[1].bar(
            range(len(http)), [v["successful_rps"] for v in http], color="#107763"
        )
        axes[1].set_ylabel("Successful requests / second")
        for ax in axes:
            ax.set_xticks(
                range(len(http)),
                [f"{v['model']} ×{v['batch']}\n{v['clients']} clients" for v in http],
                rotation=45,
                ha="right",
                fontsize=8,
            )
        fig.suptitle(
            "Loopback HTTP · "
            + ", ".join(sorted({v["dataset"] for v in http}))
            + " · requests per cell "
            + str(sorted({v["requests"] for v in http}))
        )
        fig.savefig(out / "http.svg", metadata={"Date": None})
        svg = out / "http.svg"
        svg.write_text(
            "".join(line.rstrip() + "\n" for line in svg.read_text().splitlines())
        )
        plt.close(fig)
        body += ["![Loopback performance](http.svg)", ""]
    body += [
        "## Boundaries",
        "",
        "The narrow profile selects 20 artists. The wide profile filters the training long tail. Neither establishes satisfaction. The global ratings split is dominated by new users. Local HTTP measurements include client overhead and exclude WAN traffic. Compare GPU timings only on matched runs. Future work includes new time windows and opt-in feedback.",
        "",
        "See runs.json for exact seeds, versions and traces.",
    ]
    md = "\n".join(lines + summaries + [""] + body) + "\n"
    (out / "index.md").write_text(md)
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>Audino · Benchmarks</title><style>body{font:16px/1.55 system-ui;margin:3% auto;max-width:1100px;padding:1rem;color:#173432}h1,h2{color:#006549}table{border-collapse:collapse;font-size:14px;display:block;overflow:auto}th,td{padding:.5rem;border-bottom:1px solid #ddd}th{background:#e5f6ef}img{max-width:100%}</style>'
        + MarkdownIt("commonmark", {"html": False}).enable("table").render(md)
    )
    (out / "runs.json").write_text(json.dumps(list(runs.values()), indent=2) + "\n")
    return out
