from src.domain.payment_port import PaymentOutcome


class MockPaymentService:
    def __init__(self, outcome: str = "SUCCEEDED"):
        self.outcome = outcome

    def initiate(
        self,
        order_id: str,
        amount: str,
        currency: str,
        attempt: int = 1,
    ) -> PaymentOutcome:
        key = f"checkout-{order_id}-attempt-{attempt}"
        if self.outcome == "CONFLICT":
            return PaymentOutcome(
                status="CONFLICT",
                http_status=409,
                idempotency_key=key,
                detail=f"Оплата для заказа {order_id} уже успешно проведена.",
            )
        if self.outcome == "GATEWAY_FAILURE":
            return PaymentOutcome(
                status="GATEWAY_FAILURE",
                http_status=502,
                idempotency_key=key,
                detail="Платёжный сервис временно недоступен.",
            )
        if self.outcome == "TIMEOUT":
            return PaymentOutcome(
                status="TIMEOUT",
                http_status=502,
                idempotency_key=key,
                detail="Таймаут при обращении к платёжному сервису.",
            )
        return PaymentOutcome(
            status="SUCCEEDED",
            http_status=201,
            payment_id=f"pay-{order_id}",
            idempotency_key=key,
            detail="Платёж успешно проведён.",
        )
