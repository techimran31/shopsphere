"""Wishlist service layer."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.custom_exceptions import ConflictException, NotFoundException
from app.models.cart import WishlistItem
from app.repositories.product_repo import ProductRepository
from app.repositories.wishlist_repo import WishlistRepository
from app.schemas.cart import CartItemAddRequest
from app.schemas.wishlist import WishlistItemResponse, WishlistResponse
from app.services.cart_service import CartService


class WishlistService:
    """Handles wishlist operations and moving items to cart."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.wishlist_repo = WishlistRepository(db)
        self.product_repo = ProductRepository(db)

    async def get_wishlist(self, user_id: int) -> WishlistResponse:
        wishlist = await self.wishlist_repo.get_or_create_for_user(user_id)
        await self.db.commit()

        items = [
            WishlistItemResponse(
                id=item.id,
                product_id=item.product.id,
                product_name=item.product.name,
                brand=item.product.brand,
                image_url=item.product.image_url,
                price=item.product.price,
                discount_percent=item.product.discount_percent,
                discounted_price=item.product.discounted_price,
                stock_quantity=item.product.stock_quantity,
                in_stock=item.product.stock_quantity > 0,
                added_at=item.added_at,
            )
            for item in wishlist.items
            if item.product
        ]
        return WishlistResponse(id=wishlist.id, items=items, count=len(items))

    async def add_to_wishlist(self, user_id: int, product_id: int) -> WishlistResponse:
        product = await self.product_repo.get_by_id_full(product_id)
        if not product or not product.is_active:
            raise NotFoundException("Product", product_id)

        wishlist = await self.wishlist_repo.get_or_create_for_user(user_id)
        existing = await self.wishlist_repo.get_item_by_product(wishlist.id, product_id)
        if existing:
            raise ConflictException("Product is already in your wishlist.")

        self.db.add(WishlistItem(wishlist_id=wishlist.id, product_id=product_id))
        await self.db.commit()
        return await self.get_wishlist(user_id)

    async def remove_from_wishlist(self, user_id: int, item_id: int) -> WishlistResponse:
        wishlist = await self.wishlist_repo.get_or_create_for_user(user_id)
        item = await self.wishlist_repo.get_item(wishlist.id, item_id)
        if not item:
            # Also allow removing by product_id for convenience
            item = await self.wishlist_repo.get_item_by_product(wishlist.id, item_id)
        if not item:
            raise NotFoundException("Wishlist item", item_id)

        await self.db.delete(item)
        await self.db.commit()
        return await self.get_wishlist(user_id)

    async def move_to_cart(self, user_id: int, item_id: int) -> WishlistResponse:
        wishlist = await self.wishlist_repo.get_or_create_for_user(user_id)
        item = await self.wishlist_repo.get_item(wishlist.id, item_id)
        if not item:
            raise NotFoundException("Wishlist item", item_id)

        cart_service = CartService(self.db)
        await cart_service.add_item(user_id, CartItemAddRequest(product_id=item.product_id, quantity=1))

        await self.db.delete(item)
        await self.db.commit()
        return await self.get_wishlist(user_id)
