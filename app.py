from flask import Flask, render_template, redirect, url_for, session, request, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
import os
import oracledb
import traceback

from db_connection import get_db_connection


app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "development-only-change-this-secret-key"
)
app.permanent_session_lifetime = timedelta(days=30)


# ---------------------------------------------------------
# HOME PAGE
# ---------------------------------------------------------
@app.route("/")
def home():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CATEGORY_NAME
            FROM CATEGORIES
            ORDER BY CATEGORY_NAME
        """)
        categories = [row[0] for row in cursor.fetchall()]

        cursor.execute("""
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                p.PRICE,
                c.CATEGORY_NAME,
                NVL(i.QUANTITY, 0) AS QUANTITY,
                (
                    SELECT pi.IMAGE_URL
                    FROM PRODUCT_IMAGES pi
                    WHERE pi.PRODUCT_ID = p.PRODUCT_ID
                      AND pi.IMAGE_ID = (
                          SELECT MIN(pi2.IMAGE_ID)
                          FROM PRODUCT_IMAGES pi2
                          WHERE pi2.PRODUCT_ID = p.PRODUCT_ID
                      )
                ) AS IMAGE_URL
            FROM PRODUCTS p
            LEFT JOIN CATEGORIES c
                ON p.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            ORDER BY p.PRODUCT_ID
            FETCH FIRST 8 ROWS ONLY
        """)
        rows = cursor.fetchall()

        products = []
        for row in rows:
            products.append({
                "product_id": row[0],
                "product_name": row[1],
                "price": row[2],
                "category_name": row[3] or "Uncategorized",
                "quantity": row[4] or 0,
                "image_url": row[5] or "/static/images/product-placeholder.svg"
            })

        return render_template(
            "index.html",
            categories=categories,
            products=products
        )

    except Exception as error:
        print("HOMEPAGE DATABASE ERROR:", error)
        traceback.print_exc()
        return "Unable to load homepage products. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# PRODUCTS PAGE, SEARCH AND CATEGORY FILTER
# ---------------------------------------------------------
@app.route("/products")
def products():
    connection = None
    cursor = None

    try:
        search_query = request.args.get("q", "").strip()
        selected_category = request.args.get("category", "").strip()

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CATEGORY_NAME
            FROM CATEGORIES
            ORDER BY CATEGORY_NAME
        """)
        categories = [row[0] for row in cursor.fetchall()]

        sql = """
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                p.PRICE,
                c.CATEGORY_NAME,
                NVL(i.QUANTITY, 0) AS QUANTITY,
                (
                    SELECT pi.IMAGE_URL
                    FROM PRODUCT_IMAGES pi
                    WHERE pi.PRODUCT_ID = p.PRODUCT_ID
                      AND pi.IMAGE_ID = (
                          SELECT MIN(pi2.IMAGE_ID)
                          FROM PRODUCT_IMAGES pi2
                          WHERE pi2.PRODUCT_ID = p.PRODUCT_ID
                      )
                ) AS IMAGE_URL
            FROM PRODUCTS p
            LEFT JOIN CATEGORIES c
                ON p.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            WHERE 1 = 1
        """

        params = {}

        if selected_category:
            sql += " AND LOWER(c.CATEGORY_NAME) = LOWER(:category)"
            params["category"] = selected_category

        if search_query:
            sql += " AND LOWER(p.PRODUCT_NAME) LIKE :search_query"
            params["search_query"] = "%" + search_query.lower() + "%"

        sql += " ORDER BY p.PRODUCT_ID"

        cursor.execute(sql, params)
        rows = cursor.fetchall()

        products_list = []
        for row in rows:
            products_list.append({
                "product_id": row[0],
                "product_name": row[1],
                "price": row[2],
                "category_name": row[3] or "Uncategorized",
                "quantity": row[4] or 0,
                "image_url": row[5] or "/static/images/product-placeholder.svg"
            })

        return render_template(
            "products.html",
            products=products_list,
            categories=categories,
            selected_category=selected_category,
            search_query=search_query
        )

    except Exception as error:
        print("PRODUCTS PAGE DATABASE ERROR:", error)
        traceback.print_exc()
        return "Unable to load products. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# PRODUCT DETAILS
