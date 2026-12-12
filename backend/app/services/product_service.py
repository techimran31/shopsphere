"""Product, category, inventory, and review service layer."""

import math
import re
import uuid
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.exceptions.custom_exceptions import (
    ConflictException,
    NotFoundException,
    ValidationException,
)
from app.models.product import Category, Inventory, Product, Review
from app.repositories.product_repo import CategoryRepository, ProductRepository
from app.schemas.product import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    PaginatedProductsResponse,
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    ReviewCreate,
    ReviewResponse,
)

settings = get_settings()
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".svg"}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or f"item-{uuid.uuid4().hex[:6]}"


def to_product_response(product: Product) -> ProductResponse:
    stock = product.inventory.stock_quantity if product.inventory else 0
    return ProductResponse(
        id=product.id,
        category_id=product.category_id,
        category_name=product.category.name if product.category else None,
        category_slug=product.category.slug if product.category else None,
        seller_id=product.seller_id,
        seller_name=product.seller.full_name if product.seller else None,
        name=product.name,
        slug=product.slug,
        sku=product.sku,
        description=product.description,
        brand=product.brand,
        price=product.price,
        discount_percent=product.discount_percent,
        discounted_price=product.discounted_price,
        stock_quantity=stock,
        in_stock=stock > 0,
        image_url=product.image_url,
        average_rating=product.average_rating,
        review_count=product.review_count,
        sales_count=product.sales_count,
        is_featured=product.is_featured,
        is_trending=product.is_trending,
        is_active=product.is_active,
        created_at=product.created_at,
    )


