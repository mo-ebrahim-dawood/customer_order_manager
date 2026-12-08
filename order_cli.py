"""Input and display helpers shared by the two order managers."""

from decimal import Decimal, InvalidOperation, localcontext
import sys


MAX_QUANTITY = 2**63 - 1  # SQLite INTEGER range.
MAX_UNIT_PRICE = Decimal("999999999999.99")
CENT = Decimal("0.01")


def get_non_empty_text(prompt):
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("This field cannot be empty.")


def get_positive_int(prompt):
    while True:
        try:
            value = int(input(prompt))
        except ValueError:
            print("Please enter a valid whole number.")
            continue

        if 0 < value <= MAX_QUANTITY:
            return value
        print(f"Please enter a whole number from 1 to {MAX_QUANTITY}.")


def parse_price(text):
    try:
        value = Decimal(text)
    except InvalidOperation as error:
        raise ValueError("Please enter a valid price.") from error

    if not value.is_finite() or not 0 < value <= MAX_UNIT_PRICE:
        raise ValueError(f"Please enter a finite price greater than zero, up to {MAX_UNIT_PRICE}.")

    if value != value.quantize(CENT):
        raise ValueError("Please enter a price with at most two decimal places.")

    # Keep writing JSON numbers and SQLite REAL values for existing readers.
    return float(value)


def get_unit_price(prompt):
    while True:
        try:
            return parse_price(input(prompt))
        except ValueError as error:
            print(error)


def read_order():
    return (
        get_non_empty_text("Customer name: "),
        get_non_empty_text("Product name: "),
        get_positive_int("Quantity: "),
        get_unit_price("Unit price: "),
    )


def calculate_total(items):
    """Multiply stored prices as decimals and round only for display."""
    with localcontext() as context:
        context.prec = 64
        return sum(
            (Decimal(str(price)) * quantity for quantity, price in items),
            Decimal(0),
        )


def display_order(order_id, customer, product, quantity, price):
    total = calculate_total([(quantity, price)])
    print(
        f"ID: {order_id} | Customer: {customer} | Product: {product} | "
        f"Quantity: {quantity} | Unit price: {Decimal(str(price)):.2f} | "
        f"Order total: {total:.2f} EGP"
    )


def run_cli(main, storage_errors):
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nInput interrupted. Goodbye!")
    except storage_errors as error:
        print(f"Storage error: {error}", file=sys.stderr)
        return 1
    return 0
