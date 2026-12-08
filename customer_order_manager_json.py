"""Manage customer orders stored in a local JSON file."""

from decimal import Decimal
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from order_cli import (
    calculate_total,
    display_order,
    get_non_empty_text,
    get_positive_int,
    read_order,
    run_cli,
)


class InvalidOrderFile(ValueError):
    """The JSON file could not be read as a list of orders."""


def load_orders(path):
    try:
        with path.open(encoding="utf-8") as file:
            orders = json.load(file)
    except FileNotFoundError:
        return []
    except (ValueError, RecursionError) as error:
        raise InvalidOrderFile(f"{path} does not contain valid order JSON.") from error

    if not isinstance(orders, list):
        raise InvalidOrderFile(f"{path} must contain a list of orders.")

    ids = set()
    for number, order in enumerate(orders, 1):
        if not valid_order(order) or order["id"] in ids:
            raise InvalidOrderFile(f"{path} contains an invalid order at position {number}.")
        ids.add(order["id"])
    return orders


def valid_order(order):
    if not isinstance(order, dict):
        return False
    order_id = order.get("id")
    quantity = order.get("quantity")
    price = order.get("unit_price")
    return (
        type(order_id) is int and order_id > 0
        and type(quantity) is int and quantity > 0
        and isinstance(order.get("customer_name"), str)
        and isinstance(order.get("product_name"), str)
        and type(price) in (int, float)
        and Decimal(str(price)).is_finite() and price > 0
    )


def save_orders(path, orders):
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as file:
            temporary_path = Path(file.name)
            json.dump(orders, file, indent=4)
        temporary_path.replace(path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def show_menu():
    print(
        "\n========== ORDER MANAGER ==========\n"
        "1. Add a new order\n"
        "2. View all orders\n"
        "3. Search orders by customer\n"
        "4. Cancel an order\n"
        "5. Calculate total sales\n"
        "6. Exit"
    )


def add_order(path, orders, order_id):
    print("\n--- Add New Order ---")
    customer, product, quantity, price = read_order()
    order = {
        "id": order_id,
        "customer_name": customer,
        "product_name": product,
        "quantity": quantity,
        "unit_price": price,
    }
    updated_orders = [*orders, order]
    save_orders(path, updated_orders)
    print(f"Order added successfully. Order ID: {order_id}")
    return updated_orders


def show_orders(orders):
    for order in orders:
        display_order(
            order["id"], order["customer_name"], order["product_name"],
            order["quantity"], order["unit_price"],
        )


def main(path=Path("orders.json")):
    orders = load_orders(path)
    next_order_id = max((order["id"] for order in orders), default=0) + 1

    while True:
        show_menu()
        choice = input("Choose an option (1-6): ").strip()
        if choice == "1":
            orders = add_order(path, orders, next_order_id)
            next_order_id += 1
        elif choice == "2":
            if orders:
                print("\n--- All Orders ---")
                show_orders(orders)
            else:
                print("There are no orders.")
        elif choice == "3":
            customer = get_non_empty_text("Customer name: ").casefold()
            matches = [
                order for order in orders if order["customer_name"].casefold() == customer
            ]
            if matches:
                show_orders(matches)
            else:
                print("No orders found for this customer.")
        elif choice == "4":
            order_id = get_positive_int("Enter order ID: ")
            remaining = [order for order in orders if order["id"] != order_id]
            if len(remaining) == len(orders):
                print("Order not found.")
            else:
                save_orders(path, remaining)
                orders = remaining
                print(f"Order {order_id} was cancelled.")
        elif choice == "5":
            total = calculate_total((order["quantity"], order["unit_price"]) for order in orders)
            print(f"Total sales: {total:.2f} EGP")
        elif choice == "6":
            print("Goodbye!")
            return
        else:
            print("Invalid choice. Please choose from 1 to 6.")


def cli():
    return run_cli(main, (OSError, InvalidOrderFile))


if __name__ == "__main__":
    raise SystemExit(cli())
