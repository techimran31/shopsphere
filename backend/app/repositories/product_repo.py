"""Repository for categories, products, inventory, and reviews."""

from decimal import Decimal
from typing import List, Optional, Tuple

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Category, Inventory, Product, Review
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Category, db)

    async def get_by_slug(self, slug: str) -> Optional[Category]:
        result = await self.db.execute(select(Category).where(Category.slug == slug))
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str) -> Optional[Category]:
        result = await self.db.execute(select(Category).where(func.lower(Category.name) == name.lower().strip()))
        return result.scalar_one_or_none()

    async def list_with_counts(self, include_inactive: bool = False) -> List[Tuple[Category, int]]:
        stmt = (
            select(Category, func.count(Product.id).label("product_count"))
            .outerjoin(Product, (Product.category_id == Category.id) & (Product.is_active.is_(True)))
            .group_by(Category.id)
            .order_by(Category.name.asc())
        )
        if not include_inactive:
            stmt = stmt.where(Category.is_active.is_(True))
        result = await self.db.execute(stmt)
        return list(result.all())


class ProductRepository(BaseRepository[Product]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Product, db)

    async def get_by_id_full(self, product_id: int) -> Optional[Product]:
        stmt = (
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.inventory), selectinload(Product.seller))
            .where(Product.id == product_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_seller(self, seller_id: int) -> List[Product]:
        stmt = (
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.inventory), selectinload(Product.seller))
            .where(Product.seller_id == seller_id)
            .order_by(Product.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_sku(self, sku: str) -> Optional[Product]:
        result = await self.db.execute(select(Product).where(Product.sku == sku.strip()))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Product]:
        result = await self.db.execute(select(Product).where(Product.slug == slug))
        return result.scalar_one_or_none()

    async def search_products(
        self,
        *,
        search: Optional[str] = None,
        category_id: Optional[int] = None,
        category_slug: Optional[str] = None,
        min_price: Optional[Decimal] = None,
        max_price: Optional[Decimal] = None,
        featured: Optional[bool] = None,
        trending: Optional[bool] = None,
        in_stock_only: bool = False,
        include_inactive: bool = False,
        sort_by: str = "newest",
        page: int = 1,
        page_size: int = 12,
    ) -> Tuple[List[Product], int]:
        stmt = (
            select(Product)
            .join(Category, Product.category_id == Category.id)
            .outerjoin(Inventory, Inventory.product_id == Product.id)
            .options(selectinload(Product.category), selectinload(Product.inventory))
        )

        if not include_inactive:
            stmt = stmt.where(Product.is_active.is_(True), Category.is_active.is_(True))

        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Product.name.ilike(term),
                    Product.description.ilike(term),
                    Product.brand.ilike(term),
                    Category.name.ilike(term),
                )
            )

        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        if category_slug:
            stmt = stmt.where(Category.slug == category_slug.strip())

        effective_price = Product.price * (1 - Product.discount_percent / 100)
        if min_price is not None:
            stmt = stmt.where(effective_price >= min_price)
        if max_price is not None:
            stmt = stmt.where(effective_price <= max_price)

        if featured is not None:
            stmt = stmt.where(Product.is_featured.is_(featured))
        if trending is not None:
            stmt = stmt.where(Product.is_trending.is_(trending))
        if in_stock_only:
            stmt = stmt.where(Inventory.stock_quantity > 0)

        # Total count before pagination
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = int((await self.db.execute(count_stmt)).scalar_one() or 0)

        # Sorting
        sort_map = {
            "price_asc": asc(effective_price),
            "price_desc": desc(effective_price),
            "popularity": desc(Product.sales_count),
            "rating": desc(Product.average_rating),
            "newest": desc(Product.created_at),
        }
        order_clause = sort_map.get(sort_by, desc(Product.created_at))
        stmt = stmt.order_by(order_clause, desc(Product.id))

        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        result = await self.db.execute(stmt)
        return list(result.scalars().all()), total

    async def list_reviews(self, product_id: int) -> List[Review]:
        stmt = (
            select(Review)
            .options(selectinload(Review.user))
            .where(Review.product_id == product_id)
            .order_by(Review.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_user_review(self, product_id: int, user_id: int) -> Optional[Review]:
        stmt = select(Review).where(Review.product_id == product_id, Review.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def recalculate_rating(self, product: Product) -> None:
        stmt = select(
            func.coalesce(func.avg(Review.rating), 0),
            func.count(Review.id),
        ).where(Review.product_id == product.id)
        avg_val, count_val = (await self.db.execute(stmt)).one()
        product.average_rating = Decimal(str(round(float(avg_val), 2)))
        product.review_count = int(count_val or 0)
        await self.db.flush()
