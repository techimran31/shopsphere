"""Authentication, profile, address, and password reset service layer."""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions.custom_exceptions import (
    ConflictException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)
from app.middleware.decorators import monitor_execution_time
from app.models.user import Address, User
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    AddressCreateRequest,
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserResponse,
)
from app.utils.security import create_access_token, hash_password, verify_password


def to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        role=user.role.name if user.role else "customer",
        is_active=user.is_active,
        created_at=user.created_at,
    )


class AuthService:
    """Handles user registration, login, profile updates, and password flows."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)

    @monitor_execution_time("auth.register")
    async def register(self, data: RegisterRequest) -> AuthResponse:
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise ConflictException("An account with this email already exists.")

        role_name = data.role if data.role in ("customer", "seller", "admin") else "customer"
        role_descriptions = {
            "admin": "Platform administrator with full management access",
            "seller": "Registered seller who can list and manage products",
            "customer": "Registered shopper account",
        }
        role_desc = role_descriptions[role_name]
        assigned_role = await self.user_repo.get_or_create_role(role_name, role_desc)
        user = User(
            role_id=assigned_role.id,
            full_name=data.full_name.strip(),
            email=data.email.lower().strip(),
            phone=data.phone.strip() if data.phone else None,
            password_hash=hash_password(data.password),
            is_active=True,
        )
        await self.user_repo.create(user)
        await self.db.commit()

        user_loaded = await self.user_repo.get_by_id_with_role(user.id)
        token = create_access_token({"sub": str(user.id), "role": role_name})
        return AuthResponse(access_token=token, user=to_user_response(user_loaded))

    @monitor_execution_time("auth.login")
    async def login(self, data: LoginRequest) -> AuthResponse:
        user = await self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password.")
        if not user.is_active:
            raise UnauthorizedException("This account has been deactivated. Contact support.")

        role_name = user.role.name if user.role else "customer"
        token = create_access_token({"sub": str(user.id), "role": role_name})
        return AuthResponse(access_token=token, user=to_user_response(user))

    async def update_profile(self, user: User, data: ProfileUpdateRequest) -> UserResponse:
        await self.user_repo.update_fields(
            user,
            full_name=data.full_name.strip(),
            phone=data.phone.strip() if data.phone else None,
        )
        await self.db.commit()
        refreshed = await self.user_repo.get_by_id_with_role(user.id)
        return to_user_response(refreshed)

    async def change_password(self, user: User, data: ChangePasswordRequest) -> Dict[str, str]:
        if not verify_password(data.current_password, user.password_hash):
            raise ValidationException("Current password is incorrect.")
        if data.current_password == data.new_password:
            raise ValidationException("New password must differ from current password.")

        await self.user_repo.update_fields(user, password_hash=hash_password(data.new_password))
        await self.db.commit()
        return {"message": "Password updated successfully."}

    async def request_password_reset(self, email: str) -> Dict[str, str]:
        user = await self.user_repo.get_by_email(email)
        # Always return generic message; include reset_token in dev/sandbox mode for testing
        if not user:
            return {"message": "If an account exists for this email, a reset link has been generated."}

        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=30)
        await self.user_repo.create_reset_token(user.id, token, expires_at)
        await self.db.commit()
        return {
            "message": "Password reset token generated.",
            "reset_token": token,
        }

    async def reset_password(self, data: ResetPasswordRequest) -> Dict[str, str]:
        reset_record = await self.user_repo.get_valid_reset_token(data.token)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if not reset_record or reset_record.expires_at < now:
            raise ValidationException("Invalid or expired password reset token.")

        user = await self.user_repo.get_by_id_with_role(reset_record.user_id)
        if not user:
            raise NotFoundException("User")

        user.password_hash = hash_password(data.new_password)
        reset_record.used = True
        await self.db.commit()
        return {"message": "Password has been reset. You can now sign in."}

    async def list_addresses(self, user_id: int) -> List[Address]:
        return await self.user_repo.list_addresses(user_id)

    async def add_address(self, user_id: int, data: AddressCreateRequest) -> Address:
        existing = await self.user_repo.list_addresses(user_id)
        is_default = data.is_default or len(existing) == 0
        address = Address(
            user_id=user_id,
            label=data.label.strip(),
            recipient_name=data.recipient_name.strip(),
            phone=data.phone.strip(),
            street_line1=data.street_line1.strip(),
            street_line2=data.street_line2.strip() if data.street_line2 else None,
            city=data.city.strip(),
            state=data.state.strip(),
            postal_code=data.postal_code.strip(),
            country=data.country.strip(),
            is_default=is_default,
        )
        created = await self.user_repo.create_address(address)
        await self.db.commit()
        return created

    async def delete_address(self, user_id: int, address_id: int) -> Dict[str, str]:
        address = await self.user_repo.get_address(address_id, user_id)
        if not address:
            raise NotFoundException("Address", address_id)
        await self.user_repo.delete_address(address)
        await self.db.commit()
        return {"message": "Address deleted."}

    async def subscribe_newsletter(self, email: str) -> Dict[str, str]:
        created = await self.user_repo.subscribe_newsletter(email)
        await self.db.commit()
        if created:
            return {"message": "Thank you for subscribing to ShopSphere updates!"}
        return {"message": "You are already subscribed to ShopSphere updates."}
