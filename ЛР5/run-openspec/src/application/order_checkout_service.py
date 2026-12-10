from uuid import uuid4

from src.application.checkout_validation import prepare_checkout
from src.domain.models import Order, OrderStatus
from src.infrastructure.payments.payment_client import PaymentError


class OrderCheckoutService:
    def __init__(self, repository, payment_client):
        self.repository = repository
        self.payment_client = payment_client

    def checkout(self, buyer_id, item_inputs, trace_id: str) -> Order:
        prepared = prepare_checkout(buyer_id, item_inputs)
        order = Order(
            order_id=f"ord-{uuid4().hex}",
            buyer_id=prepared.buyer_id,
            status=OrderStatus.PENDING,
            total_amount=prepared.total_amount,
            currency="RUB",
            trace_id=trace_id,
            items=prepared.items,
        )
        self.repository.create(order)
        try:
            payment_id = self.payment_client.charge(
                order.order_id,
                order.total_amount,
                trace_id,
            )
        except PaymentError:
            self.repository.cancel(order.order_id)
            raise
        return self.repository.mark_paid(order.order_id, payment_id)
