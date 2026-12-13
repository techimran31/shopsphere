USE shopsphere;

INSERT IGNORE INTO roles (id, name, description) VALUES
(1, 'admin', 'Platform administrator with full management access'),
(2, 'customer', 'Registered shopper account'),
(3, 'seller', 'Registered seller who can list and manage products');

INSERT IGNORE INTO categories (id, name, slug, description, image_url, is_active) VALUES
(1, 'Electronics', 'electronics', 'Smart devices, audio gear, wearables, and modern tech essentials.', '/assets/images/cat-electronics.svg', TRUE),
(2, 'Fashion', 'fashion', 'Curated apparel, footwear, and everyday wardrobe staples.', '/assets/images/cat-fashion.svg', TRUE),
(3, 'Home & Living', 'home-living', 'Minimalist decor, smart lighting, and cozy home upgrades.', '/assets/images/cat-home.svg', TRUE),
(4, 'Beauty', 'beauty', 'Clean skincare, grooming essentials, and botanical self-care.', '/assets/images/cat-beauty.svg', TRUE),
(5, 'Sports', 'sports', 'Performance fitness gear, hydration, and outdoor equipment.', '/assets/images/cat-sports.svg', TRUE),
(6, 'Accessories', 'accessories', 'Everyday carry, leather goods, backpacks, and tech sleeves.', '/assets/images/cat-accessories.svg', TRUE);

INSERT IGNORE INTO coupons (id, code, description, discount_type, discount_value, min_order_amount, max_discount_amount, usage_limit, is_active) VALUES
(1, 'WELCOME10', '10% off on your first order above Rs. 500', 'percentage', 10.00, 500.00, 500.00, 1000, TRUE),
(2, 'SPHERE20', '20% off on orders above Rs. 2000 (up to Rs. 1000)', 'percentage', 20.00, 2000.00, 1000.00, 500, TRUE),
(3, 'FLAT250', 'Flat Rs. 250 off on orders above Rs. 1500', 'fixed', 250.00, 1500.00, NULL, 300, TRUE);
