from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Optional


class OrderStatus(StrEnum):
    PENDING = "PENDING"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class OrderItem:
    item_id: str
    quantity: int
    unit_price: Decimal

    def __post_init__(self):
        if not self.item_id:
            raise ValueError("itemId is required")
        if self.quantity <= 0:
            raise ValueError("quantity must be greater than zero")
        if self.unit_price <= 0:
            raise ValueError("price must be greater than zero")

    @property
    def line_total(self) -> Decimal:
        return (self.unit_price * self.quantity).quantize(Decimal("0.01"))


@dataclass
class Order:
    order_id: str
    buyer_id: str
    status: OrderStatus
    total_amount: Decimal
    currency: str = "RUB"
    payment_id: Optional[str] = None
    trace_id: str = ""
    items: list[OrderItem] = field(default_factory=list)
