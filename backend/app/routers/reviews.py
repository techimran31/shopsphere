"""Product review and rating endpoints."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.product import ReviewCreate, ReviewResponse
from app.services.product_service import ProductService
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/products/{product_id}/reviews", tags=["Reviews"])


@router.get("", response_model=List[ReviewResponse])
async def list_product_reviews(product_id: int, db: AsyncSession = Depends(get_db)):
    service = ProductService(db)
    return await service.list_reviews(product_id)


@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def submit_product_review(
    product_id: int,
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ProductService(db)
    return await service.add_or_update_review(product_id, current_user.id, payload)
