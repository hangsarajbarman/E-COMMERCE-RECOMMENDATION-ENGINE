from flask import Flask, render_template, redirect, url_for, request, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Product, Order, OrderItem
from recommendations import create_sample_orders, train_collaborative_filtering, get_recommendations, generate_user_recommendations
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Initialize DB
db.init_app(app)

# Secret key for session
app.secret_key = app.config['SECRET_KEY']

# ---------------------------------
# Helper functions
# ---------------------------------

def is_logged_in():
    return 'user_id' in session

def current_user():
    if not is_logged_in():
        return None
    return User.query.get(session['user_id'])

def init_cart():
    if 'cart' not in session:
        session['cart'] = {}

def cart_total():
    total = 0
    cart = session.get('cart', {})
    for pid, qty in cart.items():
        product = Product.query.get(pid)
        if product:
            total += product.price * qty
    return total

# ---------------------------------
# Routes
# ---------------------------------

@app.route('/')
def home():
    try:
        products = Product.query.all()

        # Personalized recommendations if logged in
        if is_logged_in():
            user = current_user()
            recommendations = generate_user_recommendations(user.id, n=5)
        else:
            # Popular products as fallback
            recommendations = Product.query.limit(5).all()

        return render_template('home.html', products=products, recommendations=recommendations)

    except Exception as e:
        flash(f"Error loading home page: {e}", "danger")
        return render_template('home.html', products=[], recommendations=[])

@app.route('/register', methods=['GET', 'POST'])
def register():
    if is_logged_in():
        return redirect(url_for('home'))

    if request.method == 'POST':
        username = request.form.get('username').strip()
        email = request.form.get('email').strip()
        password = request.form.get('password')
        confirm = request.form.get('confirm')

        if not username or not email or not password or not confirm:
            flash("All fields are required.", "warning")
            return render_template('register.html')

        if password != confirm:
            flash("Passwords do not match.", "warning")
            return render_template('register.html')

        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing_user:
            flash("Username or email already taken.", "danger")
            return render_template('register.html')

        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('home'))

    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            flash("Logged in successfully.", "success")
            return redirect(url_for('home'))
        else:
            flash("Invalid username or password.", "danger")

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('cart', None)
    flash("Logged out.", "info")
    return redirect(url_for('home'))

@app.route('/product/<int:id>')
def product_detail(id):
    product = Product.query.get_or_404(id)

    try:
        also_bought = get_recommendations(id, n=5)
    except Exception as e:
        flash(f"Error loading recommendations: {e}", "warning")
        also_bought = []

    return render_template('product.html', product=product, recommendations=also_bought)

@app.route('/cart')
def cart():
    init_cart()
    cart = session.get('cart', {})
    products_in_cart = []

    for pid_str, qty in cart.items():
        product = Product.query.get(int(pid_str))
        if product:
            products_in_cart.append({
                'product': product,
                'quantity': qty,
                'subtotal': product.price * qty
            })

    total = sum(item['subtotal'] for item in products_in_cart)

    return render_template('cart.html', cart_items=products_in_cart, total=total)

@app.route('/add_to_cart/<int:product_id>', methods=['POST', 'GET'])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    init_cart()
    cart = session['cart']

    pid_str = str(product_id)
    cart[pid_str] = cart.get(pid_str, 0) + 1
    session['cart'] = cart
    flash(f"Added {product.name} to cart.", "success")
    return redirect(request.referrer or url_for('home'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    init_cart()
    cart = session.get('cart', {})
    pid_str = str(product_id)
    if pid_str in cart:
        del cart[pid_str]
        session['cart'] = cart
        flash('Removed from cart.', 'info')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if not is_logged_in():
        flash("Please log in to checkout.", "warning")
        return redirect(url_for('login'))

    init_cart()
    cart = session.get('cart', {})

    if not cart:
        flash("Your cart is empty.", "info")
        return redirect(url_for('home'))

    user = current_user()
    products_in_cart = []
    total_amount = 0

    for pid_str, qty in cart.items():
        product = Product.query.get(int(pid_str))
        if product:
            products_in_cart.append((product, qty))
            total_amount += product.price * qty

    if request.method == 'POST':
        try:
            # Create order
            order = Order(user_id=user.id, total_amount=total_amount)
            db.session.add(order)
            db.session.commit()

            # Add items
            for product, qty in products_in_cart:
                order_item = OrderItem(order_id=order.id, product_id=product.id, quantity=qty, price=product.price)
                db.session.add(order_item)

            db.session.commit()

            # Clear cart
            session['cart'] = {}

            flash("Order placed successfully!", "success")
            return redirect(url_for('home'))

        except Exception as e:
            db.session.rollback()
            flash(f"Error processing order: {e}", "danger")

    return render_template('checkout.html', cart_items=products_in_cart, total=total_amount)


# ---------------------------------
# Flask 2.3+ compatible startup logic
# ---------------------------------

@app.before_request
def before_first_request():
    if not hasattr(app, 'has_run_startup'):
        db.create_all()

        # Create sample data if no products exist
        if Product.query.first() is None:
            create_sample_orders()
            flash("Sample data created. Welcome!", "info")

        # Train recommendation model
        try:
            train_collaborative_filtering()
        except Exception as e:
            print(f"Error training recommendation model: {e}")

        app.has_run_startup = True


# ---------------------------------
# Run Server
# ---------------------------------

if __name__ == '__main__':
    app.run(debug=True)
