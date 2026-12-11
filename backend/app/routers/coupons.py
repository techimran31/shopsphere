"""Public and admin coupon endpoints."""

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.order import CouponCreateRequest, CouponResponse
from app.services.order_service import OrderService
from app.utils.dependencies import require_admin

router = APIRouter(prefix="/api/coupons", tags=["Coupons"])


@router.get("", response_model=List[CouponResponse])
async def list_active_coupons(db: AsyncSession = Depends(get_db)):
    service = OrderService(db)
    return await service.list_coupons(active_only=True)


@router.post("", response_model=CouponResponse, status_code=status.HTTP_201_CREATED)
async def create_coupon(
    payload: CouponCreateRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.create_coupon(payload)
