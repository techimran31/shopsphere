"""ShopSphere FastAPI Application Entrypoint."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import AsyncSessionLocal, Base, engine
from app.middleware.error_handler import register_exception_handlers
from app.routers import (
    admin,
    auth,
    cart,
    categories,
    coupons,
    orders,
    payments,
    products,
    reviews,
    seller,
    wishlist,
)
from app.utils.seed import seed_database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("shopsphere")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables and seed initial data on startup."""
    import app.models  # noqa: F401 - ensure all models are registered with Base.metadata

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        await seed_database(session)

    logger.info("ShopSphere API started successfully.")
    yield
    await engine.dispose()
    logger.info("ShopSphere API shut down cleanly.")


app = FastAPI(
    title="ShopSphere API",
    description="Full-Stack E-Commerce Platform REST API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Centralized Exception Handling
register_exception_handlers(app)

# API Routers
app.include_router(auth.router)
app.include_router(auth.newsletter_router)
app.include_router(categories.router)
app.include_router(products.router)
app.include_router(reviews.router)
app.include_router(cart.router)
app.include_router(wishlist.router)
app.include_router(orders.router)
app.include_router(payments.router)
app.include_router(coupons.router)
app.include_router(admin.router)
app.include_router(seller.router)


@app.get("/api/health", tags=["Health"])
async def health_check():
    return {"status": "healthy", "service": "ShopSphere API", "environment": settings.APP_ENV}


# Serve uploaded product images
uploads_path = Path(settings.UPLOAD_DIR)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

# Serve frontend static application
frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
