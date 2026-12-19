
from flask import Flask, render_template, request
from werkzeug.security import generate_password_hash
import oracledb
import traceback

from db_connection import get_db_connection


app = Flask(
    __name__,
    template_folder="frontend/templates",
    static_folder="frontend/static"
)


@app.route("/")
def home():
    return render_template("index.html", categories=[], products=[])


@app.route("/test")
def test():
    return "ShopEase Flask Backend is Running Successfully!"


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    # Read registration form values
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    # Validate required fields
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
        # Connect to Oracle
        connection = get_db_connection()
        cursor = connection.cursor()

        # Check whether email already exists
        cursor.execute(
            """
            SELECT CUSTOMER_ID
            FROM CUSTOMERS
            WHERE LOWER(EMAIL) = :email
            """,
            {"email": email}
        )

        existing_customer = cursor.fetchone()

        if existing_customer:
            return render_template(
                "register.html",
                error="This email is already registered. Please use another email."
            )

        # Hash password before storing it
        password_hash = generate_password_hash(password)

        # Insert new customer
        cursor.execute(
            """
            INSERT INTO CUSTOMERS
            (
                FULL_NAME,
                EMAIL,
                PHONE,
                PASSWORD_HASH,
                CREATED_AT
            )
            VALUES
            (
                :full_name,
                :email,
                :phone,
                :password_hash,
                SYSTIMESTAMP
            )
            """,
            {
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "password_hash": password_hash
            }
        )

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


@app.route("/login", methods=["GET", "POST"])
def login():
    return render_template("login.html")


if __name__ == "__main__":
    app.run(debug=True)
