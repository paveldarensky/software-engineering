from decimal import Decimal

import pytest

from src.domain.models import Order, OrderItem, OrderStatus
from src.infrastructure.db.order_repository import (
    InvalidOrderTransitionError,
    OrderNotFoundError,
)


def new_order(order_id: str, trace_id: str) -> Order:
    item = OrderItem("item-1", 2, Decimal("12.35"))
    return Order(
        order_id=order_id,
        buyer_id="buyer-1",
        status=OrderStatus.PENDING,
        total_amount=Decimal("24.70"),
        currency="RUB",
        trace_id=trace_id,
        items=(item,),
    )


def test_repository_persists_paid_and_cancelled_transitions(repository):
    paid_order = new_order("ord-paid", "trace-paid")
    cancelled_order = new_order("ord-cancelled", "trace-cancelled")

    repository.create(paid_order)
    repository.create(cancelled_order)
    paid = repository.mark_paid("ord-paid", "pay-1")
    cancelled = repository.cancel("ord-cancelled")

    assert paid.status is OrderStatus.PAID
    assert paid.payment_id == "pay-1"
    assert paid.total_amount == Decimal("24.70")
    assert paid.items[0].line_total == Decimal("24.70")
    assert cancelled.status is OrderStatus.CANCELLED
    assert cancelled.payment_id is None


def test_repository_rejects_invalid_order_state_transitions(repository):
    repository.create(new_order("ord-transition", "trace-transition"))
    repository.mark_paid("ord-transition", "pay-2")

    with pytest.raises(InvalidOrderTransitionError):
        repository.cancel("ord-transition")

    with pytest.raises(OrderNotFoundError):
        repository.mark_paid("missing-order", "pay-missing")
