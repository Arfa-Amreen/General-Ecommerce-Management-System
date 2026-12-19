from flask import Flask, render_template, request

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

DUMMY_CATEGORIES = [
    "Electronics",
    "Fashion",
    "Home & Kitchen",
    "Books",
    "Sports"
]

DUMMY_PRODUCTS = [
    {
        "product_id": 1,
        "product_name": "Wireless Mouse",
        "price": 3800,
        "category_name": "Electronics",
        "quantity": 25,
        "image_url": "/static/images/product-placeholder.svg"
    },
    {
        "product_id": 2,
        "product_name": "Bluetooth Headphones",
        "price": 7500,
        "category_name": "Electronics",
        "quantity": 10,
        "image_url": "/static/images/product-placeholder.svg"
    },
    {
        "product_id": 3,
        "product_name": "Cotton Kurta",
        "price": 2900,
        "category_name": "Fashion",
        "quantity": 0,
        "image_url": "/static/images/product-placeholder.svg"
    },
    {
        "product_id": 4,
        "product_name": "Non-stick Frying Pan",
        "price": 2200,
        "category_name": "Home & Kitchen",
        "quantity": 18,
        "image_url": "/static/images/product-placeholder.svg"
    }
]


@app.route("/")
def index():
    return render_template(
        "index.html",
        categories=DUMMY_CATEGORIES,
        products=DUMMY_PRODUCTS
    )


@app.route("/products")
def products():
    category = request.args.get("category", "")
    search_query = request.args.get("q", "")

    filtered_products = DUMMY_PRODUCTS

    if category:
        filtered_products = [
            product for product in filtered_products
            if product["category_name"] == category
        ]

    if search_query:
        search_lower = search_query.lower()

        filtered_products = [
            product for product in filtered_products
            if search_lower in product["product_name"].lower()
        ]

    return render_template(
        "products.html",
        categories=DUMMY_CATEGORIES,
        products=filtered_products,
        selected_category=category,
        search_query=search_query
    )


@app.route("/products/<int:product_id>")
def product_details(product_id):
    product = next(
        (
            product for product in DUMMY_PRODUCTS
            if product["product_id"] == product_id
        ),
        None
    )

    if product is None:
        return "Product not found", 404

    return render_template(
        "product_details.html",
        product=product
    )


@app.route("/cart")
def cart():
    cart_items = [
        {
            **DUMMY_PRODUCTS[0],
            "quantity": 2
        },
        {
            **DUMMY_PRODUCTS[1],
            "quantity": 1
        }
    ]

    cart_total = sum(
        item["price"] * item["quantity"]
        for item in cart_items
    )

    return render_template(
        "cart.html",
        cart_items=cart_items,
        cart_total=cart_total
    )


