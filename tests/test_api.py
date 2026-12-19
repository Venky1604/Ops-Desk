import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from api import create_app, suggest_category

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = str(Path(self.temp.name) / "test.db")
        self.client = TestClient(create_app(self.db))
        self.client.__enter__()
    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()
    def example(self):
        return {"title": "Menu not updating", "description": "Menu not syncing to delivery app", "category": "delivery"}
    def test_health_and_ui(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.assertIn("Support tickets", self.client.get("/").text)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)
    def test_create_and_list(self):
        response = self.client.post("/api/tickets", json=self.example())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get("/api/tickets").json(), [response.json()])
    def test_human_override(self):
        suggestion = self.client.post("/api/suggest", json={"description": "account password reset"}).json()
        self.assertTrue(suggestion["requires_human_review"])
        self.assertEqual(suggestion["category"], "account")
        data = self.example()
        data["category"] = "other"
        self.assertEqual(self.client.post("/api/tickets", json=data).json()["category"], "other")
    def test_invalid_input(self):
        self.assertEqual(self.client.post("/api/tickets", json={"title": "x"}).status_code, 422)
        data = self.example()
        data["category"] = "invalid"
        self.assertEqual(self.client.post("/api/tickets", json=data).status_code, 422)
        self.assertEqual(self.client.post("/api/suggest", json={"description": "short"}).status_code, 422)
    def test_resolve_filter_reopen(self):
        ticket = self.client.post("/api/tickets", json=self.example()).json()
        url = f"/api/tickets/{ticket['id']}"
        self.assertEqual(self.client.patch(url, json={"status": "resolved"}).json()["status"], "resolved")
        self.assertEqual(self.client.get("/api/tickets?status=open").json(), [])
        self.assertEqual(len(self.client.get("/api/tickets?status=resolved").json()), 1)
        self.assertEqual(self.client.patch(url, json={"status": "open"}).json()["status"], "open")
    def test_missing_and_invalid_status(self):
        self.assertEqual(self.client.patch("/api/tickets/100", json={"status": "resolved"}).status_code, 404)
        self.assertEqual(self.client.patch("/api/tickets/100", json={"status": "invalid"}).status_code, 422)
    def test_sql_injection_like_text_stored_as_text(self):
        data = self.example()
        data["title"] = "'; DROP TABLE tickets; --"
        self.assertEqual(self.client.post("/api/tickets", json=data).status_code, 201)
        self.assertEqual(self.client.get("/api/tickets").json()[0]["title"], data["title"])
        self.assertEqual(self.client.post("/api/tickets", json=self.example()).status_code, 201)
    def test_persistence(self):
        row = self.client.post("/api/tickets", json=self.example()).json()
        with TestClient(create_app(self.db)) as another:
            self.assertEqual(another.get("/api/tickets").json(), [row])
    def test_openapi_contract(self):
        schema = self.client.get("/openapi.json").json()
        self.assertIn("/api/tickets", schema["paths"])
        self.assertIn("/api/tickets/{ticket_id}", schema["paths"])
    def test_model_labels(self):
        for text, expected in [("website not loading", "website"), ("delivery order delayed", "delivery"), ("account password reset", "account")]:
            result = suggest_category(text)
            self.assertEqual(result["category"], expected)
            self.assertTrue(0 <= result["model_score"] <= 1)
            self.assertTrue(result["requires_human_review"])
if __name__ == "__main__":
    unittest.main()
