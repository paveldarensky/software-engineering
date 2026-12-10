import json
from urllib import error, request

from src.domain.payment_port import PaymentOutcome


class HttpPaymentClient:
    def __init__(self, base_url: str, timeout_seconds: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def initiate(
        self,
        order_id: str,
        amount: str,
        currency: str,
        attempt: int = 1,
    ) -> PaymentOutcome:
        key = f"checkout-{order_id}-attempt-{attempt}"
        payload = json.dumps(
            {
                "orderId": order_id,
                "amount": {"value": amount, "currency": currency},
            }
        ).encode("utf-8")
        req = request.Request(
            f"{self.base_url}/v1/payments",
            data=payload,
            headers={"Content-Type": "application/json", "Idempotency-Key": key},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
                if response.status == 201 and body.get("status") == "SUCCEEDED":
                    return PaymentOutcome("SUCCEEDED", 201, body.get("paymentId"), key)
        except error.HTTPError as exc:
            if exc.code == 409:
                return PaymentOutcome(
                    "CONFLICT",
                    409,
                    idempotency_key=key,
                    detail="Оплата уже была проведена или запрос конфликтует.",
                )
            return PaymentOutcome(
                "GATEWAY_FAILURE",
                502,
                idempotency_key=key,
                detail="Платёжный сервис временно недоступен.",
            )
        except TimeoutError:
            return PaymentOutcome("TIMEOUT", 502, idempotency_key=key,
                                  detail="Таймаут при обращении к платёжному сервису.")
        except Exception:
            return PaymentOutcome("GATEWAY_FAILURE", 502, idempotency_key=key,
                                  detail="Платёжный сервис временно недоступен.")
        return PaymentOutcome("GATEWAY_FAILURE", 502, idempotency_key=key,
                              detail="Платёжный сервис вернул недопустимый ответ.")
