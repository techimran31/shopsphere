"""Shopping cart service with authoritative server-side totals and stock checks."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.exceptions.custom_exceptions import (
    InsufficientStockException,
    NotFoundException,
    ValidationException,
)
from app.models.cart import Cart, CartItem
from app.models.order import Coupon
from app.repositories.cart_repo import CartRepository
from app.repositories.product_repo import ProductRepository
from app.schemas.cart import CartItemAddRequest, CartItemResponse, CartItemUpdateRequest, CartResponse

settings = get_settings()


async def evaluate_coupon_and_totals(
    db: AsyncSession,
    subtotal: Decimal,
    coupon_code: Optional[str] = None,
) -> Tuple[Optional[Coupon], Decimal, Decimal, Decimal, Optional[str]]:
    """
    Compute (coupon_obj, discount_amount, shipping_fee, total_amount, coupon_message).
    Single source of truth used by both Cart preview and Order placement.
    """
    discount_amount = Decimal("0.00")
    coupon_obj: Optional[Coupon] = None
    coupon_message: Optional[str] = None

    if coupon_code and coupon_code.strip():
        code = coupon_code.strip().upper()
        result = await db.execute(select(Coupon).where(Coupon.code == code))
        coupon = result.scalar_one_or_none()
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        if not coupon or not coupon.is_active:
            raise ValidationException(f"Coupon '{code}' is invalid or inactive.")
        if coupon.valid_from and coupon.valid_from > now:
            raise ValidationException(f"Coupon '{code}' is not active yet.")
        if coupon.valid_until and coupon.valid_until < now:
            raise ValidationException(f"Coupon '{code}' has expired.")
        if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
            raise ValidationException(f"Coupon '{code}' has reached its usage limit.")
        if subtotal < coupon.min_order_amount:
            raise ValidationException(
                f"Minimum order of Rs. {coupon.min_order_amount:.2f} required for coupon '{code}'."
            )

        if coupon.discount_type == "percentage":
            discount_amount = (subtotal * coupon.discount_value / Decimal("100.00")).quantize(Decimal("0.01"))
            if coupon.max_discount_amount is not None:
                discount_amount = min(discount_amount, coupon.max_discount_amount)
        else:
            discount_amount = min(coupon.discount_value, subtotal).quantize(Decimal("0.01"))

        coupon_obj = coupon
        coupon_message = f"Coupon '{code}' applied (-Rs. {discount_amount:.2f})"

    after_discount = max(Decimal("0.00"), subtotal - discount_amount)
    threshold = Decimal(str(settings.FREE_SHIPPING_THRESHOLD))
    flat_fee = Decimal(str(settings.FLAT_SHIPPING_FEE))
    shipping_fee = Decimal("0.00") if (after_discount == 0 or after_discount >= threshold) else flat_fee
    total_amount = (after_discount + shipping_fee).quantize(Decimal("0.01"))
    return coupon_obj, discount_amount, shipping_fee, total_amount, coupon_message


class CartService:
    """Manages database-backed shopping cart operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.cart_repo = CartRepository(db)
        self.product_repo = ProductRepository(db)

    def _build_cart_response(
        self,
        cart: Cart,
        discount_amount: Decimal = Decimal("0.00"),
        shipping_fee: Decimal = Decimal("0.00"),
        total_amount: Decimal = Decimal("0.00"),
        applied_coupon: Optional[str] = None,
        coupon_message: Optional[str] = None,
        subtotal: Decimal = Decimal("0.00"),
    ) -> CartResponse:
        items_out = []
        total_qty = 0
        for item in cart.items:
            p = item.product
            if not p:
                continue
            unit_disc = p.discounted_price
            line_total = (unit_disc * item.quantity).quantize(Decimal("0.01"))
            total_qty += item.quantity
            items_out.append(
                CartItemResponse(
                    id=item.id,
                    product_id=p.id,
                    product_name=p.name,
                    product_slug=p.slug,
                    brand=p.brand,
                    image_url=p.image_url,
                    unit_price=p.price,
                    discounted_price=unit_disc,
                    discount_percent=p.discount_percent,
                    quantity=item.quantity,
                    line_total=line_total,
                    stock_available=p.stock_quantity,
                )
            )
        return CartResponse(
            id=cart.id,
            items=items_out,
            item_count=total_qty,
            subtotal=subtotal,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            applied_coupon=applied_coupon,
            coupon_message=coupon_message,
            free_shipping_threshold=Decimal(str(settings.FREE_SHIPPING_THRESHOLD)),
        )

    async def get_cart(self, user_id: int, coupon_code: Optional[str] = None) -> CartResponse:
        cart = await self.cart_repo.get_or_create_for_user(user_id)
        await self.db.commit()

        subtotal = sum(
            (item.product.discounted_price * item.quantity for item in cart.items if item.product),
            Decimal("0.00"),
        ).quantize(Decimal("0.01"))

        coupon_obj, discount_amount, shipping_fee, total_amount, coupon_msg = await evaluate_coupon_and_totals(
            self.db, subtotal, coupon_code
        )
        return self._build_cart_response(
            cart=cart,
            subtotal=subtotal,
            discount_amount=discount_amount,
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            applied_coupon=coupon_obj.code if coupon_obj else None,
            coupon_message=coupon_msg,
        )

    async def add_item(self, user_id: int, data: CartItemAddRequest) -> CartResponse:
        product = await self.product_repo.get_by_id_full(data.product_id)
        if not product or not product.is_active:
            raise NotFoundException("Product", data.product_id)

        available = product.stock_quantity
        cart = await self.cart_repo.get_or_create_for_user(user_id)
        existing = await self.cart_repo.get_item_by_product(cart.id, data.product_id)

        desired_qty = (existing.quantity if existing else 0) + data.quantity
        if desired_qty > available:
            raise InsufficientStockException(product.name, available, desired_qty)

        if existing:
            existing.quantity = desired_qty
        else:
            self.db.add(CartItem(cart_id=cart.id, product_id=data.product_id, quantity=data.quantity))

        await self.db.commit()
        return await self.get_cart(user_id)

    async def update_item(self, user_id: int, item_id: int, data: CartItemUpdateRequest) -> CartResponse:
        cart = await self.cart_repo.get_or_create_for_user(user_id)
        item = await self.cart_repo.get_item(cart.id, item_id)
        if not item:
            raise NotFoundException("Cart item", item_id)

        available = item.product.stock_quantity if item.product else 0
        if data.quantity > available:
            raise InsufficientStockException(
                item.product.name if item.product else "Product", available, data.quantity
            )

        item.quantity = data.quantity
        await self.db.commit()
        return await self.get_cart(user_id)

    async def remove_item(self, user_id: int, item_id: int) -> CartResponse:
        cart = await self.cart_repo.get_or_create_for_user(user_id)
        item = await self.cart_repo.get_item(cart.id, item_id)
        if not item:
            raise NotFoundException("Cart item", item_id)

        await self.db.delete(item)
        await self.db.commit()
        return await self.get_cart(user_id)
