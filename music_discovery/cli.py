"""Audino research and serving commands."""

import json
import os
import sys
from pathlib import Path
from typing import Literal

import typer
from rich.console import Console
from rich.progress import track
from rich.table import Table
from rich.text import Text

from benchmarks import experiments, profiles
from benchmarks.ranker import METHODS

from . import registry

app = typer.Typer(
    no_args_is_help=True,
    pretty_exceptions_enable=False,
    help="Audino • Train, evaluate and serve local music recommendations.",
)
data = typer.Typer(help="Verified public or synthetic inputs.")
models = typer.Typer(help="Inspect and promote validation leaders.")
bench = typer.Typer(help="Compare accuracy and runtime.")
for group, name in [(data, "data"), (models, "models"), (bench, "benchmark")]:
    app.add_typer(group, name=name)


@app.callback()
def settings(
    output: Path = typer.Option(Path("artifacts"), envvar="AUDINO_HOME"),
    fmt: Literal["table", "plain", "json"] = typer.Option("table", "--format"),
    device: Literal["cpu", "auto", "gpu"] = "cpu",
    verbose: bool = False,
    no_color: bool = False,
):
    """Use global options before the command. Example: audino --format json doctor."""
    global root, style, console
    root = output
    style = fmt
    console = Console(no_color=no_color or fmt != "table" or "NO_COLOR" in os.environ)
    if device != "cpu":
        import torch

        if device == "gpu" and not torch.cuda.is_available():
            raise typer.BadParameter("GPU unavailable. Use --device auto or cpu.")
        os.environ["AUDINO_DEVICE"] = "cuda" if torch.cuda.is_available() else "cpu"
    else:
        os.environ["AUDINO_DEVICE"] = "cpu"
    if verbose:
        typer.echo(
            f"Working directory {root.resolve()} | {os.environ['AUDINO_DEVICE']}",
            err=True,
        )


def show(value, title="Audino"):
    if style != "table":
        typer.echo(
            json.dumps(value, indent=None if style == "json" else 2, allow_nan=False)
        )
        return
    rows = (
        value
        if isinstance(value, list)
        else [{"field": k, "value": v} for k, v in value.items()]
    )
    if not rows:
        console.print("No entries")
        return
    table = Table(title=title, header_style="bold green", border_style="green")
    for key in rows[0]:
        table.add_column(key)
    for row in rows:
        table.add_row(
            *(
                Text(str(round(v, 5) if isinstance(v, float) else v))
                for v in row.values()
            )
        )
    console.print(table)


@app.command()
def doctor():
    """Check runtime, hardware and local registry."""
    import torch

    show(
        {
            **experiments.metadata(),
            "gpu": torch.cuda.get_device_name() if torch.cuda.is_available() else None,
            "hip": torch.version.hip,
            "registry": str(root.resolve()),
            "models": len(list(registry.entries(root))),
        }
    )


@data.command()
def download(dataset: str = "music"):
    """Fetch missing data and verify its digest."""
    profiles.load(dataset)
    show({"dataset": dataset, "version": profiles.VERSIONS[dataset]})


@data.command("inspect")
@data.command("validate")
def inspect_data(dataset: str = "demo"):
    """Check cached input and report train/validation/test sizes."""
    files = {"music": "music.csv", "ratings": "ratings.tsv", "wide": "wide.db"}
    if dataset in files and not (Path("private/bench") / files[dataset]).exists():
        raise ValueError(f"Run audino data download --dataset {dataset}")
    show(profiles.validate(dataset, profiles.load(dataset)), dataset)


def summary(m):
    return {
        "id": m["id"],
        "dataset": m["dataset"],
        "algorithm": m["algorithm"],
        "validation": m["score"],
        "bytes": m["size"],
        "seconds": m["training"]["seconds"],
    }


@app.command()
def train(
    model: str = "als",
    dataset: str = "demo",
    seed: int = 42,
    config: Path | None = None,
):
    """Train one model or --model all. Config is a JSON map of parameters per model."""
    parts = profiles.load(dataset)
    params = json.loads(config.read_text()) if config else {}
    if not isinstance(params, dict):
        raise ValueError("Expected a JSON object")
    params = params.get("selected", params)
    names = METHODS if model == "all" else [model]
    show(
        [
            summary(registry.train(root, dataset, n, seed, params.get(n), parts))
            for n in track(
                names,
                description="Training",
                console=console,
                disable=style != "table" or not console.is_terminal,
            )
        ],
        "Validation · mean NDCG@10",
    )


@app.command()
def demo():
    """Build all six synthetic models without downloads."""
    train("all", "demo", 42, None)


@models.command("list")
def list_models():
    show([summary(m) for m in registry.entries(root)], "Local registry")


@models.command("inspect")
def inspect_model(identifier: str):
    show(registry.Model(root, identifier).meta)


@models.command()
def promote(identifier: str):
    """Set the validation winner as default for its dataset."""
    show(registry.promote(root, identifier))


@app.command()
def recommend(
    listener: str = "demo",
    model: str | None = None,
    dataset: str = "demo",
    mode: str = "discovery",
    k: int = typer.Option(10, "--k", "-k", min=1, max=50),
    track_id: int | None = None,
    save: bool = False,
):
    """Choose discovery, repeat, artist or similar. History is opt-in."""
    model_obj = registry.resolve(root, dataset, model)
    items = model_obj.recommend(listener, k, mode, track_id)
    if save:
        saved = experiments.record(
            root,
            "history",
            {
                "model": model_obj.meta["id"],
                "listener": listener,
                "mode": mode,
                "items": items,
            },
        )
        if style == "json":
            show(saved)
            return
        console.print("History ID", saved["id"])
    show(items, "Recommendations")


