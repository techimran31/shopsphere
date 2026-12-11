"""Pydantic schemas for sandbox payment gateway."""

from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class PaymentCreateRequest(BaseModel):
    order_id: int = Field(..., gt=0)
    provider: str = Field(default="razorpay_sandbox", pattern="^(razorpay_sandbox|stripe_sandbox|cod)$")


class PaymentCreateResponse(BaseModel):
    order_id: int
    order_number: str
    provider: str
    gateway_order_id: str
    amount: Decimal
    currency: str = "INR"
    key_id: str
    status: str


class PaymentVerifyRequest(BaseModel):
    order_id: int = Field(..., gt=0)
    gateway_order_id: str = Field(..., min_length=3)
    transaction_reference: Optional[str] = None
    signature: Optional[str] = None
    simulate_outcome: str = Field(default="success", pattern="^(success|failed|cancelled)$")
    failure_reason: Optional[str] = Field(None, max_length=255)


class PaymentVerifyResponse(BaseModel):
    order_id: int
    order_number: str
    payment_status: str
    order_status: str
    transaction_reference: Optional[str] = None
    message: str
