"""Order creation, cancellation, tracking, and admin status management."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.custom_exceptions import (
    ForbiddenException,
    InsufficientStockException,
    NotFoundException,
    ValidationException,
)
from app.middleware.decorators import monitor_execution_time
from app.models.order import Order, OrderItem, OrderStatusHistory, Payment
from app.models.product import Inventory
from app.models.user import User
from app.repositories.cart_repo import CartRepository
from app.repositories.order_repo import OrderRepository
from app.schemas.order import (
    CouponCreateRequest,
    CouponResponse,
    OrderCreateRequest,
    OrderItemResponse,
    OrderResponse,
    OrderStatusHistoryResponse,
    OrderStatusUpdateRequest,
    PaymentSummaryResponse,
)
from app.services.cart_service import evaluate_coupon_and_totals
from app.services.notification_service import (
    send_order_confirmation_notification,
    send_order_status_notification,
)

CANCELLABLE_STATUSES = {"Pending", "Confirmed", "Processing"}


def to_order_response(order: Order) -> OrderResponse:
    payment_summary = None
    if order.payment:
        payment_summary = PaymentSummaryResponse(
            id=order.payment.id,
            provider=order.payment.provider,
            gateway_order_id=order.payment.gateway_order_id,
            transaction_reference=order.payment.transaction_reference,
            amount=order.payment.amount,
            currency=order.payment.currency,
            status=order.payment.status,
            failure_reason=order.payment.failure_reason,
            paid_at=order.payment.paid_at,
        )
    return OrderResponse(
        id=order.id,
        order_number=order.order_number,
        user_id=order.user_id,
        customer_name=order.user.full_name if getattr(order, "user", None) else None,
        customer_email=order.user.email if getattr(order, "user", None) else None,
        shipping_name=order.shipping_name,
        shipping_phone=order.shipping_phone,
        shipping_address=order.shipping_address,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount,
        shipping_fee=order.shipping_fee,
        total_amount=order.total_amount,
        payment_method=order.payment_method,
        payment_status=order.payment_status,
        status=order.status,
        notes=order.notes,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=[
            OrderItemResponse(
                id=i.id,
                product_id=i.product_id,
                product_name=i.product_name,
                unit_price=i.unit_price,
                quantity=i.quantity,
                line_total=i.line_total,
            )
            for i in order.items
        ],
        status_history=[
            OrderStatusHistoryResponse(
                id=h.id,
                status=h.status,
                remarks=h.remarks,
                created_at=h.created_at,
            )
            for h in order.status_history
        ],
        payment=payment_summary,
    )


class OrderService:
    """Transactional order processing service."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.order_repo = OrderRepository(db)
        self.cart_repo = CartRepository(db)

    @monitor_execution_time("orders.place_order")
    async def place_order(
        self,
        user: User,
        data: OrderCreateRequest,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> OrderResponse:
        # Idempotency check to prevent duplicate submissions
        if data.idempotency_key:
            existing = await self.order_repo.get_by_idempotency_key(data.idempotency_key)
            if existing:
                if existing.user_id != user.id:
                    raise ForbiddenException("Idempotency key belongs to another user.")
                return to_order_response(existing)

        cart = await self.cart_repo.get_or_create_for_user(user.id)
        if not cart.items:
            raise ValidationException("Your shopping cart is empty.")

        # Validate stock and calculate authoritative subtotal from DB prices
        subtotal = Decimal("0.00")
        order_items_to_create: List[OrderItem] = []

        for cart_item in cart.items:
            product = cart_item.product
            if not product or not product.is_active:
                raise ValidationException("One or more products in your cart are no longer available.")

            inv_result = await self.db.execute(
                select(Inventory).where(Inventory.product_id == product.id)
            )
            inventory = inv_result.scalar_one_or_none()
            available = inventory.stock_quantity if inventory else 0
            if cart_item.quantity > available:
                raise InsufficientStockException(product.name, available, cart_item.quantity)

            unit_price = product.discounted_price
            line_total = (unit_price * cart_item.quantity).quantize(Decimal("0.01"))
            subtotal += line_total

            # Deduct inventory & increment sales count atomically inside transaction
            inventory.stock_quantity -= cart_item.quantity
            product.sales_count += cart_item.quantity

            order_items_to_create.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=unit_price,
                    quantity=cart_item.quantity,
                    line_total=line_total,
                )
            )

        subtotal = subtotal.quantize(Decimal("0.01"))
        coupon_obj, discount_amount, shipping_fee, total_amount, _ = await evaluate_coupon_and_totals(
            self.db, subtotal, data.coupon_code
        )
        if coupon_obj:
            coupon_obj.used_count += 1

        order_number = f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        initial_status = "Confirmed" if data.payment_method == "cod" else "Pending"

        order = Order(
            order_number=order_number,
            idempotency_key=data.idempotency_key,
            user_id=user.id,
            coupon_id=coupon_obj.id if coupon_obj else None,
            shipping_name=data.shipping_name.strip(),
            shipping_phone=data.shipping_phone.strip(),
            shipping_address=data.shipping_address.strip(),
            subtotal=subtotal,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            payment_method=data.payment_method,
            payment_status="pending",
            status=initial_status,
            notes=data.notes,
        )
        self.db.add(order)
        await self.db.flush()

        for oi in order_items_to_create:
            oi.order_id = order.id
            self.db.add(oi)

        # Create initial Payment record
        provider = "cod" if data.payment_method == "cod" else "razorpay_sandbox"
        payment = Payment(
            order_id=order.id,
            provider=provider,
            gateway_order_id=f"cod_{order.order_number}" if data.payment_method == "cod" else None,
            amount=total_amount,
            currency="INR",
            status="pending",
        )
        self.db.add(payment)

        # Initial status history
        self.db.add(
            OrderStatusHistory(
                order_id=order.id,
                status=initial_status,
                remarks="Order placed via Cash on Delivery."
                if data.payment_method == "cod"
                else "Order created; awaiting online payment confirmation.",
            )
        )

        # Clear cart inside the same transaction
        await self.cart_repo.clear_cart(cart.id)
        await self.db.commit()

        if background_tasks is not None:
            background_tasks.add_task(
                send_order_confirmation_notification,
                order.order_number,
                user.email,
                f"{order.total_amount:.2f}",
            )

        loaded = await self.order_repo.get_by_id_full(order.id)
        return to_order_response(loaded)

    async def list_my_orders(self, user_id: int) -> List[OrderResponse]:
        orders = await self.order_repo.list_user_orders(user_id)
        return [to_order_response(o) for o in orders]

    async def get_order_detail(self, order_id: int, user: User) -> OrderResponse:
        order = await self.order_repo.get_by_id_full(order_id)
        if not order:
            raise NotFoundException("Order", order_id)
        is_admin = bool(user.role and user.role.name == "admin")
        if order.user_id != user.id and not is_admin:
            raise ForbiddenException("You do not have permission to view this order.")
        return to_order_response(order)

    async def track_by_order_number(self, order_number: str, user: User) -> OrderResponse:
        order = await self.order_repo.get_by_order_number(order_number)
        if not order:
            raise NotFoundException("Order", order_number)
        is_admin = bool(user.role and user.role.name == "admin")
        if order.user_id != user.id and not is_admin:
            raise ForbiddenException("You do not have permission to track this order.")
        return to_order_response(order)

    async def cancel_order(self, order_id: int, user: User) -> OrderResponse:
        order = await self.order_repo.get_by_id_full(order_id)
        if not order:
            raise NotFoundException("Order", order_id)
        is_admin = bool(user.role and user.role.name == "admin")
        if order.user_id != user.id and not is_admin:
            raise ForbiddenException("You cannot cancel another user's order.")
        if order.status not in CANCELLABLE_STATUSES:
            raise ValidationException(
                f"Order in status '{order.status}' cannot be cancelled."
            )

        # Restore inventory atomically
        for item in order.items:
            inv_res = await self.db.execute(
                select(Inventory).where(Inventory.product_id == item.product_id)
            )
            inv = inv_res.scalar_one_or_none()
            if inv:
                inv.stock_quantity += item.quantity

        order.status = "Cancelled"
        if order.payment_status == "paid":
            order.payment_status = "refunded"
            if order.payment:
                order.payment.status = "refunded"
        elif order.payment and order.payment.status == "pending":
            order.payment.status = "cancelled"

        self.db.add(
            OrderStatusHistory(
                order_id=order.id,
                status="Cancelled",
                remarks="Order cancelled and inventory restored.",
            )
        )
        await self.db.commit()
        loaded = await self.order_repo.get_by_id_full(order.id)
        return to_order_response(loaded)

    async def admin_update_status(
        self,
        order_id: int,
        data: OrderStatusUpdateRequest,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> OrderResponse:
        order = await self.order_repo.get_by_id_full(order_id)
        if not order:
            raise NotFoundException("Order", order_id)

        if data.status == "Cancelled" and order.status != "Cancelled":
            for item in order.items:
                inv_res = await self.db.execute(
                    select(Inventory).where(Inventory.product_id == item.product_id)
                )
                inv = inv_res.scalar_one_or_none()
                if inv:
                    inv.stock_quantity += item.quantity

        order.status = data.status
        if data.status == "Delivered" and order.payment_method == "cod":
            order.payment_status = "paid"
            if order.payment:
                order.payment.status = "success"
                order.payment.paid_at = datetime.now(timezone.utc).replace(tzinfo=None)

        self.db.add(
            OrderStatusHistory(
                order_id=order.id,
                status=data.status,
                remarks=data.remarks or f"Status updated to {data.status} by admin.",
            )
        )
        await self.db.commit()

        if background_tasks and order.user:
            background_tasks.add_task(
                send_order_status_notification,
                order.order_number,
                order.user.email,
                data.status,
            )

        loaded = await self.order_repo.get_by_id_full(order.id)
        return to_order_response(loaded)

    async def get_order_model_for_invoice(self, order_id: int, user: User) -> Order:
        order = await self.order_repo.get_by_id_full(order_id)
        if not order:
            raise NotFoundException("Order", order_id)
        is_admin = bool(user.role and user.role.name == "admin")
        if order.user_id != user.id and not is_admin:
            raise ForbiddenException("Access denied.")
        return order

    # --- Coupons ---
    async def list_coupons(self, active_only: bool = True) -> List[CouponResponse]:
        coupons = await self.order_repo.list_coupons(active_only=active_only)
        return [CouponResponse.model_validate(c) for c in coupons]

    async def create_coupon(self, data: CouponCreateRequest) -> CouponResponse:
        from app.exceptions.custom_exceptions import ConflictException
        from app.models.order import Coupon

        code = data.code.strip().upper()
        if await self.order_repo.get_coupon_by_code(code):
            raise ConflictException(f"Coupon '{code}' already exists.")

        coupon = Coupon(
            code=code,
            description=data.description,
            discount_type=data.discount_type,
            discount_value=data.discount_value,
            min_order_amount=data.min_order_amount,
            max_discount_amount=data.max_discount_amount,
            usage_limit=data.usage_limit,
            valid_until=data.valid_until,
            is_active=data.is_active,
        )
        self.db.add(coupon)
        await self.db.commit()
        await self.db.refresh(coupon)
        return CouponResponse.model_validate(coupon)
