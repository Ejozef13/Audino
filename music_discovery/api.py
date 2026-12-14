"""Local inference on trusted Audino NPZ artifacts. No listener IDs in logs."""

import asyncio
import json
import logging
import os
import time
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

from .model import load, rank


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    listener: str = Field(min_length=1, max_length=128)
    method: Literal["als", "artist", "popularity", "user", "item", "bpr"] | None = None
    track: int | None = Field(default=None, ge=0)
    mode: Literal["discovery", "repeat", "artist", "similar"] = "discovery"
    k: int = Field(default=10, ge=1, le=50)


class Batch(BaseModel):
    queries: list[Query] = Field(min_length=1, max_length=32)


class Item(BaseModel):
    source: str
    track_id: str
    title: str | None
    artist: str
    method: str
    score: FiniteFloat
    availability: str


class Response(BaseModel):
    cold: bool
    items: list[Item]


def create_app(path=None, root=None, dataset="demo", default=None):
    start = time.perf_counter()
    log = logging.getLogger("uvicorn.error")
    app = FastAPI(title="Audino", version="3")
    available = {}
    legacy = None
    root = root or os.environ.get("AUDINO_REGISTRY")
    if root:
        from .registry import METHODS, resolve

        for name in METHODS:
            try:
                available[name] = resolve(root, dataset, name)
            except (OSError, ValueError, KeyError, TypeError):
                log.warning(json.dumps({"event": "unavailable", "method": name}))
        if default is None:
            try:
                available[None] = resolve(root, dataset)
            except (ValueError, OSError, KeyError, TypeError):
                available[None] = available.get("popularity")
        else:
            available[None] = available.get(default)
    else:
        legacy = load(path or os.getenv("AUDINO_MODEL", "artifacts/fixture-model.npz"))
    elapsed = time.perf_counter() - start
    counters = {"requests": 0, "errors": 0, "inference_seconds": 0.0}

    @app.middleware("http")
    async def limits(request: Request, call_next):
        counters["requests"] += 1

        async def process():
            size = 0
            body = bytearray()
            async for chunk in request.stream():
                size += len(chunk)
                if size > 16384:
                    return JSONResponse({"detail": "Request exceeds 16 KiB"}, 413)
                body.extend(chunk)
            request._body = bytes(body)
            return await call_next(request)

        try:
            response = await asyncio.wait_for(process(), timeout=10)
        except TimeoutError:
            response = JSONResponse({"detail": "Request timeout"}, 504)
        if response.status_code >= 400:
            counters["errors"] += 1
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse(
            {"detail": "Invalid request", "fields": [e["loc"] for e in exc.errors()]},
            422,
        )

    @app.get("/health")
    def health():
        return {
            "ready": legacy is not None or available.get(None) is not None,
            "version": 3 if root else 1,
        }

    @app.get("/ready")
    def ready():
        if not health()["ready"]:
            raise HTTPException(503, "No default model available")
        return {
            **health(),
            "models": [m for m in available if m],
            "load_seconds": elapsed,
        }

    @app.get("/metrics")
    async def metrics():
        return counters

    @app.post("/v1/recommend")
    def recommend(query: Query) -> Response:
        start = time.perf_counter()
        if legacy is not None:
            if query.method in ("user", "item", "bpr") or query.mode in (
                "artist",
                "similar",
            ):
                raise HTTPException(422, "Requires registry mode")
            cold = query.listener not in legacy[0]["users"]
            items = rank(
                *legacy, query.listener, query.method or "als", query.mode, query.k
            )
            method = query.method or "als"
        else:
            model = available.get(query.method)
            if model is None:
                raise HTTPException(503, "Model unavailable")
            cold = query.listener not in model.users
            method = model.scorer.name
            try:
                items = model.recommend(
                    query.listener, query.k, query.mode, query.track
                )
            except ValueError as e:
                raise HTTPException(422, str(e)) from e
        duration = time.perf_counter() - start
        counters["inference_seconds"] += duration
        log.info(
            json.dumps(
                {
                    "event": "recommend",
                    "method": method,
                    "mode": query.mode,
                    "cold": cold,
                    "returned": len(items),
                    "ms": 1000 * duration,
                }
            )
        )
        return Response(cold=cold, items=items)

    @app.post("/v1/batch")
    def batch(body: Batch) -> list[Response]:
        return [recommend(q) for q in body.queries]

    return app
