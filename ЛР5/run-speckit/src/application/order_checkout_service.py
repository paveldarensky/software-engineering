from decimal import Decimal, InvalidOperation
from uuid import uuid4

from src.domain.models import Order, OrderItem, OrderStatus
from src.infrastructure.payments.payment_acl import PaymentACL


class CheckoutValidationError(ValueError):
    pass


class OrderCheckoutService:
    def __init__(self, repository, payment_port):
        self.repository = repository
        self.payment = PaymentACL(payment_port)

    def checkout(
        self,
        buyer_id: str,
        item_inputs: list,
        trace_id: str,
        currency: str = "RUB",
    ):
        if not buyer_id:
            raise CheckoutValidationError("buyerId is required")
        if not isinstance(item_inputs, list) or not item_inputs:
            raise CheckoutValidationError("items must contain at least one item")

        items = []
        total = Decimal("0.00")
        for item in item_inputs:
            if not isinstance(item, dict):
                raise CheckoutValidationError("each item must be an object")
            item_id = item.get("itemId")
            quantity = item.get("quantity")
            try:
                unit_price = Decimal(str(item.get("price")))
            except (InvalidOperation, TypeError):
                raise CheckoutValidationError("price must be a positive decimal")
            if not item_id:
                raise CheckoutValidationError("itemId is required")
            if not isinstance(quantity, int) or quantity <= 0:
                raise CheckoutValidationError("quantity must be greater than zero")
            if unit_price <= 0:
                raise CheckoutValidationError("price must be greater than zero")

            unit_price = unit_price.quantize(Decimal("0.01"))
            order_item = OrderItem(item_id, quantity, unit_price)
            items.append(order_item)
            total += order_item.line_total

        total = total.quantize(Decimal("0.01"))
        order_id = f"ord-{uuid4().hex}"
        order = Order(
            order_id=order_id,
            buyer_id=buyer_id,
            status=OrderStatus.PENDING,
            total_amount=total,
            currency=currency,
            trace_id=trace_id,
            items=items,
        )
        self.repository.create(order, items)

        result = self.payment.initiate(
            order_id,
            format(total, ".2f"),
            currency,
            attempt=1,
        )
        self.repository.record_payment_attempt(
            order_id=order_id,
            attempt=1,
            idempotency_key=result.idempotency_key,
            amount=total,
            currency=currency,
            outcome=result.status,
            payment_id=result.payment_id,
        )

        if result.status == "SUCCEEDED":
            paid = self.repository.mark_paid(order_id, result.payment_id)
            return paid, result.http_status

        cancelled = self.repository.cancel(order_id)
        return cancelled, result.http_status
