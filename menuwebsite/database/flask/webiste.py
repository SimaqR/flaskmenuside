import os
import sqlite3
from datetime import datetime

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from websitedb import connect_to_database

try:
    import mariadb
except ImportError:
    mariadb = None

website_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
app = Flask(
    __name__,
    template_folder=os.path.join(website_dir, 'templates'),
    static_folder=os.path.abspath(os.path.join(website_dir, '..', 'static')),
)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or os.urandom(32)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

PRODUCTS = [
    {"id": 1, "name": "Fresh Bread", "description": "Baked daily with a crisp crust.", "price": 32.0, "icon": "bread"},
    {"id": 2, "name": "Red Apples", "description": "Sweet and crisp Norwegian apples.", "price": 24.5, "icon": "apple"},
    {"id": 3, "name": "Organic Milk", "description": "Fresh 1-litre carton of organic milk.", "price": 29.0, "icon": "milk"},
    {"id": 4, "name": "Norwegian Cheese", "description": "A classic savoury cheese, 250 g.", "price": 49.0, "icon": "cheese"},
    {"id": 5, "name": "Free-range Eggs", "description": "A box of twelve fresh free-range eggs.", "price": 44.0, "icon": "eggs"},
    {"id": 6, "name": "Coffee", "description": "Rich medium-roast filter coffee, 500 g.", "price": 89.0, "icon": "coffee"},
]


def database_errors():
    errors = [sqlite3.Error, RuntimeError]
    if mariadb is not None:
        errors.extend([mariadb.Error, mariadb.IntegrityError])
    return tuple(errors)


def _show_database_error():
    app.logger.exception("Account database operation failed")
    return "Accounts are temporarily unavailable. Please try again later."


def execute(cursor, statement, parameters=()):
    if os.environ.get("DB_ENGINE", "sqlite").lower() == "mariadb":
        statement = statement.replace("?", "%s")
    cursor.execute(statement, parameters)


def get_cart():
    raw_cart = session.get("cart", {})
    cart = {}
    for product_id, quantity in raw_cart.items():
        product_id = int(product_id)
        if any(product["id"] == product_id for product in PRODUCTS):
            cart[str(product_id)] = max(1, min(int(quantity), 99))
    return cart


def cart_items():
    cart = get_cart()
    items = []
    total = 0.0
    for product in PRODUCTS:
        quantity = cart.get(str(product["id"]), 0)
        if quantity:
            item = dict(product)
            item["quantity"] = quantity
            item["subtotal"] = product["price"] * quantity
            items.append(item)
            total += item["subtotal"]
    return items, total


@app.context_processor
def shopping_context():
    cart = get_cart()
    return {
        "cart_count": sum(cart.values()),
        "current_year": datetime.now().year,
    }


@app.route('/')
def home():
    return render_template('website.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            return render_template(
                'login.html',
                error='Enter both your username and password.',
            ), 400

        try:
            conn = connect_to_database()
            try:
                cursor = conn.cursor()
                try:
                    execute(
                        cursor,
                        "SELECT id, username, password FROM users WHERE username = ?",
                        (username,),
                    )
                    user = cursor.fetchone()
                finally:
                    cursor.close()
            finally:
                conn.close()
        except database_errors():
            return render_template('login.html', error=_show_database_error()), 503

        if user and check_password_hash(user[2], password):
            session.clear()
            session['username'] = user[1]
            return redirect(url_for('dashboard'))

        return render_template('login.html', error='Invalid username or password.'), 401

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not username or not email or not password:
            return render_template('register.html', error='All fields are required.'), 400
        if len(username) > 100:
            return render_template(
                'register.html',
                error='Username must be 100 characters or fewer.',
            ), 400
        if len(password) < 8:
            return render_template(
                'register.html',
                error='Password must be at least 8 characters.',
            ), 400
        if '@' not in email or len(email) > 255:
            return render_template(
                'register.html',
                error='Enter a valid email address.',
            ), 400

        try:
            conn = connect_to_database()
            try:
                cursor = conn.cursor()
                try:
                    execute(
                        cursor,
                        "SELECT id FROM users WHERE username = ? OR email = ?",
                        (username, email),
                    )
                    if cursor.fetchone():
                        return render_template(
                            'register.html',
                            error='That username or email is already registered.',
                        ), 409

                    execute(
                        cursor,
                        "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                        (username, email, generate_password_hash(password)),
                    )
                    conn.commit()
                finally:
                    cursor.close()
            finally:
                conn.close()
        except (sqlite3.IntegrityError,) + (
            (mariadb.IntegrityError,) if mariadb is not None else ()
        ):
            return render_template(
                'register.html',
                error='That username or email is already registered.',
            ), 409
        except database_errors():
            return render_template('register.html', error=_show_database_error()), 503

        flash('Account created. Please log in.')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/menu')
def menu():
    return render_template('menu.html', products=PRODUCTS)


@app.route('/cart')
def cart():
    items, total = cart_items()
    return render_template('cart.html', items=items, total=total)


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = next((item for item in PRODUCTS if item["id"] == product_id), None)
    if product is None:
        flash("That product could not be found.", "error")
        return redirect(url_for('menu'))

    cart = get_cart()
    key = str(product_id)
    cart[key] = min(cart.get(key, 0) + 1, 99)
    session["cart"] = cart
    flash(f"{product['name']} added to your cart.")
    return redirect(url_for('cart'))


@app.route('/cart/update/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    cart = get_cart()
    key = str(product_id)
    try:
        quantity = int(request.form.get("quantity", 1))
    except ValueError:
        quantity = 1
    if key in cart:
        if quantity <= 0:
            cart.pop(key)
        else:
            cart[key] = min(quantity, 99)
    session["cart"] = cart
    return redirect(url_for('cart'))


@app.route('/cart/remove/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    cart = get_cart()
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['POST'])
def checkout():
    if 'username' not in session:
        flash("Please log in before checking out.", "error")
        return redirect(url_for('login'))

    items, total = cart_items()
    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for('cart'))

    session["cart"] = {}
    flash(f"Order placed successfully. Total: {total:.2f} kr.")
    return redirect(url_for('dashboard'))


@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    items, total = cart_items()
    return render_template(
        'dashboard.html',
        username=session['username'],
        cart_items=items,
        cart_total=total,
    )


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        message = request.form.get('message', '').strip()
        if not name or not email or not message:
            flash("Please complete every field.", "error")
            return render_template('contact.html'), 400
        flash("Thanks! Your message has been received.")
        return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.errorhandler(404)
def page_not_found(_error):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
    