import json
import tempfile
import unittest
from pathlib import Path

from app import create_app


class MarketplaceApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = str(Path(self.temp_dir.name) / "test.sqlite3")
        self.app = create_app({"TESTING": True, "DATABASE": database})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_seeded_catalogue_and_search_are_relevant(self):
        catalogue = self.client.get("/api/catalogue").get_json()
        self.assertEqual(catalogue["total"], 1000)
        response = self.client.get("/api/search?q=lightweight+laptop+for+programming&max_price=60000&track=false")
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(payload["results"])
        self.assertIn("Laptops", payload["results"][0]["product"]["category"])
        self.assertTrue(all(result["product"]["price"] <= 60000 for result in payload["results"]))

    def test_catalogue_price_filter_is_exact(self):
        response = self.client.get("/api/search?q=&max_price=1000&track=false")
        self.assertTrue(all(result["product"]["price"] <= 1000 for result in response.get_json()["results"]))

    def test_stock_updates_are_versioned_and_reject_stale_writes(self):
        first = self.client.get("/api/products/MW-0001").get_json()
        updated = self.client.patch(
            "/api/products/MW-0001/stock",
            json={"delta": -1, "expected_version": first["version"]},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.get_json()["version"], first["version"] + 1)
        stale = self.client.patch(
            "/api/products/MW-0001/stock",
            json={"delta": -1, "expected_version": first["version"]},
        )
        self.assertEqual(stale.status_code, 409)

    def test_import_validation_and_version_history(self):
        product = {
            "title": "Test desk light",
            "description": "Adjustable LED lamp",
            "category": "Home / Workspace",
            "price": 1200,
            "stock": 4,
        }
        created = self.client.post("/api/products", json=product)
        self.assertEqual(created.status_code, 201)
        product_id = created.get_json()["id"]
        invalid = self.client.post("/api/products/import", json={"products": [{**product, "price": -1}]})
        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(len(self.client.get(f"/api/products/{product_id}").get_json()["versions"]), 1)

    def test_reset_restores_seed_data_and_can_be_repeated(self):
        response = self.client.post("/api/reset")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/catalogue").get_json()["total"], 1000)
        self.assertEqual(len(self.client.get("/api/events?limit=12000").get_json()["events"]), 240)

        repeated = self.client.post("/api/reset")
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(self.client.get("/api/catalogue").get_json()["total"], 1000)

    def test_analytics_and_algorithm_routes_return_measured_data(self):
        response = self.client.get("/api/analytics?window_minutes=60")
        self.assertEqual(response.status_code, 200)
        self.assertIn("p95", response.get_json()["latency_ms"])
        algorithms = self.client.get("/api/algorithms").get_json()["algorithms"]
        self.assertTrue(any(item["name"] == "HNSW" and item["status"] == "guided trace" for item in algorithms))
        benchmark = self.client.get("/api/algorithms/benchmark").get_json()
        self.assertTrue(benchmark["range_search"]["result_parity"])
        self.assertGreaterEqual(benchmark["retrieval"]["exact_vs_ann_top10_overlap"], 0)

    def test_invalid_api_request_returns_json_error(self):
        response = self.client.get("/api/search?min_price=70000&max_price=100")
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
