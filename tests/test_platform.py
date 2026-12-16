import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from benchmarks import evaluate_ranking, evaluate_ratings, profiles
from music_discovery import api, cli, registry


class Platform(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.runner = CliRunner()

    def call(self, *args):
        return self.runner.invoke(
            cli.app, ["--output", str(self.root), "--format", "json", *args]
        )

    def test_commands(self):
        self.assertNotEqual(self.call("recommend").exit_code, 0)
        self.assertNotEqual(self.call("recommend", "-k", "0").exit_code, 0)
        self.assertNotEqual(
            self.call("data", "validate", "--dataset", "invalid").exit_code, 0
        )
        with patch("pathlib.Path.exists", return_value=False):
            self.assertNotEqual(
                self.call("data", "validate", "--dataset", "wide").exit_code, 0
            )
        self.assertEqual(self.call("demo").exit_code, 0)
        self.assertEqual(len(json.loads(self.call("models", "list").output)), 6)
        self.assertEqual(len(json.loads(self.call("recommend", "-k", "2").output)), 2)
        with patch("torch.cuda.is_available", return_value=False):
            self.assertEqual(
                json.loads(self.call("--device", "auto", "doctor").output)["device"],
                "cpu",
            )
            self.assertNotEqual(self.call("--device", "gpu", "doctor").exit_code, 0)

    def test_registry(self):
        metadata = [
            registry.train(self.root, "demo", name) for name in registry.METHODS
        ]
        best = max(metadata, key=lambda m: m["score"])
        worst = min(metadata, key=lambda m: m["score"])
        with self.assertRaises(ValueError):
            registry.promote(self.root, worst["id"])
        registry.promote(self.root, best["id"])
        self.assertEqual(registry.resolve(self.root, "demo").meta["id"], best["id"])
        client = TestClient(api.create_app(root=self.root))
        self.assertEqual(client.get("/ready").status_code, 200)
        for m in metadata:
            model = registry.Model(self.root, m["id"])
            body = {"listener": "demo", "method": m["algorithm"], "k": 3}
            actual = client.post("/v1/recommend", json=body).json()
            self.assertEqual(actual["items"], model.recommend("demo", 3))
            self.assertTrue(actual["items"])
            self.assertFalse(actual["cold"])
        self.assertEqual(
            client.post("/v1/batch", json={"queries": [body] * 33}).status_code, 422
        )
        self.assertEqual(
            client.post("/v1/batch", content=b"a" * 17000).status_code, 413
        )
        result = client.post(
            "/v1/batch", json={"queries": [body, {"listener": "new"}]}
        ).json()
        self.assertTrue(result[1]["cold"])
        self.assertEqual(
            client.post(
                "/v1/recommend",
                json={"listener": "demo", "mode": "similar", "track": 1},
            ).status_code,
            200,
        )
        (registry.directory(self.root, best["id"]) / "model.npz").write_bytes(
            b"invalid"
        )
        with self.assertRaises(ValueError):
            registry.Model(self.root, best["id"])
        self.assertEqual(
            TestClient(api.create_app(root=self.root)).get("/ready").status_code, 200
        )

    def test_metrics(self):
        r = evaluate_ranking.metrics([4, 3, 1], {3, 1}, 3)
        self.assertAlmostEqual(r["ndcg"], (1 / np.log2(3) + 0.5) / (1 + 1 / np.log2(3)))
        self.assertEqual(
            (r["precision"], r["recall"], r["hit"], r["mrr"]), (2 / 3, 1, 1, 0.5)
        )
        self.assertEqual(evaluate_ranking.metrics([4], {3}, 1)["hit"], 0)
        train = [("a", ("x", "1"), 1), ("b", ("y", "2"), 1), ("b", ("z", "3"), 1)]
        result, _ = evaluate_ranking.evaluate(
            train, [("a", ("y", "2"), 1)], "popularity", {}, 42
        )
        self.assertEqual(result["discovery"]["coverage@5"], 2 / 3)
        self.assertEqual(result["discovery"]["diversity@5"], 1)
        self.assertEqual(result["discovery"]["precision@5"], 0.2)
        with self.assertRaises(ValueError):
            profiles.validate("demo", [[], [], []])

    def test_cohorts(self):
        result, _ = evaluate_ratings.evaluate(
            [(1, 1, 3)], [(1, 1, 3), (1, 2, 4), (2, 1, 5), (2, 2, 2)], "mean", {}, 42
        )
        self.assertEqual(
            [c["count"] for c in result["cohorts"].values()], [4, 1, 1, 1, 1]
        )
        self.assertEqual(result["mae"], 1)
        self.assertEqual(result["mse"], 1.5)
        self.assertAlmostEqual(result["rmse"], 1.5**0.5)

    def test_feedback_stays_out_of_report(self):
        from benchmarks.experiments import record
        from benchmarks.publish import generate

        registry.train(self.root, "demo", "user")
        saved = json.loads(
            self.call("recommend", "--save", "--listener", "private-example").output
        )
        track = saved["items"][0]["track_id"]
        self.assertEqual(
            self.call("feedback", saved["id"], track, "dismiss").exit_code, 0
        )
        self.assertNotEqual(
            self.call("feedback", saved["id"], "9999", "save").exit_code, 0
        )
        self.assertEqual(len(json.loads(self.call("history").output)), 1)
        record(self.root, "hardware", {"measurements": {}})
        report = generate(self.root)
        self.assertNotIn("private-example", (report / "runs.json").read_text())
        self.assertNotEqual(report, generate(self.root))

    def test_missing_service(self):
        client = TestClient(api.create_app(root=self.root))
        self.assertEqual(client.get("/ready").status_code, 503)
        self.assertEqual(
            client.post("/v1/recommend", json={"listener": "demo"}).status_code, 503
        )

    def test_empty_discovery_cohort(self):
        result = self.runner.invoke(
            cli.app,
            ["--output", str(self.root), "benchmark", "compare", "--dataset", "demo"],
        )
        self.assertEqual(result.exit_code, 0, result.exception)
        self.assertIn("N/A", result.output)
        self.assertEqual(self.call("report").exit_code, 0)
