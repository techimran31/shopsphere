"""Pydantic schemas for wishlist."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class WishlistAddRequest(BaseModel):
    product_id: int = Field(..., gt=0)


class WishlistItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    brand: str
    image_url: Optional[str] = None
    price: Decimal
    discount_percent: Decimal
    discounted_price: Decimal
    stock_quantity: int
    in_stock: bool
    added_at: datetime


class WishlistResponse(BaseModel):
    id: int
    items: List[WishlistItemResponse]
    count: int
