from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum


class OrderStatus(StrEnum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class OrderItem:
    item_id: str
    quantity: int
    unit_price: Decimal

    @property
    def line_total(self) -> Decimal:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Order:
    order_id: str
    buyer_id: str
    status: OrderStatus
    total_amount: Decimal
    currency: str
    trace_id: str
    items: tuple[OrderItem, ...]
    payment_id: str | None = None

