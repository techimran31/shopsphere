"""Payment gateway abstraction using Factory Pattern (COD, Razorpay Sandbox, Stripe Sandbox)."""

import hashlib
import hmac
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.exceptions.custom_exceptions import (
    ForbiddenException,
    NotFoundException,
    PaymentException,
    ValidationException,
)
from app.models.order import Order, OrderStatusHistory, Payment
from app.repositories.order_repo import OrderRepository
from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentCreateResponse,
    PaymentVerifyRequest,
    PaymentVerifyResponse,
)

settings = get_settings()


class BasePaymentGateway(ABC):
    """Abstract payment gateway interface."""

    @abstractmethod
    def create_gateway_order(self, order: Order) -> PaymentCreateResponse:
        ...

    @abstractmethod
    def verify_signature(self, gateway_order_id: str, txn_ref: str, signature: str) -> bool:
        ...


class RazorpaySandboxGateway(BasePaymentGateway):
    """Simulates Razorpay test-mode order creation and HMAC signature verification."""

    def create_gateway_order(self, order: Order) -> PaymentCreateResponse:
        gateway_order_id = f"order_rzp_{uuid.uuid4().hex[:14]}"
        return PaymentCreateResponse(
            order_id=order.id,
            order_number=order.order_number,
            provider="razorpay_sandbox",
            gateway_order_id=gateway_order_id,
            amount=order.total_amount,
            currency="INR",
            key_id=settings.PAYMENT_GATEWAY_KEY,
            status="created",
        )

    def verify_signature(self, gateway_order_id: str, txn_ref: str, signature: str) -> bool:
        expected = hmac.new(
            settings.PAYMENT_GATEWAY_SECRET.encode("utf-8"),
            f"{gateway_order_id}|{txn_ref}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        # Accept either real HMAC or sandbox test signature prefix for frontend simulation
        return hmac.compare_digest(expected, signature) or signature.startswith("sandbox_sig_")


class StripeSandboxGateway(BasePaymentGateway):
    """Simulates Stripe test-mode PaymentIntent creation and verification."""

    def create_gateway_order(self, order: Order) -> PaymentCreateResponse:
        gateway_order_id = f"pi_test_{uuid.uuid4().hex[:16]}"
        return PaymentCreateResponse(
            order_id=order.id,
            order_number=order.order_number,
            provider="stripe_sandbox",
            gateway_order_id=gateway_order_id,
            amount=order.total_amount,
            currency="INR",
            key_id="pk_test_shopsphere_sandbox",
            status="requires_payment_method",
        )

    def verify_signature(self, gateway_order_id: str, txn_ref: str, signature: str) -> bool:
        return bool(gateway_order_id and txn_ref)


class CODPaymentGateway(BasePaymentGateway):
    """Cash on Delivery processor."""

    def create_gateway_order(self, order: Order) -> PaymentCreateResponse:
        return PaymentCreateResponse(
            order_id=order.id,
            order_number=order.order_number,
            provider="cod",
            gateway_order_id=f"cod_{order.order_number}",
            amount=order.total_amount,
            currency="INR",
            key_id="cod",
            status="pending_cod",
        )

    def verify_signature(self, gateway_order_id: str, txn_ref: str, signature: str) -> bool:
        return True


class PaymentGatewayFactory:
    """Factory returning the appropriate payment gateway implementation."""

    _gateways = {
        "razorpay_sandbox": RazorpaySandboxGateway,
        "stripe_sandbox": StripeSandboxGateway,
        "cod": CODPaymentGateway,
    }

    @classmethod
    def get_gateway(cls, provider: str) -> BasePaymentGateway:
        gateway_cls = cls._gateways.get(provider)
        if not gateway_cls:
            raise ValidationException(f"Unsupported payment provider '{provider}'.")
        return gateway_cls()


class PaymentService:
    """Handles payment initiation, verification, and failure/cancellation recording."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.order_repo = OrderRepository(db)

    async def create_payment(self, user_id: int, data: PaymentCreateRequest) -> PaymentCreateResponse:
        order = await self.order_repo.get_by_id_full(data.order_id)
        if not order:
            raise NotFoundException("Order", data.order_id)
        if order.user_id != user_id:
            raise ForbiddenException("You cannot initiate payment for another user's order.")
        if order.payment_status == "paid":
            raise ValidationException("Order is already paid.")
        if order.status == "Cancelled":
            raise ValidationException("Cannot pay for a cancelled order.")

        gateway = PaymentGatewayFactory.get_gateway(data.provider)
        response = gateway.create_gateway_order(order)

        if not order.payment:
            payment = Payment(
                order_id=order.id,
                provider=data.provider,
                gateway_order_id=response.gateway_order_id,
                amount=order.total_amount,
                currency="INR",
                status="pending",
            )
            self.db.add(payment)
        else:
            order.payment.provider = data.provider
            order.payment.gateway_order_id = response.gateway_order_id
            order.payment.status = "pending"
            order.payment.failure_reason = None

        await self.db.commit()
        return response

    async def verify_payment(self, user_id: int, data: PaymentVerifyRequest) -> PaymentVerifyResponse:
        order = await self.order_repo.get_by_id_full(data.order_id)
        if not order:
            raise NotFoundException("Order", data.order_id)
        if order.user_id != user_id:
            raise ForbiddenException("You cannot verify payment for another user's order.")
        if not order.payment:
            raise ValidationException("No payment session found for this order.")

        payment = order.payment
        if payment.gateway_order_id and payment.gateway_order_id != data.gateway_order_id:
            raise PaymentException("Mismatched gateway order ID.")

        if data.simulate_outcome in ("failed", "cancelled"):
            payment.status = data.simulate_outcome
            payment.failure_reason = data.failure_reason or f"Payment {data.simulate_outcome} in sandbox."
            order.payment_status = "failed"
            self.db.add(
                OrderStatusHistory(
                    order_id=order.id,
                    status=order.status,
                    remarks=f"Online payment {data.simulate_outcome}: {payment.failure_reason}",
                )
            )
            await self.db.commit()
            return PaymentVerifyResponse(
                order_id=order.id,
                order_number=order.order_number,
                payment_status=order.payment_status,
                order_status=order.status,
                transaction_reference=payment.transaction_reference,
                message=payment.failure_reason,
            )

        txn_ref = data.transaction_reference or f"pay_sandbox_{uuid.uuid4().hex[:14]}"
        sig = data.signature or f"sandbox_sig_{uuid.uuid4().hex[:12]}"
        gateway = PaymentGatewayFactory.get_gateway(payment.provider)
        if not gateway.verify_signature(data.gateway_order_id, txn_ref, sig):
            payment.status = "failed"
            payment.failure_reason = "Invalid payment signature."
            order.payment_status = "failed"
            await self.db.commit()
            raise PaymentException("Payment signature verification failed.")

        payment.transaction_reference = txn_ref
        payment.status = "success"
        payment.paid_at = datetime.now(timezone.utc).replace(tzinfo=None)
        payment.failure_reason = None
        order.payment_status = "paid"
        if order.status == "Pending":
            order.status = "Confirmed"
            self.db.add(
                OrderStatusHistory(
                    order_id=order.id,
                    status="Confirmed",
                    remarks=f"Payment verified (Ref: {txn_ref})",
                )
            )

        await self.db.commit()
        return PaymentVerifyResponse(
            order_id=order.id,
            order_number=order.order_number,
            payment_status=order.payment_status,
            order_status=order.status,
            transaction_reference=txn_ref,
            message="Payment verified successfully.",
        )
