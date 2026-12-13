"""Idempotent database seeder for ShopSphere."""

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Coupon, Order, OrderItem, OrderStatusHistory, Payment
from app.models.product import Category, Inventory, Product, Review
from app.models.user import Address, Role, User
from app.utils.security import hash_password

logger = logging.getLogger("shopsphere.seed")

async def seed_database(db: AsyncSession) -> None:
    """Populate initial roles, users, categories, products, coupons, and sample orders if empty."""
    roles_data = [
        ("admin", "Platform administrator with full management access"),
        ("seller", "Registered seller who can list and manage products"),
        ("customer", "Registered shopper account"),
    ]
    role_map = {}
    for name, desc in roles_data:
        res = await db.execute(select(Role).where(Role.name == name))
        role = res.scalar_one_or_none()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            await db.flush()
        role_map[name] = role

    admin_res = await db.execute(select(User).where(User.email == "admin@shopsphere.com"))
    admin_user = admin_res.scalar_one_or_none()
    if not admin_user:
        admin_user = User(
            role_id=role_map["admin"].id,
            full_name="ShopSphere Admin",
            email="admin@shopsphere.com",
            phone="+91-9876543210",
            password_hash=hash_password("Admin@123"),
            is_active=True,
        )
        db.add(admin_user)
        await db.flush()

    cust_res = await db.execute(select(User).where(User.email == "customer@shopsphere.com"))
    customer_user = cust_res.scalar_one_or_none()
    if not customer_user:
        customer_user = User(
            role_id=role_map["customer"].id,
            full_name="Aarav Sharma",
            email="customer@shopsphere.com",
            phone="+91-9820012345",
            password_hash=hash_password("Customer@123"),
            is_active=True,
        )
        db.add(customer_user)
        await db.flush()
        db.add(
            Address(
                user_id=customer_user.id,
                label="Home",
                recipient_name="Aarav Sharma",
                phone="+91-9820012345",
                street_line1="402 Emerald Heights, MG Road",
                street_line2="Indiranagar",
                city="Bengaluru",
                state="Karnataka",
                postal_code="560038",
                country="India",
                is_default=True,
            )
        )

    seller_res = await db.execute(select(User).where(User.email == "seller@shopsphere.com"))
    seller_user = seller_res.scalar_one_or_none()
    if not seller_user:
        seller_user = User(
            role_id=role_map["seller"].id,
            full_name="ShopSphere Seller",
            email="seller@shopsphere.com",
            phone="+91-9811122233",
            password_hash=hash_password("Seller@123"),
            is_active=True,
        )
        db.add(seller_user)
        await db.flush()

    cat_count = (await db.execute(select(func.count(Category.id)))).scalar_one()
    categories_seed = [
        ("Electronics", "electronics", "Smart devices, audio gear, wearables, and modern tech essentials.", "/assets/images/cat-electronics.svg"),
        ("Fashion", "fashion", "Curated apparel, footwear, and everyday wardrobe staples.", "/assets/images/cat-fashion.svg"),
        ("Home & Living", "home-living", "Minimalist decor, smart lighting, and cozy home upgrades.", "/assets/images/cat-home.svg"),
        ("Beauty", "beauty", "Clean skincare, grooming essentials, and botanical self-care.", "/assets/images/cat-beauty.svg"),
        ("Sports", "sports", "Performance fitness gear, hydration, and outdoor equipment.", "/assets/images/cat-sports.svg"),
        ("Accessories", "accessories", "Everyday carry, leather goods, backpacks, and tech sleeves.", "/assets/images/cat-accessories.svg"),
    ]
    cat_map = {}
    for name, slug, desc, img in categories_seed:
        res = await db.execute(select(Category).where(Category.slug == slug))
        cat = res.scalar_one_or_none()
        if not cat:
            cat = Category(name=name, slug=slug, description=desc, image_url=img, is_active=True)
            db.add(cat)
            await db.flush()
        cat_map[slug] = cat

    prod_count = (await db.execute(select(func.count(Product.id)))).scalar_one()
    if prod_count == 0:
        products_seed = [
            ("electronics", "AeroPulse ANC Wireless Headphones", "aero-pulse-anc-headphones", "SS-EL-001", "Studio-grade active noise cancelling over-ear headphones with 40-hour battery life and USB-C fast charging.", "SoundCore", "7999.00", "15.00", 42, True, True, 84, "/assets/images/prod-headphones.jpg"),
            ("electronics", "ChronoFit Pro Smartwatch", "chronofit-pro-smartwatch", "SS-EL-002", "AMOLED fitness smartwatch with SpO2 tracking, GPS, 100+ workout modes, and 10-day battery.", "ChronoTech", "5499.00", "10.00", 35, True, True, 67, "/assets/images/prod-watch.jpg"),
            ("electronics", "KeyCraft Mechanical Keyboard 75%", "keycraft-mechanical-keyboard", "SS-EL-003", "Hot-swappable wireless mechanical keyboard with tactile switches and aluminum frame.", "KeyCraft", "4299.00", "12.00", 28, False, True, 52, "/assets/images/prod-keyboard.jpg"),
            ("fashion", "Nordic Minimalist Trench Coat", "nordic-minimalist-trench", "SS-FA-001", "Water-resistant tailored cotton-blend trench coat designed for all-weather city layering.", "Verve Studio", "4599.00", "20.00", 18, True, False, 41, "/assets/images/prod-coat.svg"),
            ("fashion", "CloudStride Knit Sneakers", "cloudstride-knit-sneakers", "SS-FA-002", "Ultra-lightweight breathable knit running and lifestyle sneakers with responsive foam sole.", "StrideLab", "3299.00", "15.00", 50, True, True, 95, "/assets/images/prod-sneakers.jpg"),
            ("home-living", "Lumina Ambient Desk Lamp", "lumina-ambient-desk-lamp", "SS-HL-001", "Dimmable minimalist LED desk lamp with wireless Qi charging pad and warm-to-cool color tuning.", "LuminaHome", "2499.00", "10.00", 30, True, False, 38, "/assets/images/prod-lamp.jpg"),
            ("home-living", "Ceramic Pour-Over Coffee Set", "ceramic-pour-over-coffee-set", "SS-HL-002", "Handcrafted matte stoneware dripper and carafe for clean, café-quality morning brews.", "ArtisanBrew", "1899.00", "5.00", 22, False, True, 44, "/assets/images/prod-coffee.svg"),
            ("beauty", "Botanical Glow Vitamin C Serum", "botanical-glow-vitc-serum", "SS-BE-001", "15% stabilized Vitamin C + hyaluronic acid serum for brighter, hydrated skin.", "PureFlora", "1299.00", "15.00", 65, True, True, 110, "/assets/images/prod-serum.svg"),
            ("beauty", "Velvet Matte Lip & Cheek Tint Set", "velvet-matte-tint-set", "SS-BE-002", "Trio of buildable, nourishing botanical tints for effortless everyday color.", "PureFlora", "999.00", "0.00", 8, False, False, 29, "/assets/images/prod-tint.svg"),
            ("sports", "AeroGrip Pro Yoga Mat 6mm", "aerogrip-pro-yoga-mat", "SS-SP-001", "Non-slip eco-friendly TPE alignment yoga mat with carrying strap.", "ZenMotion", "1599.00", "10.00", 40, False, True, 63, "/assets/images/prod-yogamat.svg"),
            ("sports", "HydroPeak Insulated Flask 1L", "hydropeak-insulated-flask", "SS-SP-002", "Double-wall vacuum stainless steel bottle keeping drinks cold 24h or hot 12h.", "HydroPeak", "1199.00", "0.00", 75, False, False, 78, "/assets/images/prod-flask.svg"),
            ("accessories", "UrbanVault Commuter Backpack 22L", "urbanvault-commuter-backpack", "SS-AC-001", "Waterproof tech backpack with 16-inch padded laptop sleeve, hidden anti-theft pocket, and USB port.", "UrbanVault", "2999.00", "18.00", 6, True, True, 88, "/assets/images/prod-backpack.svg"),
            ("electronics", "PulsePods Pro Wireless Earbuds", "pulsepods-pro-earbuds", "SS-EL-004", "Active noise cancelling true wireless earbuds with 30-hour USB-C charging case and spatial audio.", "SoundCore", "3999.00", "12.00", 45, True, True, 64, "/assets/images/prod-earbuds.svg"),
            ("accessories", "AeroLift Aluminum Laptop Stand", "aerolift-aluminum-stand", "SS-AC-002", "Ergonomic CNC-machined brushed aluminum laptop riser for 13 to 17 inch laptops.", "DeskCraft", "1799.00", "10.00", 32, False, True, 51, "/assets/images/prod-laptopstand.svg"),
            ("accessories", "CraftHide Minimalist Leather Wallet", "crafthide-leather-wallet", "SS-AC-003", "RFID-blocking slim full-grain espresso leather bifold wallet with quick-access card slot.", "CraftHide", "1499.00", "15.00", 25, False, False, 39, "/assets/images/prod-wallet.svg"),
            ("home-living", "ZenMist Smart Aroma Diffuser", "zenmist-smart-diffuser", "SS-HL-003", "Ultrasonic matte ceramic essential oil diffuser with warm ambient glow and auto shut-off timer.", "LuminaHome", "2199.00", "10.00", 19, True, False, 47, "/assets/images/prod-diffuser.svg"),
        ]

        created_products = []
        for cat_slug, name, slug, sku, desc, brand, price, disc, stock, feat, trend, sales, img in products_seed:
            p = Product(
                category_id=cat_map[cat_slug].id,
                seller_id=seller_user.id,
                name=name,
                slug=slug,
                sku=sku,
                description=desc,
                brand=brand,
                price=Decimal(price),
                discount_percent=Decimal(disc),
                image_url=img,
                average_rating=Decimal("4.60"),
                review_count=1,
                sales_count=sales,
                is_featured=feat,
                is_trending=trend,
                is_active=True,
            )
            db.add(p)
            await db.flush()
            db.add(Inventory(product_id=p.id, stock_quantity=stock, low_stock_threshold=10))
            db.add(
                Review(
                    product_id=p.id,
                    user_id=customer_user.id,
                    rating=5 if feat else 4,
                    title="Excellent quality!",
                    comment="Exactly as described, fast delivery and premium finish.",
                )
            )
            created_products.append(p)

        coupons_seed = [
            ("WELCOME10", "10% off on orders above Rs. 500", "percentage", "10.00", "500.00", "500.00", 1000),
            ("SPHERE20", "20% off on orders above Rs. 2000 (max Rs. 1000)", "percentage", "20.00", "2000.00", "1000.00", 500),
            ("FLAT250", "Flat Rs. 250 off on orders above Rs. 1500", "fixed", "250.00", "1500.00", None, 300),
        ]
        for code, desc, dtype, dval, min_amt, max_amt, limit in coupons_seed:
            exists = (await db.execute(select(Coupon).where(Coupon.code == code))).scalar_one_or_none()
            if not exists:
                db.add(
                    Coupon(
                        code=code,
                        description=desc,
                        discount_type=dtype,
                        discount_value=Decimal(dval),
                        min_order_amount=Decimal(min_amt),
                        max_discount_amount=Decimal(max_amt) if max_amt else None,
                        usage_limit=limit,
                        is_active=True,
                    )
                )

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        sample_orders = [
            ("ORD-20261201-DEMO01", "Delivered", "paid", "online_sandbox", now - timedelta(days=5), created_products[0], 1),
            ("ORD-20261205-DEMO02", "Shipped", "paid", "online_sandbox", now - timedelta(days=2), created_products[4], 2),
            ("ORD-20261210-DEMO03", "Pending", "pending", "cod", now - timedelta(hours=6), created_products[7], 2),
        ]
        for ord_num, st, p_st, pm, created_dt, prod, qty in sample_orders:
            unit = prod.discounted_price
            sub = (unit * qty).quantize(Decimal("0.01"))
            ship = Decimal("0.00") if sub >= Decimal("999.00") else Decimal("49.00")
            tot = sub + ship
            order = Order(
                order_number=ord_num,
                user_id=customer_user.id,
                shipping_name=customer_user.full_name,
                shipping_phone=customer_user.phone or "+91-9820012345",
                shipping_address="402 Emerald Heights, MG Road, Bengaluru, Karnataka 560038, India",
                subtotal=sub,
                discount_amount=Decimal("0.00"),
                shipping_fee=ship,
                total_amount=tot,
                payment_method=pm,
                payment_status=p_st,
                status=st,
                created_at=created_dt,
            )
            db.add(order)
            await db.flush()
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=prod.id,
                    product_name=prod.name,
                    unit_price=unit,
                    quantity=qty,
                    line_total=sub,
                )
            )
            db.add(
                Payment(
                    order_id=order.id,
                    provider="cod" if pm == "cod" else "razorpay_sandbox",
                    gateway_order_id=f"seed_{ord_num}",
                    transaction_reference=f"txn_seed_{ord_num}" if p_st == "paid" else None,
                    amount=tot,
                    status="success" if p_st == "paid" else "pending",
                    paid_at=created_dt if p_st == "paid" else None,
                )
            )
            db.add(
                OrderStatusHistory(
                    order_id=order.id,
                    status=st,
                    remarks=f"Sample seeded order ({st})",
                    created_at=created_dt,
                )
            )

    await db.commit()
    logger.info("ShopSphere database seed check complete.")
