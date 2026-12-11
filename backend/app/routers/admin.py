"""Admin-only dashboard, orders, customers, inventory, coupons, and CSV export endpoints."""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.repositories.order_repo import OrderRepository
from app.schemas.admin import (
    AdminCustomerResponse,
    AdminDashboardResponse,
    CustomerStatusUpdate,
    InventoryItemResponse,
    InventoryUpdateRequest,
)
from app.schemas.order import CouponResponse, OrderResponse, OrderStatusUpdateRequest
from app.services.admin_service import AdminService
from app.services.order_service import OrderService, to_order_response
from app.utils.dependencies import require_admin
from app.utils.generators import stream_orders_csv

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/dashboard", response_model=AdminDashboardResponse)
async def get_admin_dashboard(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.get_dashboard()


@router.get("/orders", response_model=List[OrderResponse])
async def list_all_orders(
    status: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = OrderRepository(db)
    orders = await repo.list_all_orders(status_filter=status, start_date=start_date, end_date=end_date)
    return [to_order_response(o) for o in orders]


@router.put("/orders/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    background_tasks: BackgroundTasks,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.admin_update_status(order_id, payload, background_tasks=background_tasks)


@router.get("/orders/export/csv")
async def export_orders_csv(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    repo = OrderRepository(db)
    orders = await repo.list_all_orders(limit=5000)
    return StreamingResponse(
        stream_orders_csv(orders),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="shopsphere-orders-report.csv"'},
    )


@router.get("/customers", response_model=List[AdminCustomerResponse])
async def list_customers(
    search: Optional[str] = Query(None),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.list_customers(search=search)


@router.put("/customers/{customer_id}/status", response_model=AdminCustomerResponse)
async def update_customer_status(
    customer_id: int,
    payload: CustomerStatusUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.toggle_customer_status(customer_id, payload.is_active)


@router.get("/inventory", response_model=List[InventoryItemResponse])
async def list_inventory(
    low_stock_only: bool = Query(False),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.list_inventory(low_stock_only=low_stock_only)


@router.put("/inventory/{product_id}", response_model=InventoryItemResponse)
async def update_inventory(
    product_id: int,
    payload: InventoryUpdateRequest,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.update_inventory(product_id, payload)


@router.get("/coupons", response_model=List[CouponResponse])
async def list_all_coupons(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.list_coupons(active_only=False)


@router.delete("/coupons/{coupon_id}")
async def delete_coupon(
    coupon_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    service = AdminService(db)
    return await service.delete_coupon(coupon_id)
