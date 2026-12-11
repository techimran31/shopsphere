"""User, Role, Address, and PasswordResetToken repository."""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import Address, NewsletterSubscriber, PasswordResetToken, Role, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(User, db)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).options(selectinload(User.role)).where(User.email == email.lower().strip())
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_id_with_role(self, user_id: int) -> Optional[User]:
        stmt = select(User).options(selectinload(User.role)).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_role_by_name(self, name: str) -> Optional[Role]:
        result = await self.db.execute(select(Role).where(Role.name == name))
        return result.scalar_one_or_none()

    async def get_or_create_role(self, name: str, description: str = "") -> Role:
        role = await self.get_role_by_name(name)
        if not role:
            role = Role(name=name, description=description)
            self.db.add(role)
            await self.db.flush()
            await self.db.refresh(role)
        return role

    async def list_customers(self, offset: int = 0, limit: int = 50, search: Optional[str] = None) -> List[User]:
        stmt = (
            select(User)
            .join(Role, User.role_id == Role.id)
            .options(selectinload(User.role))
            .where(Role.name == "customer")
            .order_by(User.created_at.desc())
        )
        if search:
            like_term = f"%{search.strip()}%"
            stmt = stmt.where((User.full_name.ilike(like_term)) | (User.email.ilike(like_term)))
        stmt = stmt.offset(offset).limit(limit)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def list_addresses(self, user_id: int) -> List[Address]:
        stmt = (
            select(Address)
            .where(Address.user_id == user_id)
            .order_by(Address.is_default.desc(), Address.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_address(self, address_id: int, user_id: int) -> Optional[Address]:
        stmt = select(Address).where(Address.id == address_id, Address.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def clear_default_addresses(self, user_id: int) -> None:
        await self.db.execute(
            update(Address).where(Address.user_id == user_id).values(is_default=False)
        )

    async def create_address(self, address: Address) -> Address:
        if address.is_default:
            await self.clear_default_addresses(address.user_id)
        self.db.add(address)
        await self.db.flush()
        await self.db.refresh(address)
        return address

    async def delete_address(self, address: Address) -> None:
        await self.db.delete(address)
        await self.db.flush()

    async def create_reset_token(self, user_id: int, token: str, expires_at: datetime) -> PasswordResetToken:
        reset_obj = PasswordResetToken(user_id=user_id, token=token, expires_at=expires_at)
        self.db.add(reset_obj)
        await self.db.flush()
        return reset_obj

    async def get_valid_reset_token(self, token: str) -> Optional[PasswordResetToken]:
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token == token,
            PasswordResetToken.used.is_(False),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def subscribe_newsletter(self, email: str) -> bool:
        normalized = email.lower().strip()
        existing = await self.db.execute(
            select(NewsletterSubscriber).where(NewsletterSubscriber.email == normalized)
        )
        if existing.scalar_one_or_none():
            return False
        self.db.add(NewsletterSubscriber(email=normalized))
        await self.db.flush()
        return True
