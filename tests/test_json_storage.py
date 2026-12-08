from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from customer_order_manager_json import save_orders


class JsonStorageTests(unittest.TestCase):
    def test_failed_replacement_keeps_original_file_and_cleans_up(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "orders.json"
            path.write_bytes(b"[]\n")

            with patch.object(Path, "replace", side_effect=OSError("write failed")):
                with self.assertRaisesRegex(OSError, "write failed"):
                    save_orders(path, [{"id": 1}])

            self.assertEqual(path.read_bytes(), b"[]\n")
            self.assertEqual(list(Path(directory).iterdir()), [path])
