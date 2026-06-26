# ShopVerse — Production-Ready Django E-Commerce

<div align="center">

![ShopVerse](https://img.shields.io/badge/ShopVerse-E--Commerce-f97316?style=for-the-badge&logo=django)
![Django](https://img.shields.io/badge/Django-5.0-092E20?style=for-the-badge&logo=django)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql)

A full-featured, production-ready e-commerce platform built with Django 5, PostgreSQL, Bootstrap 5, and Django REST Framework.

</div>

---

## ✨ Features

| Module | Features |
|---|---|
| **Authentication** | Register, Login, Email OTP Verification, Forgot Password, Profile Management |
| **Products** | Categories, Brands, Variants (Size/Color), Images, Search, Filter, Reviews & Ratings |
| **Shopping** | Cart (session + user), Wishlist, Coupon System, Checkout |
| **Orders** | Place Orders, Track Status, Order History, Invoice PDF, Cancel/Return |
| **Payments** | Razorpay (Cards/UPI/NetBanking), Cash on Delivery, Webhook Verification |
| **Dashboard** | Custom Admin Panel, Sales Analytics, Inventory Alerts, Revenue Charts |
| **API** | DRF + JWT, Products/Orders/User endpoints |
| **Security** | CSRF, Input Validation, Password Hashing, RBAC, SSL Ready |
| **Deployment** | Docker + Nginx, Render.com config, PostgreSQL, WhiteNoise static files |

---

## 🚀 Quick Start

### 1. Clone & Setup

```bash
git clone <your-repo>
cd ecommerce

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` — at minimum set:
```bash
SECRET_KEY=your-50-char-secret-key
DATABASE_URL=sqlite:///db.sqlite3   # or PostgreSQL URL
DEBUG=True
```

### 3. Database Setup

```bash
# Run migrations
python manage.py migrate

# Seed demo data (creates admin + sample products/coupons)
python manage.py seed_demo_data
```

### 4. Run Development Server

```bash
python manage.py runserver
```

Visit:
- **Store** → http://localhost:8000
- **Dashboard** → http://localhost:8000/dashboard/
- **Django Admin** → http://localhost:8000/django-admin/
- **API** → http://localhost:8000/api/v1/

**Demo Credentials:**
```
Email:    admin@shopverse.com
Password: admin123
```

---

## 📦 Project Structure

```
ecommerce/
├── accounts/           # Custom User, Profile, Address, Wishlist, OTP
│   ├── models.py       # User, UserProfile, Address, Wishlist, OTPVerification
│   ├── views.py        # Register, Login, Verify, Profile, Wishlist
│   ├── forms.py        # All auth & profile forms
│   ├── admin.py        # User admin configuration
│   └── urls.py
│
├── products/           # Product catalog
│   ├── models.py       # Category, Brand, Product, Variant, Review, Coupon
│   ├── views.py        # Home, List, Detail, Search, Reviews
│   ├── admin.py        # Full product admin with inline images
│   └── management/
│       └── commands/
│           └── seed_demo_data.py
│
├── cart/               # Shopping cart
│   ├── models.py       # Cart, CartItem
│   ├── views.py        # Add/Update/Remove, Coupon apply
│   └── context_processors.py
│
├── orders/             # Order management
│   ├── models.py       # Order, OrderItem, OrderTracking, Return
│   ├── views.py        # Checkout, Success, List, Detail, Cancel, Invoice PDF
│   └── admin.py        # Full order management admin
│
├── payments/           # Payment processing
│   ├── models.py       # Payment, Refund
│   ├── views.py        # Razorpay integration, Webhook handler
│   └── urls.py
│
├── api/                # REST API
│   ├── serializers.py  # Full serializers for all models
│   ├── views.py        # ViewSets + JWT auth endpoints
│   └── urls.py         # Router + API routes
│
├── dashboard/          # Custom admin panel
│   ├── views.py        # Home, Orders, Products, Users, Inventory, Reports
│   └── templates/      # Full dashboard UI with charts
│
├── templates/
│   ├── base.html       # Master layout with navbar + footer
│   ├── accounts/       # Login, Register, Profile, Wishlist, etc.
│   ├── products/       # Home, List, Detail, Search
│   ├── cart/           # Cart page
│   ├── orders/         # Checkout, Success, List, Detail, Invoice
│   ├── payments/       # Razorpay checkout, Failed page
│   ├── dashboard/      # Full admin dashboard UI
│   ├── partials/       # Reusable: product_card, address_fields
│   └── errors/         # 404, 500 pages
│
├── static/
│   ├── css/main.css    # Full custom design system (~600 lines)
│   └── js/main.js      # Cart AJAX, search suggestions, toasts
│
├── ecommerce/
│   ├── settings.py     # Full production-ready settings
│   ├── urls.py         # Main URL router
│   └── wsgi.py
│
├── Dockerfile          # Multi-stage Docker build
├── docker-compose.yml  # Full stack: Django + PostgreSQL + Redis + Nginx
├── nginx.conf          # Production Nginx config
├── render.yaml         # One-click Render.com deployment
├── requirements.txt    # All Python dependencies
└── .env.example        # Environment variable template
```

---

## 🗃️ Database Schema

### Key Models

```
User (accounts)
  ├── UserProfile (1:1)
  ├── Address (1:N)
  ├── Wishlist (1:1) → WishlistItem (1:N) → Product
  └── OTPVerification (1:N)

Category (products)
  └── Product (N:1)
       ├── ProductImage (1:N)
       ├── ProductVariant (1:N) → ProductAttributeValue (M:N)
       └── Review (1:N)

Cart (cart)
  └── CartItem (1:N) → Product, ProductVariant

Order (orders)
  ├── OrderItem (1:N)
  ├── OrderTracking (1:N)
  └── Payment (1:1)
```

---

## 💳 Razorpay Payment Setup

1. Create account at [razorpay.com](https://razorpay.com)
2. Get API keys from **Settings → API Keys**
3. Add to `.env`:
   ```
   RAZORPAY_KEY_ID=rzp_test_xxxxxxxx
   RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxx
   ```
4. For webhooks, set URL in Razorpay dashboard:
   ```
   https://yourdomain.com/payments/webhook/razorpay/
   ```

---

## 📡 API Reference

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register/` | Register new user |
| POST | `/api/v1/auth/login/` | Login → returns JWT tokens |
| POST | `/api/v1/auth/refresh/` | Refresh access token |
| GET/PUT | `/api/v1/auth/profile/` | Get/Update profile |

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/products/` | List products (filterable) |
| GET | `/api/v1/products/{slug}/` | Product detail |
| GET | `/api/v1/products/featured/` | Featured products |
| GET | `/api/v1/products/new_arrivals/` | New arrivals |
| GET | `/api/v1/categories/` | All categories |

### Orders (Auth required)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/orders/` | User's orders |
| GET | `/api/v1/orders/{id}/` | Order detail |
| POST | `/api/v1/orders/{id}/cancel/` | Cancel order |

### Query Parameters (Products)

```
?search=iphone          # Full-text search
?category__slug=electronics
?min_price=1000&max_price=50000
?is_featured=true
?is_new_arrival=true
?ordering=-price        # Sort by price desc
?ordering=created_at    # Sort by newest
?page=2                 # Pagination
```

### Example API Call

```bash
# Get products (no auth needed)
curl http://localhost:8000/api/v1/products/?search=iphone

# Login and get JWT
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@shopverse.com","password":"admin123"}'

# Access protected endpoint
curl http://localhost:8000/api/v1/orders/ \
  -H "Authorization: Bearer <access_token>"
```

---

## 🐳 Docker Deployment

```bash
# Build and start all services
docker-compose up --build -d

# Run migrations inside container
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py seed_demo_data

# View logs
docker-compose logs -f web
```

Services started:
- **Django** on port 8000
- **PostgreSQL** on port 5432
- **Redis** on port 6379
- **Nginx** on port 80

---

## ☁️ Render.com Deployment

1. Push code to GitHub
2. Create new **Web Service** on [render.com](https://render.com)
3. Connect your GitHub repo
4. Render auto-detects `render.yaml` and configures:
   - PostgreSQL database
   - Auto migrations on deploy
   - Static file collection
5. Set environment variables in Render dashboard:
   - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`
   - `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`

---

## 📧 Email Configuration

**Development** (console backend — prints to terminal):
```bash
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

**Production** (Gmail SMTP):
```bash
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your@gmail.com
EMAIL_HOST_PASSWORD=your-16-char-app-password  # Gmail App Password
```
> ⚠️ Use a **Gmail App Password**, not your regular password.
> Enable at: Google Account → Security → 2-Step Verification → App Passwords

---

## 🔐 Security Checklist

Before going to production:

- [ ] Set `DEBUG=False`
- [ ] Change `SECRET_KEY` to a strong random key
- [ ] Set `ALLOWED_HOSTS` to your domain
- [ ] Use PostgreSQL (not SQLite)
- [ ] Set `SESSION_COOKIE_SECURE=True` (HTTPS only)
- [ ] Configure real email backend
- [ ] Set Razorpay live keys
- [ ] Set up SSL/HTTPS (Render provides free SSL)
- [ ] Review `CORS_ALLOWED_ORIGINS`

---

## 🎨 Design System

ShopVerse uses a custom design system (`static/css/main.css`):

| Token | Value | Usage |
|-------|-------|-------|
| `--sv-primary` | `#0f0f1a` | Dark navy — navbar, footer |
| `--sv-accent` | `#f97316` | Orange — CTAs, highlights |
| `--sv-surface` | `#ffffff` | Card backgrounds |
| `--sv-border` | `#e8e6e1` | Subtle borders |
| `--font-display` | Syne | Headings, prices |
| `--font-body` | DM Sans | Body text |

---

## 🧪 Demo Coupon Codes

After running `seed_demo_data`:

| Code | Discount | Min Order |
|------|----------|-----------|
| `WELCOME10` | 10% off | ₹500 |
| `SAVE200` | ₹200 off | ₹1500 |
| `FREESHIP` | Free shipping | ₹300 |

---

## 🤝 Support

Built with ❤️ for the PM Tech Solutions portfolio.

For questions or customization, reach out via [PMTechSolutions](https://github.com/pmtechsolutions).
