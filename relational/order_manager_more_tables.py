import sqlite3
from datetime import datetime

DATABASE = "orders_manager.db"


def connect_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def initialize_database():
    conn = connect_db()

    conn.executescript("""
         CREATE TABLE IF NOT EXISTS customers (
               customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
               customer_name TEXT NOT NULL
         );

         CREATE TABLE IF NOT EXISTS products (
               product_id INTEGER PRIMARY KEY AUTOINCREMENT,
               product_name TEXT NOT NULL,
               price REAL NOT NULL CHECK(price > 0),
               stock INTEGER NOT NULL CHECK(stock >= 0)
         );

         CREATE TABLE IF NOT EXISTS orders (
               order_id INTEGER PRIMARY KEY AUTOINCREMENT,
               customer_id INTEGER NOT NULL,
               order_date TEXT NOT NULL,
               FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
         );

         CREATE TABLE IF NOT EXISTS order_items (
               order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
               order_id INTEGER NOT NULL,
               product_id INTEGER NOT NULL,
               quantity INTEGER NOT NULL CHECK(quantity > 0),
               unit_price REAL NOT NULL CHECK(unit_price > 0),
               FOREIGN KEY (order_id) REFERENCES orders(order_id),
               FOREIGN KEY (product_id) REFERENCES products(product_id)
         );
      """)
    conn.commit()
    conn.close()


def show_menu():
    print("\n========== ORDER MANAGER ==========")
    print("1. Add customer")
    print("2. Add product")
    print("3. View customers")
    print("4. View products")
    print("5. Add a new order")
    print("6. View all orders")
    print("7. Search orders by customer")
    print("8. Update an order item")
    print("9. Cancel an order")
    print("10. Calculate total sales")
    print("11. Sales report by product")
    print("12. Exit")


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
            if value > 0:
                return value
            print("Please enter a number greater than zero.")
        except ValueError:
            print("Please enter a valid whole number.")


def get_non_negative_int(prompt):
    while True:
        try:
            value = int(input(prompt))
            if value >= 0:
                return value
            print("Please enter zero or a positive number.")
        except ValueError:
            print("Please enter a valid whole number.")


def get_positive_float(prompt):
    while True:
        try:
            value = float(input(prompt))
            if value > 0:
                return value
            print("Please enter a price greater than zero.")
        except ValueError:
            print("Please enter a valid price.")


def add_customer():
    name = get_non_empty_text("Customer name: ")
    conn = connect_db()
    try:
        cursor = conn.execute(
            "INSERT INTO customers (customer_name) VALUES (?)", (name,)
        )
        conn.commit()
        print(f"Customer added. Customer ID: {cursor.lastrowid}")
    except sqlite3.Error as error:
        conn.rollback()
        print(f"Could not add customer: {error}")
    finally:
        conn.close()


def add_product():
    name = get_non_empty_text("Product name: ")
    price = get_positive_float("Price: ")
    stock = get_non_negative_int("Initial stock: ")
    conn = connect_db()
    try:
        cursor = conn.execute(
            "INSERT INTO products (product_name, price, stock) VALUES (?, ?, ?)",
            (name, price, stock),
        )
        conn.commit()
        print(f"Product added. Product ID: {cursor.lastrowid}")
    except sqlite3.Error as error:
        conn.rollback()
        print(f"Could not add product: {error}")
    finally:
        conn.close()


def view_customers():
    conn = connect_db()
    try:
        customers = conn.execute(
            "SELECT customer_id, customer_name FROM customers ORDER BY customer_id"
        ).fetchall()
    finally:
        conn.close()
    print("\n--- Customers ---")
    if not customers:
        print("No customers found.")
    for customer in customers:
        print(f"ID: {customer['customer_id']} | Name: {customer['customer_name']}")
    return bool(customers)


def view_products():
    conn = connect_db()
    try:
        products = conn.execute(
            "SELECT product_id, product_name, price, stock FROM products ORDER BY product_id"
        ).fetchall()
    finally:
        conn.close()
    print("\n--- Products ---")
    if not products:
        print("No products found.")
    for product in products:
        print(
            f"ID: {product['product_id']} | {product['product_name']} | "
            f"Price: {product['price']:.2f} EGP | Stock: {product['stock']}"
        )
    return bool(products)

