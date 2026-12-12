"""FastAPI dependency injection helpers for database sessions and RBAC."""

from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.exceptions.custom_exceptions import ForbiddenException, UnauthorizedException
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.utils.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve and validate the currently authenticated user from JWT."""
    if not credentials or not credentials.credentials:
        raise UnauthorizedException("Missing authentication credentials.")

    payload = decode_access_token(credentials.credentials)
    subject = payload.get("sub")
    if not subject:
        raise UnauthorizedException("Invalid token payload.")

    try:
        user_id = int(subject)
    except (TypeError, ValueError) as exc:
        raise UnauthorizedException("Invalid user identifier in token.") from exc

    repo = UserRepository(db)
    user = await repo.get_by_id_with_role(user_id)
    if not user or not user.is_active:
        raise UnauthorizedException("Account is inactive or no longer exists.")
    return user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Return the authenticated user if a valid token is provided, else None."""
    if not credentials or not credentials.credentials:
        return None
    try:
        return await get_current_user(credentials=credentials, db=db)
    except UnauthorizedException:
        return None


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the 'admin' role."""
    if not current_user.role or current_user.role.name != "admin":
        raise ForbiddenException("Administrator privileges required.")
    return current_user


async def require_seller(current_user: User = Depends(get_current_user)) -> User:
    """Ensure the authenticated user has the 'seller' or 'admin' role."""
    if not current_user.role or current_user.role.name not in ("seller", "admin"):
        raise ForbiddenException("Seller account privileges required.")
    return current_user
