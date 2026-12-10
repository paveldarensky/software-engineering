import json
import socket
from decimal import Decimal
from urllib import error, request


class PaymentError(Exception):
    def __init__(
        self,
        status: int,
        title: str,
        detail: str,
        trace_id: str | None = None,
        problem_type: str | None = None,
    ):
        super().__init__(detail)
        self.status = status
        self.title = title
        self.detail = detail
        self.trace_id = trace_id
        self.problem_type = problem_type


class HttpPaymentClient:
    def __init__(self, base_url: str, timeout_seconds: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def charge(self, order_id: str, amount: Decimal, trace_id: str) -> str:
        body = json.dumps(
            {
                "orderId": order_id,
                "amount": {"value": None, "currency": "RUB"},
            },
            separators=(",", ":"),
        ).replace('"value":null', f'"value":{format(amount, ".2f")}', 1)
        payment_key = f"checkout-{order_id}-attempt-1"
        outgoing = request.Request(
            f"{self.base_url}/v1/payments",
            data=body.encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Idempotency-Key": payment_key,
                "traceId": trace_id,
            },
            method="POST",
        )

        try:
            with request.urlopen(outgoing, timeout=self.timeout_seconds) as response:
                status = response.status
                response_body = response.read()
        except error.HTTPError as response:
            self._raise_payment_error(response.code, response.read())
        except error.URLError as exception:
            reason = exception.reason
            detail = (
                "Timed out while contacting the payment service."
                if isinstance(reason, (TimeoutError, socket.timeout))
                else "The payment service is unavailable."
            )
            raise PaymentError(
                502,
                "Payment Service Unavailable",
                detail,
                problem_type="https://example.com/problems/payment-unavailable",
            ) from exception
        except (TimeoutError, socket.timeout) as exception:
            raise PaymentError(
                502,
                "Payment Service Unavailable",
                "Timed out while contacting the payment service.",
                problem_type="https://example.com/problems/payment-unavailable",
            ) from exception
        except OSError as exception:
            raise PaymentError(
                502,
                "Payment Service Unavailable",
                "The payment service is unavailable.",
                problem_type="https://example.com/problems/payment-unavailable",
            ) from exception

        try:
            payload = json.loads(response_body)
        except (json.JSONDecodeError, UnicodeDecodeError) as exception:
            raise PaymentError(
                502,
                "Payment Service Unavailable",
                "The payment service returned an invalid response.",
                problem_type="https://example.com/problems/payment-unavailable",
            ) from exception

        if (
            status != 201
            or not isinstance(payload, dict)
            or payload.get("status") != "SUCCEEDED"
            or not isinstance(payload.get("paymentId"), str)
            or not payload["paymentId"]
        ):
            raise PaymentError(
                502,
                "Payment Service Unavailable",
                "The payment service returned an invalid success response.",
                problem_type="https://example.com/problems/payment-unavailable",
            )
        return payload["paymentId"]

    @staticmethod
    def _raise_payment_error(status: int, response_body: bytes):
        client_status = 409 if status == 409 else 502
        try:
            payload = json.loads(response_body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            payload = {}
        if not isinstance(payload, dict):
            payload = {}

        is_conflict = client_status == 409
        default_title = "Payment Conflict" if is_conflict else "Payment Service Unavailable"
        default_detail = (
            "The payment service reported an idempotency conflict."
            if is_conflict
            else "The payment service is unavailable."
        )
        default_type = (
            "https://example.com/problems/payment-conflict"
            if is_conflict
            else "https://example.com/problems/payment-unavailable"
        )
        title = payload.get("title")
        detail = payload.get("detail")
        trace_id = payload.get("traceId")
        problem_type = payload.get("type")
        raise PaymentError(
            client_status,
            title if isinstance(title, str) and title else default_title,
            detail if isinstance(detail, str) and detail else default_detail,
            trace_id=trace_id if isinstance(trace_id, str) and trace_id else None,
            problem_type=(
                problem_type
                if isinstance(problem_type, str) and problem_type
                else default_type
            ),
        )
