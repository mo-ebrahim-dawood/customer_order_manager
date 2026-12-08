# Relational Order Manager

A Python command-line application for managing customers, products, orders and inventory with SQLite. This is the relational database stage of my order manager project, following the JSON and single-table SQLite versions.

## Features

- Create and list customers and products.
- Create orders containing multiple products; search orders by customer.
- Update order items, cancel orders and restore stock.
- Calculate sales totals and report sales by product.
- Use foreign keys, parameterized queries, constraints and transactions to protect data consistency.

## Database design

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--o{ order_items : contains
    products ||--o{ order_items : references
```

Each order item stores the price at the time of purchase. Order creation, updates and cancellation use transactions to keep inventory and order data consistent.

## Run locally

Requires Python 3.10+; no external dependencies.

```bash
python order_manager_more_tables.py
python -m unittest discover -v
```

The program creates `orders_manager.db` in the working directory. Add a customer and a product before creating an order. The database is not included in the repository. Tests use temporary databases.

## Limitations

This is a learning project. Prices use SQLite REAL and Python float; exact currency arithmetic and more comprehensive validation are future improvements. The application is a local CLI, not a multi-user service. The original implementation does not create explicit secondary indexes.