@app.route("/checkout")
def checkout():
    cart_items = [
        {
            **DUMMY_PRODUCTS[0],
            "quantity": 2
        },
        {
            **DUMMY_PRODUCTS[1],
            "quantity": 1
        }
    ]

    cart_total = sum(
        item["price"] * item["quantity"]
        for item in cart_items
    )

    return render_template(
        "checkout.html",
        cart_items=cart_items,
        cart_total=cart_total
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        full_name = request.form.get("full_name")
        email = request.form.get("email")
        phone = request.form.get("phone")
        password = request.form.get("password")

        return f"""
        <div style="font-family: Arial; text-align: center; padding: 80px;">
            <h1>Registration Submitted</h1>
            <p>Name: {full_name}</p>
            <p>Email: {email}</p>
            <p>Phone: {phone}</p>
            <p>Backend registration will be connected later.</p>
            <a href="/login">Go to Login</a>
        </div>
        """

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    return render_template(
        "dashboard.html",
        customer_name="Noor",
        customer_email="customer@example.com",
        customer_phone="03XX-XXXXXXX"
    )


@app.route("/orders")
def orders():
    dummy_orders = [
        {
            "order_id": 1001,
            "order_date": "19 Dec 2026",
            "total": 15100,
            "status": "Delivered"
        },
        {
            "order_id": 1002,
            "order_date": "17 Dec 2026",
            "total": 7500,
            "status": "Processing"
        }
    ]

    return render_template(
        "orders.html",
        orders=dummy_orders
    )


@app.route("/reviews")
def reviews():
    dummy_reviews = [
        {
            "product_name": "Wireless Mouse",
            "rating": 5,
            "comment": "Excellent product and very smooth to use.",
            "review_date": "18 Dec 2026"
        },
        {
            "product_name": "Bluetooth Headphones",
            "rating": 4,
            "comment": "Good sound quality and comfortable.",
            "review_date": "16 Dec 2026"
        }
    ]

    return render_template(
        "reviews.html",
        reviews=dummy_reviews
    )


@app.route("/returns")
def returns():
    dummy_returns = [
        {
            "return_id": 501,
            "product_name": "Wireless Mouse",
            "reason": "Product not working properly",
            "return_date": "18 Dec 2026",
            "status": "Pending"
        },
        {
            "return_id": 502,
            "product_name": "Bluetooth Headphones",
            "reason": "Received different item",
            "return_date": "15 Dec 2026",
            "status": "Approved"
        }
    ]

    return render_template(
        "returns.html",
        returns=dummy_returns
    )


@app.route("/admin")
def admin_dashboard():
    stats = {
        "orders": 25,
        "products": 40,
        "customers": 18,
        "returns": 3
    }

    return render_template(
        "admin_dashboard.html",
        stats=stats
    )


@app.route("/admin/products")
def admin_products():
    return render_template(
        "admin_products.html",
        products=DUMMY_PRODUCTS
    )


@app.route("/admin/categories")
def admin_categories():
    categories = [
        {
            "category_id": 1,
            "category_name": "Electronics",
            "description": "Electronic devices and accessories",
            "product_count": 2
        },
        {
            "category_id": 2,
            "category_name": "Fashion",
            "description": "Clothing and fashion products",
            "product_count": 1
        },
        {
            "category_id": 3,
            "category_name": "Home & Kitchen",
            "description": "Home and kitchen essentials",
            "product_count": 1
        },
        {
            "category_id": 4,
            "category_name": "Books",
            "description": "Books and educational materials",
            "product_count": 0
        },
        {
            "category_id": 5,
            "category_name": "Sports",
            "description": "Sports and fitness products",
            "product_count": 0
        }
    ]

    return render_template(
        "admin_categories.html",
        categories=categories
    )


@app.route("/admin/suppliers")
def admin_suppliers():
    suppliers = [
        {
            "supplier_id": 1,
            "supplier_name": "Tech World",
            "phone": "0300-1234567",
            "email": "techworld@example.com",
            "city": "Lahore"
        },
        {
            "supplier_id": 2,
            "supplier_name": "Fashion Hub",
            "phone": "0311-7654321",
            "email": "fashionhub@example.com",
            "city": "Karachi"
        },
        {
            "supplier_id": 3,
            "supplier_name": "Home Essentials",
            "phone": "0322-4567890",
            "email": "homeessentials@example.com",
            "city": "Islamabad"
        }
    ]

    return render_template(
        "admin_suppliers.html",
        suppliers=suppliers
    )


@app.route("/admin/inventory")
def admin_inventory():
    return render_template(
        "admin_inventory.html",
        products=DUMMY_PRODUCTS
    )


@app.route("/admin/orders")
def admin_orders():
    orders = [
        {
            "order_id": 1001,
            "customer_name": "Noor Ahmed",
            "order_date": "19 Dec 2026",
            "total": 15100,
            "payment_method": "COD",
            "status": "Delivered"
        },
        {
            "order_id": 1002,
            "customer_name": "Ayesha Khan",
            "order_date": "18 Dec 2026",
            "total": 7500,
            "payment_method": "COD",
            "status": "Processing"
        },
        {
            "order_id": 1003,
            "customer_name": "Ali Raza",
            "order_date": "17 Dec 2026",
            "total": 2900,
            "payment_method": "COD",
            "status": "Cancelled"
        }
    ]

    return render_template(
        "admin_orders.html",
        orders=orders
    )


@app.route("/admin/customers")
def admin_customers():
    customers = [
        {
            "customer_id": 1,
            "customer_name": "Noor Ahmed",
            "email": "noor@example.com",
            "phone": "0300-1112233",
            "city": "Sahiwal",
            "status": "Active"
        },
        {
            "customer_id": 2,
            "customer_name": "Ayesha Khan",
            "email": "ayesha@example.com",
            "phone": "0311-2223344",
            "city": "Lahore",
            "status": "Active"
        },
        {
            "customer_id": 3,
            "customer_name": "Ali Raza",
            "email": "ali@example.com",
            "phone": "0322-3334455",
            "city": "Islamabad",
            "status": "Inactive"
        }
    ]

    return render_template(
        "admin_customers.html",
        customers=customers
    )


@app.route("/admin/returns")
def admin_returns():
    returns = [
        {
            "return_id": 501,
            "customer_name": "Noor Ahmed",
            "product_name": "Wireless Mouse",
            "reason": "Product not working properly",
            "return_date": "18 Dec 2026",
            "status": "Pending"
        },
        {
            "return_id": 502,
            "customer_name": "Ayesha Khan",
            "product_name": "Bluetooth Headphones",
            "reason": "Received different item",
            "return_date": "15 Dec 2026",
            "status": "Approved"
        },
        {
            "return_id": 503,
            "customer_name": "Ali Raza",
            "product_name": "Cotton Kurta",
            "reason": "Wrong size",
            "return_date": "14 Dec 2026",
            "status": "Rejected"
        }
    ]

    return render_template(
        "admin_returns.html",
        returns=returns
    )
@app.route("/place-order", methods=["POST"])
def place_order():
    full_name = request.form.get("full_name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    address = request.form.get("address")
    city = request.form.get("city")
    province = request.form.get("province")
    postal_code = request.form.get("postal_code")
    payment_method = request.form.get("payment_method")

    return f"""
    <div style="font-family: Arial; text-align: center; padding: 80px;">
        <h1>🎉 Order Placed Successfully!</h1>
        <p>Thank you, {full_name}.</p>
        <p>Your order has been received.</p>
        <p>Payment Method: {payment_method}</p>
        <p>Delivery City: {city}</p>
        <br>
        <a href="/">← Back to Home</a>
    </div>
    """

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        return f"""
        <div style="font-family: Arial; text-align: center; padding: 80px;">
            <h1>Login Form Submitted</h1>
            <p>Email: {email}</p>
            <p>Backend authentication will be connected later.</p>
            <a href="/">← Back to Home</a>
        </div>
        """

    return render_template("login.html")


if __name__ == "__main__":
    app.run(debug=True)