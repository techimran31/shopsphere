"""Tests for checkout, idempotency, order cancellation, and sandbox payments."""

import pytest
from httpx import AsyncClient

from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_order_creation_idempotency_and_cancellation(client: AsyncClient):
    headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")

    # Check initial stock of product 1
    prod_before = (await client.get("/api/products/1")).json()
    initial_stock = prod_before["stock_quantity"]

    await client.post("/api/cart/items", json={"product_id": 1, "quantity": 2}, headers=headers)

    order_payload = {
        "shipping_name": "Aarav Sharma",
        "shipping_phone": "+919820012345",
        "shipping_address": "402 Emerald Heights, Bengaluru, Karnataka 560038",
        "payment_method": "cod",
        "coupon_code": "WELCOME10",
        "idempotency_key": "unique-order-key-001",
    }

    created = await client.post("/api/orders", json=order_payload, headers=headers)
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "Confirmed"
    assert float(order["discount_amount"]) > 0

    # Duplicate submission with same idempotency_key returns existing order without double-charging
    dup = await client.post("/api/orders", json=order_payload, headers=headers)
    assert dup.status_code == 201
    assert dup.json()["id"] == order["id"]

    # Stock was deducted by 2
    prod_after = (await client.get("/api/products/1")).json()
    assert prod_after["stock_quantity"] == initial_stock - 2

    # Cancel order restores stock
    cancelled = await client.put(f"/api/orders/{order['id']}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "Cancelled"

    prod_restored = (await client.get("/api/products/1")).json()
    assert prod_restored["stock_quantity"] == initial_stock


@pytest.mark.asyncio
async def test_sandbox_payment_success_and_failure(client: AsyncClient):
    headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")
    await client.post("/api/cart/items", json={"product_id": 3, "quantity": 1}, headers=headers)

    order = (
        await client.post(
            "/api/orders",
            json={
                "shipping_name": "Aarav Sharma",
                "shipping_phone": "+919820012345",
                "shipping_address": "402 Emerald Heights, Bengaluru 560038",
                "payment_method": "online_sandbox",
            },
            headers=headers,
        )
    ).json()
    assert order["status"] == "Pending"
    assert order["payment_status"] == "pending"

    pay_session = (
        await client.post(
            "/api/payments/create",
            json={"order_id": order["id"], "provider": "razorpay_sandbox"},
            headers=headers,
        )
    ).json()

    # Simulate failed payment first
    failed = (
        await client.post(
            "/api/payments/verify",
            json={
                "order_id": order["id"],
                "gateway_order_id": pay_session["gateway_order_id"],
                "simulate_outcome": "failed",
                "failure_reason": "Insufficient balance in sandbox",
            },
            headers=headers,
        )
    ).json()
    assert failed["payment_status"] == "failed"

    # Retry and succeed
    paid = (
        await client.post(
            "/api/payments/verify",
            json={
                "order_id": order["id"],
                "gateway_order_id": pay_session["gateway_order_id"],
                "simulate_outcome": "success",
            },
            headers=headers,
        )
    ).json()
    assert paid["payment_status"] == "paid"
    assert paid["order_status"] == "Confirmed"
