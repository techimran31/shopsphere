"""Order placement, history, tracking, cancellation, and invoice download endpoints."""

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, status
from fastapi.responses import HTMLResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.order import OrderCreateRequest, OrderResponse
from app.services.notification_service import generate_invoice_html
from app.services.order_service import OrderService
from app.utils.dependencies import get_current_user

router = APIRouter(prefix="/api/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreateRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.place_order(current_user, payload, background_tasks=background_tasks)


@router.get("", response_model=List[OrderResponse])
async def list_my_orders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.list_my_orders(current_user.id)


@router.get("/track/{order_number}", response_model=OrderResponse)
async def track_order(
    order_number: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.track_by_order_number(order_number, current_user)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.get_order_detail(order_id, current_user)


@router.put("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    return await service.cancel_order(order_id, current_user)


@router.get("/{order_id}/invoice", response_class=HTMLResponse)
async def download_invoice(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = OrderService(db)
    order = await service.get_order_model_for_invoice(order_id, current_user)
    invoice_html = generate_invoice_html(order)
    return HTMLResponse(
        content=invoice_html,
        headers={"Content-Disposition": f'attachment; filename="Invoice-{order.order_number}.html"'},
    )
