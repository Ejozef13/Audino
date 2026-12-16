import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

from music_discovery import demo, model, store


@unittest.skipUnless(
    all(
        importlib.util.find_spec(n)
        for n in ("torch", "implicit", "httpx", "fastapi", "scipy")
    ),
    "install benchmark extras",
)
class Benchmarks(unittest.TestCase):
    def test_training_only(self):
        from benchmarks.data import matrix, split

        train, valid, test = split(
            [("a", "i", 1, 1), ("a", "i", 1, 2), ("b", "j", 1, 3), ("c", "k", 1, 4)],
            3,
            4,
        )
        users, items, x = matrix(train)
        self.assertEqual((x.shape, x[0, 0]), ((1, 1), 2))
        self.assertNotIn("b", users)
        self.assertNotIn("k", items)
        self.assertEqual((len(valid), len(test)), (1, 1))

    def test_als_reference(self):
        from implicit.cpu.als import least_squares
        from scipy.sparse import csr_matrix

        x = csr_matrix([[2.0, 0, 1], [0, 1, 2]])
        a, b, loss = model.alternating(x, 3, 4, 42, track=True)
        self.assertTrue(np.all(np.diff(loss) <= 0))
        expected = np.empty_like(b)
        conf = x.copy()
        conf.data = 1 + 10 * np.log1p(conf.data)
        least_squares(conf.T.tocsr(), expected, a, 0.1)
        np.testing.assert_allclose(b, expected, atol=1e-9)
        np.testing.assert_allclose(model.alternating(x.toarray(), 3, 4, 42)[0], a)

    def test_metrics(self):
        from benchmarks.evaluate_ranking import metrics

        m = metrics([2, 1], {1, 3}, 5)
        self.assertAlmostEqual(m["ndcg"], 1 / (1 + np.log2(3)))
        self.assertEqual((m["mrr"], m["recall"], m["precision"]), (0.5, 0.5, 0.2))

    def test_cold_and_repeat(self):
        from benchmarks.evaluate_ranking import evaluate

        train = [("a", ("x", "1"), 1), ("b", ("y", "2"), 1)]
        future = train + [
            ("z", ("x", "1"), 1),
            ("a", ("y", "2"), 1),
            ("a", ("x", "3"), 1),
        ]
        for name, params in [
            (
                "bpr",
                {"factors": 2, "lr": 0.01, "epochs": 2, "batch": 4, "negatives": 2},
            ),
            ("user", {"k": 1}),
            ("item", {"k": 1}),
        ]:
            first, _ = evaluate(train, future, name, params, 42)
            second, _ = evaluate(train, future, name, params, 42)
            self.assertEqual(first["loss"], second["loss"])
            self.assertEqual(first["absent_tracks"], 1)
            for key in ("repeat", "cold", "discovery"):
                self.assertEqual(first[key]["recall@5"], 1.0)
                self.assertEqual(first[key]["ndcg@5"], second[key]["ndcg@5"])

    def test_ratings(self):
        from benchmarks.evaluate_ratings import evaluate

        for name, params in [
            ("mean", {}),
            ("bias", {}),
            ("knn", {"k": 1}),
            ("mf", {"factors": 2, "reg": 1, "iterations": 2}),
            ("torch", {"factors": 2, "lr": 0.01, "epochs": 2, "batch": 2}),
        ]:
            result, _ = evaluate([(0, 0, 1), (1, 1, 5)], [(2, 2, 4)], name, params, 42)
            self.assertEqual(result["rmse"], 1)
            self.assertEqual(result["warm"], 0)

    def test_api_roundtrip(self):
        from fastapi.testclient import TestClient

        from music_discovery.api import create_app

        db = store.connect(":memory:")
        store.import_events(db, demo.events())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.npz"
            model.fit(db, "2026-01-15T00:00:00Z", path)
            self.assertEqual(model.load(path)[3].shape, (6, 18))
            client = TestClient(create_app(path))
            self.assertEqual(
                client.post(
                    "/v1/recommend", json={"listener": "a", "k": 0}
                ).status_code,
                422,
            )
            batch = client.post(
                "/v1/batch",
                json={"queries": [{"listener": "demo"}, {"listener": "new"}]},
            ).json()
            self.assertEqual([r["cold"] for r in batch], [False, True])
            self.assertIn("popularity", batch[1]["items"][0]["method"])

    def test_zero_residuals_are_observed(self):
        from benchmarks.evaluate_ratings import evaluate

        train = [(0, 0, 3), (1, 1, 3)]
        for method, params in [
            ("torch", {"epochs": 2, "lr": 0.01, "batch": 2, "factors": 3}),
            ("mf", {"iterations": 2, "reg": 1, "factors": 3}),
        ]:
            result, _ = evaluate(train, [(1, 0, 3)], method, params, 42)
            self.assertTrue(np.isfinite(result["loss"]).all())

    def test_selection_uses_only_supplied_validation(self):
        from benchmarks.tune import select

        train = [(1, 2, 4)]
        valid = [(2, 3, 5)]

        def fake(rows, future, name, params, seed):
            self.assertIs(rows, train)
            self.assertIs(future, valid)
            return {"rmse": abs(params["k"] - 5), "loss": []}, None

        chosen, _ = select(
            "ratings", train, valid, fake, {"knn": [{"k": 1}, {"k": 4}]}, [42]
        )
        self.assertEqual(chosen["knn"]["k"], 4)