@app.command()
def feedback(history_id: str, track_id: int, action: Literal["save", "dismiss"]):
    """Record a local response to a previously saved list."""
    import re

    if not re.fullmatch("[a-f0-9]{32}", history_id):
        raise ValueError("Invalid history ID")
    path = root / "runs" / f"history-{history_id}.json"
    history = json.loads(path.read_text())
    if str(track_id) not in {i["track_id"] for i in history["items"]}:
        raise ValueError("Track was not recommended")
    show(
        experiments.record(
            root,
            "feedback",
            {
                "history": history_id,
                "model": history["model"],
                "track_id": track_id,
                "action": action,
            },
        )
    )


@app.command()
def history():
    """List locally saved recommendation sessions without listener labels."""
    records = []
    for path in sorted((root / "runs").glob("history-*.json")):
        r = json.loads(path.read_text())
        records.append({k: r[k] for k in ("id", "model", "time", "mode")})
    show(records)


@app.command()
def evaluate(identifier: str):
    """Evaluate a frozen registry artifact on the held-out test."""
    from benchmarks.evaluate_ranking import measure

    m = registry.Model(root, identifier)
    s = m.scorer
    test = profiles.load(m.meta["dataset"])[2]
    result = measure(
        m.users, {v: i for i, v in enumerate(m.items)}, s.x, s.artists, s, test, {}
    )
    show(experiments.record(root, "evaluation", {"model": identifier, "test": result}))


@app.command()
def tune(dataset: str = "music", config: Path = profiles.ROOT / "grid.json"):
    """Run a validation-only search and save all trials."""
    from benchmarks import evaluate_ranking, evaluate_ratings
    from benchmarks import tune as search

    grid = json.loads(config.read_text())
    train_rows, valid, _ = profiles.load(dataset)
    task = "ratings" if dataset == "ratings" else "music"
    chosen, trials = search.select(
        task,
        train_rows,
        valid,
        evaluate_ratings.evaluate if task == "ratings" else evaluate_ranking.evaluate,
        grid[task],
        grid["seeds"],
    )
    show(
        experiments.record(
            root,
            "tune",
            {
                "dataset": dataset,
                "version": profiles.VERSIONS[dataset],
                "seeds": grid["seeds"],
                "selected": chosen,
                "trials": trials,
            },
        )
    )


@bench.command()
def compare(dataset: str = "demo", seed: int = 42):
    """Reproduce a comparison with locked parameters."""
    from statistics import mean

    result = experiments.record(root, "compare", experiments.compare(dataset, seed))
    if style == "json":
        show(result)
        return
    rows = []
    for name, runs in result["models"].items():
        scores = [r["test"] for r in runs]
        metrics = (
            {"rmse": mean(v["rmse"] for v in scores)}
            if dataset == "ratings"
            else {
                m: mean(v[m]["ndcg@10"] for v in scores)
                if all(v[m]["users"] for v in scores)
                else "N/A"
                for m in ("discovery", "repeat")
            }
        )
        rows.append({"model": name, **metrics})
    show(rows, "Test RMSE" if dataset == "ratings" else "Test NDCG@10")


@bench.command()
def hardware(seed: int = 42):
    """Time embedding training and scoring on this machine."""
    from benchmarks.performance import hardware_run

    show(experiments.record(root, "hardware", hardware_run(seed)))


@bench.command()
def latency(
    dataset: str = "demo",
    model: str = "user",
    clients: str = "1,10,25,50",
    requests: int = typer.Option(100, min=1, max=10000),
):
    """Start a temporary local HTTP server and run a bounded load test."""
    from benchmarks.performance import latency_run

    show(
        experiments.record(
            root,
            "latency",
            latency_run(
                root, dataset, model, [int(c) for c in clients.split(",")], requests
            ),
        )
    )


@app.command()
def report():
    """Build Markdown, HTML, charts and CSV from completed runs."""
    from benchmarks.publish import generate

    show({"report": str(generate(root))})


@app.command()
def serve(dataset: str = "demo", model: str | None = None, port: int = 8000):
    """Serve the registry on loopback. Restart after promotion."""
    import uvicorn

    from .api import create_app

    uvicorn.run(
        create_app(root=root, dataset=dataset, default=model),
        host="127.0.0.1",
        port=port,
        access_log=False,
    )


@app.command()
def dashboard(db: Path | None = None, port: int = 8765):
    """Start the original dashboard, using synthetic data unless --db is provided."""
    from . import demo as fixture
    from . import store, web

    if db is None:
        root.mkdir(parents=True, exist_ok=True)
        path = root / "dashboard.sqlite"
        conn = store.connect(path)
        store.import_events(conn, fixture.events())
        conn.close()
    web.serve(str(db or path), port, demo=db is None)


def main():
    try:
        app()
    except (ValueError, OSError, KeyError, RuntimeError, TypeError) as exc:
        typer.echo(
            json.dumps({"error": str(exc)})
            if "json" in sys.argv
            else f"Audino error • {exc}",
            err=True,
        )
        raise SystemExit(1) from None
