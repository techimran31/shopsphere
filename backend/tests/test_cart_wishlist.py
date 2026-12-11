"""Tests for shopping cart calculations, stock validation, and wishlist."""

import pytest
from httpx import AsyncClient

from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_cart_calculations_and_edge_cases(client: AsyncClient):
    headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")

    # Negative quantity rejected
    neg = await client.post("/api/cart/items", json={"product_id": 1, "quantity": -2}, headers=headers)
    assert neg.status_code == 422

    # Exceeding stock rejected (product 12 has 6 in stock)
    over = await client.post("/api/cart/items", json={"product_id": 12, "quantity": 50}, headers=headers)
    assert over.status_code == 400

    # Valid add
    added = await client.post("/api/cart/items", json={"product_id": 1, "quantity": 1}, headers=headers)
    assert added.status_code == 200
    cart = added.json()
    assert cart["item_count"] == 1
    assert float(cart["subtotal"]) > 0

    # Invalid coupon rejected
    bad_coupon = await client.get("/api/cart?coupon_code=INVALID99", headers=headers)
    assert bad_coupon.status_code == 422

    # Valid coupon WELCOME10
    good_coupon = await client.get("/api/cart?coupon_code=WELCOME10", headers=headers)
    assert good_coupon.status_code == 200
    assert float(good_coupon.json()["discount_amount"]) > 0


@pytest.mark.asyncio
async def test_wishlist_duplicate_and_move_to_cart(client: AsyncClient):
    headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")

    add1 = await client.post("/api/wishlist", json={"product_id": 2}, headers=headers)
    assert add1.status_code == 201
    item_id = add1.json()["items"][0]["id"]

    # Duplicate prevented
    dup = await client.post("/api/wishlist", json={"product_id": 2}, headers=headers)
    assert dup.status_code == 409

    # Move to cart
    moved = await client.post(f"/api/wishlist/{item_id}/move-to-cart", headers=headers)
    assert moved.status_code == 200
    assert moved.json()["count"] == 0

    cart = await client.get("/api/cart", headers=headers)
    assert cart.json()["item_count"] == 1
