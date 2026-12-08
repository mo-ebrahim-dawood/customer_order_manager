import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import order_manager_more_tables as manager


class OrderManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        db = patch.object(manager, "DATABASE", str(Path(self.temp.name) / "test.db"))
        db.start()
        self.addCleanup(db.stop)
        manager.initialize_database()
        with contextlib.closing(manager.connect_db()) as conn:
            conn.execute("INSERT INTO customers(customer_name) VALUES (?)", ("Demo Customer",))
            conn.execute("INSERT INTO products(product_name, price, stock) VALUES (?, ?, ?)", ("Mouse", 50, 10))
            conn.commit()

    def stock(self):
        with contextlib.closing(manager.connect_db()) as conn:
            return conn.execute("SELECT stock FROM products WHERE product_id=1").fetchone()[0]

    def create_order(self):
        with patch("builtins.input", side_effect=["1", "1", "3", "n"]), contextlib.redirect_stdout(io.StringIO()):
            manager.add_order()
        return manager.get_order_rows(order_id=1)[0]

    def test_create_and_search(self):
        row = self.create_order()
        self.assertEqual(row["quantity"], 3)
        self.assertEqual(self.stock(), 7)
        self.assertEqual(manager.calculate_total_value(), 150)
        self.assertEqual(len(manager.get_order_rows(customer_name="demo customer")), 1)

    def test_update_and_reject_insufficient_stock(self):
        row = self.create_order()
        ok, _ = manager.update_order_item(1, row["order_item_id"], 5, 50)
        self.assertTrue(ok)
        self.assertEqual(self.stock(), 5)
        ok, _ = manager.update_order_item(1, row["order_item_id"], 11, 50)
        self.assertFalse(ok)
        self.assertEqual(self.stock(), 5)
        self.assertEqual(manager.calculate_total_value(), 250)

    def test_cancel_restores_stock(self):
        self.create_order()
        self.assertTrue(manager.cancel_order(1))
        self.assertEqual(self.stock(), 10)
        self.assertEqual(manager.calculate_total_value(), 0)
        self.assertFalse(manager.cancel_order(1))

    def test_foreign_keys(self):
        import sqlite3
        with contextlib.closing(manager.connect_db()) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO orders(customer_id, order_date) VALUES (999, '2026-01-01')")


if __name__ == "__main__":
    unittest.main()
