import pandas as pd
import numpy as np
from sklearn.neighbors import NearestNeighbors
from models import db, User, Product, Order, OrderItem
from werkzeug.security import generate_password_hash

# Global variable for the trained model and data
_knn_model = None
_product_user_matrix = None
_product_id_to_idx = {}
_idx_to_product_id = {}

def create_sample_orders():
    # Check if sample users exist to avoid duplicate data
    if User.query.first():
        return

    # Create sample users with password hashing fixed
    user1 = User(username='alice', email='alice@example.com')
    user1.password_hash = generate_password_hash('test123', method='pbkdf2:sha256')

    user2 = User(username='bob', email='bob@example.com')
    user2.password_hash = generate_password_hash('test123', method='pbkdf2:sha256')

    user3 = User(username='carol', email='carol@example.com')
    user3.password_hash = generate_password_hash('test123', method='pbkdf2:sha256')

    db.session.add_all([user1, user2, user3])
    db.session.commit()

    # Create sample products
    products = [
        Product(name='Smartphone', description='A smartphone with many features', price=699.99, category='Electronics', image_url='https://example.com/images/smartphone.jpg'),
        Product(name='Headphones', description='Noise-cancelling headphones', price=199.99, category='Electronics', image_url='https://example.com/images/headphones.jpg'),
        Product(name='Coffee Mug', description='Ceramic coffee mug', price=9.99, category='Home', image_url='https://example.com/images/mug.jpg'),
        Product(name='Laptop', description='Lightweight laptop', price=999.99, category='Electronics', image_url='https://example.com/images/laptop.jpg'),
        Product(name='Book', description='Bestselling novel', price=14.99, category='Books', image_url='https://example.com/images/book.jpg'),
    ]
    db.session.add_all(products)
    db.session.commit()

    # Create sample orders
    # Alice bought Smartphone and Headphones
    order1 = Order(user_id=user1.id, total_amount=899.98)
    db.session.add(order1)
    db.session.commit()

    oi1 = OrderItem(order_id=order1.id, product_id=products[0].id, quantity=1, price=products[0].price)
    oi2 = OrderItem(order_id=order1.id, product_id=products[1].id, quantity=1, price=products[1].price)
    db.session.add_all([oi1, oi2])
    db.session.commit()

    # Bob bought Laptop and Book
    order2 = Order(user_id=user2.id, total_amount=1014.98)
    db.session.add(order2)
    db.session.commit()

    oi3 = OrderItem(order_id=order2.id, product_id=products[3].id, quantity=1, price=products[3].price)
    oi4 = OrderItem(order_id=order2.id, product_id=products[4].id, quantity=1, price=products[4].price)
    db.session.add_all([oi3, oi4])
    db.session.commit()

    # Carol bought Coffee Mug and Headphones
    order3 = Order(user_id=user3.id, total_amount=209.98)
    db.session.add(order3)
    db.session.commit()

    oi5 = OrderItem(order_id=order3.id, product_id=products[2].id, quantity=1, price=products[2].price)
    oi6 = OrderItem(order_id=order3.id, product_id=products[1].id, quantity=1, price=products[1].price)
    db.session.add_all([oi5, oi6])
    db.session.commit()


def train_collaborative_filtering():
    global _knn_model, _product_user_matrix, _product_id_to_idx, _idx_to_product_id

    # Query order items and prepare data frame
    order_items = OrderItem.query.all()
    data = []

    for oi in order_items:
        data.append({
            'user_id': oi.order.user_id,
            'product_id': oi.product_id,
            'quantity': oi.quantity
        })

    if not data:
        _knn_model = None
        return

    df = pd.DataFrame(data)

    # Create pivot table: rows=product_id, columns=user_id, values=quantity
    pivot = df.pivot_table(index='product_id', columns='user_id', values='quantity', fill_value=0)

    _product_user_matrix = pivot.values
    _product_id_to_idx = {pid: idx for idx, pid in enumerate(pivot.index)}
    _idx_to_product_id = {idx: pid for pid, idx in _product_id_to_idx.items()}

    # Use cosine similarity by default in NearestNeighbors
    model = NearestNeighbors(metric='cosine', algorithm='brute')
    model.fit(_product_user_matrix)

    _knn_model = model


def get_recommendations(product_id, n=5):
    if _knn_model is None or _product_user_matrix is None:
        return []

    if product_id not in _product_id_to_idx:
        return []

    product_idx = _product_id_to_idx[product_id]
    product_vector = _product_user_matrix[product_idx].reshape(1, -1)

    distances, indices = _knn_model.kneighbors(product_vector, n_neighbors=n+1)

    recommendations = []
    for idx in indices[0]:
        if idx == product_idx:
            continue
        pid = _idx_to_product_id[idx]
        product = Product.query.get(pid)
        if product:
            recommendations.append(product)
        if len(recommendations) >= n:
            break

    return recommendations


def get_popular_products(n=10):
    # Popular products by total quantity sold
    order_items = OrderItem.query.all()

    product_sales = {}
    for oi in order_items:
        product_sales[oi.product_id] = product_sales.get(oi.product_id, 0) + oi.quantity

    sorted_products = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)[:n]

    products = []
    for pid, _ in sorted_products:
        product = Product.query.get(pid)
        if product:
            products.append(product)

    return products


def generate_user_recommendations(user_id, n=5):
    # Recommend products based on user's purchase history and collaborative filtering
    orders = Order.query.filter_by(user_id=user_id).all()
    if not orders:
        # If user has no orders, fallback to popular products
        return get_popular_products(n)

    purchased_product_ids = set()
    for order in orders:
        for item in order.items:
            purchased_product_ids.add(item.product_id)

    scores = {}

    for pid in purchased_product_ids:
        recs = get_recommendations(pid, n=10)
        for rec in recs:
            if rec.id not in purchased_product_ids:
                scores[rec.id] = scores.get(rec.id, 0) + 1

    # Sort by score descending
    recommended_ids = sorted(scores, key=scores.get, reverse=True)[:n]

    recommendations = []
    for rid in recommended_ids:
        product = Product.query.get(rid)
        if product:
            recommendations.append(product)

    return recommendations
