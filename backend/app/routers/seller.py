"""Seller portal endpoints for listing, managing, and tracking product sales."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions.custom_exceptions import ForbiddenException, NotFoundException
from app.models.order import Order, OrderItem
from app.models.product import Product
from app.models.user import User
from app.repositories.product_repo import ProductRepository
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate
from app.services.product_service import ProductService, to_product_response
from app.utils.dependencies import require_seller

router = APIRouter(prefix="/api/seller", tags=["Seller"])


def _verify_product_ownership(product: Product, user: User) -> None:
    is_admin = user.role and user.role.name == "admin"
    if not is_admin and product.seller_id != user.id:
        raise ForbiddenException("You do not have permission to modify this product.")


@router.get("/dashboard")
async def get_seller_dashboard(
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    repo = ProductRepository(db)
    products = await repo.list_by_seller(current_user.id)

    total_products = len(products)
    active_products = sum(1 for p in products if p.is_active)
    low_stock_products = sum(
        1
        for p in products
        if p.inventory and p.inventory.stock_quantity <= p.inventory.low_stock_threshold
    )

    stmt = (
        select(OrderItem, Order)
        .join(Order, Order.id == OrderItem.order_id)
        .join(Product, Product.id == OrderItem.product_id)
        .where(Product.seller_id == current_user.id, Order.status != "Cancelled")
    )
    rows = (await db.execute(stmt)).all()

    total_units_sold = sum(item.quantity for item, _ in rows)
    total_revenue = float(sum(item.line_total for item, _ in rows))
    distinct_orders = len({order.id for _, order in rows})

    return {
        "kpis": {
            "total_products": total_products,
            "active_products": active_products,
            "low_stock_products": low_stock_products,
            "total_units_sold": total_units_sold,
            "total_orders": distinct_orders,
            "total_revenue": total_revenue,
        }
    }


@router.get("/products", response_model=List[ProductResponse])
async def list_seller_products(
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
):
    repo = ProductRepository(db)
    products = await repo.list_by_seller(current_user.id)
    return [to_product_response(p) for p in products]


@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_seller_product(
    payload: ProductCreate,
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.create_product(payload, seller_id=current_user.id)


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_seller_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
):
    repo = ProductRepository(db)
    product = await repo.get_by_id_full(product_id)
    if not product:
        raise NotFoundException("Product", product_id)
    _verify_product_ownership(product, current_user)

    service = ProductService(db)
    return await service.update_product(product_id, payload)


@router.delete("/products/{product_id}")
async def delete_seller_product(
    product_id: int,
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
):
    repo = ProductRepository(db)
    product = await repo.get_by_id_full(product_id)
    if not product:
        raise NotFoundException("Product", product_id)
    _verify_product_ownership(product, current_user)

    service = ProductService(db)
    return await service.delete_product(product_id)


@router.post("/products/upload-image")
async def upload_seller_product_image(
    file: UploadFile = File(...),
    _: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    image_url = await service.save_product_image(file)
    return {"image_url": image_url}


@router.get("/orders")
async def list_seller_orders(
    current_user: User = Depends(require_seller),
    db: AsyncSession = Depends(get_db),
) -> List[Dict[str, Any]]:
    stmt = (
        select(OrderItem, Order)
        .join(Order, Order.id == OrderItem.order_id)
        .join(Product, Product.id == OrderItem.product_id)
        .where(Product.seller_id == current_user.id)
        .order_by(Order.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        {
            "order_id": order.id,
            "order_number": order.order_number,
            "customer_name": order.shipping_name,
            "product_id": item.product_id,
            "product_name": item.product_name,
            "quantity": item.quantity,
            "unit_price": float(item.unit_price),
            "line_total": float(item.line_total),
            "status": order.status,
            "payment_status": order.payment_status,
            "created_at": order.created_at.isoformat() if order.created_at else None,
        }
        for item, order in rows
    ]
