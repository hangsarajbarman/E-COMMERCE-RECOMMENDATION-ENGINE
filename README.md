# 🛒 E-Commerce Recommendation Engine

A full-stack **Flask** web application that combines a lightweight storefront with **collaborative filtering** recommendations. Users browse products, manage a session cart, complete checkout, and see personalized suggestions driven by purchase history and item–item similarity.

---

## ✨ Highlights

| | |
|---|---|
| 🎯 **Personalized home** | Logged-in users see recommendations aggregated from items similar to what they bought |
| 🔗 **“Customers also bought”** | Product pages surface nearest neighbors in user–product space (cosine + *k*-NN) |
| 🛍️ **End-to-end flow** | Register → login → catalog → cart → checkout with orders persisted in SQLite |
| 🧠 **ML pipeline** | Pandas pivot → scikit-learn `NearestNeighbors` trained on startup from real order data |
| 🚀 **Zero manual DB setup** | Tables and demo data are created on first request |

---

## 📋 Complete feature catalogue

Every implemented feature below matches `app.py`, `recommendations.py`, and the `templates/` UI.

### 🖥️ Frontend & UX

| Feature | Detail |
|--------|--------|
| **Bootstrap 5** | Responsive layout, navbar, cards, forms (CDN) |
| **Flash messages** | Success / warning / danger / info alerts across flows |
| **Navbar** | Home brand, Login / Register **ya** Logout, **Cart** with badge (distinct product count) |
| **Product cards** | Image, name, short description, price, link to detail |

### 🔐 Authentication & account

| Feature | Detail |
|--------|--------|
| **Register** | Username, email, password + confirm; trims input; duplicate username/email blocked |
| **Login** | Session me `user_id`; wrong credentials par error flash |
| **Logout** | Session clear + **cart session bhi clear** |
| **Protected routes** | Checkout sirf logged-in users ke liye; warn + redirect to login |

### 🛍️ Catalog & shopping

| Feature | Detail |
|--------|--------|
| **Home — catalog** | Saare products grid me (`Featured Products`) |
| **Home — recommendations** | **Logged in:** `generate_user_recommendations` (purchase history + CF). **Guest:** first **5 products** from the catalog (`limit(5)`) — not the popularity algorithm |
| **Product detail** | Image, description, price, **Add to Cart** (the quantity input is shown in the UI; the backend still adds **+1** unit per request) |
| **Cart** | Session-based: line items, price × qty, grand total; **Remove** line (`/remove_from_cart/<id>`) |
| **Checkout** | Order summary; **shipping address** + **payment method** required in the browser; **only** `Order`, `OrderItem`, and totals are persisted — address/payment are not stored in the schema yet |

### 🧠 Recommendations (ML)

| Feature | Detail |
|--------|--------|
| **Train on startup** | `before_first_request`: `train_collaborative_filtering()` — order history se product×user matrix |
| **Item–item** | Product page: **Users also bought** — `get_recommendations(product_id)` (cosine *k*-NN) |
| **User-level** | Home (logged in): har purchased product ke neighbors ko vote; top-*n* ranked |
| **Cold start (no orders)** | `get_popular_products` — total quantity sold ke basis par |
| **Errors** | Home/product par recommendation fail hone par graceful fallback / empty + flash where applicable |

### 💾 Data model (SQLite)

| Entity | Role |
|--------|------|
| **User** | Credentials (hashed), email, timestamps |
| **Product** | Name, description, price, category, image URL |
| **Order** | `user_id`, `total_amount`, dates |
| **OrderItem** | `order_id`, `product_id`, `quantity`, snapshot `price` |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph client [Browser]
        UI[Templates / Jinja2]
    end
    subgraph app [Flask App]
        Routes[app.py routes]
        Rec[recommendations.py]
    end
    subgraph data [Data layer]
        SQL[(SQLite ecommerce.db)]
        Models[SQLAlchemy models]
    end
    UI --> Routes
    Routes --> Models
    Routes --> Rec
    Rec --> Models
    Models --> SQL