# ---------------------------------------------------------
@app.route("/products/<int:product_id>")
def product_details(product_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                p.DESCRIPTION,
                p.PRICE,
                c.CATEGORY_NAME,
                NVL(i.QUANTITY, 0),
                (
                    SELECT pi.IMAGE_URL
                    FROM PRODUCT_IMAGES pi
                    WHERE pi.PRODUCT_ID = p.PRODUCT_ID
                      AND pi.IMAGE_ID = (
                          SELECT MIN(pi2.IMAGE_ID)
                          FROM PRODUCT_IMAGES pi2
                          WHERE pi2.PRODUCT_ID = p.PRODUCT_ID
                      )
                )
            FROM PRODUCTS p
            LEFT JOIN CATEGORIES c
                ON p.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            WHERE p.PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        row = cursor.fetchone()

        if row is None:
            return "Product not found.", 404

        product = {
            "product_id": row[0],
            "product_name": row[1],
            "description": row[2] or "No description available.",
            "price": row[3],
            "category_name": row[4] or "Uncategorized",
            "quantity": row[5] or 0,
            "image_url": row[6] or "/static/images/product-placeholder.svg"
        }

        return render_template("product_details.html", product=product)

    except Exception as error:
        print("PRODUCT DETAILS DATABASE ERROR:", error)
        traceback.print_exc()
        return "Unable to load product details. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# ADD PRODUCT TO CART
# ---------------------------------------------------------
@app.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    connection = None
    cursor = None

    try:
        try:
            quantity = int(request.form.get("quantity", 1))
        except (ValueError, TypeError):
            return "Invalid quantity.", 400

        if quantity < 1:
            return "Quantity must be at least 1.", 400

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT p.PRODUCT_ID, NVL(i.QUANTITY, 0)
            FROM PRODUCTS p
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            WHERE p.PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        row = cursor.fetchone()

        if row is None:
            return "Product not found.", 404

        available_stock = row[1] or 0

        if available_stock < 1:
            return "This product is out of stock.", 400

        cart = session.get("cart", {})
        product_key = str(product_id)

        existing_quantity = int(cart.get(product_key, 0))
        new_quantity = existing_quantity + quantity

        if new_quantity > available_stock:
            session["cart_message"] = (
                f"Only {available_stock} units are available in stock."
            )
            return redirect(url_for("product_details", product_id=product_id))

        cart[product_key] = new_quantity
        session["cart"] = cart
        session["cart_message"] = "Product added to your cart successfully!"

        return redirect(url_for("view_cart"))

    except Exception as error:
        print("ADD TO CART ERROR:", error)
        traceback.print_exc()
        return "Unable to add product to cart. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# VIEW SHOPPING CART
# ---------------------------------------------------------
@app.route("/cart")
def view_cart():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cart = session.get("cart", {})
        cart_items = []
        total_amount = 0
        total_items = 0

        for product_id, cart_quantity in list(cart.items()):
            cursor.execute("""
                SELECT
                    p.PRODUCT_ID,
                    p.PRODUCT_NAME,
                    p.PRICE,
                    c.CATEGORY_NAME,
                    NVL(i.QUANTITY, 0),
                    (
                        SELECT pi.IMAGE_URL
                        FROM PRODUCT_IMAGES pi
                        WHERE pi.PRODUCT_ID = p.PRODUCT_ID
                          AND pi.IMAGE_ID = (
                              SELECT MIN(pi2.IMAGE_ID)
                              FROM PRODUCT_IMAGES pi2
                              WHERE pi2.PRODUCT_ID = p.PRODUCT_ID
                          )
                    )
                FROM PRODUCTS p
                LEFT JOIN CATEGORIES c
                    ON p.CATEGORY_ID = c.CATEGORY_ID
                LEFT JOIN INVENTORY i
                    ON p.PRODUCT_ID = i.PRODUCT_ID
                WHERE p.PRODUCT_ID = :product_id
            """, {"product_id": int(product_id)})

            row = cursor.fetchone()

            if row is None or (row[4] or 0) < 1:
                cart.pop(product_id, None)
                continue

            available_stock = row[4] or 0
            cart_quantity = int(cart_quantity)

            if cart_quantity > available_stock:
                cart_quantity = available_stock
                cart[product_id] = cart_quantity

            subtotal = row[2] * cart_quantity

            cart_items.append({
                "product_id": row[0],
                "product_name": row[1],
                "price": row[2],
                "category_name": row[3] or "Uncategorized",
                "quantity": available_stock,
                "cart_quantity": cart_quantity,
                "image_url": row[5] or "/static/images/product-placeholder.svg",
                "subtotal": subtotal
            })

            total_amount += subtotal
            total_items += cart_quantity

        session["cart"] = cart
        message = session.pop("cart_message", None)

        return render_template(
            "cart.html",
            cart_items=cart_items,
            total_amount=total_amount,
            total_items=total_items,
            message=message
        )

    except Exception as error:
        print("CART DISPLAY ERROR:", error)
        traceback.print_exc()
        return "Unable to load shopping cart. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# UPDATE CART QUANTITY
# ---------------------------------------------------------
@app.route("/cart/update/<int:product_id>", methods=["POST"])
def update_cart(product_id):
    connection = None
    cursor = None

    try:
        try:
            quantity = int(request.form.get("quantity", 1))
        except (ValueError, TypeError):
            session["cart_message"] = "Please enter a valid quantity."
            return redirect(url_for("view_cart"))

        if quantity < 1:
            session["cart_message"] = "Quantity must be at least 1."
            return redirect(url_for("view_cart"))

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT NVL(QUANTITY, 0)
            FROM INVENTORY
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        row = cursor.fetchone()

        if row is None or (row[0] or 0) < 1:
            session["cart_message"] = "This product is out of stock."
            return redirect(url_for("view_cart"))

        if quantity > row[0]:
            session["cart_message"] = f"Only {row[0]} units are available."
            return redirect(url_for("view_cart"))

        cart = session.get("cart", {})
        product_key = str(product_id)

        if product_key in cart:
            cart[product_key] = quantity
            session["cart"] = cart
            session["cart_message"] = "Cart quantity updated successfully."
        else:
            session["cart_message"] = "Product was not found in your cart."

        return redirect(url_for("view_cart"))

    except Exception as error:
        print("UPDATE CART ERROR:", error)
        traceback.print_exc()
        return "Unable to update cart. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# REMOVE PRODUCT FROM CART
# ---------------------------------------------------------
@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    product_key = str(product_id)

    if product_key in cart:
        cart.pop(product_key)
        session["cart"] = cart
        session["cart_message"] = "Product removed from your cart."
    else:
        session["cart_message"] = "Product was not found in your cart."

    return redirect(url_for("view_cart"))


# ---------------------------------------------------------
# CHECKOUT PAGE
# ---------------------------------------------------------
@app.route("/checkout")
def checkout():
    if not session.get("customer_id"):
        session["checkout_message"] = "Please log in before placing an order."
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    if not cart:
        session["cart_message"] = "Your cart is empty."
        return redirect(url_for("view_cart"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT FULL_NAME, PHONE, EMAIL
            FROM CUSTOMERS
            WHERE CUSTOMER_ID = :customer_id
        """, {"customer_id": session["customer_id"]})
        customer = cursor.fetchone()

        if not customer:
            session.clear()
            return redirect(url_for("login"))

        cart_items = []
        cart_total = 0

        for product_id, cart_quantity in cart.items():
            cart_quantity = int(cart_quantity)
            cursor.execute("""
                SELECT
                    p.PRODUCT_ID,
                    p.PRODUCT_NAME,
                    p.PRICE,
                    NVL(i.QUANTITY, 0)
                FROM PRODUCTS p
                LEFT JOIN INVENTORY i
                    ON i.PRODUCT_ID = p.PRODUCT_ID
                WHERE p.PRODUCT_ID = :product_id
            """, {"product_id": int(product_id)})

            row = cursor.fetchone()
            if row is None or row[3] < cart_quantity:
                session["checkout_message"] = (
                    "A product in your cart is no longer available in the requested quantity. "
                    "Please review your cart."
                )
                return redirect(url_for("view_cart"))

            cart_items.append({
                "product_id": row[0],
                "product_name": row[1],
                "price": row[2],
                "quantity": cart_quantity
            })
            cart_total += row[2] * cart_quantity

        message = session.pop("checkout_message", None)

        return render_template(
            "checkout.html",
            cart_items=cart_items,
            cart_total=cart_total,
            customer={
                "full_name": customer[0] or "",
                "phone": customer[1] or "",
                "email": customer[2] or ""
            },
            error=message
        )

    except Exception as error:
        print("CHECKOUT PAGE ERROR:", error)
        traceback.print_exc()
        return "Unable to load checkout. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# PLACE ORDER
# ---------------------------------------------------------
@app.route("/place-order", methods=["POST"])
def place_order():
    customer_id = session.get("customer_id")
    if not customer_id:
        session["checkout_message"] = "Please log in before placing an order."
        return redirect(url_for("login"))

    cart = session.get("cart", {})
    if not cart:
        session["cart_message"] = "Your cart is empty."
        return redirect(url_for("view_cart"))

    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    email = request.form.get("email", "").strip()
    street = request.form.get("address", "").strip()
    city = request.form.get("city", "").strip()
    province = request.form.get("province", "").strip()
    postal_code = request.form.get("postal_code", "").strip()
    country = request.form.get("country", "Pakistan").strip() or "Pakistan"
    payment_method = request.form.get("payment_method", "COD").strip()

    if not all([full_name, phone, street, city, province]):
        session["checkout_message"] = "Please complete all required delivery fields."
        return redirect(url_for("checkout"))

    if payment_method != "COD":
        session["checkout_message"] = "Only Cash on Delivery is currently supported."
        return redirect(url_for("checkout"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Lock inventory rows in a consistent order to prevent overselling.
        product_ids = sorted(int(product_id) for product_id in cart.keys())
        locked_products = {}

        for product_id in product_ids:
            cursor.execute("""
                SELECT QUANTITY
                FROM INVENTORY
                WHERE PRODUCT_ID = :product_id
                FOR UPDATE
            """, {"product_id": product_id})
            stock_row = cursor.fetchone()

            if stock_row is None:
                raise ValueError(
                    f"Inventory record for product ID {product_id} was not found."
                )

            locked_products[product_id] = stock_row[0] or 0

        order_items = []
        order_total = 0

        # Re-read current product prices and validate stock while locks are held.
        for product_id in product_ids:
            quantity = int(cart[str(product_id)])
            available_stock = locked_products[product_id]

            if quantity < 1:
                raise ValueError("Cart contains an invalid quantity.")

            if quantity > available_stock:
                raise ValueError(
                    f"Only {available_stock} units are available for product ID {product_id}."
                )

            cursor.execute("""
                SELECT PRODUCT_NAME, PRICE
                FROM PRODUCTS
                WHERE PRODUCT_ID = :product_id
            """, {"product_id": product_id})
            product_row = cursor.fetchone()

            if product_row is None:
                raise ValueError(f"Product ID {product_id} no longer exists.")

            product_name, unit_price = product_row
            order_items.append({
                "product_id": product_id,
                "product_name": product_name,
                "quantity": quantity,
                "unit_price": unit_price
            })
            order_total += unit_price * quantity

        if not order_items:
            raise ValueError("Your cart is empty.")

        # Save the delivery address for the logged-in customer.
        address_id_var = cursor.var(oracledb.NUMBER)
        cursor.execute("""
            INSERT INTO ADDRESSES
                (CUSTOMER_ID, STREET, CITY, PROVINCE, POSTAL_CODE, COUNTRY)
            VALUES
                (:customer_id, :street, :city, :province, :postal_code, :country)
            RETURNING ADDRESS_ID INTO :address_id
        """, {
            "customer_id": customer_id,
            "street": street,
            "city": city,
            "province": province,
            "postal_code": postal_code or None,
            "country": country,
            "address_id": address_id_var
        })
        address_id_value = address_id_var.getvalue()
        address_id = address_id_value[0] if isinstance(address_id_value, list) else address_id_value

        # Create the order and retrieve its generated Oracle identity value.
        order_id_var = cursor.var(oracledb.NUMBER)
        cursor.execute("""
            INSERT INTO ORDERS
                (CUSTOMER_ID, ADDRESS_ID, ORDER_DATE, ORDER_STATUS)
            VALUES
                (:customer_id, :address_id, SYSTIMESTAMP, 'Pending')
            RETURNING ORDER_ID INTO :order_id
        """, {
            "customer_id": customer_id,
            "address_id": address_id,
            "order_id": order_id_var
        })

        order_id_value = order_id_var.getvalue()
        order_id = order_id_value[0] if isinstance(order_id_value, list) else order_id_value

        # Add each product to ORDER_DETAILS and deduct its stock.
        for item in order_items:
            cursor.execute("""
                INSERT INTO ORDER_DETAILS
                    (ORDER_ID, PRODUCT_ID, QUANTITY, UNIT_PRICE)
                VALUES
                    (:order_id, :product_id, :quantity, :unit_price)
            """, {
                "order_id": order_id,
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "unit_price": item["unit_price"]
            })

            cursor.execute("""
                UPDATE INVENTORY
                SET QUANTITY = QUANTITY - :quantity,
                    LAST_UPDATED = SYSTIMESTAMP
                WHERE PRODUCT_ID = :product_id
            """, {
                "quantity": item["quantity"],
                "product_id": item["product_id"]
            })

        # The database currently permits COD only; payment remains Pending.
        cursor.execute("""
            INSERT INTO PAYMENTS
                (ORDER_ID, AMOUNT, PAYMENT_METHOD, PAYMENT_STATUS)
            VALUES
                (:order_id, :amount, 'COD', 'Pending')
        """, {
            "order_id": order_id,
            "amount": order_total
        })

        connection.commit()

        # Clear the cart only after the complete order transaction succeeds.
        session["cart"] = {}
        session["last_order_id"] = int(order_id)
        return redirect(url_for("order_confirmation", order_id=int(order_id)))

    except ValueError as error:
        if connection:
            connection.rollback()
        session["checkout_message"] = str(error)
        return redirect(url_for("checkout"))

    except Exception as error:
        if connection:
            connection.rollback()
        print("PLACE ORDER ERROR:", error)
        traceback.print_exc()
        session["checkout_message"] = (
            "Your order could not be placed. No changes were saved. "
            "Please try again or check the Flask terminal."
        )
        return redirect(url_for("checkout"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# ORDER CONFIRMATION
# ---------------------------------------------------------
@app.route("/order-confirmation/<int:order_id>")
def order_confirmation(order_id):
    customer_id = session.get("customer_id")
    if not customer_id:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                o.ORDER_ID,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                p.AMOUNT,
                p.PAYMENT_METHOD,
                p.PAYMENT_STATUS
            FROM ORDERS o
            JOIN PAYMENTS p
                ON p.ORDER_ID = o.ORDER_ID
            WHERE o.ORDER_ID = :order_id
              AND o.CUSTOMER_ID = :customer_id
        """, {
            "order_id": order_id,
            "customer_id": customer_id
        })
        order = cursor.fetchone()

        if order is None:
            return "Order not found.", 404

        cursor.execute("""
            SELECT
                p.PRODUCT_NAME,
                od.QUANTITY,
                od.UNIT_PRICE
            FROM ORDER_DETAILS od
            JOIN PRODUCTS p
                ON p.PRODUCT_ID = od.PRODUCT_ID
            WHERE od.ORDER_ID = :order_id
            ORDER BY p.PRODUCT_NAME
        """, {"order_id": order_id})

        items = [
            {
                "product_name": row[0],
                "quantity": row[1],
                "unit_price": row[2],
                "subtotal": row[1] * row[2]
            }
            for row in cursor.fetchall()
        ]

        return render_template(
            "order_confirmation.html",
            order={
                "order_id": order[0],
                "order_date": order[1],
                "order_status": order[2],
                "amount": order[3],
                "payment_method": order[4],
                "payment_status": order[5]
            },
            items=items
        )

    except Exception as error:
        print("ORDER CONFIRMATION ERROR:", error)
        traceback.print_exc()
        return "Unable to display order confirmation.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# CUSTOMER ORDER HISTORY
# ---------------------------------------------------------
@app.route("/orders")
def orders():
    customer_id = session.get("customer_id")

    if not customer_id:
        session["checkout_message"] = "Please log in to view your orders."
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                o.ORDER_ID,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                NVL((
                    SELECT SUM(od.QUANTITY * od.UNIT_PRICE)
                    FROM ORDER_DETAILS od
                    WHERE od.ORDER_ID = o.ORDER_ID
                ), 0) AS TOTAL,
                NVL((
                    SELECT p.PAYMENT_METHOD
                    FROM PAYMENTS p
                    WHERE p.ORDER_ID = o.ORDER_ID
                ), 'COD') AS PAYMENT_METHOD,
                (
                    SELECT p.PAYMENT_STATUS
                    FROM PAYMENTS p
                    WHERE p.ORDER_ID = o.ORDER_ID
                ) AS PAYMENT_STATUS
            FROM ORDERS o
            WHERE o.CUSTOMER_ID = :customer_id
            ORDER BY o.ORDER_DATE DESC
        """, {"customer_id": customer_id})

        orders_list = []

        for row in cursor.fetchall():
            orders_list.append({
                "order_id": row[0],
                "order_date": row[1],
                "status": row[2],
                "total": row[3],
                "payment_method": row[4],
                "payment_status": row[5]
            })

        return render_template(
            "orders.html",
            orders=orders_list
        )

    except Exception as error:
        print("ORDER HISTORY ERROR:", error)
        traceback.print_exc()
        return "Unable to load your orders. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# CUSTOMER ORDER DETAILS
# ---------------------------------------------------------
@app.route("/orders/<int:order_id>")
def order_details(order_id):
    customer_id = session.get("customer_id")

    if not customer_id:
        return redirect(url_for("login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Verify that this order belongs to the logged-in customer.
        cursor.execute("""
            SELECT
                o.ORDER_ID,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                a.STREET,
                a.CITY,
                a.PROVINCE,
                a.POSTAL_CODE,
                a.COUNTRY,
                p.AMOUNT,
                p.PAYMENT_METHOD,
                p.PAYMENT_STATUS
            FROM ORDERS o
            JOIN ADDRESSES a
                ON o.ADDRESS_ID = a.ADDRESS_ID
            LEFT JOIN PAYMENTS p
                ON o.ORDER_ID = p.ORDER_ID
            WHERE o.ORDER_ID = :order_id
              AND o.CUSTOMER_ID = :customer_id
        """, {
            "order_id": order_id,
            "customer_id": customer_id
        })

        row = cursor.fetchone()

        if row is None:
            return "Order not found.", 404

        order = {
            "order_id": row[0],
            "order_date": row[1],
            "status": row[2],
            "street": row[3],
            "city": row[4],
            "province": row[5],
            "postal_code": row[6],
            "country": row[7],
            "total": row[8] or 0,
            "payment_method": row[9] or "COD",
            "payment_status": row[10] or "Pending"
        }

        cursor.execute("""
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                od.QUANTITY,
                od.UNIT_PRICE,
                (od.QUANTITY * od.UNIT_PRICE) AS SUBTOTAL
            FROM ORDER_DETAILS od
            JOIN PRODUCTS p
                ON od.PRODUCT_ID = p.PRODUCT_ID
            WHERE od.ORDER_ID = :order_id
            ORDER BY p.PRODUCT_NAME
        """, {"order_id": order_id})

        items = []

        for item in cursor.fetchall():
            items.append({
                "product_id": item[0],
                "product_name": item[1],
                "quantity": item[2],
                "unit_price": item[3],
                "subtotal": item[4]
            })

        return render_template(
            "order_details.html",
            order=order,
            items=items
        )

    except Exception as error:
        print("ORDER DETAILS ERROR:", error)
        traceback.print_exc()
        return "Unable to load order details. Check the Flask terminal.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# TEST ROUTE
# ---------------------------------------------------------
@app.route("/test")
def test():
    return "ShopEase Flask Backend is Running Successfully!"


# ---------------------------------------------------------
# CUSTOMER REGISTRATION
# ---------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not full_name or not email or not phone or not password:
        return render_template(
            "register.html",
            error="Please fill in all required fields."
        )

    if password != confirm_password:
        return render_template(
            "register.html",
            error="Passwords do not match."
        )

    if len(password) < 8:
        return render_template(
            "register.html",
            error="Password must contain at least 8 characters."
        )

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CUSTOMER_ID
            FROM CUSTOMERS
            WHERE LOWER(EMAIL) = :email
        """, {"email": email})

        existing_customer = cursor.fetchone()

        if existing_customer:
            return render_template(
                "register.html",
                error="This email is already registered. Please use another email."
            )

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO CUSTOMERS
                (FULL_NAME, EMAIL, PHONE, PASSWORD_HASH, CREATED_AT)
            VALUES
                (:full_name, :email, :phone, :password_hash, SYSTIMESTAMP)
        """, {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "password_hash": password_hash
        })

        connection.commit()

        return render_template(
            "register.html",
            success="Your account has been created successfully! You can now log in."
        )

    except oracledb.IntegrityError as error:
        if connection:
            connection.rollback()

        print("ORACLE INTEGRITY ERROR:", error)
        print("ORACLE ERROR DETAILS:", error.args)
        traceback.print_exc()

        return render_template(
            "register.html",
            error="A database constraint was violated. Please check the terminal."
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("REGISTRATION ERROR:", error)
        traceback.print_exc()

        return render_template(
            "register.html",
            error="Something went wrong. Please check the VS Code terminal."
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# CUSTOMER LOGIN
# ---------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = request.form.get("remember")

        if not email or not password:
            return render_template(
                "login.html",
                error="Please enter your email and password."
            )

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                SELECT CUSTOMER_ID, FULL_NAME, EMAIL, PASSWORD_HASH
                FROM CUSTOMERS
                WHERE LOWER(EMAIL) = :email
            """, {"email": email})

            customer = cursor.fetchone()

            if not customer:
                return render_template(
                    "login.html",
                    error="Invalid email or password."
                )

            customer_id, full_name, customer_email, password_hash = customer

            if not password_hash or not check_password_hash(password_hash, password):
                return render_template(
                    "login.html",
                    error="Invalid email or password."
                )

            session.clear()
            session["customer_id"] = customer_id
            session["customer_name"] = full_name
            session["customer_email"] = customer_email

            if remember:
                session.permanent = True

            return redirect(url_for("home"))

        except Exception as error:
            print("LOGIN ERROR:", error)
            traceback.print_exc()

            return render_template(
                "login.html",
                error="Unable to log in. Please try again."
            )

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template("login.html")



