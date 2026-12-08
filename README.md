# Customer Order Manager

A Python command-line application for recording customer orders and tracking
sales in Egyptian pounds (EGP). The project implements the same order workflow
with two storage approaches so you can compare how they read, write, and search
the data.

## Run locally

Use Python 3.10 or newer. The project uses only the Python standard library.

From the repository root, choose a version:

```sh
python3 customer_order_manager_json.py
python3 customer_order_manager.py
```

The original spelling `customer_order_manger_json.py` also works. Each CLI
creates its data file in the current working directory. Existing `orders.json`
and `orders.db` files can be used in place.

| Capability | JSON | SQLite |
| --- | --- | --- |
| Add, list, search, cancel, and total orders | Yes | Yes |
| Update quantity and price for an existing order | | Yes |
| Data file | `orders.json` | `orders.db` |
| Storage behavior | Reads the orders into memory and replaces the whole file on a write | Uses parameterized queries and transactions for individual rows |

### Sample session

In either version, choose **Add a new order** and enter the following values:

```text
Customer name: Sample Customer
Product name: Notebook
Quantity: 2
Unit price: 3.50
Order added successfully. Order ID: 1
```

On a fresh data file, choose **Calculate total sales** to see
`Total sales: 7.00 EGP`. Restart the program and choose **View all orders**
to see the saved order.

## Design and data compatibility

- Both CLIs share input validation and monetary calculations. Each keeps its
  own menu and storage code. SQLite retains its original schema and JSON
  retains its original record format.
- New prices must be positive, finite, and specified to the nearest piastre
  (up to two decimal places). The maximum unit price is 999,999,999,999.99 EGP.
  New quantities must fit SQLite's signed 64-bit integer range. Totals use
  decimal arithmetic and round for display. Existing finite prices with
  fractions of a piastre are still read at their stored precision.
- JSON writes use a temporary file in the same directory and replace the data
  file only after serialization succeeds. The JSON version is intended for
  one running instance per data file. Simultaneous writers can overwrite one
  another's changes.
- SQLite uses its existing case-insensitive matching for ASCII names.
  JSON uses Python's Unicode case folding.
- A storage error is reported on standard error and exits with status 1.
  Malformed JSON is left on disk so it can be repaired.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

Tests launch both CLIs against temporary directories and cover persistence,
legacy data, invalid input, and storage failures. GitHub Actions runs the
suite on Python 3.10 and 3.12.

## Repository layout

| Path | Purpose |
| --- | --- |
| `customer_order_manager.py` | SQLite CLI and queries |
| `customer_order_manager_json.py` | JSON CLI and file storage |
| `customer_order_manger_json.py` | Compatibility launcher |
| `order_cli.py` | Shared validation and display helpers |
| `tests/` | Automated tests |


## Relational database version

A more advanced SQLite implementation is available in [`relational/`](relational/README.md). It models customers, products, orders and order items with foreign keys, inventory checks, transactions and sales reporting. The original JSON and single-table SQLite CLIs remain available above.

## Author

Mohamed Dawood

GitHub: [mo-ebrahim-dawood](https://github.com/mo-ebrahim-dawood)
