"""Pydantic schemas for shopping cart and coupon preview."""

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CartItemAddRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1, le=50)


class CartItemUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=1, le=50)


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    product_slug: str
    brand: str
    image_url: Optional[str] = None
    unit_price: Decimal
    discounted_price: Decimal
    discount_percent: Decimal
    quantity: int
    line_total: Decimal
    stock_available: int


class CartResponse(BaseModel):
    id: int
    items: List[CartItemResponse]
    item_count: int
    subtotal: Decimal
    discount_amount: Decimal
    shipping_fee: Decimal
    total_amount: Decimal
    applied_coupon: Optional[str] = None
    coupon_message: Optional[str] = None
    free_shipping_threshold: Decimal