# ---------------------------------------------------------
# CUSTOMER LOGOUT
# ---------------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ---------------------------------------------------------
# ADMIN LOGIN
# ---------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():

    if request.method == "GET":
        return render_template("admin_login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    admin_password_hash = os.getenv("ADMIN_PASSWORD_HASH", "")

    if not admin_email or not admin_password_hash:
        return render_template(
            "admin_login.html",
            error="Admin credentials are not configured."
        )

    if (
        email == admin_email
        and check_password_hash(admin_password_hash, password)
    ):
        session["is_admin"] = True
        session["admin_email"] = email

        return redirect(url_for("admin_dashboard"))

    return render_template(
        "admin_login.html",
        error="Invalid administrator email or password."
    )


# ---------------------------------------------------------
# ADMIN LOGOUT
# ---------------------------------------------------------
@app.route("/admin/logout")
def admin_logout():

    session.pop("is_admin", None)
    session.pop("admin_email", None)

    return redirect(url_for("admin_login"))


# ---------------------------------------------------------
# ADMIN DASHBOARD
# ---------------------------------------------------------
@app.route("/admin")
def admin_dashboard():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM ORDERS")
        total_orders = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM PRODUCTS")
        total_products = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM CUSTOMERS")
        total_customers = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM RETURNS")
        total_returns = cursor.fetchone()[0]

        stats = {
    "orders": total_orders,
    "products": total_products,
    "customers": total_customers,
    "returns": total_returns
}

        return render_template(
            "admin_dashboard.html",
            stats=stats
        )

    except Exception as error:
        print("ADMIN DASHBOARD ERROR:", error)
        traceback.print_exc()
        return "Unable to load admin dashboard.", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@app.route("/admin/products")
def admin_products():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                c.CATEGORY_NAME,
                p.PRICE,
                NVL(i.QUANTITY, 0)
            FROM PRODUCTS p
            JOIN CATEGORIES c
                ON p.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            ORDER BY p.PRODUCT_ID
        """)

        rows = cursor.fetchall()

        products = []

        for row in rows:
            products.append({
                "product_id": row[0],
                "product_name": row[1],
                "category_name": row[2],
                "price": row[3],
                "quantity": row[4]
            })

        return render_template(
            "admin_products.html",
            products=products
        )

    except Exception as error:
        print("ADMIN PRODUCTS ERROR:", error)
        traceback.print_exc()
        return "Unable to load products.", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@app.route("/admin/products/add", methods=["GET", "POST"])
def admin_add_product():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Save the new product
        if request.method == "POST":

            product_name = request.form["product_name"].strip()
            sku = request.form["sku"].strip()
            category_id = int(request.form["category_id"])
            supplier_id = int(request.form["supplier_id"])
            price = float(request.form["price"])
            description = request.form.get("description", "").strip()

            # Oracle automatically generates PRODUCT_ID
            new_product_id = cursor.var(oracledb.NUMBER)

            cursor.execute("""
                INSERT INTO PRODUCTS (
                    CATEGORY_ID,
                    SUPPLIER_ID,
                    SKU,
                    PRODUCT_NAME,
                    DESCRIPTION,
                    PRICE
                )
                VALUES (
                    :category_id,
                    :supplier_id,
                    :sku,
                    :product_name,
                    :description,
                    :price
                )
                RETURNING PRODUCT_ID INTO :new_product_id
            """, {
                "category_id": category_id,
                "supplier_id": supplier_id,
                "sku": sku,
                "product_name": product_name,
                "description": description or None,
                "price": price,
                "new_product_id": new_product_id
            })

            product_id = new_product_id.getvalue()[0]

            # Create the inventory record
            cursor.execute("""
                INSERT INTO INVENTORY (
                    PRODUCT_ID,
                    QUANTITY,
                    REORDER_LEVEL,
                    LAST_UPDATED
                )
                VALUES (
                    :product_id,
                    0,
                    5,
                    CURRENT_TIMESTAMP
                )
            """, {
                "product_id": product_id
            })

            connection.commit()

            flash("Product added successfully!", "success")

            return redirect(url_for("admin_products"))

        # Load categories for the form
        cursor.execute("""
            SELECT CATEGORY_ID, CATEGORY_NAME
            FROM CATEGORIES
            ORDER BY CATEGORY_NAME
        """)

        categories = []

        for row in cursor.fetchall():
            categories.append({
                "category_id": row[0],
                "category_name": row[1]
            })

        # Load suppliers for the form
        cursor.execute("""
            SELECT SUPPLIER_ID, SUPPLIER_NAME
            FROM SUPPLIERS
            ORDER BY SUPPLIER_NAME
        """)

        suppliers = []

        for row in cursor.fetchall():
            suppliers.append({
                "supplier_id": row[0],
                "supplier_name": row[1]
            })

        return render_template(
            "admin_add_product.html",
            categories=categories,
            suppliers=suppliers
        )

    except oracledb.IntegrityError as error:

        if connection:
            connection.rollback()

        print("ADMIN ADD PRODUCT ERROR:", error)

        if "ORA-00001" in str(error):
            flash(
                "This SKU already exists. Please enter a unique SKU.",
                "danger"
            )
        else:
            flash(
                "Unable to save product because of a database constraint.",
                "danger"
            )

        return redirect(url_for("admin_add_product"))

    except Exception as error:

        if connection:
            connection.rollback()

        print("ADMIN ADD PRODUCT ERROR:", error)
        traceback.print_exc()

        flash(
            "Something went wrong while adding the product. Please try again.",
            "danger"
        )

        return redirect(url_for("admin_add_product"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()



@app.route("/admin/products/edit/<int:product_id>", methods=["GET", "POST"])
def admin_edit_product(product_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Update product when the form is submitted
        if request.method == "POST":

            product_name = request.form["product_name"].strip()
            sku = request.form["sku"].strip()
            category_id = int(request.form["category_id"])
            supplier_id = int(request.form["supplier_id"])
            price = float(request.form["price"])
            description = request.form.get("description", "").strip()

            cursor.execute("""
                UPDATE PRODUCTS
                SET
                    PRODUCT_NAME = :product_name,
                    SKU = :sku,
                    CATEGORY_ID = :category_id,
                    SUPPLIER_ID = :supplier_id,
                    PRICE = :price,
                    DESCRIPTION = :description
                WHERE PRODUCT_ID = :product_id
            """, {
                "product_name": product_name,
                "sku": sku,
                "category_id": category_id,
                "supplier_id": supplier_id,
                "price": price,
                "description": description or None,
                "product_id": product_id
            })

            if cursor.rowcount == 0:
                connection.rollback()
                flash("Product not found.", "danger")
                return redirect(url_for("admin_products"))

            connection.commit()

            flash("Product updated successfully!", "success")
            return redirect(url_for("admin_products"))

        # Load the selected product
        cursor.execute("""
            SELECT
                PRODUCT_ID,
                PRODUCT_NAME,
                SKU,
                CATEGORY_ID,
                SUPPLIER_ID,
                PRICE,
                DESCRIPTION
            FROM PRODUCTS
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        row = cursor.fetchone()

        if not row:
            flash("Product not found.", "danger")
            return redirect(url_for("admin_products"))

        product = {
            "product_id": row[0],
            "product_name": row[1],
            "sku": row[2],
            "category_id": row[3],
            "supplier_id": row[4],
            "price": row[5],
            "description": row[6]
        }

        # Load categories
        cursor.execute("""
            SELECT CATEGORY_ID, CATEGORY_NAME
            FROM CATEGORIES
            ORDER BY CATEGORY_NAME
        """)

        categories = [
            {
                "category_id": row[0],
                "category_name": row[1]
            }
            for row in cursor.fetchall()
        ]

        # Load suppliers
        cursor.execute("""
            SELECT SUPPLIER_ID, SUPPLIER_NAME
            FROM SUPPLIERS
            ORDER BY SUPPLIER_NAME
        """)

        suppliers = [
            {
                "supplier_id": row[0],
                "supplier_name": row[1]
            }
            for row in cursor.fetchall()
        ]

        return render_template(
            "admin_edit_product.html",
            product=product,
            categories=categories,
            suppliers=suppliers
        )

    except oracledb.IntegrityError as error:

        if connection:
            connection.rollback()

        print("ADMIN EDIT PRODUCT ERROR:", error)

        if "ORA-00001" in str(error):
            flash(
                "This SKU already belongs to another product.",
                "danger"
            )
        else:
            flash(
                "Unable to update product because of a database constraint.",
                "danger"
            )

        return redirect(
            url_for("admin_edit_product", product_id=product_id)
        )

    except Exception as error:

        if connection:
            connection.rollback()

        print("ADMIN EDIT PRODUCT ERROR:", error)
        traceback.print_exc()

        flash("Something went wrong while updating the product.", "danger")

        return redirect(url_for("admin_products"))

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

@app.route("/admin/products/delete/<int:product_id>", methods=["POST"])
def admin_delete_product(product_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        # Safety check: preserve products that have order history
        cursor.execute("""
            SELECT COUNT(*)
            FROM ORDER_DETAILS
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        order_count = cursor.fetchone()[0]

        if order_count > 0:
            flash(
                "This product cannot be deleted because it is linked to existing orders.",
                "danger"
            )
            return redirect(url_for("admin_products"))

        # Delete dependent records first
        cursor.execute("""
            DELETE FROM INVENTORY
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        cursor.execute("""
            DELETE FROM PRODUCT_IMAGES
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        cursor.execute("""
            DELETE FROM PRODUCT_TAGS
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        # Delete the product
        cursor.execute("""
            DELETE FROM PRODUCTS
            WHERE PRODUCT_ID = :product_id
        """, {"product_id": product_id})

        connection.commit()

        flash("Product deleted successfully.", "success")

    except Exception as e:
        connection.rollback()
        print("Delete product error:", e)
        flash("An error occurred while deleting the product.", "danger")

    finally:
        cursor.close()
        connection.close()

    return redirect(url_for("admin_products"))


# ---------------------------------------------------------
# ADMIN CATEGORIES
# ---------------------------------------------------------

@app.route("/admin/categories")
def admin_categories():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                c.CATEGORY_ID,
                c.CATEGORY_NAME,
                c.PARENT_CATEGORY_ID,
                COUNT(p.PRODUCT_ID)
            FROM CATEGORIES c
            LEFT JOIN PRODUCTS p
                ON c.CATEGORY_ID = p.CATEGORY_ID
            GROUP BY
                c.CATEGORY_ID,
                c.CATEGORY_NAME,
                c.PARENT_CATEGORY_ID
            ORDER BY c.CATEGORY_ID
        """)

        rows = cursor.fetchall()

        categories = []

        for row in rows:
            categories.append({
                "category_id": row[0],
                "category_name": row[1],
                "parent_category_id": row[2],
                "product_count": row[3]
            })

        return render_template(
            "admin_categories.html",
            categories=categories
        )

    except Exception as error:
        print("ADMIN CATEGORIES ERROR:", error)
        traceback.print_exc()
        return "Unable to load categories.", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# ADD CATEGORY
# ---------------------------------------------------------
@app.route("/admin/categories/add", methods=["GET", "POST"])
def admin_add_category():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        if request.method == "POST":

            category_name = request.form.get(
                "category_name", ""
            ).strip()

            parent_id = request.form.get("parent_category_id")

            if not category_name:
                flash("Category name is required.", "danger")

            else:
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM CATEGORIES
                    WHERE LOWER(CATEGORY_NAME) = LOWER(:name)
                """, {"name": category_name})

                if cursor.fetchone()[0] > 0:
                    flash("This category already exists.", "danger")

                else:
                    if parent_id == "":
                        parent_id = None

                    cursor.execute("""
                        INSERT INTO CATEGORIES (
                            CATEGORY_NAME,
                            PARENT_CATEGORY_ID
                        )
                        VALUES (:name, :parent_id)
                    """, {
                        "name": category_name,
                        "parent_id": parent_id
                    })

                    connection.commit()

                    flash("Category added successfully!", "success")

                    return redirect(url_for("admin_categories"))

        cursor.execute("""
            SELECT CATEGORY_ID, CATEGORY_NAME
            FROM CATEGORIES
            ORDER BY CATEGORY_NAME
        """)

        parent_categories = cursor.fetchall()

        return render_template(
            "admin_category_form.html",
            mode="add",
            category=None,
            parent_categories=parent_categories
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("ADMIN ADD CATEGORY ERROR:", error)
        traceback.print_exc()

        flash("Unable to add category. Please check the details.", "danger")

        return redirect(url_for("admin_add_category"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# EDIT CATEGORY
# ---------------------------------------------------------
@app.route("/admin/categories/edit/<int:category_id>",
           methods=["GET", "POST"])
def admin_edit_category(category_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CATEGORY_ID, CATEGORY_NAME, PARENT_CATEGORY_ID
            FROM CATEGORIES
            WHERE CATEGORY_ID = :id
        """, {"id": category_id})

        row = cursor.fetchone()

        if not row:
            flash("Category not found.", "danger")
            return redirect(url_for("admin_categories"))

        if request.method == "POST":

            category_name = request.form.get(
                "category_name", ""
            ).strip()

            parent_id = request.form.get("parent_category_id")

            if not category_name:
                flash("Category name is required.", "danger")

            elif parent_id and int(parent_id) == category_id:
                flash("A category cannot be its own parent.", "danger")

            else:
                cursor.execute("""
                    SELECT COUNT(*)
                    FROM CATEGORIES
                    WHERE LOWER(CATEGORY_NAME) = LOWER(:name)
                    AND CATEGORY_ID <> :id
                """, {
                    "name": category_name,
                    "id": category_id
                })

                if cursor.fetchone()[0] > 0:
                    flash("Another category already uses this name.", "danger")

                else:
                    if parent_id == "":
                        parent_id = None

                    cursor.execute("""
                        UPDATE CATEGORIES
                        SET CATEGORY_NAME = :name,
                            PARENT_CATEGORY_ID = :parent_id
                        WHERE CATEGORY_ID = :id
                    """, {
                        "name": category_name,
                        "parent_id": parent_id,
                        "id": category_id
                    })

                    connection.commit()

                    flash("Category updated successfully!", "success")

                    return redirect(url_for("admin_categories"))

        cursor.execute("""
            SELECT CATEGORY_ID, CATEGORY_NAME
            FROM CATEGORIES
            WHERE CATEGORY_ID <> :id
            ORDER BY CATEGORY_NAME
        """, {"id": category_id})

        parent_categories = cursor.fetchall()

        category = {
            "category_id": row[0],
            "category_name": row[1],
            "parent_category_id": row[2]
        }

        return render_template(
            "admin_category_form.html",
            mode="edit",
            category=category,
            parent_categories=parent_categories
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("ADMIN EDIT CATEGORY ERROR:", error)
        traceback.print_exc()

        flash("Unable to update category.", "danger")
        return redirect(url_for("admin_categories"))

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# ---------------------------------------------------------
# DELETE CATEGORY
# ---------------------------------------------------------
@app.route("/admin/categories/delete/<int:category_id>",
           methods=["POST"])
def admin_delete_category(category_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT CATEGORY_NAME
            FROM CATEGORIES
            WHERE CATEGORY_ID = :id
        """, {"id": category_id})

        category = cursor.fetchone()

        if not category:
            flash("Category not found.", "danger")
            return redirect(url_for("admin_categories"))

        cursor.execute("""
            SELECT COUNT(*)
            FROM PRODUCTS
            WHERE CATEGORY_ID = :id
        """, {"id": category_id})

        product_count = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*)
            FROM CATEGORIES
            WHERE PARENT_CATEGORY_ID = :id
        """, {"id": category_id})

        child_count = cursor.fetchone()[0]

        if product_count > 0:
            flash(
                "Cannot delete this category because products are linked to it.",
                "danger"
            )

        elif child_count > 0:
            flash(
                "Cannot delete this category because it has child categories.",
                "danger"
            )

        else:
            cursor.execute("""
                DELETE FROM CATEGORIES
                WHERE CATEGORY_ID = :id
            """, {"id": category_id})

            connection.commit()

            flash("Category deleted successfully!", "success")

    except Exception as error:
        if connection:
            connection.rollback()

        print("ADMIN DELETE CATEGORY ERROR:", error)
        traceback.print_exc()

        flash("Unable to delete category.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("admin_categories"))


@app.route("/admin/suppliers")
def admin_suppliers():

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                SUPPLIER_ID,
                SUPPLIER_NAME,
                PHONE,
                EMAIL,
                ADDRESS
            FROM SUPPLIERS
            ORDER BY SUPPLIER_ID
        """)

        rows = cursor.fetchall()

        suppliers = []

        for row in rows:
            suppliers.append({
                "supplier_id": row[0],
                "supplier_name": row[1],
                "phone": row[2],
                "email": row[3],
                "address": row[4]
            })

        return render_template(
            "admin_suppliers.html",
            suppliers=suppliers
        )

    except Exception as error:
        print("ADMIN SUPPLIERS ERROR:", error)
        traceback.print_exc()
        return "Unable to load suppliers.", 500

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


@app.route("/admin/suppliers/add", methods=["GET", "POST"])
def admin_add_supplier():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        connection = None
        cursor = None
        try:
            supplier_name = request.form.get("supplier_name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()

            if not supplier_name:
                return render_template(
                    "admin_supplier_form.html",
                    supplier=None,
                    error="Supplier name is required."
                )

            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO SUPPLIERS
                    (SUPPLIER_NAME, EMAIL, PHONE, ADDRESS)
                VALUES
                    (:name, :email, :phone, :address)
            """, {
                "name": supplier_name,
                "email": email or None,
                "phone": phone or None,
                "address": address or None
            })

            connection.commit()
            return redirect(url_for("admin_suppliers"))

        except Exception as error:
            if connection:
                connection.rollback()
            print("ADD SUPPLIER ERROR:", error)
            return f"Unable to add supplier: {error}", 500

        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    return render_template(
        "admin_supplier_form.html",
        supplier=None,
        error=None
    )


@app.route("/admin/suppliers/edit/<int:supplier_id>", methods=["GET", "POST"])
def admin_edit_supplier(supplier_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        if request.method == "POST":
            supplier_name = request.form.get("supplier_name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            address = request.form.get("address", "").strip()

            if not supplier_name:
                cursor.execute("""
                    SELECT SUPPLIER_ID, SUPPLIER_NAME, EMAIL, PHONE, ADDRESS
                    FROM SUPPLIERS
                    WHERE SUPPLIER_ID = :id
                """, {"id": supplier_id})
                row = cursor.fetchone()

                if not row:
                    return "Supplier not found.", 404

                supplier = {
                    "supplier_id": row[0],
                    "supplier_name": row[1],
                    "email": row[2],
                    "phone": row[3],
                    "address": row[4]
                }

                return render_template(
                    "admin_supplier_form.html",
                    supplier=supplier,
                    error="Supplier name is required."
                )

            cursor.execute("""
                UPDATE SUPPLIERS
                SET SUPPLIER_NAME = :name,
                    EMAIL = :email,
                    PHONE = :phone,
                    ADDRESS = :address
                WHERE SUPPLIER_ID = :id
            """, {
                "name": supplier_name,
                "email": email or None,
                "phone": phone or None,
                "address": address or None,
                "id": supplier_id
            })

            if cursor.rowcount == 0:
                connection.rollback()
                return "Supplier not found.", 404

            connection.commit()
            return redirect(url_for("admin_suppliers"))

        cursor.execute("""
            SELECT SUPPLIER_ID, SUPPLIER_NAME, EMAIL, PHONE, ADDRESS
            FROM SUPPLIERS
            WHERE SUPPLIER_ID = :id
        """, {"id": supplier_id})

        row = cursor.fetchone()

        if not row:
            return "Supplier not found.", 404

        supplier = {
            "supplier_id": row[0],
            "supplier_name": row[1],
            "email": row[2],
            "phone": row[3],
            "address": row[4]
        }

        return render_template(
            "admin_supplier_form.html",
            supplier=supplier,
            error=None
        )

    except Exception as error:
        if connection:
            connection.rollback()
        print("EDIT SUPPLIER ERROR:", error)
        return f"Unable to edit supplier: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/suppliers/delete/<int:supplier_id>", methods=["POST"])
def admin_delete_supplier(supplier_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM SUPPLIERS
            WHERE SUPPLIER_ID = :id
        """, {"id": supplier_id})

        if cursor.rowcount == 0:
            connection.rollback()
            return "Supplier not found.", 404

        connection.commit()
        return redirect(url_for("admin_suppliers"))

    except Exception as error:
        if connection:
            connection.rollback()
        print("DELETE SUPPLIER ERROR:", error)
        return (
            "Unable to delete supplier. This supplier may be linked "
            "to existing products. Check the VS Code terminal for details.",
            500
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/inventory")
def admin_inventory():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                p.PRODUCT_ID,
                p.PRODUCT_NAME,
                c.CATEGORY_NAME,
                p.PRICE,
                NVL(i.QUANTITY, 0),
                NVL(i.REORDER_LEVEL, 10)
            FROM PRODUCTS p
            LEFT JOIN CATEGORIES c
                ON p.CATEGORY_ID = c.CATEGORY_ID
            LEFT JOIN INVENTORY i
                ON p.PRODUCT_ID = i.PRODUCT_ID
            ORDER BY p.PRODUCT_ID
        """)

        rows = cursor.fetchall()

        products = []
        for row in rows:
            products.append({
                "product_id": row[0],
                "product_name": row[1],
                "category_name": row[2] or "Uncategorized",
                "price": row[3],
                "quantity": row[4],
                "reorder_level": row[5]
            })

        return render_template(
            "admin_inventory.html",
            products=products
        )

    except Exception as error:
        print("ADMIN INVENTORY ERROR:", error)
        traceback.print_exc()
        return f"Unable to load inventory: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/inventory/update/<int:product_id>", methods=["POST"])
def admin_update_inventory(product_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        quantity = int(request.form.get("quantity", -1))
        reorder_level = int(request.form.get("reorder_level", -1))

        if quantity < 0 or reorder_level < 0:
            return "Stock quantity and reorder level cannot be negative.", 400

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            MERGE INTO INVENTORY i
            USING (
                SELECT :product_id AS PRODUCT_ID
                FROM DUAL
            ) p
            ON (i.PRODUCT_ID = p.PRODUCT_ID)

            WHEN MATCHED THEN
                UPDATE SET
                    i.QUANTITY = :quantity,
                    i.REORDER_LEVEL = :reorder_level,
                    i.LAST_UPDATED = SYSTIMESTAMP

            WHEN NOT MATCHED THEN
                INSERT (
                    PRODUCT_ID,
                    QUANTITY,
                    REORDER_LEVEL,
                    LAST_UPDATED
                )
                VALUES (
                    :product_id,
                    :quantity,
                    :reorder_level,
                    SYSTIMESTAMP
                )
        """, {
            "product_id": product_id,
            "quantity": quantity,
            "reorder_level": reorder_level
        })

        connection.commit()
        return redirect(url_for("admin_inventory"))

    except ValueError:
        return "Please enter valid whole numbers for stock and reorder level.", 400

    except Exception as error:
        if connection:
            connection.rollback()
        print("UPDATE INVENTORY ERROR:", error)
        traceback.print_exc()
        return f"Unable to update inventory: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/orders")
def admin_orders():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                o.ORDER_ID,
                c.FULL_NAME,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                NVL(od.ORDER_TOTAL, 0),
                NVL(pay.PAYMENT_METHOD, 'N/A'),
                NVL(pay.PAYMENT_STATUS, 'N/A')
            FROM ORDERS o

            JOIN CUSTOMERS c
                ON o.CUSTOMER_ID = c.CUSTOMER_ID

            LEFT JOIN (
                SELECT
                    ORDER_ID,
                    SUM(QUANTITY * UNIT_PRICE) AS ORDER_TOTAL
                FROM ORDER_DETAILS
                GROUP BY ORDER_ID
            ) od
                ON o.ORDER_ID = od.ORDER_ID

            LEFT JOIN (
                SELECT
                    ORDER_ID,
                    MAX(PAYMENT_METHOD) AS PAYMENT_METHOD,
                    MAX(PAYMENT_STATUS) AS PAYMENT_STATUS
                FROM PAYMENTS
                GROUP BY ORDER_ID
            ) pay
                ON o.ORDER_ID = pay.ORDER_ID

            ORDER BY o.ORDER_DATE DESC
        """)

        rows = cursor.fetchall()

        orders = []
        for row in rows:
            orders.append({
                "order_id": row[0],
                "customer_name": row[1],
                "order_date": row[2],
                "status": row[3],
                "total": row[4],
                "payment_method": row[5],
                "payment_status": row[6]
            })

        return render_template("admin_orders.html", orders=orders)

    except Exception as error:
        print("ADMIN ORDERS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load orders: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/orders/<int:order_id>")
def admin_order_details(order_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                o.ORDER_ID,
                c.FULL_NAME,
                c.EMAIL,
                c.PHONE,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                a.STREET,
                a.CITY,
                a.PROVINCE,
                a.POSTAL_CODE,
                a.COUNTRY,
                NVL(od.ORDER_TOTAL, 0),
                NVL(pay.PAYMENT_METHOD, 'N/A'),
                NVL(pay.PAYMENT_STATUS, 'N/A')
            FROM ORDERS o

            JOIN CUSTOMERS c
                ON o.CUSTOMER_ID = c.CUSTOMER_ID

            LEFT JOIN ADDRESSES a
                ON o.ADDRESS_ID = a.ADDRESS_ID

            LEFT JOIN (
                SELECT
                    ORDER_ID,
                    SUM(QUANTITY * UNIT_PRICE) AS ORDER_TOTAL
                FROM ORDER_DETAILS
                GROUP BY ORDER_ID
            ) od
                ON o.ORDER_ID = od.ORDER_ID

            LEFT JOIN (
                SELECT
                    ORDER_ID,
                    MAX(PAYMENT_METHOD) AS PAYMENT_METHOD,
                    MAX(PAYMENT_STATUS) AS PAYMENT_STATUS
                FROM PAYMENTS
                GROUP BY ORDER_ID
            ) pay
                ON o.ORDER_ID = pay.ORDER_ID

            WHERE o.ORDER_ID = :order_id
        """, {"order_id": order_id})

        row = cursor.fetchone()

        if not row:
            return "Order not found.", 404

        order = {
            "order_id": row[0],
            "customer_name": row[1],
            "email": row[2],
            "phone": row[3],
            "order_date": row[4],
            "status": row[5],
            "street": row[6],
            "city": row[7],
            "province": row[8],
            "postal_code": row[9],
            "country": row[10],
            "total": row[11],
            "payment_method": row[12],
            "payment_status": row[13]
        }

        cursor.execute("""
            SELECT
                p.PRODUCT_NAME,
                od.QUANTITY,
                od.UNIT_PRICE,
                od.QUANTITY * od.UNIT_PRICE
            FROM ORDER_DETAILS od
            JOIN PRODUCTS p
                ON od.PRODUCT_ID = p.PRODUCT_ID
            WHERE od.ORDER_ID = :order_id
            ORDER BY p.PRODUCT_NAME
        """, {"order_id": order_id})

        items = []
        for item in cursor.fetchall():
            items.append({
                "product_name": item[0],
                "quantity": item[1],
                "unit_price": item[2],
                "subtotal": item[3]
            })

        return render_template(
            "admin_order_details.html",
            order=order,
            items=items
        )

    except Exception as error:
        print("ORDER DETAILS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load order details: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()



@app.route("/admin/orders/update/<int:order_id>", methods=["POST"])
def admin_update_order_status(order_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    allowed_statuses = [
        "Pending",
        "Confirmed",
        "Processing",
        "Shipped",
        "Delivered",
        "Cancelled"
    ]

    new_status = request.form.get("status", "").strip()

    if new_status not in allowed_statuses:
        return "Invalid order status.", 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        # Get the current order status
        cursor.execute("""
            SELECT ORDER_STATUS
            FROM ORDERS
            WHERE ORDER_ID = :id
        """, {"id": order_id})

        order_row = cursor.fetchone()

        if not order_row:
            return "Order not found.", 404

        current_status = order_row[0]

        # Find an existing shipment, if any
        cursor.execute("""
            SELECT SHIPMENT_STATUS
            FROM SHIPMENTS
            WHERE ORDER_ID = :id
        """, {"id": order_id})

        shipment_row = cursor.fetchone()

        # Do not allow changing a cancelled or delivered order
        if current_status == "Cancelled" and new_status != "Cancelled":
            return "A cancelled order cannot be reopened.", 400

        if current_status == "Delivered" and new_status != "Delivered":
            return "A delivered order cannot be changed.", 400

        # ----------------------------------
        # WHEN ORDER IS MARKED AS SHIPPED
        # ----------------------------------
        if new_status == "Shipped":

            if shipment_row:

                if shipment_row[0] in ("Delivered", "Cancelled"):
                    return "This shipment cannot be marked as shipped again.", 400

                cursor.execute("""
                    UPDATE SHIPMENTS
                    SET SHIPMENT_STATUS = 'Shipped',
                        SHIPMENT_DATE = NVL(SHIPMENT_DATE, SYSTIMESTAMP)
                    WHERE ORDER_ID = :id
                """, {"id": order_id})

            else:
                # Create shipment record if missing
                cursor.execute("""
                    INSERT INTO SHIPMENTS (
                        ORDER_ID,
                        SHIPMENT_STATUS,
                        SHIPMENT_DATE
                    )
                    VALUES (
                        :id,
                        'Shipped',
                        SYSTIMESTAMP
                    )
                """, {"id": order_id})

        # ----------------------------------
        # WHEN ORDER IS MARKED AS DELIVERED
        # ----------------------------------
        elif new_status == "Delivered":

            if current_status != "Shipped":
                return (
                    "Only shipped orders can be marked as delivered. "
                    "Mark the order as Shipped first.",
                    400
                )

            if not shipment_row:
                # Repair legacy shipped orders missing a shipment
                cursor.execute("""
                    INSERT INTO SHIPMENTS (
                        ORDER_ID,
                        SHIPMENT_STATUS,
                        SHIPMENT_DATE
                    )
                    VALUES (
                        :id,
                        'Shipped',
                        SYSTIMESTAMP
                    )
                """, {"id": order_id})

            elif shipment_row[0] == "Cancelled":
                return "A cancelled shipment cannot be delivered.", 400

            # Mark shipment delivered BEFORE updating the order.
            # This satisfies your Oracle trigger.
            cursor.execute("""
                UPDATE SHIPMENTS
                SET SHIPMENT_STATUS = 'Delivered',
                    SHIPMENT_DATE = NVL(SHIPMENT_DATE, SYSTIMESTAMP),
                    DELIVERY_DATE = SYSTIMESTAMP
                WHERE ORDER_ID = :id
            """, {"id": order_id})

        # ----------------------------------
        # WHEN ORDER IS CANCELLED
        # ----------------------------------
        elif new_status == "Cancelled":

            if shipment_row and shipment_row[0] == "Pending":
                cursor.execute("""
                    UPDATE SHIPMENTS
                    SET SHIPMENT_STATUS = 'Cancelled'
                    WHERE ORDER_ID = :id
                """, {"id": order_id})

        # Finally update the order.
        # The Oracle trigger will validate the change.
        cursor.execute("""
            UPDATE ORDERS
            SET ORDER_STATUS = :status
            WHERE ORDER_ID = :id
        """, {
            "status": new_status,
            "id": order_id
        })

        connection.commit()

        return redirect(url_for("admin_orders"))

    except Exception as error:

        if connection:
            connection.rollback()

        print("UPDATE ORDER STATUS ERROR:", error)
        traceback.print_exc()

        return f"Unable to update order status: {error}", 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


@app.route("/admin/customers")
def admin_customers():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                c.CUSTOMER_ID,
                c.FULL_NAME,
                c.EMAIL,
                c.PHONE,
                (
                    SELECT a.CITY
                    FROM ADDRESSES a
                    WHERE a.CUSTOMER_ID = c.CUSTOMER_ID
                      AND a.ADDRESS_ID = (
                          SELECT MAX(a2.ADDRESS_ID)
                          FROM ADDRESSES a2
                          WHERE a2.CUSTOMER_ID = c.CUSTOMER_ID
                      )
                ) AS CITY
            FROM CUSTOMERS c
            ORDER BY c.CUSTOMER_ID DESC
        """)

        customers = []

        for row in cursor.fetchall():
            customers.append({
                "customer_id": row[0],
                "customer_name": row[1],
                "email": row[2],
                "phone": row[3],
                "city": row[4] or "Not provided"
            })

        return render_template(
            "admin_customers.html",
            customers=customers
        )

    except Exception as error:
        print("ADMIN CUSTOMERS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load customers: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/customers/<int:customer_id>")
def admin_customer_details(customer_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                CUSTOMER_ID,
                FULL_NAME,
                EMAIL,
                PHONE,
                CREATED_AT
            FROM CUSTOMERS
            WHERE CUSTOMER_ID = :customer_id
        """, {"customer_id": customer_id})

        row = cursor.fetchone()

        if not row:
            return "Customer not found.", 404

        customer = {
            "customer_id": row[0],
            "customer_name": row[1],
            "email": row[2],
            "phone": row[3],
            "created_at": row[4]
        }

        cursor.execute("""
            SELECT
                STREET,
                CITY,
                PROVINCE,
                POSTAL_CODE,
                COUNTRY
            FROM ADDRESSES
            WHERE CUSTOMER_ID = :customer_id
            ORDER BY ADDRESS_ID DESC
        """, {"customer_id": customer_id})

        addresses = []

        for address in cursor.fetchall():
            addresses.append({
                "street": address[0],
                "city": address[1],
                "province": address[2],
                "postal_code": address[3],
                "country": address[4]
            })

        cursor.execute("""
            SELECT
                o.ORDER_ID,
                o.ORDER_DATE,
                o.ORDER_STATUS,
                NVL(SUM(od.QUANTITY * od.UNIT_PRICE), 0)
            FROM ORDERS o
            LEFT JOIN ORDER_DETAILS od
                ON o.ORDER_ID = od.ORDER_ID
            WHERE o.CUSTOMER_ID = :customer_id
            GROUP BY
                o.ORDER_ID,
                o.ORDER_DATE,
                o.ORDER_STATUS
            ORDER BY o.ORDER_DATE DESC
        """, {"customer_id": customer_id})

        orders = []

        for order in cursor.fetchall():
            orders.append({
                "order_id": order[0],
                "order_date": order[1],
                "status": order[2],
                "total": order[3]
            })

        return render_template(
            "admin_customer_details.html",
            customer=customer,
            addresses=addresses,
            orders=orders
        )

    except Exception as error:
        print("CUSTOMER DETAILS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load customer details: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/returns")
def admin_returns():
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.RETURN_ID,
                c.FULL_NAME,
                p.PRODUCT_NAME,
                r.RETURN_REASON,
                r.REQUEST_DATE,
                r.RETURN_STATUS,
                r.ORDER_ID,
                r.PRODUCT_ID,
                r.RETURN_QUANTITY
            FROM RETURNS r
            JOIN ORDERS o
                ON r.ORDER_ID = o.ORDER_ID
            JOIN CUSTOMERS c
                ON o.CUSTOMER_ID = c.CUSTOMER_ID
            JOIN PRODUCTS p
                ON r.PRODUCT_ID = p.PRODUCT_ID
            ORDER BY r.REQUEST_DATE DESC
        """)

        returns = []

        for row in cursor.fetchall():
            returns.append({
                "return_id": row[0],
                "customer_name": row[1],
                "product_name": row[2],
                "reason": row[3],
                "return_date": row[4],
                "status": row[5],
                "order_id": row[6],
                "product_id": row[7],
                "quantity": row[8]
            })

        return render_template(
            "admin_returns.html",
            returns=returns
        )

    except Exception as error:
        print("ADMIN RETURNS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load returns: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/returns/<int:return_id>")
def admin_return_details(return_id):
    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.RETURN_ID,
                r.ORDER_ID,
                r.PRODUCT_ID,
                r.RETURN_QUANTITY,
                r.RETURN_REASON,
                r.RETURN_STATUS,
                r.REQUEST_DATE,
                c.FULL_NAME,
                c.EMAIL,
                c.PHONE,
                p.PRODUCT_NAME,
                od.QUANTITY AS PURCHASED_QUANTITY,
                od.UNIT_PRICE
            FROM RETURNS r
            JOIN ORDERS o
                ON r.ORDER_ID = o.ORDER_ID
            JOIN CUSTOMERS c
                ON o.CUSTOMER_ID = c.CUSTOMER_ID
            JOIN PRODUCTS p
                ON r.PRODUCT_ID = p.PRODUCT_ID
            JOIN ORDER_DETAILS od
                ON r.ORDER_ID = od.ORDER_ID
                AND r.PRODUCT_ID = od.PRODUCT_ID
            WHERE r.RETURN_ID = :return_id
        """, {"return_id": return_id})

        row = cursor.fetchone()

        if not row:
            return "Return request not found.", 404

        item = {
            "return_id": row[0],
            "order_id": row[1],
            "product_id": row[2],
            "quantity": row[3],
            "reason": row[4],
            "status": row[5],
            "request_date": row[6],
            "customer_name": row[7],
            "email": row[8],
            "phone": row[9],
            "product_name": row[10],
            "purchased_quantity": row[11],
            "unit_price": row[12]
        }

        return render_template(
            "admin_return_details.html",
            item=item
        )

    except Exception as error:
        print("RETURN DETAILS ERROR:", error)
        traceback.print_exc()
        return f"Unable to load return details: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


@app.route("/admin/returns/update/<int:return_id>", methods=["POST"])
def admin_update_return_status(return_id):

    if not session.get("is_admin"):
        return redirect(url_for("admin_login"))

    new_status = request.form.get("status", "").strip()

    if new_status not in ["Approved", "Rejected"]:
        return "Invalid return status.", 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT RETURN_STATUS
            FROM RETURNS
            WHERE RETURN_ID = :return_id
            FOR UPDATE
        """, {"return_id": return_id})

        row = cursor.fetchone()

        if not row:
            return "Return request not found.", 404

        current_status = row[0]

        if current_status != "Requested":
            return (
                f"This return cannot be changed because its "
                f"current status is {current_status}.",
                400
            )

        cursor.execute("""
            UPDATE RETURNS
            SET RETURN_STATUS = :status
            WHERE RETURN_ID = :return_id
        """, {
            "status": new_status,
            "return_id": return_id
        })

        connection.commit()

        return redirect(url_for("admin_returns"))

    except Exception as error:
        if connection:
            connection.rollback()

        print("UPDATE RETURN ERROR:", error)
        traceback.print_exc()

        return f"Unable to update return: {error}", 500

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


if __name__ == "__main__":
    app.run(debug=True)
