"""Tests for admin dashboard, inventory, customer management, and RBAC."""

import pytest
from httpx import AsyncClient

from tests.conftest import get_auth_headers


@pytest.mark.asyncio
async def test_admin_permissions_and_dashboard(client: AsyncClient):
    cust_headers = await get_auth_headers(client, "customer@shopsphere.com", "Customer@123")
    admin_headers = await get_auth_headers(client, "admin@shopsphere.com", "Admin@123")

    # Non-admin blocked
    denied = await client.get("/api/admin/dashboard", headers=cust_headers)
    assert denied.status_code == 403

    # Admin dashboard analytics
    dash = await client.get("/api/admin/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    body = dash.json()
    assert body["kpis"]["total_products"] >= 12
    assert body["kpis"]["total_orders"] >= 3

    # Inventory update
    inv = await client.put(
        "/api/admin/inventory/1",
        json={"stock_quantity": 99, "low_stock_threshold": 5},
        headers=admin_headers,
    )
    assert inv.status_code == 200
    assert inv.json()["stock_quantity"] == 99

    # CSV export streaming generator
    csv_res = await client.get("/api/admin/orders/export/csv", headers=admin_headers)
    assert csv_res.status_code == 200
    assert "Order Number,Customer Name" in csv_res.text
