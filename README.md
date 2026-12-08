# Customer Order Manager

A Python order and inventory management project built around a relational SQLite database. It manages customers, products, multi-item orders, stock levels, and sales reports while keeping order and inventory changes consistent through database transactions.

The project evolved from JSON file storage to a single-table SQLite application and finally to a four-table relational system.

## Relational Order Manager (V3)

The most advanced implementation in this repository.

**[Source code](relational/order_manager_more_tables.py) · [Detailed documentation](relational/README.md) · [Automated tests](relational/test_order_manager.py)**

### Key features

- Customer and product management.
- Orders containing multiple products, with a separate record for each order item.
- Inventory tracking and stock availability checks before placing or updating orders.
- Order item updates and cancellation with automatic stock restoration.
- Customer-based order search, total sales calculations, and product-level sales reporting.

### Database architecture

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--o{ order_items : contains
    products ||--o{ order_items : references
```

| Table | Responsibility |
| --- | --- |
| `customers` | Customer records |
| `products` | Product information, prices, and available stock |
| `orders` | Order records associated with customers |
| `order_items` | Products, quantities, and unit prices for each order |

### Engineering concepts

- Relational database design and foreign-key relationships.
- SQL joins and aggregate queries for order details and sales reports.
- Parameterized SQL queries and database constraints.
- Transactions and rollback handling for order creation, updates, and cancellation.
- Historical unit prices stored with order items, independently of current product prices.
- Automated regression tests using temporary databases.

### Run the relational version

Python 3.10 or newer is required. No external Python packages are needed.

```bash
cd relational
python order_manager_more_tables.py
```

The application creates its local SQLite database automatically. Add a customer and a product, then create an order through the interactive menu.

## Project evolution

| Version | Implementation | What changed |
| --- | --- | --- |
| V1 | [JSON storage](customer_order_manager_json.py) | File persistence, input validation, and basic order operations |
| V2 | [Single-table SQLite](customer_order_manager.py) | SQL-based CRUD, parameterized queries, and persistent database storage |
| V3 | [Relational SQLite](relational/) | Four related tables, multi-item orders, inventory management, transactions, and sales analytics |

The earlier versions are preserved to demonstrate the progression from file-based persistence to relational database design.

To run an earlier version from the repository root:

```bash
python customer_order_manager_json.py
python customer_order_manager.py
```

The original JSON launcher `customer_order_manger_json.py` remains available for compatibility. The earlier versions retain their original storage formats and use shared input validation and decimal arithmetic for sales totals.

## Testing

From the repository root, run the relational regression tests:

```bash
python -m unittest discover -s relational -v
```

These cover order creation and search, stock-aware updates, insufficient-stock rejection, cancellation and stock restoration, and foreign-key enforcement.

To run the original JSON and SQLite CLI tests:

```bash
python -m unittest discover -s tests -v
```

GitHub Actions runs the original CLI suite on Python 3.10 and 3.12. Local data files are excluded from version control.

## Technologies

Python · SQLite · SQL · unittest · GitHub Actions

## Author

Mohamed Dawood — [GitHub](https://github.com/mo-ebrahim-dawood)
