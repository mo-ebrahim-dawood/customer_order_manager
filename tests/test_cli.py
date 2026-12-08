from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SQLITE = "customer_order_manager.py"
JSON = "customer_order_manager_json.py"
LEGACY_JSON = "customer_order_manger_json.py"


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def run_cli(self, script, *choices):
        return subprocess.run(
            [sys.executable, str(ROOT / script)],
            cwd=self.directory,
            input="\n".join(choices) + "\n",
            capture_output=True,
            text=True,
            timeout=10,
        )

    def assert_success(self, result, *messages):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        for message in (*messages, "Goodbye!"):
            self.assertIn(message, result.stdout)

    def test_json_order_lifecycle(self):
        self.assert_success(
            self.run_cli(LEGACY_JSON, "1", "Test Customer", "Notebook", "2", "3.50", "6"),
            "Order added successfully. Order ID: 1",
        )
        result = self.run_cli(LEGACY_JSON, "2", "3", "test customer", "5", "6")
        self.assert_success(result, "Total sales: 7.00 EGP")
        self.assertEqual(result.stdout.count("Customer: Test Customer | Product: Notebook"), 2)
        self.assert_success(
            self.run_cli(LEGACY_JSON, "4", "99", "4", "1", "5", "6"),
            "Order not found.",
            "Order 1 was cancelled.",
            "Total sales: 0.00 EGP",
        )
        self.assert_success(
            self.run_cli(LEGACY_JSON, "3", "Test Customer", "6"),
            "No orders found for this customer.",
        )

    def test_sqlite_order_lifecycle(self):
        self.assert_success(
            self.run_cli(SQLITE, "1", "Test Customer", "Notebook", "2", "3.50", "7"),
            "Order added successfully. Order ID: 1",
        )
        result = self.run_cli(SQLITE, "2", "3", "test customer", "6", "7")
        self.assert_success(result, "Total sales: 7.00 EGP")
        self.assertEqual(result.stdout.count("Customer: Test Customer | Product: Notebook"), 2)
        self.assert_success(
            self.run_cli(SQLITE, "4", "1", "3", "4", "7"), "Order 1 was updated."
        )
        self.assert_success(
            self.run_cli(SQLITE, "6", "4", "99", "3", "4", "5", "1", "6", "7"),
            "Total sales: 12.00 EGP",
            "Order not found.",
            "Order 1 was cancelled.",
            "Total sales: 0.00 EGP",
        )
        self.assert_success(
            self.run_cli(SQLITE, "3", "Test Customer", "7"),
            "No orders found for this customer.",
        )

    def test_both_clis_reprompt_on_invalid_input(self):
        for script, exit_choice, sales in [(SQLITE, "7", "6"), (JSON, "6", "5")]:
            with self.subTest(script=script):
                self.assert_success(
                    self.run_cli(
                        script, "9", "1", "  ", "Test Customer", "", "Notebook",
                        "x", "0", str(2**63), "3",
                        "bad", "NaN", "Infinity", "0", "0.001", "0.10", sales, exit_choice,
                    ),
                    "Invalid choice.",
                    "This field cannot be empty.",
                    "Please enter a valid whole number.",
                    "Please enter a whole number from 1 to",
                    "Please enter a valid price.",
                    "Please enter a finite price",
                    "Please enter a price with at most two decimal places.",
                    "Total sales: 0.30 EGP",
                )

    def test_currency_totals_at_large_quantities(self):
        for script, sales, exit_choice in [(SQLITE, "6", "7"), (JSON, "5", "6")]:
            with self.subTest(script=script):
                self.assert_success(
                    self.run_cli(
                        script, "1", "Test Customer", "Notebook", str(2**63 - 1),
                        "999999999999.99", sales, exit_choice,
                    ),
                    "Total sales: 9223372036854683573279631452241.93 EGP",
                )

    def test_existing_json_format_and_sub_cent_prices(self):
        path = self.directory / "orders.json"
        orders = [{
            "id": 5, "customer_name": "Test Customer", "product_name": "Notebook",
            "quantity": 4, "unit_price": 0.125,
        }]
        path.write_text(json.dumps(orders), encoding="utf-8")
        self.assert_success(
            self.run_cli(JSON, "5", "1", "Test Customer", "Pen", "1", "1.25", "6"),
            "Total sales: 0.50 EGP",
            "Order added successfully. Order ID: 6",
        )
        saved_orders = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved_orders[0], orders[0])
        self.assertEqual(saved_orders[1]["unit_price"], 1.25)

    def test_existing_sqlite_schema_and_sub_cent_prices(self):
        path = self.directory / "orders.db"
        with closing(sqlite3.connect(path)) as connection:
            connection.executescript("""
                CREATE TABLE orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    unit_price REAL NOT NULL CHECK(unit_price > 0)
                );
                INSERT INTO orders VALUES (5, 'Test Customer', 'Notebook', 4, 0.125);
            """)
            schema = connection.execute(
                "SELECT sql FROM sqlite_master WHERE name = 'orders'"
            ).fetchone()

        self.assert_success(
            self.run_cli(SQLITE, "6", "1", "Test Customer", "Pen", "1", "1.25", "7"),
            "Total sales: 0.50 EGP",
            "Order added successfully. Order ID: 6",
        )
        with closing(sqlite3.connect(path)) as connection:
            self.assertEqual(
                connection.execute("SELECT sql FROM sqlite_master WHERE name = 'orders'").fetchone(),
                schema,
            )
            self.assertEqual(
                connection.execute("SELECT id, unit_price FROM orders ORDER BY id").fetchall(),
                [(5, 0.125), (6, 1.25)],
            )

    def test_invalid_json_is_reported_without_rewriting_file(self):
        path = self.directory / "orders.json"
        for contents in (b"{", b"{}", b"[{}]", b"\xff"):
            with self.subTest(contents=contents):
                path.write_bytes(contents)
                result = self.run_cli(JSON, "6")
                self.assertEqual(result.returncode, 1)
                self.assertIn("Storage error:", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(path.read_bytes(), contents)

    def test_invalid_database_is_reported_without_rewriting_file(self):
        path = self.directory / "orders.db"
        contents = b"This is not a database."
        path.write_bytes(contents)
        result = self.run_cli(SQLITE, "7")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Storage error:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(path.read_bytes(), contents)

    def test_eof_before_order_is_complete_does_not_save_it(self):
        for script, filename in [(SQLITE, "orders.db"), (JSON, "orders.json")]:
            with self.subTest(script=script):
                result = self.run_cli(script, "1", "Test Customer")
                self.assert_success(result, "Input interrupted.")
                self.assertNotIn("Order added successfully", result.stdout)
                if script == SQLITE:
                    with closing(sqlite3.connect(self.directory / filename)) as connection:
                        count = connection.execute("SELECT COUNT(*) FROM orders").fetchone()
                    self.assertEqual(count, (0,))
                else:
                    self.assertFalse((self.directory / filename).exists())
