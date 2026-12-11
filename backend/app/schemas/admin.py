"""Pydantic schemas for admin dashboard analytics, inventory, customers, and coupons."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class DashboardKPIs(BaseModel):
    total_revenue: Decimal
    total_orders: int
    total_customers: int
    total_products: int
    pending_orders: int
    low_stock_products: int


class ChartSeriesPoint(BaseModel):
    label: str
    value: float
    count: int = 0


class AdminDashboardResponse(BaseModel):
    kpis: DashboardKPIs
    monthly_sales: List[ChartSeriesPoint]
    weekly_orders: List[ChartSeriesPoint]
    best_selling_products: List[ChartSeriesPoint]
    category_sales: List[ChartSeriesPoint]


class AdminCustomerResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    is_active: bool
    orders_count: int
    total_spent: Decimal
    created_at: datetime


class CustomerStatusUpdate(BaseModel):
    is_active: bool


class InventoryItemResponse(BaseModel):
    product_id: int
    product_name: str
    sku: str
    category_name: str
    price: Decimal
    stock_quantity: int
    low_stock_threshold: int
    is_low_stock: bool


class InventoryUpdateRequest(BaseModel):
    stock_quantity: int = Field(..., ge=0)
    low_stock_threshold: Optional[int] = Field(None, ge=0)
