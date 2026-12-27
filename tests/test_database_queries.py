import unittest
from unittest.mock import MagicMock, patch

from database import db


class QueryTests(unittest.TestCase):
    @patch("database.db.connect")
    def test_insert_binds_values(self, connect):
        connection = MagicMock()
        connect.return_value.__enter__.return_value = connection
        connection.execute.return_value.fetchone.return_value = {"id": 7}
        value = "Example'); DELETE FROM public.smartphones; --"
        self.assertEqual(db.create_smartphone({"model": value}), {"id": 7})
        query, values = connection.execute.call_args.args
        self.assertIn('"model"', query.as_string())
        self.assertNotIn(value, query.as_string())
        self.assertEqual(values, [value])

    def test_rejects_unknown_column(self):
        with self.assertRaises(ValueError):
            db.create_smartphone({"id": 8})

    @patch("database.db.connect")
    def test_update_targets_one_id(self, connect):
        connection = MagicMock()
        connect.return_value.__enter__.return_value = connection
        db.update_smartphone(7, {"price": 12000})
        query, values = connection.execute.call_args.args
        self.assertIn("WHERE id = %s", query.as_string())
        self.assertEqual(values, [12000, 7])


if __name__ == "__main__":
    unittest.main()
