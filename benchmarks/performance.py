"""Bounded, loopback-only requests to a disposable one-worker server."""

import asyncio
import os
import resource
import socket
import threading
import time

import numpy as np

from . import profiles


def percentiles(ms):
    return {
        f"p{k}_ms": float(np.percentile(ms, k)) if ms else None for k in (50, 95, 99)
    }


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


async def workload(port, users, method, clients, count, batch):
    import httpx

    times = []
    failures = 0
    path = "/v1/batch" if batch > 1 else "/v1/recommend"
    async with httpx.AsyncClient(
        base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=10
    ) as client:

        async def send(i):
            queries = [
                {"listener": users[(i + j) % len(users)], "method": method, "k": 10}
                for j in range(batch)
            ]
            response = await client.post(
                path, json={"queries": queries} if batch > 1 else queries[0]
            )
            response.raise_for_status()
            result = response.json()
            if batch == 1:
                result = [result]
            if len(result) != batch or any(
                "items" not in row or row["cold"] for row in result
            ):
                raise ValueError("Unexpected response")

        await asyncio.gather(*(send(i) for i in range(clients)))

        async def worker(j):
            nonlocal failures
            for i in range(j, count, clients):
                start = time.perf_counter()
                try:
                    await send(i)
                except (httpx.HTTPError, ValueError):
                    failures += 1
                else:
                    times.append((time.perf_counter() - start) * 1000)

        t = time.perf_counter()
        await asyncio.gather(*(worker(j) for j in range(clients)))
        duration = time.perf_counter() - t
    return {
        "clients": clients,
        "batch": batch,
        "requests": count,
        "seconds": duration,
        "successful_rps": len(times) / duration,
        "errors": failures,
        "error_rate": failures / count,
        **percentiles(times),
    }


def latency_run(root, dataset, model, clients, requests):
    import uvicorn

    from music_discovery import api, registry

    if (
        not clients
        or len(clients) > 10
        or not all(1 <= c <= min(50, requests) for c in clients)
    ):
        raise ValueError("Choose 1–50 clients, at most the request count")
    start = time.perf_counter()
    loaded = registry.resolve(root, dataset, model)
    load_seconds = time.perf_counter() - start
    users = list(loaded.users)
    times = []
    for j in range(105):
        start = time.perf_counter()
        loaded.recommend(users[j % len(users)])
        if j >= 5:
            times.append((time.perf_counter() - start) * 1000)
    server = uvicorn.Server(
        uvicorn.Config(
            api.create_app(root=root, dataset=dataset, default=model),
            log_level="warning",
            access_log=False,
            lifespan="off",
        )
    )
    with socket.socket() as sock:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        worker = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                time.sleep(0.01)
            if not server.started:
                raise RuntimeError("Server failed to start")
            runs = [
                asyncio.run(workload(port, users, model, c, requests, b))
                for b in (1, 8)
                for c in clients
            ]
        finally:
            server.should_exit = True
            worker.join(12)
    return {
        "model": model,
        "tcp_nodelay": True,
        "dataset": dataset,
        "version": loaded.meta["version"],
        "params": loaded.meta["params"],
        "seed": loaded.meta["seed"],
        "artifact_bytes": loaded.meta["size"],
        "load_seconds": load_seconds,
        "inference": percentiles(times),
        "http": runs,
        "peak_process_mib": peak(),
    }


def hardware_run(seed):
    import torch

    from . import evaluate_ranking, evaluate_ratings
    from .data import matrix
    from .models import embeddings

    torch.set_num_threads(1)
    device = os.getenv("AUDINO_DEVICE", "cpu")

    def sync():
        if device == "cuda":
            torch.cuda.synchronize()

    results = {}
    for dataset, name in [("music", "bpr"), ("ratings", "torch")]:
        params = profiles.DEFAULT[dataset]["selected"][name]
        train, valid, _ = profiles.load(dataset)
        _, _, x = matrix(train)
        if name == "torch":
            mean, a, b = evaluate_ratings.biases(x, 10)
            u, i = x.nonzero()
            x.data -= mean + a[u] + b[i]
        embeddings(x, seed, **{**params, "epochs": 1})
        sync()
        if device == "cuda":
            torch.cuda.reset_peak_memory_stats()
        start = time.perf_counter()
        left, right, loss = embeddings(x, seed, **params)
        sync()
        duration = time.perf_counter() - start
        left, right = [torch.as_tensor(v, device=device) for v in (left, right)]

        def timing(n):
            samples = []
            for j in range(105):
                sync()
                start = time.perf_counter()
                _output = left[:n] @ right.T
                sync()
                if j >= 5:
                    samples.append(1000 * (time.perf_counter() - start))
            return {
                "mean_ms": float(np.mean(samples)),
                "rows_per_second": 1000 * n / np.mean(samples),
                **percentiles(samples),
            }

        result = {
            "params": params,
            "training_s": duration,
            "seconds_per_epoch": duration / params["epochs"],
            "loss": loss,
            "single": timing(1),
            "batch32": timing(32),
            "peak_process_mib": peak(),
            "peak_gpu_mib": torch.cuda.max_memory_allocated() / 2**20
            if device == "cuda"
            else None,
        }
        r = (evaluate_ranking if name == "bpr" else evaluate_ratings).evaluate(
            train, valid, name, params, seed
        )[0]
        result["validation"] = r["discovery"]["ndcg@10"] if name == "bpr" else r["rmse"]
        results[name] = result
    return {
        "seed": seed,
        "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
        "hip": torch.version.hip,
        "measurements": results,
    }
