import json
import os
import hashlib
from datetime import datetime, timezone, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kit-pos-secret-key-change-in-production")
app.permanent_session_lifetime = timedelta(hours=8)
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

DATA_FOLDER = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(DATA_FOLDER, "products.json")
SALES_FILE = os.path.join(DATA_FOLDER, "sales.json")
USERS_FILE = os.path.join(DATA_FOLDER, "users.json")

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def sha256_hex(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def product_image_url(product):
    """Return the image URL for a product, falling back to placeholder if file doesn't exist."""
    if product.get("image"):
        img_path = os.path.join(app.config["UPLOAD_FOLDER"], product["image"])
        if os.path.exists(img_path):
            return url_for("uploaded_file", filename=product["image"])
    first = product.get("name", "P")[0]
    return f"https://placehold.co/480x360/1e293b/64748b?text={first}"


def load_users():
    if not os.path.exists(USERS_FILE):
        admin = {"username": "admin", "password": sha256_hex("admin"), "role": "admin", "created": datetime.now(timezone.utc).isoformat()}
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump([admin], f, indent=4)
        return {admin["username"]: admin}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {u["username"]: u for u in data}


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(users.values()), f, indent=4)


def load_products():
    if not os.path.exists(PRODUCTS_FILE):
        return {}
    with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    products = {}
    for item in data:
        item.setdefault("image", "placeholder.ppm")
        item.setdefault("description", "")
        item.setdefault("restock_threshold", 5)
        products[item["product_id"]] = item
    return products


def save_products(products):
    with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(products.values()), f, indent=4)