```

**Recommendation flow (simplified):**

1. **Order history** → rows of `(user_id, product_id, quantity)` from `OrderItem`.
2. **Matrix** → pivot: products × users, quantities as values (sparse purchase patterns).
3. **Model** → `NearestNeighbors(metric='cosine')` fits product vectors; similar products share buyer overlap.
4. **Product page** → `get_recommendations(product_id)` returns neighbors (excluding self).
5. **Home (logged in)** → `generate_user_recommendations(user_id)` scores neighbor products from everything the user has purchased, ranks by votes, caps at *n*; if the user has no orders, **popular products** by quantity sold are used.

---

## 🧰 Tech Stack

| Layer | Technology |
|--------|------------|
| **Web framework** | [Flask](https://flask.palletsprojects.com/) 3.x |
| **ORM / DB** | [Flask-SQLAlchemy](https://flask-sqlalchemy.palletsprojects.com/) · SQLite (`ecommerce.db`) |
| **Security** | Werkzeug password hashing (`pbkdf2:sha256`) · session-based auth |
| **ML** | [pandas](https://pandas.pydata.org/) · [NumPy](https://numpy.org/) · [scikit-learn](https://scikit-learn.org/) `NearestNeighbors` |
| **Templates / UI** | Jinja2 · [Bootstrap 5](https://getbootstrap.com/) (CDN) |

---

## 📁 Project Structure

```
E-COMMERCE RECOMMENDATION ENGINE/
├── app.py                 # Flask app: routes, cart, checkout, startup hooks
├── config.py              # SECRET_KEY, DATABASE_URL, SQLAlchemy settings
├── models.py              # User, Product, Order, OrderItem (+ optional sample helpers)
├── recommendations.py     # Sample data seed, train_knn, get_recommendations, user recs
├── requirements.txt       # Pinned Python dependencies
├── templates/             # base, home, login, register, product, cart, checkout
└── ecommerce.db           # Created at runtime (SQLite)
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.9+** (project uses a virtual environment-friendly layout)
- **pip**

### 1. Clone and enter the project

```bash
cd "/path/to/E-COMMERCE RECOMMENDATION ENGINE"
```

### 2. Create and activate a virtual environment (recommended)

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment variables (optional)

| Variable | Purpose | Default |
|----------|---------|---------|
| `SECRET_KEY` | Flask sessions and CSRF-related signing | Fallback string in `config.py` (change in production) |
| `DATABASE_URL` | SQLAlchemy URI | `sqlite:///ecommerce.db` |

Example:

```bash
export SECRET_KEY="your-long-random-secret"
export DATABASE_URL="sqlite:///ecommerce.db"
```

### 5. Run the application

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

On the **first HTTP request**, the app:

- Creates database tables (`db.create_all()`).
- Seeds **sample users, products, and orders** if the catalog is empty (`create_sample_orders()` in `recommendations.py`).
- Trains the collaborative filtering model (`train_collaborative_filtering()`).

---

## 🔐 Demo accounts (seed data)

After first run, sample users exist with password **`test123`** (see `recommendations.py`):

| Username | Notes |
|----------|--------|
| `alice` | Example purchase history (e.g. electronics) |
| `bob` | Example purchase history |
| `carol` | Example purchase history |

You can also **register a new account** from the UI. With **no order history**, home recommendations use **`get_popular_products`**; after real orders, collaborative scoring kicks in.

---

## 📍 Main routes

| Route | Description |
|-------|-------------|
| `/` | Home: full catalog + recommendations (see feature table above) |
| `/register` | User registration (validation + uniqueness) |
| `/login` · `/logout` | Session auth; logout clears cart |
| `/product/<id>` | Product detail + **Users also bought** |
| `/cart` | Cart table, remove links |
| `/add_to_cart/<id>` | GET/POST — quantity **+1** per hit |
| `/remove_from_cart/<id>` | Line item remove from session cart |
| `/checkout` | **Login required** — `Order` + `OrderItem`, cart clear; rollback on error |

---

## 🧪 How to verify recommendations

1. Log in as `alice`, `bob`, or `carol` (password `test123`).
2. Open the **home** page — you should see a **personalized** strip (if the model trained successfully).
3. Open any **product** page — **similar products** appear from *k*-NN over the purchase matrix.
4. Place a **new order** via checkout; restart or rely on the next training cycle (training runs at startup in `before_first_request`) to refresh patterns.

> **Note:** The model is retrained when the app process starts. For production, you would typically schedule retraining or trigger it after new orders.

---

## 📦 Dependencies (`requirements.txt`)

```
flask==3.0.3
flask-sqlalchemy==3.1.1
scikit-learn==1.5.2
pandas==2.2.3
numpy==1.26.4
werkzeug==3.0.3
```

---

## 🛡️ Production checklist (brief)

- Set a strong `SECRET_KEY` and never commit it.
- Use a production WSGI server (e.g. Gunicorn) behind a reverse proxy.
- Switch SQLite to PostgreSQL or MySQL if you need concurrency at scale.
- Add HTTPS, rate limiting, and CSRF protection for public deployments.

---

## 📄 License

This project is provided as-is for learning and portfolio use. Add a `LICENSE` file if you redistribute.

---

<p align="center">
  <strong>Built with Flask · SQLAlchemy · scikit-learn</strong><br>
  🛍️ Smart shopping starts with smart signals.
</p>
