"""Manage customer orders stored in a local SQLite database."""

from contextlib import closing
import sqlite3

from order_cli import (
    calculate_total,
    display_order,
    get_non_empty_text,
    get_positive_int,
    get_unit_price,
    read_order,
    run_cli,
)


DATABASE = "orders.db"


def initialize_database(connection):
    with connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                unit_price REAL NOT NULL CHECK(unit_price > 0)
            )
        """)


def show_menu():
    print(
        "\n========== ORDER MANAGER ==========\n"
        "1. Add a new order\n"
        "2. View all orders\n"
        "3. Search orders by customer\n"
        "4. Update an order\n"
        "5. Cancel an order\n"
        "6. Calculate total sales\n"
        "7. Exit"
    )


def add_order(connection, order):
    with connection:
        cursor = connection.execute("""
            INSERT INTO orders (customer_name, product_name, quantity, unit_price)
            VALUES (?, ?, ?, ?)
        """, order)
    return cursor.lastrowid


def view_orders(connection):
    orders = connection.execute("""
        SELECT id, customer_name, product_name, quantity, unit_price
        FROM orders ORDER BY id
    """).fetchall()
    if not orders:
        print("There are no orders.")
        return

    print("\n--- All Orders ---")
    for order in orders:
        display_order(*order)


def search_orders(connection, customer):
    return connection.execute("""
        SELECT id, customer_name, product_name, quantity, unit_price
        FROM orders WHERE customer_name = ? COLLATE NOCASE ORDER BY id
    """, (customer,)).fetchall()


def update_order(connection, order_id, quantity, price):
    with connection:
        cursor = connection.execute("""
            UPDATE orders SET quantity = ?, unit_price = ? WHERE id = ?
        """, (quantity, price, order_id))
    return cursor.rowcount > 0


def cancel_order(connection, order_id):
    with connection:
        cursor = connection.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    return cursor.rowcount > 0


def manage_orders(connection):
    while True:
        show_menu()
        choice = input("Choose an option (1-7): ").strip()
        if choice == "1":
            print("\n--- Add New Order ---")
            order_id = add_order(connection, read_order())
            print(f"Order added successfully. Order ID: {order_id}")
        elif choice == "2":
            view_orders(connection)
        elif choice == "3":
            customer = get_non_empty_text("Customer name: ")
            matches = search_orders(connection, customer)
            if matches:
                for order in matches:
                    display_order(*order)
            else:
                print("No orders found for this customer.")
        elif choice == "4":
            order_id = get_positive_int("Enter order ID: ")
            quantity = get_positive_int("New quantity: ")
            price = get_unit_price("New unit price: ")
            if update_order(connection, order_id, quantity, price):
                print(f"Order {order_id} was updated.")
            else:
                print("Order not found.")
        elif choice == "5":
            order_id = get_positive_int("Order ID: ")
            if cancel_order(connection, order_id):
                print(f"Order {order_id} was cancelled.")
            else:
                print("Order not found.")
        elif choice == "6":
            total = calculate_total(connection.execute("SELECT quantity, unit_price FROM orders"))
            print(f"Total sales: {total:.2f} EGP")
        elif choice == "7":
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Please choose from 1 to 7.")


def main(database=DATABASE):
    with closing(sqlite3.connect(database)) as connection:
        initialize_database(connection)
        manage_orders(connection)


if __name__ == "__main__":
    raise SystemExit(run_cli(main, sqlite3.Error))
