"""Tests for user registration, login, profile, and password reset."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login_success(client: AsyncClient):
    reg = await client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Verma",
            "email": "priya@example.com",
            "phone": "+919988776655",
            "password": "StrongPassword123",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "priya@example.com"
    assert data["user"]["role"] == "customer"
    assert "access_token" in data

    # Duplicate email rejected
    dup = await client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Duplicate",
            "email": "priya@example.com",
            "password": "StrongPassword123",
        },
    )
    assert dup.status_code == 409

    # Login succeeds
    login = await client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "StrongPassword123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # /me returns user
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Priya Verma"


@pytest.mark.asyncio
async def test_invalid_credentials_and_protected_route(client: AsyncClient):
    resp = await client.post(
        "/api/auth/login",
        json={"email": "customer@shopsphere.com", "password": "WrongPassword"},
    )
    assert resp.status_code == 401

    unauth = await client.get("/api/auth/me")
    assert unauth.status_code == 401


@pytest.mark.asyncio
async def test_forgot_and_reset_password(client: AsyncClient):
    forgot = await client.post(
        "/api/auth/forgot-password",
        json={"email": "customer@shopsphere.com"},
    )
    assert forgot.status_code == 200
    token = forgot.json()["reset_token"]

    reset = await client.post(
        "/api/auth/reset-password",
        json={"token": token, "new_password": "NewPassword@456"},
    )
    assert reset.status_code == 200

    login = await client.post(
        "/api/auth/login",
        json={"email": "customer@shopsphere.com", "password": "NewPassword@456"},
    )
    assert login.status_code == 200
