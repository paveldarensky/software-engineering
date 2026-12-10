from src.domain.payment_port import PaymentOutcome, PaymentPort


class PaymentACL:
    def __init__(self, port: PaymentPort):
        self.port = port

    def initiate(
        self,
        order_id: str,
        amount: str,
        currency: str,
        attempt: int = 1,
    ) -> PaymentOutcome:
        result = self.port.initiate(order_id, amount, currency, attempt)
        if result.status not in {"SUCCEEDED", "CONFLICT", "GATEWAY_FAILURE", "TIMEOUT"}:
            return PaymentOutcome(
                status="GATEWAY_FAILURE",
                http_status=502,
                idempotency_key=result.idempotency_key,
                detail="Платёжный сервис вернул неизвестный результат.",
            )
        return result
