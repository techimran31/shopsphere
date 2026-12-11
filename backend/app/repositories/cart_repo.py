"""Repository for Cart and CartItem."""

from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.repositories.base import BaseRepository


class CartRepository(BaseRepository[Cart]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Cart, db)

    async def get_or_create_for_user(self, user_id: int) -> Cart:
        stmt = (
            select(Cart)
            .options(
                selectinload(Cart.items)
                .selectinload(CartItem.product)
                .selectinload(Product.inventory)
            )
            .where(Cart.user_id == user_id)
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        cart = result.scalar_one_or_none()
        if not cart:
            cart = Cart(user_id=user_id)
            self.db.add(cart)
            await self.db.flush()
            await self.db.refresh(cart)
            cart.items = []
        return cart

    async def get_item(self, cart_id: int, item_id: int) -> Optional[CartItem]:
        stmt = (
            select(CartItem)
            .options(selectinload(CartItem.product).selectinload(Product.inventory))
            .where(CartItem.id == item_id, CartItem.cart_id == cart_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_item_by_product(self, cart_id: int, product_id: int) -> Optional[CartItem]:
        stmt = select(CartItem).where(CartItem.cart_id == cart_id, CartItem.product_id == product_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def clear_cart(self, cart_id: int) -> None:
        await self.db.execute(delete(CartItem).where(CartItem.cart_id == cart_id))
        await self.db.flush()
