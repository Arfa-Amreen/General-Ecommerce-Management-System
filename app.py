from flask import Flask, render_template, request, redirect, url_for, session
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


if __name__ == "__main__":
    app.run(debug=True)
