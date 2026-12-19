# Sirf frontend testing ke liye chhota Flask app.
# Baad mein backend/app.py (Member 1) is ki jagah le lega.
from flask import Flask, render_template

app = Flask(__name__, template_folder="templates", static_folder="static")

# Temporary dummy data (Day 3 par Oracle ke data se replace hoga)
DUMMY_CATEGORIES = ["Electronics", "Fashion", "Home & Kitchen", "Books", "Sports"]
DUMMY_PRODUCTS = [
    {"product_id": 1, "product_name": "Wireless Mouse", "price": 3800, "category_name": "Electronics", "quantity": 25, "image_url": "/static/images/product-placeholder.svg"},
    {"product_id": 2, "product_name": "Bluetooth Headphones", "price": 7500, "category_name": "Electronics", "quantity": 10, "image_url": "/static/images/product-placeholder.svg"},
    {"product_id": 3, "product_name": "Cotton Kurta", "price": 2900, "category_name": "Fashion", "quantity": 0, "image_url": "/static/images/product-placeholder.svg"},
    {"product_id": 4, "product_name": "Non-stick Frying Pan", "price": 2200, "category_name": "Home & Kitchen", "quantity": 18, "image_url": "/static/images/product-placeholder.svg"},
]

@app.route("/")
def index():
    return render_template("index.html", categories=DUMMY_CATEGORIES, products=DUMMY_PRODUCTS)

if __name__ == "__main__":
    app.run(debug=True)
