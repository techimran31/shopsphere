"""Custom exception hierarchy for ShopSphere."""

from typing import Any, Dict, Optional


class ShopSphereException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        error_code: str = "SHOPSPHERE_ERROR",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)


class NotFoundException(ShopSphereException):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str = "Resource", identifier: Any = None) -> None:
        msg = f"{resource} not found" if identifier is None else f"{resource} ({identifier}) not found"
        super().__init__(message=msg, status_code=404, error_code="NOT_FOUND")


class UnauthorizedException(ShopSphereException):
    """Raised when authentication fails or token is missing/expired."""

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message=message, status_code=401, error_code="UNAUTHORIZED")


class ForbiddenException(ShopSphereException):
    """Raised when user lacks permission for an action."""

    def __init__(self, message: str = "You do not have permission to perform this action") -> None:
        super().__init__(message=message, status_code=403, error_code="FORBIDDEN")


class ConflictException(ShopSphereException):
    """Raised on duplicate or conflicting state (e.g., duplicate email, duplicate order)."""

    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message=message, status_code=409, error_code="CONFLICT")


class ValidationException(ShopSphereException):
    """Raised on domain validation errors (e.g., negative quantity, invalid coupon)."""

    def __init__(self, message: str = "Validation failed", details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message=message, status_code=422, error_code="VALIDATION_ERROR", details=details)


class InsufficientStockException(ShopSphereException):
    """Raised when requested quantity exceeds available inventory."""

    def __init__(self, product_name: str, available: int, requested: int) -> None:
        super().__init__(
            message=f"Insufficient stock for '{product_name}'. Available: {available}, Requested: {requested}",
            status_code=400,
            error_code="INSUFFICIENT_STOCK",
            details={"product_name": product_name, "available": available, "requested": requested},
        )


class PaymentException(ShopSphereException):
    """Raised when payment creation or verification fails."""

    def __init__(self, message: str = "Payment processing failed") -> None:
        super().__init__(message=message, status_code=402, error_code="PAYMENT_FAILED")


class RateLimitException(ShopSphereException):
    """Raised when client exceeds allowed request rate."""

    def __init__(self, message: str = "Too many requests. Please try again later.") -> None:
        super().__init__(message=message, status_code=429, error_code="RATE_LIMIT_EXCEEDED")
