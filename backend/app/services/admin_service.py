"""Admin dashboard analytics, customer management, inventory, and coupon management."""

import asyncio
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions.custom_exceptions import NotFoundException
from app.middleware.decorators import monitor_execution_time
from app.models.order import Coupon, Order, OrderItem
from app.models.product import Category, Inventory, Product
from app.models.user import Role, User
from app.schemas.admin import (
    AdminCustomerResponse,
    AdminDashboardResponse,
    ChartSeriesPoint,
    DashboardKPIs,
    InventoryItemResponse,
    InventoryUpdateRequest,
)


class AdminService:
    """Aggregates analytics and manages admin operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @monitor_execution_time("admin.dashboard")
    async def get_dashboard(self) -> AdminDashboardResponse:
        # Aggregate KPIs
        rev_stmt = select(func.coalesce(func.sum(Order.total_amount), 0)).where(Order.status != "Cancelled")
        total_orders_stmt = select(func.count(Order.id))
        pending_orders_stmt = select(func.count(Order.id)).where(Order.status == "Pending")
        total_products_stmt = select(func.count(Product.id))
        low_stock_stmt = select(func.count(Inventory.id)).where(
            Inventory.stock_quantity <= Inventory.low_stock_threshold
        )
        customers_stmt = (
            select(func.count(User.id))
            .join(Role, User.role_id == Role.id)
            .where(Role.name == "customer")
        )

        # Execute sequentially on the single async session (SQLAlchemy AsyncSession is not concurrent-safe per session)
        total_revenue = Decimal(str((await self.db.execute(rev_stmt)).scalar_one() or 0)).quantize(Decimal("0.01"))
        total_orders = int((await self.db.execute(total_orders_stmt)).scalar_one() or 0)
        pending_orders = int((await self.db.execute(pending_orders_stmt)).scalar_one() or 0)
        total_products = int((await self.db.execute(total_products_stmt)).scalar_one() or 0)
        low_stock_products = int((await self.db.execute(low_stock_stmt)).scalar_one() or 0)
        total_customers = int((await self.db.execute(customers_stmt)).scalar_one() or 0)

        # Fetch orders for monthly & weekly chart aggregation (DB-agnostic Python aggregation works on both MySQL & SQLite)
        orders_res = await self.db.execute(
            select(Order).where(Order.status != "Cancelled").order_by(Order.created_at.asc())
        )
        orders = list(orders_res.scalars().all())

        monthly_map: Dict[str, Dict[str, float]] = defaultdict(lambda: {"rev": 0.0, "cnt": 0})
        for o in orders:
            key = o.created_at.strftime("%b %Y")
            monthly_map[key]["rev"] += float(o.total_amount)
            monthly_map[key]["cnt"] += 1

        monthly_sales = [
            ChartSeriesPoint(label=k, value=round(v["rev"], 2), count=int(v["cnt"]))
            for k, v in list(monthly_map.items())[-6:]
        ]

        # Weekly orders (last 7 days)
        today = datetime.now(timezone.utc).replace(tzinfo=None).date()
        weekly_map: Dict[str, Dict[str, float]] = {}
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            weekly_map[d.strftime("%a %d")] = {"rev": 0.0, "cnt": 0}
        for o in orders:
            d_label = o.created_at.date().strftime("%a %d")
            if d_label in weekly_map:
                weekly_map[d_label]["rev"] += float(o.total_amount)
                weekly_map[d_label]["cnt"] += 1
        weekly_orders = [
            ChartSeriesPoint(label=k, value=round(v["rev"], 2), count=int(v["cnt"]))
            for k, v in weekly_map.items()
        ]

        # Best-selling products
        best_res = await self.db.execute(
            select(Product.name, Product.sales_count, Product.price)
            .order_by(Product.sales_count.desc())
            .limit(5)
        )
        best_selling_products = [
            ChartSeriesPoint(label=name[:24], value=float(sales), count=int(sales))
            for name, sales, _ in best_res.all()
        ]

        # Category-wise sales
        cat_res = await self.db.execute(
            select(Category.name, func.coalesce(func.sum(OrderItem.line_total), 0), func.coalesce(func.sum(OrderItem.quantity), 0))
            .join(Product, Product.category_id == Category.id)
            .join(OrderItem, OrderItem.product_id == Product.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status != "Cancelled")
            .group_by(Category.id, Category.name)
            .order_by(func.sum(OrderItem.line_total).desc())
        )
        category_sales = [
            ChartSeriesPoint(label=name, value=round(float(rev), 2), count=int(qty))
            for name, rev, qty in cat_res.all()
        ]

        return AdminDashboardResponse(
            kpis=DashboardKPIs(
                total_revenue=total_revenue,
                total_orders=total_orders,
                total_customers=total_customers,
                total_products=total_products,
                pending_orders=pending_orders,
                low_stock_products=low_stock_products,
            ),
            monthly_sales=monthly_sales,
            weekly_orders=weekly_orders,
            best_selling_products=best_selling_products,
            category_sales=category_sales,
        )

    async def list_customers(self, search: Optional[str] = None) -> List[AdminCustomerResponse]:
        stmt = (
            select(User)
            .join(Role, User.role_id == Role.id)
            .options(selectinload(User.orders))
            .where(Role.name == "customer")
            .order_by(User.created_at.desc())
        )
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where((User.full_name.ilike(term)) | (User.email.ilike(term)))

        users = list((await self.db.execute(stmt)).scalars().all())
        out: List[AdminCustomerResponse] = []
        for u in users:
            valid_orders = [o for o in u.orders if o.status != "Cancelled"]
            spent = sum((o.total_amount for o in valid_orders), Decimal("0.00")).quantize(Decimal("0.01"))
            out.append(
                AdminCustomerResponse(
                    id=u.id,
                    full_name=u.full_name,
                    email=u.email,
                    phone=u.phone,
                    is_active=u.is_active,
                    orders_count=len(u.orders),
                    total_spent=spent,
                    created_at=u.created_at,
                )
            )
        return out

    async def toggle_customer_status(self, user_id: int, is_active: bool) -> AdminCustomerResponse:
        stmt = select(User).options(selectinload(User.orders)).where(User.id == user_id)
        user = (await self.db.execute(stmt)).scalar_one_or_none()
        if not user:
            raise NotFoundException("Customer", user_id)
        user.is_active = is_active
        await self.db.commit()
        valid_orders = [o for o in user.orders if o.status != "Cancelled"]
        spent = sum((o.total_amount for o in valid_orders), Decimal("0.00")).quantize(Decimal("0.01"))
        return AdminCustomerResponse(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            phone=user.phone,
            is_active=user.is_active,
            orders_count=len(user.orders),
            total_spent=spent,
            created_at=user.created_at,
        )

    async def list_inventory(self, low_stock_only: bool = False) -> List[InventoryItemResponse]:
        stmt = (
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.inventory))
            .order_by(Product.id.asc())
        )
        products = list((await self.db.execute(stmt)).scalars().all())
        items: List[InventoryItemResponse] = []
        for p in products:
            qty = p.inventory.stock_quantity if p.inventory else 0
            thresh = p.inventory.low_stock_threshold if p.inventory else 10
            is_low = qty <= thresh
            if low_stock_only and not is_low:
                continue
            items.append(
                InventoryItemResponse(
                    product_id=p.id,
                    product_name=p.name,
                    sku=p.sku,
                    category_name=p.category.name if p.category else "Uncategorized",
                    price=p.price,
                    stock_quantity=qty,
                    low_stock_threshold=thresh,
                    is_low_stock=is_low,
                )
            )
        return items

    async def update_inventory(self, product_id: int, data: InventoryUpdateRequest) -> InventoryItemResponse:
        stmt = (
            select(Product)
            .options(selectinload(Product.category), selectinload(Product.inventory))
            .where(Product.id == product_id)
        )
        product = (await self.db.execute(stmt)).scalar_one_or_none()
        if not product:
            raise NotFoundException("Product", product_id)

        if not product.inventory:
            inv = Inventory(
                product_id=product.id,
                stock_quantity=data.stock_quantity,
                low_stock_threshold=data.low_stock_threshold if data.low_stock_threshold is not None else 10,
            )
            self.db.add(inv)
            await self.db.flush()
            product.inventory = inv
        else:
            product.inventory.stock_quantity = data.stock_quantity
            if data.low_stock_threshold is not None:
                product.inventory.low_stock_threshold = data.low_stock_threshold

        await self.db.commit()
        qty = product.inventory.stock_quantity
        thresh = product.inventory.low_stock_threshold
        return InventoryItemResponse(
            product_id=product.id,
            product_name=product.name,
            sku=product.sku,
            category_name=product.category.name if product.category else "Uncategorized",
            price=product.price,
            stock_quantity=qty,
            low_stock_threshold=thresh,
            is_low_stock=qty <= thresh,
        )

    async def delete_coupon(self, coupon_id: int) -> dict:
        res = await self.db.execute(select(Coupon).where(Coupon.id == coupon_id))
        coupon = res.scalar_one_or_none()
        if not coupon:
            raise NotFoundException("Coupon", coupon_id)
        await self.db.delete(coupon)
        await self.db.commit()
        return {"message": "Coupon deleted."}
