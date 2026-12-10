from dataclasses import dataclass
from typing import Optional, Protocol


@dataclass(frozen=True)
class PaymentOutcome:
    status: str
    http_status: int
    payment_id: Optional[str] = None
    idempotency_key: str = ""
    detail: str = ""


class PaymentPort(Protocol):
    def initiate(
        self,
        order_id: str,
        amount: str,
        currency: str,
        attempt: int = 1,
    ) -> PaymentOutcome:
        ...
