import math
import os
import sqlite3

from flask import Flask, abort, g, redirect, render_template, request, url_for

app = Flask(__name__)
# Keep the database file next to app.py
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shop.db")


def get_db():
    """Open one database connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # lets us write product["name"]
    return g.db


@app.teardown_appcontext
def close_db(error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the table the first time the app runs."""
    with app.app_context():
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT    NOT NULL,
                price    REAL    NOT NULL,
                quantity INTEGER NOT NULL
            )
        """)
        db.commit()


def get_product(product_id):
    product = get_db().execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        abort(404)
    return product


def read_form():
    """Check the form data. Returns (values, error)."""
    name = request.form.get("name", "").strip()
    if not name:
        return None, "Name is required."
    try:
        price = float(request.form.get("price", ""))
        quantity = int(request.form.get("quantity", ""))
    except ValueError:
        return None, "Price must be a number and quantity a whole number."
    if not math.isfinite(price) or price < 0 or not 0 <= quantity <= 1_000_000:
        return None, "Price or quantity is out of range."
    return (name, price, quantity), None


# READ
@app.route("/")
def index():
    products = get_db().execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    return render_template("index.html", products=products)


# CREATE
@app.route("/add", methods=["GET", "POST"])
def add():
    error = None
    if request.method == "POST":
        values, error = read_form()
        if error is None:
            db = get_db()
            db.execute(
                "INSERT INTO products (name, price, quantity) VALUES (?, ?, ?)", values
            )
            db.commit()
            return redirect(url_for("index"))
    return render_template("form.html", title="Add Product", product=request.form, error=error)


# UPDATE
@app.route("/edit/<int:product_id>", methods=["GET", "POST"])
def edit(product_id):
    product = get_product(product_id)
    error = None
    if request.method == "POST":
        values, error = read_form()
        if error is None:
            db = get_db()
            db.execute(
                "UPDATE products SET name = ?, price = ?, quantity = ? WHERE id = ?",
                (*values, product_id),
            )
            db.commit()
            return redirect(url_for("index"))
        product = request.form  # keep what the user typed
    return render_template("form.html", title="Edit Product", product=product, error=error)


# DELETE
@app.route("/delete/<int:product_id>", methods=["POST"])
def delete(product_id):
    get_product(product_id)
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    return redirect(url_for("index"))


init_db()

if __name__ == "__main__":
    app.run(debug=False)
