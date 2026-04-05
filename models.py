from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    orders = db.relationship('Order', back_populates='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(64))
    image_url = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Product {self.name} (${self.price:.2f})>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', back_populates='orders')
    items = db.relationship('OrderItem', back_populates='order', lazy=True)

    def __repr__(self):
        return f'<Order {self.id} User {self.user_id} Total ${self.total_amount:.2f}>'

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)

    order = db.relationship('Order', back_populates='items')
    product = db.relationship('Product')

    def __repr__(self):
        return f'<OrderItem Order {self.order_id} Product {self.product_id} Qty {self.quantity}>'

# Sample data creation function
def create_sample_data():
    # Check if any users/products exist
    if User.query.first() or Product.query.first():
        return  # Already have data

    # Create sample users
    user1 = User(username='alice', email='alice@example.com')
    user1.set_password('password123')

    user2 = User(username='bob', email='bob@example.com')
    user2.set_password('password123')

    # Sample products
    product1 = Product(
        name='Smartphone',
        description='A smartphone with many features',
        price=699.99,
        category='Electronics',
        image_url='https://example.com/images/smartphone.jpg'
    )
    product2 = Product(
        name='Headphones',
        description='Noise-cancelling headphones',
        price=199.99,
        category='Electronics',
        image_url='https://example.com/images/headphones.jpg'
    )
    product3 = Product(
        name='Coffee Mug',
        description='Ceramic coffee mug',
        price=9.99,
        category='Home',
        image_url='https://example.com/images/mug.jpg'
    )

    db.session.add_all([user1, user2, product1, product2, product3])
    db.session.commit()

