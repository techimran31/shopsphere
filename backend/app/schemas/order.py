"""Pydantic schemas for orders, checkout, tracking, and coupons."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


ORDER_STATUSES = [
    "Pending",
    "Confirmed",
    "Processing",
    "Shipped",
    "Out for Delivery",
    "Delivered",
    "Cancelled",
]


class OrderCreateRequest(BaseModel):
    shipping_name: str = Field(..., min_length=2, max_length=120)
    shipping_phone: str = Field(..., min_length=7, max_length=25)
    shipping_address: str = Field(..., min_length=10, max_length=1000)
    payment_method: str = Field(..., pattern="^(cod|online_sandbox)$")
    coupon_code: Optional[str] = Field(None, max_length=40)
    notes: Optional[str] = Field(None, max_length=500)
    idempotency_key: Optional[str] = Field(None, max_length=100)


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class OrderStatusHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    remarks: Optional[str] = None
    created_at: datetime


class PaymentSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    gateway_order_id: Optional[str] = None
    transaction_reference: Optional[str] = None
    amount: Decimal
    currency: str
    status: str
    failure_reason: Optional[str] = None
    paid_at: Optional[datetime] = None


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    user_id: int
    customer_name: Optional[str] = None
    customer_email: Optional[str] = None
    shipping_name: str
    shipping_phone: str
    shipping_address: str
    subtotal: Decimal
    discount_amount: Decimal
    shipping_fee: Decimal
    total_amount: Decimal
    payment_method: str
    payment_status: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    items: List[OrderItemResponse] = []
    status_history: List[OrderStatusHistoryResponse] = []
    payment: Optional[PaymentSummaryResponse] = None


class OrderStatusUpdateRequest(BaseModel):
    status: str = Field(
        ...,
        pattern="^(Pending|Confirmed|Processing|Shipped|Out for Delivery|Delivered|Cancelled)$",
    )
    remarks: Optional[str] = Field(None, max_length=255)


class CouponCreateRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=40)
    description: Optional[str] = Field(None, max_length=255)
    discount_type: str = Field(default="percentage", pattern="^(percentage|fixed)$")
    discount_value: Decimal = Field(..., gt=0)
    min_order_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    max_discount_amount: Optional[Decimal] = Field(None, ge=0)
    usage_limit: Optional[int] = Field(None, ge=1)
    valid_until: Optional[datetime] = None
    is_active: bool = True


class CouponResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    description: Optional[str] = None
    discount_type: str
    discount_value: Decimal
    min_order_amount: Decimal
    max_discount_amount: Optional[Decimal] = None
    usage_limit: Optional[int] = None
    used_count: int
    valid_until: Optional[datetime] = None
    is_active: bool
