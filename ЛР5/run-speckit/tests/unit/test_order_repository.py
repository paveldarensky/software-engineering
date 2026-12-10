from decimal import Decimal
from uuid import uuid4

from src.domain.models import Order, OrderItem, OrderStatus


def test_paid_transition_persists_exact_total(repository):
    order_id = f"ord-{uuid4().hex}"
    item = OrderItem("item-1", 2, Decimal("1245.00"))
    order = Order(
        order_id=order_id,
        buyer_id="buyer-1",
        status=OrderStatus.PENDING,
        total_amount=Decimal("2490.00"),
        trace_id="trace-repository",
        items=[item],
    )

    repository.create(order, [item])
    paid = repository.mark_paid(order_id, f"pay-{order_id}")

    assert paid.status == OrderStatus.PAID
    assert paid.payment_id == f"pay-{order_id}"
    assert paid.total_amount == Decimal("2490.00")


def test_cancelled_order_cannot_be_paid(repository):
    order_id = f"ord-{uuid4().hex}"
    item = OrderItem("item-1", 1, Decimal("10.00"))
    order = Order(
        order_id=order_id,
        buyer_id="buyer-1",
        status=OrderStatus.PENDING,
        total_amount=Decimal("10.00"),
        trace_id="trace-terminal",
    )
    repository.create(order, [item])
    repository.cancel(order_id)

    try:
        repository.mark_paid(order_id, "pay-1")
        assert False, "cancelled order accepted PAID transition"
    except ValueError:
        assert True