class ProductService:
    """Business logic for products, categories, image uploads, and reviews."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.product_repo = ProductRepository(db)
        self.category_repo = CategoryRepository(db)

    # --- Categories ---
    async def list_categories(self, include_inactive: bool = False) -> List[CategoryResponse]:
        rows = await self.category_repo.list_with_counts(include_inactive=include_inactive)
        return [
            CategoryResponse(
                id=cat.id,
                name=cat.name,
                slug=cat.slug,
                description=cat.description,
                image_url=cat.image_url,
                is_active=cat.is_active,
                product_count=count,
            )
            for cat, count in rows
        ]

    async def create_category(self, data: CategoryCreate) -> CategoryResponse:
        if await self.category_repo.get_by_name(data.name):
            raise ConflictException(f"Category '{data.name}' already exists.")
        slug = slugify(data.name)
        if await self.category_repo.get_by_slug(slug):
            slug = f"{slug}-{uuid.uuid4().hex[:4]}"

        cat = Category(
            name=data.name.strip(),
            slug=slug,
            description=data.description,
            image_url=data.image_url,
            is_active=data.is_active,
        )
        await self.category_repo.create(cat)
        await self.db.commit()
        return CategoryResponse(
            id=cat.id,
            name=cat.name,
            slug=cat.slug,
            description=cat.description,
            image_url=cat.image_url,
            is_active=cat.is_active,
            product_count=0,
        )

    async def update_category(self, category_id: int, data: CategoryUpdate) -> CategoryResponse:
        cat = await self.category_repo.get_by_id(category_id)
        if not cat:
            raise NotFoundException("Category", category_id)
        updates = data.model_dump(exclude_unset=True)
        if "name" in updates and updates["name"]:
            existing = await self.category_repo.get_by_name(updates["name"])
            if existing and existing.id != category_id:
                raise ConflictException(f"Category '{updates['name']}' already exists.")
            updates["slug"] = slugify(updates["name"])
        await self.category_repo.update_fields(cat, **updates)
        await self.db.commit()
        return CategoryResponse(
            id=cat.id,
            name=cat.name,
            slug=cat.slug,
            description=cat.description,
            image_url=cat.image_url,
            is_active=cat.is_active,
            product_count=0,
        )

    async def delete_category(self, category_id: int) -> Dict[str, str]:
        cat = await self.category_repo.get_by_id(category_id)
        if not cat:
            raise NotFoundException("Category", category_id)
        await self.category_repo.delete(cat)
        await self.db.commit()
        return {"message": "Category deleted."}

    # --- Products ---
    async def list_products(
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
    ) -> PaginatedProductsResponse:
        products, total = await self.product_repo.search_products(
            search=search,
            category_id=category_id,
            category_slug=category_slug,
            min_price=min_price,
            max_price=max_price,
            featured=featured,
            trending=trending,
            in_stock_only=in_stock_only,
            include_inactive=include_inactive,
            sort_by=sort_by,
            page=page,
            page_size=page_size,
        )
        total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
        return PaginatedProductsResponse(
            items=[to_product_response(p) for p in products],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def get_product(self, product_id: int) -> ProductResponse:
        product = await self.product_repo.get_by_id_full(product_id)
        if not product:
            raise NotFoundException("Product", product_id)
        return to_product_response(product)

    async def create_product(self, data: ProductCreate, seller_id: Optional[int] = None) -> ProductResponse:
        category = await self.category_repo.get_by_id(data.category_id)
        if not category:
            raise NotFoundException("Category", data.category_id)

        if await self.product_repo.get_by_sku(data.sku):
            raise ConflictException(f"Product with SKU '{data.sku}' already exists.")

        slug = slugify(data.name)
        if await self.product_repo.get_by_slug(slug):
            slug = f"{slug}-{uuid.uuid4().hex[:5]}"

        product = Product(
            category_id=data.category_id,
            seller_id=seller_id,
            name=data.name.strip(),
            slug=slug,
            sku=data.sku.strip().upper(),
            description=data.description.strip(),
            brand=data.brand.strip(),
            price=data.price,
            discount_percent=data.discount_percent,
            image_url=data.image_url,
            is_featured=data.is_featured,
            is_trending=data.is_trending,
            is_active=data.is_active,
        )
        await self.product_repo.create(product)

        inventory = Inventory(
            product_id=product.id,
            stock_quantity=data.stock_quantity,
            low_stock_threshold=data.low_stock_threshold,
        )
        self.db.add(inventory)
        await self.db.commit()

        loaded = await self.product_repo.get_by_id_full(product.id)
        return to_product_response(loaded)

    async def update_product(self, product_id: int, data: ProductUpdate) -> ProductResponse:
        product = await self.product_repo.get_by_id_full(product_id)
        if not product:
            raise NotFoundException("Product", product_id)

        updates = data.model_dump(exclude_unset=True)
        stock_quantity = updates.pop("stock_quantity", None)
        low_stock_threshold = updates.pop("low_stock_threshold", None)

        if "category_id" in updates:
            if not await self.category_repo.get_by_id(updates["category_id"]):
                raise NotFoundException("Category", updates["category_id"])

        if "sku" in updates:
            existing_sku = await self.product_repo.get_by_sku(updates["sku"])
            if existing_sku and existing_sku.id != product_id:
                raise ConflictException(f"SKU '{updates['sku']}' is already in use.")

        if updates:
            await self.product_repo.update_fields(product, **updates)

        if stock_quantity is not None or low_stock_threshold is not None:
            if not product.inventory:
                inv = Inventory(
                    product_id=product.id,
                    stock_quantity=stock_quantity or 0,
                    low_stock_threshold=low_stock_threshold or 10,
                )
                self.db.add(inv)
            else:
                if stock_quantity is not None:
                    product.inventory.stock_quantity = stock_quantity
                if low_stock_threshold is not None:
                    product.inventory.low_stock_threshold = low_stock_threshold

        await self.db.commit()
        loaded = await self.product_repo.get_by_id_full(product.id)
        return to_product_response(loaded)

    async def delete_product(self, product_id: int) -> Dict[str, str]:
        product = await self.product_repo.get_by_id_full(product_id)
        if not product:
            raise NotFoundException("Product", product_id)
        await self.product_repo.delete(product)
        await self.db.commit()
        return {"message": "Product deleted successfully."}

    async def save_product_image(self, file: UploadFile) -> str:
        if not file.filename:
            raise ValidationException("No image file provided.")
        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise ValidationException(
                f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTENSIONS))}"
            )

        content = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(content) > max_bytes:
            raise ValidationException(f"Image exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit.")
        if len(content) == 0:
            raise ValidationException("Uploaded image file is empty.")

        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{uuid.uuid4().hex}{ext}"
        dest = upload_dir / filename
        dest.write_bytes(content)
        return f"/uploads/{filename}"

    # --- Reviews ---
    async def list_reviews(self, product_id: int) -> List[ReviewResponse]:
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product", product_id)
        reviews = await self.product_repo.list_reviews(product_id)
        return [
            ReviewResponse(
                id=r.id,
                product_id=r.product_id,
                user_id=r.user_id,
                user_name=r.user.full_name if r.user else "Customer",
                rating=r.rating,
                title=r.title,
                comment=r.comment,
                created_at=r.created_at,
            )
            for r in reviews
        ]

    async def add_or_update_review(self, product_id: int, user_id: int, data: ReviewCreate) -> ReviewResponse:
        product = await self.product_repo.get_by_id_full(product_id)
        if not product:
            raise NotFoundException("Product", product_id)

        existing = await self.product_repo.get_user_review(product_id, user_id)
        if existing:
            existing.rating = data.rating
            existing.title = data.title
            existing.comment = data.comment
            review = existing
        else:
            review = Review(
                product_id=product_id,
                user_id=user_id,
                rating=data.rating,
                title=data.title,
                comment=data.comment,
            )
            self.db.add(review)

        await self.db.flush()
        await self.product_repo.recalculate_rating(product)
        await self.db.commit()
        await self.db.refresh(review)

        reviews = await self.product_repo.list_reviews(product_id)
        matched = next((r for r in reviews if r.id == review.id), review)
        return ReviewResponse(
            id=matched.id,
            product_id=matched.product_id,
            user_id=matched.user_id,
            user_name=matched.user.full_name if getattr(matched, "user", None) else "You",
            rating=matched.rating,
            title=matched.title,
            comment=matched.comment,
            created_at=matched.created_at,
        )
