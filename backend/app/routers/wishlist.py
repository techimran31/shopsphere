"""Wishlist API endpoints."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.wishlist import WishlistAddRequest, WishlistResponse
from app.services.wishlist_service import WishlistService
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/wishlist", tags=["Wishlist"])


@router.get("", response_model=WishlistResponse)
async def get_wishlist(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = WishlistService(db)
    return await service.get_wishlist(current_user.id)


@router.post("", response_model=WishlistResponse, status_code=status.HTTP_201_CREATED)
async def add_to_wishlist(
    payload: WishlistAddRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = WishlistService(db)
    return await service.add_to_wishlist(current_user.id, payload.product_id)


@router.delete("/{item_id}", response_model=WishlistResponse)
async def remove_from_wishlist(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = WishlistService(db)
    return await service.remove_from_wishlist(current_user.id, item_id)


@router.post("/{item_id}/move-to-cart", response_model=WishlistResponse)
async def move_wishlist_to_cart(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = WishlistService(db)
    return await service.move_to_cart(current_user.id, item_id)