def add_order():
    print("\n--- Add New Order ---")
    if not view_customers() or not view_products():
        print("Add at least one customer and one product first.")
        return

    conn = connect_db()
    try:
        customer_id = get_positive_int("Customer ID: ")
        if not conn.execute(
            "SELECT 1 FROM customers WHERE customer_id = ?", (customer_id,)
        ).fetchone():
            print("Customer not found.")
            return

        items = {}
        while True:
            product_id = get_positive_int("Product ID: ")
            if product_id in items:
                print("This product is already in the order.")
                continue

            product = conn.execute(
                "SELECT product_name, stock FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()
            if product is None:
                print("Product not found.")
                continue

            quantity = get_positive_int("Quantity: ")
            if quantity > product["stock"]:
                print(f"Not enough stock. Available: {product['stock']}")
                continue
            items[product_id] = quantity

            while True:
                answer = input("Add another product? (y/n): ").strip().lower()
                if answer == "y":
                    break
                elif answer == "n":
                    break
                else:
                    print("y or n only.")
            if answer == "n":
                break

        conn.execute("BEGIN IMMEDIATE")
        cursor = conn.execute(
            "INSERT INTO orders (customer_id, order_date) VALUES (?, ?)",
            (customer_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        order_id = cursor.lastrowid

        for product_id, quantity in items.items():
            product = conn.execute(
                "SELECT price FROM products WHERE product_id = ?", (product_id,)
            ).fetchone()
            if product is None:
                raise ValueError(f"Product #{product_id} no longer exists.")

            updated = conn.execute(
                "UPDATE products SET stock = stock - ? "
                "WHERE product_id = ? AND stock >= ?",
                (quantity, product_id, quantity),
            )
            if updated.rowcount != 1:
                raise ValueError(f"Not enough stock for product #{product_id}.")

            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                (order_id, product_id, quantity, product["price"]),
            )

        conn.commit()
        print(f"Order added successfully. Order ID: {order_id}")
    except (sqlite3.Error, ValueError) as error:
        conn.rollback()
        print(f"Order could not be completed: {error}")
    finally:
        conn.close()



def get_order_rows(customer_name=None, order_id=None):
    sql = """
        SELECT o.order_id, o.order_date, c.customer_name,
               oi.order_item_id, p.product_name,
               oi.quantity, oi.unit_price
        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        JOIN order_items oi ON o.order_id = oi.order_id
        JOIN products p ON oi.product_id = p.product_id
    """
    conditions = []
    params = []
    if customer_name is not None:
        conditions.append("c.customer_name = ? COLLATE NOCASE")
        params.append(customer_name)
    if order_id is not None:
        conditions.append("o.order_id = ?")
        params.append(order_id)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY o.order_id, oi.order_item_id"

    conn = connect_db()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def display_orders(rows):
    if not rows:
        print("No orders found.")
        return

    current_order = None
    order_total = 0
    for row in rows:
        if row["order_id"] != current_order:
            if current_order is not None:
                print(f"Order total: {order_total:.2f} EGP")
            current_order = row["order_id"]
            order_total = 0
            print(
                f"\nOrder #{current_order} | Customer: {row['customer_name']} "
                f"| Date: {row['order_date']}"
            )
        item_total = row["quantity"] * row["unit_price"]
        order_total += item_total
        print(
            f"  Item ID: {row['order_item_id']} | {row['product_name']} "
            f"| Qty: {row['quantity']} | Price: {row['unit_price']:.2f} EGP "
            f"| Subtotal: {item_total:.2f} EGP"
        )
    print(f"Order total: {order_total:.2f} EGP")


def view_orders():
    print("\n--- All Orders ---")
    display_orders(get_order_rows())


def search_orders(customer_name):
    display_orders(get_order_rows(customer_name))


def update_order_item(order_id, item_id, new_quantity, new_price):
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        item = conn.execute(
            "SELECT product_id, quantity FROM order_items "
            "WHERE order_id = ? AND order_item_id = ?",
            (order_id, item_id),
        ).fetchone()
        if item is None:
            conn.rollback()
            return False, "Order item not found."

        difference = new_quantity - item["quantity"]
        if difference > 0:
            updated = conn.execute(
                "UPDATE products SET stock = stock - ? "
                "WHERE product_id = ? AND stock >= ?",
                (difference, item["product_id"], difference),
            )
            if updated.rowcount != 1:
                conn.rollback()
                return False, "Not enough stock to increase quantity."
        elif difference < 0:
            conn.execute(
                "UPDATE products SET stock = stock + ? WHERE product_id = ?",
                (-difference, item["product_id"]),
            )

        conn.execute(
            "UPDATE order_items SET quantity = ?, unit_price = ? "
            "WHERE order_item_id = ?",
            (new_quantity, new_price, item_id),
        )
        conn.commit()
        return True, "Order item updated successfully."
    except sqlite3.Error as error:
        conn.rollback()
        return False, f"Update failed: {error}"
    finally:
        conn.close()


def cancel_order(order_id):
    conn = connect_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        exists = conn.execute(
            "SELECT 1 FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        if not exists:
            conn.rollback()
            return False

        items = conn.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchall()
        for item in items:
            conn.execute(
                "UPDATE products SET stock = stock + ? WHERE product_id = ?",
                (item["quantity"], item["product_id"]),
            )
        conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
        conn.execute("DELETE FROM orders WHERE order_id = ?", (order_id,))
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()


def calculate_total_value():
    conn = connect_db()
    try:
        total = conn.execute(
            "SELECT COALESCE(SUM(quantity * unit_price), 0) FROM order_items"
        ).fetchone()[0]
        return total
    finally:
        conn.close()


def product_sales_report():
    conn = connect_db()
    try:
        rows = conn.execute("""
            SELECT p.product_id, p.product_name,
                   COALESCE(SUM(oi.quantity), 0) AS quantity_sold,
                   COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_sales
            FROM products p
            LEFT JOIN order_items oi ON p.product_id = oi.product_id
            GROUP BY p.product_id, p.product_name
            ORDER BY total_sales DESC
        """).fetchall()
    finally:
        conn.close()

    print("\n--- Product Sales Report ---")
    if not rows:
        print("No products found.")
    for row in rows:
        print(
            f"{row['product_name']} (ID: {row['product_id']}) | "
            f"Sold: {row['quantity_sold']} | Sales: {row['total_sales']:.2f} EGP"
        )


def main():
    try:
        initialize_database()
    except (sqlite3.Error, RuntimeError) as error:
        print(f"Could not initialize database: {error}")
        return

    while True:
        show_menu()
        choice = input("\nChoose an option (1-12): ").strip()
        if choice == "1":
            add_customer()
        elif choice == "2":
            add_product()
        elif choice == "3":
            view_customers()
        elif choice == "4":
            view_products()
        elif choice == "5":
            add_order()
        elif choice == "6":
            view_orders()
        elif choice == "7":
            name = get_non_empty_text("Customer name: ")
            search_orders(name)
        elif choice == "8":
            order_id = get_positive_int("Order ID: ")
            rows = get_order_rows(order_id=order_id)
            if not rows:
                print("Order not found.")
                continue
            display_orders(rows)
            item_id = get_positive_int("Item ID to update: ")
            quantity = get_positive_int("New quantity: ")
            price = get_positive_float("New unit price (EGP): ")
            _, message = update_order_item(order_id, item_id, quantity, price)
            print(message)
        elif choice == "9":
            order_id = get_positive_int("Order ID to cancel: ")
            try:
                if cancel_order(order_id):
                    print(f"Order {order_id} cancelled; stock restored.")
                else:
                    print("Order not found.")
            except sqlite3.Error as error:
                print(f"Could not cancel order: {error}")
        elif choice == "10":
            print(f"Total sales: {calculate_total_value():.2f} EGP")
        elif choice == "11":
            product_sales_report()
        elif choice == "12":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please choose from 1 to 12.")


if __name__ == "__main__":
    main()