def load_sales():
    if not os.path.exists(SALES_FILE):
        return []
    with open(SALES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_sales(sales):
    with open(SALES_FILE, "w", encoding="utf-8") as f:
        json.dump(sales, f, indent=4)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            flash("Please login first", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            flash("Please login first", "warning")
            return redirect(url_for("login"))
        users = load_users()
        user = users.get(session["username"])
        if not user or user.get("role") != "admin":
            flash("Admin access required", "error")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def index():
    products = load_products()
    q = request.args.get("q", "").strip().lower()
    cat = request.args.get("cat", "All")
    categories = sorted({p["category"] for p in products.values()})
    filtered = [
        p for p in products.values()
        if (not q or q in p["name"].lower() or q in p["category"].lower() or q in p["description"].lower())
        and (cat == "All" or p["category"] == cat)
    ]
    return render_template("index.html", products=filtered, categories=categories, selected_cat=cat, q=q, product_image_url=product_image_url)


@app.route("/login", methods=["GET", "POST"])
def login():
    if "username" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        if not username or not password:
            flash("Please enter username and password", "error")
            return render_template("login.html")
        users = load_users()
        user = users.get(username)
        if user and user["password"] == sha256_hex(password):
            session.permanent = True
            session["username"] = username
            session["role"] = user["role"]
            flash(f"Welcome back, {username}!", "success")
            next_url = request.args.get("next")
            return redirect(next_url or url_for("index"))
        flash("Invalid username or password", "error")
    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if "username" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        confirm = request.form.get("confirm_password", "").strip()
        if not username or not password:
            flash("Username and password are required", "error")
            return render_template("register.html")
        if len(username) < 3:
            flash("Username must be at least 3 characters", "error")
            return render_template("register.html")
        if len(password) < 4:
            flash("Password must be at least 4 characters", "error")
            return render_template("register.html")
        if password != confirm:
            flash("Passwords do not match", "error")
            return render_template("register.html")
        users = load_users()
        if username in users:
            flash("Username already exists", "error")
            return render_template("register.html")
        users[username] = {
            "username": username,
            "password": sha256_hex(password),
            "role": "user",
            "created": datetime.now(timezone.utc).isoformat()
        }
        save_users(users)
        flash("Account created successfully! You can now login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out", "info")
    return redirect(url_for("login"))


@app.route("/profile")
@login_required
def profile():
    users = load_users()
    user = users.get(session["username"])
    if not user:
        flash("User not found", "error")
        return redirect(url_for("index"))
    sales = load_sales()
    order_count = len([s for s in sales if s.get("user") == session["username"]])
    total_spent = sum(s["total"] for s in sales if s.get("user") == session["username"])
    return render_template("profile.html", user=user, order_count=order_count, total_spent=total_spent)


@app.route("/product/<product_id>")
def product_detail(product_id):
    products = load_products()
    p = products.get(product_id)
    if not p:
        flash("Product not found", "error")
        return redirect(url_for("index"))
    return render_template("product_detail.html", product=p, product_image_url=product_image_url)


@app.route("/cart/add/<product_id>", methods=["POST"])
@login_required
def cart_add(product_id):
    products = load_products()
    p = products.get(product_id)
    if not p:
        flash("Product not found", "error")
        return redirect(url_for("index"))
    quantity = int(request.form.get("quantity", 1))
    if quantity < 1:
        flash("Invalid quantity", "error")
        return redirect(request.referrer or url_for("index"))
    if quantity > p["quantity"]:
        flash(f"Only {p['quantity']} available", "error")
        return redirect(request.referrer or url_for("index"))
    cart = session.get("cart", [])
    for item in cart:
        if item["id"] == product_id:
            item["quantity"] += quantity
            item["subtotal"] = item["quantity"] * item["price"]
            break
    else:
        cart.append({"id": p["product_id"], "name": p["name"], "price": p["price"], "quantity": quantity, "subtotal": quantity * p["price"]})
    p["quantity"] -= quantity
    save_products(products)
    session["cart"] = cart
    session.modified = True
    flash(f"Added {quantity}x {p['name']} to cart", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart/update/<product_id>", methods=["POST"])
@login_required
def cart_update(product_id):
    new_qty = int(request.form.get("quantity", 1))
    if new_qty < 1:
        flash("Quantity must be at least 1", "error")
        return redirect(url_for("cart"))
    products = load_products()
    cart = session.get("cart", [])
    for item in cart:
        if item["id"] == product_id:
            p = products.get(product_id)
            if p:
                diff = new_qty - item["quantity"]
                if diff > 0 and diff > p["quantity"]:
                    flash(f"Only {p['quantity']} more available", "error")
                    return redirect(url_for("cart"))
                p["quantity"] -= diff
                save_products(products)
            item["quantity"] = new_qty
            item["subtotal"] = new_qty * item["price"]
            break
    session["cart"] = cart
    session.modified = True
    return redirect(url_for("cart"))


@app.route("/cart/remove/<product_id>", methods=["POST"])
@login_required
def cart_remove(product_id):
    products = load_products()
    cart = session.get("cart", [])
    kept = []
    for item in cart:
        if item["id"] == product_id:
            p = products.get(product_id)
            if p:
                p["quantity"] += item["quantity"]
                save_products(products)
        else:
            kept.append(item)
    session["cart"] = kept
    session.modified = True
    flash("Item removed from cart", "info")
    return redirect(url_for("cart"))


@app.route("/cart")
@login_required
def cart():
    cart = session.get("cart", [])
    total = sum(item["subtotal"] for item in cart)
    return render_template("cart.html", cart=cart, total=total)


@app.route("/checkout")
@login_required
def checkout():
    cart = session.get("cart", [])
    if not cart:
        flash("Your cart is empty", "warning")
        return redirect(url_for("index"))
    total = sum(item["subtotal"] for item in cart)
    return render_template("checkout.html", cart=cart, total=total)


@app.route("/checkout/complete", methods=["POST"])
@login_required
def checkout_complete():
    cart = session.get("cart", [])
    if not cart:
        flash("Your cart is empty", "warning")
        return redirect(url_for("index"))
    total = sum(item["subtotal"] for item in cart)
    method = request.form.get("payment_method", "Cash")
    if method not in ("Cash", "Card", "Mobile"):
        method = "Cash"
    receipt = {
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "time": datetime.now(timezone.utc).strftime("%H:%M:%S"),
        "user": session["username"],
        "method": method,
        "items": list(cart),
        "total": total,
    }
    sales = load_sales()
    sales.append(receipt)
    save_sales(sales)
    session.pop("cart", None)
    session.modified = True
    flash("Payment complete! Thank you for your purchase.", "success")
    return redirect(url_for("orders"))


@app.route("/orders")
@login_required
def orders():
    sales = load_sales()
    users = load_users()
    user = users.get(session["username"])
    if user and user.get("role") == "admin":
        user_orders = list(reversed(sales))
    else:
        user_orders = [s for s in reversed(sales) if s.get("user") == session["username"]]
    return render_template("orders.html", orders=user_orders)


@app.route("/admin")
@admin_required
def admin_panel():
    products = load_products()
    sales = load_sales()
    total_revenue = sum(s["total"] for s in sales)
    total_orders = len(sales)
    low_stock = [p for p in products.values() if p["quantity"] <= p.get("restock_threshold", 5)]
    return render_template("admin.html", products=products.values(), total_revenue=total_revenue, total_orders=total_orders, low_stock=low_stock)


@app.route("/admin/product/add", methods=["GET", "POST"])
@admin_required
def admin_add_product():
    if request.method == "POST":
        pid = request.form.get("product_id", "").strip()
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        price_str = request.form.get("price", "0").strip()
        qty_str = request.form.get("quantity", "0").strip()
        desc = request.form.get("description", "").strip()
        if not pid or not name or not category:
            flash("Product ID, name, and category are required", "error")
            return render_template("admin_edit_product.html", product=None)
        try:
            price = float(price_str)
            quantity = int(qty_str)
        except ValueError:
            flash("Price must be a number and quantity must be an integer", "error")
            return render_template("admin_edit_product.html", product=None)
        products = load_products()
        if pid in products:
            flash("Product ID already exists", "error")
            return render_template("admin_edit_product.html", product=None)
        image_file = "placeholder.ppm"
        if "image_file" in request.files:
            file = request.files["image_file"]
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                image_file = filename
        products[pid] = {
            "product_id": pid,
            "name": name,
            "category": category,
            "price": price,
            "quantity": quantity,
            "image": image_file,
            "description": desc,
            "restock_threshold": 5,
        }
        save_products(products)
        flash(f"Product '{name}' added successfully", "success")
        return redirect(url_for("admin_panel"))
    return render_template("admin_edit_product.html", product=None)


@app.route("/admin/product/edit/<product_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_product(product_id):
    products = load_products()
    p = products.get(product_id)
    if not p:
        flash("Product not found", "error")
        return redirect(url_for("admin_panel"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "").strip()
        price_str = request.form.get("price", "0").strip()
        qty_str = request.form.get("quantity", "0").strip()
        desc = request.form.get("description", "").strip()
        if not name or not category:
            flash("Name and category are required", "error")
            return render_template("admin_edit_product.html", product=p)
        try:
            price = float(price_str)
            quantity = int(qty_str)
        except ValueError:
            flash("Price must be a number and quantity must be an integer", "error")
            return render_template("admin_edit_product.html", product=p)
        image_file = p["image"]
        if "image_file" in request.files:
            file = request.files["image_file"]
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
                image_file = filename
        p["name"] = name
        p["category"] = category
        p["price"] = price
        p["quantity"] = quantity
        p["image"] = image_file
        p["description"] = desc
        save_products(products)
        flash(f"Product '{name}' updated", "success")
        return redirect(url_for("admin_panel"))
    return render_template("admin_edit_product.html", product=p)


@app.route("/admin/product/delete/<product_id>", methods=["POST"])
@admin_required
def admin_delete_product(product_id):
    products = load_products()
    if product_id in products:
        name = products[product_id]["name"]
        del products[product_id]
        save_products(products)
        flash(f"Product '{name}' deleted", "success")
    return redirect(url_for("admin_panel"))


@app.route("/static/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


@app.context_processor
def inject_globals():
    return {"now": datetime.now(timezone.utc), "product_image_url": product_image_url}


@app.errorhandler(404)
def not_found(e):
    return render_template("base.html"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("base.html"), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
