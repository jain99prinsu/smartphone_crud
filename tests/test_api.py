import unittest
from decimal import Decimal
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.main import app
from backend.models import SmartphoneData
from database.db import COLUMNS


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_schema_matches_database_allowlist(self):
        self.assertEqual(set(SmartphoneData.model_fields), set(COLUMNS))

    def test_home(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    @patch("backend.main.db.list_smartphones", return_value=[{"id": 1, "rating": Decimal("4.5")}])
    def test_list(self, query):
        response = self.client.get("/smartphones?limit=10&offset=2")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["rating"], "4.5")
        query.assert_called_once_with(10, 2)

    @patch("backend.main.db.get_smartphone", return_value=None)
    def test_missing_record(self, query):
        self.assertEqual(self.client.get("/smartphones/99").status_code, 404)
        query.assert_called_once_with(99)

    @patch("backend.main.db.create_smartphone", return_value={"id": 3, "model": "Test"})
    def test_create(self, query):
        response = self.client.post("/smartphones", json={"model": "Test"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["id"], 3)
        query.assert_called_once_with({"model": "Test"})

    def test_reject_client_id_and_bad_limit(self):
        self.assertEqual(self.client.post("/smartphones", json={"id": 4}).status_code, 422)
        self.assertEqual(self.client.get("/smartphones?limit=0").status_code, 422)

    @patch("backend.main.db.update_smartphone", return_value={"id": 3, "model": "Changed"})
    def test_replace(self, query):
        response = self.client.put("/smartphones/3", json={"model": "Changed"})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(query.call_args.args[1]["price"])

    @patch("backend.main.db.delete_smartphone", return_value={"id": 3})
    def test_delete(self, query):
        self.assertEqual(self.client.delete("/smartphones/3").status_code, 204)
        query.assert_called_once_with(3)


if __name__ == "__main__":
    unittest.main()
