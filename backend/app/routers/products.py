"""Product CRUD, search, filtering, and image upload endpoints."""

from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.product import (
    PaginatedProductsResponse,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
)
from app.services.product_service import ProductService
from app.utils.dependencies import require_admin

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=PaginatedProductsResponse)
async def list_products(
    search: Optional[str] = Query(None, max_length=120),
    category_id: Optional[int] = Query(None, gt=0),
    category_slug: Optional[str] = Query(None),
    min_price: Optional[Decimal] = Query(None, ge=0),
    max_price: Optional[Decimal] = Query(None, ge=0),
    featured: Optional[bool] = Query(None),
    trending: Optional[bool] = Query(None),
    in_stock_only: bool = Query(False),
    include_inactive: bool = Query(False),
    sort_by: str = Query("newest", pattern="^(newest|price_asc|price_desc|popularity|rating)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.list_products(
        search=search,
        category_id=category_id,
        category_slug=category_slug,
        min_price=min_price,
        max_price=max_price,
        featured=featured,
        trending=trending,
        in_stock_only=in_stock_only,
        include_inactive=include_inactive,
        sort_by=sort_by,
        page=page,
        page_size=page_size,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    service = ProductService(db)
    return await service.get_product(product_id)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    payload: ProductCreate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.create_product(payload)


@router.put("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    payload: ProductUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.update_product(product_id, payload)


@router.delete("/{product_id}")
async def delete_product(
    product_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.delete_product(product_id)


@router.post("/upload-image")
async def upload_product_image(
    file: UploadFile = File(...),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    image_url = await service.save_product_image(file)
    return {"image_url": image_url}
