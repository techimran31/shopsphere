"""Repository for Wishlist and WishlistItem."""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Wishlist, WishlistItem
from app.models.product import Product
from app.repositories.base import BaseRepository


class WishlistRepository(BaseRepository[Wishlist]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Wishlist, db)

    async def get_or_create_for_user(self, user_id: int) -> Wishlist:
        stmt = (
            select(Wishlist)
            .options(
                selectinload(Wishlist.items)
                .selectinload(WishlistItem.product)
                .selectinload(Product.inventory)
            )
            .where(Wishlist.user_id == user_id)
            .execution_options(populate_existing=True)
        )
        result = await self.db.execute(stmt)
        wishlist = result.scalar_one_or_none()
        if not wishlist:
            wishlist = Wishlist(user_id=user_id)
            self.db.add(wishlist)
            await self.db.flush()
            await self.db.refresh(wishlist)
            wishlist.items = []
        return wishlist

    async def get_item(self, wishlist_id: int, item_id: int) -> Optional[WishlistItem]:
        stmt = select(WishlistItem).where(WishlistItem.id == item_id, WishlistItem.wishlist_id == wishlist_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_item_by_product(self, wishlist_id: int, product_id: int) -> Optional[WishlistItem]:
        stmt = select(WishlistItem).where(
            WishlistItem.wishlist_id == wishlist_id, WishlistItem.product_id == product_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
