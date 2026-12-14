"""Local inference on trusted Audino NPZ artifacts. No listener IDs in logs."""

import json
import logging
import os
import time
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

from .model import load, rank


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    listener: str = Field(min_length=1, max_length=128)
    method: Literal["als", "artist", "popularity"] = "als"
    mode: Literal["discovery", "repeat"] = "discovery"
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


def create_app(path=None):
    model = load(path or os.getenv("AUDINO_MODEL", "artifacts/fixture-model.npz"))
    app = FastAPI(title="Audino local recommendations", version="1")
    log = logging.getLogger("uvicorn.error")

    @app.get("/health")
    def health():
        return {"ready": True, "version": model[0].get("version", 1)}

    @app.post("/v1/recommend")
    def recommend(query: Query) -> Response:
        start = time.perf_counter()
        cold = query.listener not in model[0]["users"]
        items = rank(*model, query.listener, query.method, query.mode, query.k)
        log.info(
            json.dumps(
                {
                    "event": "recommend",
                    "method": query.method,
                    "mode": query.mode,
                    "cold": cold,
                    "returned": len(items),
                    "ms": 1000 * (time.perf_counter() - start),
                }
            )
        )
        return Response(cold=cold, items=items)

    @app.post("/v1/batch")
    def batch(body: Batch) -> list[Response]:
        return [recommend(q) for q in body.queries]

    return app
