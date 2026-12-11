"""Tests for product listing, search, filters, reviews, and admin product permissions."""

import pytest
from httpx import AsyncClient

from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_list_search_filter_products(client: AsyncClient):
    res = await client.get("/api/products?page=1&page_size=5")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] >= 12
    assert len(body["items"]) == 5

    # Search
    search_res = await client.get("/api/products?search=Headphones")
    assert search_res.status_code == 200
    assert any("Headphones" in p["name"] for p in search_res.json()["items"])

    # Category filter + price sort
    cat_res = await client.get("/api/products?category_slug=electronics&sort_by=price_asc")
    assert cat_res.status_code == 200
    items = cat_res.json()["items"]
    assert len(items) >= 2
    prices = [float(i["discounted_price"]) for i in items]
    assert prices == sorted(prices)


@pytest.mark.asyncio
async def test_product_crud_permissions(client: AsyncClient):
    cust_headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")
    admin_headers = await get_auth_headers(client, "admin@shopsphere.com", "Admin@123")

    payload = {
        "category_id": 1,
        "name": "Test Wireless Mouse",
        "sku": "SS-TEST-MOUSE",
        "description": "Ergonomic silent wireless mouse for productivity.",
        "brand": "TechNova",
        "price": 1499.00,
        "discount_percent": 10.0,
        "stock_quantity": 25,
    }

    # Customer cannot create product
    forbidden = await client.post("/api/products", json=payload, headers=cust_headers)
    assert forbidden.status_code == 403

    # Admin can create, update, and delete
    created = await client.post("/api/products", json=payload, headers=admin_headers)
    assert created.status_code == 201
    prod_id = created.json()["id"]

    updated = await client.put(
        f"/api/products/{prod_id}",
        json={"price": 1299.00, "stock_quantity": 30},
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["stock_quantity"] == 30

    deleted = await client.delete(f"/api/products/{prod_id}", headers=admin_headers)
    assert deleted.status_code == 200
