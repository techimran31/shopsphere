# ShopSphere — Full-Stack E-Commerce Web Application

**Tagline:** *Discover More. Shop Smarter. Live Better.*

ShopSphere is a production-structured, full-stack e-commerce platform built with **FastAPI**, **SQLAlchemy 2.0 (Async)**, **MySQL 8.0**, **Bootstrap 5**, **Vanilla ES6+ JavaScript**, and **Chart.js**.

---

## Table of Contents

- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Checkout & Order Process Flow](#checkout--order-process-flow)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Option A: Docker Deployment (Recommended)](#option-a-docker-deployment-recommended)
  - [Option B: Local Setup (Windows / macOS / Linux)](#option-b-local-setup-windows--macos--linux)
- [Demo Accounts & Coupons](#demo-accounts--coupons)
- [Running Automated Tests](#running-automated-tests)
- [Advanced Python & Engineering Highlights](#advanced-python--engineering-highlights)

---

## Key Features

### Customer Experience
- **Authentication & Profile**: JWT authentication, bcrypt password hashing, registration, login, logout, profile editing, password change, forgot/reset password flow, and address book management.
- **Product Discovery**: Search, category filtering, price-range filtering, in-stock filtering, sorting (newest, popularity, rating, price ascending/descending), and pagination.
- **Product Details & Reviews**: Detailed product view, stock availability, discount pricing, customer star ratings, and review submission.
- **Database-Backed Cart & Wishlist**: Persistent cart with server-side subtotal/discount/shipping/total calculation, stock validation, coupon application, and wishlist with one-click move-to-cart.
- **Checkout & Sandbox Payment Gateway**: Saved address quick-fill, Cash on Delivery (COD) and Online Sandbox Payment Gateway (Razorpay/Stripe test-mode simulation), idempotency key protection against duplicate orders, and handling for failed/cancelled payments.
- **Order Management & Tracking**: Order history, 7-step visual order tracking timeline (`Pending` → `Confirmed` → `Processing` → `Shipped` → `Out for Delivery` → `Delivered` / `Cancelled`), eligible order cancellation with atomic stock restoration, and downloadable HTML invoices.

### Admin Dashboard
- **Real-Time KPIs & Analytics**: Total revenue, total orders, customers, products, pending orders, low-stock alerts, plus 4 interactive **Chart.js** visualizations (Monthly Revenue Trend, Weekly Orders, Best-Selling Products, Category-Wise Sales).
- **Full CRUD Management**: Products (with image upload validation), Categories, Orders (status updates + streaming CSV export), Inventory (low-stock filter & stock updates), Customers (activate/deactivate), and Coupons.

---

## System Architecture

ShopSphere follows a clean, layered architecture where FastAPI serves both the REST API (`/api/*`) and the static frontend (`/`), backed by async SQLAlchemy repositories and MySQL 8.0.

```mermaid
flowchart TD
    User["Customer / Admin Browser"] -->|HTTPS / HTTP :8000| FE["Frontend (Bootstrap 5 + ES6+ JS + Chart.js)"]
    FE -->|REST API /api/*| API["FastAPI Application (app.main)"]
    FE -->|Static Assets & Uploads| Static["StaticFiles (/ & /uploads)"]

    subgraph Backend["Backend Layered Architecture (backend/app)"]
        API --> MW["CORS, Error Handler & Decorators (Rate Limit / Logging / Timing)"]
        MW --> Routers["Routers (auth, products, categories, cart, wishlist, orders, payments, coupons, reviews, admin)"]
        Routers --> Services["Services (Business Logic, PaymentGatewayFactory, NotificationService)"]
        Services --> BG["FastAPI BackgroundTasks (Async Order & Status Notifications)"]
        Services --> Repos["Repositories (Generic BaseRepository[T] + Domain Repos)"]
        Repos --> ORM["SQLAlchemy 2.0 Async ORM Models"]
    end

    ORM -->|aiomysql / pymysql| DB[("MySQL 8.0 Database (shopsphere)")]
```

---

## Checkout & Order Process Flow

1. **Browse & Add to Cart**: Customers browse products, apply filters/sorting, and add items to a persistent database-backed cart (with server-side stock validation).
2. **Apply Coupon & Select Address**: Coupons (`WELCOME10`, `SPHERE20`, `FLAT250`) are validated server-side; saved addresses can be auto-filled at checkout.
3. **Checkout & Payment**:
   - **Cash on Delivery (COD)** or **Online Sandbox Gateway** (Razorpay / Stripe test mode) via `PaymentGatewayFactory`.
   - Protected by an **idempotency key** to prevent duplicate orders on retries.
4. **Atomic Order Creation**: Inside a transactional session, stock is decremented atomically, the order and payment records are saved, and the cart is cleared.
5. **Async Notification & Tracking**: `BackgroundTasks` dispatches order confirmation/status notifications while customers track progress across 7 stages (`Pending` → `Confirmed` → `Processing` → `Shipped` → `Out for Delivery` → `Delivered` / `Cancelled`).

```mermaid
sequenceDiagram
    participant C as Customer Browser
    participant R as FastAPI Router
    participant S as Order & Payment Service
    participant DB as MySQL 8.0
    participant BG as BackgroundTasks

    C->>R: POST /api/orders (cart, address, payment_method, idempotency_key)
    R->>S: Validate user, idempotency key & stock
    S->>DB: Begin transactional_session()
    S->>DB: Decrement product stock & create Order + OrderItems
    S->>S: PaymentGatewayFactory.create(method).process()
    S->>DB: Save Payment & clear Cart
    DB-->>S: Commit transaction
    S->>BG: Queue order confirmation notification
    S-->>R: Order response + invoice details
    R-->>C: 201 Created (Order ID & Tracking Status)
```

---

## Project Structure

```text
shopsphere-main/
├── backend/
│   ├── app/
│   │   ├── exceptions/       # Custom ShopSphereException hierarchy
│   │   ├── middleware/       # Error handler & decorators (timing, logging, rate limit)
│   │   ├── models/           # SQLAlchemy 2.0 ORM models (user, product, cart, order)
│   │   ├── repositories/     # Generic BaseRepository[T] & domain repositories
│   │   ├── routers/          # FastAPI route handlers
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Business logic, PaymentGatewayFactory, notifications
│   │   ├── utils/            # Security (JWT/bcrypt), dependencies, generators, seed
│   │   ├── config.py         # Environment settings
│   │   ├── database.py       # Async engine & session management
│   │   └── main.py           # FastAPI entrypoint, lifespan seeding & static mounting
│   ├── tests/                # Pytest async test suite (aiosqlite)
│   ├── uploads/              # Uploaded product images
│   ├── .env.example          # Sample environment variables
│   ├── Dockerfile            # Backend container image
│   └── requirements.txt      # Python dependencies
├── database/
│   ├── schema.sql            # MySQL 8.0 schema definition
│   └── seed.sql              # Initial seed data
├── frontend/
│   ├── admin/                # Admin dashboard UI
│   ├── assets/images/        # Product & category SVG assets
│   ├── css/                  # Stylesheets
│   ├── js/                   # Vanilla ES6+ API client & page scripts
│   └── *.html                # Storefront, auth, cart, checkout, orders, tracking pages
├── docker-compose.yml        # Multi-container MySQL 8.0 + FastAPI setup
└── README.md
```

---

## Getting Started

### Option A: Docker Deployment (Recommended)

**Prerequisites:** [Docker Desktop](https://www.docker.com/products/docker-desktop/) (with Docker Compose).

1. **Start the services:**
   ```bash
   docker-compose up --build
   ```
   This starts:
   - **`shopsphere-mysql`**: MySQL 8.0 on port `3306` (auto-initialized with `database/schema.sql` and `database/seed.sql`).
   - **`shopsphere-api`**: FastAPI + static frontend on port `8000` (waits until MySQL passes its healthcheck).
2. **Open the app:**
   - Storefront: **http://127.0.0.1:8000/**
   - Swagger API Docs: **http://127.0.0.1:8000/docs**
   - Health Check: **http://127.0.0.1:8000/api/health**
3. **Stop the services:**
   ```bash
   docker-compose down
   ```

---

### Option B: Local Setup (Windows / macOS / Linux)

**Prerequisites:** Python 3.11+ and MySQL 8.0 running locally.

#### 1. Create the MySQL Database
Run in MySQL 8.0 (tables and seed data are also auto-created on FastAPI startup, or you can run `database/schema.sql` and `database/seed.sql` manually):
```sql
CREATE DATABASE IF NOT EXISTS shopsphere CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 2. Configure the Backend Environment
```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```
Edit `backend/.env` and set your MySQL credentials (`DATABASE_URL` and `SYNC_DATABASE_URL`), `SECRET_KEY`, and `CORS_ORIGINS`.

#### 3. Run the Application
```bash
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Open **http://127.0.0.1:8000/** in your browser (Swagger docs at **http://127.0.0.1:8000/docs**).

---

## Demo Accounts & Coupons

### Auto-Seeded Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| **Customer** | `customer@shopsphere.com` | `Customer@123` |
| **Admin** | `admin@shopsphere.com` | `Admin@123` |

### Sample Promo Coupons
- `WELCOME10`
- `SPHERE20`
- `FLAT250`

---

## Running Automated Tests

```bash
cd backend
pytest -v
```
Tests run against an isolated in-memory async SQLite database (`aiosqlite`) and verify authentication, RBAC, product search/filters, cart & coupon calculations, stock validation, idempotency, order cancellation, sandbox payments, and admin analytics.

---

## Advanced Python & Engineering Highlights

- **Layered Architecture**: Routers → Services → Repositories → SQLAlchemy ORM Models.
- **Design Patterns**: Generic `BaseRepository[T]`, `PaymentGatewayFactory` (Factory pattern for COD, Razorpay Sandbox, Stripe Sandbox), and FastAPI Dependency Injection (`get_db`, `get_current_user`, `require_admin`).
- **Decorators**: `@monitor_execution_time`, `@log_request`, and sliding-window `rate_limit` dependency.
- **Generators**: Memory-efficient streaming CSV export (`stream_orders_csv`) via `StreamingResponse`.
- **Context Managers & Transactions**: `transactional_session()` and atomic order creation/cancellation with inventory updates.
- **Background Tasks**: Asynchronous order confirmation & status-change notifications via FastAPI `BackgroundTasks`.
- **Centralized Error Handling**: Custom `ShopSphereException` hierarchy mapped to consistent JSON responses.
