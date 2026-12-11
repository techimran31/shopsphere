
# ShopSphere — Full-Stack E-Commerce Web Application

**Tagline:** *Discover More. Shop Smarter. Live Better.*

ShopSphere is a production-structured, full-stack e-commerce platform built with **FastAPI**, **SQLAlchemy 2.0 (Async)**, **MySQL 8**, **Bootstrap 5**, **Vanilla ES6+ JavaScript**, and **Chart.js**.

---

## Key Features

### Customer Experience
- **Authentication & Profile**: JWT authentication, bcrypt password hashing, registration, login, logout, profile editing, password change, forgot/reset password flow, and address book management.
- **Product Discovery**: Search, category filtering, price-range filtering, in-stock filtering, sorting (newest, popularity, rating, price ascending/descending), and pagination.
- **Product Details & Reviews**: Detailed product view, stock availability, discount pricing, customer star ratings, and review submission.
- **Database-Backed Cart & Wishlist**: Persistent cart with server-side subtotal/discount/shipping/total calculation, stock validation, coupon application (`WELCOME10`, `SPHERE20`, `FLAT250`), and wishlist with one-click move-to-cart.
- **Checkout & Sandbox Payment Gateway**: Saved address quick-fill, Cash on Delivery (COD) and Online Sandbox Payment Gateway (Razorpay/Stripe test-mode simulation), idempotency key protection against duplicate orders, and handling for failed/cancelled payments.
- **Order Management & Tracking**: Order history, 7-step visual order tracking timeline (`Pending` → `Confirmed` → `Processing` → `Shipped` → `Out for Delivery` → `Delivered` / `Cancelled`), eligible order cancellation with atomic stock restoration, and downloadable HTML invoices.

### Admin Dashboard
- **Real-Time KPIs & Analytics**: Total revenue, total orders, customers, products, pending orders, low-stock alerts, plus 4 interactive **Chart.js** visualizations (Monthly Revenue Trend, Weekly Orders, Best-Selling Products, Category-Wise Sales).
- **Full CRUD Management**: Products (with image upload validation), Categories, Orders (status updates + streaming CSV export), Inventory (low-stock filter & stock updates), Customers (activate/deactivate), and Coupons.

---

## Architecture & Advanced Python Highlights

- **Layered Architecture**: Routers → Services → Repositories → SQLAlchemy ORM Models.
- **Design Patterns**: Generic `BaseRepository[T]`, `PaymentGatewayFactory` (Factory pattern for COD, Razorpay Sandbox, Stripe Sandbox), and FastAPI Dependency Injection (`get_db`, `get_current_user`, `require_admin`).
- **Decorators**: `@monitor_execution_time`, `@log_request`, and sliding-window `rate_limit` dependency.
- **Generators**: Memory-efficient streaming CSV export (`stream_orders_csv`) via `StreamingResponse`.
- **Context Managers & Transactions**: `transactional_session()` and atomic order creation/cancellation with inventory updates.
- **Background Tasks**: Asynchronous order confirmation & status-change notifications via FastAPI `BackgroundTasks`.
- **Centralized Error Handling**: Custom `ShopSphereException` hierarchy mapped to consistent JSON responses.

---

## Local Setup (Windows / macOS / Linux)

### 1. Database Setup (MySQL 8)
Create the schema (or let FastAPI auto-create & seed on startup):
```sql
CREATE DATABASE IF NOT EXISTS shopsphere CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Optionally run `database/schema.sql` and `database/seed.sql` in MySQL 8.

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MySQL credentials (DATABASE_URL & SYNC_DATABASE_URL)
```

### 3. Run the Application
```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Open **http://127.0.0.1:8000/** in your browser.
API interactive docs (Swagger): **http://127.0.0.1:8000/docs**

### 4. Demo Accounts (Auto-Seeded)
- **Customer**: `customer@shopsphere.com` / `Customer@123`
- **Admin**: `admin@shopsphere.com` / `Admin@123`

---

## Running Automated Tests (Pytest)
```bash
cd backend
pytest -v
```
Tests run against an isolated in-memory async SQLite database (`aiosqlite`) and verify authentication, RBAC, product search/filters, cart & coupon calculations, stock validation, idempotency, order cancellation, sandbox payments, and admin analytics.

---

## Docker Deployment
```bash
docker-compose up --build
```
This starts **MySQL 8.0** (initialized with `database/schema.sql` and `database/seed.sql`) and the **ShopSphere FastAPI + Frontend** service on port `8000`.
=======
ADVANCED PYTHON PROJECT

"# shopsphere" 
